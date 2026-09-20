import urllib.request, json

resp = urllib.request.urlopen("http://localhost:8000/api/v1/collections", timeout=5)
collections = json.loads(resp.read())
total = 0
for c in collections:
    count = c.get('count', 0)
    total += count
    print(f"  {c['name']}: {count} chunks, id={c.get('id')}")
print(f"\nTotal: {total} chunks")
