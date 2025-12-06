"""Celery worker configuration."""

from celery import Celery

# Create Celery app
celery_app = Celery(
    "search_engine",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0",
)

# Celery configuration
celery_app.conf.update(
    # Task settings
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    
    # Task execution settings
    task_acks_late=True,  # Acknowledge after task completes (reliability)
    task_reject_on_worker_lost=True,
    
    # Worker settings
    worker_prefetch_multiplier=1,  # One task at a time per worker
    worker_concurrency=4,  # 4 concurrent tasks per worker process
    
    # Task routing - separate queues for different priorities
    task_routes={
        "app.tasks.crawl_tasks.crawl_page": {"queue": "crawl_default"},
        "app.tasks.crawl_tasks.crawl_page_priority": {"queue": "crawl_priority"},
        "app.tasks.crawl_tasks.index_page": {"queue": "index"},
    },
    
    # Queue definitions
    task_queues={
        "crawl_default": {
            "exchange": "crawl",
            "routing_key": "crawl.default",
        },
        "crawl_priority": {
            "exchange": "crawl",
            "routing_key": "crawl.priority",
        },
        "index": {
            "exchange": "index",
            "routing_key": "index.default",
        },
    },
    
    # Retry settings
    task_annotations={
        "*": {
            "rate_limit": "100/s",  # Global rate limit
            "max_retries": 3,
            "default_retry_delay": 60,
        }
    },
    
    # Result expiration
    result_expires=3600,  # Results expire after 1 hour
)

# Auto-discover tasks
celery_app.autodiscover_tasks(["app.tasks"])

