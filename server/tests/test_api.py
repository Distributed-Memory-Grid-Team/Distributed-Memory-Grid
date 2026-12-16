import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


def test_root_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200


def test_health_endpoint(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200


def test_health_response_is_json(client):
    response = client.get("/api/v1/health")

    assert response.headers["content-type"].startswith(
        "application/json"
    )


def test_api_documentation_available(client):
    response = client.get("/docs")

    assert response.status_code == 200