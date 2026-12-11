# Market Opportunity Intelligence

A local web app, powered by the Claude API, that takes a website and runs a
7-stage strategic market-opportunity assessment: business profiling, research
(industry, market sizing, demand, customer, competition, trends, gaps,
commercial, risk), opportunity synthesis with scored hypotheses, critical
decision gates, a GO / VALIDATE / HOLD / NO-GO strategic decision, a human
review loop, and rerun-affected-modules continuous improvement.

## Setup

1. Get an Anthropic API key at [console.anthropic.com](https://console.anthropic.com),
   and ask your organization admin to enable the **web search tool** for your
   API key/workspace in the Console (Settings → Web search) — the research
   stages won't find live evidence without it.
2. Install dependencies:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and paste in your key:
   ```bash
   cp .env.example .env
   ```
4. Run it:
   ```bash
   cd backend
   python3 main.py
   ```
   Then open http://127.0.0.1:8420

## How it works

- **01 Business & Research Inputs** — Claude researches the website itself
  and fills in business context, product, geography and objectives (using
  whatever you supplied, inferring the rest).
- **02 Research Planning & Evidence Collection** — Claude uses the web
  search tool to gather evidence across nine areas, citing a source URL per
  finding.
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
- Web search billing goes through your Anthropic account per search — check
  pricing in the Console before running many reports.
- To move this to a real website later: swap the in-memory job store for a
  database-backed queue (e.g. Postgres + a task runner), add auth, and the
  frontend/backend split already here carries over directly.
