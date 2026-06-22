import json, time, urllib.request

print("=== E2E Performance Benchmark ===\n")

# 1. LLM inference test
print("1. LLM Inference Test")
start = time.time()
data = json.dumps({
    "model": "consultant-uk",
    "prompt": "Привіт! Хто ти?",
    "stream": False,
    "options": {"num_predict": 50}
}).encode()
req = urllib.request.Request("http://localhost:11434/api/generate", data=data, headers={"Content-Type": "application/json"})
resp = urllib.request.urlopen(req, timeout=30)
result = json.loads(resp.read())
llm_time = time.time() - start
print(f"   Time: {llm_time:.2f}s")
print(f"   Eval rate: {result.get('eval_count', 0) / result.get('eval_duration', 1) * 1e9:.1f} tokens/s")
print(f"   Tokens: {result.get('eval_count', 0)}")

# 2. TTS synthesis test
print("\n2. TTS Synthesis Test")
start = time.time()
data = json.dumps({
    "text": "Привіт! Я ваш AI-консультант університету. Чим можу допомогти?",
    "speaker": "mykyta",
    "speed": 1.0,
    "format": "wav"
}).encode()
req = urllib.request.Request("http://localhost:8003/api/v1/synthesize", data=data, headers={"Content-Type": "application/json"})
resp = urllib.request.urlopen(req, timeout=30)
tts_time = time.time() - start
tts_size = len(resp.read())
print(f"   Time: {tts_time:.2f}s")
print(f"   Audio size: {tts_size / 1024:.1f} KB")

# 3. TTS cache hit test
print("\n3. TTS Cache Hit Test")
start = time.time()
data = json.dumps({
    "text": "Привіт! Я ваш AI-консультант університету. Чим можу допомогти?",
    "speaker": "mykyta",
    "speed": 1.0,
    "format": "wav"
}).encode()
req = urllib.request.Request("http://localhost:8003/api/v1/synthesize", data=data, headers={"Content-Type": "application/json"})
resp = urllib.request.urlopen(req, timeout=30)
tts_cached_time = time.time() - start
print(f"   Time: {tts_cached_time:.3f}s (cache hit)")
print(f"   Speedup: {tts_time / tts_cached_time:.1f}x")

# 4. RAG query test
print("\n4. RAG Query Test")
start = time.time()
data = json.dumps({
    "question": "Які документи потрібні для вступу?",
    "top_k": 5
}).encode()
try:
    req = urllib.request.Request("http://localhost:8000/api/v1/rag/query", data=data, headers={"Content-Type": "application/json"})
    resp = urllib.request.urlopen(req, timeout=10)
    rag_result = json.loads(resp.read())
    rag_time = time.time() - start
    print(f"   Time: {rag_time:.2f}s")
    print(f"   Results: {len(rag_result.get('results', []))}")
except Exception as e:
    print(f"   Error: {e}")

# 5. VRM file serve test
print("\n5. VRM File Serve Test")
start = time.time()
req = urllib.request.Request("http://localhost:80/avatar/api/v1/avatars/vrm/default_head_avatar/file")
resp = urllib.request.urlopen(req, timeout=10)
vrm_data = resp.read()
vrm_time = time.time() - start
print(f"   Time: {vrm_time:.3f}s")
print(f"   Size: {len(vrm_data) / 1024 / 1024:.1f} MB")
print(f"   Throughput: {len(vrm_data) / vrm_time / 1024 / 1024:.1f} MB/s")

print("\n=== Summary ===")
total = llm_time + tts_time
print(f"LLM + TTS: {total:.2f}s")
print(f"Avatar RTF target: <1.0 (current estimate: {total:.2f})")
