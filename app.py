from contextlib import asynccontextmanager
from http.client import HTTPException
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlmodel import select

from database import init_db, async_session, Job
from celery_app import search_books_task


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(lifespan=lifespan)


class SearchRequest(BaseModel):
    query: str


@app.post("/jobs")
async def create_job(request: SearchRequest):
    async with async_session() as session:
        job = Job(query=request.query)
        session.add(job)
        await session.commit()
        await session.refresh(job)
        job_id = job.id
    search_books_task.delay(job_id, request.query)

    return {"job_id": job_id, "status": "PENDING"}


@app.get("/jobs/{job_id}")
async def get_job(job_id: str):
    async with async_session() as session:
        job = await session.get(Job, job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")
        return {
            "job_id": job.id,
            "query": job.query,
            "status": job.status,
            "result": job.result,
        }
