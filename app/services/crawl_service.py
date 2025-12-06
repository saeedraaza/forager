"""Crawl service handling re-crawl job logic."""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from app.schemas import (
    CrawlRequest,
    CrawlJobResponse,
    CrawlStatusResponse,
    JobStatus,
    CrawlPriority,
)
from app.repositories.job_repository import JobRepository
from app.tasks.crawl_tasks import queue_crawl_task


class DuplicateJobError(Exception):
    """Raised when a duplicate crawl job is requested."""
    pass


class CrawlService:
    """
    Service layer for crawl operations.
    
    Handles:
    - Job creation and validation
    - Priority queue management
    - Status retrieval
    - Celery task dispatching
    """

    # 1-hour SLA for high priority jobs
    HIGH_PRIORITY_SLA_HOURS = 1

    # Make DuplicateJobError accessible as class attribute
    DuplicateJobError = DuplicateJobError

    def __init__(self, job_repo: Optional[JobRepository] = None):
        """
        Initialize with repositories.
        
        In production, these would be injected via DI container.
        """
        self.job_repo = job_repo or JobRepository()

    async def create_crawl_job(self, request: CrawlRequest) -> CrawlJobResponse:
        """
        Create a new crawl job.
        
        Flow:
        1. Check for existing pending job for this URL
        2. Create job record in database
        3. Queue Celery task with appropriate priority
        4. Return job details with estimated completion
        """
        url_str = str(request.url)
        
        # Check for duplicate pending job
        existing_job = await self.job_repo.get_pending_job_by_url(url_str)
        if existing_job:
            raise DuplicateJobError(f"Pending job exists for URL: {url_str}")
        
        # Generate job ID
        job_id = self._generate_job_id()
        
        # Calculate estimated completion for high priority
        estimated_completion = None
        if request.priority == CrawlPriority.HIGH:
            estimated_completion = datetime.now(timezone.utc) + timedelta(
                hours=self.HIGH_PRIORITY_SLA_HOURS
            )
        
        # Create job record
        job_data = {
            "job_id": job_id,
            "url": url_str,
            "status": JobStatus.PENDING,
            "priority": request.priority,
            "callback_url": str(request.callback_url) if request.callback_url else None,
            "created_at": datetime.now(timezone.utc),
            "estimated_completion": estimated_completion,
        }
        
        await self.job_repo.create_job(job_data)
        
        # Queue Celery task
        await self._queue_task(job_id, url_str, request.priority)
        
        return CrawlJobResponse(
            job_id=job_id,
            url=url_str,
            status=JobStatus.PENDING,
            priority=request.priority,
            estimated_completion=estimated_completion,
            created_at=job_data["created_at"],
        )

    async def get_job_status(self, job_id: str) -> Optional[CrawlStatusResponse]:
        """
        Get the status of a crawl job.
        
        Returns None if job not found.
        """
        job = await self.job_repo.get_job(job_id)
        
        if not job:
            return None
        
        return CrawlStatusResponse(
            job_id=job["job_id"],
            url=job["url"],
            status=job["status"],
            priority=job["priority"],
            created_at=job["created_at"],
            started_at=job.get("started_at"),
            completed_at=job.get("completed_at"),
            result=job.get("result"),
        )

    async def update_job_status(
        self,
        job_id: str,
        status: JobStatus,
        result: Optional[dict] = None,
    ) -> None:
        """
        Update job status (called by workers).
        
        Used by Celery workers to update job progress.
        """
        update_data = {"status": status}
        
        if status == JobStatus.CRAWLING:
            update_data["started_at"] = datetime.now(timezone.utc)
        elif status in (JobStatus.COMPLETED, JobStatus.FAILED):
            update_data["completed_at"] = datetime.now(timezone.utc)
            if result:
                update_data["result"] = result
        
        await self.job_repo.update_job(job_id, update_data)

    def _generate_job_id(self) -> str:
        """Generate a unique job ID."""
        return f"job_{uuid.uuid4().hex[:12]}"

    async def _queue_task(
        self,
        job_id: str,
        url: str,
        priority: CrawlPriority,
    ) -> None:
        """
        Queue a Celery task for crawling.
        
        High priority jobs go to a dedicated queue
        to ensure 1-hour SLA.
        """
        # Determine queue based on priority
        queue_name = "crawl_priority" if priority == CrawlPriority.HIGH else "crawl_default"
        
        # Queue the task (mock implementation)
        await queue_crawl_task(
            job_id=job_id,
            url=url,
            queue=queue_name,
        )

