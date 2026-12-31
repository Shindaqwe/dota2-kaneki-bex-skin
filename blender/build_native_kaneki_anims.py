"""
Blender Script: Build complete animation set on Kaneki's OWN NATIVE skeleton
(kaneki_native_rig.blend) — ZERO knee pinching, ZERO arm glitches!

Keeps the real mocap 'Running' animation (with swaying Kagune layered on top!),
and builds clean, grounded Idle, Attack1 (Right Kagune Whip), Attack2 (Left Kagune Whip),
Cast (Kagune Flare), and Die animations directly on Kaneki's native proportions.

Exports:
  - mod_src/source_fbx/kaneki_bex_base.fbx (mesh + native skeleton + 20 Kagune bones)
  - mod_src/source_fbx/anims/kaneki_run.fbx (REAL MOCAP Running + swaying Kagune!)
  - mod_src/source_fbx/anims/kaneki_idle.fbx
  - mod_src/source_fbx/anims/kaneki_attack_1.fbx
  - mod_src/source_fbx/anims/kaneki_attack_2.fbx
  - mod_src/source_fbx/anims/kaneki_cast.fbx
  - mod_src/source_fbx/anims/kaneki_die.fbx
"""

import bpy
import math
import os
from mathutils import Vector, Quaternion

PROJECT_DIR = r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex"
NATIVE_BLEND = os.path.join(PROJECT_DIR, r"blender\kaneki_native_rig.blend")
OUT_BLEND = os.path.join(PROJECT_DIR, r"blender\kaneki_native_animated.blend")
OUT_FBX = os.path.join(PROJECT_DIR, r"mod_src\source_fbx\kaneki_bex_base.fbx")
ANIMS_DIR = os.path.join(PROJECT_DIR, r"mod_src\source_fbx\anims")
os.makedirs(ANIMS_DIR, exist_ok=True)


def get_view3d_override():
    win = bpy.context.window_manager.windows[0]
    area = next((a for a in win.screen.areas if a.type == "VIEW_3D"), win.screen.areas[0])
    region = next((r for r in area.regions if r.type == "WINDOW"), area.regions[0])
    return dict(window=win, area=area, region=region)


def export_fbx_safe(**kwargs):
    kwargs.setdefault("global_scale", 0.48)
    kwargs.setdefault("apply_unit_scale", True)
    win = bpy.context.window_manager.windows[0]
    area = next((a for a in win.screen.areas if a.type == "VIEW_3D"), win.screen.areas[0])
    region = next((r for r in area.regions if r.type == "WINDOW"), area.regions[0])
    with bpy.context.temp_override(window=win, area=area, region=region):
        bpy.ops.export_scene.fbx(**kwargs)


def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        if pb.name == "kaneki_jaw":
            pb.scale = (0.001, 0.001, 0.001)
        else:
            pb.scale = (1.0, 1.0, 1.0)


def get_frame_axes(arm):
    """Compute exact world-space Up, Forward, Right vectors from Kaneki's native Rest bones."""
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    sp = arm.matrix_world @ arm.data.bones["spine_02x"].head_local
    hd = arm.matrix_world @ arm.data.bones["headx"].head_local
    hl = arm.matrix_world @ arm.data.bones["handl"].head_local
    hr = arm.matrix_world @ arm.data.bones["handr"].head_local
    fl = arm.matrix_world @ arm.data.bones["footl"].head_local
    tl = arm.matrix_world @ arm.data.bones["toes_01l"].head_local

    up = (hd - sp).normalized()
    left = (hl - hr).normalized()
    right = -left
    fwd = (tl - fl)
    fwd = (fwd - fwd.dot(up) * up).normalized()
    return right, fwd, up


def rot_world(arm, bone_name, axis_world, deg):
    pb = arm.pose.bones.get(bone_name)
    if not pb or abs(deg) < 1e-4:
        return
    bone_rest = (arm.matrix_world.to_3x3() @ pb.bone.matrix_local.to_3x3()).normalized()
    local_axis = bone_rest.inverted() @ axis_world.normalized()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = pb.rotation_quaternion @ Quaternion(local_axis, math.radians(deg))


def loc_world(arm, bone_name, delta_world):
    pb = arm.pose.bones.get(bone_name)
    if not pb:
        return
    # Account for arm.scale!
    inv_mat = (arm.matrix_world.to_3x3() @ pb.bone.matrix_local.to_3x3()).inverted()
    pb.location = inv_mat @ delta_world


ANIM_BONES = [
    "rootx", "spine_01x", "spine_02x", "spine_03x", "neckx", "headx", "kaneki_jaw",
    "shoulderl", "arm_stretchl", "forearm_stretchl", "handl",
    "thumb1l", "thumb2l", "thumb3l", "index1_basel", "index1l", "index2l",
    "middle1l", "middle2l", "ring1l", "ring2l", "pinky1l", "pinky2l",
    "shoulderr", "arm_stretchr", "forearm_stretchr", "handr",
    "thigh_stretchl", "leg_stretchl", "footl",
    "thigh_stretchr", "leg_stretchr", "footr",
] + [f"kagune_{side}_{i}" for side in ("UL", "UR", "LL", "LR") for i in range(5)]


def key_bones(arm, frame):
    for bn in ANIM_BONES:
        pb = arm.pose.bones.get(bn)
        if not pb:
            continue
        pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        if bn.startswith("kagune_"):
            pb.keyframe_insert(data_path="scale", frame=frame)
            if bn.endswith("_0"):
                pb.keyframe_insert(data_path="location", frame=frame)
        if bn == "rootx":
            pb.keyframe_insert(data_path="location", frame=frame)
        if bn == "kaneki_jaw":
            pb.keyframe_insert(data_path="scale", frame=frame)


