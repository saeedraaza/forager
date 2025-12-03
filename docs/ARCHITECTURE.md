# System Architecture

This document describes the architecture of a web-scale search engine handling:
- **4 billion pages** crawled per month (~1,500 pages/second)
- **100 billion queries** per month (~38,000 queries/second)
- **1-hour SLA** for on-demand re-crawl requests

## High-Level Architecture Diagram

```mermaid
flowchart TB
    subgraph Clients["Client Layer"]
        WEB[Web App]
        API_CLIENT[API Clients]
        MOBILE[Mobile Apps]
    end

    subgraph Edge["Edge Layer (AWS)"]
        CF[CloudFront CDN]
        WAF[AWS WAF]
        ALB[Application Load Balancer]
    end

    subgraph API["API Layer (ECS Fargate)"]
        direction LR
        API1[API Server 1]
        API2[API Server 2]
        API3[API Server N...]
    end

    subgraph Cache["Caching Layer"]
        REDIS[(ElastiCache Redis)]
    end

    subgraph Search["Search Layer (OpenSearch)"]
        direction LR
        OS_MASTER[Master Node]
        OS_DATA1[Data Node 1]
        OS_DATA2[Data Node 2]
        OS_DATA3[Data Node N...]
    end

    subgraph Queue["Message Queue Layer"]
        SQS_CRAWL[SQS - Crawl Jobs]
        SQS_INDEX[SQS - Index Jobs]
        SQS_PRIORITY[SQS - Priority Re-crawl]
    end

    subgraph Workers["Worker Layer (ECS Fargate)"]
        direction TB
        subgraph Crawlers["Crawler Fleet"]
            C1[Crawler 1]
            C2[Crawler 2]
            C3[Crawler N...]
        end
        subgraph Indexers["Indexer Fleet"]
            I1[Indexer 1]
            I2[Indexer 2]
            I3[Indexer N...]
        end
    end

    subgraph Storage["Storage Layer"]
        RDS[(RDS PostgreSQL)]
        S3[(S3 - Raw Pages)]
        DYNAMO[(DynamoDB - URL Frontier)]
    end

    subgraph Monitoring["Monitoring"]
        DD[Datadog]
        CW[CloudWatch]
    end

    %% Client connections
    WEB --> CF
    API_CLIENT --> CF
    MOBILE --> CF
    
    %% Edge to API
    CF --> WAF --> ALB
    ALB --> API1 & API2 & API3
    
    %% API connections
    API1 & API2 & API3 --> REDIS
    API1 & API2 & API3 --> Search
    API1 & API2 & API3 --> SQS_PRIORITY
    API1 & API2 & API3 --> RDS
    
    %% Search cluster
    OS_MASTER --> OS_DATA1 & OS_DATA2 & OS_DATA3
    
    %% Queue to workers
    SQS_CRAWL --> Crawlers
    SQS_PRIORITY --> Crawlers
    SQS_INDEX --> Indexers
    
    %% Worker outputs
    Crawlers --> S3
    Crawlers --> SQS_INDEX
    Crawlers --> DYNAMO
    Indexers --> Search
    Indexers --> RDS
    
    %% Monitoring
    API1 & API2 & API3 -.-> DD
    Crawlers -.-> DD
    Indexers -.-> DD
    Search -.-> CW
```

## Component Details

### 1. Edge Layer

| Component | Purpose | Scaling Strategy |
|-----------|---------|------------------|
| **CloudFront** | CDN for static assets, API caching | Auto-scales globally |
| **AWS WAF** | DDoS protection, rate limiting | Managed service |
| **ALB** | Load distribution, health checks | Auto-scales with traffic |

### 2. API Layer (ECS Fargate)

**Purpose**: Handle search queries and re-crawl requests.

**Scaling**: 
- Horizontal auto-scaling based on CPU/memory (target: 70%)
- Minimum 10 instances, scales to 100+ during peak
- Each instance handles ~400 req/sec

**Key Features**:
- Stateless design for easy scaling
- Connection pooling to databases
- Circuit breakers for downstream services

### 3. Caching Layer (ElastiCache Redis)

**Purpose**: Query caching, rate limiting, session storage.

**Scaling**:
- Redis Cluster mode with 6 shards
- Read replicas for read-heavy workloads
- ~95% cache hit rate for popular queries

**Cache Strategy**:
| Data Type | TTL | Eviction |
|-----------|-----|----------|
| Search results | 5 min | LRU |
| Page metadata | 1 hour | LRU |
| Rate limit counters | 1 min | TTL |

### 4. Search Layer (OpenSearch)

**Purpose**: Full-text search across billions of indexed pages.

**Scaling**:
- 3 master nodes (HA)
- 20+ data nodes (horizontal scaling)
- Sharding: 50 primary shards, 1 replica each
- Index partitioning by date/domain

**Capacity Planning**:
- ~38,000 queries/sec requires ~20 data nodes (r6g.2xlarge)
- Each shard handles ~2,000 queries/sec

### 5. Message Queue Layer (SQS)

**Purpose**: Decouple API from workers, handle backpressure.

| Queue | Purpose | Processing Rate |
|-------|---------|-----------------|
| `crawl-jobs` | Scheduled crawl tasks | ~1,500 msg/sec |
| `priority-recrawl` | User-requested re-crawls (1hr SLA) | ~100 msg/sec |
| `index-jobs` | Pages ready for indexing | ~1,500 msg/sec |

