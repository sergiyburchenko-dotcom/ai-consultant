import json
import urllib.request
import base64
import sys

user = "admin"
pw = "c04b16cadf7a4642dd845c3808914c7755bb12141dd63c58a9d1e8ee3c13dd4c"
base = "http://localhost:3001/api"

def api(path, method="GET", data=None):
    cred = base64.b64encode(f"{user}:{pw}".encode()).decode()
    req = urllib.request.Request(base + path, method=method)
    req.add_header("Authorization", f"Basic {cred}")
    req.add_header("Content-Type", "application/json")
    if data:
        req.data = json.dumps(data).encode()
    return json.loads(urllib.request.urlopen(req).read())

# Step 1: Delete ALL dashboards via DB proxy (force)
# We need to use the internal DB API
print("=== Step 1: Check current state ===")
search = api("/search?type=dash-db")
print(f"Found {len(search)} dashboards:")
for d in search:
    print(f"  id={d['id']} uid={d['uid']} title={d['title']}")

# Step 2: Use search to find all IDs, then delete provisioned dashboards
# Provisioned dashboards can't be deleted via API, so we need to restart Grafana with clean DB
print("\n=== Step 2: Delete dashboard files, restart Grafana ===")
sys.exit(0)
