import bpy, os, sys, urllib.request

def setup_vrm_addon():
    addon_dir = os.path.expanduser("~/.blender_addons")
    os.makedirs(addon_dir, exist_ok=True)
    addon_zip = os.path.join(addon_dir, "VRM_Addon_for_Blender-release.zip")
    if not os.path.exists(addon_zip):
        url = (
            "https://github.com/saturday06/VRM_Addon_for_Blender/"
            "raw/release-archive/VRM_Addon_for_Blender-release.zip"
        )
        urllib.request.urlretrieve(url, addon_zip)
    bpy.ops.preferences.addon_install(overwrite=True, filepath=addon_zip)
    bpy.ops.preferences.addon_enable(module="VRM_Addon_for_Blender-release")
    bpy.ops.wm.save_userpref()

argv = sys.argv
args = argv[argv.index("--") + 1:] if "--" in argv else []
glb_path = args[0]

setup_vrm_addon()

print(f"[VRM] Importing GLB: {glb_path}")
bpy.ops.import_scene.gltf(filepath=glb_path)

print(f"\n=== Objects ({len(bpy.data.objects)}) ===")
for obj in bpy.data.objects:
    print(f"  {obj.name} type={obj.type}")
    if obj.type == "MESH":
        mats = obj.data.materials
        print(f"    materials: {len(mats)}")
        for m in mats:
            print(f"      {m.name} use_nodes={m.use_nodes}")

print(f"\n=== Materials ({len(bpy.data.materials)}) ===")
for mat in bpy.data.materials:
    print(f"  {mat.name} use_nodes={mat.use_nodes}")
    if mat.use_nodes:
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                base = node.inputs.get("Base Color")
                if base:
                    print(f"    Base Color: {base.default_value[:3]} linked={base.is_linked}")
