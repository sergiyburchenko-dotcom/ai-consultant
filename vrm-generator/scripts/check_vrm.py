import json, struct

for name, path in [("fixed2", "/tmp/fixed2.vrm")]:
    try:
        with open(path, "rb") as f:
            f.read(12)
            chunk_len = struct.unpack("<I", f.read(4))[0]
            f.read(4)
            data = json.loads(f.read(chunk_len))
    except Exception as e:
        print(f"=== {name}: ERROR {e} ===")
        continue

    meshes = data.get("meshes", [])
    nodes = data.get("nodes", [])
    materials = data.get("materials", [])
    print(f"=== {name}: Meshes={len(meshes)}, Nodes={len(nodes)}, Materials={len(materials)} ===")

    for i, n in enumerate(nodes):
        mesh = n.get("mesh")
        if mesh is not None:
            t = n.get("translation")
            s = n.get("scale")
            extra = f"mesh={mesh}"
            if t:
                extra += f" t=[{t[0]:.3f},{t[1]:.3f},{t[2]:.3f}]"
            if s:
                extra += f" s=[{s[0]:.3f},{s[1]:.3f},{s[2]:.3f}]"
            print(f"  node[{i}] {n.get('name','?')} {extra}")

    for i, m in enumerate(materials):
        pbr = m.get("pbrMetallicRoughness", {})
        bc = pbr.get("baseColorFactor")
        print(f"  mat[{i}] {m.get('name','?')}: color={bc}")

    accessors = data.get("accessors", [])
    for a in accessors:
        if a.get("type") == "VEC3":
            min_v = a.get("min")
            max_v = a.get("max")
            if min_v and max_v:
                sizes = [max_v[j]-min_v[j] for j in range(3)]
                center = [(min_v[j]+max_v[j])/2 for j in range(3)]
                print(f"  VEC3 count={a.get('count')} center={[round(x,3) for x in center]} sizes={[round(x,3) for x in sizes]}")
