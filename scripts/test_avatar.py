import urllib.request, json

TOKEN = "6277942464a91f94b34a88bbd58bb8689cb70b6c26e4dfa6f482dd9825df82af"

# Test avatar animation with auth
data = json.dumps({
    "audio_path": "/tmp/test_tts.wav",
    "avatar_id": "consultant_avatar"
}).encode()

req = urllib.request.Request(
    'http://localhost:8001/api/v1/animate/from-audio',
    data=data,
    headers={
        'Content-Type': 'application/json',
        'X-Internal-Token': TOKEN
    }
)

try:
    resp = urllib.request.urlopen(req, timeout=120)
    result = json.loads(resp.read().decode())
    print(f"Avatar Response: {json.dumps(result, ensure_ascii=False)[:1000]}")
except Exception as e:
    print(f"Error: {e}")
    if hasattr(e, 'read'):
        print("Body:", e.read().decode()[:500])
