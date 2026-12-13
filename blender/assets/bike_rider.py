"""Hero dark-green commuter bicycle, crescent-scratched silver bell, and stylized commuter figures."""
from __future__ import annotations

import math
from typing import Sequence
import bmesh
import bpy
from mathutils import Matrix, Vector

from blender.core.materials import (
    mat_bell_scratch,
    mat_bike_paint,
    mat_chrome_bell,
    mat_cotton,
    mat_emissive,
    mat_leather,
    mat_matte,
    mat_painted_metal,
    mat_rubber,
    mat_skin_stylized,
)
from blender.core.scene import ensure_collection, link_obj

WHEEL_RADIUS: float = 0.33  # True commuter wheel radius (m); rotation angle = distance / WHEEL_RADIUS
WHEELBASE: float = 1.06     # Front-to-rear axle distance (m)


def _mesh_obj(name: str, bm: bmesh.types.BMesh, mat: bpy.types.Material | None, col: bpy.types.Collection, smooth: bool = True) -> bpy.types.Object:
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
    return obj


def _add_tube(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, r0: float, r1: float | None = None, segs: int = 16) -> None:
    """Append a tapered cylinder between two 3D points into `bm`."""
    if r1 is None:
        r1 = r0
    vec = p1 - p0
    length = vec.length
    if length < 1e-6:
        return
    z_axis = vec.normalized()
    up = Vector((0, 0, 1)) if abs(z_axis.z) < 0.95 else Vector((1, 0, 0))
    x_axis = up.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()

    ring0, ring1 = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        dir_r = x_axis * ca + y_axis * sa
        ring0.append(bm.verts.new(p0 + dir_r * r0))
        ring1.append(bm.verts.new(p1 + dir_r * r1))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
    bm.faces.new(list(reversed(ring0)))
    bm.faces.new(ring1)


def _add_torus(bm: bmesh.types.BMesh, center: Vector, major_r: float, minor_r: float, major_segs: int = 48, minor_segs: int = 14, axis: str = "X") -> None:
    """Append a torus centered at `center`, rotating around local `axis` ('X' for bike wheels along +Y)."""
    rings = []
    for i in range(major_segs):
        theta = 2.0 * math.pi * i / major_segs
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(minor_segs):
            phi = 2.0 * math.pi * j / minor_segs
            cp, sp = math.cos(phi), math.sin(phi)
            rr = major_r + minor_r * cp
            if axis == "X":
                pt = Vector((minor_r * sp, rr * ct, rr * st)) + center
            elif axis == "Y":
                pt = Vector((rr * ct, minor_r * sp, rr * st)) + center
            else:
                pt = Vector((rr * ct, rr * st, minor_r * sp)) + center
            ring.append(bm.verts.new(pt))
        rings.append(ring)
    for i in range(major_segs):
        ni = (i + 1) % major_segs
        for j in range(minor_segs):
            nj = (j + 1) % minor_segs
            bm.faces.new((rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]))


