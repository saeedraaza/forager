"""Tests for search endpoint."""

import pytest


class TestSearchEndpoint:
    """Tests for POST /api/v1/search."""

    def test_search_requires_auth(self, client):
        """Search should require API key."""
        response = client.post(
            "/api/v1/search",
            json={"query": "test"},
        )
        
        assert response.status_code == 400  # Custom error handler returns 400

    def test_search_with_valid_query(self, client, auth_headers):
        """Search with valid query should return results."""
        response = client.post(
            "/api/v1/search",
            headers=auth_headers,
            json={"query": "python tutorials"},
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "results" in data
        assert "pagination" in data
        assert "meta" in data

    def test_search_returns_pagination(self, client, auth_headers):
        """Search should return pagination info."""
        response = client.post(
            "/api/v1/search",
            headers=auth_headers,
            json={"query": "test", "pagination": {"limit": 10}},
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "cursor" in data["pagination"]
        assert "has_more" in data["pagination"]

    def test_search_returns_meta(self, client, auth_headers):
        """Search should return query metadata."""
        response = client.post(
            "/api/v1/search",
            headers=auth_headers,
            json={"query": "test"},
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "query_time_ms" in data["meta"]
        assert "cache_hit" in data["meta"]

    def test_search_empty_query_fails(self, client, auth_headers):
        """Empty query should return 400 (validation error)."""
        response = client.post(
            "/api/v1/search",
            headers=auth_headers,
            json={"query": ""},
        )
        
        assert response.status_code == 400

    def test_search_with_filters(self, client, auth_headers):
        """Search with filters should work."""
        response = client.post(
            "/api/v1/search",
            headers=auth_headers,
            json={
                "query": "python",
                "filters": {
                    "domain": "example.com",
                    "language": "en",
                },
            },
        )
        
        assert response.status_code == 200
