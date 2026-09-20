import json, urllib.request
# TTS cache stats
resp = urllib.request.urlopen("http://localhost:8003/health")
d = json.loads(resp.read())
cache = d.get("cache", {})
print(f"TTS Cache: {cache.get('files', 0)} files, {cache.get('total_size_mb', 0)} MB")
print(f"TTS Model: {d.get('model_version')}, loaded: {d.get('model_loaded')}")
