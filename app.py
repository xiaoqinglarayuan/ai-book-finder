from contextlib import asynccontextmanager
from http.client import HTTPException
from fastapi import FastAPI
from pydantic import BaseModel

from repository import JobRepository

from database import init_db, Job
from celery_app import search_books_task


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(lifespan=lifespan)

job_repo = JobRepository()


class SearchRequest(BaseModel):
    query: str


@app.post("/jobs")
async def create_job(request: SearchRequest):
    job = await job_repo.create(request.query)
    search_books_task.delay(job.id, request.query)

    return {"job_id": job.id, "status": "PENDING"}


@app.get("/jobs/{job_id}")
async def get_job(job_id: str):
    job = await job_repo.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "job_id": job.id,
        "query": job.query,
        "status": job.status,
        "result": job.result,
    }
