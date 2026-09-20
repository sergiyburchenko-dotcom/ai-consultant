"""Test endpoints."""

import pytest


@pytest.mark.asyncio
async def test_root(client):
    """Test root endpoint."""
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "name" in data
    assert "version" in data
    assert "endpoints" in data


@pytest.mark.asyncio
async def test_health(client):
    """Test health endpoint."""
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_health_detailed(client):
    """Test detailed health endpoint."""
    response = await client.get("/health/health")
    # May be 200 or 503 depending on Ollama availability
    assert response.status_code in [200, 503]


@pytest.mark.asyncio
async def test_list_models(client):
    """Test list models endpoint."""
    response = await client.get("/v1/models")
    # 200 if Ollama is up, 503 if down
    assert response.status_code in [200, 503]


@pytest.mark.asyncio
async def test_chat_completion_validation(client):
    """Test chat completion validation."""
    # Missing messages
    response = await client.post(
        "/v1/chat/completions",
        json={"model": "test"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_embeddings_validation(client):
    """Test embeddings validation."""
    response = await client.post(
        "/v1/embeddings",
        json={"model": "test"},  # Missing input
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_completion_validation(client):
    """Test completion validation."""
    response = await client.post(
        "/v1/completions",
        json={"model": "test"},  # Missing prompt
    )
    assert response.status_code == 422
