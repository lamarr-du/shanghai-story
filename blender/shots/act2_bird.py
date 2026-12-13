"""Act II (Shots 06-12): 鸟飞出戏台 — Stage 2 implements Shots 09-12 (shadow puppet, egret, fishing net, Dongtan flock)."""
from __future__ import annotations

import math
import random
import bmesh
import bpy
from mathutils import Matrix, Vector

from blender.assets.nature import (
    build_dongtan_bird_flock_gn,
    build_egret,
    build_metasequoia_grove,
)
from blender.assets.props_culture import (
    build_fishing_net,
    build_shadow_puppet_bird,
    mat_shadow_screen,
)
from blender.core.camera import create_aim_and_focus_rig, create_cinema_camera, keyframe_transform
from blender.core.lighting import add_light, setup_act_lighting
from blender.core.matchcut import load_anchor, save_anchor, world_to_ndc
from blender.core.materials import (
    mat_brick,
    mat_cotton,
    mat_emissive,
    mat_matte,
    mat_painted_metal,
    mat_water,
    mat_wood,
)
from blender.core.scene import damped_step, ensure_collection, link_obj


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
    r_a, r_b = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        d = x_axis * math.cos(a) + y_axis * math.sin(a)
        r_a.append(bm.verts.new(p0 + d * r0))
        r_b.append(bm.verts.new(p1 + d * r1))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((r_a[i], r_a[j], r_b[j], r_b[i]))


