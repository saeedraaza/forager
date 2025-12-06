"""API route handlers."""

from fastapi import APIRouter

from app.api.routes import health, search, crawl

router = APIRouter()

# Include all route modules
router.include_router(health.router, tags=["Health"])
router.include_router(search.router, prefix="/search", tags=["Search"])
router.include_router(crawl.router, prefix="/crawl", tags=["Crawl"])

