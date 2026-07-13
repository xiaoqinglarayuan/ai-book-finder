from database import async_session, Job


class JobRepository:
    async def create(self, query: str) -> Job:
        async with async_session() as session:
            job = Job(query=query)
            session.add(job)
            await session.commit()
            await session.refresh(job)
            return job

    async def get(self, job_id: str) -> Job | None:
        async with async_session() as session:
            return await session.get(Job, job_id)

    async def update_result(self, job_id: str, result_text: str) -> None:
        async with async_session() as session:
            job = await session.get(Job, job_id)
            if job:
                job.status = "SUCCESS"
                job.result = result_text
                session.add(job)
                await session.commit()
