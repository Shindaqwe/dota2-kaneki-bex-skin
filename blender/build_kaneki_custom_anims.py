"""
Blender Script: Add 20 animated Kagune bones to Bex's Armature and build 6 custom
Tokyo Ghoul animations for Kaneki Ken (Idle, Run, Attack1 Kagune Whip, Attack2 Kagune Whip,
Cast Burst, Die).

Saves: blender/kaneki_bex_animated.blend
Exports:
  - mod_src/source_fbx/kaneki_bex_base.fbx (with UV-mapped Kagune + 20 Kagune bones)
  - mod_src/source_fbx/anims/kaneki_idle.fbx
  - mod_src/source_fbx/anims/kaneki_run.fbx
  - mod_src/source_fbx/anims/kaneki_attack_1.fbx
  - mod_src/source_fbx/anims/kaneki_attack_2.fbx
  - mod_src/source_fbx/anims/kaneki_cast.fbx
  - mod_src/source_fbx/anims/kaneki_die.fbx
"""

import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Quaternion

PROJECT_DIR = r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex"
BASE_BLEND = os.path.join(PROJECT_DIR, r"blender\kaneki_bex_base.blend")
OUT_BLEND = os.path.join(PROJECT_DIR, r"blender\kaneki_bex_animated.blend")
OUT_FBX = os.path.join(PROJECT_DIR, r"mod_src\source_fbx\kaneki_bex_base.fbx")
ANIMS_DIR = os.path.join(PROJECT_DIR, r"mod_src\source_fbx\anims")
os.makedirs(ANIMS_DIR, exist_ok=True)