def build_hero_silver_bell(
    parent: bpy.types.Object | None = None,
    location: Sequence[float] = (0.0, 0.0, 0.0),
    radius: float = 0.030,
    col: bpy.types.Collection | None = None,
    name_prefix: str = "Bell",
) -> dict[str, bpy.types.Object]:
    """Build the hero curved polished chrome bicycle bell with explicit crescent scratch & thumb lever.

    Local frame: Z up (dome apex at +Z), +Y forward (facing Bund in Shots 01/29), +X right.
    The crescent scratch sits on the front-lower-right face of the dome so it catches grazing light.
    """
    col = col or ensure_collection("BikeAssets")
    root = bpy.data.objects.new(f"{name_prefix}_Root", None)
    link_obj(root, col)
    root.location = Vector(location)
    if parent is not None:
        root.parent = parent

    # 1. High-res spherical-cap chrome bell dome (96x48 for razor-smooth curved reflections)
    bm = bmesh.new()
    u_segs = 96
    v_segs = 40
    # Smooth classic domed commuter bell profile: radius R, skirt drops gently to base rim
    rings = []
    for iv in range(v_segs + 1):
        # polar angle from pole (0.002 rad) to slightly past equator (0.56 * pi)
        frac = iv / v_segs
        phi = 0.004 + frac * (math.pi * 0.54)
        r = radius * math.sin(phi)
        z = radius * 0.86 * math.cos(phi) + radius * 0.14
        ring = []
        for iu in range(u_segs):
            th = 2.0 * math.pi * iu / u_segs
            ring.append(bm.verts.new((r * math.cos(th), r * math.sin(th), z)))
        rings.append(ring)
    # Cap apex cleanly
    apex = bm.verts.new((0.0, 0.0, radius))
    for iu in range(u_segs):
        nu = (iu + 1) % u_segs
        bm.faces.new((apex, rings[0][nu], rings[0][iu]))
    for iv in range(v_segs):
        for iu in range(u_segs):
            nu = (iu + 1) % u_segs
            bm.faces.new((rings[iv][iu], rings[iv][nu], rings[iv + 1][nu], rings[iv + 1][iu]))
    dome = _mesh_obj(f"{name_prefix}_Dome", bm, mat_chrome_bell(), col, smooth=True)
    dome.parent = root

    # 2. Dark metallic base collar + clamp ring around handlebar
    bm_base = bmesh.new()
    _add_torus(bm_base, Vector((0, 0, radius * 0.02)), radius * 0.99, radius * 0.065, 64, 14, axis="Z")
    _add_tube(bm_base, Vector((0, 0, -radius * 0.35)), Vector((0, 0, radius * 0.02)), radius * 0.78, radius * 0.92, 36)
    # Small top finial nut
    _add_tube(bm_base, Vector((0, 0, radius * 0.96)), Vector((0, 0, radius * 1.07)), radius * 0.14, radius * 0.10, 24)
    base_obj = _mesh_obj(f"{name_prefix}_Base", bm_base, mat_painted_metal("#2B343A", roughness=0.25, metallic=0.88, name="Mat_BellCollar"), col, smooth=True)
    base_obj.parent = root

    # 3. Signature crescent scratch ribbon hugging lower-right front face of dome
    # Positioned at azimuth ~ -35 deg .. +10 deg from -Y (camera facing +Y looks at -Y side of bell!)
    # Camera sits near -Y looking toward +Y, so the camera-facing hemisphere is y < 0 (theta around -pi/2).
    # Lower-right on screen corresponds to +X, slightly lower Z -> theta around -pi/2 + 0.38 rad.
    bm_sc = bmesh.new()
    sc_steps = 36
    prev_pair = None
    for i in range(sc_steps + 1):
        s = i / sc_steps  # 0..1 along crescent arc
        # Tapered hairline width: delicate worn crescent scratch catching grazing light
        half_w = radius * 0.0028 * math.sin(math.pi * s) ** 0.8 + 0.00003
        # Arc curving across lower-right camera-facing surface
        th = -math.pi * 0.5 + 0.22 + 0.48 * s
        phi = 0.94 + 0.12 * math.cos((s - 0.35) * math.pi)
        # Surface point slightly proud (+0.00018m) so grazing specular glint catches cleanly
        r_surf = (radius + 0.00018) * math.sin(phi)
        z_surf = (radius + 0.00018) * 0.86 * math.cos(phi) + radius * 0.14
        p = Vector((r_surf * math.cos(th), r_surf * math.sin(th), z_surf))
        # Normal outward & tangent
        nrm = Vector((math.cos(th) * math.sin(phi), math.sin(th) * math.sin(phi), math.cos(phi))).normalized()
        # Offset perpendicular to arc roughly along elevation
        d_phi = Vector((math.cos(th) * math.cos(phi), math.sin(th) * math.cos(phi), -math.sin(phi))).normalized()
        v_a = bm_sc.verts.new(p + d_phi * half_w + nrm * 0.00008)
        v_b = bm_sc.verts.new(p - d_phi * half_w + nrm * 0.00008)
        if prev_pair is not None:
            bm_sc.faces.new((prev_pair[0], prev_pair[1], v_b, v_a))
        prev_pair = (v_a, v_b)
    scratch = _mesh_obj(f"{name_prefix}_Scratch", bm_sc, mat_bell_scratch(), col, smooth=True)
    scratch.parent = root

    # 4. Articulated thumb striker lever
    lever_pivot = bpy.data.objects.new(f"{name_prefix}_LeverPivot", None)
    link_obj(lever_pivot, col)
    lever_pivot.parent = root
    lever_pivot.location = Vector((0.0, 0.0, -radius * 0.12))

    bm_lv = bmesh.new()
    _add_tube(bm_lv, Vector((radius * 0.85, -radius * 0.2, 0.0)), Vector((radius * 1.55, -radius * 0.65, -radius * 0.08)), radius * 0.08, radius * 0.06, 12)
    # Thumb paddle
    bmesh.ops.create_icosphere(bm_lv, subdivisions=2, radius=radius * 0.17, matrix=Matrix.Translation((radius * 1.58, -radius * 0.68, -radius * 0.08)) @ Matrix.Diagonal((1.2, 0.5, 1.0, 1.0)))
    lever = _mesh_obj(f"{name_prefix}_Lever", bm_lv, mat_painted_metal("#CFD4D6", roughness=0.22, metallic=0.92, name="Mat_BellLever"), col, smooth=True)
    lever.parent = lever_pivot

    return {
        "root": root,
        "dome": dome,
        "base": base_obj,
        "scratch": scratch,
        "lever_pivot": lever_pivot,
        "lever": lever,
    }


