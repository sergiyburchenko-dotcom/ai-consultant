"""Test intent router."""
import pytest
import pytest_asyncio


@pytest.mark.asyncio
async def test_keyword_matching_admission():
    from agents.orchestrator.router import IntentRouter

    router = IntentRouter()
    domain, score = router._keyword_match("Який дедлайн подачі документів?")
    # Should match admission
    assert domain in ("admission", "documents")
    assert score > 0


@pytest.mark.asyncio
async def test_keyword_matching_career():
    from agents.orchestrator.router import IntentRouter

    router = IntentRouter()
    domain, score = router._keyword_match("Яка зарплата програміста?")
    assert domain == "career"
    assert score > 0


@pytest.mark.asyncio
async def test_keyword_matching_no_match():
    from agents.orchestrator.router import IntentRouter

    router = IntentRouter()
    domain, score = router._keyword_match("Hello world xyz123")
    assert score == 0


def test_get_agent():
    from agents.orchestrator.router import IntentRouter

    router = IntentRouter()
    agent = router._get_agent("faq")
    assert agent.domain == "faq"

    # Unknown → fallback to first
    agent = router._get_agent("nonexistent")
    assert agent is not None


def test_keyword_index_built():
    from agents.orchestrator.router import IntentRouter

    router = IntentRouter()
    assert len(router._keyword_index) > 0
    assert "документ" in router._keyword_index or any(
        "документ" in kw for kw in router._keyword_index.keys()
    )


def test_short_words_ignored():
    """Particles ('в', 'є', 'чи', 'на') must not score (P3-S2)."""
    from agents.orchestrator.router import IntentRouter

    router = IntentRouter()
    domain, score = router._keyword_match("в є чи на")
    assert (domain, score) == (None, 0)


def test_no_reverse_substring_noise():
    """'в' must not match 'вступ'; ties break by agent priority (P3-S2)."""
    from agents.orchestrator.router import IntentRouter

    router = IntentRouter()
    domain, score = router._keyword_match("факультети університет")
    assert domain == "faculty"
    assert score >= 1


def test_inflection_matches():
    from agents.orchestrator.router import IntentRouter

    router = IntentRouter()
    domain, score = router._keyword_match("Розкажи про факультети")
    assert domain == "faculty"
    assert score >= 1


@pytest.mark.asyncio
async def test_fast_path_skips_llm():
    """Strong keyword match (score>=3) must not call the LLM (P3-S2)."""
    from unittest.mock import AsyncMock, patch

    from agents.orchestrator.router import IntentRouter

    router = IntentRouter()
    with patch("agents.orchestrator.router.llm_client") as mocked:
        mocked.chat = AsyncMock(side_effect=AssertionError("LLM must not be called"))
        agent, conf, reason = await router.route("Чи є гуртожиток для першокурсників?")
    assert agent.domain == "faq"
    assert conf == 0.9
    assert "fast-path" in reason