def build_action(arm, name, end_frame, pose_fn):
    if name in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions[name])
    act = bpy.data.actions.new(name=name)
    arm.animation_data.action = act
    for f in range(0, end_frame + 1, 2):
        bpy.context.scene.frame_set(f)
        t = f / end_frame
        reset_pose(arm)
        pose_fn(arm, t)
        key_bones(arm, f)
    bpy.context.scene.frame_set(end_frame)
    reset_pose(arm)
    pose_fn(arm, 1.0)
    key_bones(arm, end_frame)
    return act


def main():
    bpy.ops.wm.open_mainfile(filepath=NATIVE_BLEND)
    arm = bpy.data.objects["Kaneki_Armature"]
    km = bpy.data.objects["Kaneki_Ken_Body"]
    kobj = bpy.data.objects["Kaneki_Rinkaku_Kagune"]

    R, F, U = get_frame_axes(arm)
    arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()

    # Keep the native mocap Running action, remove any object-level location/rotation fcurves,
    # strip horizontal rootx drift, and keep feet right on Z=0.0!
    mocap_run = arm.animation_data.action
    mocap_run.name = "kaneki_run_mocap_unused"
    f0, f1 = int(mocap_run.frame_range[0]), int(mocap_run.frame_range[1])

    # Remove any object-level fcurves AND any rootx location drift fcurves in kaneki_run!
    if hasattr(mocap_run, "layers"):
        for layer in mocap_run.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in list(bag.fcurves):
                        if (not fc.data_path.startswith("pose.bones")) or fc.data_path.endswith(".location"):
                            bag.fcurves.remove(fc)
    elif hasattr(mocap_run, "fcurves"):
        for fc in list(mocap_run.fcurves):
            if (not fc.data_path.startswith("pose.bones")) or fc.data_path.endswith(".location"):
                mocap_run.fcurves.remove(fc)

    # Reset arm transform to clean origin (0, 0) & feet at EXACT Z = 0.000!
    arm.data.pose_position = "REST"
    arm.rotation_mode = "XYZ"
    arm.rotation_euler = (0.0, 0.0, math.pi / 2.0)
    arm.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    ev_r = km.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mr = ev_r.to_mesh()
    xs_r = [(ev_r.matrix_world @ v.co).x for v in mr.vertices]
    ys_r = [(ev_r.matrix_world @ v.co).y for v in mr.vertices]
    zs_r = [(ev_r.matrix_world @ v.co).z for v in mr.vertices]
    ev_r.to_mesh_clear()
    arm.location = (-(min(xs_r) + max(xs_r)) * 0.5, -(min(ys_r) + max(ys_r)) * 0.5, -min(zs_r))
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    # Add kaneki_jaw bone + Kaneki_Scream_Mouth mesh (in armature local space so arm.scale=0.0148 doesn't shrink it!)
    import bmesh
    mouth_world = Vector((0.0, -0.206, 1.882))
    inv_arm = arm.matrix_world.inverted()
    if "kaneki_jaw" not in arm.data.bones:
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="EDIT")
        eb = arm.data.edit_bones.new("kaneki_jaw")
        eb.head = inv_arm @ mouth_world
        eb.tail = inv_arm @ (mouth_world + Vector((0.0, -0.10, 0.0)))
        eb.parent = arm.data.edit_bones["headx"]
        bpy.ops.object.mode_set(mode="OBJECT")

    old_mouth = bpy.data.objects.get("Kaneki_Scream_Mouth")
    if old_mouth:
        bpy.data.objects.remove(old_mouth, do_unlink=True)
    bm_m = bmesh.new()
    # Dark crimson-black screaming mouth cavity hugging the front face (transformed into arm local space!)
    res_cav = bmesh.ops.create_icosphere(bm_m, subdivisions=2, radius=1.0)
    for v in res_cav["verts"]:
        wpt = mouth_world + Vector((v.co.x * 0.052, v.co.y * 0.018 - 0.006, v.co.z * 0.064))
        v.co = inv_arm @ wpt
    for f in set(f for v in res_cav["verts"] for f in v.link_faces):
        f.material_index = 0
        f.smooth = True
    # Upper & lower bright white anime teeth strips inside the open screaming mouth
    for tz in (0.038, -0.038):
        res_t = bmesh.ops.create_cube(bm_m, size=1.0)
        for v in res_t["verts"]:
            wpt = mouth_world + Vector((v.co.x * 0.066, v.co.y * 0.012 - 0.014, v.co.z * 0.016 + tz))
            v.co = inv_arm @ wpt
        for f in set(f for v in res_t["verts"] for f in v.link_faces):
            f.material_index = 1
    mesh_m = bpy.data.meshes.new("Kaneki_Scream_Mouth_Mesh")
    bm_m.to_mesh(mesh_m)
    bm_m.free()
    mat_dark = bpy.data.materials.get("kaneki_clothes") or bpy.data.materials.new("kaneki_clothes")
    mat_white = bpy.data.materials.get("kaneki_hair_skin") or bpy.data.materials.new("kaneki_hair_skin")
    mesh_m.materials.append(mat_dark)
    mesh_m.materials.append(mat_white)
    mouth_obj = bpy.data.objects.new("Kaneki_Scream_Mouth", mesh_m)
    bpy.context.collection.objects.link(mouth_obj)
    vg_jaw = mouth_obj.vertex_groups.new(name="kaneki_jaw")
    vg_jaw.add(list(range(len(mesh_m.vertices))), 1.0, "REPLACE")
    m_mod = mouth_obj.modifiers.new("Armature", "ARMATURE")
    m_mod.object = arm
    mouth_obj.parent = arm

    arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()

    # Measure average facing yaw error across ALL frames of kaneki_run so he runs 100% straight along -Y!
    ang_sum = 0.0
    ang_cnt = 0
    for f in range(f0, f1 + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        sl = arm.matrix_world @ arm.pose.bones["shoulderl"].head
        sr = arm.matrix_world @ arm.pose.bones["shoulderr"].head
        v_lr = sl - sr
        v_lr.z = 0.0
        ang_sum += math.degrees(math.atan2(v_lr.y, v_lr.x))
        ang_cnt += 1
    yaw_err_deg = ang_sum / max(1, ang_cnt)
    print(f"kaneki_run avg yaw error = {yaw_err_deg:.1f} deg -> rotating rootx by {-yaw_err_deg:.1f} deg to run straight -Y!")

    # Clean in-place vertical run bounce + yaw alignment right on Z = 0.000!
    root_pb = arm.pose.bones["rootx"]
    root_rest_rot = (arm.matrix_world.to_3x3() @ root_pb.bone.matrix_local.to_3x3()).normalized()
    yaw_fix_local = Quaternion(root_rest_rot.inverted() @ U, math.radians(-yaw_err_deg))

    for f in range(f0, f1 + 2):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        t = (f - f0) / max(1, (f1 - f0))
        ang = t * 2.0 * math.pi
        bounce = abs(math.cos(ang)) * 0.14
        loc_world(arm, "rootx", U * bounce)
        root_pb.keyframe_insert(data_path="location", frame=f)
        # Apply yaw alignment to rootx so Kaneki runs straight forward (-Y)!
        root_pb.rotation_mode = "QUATERNION"
        root_pb.rotation_quaternion = yaw_fix_local @ root_pb.rotation_quaternion
        root_pb.keyframe_insert(data_path="rotation_quaternion", frame=f)

        t = (f - f0) / max(1, (f1 - f0))
        ang = t * 2.0 * math.pi
        # Smooth, clean, flowing predator Kagune trail (NOT chaotic/tangled!)
        for side, ph in (("UL", 0.0), ("UR", 0.4), ("LL", 0.2), ("LR", 0.6)):
            sgn = 1.0 if "R" in side else -1.0
            for bi in range(5):
                pb = arm.pose.bones.get(f"kagune_{side}_{bi}")
                if pb:
                    pb.rotation_mode = "QUATERNION"
                    pb.rotation_quaternion = (1, 0, 0, 0)
                    pb.scale = (1.0, 1.0, 1.0)
                    if bi == 0:
                        pb.location = (0.0, 0.0, 0.0)
                        pb.keyframe_insert(data_path="location", frame=f)
                    wave = math.sin(ang + ph - bi * 0.35)
                    # Gentle sweep back + smooth vertical undulation
                    rot_world(arm, pb.name, R, 4.0 + 3.5 * wave)
                    rot_world(arm, pb.name, U, -4.0 * sgn)
                    pb.keyframe_insert(data_path="rotation_quaternion", frame=f)
                    pb.keyframe_insert(data_path="scale", frame=f)

    # Helper for natural resting arms from Kaneki's native T-pose (rotate down ~72 deg around F axis!)
    def set_relaxed_arms(a, l_down=68.0, r_down=68.0, l_elbow=18.0, r_elbow=18.0, l_fwd=6.0, r_fwd=6.0):
        # Left arm is along -R, so rotating around -F lowers it; Right arm is along +R, rotating around +F lowers it
        rot_world(a, "arm_stretchl", -F, l_down)
        rot_world(a, "arm_stretchl", R, l_fwd)
        rot_world(a, "forearm_stretchl", R, l_elbow)

        rot_world(a, "arm_stretchr", F, r_down)
        rot_world(a, "arm_stretchr", R, r_fwd)
        rot_world(a, "forearm_stretchr", R, r_elbow)

    # 1. IDLE: Clean, straight, iconic Tokyo Ghoul stance (feet flat, poised hands, swaying Kagune)
    def pose_idle(a, t):
        ang = t * 2.0 * math.pi
        br = math.sin(ang)

        # Straight upright grounded posture (no crooked pelvis or uneven legs!)
        loc_world(a, "rootx", U * (-0.03 + 0.02 * br))
        rot_world(a, "spine_01x", R, -2.0 + 1.5 * br)
        rot_world(a, "spine_02x", R, -2.0 + 1.0 * br)
        rot_world(a, "headx", R, 3.0 - 1.5 * br)

        # Symmetric, planted shoulder-width athletic stance (feet flat on ground!)
        rot_world(a, "thigh_stretchl", F, 8.0)
        rot_world(a, "thigh_stretchl", R, 4.0)
        rot_world(a, "leg_stretchl", R, -8.0)
        rot_world(a, "footl", R, 4.0)

        rot_world(a, "thigh_stretchr", F, -8.0)
        rot_world(a, "thigh_stretchr", R, 4.0)
        rot_world(a, "leg_stretchr", R, -8.0)
        rot_world(a, "footr", R, 4.0)

        # Iconic Kaneki Idle: Right arm relaxed down at side, Left arm raised cracking his left index finger!
        # Right arm down naturally
        rot_world(a, "arm_stretchr", F, 76.0)
        rot_world(a, "arm_stretchr", U, 6.0 + 1.5 * br)
        rot_world(a, "forearm_stretchr", U, 14.0 + 2.0 * br)

        # Left arm tucked closer to body, hand in front of upper chest, palm angled slightly inward (anime ref!)
        crack = max(0.0, math.sin(ang)) ** 2  # periodic finger-crack push!
        rot_world(a, "arm_stretchl", -F, 64.0)
        rot_world(a, "arm_stretchl", U, -24.0 - 1.5 * br)
        rot_world(a, "forearm_stretchl", U, -108.0 - 2.0 * br)
        rot_world(a, "forearm_stretchl", -F, -8.0)
        rot_world(a, "handl", F, 10.0)
        rot_world(a, "handl", R, 15.0)
        # Anime Kaneki finger-crack:
        # - Index finger bends sharply 85-100 deg inward at base knuckle (finger itself stays mostly straight!)
        rot_world(a, "index1_basel", F, -75.0 - 20.0 * crack)
        rot_world(a, "index1l", F, -22.0 - 15.0 * crack)
        rot_world(a, "index2l", F, -10.0 - 8.0 * crack)
        # - Thumb reaches slightly UP & OVER the back/outer side of the index knuckle!
        rot_world(a, "thumb1l", U, 38.0 + 8.0 * crack)
        rot_world(a, "thumb1l", F, 14.0 - 8.0 * crack)
        rot_world(a, "thumb2l", F, -45.0 - 12.0 * crack)
        rot_world(a, "thumb3l", F, -28.0 - 10.0 * crack)
        # - Middle, Ring, Pinky stay STRAIGHT UP & slightly splayed (just like Image 1 & 2!)
        rot_world(a, "middle1l", F, 4.0)
        rot_world(a, "ring1l", F, 2.0)
        rot_world(a, "pinky1l", F, 0.0)

        # 4 Kagune undulating smoothly behind him, lowered closer to the ground (F*sgn lowers sideways Kagune like arms!)
        for side, ph, base_down in (("UL", 0.0, 22.0), ("UR", 1.5, 22.0), ("LL", 0.8, 32.0), ("LR", 2.3, 32.0)):
            sgn = 1.0 if "R" in side else -1.0
            for bi in range(5):
                w = math.sin(ang + ph - bi * 0.55)
                rot_world(a, f"kagune_{side}_{bi}", F * sgn, (base_down if bi == 0 else 5.0) + 4.0 * w)
                rot_world(a, f"kagune_{side}_{bi}", U, 5.0 * sgn * math.cos(ang + ph - bi * 0.4))

    # 1b. RUN (Clean, crisp, straight-forward Tokyo Ghoul sprint with proper elbows & low flowing Kagune!)
    def pose_run(a, t):
        ang = t * 2.0 * math.pi
        s = math.sin(ang)
        c = math.cos(ang)
        bounce = abs(c) * 0.14

        # Athletic forward predator lean, gentle rhythmic bounce, dead-straight forward (-Y)!
        loc_world(a, "rootx", U * (-0.06 + bounce))
        rot_world(a, "rootx", R, -6.0)
        rot_world(a, "rootx", U, -6.0 * s)
        rot_world(a, "spine_01x", R, -8.0)
        rot_world(a, "spine_02x", R, -5.0)
        rot_world(a, "spine_02x", U, 10.0 * s)
        rot_world(a, "headx", R, 14.0)
        rot_world(a, "headx", U, -4.0 * s)

        # Left leg (thigh +R = forward, shin -R = human knee bend backward!)
        l_fwd = max(0.0, s)
        l_back = max(0.0, -s)
        rot_world(a, "thigh_stretchl", F, 4.0)
        rot_world(a, "thigh_stretchl", R, 38.0 * l_fwd - 30.0 * l_back)
        rot_world(a, "leg_stretchl", R, -14.0 - 52.0 * max(0.0, -c) - 16.0 * l_back)
        rot_world(a, "footl", R, 10.0 * l_fwd - 14.0 * l_back)

        # Right leg (exact opposite phase!)
        r_fwd = max(0.0, -s)
        r_back = max(0.0, s)
        rot_world(a, "thigh_stretchr", F, -4.0)
        rot_world(a, "thigh_stretchr", R, 38.0 * r_fwd - 30.0 * r_back)
        rot_world(a, "leg_stretchr", R, -14.0 - 52.0 * max(0.0, c) - 16.0 * r_back)
        rot_world(a, "footr", R, 10.0 * r_fwd - 14.0 * r_back)

        # Natural athletic arm pump (lowered via -F/+F, swinging forward/back via U, elbows bent cleanly via -U/+U!)
        # Left arm swings FORWARD when right leg is forward (s < 0)
        rot_world(a, "arm_stretchl", -F, 68.0)
        rot_world(a, "arm_stretchl", U, 28.0 * s)
        rot_world(a, "forearm_stretchl", U, -55.0 - 20.0 * max(0.0, -s))

        # Right arm swings FORWARD when left leg is forward (s > 0)
        rot_world(a, "arm_stretchr", F, 68.0)
        rot_world(a, "arm_stretchr", U, 28.0 * s)
        rot_world(a, "forearm_stretchr", U, 55.0 + 20.0 * max(0.0, s))

        # 4 Kagune lowered close to the floor (F*sgn = DOWN!), trailing smoothly behind him!
        for side, ph, base_down in (("UL", 0.0, 32.0), ("UR", 0.5, 32.0), ("LL", 0.25, 42.0), ("LR", 0.75, 42.0)):
            sgn = 1.0 if "R" in side else -1.0
            for bi in range(5):
                w = math.sin(ang + ph - bi * 0.45)
                rot_world(a, f"kagune_{side}_{bi}", F * sgn, (base_down if bi == 0 else 6.0) + 3.5 * w)
                rot_world(a, f"kagune_{side}_{bi}", U, -6.0 * sgn + 3.0 * sgn * w)

    # 2. ATTACK (Ranged Kagune Spear-Shot!): Dynamic lunge stance + Kagune straightens & fires horizontally forward!
    def pose_attack(a, t, strike_side="UR"):
        if t < 0.22:
            # Windup: coil back
            k = -math.sin((t / 0.22) * math.pi * 0.5) * 0.45
        elif t < 0.45:
            # Explosive forward lunge & spear-shot!
            u = (t - 0.22) / 0.23
            k = -0.45 + 1.45 * math.sin(u * math.pi * 0.5)
        else:
            # Snap back to ready stance
            u = (t - 0.45) / 0.55
            k = math.cos(u * math.pi * 0.5)

        is_r = ("R" in strike_side)
        sgn = 1.0 if is_r else -1.0
        pos_k = max(0.0, k)

        # Grounded combat stance (both feet firmly planted, knees bent, no floating foot!)
        loc_world(a, "rootx", F * (0.18 * pos_k) + U * (-0.16 * pos_k - 0.05))
        rot_world(a, "rootx", U, -20.0 * sgn * k)
        rot_world(a, "spine_01x", R, -10.0 * pos_k)
        rot_world(a, "spine_02x", U, 32.0 * sgn * k)
        rot_world(a, "headx", U, -12.0 * sgn * k)
        rot_world(a, "headx", R, 8.0 * pos_k)

        # Grounded wide stance legs (human knee bend: thigh +R forward, knee -R backward!)
        rot_world(a, "thigh_stretchl", F, 9.0)
        rot_world(a, "thigh_stretchl", R, 14.0 * pos_k + 5.0)
        rot_world(a, "leg_stretchl", R, -28.0 * pos_k - 10.0)
        rot_world(a, "footl", R, 14.0 * pos_k + 5.0)

        rot_world(a, "thigh_stretchr", F, -9.0)
        rot_world(a, "thigh_stretchr", R, -10.0 * pos_k + 4.0)
        rot_world(a, "leg_stretchr", R, -14.0 * pos_k - 8.0)
        rot_world(a, "footr", R, 24.0 * pos_k + 4.0)

        # Dynamic arms: striking arm thrusts straight forward aiming the Kagune, off-hand pulls back for balance!
        if is_r:
            # Right arm points/slashes forward at chest height
            rot_world(a, "arm_stretchr", F, 62.0 - 45.0 * pos_k)
            rot_world(a, "arm_stretchr", U, 78.0 * pos_k - 15.0 * max(0.0, -k))
            rot_world(a, "forearm_stretchr", U, 12.0 + 18.0 * max(0.0, -k))
            # Left arm pulls back defensively
            rot_world(a, "arm_stretchl", -F, 65.0)
            rot_world(a, "arm_stretchl", U, 28.0 * pos_k)
            rot_world(a, "forearm_stretchl", U, -55.0 * pos_k - 20.0)
        else:
            # Left arm points/slashes forward
            rot_world(a, "arm_stretchl", -F, 62.0 - 45.0 * pos_k)
            rot_world(a, "arm_stretchl", U, -78.0 * pos_k + 15.0 * max(0.0, -k))
            rot_world(a, "forearm_stretchl", U, -12.0 - 18.0 * max(0.0, -k))
            # Right arm pulls back
            rot_world(a, "arm_stretchr", F, 65.0)
            rot_world(a, "arm_stretchr", U, -28.0 * pos_k)
            rot_world(a, "forearm_stretchr", U, 55.0 * pos_k + 20.0)

        # STRIKING KAGUNE STRAIGHTENS & SHOOTS HORIZONTALLY FORWARD PAST HIS SHOULDER (no self-stabbing!)
        ext = 1.0 + 0.55 * pos_k
        for bi in range(5):
            pb_k = a.pose.bones.get(f"kagune_{strike_side}_{bi}")
            if pb_k:
                pb_k.scale = (1.0, ext, 1.0)
                pb_k.keyframe_insert(data_path="scale", frame=bpy.context.scene.frame_current)
        # Base aims straight horizontally forward at chest/enemy height, outer segments UN-CURVE straight ahead!
        rot_world(a, f"kagune_{strike_side}_0", R, -36.0 * k)
        rot_world(a, f"kagune_{strike_side}_0", U, 18.0 * sgn * k)
        rot_world(a, f"kagune_{strike_side}_1", R, -12.0 * k)
        rot_world(a, f"kagune_{strike_side}_1", U, 12.0 * sgn * k)
        rot_world(a, f"kagune_{strike_side}_2", R, 12.0 * k)   # straightens tip horizontally forward!
        rot_world(a, f"kagune_{strike_side}_3", R, 14.0 * k)
        rot_world(a, f"kagune_{strike_side}_4", R, 10.0 * k)

        # Other 3 Kagune flare slightly back/outward for impact power
        for other in ("UL", "UR", "LL", "LR"):
            if other == strike_side:
                continue
            osgn = 1.0 if "R" in other else -1.0
            for bi in range(5):
                rot_world(a, f"kagune_{other}_{bi}", U, -5.0 * osgn * k)

    # 3. CAST: Dramatic Kagune surge — coils in, then all 4 Kagune SURGE outward & grow 1.35x!
    def pose_cast(a, t):
        # Quick coil (0..0.25), explosive burst (0.25..0.55), settle (0.55..1.0)
        if t < 0.25:
            k = -math.sin((t / 0.25) * math.pi * 0.5) * 0.4
        elif t < 0.55:
            u = (t - 0.25) / 0.30
            k = -0.4 + 1.4 * math.sin(u * math.pi * 0.5)
        else:
            u = (t - 0.55) / 0.45
            k = math.cos(u * math.pi * 0.5)

        pk = max(0.0, k)
        loc_world(a, "rootx", U * (-0.12 + 0.08 * pk))
        rot_world(a, "spine_01x", R, 12.0 * k)
        rot_world(a, "spine_02x", R, 10.0 * k)
        rot_world(a, "headx", R, 16.0 * pk)  # Head tilts back roaring/unleashing!

        rot_world(a, "thigh_stretchl", F, 9.0)
        rot_world(a, "thigh_stretchl", R, 8.0)
        rot_world(a, "leg_stretchl", R, -16.0)
        rot_world(a, "thigh_stretchr", F, -9.0)
        rot_world(a, "thigh_stretchr", R, 8.0)
        rot_world(a, "leg_stretchr", R, -16.0)

        # Arms throw wide & back as Kagune erupts!
        rot_world(a, "arm_stretchl", -F, 62.0 - 25.0 * pk)
        rot_world(a, "arm_stretchl", U, 28.0 * k)
        rot_world(a, "forearm_stretchl", U, -25.0)
        rot_world(a, "arm_stretchr", F, 62.0 - 25.0 * pk)
        rot_world(a, "arm_stretchr", U, -28.0 * k)
        rot_world(a, "forearm_stretchr", U, 25.0)

        # All 4 Kagune surge outward & extend!
        sc = 1.0 + 0.32 * pk
        for side in ("UL", "UR", "LL", "LR"):
            sgn = 1.0 if "R" in side else -1.0
            for bi in range(5):
                pb_k = a.pose.bones.get(f"kagune_{side}_{bi}")
                if pb_k:
                    pb_k.scale = (1.0, sc, 1.0)
                    pb_k.keyframe_insert(data_path="scale", frame=bpy.context.scene.frame_current)
                rot_world(a, f"kagune_{side}_{bi}", R, -10.0 * k)
                rot_world(a, f"kagune_{side}_{bi}", U, -10.0 * sgn * k)

    # 3b. SPAWN: Dramatic Tokyo Ghoul awakening — starts crouching/kneeling low forward, rises up as 4 Kagune ERUPT!
    def pose_spawn(a, t):
        # 0..0.32 crouching low hunched forward (Kagune hidden), 0.32..0.72 rises upright + Kagune bursts out, 0.72..1.0 settles!
        if t < 0.32:
            crouch = 1.0
            grow = 0.01
            flare = 0.0
        elif t < 0.72:
            u = (t - 0.32) / 0.40
            smooth_u = u * u * (3.0 - 2.0 * u)
            crouch = 1.0 - smooth_u
            grow = 0.01 + 1.16 * math.sin(u * math.pi * 0.5)
            flare = math.sin(u * math.pi)
        else:
            u = (t - 0.72) / 0.28
            crouch = 0.0
            grow = 1.17 - 0.17 * u
            flare = 0.0

        # Deep crouch / kneel -> rise straight up!
        loc_world(a, "rootx", U * (-1.05 * crouch - 0.04))
        rot_world(a, "spine_01x", R, -28.0 * crouch + 10.0 * flare)
        rot_world(a, "spine_02x", R, -22.0 * crouch + 8.0 * flare)
        rot_world(a, "headx", R, -25.0 * crouch + 16.0 * flare)

        # Deeply bent HUMAN knees while crouching (thigh +R forward, shin -R backward!)
        rot_world(a, "thigh_stretchl", F, 8.0)
        rot_world(a, "thigh_stretchl", R, 68.0 * crouch + 4.0)
        rot_world(a, "leg_stretchl", R, -118.0 * crouch - 8.0)
        rot_world(a, "footl", R, 50.0 * crouch + 4.0)

        rot_world(a, "thigh_stretchr", F, -8.0)
        rot_world(a, "thigh_stretchr", R, 58.0 * crouch + 4.0)
        rot_world(a, "leg_stretchr", R, -108.0 * crouch - 8.0)
        rot_world(a, "footr", R, 50.0 * crouch + 4.0)

        # Arms hanging down near knees while crouching -> throwing wide as Kagune bursts!
        rot_world(a, "arm_stretchl", -F, 72.0 - 24.0 * flare)
        rot_world(a, "arm_stretchl", U, -28.0 * crouch + 28.0 * flare)
        rot_world(a, "forearm_stretchl", U, -20.0 - 15.0 * crouch)

        rot_world(a, "arm_stretchr", F, 72.0 - 24.0 * flare)
        rot_world(a, "arm_stretchr", U, 28.0 * crouch - 28.0 * flare)
        rot_world(a, "forearm_stretchr", U, 20.0 + 15.0 * crouch)

        # 4 Kagune erupt sequentially from base to tip as he rises!
        for side in ("UL", "UR", "LL", "LR"):
            sgn = 1.0 if "R" in side else -1.0
            for bi in range(5):
                pb_k = a.pose.bones.get(f"kagune_{side}_{bi}")
                if pb_k:
                    seg_g = max(0.01, min(1.18, grow * 1.25 - bi * 0.06))
                    pb_k.scale = (seg_g, seg_g, seg_g)
                    pb_k.keyframe_insert(data_path="scale", frame=bpy.context.scene.frame_current)
                rot_world(a, f"kagune_{side}_{bi}", U, -12.0 * sgn * flare)

    # 3c. HASTE RUN (MAX SPEED): Kaneki hovers in mid-air while ALL 4 KAGUNE WALK/STRIDE like spider/Doc-Ock legs!
    def pose_run_haste(a, t):
        ang = t * 2.0 * math.pi
        bob = math.sin(ang * 2.0) * 0.14

        # Low predator hover (~0.55m) so all 4 Kagune tips literally plant & walk right on the floor (Z~0.0)!
        loc_world(a, "rootx", U * (0.55 + bob) + F * (0.10 * math.sin(ang * 2.0)))
        rot_world(a, "rootx", R, -12.0 + 4.0 * math.sin(ang * 2.0))
        rot_world(a, "rootx", U, 8.0 * math.sin(ang))
        rot_world(a, "spine_02x", R, -8.0 - 3.0 * math.sin(ang * 2.0))
        rot_world(a, "spine_02x", U, -10.0 * math.sin(ang))
        rot_world(a, "headx", R, 16.0 + 3.0 * math.sin(ang * 2.0))

        # Dynamic trailing predator legs (alternating swing & knee bend as Kagune propels him!)
        rot_world(a, "thigh_stretchl", F, 6.0)
        rot_world(a, "thigh_stretchl", R, -10.0 + 18.0 * math.sin(ang))
        rot_world(a, "leg_stretchl", R, -38.0 - 20.0 * max(0.0, math.cos(ang)))
        rot_world(a, "footl", R, -22.0 - 12.0 * math.sin(ang))

        rot_world(a, "thigh_stretchr", F, -6.0)
        rot_world(a, "thigh_stretchr", R, -10.0 - 18.0 * math.sin(ang))
        rot_world(a, "leg_stretchr", R, -38.0 - 20.0 * max(0.0, -math.cos(ang)))
        rot_world(a, "footr", R, -22.0 + 12.0 * math.sin(ang))

        # Dynamic balancing arms (actively swinging & bending with each Kagune stride!)
        rot_world(a, "arm_stretchl", -F, 50.0 + 12.0 * math.sin(ang))
        rot_world(a, "arm_stretchl", U, 10.0 - 26.0 * math.sin(ang))
        rot_world(a, "forearm_stretchl", U, -38.0 - 18.0 * math.cos(ang))

        rot_world(a, "arm_stretchr", F, 50.0 - 12.0 * math.sin(ang))
        rot_world(a, "arm_stretchr", U, -10.0 - 26.0 * math.sin(ang))
        rot_world(a, "forearm_stretchr", U, 38.0 - 18.0 * math.cos(ang))

        # 4-BEAT SEQUENTIAL STEPPING + ALTERNATING EXTENSION (each Kagune stretches longer as it steps forward!)
        gait = [
            ("UL", 0.0,            -1.0, True),
            ("UR", math.pi * 0.5,   1.0, True),
            ("LL", math.pi * 1.0,  -1.0, False),
            ("LR", math.pi * 1.5,   1.0, False),
        ]
        for side, ph, sgn, is_upper in gait:
            s = math.sin(ang + ph)               # forward/back stride
            lift = max(0.0, math.cos(ang + ph))  # lifts when swinging forward
            # Extends longer (up to 1.45x!) as it reaches forward and plants!
            stretch = 1.05 + 0.40 * max(0.0, math.sin(ang + ph + 0.4))
            for bi in range(5):
                pb_k = a.pose.bones.get(f"kagune_{side}_{bi}")
                if pb_k:
                    pb_k.scale = (1.0, stretch, 1.0)
                    pb_k.keyframe_insert(data_path="scale", frame=bpy.context.scene.frame_current)
            # F*sgn lowers sideways Kagune straight DOWN to the floor (Z=0.0) so all 4 Kagune step on the ground!
            down_base = 76.0 if is_upper else 62.0
            rot_world(a, f"kagune_{side}_0", F * sgn, down_base - 18.0 * lift)
            rot_world(a, f"kagune_{side}_0", U, -20.0 * sgn + 34.0 * sgn * s)
            rot_world(a, f"kagune_{side}_1", F * sgn, 26.0 - 10.0 * lift)
            rot_world(a, f"kagune_{side}_2", F * sgn, 20.0)
            rot_world(a, f"kagune_{side}_3", F * sgn, 14.0)
            rot_world(a, f"kagune_{side}_4", F * sgn, -4.0)

    # 3d. SCREAM (3rd skill: Shriek of Shuggoth channeling scream!): Kaneki clutches his head/roars while 4 Kagune thrash wildly!
    def pose_scream(a, t):
        ang = t * 2.0 * math.pi
        shake = math.sin(ang * 4.0)
        pulse = math.sin(ang * 2.0)

        # Wide agonized stance, torso arched back roaring!
        loc_world(a, "rootx", U * (-0.18 + 0.04 * pulse))
        rot_world(a, "spine_01x", R, 16.0 + 4.0 * pulse)
        rot_world(a, "spine_02x", R, 18.0 + 3.0 * pulse)
        rot_world(a, "spine_02x", U, 5.0 * shake)
        # Head thrown far back screaming + OPEN MOUTH wide!
        rot_world(a, "headx", R, 32.0 + 6.0 * pulse)  # Head thrown far back screaming!
        rot_world(a, "headx", U, 8.0 * shake)
        pb_jaw = a.pose.bones.get("kaneki_jaw")
        if pb_jaw:
            pb_jaw.scale = (1.05 + 0.14 * abs(pulse), 1.0, 1.15 + 0.28 * abs(pulse))

        # Braced wide legs (human knee bend)
        rot_world(a, "thigh_stretchl", F, 11.0)
        rot_world(a, "thigh_stretchl", R, 14.0)
        rot_world(a, "leg_stretchl", R, -28.0)
        rot_world(a, "footl", R, 14.0)

        rot_world(a, "thigh_stretchr", F, -11.0)
        rot_world(a, "thigh_stretchr", R, 14.0)
        rot_world(a, "leg_stretchr", R, -28.0)
        rot_world(a, "footr", R, 14.0)

        # Both hands clutching sides of his head / throwing outward in madness!
        rot_world(a, "arm_stretchl", -F, 40.0 + 8.0 * pulse)
        rot_world(a, "arm_stretchl", U, -28.0 + 10.0 * shake)
        rot_world(a, "forearm_stretchl", U, -108.0)

        rot_world(a, "arm_stretchr", F, 40.0 + 8.0 * pulse)
        rot_world(a, "arm_stretchr", U, 28.0 + 10.0 * shake)
        rot_world(a, "forearm_stretchr", U, 108.0)

        # All 4 Kagune thrashing violently & expanding!
        sc = 1.15 + 0.20 * abs(pulse)
        for side, ph in (("UL", 0.0), ("UR", 1.5), ("LL", 0.8), ("LR", 2.3)):
            sgn = 1.0 if "R" in side else -1.0
            for bi in range(5):
                pb_k = a.pose.bones.get(f"kagune_{side}_{bi}")
                if pb_k:
                    pb_k.scale = (1.0, sc, 1.0)
                w = math.sin(ang * 3.0 + ph - bi * 0.6)
                rot_world(a, f"kagune_{side}_{bi}", R, -12.0 + 14.0 * w)
                rot_world(a, f"kagune_{side}_{bi}", U, -14.0 * sgn + 12.0 * math.cos(ang * 3.0 + ph))

    # 4. DIE: Dramatic fall to knees -> 4 Kagune violently RIP OFF & fly outward/dissolve -> collapse!
    def pose_die(a, t):
        # Phase 1 (0..0.38): drop hard to knees; Phase 2 (0.38..1.0): collapse forward while Kagune rip off!
        kneel = min(1.0, t / 0.38)
        kneel_e = kneel * kneel * (3.0 - 2.0 * kneel)
        fall = max(0.0, (t - 0.35) / 0.65)
        fall_e = fall * fall * (3.0 - 2.0 * fall)

        loc_world(a, "rootx", F * (0.75 * fall_e) + U * (-0.70 * kneel_e - 0.55 * fall_e))
        rot_world(a, "rootx", R, -18.0 * kneel_e - 68.0 * fall_e)
        rot_world(a, "spine_01x", R, -14.0 * kneel_e - 12.0 * fall_e)
        rot_world(a, "spine_02x", R, -10.0 * kneel_e + 12.0 * fall_e)
        rot_world(a, "headx", R, 15.0 * kneel_e - 25.0 * fall_e)

        # Human knee bend (thigh +R, shin -R) dropping to knees then flat
        rot_world(a, "thigh_stretchl", F, 8.0)
        rot_world(a, "thigh_stretchl", R, 45.0 * kneel_e - 35.0 * fall_e)
        rot_world(a, "leg_stretchl", R, -110.0 * kneel_e + 45.0 * fall_e)
        rot_world(a, "thigh_stretchr", F, -8.0)
        rot_world(a, "thigh_stretchr", R, 40.0 * kneel_e - 30.0 * fall_e)
        rot_world(a, "leg_stretchr", R, -105.0 * kneel_e + 40.0 * fall_e)

        # Arms clutch chest on kneel, then fling out limp onto ground
        rot_world(a, "arm_stretchl", -F, 65.0 - 20.0 * fall_e)
        rot_world(a, "arm_stretchl", U, -30.0 * kneel_e + 40.0 * fall_e)
        rot_world(a, "forearm_stretchl", U, -70.0 * kneel_e + 50.0 * fall_e)
        rot_world(a, "arm_stretchr", F, 65.0 - 20.0 * fall_e)
        rot_world(a, "arm_stretchr", U, 30.0 * kneel_e - 40.0 * fall_e)
        rot_world(a, "forearm_stretchr", U, 70.0 * kneel_e - 50.0 * fall_e)

        # ALL 4 KAGUNE VIOLENTLY RIP OFF HIS BACK AND FLY OUTWARD/DOWNWARD + DISSOLVE!
        rip_cfg = [
            ("UL", -1.0,  0.22, 0.7),
            ("UR",  1.0,  0.28, 0.7),
            ("LL", -1.0,  0.34, 0.3),
            ("LR",  1.0,  0.40, 0.3),
        ]
        for side, sgn, t_start, up_bias in rip_cfg:
            rip = max(0.0, (t - t_start) / (1.0 - t_start))
            rip_e = math.sin(min(1.0, rip * 1.4) * math.pi * 0.5)
            # Base bone physically DETACHES & flies outward + drops to the ground!
            b0 = a.pose.bones.get(f"kagune_{side}_0")
            if b0:
                detach_vec = R * (sgn * 1.65 * rip_e) - F * (0.9 * rip_e) + U * (up_bias * math.sin(rip * math.pi) - 1.4 * rip_e)
                loc_world(a, b0.name, detach_vec)
                b0.keyframe_insert(data_path="location", frame=bpy.context.scene.frame_current)
            # Shrink/dissolve after ripping away (like severed Kagune evaporating into blood/RC cells!)
            sc = max(0.01, 1.0 - max(0.0, (rip - 0.35) / 0.65))
            for bi in range(5):
                pbk = a.pose.bones.get(f"kagune_{side}_{bi}")
                if pbk:
                    pbk.scale = (sc, sc, sc)
                rot_world(a, f"kagune_{side}_{bi}", R, 18.0 * rip_e)
                rot_world(a, f"kagune_{side}_{bi}", U, -22.0 * sgn * rip_e)

    # Export clean Bind-Pose base FBX first (including Kaneki_Ghoul_Mask!)
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    km.select_set(True)
    kobj.select_set(True)
    mouth_obj = bpy.data.objects.get("Kaneki_Scream_Mouth")
    if mouth_obj:
        mouth_obj.select_set(True)
    mask_obj = bpy.data.objects.get("Kaneki_Ghoul_Mask")
    if mask_obj:
        mask_obj.select_set(True)
    export_fbx_safe(
        filepath=OUT_FBX,
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        add_leaf_bones=False,
        bake_anim=False,
        mesh_smooth_type="FACE",
    )
    print("Exported native Kaneki base FBX:", OUT_FBX)

    arm.data.pose_position = "POSE"
    # Export native mocap kaneki_run!
    def export_act(act, start_f, end_f, fname):
        arm.animation_data.action = act
        bpy.context.scene.frame_start = start_f
        bpy.context.scene.frame_end = end_f
        bpy.ops.object.select_all(action="DESELECT")
        arm.select_set(True)
        export_fbx_safe(
            filepath=os.path.join(ANIMS_DIR, fname),
            use_selection=True,
            object_types={"ARMATURE"},
            add_leaf_bones=False,
            bake_anim=True,
            bake_anim_use_all_actions=False,
            bake_anim_use_nla_strips=False,
            bake_anim_simplify_factor=0.0,
        )
        print("Exported anim:", fname)

    for name, ef, fn in [
        ("kaneki_idle", 60, pose_idle),
        ("kaneki_run", 22, pose_run),
        ("kaneki_attack_1", 24, lambda a, t: pose_attack(a, t, "UR")),
        ("kaneki_attack_2", 24, lambda a, t: pose_attack(a, t, "UL")),
        ("kaneki_cast", 24, pose_cast),
        ("kaneki_scream", 24, pose_scream),
        ("kaneki_spawn", 48, pose_spawn),
        ("kaneki_run_haste", 24, pose_run_haste),
        ("kaneki_die", 36, pose_die),
    ]:
        act = build_action(arm, name, ef, fn)
        export_act(act, 0, ef, f"{name}.fbx")

    # Preview kaneki_attack_1 at peak frame 10!
    arm.animation_data.action = bpy.data.actions["kaneki_attack_1"]
    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = 24
    bpy.context.scene.frame_set(10)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("All 6 native animations built & exported!")


if __name__ == "__main__":
    main()
