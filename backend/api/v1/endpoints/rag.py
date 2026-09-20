"""RAG query endpoint — search knowledge base."""

from typing import Any

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from core.config import settings

router = APIRouter()

COLLECTIONS = {
    "faq": "kb_faq",
    "admission": "kb_admission",
    "faculty": "kb_faculty",
    "career": "kb_career",
    "documents": "kb_documents",
}


class RAGQueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(5, ge=1, le=20)
    domain: str | None = Field(None, description="Specific domain to search, or None for all")


class RAGResult(BaseModel):
    id: str
    text: str
    metadata: dict[str, Any]
    score: float
    collection: str


class RAGQueryResponse(BaseModel):
    question: str
    results: list[RAGResult]
    total: int


async def _embed_text(text: str) -> list[float]:
    """Embed text using the LLM service's embedding endpoint."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            f"{settings.LLM_SERVICE_URL}/v1/embeddings",
            json={"model": "nomic-embed-text", "input": text},
        )
        resp.raise_for_status()
        return resp.json()["data"][0]["embedding"]


async def _query_collection(
    collection_name: str,
    embedding: list[float],
    top_k: int,
) -> list[dict[str, Any]]:
    """Query a single ChromaDB collection."""
    chroma_url = f"http://{settings.CHROMA_HOST}:{settings.CHROMA_PORT}"

    async with httpx.AsyncClient(timeout=15.0) as client:
        # Resolve collection ID
        col_resp = await client.post(
            f"{chroma_url}/api/v1/collections",
            json={"name": collection_name, "get_or_create": True},
        )
        col_resp.raise_for_status()
        col_id = col_resp.json()["id"]

        # Query
        q_resp = await client.post(
            f"{chroma_url}/api/v1/collections/{col_id}/query",
            json={
                "query_embeddings": [embedding],
                "n_results": top_k,
                "include": ["documents", "metadatas", "distances"],
            },
        )
        q_resp.raise_for_status()
        return q_resp.json()


@router.post("/rag/query", response_model=RAGQueryResponse)
async def rag_query(req: RAGQueryRequest):
    """Search the knowledge base for relevant documents."""
    try:
        embedding = await _embed_text(req.question)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Embedding service error: {e}") from e

    collections_to_search = []
    if req.domain and req.domain in COLLECTIONS:
        collections_to_search = [(req.domain, COLLECTIONS[req.domain])]
    else:
        collections_to_search = list(COLLECTIONS.items())

    all_results: list[RAGResult] = []

    for _domain, col_name in collections_to_search:
        try:
            data = await _query_collection(col_name, embedding, req.top_k)
            documents = data.get("documents", [[]])[0]
            metadatas = data.get("metadatas", [[]])[0]
            distances = data.get("distances", [[]])[0]
            ids = data.get("ids", [[]])[0]

            for i, doc in enumerate(documents):
                distance = distances[i] if i < len(distances) else 1.0
                # L2 distance with unnormalized vectors can be large.
                # Use inverse distance: score = 1 / (1 + distance)
                score = 1.0 / (1.0 + distance)
                all_results.append(
                    RAGResult(
                        id=ids[i] if i < len(ids) else str(i),
                        text=doc,
                        metadata=metadatas[i] if i < len(metadatas) else {},
                        score=round(score, 6),
                        collection=col_name,
                    )
                )
        except Exception:
            continue

    all_results.sort(key=lambda r: r.score, reverse=True)
    top_results = all_results[: req.top_k]

    return RAGQueryResponse(
        question=req.question,
        results=top_results,
        total=len(top_results),
    )
