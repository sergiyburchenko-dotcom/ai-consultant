import json, struct, os

path = '/app/assets/vrm/default_head_avatar.vrm'
with open(path, 'rb') as f:
    magic = f.read(4)
    print('Magic:', magic)
    version = struct.unpack('<I', f.read(4))[0]
    total_len = struct.unpack('<I', f.read(4))[0]
    print('Version:', version, 'Total length:', total_len)
    json_len = struct.unpack('<I', f.read(4))[0]
    json_type = f.read(4)
    print('JSON chunk len:', json_len, 'type:', json_type)
    json_data = f.read(json_len)
    d = json.loads(json_data)
    print('meshes:', len(d.get('meshes', [])))
    for i, m in enumerate(d.get('meshes', [])):
        for p in m.get('primitives', []):
            attrs = p.get('attributes', {})
            idx_acc = d['accessors'][p['indices']]
            pos_idx = attrs.get('POSITION', 0)
            pos_acc = d['accessors'][pos_idx]
            print(f'  mesh[{i}] triangles: {idx_acc["count"]//3}, vertices: {pos_acc["count"]}')
    print('total accessors:', len(d.get('accessors', [])))
    for i, a in enumerate(d.get('accessors', [])[:5]):
        print(f'  accessor[{i}]: {a.get("name","")} type={a.get("type","")} count={a.get("count",0)}')
