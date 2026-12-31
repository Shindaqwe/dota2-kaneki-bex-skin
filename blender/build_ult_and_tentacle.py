"""
Blender Script 2/3: Build Kakuja Centipede (Многоножка) for Bex's Ultimate (bex_ultimate.glb)
AND Razor-Sharp Rinkaku Kagune Tentacle for Bex's Tentacle skills (bex_tentacle.glb).

NO chubby smooth ball — fierce, dark-crimson interlocking chitin plates, razor spines,
mandibles, and articulated centipede legs bound to Bex's exact Dota 2 skeletons!
"""

import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

PROJECT_DIR = r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex"
ULT_GLB = os.path.join(PROJECT_DIR, r"raw_dota_bex\files\bex_ultimate.glb")
TENT_GLB = os.path.join(PROJECT_DIR, r"raw_dota_bex\files\bex_tentacle.glb")

OUT_ULT_BLEND = os.path.join(PROJECT_DIR, r"blender\kaneki_centipede_ult.blend")
OUT_ULT_FBX = os.path.join(PROJECT_DIR, r"mod_src\source_fbx\kaneki_bex_ultimate.fbx")

OUT_TENT_BLEND = os.path.join(PROJECT_DIR, r"blender\kaneki_kagune_tentacle.blend")
OUT_TENT_FBX = os.path.join(PROJECT_DIR, r"mod_src\source_fbx\kaneki_bex_tentacle.fbx")

os.makedirs(os.path.dirname(OUT_ULT_FBX), exist_ok=True)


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


