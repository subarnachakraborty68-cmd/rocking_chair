"""Orchestrates the 7-stage pipeline and tracks job state in memory."""
from __future__ import annotations

import json
import threading
import time
import uuid
from pathlib import Path

import prompts
import schemas
from claude_client import run_json_stage

REPORTS_DIR = Path(__file__).parent.parent / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

STAGE_NAMES = [
    "business_inputs",       # 01
    "research",              # 02
    "opportunity_synthesis",  # 03
    "decision_gates",        # 04
    "strategic_decision",    # 05
]

# in-memory job store: job_id -> job dict
_jobs: dict[str, dict] = {}
_lock = threading.Lock()


def _new_job(website: str) -> str:
    job_id = uuid.uuid4().hex[:12]
    with _lock:
        _jobs[job_id] = {
            "job_id": job_id,
            "website": website,
            "status": "running",     # running | awaiting_review | complete | error
            "current_stage": None,
            "stages": {},             # stage_name -> result dict
            "error": None,
            "created_at": time.time(),
            "review_history": [],     # list of {feedback, reconciliation}
        }
    return job_id


def get_job(job_id: str) -> dict | None:
    with _lock:
        job = _jobs.get(job_id)
        if job:
            return json.loads(json.dumps(job))  # deep copy for safe reads

    # fall back to the on-disk snapshot (e.g. after a dev-server reload wiped memory)
    snapshot = REPORTS_DIR / f"{job_id}.json"
    if snapshot.exists():
        job = json.loads(snapshot.read_text())
        with _lock:
            _jobs[job_id] = job
        return job
    return None


def _set_stage(job_id: str, stage: str, result: dict):
    with _lock:
        _jobs[job_id]["stages"][stage] = result
        _jobs[job_id]["current_stage"] = stage


def _set_status(job_id: str, status: str, error: str | None = None):
    with _lock:
        _jobs[job_id]["status"] = status
        if error:
            _jobs[job_id]["error"] = error


def _save_snapshot(job_id: str):
    job = get_job(job_id)
    out = REPORTS_DIR / f"{job_id}.json"
    out.write_text(json.dumps(job, indent=2))


def list_jobs() -> list[dict]:
    """Lightweight summaries of every known job (in-memory + on-disk), newest first."""
    seen: dict[str, dict] = {}

    for snapshot in REPORTS_DIR.glob("*.json"):
        try:
            seen[snapshot.stem] = json.loads(snapshot.read_text())
        except (json.JSONDecodeError, OSError):
            continue

    with _lock:
        for job_id, job in _jobs.items():
            seen[job_id] = job  # in-memory state wins (more current than a stale snapshot)

    summaries = []
    for job_id, job in seen.items():
        stages = job.get("stages", {})
        business = stages.get("business_inputs") or {}
        decision = stages.get("strategic_decision") or {}
        decisions = decision.get("decisions") or []
        summaries.append({
            "job_id": job_id,
            "website": job.get("website"),
            "company_name": business.get("company_name") or job.get("website"),
            "status": job.get("status"),
            "current_stage": job.get("current_stage"),
            "top_decision": decisions[0]["decision"] if decisions else None,
            "created_at": job.get("created_at", 0),
        })
    summaries.sort(key=lambda j: j["created_at"], reverse=True)
    return summaries


