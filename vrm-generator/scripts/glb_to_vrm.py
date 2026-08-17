"""Blender headless script: GLB → VRM conversion with Rigify automatic rigging.

    Usage:
      blender -b -P glb_to_vrm.py -- input.glb output.vrm [--rig] [--crop [--crop-ratio 0.5]]

Pipeline:
  1. Import GLB
  2. Remove default Blender objects
  3. Fix materials (black → gray, missing → DefaultMaterial)
  4. (optional) Add Rigify human meta-rig, scale to fit mesh, auto-weight
  5. Export as VRM
"""
import math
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
    print("[VRM] VRM Add-on enabled.")


def setup_rigify():
    """Enable Rigify addon."""
    import bpy
    try:
        bpy.ops.preferences.addon_enable(module="rigify")
        bpy.ops.wm.save_userpref()
        print("[RIG] Rigify enabled.")
    except Exception as e:
        print(f"[RIG] Warning: Could not enable Rigify: {e}")


def get_mesh_bounds(obj):
    """Get world-space bounding box min/max for a mesh object."""
    import bpy, mathutils
    corners = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    return (
        min(xs), max(xs),
        min(ys), max(ys),
        min(zs), max(zs),
    )


def crop_to_head(mesh_obj, keep_ratio=0.5):
    """Crop mesh to keep only the top portion (head + neck).

    Removes vertices below the cutoff Z threshold (Blender local space).
    Must be called BEFORE armature creation.
    """
    import bpy, bmesh, mathutils

    mesh = mesh_obj.data

    # Get local-space Z bounds (mesh vertices are in object space)
    local_min_z = min(v.co.z for v in mesh.vertices)
    local_max_z = max(v.co.z for v in mesh.vertices)
    height = local_max_z - local_min_z
    cutoff = local_max_z - height * keep_ratio

    print(f"[CROP] Local Z range: {local_min_z:.3f} .. {local_max_z:.3f} (height={height:.3f})")
    print(f"[CROP] Cutoff Z: {cutoff:.3f} (keeping top {keep_ratio*100:.0f}%)")

    # Count verts that will survive
    keep_count = sum(1 for v in mesh.vertices if v.co.z >= cutoff)
    remove_count = sum(1 for v in mesh.vertices if v.co.z < cutoff)
    print(f"[CROP] Will keep {keep_count} verts, remove {remove_count} verts")

    bpy.context.view_layer.objects.active = mesh_obj
    mesh_obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")

    bm = bmesh.from_edit_mesh(mesh)

    for v in bm.verts:
        if v.co.z < cutoff:
            v.select = True
        else:
            v.select = False

    bmesh.update_edit_mesh(mesh)
    bpy.ops.mesh.delete(type="VERT")

    bpy.ops.object.mode_set(mode="OBJECT")

    new_verts = len(mesh_obj.data.vertices)
    new_faces = len(mesh_obj.data.polygons)
    print(f"[CROP] After crop: {new_verts} vertices, {new_faces} faces")


