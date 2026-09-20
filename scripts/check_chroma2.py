import httpx

r = httpx.get("http://chromadb:8000/api/v1/collections")
print(f"Collections remaining: {len(r.json())}")
for c in r.json():
    if c['name'].startswith('kb_'):
        print(f"  {c['name']}")