def build_commuter_bike(
    name: str = "HeroBike",
    paint_hex: str = "#203F3C",
    location: Sequence[float] = (0.0, 0.0, 0.0),
    rotation_z_deg: float = 0.0,
    include_hero_bell: bool = True,
    col: bpy.types.Collection | None = None,
) -> dict[str, bpy.types.Object]:
    """Build complete dark-green Shanghai commuter bicycle (forward = +Y, right = +X, ground = Z=0)."""
    col = col or ensure_collection("BikeAssets")
    root = bpy.data.objects.new(f"{name}_Root", None)
    link_obj(root, col)
    root.location = Vector(location)
    root.rotation_euler = (0.0, 0.0, math.radians(rotation_z_deg))

    m_paint = mat_bike_paint(paint_hex, name=f"Mat_BikePaint_{paint_hex.lstrip('#')}")
    m_tire = mat_rubber()
    m_rim = mat_painted_metal("#C9CFD2", roughness=0.22, metallic=0.95, name="Mat_WheelRim")
    m_spoke = mat_painted_metal("#9EA6AA", roughness=0.28, metallic=0.9, name="Mat_Spoke")
    m_leather = mat_leather()
    m_dark = mat_painted_metal("#1D262D", roughness=0.4, metallic=0.7, name="Mat_BikeDarkMetal")
    m_lamp = mat_emissive("#FFE6B3", strength=7.5, name="Mat_BikeHeadlight")

    R = WHEEL_RADIUS
    y_rear = -WHEELBASE * 0.5
    y_front = WHEELBASE * 0.5

    def _make_wheel(wname: str, y_pos: float) -> bpy.types.Object:
        wpivot = bpy.data.objects.new(f"{name}_{wname}", None)
        link_obj(wpivot, col)
        wpivot.parent = root
        wpivot.location = Vector((0.0, y_pos, R))

        # Tire
        bm_t = bmesh.new()
        _add_torus(bm_t, Vector((0, 0, 0)), R - 0.019, 0.019, 48, 12, axis="X")
        tire = _mesh_obj(f"{name}_{wname}_Tire", bm_t, m_tire, col)
        tire.parent = wpivot

        # Rim + Hub
        bm_r = bmesh.new()
        _add_torus(bm_r, Vector((0, 0, 0)), R - 0.036, 0.010, 48, 10, axis="X")
        _add_tube(bm_r, Vector((-0.045, 0, 0)), Vector((0.045, 0, 0)), 0.016, 0.016, 16)
        rim = _mesh_obj(f"{name}_{wname}_Rim", bm_r, m_rim, col)
        rim.parent = wpivot

        # 24 spokes
        bm_s = bmesh.new()
        n_spokes = 24
        for i in range(n_spokes):
            a = 2.0 * math.pi * i / n_spokes
            side = 0.025 if (i % 2 == 0) else -0.025
            p_hub = Vector((side, 0.012 * math.cos(a + 0.4), 0.012 * math.sin(a + 0.4)))
            p_rim = Vector((0.0, (R - 0.04) * math.cos(a), (R - 0.04) * math.sin(a)))
            _add_tube(bm_s, p_hub, p_rim, 0.0014, 0.0014, 5)
        spokes = _mesh_obj(f"{name}_{wname}_Spokes", bm_s, m_spoke, col, smooth=False)
        spokes.parent = wpivot
        return wpivot

    w_rear = _make_wheel("WheelRear", y_rear)
    w_front = _make_wheel("WheelFront", y_front)

    # Frame (classic upright commuter geometry)
    bb = Vector((0.0, -0.06, 0.30))        # Bottom bracket
    seat_top = Vector((0.0, -0.22, 0.78))  # Top of seat tube
    head_bot = Vector((0.0, 0.36, 0.66))   # Bottom of head tube
    head_top = Vector((0.0, 0.32, 0.84))   # Top of head tube
    rear_l = Vector((-0.055, y_rear, R))
    rear_r = Vector((0.055, y_rear, R))

    bm_f = bmesh.new()
    _add_tube(bm_f, bb, seat_top, 0.016, 0.015, 16)
    _add_tube(bm_f, bb, head_bot, 0.018, 0.017, 16)
    _add_tube(bm_f, seat_top - Vector((0, 0, 0.04)), head_top - Vector((0, 0, 0.03)), 0.015, 0.015, 16)
    _add_tube(bm_f, head_bot, head_top, 0.019, 0.019, 16)
    # Chainstays & seatstays
    _add_tube(bm_f, bb + Vector((-0.02, 0, 0)), rear_l, 0.011, 0.008, 10)
    _add_tube(bm_f, bb + Vector((0.02, 0, 0)), rear_r, 0.011, 0.008, 10)
    _add_tube(bm_f, seat_top + Vector((-0.012, 0, -0.03)), rear_l, 0.009, 0.007, 10)
    _add_tube(bm_f, seat_top + Vector((0.012, 0, -0.03)), rear_r, 0.009, 0.007, 10)
    # Rear fender arc
    for i in range(18):
        a0 = math.radians(-15 + i * 10.5)
        a1 = math.radians(-15 + (i + 1) * 10.5)
        p0 = Vector((0.0, y_rear + (R + 0.015) * math.cos(a0), R + (R + 0.015) * math.sin(a0)))
        p1 = Vector((0.0, y_rear + (R + 0.015) * math.cos(a1), R + (R + 0.015) * math.sin(a1)))
        _add_tube(bm_f, p0, p1, 0.014, 0.014, 8)
    frame_obj = _mesh_obj(f"{name}_Frame", bm_f, m_paint, col)
    frame_obj.parent = root

    # Saddle & seatpost
    bm_sad = bmesh.new()
    _add_tube(bm_sad, seat_top, seat_top + Vector((0, -0.03, 0.14)), 0.012, 0.012, 12)
    bmesh.ops.create_icosphere(
        bm_sad, subdivisions=2, radius=0.065,
        matrix=Matrix.Translation(seat_top + Vector((0, -0.03, 0.165))) @ Matrix.Diagonal((1.05, 1.95, 0.42, 1.0)),
    )
    saddle_obj = _mesh_obj(f"{name}_Saddle", bm_sad, m_leather, col)
    saddle_obj.parent = root

    # Crankset & pedals
    bm_cr = bmesh.new()
    _add_tube(bm_cr, bb + Vector((-0.06, 0, 0)), bb + Vector((0.06, 0, 0)), 0.012, 0.012, 12)
    _add_torus(bm_cr, bb + Vector((0.045, 0, 0)), 0.082, 0.005, 32, 8, axis="X")
    _add_tube(bm_cr, bb + Vector((0.055, 0, 0)), bb + Vector((0.065, 0.14, 0.04)), 0.008, 0.007, 10)
    _add_tube(bm_cr, bb + Vector((-0.055, 0, 0)), bb + Vector((-0.065, -0.14, -0.04)), 0.008, 0.007, 10)
    crank_obj = _mesh_obj(f"{name}_Crank", bm_cr, m_dark, col)
    crank_obj.parent = root

    # Steering assembly (Handlebar_Pivot at head tube top)
    steer = bpy.data.objects.new(f"{name}_SteerPivot", None)
    link_obj(steer, col)
    steer.parent = root
    steer.location = head_top

    # Re-parent front wheel to steer pivot (preserving world offset)
    w_front.parent = steer
    w_front.location = Vector((0.0, y_front, R)) - head_top

    # Fork blades + stem + swept city handlebars
    bm_st = bmesh.new()
    fork_crown = head_bot - head_top
    f_l = Vector((-0.05, y_front - head_top.y, R - head_top.z))
    f_r = Vector((0.05, y_front - head_top.y, R - head_top.z))
    _add_tube(bm_st, fork_crown + Vector((-0.02, 0, 0)), f_l, 0.013, 0.009, 12)
    _add_tube(bm_st, fork_crown + Vector((0.02, 0, 0)), f_r, 0.013, 0.009, 12)
    # Stem rising from head_top
    stem_top = Vector((0.0, -0.02, 0.16))
    _add_tube(bm_st, Vector((0, 0, 0)), stem_top, 0.013, 0.012, 16)
    _add_tube(bm_st, stem_top, stem_top + Vector((0, 0.045, 0.01)), 0.013, 0.013, 14)

    # Swept commuter handlebar (both sides, +X right, -X left)
    bar_center = stem_top + Vector((0, 0.045, 0.01))
    for sgn in (-1.0, 1.0):
        p1 = bar_center + Vector((sgn * 0.14, 0.01, 0.015))
        p2 = bar_center + Vector((sgn * 0.25, -0.055, 0.01))
        p3 = bar_center + Vector((sgn * 0.30, -0.115, 0.005))
        _add_tube(bm_st, bar_center, p1, 0.012, 0.0115, 16)
        _add_tube(bm_st, p1, p2, 0.0115, 0.011, 16)
        _add_tube(bm_st, p2, p3, 0.011, 0.011, 16)
    steer_mesh = _mesh_obj(f"{name}_Handlebars", bm_st, m_paint, col)
    steer_mesh.parent = steer

    # Leather grips on handlebar ends
    bm_gr = bmesh.new()
    for sgn in (-1.0, 1.0):
        p2 = bar_center + Vector((sgn * 0.22, -0.038, 0.012))
        p3 = bar_center + Vector((sgn * 0.305, -0.120, 0.004))
        _add_tube(bm_gr, p2, p3, 0.0165, 0.0165, 18)
    grips_obj = _mesh_obj(f"{name}_Grips", bm_gr, m_leather, col)
    grips_obj.parent = steer

    # Front warm vintage headlight
    bm_hl = bmesh.new()
    hl_pos = fork_crown + Vector((0.0, 0.065, 0.02))
    _add_tube(bm_hl, hl_pos - Vector((0, 0.045, 0)), hl_pos, 0.024, 0.028, 18)
    hl_body = _mesh_obj(f"{name}_HeadlightBody", bm_hl, m_dark, col)
    hl_body.parent = steer
    bm_lens = bmesh.new()
    bmesh.ops.create_icosphere(bm_lens, subdivisions=2, radius=0.024, matrix=Matrix.Translation(hl_pos) @ Matrix.Diagonal((1.0, 0.35, 1.0, 1.0)))
    hl_lens = _mesh_obj(f"{name}_HeadlightLens", bm_lens, m_lamp, col)
    hl_lens.parent = steer

    bell_parts = {}
    if include_hero_bell:
        # Right-side silver bell mounted just inboard of right leather grip
        bell_pos = bar_center + Vector((0.175, -0.005, 0.040))
        bell_parts = build_hero_silver_bell(
            parent=steer,
            location=bell_pos,
            radius=0.030,
            col=col,
            name_prefix=f"{name}_Bell",
        )

    return {
        "root": root,
        "wheel_rear": w_rear,
        "wheel_front": w_front,
        "steer": steer,
        "frame": frame_obj,
        "bell": bell_parts,
    }


