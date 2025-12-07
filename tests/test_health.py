"""Tests for health check endpoint."""

import pytest


class TestHealthEndpoint:
    """Tests for GET /api/v1/health."""

    def test_health_check_returns_200(self, client):
        """Health check should return 200 OK."""
        response = client.get("/api/v1/health")
        
        assert response.status_code == 200

    def test_health_check_returns_status(self, client):
        """Health check should return healthy status."""
        response = client.get("/api/v1/health")
        data = response.json()
        
        assert data["status"] == "healthy"
        assert data["service"] == "search-engine-api"

    def test_health_check_no_auth_required(self, client):
        """Health check should not require authentication."""
        # No X-API-Key header
        response = client.get("/api/v1/health")
        
        assert response.status_code == 200

