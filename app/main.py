"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as api_router
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.error_handler import setup_exception_handlers, register_api_error_handler

app = FastAPI(
    title="Scalable Search Engine API",
    description="Web-scale search engine for crawling and querying billions of pages",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Setup exception handlers
setup_exception_handlers(app)
register_api_error_handler(app)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting middleware (100 requests/minute per API key)
app.add_middleware(RateLimitMiddleware, requests_per_minute=100)

# Include API routes with /api/v1 prefix
app.include_router(api_router, prefix="/api/v1")