def create_vrm_armature(mesh_obj):
    """Create a humanoid armature that fits the mesh, with VRM-compatible bone names.

    Returns the armature object.
    """
    import bpy, mathutils

    xmin, xmax, ymin, ymax, zmin, zmax = get_mesh_bounds(mesh_obj)
    cx = (xmin + xmax) / 2
    cy = (ymin + ymax) / 2
    height = zmax - zmin
    width = xmax - xmin
    depth = ymax - ymin

    print(f"[RIG] Mesh bounds: height={height:.3f}, width={width:.3f}, depth={depth:.3f}")
    print(f"[RIG] Mesh center: ({cx:.3f}, {cy:.3f}, {(zmin+zmax)/2:.3f})")

    # Create armature
    arm_data = bpy.data.armatures.new("Armature")
    arm_obj = bpy.data.objects.new("Armature", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)

    # Enter edit mode
    bpy.ops.object.mode_set(mode="EDIT")

    # Scale factors: TripoSR models are typically ~0.8 tall, centered at ~0.4
    # We map the mesh to a humanoid proportion
    scale = height  # use mesh height as reference

    # Bone positions (relative to mesh bottom)
    # Standard humanoid proportions: head=1/8, torso=3/8, legs=4/8
    h = height
    leg_h = h * 0.45
    torso_h = h * 0.30
    neck_h = h * 0.05
    head_h = h * 0.20

    # Z positions (from bottom)
    z_hips = zmin + leg_h
    z_spine = z_hips + torso_h * 0.3
    z_chest = z_hips + torso_h * 0.65
    z_neck = z_hips + torso_h
    z_head = z_neck + neck_h
    z_head_top = z_head + head_h

    # Arm span
    arm_span = width * 0.8
    shoulder_w = width * 0.15
    arm_h = torso_h * 0.75

    bones = arm_data.edit_bones

    def make_bone(name, head_pos, tail_pos, parent_name=None):
        b = bones.new(name)
        b.head = mathutils.Vector(head_pos)
        b.tail = mathutils.Vector(tail_pos)
        if parent_name and parent_name in bones:
            b.parent = bones[parent_name]
            b.use_connect = False
        return b

    # Spine chain (Hips → Spine → Chest → Neck → Head)
    spine_x = cx
    spine_y = cy

    make_bone("Hips",
              (spine_x, spine_y, z_hips),
              (spine_x, spine_y, z_spine))

    make_bone("Spine",
              (spine_x, spine_y, z_spine),
              (spine_x, spine_y, z_chest),
              "Hips")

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
    eye_y = z_head + head_h * 0.5
    eye_sep = width * 0.08
    make_bone("LeftEye",
              (spine_x - eye_sep, spine_y, eye_y),
              (spine_x - eye_sep, spine_y + 0.01, eye_y),
              "Head")
    make_bone("RightEye",
              (spine_x + eye_sep, spine_y, eye_y),
              (spine_x + eye_sep, spine_y + 0.01, eye_y),
              "Head")

    # Jaw bone (for lip-sync)
    jaw_y = z_head + head_h * 0.2
    make_bone("Jaw",
              (spine_x, spine_y, jaw_y),
              (spine_x, spine_y, jaw_y - 0.02),
              "Head")

    # Left arm
    l_shoulder_x = cx - shoulder_w
    l_elbow_x = cx - arm_span * 0.5
    arm_z = z_chest

    make_bone("LeftShoulder",
              (spine_x, spine_y, z_neck),
              (l_shoulder_x, spine_y, arm_z),
              "Chest")

    make_bone("LeftUpperArm",
              (l_shoulder_x, spine_y, arm_z),
              (l_elbow_x, spine_y, arm_z - arm_h * 0.5),
              "LeftShoulder")

    make_bone("LeftLowerArm",
              (l_elbow_x, spine_y, arm_z - arm_h * 0.5),
              (l_elbow_x, spine_y, arm_z - arm_h),
              "LeftUpperArm")

    make_bone("LeftHand",
              (l_elbow_x, spine_y, arm_z - arm_h),
              (l_elbow_x, spine_y, arm_z - arm_h - 0.05),
              "LeftLowerArm")

    # Right arm
    r_shoulder_x = cx + shoulder_w
    r_elbow_x = cx + arm_span * 0.5

    make_bone("RightShoulder",
              (spine_x, spine_y, z_neck),
              (r_shoulder_x, spine_y, arm_z),
              "Chest")

    make_bone("RightUpperArm",
              (r_shoulder_x, spine_y, arm_z),
              (r_elbow_x, spine_y, arm_z - arm_h * 0.5),
              "RightShoulder")

    make_bone("RightLowerArm",
              (r_elbow_x, spine_y, arm_z - arm_h * 0.5),
              (r_elbow_x, spine_y, arm_z - arm_h),
              "RightUpperArm")

    make_bone("RightHand",
              (r_elbow_x, spine_y, arm_z - arm_h),
              (r_elbow_x, spine_y, arm_z - arm_h - 0.05),
              "RightLowerArm")

    # Left leg
    l_hip_x = cx - width * 0.1
    make_bone("LeftUpperLeg",
              (l_hip_x, spine_y, z_hips),
              (l_hip_x, spine_y, zmin + leg_h * 0.5),
              "Hips")

    make_bone("LeftLowerLeg",
              (l_hip_x, spine_y, zmin + leg_h * 0.5),
              (l_hip_x, spine_y, zmin),
              "LeftUpperLeg")

    make_bone("LeftFoot",
              (l_hip_x, spine_y, zmin),
              (l_hip_x, spine_y + 0.05, zmin - 0.02),
              "LeftLowerLeg")

    # Right leg
    r_hip_x = cx + width * 0.1
    make_bone("RightUpperLeg",
              (r_hip_x, spine_y, z_hips),
              (r_hip_x, spine_y, zmin + leg_h * 0.5),
              "Hips")

    make_bone("RightLowerLeg",
              (r_hip_x, spine_y, zmin + leg_h * 0.5),
              (r_hip_x, spine_y, zmin),
              "RightUpperLeg")

    make_bone("RightFoot",
              (r_hip_x, spine_y, zmin),
              (r_hip_x, spine_y + 0.05, zmin - 0.02),
              "RightLowerLeg")

    # Exit edit mode
    bpy.ops.object.mode_set(mode="OBJECT")

    print(f"[RIG] Created armature with {len(arm_data.bones)} bones")
    return arm_obj


