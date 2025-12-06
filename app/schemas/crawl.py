"""Schemas for crawl endpoints."""

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, HttpUrl, field_validator


class JobStatus(str, Enum):
    """Possible states of a crawl job."""

    PENDING = "pending"
    CRAWLING = "crawling"
    INDEXING = "indexing"
    COMPLETED = "completed"
    FAILED = "failed"


class CrawlPriority(str, Enum):
    """Priority levels for crawl jobs."""

    NORMAL = "normal"
    HIGH = "high"  # 1-hour SLA


class CrawlRequest(BaseModel):
    """Request body for POST /crawl/request."""

    url: HttpUrl = Field(description="URL to re-crawl")
    priority: CrawlPriority = Field(
        default=CrawlPriority.NORMAL,
        description="Job priority (high = 1-hour SLA)",
    )
    callback_url: Optional[HttpUrl] = Field(
        default=None,
        description="Webhook URL to notify on completion",
    )

    @field_validator("url")
    @classmethod
    def validate_url_scheme(cls, v: HttpUrl) -> HttpUrl:
        """Ensure URL uses HTTP or HTTPS."""
        if v.scheme not in ("http", "https"):
            raise ValueError("URL must use http or https scheme")
        return v


class CrawlJobResponse(BaseModel):
    """Response for POST /crawl/request."""

    job_id: str = Field(description="Unique job identifier")
    url: str = Field(description="URL being crawled")
    status: JobStatus = Field(description="Current job status")
    priority: CrawlPriority = Field(description="Job priority")
    estimated_completion: Optional[datetime] = Field(
        default=None,
        description="Estimated completion time (for high priority)",
    )
    created_at: datetime = Field(description="Job creation timestamp")


class CrawlResultSuccess(BaseModel):
    """Result details for successful crawl."""

    success: bool = True
    indexed: bool = Field(description="Whether page was indexed")
    page_title: Optional[str] = Field(
        default=None,
        description="Extracted page title",
    )
    content_length: Optional[int] = Field(
        default=None,
        description="Content length in bytes",
    )


class CrawlResultError(BaseModel):
    """Error details for failed crawl."""

    code: str = Field(description="Error code")
    message: str = Field(description="Error message")


class CrawlResultFailed(BaseModel):
    """Result details for failed crawl."""

    success: bool = False
    error: CrawlResultError = Field(description="Error information")


class CrawlResult(BaseModel):
    """Result of a crawl job (success or failure)."""

    success: bool = Field(description="Whether crawl succeeded")
    indexed: Optional[bool] = Field(
        default=None,
        description="Whether page was indexed (if success)",
    )
    page_title: Optional[str] = Field(
        default=None,
        description="Extracted page title (if success)",
    )
    content_length: Optional[int] = Field(
        default=None,
        description="Content length in bytes (if success)",
    )
    error: Optional[CrawlResultError] = Field(
        default=None,
        description="Error information (if failed)",
    )


class CrawlStatusResponse(BaseModel):
    """Response for GET /crawl/status/{job_id}."""

    job_id: str = Field(description="Unique job identifier")
    url: str = Field(description="URL being crawled")
    status: JobStatus = Field(description="Current job status")
    priority: CrawlPriority = Field(description="Job priority")
    created_at: datetime = Field(description="Job creation timestamp")
    started_at: Optional[datetime] = Field(
        default=None,
        description="When crawling started",
    )
    completed_at: Optional[datetime] = Field(
        default=None,
        description="When job completed",
    )
    result: Optional[CrawlResult] = Field(
        default=None,
        description="Result details (when completed or failed)",
    )

