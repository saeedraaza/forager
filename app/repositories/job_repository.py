"""Job repository for PostgreSQL operations."""

from datetime import datetime, timezone
from typing import Any, Optional

from app.schemas import JobStatus


class JobRepository:
    """
    Repository for crawl job operations (PostgreSQL).
    
    In production, this would use SQLAlchemy with async support.
    This mock implementation uses an in-memory dict for demonstration.
    
    Scaling considerations:
    - Use connection pooling (asyncpg)
    - Implement read replicas for status queries
    - Index on job_id, url, status for fast lookups
    - Partition table by created_at for large datasets
    """

    # Mock in-memory storage (in production: PostgreSQL)
    _jobs: dict[str, dict] = {}

    def __init__(self, database_url: Optional[str] = None):
        """
        Initialize job repository.
        
        Args:
            database_url: PostgreSQL connection URL
        """
        self.database_url = database_url
        # In production:
        # self.engine = create_async_engine(database_url)
        # self.session_factory = async_sessionmaker(self.engine)

    async def create_job(self, job_data: dict[str, Any]) -> dict:
        """
        Create a new crawl job record.
        
        Args:
            job_data: Job data including job_id, url, status, priority, etc.
            
        Returns:
            Created job record
        """
        job_id = job_data["job_id"]
        self._jobs[job_id] = job_data
        return job_data
        
        # Production implementation:
        # async with self.session_factory() as session:
        #     job = CrawlJob(**job_data)
        #     session.add(job)
        #     await session.commit()
        #     return job.to_dict()

    async def get_job(self, job_id: str) -> Optional[dict]:
        """
        Get a job by ID.
        
        Args:
            job_id: Unique job identifier
            
        Returns:
            Job record or None if not found
        """
        return self._jobs.get(job_id)
        
        # Production implementation:
        # async with self.session_factory() as session:
        #     result = await session.execute(
        #         select(CrawlJob).where(CrawlJob.job_id == job_id)
        #     )
        #     job = result.scalar_one_or_none()
        #     return job.to_dict() if job else None

    async def get_pending_job_by_url(self, url: str) -> Optional[dict]:
        """
        Check if there's a pending job for the given URL.
        
        Args:
            url: URL to check
            
        Returns:
            Pending job record or None
        """
        for job in self._jobs.values():
            if job["url"] == url and job["status"] == JobStatus.PENDING:
                return job
        return None
        
        # Production implementation:
        # async with self.session_factory() as session:
        #     result = await session.execute(
        #         select(CrawlJob).where(
        #             CrawlJob.url == url,
        #             CrawlJob.status == JobStatus.PENDING
        #         )
        #     )
        #     job = result.scalar_one_or_none()
        #     return job.to_dict() if job else None

    async def update_job(self, job_id: str, update_data: dict[str, Any]) -> Optional[dict]:
        """
        Update a job record.
        
        Args:
            job_id: Job to update
            update_data: Fields to update
            
        Returns:
            Updated job record or None if not found
        """
        if job_id not in self._jobs:
            return None
        
        self._jobs[job_id].update(update_data)
        return self._jobs[job_id]
        
        # Production implementation:
        # async with self.session_factory() as session:
        #     result = await session.execute(
        #         update(CrawlJob)
        #         .where(CrawlJob.job_id == job_id)
        #         .values(**update_data)
        #         .returning(CrawlJob)
        #     )
        #     await session.commit()
        #     job = result.scalar_one_or_none()
        #     return job.to_dict() if job else None

    async def get_jobs_by_status(
        self,
        status: JobStatus,
        limit: int = 100,
    ) -> list[dict]:
        """
        Get jobs by status (used for monitoring/admin).
        
        Args:
            status: Job status to filter by
            limit: Max jobs to return
            
        Returns:
            List of job records
        """
        jobs = [
            job for job in self._jobs.values()
            if job["status"] == status
        ]
        return jobs[:limit]
        
        # Production implementation:
        # async with self.session_factory() as session:
        #     result = await session.execute(
        #         select(CrawlJob)
        #         .where(CrawlJob.status == status)
        #         .order_by(CrawlJob.created_at.desc())
        #         .limit(limit)
        #     )
        #     return [job.to_dict() for job in result.scalars()]

    async def get_stale_jobs(self, older_than: datetime) -> list[dict]:
        """
        Get jobs that have been pending too long (SLA monitoring).
        
        Args:
            older_than: Get jobs created before this time
            
        Returns:
            List of stale job records
        """
        stale_jobs = []
        for job in self._jobs.values():
            if (
                job["status"] == JobStatus.PENDING
                and job["created_at"] < older_than
            ):
                stale_jobs.append(job)
        return stale_jobs
        
        # Production implementation:
        # async with self.session_factory() as session:
        #     result = await session.execute(
        #         select(CrawlJob).where(
        #             CrawlJob.status == JobStatus.PENDING,
        #             CrawlJob.created_at < older_than
        #         )
        #     )
        #     return [job.to_dict() for job in result.scalars()]

