import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

import pipeline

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


@app.post("/api/research")
def start_research(req: ResearchRequest):
    if not req.website.strip():
        raise HTTPException(400, "website is required")
    job_id = pipeline.start_pipeline(req.website, req.business_context, req.objectives, req.geography)
    return {"job_id": job_id}


@app.get("/api/research/{job_id}")
def get_research(job_id: str):
    job = pipeline.get_job(job_id)
    if job is None:
        raise HTTPException(404, "job not found")
    return job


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


# serve the static frontend
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def index():
    return FileResponse(FRONTEND_DIR / "index.html")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=int(os.environ.get("PORT", 8420)), reload=True)
