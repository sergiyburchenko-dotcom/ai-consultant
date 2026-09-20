import httpx
try:
    r = httpx.get("http://llm-service:11434/api/tags", timeout=5)
    print(f"LLM: {r.status_code} - {r.text[:100]}")
except Exception as e:
    print(f"LLM: ERROR - {e}")

try:
    r = httpx.get("http://tts-service:8003/health", timeout=5)
    print(f"TTS: {r.status_code} - {r.text[:100]}")
except Exception as e:
    print(f"TTS: ERROR - {e}")

try:
    r = httpx.get("http://stt-service:8002/health", timeout=5)
    print(f"STT: {r.status_code} - {r.text[:100]}")
except Exception as e:
    print(f"STT: ERROR - {e}")