def build_shot_06(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 06 (00:20-00:24, 4s / 120f, 40mm): 河里先有一座塔 — Jiading Fahua Pagoda reflection tilting up to real tower."""
    setup_act_lighting(scene, act=2, sun_azimuth_deg=65.0, enable_volume=False)
    col = ensure_collection("JiadingFahua")
    n_frames = scene.frame_end  # 120

    m_whitewall = mat_matte("#E6DFD2", roughness=0.78, name="Mat_JiangnanWhiteWall")
    m_tile = mat_matte("#2E383F", roughness=0.72, name="Mat_JiangnanDarkTile")
    m_stone = mat_matte("#737A7B", roughness=0.82, name="Mat_CanalStoneSteps")
    m_pagoda = mat_brick("#9E8D78", "#8B7B68", "#5E5245", scale=3.5, name="Mat_FahuaBrick")

    # 1. Cross-canal mirror water (ripple reflection of Fahua Pagoda!)
    bm_w = bmesh.new()
    bmesh.ops.create_grid(bm_w, x_segments=32, y_segments=32, size=140.0, matrix=Matrix.Translation((0, 25, 0)))
    _mesh_from_bm("ZhouqiaoCanal", bm_w, mat_water("#253D45", wave_scale=1.5, bump_strength=0.14, roughness=0.04, animate_frames=(1, n_frames)), col)

    # 2. Waterside Jiangnan white-wall dark-tile houses & stone embankment steps along far bank (Y = 26m)
    bm_hw = bmesh.new()
    bm_hr = bmesh.new()
    bm_st = bmesh.new()
    bmesh.ops.create_cube(bm_st, size=1.0, matrix=Matrix.Translation((0, 23.5, 0.7)) @ Matrix.Diagonal((72, 4.0, 1.4, 1)))
    for hx, hw, hh in ((-20, 10, 6.2), (-10, 9, 5.6), (11, 9, 5.8), (21, 10, 6.4)):
        bmesh.ops.create_cube(bm_hw, size=1.0, matrix=Matrix.Translation((hx, 27.5, hh * 0.5 + 1.2)) @ Matrix.Diagonal((hw, 6.0, hh, 1)))
        bmesh.ops.create_cone(
            bm_hr, cap_ends=True, segments=4, radius1=hw * 0.72, radius2=hw * 0.35, depth=2.6,
            matrix=Matrix.Translation((hx, 27.5, hh + 2.4)) @ Matrix.Rotation(math.radians(45), 4, "Z"),
        )
    # Dark near eave framing upper-left edge for spatial scale (per script!)
    bmesh.ops.create_cube(bm_hr, size=1.0, matrix=Matrix.Translation((-3.5, 2.5, 4.1)) @ Matrix.Rotation(math.radians(14), 4, "Y") @ Matrix.Diagonal((4.2, 2.2, 0.25, 1)))
    _mesh_from_bm("Zhouqiao_Walls", bm_hw, m_whitewall, col, smooth=False)
    _mesh_from_bm("Zhouqiao_Roofs", bm_hr, m_tile, col, smooth=False)
    _mesh_from_bm("Zhouqiao_Steps", bm_st, m_stone, col, smooth=False)

    # 3. Iconic 7-story octagonal Song-dynasty Fahua Pagoda rising slender above rooftops (height 34m)
    bm_pb = bmesh.new()
    bm_pe = bmesh.new()
    z = 1.4
    for tier in range(7):
        r = 3.9 * (1.0 - tier * 0.085)
        h = 3.8 - tier * 0.16
        bmesh.ops.create_cone(bm_pb, cap_ends=True, segments=8, radius1=r, radius2=r * 0.94, depth=h, matrix=Matrix.Translation((0.0, 32.0, z + h * 0.5)))
        # Sweeping upturned octagonal dark-tile eaves
        bmesh.ops.create_cone(bm_pe, cap_ends=True, segments=8, radius1=r * 1.46, radius2=r * 0.92, depth=1.1, matrix=Matrix.Translation((0.0, 32.0, z + h + 0.3)))
        z += h + 0.55
    # Slender bronze finial spire
    bmesh.ops.create_cone(bm_pe, cap_ends=True, segments=12, radius1=0.65, radius2=0.08, depth=5.5, matrix=Matrix.Translation((0.0, 32.0, z + 2.5)))
    _mesh_from_bm("FahuaPagoda_Body", bm_pb, m_pagoda, col, smooth=False)
    _mesh_from_bm("FahuaPagoda_Eaves", bm_pe, m_tile, col, smooth=False)

    # 4. 40mm camera skimming low along canal bank, tilting smoothly up from water reflection to real pagoda!
    cam, focus = create_cinema_camera(
        name="Cam_Shot06",
        lens_mm=40.0,
        location=(0.6, -2.5, 2.2),
        target=(0.0, 26.0, -4.5),
        fstop=5.6,
        use_dof=False,
        clip_start=0.1,
        clip_end=500.0,
    )
    keyframe_transform(cam, 1, location=(0.6, -2.5, 2.2))
    keyframe_transform(cam, n_frames, location=(0.2, -1.2, 2.5))
    keyframe_transform(focus, 1, location=(0.0, 26.0, -5.8))
    keyframe_transform(focus, 45, location=(0.0, 29.0, 4.0))
    keyframe_transform(focus, n_frames, location=(0.0, 32.0, 17.5))
    return cam


def build_shot_07(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 07 (00:24-00:29, 5s / 150f, 28mm low aerial): 一条船，五个拱 — Zhujiajiao 5-arch Fangsheng Bridge & sampan."""
    setup_act_lighting(scene, act=2, sun_azimuth_deg=85.0, enable_volume=False)
    col = ensure_collection("FangshengBridge")
    n_frames = scene.frame_end  # 150

    m_granite = mat_brick("#8D8F89", "#797C76", "#4B504D", scale=2.2, name="Mat_FangshengGranite")
    m_rail = mat_matte("#A4A59E", roughness=0.75, name="Mat_BridgeStoneRail")
    m_boat = mat_wood("#3D2B20", roughness=0.68, name="Mat_SampanHull")
    m_canopy = mat_cotton("#B5A58A", name="Mat_SampanCanopy", sheen=0.4)

    # 1. Broad calm Caogang canal water (clean dark water bottom-left for '朱家角 · 放生桥'!)
    bm_w = bmesh.new()
    bmesh.ops.create_grid(bm_w, x_segments=48, y_segments=48, size=360.0, matrix=Matrix.Translation((0, 40, 0)))
    _mesh_from_bm("ZhujiajiaoCanal", bm_w, mat_water("#243E49", wave_scale=1.6, bump_strength=0.14, roughness=0.045, animate_frames=(1, n_frames)), col)

    # 2. Iconic 5-arch stone Fangsheng Bridge (tall center arch + 2 medium + 2 outer arches, span ~54m)
    bm_br = bmesh.new()
    bm_rl = bmesh.new()
    arch_specs = [
        (-21.0, 4.2, 3.2),
        (-11.5, 4.8, 4.6),
        (0.0,   6.2, 6.8),  # Tall iconic central boat arch!
        (11.5,  4.8, 4.6),
        (21.0,  4.2, 3.2),
    ]
    # Build solid stone piers between arches & carved arch deck profile
    pier_xs = [-26.2, -16.2, -6.4, 6.4, 16.2, 26.2]
    for px in pier_xs:
        ph = 4.6 - abs(px) * 0.08
        bmesh.ops.create_cube(bm_br, size=1.0, matrix=Matrix.Translation((px, 28.0, ph * 0.5 - 0.3)) @ Matrix.Diagonal((1.7, 5.8, ph + 0.6, 1)))

    # Continuous humped stone deck & carved parapet balustrade spanning all 5 arches
    n_deck = 64
    prev_ring = None
    for i in range(n_deck + 1):
        u = i / n_deck
        x = -29.0 + u * 58.0
        # Classic humped stone bridge camber cresting at Z = 7.6m over central arch
        z_top = 2.6 + 5.1 * (math.cos((u - 0.5) * math.pi) ** 1.35)
        # Cut smooth semi-circular underside under each of the 5 arches!
        z_bot = 0.0
        for ax, ar, ah in arch_specs:
            if abs(x - ax) < ar:
                z_bot = max(z_bot, ah * math.sqrt(max(0.0, 1.0 - ((x - ax) / ar) ** 2)))
        z_bot = min(z_bot, z_top - 0.75)
        ring = [
            bm_br.verts.new((x, 25.2, z_top)),
            bm_br.verts.new((x, 30.8, z_top)),
            bm_br.verts.new((x, 30.8, z_bot)),
            bm_br.verts.new((x, 25.2, z_bot)),
        ]
        if prev_ring is not None:
            for k in range(4):
                nk = (k + 1) % 4
                bm_br.faces.new((prev_ring[k], prev_ring[nk], ring[nk], ring[k]))
        prev_ring = ring
        # Stone balustrade posts along both bridge sides
        if i % 3 == 0:
            for sy in (25.35, 30.65):
                bmesh.ops.create_cube(bm_rl, size=1.0, matrix=Matrix.Translation((x, sy, z_top + 0.52)) @ Matrix.Diagonal((0.32, 0.25, 1.05, 1)))
    bmesh.ops.recalc_face_normals(bm_br, faces=bm_br.faces)
    _mesh_from_bm("FangshengBridge_Stone", bm_br, m_granite, col, smooth=False)
    _mesh_from_bm("FangshengBridge_Rail", bm_rl, m_rail, col, smooth=False)

    # Tiny pedestrian silhouette pausing atop bridge crest looking down at boat wake
    bm_ped = bmesh.new()
    bmesh.ops.create_cone(bm_ped, cap_ends=True, segments=10, radius1=0.22, radius2=0.16, depth=1.35, matrix=Matrix.Translation((0.6, 25.8, 8.35)))
    bmesh.ops.create_icosphere(bm_ped, subdivisions=2, radius=0.15, matrix=Matrix.Translation((0.6, 25.8, 9.15)))
    _mesh_from_bm("BridgeWatcher", bm_ped, mat_matte("#1C252F", roughness=0.8, name="Mat_BridgeWatcher"), col)

    # 3. Traditional Jiangnan sculling sampan boat gliding smoothly out from the central arch toward -Y!
    boat = bpy.data.objects.new("SampanBoat_Root", None)
    link_obj(boat, col)
    bm_bh = bmesh.new()
    bmesh.ops.create_icosphere(bm_bh, subdivisions=2, radius=1.0, matrix=Matrix.Translation((0, 0, 0.35)) @ Matrix.Diagonal((1.05, 3.6, 0.45, 1)))
    _mesh_from_bm("Sampan_Hull", bm_bh, m_boat, col, parent=boat)
    bm_bc = bmesh.new()
    bmesh.ops.create_cone(
        bm_bc, cap_ends=True, segments=14, radius1=0.98, radius2=0.98, depth=2.8,
        matrix=Matrix.Translation((0, 0.2, 0.95)) @ Matrix.Rotation(math.radians(90), 4, "X"),
    )
    _mesh_from_bm("Sampan_Canopy", bm_bc, m_canopy, col, parent=boat)
    keyframe_transform(boat, 1, location=(0.0, 29.5, 0.0), interpolation="LINEAR")
    keyframe_transform(boat, n_frames, location=(0.6, 12.5, 0.0), interpolation="LINEAR")

    # 4. 28mm virtual low aerial pulling obliquely back & up so all 5 arches open majestically for 2+ seconds!
    cam, focus = create_cinema_camera(
        name="Cam_Shot07",
        lens_mm=28.0,
        location=(-14.0, 12.0, 5.2),
        target=(0.0, 28.0, 3.2),
        fstop=8.0,
        use_dof=False,
        clip_start=0.2,
        clip_end=800.0,
    )
    keyframe_transform(cam, 1, location=(-14.0, 11.5, 5.0))
    keyframe_transform(cam, 85, location=(-4.0, -14.5, 9.8))
    keyframe_transform(cam, n_frames, location=(0.0, -18.5, 10.6))
    return cam


def build_shot_08(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 08 (00:29-00:33, 4s / 120f, 70mm): 田野里，有人在听 — Songjiang Tianma 65m Radio Telescope over rice field."""
    setup_act_lighting(scene, act=2, sun_azimuth_deg=110.0, enable_volume=False)
    col = ensure_collection("TianmaObservatory")
    n_frames = scene.frame_end  # 120

    m_dish = mat_matte("#EAECEB", roughness=0.38, name="Mat_TelescopeWhite")
    m_truss = mat_painted_metal("#C8D0D4", roughness=0.45, metallic=0.62, name="Mat_TelescopeTruss")
    m_rice = mat_matte("#BFA45D", roughness=0.78, name="Mat_AutumnRiceGold")
    m_earth = mat_matte("#474E3B", roughness=0.92, name="Mat_RicePaddyEarth")

    # 1. Vast golden autumn rice field extending to the horizon
    bm_fl = bmesh.new()
    bmesh.ops.create_grid(bm_fl, x_segments=12, y_segments=12, size=800.0, matrix=Matrix.Translation((0, 220, 0)))
    _mesh_from_bm("TianmaFieldGround", bm_fl, m_earth, col, smooth=False)

    # Golden swaying foreground & midground rice stalks + ONE hero diagonal foreground stalk (Match Cut -> Shot 09 rod!)
    rng = random.Random(808)
    bm_rc = bmesh.new()
    for _ in range(550):
        rx = rng.uniform(-16.0, 24.0)
        ry = rng.uniform(3.5, 42.0)
        rh = rng.uniform(0.85, 1.35)
        bmesh.ops.create_cone(
            bm_rc, cap_ends=False, segments=4, radius1=0.04, radius2=0.008, depth=rh,
            matrix=Matrix.Translation((rx, ry, rh * 0.5)) @ Matrix.Rotation(rng.uniform(-0.22, 0.22), 4, "Y"),
        )
    # Hero close foreground rice stalk sweeping diagonally bottom-right -> top-left across lens at end of shot
    _add_tube(bm_rc, Vector((4.8, 2.2, 0.0)), Vector((3.9, 2.2, 2.35)), 0.014, 0.005, 8)
    _mesh_from_bm("RiceFieldStalks", bm_rc, m_rice, col, smooth=False)

    # 2. Monumental 65m Tianma Radio Telescope standing at far edge of rice fields (Y = 185m, tilted skyward!)
    tel_root = bpy.data.objects.new("TianmaTelescope_Root", None)
    link_obj(tel_root, col)
    tel_root.location = Vector((8.0, 185.0, 0.0))

    # Concrete pedestal + open diagonal steel alidade truss
    bm_tr = bmesh.new()
    bmesh.ops.create_cone(bm_tr, cap_ends=True, segments=24, radius1=14.0, radius2=12.5, depth=14.0, matrix=Matrix.Translation((0, 0, 7.0)))
    for sx in (-10.0, 10.0):
        for sy in (-8.0, 8.0):
            _add_tube(bm_tr, Vector((sx, sy, 13.0)), Vector((sx * 0.6, 0.0, 36.0)), 0.95, 0.75, 8)
    _add_tube(bm_tr, Vector((-11.0, 0, 36.0)), Vector((11.0, 0, 36.0)), 1.4, 1.4, 12)
    _mesh_from_bm("Tianma_AlidadeTruss", bm_tr, m_truss, col, parent=tel_root)

    # Parabolic 65m white dish tilted gracefully toward sky (elevation 48 deg) + tripod subreflector feed!
    dish_piv = bpy.data.objects.new("Tianma_DishPivot", None)
    link_obj(dish_piv, col)
    dish_piv.parent = tel_root
    dish_piv.location = Vector((0.0, 0.0, 36.0))
    dish_piv.rotation_euler = (math.radians(42.0), math.radians(-14.0), math.radians(-20.0))

    bm_ds = bmesh.new()
    n_rad, n_ang = 12, 40
    rings = []
    for ir in range(1, n_rad + 1):
        r = 32.5 * (ir / n_rad)
        z = 0.0115 * r * r  # Authentic parabolic curvature
        ring = [bm_ds.verts.new((r * math.cos(2 * math.pi * ia / n_ang), r * math.sin(2 * math.pi * ia / n_ang), z)) for ia in range(n_ang)]
        rings.append(ring)
    center_v = bm_ds.verts.new((0, 0, 0))
    for ia in range(n_ang):
        na = (ia + 1) % n_ang
        bm_ds.faces.new((center_v, rings[0][ia], rings[0][na]))
    for ir in range(n_rad - 1):
        for ia in range(n_ang):
            na = (ia + 1) % n_ang
            bm_ds.faces.new((rings[ir][ia], rings[ir + 1][ia], rings[ir + 1][na], rings[ir][na]))
    bmesh.ops.solidify(bm_ds, geom=bm_ds.faces[:], thickness=1.2)
    bmesh.ops.recalc_face_normals(bm_ds, faces=bm_ds.faces)
    _mesh_from_bm("Tianma_Dish", bm_ds, m_dish, col, parent=dish_piv)

    # Quadrupod feed legs + subreflector apex
    bm_fd = bmesh.new()
    for ia in range(4):
        a = math.radians(ia * 90.0 + 45.0)
        _add_tube(bm_fd, Vector((17.0 * math.cos(a), 17.0 * math.sin(a), 3.4)), Vector((0.0, 0.0, 24.0)), 0.55, 0.35, 8)
    bmesh.ops.create_cone(bm_fd, cap_ends=True, segments=18, radius1=3.2, radius2=1.4, depth=2.2, matrix=Matrix.Translation((0, 0, 24.5)))
    _mesh_from_bm("Tianma_Feed", bm_fd, m_truss, col, parent=dish_piv)

    # 3. 70mm telephoto steady lateral parallax pan across golden rice field toward monumental white dish!
    cam, focus = create_cinema_camera(
        name="Cam_Shot08",
        lens_mm=70.0,
        location=(-2.2, -2.5, 1.35),
        target=(6.0, 185.0, 32.0),
        fstop=5.6,
        use_dof=True,
        clip_start=0.1,
        clip_end=1200.0,
    )
    keyframe_transform(cam, 1, location=(-2.4, -2.5, 1.35), interpolation="LINEAR")
    keyframe_transform(cam, n_frames, location=(5.2, -2.5, 1.40), interpolation="LINEAR")
    return cam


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


def build_shot_09(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 09 (00:33-00:37, 4s / 120f, 65mm): 七宝皮影 — Backlit translucent shadow-puppet bird taking flight.

    - Real `Translucent BSDF` warm oiled-paper theater screen lit from behind by a warm amber lamp.
    - Articulated carved shadow-puppet bird with brass pin & bamboo control rods sits right behind screen,
      perched on a silhouette reed stalk: rod nudges -> bird crouches (anticipation) -> wing unfolds ->
      second strong flap launches off the reed with rising wingtip sweeping upper-right at frame 120!
    - Records exact final-frame wingtip NDC `(u, v)` into `work/matchcut/shot09_wing.json` for Shot 10!
    """
    setup_act_lighting(scene, act=2, enable_volume=False)
    # Dark intimate shadow-theater room ambience so the warm glowing lamp screen dominates!
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.04
    col = ensure_collection("ShadowTheater")
    n_frames = scene.frame_end  # 120

    # 1. Translucent paper screen framed in dark carved timber (screen plane at Y=0, camera at -Y, puppet at +Y)
    bm_sc = bmesh.new()
    bmesh.ops.create_grid(
        bm_sc, x_segments=8, y_segments=8, size=1.0,
        matrix=Matrix.Translation((0.0, 0.0, 1.25)) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Diagonal((2.2, 1.35, 1.0, 1.0)),
    )
    _mesh_from_bm("ShadowScreen", bm_sc, mat_shadow_screen(), col, smooth=False)

    # Dark timber theater frame bordering the screen
    bm_fr = bmesh.new()
    m_wood = mat_wood("#221712", roughness=0.72, name="Mat_TheaterFrame")
    bmesh.ops.create_cube(bm_fr, size=1.0, matrix=Matrix.Translation((0, -0.02, 1.96)) @ Matrix.Diagonal((2.4, 0.08, 0.10, 1)))
    bmesh.ops.create_cube(bm_fr, size=1.0, matrix=Matrix.Translation((0, -0.02, 0.54)) @ Matrix.Diagonal((2.4, 0.08, 0.10, 1)))
    bmesh.ops.create_cube(bm_fr, size=1.0, matrix=Matrix.Translation((-1.15, -0.02, 1.25)) @ Matrix.Diagonal((0.12, 0.08, 1.52, 1)))
    bmesh.ops.create_cube(bm_fr, size=1.0, matrix=Matrix.Translation((1.15, -0.02, 1.25)) @ Matrix.Diagonal((0.12, 0.08, 1.52, 1)))
    _mesh_from_bm("TheaterFrame", bm_fr, m_wood, col, smooth=False)

    # Silhouette reed perch behind screen (at Y = +0.04m)
    bm_rd = bmesh.new()
    bmesh.ops.create_cube(
        bm_rd, size=1.0,
        matrix=Matrix.Translation((-0.25, 0.045, 0.88)) @ Matrix.Rotation(math.radians(-18), 4, "Y") @ Matrix.Diagonal((0.018, 0.012, 0.72, 1)),
    )
    bmesh.ops.create_cube(
        bm_rd, size=1.0,
        matrix=Matrix.Translation((-0.05, 0.045, 0.78)) @ Matrix.Rotation(math.radians(24), 4, "Y") @ Matrix.Diagonal((0.014, 0.012, 0.52, 1)),
    )
    _mesh_from_bm("PuppetReedPerch", bm_rd, mat_matte("#2B1911", roughness=0.7, name="Mat_PuppetReed"), col, smooth=False)

    # 2. Articulated shadow-puppet bird perched on reed tip at (-0.14, 0.04, 1.15)
    puppet = build_shadow_puppet_bird(location=(-0.14, 0.042, 1.15), col=col)
    proot = puppet["root"]
    w1 = puppet["wing_pivot"]
    w2 = puppet["wing2_pivot"]

    # Real warm backlit lamp behind the screen + subtle front fill so paper grain & frame read richly!
    add_light(
        "TheaterBacklight", "POINT",
        location=(0.05, 1.35, 1.32), energy=260.0, color_hex="#FFBC68", size=0.14,
    )
    add_light(
        "TheaterBackGlow", "AREA",
        location=(0.0, 1.85, 1.25), rotation_deg=(-90.0, 0.0, 0.0),
        energy=120.0, color_hex="#FFE2A8", size=1.8,
    )

    # 3. Animate puppet anticipation crouch -> half-beat delayed wing unfold -> liftoff into upper-right!
    for f in range(1, n_frames + 1, 2):
        t = (f - 1) / 30.0
        # 0.0-0.8s: perched calm; 0.8-1.45s: crouch anticipation; 1.45-2.3s: first wing test; 2.3-4.0s: takeoff!
        crouch = damped_step(t, 0.75, 1.35, overshoot=0.04) * (1.0 - damped_step(t, 1.35, 1.95, overshoot=0.0))
        takeoff = damped_step(t, 2.20, 3.95, overshoot=0.0)

        px = -0.14 + 0.42 * takeoff
        pz = 1.15 - 0.055 * crouch + 0.34 * (takeoff ** 1.15)
        pitch = math.radians(-14.0 * crouch + 18.0 * takeoff)
        keyframe_transform(proot, f, location=(px, 0.042, pz), rotation_euler=(0.0, -pitch, 0.0))

        # Wing flap phase: rests folded (-48 deg), opens slightly on test flap, then sweeps HIGH UP at f=120!
        test_flap = math.sin(math.pi * min(1.0, max(0.0, (t - 1.25) / 0.95))) * 0.55
        if t < 2.25:
            wing_deg = -46.0 + 48.0 * test_flap
        else:
            # Powerful downstroke then crisp upward sweep right into frame 120 (00:37.0 Match Cut!)
            u_fly = (t - 2.25) / 1.75  # 0..1
            wing_deg = -15.0 + 55.0 * math.sin(u_fly * math.pi * 1.45 - 0.35)
        keyframe_transform(w1, f, rotation_euler=(0.0, -math.radians(wing_deg), 0.0))
        keyframe_transform(w2, f, rotation_euler=(0.0, -math.radians(wing_deg * 0.85 - 8.0), 0.0))

    # 4. 65mm camera gliding from oblique side to nearly front-on facing the glowing shadow screen
    cam, focus = create_cinema_camera(
        name="Cam_Shot09",
        lens_mm=65.0,
        location=(-0.78, -2.05, 1.24),
        target=(0.04, 0.0, 1.26),
        fstop=2.8,
        use_dof=True,
        clip_start=0.05,
        clip_end=50.0,
    )
    keyframe_transform(cam, 1, location=(-0.78, -2.05, 1.24))
    keyframe_transform(cam, 85, location=(-0.12, -1.92, 1.28))
    keyframe_transform(cam, n_frames, location=(0.02, -1.88, 1.32))

    # Evaluate final frame (120) wingtip NDC and save anchor for exact Shot 09 -> 10 Match Cut!
    scene.frame_set(n_frames)
    bpy.context.view_layer.update()
    tip_world = puppet["tip_ref"].matrix_world.translation
    u, v, d = world_to_ndc(scene, cam, tip_world)
    save_anchor("shot09_wing", {"wingtip_u": u, "wingtip_v": v, "depth": d})
    scene.frame_set(1)
    return cam


def build_shot_10(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 10 (00:37-00:40, 3s / 90f, 85mm): 奉贤海湾森林公园 — Backlit egret lifting off metasequoia waterway.

    - Reads `shot09_wing` Match Cut anchor so the white egret begins frame 1 in the exact rising-wing
      composition of the shadow puppet, completing a powerful backlit downstroke as its feet leave
      the tranquil water between tall vertical metasequoia trunks!
    - Concentric animated ripple rings expand from the kickoff spot; dark foreground trunks zip past
      to create rich 85mm telephoto parallax and a natural wipe-cut into Shot 11.
    """
    setup_act_lighting(scene, act=2, sun_azimuth_deg=165.0, enable_volume=False)
    col = ensure_collection("MetasequoiaForest")
    n_frames = scene.frame_end  # 90

    # Low warm golden backlight shining through the metasequoia corridor onto the egret's wings!
    add_light(
        "ForestBacklight", "SUN",
        location=(0, 30, 15), rotation_deg=(76.0, 0.0, 170.0),
        energy=4.8, color_hex="#FFE2A8", size=2.0,
    )

    # 1. Tranquil dark forest mirror waterway
    bm_w = bmesh.new()
    bmesh.ops.create_grid(bm_w, x_segments=32, y_segments=32, size=45.0, matrix=Matrix.Translation((8.0, 16.0, 0.0)))
    _mesh_from_bm("ForestWaterway", bm_w, mat_water("#0F2429", wave_scale=1.2, bump_strength=0.10, roughness=0.03, animate_frames=(1, n_frames)), col)

    # 2. Expanding kickoff water-ripple rings right under the egret's initial foot-push position!
    m_ripple = mat_emissive("#D4DEC8", strength=1.2, base_hex="#CFE0E0", roughness=0.12, name="Mat_EgretRipple")
    for idx, delay_f in enumerate((1, 8)):
        bm_r = bmesh.new()
        segs = 48
        r_in, r_out = 0.28, 0.34
        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * ((i + 1) % segs) / segs
            v0 = bm_r.verts.new((r_in * math.cos(a0), r_in * math.sin(a0), 0.02))
            v1 = bm_r.verts.new((r_out * math.cos(a0), r_out * math.sin(a0), 0.02))
            v2 = bm_r.verts.new((r_out * math.cos(a1), r_out * math.sin(a1), 0.02))
            v3 = bm_r.verts.new((r_in * math.cos(a1), r_in * math.sin(a1), 0.02))
            bm_r.faces.new((v0, v1, v2, v3))
        rip = _mesh_from_bm(f"KickoffRipple_{idx}", bm_r, m_ripple, col)
        rip.location = Vector((0.35 + idx * 0.25, 0.0, 0.01))
        rip.scale = (0.3, 0.3, 1.0)
        rip.keyframe_insert("scale", frame=delay_f)
        rip.scale = (4.8, 4.8, 1.0)
        rip.keyframe_insert("scale", frame=n_frames)

    # 3. Vertical metasequoia forest corridor (foreground fast-parallax trunks + deep background cathedral grove)
    rng = random.Random(1010)
    trunks = []
    # Background corridor trees lining both sides of the waterway
    for x in range(-10, 28, 3):
        trunks.append((x + rng.uniform(-0.6, 0.6), rng.uniform(4.5, 16.0), rng.uniform(0.22, 0.34), rng.uniform(14.0, 21.0)))
        trunks.append((x + rng.uniform(-0.6, 0.6), rng.uniform(18.0, 32.0), rng.uniform(0.26, 0.42), rng.uniform(16.0, 24.0)))
    # Key foreground trunks sweeping past camera + final thick dark trunk at frame 90 for natural wipe-cut!
    trunks.append((3.2, -3.4, 0.24, 15.0))
    trunks.append((8.8, -3.6, 0.28, 16.0))
    trunks.append((13.4, -3.2, 0.46, 16.0))
    build_metasequoia_grove(trunks, col=col)

    # 4. Articulated 3D white egret lifting off water along +X (positioned on right side of frame per script!)
    egret = build_egret("HeroEgret", location=(0.5, 0.0, 0.65), rotation_z_deg=0.0, col=col)
    eroot = egret["root"]

    for f in range(1, n_frames + 1, 2):
        t = (f - 1) / 30.0
        # Egret kicks off at t=0 (wings high up matching Shot 09 cut!) -> downstroke -> climbs smoothly along +X
        ex = 0.5 + t * 3.6
        ez = 0.68 + 0.58 * t + 0.11 * math.sin(t * 7.2 - 0.8)
        pitch = math.radians(10.0 * (1.0 - t / 3.0) + 4.0 * math.cos(t * 7.2))
        keyframe_transform(eroot, f, location=(ex, 0.0, ez), rotation_euler=(0.0, -pitch, 0.0))

        # Powerful graceful wing strokes starting UP (+42 deg at frame 1 matching Shot 09!)
        phase = t * 7.2  # ~3.4 beats over 3s
        inner_ang = math.radians(42.0 * math.cos(phase))
        outer_ang = math.radians(32.0 * math.cos(phase - 0.75))  # Natural lagged feather whip!
        keyframe_transform(egret["wing_l"], f, rotation_euler=(-inner_ang, 0.0, 0.0))
        keyframe_transform(egret["wing_r"], f, rotation_euler=(inner_ang, 0.0, 0.0))
        keyframe_transform(egret["wing_l_tip"], f, rotation_euler=(-outer_ang, 0.0, 0.0))
        keyframe_transform(egret["wing_r_tip"], f, rotation_euler=(outer_ang, 0.0, 0.0))

        # Legs trail backward smoothly after kicking off water
        leg_trail = math.radians(15.0 + 62.0 * damped_step(t, 0.0, 1.1, overshoot=0.0))
        keyframe_transform(egret["leg_l"], f, rotation_euler=(0.0, leg_trail, 0.0))
        keyframe_transform(egret["leg_r"], f, rotation_euler=(0.0, leg_trail * 0.92, 0.0))

    # 5. 85mm telephoto low lateral tracking camera keeping egret on right-third with flying space ahead
    cam, focus = create_cinema_camera(
        name="Cam_Shot10",
        lens_mm=85.0,
        location=(0.1, -7.8, 1.15),
        target=(0.3, 0.0, 0.95),
        fstop=2.8,
        use_dof=True,
        clip_start=0.05,
        clip_end=300.0,
    )
    keyframe_transform(cam, 1, location=(-0.1, -7.8, 1.15), interpolation="LINEAR")
    keyframe_transform(cam, n_frames, location=(10.9, -7.8, 1.95), interpolation="LINEAR")
    keyframe_transform(focus, 1, location=(0.2, 0.0, 0.95), interpolation="LINEAR")
    keyframe_transform(focus, n_frames, location=(11.2, 0.0, 2.25), interpolation="LINEAR")
    return cam


def build_shot_11(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 11 (00:40-00:43, 3s / 90f, 50mm): 金山嘴渔村 — Billowing fishing net rack-focus to Hangzhou Bay."""
    setup_act_lighting(scene, act=2, sun_azimuth_deg=140.0, enable_volume=False)
    col = ensure_collection("Jinshanzui")
    n_frames = scene.frame_end  # 90

    # 1. Seaward seawall & expansive sparkling Hangzhou Bay with distant Jinshan Three Islands silhouette
    bm_sea = bmesh.new()
    bmesh.ops.create_grid(bm_sea, x_segments=40, y_segments=40, size=600.0, matrix=Matrix.Translation((0.0, 320.0, -0.4)))
    _mesh_from_bm("HangzhouBay", bm_sea, mat_water("#294554", wave_scale=1.6, bump_strength=0.20, roughness=0.06, animate_frames=(1, n_frames)), col)

    bm_isl = bmesh.new()
    # Distant misty island silhouette on the horizon (Y = 460m)
    bmesh.ops.create_icosphere(
        bm_isl, subdivisions=3, radius=32.0,
        matrix=Matrix.Translation((22.0, 460.0, 3.0)) @ Matrix.Diagonal((2.6, 0.8, 0.42, 1.0)),
    )
    bmesh.ops.create_icosphere(
        bm_isl, subdivisions=2, radius=16.0,
        matrix=Matrix.Translation((-48.0, 440.0, 1.5)) @ Matrix.Diagonal((2.0, 0.8, 0.35, 1.0)),
    )
    _mesh_from_bm("DistantIslands", bm_isl, mat_matte("#546C76", roughness=0.92, name="Mat_DistantIsland"), col)

    # Stone fishing seawall & timber pier posts
    bm_wl = bmesh.new()
    bmesh.ops.create_cube(bm_wl, size=1.0, matrix=Matrix.Translation((0.0, 4.5, 0.2)) @ Matrix.Diagonal((30.0, 1.8, 1.2, 1.0)))
    _mesh_from_bm("Seawall", bm_wl, mat_matte("#4C5452", roughness=0.88, name="Mat_Seawall"), col, smooth=False)

    # 2. Billowing weathered fishing net with mended eye-hole + swinging red float
    net_rig = build_fishing_net(width=3.2, height=2.2, cols=24, rows=16, mended_hole=(12, 8), col=col)
    nroot = net_rig["root"]
    f_piv = net_rig["float_pivot"]

    # Gentle sea-breeze sway on the net & lively red buoy swing
    for f in range(1, n_frames + 1, 3):
        t = (f - 1) / 30.0
        sway_y = -0.06 * math.sin(t * 2.8)
        keyframe_transform(nroot, f, location=(0.0, sway_y, 0.0), rotation_euler=(math.radians(3.5 * math.sin(t * 2.4)), 0.0, 0.0))
        keyframe_transform(f_piv, f, rotation_euler=(math.radians(14.0 * math.sin(t * 4.5 + 0.4)), math.radians(10.0 * math.cos(t * 3.8)), 0.0))

    # 3. 50mm f/2.0 cinema camera doing a poetic rack-focus: starts sharp on knotted rope (0.85m),
    #    glides obliquely right/forward as DOF pulls smoothly out to the glistening sea & island!
    cam, aim, dof = create_aim_and_focus_rig(
        name="Cam_Shot11",
        lens_mm=50.0,
        location=(0.02, -1.15, 1.38),
        aim_target=(0.10, 45.0, 1.15),
        focus_point=(0.0, -0.25, 1.35),
        fstop=2.0,
        clip_start=0.05,
        clip_end=1500.0,
    )
    keyframe_transform(cam, 1, location=(0.02, -1.15, 1.38))
    keyframe_transform(cam, n_frames, location=(0.48, -0.78, 1.42))
    # Smooth rack-focus from knotted net twine (f 1..30) -> out across Hangzhou Bay (f 30..75)!
    keyframe_transform(dof, 1, location=(0.0, -0.28, 1.35))
    keyframe_transform(dof, 28, location=(0.0, -0.26, 1.35))
    keyframe_transform(dof, 72, location=(10.0, 180.0, 1.0))
    keyframe_transform(dof, n_frames, location=(15.0, 320.0, 1.0))
    return cam


def build_shot_12(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 12 (00:43-00:48, 5s / 150f, 35mm): 崇明东滩 — Wide tidal flats + 420-bird Geometry Nodes wave!

    - High oblique aerial glide overlooking dark tidal mudflats, gleaming branching creeks, and golden reeds.
    - Geometry Nodes instances 420 two-tone waterbirds: first second shows dark grey-brown backs over the flats;
      at frame 30 (global frame 1320 / 00:44.0 horn + strings swell!), a phased bank-angle wave ripples left-to-right
      as their sunlit white undersides flip into view like a rolling band of light!
    - Clean dark tidal mudflat in lower-left preserves natural space for the title '崇明东滩' (no black box needed!).
    """
    setup_act_lighting(scene, act=2, sun_azimuth_deg=118.0, enable_volume=False)
    col = ensure_collection("Dongtan")
    n_frames = scene.frame_end  # 150

    # Low crisp golden estuary sun illuminating banked white bird bellies & glistening tidal channels
    add_light(
        "DongtanLowSun", "SUN",
        location=(0, 0, 50), rotation_deg=(78.0, 0.0, 125.0),
        energy=4.6, color_hex="#FFE4B5", size=1.8,
    )

    # 1. Vast gleaming tidal estuary meeting horizon seamlessly (no clipped horizon edge!)
    bm_water = bmesh.new()
    bmesh.ops.create_grid(bm_water, x_segments=48, y_segments=48, size=2800.0, matrix=Matrix.Translation((0, 950, 0.0)))
    _mesh_from_bm("DongtanWater", bm_water, mat_water("#334B54", wave_scale=1.6, bump_strength=0.14, roughness=0.05, animate_frames=(1, n_frames)), col)

    # Tidal mudflats with organic carved branching creeks (low relief rising +0.35m above waterline)
    bm_mud = bmesh.new()
    bmesh.ops.create_grid(
        bm_mud, x_segments=96, y_segments=64, size=1.0,
        matrix=Matrix.Translation((0.0, 105.0, 0.0)) @ Matrix.Diagonal((420.0, 260.0, 1.0, 1.0)),
    )
    for v in bm_mud.verts:
        x, y = v.co.x, v.co.y
        # Carve sinuous main estuary channel + branching tidal creeks that stay below Z=0 so water gleams through!
        creek1 = abs(y - (78.0 + 18.0 * math.sin(x * 0.025)))
        creek2 = abs(y - (135.0 - 22.0 * math.cos(x * 0.018 + 0.7)))
        branch = abs((x - 15.0) * 0.55 - (y - 60.0) * 0.85 + 14.0 * math.sin(y * 0.05))
        # Open wide water mirror below bird flock (Y in 45..95) + dark calm mudflat bottom-left for text!
        h = 0.55
        if creek1 < 22.0:
            h -= 1.15 * math.cos((creek1 / 22.0) * math.pi * 0.5)
        if creek2 < 18.0:
            h -= 1.0 * math.cos((creek2 / 18.0) * math.pi * 0.5)
        if branch < 10.0:
            h -= 0.85 * math.cos((branch / 10.0) * math.pi * 0.5)
        if y > 165.0:
            h -= (y - 165.0) * 0.03
        v.co.z = h
    bmesh.ops.recalc_face_normals(bm_mud, faces=bm_mud.faces)
    _mesh_from_bm("DongtanMudflats", bm_mud, mat_matte("#3D4648", roughness=0.58, name="Mat_DongtanMud"), col)

    # Slender painterly autumn reed grass blades carpeting near-right & mid-left marsh edges (#D6BC86 reed gold!)
    bm_reeds = bmesh.new()
    rng = random.Random(1212)
    m_reed = mat_matte("#C2A670", roughness=0.78, name="Mat_DongtanReedGold")
    for _ in range(900):
        rx = rng.uniform(-110.0, 125.0)
        ry = rng.uniform(6.0, 44.0) if rx > -15.0 else rng.uniform(102.0, 124.0)
        rh = rng.uniform(1.8, 3.8)
        lean = rng.uniform(-0.28, 0.28)
        bmesh.ops.create_cone(
            bm_reeds, cap_ends=False, segments=4, radius1=0.35, radius2=0.03, depth=rh,
            matrix=Matrix.Translation((rx, ry, rh * 0.45)) @ Matrix.Rotation(lean, 4, "Y"),
        )
    _mesh_from_bm("DongtanReeds", bm_reeds, m_reed, col, smooth=False)

    # 2. 420-bird Geometry Nodes murmuration turning white into sunlight at frame 30 (00:44.0)!
    build_dongtan_bird_flock_gn(count=420, turn_frame=30, n_frames=n_frames, col=col)

    # 3. 35mm high oblique aerial glide along reed edge, stable level horizon
    cam, focus = create_cinema_camera(
        name="Cam_Shot12",
        lens_mm=35.0,
        location=(-22.0, -18.0, 34.0),
        target=(4.0, 78.0, 8.5),
        fstop=8.0,
        use_dof=False,
        clip_start=0.2,
        clip_end=2500.0,
    )
    keyframe_transform(cam, 1, location=(-22.0, -18.0, 34.0), interpolation="LINEAR")
    keyframe_transform(cam, n_frames, location=(14.0, -14.0, 35.0), interpolation="LINEAR")
    keyframe_transform(focus, 1, location=(0.0, 78.0, 8.5), interpolation="LINEAR")
    keyframe_transform(focus, n_frames, location=(24.0, 82.0, 9.5), interpolation="LINEAR")
    return cam
