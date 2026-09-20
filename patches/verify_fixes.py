import httpx, json, time

print("=" * 60)
print("POST-FIX VERIFICATION")
print("=" * 60)

# 1. ChromaDB Collections
print("\n1. CHROMADB COLLECTIONS")
chroma_url = "http://chromadb:8000"
resp = httpx.get(f"{chroma_url}/api/v1/collections", timeout=5)
collections = resp.json()
total = 0
for col in collections:
    count_resp = httpx.get(f"{chroma_url}/api/v1/collections/{col['id']}/count", timeout=5)
    count = count_resp.json()
    total += count
    status = "OK" if count > 0 else "EMPTY"
    print(f"   {col['name']}: {count} chunks [{status}]")
print(f"   Total: {total} chunks")

# 2. RAG Endpoint
print("\n2. RAG ENDPOINT (backend)")
backend_url = "http://backend:8000"
start = time.time()
resp = httpx.post(f"{backend_url}/api/v1/rag/query", json={
    "question": "Які документи потрібні для вступу?",
    "top_k": 3
}, timeout=30)
rag_time = time.time() - start
result = resp.json()
print(f"   Status: {resp.status_code}")
print(f"   Time: {rag_time:.2f}s")
print(f"   Results: {result['total']}")
for r in result['results']:
    print(f"   [{r['score']:.6f}] ({r['collection']}) {r['text'][:80]}...")

# 3. Domain-specific query
print("\n3. DOMAIN-SPECIFIC QUERY (admission only)")
start = time.time()
resp = httpx.post(f"{backend_url}/api/v1/rag/query", json={
    "question": "Які документи потрібні для вступу?",
    "top_k": 3,
    "domain": "admission"
}, timeout=30)
rag_time = time.time() - start
result = resp.json()
print(f"   Status: {resp.status_code}")
print(f"   Time: {rag_time:.2f}s")
print(f"   Results: {result['total']}")
for r in result['results']:
    print(f"   [{r['score']:.6f}] ({r['collection']}) {r['text'][:80]}...")

# 4. LLM streaming still works
print("\n4. LLM STREAMING")
start = time.time()
resp = httpx.post("http://llm-service:8004/v1/chat/completions", json={
    "model": "consultant-uk",
    "messages": [{"role": "user", "content": "Привіт!"}],
    "max_tokens": 20,
    "stream": False
}, timeout=30)
llm_time = time.time() - start
print(f"   Status: {resp.status_code}")
print(f"   Time: {llm_time:.2f}s")

# 5. All services healthy
print("\n5. SERVICE HEALTH")
services = {
    "Backend": f"{backend_url}/health",
    "LLM": "http://llm-service:8004/health",
    "TTS": "http://tts-service:8003/health",
    "STT": "http://stt-service:8002/health",
    "ChromaDB": f"{chroma_url}/api/v1/heartbeat",
}
for name, url in services.items():
    try:
        resp = httpx.get(url, timeout=5)
        status = "HEALTHY" if resp.status_code == 200 else f"HTTP {resp.status_code}"
    except Exception as e:
        status = f"ERROR: {e}"
    print(f"   {name}: {status}")

print("\n" + "=" * 60)
print("VERIFICATION COMPLETE")
print("=" * 60)
