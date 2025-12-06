"""Schemas for search endpoint."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator

from app.schemas.common import PaginationRequest, PaginationResponse


class SearchFilters(BaseModel):
    """Optional filters for search queries."""

    domain: Optional[str] = Field(
        default=None,
        description="Filter by domain (e.g., 'example.com')",
    )
    language: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=5,
        description="ISO 639-1 language code (e.g., 'en')",
    )
    crawled_after: Optional[datetime] = Field(
        default=None,
        description="Only include pages crawled after this timestamp",
    )


class SearchRequest(BaseModel):
    """Request body for POST /search."""

    query: str = Field(
        min_length=1,
        max_length=500,
        description="Search query text",
    )
    filters: Optional[SearchFilters] = Field(
        default=None,
        description="Optional search filters",
    )
    pagination: Optional[PaginationRequest] = Field(
        default_factory=PaginationRequest,
        description="Pagination options",
    )

    @field_validator("query")
    @classmethod
    def query_not_empty(cls, v: str) -> str:
        """Ensure query is not just whitespace."""
        if not v.strip():
            raise ValueError("Query cannot be empty or whitespace")
        return v.strip()


class SearchResult(BaseModel):
    """A single search result."""

    url: str = Field(description="URL of the page")
    title: str = Field(description="Page title")
    snippet: str = Field(description="Relevant text snippet")
    domain: str = Field(description="Domain of the page")
    language: Optional[str] = Field(
        default=None,
        description="Detected language",
    )
    crawled_at: datetime = Field(description="When the page was last crawled")
    relevance_score: float = Field(
        ge=0.0,
        le=1.0,
        description="Relevance score (0-1)",
    )


class SearchMeta(BaseModel):
    """Metadata about the search query execution."""

    query_time_ms: int = Field(description="Query execution time in milliseconds")
    cache_hit: bool = Field(description="Whether results came from cache")


class SearchResponse(BaseModel):
    """Response for POST /search."""

    results: list[SearchResult] = Field(description="List of search results")
    pagination: PaginationResponse = Field(description="Pagination info")
    meta: SearchMeta = Field(description="Query metadata")

