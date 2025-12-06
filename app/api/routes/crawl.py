"""Crawl endpoints for requesting and checking re-crawl jobs."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas import (
    CrawlRequest,
    CrawlJobResponse,
    CrawlStatusResponse,
    ErrorResponse,
)
from app.services.crawl_service import CrawlService
from app.api.dependencies import get_crawl_service, get_api_key

router = APIRouter()


@router.post(
    "/request",
    response_model=CrawlJobResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid URL"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        409: {"model": ErrorResponse, "description": "Duplicate crawl request"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
    summary="Request page re-crawl",
    description="Submit a URL for re-crawling. High priority jobs have a 1-hour SLA.",
)
async def request_crawl(
    request: CrawlRequest,
    api_key: str = Depends(get_api_key),
    crawl_service: CrawlService = Depends(get_crawl_service),
) -> CrawlJobResponse:
    """
    Request a page to be re-crawled.
    
    - **url**: URL to re-crawl (required, must be http/https)
    - **priority**: 'high' for 1-hour SLA, 'normal' for standard queue
    - **callback_url**: Optional webhook URL for completion notification
    
    Returns job ID and estimated completion time.
    """
    try:
        return await crawl_service.create_crawl_job(request)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_URL", "message": str(e)},
        )
    except crawl_service.DuplicateJobError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "CONFLICT",
                "message": "A crawl job for this URL is already pending",
            },
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "INTERNAL_ERROR", "message": "An unexpected error occurred"},
        )


@router.get(
    "/status/{job_id}",
    response_model=CrawlStatusResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        404: {"model": ErrorResponse, "description": "Job not found"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
    summary="Get crawl job status",
    description="Check the status of a crawl job by its ID.",
)
async def get_crawl_status(
    job_id: str,
    api_key: str = Depends(get_api_key),
    crawl_service: CrawlService = Depends(get_crawl_service),
) -> CrawlStatusResponse:
    """
    Get the status of a crawl job.
    
    - **job_id**: The job ID returned from /crawl/request
    
    Returns current status, timestamps, and result (if completed).
    """
    job = await crawl_service.get_job_status(job_id)
    
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": f"Job {job_id} not found"},
        )
    
    return job

