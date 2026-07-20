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

    async def update_result(self, job_id: str, result_text: str) -> None:
        # 每次调用建一个新引擎,绑定当前 loop,用完就 dispose
        engine = create_async_engine(Config.DATABASE_URL)
        session_maker = async_sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )
        async with session_maker() as session:
            job = await session.get(Job, job_id)
            if job:
                job.status = "SUCCESS"
                job.result = result_text
                session.add(job)
                await session.commit()
        await engine.dispose()
