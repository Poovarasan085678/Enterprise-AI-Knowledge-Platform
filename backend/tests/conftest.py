import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


@pytest.fixture(scope="session")
def test_client():
    return client


@pytest.fixture(scope="session")
def admin_token(test_client):
    """
    Logs in as the seeded admin user and returns a valid JWT.
    Assumes admin@test.com / admin123 already exists (created in earlier manual testing).
    """
    response = test_client.post(
        "/auth/login",
        json={"email": "admin@test.com", "password": "admin123"},
    )
    assert response.status_code == 200, f"Login failed: {response.text}"
    return response.json()["access_token"]


@pytest.fixture
def auth_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}