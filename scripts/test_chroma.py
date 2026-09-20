import httpx

# Test by name
r1 = httpx.get("http://chromadb:8000/api/v1/collections/kb_faq")
print(f"By name: {r1.status_code} {r1.text[:100]}")

# Test by UUID  
r2 = httpx.get("http://chromadb:8000/api/v1/collections/e6f45de1-9203-476d-8bd8-e64a0fd1692e")
print(f"By UUID: {r2.status_code} {r2.text[:100]}")

# Test query by name
r3 = httpx.post("http://chromadb:8000/api/v1/collections/kb_faq/query", json={"query_embeddings": [[0.1]*768], "n_results": 2})
print(f"Query by name: {r3.status_code} {r3.text[:200]}")

# Test query by UUID
r4 = httpx.post("http://chromadb:8000/api/v1/collections/e6f45de1-9203-476d-8bd8-e64a0fd1692e/query", json={"query_embeddings": [[0.1]*768], "n_results": 2})
print(f"Query by UUID: {r4.status_code} {r4.text[:200]}")
