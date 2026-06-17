import urllib.request, json

# Test TTS with correct endpoint
data = json.dumps({
    "text": "Університет має 13 гуртожитків.",
    "speaker": "uk_ua_female_1"
}).encode()

req = urllib.request.Request(
    'http://localhost:8003/v1/tts',
    data=data,
    headers={'Content-Type': 'application/json'}
)

try:
    resp = urllib.request.urlopen(req, timeout=30)
    audio_data = resp.read()
    print(f"TTS Response: {len(audio_data)} bytes, Content-Type: {resp.headers.get('Content-Type')}")
    with open('/tmp/test_tts.wav', 'wb') as f:
        f.write(audio_data)
    print("Saved to /tmp/test_tts.wav")
except Exception as e:
    print(f"Error: {e}")
    if hasattr(e, 'read'):
        print("Body:", e.read().decode()[:500])
