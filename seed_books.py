import os
import asyncio
from openai import OpenAI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from dotenv import load_dotenv
from config import Config

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
BOOKS = [
    (
        "And Then There Were None",
        "Ten strangers are lured to an isolated island and killed one by one, a classic locked-room murder mystery by Agatha Christie.",
    ),
    (
        "Gone Girl",
        "A psychological thriller about a marriage gone dark, full of twists, deception, and unreliable narrators.",
    ),
    (
        "The Hobbit",
        "A cozy fantasy adventure following Bilbo Baggins on a quest to reclaim treasure from a dragon.",
    ),
    (
        "Sapiens",
        "A sweeping non-fiction history of humankind, from the cognitive revolution to modern capitalism.",
    ),
    (
        "The Martian",
        "A stranded astronaut uses science and ingenuity to survive alone on Mars, hard sci-fi with humor.",
    ),
]


def embed(text_to_embed: str) -> list[float]:
    resp = client.embeddings.create(model="text-embedding-3-small", input=text_to_embed)
    return resp.data[0].embedding


async def seed():
    engine = create_async_engine(Config.DATABASE_URL)
    async with engine.begin() as conn:
        await conn.execute(
            text(
                """
CREATE TABLE IF NOT EXISTS books(
id SERIAL PRIMARY KEY,
title TEXT NOT NULL,
description TEXT NOT NULL,
embedding vector(1536));
"""
            )
        )

        await conn.execute(text("DELETE FROM books"))

        for title, description in BOOKS:
            vec = embed(description)
            vec_str = "[" + ",".join(map(str, vec)) + "]"
            await conn.execute(
                text(
                    "INSERT INTO books (title, description, embedding) VALUES (:t, :d, :e)"
                ),
                {"t": title, "d": description, "e": vec_str},
            )
            print(f"inserted:{title}")
    await engine.dispose()
    print("Done seeding books.")


if __name__ == "__main__":
    asyncio.run(seed())
