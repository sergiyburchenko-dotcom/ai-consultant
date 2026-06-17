import urllib.request, json

# Test orchestrate endpoint
data = json.dumps({
    "message": "Скільки гуртожитків в університеті?",
    "session_id": "test-pipeline-001"
}).encode()

req = urllib.request.Request(
    'http://localhost:8000/orchestrate',
    data=data,
    headers={'Content-Type': 'application/json'}
)

try:
    resp = urllib.request.urlopen(req, timeout=60)
    result = json.loads(resp.read().decode())
    print("Response:", json.dumps(result, ensure_ascii=False, indent=2)[:2000])
except Exception as e:
    print(f"Error: {e}")
    if hasattr(e, 'read'):
        print("Body:", e.read().decode()[:500])
