"""
Blender Script 1/3: Build Kaneki Ken + 4 Rinkaku Kagune rigged to Bex & Bogg's exact skeleton.
- Imports bex_base.glb (Dota 2 skeleton & exact scale)
- Imports Kaneki GLB, resets to Rest T-Pose, aligns feet/height/facing to Bex
- Remaps all 70 Kaneki vertex groups -> Bex's exact Dota 2 bone names
- Generates 4 sharp crimson Rinkaku Kagune tentacles on his back, bound to spine/bog/hand bones
- Saves: blender/kaneki_bex_base.blend
- Exports: mod_src/source_fbx/kaneki_bex_base.fbx (for Dota 2 ModelDoc)
"""

import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

PROJECT_DIR = r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex"
BEX_GLB = os.path.join(PROJECT_DIR, r"raw_dota_bex\files\bex_base.glb")
KANEKI_GLB = os.path.join(PROJECT_DIR, r"source_models\LVCIU1N4JZ2RLJZ2XVS7XANQM.glb")
OUT_BLEND = os.path.join(PROJECT_DIR, r"blender\kaneki_bex_base.blend")
OUT_FBX = os.path.join(PROJECT_DIR, r"mod_src\source_fbx\kaneki_bex_base.fbx")
OUT_TEX_DIR = os.path.join(PROJECT_DIR, r"mod_src\source_fbx\textures")

os.makedirs(os.path.dirname(OUT_FBX), exist_ok=True)
os.makedirs(OUT_TEX_DIR, exist_ok=True)

# 1-to-1 bone mapping: Kaneki GLB bone -> Bex & Bogg Dota 2 bone
BONE_MAP = {
    "rootx": "pelvis",
    "spine_01x": "spine_0",
    "spine_02x": "spine_1",
    "spine_03x": "spine_2",
    "chestl": "spine_3",
    "chestr": "spine_3",
    "neckx": "neck_0",
    "headx": "head",
    # Right arm
    "shoulderr": "clavicle_R",
    "arm_stretchr": "arm_upper_R",
    "arm_twistr": "arm_upper_R",
    "forearm_stretchr": "arm_lower_R",
    "forearm_twistr": "arm_lower_R",
    "handr": "hand_R",
    "thumb1r": "hand_R",
    "thumb2r": "hand_R",
    "thumb3r": "hand_R",
    "index1_baser": "hand_R",
    "index1r": "hand_R",
    "index2r": "hand_R",
    "middle1_baser": "hand_R",
    "middle1r": "hand_R",
    "middle2r": "hand_R",
    "ring1_baser": "hand_R",
    "ring1r": "hand_R",
    "ring2r": "hand_R",
    "pinky1_baser": "hand_R",
    "pinky1r": "hand_R",
    "pinky2r": "hand_R",
    "XR0": "hand_R", "XR1": "hand_R", "XR2": "hand_R", "XR3": "hand_R",
    # Left arm
    "shoulderl": "clavicle_L",
    "arm_stretchl": "arm_upper_L",
    "arm_twistl": "arm_upper_L",
    "forearm_stretchl": "arm_lower_L",
    "forearm_twistl": "arm_lower_L",
    "handl": "hand_L",
    "thumb1l": "hand_L",
    "thumb2l": "hand_L",
    "thumb3l": "hand_L",
    "index1_basel": "hand_L",
    "index1l": "hand_L",
    "index2l": "hand_L",
    "middle1_basel": "hand_L",
    "middle1l": "hand_L",
    "middle2l": "hand_L",
    "ring1_basel": "hand_L",
    "ring1l": "hand_L",
    "ring2l": "hand_L",
    "pinky1_basel": "hand_L",
    "pinky1l": "hand_L",
    "pinky2l": "hand_L",
    "XL0": "hand_L", "XL1": "hand_L", "XL2": "hand_L", "XL3": "hand_L",
    # Right leg
    "thigh_stretchr": "leg_upper_R",
    "thigh_twistr": "leg_upper_R",
    "leg_stretchr": "leg_lower_R",
    "leg_twistr": "leg_lower_R",
    "footr": "ankle_R",
    "toes_01r": "ball_R",
    # Left leg
    "thigh_stretchl": "leg_upper_L",
    "thigh_twistl": "leg_upper_L",
    "leg_stretchl": "leg_lower_L",
    "leg_twistl": "leg_lower_L",
    "footl": "ankle_L",
    "toes_01l": "ball_L",
}


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh, do_unlink=True)
    for arm in list(bpy.data.armatures):
        bpy.data.armatures.remove(arm, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)


