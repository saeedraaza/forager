"""Celery tasks for crawling and indexing."""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional

from celery import shared_task
from celery.exceptions import MaxRetriesExceededError

from app.schemas import JobStatus

logger = logging.getLogger(__name__)


async def queue_crawl_task(job_id: str, url: str, queue: str) -> None:
    """
    Queue a crawl task to Celery.
    
    This is called by the CrawlService to dispatch async crawl jobs.
    
    Args:
        job_id: Unique job identifier
        url: URL to crawl
        queue: Queue name (crawl_default or crawl_priority)
    """
    # In production, this would call Celery's delay/apply_async
    # For demo, we just log the action
    logger.info(f"Queuing crawl task: job_id={job_id}, url={url}, queue={queue}")
    
    # Production implementation:
    # if queue == "crawl_priority":
    #     crawl_page_priority.apply_async(
    #         args=[job_id, url],
    #         queue="crawl_priority",
    #     )
    # else:
    #     crawl_page.apply_async(
    #         args=[job_id, url],
    #         queue="crawl_default",
    #     )


@shared_task(
    bind=True,
    name="app.tasks.crawl_tasks.crawl_page",
    max_retries=3,
    default_retry_delay=60,
)
def crawl_page(self, job_id: str, url: str) -> dict:
    """
    Crawl a web page (standard priority).
    
    Flow:
    1. Update job status to CRAWLING
    2. Fetch the page content
    3. Extract text and metadata
    4. Store raw content
    5. Queue indexing task
    6. Update job status to INDEXING
    
    Args:
        job_id: Unique job identifier
        url: URL to crawl
        
    Returns:
        Dict with crawl results
    """
    logger.info(f"Starting crawl: job_id={job_id}, url={url}")
    
    try:
        # Update status to CRAWLING
        _update_job_status(job_id, JobStatus.CRAWLING)
        
        # Fetch page (mock implementation)
        page_content = _fetch_page(url)
        
        # Extract content
        extracted = _extract_content(page_content)
        
        # Store raw content (mock)
        _store_raw_content(job_id, page_content)
        
        # Queue indexing task
        index_page.delay(job_id, url, extracted)
        
        # Update status to INDEXING
        _update_job_status(job_id, JobStatus.INDEXING)
        
        return {
            "job_id": job_id,
            "url": url,
            "status": "crawled",
            "content_length": len(page_content),
        }
        
    except Exception as e:
        logger.error(f"Crawl failed: job_id={job_id}, error={e}")
        
        try:
            # Retry with exponential backoff
            self.retry(exc=e, countdown=60 * (2 ** self.request.retries))
        except MaxRetriesExceededError:
            # Mark job as failed after max retries
            _update_job_status(
                job_id,
                JobStatus.FAILED,
                result={
                    "success": False,
                    "error": {"code": "FETCH_ERROR", "message": str(e)},
                },
            )
            raise


@shared_task(
    bind=True,
    name="app.tasks.crawl_tasks.crawl_page_priority",
    max_retries=3,
    default_retry_delay=30,  # Faster retries for priority jobs
)
def crawl_page_priority(self, job_id: str, url: str) -> dict:
    """
    Crawl a web page (high priority - 1-hour SLA).
    
    Same as crawl_page but with:
    - Faster retry delays
    - Dedicated worker queue
    - Higher monitoring priority
    """
    logger.info(f"Starting PRIORITY crawl: job_id={job_id}, url={url}")
    
    # Same logic as crawl_page, but runs on priority queue
    return crawl_page(self, job_id, url)


@shared_task(
    bind=True,
    name="app.tasks.crawl_tasks.index_page",
    max_retries=3,
    default_retry_delay=30,
)
def index_page(self, job_id: str, url: str, extracted_content: dict) -> dict:
    """
    Index a crawled page into OpenSearch.
    
    Flow:
    1. Tokenize content
    2. Build document for indexing
    3. Update OpenSearch index
    4. Update job status to COMPLETED
    
    Args:
        job_id: Unique job identifier
        url: Page URL
        extracted_content: Extracted text and metadata
        
    Returns:
        Dict with indexing results
    """
    logger.info(f"Starting indexing: job_id={job_id}, url={url}")
    
    try:
        # Tokenize content (mock)
        tokens = _tokenize_content(extracted_content["text"])
        
        # Build index document
        document = {
            "url": url,
            "title": extracted_content.get("title", ""),
            "content": extracted_content["text"],
            "tokens": tokens,
            "domain": _extract_domain(url),
            "language": extracted_content.get("language", "en"),
            "crawled_at": datetime.now(timezone.utc).isoformat(),
        }
        
        # Index to OpenSearch (mock)
        _index_document(document)
        
        # Update job status to COMPLETED
        _update_job_status(
            job_id,
            JobStatus.COMPLETED,
            result={
                "success": True,
                "indexed": True,
                "page_title": document["title"],
                "content_length": len(extracted_content["text"]),
            },
        )
        
        logger.info(f"Indexing complete: job_id={job_id}")
        
        return {
            "job_id": job_id,
            "url": url,
            "status": "indexed",
        }
        
    except Exception as e:
        logger.error(f"Indexing failed: job_id={job_id}, error={e}")
        
        try:
            self.retry(exc=e, countdown=30 * (2 ** self.request.retries))
        except MaxRetriesExceededError:
            _update_job_status(
                job_id,
                JobStatus.FAILED,
                result={
                    "success": False,
                    "error": {"code": "INDEX_ERROR", "message": str(e)},
                },
            )
            raise


# --- Helper functions (mock implementations) ---

def _update_job_status(
    job_id: str,
    status: JobStatus,
    result: Optional[dict] = None,
) -> None:
    """Update job status in database (mock)."""
    logger.info(f"Updating job status: job_id={job_id}, status={status}")
    # In production: call JobRepository.update_job()


def _fetch_page(url: str) -> str:
    """Fetch page content (mock)."""
    # In production: use httpx with proper headers, timeout, robots.txt check
    return f"<html><head><title>Sample Page</title></head><body>Content for {url}</body></html>"


def _extract_content(html: str) -> dict:
    """Extract text and metadata from HTML (mock)."""
    # In production: use BeautifulSoup or lxml for proper extraction
    return {
        "title": "Sample Page",
        "text": "This is the extracted text content from the page.",
        "language": "en",
    }


def _store_raw_content(job_id: str, content: str) -> None:
    """Store raw HTML to S3 (mock)."""
    # In production: upload to S3 bucket
    logger.info(f"Storing raw content for job_id={job_id}")


def _tokenize_content(text: str) -> list[str]:
    """Tokenize text for indexing (mock)."""
    # In production: use proper NLP tokenizer
    return text.lower().split()


def _extract_domain(url: str) -> str:
    """Extract domain from URL."""
    from urllib.parse import urlparse
    return urlparse(url).netloc


def _index_document(document: dict) -> None:
    """Index document to OpenSearch (mock)."""
    # In production: call OpenSearch client
    logger.info(f"Indexing document: url={document['url']}")

