"""Search endpoint for querying indexed pages."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas import SearchRequest, SearchResponse, ErrorResponse
from app.services.search_service import SearchService
from app.api.dependencies import get_search_service, get_api_key

router = APIRouter()


@router.post(
    "",
    response_model=SearchResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
    summary="Search indexed pages",
    description="Search for web pages in the index. Supports filtering by domain, language, and crawl date.",
)
async def search_pages(
    request: SearchRequest,
    api_key: str = Depends(get_api_key),
    search_service: SearchService = Depends(get_search_service),
) -> SearchResponse:
    """
    Search for indexed web pages.
    
    - **query**: Search query text (required, max 500 chars)
    - **filters**: Optional filters (domain, language, crawled_after)
    - **pagination**: Cursor-based pagination options
    
    Returns paginated search results with relevance scores.
    """
    try:
        return await search_service.search(request)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_REQUEST", "message": str(e)},
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "INTERNAL_ERROR", "message": "An unexpected error occurred"},
        )

