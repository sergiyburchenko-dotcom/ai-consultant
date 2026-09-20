import json, struct, sys

for name in ["testgen", "default"]:
    path = f"/tmp/{name}.vrm"
    with open(path, "rb") as f:
        f.read(12)
        chunk_len = struct.unpack("<I", f.read(4))[0]
        f.read(4)
        data = json.loads(f.read(chunk_len))

    materials = data.get("materials", [])
    meshes = data.get("meshes", [])
    accessors = data.get("accessors", [])

    print(f"=== {name} ===")
    print(f"Materials: {len(materials)}")
    for i, mat in enumerate(materials):
        pbr = mat.get("pbrMetallicRoughness", {})
        base_color = pbr.get("baseColorFactor", None)
        tex = pbr.get("baseColorTexture", None)
        print(f"  [{i}] {mat.get('name', 'unnamed')}: color={base_color}, texture={'yes' if tex else 'no'}")

    print(f"Meshes: {len(meshes)}")
    for i, mesh in enumerate(meshes):
        prims = mesh.get("primitives", [])
        print(f"  [{i}] {mesh.get('name', 'unnamed')}: {len(prims)} primitives")
        for j, prim in enumerate(prims):
            attrs = list(prim.get("attributes", {}).keys())
            mat_idx = prim.get("material", -1)
            print(f"    prim[{j}]: material={mat_idx}, attrs={attrs}")

    normals = [a for a in accessors if a.get("type") == "VEC3" and "NORMAL" in str(a)]
    print(f"Normal accessors: {len(normals)}")
    print()
