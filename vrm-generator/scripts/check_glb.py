import json, struct

path = "/workspace/output/c632303f/0/mesh.glb"
with open(path, "rb") as f:
    f.read(12)
    cl = struct.unpack("<I", f.read(4))[0]
    f.read(4)
    d = json.loads(f.read(cl))

print(f"skins: {len(d.get('skins', []))}")
print(f"nodes: {len(d.get('nodes', []))}")
print(f"meshes: {len(d.get('meshes', []))}")

for i, n in enumerate(d.get("nodes", [])):
    skin = n.get("skin")
    mesh = n.get("mesh")
    children = n.get("children", [])
    extra = ""
    if mesh is not None:
        extra += f" mesh={mesh}"
    if skin is not None:
        extra += f" skin={skin}"
    if children:
        extra += f" children={children}"
    print(f"  node[{i}] {n.get('name', '?')}{extra}")

for i, s in enumerate(d.get("skins", [])):
    print(f"  skin[{i}]: joints={s.get('joints', [])}, skeleton={s.get('skeleton')}")

accessors = d.get("accessors", [])
for a in accessors:
    if "JOINTS" in str(a) or "WEIGHTS" in str(a):
        print(f"  accessor: type={a.get('type')} componentType={a.get('componentType')} count={a.get('count')} bufferView={a.get('bufferView')}")
