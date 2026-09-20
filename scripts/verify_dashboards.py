import json, urllib.request, base64

cred = base64.b64encode(b"admin:c04b16cadf7a4642dd845c3808914c7755bb12141dd63c58a9d1e8ee3c13dd4c").decode()
req = urllib.request.Request("http://localhost:3001/api/search?type=dash-db")
req.add_header("Authorization", f"Basic {cred}")
data = json.loads(urllib.request.urlopen(req).read())
print(f"Dashboards ({len(data)}):")
for d in data:
    print(f"  uid={d['uid']}  title={d['title']}  id={d['id']}")

# Verify each one is loadable
for d in data:
    uid = d["uid"]
    req2 = urllib.request.Request(f"http://localhost:3001/api/dashboards/uid/{uid}")
    req2.add_header("Authorization", f"Basic {cred}")
    try:
        resp = json.loads(urllib.request.urlopen(req2).read())
        panels = resp.get("dashboard", {}).get("panels", [])
        print(f"  OK: {uid} ({len(panels)} panels)")
    except Exception as e:
        print(f"  FAIL: {uid}: {e}")
