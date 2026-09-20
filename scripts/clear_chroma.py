import httpx

r = httpx.get("http://chromadb:8000/api/v1/collections")
for c in r.json():
    if c['name'].startswith('kb_'):
        d = httpx.delete(f"http://chromadb:8000/api/v1/collections/{c['id']}")
        print(f"Delete {c['name']} (id={c['id']}): status={d.status_code} body={d.text[:100]}")
