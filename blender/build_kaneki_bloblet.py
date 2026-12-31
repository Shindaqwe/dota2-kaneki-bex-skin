"""
Build Kaneki Ken's Q-Skill Summoned Creatures (Cosmic Horrors -> bloblet / bloblet_01 / bloblet_small_01):
Sleek, crawling armored crimson-black Tokyo Ghoul Mini-Centipedes with twin mandibles,
segmented chitin plates, 16 scuttling legs, and crawl/bite animations!
Exports:
  - mod_src/source_fbx/kaneki_bloblet.fbx
  - mod_src/source_fbx/anims/kaneki_bloblet_run.fbx
  - mod_src/source_fbx/anims/kaneki_bloblet_attack.fbx
"""

import bpy
import bmesh
import math
from mathutils import Vector, Matrix
from pathlib import Path

OUT_FBX = Path(r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex\mod_src\source_fbx\kaneki_bloblet.fbx")
OUT_RUN = Path(r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex\mod_src\source_fbx\anims\kaneki_bloblet_run.fbx")
OUT_ATK = Path(r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex\mod_src\source_fbx\anims\kaneki_bloblet_attack.fbx")


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m, do_unlink=True)
    for a in list(bpy.data.armatures):
        bpy.data.armatures.remove(a, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)


def box_uv(bm, scale=0.8):
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u, v)


def add_plate(bm, center, rx, ry, rz, mat_idx=0):
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    verts = res["verts"]
    for v in verts:
        x, y, z = v.co.x * rx, v.co.y * ry, v.co.z * rz
        if z < 0:
            z *= 0.45
        v.co = center + Vector((x, y, z))
    for f in set(f for v in verts for f in v.link_faces):
        f.material_index = mat_idx
        f.smooth = True


def add_leg(bm, p0, p1, p2, r0=0.045, r1=0.028, r2=0.008, mat_idx=1):
    pts = [p0, p1, p2]
    rads = [r0, r1, r2]
    rings = []
    sides = 5
    for i, (pt, rad) in enumerate(zip(pts, rads)):
        if i == 0:
            d = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            d = (pts[-1] - pts[-2]).normalized()
        else:
            d = (pts[i + 1] - pts[i - 1]).normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        u = d.cross(ref).normalized()
        v = d.cross(u).normalized()
        ring = [bm.verts.new(pt + (u * math.cos(2 * math.pi * s / sides) + v * math.sin(2 * math.pi * s / sides)) * rad) for s in range(sides)]
        rings.append(ring)
    for i in range(len(rings) - 1):
        for s in range(sides):
            sn = (s + 1) % sides
            f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
            f.material_index = mat_idx
            f.smooth = True


def build_mini_centipede():
    clear_scene()
    mat_red = bpy.data.materials.new("kaneki_centipede")
    mat_dark = bpy.data.materials.new("kaneki_ult_core")

    bm = bmesh.new()
    # Crawling along -Y (Dota forward!), length ~1.8m (scaled by 0.3937 -> ~70 Dota units long, sleek low predator!)
    segs = 10
    z_base = 0.24
    for i in range(segs):
        u = i / (segs - 1)  # 0 = head (-Y), 1 = tail (+Y)
        y = -0.85 + u * 1.70
        x = math.sin(u * math.pi * 1.6) * 0.14  # sleek S-curve
        z = z_base + (0.06 if i == 0 else 0.0)
        taper = max(0.35, math.sin(u * math.pi) ** 0.42)
        if i == 0:
            taper = 0.92  # fierce head!

        rx = 0.24 * taper
        ry = 0.16 * taper
        rz = 0.15 * taper
        add_plate(bm, Vector((x, y, z)), rx, ry, rz, mat_idx=0)

        # Dark chitin joint between segments
        if i < segs - 1:
            add_plate(bm, Vector((x, y + 0.09, z - 0.01)), rx * 0.72, ry * 0.65, rz * 0.72, mat_idx=1)

        # Scuttling legs on both sides!
        if 1 <= i <= segs - 2:
            for sgn in (-1.0, 1.0):
                p0 = Vector((x + sgn * rx * 0.85, y, z))
                p1 = Vector((x + sgn * (rx + 0.24), y - 0.04, z + 0.08))
                p2 = Vector((x + sgn * (rx + 0.38), y - 0.08, 0.01))
                add_leg(bm, p0, p1, p2, r0=0.036 * taper, r1=0.022 * taper, r2=0.007, mat_idx=1)

        # Twin curved crimson mandibles on head!
        if i == 0:
            for sgn in (-1.0, 1.0):
                m0 = Vector((x + sgn * 0.11, y - 0.12, z))
                m1 = Vector((x + sgn * 0.24, y - 0.34, z + 0.02))
                m2 = Vector((x + sgn * 0.09, y - 0.50, z - 0.02))
                add_leg(bm, m0, m1, m2, r0=0.052, r1=0.032, r2=0.008, mat_idx=0)

    box_uv(bm, scale=0.8)
    mesh = bpy.data.meshes.new("Kaneki_Bloblet_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_red)
    mesh.materials.append(mat_dark)
    obj = bpy.data.objects.new("Kaneki_Bloblet", mesh)
    bpy.context.collection.objects.link(obj)

    # 3-bone spine rig so it slithers & lunges!
    arm_data = bpy.data.armatures.new("Kaneki_Bloblet_Armature")
    arm = bpy.data.objects.new("Kaneki_Bloblet_Armature", arm_data)
    bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")

    b_root = arm_data.edit_bones.new("root")
    b_root.head = (0.0, 0.0, 0.0)
    b_root.tail = (0.0, 0.0, 0.3)

    b_front = arm_data.edit_bones.new("seg_front")
    b_front.head = (0.0, -0.20, z_base)
    b_front.tail = (0.0, -0.95, z_base)
    b_front.parent = b_root

    b_back = arm_data.edit_bones.new("seg_back")
    b_back.head = (0.0, 0.20, z_base)
    b_back.tail = (0.0, 0.95, z_base)
    b_back.parent = b_root
    bpy.ops.object.mode_set(mode="OBJECT")

    # Smooth weights along Y
    vg_f = obj.vertex_groups.new(name="seg_front")
    vg_b = obj.vertex_groups.new(name="seg_back")
    for v in mesh.vertices:
        w_f = max(0.0, min(1.0, (0.25 - v.co.y) / 0.50))
        if w_f > 0.001:
            vg_f.add([v.index], w_f, "REPLACE")
        if 1.0 - w_f > 0.001:
            vg_b.add([v.index], 1.0 - w_f, "REPLACE")

    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    obj.parent = arm

    # Export base mesh FBX
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    obj.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=str(OUT_FBX),
        use_selection=True,
        global_scale=0.3937,
        object_types={"ARMATURE", "MESH"},
        add_leaf_bones=False,
        bake_anim=False,
        mesh_smooth_type="FACE",
    )
    print("Exported Mini-Centipede Q-skill creature:", OUT_FBX)

    # Slithering crawl animation
    arm.animation_data_create()
    act_run = bpy.data.actions.new("kaneki_bloblet_run")
    arm.animation_data.action = act_run
    pf = arm.pose.bones["seg_front"]
    pb = arm.pose.bones["seg_back"]
    pr = arm.pose.bones["root"]
    pf.rotation_mode = pb.rotation_mode = pr.rotation_mode = "XYZ"

    ef = 18
    for f in range(ef + 1):
        ang = (f / ef) * 2.0 * math.pi
        pf.rotation_euler = (0.0, 0.0, 0.30 * math.sin(ang))
        pb.rotation_euler = (0.0, 0.0, -0.35 * math.sin(ang + 0.8))
        pr.location = (0.0, 0.0, 0.04 * abs(math.sin(ang)))
        pf.keyframe_insert("rotation_euler", frame=f)
        pb.keyframe_insert("rotation_euler", frame=f)
        pr.keyframe_insert("location", frame=f)

    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = ef
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=str(OUT_RUN),
        use_selection=True,
        global_scale=0.3937,
        object_types={"ARMATURE"},
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_actions=False,
        bake_anim_use_nla_strips=False,
        bake_anim_simplify_factor=0.0,
    )

    # Snappy biting lunge attack animation
    act_atk = bpy.data.actions.new("kaneki_bloblet_attack")
    arm.animation_data.action = act_atk
    ef2 = 16
    for f in range(ef2 + 1):
        u = f / ef2
        lunge = math.sin(u * math.pi)
        pf.rotation_euler = (-0.35 * lunge, 0.0, 0.0)
        pb.rotation_euler = (0.20 * lunge, 0.0, 0.0)
        pr.location = (0.0, -0.35 * lunge, 0.14 * lunge)
        pf.keyframe_insert("rotation_euler", frame=f)
        pb.keyframe_insert("rotation_euler", frame=f)
        pr.keyframe_insert("location", frame=f)

    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = ef2
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=str(OUT_ATK),
        use_selection=True,
        global_scale=0.3937,
        object_types={"ARMATURE"},
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_actions=False,
        bake_anim_use_nla_strips=False,
        bake_anim_simplify_factor=0.0,
    )
    print("Exported Mini-Centipede animations!")


if __name__ == "__main__":
    build_mini_centipede()
