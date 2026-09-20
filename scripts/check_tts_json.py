import json
with open('/tmp/test_tts.wav', 'r') as f:
    d = json.load(f)
print("Keys:", list(d.keys())[:10])
for k, v in d.items():
    if isinstance(v, str) and len(v) > 100:
        print(f"{k}: (string, {len(v)} chars)")
    elif isinstance(v, list):
        print(f"{k}: (list, {len(v)} items)")
    else:
        print(f"{k}: {v}")
