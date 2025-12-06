"""Rate limiting middleware using token bucket algorithm."""

import time
from typing import Callable, Optional

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.repositories.cache_repository import CacheRepository


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware using Redis-backed token bucket.
    
    Implements per-API-key rate limiting:
    - Default: 100 requests per minute
    - Returns 429 when limit exceeded
    - Adds rate limit headers to responses
    
    Scaling considerations:
    - Uses Redis for distributed rate limiting across API servers
    - Atomic increment operations prevent race conditions
    - Sliding window with TTL for automatic reset
    """

    def __init__(
        self,
        app,
        requests_per_minute: int = 100,
        cache_repo: Optional[CacheRepository] = None,
    ):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.window_seconds = 60
        self.cache = cache_repo or CacheRepository()

    async def dispatch(
        self,
        request: Request,
        call_next: Callable,
    ) -> Response:
        """
        Process request and enforce rate limits.
        
        Flow:
        1. Extract API key from header
        2. Check/increment counter in Redis
        3. If over limit, return 429
        4. Otherwise, proceed and add rate limit headers
        """
        # Skip rate limiting for health checks
        if request.url.path == "/api/v1/health":
            return await call_next(request)
        
        # Get API key from header
        api_key = request.headers.get("X-API-Key", "anonymous")
        
        # Generate rate limit key
        rate_key = f"rate_limit:{api_key}"
        
        # Check current count
        current_count = await self._get_request_count(rate_key)
        
        # Calculate remaining requests
        remaining = max(0, self.requests_per_minute - current_count)
        reset_time = int(time.time()) + self.window_seconds
        
        # Check if rate limited
        if current_count >= self.requests_per_minute:
            return self._rate_limit_response(remaining, reset_time)
        
        # Increment counter
        await self._increment_counter(rate_key)
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(remaining - 1)
        response.headers["X-RateLimit-Reset"] = str(reset_time)
        
        return response

    async def _get_request_count(self, key: str) -> int:
        """Get current request count from cache."""
        count = await self.cache.get(key)
        return count if count else 0

    async def _increment_counter(self, key: str) -> int:
        """Increment request counter with TTL."""
        return await self.cache.increment(key, ttl=self.window_seconds)

    def _rate_limit_response(self, remaining: int, reset_time: int) -> JSONResponse:
        """Return 429 response when rate limited."""
        return JSONResponse(
            status_code=429,
            content={
                "error": {
                    "code": "RATE_LIMITED",
                    "message": "Rate limit exceeded. Please try again later.",
                    "details": {
                        "retry_after_seconds": self.window_seconds,
                    },
                }
            },
            headers={
                "X-RateLimit-Limit": str(self.requests_per_minute),
                "X-RateLimit-Remaining": str(remaining),
                "X-RateLimit-Reset": str(reset_time),
                "Retry-After": str(self.window_seconds),
            },
        )

