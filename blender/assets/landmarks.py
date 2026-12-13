"""Parametric 3D Shanghai landmarks built with camera-frustum-first crisp silhouettes.

Stage 1 foundation includes:
- The Bund waterfront (Customs House clocktower, Peace Hotel green pyramid, HSBC dome, classical colonnades, riverside promenade lamps)
- Lujiazui skyline (Oriental Pearl Tower, Jin Mao Tower, twisted lofted Shanghai Tower, SWFC bottle-opener, Pudong cluster)
- Huangpu River animated water plane
- East-Fuxing Ferry commuter deck (Ferry_Root) & distant passing ferry boat
"""
from __future__ import annotations

import math
import random
from typing import Sequence
import bmesh
import bpy
from mathutils import Matrix, Vector

from blender.core.materials import (
    mat_bund_stone,
    mat_emissive,
    mat_matte,
    mat_painted_metal,
    mat_skyscraper_facade,
    mat_water,
    mat_wood,
)
from blender.core.scene import ensure_collection, link_obj


def _mesh_from_bm(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material | None,
    col: bpy.types.Collection,
    parent: bpy.types.Object | None = None,
    smooth: bool = False,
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


def _add_box(bm: bmesh.types.BMesh, center: Sequence[float], size: Sequence[float]) -> None:
    mat = Matrix.Translation(center) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def _add_cyl(bm: bmesh.types.BMesh, center: Sequence[float], r1: float, r2: float, depth: float, segs: int = 24) -> None:
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=r1, radius2=r2, depth=depth,
        matrix=Matrix.Translation(center),
    )


