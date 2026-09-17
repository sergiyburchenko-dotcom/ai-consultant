"""RAG golden-query regression test (P2-S2 quality gate).

Requires live ChromaDB + embedding service:
    pytest -m integration agents-service/tests/test_rag_golden.py

Baseline (2026-09-17, KB v1.1, nomic-embed-text): all 10 goldens hit,
top scores 0.73-0.84, threshold 0.5. Assertion floor is 0.6 to allow
for embedding noise without masking real regressions.
"""
import pytest

from shared.rag_client import rag_client

pytestmark = pytest.mark.integration

GOLDEN = {
    "faq": [
        "Скільки коштує навчання на контракті?",
        "Чи є гуртожиток для першокурсників?",
    ],
    "admission": [
        "Які документи потрібні для вступу на бакалаврат?",
        "Коли починається вступна кампанія?",
    ],
    "faculty": [
        "Які факультети є в університеті?",
        "Які програми з комп'ютерних наук?",
    ],
    "career": [
        "Яка середня зарплата IT-випускників?",
        "Чи допомагає університет з працевлаштуванням?",
    ],
    "documents": [
        "Які документи потрібні іноземцю для вступу?",
        "Чи потрібен апостиль на атестат?",
    ],
}

MIN_TOP_SCORE = 0.6


@pytest.fixture(autouse=True)
async def _fresh_clients():
    """Fresh httpx clients per test: cached clients bind to the first
    event loop and break on loop restart (pytest-asyncio uses one loop
    per test). Production uses a single long-lived loop."""
    yield
    await rag_client.close_all()
    from shared.embedding import embedding_service

    await embedding_service.close()


@pytest.mark.parametrize(
    "domain,query",
    [(d, q) for d, qs in GOLDEN.items() for q in qs],
    ids=[f"{d}:{i}" for d, qs in GOLDEN.items() for i in range(len(qs))],
)
async def test_golden_query_hits(domain, query):
    res = await rag_client.get(domain).query(query, top_k=3)
    assert len(res) > 0, f"no RAG results for [{domain}] {query!r}"
    assert res[0]["score"] >= MIN_TOP_SCORE, (
        f"weak top score {res[0]['score']} for [{domain}] {query!r}"
    )
