"""Test API endpoints."""

import pytest


@pytest.mark.asyncio
async def test_health_check(client):
    """Test health endpoint."""
    response = await client.get("/api/v1/health/live")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "alive"


@pytest.mark.asyncio
async def test_root_endpoint(client):
    """Test root endpoint."""
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "name" in data
    assert "version" in data
    assert data["status"] == "running"


@pytest.mark.asyncio
async def test_register_user(client):
    """Test user registration."""
    payload = {
        "email": "test@example.com",
        "password": "secure_password_123",
        "full_name": "Test User",
        "role": "student",
        "language": "uk",
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["user"]["email"] == "test@example.com"


@pytest.mark.asyncio
async def test_register_duplicate_user(client):
    """Test duplicate registration fails."""
    payload = {
        "email": "dup@example.com",
        "password": "secure_password_123",
        "role": "student",
    }
    r1 = await client.post("/api/v1/auth/register", json=payload)
    assert r1.status_code == 201

    r2 = await client.post("/api/v1/auth/register", json=payload)
    assert r2.status_code == 409


@pytest.mark.asyncio
async def test_login_user(client):
    """Test user login."""
    # Register first
    register_payload = {
        "email": "login@example.com",
        "password": "secure_password_123",
        "role": "student",
    }
    await client.post("/api/v1/auth/register", json=register_payload)

    # Login
    login_payload = {
        "email": "login@example.com",
        "password": "secure_password_123",
    }
    response = await client.post("/api/v1/auth/login", json=login_payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data


@pytest.mark.asyncio
async def test_login_invalid_password(client):
    """Test login with wrong password fails."""
    register_payload = {
        "email": "wrong@example.com",
        "password": "correct_password",
        "role": "student",
    }
    await client.post("/api/v1/auth/register", json=register_payload)

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "wrong@example.com", "password": "wrong_password"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_me_requires_auth(client):
    """Test /me requires authentication."""
    response = await client.get("/api/v1/auth/me")
    assert response.status_code in [401, 403]


@pytest.mark.asyncio
async def test_get_me_with_token(client):
    """Test /me with valid token."""
    # Register
    register_payload = {
        "email": "me@example.com",
        "password": "secure_password_123",
        "full_name": "Me User",
        "role": "student",
    }
    reg_response = await client.post("/api/v1/auth/register", json=register_payload)
    token = reg_response.json()["access_token"]

    # Get me
    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "me@example.com"
    assert data["full_name"] == "Me User"


@pytest.mark.asyncio
async def test_universities_list(client):
    """Test universities list endpoint."""
    response = await client.get("/api/v1/universities/")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert "page" in data
