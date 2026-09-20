import struct
with open('/workspace/output/56edbb41/0/mesh.glb', 'rb') as f:
    magic = f.read(4)
    print('Magic:', magic)
    version = struct.unpack('<I', f.read(4))[0]
    print('Version:', version)
    length = struct.unpack('<I', f.read(4))[0]
    print('Total length:', length)
    chunk_len = struct.unpack('<I', f.read(4))[0]
    print('JSON chunk length:', chunk_len)
    chunk_type = f.read(4)
    print('Chunk type:', chunk_type)
    json_data = f.read(min(chunk_len, 200))
    print('JSON starts with:', json_data[:200])
