import json, time, urllib.request

print("=== E2E Performance Benchmark ===\n")

# 1. LLM chat completion
print("1. LLM Chat Completion")
start = time.time()
data = json.dumps({
    "model": "consultant-uk",
    "messages": [{"role": "user", "content": "Привіт! Хто ти?"}],
    "max_tokens": 50,
    "stream": False
}).encode()
req = urllib.request.Request("http://llm-service:8004/v1/chat/completions", data=data, headers={"Content-Type": "application/json"})
resp = urllib.request.urlopen(req, timeout=60)
result = json.loads(resp.read())
llm_time = time.time() - start
usage = result.get('usage', {})
print(f"   Time: {llm_time:.2f}s | Tokens: {usage.get('total_tokens', '?')} total, {usage.get('completion_tokens', '?')} completion")

# 2. LLM streaming
print("\n2. LLM Streaming")
start = time.time()
data = json.dumps({
    "model": "consultant-uk",
    "messages": [{"role": "user", "content": "Які документи потрібні для вступу на бакалаврат?"}],
    "max_tokens": 100,
    "stream": True
}).encode()
req = urllib.request.Request("http://llm-service:8004/v1/chat/completions", data=data, headers={"Content-Type": "application/json"})
resp = urllib.request.urlopen(req, timeout=60)
chunks = 0
for line in resp:
    line = line.decode().strip()
    if line.startswith("data: ") and line != "data: [DONE]":
        try:
            chunk = json.loads(line[6:])
            if chunk.get("choices", [{}])[0].get("delta", {}).get("content"):
                chunks += 1
        except:
            pass
stream_time = time.time() - start
print(f"   Time: {stream_time:.2f}s | Chunks: {chunks}")

# 3. Embedding
print("\n3. Embedding")
start = time.time()
data = json.dumps({
    "model": "nomic-embed-text",
    "input": "Які документи потрібні для вступу?"
}).encode()
req = urllib.request.Request("http://llm-service:8004/v1/embeddings", data=data, headers={"Content-Type": "application/json"})
resp = urllib.request.urlopen(req, timeout=30)
emb_result = json.loads(resp.read())
embed_time = time.time() - start
emb_len = len(emb_result.get('data', [{}])[0].get('embedding', []))
print(f"   Time: {embed_time:.2f}s | Dim: {emb_len}")

# 4. TTS synthesis (cold - first time)
print("\n4. TTS Synthesis (cold)")
start = time.time()
data = json.dumps({
    "text": "Привіт! Я ваш AI-консультант університету. Чим можу допомогти?",
    "speaker": "mykyta",
    "speed": 1.0,
    "format": "wav"
}).encode()
req = urllib.request.Request("http://tts-service:8003/v1/tts", data=data, headers={"Content-Type": "application/json"})
resp = urllib.request.urlopen(req, timeout=30)
tts_time = time.time() - start
tts_data = resp.read()
print(f"   Time: {tts_time:.2f}s | Size: {len(tts_data) / 1024:.1f} KB")

# 5. TTS cache hit
print("\n5. TTS Cache Hit")
start = time.time()
req = urllib.request.Request("http://tts-service:8003/v1/tts", data=data, headers={"Content-Type": "application/json"})
resp = urllib.request.urlopen(req, timeout=30)
tts_cached_time = time.time() - start
tts_cached_data = resp.read()
print(f"   Time: {tts_cached_time:.3f}s | Speedup: {tts_time / max(tts_cached_time, 0.001):.1f}x")

# 6. TTS longer text
print("\n6. TTS Longer Text")
long_text = "Ласкаво просимо до Харківського національного університету імені В.Н. Каразіна! Ми пропонуємо широкий спектр освітніх програм на різних рівнях. Наші факультети охоплюють гуманітарні, природничі, технічні та економічні науки. Зверніться до нашого консультанта для отримання детальної інформації про вступ, необхідні документи та терміни подачі заяв."
start = time.time()
data_long = json.dumps({
    "text": long_text,
    "speaker": "mykyta",
    "speed": 1.0,
    "format": "wav"
}).encode()
req = urllib.request.Request("http://tts-service:8003/v1/tts", data=data_long, headers={"Content-Type": "application/json"})
resp = urllib.request.urlopen(req, timeout=60)
tts_long_time = time.time() - start
tts_long_data = resp.read()
# Calculate audio duration (16kHz, 16-bit mono WAV)
audio_dur = (len(tts_long_data) - 44) / (16000 * 2)  # subtract WAV header
print(f"   Time: {tts_long_time:.2f}s | Size: {len(tts_long_data) / 1024:.1f} KB | Audio duration: {audio_dur:.1f}s")
print(f"   RTF: {tts_long_time / max(audio_dur, 0.01):.2f}")

# 7. TTS health + cache
print("\n7. TTS Health")
req = urllib.request.Request("http://tts-service:8003/health")
resp = urllib.request.urlopen(req, timeout=5)
tts_health = json.loads(resp.read())
cache = tts_health.get('cache', {})
print(f"   Cache: {cache.get('files', 0)} files, {cache.get('total_size_mb', 0)} MB")

# 8. ChromaDB
print("\n8. ChromaDB Collections")
start = time.time()
req = urllib.request.Request("http://chromadb-service:8005/api/v1/collections")
resp = urllib.request.urlopen(req, timeout=5)
collections = json.loads(resp.read())
chroma_time = time.time() - start
total_chunks = 0
for c in collections:
    count = c.get('count', 0)
    total_chunks += count
    print(f"   - {c['name']}: {count} chunks")
print(f"   Total: {total_chunks} chunks | Time: {chroma_time:.3f}s")

# 9. RAG query
print("\n9. RAG Query")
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

# 10. Backend health
print("\n10. Backend Health")
start = time.time()
req = urllib.request.Request("http://backend:8000/health")
resp = urllib.request.urlopen(req, timeout=5)
backend_health = json.loads(resp.read())
backend_time = time.time() - start
print(f"   Time: {backend_time:.3f}s | Status: {backend_health.get('status')}")

print("\n" + "=" * 60)
print("=== PIPELINE TIMING ESTIMATE ===")
print("=" * 60)
print(f"LLM (non-stream):     {llm_time:.2f}s")
print(f"LLM (stream):         {stream_time:.2f}s")
print(f"Embedding:            {embed_time:.2f}s")
print(f"TTS (short, cold):    {tts_time:.2f}s")
print(f"TTS (short, cached):  {tts_cached_time:.3f}s")
print(f"TTS (long, RTF):      {tts_long_time / max(audio_dur, 0.01):.2f}")
print(f"RAG query:            {rag_time:.2f}s")
print(f"---")
p1 = llm_time + tts_time
p2 = llm_time + tts_cached_time
p3 = stream_time + tts_time
p4 = stream_time + tts_cached_time
p5 = rag_time + llm_time + tts_time
print(f"Full pipeline (non-stream):  {p1:.2f}s cold / {p2:.2f}s cached")
print(f"Full pipeline (stream):      {p3:.2f}s cold / {p4:.2f}s cached")
print(f"Full pipeline (RAG+LLM+TTS): {p5:.2f}s")