def cubic_bezier(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (u**3) * p0 + 3 * (u**2) * t * p1 + 3 * u * (t**2) * p2 + (t**3) * p3


def cubic_bezier_tan(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (3 * (u**2) * (p1 - p0) + 6 * u * t * (p2 - p1) + 3 * (t**2) * (p3 - p2)).normalized()


def add_kagune_bones_and_mesh(arm):
    """Add 4x5 articulated Kagune bones to Bex's Armature and rebuild UV-mapped Kagune mesh."""
    spine_bone = arm.data.bones.get("spine_1")
    spine_pos = arm.matrix_world @ spine_bone.head_local
    head_bone = arm.data.bones.get("head")
    bex_human_h = (arm.matrix_world @ head_bone.head_local).z * 1.12
    s = bex_human_h / 1.75
    back_dir = 1.0  # Bex faces -Y, so +Y is back

    configs = [
        (
            "kagune_UL",
            spine_pos + Vector((-0.07 * s, 0.14 * back_dir * s, 0.05 * s)),
            spine_pos + Vector((-0.55 * s, 0.65 * back_dir * s, 0.65 * s)),
            spine_pos + Vector((-1.05 * s, 0.28 * back_dir * s, 1.15 * s)),
            spine_pos + Vector((-0.65 * s, -0.45 * back_dir * s, 0.90 * s)),
        ),
        (
            "kagune_UR",
            spine_pos + Vector((0.07 * s, 0.14 * back_dir * s, 0.05 * s)),
            spine_pos + Vector((0.55 * s, 0.65 * back_dir * s, 0.65 * s)),
            spine_pos + Vector((1.05 * s, 0.28 * back_dir * s, 1.15 * s)),
            spine_pos + Vector((0.65 * s, -0.45 * back_dir * s, 0.90 * s)),
        ),
        (
            "kagune_LL",
            spine_pos + Vector((-0.08 * s, 0.15 * back_dir * s, -0.05 * s)),
            spine_pos + Vector((-0.68 * s, 0.58 * back_dir * s, -0.05 * s)),
            spine_pos + Vector((-1.25 * s, 0.08 * back_dir * s, 0.25 * s)),
            spine_pos + Vector((-0.85 * s, -0.58 * back_dir * s, 0.15 * s)),
        ),
        (
            "kagune_LR",
            spine_pos + Vector((0.08 * s, 0.15 * back_dir * s, -0.05 * s)),
            spine_pos + Vector((0.68 * s, 0.58 * back_dir * s, -0.05 * s)),
            spine_pos + Vector((1.25 * s, 0.08 * back_dir * s, 0.25 * s)),
            spine_pos + Vector((0.85 * s, -0.58 * back_dir * s, 0.15 * s)),
        ),
    ]

    # Remove old Kagune mesh if present
    old_kag = bpy.data.objects.get("Kaneki_Rinkaku_Kagune")
    old_mat = old_kag.data.materials[0] if (old_kag and old_kag.data.materials) else None
    if old_kag:
        bpy.data.objects.remove(old_kag, do_unlink=True)

    # Add 5 bones per tentacle into arm
    arm.hide_viewport = False
    arm.hide_set(False)
    win = bpy.context.window_manager.windows[0]
    area = next((a for a in win.screen.areas if a.type == "VIEW_3D"), win.screen.areas[0])
    region = next((r for r in area.regions if r.type == "WINDOW"), area.regions[0])
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    with bpy.context.temp_override(window=win, area=area, region=region, object=arm, active_object=arm):
        bpy.ops.object.mode_set(mode="EDIT")

    # Remove existing kagune_* bones if re-running
    for eb in list(arm.data.edit_bones):
        if eb.name.startswith("kagune_"):
            arm.data.edit_bones.remove(eb)

    parent_spine = arm.data.edit_bones.get("spine_1")
    bones_per_tentacle = 5
    for prefix, p0, p1, p2, p3 in configs:
        parent = parent_spine
        for b in range(bones_per_tentacle):
            t0 = b / bones_per_tentacle
            t1 = (b + 1) / bones_per_tentacle
            eb = arm.data.edit_bones.new(f"{prefix}_{b}")
            eb.head = arm.matrix_world.inverted() @ cubic_bezier(p0, p1, p2, p3, t0)
            eb.tail = arm.matrix_world.inverted() @ cubic_bezier(p0, p1, p2, p3, t1)
            eb.parent = parent
            eb.use_connect = (b > 0)
            parent = eb

    with bpy.context.temp_override(window=win, area=area, region=region, object=arm, active_object=arm):
        bpy.ops.object.mode_set(mode="OBJECT")

    # Build UV-mapped Kagune mesh weighted smoothly across the 5 bones of each tentacle
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    vert_records = []
    segments = 32
    ring_verts = 10
    base_rad = 0.078 * s

    for prefix, p0, p1, p2, p3 in configs:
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
                rad = base_rad * (1.0 - 0.30 * t + 0.16 * math.sin(t * math.pi))
            else:
                tt = (t - 0.72) / 0.28
                rad = base_rad * (1.0 - 0.30 * 0.72 + 0.16 * math.sin(0.72 * math.pi)) * ((1.0 - tt) ** 1.45)
            rad = max(rad, 0.002 * s)
            ridge = 1.0 + 0.16 * math.sin(t * math.pi * 18.0)

            ring = []
            for j in range(ring_verts):
                ang = (j / ring_verts) * 2.0 * math.pi
                fin = 1.0 + 0.32 * (abs(math.cos(ang)) ** 4)
                r = rad * ridge * fin
                v = bm.verts.new(pos + side * (math.cos(ang) * r) + norm * (math.sin(ang) * r * 1.15))
                ring.append(v)
                vert_records.append((v, prefix, t))
            rings.append(ring)

        for i in range(segments):
            v0_uv = i / segments
            v1_uv = (i + 1) / segments
            for j in range(ring_verts):
                jn = (j + 1) % ring_verts
                u0 = j / ring_verts
                u1 = (j + 1) / ring_verts
                f = bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
                f.loops[0][uv_layer].uv = (u0, v0_uv * 4.0)
                f.loops[1][uv_layer].uv = (u1, v0_uv * 4.0)
                f.loops[2][uv_layer].uv = (u1, v1_uv * 4.0)
                f.loops[3][uv_layer].uv = (u0, v1_uv * 4.0)
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    idx_records = [(v.index, prefix, t) for (v, prefix, t) in vert_records]

    mesh = bpy.data.meshes.new("Kaneki_Kagune_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new("Kaneki_Rinkaku_Kagune", mesh)
    bpy.context.scene.collection.objects.link(obj)
    if old_mat:
        obj.data.materials.append(old_mat)

    mod = obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm
    obj.parent = arm

    for v_idx, prefix, t in idx_records:
        f = t * (bones_per_tentacle - 1)
        i0 = min(bones_per_tentacle - 1, int(math.floor(f)))
        i1 = min(bones_per_tentacle - 1, i0 + 1)
        frac = f - i0
        b0 = f"{prefix}_{i0}"
        b1 = f"{prefix}_{i1}"
        vg0 = obj.vertex_groups.get(b0) or obj.vertex_groups.new(name=b0)
        vg0.add([v_idx], 1.0 - frac, "REPLACE")
        if i1 != i0 and frac > 0.001:
            vg1 = obj.vertex_groups.get(b1) or obj.vertex_groups.new(name=b1)
            vg1.add([v_idx], frac, "ADD")

    return obj


def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def apply_world_rot(arm, bone_name, axis_world, deg):
    """Apply a clean world-space rotation to a pose bone (independent of local bone roll!)."""
    pb = arm.pose.bones.get(bone_name)
    if not pb or abs(deg) < 1e-4:
        return
    bone = pb.bone
    # Convert world axis into bone's rest-space local axis
    bone_rest_rot = (arm.matrix_world.to_3x3() @ bone.matrix_local.to_3x3()).normalized()
    local_axis = bone_rest_rot.inverted() @ Vector(axis_world).normalized()
    q_delta = Quaternion(local_axis, math.radians(deg))
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = pb.rotation_quaternion @ q_delta


def apply_world_loc(arm, bone_name, delta_world):
    pb = arm.pose.bones.get(bone_name)
    if not pb:
        return
    bone_rest_rot = (arm.matrix_world.to_3x3() @ pb.bone.matrix_local.to_3x3()).normalized()
    pb.location = bone_rest_rot.inverted() @ Vector(delta_world)


def key_all_used(arm, frame, bone_names):
    for bname in bone_names:
        pb = arm.pose.bones.get(bname)
        if not pb:
            continue
        pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        if bname == "pelvis":
            pb.keyframe_insert(data_path="location", frame=frame)


ANIM_BONES = [
    "pelvis", "spine_0", "spine_1", "spine_2", "spine_3", "neck_0", "head",
    "clavicle_L", "arm_upper_L", "arm_lower_L", "hand_L",
    "clavicle_R", "arm_upper_R", "arm_lower_R", "hand_R",
    "leg_upper_L", "leg_lower_L", "ankle_L",
    "leg_upper_R", "leg_lower_R", "ankle_R",
] + [f"kagune_{side}_{i}" for side in ("UL", "UR", "LL", "LR") for i in range(5)]


def make_action(arm, name, end_frame, pose_fn):
    if name in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions[name])
    act = bpy.data.actions.new(name=name)
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = act

    for frame in range(0, end_frame + 1, 2):
        t = frame / end_frame  # 0.0 .. 1.0
        reset_pose(arm)
        pose_fn(arm, t)
        key_all_used(arm, frame, ANIM_BONES)

    # Ensure exact end frame
    reset_pose(arm)
    pose_fn(arm, 1.0)
    key_all_used(arm, end_frame, ANIM_BONES)
    return act


def pose_idle(arm, t):
    """Badass grounded Tokyo Ghoul combat stance with pulsing/swaying 4 Kagune."""
    ang = t * 2.0 * math.pi
    breath = math.sin(ang)
    sway = math.sin(ang + 0.6)

    # Slight athletic crouch, feet firmly planted
    apply_world_loc(arm, "pelvis", (0.0, 0.0, -0.14 + 0.03 * breath))
    apply_world_rot(arm, "pelvis", (0, 0, 1), -10.0)
    apply_world_rot(arm, "spine_1", (1, 0, 0), 8.0 + 2.0 * breath)
    apply_world_rot(arm, "spine_2", (0, 0, 1), 8.0)
    apply_world_rot(arm, "head", (1, 0, 0), -6.0 - 2.0 * breath)  # Chin slightly down, menacing gaze

    # Legs planted wide & athletic
    apply_world_rot(arm, "leg_upper_L", (1, 0, 0), -14.0)
    apply_world_rot(arm, "leg_upper_L", (0, 1, 0), -7.0)
    apply_world_rot(arm, "leg_lower_L", (1, 0, 0), 22.0)
    apply_world_rot(arm, "ankle_L", (1, 0, 0), -8.0)

    apply_world_rot(arm, "leg_upper_R", (1, 0, 0), 10.0)
    apply_world_rot(arm, "leg_upper_R", (0, 1, 0), 7.0)
    apply_world_rot(arm, "leg_lower_R", (1, 0, 0), 14.0)
    apply_world_rot(arm, "ankle_R", (1, 0, 0), -18.0)

    # Arms relaxed-predatory at sides (slightly bent elbows)
    apply_world_rot(arm, "arm_upper_L", (0, 1, 0), 22.0)
    apply_world_rot(arm, "arm_upper_L", (1, 0, 0), -8.0 + 3.0 * breath)
    apply_world_rot(arm, "arm_lower_L", (1, 0, 0), -28.0)

    apply_world_rot(arm, "arm_upper_R", (0, 1, 0), -22.0)
    apply_world_rot(arm, "arm_upper_R", (1, 0, 0), -12.0 - 3.0 * breath)
    apply_world_rot(arm, "arm_lower_R", (1, 0, 0), -32.0)

    # 4 Kagune swaying organically like hungry tentacles
    for idx, (side, ph) in enumerate((("UL", 0.0), ("UR", 1.5), ("LL", 0.8), ("LR", 2.3))):
        sgn = -1.0 if "L" in side else 1.0
        for b in range(5):
            w = math.sin(ang + ph - b * 0.55)
            apply_world_rot(arm, f"kagune_{side}_{b}", (1, 0, 0), 5.0 * w)
            apply_world_rot(arm, f"kagune_{side}_{b}", (0, 0, 1), 6.0 * sgn * math.cos(ang + ph - b * 0.4))


def pose_run(arm, t):
    """Aggressive Tokyo Ghoul forward-leaning sprint with streaming Kagune!"""
    ang = t * 2.0 * math.pi
    s = math.sin(ang)
    c = math.cos(ang)

    # Natural upright athletic run bounce (subtle ~12 deg lean, not falling forward!)
    bounce = abs(c) * 0.12 - 0.14
    apply_world_loc(arm, "pelvis", (0.0, 0.0, bounce))
    apply_world_rot(arm, "pelvis", (1, 0, 0), 6.0)
    apply_world_rot(arm, "pelvis", (0, 0, 1), 8.0 * s)

    # Subtle natural forward lean
    apply_world_rot(arm, "spine_1", (1, 0, 0), 6.0)
    apply_world_rot(arm, "spine_2", (0, 0, 1), -10.0 * s)
    apply_world_rot(arm, "head", (1, 0, 0), -10.0)  # Level head looking forward

    # Pumping legs (opposite phase)
    leg_l = 48.0 * s
    knee_l = max(0.0, -45.0 * c) + 25.0
    apply_world_rot(arm, "leg_upper_L", (1, 0, 0), -leg_l)
    apply_world_rot(arm, "leg_lower_L", (1, 0, 0), knee_l)

    leg_r = -48.0 * s
    knee_r = max(0.0, 45.0 * c) + 25.0
    apply_world_rot(arm, "leg_upper_R", (1, 0, 0), -leg_r)
    apply_world_rot(arm, "leg_lower_R", (1, 0, 0), knee_r)

    # Pumping arms (bent elbows, anime runner style)
    apply_world_rot(arm, "arm_upper_L", (0, 1, 0), 28.0)
    apply_world_rot(arm, "arm_upper_L", (1, 0, 0), 38.0 * s + 15.0)
    apply_world_rot(arm, "arm_lower_L", (1, 0, 0), -58.0)

    apply_world_rot(arm, "arm_upper_R", (0, 1, 0), -28.0)
    apply_world_rot(arm, "arm_upper_R", (1, 0, 0), -38.0 * s + 15.0)
    apply_world_rot(arm, "arm_lower_R", (1, 0, 0), -58.0)

    # Kagune sweep back dramatically in the wind + undulate
    for side, ph in (("UL", 0.0), ("UR", 1.6), ("LL", 0.9), ("LR", 2.4)):
        for b in range(5):
            wave = math.sin(ang * 2.0 + ph - b * 0.7)
            apply_world_rot(arm, f"kagune_{side}_{b}", (1, 0, 0), -10.0 + 7.0 * wave)


def pose_attack(arm, t, strike_side="UR"):
    """
    Fast, snappy Dota 2 auto-attack!
    Peak spear-whip at t = 0.42 (frame 10 of 24), then quick recoil back to stance.
    """
    if t < 0.22:
        # Windup (coil back)
        k = -math.sin((t / 0.22) * math.pi * 0.5) * 0.45
    elif t < 0.45:
        # Explosive forward whip!
        u = (t - 0.22) / 0.23
        k = -0.45 + 1.45 * math.sin(u * math.pi * 0.5)
    else:
        # Recoil back to idle
        u = (t - 0.45) / 0.55
        k = math.cos(u * math.pi * 0.5)

    is_right = ("R" in strike_side)
    sgn = 1.0 if is_right else -1.0

    # Grounded lunge
    apply_world_loc(arm, "pelvis", (0.0, -0.35 * max(0.0, k), -0.18))
    apply_world_rot(arm, "pelvis", (0, 0, 1), -18.0 * sgn * k)
    apply_world_rot(arm, "spine_1", (1, 0, 0), 14.0 * max(0.0, k) + 6.0)
    apply_world_rot(arm, "spine_2", (0, 0, 1), 28.0 * sgn * k)
    apply_world_rot(arm, "head", (0, 0, 1), -12.0 * sgn * k)

    # Legs braced
    apply_world_rot(arm, "leg_upper_L", (1, 0, 0), -18.0)
    apply_world_rot(arm, "leg_lower_L", (1, 0, 0), 26.0)
    apply_world_rot(arm, "leg_upper_R", (1, 0, 0), 14.0)
    apply_world_rot(arm, "leg_lower_R", (1, 0, 0), 20.0)

    # Attack hand slashes forward with the Kagune!
    if is_right:
        apply_world_rot(arm, "arm_upper_R", (0, 1, 0), -15.0)
        apply_world_rot(arm, "arm_upper_R", (1, 0, 0), -65.0 * k - 10.0)
        apply_world_rot(arm, "arm_lower_R", (1, 0, 0), -20.0)
        apply_world_rot(arm, "arm_upper_L", (0, 1, 0), 25.0)
        apply_world_rot(arm, "arm_lower_L", (1, 0, 0), -35.0)
    else:
        apply_world_rot(arm, "arm_upper_L", (0, 1, 0), 15.0)
        apply_world_rot(arm, "arm_upper_L", (1, 0, 0), -65.0 * k - 10.0)
        apply_world_rot(arm, "arm_lower_L", (1, 0, 0), -20.0)
        apply_world_rot(arm, "arm_upper_R", (0, 1, 0), -25.0)
        apply_world_rot(arm, "arm_lower_R", (1, 0, 0), -35.0)

    # THE STRIKING KAGUNE WHIPS STRAIGHT FORWARD LIKE A SPEAR!
    for b in range(5):
        # Forward lunge (+X rotation pitches upward/forward over shoulder!) + straighten inward toward center
        apply_world_rot(arm, f"kagune_{strike_side}_{b}", (1, 0, 0), 24.0 * k)
        apply_world_rot(arm, f"kagune_{strike_side}_{b}", (0, 0, 1), 16.0 * sgn * k)

    # Other 3 Kagune recoil/flare slightly for power!
    for other in ("UL", "UR", "LL", "LR"):
        if other == strike_side:
            continue
        osgn = 1.0 if "R" in other else -1.0
        for b in range(5):
            apply_world_rot(arm, f"kagune_{other}_{b}", (0, 0, 1), -6.0 * osgn * k)


def pose_cast(arm, t):
    """Dramatic Kagune burst / finger-crack cast: all 4 Kagune flare wide!"""
    k = math.sin(t * math.pi)
    apply_world_loc(arm, "pelvis", (0.0, 0.0, -0.12 + 0.08 * k))
    apply_world_rot(arm, "spine_1", (1, 0, 0), -12.0 * k)
    apply_world_rot(arm, "head", (1, 0, 0), 10.0 * k)

    # Right hand raised toward face (iconic Kaneki pose), left hand out
    apply_world_rot(arm, "arm_upper_R", (0, 1, 0), -12.0)
    apply_world_rot(arm, "arm_upper_R", (1, 0, 0), -75.0 * k)
    apply_world_rot(arm, "arm_lower_R", (1, 0, 0), -80.0 * k)

    apply_world_rot(arm, "arm_upper_L", (0, 1, 0), 10.0)
    apply_world_rot(arm, "arm_upper_L", (1, 0, 0), -35.0 * k)
    apply_world_rot(arm, "arm_lower_L", (1, 0, 0), -25.0 * k)

    # All 4 Kagune flare aggressively outward & forward!
    for side in ("UL", "UR", "LL", "LR"):
        sgn = 1.0 if "R" in side else -1.0
        for b in range(5):
            apply_world_rot(arm, f"kagune_{side}_{b}", (1, 0, 0), 14.0 * k)
            apply_world_rot(arm, f"kagune_{side}_{b}", (0, 0, 1), -10.0 * sgn * k)


def pose_die(arm, t):
    """Dramatic collapse to knees and forward onto the ground."""
    k = min(1.0, t * 1.15)
    ease = k * k * (3.0 - 2.0 * k)
    apply_world_loc(arm, "pelvis", (0.0, -0.9 * ease, -2.1 * ease))
    apply_world_rot(arm, "pelvis", (1, 0, 0), 75.0 * ease)
    apply_world_rot(arm, "spine_1", (1, 0, 0), 20.0 * ease)
    apply_world_rot(arm, "head", (1, 0, 0), 25.0 * ease)
    apply_world_rot(arm, "leg_lower_L", (1, 0, 0), 85.0 * ease)
    apply_world_rot(arm, "leg_lower_R", (1, 0, 0), 75.0 * ease)
    apply_world_rot(arm, "arm_upper_L", (1, 0, 0), -40.0 * ease)
    apply_world_rot(arm, "arm_upper_R", (1, 0, 0), -30.0 * ease)
    for side in ("UL", "UR", "LL", "LR"):
        for b in range(5):
            apply_world_rot(arm, f"kagune_{side}_{b}", (1, 0, 0), -14.0 * ease)


def export_fbx_safe(**kwargs):
    win = bpy.context.window_manager.windows[0]
    area = next((a for a in win.screen.areas if a.type == "VIEW_3D"), win.screen.areas[0])
    region = next((r for r in area.regions if r.type == "WINDOW"), area.regions[0])
    with bpy.context.temp_override(window=win, area=area, region=region):
        bpy.ops.export_scene.fbx(**kwargs)


def export_fbx_anim(arm, act, end_frame, out_path):
    arm.animation_data.action = act
    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = end_frame
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    export_fbx_safe(
        filepath=out_path,
        use_selection=True,
        object_types={"ARMATURE"},
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_actions=False,
        bake_anim_use_nla_strips=False,
        bake_anim_simplify_factor=0.0,
    )
    print("Exported anim FBX:", out_path)


def main():
    bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
    arm = bpy.data.objects.get("bex_base")
    if not arm:
        raise RuntimeError("bex_base Armature not found!")

    # Remove old Bex actions so file is clean
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)

    # 1. Add 20 animated Kagune bones + rebuild UV-mapped Kagune
    add_kagune_bones_and_mesh(arm)

    # Export clean Bind-Pose base mesh FBX (with 20 new Kagune bones + UV-mapped Kagune!)
    reset_pose(arm)
    arm.animation_data_clear()
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and not o.hide_viewport:
            o.select_set(True)
    export_fbx_safe(
        filepath=OUT_FBX,
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        add_leaf_bones=False,
        bake_anim=False,
        mesh_smooth_type="FACE",
    )
    print("Exported updated base FBX with 20 Kagune bones:", OUT_FBX)

    # 2. Build all 6 custom Tokyo Ghoul animations!
    acts = [
        ("kaneki_idle", 60, pose_idle),
        ("kaneki_run", 24, pose_run),
        ("kaneki_attack_1", 24, lambda a, t: pose_attack(a, t, "UR")),
        ("kaneki_attack_2", 24, lambda a, t: pose_attack(a, t, "UL")),
        ("kaneki_cast", 24, pose_cast),
        ("kaneki_die", 36, pose_die),
    ]
    for name, end_f, fn in acts:
        act = make_action(arm, name, end_f, fn)
        export_fbx_anim(arm, act, end_f, os.path.join(ANIMS_DIR, f"{name}.fbx"))

    # Set preview to kaneki_attack_1 so user can immediately see the Kagune whip attack!
    arm.animation_data.action = bpy.data.actions["kaneki_attack_1"]
    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = 24
    bpy.context.scene.frame_set(10)

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("Saved animated blend:", OUT_BLEND)


if __name__ == "__main__":
    main()
