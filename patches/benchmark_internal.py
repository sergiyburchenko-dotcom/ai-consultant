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
req = urllib.request.Request("http://llm-service:11434/api/generate", data=data, headers={"Content-Type": "application/json"})
resp = urllib.request.urlopen(req, timeout=60)
result = json.loads(resp.read())
llm_time = time.time() - start
eval_count = result.get('eval_count', 0)
eval_dur_ns = result.get('eval_duration', 1)
tokens_per_sec = eval_count / eval_dur_ns * 1e9 if eval_dur_ns > 0 else 0
print(f"   Time: {llm_time:.2f}s")
print(f"   Eval rate: {tokens_per_sec:.1f} tokens/s")
print(f"   Tokens: {eval_count}")

# 2. TTS synthesis test
print("\n2. TTS Synthesis Test")
start = time.time()
data = json.dumps({
    "text": "Привіт! Я ваш AI-консультант університету. Чим можу допомогти?",
    "speaker": "mykyta",
    "speed": 1.0,
    "format": "wav"
}).encode()
req = urllib.request.Request("http://tts-service:8003/api/v1/synthesize", data=data, headers={"Content-Type": "application/json"})
resp = urllib.request.urlopen(req, timeout=30)
tts_time = time.time() - start
tts_data = resp.read()
tts_size = len(tts_data)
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
req = urllib.request.Request("http://tts-service:8003/api/v1/synthesize", data=data, headers={"Content-Type": "application/json"})
resp = urllib.request.urlopen(req, timeout=30)
tts_cached_time = time.time() - start
print(f"   Time: {tts_cached_time:.3f}s (cache hit)")
if tts_cached_time > 0:
    print(f"   Speedup: {tts_time / tts_cached_time:.1f}x")

# 4. STT test
print("\n4. STT Test (health check)")
start = time.time()
req = urllib.request.Request("http://stt-service:8002/health")
resp = urllib.request.urlopen(req, timeout=5)
stt_health = json.loads(resp.read())
stt_time = time.time() - start
print(f"   Time: {stt_time:.3f}s")
print(f"   Model: {stt_health.get('model_name')}, loaded: {stt_health.get('model_loaded')}")

print("\n=== Pipeline Timing Estimate ===")
total = llm_time + tts_time
print(f"LLM:  {llm_time:.2f}s")
print(f"TTS:  {tts_time:.2f}s")
print(f"Total (LLM+TTS): {total:.2f}s")
print(f"Current Avatar RTF estimate: {total:.2f}")
if total < 1.0:
    print("STATUS: UNDER 1.0 TARGET")
else:
    print(f"STATUS: OVER 1.0 TARGET by {total - 1.0:.2f}s")
