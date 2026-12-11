# Market Opportunity Intelligence

A local web app that takes a website and runs a 7-stage strategic
market-opportunity assessment: business profiling, research (industry,
market sizing, demand, customer, competition, trends, gaps, commercial,
risk), opportunity synthesis with scored hypotheses, critical decision
gates, a GO / VALIDATE / HOLD / NO-GO strategic decision, a human review
loop, and rerun-affected-modules continuous improvement.

It runs on your own **Claude subscription** (Pro/Max) via the local Claude
Code CLI, rather than a separate pay-per-token API key — no Anthropic
Console billing required.

## Setup

1. Install the native Claude Code CLI (no Node.js needed):
   ```bash
   curl -fsSL https://claude.ai/install.sh | bash
   ```
2. Authenticate it once, interactively, with your Claude subscription:
   ```bash
   claude
   ```
   Follow the login prompt, then exit (Ctrl+C or `/exit`). This app shells
   out to this same CLI non-interactively, so it reuses that login.
3. Install Python dependencies:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
4. (Optional) Copy `.env.example` to `.env` to override the model, CLI path,
   or port:
   ```bash
   cp .env.example .env
   ```
5. Run it:
   ```bash
   cd backend
   python3 main.py
   ```
   Then open http://127.0.0.1:8420

If the CLI isn't installed or isn't logged in, `/api/research` returns a
503 with instructions rather than hanging.

## How it works

- **01 Business & Research Inputs** — Claude researches the website itself
  and fills in business context, product, geography and objectives (using
  whatever you supplied, inferring the rest).
- **02 Research Planning & Evidence Collection** — Claude uses its WebSearch
  tool (the only tool this app allows, via `--allowedTools`) to gather
  evidence across nine areas, citing a source URL per finding.
- **03 Opportunity Synthesis Engine** — generates 3-6 opportunity
  hypotheses, each scored for commercial attractiveness and evidence
  confidence, with a genuine counter-thesis.
- **04 Critical Decision Gates** — scores each opportunity 1-5 on
  feasibility, demand validation, risk, and organisational fit.
- **05 Strategic Decision** — issues GO / VALIDATE / HOLD / NO-GO per
  opportunity with justification.
- **06 Human Review & Validation** — you challenge a finding or hypothesis
  in plain English in the UI.
- **07 Continuous Improvement Loop** — your feedback is reconciled, the
  affected modules (and everything downstream of them) are automatically
  rerun, producing a revised decision.

Each run is saved as JSON under `reports/<job_id>.json` so nothing is lost
between restarts of the backend (in-memory job state is rebuilt from these on
read, but a server restart does clear in-flight jobs — finished reports stay
on disk).

## Notes / next steps

- This is a local-only MVP: job state lives in memory (snapshotted to
  `reports/*.json`), there's no auth, and it's single-user. Fine for running
  on your machine; would need a database, job queue, and auth before it's a
  multi-user website.
- Usage is bound by your Claude subscription's rate limits, not a per-token
  bill — a full pipeline run makes 5+ sequential `claude` calls, some with
  several WebSearch turns, so expect it to take a few minutes and to count
  meaningfully against your usage window.
- Each stage runs as a one-shot, non-interactive `claude -p` call: no file
  edits, no Bash, only `WebSearch` where a stage needs it (`--permission-mode
  dontAsk` denies everything not explicitly allowed), and structured output
  via `--json-schema` (see `backend/schemas.py`) instead of hoping the model
  formats JSON correctly.
- To move this to a real website later: swap the in-memory job store for a
  database-backed queue (e.g. Postgres + a task runner), add auth, and the
  frontend/backend split already here carries over directly. Note that the
  CLI-based approach is inherently single-user/local (it rides your personal
  subscription login) — a multi-user website would need to switch back to a
  real Anthropic API key per the Option A path.
