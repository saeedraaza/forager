"""Search service handling search query logic."""

import hashlib
import time
from typing import Optional

from app.schemas import (
    SearchRequest,
    SearchResponse,
    SearchResult,
    SearchMeta,
    PaginationResponse,
)
from app.repositories.search_repository import SearchRepository
from app.repositories.cache_repository import CacheRepository


class SearchService:
    """
    Service layer for search operations.
    
    Handles:
    - Query validation and normalization
    - Cache lookup and population
    - Search execution via repository
    - Result formatting
    """

    CACHE_TTL_SECONDS = 300  # 5 minutes

    def __init__(
        self,
        search_repo: Optional[SearchRepository] = None,
        cache_repo: Optional[CacheRepository] = None,
    ):
        """
        Initialize with repositories.
        
        In production, these would be injected via DI container.
        """
        self.search_repo = search_repo or SearchRepository()
        self.cache_repo = cache_repo or CacheRepository()

    async def search(self, request: SearchRequest) -> SearchResponse:
        """
        Execute a search query.
        
        Flow:
        1. Generate cache key from query + filters
        2. Check cache for existing results
        3. If cache miss, query OpenSearch
        4. Cache results with TTL
        5. Return formatted response
        """
        start_time = time.time()
        
        # Generate cache key
        cache_key = self._generate_cache_key(request)
        
        # Try cache first
        cached_results = await self.cache_repo.get(cache_key)
        if cached_results:
            return self._format_response(
                results=cached_results["results"],
                pagination=cached_results["pagination"],
                query_time_ms=int((time.time() - start_time) * 1000),
                cache_hit=True,
            )
        
        # Cache miss - query search index
        results, total_estimate = await self.search_repo.search(
            query=request.query,
            filters=request.filters,
            cursor=request.pagination.cursor if request.pagination else None,
            limit=request.pagination.limit if request.pagination else 20,
        )
        
        # Build pagination response
        pagination = self._build_pagination(
            results=results,
            limit=request.pagination.limit if request.pagination else 20,
            total_estimate=total_estimate,
        )
        
        # Cache results
        await self.cache_repo.set(
            key=cache_key,
            value={"results": results, "pagination": pagination.model_dump()},
            ttl=self.CACHE_TTL_SECONDS,
        )
        
        query_time_ms = int((time.time() - start_time) * 1000)
        
        return self._format_response(
            results=results,
            pagination=pagination.model_dump(),
            query_time_ms=query_time_ms,
            cache_hit=False,
        )

    def _generate_cache_key(self, request: SearchRequest) -> str:
        """Generate a unique cache key for the search request."""
        key_parts = [
            request.query,
            str(request.filters.model_dump() if request.filters else {}),
            str(request.pagination.cursor if request.pagination else ""),
            str(request.pagination.limit if request.pagination else 20),
        ]
        key_string = "|".join(key_parts)
        return f"search:{hashlib.sha256(key_string.encode()).hexdigest()[:16]}"

    def _build_pagination(
        self,
        results: list[SearchResult],
        limit: int,
        total_estimate: int,
    ) -> PaginationResponse:
        """Build pagination response from results."""
        has_more = len(results) == limit
        
        # Generate cursor for next page (simplified)
        next_cursor = None
        if has_more and results:
            # In production, this would encode the last result's sort values
            next_cursor = f"cursor_{len(results)}"
        
        return PaginationResponse(
            cursor=next_cursor,
            has_more=has_more,
            total_estimate=total_estimate,
        )

    def _format_response(
        self,
        results: list,
        pagination: dict,
        query_time_ms: int,
        cache_hit: bool,
    ) -> SearchResponse:
        """Format the final search response."""
        # Convert dict results to SearchResult models if needed
        formatted_results = [
            SearchResult(**r) if isinstance(r, dict) else r
            for r in results
        ]
        
        return SearchResponse(
            results=formatted_results,
            pagination=PaginationResponse(**pagination),
            meta=SearchMeta(
                query_time_ms=query_time_ms,
                cache_hit=cache_hit,
            ),
        )

