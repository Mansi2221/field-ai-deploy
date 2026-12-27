"""Tests for the FastAPI application endpoints."""

import json
from unittest.mock import AsyncMock, MagicMock, patch


def test_health_endpoint_returns_ok():
    """Health endpoint should return status ok with version info."""
    from field_deploy.api.main import app
    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


def test_health_endpoint_includes_version():
    """Health endpoint should include version in response."""
    from field_deploy.api.main import app
    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.get("/health")
    data = response.json()
    assert "version" in data


def test_chat_endpoint_requires_message():
    """Chat endpoint should return 422 when message is missing."""
    from field_deploy.api.main import app
    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.post("/chat", json={})
    assert response.status_code == 422


def test_chat_endpoint_validates_message_type():
    """Chat endpoint should reject non-string messages."""
    from field_deploy.api.main import app
    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.post("/chat", json={"message": 123})
    assert response.status_code == 422


def test_metrics_endpoint_returns_data():
    """Metrics endpoint should return collected metrics."""
    from field_deploy.api.main import app
    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.get("/metrics")
    assert response.status_code == 200