def create_crimson_chitin_mat(name="Mat_Centipede_Chitin", dark=True):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.18 if dark else 0.14
    bsdf.inputs["Metallic"].default_value = 0.28 if dark else 0.15
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
    elif "Clearcoat" in bsdf.inputs:
        bsdf.inputs["Clearcoat"].default_value = 1.0

    tc = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.40
    ramp.color_ramp.elements[0].color = (0.025, 0.002, 0.004, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.38, 0.01, 0.018, 1.0) if dark else (0.62, 0.015, 0.025, 1.0)

    em_ramp = nodes.new("ShaderNodeValToRGB")
    em_ramp.color_ramp.elements[0].position = 0.66
    em_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    em_ramp.color_ramp.elements[1].position = 0.84
    em_ramp.color_ramp.elements[1].color = (1.0, 0.04, 0.07, 1.0)

    links.new(tc.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(noise.outputs["Fac"], em_ramp.inputs["Fac"])
    if "Emission Color" in bsdf.inputs:
        links.new(em_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 2.6
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_ultimate_centipede():
    """
    Fierce Kakuja Centipede coiled into a ~6-unit aggressive vortex-ring (no goofy smooth sphere!).
    Bound to bex_ultimate.glb's root bone so it rolls & animates with The Howling Mass!
    """
    clear_scene()
    import_gltf_safe(ULT_GLB)
    arm = next((o for o in bpy.context.scene.objects if o.type == "ARMATURE"), None)
    orig_meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for m in orig_meshes:
        m.hide_viewport = True
        m.hide_render = True

    mat_chitin = create_crimson_chitin_mat("Mat_Centipede_Chitin", dark=True)
    bm = bmesh.new()

    # Exact center of bex_ultimate bounding box (approx Z=0.4)
    center = Vector((0.0, 0.0, 0.2))

    # Build TWO intertwined coiled centipede tails/bodies (just like Kaneki's Half-Kakuja twin centipede tails!)
    for strand in (0, 1):
        phase = strand * math.pi
        num_seg = 24

        def spine_pt(t):
            ang = phase + t * 2.65 * math.pi
            # Tight menacing knot/coil ~2.55 radius (fits ~5.5-6.2 total width of bex_ultimate)
            r = 2.45 * (0.82 + 0.22 * math.sin(t * math.pi))
            x = math.cos(ang) * r
            y = math.sin(ang) * r
            z = math.sin(ang * 1.5 + phase) * 1.45 + (t - 0.5) * 1.1
            return center + Vector((x, y, z))

        for i in range(num_seg):
            t = i / (num_seg - 1)
            pos = spine_pt(t)
            p_next = spine_pt(min(1.0, t + 0.025))
            p_prev = spine_pt(max(0.0, t - 0.025))
            fwd = (p_next - p_prev).normalized()
            radial = (pos - center).normalized()
            right = fwd.cross(radial).normalized()
            up = right.cross(fwd).normalized()

            scale = 0.68 * (0.45 + 0.65 * math.sin(t * math.pi)) + 0.22
            xf = Matrix.Translation(pos) @ Matrix((right, fwd, up)).transposed().to_4x4()

            # Sharp armored diamond/chevron dorsal plate (aggressive, angular, NOT round!)
            plate_pts = [
                Vector((0.0, 1.15 * scale, 0.55 * scale)),    # front peak
                Vector((1.35 * scale, 0.15 * scale, 0.15 * scale)),  # right wing
                Vector((1.05 * scale, -0.95 * scale, -0.15 * scale)), # right rear barb
                Vector((0.0, -1.25 * scale, 0.35 * scale)),   # rear spine peak
                Vector((-1.05 * scale, -0.95 * scale, -0.15 * scale)), # left rear barb
                Vector((-1.35 * scale, 0.15 * scale, 0.15 * scale)), # left wing
                Vector((0.0, 0.0, -0.55 * scale)),            # ventral keel
            ]
            pverts = [bm.verts.new(xf @ pt) for pt in plate_pts]
            # Top carapace faces
            bm.faces.new((pverts[0], pverts[1], pverts[3]))
            bm.faces.new((pverts[1], pverts[2], pverts[3]))
            bm.faces.new((pverts[0], pverts[3], pverts[5]))
            bm.faces.new((pverts[5], pverts[3], pverts[4]))
            # Bottom faces
            bm.faces.new((pverts[0], pverts[6], pverts[1]))
            bm.faces.new((pverts[1], pverts[6], pverts[2]))
            bm.faces.new((pverts[2], pverts[6], pverts[3]))
            bm.faces.new((pverts[3], pverts[6], pverts[4]))
            bm.faces.new((pverts[4], pverts[6], pverts[5]))
            bm.faces.new((pverts[5], pverts[6], pverts[0]))

            # Sharp dorsal spike on each plate
            sp_base = pos + up * (0.35 * scale)
            sp_tip = sp_base + up * (0.85 * scale) - fwd * (0.55 * scale)
            vec = sp_tip - sp_base
            quat = vec.normalized().to_track_quat("Z", "Y")
            sxf = Matrix.Translation((sp_base + sp_tip) * 0.5) @ quat.to_matrix().to_4x4()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.16 * scale, radius2=0.015, depth=vec.length, matrix=sxf)

            # Razor-sharp centipede legs (left & right)
            for sgn in (-1.0, 1.0):
                l0 = pos + right * (sgn * 1.10 * scale)
                l1 = l0 + right * (sgn * 1.15 * scale) + up * (0.45 * scale) - fwd * (0.2 * scale)
                l2 = l1 + right * (sgn * 0.65 * scale) - up * (1.35 * scale) - fwd * (0.45 * scale)
                for a, b, r1, r2 in ((l0, l1, 0.16 * scale, 0.09 * scale), (l1, l2, 0.09 * scale, 0.015)):
                    v = b - a
                    if v.length < 1e-4:
                        continue
                    q = v.normalized().to_track_quat("Z", "Y")
                    lxf = Matrix.Translation((a + b) * 0.5) @ q.to_matrix().to_4x4()
                    bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=r1, radius2=r2, depth=v.length, matrix=lxf)

        # Giant pincer mandibles at head (t=0)
        hpos = spine_pt(0.0)
        hfwd = (spine_pt(0.03) - hpos).normalized() * -1.0
        hrad = (hpos - center).normalized()
        hright = hfwd.cross(hrad).normalized()
        for sgn in (-1.0, 1.0):
            m0 = hpos + hright * (sgn * 0.35) + hfwd * 0.25
            m1 = m0 + hright * (sgn * 0.85) + hfwd * 1.15
            m2 = m1 - hright * (sgn * 0.55) + hfwd * 1.05
            for a, b, r1, r2 in ((m0, m1, 0.24, 0.14), (m1, m2, 0.14, 0.02)):
                v = b - a
                q = v.normalized().to_track_quat("Z", "Y")
                mxf = Matrix.Translation((a + b) * 0.5) @ q.to_matrix().to_4x4()
                bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r1, radius2=r2, depth=v.length, matrix=mxf)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Kaneki_Centipede_Ult_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("Kaneki_Centipede_Ultimate", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat_chitin)

    # Bind entire centipede to 'root' bone of bex_ultimate so it rolls smoothly with Howling Mass!
    if arm:
        vg = obj.vertex_groups.new(name="root")
        vg.add([v.index for v in mesh.vertices], 1.0, "REPLACE")
        mod = obj.modifiers.new(name="Armature", type="ARMATURE")
        mod.object = arm
        obj.parent = arm

    bpy.ops.wm.save_as_mainfile(filepath=OUT_ULT_BLEND)

    bpy.ops.object.select_all(action="DESELECT")
    if arm:
        arm.select_set(True)
    obj.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=OUT_ULT_FBX,
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        add_leaf_bones=False,
        bake_anim=False,
        mesh_smooth_type="FACE",
    )
    print("Exported Centipede Ultimate FBX:", OUT_ULT_FBX)


