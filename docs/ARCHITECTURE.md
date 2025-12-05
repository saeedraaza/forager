# System Architecture

A web-scale search engine designed to handle:
- **4 billion pages** crawled per month (~1,500 pages/sec)
- **100 billion queries** per month (~38,000 queries/sec)
- **1-hour SLA** for on-demand re-crawl requests

---

## High-Level Architecture

![System Architecture](architecture.png)

> Source: [architecture.drawio](architecture.drawio)

---

## Components (7 Total)

### 1. Load Balancer (ALB)

**Purpose**: Distribute incoming traffic across API servers.

| Aspect | Details |
|--------|---------|
| Type | AWS Application Load Balancer |
| Scaling | Managed by AWS, auto-scales |
| Features | Health checks, SSL termination, sticky sessions |

### 2. API Servers (FastAPI on ECS Fargate)

**Purpose**: Handle search queries and re-crawl requests.

| Aspect | Details |
|--------|---------|
| Framework | FastAPI (async, high performance) |
| Deployment | ECS Fargate (serverless containers) |
| Scaling | Auto-scale based on CPU (target 70%) |
| Capacity | ~400 req/sec per instance |

**Endpoints**:
- `POST /api/v1/search` - Search indexed pages
- `POST /api/v1/crawl/request` - Request re-crawl
- `GET /api/v1/crawl/status/{job_id}` - Check job status

### 3. Redis (ElastiCache)

**Purpose**: Caching layer AND Celery message broker (single service, dual purpose).

| Use Case | Details |
|----------|---------|
| Query cache | Search results cached for 5 min |
| Rate limiting | Token bucket per API key |
| Celery broker | Task queue for crawler/indexer jobs |
| Session | Job status for quick lookups |

**Scaling**: Redis Cluster with 3+ shards for high throughput.

### 4. OpenSearch (AWS OpenSearch Service)

**Purpose**: Full-text search and reverse index storage.

| Aspect | Details |
|--------|---------|
| Type | AWS OpenSearch (managed Elasticsearch) |
| Shards | 20+ primary shards for 4B pages |
| Replicas | 1 replica per shard for HA |
| Queries | Handles ~38K queries/sec with caching |

**Index Structure**:
- URL, title, content (tokenized)
- Metadata: domain, crawl timestamp, language

### 5. PostgreSQL (RDS)

**Purpose**: Store job metadata and page information.

| Table | Purpose |
|-------|---------|
| `crawl_jobs` | Job ID, URL, status, timestamps |
| `pages` | URL, domain, last crawl time |

**Scaling**: Multi-AZ deployment with read replicas.

### 6. Celery Crawler Workers

**Purpose**: Fetch web pages and extract content.

| Aspect | Details |
|--------|---------|
| Framework | Celery with Redis broker |
| Tasks | Fetch page, extract text, pass to indexer |
| Scaling | Auto-scale based on queue depth |
| Capacity | 100+ concurrent workers |

**Features**:
- Respects robots.txt
- Rate limiting per domain (politeness)
- Priority queue for re-crawl requests (1-hour SLA)

### 7. Celery Indexer Workers

**Purpose**: Tokenize content and update the reverse index.

| Aspect | Details |
|--------|---------|
| Framework | Celery with Redis broker |
| Tasks | Tokenize, build index, update OpenSearch |
| Scaling | Auto-scale based on queue depth |
| Capacity | 50+ concurrent workers |

**Pipeline**:
1. Receive crawled content from crawler
2. Tokenize text (split into searchable terms)
3. Update reverse index in OpenSearch
4. Update job status in PostgreSQL

---

## Data Flow

### Search Query Flow

![Search Query Flow](search-flow.png)

> Source: [search-flow.drawio](search-flow.drawio)

**Steps**:
1. Client sends `POST /api/v1/search` request
2. Load Balancer forwards to an API server
3. API server checks Redis cache
4. If cache hit → return cached results
5. If cache miss → query OpenSearch → cache results (5 min TTL)
6. Return JSON response to client

### Re-crawl Request Flow

![Re-crawl Flow](recrawl-flow.png)

> Source: [recrawl-flow.drawio](recrawl-flow.drawio)

**Steps**:
1. Client sends `POST /api/v1/crawl/request`
2. API creates job in PostgreSQL (status: pending)
3. API queues priority task in Redis/Celery
4. API returns job_id immediately
5. Crawler worker picks up task, fetches page, extracts text
6. Crawler updates status to "crawled", queues index task
7. Indexer worker tokenizes content, updates OpenSearch
8. Indexer updates status to "completed"
9. Client polls `GET /api/v1/crawl/status/{job_id}` to check progress

---

## Scaling Strategy

### Handling 100B Queries/Month (~38K/sec)

| Layer | Strategy | Effective Load |
|-------|----------|----------------|
| Redis cache | 80% hit rate | 38K → 7.6K to OpenSearch |
| OpenSearch | 20 shards | ~380 queries/sec per shard |
| API servers | 100 instances | ~380 req/sec per server |

### Handling 4B Crawls/Month (~1.5K/sec)

| Layer | Strategy | Capacity |
|-------|----------|----------|
| Crawler workers | 100+ parallel | 15 pages/sec per worker |
| Indexer workers | 50+ parallel | 30 pages/sec per worker |
| Redis queue | Cluster mode | 100K+ msg/sec |

### 1-Hour Re-crawl SLA

| Mechanism | Details |
|-----------|---------|
| Priority queue | Celery task priority for re-crawl jobs |
| Reserved workers | Dedicated workers for priority queue |
| Monitoring | Alert if job pending > 45 min |

---

## AWS Services Summary

| Component | AWS Service | Purpose |
|-----------|-------------|---------|
| Load Balancer | ALB | Traffic distribution |
| API Servers | ECS Fargate | Containerized FastAPI |
| Cache + Queue | ElastiCache (Redis) | Caching + Celery broker |
| Search Index | OpenSearch Service | Full-text search |
| Database | RDS PostgreSQL | Job/page metadata |
| Workers | ECS Fargate | Celery crawler/indexer |
| Monitoring | CloudWatch | Metrics and alerts |

---

## Design Decisions

1. **Redis for both cache and Celery broker**: Reduces infrastructure complexity. One service handles caching, rate limiting, and task queuing.

2. **OpenSearch over self-managed Elasticsearch**: AWS-managed, automatic scaling, built-in HA, same API.

3. **Fargate over EC2**: No server management, pay-per-use, faster auto-scaling for bursty workloads.

4. **Celery priority queues**: Re-crawl requests get high priority to meet 1-hour SLA without affecting bulk crawls.

5. **PostgreSQL for job state**: ACID guarantees for job status, simple queries, reliable.

