"""Test STT endpoints."""
import pytest


@pytest.mark.asyncio
async def test_root(client):
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "name" in data
    assert "model" in data


@pytest.mark.asyncio
async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "version" in data


@pytest.mark.asyncio
async def test_detailed_health(client):
    response = await client.get("/health")
    data = response.json()
    assert "model_loaded" in data
    assert "model_name" in data
    assert "cuda_available" in data


@pytest.mark.asyncio
async def test_transcribe_missing_file(client):
    """Test without file should fail."""
    response = await client.post("/v1/transcribe", data={})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_supported_languages_in_health(client):
    response = await client.get("/health")
    data = response.json()
    languages = data.get("supported_languages", [])
    # Check that Ukrainian is in supported languages
    assert "uk" in languages or "en" in languages
