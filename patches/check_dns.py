import subprocess, json

# Check which DNS names resolve from orchestrator
hosts = ["llm-service", "tts-service", "stt", "chromadb", "backend", "avatar", "redis", "postgres"]
for h in hosts:
    try:
        import socket
        addr = socket.getaddrinfo(h, 8000, socket.AF_INET, socket.SOCK_STREAM)
        print(f"OK   {h} -> {addr[0][4][0]}")
    except Exception as e:
        print(f"FAIL {h} -> {e}")
