"""Health check tests for all services."""
import pytest


def test_backend_health():
    from tests.conftest import SERVICES, is_service_up
    if not is_service_up(f"{SERVICES['backend']}/health"):
        pytest.skip("backend not running")
    import httpx
    r = httpx.get(f"{SERVICES['backend']}/health", timeout=5)
    assert r.status_code == 200
    data = r.json()
    assert data["status"] in ("ok", "ready")


def test_orchestrator_health():
    from tests.conftest import SERVICES, is_service_up
    if not is_service_up(f"{SERVICES['orchestrator']}/health"):
        pytest.skip("orchestrator not running")
    import httpx
    r = httpx.get(f"{SERVICES['orchestrator']}/health", timeout=5)
    assert r.status_code == 200


@pytest.mark.parametrize("agent_name,port", [
    ("faq-agent", 8101),
    ("admission-agent", 8102),
    ("faculty-agent", 8103),
    ("career-agent", 8104),
    ("documents-agent", 8105),
])
def test_specialist_agent_health(agent_name, port):
    from tests.conftest import is_service_up
    url = f"http://localhost:{port}/health"
    if not is_service_up(url):
        pytest.skip(f"{agent_name} not running on port {port}")
    import httpx
    r = httpx.get(url, timeout=5)
    assert r.status_code == 200


def test_avatar_health():
    from tests.conftest import SERVICES, is_service_up
    if not is_service_up(f"{SERVICES['avatar']}/api/v1/health/"):
        pytest.skip("avatar-service not running")
    import httpx
    r = httpx.get(f"{SERVICES['avatar']}/api/v1/health/", timeout=5)
    assert r.status_code == 200


def test_stt_health():
    from tests.conftest import SERVICES, is_service_up
    if not is_service_up(f"{SERVICES['stt']}/health"):
        pytest.skip("stt-service not running")
    import httpx
    r = httpx.get(f"{SERVICES['stt']}/health", timeout=5)
    assert r.status_code == 200


def test_tts_health():
    from tests.conftest import SERVICES, is_service_up
    if not is_service_up(f"{SERVICES['tts']}/health"):
        pytest.skip("tts-service not running")
    import httpx
    r = httpx.get(f"{SERVICES['tts']}/health", timeout=5)
    assert r.status_code == 200


def test_llm_health():
    from tests.conftest import SERVICES, is_service_up
    if not is_service_up(f"{SERVICES['llm']}/health"):
        pytest.skip("llm-service not running")
    import httpx
    r = httpx.get(f"{SERVICES['llm']}/health", timeout=5)
    assert r.status_code == 200