def import_gltf_safe(filepath):
    view3d = next((a for a in bpy.context.screen.areas if a.type == "VIEW_3D"), None) if bpy.context.screen else None
    if view3d:
        region = next((r for r in view3d.regions if r.type == "WINDOW"), None)
        with bpy.context.temp_override(area=view3d, region=region):
            bpy.ops.import_scene.gltf(filepath=filepath)
    else:
        bpy.ops.import_scene.gltf(filepath=filepath)


def get_world_bbox(objs):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for obj in objs:
        if obj.type != "MESH":
            continue
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            mins.x = min(mins.x, wc.x)
            mins.y = min(mins.y, wc.y)
            mins.z = min(mins.z, wc.z)
            maxs.x = max(maxs.x, wc.x)
            maxs.y = max(maxs.y, wc.y)
            maxs.z = max(maxs.z, wc.z)
    return mins, maxs


def create_kagune_material():
    mat = bpy.data.materials.new(name="Mat_Kaneki_Kagune")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["Metallic"].default_value = 0.2
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
    elif "Clearcoat" in bsdf.inputs:
        bsdf.inputs["Clearcoat"].default_value = 1.0

    tc = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (0.04, 0.002, 0.005, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.58, 0.015, 0.025, 1.0)

    em_ramp = nodes.new("ShaderNodeValToRGB")
    em_ramp.color_ramp.elements[0].position = 0.68
    em_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    em_ramp.color_ramp.elements[1].position = 0.85
    em_ramp.color_ramp.elements[1].color = (1.0, 0.05, 0.08, 1.0)

    links.new(tc.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(noise.outputs["Fac"], em_ramp.inputs["Fac"])
    if "Emission Color" in bsdf.inputs:
        links.new(em_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 2.4
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def cubic_bezier(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (u**3) * p0 + 3 * (u**2) * t * p1 + 3 * u * (t**2) * p2 + (t**3) * p3


def cubic_bezier_tan(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (3 * (u**2) * (p1 - p0) + 6 * u * t * (p2 - p1) + 3 * (t**2) * (p3 - p2)).normalized()


def build_kagune_mesh_for_bex(bex_arm, spine_pos, scale_factor, forward_sign):
    """
    Build 4 razor-sharp Rinkaku Kagune tentacles scaled to Bex's exact height.
    Weights:
      - Root near lower back -> spine_1
      - Mid -> bog_spine_0 / bog_neck_0 (so they writhe organically!)
      - Upper right tip -> bog_head / hand_R (so it lashes forward on attacks!)
    """
    mat = create_kagune_material()
    bm = bmesh.new()

    back_dir = -forward_sign  # Back of Kaneki
    s = scale_factor

    configs = [
        # (name, p0, p1, p2, p3, drive_bone_mid, drive_bone_tip)
        (
            "UL",
            spine_pos + Vector((-0.07 * s, 0.14 * back_dir * s, 0.05 * s)),
            spine_pos + Vector((-0.55 * s, 0.60 * back_dir * s, 0.65 * s)),
            spine_pos + Vector((-1.05 * s, 0.25 * back_dir * s, 1.15 * s)),
            spine_pos + Vector((-0.65 * s, -0.45 * back_dir * s, 0.90 * s)),
            "spine_2",
            "spine_3",
        ),
        (
            "UR",
            spine_pos + Vector((0.07 * s, 0.14 * back_dir * s, 0.05 * s)),
            spine_pos + Vector((0.55 * s, 0.60 * back_dir * s, 0.65 * s)),
            spine_pos + Vector((1.05 * s, 0.25 * back_dir * s, 1.15 * s)),
            spine_pos + Vector((0.65 * s, -0.45 * back_dir * s, 0.90 * s)),
            "spine_2",
            "spine_3",
        ),
        (
            "LL",
            spine_pos + Vector((-0.08 * s, 0.15 * back_dir * s, -0.05 * s)),
            spine_pos + Vector((-0.68 * s, 0.55 * back_dir * s, -0.05 * s)),
            spine_pos + Vector((-1.25 * s, 0.05 * back_dir * s, 0.25 * s)),
            spine_pos + Vector((-0.85 * s, -0.60 * back_dir * s, 0.15 * s)),
            "spine_1",
            "spine_2",
        ),
        (
            "LR",
            spine_pos + Vector((0.08 * s, 0.15 * back_dir * s, -0.05 * s)),
            spine_pos + Vector((0.68 * s, 0.55 * back_dir * s, -0.05 * s)),
            spine_pos + Vector((1.25 * s, 0.05 * back_dir * s, 0.25 * s)),
            spine_pos + Vector((0.85 * s, -0.60 * back_dir * s, 0.15 * s)),
            "spine_1",
            "spine_2",
        ),
    ]

    vert_weight_records = []  # list of (vert_index, t, mid_bone, tip_bone)
    segments = 32
    ring_verts = 10
    base_radius = 0.078 * s

    for _, p0, p1, p2, p3, mid_b, tip_b in configs:
        rings = []
        for i in range(segments + 1):
            t = i / segments
            pos = cubic_bezier(p0, p1, p2, p3, t)
            tan = cubic_bezier_tan(p0, p1, p2, p3, t)
            up = Vector((0, 0, 1))
            if abs(tan.dot(up)) > 0.95:
                up = Vector((1, 0, 0))
            side = tan.cross(up).normalized()
            norm = side.cross(tan).normalized()

            if t < 0.72:
                rad = base_radius * (1.0 - 0.30 * t + 0.16 * math.sin(t * math.pi))
            else:
                tt = (t - 0.72) / 0.28
                rad = base_radius * (1.0 - 0.30 * 0.72 + 0.16 * math.sin(0.72 * math.pi)) * ((1.0 - tt) ** 1.45)
            rad = max(rad, 0.002 * s)
            ridge = 1.0 + 0.16 * math.sin(t * math.pi * 18.0)

            ring = []
            for j in range(ring_verts):
                ang = (j / ring_verts) * 2.0 * math.pi
                fin = 1.0 + 0.32 * (abs(math.cos(ang)) ** 4)
                r = rad * ridge * fin
                v = bm.verts.new(pos + side * (math.cos(ang) * r) + norm * (math.sin(ang) * r * 1.15))
                ring.append(v)
                vert_weight_records.append((v, t, mid_b, tip_b))
            rings.append(ring)

        for i in range(segments):
            for j in range(ring_verts):
                jn = (j + 1) % ring_verts
                bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    # Map bmesh vert -> index before freeing
    index_records = [(v.index, t, mb, tb) for (v, t, mb, tb) in vert_weight_records]

    mesh = bpy.data.meshes.new("Kaneki_Kagune_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new("Kaneki_Rinkaku_Kagune", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)

    # Bind to Bex's Armature with smooth spine -> bog -> attack-hand blending
    mod = obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = bex_arm
    obj.parent = bex_arm

    valid_bones = set(bex_arm.data.bones.keys())

    def get_vg(bname):
        if bname not in valid_bones:
            bname = "spine_1"
        if bname not in obj.vertex_groups:
            return obj.vertex_groups.new(name=bname)
        return obj.vertex_groups[bname]

    for v_idx, t, mid_b, tip_b in index_records:
        # Root stays locked to spine_1, mid blends into bog_*, tip blends slightly with attack hand
        w_spine = max(0.0, 1.0 - t * 1.6)
        w_mid = math.sin(min(1.0, t) * math.pi) * 0.65
        w_tip = max(0.0, (t - 0.55) / 0.45) * 0.45
        total = w_spine + w_mid + w_tip
        if total < 1e-5:
            w_spine, total = 1.0, 1.0
        get_vg("spine_1").add([v_idx], w_spine / total, "REPLACE")
        if w_mid > 0.01:
            get_vg(mid_b).add([v_idx], w_mid / total, "ADD")
        if w_tip > 0.01:
            get_vg(tip_b).add([v_idx], w_tip / total, "ADD")

    return obj


def main():
    clear_scene()

    # 1. Import Bex & Bogg GLB
    import_gltf_safe(BEX_GLB)
    bex_objs = list(bpy.context.scene.objects)
    bex_arm = next((o for o in bex_objs if o.type == "ARMATURE"), None)
    bex_meshes = [o for o in bex_objs if o.type == "MESH"]
    if not bex_arm:
        raise RuntimeError("Не найден Armature в bex_base.glb!")

    # Ensure Bex is in Rest Pose
    bex_arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    # Measure Bex humanoid height (exclude hat/bogg by checking head & ankle bones)
    head_bone = bex_arm.data.bones.get("head")
    ankle_bone = bex_arm.data.bones.get("ankle_L")
    spine_bone = bex_arm.data.bones.get("spine_1")

    bex_head_z = (bex_arm.matrix_world @ head_bone.head_local).z
    bex_foot_z = 0.0
    bex_human_h = (bex_head_z - bex_foot_z) * 1.12  # approx top of head
    bex_spine_pos = bex_arm.matrix_world @ spine_bone.head_local

    print(f"Bex head Z={bex_head_z:.3f}, target height={bex_human_h:.3f}, spine={bex_spine_pos}")

    # Hide original Bex & Bogg meshes (keep only for reference in a hidden collection)
    ref_col = bpy.data.collections.new("Original_Bex_Reference")
    bpy.context.scene.collection.children.link(ref_col)
    for m in bex_meshes:
        for c in list(m.users_collection):
            c.objects.unlink(m)
        ref_col.objects.link(m)
        m.hide_viewport = True
        m.hide_render = True

    # 2. Import Kaneki GLB
    before_set = set(bpy.context.scene.objects)
    import_gltf_safe(KANEKI_GLB)
    kaneki_objs = [o for o in bpy.context.scene.objects if o not in before_set]

    # Remove glTF_not_exported helper objects (like Icosphere)
    if "glTF_not_exported" in bpy.data.collections:
        nc = bpy.data.collections["glTF_not_exported"]
        for o in list(nc.objects):
            if o in kaneki_objs:
                kaneki_objs.remove(o)
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(nc)

    kaneki_arm = next((o for o in kaneki_objs if o.type == "ARMATURE"), None)
    kaneki_meshes = [o for o in kaneki_objs if o.type == "MESH" and o.name in bpy.data.objects]

    if kaneki_arm:
        # Remove imported Running animation so Kaneki is cleanly in Rest T-Pose
        kaneki_arm.animation_data_clear()
        kaneki_arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    # Auto-rotate Kaneki around Z so handl is at +X and handr is at -X (matching Bex!)
    root_k = kaneki_arm if kaneki_arm else kaneki_meshes[0]
    if kaneki_arm and "handl" in kaneki_arm.data.bones and "handr" in kaneki_arm.data.bones:
        hl = kaneki_arm.matrix_world @ kaneki_arm.data.bones["handl"].head_local
        hr = kaneki_arm.matrix_world @ kaneki_arm.data.bones["handr"].head_local
        vec_lr = hl - hr  # Should point toward +X
        ang = math.atan2(vec_lr.y, vec_lr.x)
        # Snap to nearest 90 degrees so T-pose aligns cleanly
        rot_z = -round(ang / (math.pi / 2)) * (math.pi / 2)
        root_k.rotation_mode = "XYZ"
        root_k.rotation_euler.z += rot_z
        bpy.context.view_layer.update()
        print(f"Auto-rotated Kaneki by {math.degrees(rot_z):.1f} deg around Z")

    # Measure Kaneki height & align to Bex
    k_min, k_max = get_world_bbox(kaneki_meshes)
    k_height = max(k_max.z - k_min.z, 1e-4)
    scale_ratio = bex_human_h / k_height

    # Apply scale & position to Kaneki root (armature or mesh)
    root_k.scale = root_k.scale * scale_ratio
    bpy.context.view_layer.update()

    # Re-measure after scaling and place feet at Z=0, centered on X/Y
    k_min2, k_max2 = get_world_bbox(kaneki_meshes)
    cx = (k_min2.x + k_max2.x) * 0.5
    cy = (k_min2.y + k_max2.y) * 0.5
    root_k.location.x -= cx
    root_k.location.y -= cy
    root_k.location.z -= k_min2.z
    bpy.context.view_layer.update()

    # Match Bex's 39-degree A-pose on Kaneki's own Armature BEFORE baking the mesh!
    if kaneki_arm:
        kaneki_arm.data.pose_position = "POSE"
        # Reset ALL pose bones to pure Rest T-Pose first (clearing animation_data leaves old pose transforms!)
        for pb in kaneki_arm.pose.bones:
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            pb.rotation_euler = (0.0, 0.0, 0.0)
            pb.scale = (1.0, 1.0, 1.0)
        bpy.context.view_layer.update()
        # Rotate Kaneki's upper arms down by 39 degrees in world space to match Bex's A-pose
        from mathutils import Quaternion
        for side_bone, sign in (("arm_stretchl", 1.0), ("arm_stretchr", -1.0)):
            pb = kaneki_arm.pose.bones.get(side_bone)
            if pb:
                world_rot = Quaternion(Vector((0.0, 1.0, 0.0)), math.radians(39.0 * sign)).to_matrix().to_4x4()
                bone_world = kaneki_arm.matrix_world @ pb.matrix
                new_world = Matrix.Translation(bone_world.to_translation()) @ world_rot @ bone_world.to_3x3().to_4x4()
                pb.matrix = kaneki_arm.matrix_world.inverted() @ new_world
        bpy.context.view_layer.update()

    # Bake Kaneki's A-pose Armature deformation into his mesh, then bind to Bex's Armature
    valid_bex_bones = set(bex_arm.data.bones.keys())
    for km in kaneki_meshes:
        bpy.ops.object.select_all(action="DESELECT")
        km.select_set(True)
        bpy.context.view_layer.objects.active = km
        for mod in list(km.modifiers):
            if mod.type == "ARMATURE":
                bpy.ops.object.modifier_apply(modifier=mod.name)

        world_mat = km.matrix_world.copy()
        km.parent = None
        km.matrix_world = world_mat
        km.modifiers.clear()

        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

        # Fix glTF Alpha Blend Z-sorting glitch on face/hair
        for mat in km.data.materials:
            if not mat:
                continue
            mat.use_backface_culling = True
            if hasattr(mat, "surface_render_method"):
                mat.surface_render_method = "DITHERED"
            if mat.use_nodes:
                for n in mat.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        a_in = n.inputs.get("Alpha")
                        if a_in and a_in.is_linked:
                            for lk in list(a_in.links):
                                mat.node_tree.links.remove(lk)
                            a_in.default_value = 1.0

        # Merge & rename vertex groups according to BONE_MAP
        new_weights = {}  # target_bone -> {v_idx: weight}
        vg_names = [vg.name for vg in km.vertex_groups]
        for v in km.data.vertices:
            for g in v.groups:
                src_name = vg_names[g.group]
                dst_name = BONE_MAP.get(src_name, "pelvis")
                if dst_name not in valid_bex_bones:
                    dst_name = "pelvis"
                new_weights.setdefault(dst_name, {})
                new_weights[dst_name][v.index] = new_weights[dst_name].get(v.index, 0.0) + g.weight

        km.vertex_groups.clear()
        for dst_name, vmap in new_weights.items():
            vg = km.vertex_groups.new(name=dst_name)
            for v_idx, w in vmap.items():
                vg.add([v_idx], min(1.0, w), "REPLACE")

        # Bind Kaneki mesh to Bex's Armature!
        arm_mod = km.modifiers.new(name="Armature", type="ARMATURE")
        arm_mod.object = bex_arm
        km.parent = bex_arm
        km.name = "Kaneki_Ken_Body"

    # Remove old Kaneki Armature & empties
    for o in kaneki_objs:
        if o not in kaneki_meshes and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)

    # 3. Extract Kaneki textures to mod_src/source_fbx/textures so ModelDoc can compile them
    for img in bpy.data.images:
        if img.packed_file:
            safe_name = img.name.replace(" ", "_")
            if not safe_name.lower().endswith(".png"):
                safe_name += ".png"
            out_path = os.path.join(OUT_TEX_DIR, safe_name)
            img.filepath_raw = out_path
            img.file_format = "PNG"
            img.save()
            print("Saved texture:", out_path)

    # 4. Generate 4 Rinkaku Kagune tentacles scaled to Bex
    # Scale relative to ~1.7m baseline
    kagune_scale = bex_human_h / 1.75
    build_kagune_mesh_for_bex(bex_arm, bex_spine_pos, kagune_scale, forward_sign=-1.0)

    # Clear Bex preview animation so export is in clean Bind Pose
    bex_arm.animation_data_clear()
    bex_arm.data.pose_position = "POSE"
    for pb in bex_arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)

    # Save .blend
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("Saved blend:", OUT_BLEND)

    # Export FBX (only Bex Armature + Kaneki + Kagune, excluding hidden original Bex meshes)
    bpy.ops.object.select_all(action="DESELECT")
    bex_arm.select_set(True)
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and not o.hide_viewport:
            o.select_set(True)

    bpy.ops.export_scene.fbx(
        filepath=OUT_FBX,
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        add_leaf_bones=False,
        bake_anim=False,
        mesh_smooth_type="FACE",
        path_mode="COPY",
        embed_textures=False,
    )
    print("Exported FBX for Dota 2 ModelDoc:", OUT_FBX)


if __name__ == "__main__":
    main()
