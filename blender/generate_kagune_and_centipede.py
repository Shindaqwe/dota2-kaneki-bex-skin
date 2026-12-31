"""
Blender Python Script: Generate Kaneki Ken's Rinkaku Kagune (4 tentacles)
and Kakuja Centipede (for Bex & Bogg's Ultimate - The Howling Mass).

Compatible with Blender 3.6+ and 4.x.
Run inside Blender: Scripting tab -> Open -> Run Script.
"""

import bpy
import bmesh
import math
from mathutils import Vector, Matrix, Euler


def clear_collection(name):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(col)
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def get_or_create_material(name, base_color, emission_color, emission_strength, roughness, metallic=0.1, coat=0.8):
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
        mat.node_tree.nodes.clear()
    else:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        mat.node_tree.nodes.clear()

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    # Blender 4.x vs 3.x socket compatibility
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    elif "Clearcoat" in bsdf.inputs:
        bsdf.inputs["Clearcoat"].default_value = coat

    # Procedural organic vein/scale noise
    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-600, 0)

    noise = nodes.new("ShaderNodeTexNoise")
    noise.location = (-350, 120)
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-100, 120)
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (0.03, 0.002, 0.004, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = base_color

    bump = nodes.new("ShaderNodeBump")
    bump.location = (-50, -150)
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.03

    links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Glowing crimson veins
    em_ramp = nodes.new("ShaderNodeValToRGB")
    em_ramp.location = (-100, -340)
    em_ramp.color_ramp.elements[0].position = 0.66
    em_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    em_ramp.color_ramp.elements[1].position = 0.84
    em_ramp.color_ramp.elements[1].color = emission_color

    links.new(noise.outputs["Fac"], em_ramp.inputs["Fac"])
    if "Emission Color" in bsdf.inputs:
        links.new(em_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    elif "Emission" in bsdf.inputs:
        links.new(em_ramp.outputs["Color"], bsdf.inputs["Emission"])
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def cubic_bezier(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (u**3) * p0 + 3 * (u**2) * t * p1 + 3 * u * (t**2) * p2 + (t**3) * p3


def cubic_bezier_tangent(p0, p1, p2, p3, t):
    u = 1.0 - t
    d = 3 * (u**2) * (p1 - p0) + 6 * u * t * (p2 - p1) + 3 * (t**2) * (p3 - p2)
    return d.normalized()


def build_kagune_tentacle(name, col, p0, p1, p2, p3, mat, segments=36, ring_verts=12, base_radius=0.075):
    bm = bmesh.new()
    rings = []

    for i in range(segments + 1):
        t = i / segments
        pos = cubic_bezier(p0, p1, p2, p3, t)
        tan = cubic_bezier_tangent(p0, p1, p2, p3, t)

        up = Vector((0, 0, 1))
        if abs(tan.dot(up)) > 0.95:
            up = Vector((1, 0, 0))
        side = tan.cross(up).normalized()
        normal = side.cross(tan).normalized()

        # Organic taper: thick root -> slight mid bulge -> razor sharp tip
        if t < 0.75:
            radius = base_radius * (1.0 - 0.35 * t + 0.15 * math.sin(t * math.pi))
        else:
            tip_t = (t - 0.75) / 0.25
            radius = base_radius * (1.0 - 0.35 * 0.75 + 0.15 * math.sin(0.75 * math.pi)) * ((1.0 - tip_t) ** 1.35)
        radius = max(radius, 0.002)

        # Organic pulsing ridges along length
        ridge = 1.0 + 0.14 * math.sin(t * math.pi * 16.0)

        ring = []
        for j in range(ring_verts):
            ang = (j / ring_verts) * 2.0 * math.pi
            # Slight dorsal fin / sharp keel along top & bottom of kagune
            fin = 1.0 + 0.28 * (abs(math.cos(ang)) ** 4)
            r = radius * ridge * fin
            offset = side * (math.cos(ang) * r) + normal * (math.sin(ang) * r * 1.15)
            v = bm.verts.new(pos + offset)
            ring.append(v)
        rings.append(ring)

    # Connect rings
    for i in range(segments):
        r1 = rings[i]
        r2 = rings[i + 1]
        for j in range(ring_verts):
            jn = (j + 1) % ring_verts
            bm.faces.new((r1[j], r1[jn], r2[jn], r2[j]))

    # Cap tip and root
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    for poly in mesh.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def build_kagune_set():
    col = clear_collection("Kaneki_Rinkaku_Kagune")
    mat_kagune = get_or_create_material(
        "Mat_Kaneki_Kagune",
        base_color=(0.45, 0.015, 0.025, 1.0),
        emission_color=(1.0, 0.05, 0.08, 1.0),
        emission_strength=2.2,
        roughness=0.18,
        metallic=0.15,
        coat=0.95,
    )

    # 4 iconic Rinkaku tentacles emerging from lower back (Z ~ 1.05m for ~1.7m character)
    # Dota / Blender scale: 1 Blender unit = 1m here (will be scaled to Dota units on export)
    tentacle_configs = [
        # Upper Left
        (
            "Kagune_UL",
            Vector((-0.07, 0.10, 1.05)),
            Vector((-0.48, 0.55, 1.55)),
            Vector((-0.95, 0.20, 2.05)),
            Vector((-0.65, -0.55, 1.85)),
        ),
        # Upper Right
        (
            "Kagune_UR",
            Vector((0.07, 0.10, 1.05)),
            Vector((0.48, 0.55, 1.55)),
            Vector((0.95, 0.20, 2.05)),
            Vector((0.65, -0.55, 1.85)),
        ),
        # Lower Left
        (
            "Kagune_LL",
            Vector((-0.08, 0.11, 0.96)),
            Vector((-0.62, 0.50, 0.95)),
            Vector((-1.15, -0.05, 1.25)),
            Vector((-0.82, -0.70, 1.15)),
        ),
        # Lower Right
        (
            "Kagune_LR",
            Vector((0.08, 0.11, 0.96)),
            Vector((0.62, 0.50, 0.95)),
            Vector((1.15, -0.05, 1.25)),
            Vector((0.82, -0.70, 1.15)),
        ),
    ]

    # Create Armature for all 4 Kagune tentacles
    arm_data = bpy.data.armatures.new("Kagune_Armature")
    arm_obj = bpy.data.objects.new("Kagune_Armature", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    root_bone = arm_data.edit_bones.new("kagune_root")
    root_bone.head = Vector((0.0, 0.08, 1.00))
    root_bone.tail = Vector((0.0, 0.22, 1.00))

    bones_per_tentacle = 6
    for t_name, p0, p1, p2, p3 in tentacle_configs:
        parent = root_bone
        for b in range(bones_per_tentacle):
            t0 = b / bones_per_tentacle
            t1 = (b + 1) / bones_per_tentacle
            eb = arm_data.edit_bones.new(f"{t_name}_bone_{b}")
            eb.head = cubic_bezier(p0, p1, p2, p3, t0)
            eb.tail = cubic_bezier(p0, p1, p2, p3, t1)
            eb.parent = parent
            eb.use_connect = (b > 0)
            parent = eb

    bpy.ops.object.mode_set(mode="OBJECT")

    # Build meshes and parent to armature with automatic weights
    for t_name, p0, p1, p2, p3 in tentacle_configs:
        t_obj = build_kagune_tentacle(t_name, col, p0, p1, p2, p3, mat_kagune)
        bpy.ops.object.select_all(action="DESELECT")
        t_obj.select_set(True)
        arm_obj.select_set(True)
        bpy.context.view_layer.objects.active = arm_obj
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")

    return col


def build_centipede_kakuja():
    """
    Creates Kaneki's Kakuja Centipede form (for Bex & Bogg's Ultimate: The Howling Mass).
    Coiled armored centipede body with chitinous plates, legs, and mandibles.
    """
    col = clear_collection("Kaneki_Centipede_Kakuja")

    mat_chitin = get_or_create_material(
        "Mat_Centipede_Chitin",
        base_color=(0.14, 0.008, 0.015, 1.0),
        emission_color=(0.95, 0.04, 0.06, 1.0),
        emission_strength=1.8,
        roughness=0.22,
        metallic=0.25,
        coat=1.0,
    )
    mat_flesh = get_or_create_material(
        "Mat_Centipede_Flesh",
        base_color=(0.55, 0.02, 0.03, 1.0),
        emission_color=(1.0, 0.08, 0.05, 1.0),
        emission_strength=3.0,
        roughness=0.12,
        metallic=0.05,
        coat=0.9,
    )

    # Place offset to the right so it doesn't overlap the Kagune preview
    origin_offset = Vector((3.0, 0.0, 0.9))

    num_segments = 18
    bm = bmesh.new()

    def spine_point(t):
        # Coiled menacing spiral-loop (fits the rolling Howling Mass silhouette)
        angle = t * 2.15 * math.pi
        rad = 0.75 * (1.0 - 0.18 * t)
        x = math.cos(angle) * rad
        y = math.sin(angle) * rad
        z = 0.45 * math.sin(angle * 1.5) + 0.18 * t
        return origin_offset + Vector((x, y, z))

    for i in range(num_segments):
        t = i / (num_segments - 1)
        pos = spine_point(t)
        pos_next = spine_point(min(1.0, t + 0.03))
        pos_prev = spine_point(max(0.0, t - 0.03))
        forward = (pos_next - pos_prev).normalized()

        up = Vector((0, 0, 1))
        if abs(forward.dot(up)) > 0.95:
            up = Vector((1, 0, 0))
        right = forward.cross(up).normalized()
        up = right.cross(forward).normalized()

        # Segment scale tapers at head and tail
        scale = 0.19 * (0.55 + 0.55 * math.sin(t * math.pi)) + 0.05
        rot_mat = Matrix((right, forward, up)).transposed().to_4x4()
        xf = Matrix.Translation(pos) @ rot_mat

        # Armored dorsal plate (flattened hex/octagonal shield)
        res_plate = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        plate_verts = res_plate["verts"]
        for v in plate_verts:
            # Flatten into curved centipede armor plate
            v.co.x *= scale * 1.35
            v.co.y *= scale * 1.15
            v.co.z *= scale * 0.65
            if v.co.z < 0:
                v.co.z *= 0.45
            # Sharp side edges
            v.co.z -= 0.18 * (v.co.x ** 2) / max(scale, 0.01)
            v.co = xf @ v.co

        # Pairs of sharp centipede legs on left & right
        for side_sign in (-1.0, 1.0):
            leg_base = pos + right * (side_sign * scale * 1.15) - up * (scale * 0.15)
            leg_mid = leg_base + right * (side_sign * scale * 1.25) + up * (scale * 0.35) - forward * (scale * 0.15)
            leg_tip = leg_mid + right * (side_sign * scale * 0.75) - up * (scale * 1.25) - forward * (scale * 0.35)

            for a, b, r1, r2 in (
                (leg_base, leg_mid, scale * 0.18, scale * 0.11),
                (leg_mid, leg_tip, scale * 0.11, scale * 0.025),
            ):
                vec = b - a
                length = vec.length
                if length < 1e-4:
                    continue
                mid = (a + b) * 0.5
                quat = vec.normalized().to_track_quat("Z", "Y")
                lxf = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
                bmesh.ops.create_cone(
                    bm,
                    cap_ends=True,
                    cap_tris=False,
                    segments=6,
                    radius1=r1,
                    radius2=r2,
                    depth=length,
                    matrix=lxf,
                )

    # Head mandibles (front of segment 0)
    head_pos = spine_point(0.0)
    head_fwd = (spine_point(0.04) - head_pos).normalized() * -1.0
    head_right = head_fwd.cross(Vector((0, 0, 1))).normalized()
    head_up = head_right.cross(head_fwd).normalized()

    for side_sign in (-1.0, 1.0):
        m0 = head_pos + head_right * (side_sign * 0.10) + head_fwd * 0.10
        m1 = m0 + head_right * (side_sign * 0.18) + head_fwd * 0.24 - head_up * 0.04
        m2 = m1 - head_right * (side_sign * 0.12) + head_fwd * 0.22 - head_up * 0.06
        for a, b, r1, r2 in ((m0, m1, 0.055, 0.035), (m1, m2, 0.035, 0.008)):
            vec = b - a
            mid = (a + b) * 0.5
            quat = vec.normalized().to_track_quat("Z", "Y")
            mxf = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
            bmesh.ops.create_cone(
                bm,
                cap_ends=True,
                cap_tris=False,
                segments=8,
                radius1=r1,
                radius2=r2,
                depth=vec.length,
                matrix=mxf,
            )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Centipede_Kakuja_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    for poly in mesh.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new("Centipede_Kakuja", mesh)
    col.objects.link(obj)
    obj.data.materials.append(mat_chitin)

    # Glowing inner energy core along the coiled center
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.52, location=origin_offset + Vector((0, 0, 0.1)))
    core = bpy.context.active_object
    core.name = "Centipede_Kakuja_Core"
    for c in list(core.users_collection):
        c.objects.unlink(core)
    col.objects.link(core)
    core.data.materials.append(mat_flesh)
    bpy.ops.object.shade_smooth()

    return col


def main():
    build_kagune_set()
    build_centipede_kakuja()
    print("Готово! Сгенерированы: Kaneki_Rinkaku_Kagune (с ригом) и Kaneki_Centipede_Kakuja.")


if __name__ == "__main__":
    main()
