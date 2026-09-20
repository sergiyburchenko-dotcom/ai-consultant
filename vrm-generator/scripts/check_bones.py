import json, struct

for name in ["testgen", "default"]:
    with open(f"/tmp/{name}.vrm", "rb") as f:
        f.read(12)
        chunk_len = struct.unpack("<I", f.read(4))[0]
        f.read(4)
        data = json.loads(f.read(chunk_len))
        vrm = data.get("extensions", {}).get("VRM", {})
        humanoid = vrm.get("humanoid", {})
        bones = humanoid.get("humanBones", [])
        print(f"{name}: {len(bones)} bones")
        for b in bones[:5]:
            print(f"  {b.get('bone')}: node={b.get('node')}")
        meta = vrm.get("meta", {})
        print(f"  title: {meta.get('title', 'N/A')}")
        print()
