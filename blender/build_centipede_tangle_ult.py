"""
Build Kaneki Ken's Kakuja Ultimate: A Writhing Tangle/Knot of Armored Crimson Centipedes ("многоножки в клубке")!
NO sphere inside — 6 thick segmented crimson-black armored centipedes woven tightly into a rolling ball,
with glowing dorsal chitin plates, dark obsidian joints, mandibles, and curved legs bristling outward.
Exports:
  - mod_src/source_fbx/kaneki_bex_ultimate.fbx
  - mod_src/source_fbx/anims/kaneki_ult_roll.fbx
"""

import bpy
import bmesh
import math
from mathutils import Vector, Matrix, Euler
from pathlib import Path

OUT_FBX = Path(r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex\mod_src\source_fbx\kaneki_bex_ultimate.fbx")
OUT_ANIM = Path(r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex\mod_src\source_fbx\anims\kaneki_ult_roll.fbx")
OUT_BLEND = Path(r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex\blender\kaneki_ult_centipede_tangle.blend")


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m, do_unlink=True)
    for a in list(bpy.data.armatures):
        bpy.data.armatures.remove(a, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)


def box_uv(bm, scale=0.45):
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


def add_segment_plate(bm, mat_xform, rx, ry, rz, mat_idx=0):
    """Add a rounded armored chitin carapace segment."""
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    verts = res["verts"]
    for v in verts:
        # Flatten underside, arch dorsal shell slightly
        x, y, z = v.co.x * rx, v.co.y * ry, v.co.z * rz
        if z < 0:
            z *= 0.55
        v.co = mat_xform @ Vector((x, y, z))
    for f in set(f for v in verts for f in v.link_faces):
        f.material_index = mat_idx
        f.smooth = True


def add_leg(bm, origin, out_dir, up_dir, length=0.38, thickness=0.045, mat_idx=1):
    """Add a sharp 2-jointed curved centipede leg pointing outward from the knot."""
    p0 = origin
    p1 = origin + out_dir * (length * 0.55) + up_dir * (length * 0.28)
    p2 = origin + out_dir * length - up_dir * (length * 0.18)

    # Build 2 tapered segments along p0->p1->p2
    pts = [p0, p1, p2]
    rads = [thickness, thickness * 0.65, thickness * 0.12]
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
        ring = []
        for s in range(sides):
            a = 2.0 * math.pi * s / sides
            co = pt + (u * math.cos(a) + v * math.sin(a)) * rad
            ring.append(bm.verts.new(co))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(sides):
            sn = (s + 1) % sides
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx
            f.smooth = True


def build_centipede_tangle():
    clear_scene()

    # Materials matching build_dota_mod.py remaps:
    # 0 = kaneki_centipede (bright glowing crimson chitin dorsal plates)
    # 1 = kaneki_ult_core (dark obsidian-crimson inner joints & sharp legs for contrast!)
    mat_red = bpy.data.materials.new("kaneki_centipede")
    mat_red.diffuse_color = (0.85, 0.05, 0.08, 1.0)
    mat_dark = bpy.data.materials.new("kaneki_ult_core")
    mat_dark.diffuse_color = (0.12, 0.01, 0.02, 1.0)

    bm = bmesh.new()

    # 3 thick, super-clean, unmistakable armored crimson-black Tokyo Ghoul centipedes coiled into a sleek rolling knot!
    center_z = 1.35
    centipede_configs = [
        # (euler_deg, radius, turns, wave_amp, segs)
        ((0,   0,   0),   1.18, 1.15, 0.14, 22),
        ((60,  55,  20),  1.14, 1.15, 0.14, 22),
        ((-60, 50, -35),  1.10, 1.15, 0.14, 22),
    ]

    for c_idx, (eul_deg, R, turns, wamp, segs) in enumerate(centipede_configs):
        rot_m = Euler([math.radians(a) for a in eul_deg], "XYZ").to_matrix().to_4x4()

        # Sample smooth 3D coiled curve wrapping around the knot
        pts = []
        for i in range(segs):
            u = i / (segs - 1)
            theta = u * turns * 2.0 * math.pi + c_idx * 0.9
            phi = math.sin(u * math.pi * 2.0 + c_idx) * 0.72
            r_loc = R * (0.88 + 0.14 * math.sin(u * math.pi)) + wamp * math.sin(theta * 2.0)
            p = Vector((
                r_loc * math.cos(phi) * math.cos(theta),
                r_loc * math.cos(phi) * math.sin(theta),
                r_loc * math.sin(phi),
            ))
            p = (rot_m @ p) + Vector((0.0, 0.0, center_z))
            pts.append(p)

        for i in range(segs):
            u = i / (segs - 1)
            # Taper at head & tail
            taper = math.sin(u * math.pi) ** 0.45
            taper = max(0.38, taper)

            p = pts[i]
            if i == 0:
                fwd = (pts[1] - pts[0]).normalized()
            elif i == segs - 1:
                fwd = (pts[-1] - pts[-2]).normalized()
            else:
                fwd = (pts[i + 1] - pts[i - 1]).normalized()

            out = (p - Vector((0.0, 0.0, center_z)))
            if out.length < 1e-4:
                out = Vector((0, 0, 1))
            else:
                out.normalize()
            side = fwd.cross(out).normalized()
            up = side.cross(fwd).normalized()

            basis = Matrix((
                (side.x, fwd.x, up.x, p.x),
                (side.y, fwd.y, up.y, p.y),
                (side.z, fwd.z, up.z, p.z),
                (0.0,    0.0,   0.0,  1.0),
            ))

            # Bold crimson dorsal armor plate + jet-black segmented gap for crystal-clear centipede readability!
            rx = 0.34 * taper
            ry = 0.22 * taper
            rz = 0.20 * taper
            add_segment_plate(bm, basis, rx, ry, rz, mat_idx=0)

            if i < segs - 1:
                mid_p = (pts[i] + pts[i + 1]) * 0.5
                mid_basis = basis.copy()
                mid_basis.translation = mid_p
                add_segment_plate(bm, mid_basis, rx * 0.78, ry * 0.60, rz * 0.78, mat_idx=1)

            # Sleek, short curved centipede legs (every other segment so silhouette stays clean, not spiky noise!)
            if 1 <= i <= segs - 2 and i % 2 == 0:
                for sgn in (-1.0, 1.0):
                    leg_orig = p + side * (sgn * rx * 0.85)
                    leg_dir = (side * sgn * 0.82 + out * 0.45).normalized()
                    add_leg(bm, leg_orig, leg_dir, out, length=0.34 * taper, thickness=0.044 * taper, mat_idx=1)

            # Twin curved crimson mandibles on each centipede head!
            if i == 0:
                for sgn in (-1.0, 1.0):
                    m_orig = p + side * (sgn * 0.14) + fwd * (-0.14)
                    m_dir = (-fwd * 0.85 + side * (sgn * 0.35)).normalized()
                    add_leg(bm, m_orig, m_dir, out, length=0.48, thickness=0.062, mat_idx=0)

    box_uv(bm, scale=0.45)
    mesh = bpy.data.meshes.new("Kaneki_Centipede_Tangle_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_red)
    mesh.materials.append(mat_dark)

    obj = bpy.data.objects.new("Kaneki_Centipede_Tangle", mesh)
    bpy.context.collection.objects.link(obj)

    # Create simple root + spin_core armature so the whole centipede knot rolls & writhes smoothly!
    arm_data = bpy.data.armatures.new("Kaneki_Ult_Armature")
    arm = bpy.data.objects.new("Kaneki_Ult_Armature", arm_data)
    bpy.context.collection.objects.link(arm)

    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    b_root = arm_data.edit_bones.new("root")
    b_root.head = (0.0, 0.0, 0.0)
    b_root.tail = (0.0, 0.0, 0.5)

    b_ball = arm_data.edit_bones.new("centipede_ball")
    b_ball.head = (0.0, 0.0, center_z)
    b_ball.tail = (0.0, 0.0, center_z + 0.8)
    b_ball.parent = b_root
    bpy.ops.object.mode_set(mode="OBJECT")

    # Bind mesh 100% to centipede_ball
    vg = obj.vertex_groups.new(name="centipede_ball")
    vg.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    obj.parent = arm

    # Export clean static FBX (bind pose)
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
    print("Exported Centipede Tangle Ultimate FBX:", OUT_FBX)

    # Animate smooth rolling + organic writhing pulse!
    act = bpy.data.actions.new("kaneki_ult_roll")
    arm.animation_data_create()
    arm.animation_data.action = act
    pb = arm.pose.bones["centipede_ball"]
    pb.rotation_mode = "XYZ"

    ef = 24
    for f in range(ef + 1):
        t = f / ef
        ang = t * 2.0 * math.pi
        # Pure smooth forward rolling rotation (zero non-uniform scale distortion!)
        pb.rotation_euler = (-ang, math.sin(ang) * 0.12, 0.0)
        pb.keyframe_insert(data_path="rotation_euler", frame=f)

    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = ef
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=str(OUT_ANIM),
        use_selection=True,
        global_scale=0.3937,
        object_types={"ARMATURE"},
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_actions=False,
        bake_anim_use_nla_strips=False,
        bake_anim_simplify_factor=0.0,
    )
    print("Exported Centipede Tangle Roll Anim FBX:", OUT_ANIM)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))


if __name__ == "__main__":
    build_centipede_tangle()
