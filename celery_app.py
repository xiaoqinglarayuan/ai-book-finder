import os
import asyncio
from celery import Celery
from groq import Groq
from dotenv import load_dotenv

from repository import JobRepository

load_dotenv()

celery_app = Celery(
    "ai_book_finder",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0",
)

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

job_repo = JobRepository()


@celery_app.task
def search_books_task(job_id: str, query: str):
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": "你是一个图书推荐助手。根据用户的描述,推荐3本书,每本给出书名、作者和一句话推荐理由。",
            },
            {"role": "user", "content": query},
        ],
        temperature=0.3,
    )

    result_text = response.choices[0].message.content

    asyncio.run(job_repo.update_result(job_id, result_text))
    return result_text