**Scaling**: SQS auto-scales. Workers scale based on queue depth.

### 6. Worker Layer (ECS Fargate)

#### Crawler Fleet
**Purpose**: Fetch web pages, extract content.

**Scaling**:
- Auto-scale based on SQS queue depth
- 100+ concurrent crawlers during peak
- Rate limiting per domain (politeness)

**Pipeline**:
1. Fetch URL from queue
2. Download page (respect robots.txt)
3. Store raw HTML in S3
4. Send to index queue

#### Indexer Fleet
**Purpose**: Parse pages, build reverse index.

**Scaling**:
- Auto-scale based on index queue depth
- 50+ concurrent indexers

**Pipeline**:
1. Fetch raw page from S3
2. Extract text, metadata
3. Tokenize and analyze
4. Update OpenSearch index
5. Update PostgreSQL metadata

### 7. Storage Layer

| Store | Purpose | Scaling |
|-------|---------|---------|
| **RDS PostgreSQL** | Crawl jobs, page metadata, user data | Multi-AZ, read replicas |
| **S3** | Raw HTML storage | Unlimited, lifecycle policies |
| **DynamoDB** | URL frontier, crawl state | On-demand capacity |

### 8. Monitoring (Datadog)

**Tracked Metrics**:
- API latency (p50, p95, p99)
- Query throughput
- Cache hit rate
- Queue depth
- Crawl success rate
- Index lag

**Alerts**:
- API latency > 200ms (p95)
- Queue depth > 10,000
- Error rate > 1%

---

## Handling the Scale

### Query Load (100B/month = 38K/sec)

1. **CloudFront caching**: 30% of queries served from edge
2. **Redis caching**: 65% cache hit rate for remaining
3. **OpenSearch**: Only ~5% hit the search cluster
4. **Result**: Effective load on OpenSearch ~2K queries/sec

### Crawl Load (4B/month = 1.5K/sec)

1. **Distributed crawlers**: 100+ parallel crawlers
2. **URL frontier**: DynamoDB tracks crawl state
3. **Politeness**: Rate limit per domain
4. **Priority queue**: Re-crawl requests get dedicated fast lane

### 1-Hour Re-crawl SLA

1. **Priority queue**: Separate SQS queue for re-crawl requests
2. **Dedicated crawlers**: Reserved capacity for priority jobs
3. **Fast indexing**: Priority indexing pipeline
4. **Monitoring**: Alert if job age > 45 min

---

## Data Flow Diagrams

### Search Query Flow

```mermaid
sequenceDiagram
    participant C as Client
    participant ALB as Load Balancer
    participant API as API Server
    participant R as Redis Cache
    participant ES as OpenSearch
    
    C->>ALB: POST /api/v1/search
    ALB->>API: Forward request
    API->>R: Check cache
    alt Cache hit
        R-->>API: Return cached results
    else Cache miss
        API->>ES: Execute search query
        ES-->>API: Return results
        API->>R: Cache results (5 min TTL)
    end
    API-->>ALB: JSON response
    ALB-->>C: Search results
```

### Re-crawl Request Flow

```mermaid
sequenceDiagram
    participant C as Client
    participant API as API Server
    participant DB as PostgreSQL
    participant SQS as Priority Queue
    participant CW as Crawler Worker
    participant S3 as S3 Storage
    participant IX as Indexer
    participant ES as OpenSearch
    
    C->>API: POST /api/v1/crawl/request
    API->>DB: Create crawl job (status: pending)
    API->>SQS: Enqueue priority job
    API-->>C: Return job_id
    
    Note over SQS,CW: Async processing
    
    SQS->>CW: Dequeue job
    CW->>CW: Fetch page
    CW->>S3: Store raw HTML
    CW->>DB: Update status: crawled
    CW->>IX: Send to indexer
    
    IX->>S3: Fetch raw HTML
    IX->>IX: Parse & tokenize
    IX->>ES: Update index
    IX->>DB: Update status: indexed
    
    Note over C,API: Client polls status
    C->>API: GET /api/v1/crawl/status/{job_id}
    API->>DB: Get job status
    API-->>C: Return status: indexed
```

---

## AWS Services Summary

| Service | Component | Configuration |
|---------|-----------|---------------|
| ECS Fargate | API servers, Workers | Auto-scaling task definitions |
| ALB | Load balancer | Cross-zone, health checks |
| ElastiCache | Redis cluster | 6 shards, cluster mode |
| OpenSearch | Search engine | 3 master + 20 data nodes |
| RDS | PostgreSQL | Multi-AZ, db.r6g.2xlarge |
| SQS | Message queues | Standard queues, long polling |
| S3 | Page storage | Intelligent tiering |
| DynamoDB | URL frontier | On-demand capacity |
| CloudFront | CDN | Global edge locations |
| WAF | Security | Rate limiting rules |
| CloudWatch | AWS metrics | Custom dashboards |
| Datadog | APM & logs | Full observability |

---

## Design Decisions

1. **SQS over Kafka**: Simpler ops, sufficient for our throughput, native AWS integration.

2. **OpenSearch over Elasticsearch**: AWS-managed, better integration, same API.

3. **Fargate over EC2**: No server management, pay-per-use, faster scaling.

4. **Redis Cluster over single node**: Horizontal scaling, HA, higher throughput.

5. **Separate priority queue**: Guarantees 1-hour SLA without affecting bulk crawls.

