import json, sys, urllib.request

user = "admin"
pw = "c04b16cadf7a4642dd845c3808914c7755bb12141dd63c58a9d1e8ee3c13dd4c"
base = "http://localhost:3001/api"

def api(path):
    req = urllib.request.Request(base + path)
    import base64
    cred = base64.b64encode(f"{user}:{pw}".encode()).decode()
    req.add_header("Authorization", f"Basic {cred}")
    return json.loads(urllib.request.urlopen(req).read())

# List dashboards
dashboards = api("/search?type=dash-db")
print("=== DASHBOARDS ===")
for d in dashboards:
    print(f"  {d['uid']}: {d['title']}")

# Get infra dashboard panels
infra = api("/dashboards/uid/ai-consultant-infra")
panels = infra["dashboard"]["panels"]
print(f"\n=== INFRA DASHBOARD ({len(panels)} panels) ===")
for p in panels:
    if p["type"] == "row":
        print(f"\n  ROW: {p['title']}")
    else:
        targets = p.get("targets", [])
        exprs = [t.get("expr", "")[:80] for t in targets if t.get("expr")]
        print(f"  [{p['type']:10}] {p['title']}")
        for e in exprs:
            print(f"              {e}")

# Check available Prometheus metrics (sample)
print("\n=== KEY METRICS AVAILABLE ===")
try:
    metrics = api("/datasources/proxy/1/api/v1/label/__name__/values")
    names = sorted(metrics.get("data", []))
    keywords = ["container_", "node_", "nvidia_", "nginx_", "redis_", "postgres_", "up", "avatar", "stt", "tts", "llm"]
    for kw in keywords:
        matches = [n for n in names if kw in n.lower()]
        if matches:
            print(f"\n  [{kw}] ({len(matches)} metrics)")
            for m in matches[:5]:
                print(f"    {m}")
            if len(matches) > 5:
                print(f"    ... and {len(matches)-5} more")
except Exception as e:
    print(f"  Error: {e}")
