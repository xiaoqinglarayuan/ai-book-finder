from sqlmodel import SQLModel, Field
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession
from datetime import datetime

import uuid

from config import Config


class Job(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    query: str
    job_type: str = Field(default="simple")
    status: str = Field(default="PENDING")
    result: str | None = Field(default=None)

    latency_ms: int | None = Field(default=None)
    input_tokens: int | None = Field(default=None)
    output_tokens: int | None = Field(default=None)
    estimated_cost: int | None = Field(default=None)
    error_type: int | None = Field(default=None)

    retry_count: int | None = Field(default=0)

    created_at: datetime = Field(default_factory=datetime.now)


async_engine = create_async_engine(url=Config.DATABASE_URL, echo=True)


async def init_db():
    async with async_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)


async_session = async_sessionmaker(
    bind=async_engine, class_=AsyncSession, expire_on_commit=False
)
