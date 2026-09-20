import httpx

r = httpx.get("http://chromadb:8000/api/v1/collections")
for c in r.json():
    if c['name'].startswith('kb_'):
        cid = c['id']
        try:
            r2 = httpx.get(f"http://chromadb:8000/api/v1/collections/{cid}/count")
            print(f"{c['name']}: {r2.json()} chunks")
        except:
            print(f"{c['name']}: count unavailable")
