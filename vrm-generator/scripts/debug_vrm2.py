import bpy
import os

# Import GLB first
glb_path = "/workspace/output/d3280ad9/0/mesh.glb"
if os.path.exists(glb_path):
    print(f"=== Importing GLB: {glb_path} ===")
    bpy.ops.import_scene.gltf(filepath=glb_path)
    print(f"Objects: {[o.name for o in bpy.data.objects]}")

# Try export_scene.vrm
print("\n=== Trying export_scene.vrm poll ===")
op = getattr(bpy.ops.export_scene, "vrm")
print(f"poll result: {op.poll()}")

# Check operator properties
print("\n=== Operator RNA type ===")
rna = op.get_rna_type()
for prop in rna.properties:
    if not prop.identifier.startswith('_'):
        print(f"  {prop.identifier}: {prop.type} (default={prop.default})")

# Try with minimal params
print("\n=== Trying export ===")
out_path = "/workspace/output/d3280ad9/0/test.vrm"
try:
    result = bpy.ops.export_scene.vrm(filepath=out_path)
    print(f"Result: {result}")
except Exception as e:
    print(f"Error: {e}")
    # Try to see what poll says
    try:
        print(f"Poll after error: {op.poll()}")
    except Exception as e2:
        print(f"Poll error: {e2}")
