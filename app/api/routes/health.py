"""Health check endpoint."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health_check() -> dict:
    """
    Health check endpoint for load balancers.
    
    Returns service status for ALB health checks.
    """
    return {
        "status": "healthy",
        "service": "search-engine-api",
    }

