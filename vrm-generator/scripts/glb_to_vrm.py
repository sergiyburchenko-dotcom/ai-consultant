"""Blender headless script: GLB → VRM conversion.

Usage:
  blender -b -P glb_to_vrm.py -- input.glb output.vrm
"""
import os
import sys
import urllib.request


def setup_vrm_addon():
    """Install and enable VRM Add-on for Blender."""
    import bpy
    addon_dir = os.path.expanduser("~/.blender_addons")
    os.makedirs(addon_dir, exist_ok=True)
    addon_zip = os.path.join(addon_dir, "VRM_Addon_for_Blender-release.zip")

    if not os.path.exists(addon_zip):
        print("[VRM] Downloading VRM Add-on...")
        url = (
            "https://github.com/saturday06/VRM_Addon_for_Blender/"
            "raw/release-archive/VRM_Addon_for_Blender-release.zip"
        )
        urllib.request.urlretrieve(url, addon_zip)
        print("[VRM] Downloaded.")

    bpy.ops.preferences.addon_install(overwrite=True, filepath=addon_zip)
    bpy.ops.preferences.addon_enable(module="VRM_Addon_for_Blender-release")
    bpy.ops.wm.save_userpref()
    print("[VRM] Add-on enabled.")


def glb_to_vrm(glb_path: str, vrm_path: str):
    """Convert GLB file to VRM format."""
    import bpy

    # Import GLB
    print(f"[VRM] Importing GLB: {glb_path}")
    bpy.ops.import_scene.gltf(filepath=glb_path)

    # Verify something was imported
    if not bpy.data.objects:
        raise RuntimeError("No objects imported from GLB")

    print(f"[VRM] Imported {len(bpy.data.objects)} objects")

    # Export as VRM 0.x
    print(f"[VRM] Exporting VRM: {vrm_path}")
    try:
        bpy.ops.export_scene.vrm(
            filepath=vrm_path,
            export_invisibles=False,
            export_only_selections=False,
        )
    except TypeError as e:
        # Fallback: try without extra params
        print(f"[VRM] Retrying export without params: {e}")
        bpy.ops.export_scene.vrm(filepath=vrm_path)

    if not os.path.exists(vrm_path):
        raise RuntimeError(f"VRM file not created: {vrm_path}")

    size_mb = os.path.getsize(vrm_path) / (1024 * 1024)
    print(f"[VRM] Exported: {vrm_path} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    argv = sys.argv
    args = argv[argv.index("--") + 1:] if "--" in argv else []

    if len(args) < 2:
        print("Usage: blender -b -P glb_to_vrm.py -- input.glb output.vrm")
        sys.exit(1)

    glb_path = args[0]
    vrm_path = args[1]

    if not os.path.exists(glb_path):
        print(f"Error: GLB file not found: {glb_path}")
        sys.exit(1)

    setup_vrm_addon()
    glb_to_vrm(glb_path, vrm_path)
