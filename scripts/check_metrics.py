import json, urllib.request

base = "http://localhost:9090/api/v1"

def api(path):
    return json.loads(urllib.request.urlopen(base + path).read())

# Get available metric names
metrics = api("/label/__name__/values")
names = sorted(metrics.get("data", []))
print(f"Total metrics: {len(names)}")

keywords = ["container_", "node_", "nvidia_", "nginx_", "redis_", "postgres_", "up", "avatar", "stt", "tts", "llm", "orchestrat", "cadvisor", "alert"]
for kw in keywords:
    matches = [n for n in names if kw in n.lower()]
    if matches:
        print(f"\n[{kw}] ({len(matches)} metrics)")
        for m in matches[:8]:
            print(f"  {m}")
        if len(matches) > 8:
            print(f"  ... and {len(matches)-8} more")
