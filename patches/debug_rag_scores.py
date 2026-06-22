import httpx, json

# Query kb_admission with raw distances
chroma_url = "http://chromadb:8000"
llm_url = "http://llm-service:8004"

query = "Які документи потрібні для вступу?"

# Embed
resp = httpx.post(f"{llm_url}/v1/embeddings", json={"model": "nomic-embed-text", "input": query}, timeout=30)
embedding = resp.json()['data'][0]['embedding']
print(f"Embedding dim: {len(embedding)}")

# Get collection
col_resp = httpx.post(f"{chroma_url}/api/v1/collections", json={"name": "kb_admission", "get_or_create": True}, timeout=5)
col_id = col_resp.json()["id"]
print(f"Collection ID: {col_id}")

# Query with raw distances
q_resp = httpx.post(f"{chroma_url}/api/v1/collections/{col_id}/query", json={
    "query_embeddings": [embedding],
    "n_results": 3,
    "include": ["documents", "distances", "metadatas"]
}, timeout=10)
data = q_resp.json()

docs = data.get("documents", [[]])[0]
distances = data.get("distances", [[]])[0]

for i, (doc, dist) in enumerate(zip(docs, distances)):
    score = max(0.0, min(1.0, 1.0 - dist / 2.0))
    print(f"\n  Result {i+1}:")
    print(f"    Distance: {dist}")
    print(f"    Score: {score}")
    print(f"    Text: {doc[:100]}...")
