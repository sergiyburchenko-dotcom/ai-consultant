import httpx, uuid

texts = ["Test one", "Test two", "Test three"]
r = httpx.post("http://llm-service:8004/v1/embeddings", json={"input": texts, "model": "nomic-embed-text"}, timeout=60.0)
data = r.json()["data"]
embs = [item["embedding"] for item in sorted(data, key=lambda x: x["index"])]
print("Batch dim:", len(embs), "count:", len(embs))

ids = [str(uuid.uuid4()) for _ in texts]
metas = [{"topic": "test"} for _ in texts]
payload = {"ids": ids, "documents": texts, "metadatas": metas, "embeddings": embs}
r2 = httpx.post("http://chromadb:8000/api/v1/collections/e6f45de1-9203-476d-8bd8-e64a0fd1692e/add", json=payload, timeout=60.0)
print("Batch add:", r2.status_code, r2.text[:300])
