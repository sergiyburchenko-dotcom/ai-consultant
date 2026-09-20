import urllib.request, json

# Test various endpoints on the LLM wrapper
endpoints = [
    ("http://llm-service:8004/", "GET"),
    ("http://llm-service:8004/health", "GET"),
    ("http://llm-service:8004/v1/models", "GET"),
    ("http://llm-service:8004/api/v1/models", "GET"),
    ("http://llm-service:8004/v1/chat/completions", "POST"),
    ("http://llm-service:8004/api/v1/chat/completions", "POST"),
    ("http://llm-service:8004/api/generate", "POST"),
]

for url, method in endpoints:
    try:
        if method == "POST":
            data = json.dumps({"model": "consultant-uk", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 5}).encode()
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
        else:
            req = urllib.request.Request(url)
        resp = urllib.request.urlopen(req, timeout=5)
        print(f"OK  {method} {url} -> {resp.status}: {resp.read().decode()[:200]}")
    except urllib.error.HTTPError as e:
        body = e.read().decode()[:200] if hasattr(e, 'read') else ''
        print(f"ERR {method} {url} -> {e.code}: {body}")
    except Exception as e:
        print(f"ERR {method} {url} -> {e}")
