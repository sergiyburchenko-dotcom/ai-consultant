import urllib.request, json
resp = urllib.request.urlopen('http://localhost:8000/openapi.json')
data = json.loads(resp.read().decode())
paths = list(data['paths'].keys())
for p in paths[:20]:
    methods = list(data['paths'][p].keys())
    print(f"{p}: {methods}")
