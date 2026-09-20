import bpy
import os

# Import GLB
glb_path = "/workspace/output/d3280ad9/0/mesh.glb"
print(f"=== Importing GLB: {glb_path} ===")
bpy.ops.import_scene.gltf(filepath=glb_path)
print(f"Objects: {[o.name for o in bpy.data.objects]}")

# Export VRM
out_path = "/workspace/output/d3280ad9/0/test.vrm"
print(f"\n=== Exporting VRM: {out_path} ===")
result = bpy.ops.export_scene.vrm(filepath=out_path)
print(f"Result: {result}")

if os.path.exists(out_path):
    size = os.path.getsize(out_path)
    print(f"Success: {out_path} ({size} bytes)")
else:
    print("ERROR: VRM file not created")
