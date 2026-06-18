path = '/workspace/TripoSR/tsr/models/nerf_renderer.py'
with open(path, 'r') as fh:
    content = fh.read()
old = """    positions = scale_tensor(
            positions, (-self.cfg.radius, self.cfg.radius), (-1, 1)
        )

        def _query_chunk(x):"""
new = """    positions = scale_tensor(
            positions, (-self.cfg.radius, self.cfg.radius), (-1, 1)
        )
        positions = positions.to(triplane.device)

        def _query_chunk(x):"""
content = content.replace(old, new)
with open(path, 'w') as fh:
    fh.write(content)
print('Patched nerf_renderer.py')
