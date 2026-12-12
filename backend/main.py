import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

import re

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

import pipeline
from claude_client import ClaudeCLIError, check_cli_available
from export_docx import build_report_docx

app = FastAPI(title="Market Opportunity Intelligence")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"


class ResearchRequest(BaseModel):
    website: str
    business_context: str = ""
    objectives: str = ""
    geography: str = ""


class ReviewRequest(BaseModel):
    feedback: str


@app.get("/api/cli-status")
def cli_status():
    try:
        check_cli_available()
        return {"available": True}
    except ClaudeCLIError as exc:
        return {"available": False, "detail": str(exc)}


@app.post("/api/research")
def start_research(req: ResearchRequest):
    if not req.website.strip():
        raise HTTPException(400, "website is required")
    try:
        check_cli_available()
    except ClaudeCLIError as exc:
        raise HTTPException(503, str(exc))
    job_id = pipeline.start_pipeline(req.website, req.business_context, req.objectives, req.geography)
    return {"job_id": job_id}


@app.get("/api/research")
def list_research():
    return pipeline.list_jobs()


@app.get("/api/research/{job_id}")
def get_research(job_id: str):
    job = pipeline.get_job(job_id)
    if job is None:
        raise HTTPException(404, "job not found")
    return job


@app.get("/api/research/{job_id}/export.docx")
def export_research_docx(job_id: str):
    job = pipeline.get_job(job_id)
    if job is None:
        raise HTTPException(404, "job not found")
    if not job.get("stages", {}).get("strategic_decision"):
        raise HTTPException(409, "report is not finished yet")
    content = build_report_docx(job)
    company = (job["stages"].get("business_inputs") or {}).get("company_name") or job["website"]
    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", company).strip("_") or "report"
    filename = f"{safe_name}_market_opportunity_report.docx"
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/research/{job_id}/review")
def review_research(job_id: str, req: ReviewRequest):
    if pipeline.get_job(job_id) is None:
        raise HTTPException(404, "job not found")
    if not req.feedback.strip():
        raise HTTPException(400, "feedback is required")
    try:
        return pipeline.submit_review(job_id, req.feedback)
    except Exception as exc:
        raise HTTPException(500, str(exc))


class NoCacheStaticFiles(StaticFiles):
    def file_response(self, *args, **kwargs):
        response = super().file_response(*args, **kwargs)
        response.headers["Cache-Control"] = "no-cache"
        return response


# serve the static frontend (no-cache so edits always show up without a hard refresh)
app.mount("/static", NoCacheStaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def index():
    return FileResponse(FRONTEND_DIR / "index.html", headers={"Cache-Control": "no-cache"})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=int(os.environ.get("PORT", 8420)), reload=True)
