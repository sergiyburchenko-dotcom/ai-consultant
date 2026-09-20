import urllib.request, json
req = urllib.request.Request("http://chromadb:8000/api/v1/collections")
resp = urllib.request.urlopen(req, timeout=5)
collections = json.loads(resp.read())
total = 0
for c in collections:
    count = c.get('count', 0)
    total += count
    print(f"  {c['name']}: {count} chunks")
print(f"\nTotal: {total} chunks")
