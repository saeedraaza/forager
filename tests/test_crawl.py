"""Tests for crawl endpoints."""

import pytest


class TestCrawlRequestEndpoint:
    """Tests for POST /api/v1/crawl/request."""

    def test_crawl_request_requires_auth(self, client):
        """Crawl request should require API key."""
        response = client.post(
            "/api/v1/crawl/request",
            json={"url": "https://example.com"},
        )
        
        assert response.status_code == 422  # Missing header

    def test_crawl_request_with_valid_url(self, client, auth_headers):
        """Crawl request with valid URL should return 201."""
        response = client.post(
            "/api/v1/crawl/request",
            headers=auth_headers,
            json={"url": "https://example.com/page"},
        )
        
        assert response.status_code == 201
        data = response.json()
        
        assert "job_id" in data
        assert data["status"] == "pending"
        assert data["url"] == "https://example.com/page"

    def test_crawl_request_returns_job_id(self, client, auth_headers):
        """Crawl request should return a job ID."""
        response = client.post(
            "/api/v1/crawl/request",
            headers=auth_headers,
            json={"url": "https://example.com/test"},
        )
        
        assert response.status_code == 201
        data = response.json()
        
        assert data["job_id"].startswith("job_")

    def test_crawl_request_high_priority(self, client, auth_headers):
        """High priority crawl should have estimated completion."""
        response = client.post(
            "/api/v1/crawl/request",
            headers=auth_headers,
            json={
                "url": "https://example.com/urgent",
                "priority": "high",
            },
        )
        
        assert response.status_code == 201
        data = response.json()
        
        assert data["priority"] == "high"
        assert data["estimated_completion"] is not None

    def test_crawl_request_invalid_url(self, client, auth_headers):
        """Invalid URL should return 422."""
        response = client.post(
            "/api/v1/crawl/request",
            headers=auth_headers,
            json={"url": "not-a-valid-url"},
        )
        
        assert response.status_code == 422


class TestCrawlStatusEndpoint:
    """Tests for GET /api/v1/crawl/status/{job_id}."""

    def test_status_requires_auth(self, client):
        """Status check should require API key."""
        response = client.get("/api/v1/crawl/status/job_123")
        
        assert response.status_code == 422  # Missing header

    def test_status_not_found(self, client, auth_headers):
        """Non-existent job should return 404."""
        response = client.get(
            "/api/v1/crawl/status/job_nonexistent",
            headers=auth_headers,
        )
        
        assert response.status_code == 404
        data = response.json()
        
        assert data["detail"]["code"] == "NOT_FOUND"

    def test_status_after_create(self, client, auth_headers):
        """Status should be available after creating a job."""
        # Create a job first
        create_response = client.post(
            "/api/v1/crawl/request",
            headers=auth_headers,
            json={"url": "https://example.com/status-test"},
        )
        job_id = create_response.json()["job_id"]
        
        # Check status
        status_response = client.get(
            f"/api/v1/crawl/status/{job_id}",
            headers=auth_headers,
        )
        
        assert status_response.status_code == 200
        data = status_response.json()
        
        assert data["job_id"] == job_id
        assert data["status"] == "pending"