def animate_bike_roll(bike: dict, frames: Sequence[int], distances_m: Sequence[float]) -> None:
    """Strictly bind front & rear wheel rotation angles to travel distance: theta = s / WHEEL_RADIUS."""
    for f, dist in zip(frames, distances_m):
        # Forward along +Y means rolling clockwise around +X (negative X rotation in right-hand rule)
        ang = -dist / WHEEL_RADIUS
        for key in ("wheel_rear", "wheel_front"):
            w = bike[key]
            w.rotation_euler = (ang, 0.0, 0.0)
            w.keyframe_insert("rotation_euler", frame=f)


def build_sleeve_and_hand(
    name: str = "RiderSleeve",
    jacket_hex: str = "#9DA39E",
    skin_hex: str = "#C79777",
    col: bpy.types.Collection | None = None,
) -> dict[str, bpy.types.Object]:
    """Hero close-up grey cotton jacket sleeve + stylized wrist, hand & articulated thumb.

    Built for Shot 01 (sleeve wiping across bell reflection) and Shot 29 (same sleeve landing
    onto the handlebar grip, with thumb moving onto bell lever at 2.5s).
    Local origin at wrist cuff: forearm extends toward -X/-Y, hand extends toward +X/+Y.
    """
    col = col or ensure_collection("Characters")
    root = bpy.data.objects.new(f"{name}_Root", None)
    link_obj(root, col)

    m_cloth = mat_cotton(jacket_hex, name=f"Mat_Sleeve_{jacket_hex.lstrip('#')}", sheen=0.65)
    m_cuff = mat_cotton("#7C837E", name="Mat_SleeveCuff", sheen=0.5)
    m_skin = mat_skin_stylized(skin_hex)

    # Forearm cotton sleeve (tapered, natural cloth fullness)
    bm_sl = bmesh.new()
    _add_tube(bm_sl, Vector((-0.34, -0.05, 0.03)), Vector((-0.02, 0.0, 0.0)), 0.068, 0.048, 28)
    sleeve = _mesh_obj(f"{name}_Sleeve", bm_sl, m_cloth, col)
    sleeve.parent = root

    # Stitched cuff band
    bm_cf = bmesh.new()
    _add_tube(bm_cf, Vector((-0.038, 0.0, 0.0)), Vector((0.002, 0.0, 0.0)), 0.049, 0.046, 28)
    cuff = _mesh_obj(f"{name}_Cuff", bm_cf, m_cuff, col)
    cuff.parent = root

    # Hand palm + gently curled fingers (clean stylized silhouette)
    hand_pivot = bpy.data.objects.new(f"{name}_HandPivot", None)
    link_obj(hand_pivot, col)
    hand_pivot.parent = root
    hand_pivot.location = Vector((0.0, 0.0, 0.0))

    bm_h = bmesh.new()
    _add_tube(bm_h, Vector((-0.015, 0, 0)), Vector((0.025, 0, -0.002)), 0.031, 0.034, 18)
    # Palm block
    bmesh.ops.create_icosphere(
        bm_h, subdivisions=3, radius=0.042,
        matrix=Matrix.Translation((0.062, 0.0, -0.004)) @ Matrix.Diagonal((1.15, 0.92, 0.42, 1.0)),
    )
    # Four gently curled gripping fingers
    for idx, y_off in enumerate((-0.028, -0.009, 0.010, 0.028)):
        flen = 0.058 if idx in (1, 2) else 0.050
        p0 = Vector((0.092, y_off, -0.004))
        p1 = Vector((0.092 + flen * 0.55, y_off, -0.014))
        p2 = Vector((0.092 + flen * 0.80, y_off, -0.038))
        _add_tube(bm_h, p0, p1, 0.009, 0.008, 12)
        _add_tube(bm_h, p1, p2, 0.008, 0.0065, 12)
    hand_obj = _mesh_obj(f"{name}_Hand", bm_h, m_skin, col)
    hand_obj.parent = hand_pivot

    # Articulated thumb pivot (reaches toward bell lever in Shot 29)
    thumb_pivot = bpy.data.objects.new(f"{name}_ThumbPivot", None)
    link_obj(thumb_pivot, col)
    thumb_pivot.parent = hand_pivot
    thumb_pivot.location = Vector((0.042, 0.032, 0.004))

    bm_th = bmesh.new()
    _add_tube(bm_th, Vector((0, 0, 0)), Vector((0.034, 0.022, 0.005)), 0.011, 0.0095, 12)
    _add_tube(bm_th, Vector((0.034, 0.022, 0.005)), Vector((0.058, 0.032, 0.002)), 0.0095, 0.008, 12)
    thumb_obj = _mesh_obj(f"{name}_Thumb", bm_th, m_skin, col)
    thumb_obj.parent = thumb_pivot

    return {
        "root": root,
        "sleeve": sleeve,
        "hand_pivot": hand_pivot,
        "thumb_pivot": thumb_pivot,
    }


