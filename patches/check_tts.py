import urllib.request, json
try:
    r = urllib.request.urlopen("http://tts-service:8003/")
    print("ROOT:", r.read().decode()[:500])
except Exception as e:
    print("ROOT ERR:", e)

# Check various endpoints
for path in ["/api/v1/synthesize", "/v1/synthesize", "/synthesize", "/api/v1/tts", "/tts"]:
    try:
        r = urllib.request.urlopen("http://tts-service:8003" + path)
        print(f"OK {path}: {r.status}")
    except urllib.error.HTTPError as e:
        print(f"ERR {path}: {e.code} - {e.read().decode()[:100]}")
    except Exception as e:
        print(f"ERR {path}: {e}")

# Check the actual URL used in backend
try:
    r = urllib.request.urlopen("http://tts-service:8003/health")
    print("HEALTH:", r.read().decode()[:200])
except Exception as e:
    print("HEALTH ERR:", e)
