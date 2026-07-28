from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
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
    job_type: str = "simple"  # ← 新增,默认 simple(向后兼容)


@app.post("/jobs")
async def create_job(request: SearchRequest):
    job = await job_repo.create(request.query, request.job_type)
    search_books_task.delay(job.id, request.query, request.job_type)

    return {"job_id": job.id, "status": "PENDING"}


@app.get("/jobs/{job_id}")
async def get_job(job_id: str):
    job = await job_repo.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "job_id": job.id,
        "query": job.query,
        "job_type": job.job_type,
        "status": job.status,
        "result": job.result,
        "latency_ms": job.latency_ms,
        "input_tokens": job.input_tokens,
        "output_tokens": job.output_tokens,
        "estimated_cost": job.estimated_cost,
        "error_type": job.error_type,
        "retry_count": job.retry_count,
    }
