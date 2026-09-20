import bpy
import os

# Check what's in scene
print("=== Objects ===")
for obj in bpy.data.objects:
    print(f"  {obj.name} ({obj.type})")

# Check available export operators
print("\n=== Export scene operators ===")
for name in dir(bpy.ops.export_scene):
    if not name.startswith('_'):
        print(f"  export_scene.{name}")

# Check VRM addon
print("\n=== Loaded addons ===")
for key in sorted(bpy.context.preferences.addons.keys()):
    if "vrm" in key.lower():
        print(f"  {key}")

# Try to find VRM export class
print("\n=== VRM operators ===")
for name in dir(bpy.ops):
    if "vrm" in name.lower():
        print(f"  bpy.ops.{name}")

# Check if there's a vrm export in a different namespace
print("\n=== Checking export_scene.vrm ===")
try:
    op = getattr(bpy.ops.export_scene, "vrm")
    print(f"  Found: {op}")
    print(f"  Dir: {[x for x in dir(op) if not x.startswith('_')]}")
except AttributeError as e:
    print(f"  Error: {e}")

# Check if addon module is loaded
print("\n=== Checking VRM module ===")
try:
    import importlib
    spec = importlib.util.find_spec("blender_vrm")
    print(f"  blender_vrm: {spec}")
except Exception as e:
    print(f"  blender_vrm error: {e}")

try:
    spec = importlib.util.find_spec("VRM_Addon_for_Blender")
    print(f"  VRM_Addon_for_Blender: {spec}")
except Exception as e:
    print(f"  VRM_Addon_for_Blender error: {e}")
