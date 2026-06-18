path = '/workspace/TripoSR/tsr/bake_texture.py'
with open(path, 'r') as fh:
    content = fh.read()
old = 'rgb_f = queried_grid["color"].numpy().reshape(-1, 3)'
new = 'rgb_f = queried_grid["color"].cpu().numpy().reshape(-1, 3)'
content = content.replace(old, new)
with open(path, 'w') as fh:
    fh.write(content)
print('Patched bake_texture.py')