def parent_with_auto_weights(mesh_obj, arm_obj):
    """Parent mesh to armature with automatic weights."""
    import bpy

    # Deselect all
    bpy.ops.object.select_all(action="DESELECT")

    # Select armature first (parent), then mesh (child)
    arm_obj.select_set(True)
    mesh_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    # Parent with automatic weights
    try:
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
        print("[RIG] Parented mesh to armature with automatic weights")
    except Exception as e:
        print(f"[RIG] Auto-weights failed ({e}), trying empty groups...")
        try:
            bpy.ops.object.parent_set(type="ARMATURE_NAME")
            print("[RIG] Parented mesh to armature with name groups")
        except Exception as e2:
            print(f"[RIG] Name groups also failed: {e2}, trying envelope...")
            bpy.ops.object.parent_set(type="ARMATURE_ENVELOPE")
            print("[RIG] Parented with envelope weights")


def add_arkit_blendshapes(mesh_obj):
    """Add basic ARKit-compatible blendshapes for facial animation.

    These are needed for TalkingHead viseme lip-sync.
    Creates shape keys with simple deformations as placeholders.
    """
    import bpy

    if not mesh_obj.data.shape_keys:
        # Create basis shape key
        mesh_obj.shape_key_add(name="Basis", from_mix=False)

    # Standard ARKit viseme-related blendshape names
    viseme_shapes = [
        "viseme_PP",   # p, b, m
        "viseme_FF",   # f, v
        "viseme_TH",   # th
        "viseme_DD",   # t, d
        "viseme_kk",   # k, g
        "viseme_CH",   # ch, sh, j
        "viseme_SS",   # s, z
        "viseme_nn",   # n, l
        "viseme_RR",   # r
        "viseme_aa",   # a
        "viseme_E",    # e
        "viseme_ih",   # i
        "viseme_oh",   # o
        "viseme_ou",   # u
        "jawOpen",
        "mouthClose",
    ]

    for name in viseme_shapes:
        if mesh_obj.data.shape_keys and name in [sk.name for sk in mesh_obj.data.shape_keys.key_blocks]:
            continue
        sk = mesh_obj.shape_key_add(name=name, from_mix=False)
        # Start with zero deformation (neutral face)
        if sk.data:
            for v in sk.data:
                v.co = v.co  # no deformation

    print(f"[RIG] Added {len(viseme_shapes)} blendshape slots")


def setup_vrm_humanoid(arm_obj):
    """Configure VRM humanoid bone mapping on the armature.

    Uses the VRM addon's registered property API via bpy.types.
    """
    import bpy

    arm_data = arm_obj.data

    # Access VRM addon extension via registered property
    ext = arm_data.vrm_addon_extension
    humanoid = ext.vrm0.humanoid

    # Map VRM humanoid bone name -> Blender bone name
    bone_mapping = {
        "hips": "Hips",
        "spine": "Spine",
        "chest": "Chest",
        "neck": "Neck",
        "head": "Head",
        "leftEye": "LeftEye",
        "rightEye": "RightEye",
        "jaw": "Jaw",
        "leftShoulder": "LeftShoulder",
        "leftUpperArm": "LeftUpperArm",
        "leftLowerArm": "LeftLowerArm",
        "leftHand": "LeftHand",
        "rightShoulder": "RightShoulder",
        "rightUpperArm": "RightUpperArm",
        "rightLowerArm": "RightLowerArm",
        "rightHand": "RightHand",
        "leftUpperLeg": "LeftUpperLeg",
        "leftLowerLeg": "LeftLowerLeg",
        "leftFoot": "LeftFoot",
        "rightUpperLeg": "RightUpperLeg",
        "rightLowerLeg": "RightLowerLeg",
        "rightFoot": "RightFoot",
    }

    # Clear existing humanoid bones
    humanoid.human_bones.clear()

    # Add each humanoid bone with its Blender bone assignment
    for vrm_bone_name, blender_bone_name in bone_mapping.items():
        hb = humanoid.human_bones.add()
        hb.bone = vrm_bone_name
        hb.node.bone_name = blender_bone_name

    assigned = sum(1 for hb in humanoid.human_bones if hb.node.bone_name)
    print(f"[VRM] Assigned {assigned}/{len(bone_mapping)} humanoid bones via VRM addon API")


def setup_vrm_export(arm_obj, mesh_obj):
    """Configure VRM export settings on the armature."""
    import bpy

    # Ensure we're in object mode
    bpy.ops.object.mode_set(mode="OBJECT")

    # Setup humanoid bone mapping
    setup_vrm_humanoid(arm_obj)

    # Make armature active
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)
    mesh_obj.select_set(True)


