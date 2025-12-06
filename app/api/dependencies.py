"""FastAPI dependency injection for services and auth."""

from fastapi import Header, HTTPException, status

from app.services.search_service import SearchService
from app.services.crawl_service import CrawlService


async def get_api_key(x_api_key: str = Header(..., alias="X-API-Key")) -> str:
    """
    Validate API key from request header.
    
    In production, this would validate against a database or cache.
    For this demo, we accept any non-empty key.
    """
    if not x_api_key or len(x_api_key) < 8:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "Invalid or missing API key"},
        )
    return x_api_key


async def get_search_service() -> SearchService:
    """
    Dependency injection for SearchService.
    
    In production, this would manage connection pooling
    and service lifecycle.
    """
    return SearchService()


async def get_crawl_service() -> CrawlService:
    """
    Dependency injection for CrawlService.
    
    In production, this would manage connection pooling
    and service lifecycle.
    """
    return CrawlService()

