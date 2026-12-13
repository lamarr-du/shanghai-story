"""Cultural & craft 3D assets: shadow-puppet bird & screen, fishing net, M50 thread rack, sewing machine foot, shikumen facade."""
from __future__ import annotations

import math
import random
from typing import Sequence
import bmesh
import bpy
from mathutils import Matrix, Vector

from blender.core.materials import (
    hex_to_linear,
    mat_brick,
    mat_cotton,
    mat_emissive,
    mat_matte,
    mat_painted_metal,
    mat_silk_vermilion,
    mat_wood,
)
from blender.core.scene import ensure_collection, link_obj


def _mesh_from_bm(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material | None,
    col: bpy.types.Collection,
    parent: bpy.types.Object | None = None,
    smooth: bool = True,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    if mat is not None:
        obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def _add_tube(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, r0: float, r1: float | None = None, segs: int = 10) -> None:
    if r1 is None:
        r1 = r0
    vec = p1 - p0
    if vec.length < 1e-6:
        return
    z_axis = vec.normalized()
    up = Vector((0, 0, 1)) if abs(z_axis.z) < 0.95 else Vector((1, 0, 0))
    x_axis = up.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    ring0, ring1 = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        d = x_axis * math.cos(a) + y_axis * math.sin(a)
        ring0.append(bm.verts.new(p0 + d * r0))
        ring1.append(bm.verts.new(p1 + d * r1))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
    bm.faces.new(list(reversed(ring0)))
    bm.faces.new(ring1)


def mat_shadow_screen(name: str = "Mat_ShadowScreen") -> bpy.types.Material:
    """Warm backlit oiled-paper shadow-puppet theater screen using Translucent BSDF."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    # Mix Diffuse + Translucent BSDF so rear point light casts authentic soft-edged shadow silhouettes!
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = hex_to_linear("#EED7AE")
    diff.inputs["Roughness"].default_value = 0.85

    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl.inputs["Color"].default_value = hex_to_linear("#F6DFB4")

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.78

    # Subtle paper fiber variation
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 22.0
    noise.inputs["Detail"].default_value = 4.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = hex_to_linear("#DFC291")
    ramp.color_ramp.elements[1].color = hex_to_linear("#FAF0D7")
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], transl.inputs["Color"])

    nt.links.new(diff.outputs["BSDF"], mix.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def mat_shadow_leather(color_hex: str = "#8C3B22", name: str = "Mat_PuppetLeather") -> bpy.types.Material:
    """Semi-translucent amber/cinnabar carved cowhide shadow puppet material."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = hex_to_linear(color_hex)
    bsdf.inputs["Roughness"].default_value = 0.35
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.32
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = hex_to_linear(color_hex)
        bsdf.inputs["Emission Strength"].default_value = 0.35
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_shadow_puppet_bird(
    location: Sequence[float] = (0.0, 0.06, 0.0),
    col: bpy.types.Collection | None = None,
) -> dict[str, bpy.types.Object]:
    """Articulated flat carved Qibao shadow-puppet bird with hinged wing, brass rivet & control rods.

    Sits just behind the translucent lamp screen (screen at Y=0, puppet at Y=+0.05m, backlight at Y=+1.6m).
    Local plane: X right, Z up, thin thickness along Y.
    """
    col = col or ensure_collection("ShadowPuppet")
    root = bpy.data.objects.new("PuppetBird_Root", None)
    link_obj(root, col)
    root.location = Vector(location)

    m_body = mat_shadow_leather("#5C2518", name="Mat_PuppetBody")
    m_wing = mat_shadow_leather("#A64426", name="Mat_PuppetWing")
    m_pin = mat_painted_metal("#D4A455", roughness=0.25, metallic=0.9, name="Mat_PuppetBrassPin")
    m_rod = mat_wood("#261B14", roughness=0.6, name="Mat_PuppetRod")

    def _extruded_poly(name: str, pts_xz: Sequence[tuple[float, float]], thickness: float, mat, parent):
        bm = bmesh.new()
        front = [bm.verts.new((x, -thickness * 0.5, z)) for x, z in pts_xz]
        back = [bm.verts.new((x, thickness * 0.5, z)) for x, z in pts_xz]
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        n = len(pts_xz)
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((front[i], front[ni], back[ni], back[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return _mesh_from_bm(name, bm, mat, col, parent=parent, smooth=False)

    # Carved silhouette body + elegant curved tail & neck/beak
    body_pts = [
        (-0.26, -0.09), (-0.16, -0.05), (-0.08, -0.07), (0.06, -0.05),
        (0.14, 0.01), (0.20, 0.12), (0.26, 0.16), (0.34, 0.155),
        (0.26, 0.125), (0.21, 0.06), (0.14, -0.02), (0.04, 0.07),
        (-0.08, 0.05), (-0.18, -0.01), (-0.30, -0.03),
    ]
    body = _extruded_poly("PuppetBird_Body", body_pts, 0.008, m_body, root)

    # Hinged primary wing pivoting around brass rivet at (0.02, -0.005, 0.03)
    wing_pivot = bpy.data.objects.new("PuppetBird_WingPivot", None)
    link_obj(wing_pivot, col)
    wing_pivot.parent = root
    wing_pivot.location = Vector((0.02, -0.006, 0.03))

    wing_pts = [
        (0.0, 0.0), (0.08, 0.04), (0.22, 0.14), (0.36, 0.25),
        (0.46, 0.30), (0.42, 0.21), (0.35, 0.15), (0.38, 0.12),
        (0.28, 0.07), (0.30, 0.04), (0.18, 0.01), (0.06, -0.03),
    ]
    wing = _extruded_poly("PuppetBird_Wing", wing_pts, 0.006, m_wing, wing_pivot)

    # Secondary back wing (slightly offset & trailing in phase)
    wing2_pivot = bpy.data.objects.new("PuppetBird_Wing2Pivot", None)
    link_obj(wing2_pivot, col)
    wing2_pivot.parent = root
    wing2_pivot.location = Vector((0.0, 0.006, 0.035))
    wing2 = _extruded_poly("PuppetBird_Wing2", [(x * 0.88, z * 0.92) for x, z in wing_pts], 0.005, m_body, wing2_pivot)

    # Brass hinge pin + slender control rods descending to puppeteer hand
    bm_p = bmesh.new()
    bmesh.ops.create_cone(
        bm_p, cap_ends=True, segments=16, radius1=0.012, radius2=0.012, depth=0.024,
        matrix=Matrix.Translation((0.02, 0.0, 0.03)) @ Matrix.Rotation(math.radians(90), 4, "X"),
    )
    _mesh_from_bm("PuppetBird_Pin", bm_p, m_pin, col, parent=root)

    # Control rod attached to body + control rod attached to wingtip!
    bm_r1 = bmesh.new()
    _add_tube(bm_r1, Vector((0.02, 0.01, -0.02)), Vector((-0.08, 0.04, -0.95)), 0.0045, 0.005, 8)
    rod_body = _mesh_from_bm("PuppetBird_BodyRod", bm_r1, m_rod, col, parent=root)

    bm_r2 = bmesh.new()
    _add_tube(bm_r2, Vector((0.26, 0.008, 0.14)), Vector((0.18, 0.05, -0.90)), 0.004, 0.0045, 8)
    rod_wing = _mesh_from_bm("PuppetBird_WingRod", bm_r2, m_rod, col, parent=wing_pivot)

    # Wingtip reference Empty for exact Match Cut 09 -> 10 NDC readout!
    tip_empty = bpy.data.objects.new("PuppetBird_WingTipRef", None)
    link_obj(tip_empty, col)
    tip_empty.parent = wing_pivot
    tip_empty.location = Vector((0.46, 0.0, 0.30))

    return {
        "root": root,
        "body": body,
        "wing_pivot": wing_pivot,
        "wing2_pivot": wing2_pivot,
        "tip_ref": tip_empty,
        "rod_body": rod_body,
        "rod_wing": rod_wing,
    }


def build_sewing_machine_head(
    col: bpy.types.Collection | None = None,
) -> dict[str, bpy.types.Object]:
    """Macro 100mm vintage/tailor sewing machine needle bar, brushed-steel presser foot & throat plate.

    Needle tip touches fabric pivot right at world origin (0, 0, 0)!
    """
    col = col or ensure_collection("TailorShop")
    root = bpy.data.objects.new("SewingMachine_Root", None)
    link_obj(root, col)

    m_steel = mat_painted_metal("#C7CDD0", roughness=0.20, metallic=0.96, name="Mat_PresserSteel")
    m_dark_iron = mat_painted_metal("#1D2730", roughness=0.35, metallic=0.82, name="Mat_SewingIron")
    m_needle = mat_painted_metal("#E8ECEE", roughness=0.08, metallic=1.0, name="Mat_NeedleChrome")
    m_thread = mat_silk_vermilion("#B45143", name="Mat_SilkThread")

    # Metal throat plate embedded in tailor table at Z = -0.002
    bm_tp = bmesh.new()
    bmesh.ops.create_cube(bm_tp, size=1.0, matrix=Matrix.Translation((0.0, 0.0, -0.008)) @ Matrix.Diagonal((0.36, 0.24, 0.012, 1.0)))
    _mesh_from_bm("ThroatPlate", bm_tp, m_steel, col, parent=root, smooth=False)

    # Presser foot pivot (lifts vertically along +Z when pivoting fabric around needle!)
    foot_pivot = bpy.data.objects.new("PresserFoot_Pivot", None)
    link_obj(foot_pivot, col)
    foot_pivot.parent = root
    foot_pivot.location = Vector((0.0, 0.0, 0.003))

    bm_pf = bmesh.new()
    # Two sleek split skis flanking the needle at X = ±0.007m, curled tips at front (-Y)
    for sgn in (-1.0, 1.0):
        bmesh.ops.create_cube(
            bm_pf, size=1.0,
            matrix=Matrix.Translation((sgn * 0.0075, 0.002, 0.002)) @ Matrix.Diagonal((0.006, 0.036, 0.0035, 1.0)),
        )
        # Upturned ski toe
        bmesh.ops.create_cube(
            bm_pf, size=1.0,
            matrix=Matrix.Translation((sgn * 0.0075, -0.017, 0.0045))
            @ Matrix.Rotation(math.radians(-26.0), 4, "X")
            @ Matrix.Diagonal((0.006, 0.009, 0.003, 1.0)),
        )
    # Rear bridge & vertical presser bar
    bmesh.ops.create_cube(
        bm_pf, size=1.0,
        matrix=Matrix.Translation((0.0, 0.015, 0.005)) @ Matrix.Diagonal((0.022, 0.010, 0.008, 1.0)),
    )
    _add_tube(bm_pf, Vector((0.0, 0.015, 0.008)), Vector((0.0, 0.015, 0.14)), 0.0042, 0.0042, 16)
    _mesh_from_bm("PresserFoot_Mesh", bm_pf, m_steel, col, parent=foot_pivot)

    # Needle bar + fine steel needle plunging right at (0, 0, Z)
    needle_pivot = bpy.data.objects.new("Needle_Pivot", None)
    link_obj(needle_pivot, col)
    needle_pivot.parent = root
    needle_pivot.location = Vector((0.0, 0.0, 0.0))

    bm_nd = bmesh.new()
    _add_tube(bm_nd, Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.048)), 0.00055, 0.0014, 12)
    _add_tube(bm_nd, Vector((0.0, 0.0, 0.048)), Vector((0.0, 0.0, 0.16)), 0.0038, 0.0038, 14)
    _mesh_from_bm("Needle_Mesh", bm_nd, m_needle, col, parent=needle_pivot)

    # Taut vermilion silk top thread descending into the needle eye
    bm_th = bmesh.new()
    _add_tube(bm_th, Vector((-0.002, -0.003, 0.005)), Vector((-0.005, -0.008, 0.12)), 0.00045, 0.00045, 8)
    _mesh_from_bm("Needle_SilkThread", bm_th, m_thread, col, parent=needle_pivot)

    # Background curved dark cast-iron machine arm for authentic atelier depth
    bm_arm = bmesh.new()
    _add_tube(bm_arm, Vector((0.0, 0.025, 0.13)), Vector((0.0, 0.16, 0.15)), 0.026, 0.032, 18)
    _add_tube(bm_arm, Vector((0.0, 0.16, 0.15)), Vector((0.0, 0.16, -0.01)), 0.032, 0.038, 18)
    _mesh_from_bm("MachineArm", bm_arm, m_dark_iron, col, parent=root)

    return {
        "root": root,
        "foot_pivot": foot_pivot,
        "needle_pivot": needle_pivot,
    }


def build_fishing_net(
    width: float = 3.2,
    height: float = 2.2,
    cols: int = 24,
    rows: int = 16,
    mended_hole: tuple[int, int] = (12, 8),
    col: bpy.types.Collection | None = None,
) -> dict[str, bpy.types.Object]:
    """Build weathered billowing fishing net with mended eye-hole and swinging red wooden floats (Shot 11)."""
    col = col or ensure_collection("FishingVillage")
    root = bpy.data.objects.new("FishingNet_Root", None)
    link_obj(root, col)

    m_rope = mat_cotton("#8E7D65", name="Mat_WeatheredTwine", sheen=0.45)
    m_mend = mat_cotton("#C5B496", name="Mat_MendedTwine", sheen=0.5)
    m_float = mat_painted_metal("#B44335", roughness=0.58, metallic=0.05, name="Mat_RedFloat")
    m_pole = mat_wood("#4B3B2E", roughness=0.82, name="Mat_NetPole")

    # Compute billowed grid node positions (wind pushing gently toward -Y camera!)
    pts = {}
    hx, hz = mended_hole
    for ir in range(rows + 1):
        for ic in range(cols + 1):
            u = ic / cols - 0.5
            v = ir / rows - 0.5
            x = u * width
            z = v * height + 1.35
            # Natural wind belly curving toward camera (-Y)
            billow = -0.32 * math.cos(u * math.pi) * math.cos(v * math.pi)
            # Slightly pull nodes around the mended hole outward to create a clear circular window!
            dx, dz = ic - hx, ir - hz
            dist = math.hypot(dx, dz)
            if 0.2 < dist < 2.2:
                push = 0.085 / dist
                x += (dx / dist) * push
                z += (dz / dist) * push
            pts[(ic, ir)] = Vector((x, billow, z))

    bm_net = bmesh.new()
    bm_mend = bmesh.new()
    # Authentic coastal diamond-mesh diagonals (connecting (ic,ir)-(ic+1,ir+1) and (ic+1,ir)-(ic,ir+1))
    for ir in range(rows):
        for ic in range(cols):
            in_hole = (abs(ic - hx) < 1 and abs(ir - hz) < 1)
            if in_hole:
                continue
            near_hole = (math.hypot(ic - hx, ir - hz) <= 1.8)
            target_bm = bm_mend if near_hole else bm_net
            rad = 0.0052 if near_hole else 0.0042
            _add_tube(target_bm, pts[(ic, ir)], pts[(ic + 1, ir + 1)], rad, None, 6)
            _add_tube(target_bm, pts[(ic + 1, ir)], pts[(ic, ir + 1)], rad, None, 6)
            if (ic + ir) % 2 == 0:
                bmesh.ops.create_icosphere(bm_net, subdivisions=1, radius=0.0075, matrix=Matrix.Translation(pts[(ic, ir)]))

    net_obj = _mesh_from_bm("FishingNet_Mesh", bm_net, m_rope, col, parent=root)
    mend_obj = _mesh_from_bm("FishingNet_Mend", bm_mend, m_mend, col, parent=root)

    # Red buoy float positioned clearly inside upper-left frame near the mended opening!
    float_pivot = bpy.data.objects.new("FishingNet_RedFloat", None)
    link_obj(float_pivot, col)
    float_pivot.parent = root
    float_pivot.location = pts[(hx - 2, hz + 1)]
    bm_fl = bmesh.new()
    bmesh.ops.create_icosphere(
        bm_fl, subdivisions=2, radius=0.055,
        matrix=Matrix.Translation((0.0, 0.0, -0.07)) @ Matrix.Diagonal((0.85, 0.85, 1.35, 1.0)),
    )
    _mesh_from_bm("RedFloat_Buoy", bm_fl, m_float, col, parent=float_pivot)

    # Weathered wooden drying stakes flanking the net
    bm_pl = bmesh.new()
    for sx in (-width * 0.52, width * 0.52):
        _add_tube(bm_pl, Vector((sx, 0.0, -0.2)), Vector((sx, 0.0, 2.7)), 0.055, 0.042, 12)
    _mesh_from_bm("FishingNet_Stakes", bm_pl, m_pole, col, parent=root)

    return {"root": root, "net": net_obj, "mend": mend_obj, "float_pivot": float_pivot}
