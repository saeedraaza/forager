"""Common schemas shared across endpoints."""

from typing import Any, Optional
from pydantic import BaseModel, Field


class PaginationRequest(BaseModel):
    """Pagination parameters for requests."""

    cursor: Optional[str] = Field(
        default=None,
        description="Cursor for next page (null for first page)",
    )
    limit: int = Field(
        default=20,
        ge=1,
        le=100,
        description="Results per page (max 100)",
    )


class PaginationResponse(BaseModel):
    """Pagination info in responses."""

    cursor: Optional[str] = Field(
        default=None,
        description="Cursor for next page (null if no more results)",
    )
    has_more: bool = Field(
        description="Whether more results are available",
    )
    total_estimate: Optional[int] = Field(
        default=None,
        description="Estimated total results (may not be exact)",
    )


class ErrorDetail(BaseModel):
    """Detailed error information."""

    code: str = Field(description="Machine-readable error code")
    message: str = Field(description="Human-readable error message")
    details: Optional[dict[str, Any]] = Field(
        default=None,
        description="Additional error context",
    )


class ErrorResponse(BaseModel):
    """Standard error response format."""

    error: ErrorDetail

