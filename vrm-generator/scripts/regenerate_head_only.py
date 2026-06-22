"""Regenerate default_head_avatar as head-only using crop.

Usage (inside vrm-generator container):
  blender -b -P regenerate_head_only.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from glb_to_vrm import (
    crop_to_head,
    get_mesh_bounds,
    setup_rigify,
    add_arkit_blendshapes,
    parent_with_auto_weights,
    setup_vrm_addon,
)


def create_head_only_armature(mesh_obj):
    """Create minimal armature for head-only mesh: Spine -> Chest -> Neck -> Head."""
    import bpy, mathutils

    xmin, xmax, ymin, ymax, zmin, zmax = get_mesh_bounds(mesh_obj)
    cx = (xmin + xmax) / 2
    cy = (ymin + ymax) / 2
    height = zmax - zmin
    width = xmax - xmin

    print(f"[RIG] Mesh bounds: height={height:.3f}, width={width:.3f}")
    print(f"[RIG] Mesh center: ({cx:.3f}, {cy:.3f}, {(zmin+zmax)/2:.3f})")

    arm_data = bpy.data.armatures.new("Armature")
    arm_obj = bpy.data.objects.new("Armature", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)

    bpy.ops.object.mode_set(mode="EDIT")

    h = height
    spine_x = cx
    spine_y = cy

    bones = arm_data.edit_bones

    def make_bone(name, head_pos, tail_pos, parent_name=None):
        b = bones.new(name)
        b.head = mathutils.Vector(head_pos)
        b.tail = mathutils.Vector(tail_pos)
        if parent_name and parent_name in bones:
            b.parent = bones[parent_name]
            b.use_connect = False
        return b

    # Head-only spine chain: Spine -> Chest -> Neck -> Head
    z_spine = zmin
    z_chest = zmin + h * 0.3
    z_neck = zmin + h * 0.55
    z_head = zmin + h * 0.70
    z_head_top = zmax

    make_bone("Spine",
              (spine_x, spine_y, z_spine),
              (spine_x, spine_y, z_chest))

    make_bone("Chest",
              (spine_x, spine_y, z_chest),
              (spine_x, spine_y, z_neck),
              "Spine")

    make_bone("Neck",
              (spine_x, spine_y, z_neck),
              (spine_x, spine_y, z_head),
              "Chest")

    make_bone("Head",
              (spine_x, spine_y, z_head),
              (spine_x, spine_y, z_head_top),
              "Neck")

    # Eye bones
    eye_y = z_head + (z_head_top - z_head) * 0.4
    eye_sep = width * 0.12
    make_bone("LeftEye",
              (spine_x - eye_sep, spine_y, eye_y),
              (spine_x - eye_sep, spine_y + 0.01, eye_y),
              "Head")
    make_bone("RightEye",
              (spine_x + eye_sep, spine_y, eye_y),
              (spine_x + eye_sep, spine_y + 0.01, eye_y),
              "Head")

    # Jaw bone (for lip-sync)
    jaw_y = z_head + (z_head_top - z_head) * 0.1
    make_bone("Jaw",
              (spine_x, spine_y, jaw_y),
              (spine_x, spine_y, jaw_y - 0.02),
              "Head")

    bpy.ops.object.mode_set(mode="OBJECT")

    print(f"[RIG] Created head-only armature with {len(arm_data.bones)} bones")
    return arm_obj


def setup_vrm_humanoid_head_only(arm_obj):
    """Configure VRM humanoid bone mapping for head-only."""
    import bpy

    bone_mapping = {
        "Spine": "spine",
        "Chest": "chest",
        "Neck": "neck",
        "Head": "head",
        "LeftEye": "leftEye",
        "RightEye": "rightEye",
        "Jaw": "jaw",
    }

    arm_obj["humanoid_bone_names"] = bone_mapping
    print(f"[VRM] Set head-only humanoid bone mapping for {len(bone_mapping)} bones")


def regenerate():
    import bpy

    INPUT_VRM = "/workspace/output/default_head_avatar.vrm"
    OUTPUT_VRM = "/workspace/output/default_head_only.vrm"

    # Clear scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    # Import VRM as GLB
    print("[REGEN] Importing VRM as GLB...")
    bpy.ops.import_scene.gltf(filepath=INPUT_VRM)
    print(f"[REGEN] Imported {len(bpy.data.objects)} objects")

    # Remove ALL non-mesh objects
    for obj in list(bpy.data.objects):
        if obj.type != "MESH":
            bpy.data.objects.remove(obj, do_unlink=True)

    mesh_obj = None
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            mesh_obj = obj
            break

    if not mesh_obj:
        raise RuntimeError("No mesh found")

    print(f"[REGEN] Mesh: {mesh_obj.name}, verts={len(mesh_obj.data.vertices)}, faces={len(mesh_obj.data.polygons)}")

    # Fix materials
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                base_color = node.inputs.get("Base Color")
                if base_color and not base_color.is_linked:
                    r, g, b, a = base_color.default_value
                    if r < 0.05 and g < 0.05 and b < 0.05:
                        base_color.default_value = (0.8, 0.8, 0.8, 1.0)

    # Assign material if missing
    if len(mesh_obj.data.materials) == 0:
        mat = bpy.data.materials.new(name="DefaultMaterial")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1.0)
        mesh_obj.data.materials.append(mat)

    # Crop to head (top 50%)
    print("[REGEN] === Cropping to head ===")
    crop_to_head(mesh_obj, keep_ratio=0.5)

    # Create head-only armature (no legs/arms)
    arm_obj = create_head_only_armature(mesh_obj)

    # Add blendshape slots
    add_arkit_blendshapes(mesh_obj)

    # Parent with auto weights
    parent_with_auto_weights(mesh_obj, arm_obj)

    # Setup VRM humanoid mapping
    bpy.ops.object.mode_set(mode="OBJECT")
    setup_vrm_humanoid_head_only(arm_obj)

    # Make armature active for VRM export
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)
    mesh_obj.select_set(True)

    # Export as GLB (frontend uses GLTFLoader, doesn't need VRM format)
    glb_path = OUTPUT_VRM.replace(".vrm", ".glb")
    print(f"[REGEN] Exporting GLB: {glb_path}")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
    )

    if os.path.exists(glb_path):
        size_kb = os.path.getsize(glb_path) / 1024
        print(f"[REGEN] Done: {glb_path} ({size_kb:.0f} KB)")
    else:
        print("[REGEN] ERROR: No output file created")


if __name__ == "__main__":
    setup_vrm_addon()
    regenerate()
