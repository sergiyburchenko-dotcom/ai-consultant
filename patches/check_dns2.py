import socket
hosts = ["avatar-service", "stt-service", "llm-service", "tts-service", "chromadb", "backend"]
for h in hosts:
    try:
        addr = socket.getaddrinfo(h, 8000, socket.AF_INET, socket.SOCK_STREAM)
        print(f"OK   {h} -> {addr[0][4][0]}")
    except Exception as e:
        print(f"FAIL {h} -> {e}")
