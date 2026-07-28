from database import async_session, Job
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession
from config import Config


class JobRepository:
    async def create(self, query: str, job_type: str = "simple") -> Job:
        async with async_session() as session:
            job = Job(query=query, job_type=job_type)
            session.add(job)
            await session.commit()
            await session.refresh(job)
            return job

    async def get(self, job_id: str) -> Job | None:
        async with async_session() as session:
            return await session.get(Job, job_id)

    # async def update_result(self, job_id: str, result_text: str) -> None:
    #     async with async_session() as session:
    #         job = await session.get(Job, job_id)
    #         if job:
    #             job.status = "SUCCESS"
    #             job.result = result_text
    #             session.add(job)
    #             await session.commit()

    async def update_result(
        self,
        job_id: str,
        result_text: str,
        latency_ms: int | None = None,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
        estimated_cost: float | None = None,
        error_type: str | None = None,
        retry_count=0,
    ) -> None:
        # 每次调用建一个新引擎,绑定当前 loop,用完就 dispose
        engine = create_async_engine(Config.DATABASE_URL)
        session_maker = async_sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )
        async with session_maker() as session:
            job = await session.get(Job, job_id)
            if job:
                job.status = "FAILED" if error_type else "SUCCESS"
                job.result = result_text
                job.latency_ms = latency_ms
                job.input_tokens = input_tokens
                job.output_tokens = output_tokens
                job.estimated_cost = estimated_cost
                job.error_type = error_type
                job.retry_count = retry_count
                session.add(job)
                await session.commit()

        await engine.dispose()