def build_commuter_figure(
    name: str = "Commuter",
    jacket_hex: str = "#7A6A5B",
    pants_hex: str = "#222E3D",
    hair_hex: str = "#161B24",
    cap: bool = False,
    cap_hex: str = "#2C3B44",
    hair_bun: bool = False,
    height: float = 1.72,
    location: Sequence[float] = (0.0, 0.0, 0.0),
    rotation_z_deg: float = 0.0,
    col: bpy.types.Collection | None = None,
) -> dict[str, bpy.types.Object]:
    """Stylized cinema-grade commuter figure designed for back / 3/4 / rim-lit silhouette framing.

    Zero uncanny facial features — clean smooth sculptural forms, realistic body weight & proportions,
    articulated Torso, Head, Left/Right Arms, and Left/Right Legs.
    Local space: standing on Z=0, facing +Y, +X right.
    """
    col = col or ensure_collection("Characters")
    s = height / 1.72

    root = bpy.data.objects.new(f"{name}_Root", None)
    link_obj(root, col)
    root.location = Vector(location)
    root.rotation_euler = (0.0, 0.0, math.radians(rotation_z_deg))

    m_jacket = mat_cotton(jacket_hex, name=f"Mat_Jacket_{name}", sheen=0.6)
    m_pants = mat_cotton(pants_hex, name=f"Mat_Pants_{name}", sheen=0.35)
    m_hair = mat_matte(hair_hex, roughness=0.65, name=f"Mat_Hair_{name}")
    m_skin = mat_skin_stylized()
    m_shoe = mat_leather("#2E2320", name=f"Mat_Shoe_{name}")

    # Pelvis / Torso pivot at hip height
    torso_pivot = bpy.data.objects.new(f"{name}_Torso", None)
    link_obj(torso_pivot, col)
    torso_pivot.parent = root
    torso_pivot.location = Vector((0.0, 0.0, 0.90 * s))

    # Sculpted jacket torso (broader shoulders, gently tapered waist, soft collar & backpack strap)
    bm_t = bmesh.new()
    # Pelvis base to chest
    profile = [
        (-0.08 * s, 0.165 * s, 0.105 * s),
        (0.05 * s,  0.155 * s, 0.100 * s),
        (0.24 * s,  0.185 * s, 0.112 * s),
        (0.42 * s,  0.225 * s, 0.116 * s),
        (0.50 * s,  0.205 * s, 0.102 * s),
        (0.54 * s,  0.105 * s, 0.085 * s),
    ]
    n_seg = 28
    rings = []
    for z, rx, ry in profile:
        ring = []
        for i in range(n_seg):
            a = 2.0 * math.pi * i / n_seg
            # Slightly flattened back/chest for realistic coat drape
            ca, sa = math.cos(a), math.sin(a)
            ring.append(bm_t.verts.new((rx * ca, ry * sa * (1.0 - 0.08 * ca * ca), z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm_t.faces.new((rings[k][i], rings[k][ni], rings[k + 1][ni], rings[k + 1][i]))
    bm_t.faces.new(list(reversed(rings[0])))
    bm_t.faces.new(rings[-1])

    # Standing jacket collar ring
    _add_torus(bm_t, Vector((0.0, -0.005 * s, 0.545 * s)), 0.088 * s, 0.022 * s, 28, 10, axis="Z")
    torso_obj = _mesh_obj(f"{name}_TorsoMesh", bm_t, m_jacket, col)
    torso_obj.parent = torso_pivot

    # Head pivot (neck + clean stylized head + hair + optional commuter cap)
    head_pivot = bpy.data.objects.new(f"{name}_Head", None)
    link_obj(head_pivot, col)
    head_pivot.parent = torso_pivot
    head_pivot.location = Vector((0.0, 0.005 * s, 0.55 * s))

    bm_hd = bmesh.new()
    _add_tube(bm_hd, Vector((0, 0, -0.02 * s)), Vector((0, 0.008 * s, 0.08 * s)), 0.056 * s, 0.052 * s, 18)
    bmesh.ops.create_icosphere(
        bm_hd, subdivisions=3, radius=0.102 * s,
        matrix=Matrix.Translation((0.0, 0.015 * s, 0.165 * s)) @ Matrix.Diagonal((0.88, 1.02, 1.15, 1.0)),
    )
    head_obj = _mesh_obj(f"{name}_HeadMesh", bm_hd, m_skin, col)
    head_obj.parent = head_pivot

    # Hair volume covering back & crown cleanly
    bm_hr = bmesh.new()
    bmesh.ops.create_icosphere(
        bm_hr, subdivisions=3, radius=0.109 * s,
        matrix=Matrix.Translation((0.0, -0.006 * s, 0.180 * s)) @ Matrix.Diagonal((0.92, 1.04, 1.12, 1.0)),
    )
    if hair_bun:
        bmesh.ops.create_icosphere(
            bm_hr, subdivisions=2, radius=0.052 * s,
            matrix=Matrix.Translation((0.0, -0.115 * s, 0.215 * s)),
        )
    hair_obj = _mesh_obj(f"{name}_Hair", bm_hr, m_hair, col)
    hair_obj.parent = head_pivot

    if cap:
        m_cap = mat_cotton(cap_hex, name=f"Mat_Cap_{name}", sheen=0.45)
        bm_cp = bmesh.new()
        bmesh.ops.create_icosphere(
            bm_cp, subdivisions=3, radius=0.114 * s,
            matrix=Matrix.Translation((0.0, 0.008 * s, 0.215 * s)) @ Matrix.Diagonal((0.94, 1.05, 0.72, 1.0)),
        )
        # Cap brim facing +Y
        bmesh.ops.create_icosphere(
            bm_cp, subdivisions=2, radius=0.095 * s,
            matrix=Matrix.Translation((0.0, 0.105 * s, 0.190 * s)) @ Matrix.Diagonal((0.96, 0.85, 0.11, 1.0)),
        )
        cap_obj = _mesh_obj(f"{name}_Cap", bm_cp, m_cap, col)
        cap_obj.parent = head_pivot

    # Arms (Left & Right with smoothly integrated tailored shoulders — no protruding ball joints!)
    arms = {}
    for side_name, sgn in (("arm_l", -1.0), ("arm_r", 1.0)):
        sh = bpy.data.objects.new(f"{name}_{side_name}_Shoulder", None)
        link_obj(sh, col)
        sh.parent = torso_pivot
        sh.location = Vector((sgn * 0.178 * s, 0.0, 0.435 * s))

        bm_ua = bmesh.new()
        _add_tube(bm_ua, Vector((-sgn * 0.025 * s, 0.0, 0.01 * s)), Vector((sgn * 0.045 * s, 0.04 * s, -0.27 * s)), 0.062 * s, 0.048 * s, 18)
        ua = _mesh_obj(f"{name}_{side_name}_Upper", bm_ua, m_jacket, col)
        ua.parent = sh

        el = bpy.data.objects.new(f"{name}_{side_name}_Elbow", None)
        link_obj(el, col)
        el.parent = sh
        el.location = Vector((sgn * 0.045 * s, 0.04 * s, -0.27 * s))

        bm_fa = bmesh.new()
        _add_tube(bm_fa, Vector((0, 0, 0)), Vector((0.0, 0.18 * s, -0.18 * s)), 0.048 * s, 0.036 * s, 16)
        fa = _mesh_obj(f"{name}_{side_name}_Forearm", bm_fa, m_jacket, col)
        fa.parent = el

        bm_hn = bmesh.new()
        bmesh.ops.create_icosphere(
            bm_hn, subdivisions=2, radius=0.038 * s,
            matrix=Matrix.Translation((0.0, 0.21 * s, -0.20 * s)) @ Matrix.Diagonal((0.8, 1.15, 0.75, 1.0)),
        )
        hn = _mesh_obj(f"{name}_{side_name}_Hand", bm_hn, m_skin, col)
        hn.parent = el

        arms[side_name] = (sh, el)

    # Legs (Left & Right with hip pivot)
    legs = {}
    for side_name, sgn in (("leg_l", -1.0), ("leg_r", 1.0)):
        hip = bpy.data.objects.new(f"{name}_{side_name}_Hip", None)
        link_obj(hip, col)
        hip.parent = root
        hip.location = Vector((sgn * 0.105 * s, 0.0, 0.88 * s))

        bm_lg = bmesh.new()
        _add_tube(bm_lg, Vector((0, 0, 0)), Vector((0, 0.01 * s, -0.43 * s)), 0.082 * s, 0.064 * s, 16)
        _add_tube(bm_lg, Vector((0, 0.01 * s, -0.43 * s)), Vector((0, -0.01 * s, -0.82 * s)), 0.064 * s, 0.048 * s, 16)
        lg = _mesh_obj(f"{name}_{side_name}_Mesh", bm_lg, m_pants, col)
        lg.parent = hip

        bm_sh = bmesh.new()
        bmesh.ops.create_icosphere(
            bm_sh, subdivisions=2, radius=0.055 * s,
            matrix=Matrix.Translation((0, 0.045 * s, -0.845 * s)) @ Matrix.Diagonal((0.85, 1.85, 0.58, 1.0)),
        )
        sh_obj = _mesh_obj(f"{name}_{side_name}_Shoe", bm_sh, m_shoe, col)
        sh_obj.parent = hip
        legs[side_name] = hip

    return {
        "root": root,
        "torso": torso_pivot,
        "head": head_pivot,
        **arms,
        **legs,
    }
