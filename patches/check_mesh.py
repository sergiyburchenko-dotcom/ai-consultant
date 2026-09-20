import json, struct

path = '/workspace/output/56edbb41/0/mesh.glb'
with open(path, 'rb') as f:
    f.read(12)
    cl = struct.unpack('<I', f.read(4))[0]
    f.read(4)
    d = json.loads(f.read(cl))
    print('meshes:', len(d.get('meshes', [])))
    for m in d.get('meshes', []):
        for p in m.get('primitives', []):
            attrs = p.get('attributes', {})
            idx_acc = d['accessors'][p['indices']]
            pos_acc = d['accessors'][attrs.get('POSITION', 0)]
            print(f'  triangles: {idx_acc["count"]//3}, vertices: {pos_acc["count"]}')
