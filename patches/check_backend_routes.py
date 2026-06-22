import httpx

# Check if backend has the new rag endpoint
resp = httpx.get("http://backend:8000/openapi.json", timeout=10)
openapi = resp.json()
paths = list(openapi.get("paths", {}).keys())
rag_paths = [p for p in paths if "rag" in p.lower()]
print(f"RAG endpoints: {rag_paths}")

# Check all paths
print(f"\nAll API paths:")
for p in sorted(paths):
    if p.startswith("/api/v1"):
        print(f"  {p}")
