import json, struct
f = open('/tmp/head.glb', 'rb')
magic = f.read(4)
ver = struct.unpack('<I', f.read(4))[0]
length = struct.unpack('<I', f.read(4))[0]
chunk_len = struct.unpack('<I', f.read(4))[0]
f.read(4)
data = json.loads(f.read(chunk_len))

mesh = data['meshes'][0]
prim = mesh['primitives']
for i, p in enumerate(prim):
    attrs = list(p.get('attributes', {}).keys())
    mat_idx = p.get('material', -1)
    print(f'Prim[{i}]: attrs={attrs} material={mat_idx}')

# Check accessors for bounds
accessors = data.get('accessors', [])
for i, a in enumerate(accessors):
    if a.get('type') == 'VEC3' and a.get('max') is not None:
        name = data.get('bufferViews', [{}])[a.get('bufferView', 0)]
        print(f'Accessor[{i}]: type={a["type"]} count={a["count"]} max={[round(x,3) for x in a["max"]]} min={[round(x,3) for x in a["min"]]}')
        if i > 5:
            break
