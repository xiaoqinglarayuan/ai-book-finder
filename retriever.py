import os
from openai import OpenAI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from config import Config

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def embed(query: str) -> list[float]:
    resp = client.embeddings.create(
        model="text-embedding-3-small",
        input=query,
    )
    return resp.data[0].embedding


async def retrieve_books(query: str, k: int = 3) -> list[dict]:
    query_vec = embed(query)
    vec_str = "[" + ",".join(map(str, query_vec)) + "]"

    engine = create_async_engine(Config.DATABASE_URL)
    async with engine.connect() as conn:
        result = await conn.execute(
            text(
                """
        SELECT title, description
        FROM books
        ORDER BY embedding <=> :qvec
        LIMIT :k
"""
            ),
            {"qvec": vec_str, "k": k},
        )
        rows = result.fetchall()
    await engine.dispose()

    return [{"title": r[0], "description": r[1]} for r in rows]
