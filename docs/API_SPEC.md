# API Specification

RESTful API for the Scalable Search Engine System.

**Base URL**: `https://api.example.com/api/v1`

---

## Authentication

All endpoints require an API key passed in the header.

```
X-API-Key: your-api-key-here
```

| Status Code | Description |
|-------------|-------------|
| 401 | Missing or invalid API key |
| 403 | API key valid but insufficient permissions |

---

## Rate Limiting

- **Limit**: 100 requests per minute per API key
- **Headers returned**:
  - `X-RateLimit-Limit`: Maximum requests allowed
  - `X-RateLimit-Remaining`: Requests remaining in window
  - `X-RateLimit-Reset`: Unix timestamp when limit resets

| Status Code | Description |
|-------------|-------------|
| 429 | Rate limit exceeded |

---

## Error Response Format

All errors follow this structure:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable description",
    "details": {}
  }
}
```

---

## Endpoints

### 1. Search Pages

Search for indexed web pages.

```
POST /search
```

#### Request Body

```json
{
  "query": "python web scraping",
  "filters": {
    "domain": "example.com",
    "language": "en",
    "crawled_after": "2024-01-01T00:00:00Z"
  },
  "pagination": {
    "cursor": null,
    "limit": 20
  }
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `query` | string | Yes | Search query (max 500 chars) |
| `filters.domain` | string | No | Filter by domain |
| `filters.language` | string | No | ISO 639-1 language code |
| `filters.crawled_after` | string | No | ISO 8601 timestamp |
| `pagination.cursor` | string | No | Cursor for next page (null for first page) |
| `pagination.limit` | integer | No | Results per page (default: 20, max: 100) |

#### Response (200 OK)

```json
{
  "results": [
    {
      "url": "https://example.com/article",
      "title": "Python Web Scraping Guide",
      "snippet": "Learn how to scrape websites using Python...",
      "domain": "example.com",
      "language": "en",
      "crawled_at": "2024-01-15T10:30:00Z",
      "relevance_score": 0.95
    }
  ],
  "pagination": {
    "cursor": "eyJvZmZzZXQiOjIwfQ==",
    "has_more": true,
    "total_estimate": 1500
  },
  "meta": {
    "query_time_ms": 45,
    "cache_hit": true
  }
}
```

#### Status Codes

| Code | Description |
|------|-------------|
| 200 | Success |
| 400 | Invalid request (bad query, invalid filters) |
| 401 | Unauthorized |
| 429 | Rate limit exceeded |
| 500 | Internal server error |

#### Example Request

```bash
curl -X POST https://api.example.com/api/v1/search \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "query": "machine learning tutorials",
    "filters": {"language": "en"},
    "pagination": {"limit": 10}
  }'
```

---

### 2. Request Re-crawl

Request a page to be re-crawled with a 1-hour SLA.

```
POST /crawl/request
```

#### Request Body

```json
{
  "url": "https://example.com/page-to-recrawl",
  "priority": "high",
  "callback_url": "https://yoursite.com/webhook"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `url` | string | Yes | URL to re-crawl (must be valid HTTP/HTTPS) |
| `priority` | string | No | `high` (1-hour SLA) or `normal` (default) |
| `callback_url` | string | No | Webhook URL to notify on completion |

#### Response (201 Created)

```json
{
  "job_id": "job_abc123xyz",
  "url": "https://example.com/page-to-recrawl",
  "status": "pending",
  "priority": "high",
  "estimated_completion": "2024-01-15T11:30:00Z",
  "created_at": "2024-01-15T10:30:00Z"
}
```

#### Status Codes

| Code | Description |
|------|-------------|
| 201 | Job created successfully |
| 400 | Invalid URL or request body |
| 401 | Unauthorized |
| 409 | URL already has a pending crawl job |
| 429 | Rate limit exceeded |
| 500 | Internal server error |

#### Example Request

```bash
curl -X POST https://api.example.com/api/v1/crawl/request \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "url": "https://example.com/article",
    "priority": "high"
  }'
```

---

### 3. Get Crawl Status

Check the status of a crawl job.

```
GET /crawl/status/{job_id}
```

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `job_id` | string | The job ID returned from `/crawl/request` |

#### Response (200 OK)

```json
{
  "job_id": "job_abc123xyz",
  "url": "https://example.com/page-to-recrawl",
  "status": "completed",
  "priority": "high",
  "created_at": "2024-01-15T10:30:00Z",
  "started_at": "2024-01-15T10:31:00Z",
  "completed_at": "2024-01-15T10:35:00Z",
  "result": {
    "success": true,
    "indexed": true,
    "page_title": "Example Article",
    "content_length": 15234
  }
}
```

#### Status Values

| Status | Description |
|--------|-------------|
| `pending` | Job is queued, waiting to be processed |
| `crawling` | Crawler is fetching the page |
| `indexing` | Page fetched, being indexed |
| `completed` | Successfully crawled and indexed |
| `failed` | Job failed (see `result.error`) |

#### Failed Job Response

```json
{
  "job_id": "job_abc123xyz",
  "url": "https://example.com/broken-page",
  "status": "failed",
  "created_at": "2024-01-15T10:30:00Z",
  "completed_at": "2024-01-15T10:32:00Z",
  "result": {
    "success": false,
    "error": {
      "code": "FETCH_ERROR",
      "message": "Failed to fetch page: 404 Not Found"
    }
  }
}
```

#### Status Codes

| Code | Description |
|------|-------------|
| 200 | Success |
| 401 | Unauthorized |
| 404 | Job not found |
| 429 | Rate limit exceeded |
| 500 | Internal server error |

#### Example Request

```bash
curl -X GET https://api.example.com/api/v1/crawl/status/job_abc123xyz \
  -H "X-API-Key: your-api-key"
```

---

## Pagination

We'll use **cursor-based pagination** for scalability.

### Why cursor-based?

- Consistent results even when data changes
- Better performance for large datasets
- No issues with offset skipping

### How to paginate

1. First request: omit `cursor` or set to `null`
2. Check `pagination.has_more` in response
3. If `true`, use `pagination.cursor` in next request

```json
// Request page 2
{
  "query": "python",
  "pagination": {
    "cursor": "eyJvZmZzZXQiOjIwfQ==",
    "limit": 20
  }
}
```

---

## Webhook Callbacks

If `callback_url` is provided in re-crawl request, we'll POST to it on completion:

```json
{
  "event": "crawl.completed",
  "job_id": "job_abc123xyz",
  "url": "https://example.com/page",
  "status": "completed",
  "timestamp": "2024-01-15T10:35:00Z"
}
```

---

## Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `INVALID_REQUEST` | 400 | Malformed JSON or missing required fields |
| `INVALID_URL` | 400 | URL is not valid HTTP/HTTPS |
| `QUERY_TOO_LONG` | 400 | Search query exceeds 500 characters |
| `UNAUTHORIZED` | 401 | Missing or invalid API key |
| `FORBIDDEN` | 403 | Valid key but no permission |
| `NOT_FOUND` | 404 | Resource not found |
| `CONFLICT` | 409 | Duplicate crawl request for same URL |
| `RATE_LIMITED` | 429 | Too many requests |
| `INTERNAL_ERROR` | 500 | Server error, retry later |
| `FETCH_ERROR` | - | Failed to fetch the URL (in job result) |
| `INDEX_ERROR` | - | Failed to index content (in job result) |

