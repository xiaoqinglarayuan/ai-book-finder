from fastapi import FastAPI
from pydantic import BaseModel
from celery.result import AsyncResult

from celery_app import celery_app, search_books_task

app = FastAPI()


class SearchRequest(BaseModel):
    query: str


@app.post("/jobs")
def create_job(request: SearchRequest):
    task = search_books_task.delay(request.query)
    return {"job_id": task.id, "status": "queued"}


@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    result = AsyncResult(job_id, app=celery_app)
    return {
        "job_id": job_id,
        "staus": result.status,
        "result": result.result if result.ready() else None,
    }
