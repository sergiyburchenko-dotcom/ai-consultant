import urllib.request, json

# Check TTS API
resp = urllib.request.urlopen('http://localhost:8003/openapi.json')
data = json.loads(resp.read().decode())
paths = list(data['paths'].keys())
for p in paths[:10]:
    methods = list(data['paths'][p].keys())
    print(f"{p}: {methods}")