def build_kagune_tentacle():
    """
    Replaces bex_tentacle.glb (13 units tall, TentacleBase_0..5 -> TentacleTip_0..6)
    with a razor-sharp crimson Rinkaku Kagune tentacle!
    """
    clear_scene()
    import_gltf_safe(TENT_GLB)
    arm = next((o for o in bpy.context.scene.objects if o.type == "ARMATURE"), None)
    orig_meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for m in orig_meshes:
        m.hide_viewport = True
        m.hide_render = True

    mat = create_crimson_chitin_mat("Mat_Kagune_Tentacle", dark=False)
    bm = bmesh.new()

    chain_bones = [
        "TentacleBase_0", "TentacleBase_1", "TentacleBase_2",
        "TentacleBase_3", "TentacleBase_4", "TentacleBase_5",
        "TentacleTip_0", "TentacleTip_1", "TentacleTip_2",
        "TentacleTip_3", "TentacleTip_4", "TentacleTip_5", "TentacleTip_6",
    ]
    valid_chain = [b for b in chain_bones if arm and b in arm.data.bones]

    height = 13.0
    segments = 48
    ring_verts = 12
    base_rad = 0.85
    rings = []
    vert_t = []

    for i in range(segments + 1):
        t = i / segments
        z = t * height
        # Slight organic S-curve + sharp blade taper
        x_off = math.sin(t * math.pi * 2.0) * 0.25 * t
        if t < 0.72:
            rad = base_rad * (1.0 - 0.35 * t + 0.18 * math.sin(t * math.pi))
        else:
            tt = (t - 0.72) / 0.28
            rad = base_rad * (1.0 - 0.35 * 0.72 + 0.18 * math.sin(0.72 * math.pi)) * ((1.0 - tt) ** 1.45)
        rad = max(rad, 0.02)
        ridge = 1.0 + 0.16 * math.sin(t * math.pi * 20.0)

        ring = []
        for j in range(ring_verts):
            ang = (j / ring_verts) * 2.0 * math.pi
            fin = 1.0 + 0.38 * (abs(math.cos(ang)) ** 4)
            r = rad * ridge * fin
            v = bm.verts.new(Vector((x_off + math.cos(ang) * r, math.sin(ang) * r * 1.15, z)))
            ring.append(v)
            vert_t.append((v, t))
        rings.append(ring)

    for i in range(segments):
        for j in range(ring_verts):
            jn = (j + 1) % ring_verts
            bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    idx_t = [(v.index, t) for (v, t) in vert_t]

    mesh = bpy.data.meshes.new("Kaneki_Kagune_Tentacle_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new("Kaneki_Kagune_Tentacle", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)

    if arm and valid_chain:
        mod = obj.modifiers.new(name="Armature", type="ARMATURE")
        mod.object = arm
        obj.parent = arm
        n = len(valid_chain)
        vgs = [obj.vertex_groups.new(name=b) for b in valid_chain]
        for v_idx, t in idx_t:
            f = t * (n - 1)
            i0 = min(n - 1, int(math.floor(f)))
            i1 = min(n - 1, i0 + 1)
            frac = f - i0
            vgs[i0].add([v_idx], 1.0 - frac, "REPLACE")
            if i1 != i0 and frac > 0.001:
                vgs[i1].add([v_idx], frac, "ADD")

    bpy.ops.wm.save_as_mainfile(filepath=OUT_TENT_BLEND)

    bpy.ops.object.select_all(action="DESELECT")
    if arm:
        arm.select_set(True)
    obj.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=OUT_TENT_FBX,
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        add_leaf_bones=False,
        bake_anim=False,
        mesh_smooth_type="FACE",
    )
    print("Exported Kagune Tentacle FBX:", OUT_TENT_FBX)


def main():
    build_ultimate_centipede()
    build_kagune_tentacle()


if __name__ == "__main__":
    main()
