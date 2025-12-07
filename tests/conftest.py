"""Pytest fixtures for testing."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
def api_key():
    """Return a valid test API key."""
    return "test-api-key-12345"


@pytest.fixture
def auth_headers(api_key):
    """Return headers with API key for authenticated requests."""
    return {"X-API-Key": api_key}


# Fix pytest-asyncio warning
def pytest_configure(config):
    """Configure pytest-asyncio."""
    config.addinivalue_line(
        "markers", "asyncio: mark test as async"
    )
