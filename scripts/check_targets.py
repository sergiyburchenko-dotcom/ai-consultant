import json
d = json.load(open("/tmp/targets.json"))
for t in d["data"]["activeTargets"]:
    h = t["health"]
    j = t["labels"].get("job", "?")
    err = t.get("lastError", "")[:80]
    print(f"{h:6} {j:30} {err}")
