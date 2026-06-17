import urllib.request, json

resp = urllib.request.urlopen('http://chromadb:8000/api/v1/collections')
data = json.loads(resp.read().decode())
for c in data:
    if c['name'].startswith('kb_'):
        cid = c['id']
        try:
            resp2 = urllib.request.urlopen(f'http://chromadb:8000/api/v1/collections/{cid}/count')
            count = json.loads(resp2.read().decode())
            print(f"{c['name']}: {count} chunks")
        except Exception as e:
            print(f"{c['name']}: error - {e}")
