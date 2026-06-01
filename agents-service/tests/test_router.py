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