def _run_pipeline(job_id: str, business_context: str, objectives: str, geography: str):
    try:
        job = get_job(job_id)
        website = job["website"]

        s1 = run_json_stage(
            prompts.stage1_business_inputs(website, business_context, objectives, geography),
            schemas.STAGE1_SCHEMA,
        )
        _set_stage(job_id, "business_inputs", s1)
        _save_snapshot(job_id)

        s2 = run_json_stage(prompts.stage2_research(json.dumps(s1)), schemas.STAGE2_SCHEMA, max_turns=30)
        _set_stage(job_id, "research", s2)
        _save_snapshot(job_id)

        s3 = run_json_stage(
            prompts.stage3_opportunity_synthesis(json.dumps(s1), json.dumps(s2)),
            schemas.STAGE3_SCHEMA,
            use_web_search=False,
        )
        _set_stage(job_id, "opportunity_synthesis", s3)
        _save_snapshot(job_id)

        s4 = run_json_stage(
            prompts.stage4_decision_gates(json.dumps(s1), json.dumps(s2), json.dumps(s3)),
            schemas.STAGE4_SCHEMA,
            use_web_search=False,
        )
        _set_stage(job_id, "decision_gates", s4)
        _save_snapshot(job_id)

        s5 = run_json_stage(
            prompts.stage5_strategic_decision(json.dumps(s1), json.dumps(s3), json.dumps(s4)),
            schemas.STAGE5_SCHEMA,
            use_web_search=False,
        )
        _set_stage(job_id, "strategic_decision", s5)
        _save_snapshot(job_id)

        _set_status(job_id, "awaiting_review")
        _save_snapshot(job_id)
    except Exception as exc:  # surface to the UI rather than dying silently
        _set_status(job_id, "error", str(exc))
        _save_snapshot(job_id)


def start_pipeline(website: str, business_context: str = "", objectives: str = "", geography: str = "") -> str:
    job_id = _new_job(website)
    thread = threading.Thread(target=_run_pipeline, args=(job_id, business_context, objectives, geography), daemon=True)
    thread.start()
    return job_id


def _rerun_stage(job_id: str, stage: str, feedback_note: str):
    job = get_job(job_id)
    s1 = job["stages"].get("business_inputs", {})
    s2 = job["stages"].get("research", {})
    s3 = job["stages"].get("opportunity_synthesis", {})
    s4 = job["stages"].get("decision_gates", {})

    note = f"\n\nIMPORTANT — incorporate this human reviewer correction: {feedback_note}"

    if stage == "research":
        prompt = prompts.stage2_research(json.dumps(s1)) + note
        result = run_json_stage(prompt, schemas.STAGE2_SCHEMA, max_turns=30)
    elif stage == "opportunity_synthesis":
        prompt = prompts.stage3_opportunity_synthesis(json.dumps(s1), json.dumps(s2)) + note
        result = run_json_stage(prompt, schemas.STAGE3_SCHEMA, use_web_search=False)
    elif stage == "decision_gates":
        prompt = prompts.stage4_decision_gates(json.dumps(s1), json.dumps(s2), json.dumps(s3)) + note
        result = run_json_stage(prompt, schemas.STAGE4_SCHEMA, use_web_search=False)
    elif stage == "strategic_decision":
        prompt = prompts.stage5_strategic_decision(json.dumps(s1), json.dumps(s3), json.dumps(s4)) + note
        result = run_json_stage(prompt, schemas.STAGE5_SCHEMA, use_web_search=False)
    else:
        return
    _set_stage(job_id, stage, result)


def submit_review(job_id: str, feedback: str) -> dict:
    """Stage 06 + 07: reconcile human feedback, rerun affected modules in order,
    producing a revised strategic decision."""
    job = get_job(job_id)
    if job is None:
        raise ValueError("unknown job_id")

    full_report = {k: job["stages"].get(k) for k in STAGE_NAMES}
    reconciliation = run_json_stage(
        prompts.stage6_human_review_reconciliation(json.dumps(full_report), feedback),
        schemas.STAGE6_SCHEMA,
        use_web_search=False,
    )

    rerun_plan = [s for s in reconciliation.get("rerun_plan", []) if s in STAGE_NAMES]
    # ensure downstream stages are rerun too, in pipeline order, once any upstream stage changes
    if rerun_plan:
        earliest_idx = min(STAGE_NAMES.index(s) for s in rerun_plan)
        rerun_plan = STAGE_NAMES[earliest_idx:]
        rerun_plan = [s for s in rerun_plan if s != "business_inputs"]  # business inputs rarely needs rerun from review

    for stage in rerun_plan:
        _rerun_stage(job_id, stage, feedback)

    with _lock:
        _jobs[job_id]["review_history"].append({
            "feedback": feedback,
            "reconciliation": reconciliation,
            "rerun_stages": rerun_plan,
            "timestamp": time.time(),
        })
        _jobs[job_id]["status"] = "complete"
    _save_snapshot(job_id)
    return get_job(job_id)
