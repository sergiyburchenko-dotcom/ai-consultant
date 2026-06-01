"""Test TTS endpoints."""
import pytest


@pytest.mark.asyncio
async def test_root(client):
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "name" in data
    assert "model" in data
    assert "default_speaker" in data


@pytest.mark.asyncio
async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_speakers(client):
    response = await client.get("/v1/speakers")
    assert response.status_code == 200
    data = response.json()
    assert "speakers" in data
    assert "total" in data
    assert "default_speaker" in data


@pytest.mark.asyncio
async def test_synthesize_json_validation(client):
    """Missing text should fail."""
    response = await client.post("/v1/tts", json={})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_synthesize_json_empty_text(client):
    response = await client.post(
        "/v1/tts",
        json={"text": ""},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_synthesize_binary_validation(client):
    response = await client.post("/v1/tts/binary?text=")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_cache_stats(client):
    response = await client.get("/v1/cache/stats")
    assert response.status_code == 200
