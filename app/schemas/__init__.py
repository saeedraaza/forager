"""Pydantic schemas for request/response validation."""

from app.schemas.common import (
    ErrorDetail,
    ErrorResponse,
    PaginationRequest,
    PaginationResponse,
)
from app.schemas.search import (
    SearchFilters,
    SearchRequest,
    SearchResult,
    SearchResponse,
    SearchMeta,
)
from app.schemas.crawl import (
    CrawlRequest,
    CrawlJobResponse,
    CrawlStatusResponse,
    CrawlResult,
    CrawlPriority,
    JobStatus,
)

__all__ = [
    # Common
    "ErrorDetail",
    "ErrorResponse",
    "PaginationRequest",
    "PaginationResponse",
    # Search
    "SearchFilters",
    "SearchRequest",
    "SearchResult",
    "SearchResponse",
    "SearchMeta",
    # Crawl
    "CrawlRequest",
    "CrawlJobResponse",
    "CrawlStatusResponse",
    "CrawlResult",
    "CrawlPriority",
    "JobStatus",
]
