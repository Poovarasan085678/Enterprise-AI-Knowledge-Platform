def test_login_success(test_client):
    response = test_client.post(
        "/auth/login",
        json={"email": "admin@test.com", "password": "admin123"},
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_wrong_password(test_client):
    response = test_client.post(
        "/auth/login",
        json={"email": "admin@test.com", "password": "wrongpassword"},
    )
    assert response.status_code == 401


def test_me_requires_auth(test_client):
    response = test_client.get("/auth/me")
    assert response.status_code in (401, 403)


def test_me_with_valid_token(test_client, auth_headers):
    response = test_client.get("/auth/me", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "admin@test.com"


def test_admin_only_route_rejects_regular_user(test_client):
    test_client.post(
        "/auth/register",
        json={
            "email": "testuser_pytest@test.com",
            "username": "testuser_pytest",
            "password": "user123",
            "role": "user",
        },
    )
    login = test_client.post(
        "/auth/login",
        json={"email": "testuser_pytest@test.com", "password": "user123"},
    )
    token = login.json()["access_token"]

    response = test_client.get(
        "/auth/admin-only",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403