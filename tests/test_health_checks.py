"""Health check tests for all services."""
import httpx
import pytest

from tests.conftest import SERVICES, is_service_up


class TestHealthChecks:
    """Verify every service is alive and healthy."""

    def test_nginx_health(self):
        r = httpx.get(f"{SERVICES['backend']}/health", timeout=5)
        assert r.status_code == 200

    def test_backend_health(self):
        url = f"{SERVICES['backend']}/api/v1/health/"
        if not is_service_up(url):
            pytest.skip("backend not running")
        r = httpx.get(url, timeout=5)
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "healthy"

    def test_stt_health(self):
        url = f"{SERVICES['stt']}/health"
        if not is_service_up(url):
            pytest.skip("stt-service not running")
        r = httpx.get(url, timeout=5)
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "healthy"
        assert data["model_loaded"] is True

    def test_tts_health(self):
        url = f"{SERVICES['tts']}/health"
        if not is_service_up(url):
            pytest.skip("tts-service not running")
        r = httpx.get(url, timeout=5)
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "healthy"

    def test_avatar_health(self):
        url = f"{SERVICES['avatar']}/api/v1/health/"
        if not is_service_up(url):
            pytest.skip("avatar-service not running")
        r = httpx.get(url, timeout=5)
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "ok"

    def test_ollama_health(self):
        url = f"{SERVICES['ollama']}/health"
        if not is_service_up(url):
            pytest.skip("llm-service not running")
        r = httpx.get(url, timeout=5)
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "healthy"
        assert data["ollama_running"] is True

    def test_prometheus_health(self):
        url = f"{SERVICES['prometheus']}/-/healthy"
        if not is_service_up(url):
            pytest.skip("prometheus not running")
        r = httpx.get(url, timeout=5)
        assert r.status_code == 200

    def test_grafana_health(self):
        url = f"{SERVICES['grafana']}/api/health"
        if not is_service_up(url):
            pytest.skip("grafana not running")
        r = httpx.get(url, timeout=5)
        assert r.status_code == 200

    def test_alertmanager_health(self):
        url = f"{SERVICES['alertmanager']}/-/healthy"
        if not is_service_up(url):
            pytest.skip("alertmanager not running")
        r = httpx.get(url, timeout=5)
        assert r.status_code == 200

    def test_tts_speakers(self):
        url = f"{SERVICES['tts']}/v1/speakers"
        if not is_service_up(f"{SERVICES['tts']}/health"):
            pytest.skip("tts-service not running")
        r = httpx.get(url, timeout=5)
        assert r.status_code == 200
        data = r.json()
        speakers = data["speakers"]
        ids = [s["id"] for s in speakers]
        assert "uk_ua_001" in ids
        assert "uk_ua_002" in ids