def build_huangpu_river(
    center: Sequence[float] = (0.0, 200.0, 0.0),
    width: float = 1600.0,
    length: float = 900.0,
    animate_frames: tuple[int, int] = (1, 150),
    wave_scale: float = 1.9,
    bump_strength: float = 0.28,
    col: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Create the Huangpu River plane with animated dual-scale shimmering wave normals."""
    col = col or ensure_collection("Environment")
    bm = bmesh.new()
    bmesh.ops.create_grid(
        bm, x_segments=48, y_segments=48, size=0.5,
        matrix=Matrix.Translation(center) @ Matrix.Diagonal((width, length, 1.0, 1.0)),
    )
    mat = mat_water(
        color_hex="#05101F",
        wave_scale=wave_scale,
        bump_strength=bump_strength,
        roughness=0.045,
        animate_frames=animate_frames,
        flow_speed=0.065,
    )
    return _mesh_from_bm("HuangpuRiver", bm, mat, col, smooth=True)


def build_bund_waterfront(
    location: Sequence[float] = (0.0, 0.0, 0.0),
    rotation_z_deg: float = 0.0,
    scale: float = 1.0,
    night_boost: float = 1.0,
    col: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Build the iconic Puxi Bund skyline centered on the Customs House clocktower.

    Local frame: facade faces +Y (toward Pudong across the river), X runs south-to-north.
    Ground / river waterline at Z=0.
    """
    col = col or ensure_collection("Bund")
    root = bpy.data.objects.new("Bund_Root", None)
    link_obj(root, col)
    root.location = Vector(location)
    root.rotation_euler = (0.0, 0.0, math.radians(rotation_z_deg))
    root.scale = (scale, scale, scale)

    m_stone = mat_bund_stone()
    m_stone_dark = mat_bund_stone("#8A6749", "#4D3728", name="Mat_BundStoneDark")
    m_gold_win = mat_emissive("#FFCF82", strength=7.2 * night_boost, name="Mat_BundGoldWindow")
    m_warm_strip = mat_emissive("#FFBE68", strength=5.0 * night_boost, name="Mat_BundFloodStrip")
    m_clock_face = mat_emissive("#FFF0CE", strength=4.2 * night_boost, name="Mat_CustomsClockFace")
    m_clock_hand = mat_matte("#141922", roughness=0.35, name="Mat_ClockHand")
    m_peace_roof = mat_painted_metal("#2E736E", roughness=0.45, metallic=0.35, name="Mat_PeacePatinaRoof")
    m_dome_gold = mat_painted_metal("#C9965B", roughness=0.32, metallic=0.75, name="Mat_BundDome")
    m_tree = mat_matte("#0D1C26", roughness=0.9, name="Mat_BundTrees")
    m_lamp = mat_emissive("#FFE2A8", strength=14.0 * night_boost, name="Mat_BundLamp")

    bm_stone = bmesh.new()
    bm_dark = bmesh.new()
    bm_win = bmesh.new()
    bm_strip = bmesh.new()

    # --- 1. CUSTOMS HOUSE (海关大楼, centered at X=0) ---
    # Main 8-story neoclassical block (width 56m, height 34m)
    _add_box(bm_stone, (0, -14, 17), (56, 28, 34))
    # Cornice ledges (horizontal shadow & golden highlight bands)
    for cz in (8.5, 29.5, 34.2):
        _add_box(bm_dark, (0, -13.5, cz), (57.6, 29.2, 1.4))
        _add_box(bm_strip, (0, 0.4, cz - 0.5), (56.4, 0.4, 0.55))

    # Classical facade columns + glowing window bays on +Y face
    for ix in range(-6, 7):
        x = ix * 4.1
        # Vertical stone pilaster
        _add_box(bm_stone, (x, 0.25, 19.0), (1.15, 0.9, 21.0))
        if ix < 6:
            wx = x + 2.05
            for floor_z in (5.0, 12.0, 17.0, 22.0, 26.8):
                _add_box(bm_win, (wx, 0.08, floor_z), (2.2, 0.3, 2.7))

    # Stepped clocktower rising above Customs House (Z = 34 .. 79m)
    _add_box(bm_stone, (0, -8, 42), (24, 22, 16))
    _add_box(bm_strip, (0, 3.2, 49.6), (24.5, 0.5, 0.6))
    # Clock chamber (Z = 50 .. 66m)
    _add_box(bm_stone, (0, -7.5, 58), (18, 18, 16))
    _add_box(bm_dark, (0, -7.5, 66.5), (19.6, 19.6, 1.5))
    _add_box(bm_strip, (0, 1.7, 65.8), (18.4, 0.5, 0.6))
    # Upper bell pavilion & stepped pyramid lantern (Z = 67 .. 82m)
    _add_box(bm_stone, (0, -7.5, 71), (12.5, 12.5, 8))
    _add_box(bm_win, (0, -7.5, 71), (13.0, 13.0, 4.2))
    _add_cyl(bm_dark, (0, -7.5, 78), 6.2, 1.2, 6.5, segs=4)
    _add_cyl(bm_dark, (0, -7.5, 84), 0.35, 0.15, 9.0, segs=8)

    # Illuminated circular Customs House clock face on +Y (and -Y/sides)
    bm_cf = bmesh.new()
    bmesh.ops.create_cone(
        bm_cf, cap_ends=True, segments=48, radius1=5.4, radius2=5.4, depth=0.4,
        matrix=Matrix.Translation((0, 1.65, 58.0)) @ Matrix.Rotation(math.radians(90), 4, "X"),
    )
    _mesh_from_bm("CustomsHouse_ClockFace", bm_cf, m_clock_face, col, parent=root, smooth=True)

    # Clock hands & 12 hour markers (time ~ 7:35 evening)
    bm_ch = bmesh.new()
    for h_idx in range(12):
        ang = math.radians(h_idx * 30.0)
        mx = 4.45 * math.sin(ang)
        mz = 58.0 + 4.45 * math.cos(ang)
        _add_box(bm_ch, (mx, 1.92, mz), (0.38 if h_idx % 3 == 0 else 0.22, 0.25, 0.85 if h_idx % 3 == 0 else 0.55))
    # Hour hand (~7:35 -> 227 deg clockwise from 12) and minute hand (210 deg)
    for ang_deg, hlen, hw in ((228.0, 3.0, 0.42), (210.0, 4.3, 0.30)):
        a = math.radians(ang_deg)
        cx = 0.5 * hlen * math.sin(a)
        cz = 58.0 + 0.5 * hlen * math.cos(a)
        mat_h = Matrix.Translation((cx, 2.02, cz)) @ Matrix.Rotation(-a, 4, "Y") @ Matrix.Diagonal((hw, 0.22, hlen, 1.0))
        bmesh.ops.create_cube(bm_ch, size=1.0, matrix=mat_h)
    _mesh_from_bm("CustomsHouse_ClockHands", bm_ch, m_clock_hand, col, parent=root)

    # --- 2. PEACE HOTEL (和平饭店, X = +78m north/right of Customs House) ---
    px = 78.0
    _add_box(bm_stone, (px, -14, 21), (42, 26, 42))
    _add_box(bm_stone, (px, -12, 49), (26, 22, 16))
    for ix in range(-4, 5):
        wx = px + ix * 4.4
        for fz in (6, 12, 18, 24, 30, 36):
            _add_box(bm_win, (wx, -0.8, fz), (2.2, 0.35, 3.2))
    for ix in range(-2, 3):
        _add_box(bm_win, (px + ix * 4.4, -0.8, 48.0), (2.0, 0.35, 9.0))
    _add_box(bm_strip, (px, -0.6, 42.0), (42.6, 0.5, 0.7))

    # Iconic green patina pyramid roof
    bm_pr = bmesh.new()
    bmesh.ops.create_cone(
        bm_pr, cap_ends=True, segments=4, radius1=17.5, radius2=0.8, depth=21.0,
        matrix=Matrix.Translation((px, -12.0, 67.5)) @ Matrix.Rotation(math.radians(45), 4, "Z"),
    )
    _mesh_from_bm("PeaceHotel_Roof", bm_pr, m_peace_roof, col, parent=root)

    # --- 3. HSBC BUILDING (浦发银行大楼, X = -64m south/left of Customs House) ---
    hx = -64.0
    _add_box(bm_stone, (hx, -14, 15.5), (54, 26, 31))
    _add_box(bm_strip, (hx, -0.6, 30.8), (54.5, 0.5, 0.65))
    # Classical pediment portico
    for ix in range(-6, 7):
        _add_box(bm_stone, (hx + ix * 3.9, -0.4, 15.5), (0.95, 1.0, 26.0))
        if ix < 6:
            for fz in (6, 12, 18, 24):
                _add_box(bm_win, (hx + ix * 3.9 + 1.95, -0.8, fz), (2.1, 0.3, 2.8))
    bm_dm = bmesh.new()
    _add_cyl(bm_dm, (hx, -12, 35.5), 11.5, 11.2, 9.0, segs=32)
    bmesh.ops.create_uvsphere(
        bm_dm, u_segments=32, v_segments=16, radius=11.0,
        matrix=Matrix.Translation((hx, -12, 40.0)) @ Matrix.Diagonal((1.0, 1.0, 0.92, 1.0)),
    )
    _mesh_from_bm("HSBC_Dome", bm_dm, m_dome_gold, col, parent=root, smooth=True)

    # --- 4. FLANKING CLASSICAL BUND FACADES (stretching -260m .. +260m for rich wide/curved reflections) ---
    flanks = [
        (-125, 48, 28), (-176, 46, 32), (-228, 52, 26),
        (130, 48, 30), (182, 44, 34), (232, 50, 27),
    ]
    for fx, fw, fh in flanks:
        _add_box(bm_stone, (fx, -15, fh * 0.5), (fw, 26, fh))
        _add_box(bm_strip, (fx, -1.6, fh - 0.6), (fw + 0.5, 0.45, 0.6))
        cols = int(fw // 4.5)
        for ic in range(cols):
            wx = fx - fw * 0.5 + 2.4 + ic * 4.4
            for fz in range(5, int(fh - 3), 5):
                _add_box(bm_win, (wx, -1.8, fz), (2.1, 0.3, 2.5))

    # --- 5. RIVERSIDE EMBANKMENT, GOLDEN PROMENADE LIGHTS & TREES ---
    _add_box(bm_dark, (0, 12, 2.2), (560, 18, 4.4))
    _add_box(bm_strip, (0, 21.1, 3.8), (540, 0.35, 0.55))

    bm_tr = bmesh.new()
    bm_lp = bmesh.new()
    for x in range(-250, 255, 11):
        # Stylized dark tree crowns along Bund promenade
        bmesh.ops.create_icosphere(
            bm_tr, subdivisions=2, radius=3.6,
            matrix=Matrix.Translation((x, 7.5, 7.2)) @ Matrix.Diagonal((1.15, 0.95, 0.85, 1.0)),
        )
        # Warm promenade globe lamps
        if x % 22 == 0:
            bmesh.ops.create_icosphere(bm_lp, subdivisions=2, radius=0.65, matrix=Matrix.Translation((x, 19.5, 6.2)))

    _mesh_from_bm("Bund_Stone", bm_stone, m_stone, col, parent=root)
    _mesh_from_bm("Bund_StoneDark", bm_dark, m_stone_dark, col, parent=root)
    _mesh_from_bm("Bund_Windows", bm_win, m_gold_win, col, parent=root)
    _mesh_from_bm("Bund_FloodStrips", bm_strip, m_warm_strip, col, parent=root)
    _mesh_from_bm("Bund_Trees", bm_tr, m_tree, col, parent=root, smooth=True)
    _mesh_from_bm("Bund_Lamps", bm_lp, m_lamp, col, parent=root, smooth=True)

    return root


def _build_shanghai_tower(
    parent: bpy.types.Object,
    location: Sequence[float],
    height: float = 285.0,
    base_radius: float = 22.0,
    col: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """True 3D twisted lofted Shanghai Tower mesh (rounded triangular section twisting 120°)."""
    col = col or ensure_collection("Lujiazui")
    bm = bmesh.new()
    bm_rib = bmesh.new()

    n_layers = 42
    n_pts = 36
    rings = []
    rib_pts = []

    for il in range(n_layers + 1):
        v = il / n_layers
        z = v * height
        # Gentle taper toward crown
        r_scale = base_radius * (1.0 - 0.34 * (v ** 1.15))
        twist = math.radians(120.0 * v)
        # Slight asymmetric top bevel like the real spiral crown
        ring = []
        for ip in range(n_pts):
            th = 2.0 * math.pi * ip / n_pts
            # Rounded triangle radius profile: 1 + 0.14*cos(3*th)
            rad = r_scale * (1.0 + 0.14 * math.cos(3.0 * th))
            ang = th + twist
            x = rad * math.cos(ang)
            y = rad * math.sin(ang)
            z_mod = z
            if v > 0.92:
                # Slanted crown cut
                z_mod += (v - 0.92) * 140.0 * (0.5 + 0.5 * math.cos(th - 0.4))
            ring.append(bm.verts.new((x, y, z_mod)))
        rings.append(ring)

        # Glowing spiral notch edge hugging the front-right twisted glass surface cleanly
        notch_ang = twist + math.radians(-115.0)
        nr = r_scale * (1.0 + 0.14 * math.cos(3.0 * (notch_ang - twist))) + 0.45
        rib_pts.append(Vector((nr * math.cos(notch_ang), nr * math.sin(notch_ang), z)))

    for il in range(n_layers):
        for ip in range(n_pts):
            np_ = (ip + 1) % n_pts
            bm.faces.new((rings[il][ip], rings[il][np_], rings[il + 1][np_], rings[il + 1][ip]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Build bright spiral edge highlight ribbon
    for il in range(len(rib_pts) - 1):
        p0, p1 = rib_pts[il], rib_pts[il + 1]
        mid = (p0 + p1) * 0.5
        seg = p1 - p0
        mat_r = Matrix.Translation(mid) @ seg.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1.1, 1.1, seg.length * 1.05, 1.0))
        bmesh.ops.create_cube(bm_rib, size=1.0, matrix=mat_r)

    m_glass = mat_skyscraper_facade(
        glass_hex="#132944",
        glow_hex="#EAC486",
        cool_glow_hex="#86C4EA",
        glow_strength=2.6,
        lit_ratio=0.38,
        floor_scale=0.32,
        name="Mat_ShanghaiTowerGlass",
    )
    m_rib = mat_emissive("#B9E3FF", strength=8.5, name="Mat_ShanghaiTowerRib")

    tower = _mesh_from_bm("ShanghaiTower", bm, m_glass, col, parent=parent, smooth=True)
    tower.location = Vector(location)
    rib = _mesh_from_bm("ShanghaiTower_SpiralRib", bm_rib, m_rib, col, parent=tower, smooth=False)
    return tower


def _build_swfc(
    parent: bpy.types.Object,
    location: Sequence[float],
    height: float = 235.0,
    width: float = 34.0,
    col: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Shanghai World Financial Center: tapered prism with true pierced trapezoidal top aperture."""
    col = col or ensure_collection("Lujiazui")
    bm = bmesh.new()
    bm_edge = bmesh.new()

    # Main tapered shaft below aperture (0 .. 0.78 * H)
    z_ap_bot = height * 0.77
    z_ap_top = height * 0.94
    z_top = height

    def _section_verts(z: float, wx: float, wy: float):
        return [
            bm.verts.new((-wx, -wy, z)),
            bm.verts.new((wx, -wy, z)),
            bm.verts.new((wx, wy, z)),
            bm.verts.new((-wx, wy, z)),
        ]

    # Build lower solid tapered body
    w0 = width * 0.5
    r0 = _section_verts(0.0, w0, w0)
    r1 = _section_verts(z_ap_bot, w0 * 0.80, w0 * 0.42)
    for i in range(4):
        ni = (i + 1) % 4
        bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(r1)

    # Left & right inclined piers flanking the iconic trapezoidal sky portal
    for sgn in (-1.0, 1.0):
        # Pier spans from outer edge to inner portal cutout
        p_bot_out = sgn * w0 * 0.80
        p_bot_in = sgn * w0 * 0.46
        p_top_out = sgn * w0 * 0.72
        p_top_in = sgn * w0 * 0.48
        cx = 0.5 * (p_bot_out + p_bot_in)
        pw = abs(p_bot_out - p_bot_in)
        _add_box(bm, (cx, 0.0, 0.5 * (z_ap_bot + z_ap_top)), (pw, w0 * 0.74, z_ap_top - z_ap_bot))

    # Top bridge lintel closing the bottle-opener portal
    _add_box(bm, (0.0, 0.0, 0.5 * (z_ap_top + z_top)), (w0 * 1.46, w0 * 0.62, z_top - z_ap_top))

    # Signature crisp cool-blue architectural contour lighting along portal & diagonal bevel
    _add_box(bm_edge, (0.0, -w0 * 0.34, z_top - 0.8), (w0 * 1.46, 0.8, 1.4))
    _add_box(bm_edge, (0.0, -w0 * 0.34, z_ap_top), (w0 * 0.96, 0.8, 1.1))
    _add_box(bm_edge, (0.0, -w0 * 0.38, z_ap_bot), (w0 * 0.96, 0.8, 1.1))

    m_glass = mat_skyscraper_facade(
        glass_hex="#152B46",
        glow_hex="#9CD8FA",
        cool_glow_hex="#D2EEFF",
        glow_strength=2.2,
        lit_ratio=0.34,
        floor_scale=0.34,
        name="Mat_SWFCGlass",
    )
    m_edge = mat_emissive("#8CD7FF", strength=9.5, name="Mat_SWFCEdge")

    obj = _mesh_from_bm("SWFC", bm, m_glass, col, parent=parent, smooth=False)
    obj.location = Vector(location)
    _mesh_from_bm("SWFC_EdgeGlow", bm_edge, m_edge, col, parent=obj, smooth=False)
    return obj


def _build_jin_mao(
    parent: bpy.types.Object,
    location: Sequence[float],
    height: float = 205.0,
    base_w: float = 30.0,
    col: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Jin Mao Tower: 11-tier telescoping Art Deco pagoda with warm golden tier ribs."""
    col = col or ensure_collection("Lujiazui")
    bm = bmesh.new()
    bm_gold = bmesh.new()

    z = 0.0
    n_tiers = 11
    for i in range(n_tiers):
        frac = i / n_tiers
        th = (height * 0.85) * (0.145 - 0.0085 * i)
        w = base_w * ((1.0 - frac * 0.62) ** 0.85)
        # Stepped cross-shaped pagoda block (central square + narrower wings)
        _add_box(bm, (0, 0, z + th * 0.5), (w, w, th))
        _add_box(bm, (0, 0, z + th * 0.5), (w * 1.12, w * 0.62, th))
        _add_box(bm, (0, 0, z + th * 0.5), (w * 0.62, w * 1.12, th))
        # Warm golden cornice ring at each setback
        _add_box(bm_gold, (0, 0, z + th), (w * 1.15, w * 1.15, 0.9))
        z += th

    # Stepped golden crown + spire
    for cw, ch in ((base_w * 0.28, 7.0), (base_w * 0.18, 6.0), (base_w * 0.10, 5.0)):
        _add_box(bm_gold, (0, 0, z + ch * 0.5), (cw, cw, ch))
        z += ch
    _add_cyl(bm_gold, (0, 0, z + 11.0), 0.7, 0.2, 22.0, segs=12)

    m_body = mat_skyscraper_facade(
        glass_hex="#2A2B3D",
        glow_hex="#F4C77D",
        cool_glow_hex="#FFE2A8",
        glow_strength=2.5,
        lit_ratio=0.38,
        floor_scale=0.36,
        name="Mat_JinMaoBody",
    )
    m_gold = mat_emissive("#FFCC78", strength=7.5, name="Mat_JinMaoGold")

    obj = _mesh_from_bm("JinMaoTower", bm, m_body, col, parent=parent)
    obj.location = Vector(location)
    _mesh_from_bm("JinMaoTower_Gold", bm_gold, m_gold, col, parent=obj)
    return obj


def _build_oriental_pearl(
    parent: bpy.types.Object,
    location: Sequence[float],
    height: float = 230.0,
    col: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Oriental Pearl Tower: tripod legs, three columns, magenta-rose spheres, and spire."""
    col = col or ensure_collection("Lujiazui")
    s = height / 230.0

    bm_struct = bmesh.new()
    bm_sphere = bmesh.new()
    bm_glow = bmesh.new()

    # Three central vertical columns
    for i in range(3):
        a = math.radians(i * 120.0 + 30.0)
        cx, cy = 5.8 * s * math.cos(a), 5.8 * s * math.sin(a)
        _add_cyl(bm_struct, (cx, cy, 80.0 * s), 2.3 * s, 1.9 * s, 160.0 * s, segs=14)
        # Inclined tripod buttress legs
        p0 = Vector((26.0 * s * math.cos(a), 26.0 * s * math.sin(a), 0.0))
        p1 = Vector((cx, cy, 48.0 * s))
        mid = (p0 + p1) * 0.5
        seg = p1 - p0
        mat_leg = Matrix.Translation(mid) @ seg.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm_struct, cap_ends=True, segments=14, radius1=2.6 * s, radius2=2.0 * s, depth=seg.length, matrix=mat_leg,
        )

    # Lower sphere (Z=48m, R=18m), Upper sphere (Z=146m, R=14.5m), Space module (Z=182m, R=5.6m)
    for sz, sr in ((48.0 * s, 18.0 * s), (146.0 * s, 14.5 * s), (182.0 * s, 5.6 * s)):
        bmesh.ops.create_uvsphere(bm_sphere, u_segments=36, v_segments=20, radius=sr, matrix=Matrix.Translation((0, 0, sz)))
        # Equatorial warm light rings
        for dz in (-sr * 0.28, 0.0, sr * 0.28):
            rr = math.sqrt(max(1.0, sr * sr - dz * dz)) + 0.35 * s
            _add_cyl(bm_glow, (0, 0, sz + dz), rr, rr, 1.2 * s, segs=36)

    # Five smaller middle pods along columns
    for mz in (84.0 * s, 102.0 * s, 120.0 * s):
        for i in range(3):
            a = math.radians(i * 120.0 + 30.0)
            bmesh.ops.create_uvsphere(
                bm_sphere, u_segments=16, v_segments=10, radius=3.4 * s,
                matrix=Matrix.Translation((6.0 * s * math.cos(a), 6.0 * s * math.sin(a), mz)),
            )

    # Upper antenna spire + beacon
    _add_cyl(bm_struct, (0, 0, 206.0 * s), 2.4 * s, 0.5 * s, 46.0 * s, segs=16)
    bmesh.ops.create_uvsphere(bm_glow, u_segments=14, v_segments=10, radius=1.8 * s, matrix=Matrix.Translation((0, 0, 229.0 * s)))

    m_struct = mat_painted_metal("#34445B", roughness=0.35, metallic=0.65, name="Mat_PearlStruct")
    m_rose = mat_emissive("#C7476B", strength=2.6, base_hex="#A93A5C", roughness=0.28, name="Mat_PearlRose")
    m_ring = mat_emissive("#FFE1B0", strength=10.0, name="Mat_PearlLightRing")

    root = bpy.data.objects.new("OrientalPearl_Root", None)
    link_obj(root, col)
    root.parent = parent
    root.location = Vector(location)
    _mesh_from_bm("OrientalPearl_Struct", bm_struct, m_struct, col, parent=root, smooth=True)
    _mesh_from_bm("OrientalPearl_Spheres", bm_sphere, m_rose, col, parent=root, smooth=True)
    _mesh_from_bm("OrientalPearl_Rings", bm_glow, m_ring, col, parent=root, smooth=True)
    return root


def build_lujiazui_skyline(
    location: Sequence[float] = (0.0, 360.0, 0.0),
    rotation_z_deg: float = 0.0,
    scale: float = 1.0,
    col: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Build complete Pudong Lujiazui skyline facing -Y (toward Huangpu River & Puxi).

    Preserves open sky breathing room between Oriental Pearl (left) and the Big Three (right)
    matching Script Shot 23 composition!
    """
    col = col or ensure_collection("Lujiazui")
    root = bpy.data.objects.new("Lujiazui_Root", None)
    link_obj(root, col)
    root.location = Vector(location)
    root.rotation_euler = (0.0, 0.0, math.radians(rotation_z_deg))
    root.scale = (scale, scale, scale)

    # Iconic Big Four with authentic spatial separation & depth staggering
    _build_oriental_pearl(root, (-118.0, 20.0, 0.0), height=225.0, col=col)
    _build_jin_mao(root, (32.0, 52.0, 0.0), height=205.0, base_w=28.0, col=col)
    _build_shanghai_tower(root, (84.0, 26.0, 0.0), height=288.0, base_radius=21.5, col=col)
    _build_swfc(root, (132.0, 68.0, 0.0), height=238.0, width=32.0, col=col)

    # Surrounding Pudong commercial towers (staggered foreground/midground/background)
    rng = random.Random(2026)
    bm_warm = bmesh.new()
    bm_cool = bmesh.new()
    bm_prom = bmesh.new()
    bm_trees = bmesh.new()

    tower_specs = [
        # Left of Oriental Pearl
        (-245, 50, 26, 22, 85), (-212, 32, 24, 24, 108), (-180, 60, 28, 26, 94),
        (-155, 38, 22, 20, 74), (-195, 95, 32, 28, 122),
        # Lower waterfront between Pearl & Jin Mao (keeps sky open!)
        (-74, 48, 24, 22, 56), (-42, 65, 26, 22, 68), (-12, 42, 22, 20, 62),
        (-56, 105, 30, 26, 88), (-20, 115, 28, 26, 96),
        # Midground around Big Three
        (10, 95, 26, 24, 112), (58, 92, 28, 26, 118), (112, 112, 30, 28, 130),
        # Right flank
        (174, 42, 26, 24, 116), (208, 65, 28, 26, 134), (242, 38, 26, 22, 92),
        (275, 72, 30, 26, 106), (192, 112, 32, 28, 128),
    ]
    for idx, (tx, ty, tw, td, th) in enumerate(tower_specs):
        target_bm = bm_warm if (idx % 2 == 0) else bm_cool
        _add_box(target_bm, (tx, ty, th * 0.5), (tw, td, th))
        # Subtle penthouse crown setback on taller buildings
        if th > 90:
            _add_box(target_bm, (tx, ty, th + 4.5), (tw * 0.65, td * 0.65, 9.0))

    # Pudong Binjiang riverside dark stone embankment + discrete warm promenade lamps (NO blown-out neon bar!)
    bm_emb = bmesh.new()
    _add_box(bm_emb, (0.0, -10.0, 1.8), (660.0, 14.0, 3.6))
    for x in range(-280, 285, 16):
        bmesh.ops.create_icosphere(bm_prom, subdivisions=1, radius=0.55, matrix=Matrix.Translation((x, -16.5, 4.4)))
    for x in range(-290, 295, 13):
        bmesh.ops.create_icosphere(
            bm_trees, subdivisions=2, radius=4.2,
            matrix=Matrix.Translation((x, -4.0, 6.8)) @ Matrix.Diagonal((1.2, 0.9, 0.85, 1.0)),
        )

    m_tw_warm = mat_skyscraper_facade(
        glass_hex="#12233A", glow_hex="#EAC486", cool_glow_hex="#FFD9A0",
        glow_strength=2.1, lit_ratio=0.34, floor_scale=0.38, name="Mat_PudongTowerWarm",
    )
    m_tw_cool = mat_skyscraper_facade(
        glass_hex="#0E1D33", glow_hex="#8DC2E6", cool_glow_hex="#EAC486",
        glow_strength=1.9, lit_ratio=0.30, floor_scale=0.40, name="Mat_PudongTowerCool",
    )
    m_prom = mat_emissive("#FFD28A", strength=9.0, name="Mat_PudongPromRibbon")
    m_emb = mat_matte("#122033", roughness=0.85, name="Mat_PudongEmbankment")
    m_tree = mat_matte("#0A1724", roughness=0.92, name="Mat_PudongTrees")

    _mesh_from_bm("PudongTowers_Warm", bm_warm, m_tw_warm, col, parent=root)
    _mesh_from_bm("PudongTowers_Cool", bm_cool, m_tw_cool, col, parent=root)
    _mesh_from_bm("PudongEmbankment", bm_emb, m_emb, col, parent=root)
    _mesh_from_bm("PudongPromenade_Light", bm_prom, m_prom, col, parent=root, smooth=True)
    _mesh_from_bm("PudongPromenade_Trees", bm_trees, m_tree, col, parent=root, smooth=True)
    return root


def build_ferry_deck(
    name: str = "Ferry_Root",
    location: Sequence[float] = (0.0, 0.0, 0.0),
    col: bpy.types.Collection | None = None,
) -> dict[str, bpy.types.Object]:
    """Build foreground East-Fuxing ferry commuter deck + railing + stanchions parented to Ferry_Root.

    Local frame: standing deck surface at Z=0, bow/open view toward +Y (Lujiazui),
    front railing at Y = +2.35m, stanchion posts framing left/right sightlines.
    """
    col = col or ensure_collection("Ferry")
    root = bpy.data.objects.new(name, None)
    link_obj(root, col)
    root.location = Vector(location)

    m_deck = mat_painted_metal("#24303B", roughness=0.68, metallic=0.35, name="Mat_FerryDeck")
    m_hull = mat_painted_metal("#1A293A", roughness=0.45, metallic=0.55, name="Mat_FerryHull")
    m_rail_top = mat_wood("#7D5B42", roughness=0.45, name="Mat_FerryHandrail")
    m_post = mat_painted_metal("#344759", roughness=0.42, metallic=0.72, name="Mat_FerryPost")
    m_warm_lamp = mat_emissive("#FFD38E", strength=8.5, name="Mat_FerryCabinStrip")

    # Anti-slip deck slab & front bulwark coaming
    bm_d = bmesh.new()
    _add_box(bm_d, (0.0, 0.4, -0.10), (7.5, 4.4, 0.20))
    _mesh_from_bm("Ferry_DeckSlab", bm_d, m_deck, col, parent=root)

    # Low steel bulwark wall along front edge (Y = 2.45m, height 0.36m)
    bm_h = bmesh.new()
    _add_box(bm_h, (0.0, 2.48, 0.16), (7.6, 0.14, 0.44))
    # Overhead cabin awning edge behind/above camera (gives natural framing & top bounce)
    _add_box(bm_h, (0.0, 0.6, 2.52), (7.6, 3.8, 0.12))
    _mesh_from_bm("Ferry_Bulwark", bm_h, m_hull, col, parent=root)

    # Railing horizontal bars + vertical stanchion posts
    bm_p = bmesh.new()
    for rz in (0.58, 0.82):
        _add_box(bm_p, (0.0, 2.45, rz), (7.5, 0.032, 0.032))
    # Main canopy stanchions (placed at X = -0.95 and +1.65 so they frame Shot 22 & slide off left in Shot 23)
    for sx in (-2.4, -0.92, 1.55, 2.8):
        _add_cyl(bm_p, (sx, 2.42, 1.25), 0.038, 0.038, 2.50, segs=16)
    # Smaller intermediate balusters
    for bx in (-1.65, -0.25, 0.45, 1.0, 2.15):
        _add_cyl(bm_p, (bx, 2.45, 0.62), 0.014, 0.014, 0.90, segs=10)
    _mesh_from_bm("Ferry_Posts", bm_p, m_post, col, parent=root, smooth=True)

    # Top handrail (warm varnished wood / brass-lit lip at Z = 1.06m)
    bm_hr = bmesh.new()
    _add_box(bm_hr, (0.0, 2.45, 1.07), (7.6, 0.075, 0.048))
    _mesh_from_bm("Ferry_Handrail", bm_hr, m_rail_top, col, parent=root)

    # Overhead warm cabin ceiling light fixture behind commuter
    bm_lt = bmesh.new()
    _add_box(bm_lt, (0.0, -0.6, 2.44), (3.2, 0.12, 0.04))
    _mesh_from_bm("Ferry_OverheadLamp", bm_lt, m_warm_lamp, col, parent=root)

    return {"root": root}


def build_distant_ferry(
    name: str = "PassingFerry",
    location: Sequence[float] = (0.0, 150.0, 0.0),
    rotation_z_deg: float = 0.0,
    scale: float = 1.0,
    col: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Build a 3D passing Huangpu River ferry boat with lit cabin windows and V-wake."""
    col = col or ensure_collection("Environment")
    root = bpy.data.objects.new(name, None)
    link_obj(root, col)
    root.location = Vector(location)
    root.rotation_euler = (0.0, 0.0, math.radians(rotation_z_deg))
    root.scale = (scale, scale, scale)

    m_hull = mat_painted_metal("#111F30", roughness=0.42, metallic=0.5, name="Mat_BoatHull")
    m_cabin = mat_matte("#D8DDE0", roughness=0.55, name="Mat_BoatCabin")
    m_win = mat_emissive("#FFD288", strength=8.0, name="Mat_BoatWindow")
    m_nav = mat_emissive("#FF5E54", strength=10.0, name="Mat_BoatNavLight")
    m_wake = mat_emissive("#8AAEC4", strength=0.65, base_hex="#C2DCEB", roughness=0.4, name="Mat_BoatWake")

    # Hull (+X is boat bow direction)
    bm_h = bmesh.new()
    _add_box(bm_h, (0, 0, 1.1), (22.0, 7.2, 2.2))
    _mesh_from_bm(f"{name}_Hull", bm_h, m_hull, col, parent=root)

    # Two-tier white cabin
    bm_c = bmesh.new()
    _add_box(bm_c, (-0.5, 0, 3.6), (16.5, 6.2, 2.8))
    _add_box(bm_c, (0.5, 0, 5.7), (10.5, 5.0, 1.8))
    _mesh_from_bm(f"{name}_Cabin", bm_c, m_cabin, col, parent=root)

    # Warm lit cabin windows along both decks
    bm_w = bmesh.new()
    for ix in range(-6, 6):
        _add_box(bm_w, (ix * 1.25, 0, 3.8), (0.85, 6.32, 1.15))
    for ix in range(-3, 4):
        _add_box(bm_w, (ix * 1.25 + 0.5, 0, 5.7), (0.8, 5.12, 0.9))
    _mesh_from_bm(f"{name}_Windows", bm_w, m_win, col, parent=root)

    # Mast navigation light
    bm_n = bmesh.new()
    bmesh.ops.create_icosphere(bm_n, subdivisions=2, radius=0.35, matrix=Matrix.Translation((2.5, 0, 7.8)))
    _mesh_from_bm(f"{name}_NavLight", bm_n, m_nav, col, parent=root)

    # Subtle trailing V-wake strips on river surface
    bm_wk = bmesh.new()
    for sgn in (-1.0, 1.0):
        for k in range(14):
            dist = 12.0 + k * 4.5
            spread = 2.6 + k * 1.35
            w_strip = 0.75 + k * 0.16
            _add_box(bm_wk, (-dist, sgn * spread, 0.08), (3.8, w_strip, 0.05))
    _mesh_from_bm(f"{name}_Wake", bm_wk, m_wake, col, parent=root)

    return root


def build_nanpu_spiral(
    col: bpy.types.Collection | None = None,
) -> dict[str, bpy.types.Object]:
    """Build multi-level 3D helical Nanpu Bridge Puxi spiral viaduct & central green park (Shot 25).

    Center of spiral sits right at (0, 0, Z) so overhead cameras align cleanly to NDC (0.5, 0.5)
    for the Wheel (24) -> Spiral (25) -> Astronomy Oculus (26) triple Match Cut!
    Returns dict with 'root' and analytic centerline helper info for placing traffic streams.
    """
    col = col or ensure_collection("NanpuBridge")
    root = bpy.data.objects.new("NanpuSpiral_Root", None)
    link_obj(root, col)

    m_asphalt = mat_matte("#2C3B4F", roughness=0.64, name="Mat_NanpuAsphalt")
    m_rail = mat_emissive("#E8B978", strength=1.4, base_hex="#8E7B64", roughness=0.45, name="Mat_NanpuGuardrail")
    m_pillar = mat_matte("#314257", roughness=0.80, name="Mat_NanpuPillar")
    m_park = mat_matte("#193035", roughness=0.88, name="Mat_NanpuPark")
    m_lamp = mat_emissive("#FFD288", strength=14.0, name="Mat_NanpuLamp")
    m_lane = mat_emissive("#B9D0E5", strength=1.2, base_hex="#C6D6E5", name="Mat_LaneMarking")

    # Illuminated urban night ground & central landscaped park circle
    bm_g = bmesh.new()
    bmesh.ops.create_grid(bm_g, x_segments=8, y_segments=8, size=240.0, matrix=Matrix.Translation((0, 0, -0.2)))
    _mesh_from_bm("Nanpu_Ground", bm_g, mat_matte("#142235", roughness=0.85, name="Mat_CityNightGround"), col, parent=root)

    bm_pk = bmesh.new()
    _add_cyl(bm_pk, (0, 0, 0.4), 34.0, 34.0, 0.8, segs=48)
    rng = random.Random(2525)
    for _ in range(75):
        ang = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(3.0, 30.0)
        bmesh.ops.create_icosphere(
            bm_pk, subdivisions=1, radius=rng.uniform(2.2, 4.2),
            matrix=Matrix.Translation((rr * math.cos(ang), rr * math.sin(ang), 2.5)) @ Matrix.Diagonal((1.0, 1.0, 0.65, 1.0)),
        )
    _mesh_from_bm("Nanpu_CentralPark", bm_pk, m_park, col, parent=root, smooth=True)

    def _sweep_deck(name_tag: str, pts: list[Vector], half_w: float, thickness: float = 1.6):
        bm_d = bmesh.new()
        bm_r = bmesh.new()
        bm_m = bmesh.new()
        bm_lp = bmesh.new()
        bm_pl = bmesh.new()
        prev_ring = None
        for idx, p in enumerate(pts):
            if idx < len(pts) - 1:
                tan = (pts[idx + 1] - p).normalized()
            else:
                tan = (p - pts[idx - 1]).normalized()
            side = Vector((-tan.y, tan.x, 0.0)).normalized()
            up = Vector((0.0, 0.0, 1.0))
            v_tl = bm_d.verts.new(p + side * half_w)
            v_tr = bm_d.verts.new(p - side * half_w)
            v_br = bm_d.verts.new(p - side * half_w - up * thickness)
            v_bl = bm_d.verts.new(p + side * half_w - up * thickness)
            ring = (v_tl, v_tr, v_br, v_bl)
            if prev_ring is not None:
                for k in range(4):
                    nk = (k + 1) % 4
                    bm_d.faces.new((prev_ring[k], prev_ring[nk], ring[nk], ring[k]))
                # Guardrails along both edges
                p_prev = pts[idx - 1]
                for sgn in (-1.0, 1.0):
                    a = p_prev + side * (sgn * (half_w - 0.3)) + up * 0.55
                    b = p + side * (sgn * (half_w - 0.3)) + up * 0.55
                    mid = (a + b) * 0.5
                    seg = b - a
                    mat_g = Matrix.Translation(mid) @ seg.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((0.45, 0.9, seg.length * 1.04, 1.0))
                    bmesh.ops.create_cube(bm_r, size=1.0, matrix=mat_g)
                # Subtle dashed center lane line
                if idx % 2 == 0:
                    mid = (p_prev + p) * 0.5 + up * 0.08
                    seg = p - p_prev
                    mat_l = Matrix.Translation(mid) @ seg.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((0.25, 0.06, seg.length * 0.65, 1.0))
                    bmesh.ops.create_cube(bm_m, size=1.0, matrix=mat_l)
            prev_ring = ring

            # Support columns & warm viaduct streetlights every 8 segments
            if idx % 8 == 0 and p.z > 2.0:
                _add_cyl(bm_pl, (p.x, p.y, (p.z - thickness) * 0.5), 1.3, 1.1, p.z - thickness, segs=10)
            if idx % 6 == 0:
                lp_pos = p + side * (half_w - 0.4) + up * 4.5
                bmesh.ops.create_icosphere(bm_lp, subdivisions=1, radius=0.45, matrix=Matrix.Translation(lp_pos))

        bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
        _mesh_from_bm(f"Nanpu_{name_tag}_Deck", bm_d, m_asphalt, col, parent=root)
        _mesh_from_bm(f"Nanpu_{name_tag}_Rail", bm_r, m_rail, col, parent=root)
        _mesh_from_bm(f"Nanpu_{name_tag}_Lane", bm_m, m_lane, col, parent=root)
        _mesh_from_bm(f"Nanpu_{name_tag}_Pillars", bm_pl, m_pillar, col, parent=root)
        _mesh_from_bm(f"Nanpu_{name_tag}_Lamps", bm_lp, m_lamp, col, parent=root, smooth=True)

    # Helical spiral 1 (ascending counter-clockwise 2.15 turns, R = 42m -> 52m, Z = 2m -> 34m, then exiting +X toward river!)
    helix_pts: list[Vector] = []
    n_h = 150
    for i in range(n_h + 1):
        u = i / n_h
        if u <= 0.84:
            v = u / 0.84
            ang = v * (2.0 * math.pi * 1.95) - math.pi * 0.35
            rad = 42.0 + 10.5 * v
            z = 2.0 + 30.0 * v
            helix_pts.append(Vector((rad * math.cos(ang), rad * math.sin(ang), z)))
        else:
            # Smooth tangent exit straight toward +X river bridge span
            p_last = helix_pts[-1]
            tan = (helix_pts[-1] - helix_pts[-2]).normalized()
            step = (u - 0.84) / 0.16 * 120.0
            helix_pts.append(p_last + Vector((tan.x, tan.y, 0.0)).normalized() * step + Vector((0, 0, step * 0.04)))
    _sweep_deck("MainHelix", helix_pts, half_w=5.8)

    # Outer secondary ring ramp (clockwise descending, R = 64m, Z = 24m -> 4m)
    outer_pts: list[Vector] = []
    for i in range(96):
        v = i / 95.0
        ang = -v * (2.0 * math.pi * 1.25) + math.pi * 0.4
        rad = 64.0 + 4.0 * math.sin(v * math.pi)
        z = 24.0 - 19.0 * v
        outer_pts.append(Vector((rad * math.cos(ang), rad * math.sin(ang), z)))
    _sweep_deck("OuterHelix", outer_pts, half_w=4.6)

    # Ground radial approach avenue sweeping out toward river
    ave_pts = [Vector((-140.0 + i * 7.5, -52.0, 0.3)) for i in range(40)]
    _sweep_deck("GroundAve", ave_pts, half_w=6.5, thickness=0.5)

    return {"root": root, "main_helix": helix_pts, "outer_helix": outer_pts}


def build_astronomy_museum(
    col: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Build Shanghai Astronomy Museum's sweeping cantilevered silver oculus roof (Shot 26).

    Oculus hole centered at (0, 0, 14.5m) with radius 9.2m, anchored to a bold sweeping sculptural
    cantilever wing and curved glass museum curtain wall below (never a floating detached ring!).
    """
    col = col or ensure_collection("AstronomyMuseum")
    root = bpy.data.objects.new("AstronomyMuseum_Root", None)
    link_obj(root, col)

    m_silver = mat_painted_metal("#DCE4EC", roughness=0.22, metallic=0.78, name="Mat_MuseumSilverCladding")
    m_soffit = mat_painted_metal("#96A7BA", roughness=0.35, metallic=0.55, name="Mat_MuseumSoffit")
    m_rim_glow = mat_emissive("#E8F2FF", strength=2.4, base_hex="#DCE9F7", roughness=0.18, name="Mat_OculusRimGlow")
    m_glass = mat_painted_metal("#18304B", roughness=0.06, metallic=0.45, name="Mat_MuseumCurvedGlass")

    # 1. Thick streamlined cantilevered roof shell with a crisp circular oculus cutout at (0, 0, 14.5)
    # Constructed via polar rings extending asymmetrically from inner oculus R=9.2m out to a sweeping
    # teardrop/ribbon cantilever (R_out = 16m on front-right, stretching out to 44m on back-left wing!)
    bm_roof = bmesh.new()
    n_ang = 72
    r_in = 9.2
    z_bot = 13.4
    z_top = 15.8

    in_bot, in_top, out_bot, out_top = [], [], [], []
    for i in range(n_ang):
        th = 2.0 * math.pi * i / n_ang
        ct, st = math.cos(th), math.sin(th)
        # Asymmetric sweeping architectural ribbon overhang (inspired by Thomas Wong's orbital curves!)
        wing_extend = 1.0 + 0.85 * (0.5 + 0.5 * math.cos(th - math.radians(215.0))) ** 2.0
        r_out = 15.8 * wing_extend
        # Slight upward sculptural swoop along cantilever edge
        z_edge = z_bot + 1.8 * math.sin(th - 0.6)
        in_bot.append(bm_roof.verts.new((r_in * ct, r_in * st, z_bot)))
        in_top.append(bm_roof.verts.new((r_in * ct, r_in * st, z_top)))
        out_bot.append(bm_roof.verts.new((r_out * ct, r_out * st, z_edge)))
        out_top.append(bm_roof.verts.new((r_out * ct, r_out * st, z_edge + 2.2)))

    for i in range(n_ang):
        ni = (i + 1) % n_ang
        # Inner bevel wall of oculus
        bm_roof.faces.new((in_bot[i], in_top[i], in_top[ni], in_bot[ni]))
        # Soffit underside
        bm_roof.faces.new((in_bot[i], in_bot[ni], out_bot[ni], out_bot[i]))
        # Top roof shell
        bm_roof.faces.new((in_top[i], out_top[i], out_top[ni], in_top[ni]))
        # Outer curved fascia edge
        bm_roof.faces.new((out_bot[i], out_bot[ni], out_top[ni], out_top[i]))
    bmesh.ops.recalc_face_normals(bm_roof, faces=bm_roof.faces)
    _mesh_from_bm("Museum_CantileverRoof", bm_roof, m_silver, col, parent=root, smooth=True)

    # Subtle recessed architectural cove-light ring hugging the inner oculus bevel
    bm_rim = bmesh.new()
    for i in range(n_ang):
        th0 = 2.0 * math.pi * i / n_ang
        th1 = 2.0 * math.pi * ((i + 1) % n_ang) / n_ang
        p0 = Vector(((r_in - 0.06) * math.cos(th0), (r_in - 0.06) * math.sin(th0), z_bot + 0.25))
        p1 = Vector(((r_in - 0.06) * math.cos(th1), (r_in - 0.06) * math.sin(th1), z_bot + 0.25))
        mid = (p0 + p1) * 0.5
        seg = p1 - p0
        mat_s = Matrix.Translation(mid) @ seg.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((0.18, 0.22, seg.length * 1.05, 1.0))
        bmesh.ops.create_cube(bm_rim, size=1.0, matrix=mat_s)
    _mesh_from_bm("Museum_OculusCoveLight", bm_rim, m_rim_glow, col, parent=root, smooth=True)

    # 2. Supporting curved glass drum / gallery facade & sculptural wing pier grounding the overhang
    bm_gl = bmesh.new()
    bm_pier = bmesh.new()
    # Curved glass wall wrapping around the back-left arc (theta = 105..300 deg, R = 14.5m, Z = 0..14.5m)
    arc_steps = 32
    prev_pair = None
    for i in range(arc_steps + 1):
        th = math.radians(105.0 + i * (195.0 / arc_steps))
        x, y = 14.2 * math.cos(th), 14.2 * math.sin(th)
        v_b = bm_gl.verts.new((x, y, 0.0))
        v_t = bm_gl.verts.new((x, y, 14.8))
        if prev_pair is not None:
            bm_gl.faces.new((prev_pair[0], v_b, v_t, prev_pair[1]))
        prev_pair = (v_b, v_t)
        if i % 4 == 0:
            # Crisp vertical metallic curtain-wall mullion fin
            _add_box(bm_pier, (x, y, 7.4), (0.35, 0.65, 14.8))
    bmesh.ops.recalc_face_normals(bm_gl, faces=bm_gl.faces)
    _mesh_from_bm("Museum_CurvedGlass", bm_gl, m_glass, col, parent=root, smooth=True)
    _mesh_from_bm("Museum_Mullions", bm_pier, m_soffit, col, parent=root)

    # Dark paved architectural plaza floor below
    bm_fl = bmesh.new()
    bmesh.ops.create_grid(bm_fl, x_segments=4, y_segments=4, size=80.0)
    _mesh_from_bm("Museum_Plaza", bm_fl, mat_matte("#142233", roughness=0.45, name="Mat_MuseumPlaza"), col, parent=root)

    return root

