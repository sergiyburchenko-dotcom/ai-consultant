import json, time, urllib.request

print("=== E2E Performance Benchmark (Part 2: Remaining Services) ===\n")

# ChromaDB
print("1. ChromaDB Collections")
start = time.time()
req = urllib.request.Request("http://chromadb:8000/api/v1/collections")
resp = urllib.request.urlopen(req, timeout=5)
collections = json.loads(resp.read())
chroma_time = time.time() - start
total_chunks = 0
for c in collections:
    count = c.get('count', 0)
    total_chunks += count
    print(f"   - {c['name']}: {count} chunks")
print(f"   Total: {total_chunks} chunks | Time: {chroma_time:.3f}s")

# RAG query
print("\n2. RAG Query")
start = time.time()
data = json.dumps({
    "question": "Які документи потрібні для вступу?",
    "top_k": 5
}).encode()
try:
    req = urllib.request.Request("http://backend:8000/api/v1/rag/query", data=data, headers={"Content-Type": "application/json"})
    resp = urllib.request.urlopen(req, timeout=15)
    rag_result = json.loads(resp.read())
    rag_time = time.time() - start
    results = rag_result.get('results', [])
    print(f"   Time: {rag_time:.2f}s | Results: {len(results)}")
    for r in results[:3]:
        print(f"   - [{r.get('score', '?'):.2f}] {r.get('text', '')[:80]}...")
except Exception as e:
    rag_time = time.time() - start
    print(f"   Time: {rag_time:.2f}s | Error: {e}")

# Backend health
print("\n3. Backend Health")
start = time.time()
try:
    req = urllib.request.Request("http://backend:8000/health")
    resp = urllib.request.urlopen(req, timeout=5)
    backend_health = json.loads(resp.read())
    backend_time = time.time() - start
    print(f"   Time: {backend_time:.3f}s | Status: {backend_health}")
except Exception as e:
    backend_time = time.time() - start
    print(f"   Time: {backend_time:.3f}s | Error: {e}")

# VRM list
print("\n4. VRM Avatar List")
start = time.time()
try:
    req = urllib.request.Request("http://avatar:8001/api/v1/avatars/vrm/list")
    resp = urllib.request.urlopen(req, timeout=5)
    vrm_list = json.loads(resp.read())
    vrm_list_time = time.time() - start
    print(f"   Time: {vrm_list_time:.3f}s | Avatars: {len(vrm_list)}")
    for v in vrm_list:
        print(f"   - {v.get('id')}: {v.get('size', 0) / 1024 / 1024:.1f} MB")
except Exception as e:
    vrm_list_time = time.time() - start
    print(f"   Time: {vrm_list_time:.3f}s | Error: {e}")

# VRM file serve
print("\n5. VRM File Serve")
start = time.time()
req = urllib.request.Request("http://avatar:8001/api/v1/avatars/vrm/default_head_avatar/file")
resp = urllib.request.urlopen(req, timeout=10)
vrm_data = resp.read()
vrm_time = time.time() - start
print(f"   Time: {vrm_time:.3f}s | Size: {len(vrm_data) / 1024 / 1024:.1f} MB | Throughput: {len(vrm_data) / max(vrm_time, 0.001) / 1024 / 1024:.1f} MB/s")

# STT health
print("\n6. STT Health")
start = time.time()
req = urllib.request.Request("http://stt:8002/health")
resp = urllib.request.urlopen(req, timeout=5)
stt_health = json.loads(resp.read())
stt_time = time.time() - start
print(f"   Time: {stt_time:.3f}s | Model: {stt_health.get('model_name')}, loaded: {stt_health.get('model_loaded')}, device: {stt_health.get('device')}")
