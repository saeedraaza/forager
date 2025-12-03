# Scalable Search Engine System

A web-scale search engine API that handles billions of crawls and queries.

## Tech Stack

- **API**: FastAPI + Python 3.11
- **Search**: Elasticsearch
- **Queue**: Celery + Redis
- **Database**: PostgreSQL
- **Cache**: Redis
- **Monitoring**: Datadog

## Quick Start

```bash
# Setup
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run API
uvicorn app.main:app --reload

# Run worker (separate terminal)
celery -A app.worker worker --loglevel=info
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/search` | Search indexed pages |
| POST | `/api/v1/crawl/request` | Request page re-crawl |
| GET | `/api/v1/crawl/status/{job_id}` | Check crawl job status |
| GET | `/health` | Health check |

## Caching

- **Query cache**: Search results cached in Redis (TTL: 5 min)
- **Rate limiting**: Token bucket via Redis (100 req/min per API key)
- **Hot pages**: Frequently searched pages cached in memory

## Environment Variables

Copy `.env.example` to `.env` and fill in your values.