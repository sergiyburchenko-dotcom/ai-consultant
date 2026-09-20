path = '/workspace/app/scripts/glb_to_vrm.py'
with open(path, 'r') as f:
    content = f.read()

old = """    # Decimate mesh for WebGL compatibility
    decimate_target = 50000
    mesh_data = mesh_obj.data
    current_verts = len(mesh_data.vertices)
    print(f"[VRM] Mesh has {current_verts} vertices")

    if current_verts > decimate_target:
        ratio = decimate_target / current_verts
        print(f"[VRM] Decimating mesh to ~{decimate_target} vertices (ratio={ratio:.3f})")
        decimate_mod = mesh_obj.modifiers.new(name="Decimate", type="DECIMATE")
        decimate_mod.ratio = ratio
        bpy.context.view_layer.objects.active = mesh_obj
        mesh_obj.select_set(True)
        bpy.ops.object.modifier_apply(modifier=decimate_mod.name)
        new_verts = len(mesh_obj.data.vertices)
        print(f"[VRM] After decimation: {new_verts} vertices, {len(mesh_obj.data.polygons)} faces")"""

new = """    # Decimate mesh for WebGL compatibility
    decimate_target_faces = 15000
    mesh_data = mesh_obj.data
    current_faces = len(mesh_data.polygons)
    print(f"[VRM] Mesh has {len(mesh_data.vertices)} vertices, {current_faces} faces")

    if current_faces > decimate_target_faces:
        ratio = decimate_target_faces / current_faces
        print(f"[VRM] Decimating to ~{decimate_target_faces} faces (ratio={ratio:.3f})")
        decimate_mod = mesh_obj.modifiers.new(name="Decimate", type="DECIMATE")
        decimate_mod.ratio = ratio
        bpy.context.view_layer.objects.active = mesh_obj
        mesh_obj.select_set(True)
        bpy.ops.object.modifier_apply(modifier=decimate_mod.name)
        print(f"[VRM] After decimation: {len(mesh_obj.data.vertices)} vertices, {len(mesh_obj.data.polygons)} faces")"""

content = content.replace(old, new)
with open(path, 'w') as f:
    f.write(content)
print('Patched glb_to_vrm.py')
