import json, struct
f = open('/tmp/head.glb', 'rb')
magic = f.read(4)
ver = struct.unpack('<I', f.read(4))[0]
length = struct.unpack('<I', f.read(4))[0]
print(f'GLB version={ver} size={length}')
chunk_len = struct.unpack('<I', f.read(4))[0]
f.read(4)
data = json.loads(f.read(chunk_len))
meshes = data.get('meshes', [])
materials = data.get('materials', [])
nodes = data.get('nodes', [])
print(f'Meshes: {len(meshes)}, Materials: {len(materials)}, Nodes: {len(nodes)}')
for i, m in enumerate(materials):
    pbr = m.get('pbrMetallicRoughness', {})
    base = pbr.get('baseColorFactor', 'none')
    tex = 'yes' if pbr.get('baseColorTexture') else 'no'
    alpha = m.get('alphaMode', 'OPAQUE')
    name = m.get('name', '?')
    print(f'  Mat[{i}]: name={name} color={base} tex={tex} alpha={alpha}')
for i, n in enumerate(nodes[:10]):
    print(f'  Node[{i}]: name={n.get("name","?")} mesh={n.get("mesh","none")}')
