import json, struct

for name, path in [("testgen_fixed", "/tmp/fixed.vrm"), ("testgen_orig", "/workspace/output/c632303f/0/mesh.glb")]:
    try:
        with open(path, "rb") as f:
            f.read(12)
            chunk_len = struct.unpack("<I", f.read(4))[0]
            f.read(4)
            data = json.loads(f.read(chunk_len))
    except Exception as e:
        print(f"=== {name}: ERROR {e} ===")
        continue

    print(f"=== {name} ===")
    accessors = data.get("accessors", [])
    for a in accessors:
        if a.get("type") == "VEC3":
            min_v = a.get("min")
            max_v = a.get("max")
            if min_v and max_v:
                sizes = [max_v[i]-min_v[i] for i in range(3)]
                center = [(min_v[i]+max_v[i])/2 for i in range(3)]
                print(f"  VEC3 count={a.get('count')} min={[round(x,3) for x in min_v]} max={[round(x,3) for x in max_v]} center={[round(x,3) for x in center]} sizes={[round(x,3) for x in sizes]}")

    nodes = data.get("nodes", [])
    meshes = data.get("meshes", [])
    print(f"  Nodes: {len(nodes)}, Meshes: {len(meshes)}")
    for i, n in enumerate(nodes):
        t = n.get("translation")
        s = n.get("scale")
        mesh = n.get("mesh")
        if t or s or mesh is not None:
            extra = f" mesh={mesh}" if mesh is not None else ""
            if t:
                extra += f" t=[{t[0]:.3f},{t[1]:.3f},{t[2]:.3f}]"
            if s:
                extra += f" s=[{s[0]:.3f},{s[1]:.3f},{s[2]:.3f}]"
            print(f"  node[{i}] {n.get('name','?')}{extra}")

    materials = data.get("materials", [])
    print(f"  Materials: {len(materials)}")
    for i, m in enumerate(materials):
        pbr = m.get("pbrMetallicRoughness", {})
        bc = pbr.get("baseColorFactor")
        tex = pbr.get("baseColorTexture")
        print(f"  mat[{i}] {m.get('name','?')}: color={bc}, texture={'yes' if tex else 'no'}")
    print()
