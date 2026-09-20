"""RAG client (ChromaDB + BGE-M3 embeddings)."""
import asyncio
import contextlib
import uuid
from typing import Any

import httpx

from shared.config import settings
from shared.embedding import embedding_service
from shared.logging import get_logger

logger = get_logger(__name__)


class RAGClient:
    """Async client for ChromaDB-based RAG."""

    def __init__(self, collection_name: str = "default"):
        self.base_url = f"http://{settings.CHROMA_HOST}:{settings.CHROMA_PORT}"
        self.collection = collection_name
        self.top_k = settings.RAG_TOP_K
        self.score_threshold = settings.RAG_SCORE_THRESHOLD
        self._client: httpx.AsyncClient | None = None
        self._loop: asyncio.AbstractEventLoop | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        # httpx clients bind to the creating event loop: recreate after restart
        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            running = None
        if (
            self._client is None
            or self._client.is_closed
            or (running is not None and self._loop is not None and running is not self._loop)
        ):
            if self._client is not None and not self._client.is_closed:
                with contextlib.suppress(Exception):
                    await self._client.aclose()
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(30.0, connect=5.0),
            )
            self._loop = running
        return self._client

    async def _resolve_collection_id(self) -> str:
        """Resolve collection name to UUID (ChromaDB 0.4.x requires UUID in query URL)."""
        if hasattr(self, '_collection_id') and self._collection_id:
            return self._collection_id
        client = await self._get_client()
        r = await client.post(
            "/api/v1/collections",
            json={"name": self.collection, "get_or_create": True},
        )
        r.raise_for_status()
        self._collection_id = r.json()["id"]
        return self._collection_id

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def query(
        self,
        question: str,
        top_k: int | None = None,
        where: dict[str, Any] | None = None,
        include: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Query knowledge base for relevant documents.

        Returns list of {text, metadata, score, id}.
        """
        top_k = top_k or self.top_k
        include = include or ["documents", "metadatas", "distances"]

        try:
            # 1. Embed question
            query_embedding = await embedding_service.embed_text(question)

            # 2. Query ChromaDB (use UUID - ChromaDB 0.4.x requires it for queries)
            client = await self._get_client()
            collection_id = await self._resolve_collection_id()
            payload = {
                "query_embeddings": [query_embedding],
                "n_results": top_k,
                "include": include,
            }
            if where:
                payload["where"] = where

            r = await client.post(
                f"/api/v1/collections/{collection_id}/query",
                json=payload,
            )
            r.raise_for_status()
            data = r.json()

            # 3. Parse results
            results = []
            documents = data.get("documents", [[]])[0]
            metadatas = data.get("metadatas", [[]])[0]
            distances = data.get("distances", [[]])[0]
            ids = data.get("ids", [[]])[0]

            for i, doc in enumerate(documents):
                # ChromaDB returns L2 distance; convert to similarity
                distance = distances[i] if i < len(distances) else 1.0
                # L2 distance with unnormalized vectors can be large.
                # Use inverse distance: score = 1 / (1 + distance)
                score = 1.0 / (1.0 + distance)

                if score < self.score_threshold:
                    continue

                results.append({
                    "id": ids[i] if i < len(ids) else str(i),
                    "text": doc,
                    "metadata": metadatas[i] if i < len(metadatas) else {},
                    "score": round(score, 4),
                })

            logger.info(
                "rag_query",
                collection=self.collection,
                question_length=len(question),
                results_count=len(results),
                top_score=results[0]["score"] if results else 0,
            )
            return results

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                # Collection doesn't exist yet
                logger.warning("rag_collection_not_found", collection=self.collection)
                return []
            logger.error("rag_query_failed", error=str(e))
            return []
        except Exception as e:
            logger.error("rag_query_error", error=str(e))
            return []

    async def add_documents(
        self,
        texts: list[str],
        metadatas: list[dict[str, Any]] | None = None,
        ids: list[str] | None = None,
    ) -> list[str]:
        """Add documents to knowledge base."""
        if not texts:
            return []

        ids = ids or [str(uuid.uuid4()) for _ in texts]
        metadatas = metadatas or [{}] * len(texts)

        embeddings = await embedding_service.embed_texts(texts)

        client = await self._get_client()
        collection_id = await self._resolve_collection_id()
        payload = {
            "ids": ids,
            "documents": texts,
            "metadatas": metadatas,
            "embeddings": embeddings,
        }
        r = await client.post(
            f"/api/v1/collections/{collection_id}/add",
            json=payload,
        )
        r.raise_for_status()
        return ids

    async def health(self) -> bool:
        try:
            client = await self._get_client()
            r = await client.get("/api/v1/heartbeat", timeout=5.0)
            return r.status_code == 200
        except Exception:
            return False


class MultiCollectionRAG:
    """RAG across multiple collections (one per agent domain)."""

    COLLECTIONS = {
        "faq": "kb_faq",
        "admission": "kb_admission",
        "faculty": "kb_faculty",
        "career": "kb_career",
        "documents": "kb_documents",
    }

    def __init__(self):
        self._clients: dict[str, RAGClient] = {}

    def get(self, domain: str) -> RAGClient:
        """Get RAG client for domain."""
        if domain not in self._clients:
            collection = self.COLLECTIONS.get(domain, f"kb_{domain}")
            self._clients[domain] = RAGClient(collection_name=collection)
        return self._clients[domain]

    async def query_all(
        self,
        question: str,
        domains: list[str] | None = None,
        top_k_per_domain: int = 3,
    ) -> list[dict[str, Any]]:
        """Query multiple collections and merge results."""
        import asyncio

        domains = domains or list(self.COLLECTIONS.keys())
        tasks = [self.get(d).query(question, top_k=top_k_per_domain) for d in domains]
        results_lists = await asyncio.gather(*tasks, return_exceptions=True)

        merged = []
        for domain, results in zip(domains, results_lists, strict=False):
            if isinstance(results, Exception):
                continue
            for r in results:
                r["domain"] = domain
                merged.append(r)

        # Sort by score, return top
        merged.sort(key=lambda x: x["score"], reverse=True)
        return merged[: settings.RAG_TOP_K]

    async def close_all(self):
        for client in self._clients.values():
            await client.close()


rag_client = MultiCollectionRAG()