def glb_to_vrm(glb_path: str, vrm_path: str, enable_rig: bool = True, crop_head: bool = False, crop_ratio: float = 0.5):
    """Convert GLB file to VRM format with optional Rigify rigging."""
    import bpy

    # Clear default Blender scene objects
    default_names = {"Cube", "Camera", "Light"}
    for obj in list(bpy.data.objects):
        if obj.name in default_names:
            obj_name = obj.name
            bpy.data.objects.remove(obj, do_unlink=True)
            print(f"[VRM] Removed default object: {obj_name}")

    # Import GLB
    print(f"[VRM] Importing GLB: {glb_path}")
    bpy.ops.import_scene.gltf(filepath=glb_path)

    if not bpy.data.objects:
        raise RuntimeError("No objects imported from GLB")

    print(f"[VRM] Imported {len(bpy.data.objects)} objects")

    # Find the main mesh object
    mesh_obj = None
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            mesh_obj = obj
            break

    if not mesh_obj:
        raise RuntimeError("No mesh object found in imported GLB")

    print(f"[VRM] Using mesh: {mesh_obj.name}")

    # Decimate mesh for WebGL compatibility
    decimate_target_faces = 15000
    mesh_data = mesh_obj.data
    current_faces = len(mesh_data.polygons)
    print(f"[VRM] Mesh has {len(mesh_data.vertices)} vertices, {current_faces} faces")

    # Remove shape keys if present (Blender can't apply modifiers with shape keys)
    if mesh_data.shape_keys:
        n_keys = len(mesh_data.shape_keys.key_blocks)
        print(f"[VRM] Mesh has {n_keys} shape keys — skipping decimation (already {current_faces} faces)")
    elif current_faces > decimate_target_faces:
        ratio = decimate_target_faces / current_faces
        print(f"[VRM] Decimating mesh to ~{decimate_target_faces} faces (ratio={ratio:.3f})")
        decimate_mod = mesh_obj.modifiers.new(name="Decimate", type="DECIMATE")
        decimate_mod.ratio = ratio
        bpy.context.view_layer.objects.active = mesh_obj
        mesh_obj.select_set(True)
        bpy.ops.object.modifier_apply(modifier=decimate_mod.name)
        new_verts = len(mesh_obj.data.vertices)
        new_faces = len(mesh_obj.data.polygons)
        print(f"[VRM] After decimation: {new_verts} vertices, {new_faces} faces")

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
                        print(f"[VRM] Fixed black material: {mat.name}")

    # Assign material to meshes with none
    for obj in bpy.data.objects:
        if obj.type == "MESH" and len(obj.data.materials) == 0:
            mat = bpy.data.materials.new(name="DefaultMaterial")
            mat.use_nodes = True
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if bsdf:
                bsdf.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1.0)
            obj.data.materials.append(mat)
            print(f"[VRM] Assigned material to: {obj.name}")

    # CROP TO HEAD (before armature creation)
    if crop_head:
        print("[VRM] === Cropping mesh to head ===")
        crop_to_head(mesh_obj, keep_ratio=crop_ratio)
        print("[VRM] === Crop complete ===")

    # RIGGING
    if enable_rig:
        print("[VRM] === Starting rigging pipeline ===")

        # Setup Rigify
        setup_rigify()

        # Create armature that fits the mesh
        arm_obj = create_vrm_armature(mesh_obj)

        # Add blendshape slots for viseme lip-sync
        add_arkit_blendshapes(mesh_obj)

        # Parent mesh to armature with automatic weights
        parent_with_auto_weights(mesh_obj, arm_obj)

        # Setup for VRM export
        setup_vrm_export(arm_obj, mesh_obj)

        print("[VRM] === Rigging complete ===")
    else:
        print("[VRM] Skipping rigging (enable_rig=False)")

    # Export as VRM
    print(f"[VRM] Exporting VRM: {vrm_path}")
    try:
        bpy.ops.export_scene.vrm(
            filepath=vrm_path,
            export_invisibles=False,
            export_only_selections=False,
        )
    except TypeError as e:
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
        print("Usage: blender -b -P glb_to_vrm.py -- input.glb output.vrm [--rig] [--crop [--crop-ratio 0.5]]")
        sys.exit(1)

    glb_path = args[0]
    vrm_path = args[1]
    enable_rig = "--rig" in args
    crop_head = "--crop" in args
    crop_ratio = 0.5

    if "--crop-ratio" in args:
        idx = args.index("--crop-ratio")
        if idx + 1 < len(args):
            crop_ratio = float(args[idx + 1])

    if not os.path.exists(glb_path):
        print(f"Error: GLB file not found: {glb_path}")
        sys.exit(1)

    setup_vrm_addon()
    glb_to_vrm(glb_path, vrm_path, enable_rig=enable_rig, crop_head=crop_head, crop_ratio=crop_ratio)
