# Scalable Search Engine System

A web-scale search engine API that handles billions of crawls and queries.

## Tech Stack

- **API**: FastAPI + Python 3.11
- **Search**: OpenSearch (reverse index)
- **Queue**: Celery + Redis
- **Database**: PostgreSQL
- **Cache**: Redis

## Quick Start

```bash
# Setup
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run API
uvicorn app.main:app --reload

# Run worker (separate terminal)
celery -A app.tasks.worker worker --loglevel=info
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/search` | Search indexed pages |
| POST | `/api/v1/crawl/request` | Request page re-crawl (1-hour SLA) |
| GET | `/api/v1/crawl/status/{job_id}` | Check crawl job status |
| GET | `/health` | Health check |

## Caching

- **Query cache**: Search results cached in Redis (TTL: 5 min)
- **Rate limiting**: Token bucket via Redis (100 req/min per API key)

## Environment Variables

Copy `.env.example` to `.env` and fill in your values.

## Documentation

- [System Architecture](docs/ARCHITECTURE-DOC.md)
- [API Specification](docs/API_SPEC.md)
- [AI Usage](docs/AI_USAGE.md)
