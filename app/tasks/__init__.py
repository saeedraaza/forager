"""Celery tasks for async processing."""

from app.tasks.crawl_tasks import queue_crawl_task

__all__ = ["queue_crawl_task"]

