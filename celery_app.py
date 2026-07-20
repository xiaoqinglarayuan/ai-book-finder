import os
import asyncio
from celery import Celery
from groq import Groq
from dotenv import load_dotenv
from llm_provider import GroqProvider, FakeProvider

from repository import JobRepository

load_dotenv()

celery_app = Celery(
    "ai_book_finder",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0",
)

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

job_repo = JobRepository()
llm = GroqProvider()


"""
asyncio = Python 的异步编程库
asyncio.run(异步函数) = 在同步代码里,运行异步代码并等它完成
你需要它,是因为 Celery 任务是同步的,但数据库操作是异步的,两者之间要搭个桥
arq 不需要这个桥(它原生异步),但你用 Celery 所以需要
"""


@celery_app.task
def search_books_task(job_id: str, query: str, job_type: str = "simple"):
    if job_type == "simple":
        result_text = llm.recommend(query)
    elif job_type == "rag":
        result_text = f"[RAG placeholder] would run Self-RAG on: {query}"
    else:
        result_text = f"Unknown job_type: {job_type}"

    asyncio.run(job_repo.update_result(job_id, result_text))
    return result_text
