import os
import asyncio
from celery import Celery
from groq import Groq
from dotenv import load_dotenv
from llm_provider import GroqProvider, FakeProvider

from repository import JobRepository
from retriever import retrieve_books
from asgiref.sync import async_to_sync
import time

load_dotenv()

celery_app = Celery(
    "ai_book_finder",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0",
)

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

job_repo = JobRepository()
llm = GroqProvider()


# """
# asyncio = Python 的异步编程库
# asyncio.run(异步函数) = 在同步代码里,运行异步代码并等它完成
# 你需要它,是因为 Celery 任务是同步的,但数据库操作是异步的,两者之间要搭个桥
# arq 不需要这个桥(它原生异步),但你用 Celery 所以需要
# """


@celery_app.task
def search_books_task(job_id: str, query: str, job_type: str = "simple"):
    start = time.time()
    error_type = None
    retry_count = 0  # default 0(simple/rag 不重试就是 0)
    input_tokens = output_tokens = 0

    try:
        if job_type == "simple":
            out = llm.recommend(query)
        elif job_type == "rag":
            books = async_to_sync(retrieve_books)(query, 3)
            context = "\n".join(f" - {b['title']}: {b['description']}" for b in books)
            prompt = (
                f"You are a book recommendation assistant...\n\n"
                f"Relevant books:\n{context}\n\nUser request: {query}\n\n"
                f"Recommend from these books and explain why."
            )
            out = llm.recommend(prompt)
        elif job_type == "agentic":
            books = async_to_sync(retrieve_books)(query, 3)
            book_titles = [b["title"] for b in books]
            context = "\n".join(f"- {b['title']}: {b['description']}" for b in books)

            max_retries = 2
            result_text = ""
            total_input = total_output = 0

            while retry_count <= max_retries:
                prompt = (
                    f"You are a book recommendation assistant. Recommend ONLY from these books (use exact titles):\n{context}\n\n"
                    f"User request: {query}\n\n"
                    f"Recommend and explain why."
                )
                out = llm.recommend(prompt)
                result_text = out["text"]
                total_input += out["input_tokens"]
                total_output += out["output_tokens"]

                grounded = any(title in result_text for title in book_titles)
                if grounded:
                    break
                retry_count += 1
            out = {
                "text": result_text,
                "input_tokens": total_input,
                "output_tokens": total_output,
            }

        else:
            out = {
                "text": f"Unknown job_type: {job_type}",
                "input_tokens": 0,
                "output_tokens": 0,
            }

        result_text = out["text"]
        input_tokens = out["input_tokens"]
        output_tokens = out["output_tokens"]

    except Exception as e:
        result_text = f"Error: {e}"
        error_type = type(e).__name__

    latency_ms = int((time.time() - start) * 1000)
    cost = (input_tokens * 0.59 + output_tokens * 0.79) / 1_000_000

    async_to_sync(job_repo.update_result)(
        job_id,
        result_text,
        latency_ms,
        input_tokens,
        output_tokens,
        cost,
        error_type,
        retry_count,
    )

    return result_text
