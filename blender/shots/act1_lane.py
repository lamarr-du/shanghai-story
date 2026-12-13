"""Act I (Shots 01-05): 借个道 — Bell opening, Hongkou lane, Shengjian pan, Wukang Mansion, Yuyuan coffee."""
from __future__ import annotations

import math
import random
import bmesh
import bpy
from mathutils import Matrix, Vector

from blender.assets.bike_rider import WHEEL_RADIUS, build_commuter_bike, build_sleeve_and_hand
from blender.core.camera import create_aim_and_focus_rig, create_cinema_camera, keyframe_transform
from blender.core.lighting import add_light, setup_act_lighting
from blender.core.materials import (
    hex_to_linear,
    mat_brick,
    mat_cotton,
    mat_emissive,
    mat_glass,
    mat_matte,
    mat_painted_metal,
    mat_water,
    mat_wood,
)
from blender.core.scene import damped_step, ensure_collection, link_obj
from .act6_loop import build_bell_bund_scene


def _mesh_from_bm(name: str, bm: bmesh.types.BMesh, mat, col, parent=None, smooth: bool = True) -> bpy.types.Object:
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


def _add_tube(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, r0: float, r1: float | None = None, segs: int = 12) -> None:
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
    bm.faces.new(list(reversed(r_a)))
    bm.faces.new(r_b)


def build_shot_01(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 01 (00:00-00:03, 3s): Palm-sized Bund reflected in the curved silver bell, grey sleeve wipe."""
    return build_bell_bund_scene(scene, is_opening_shot01=True)


def build_shot_02(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 02 (00:03-00:08, 5s / 150f, 28mm): 借过，借过 — Hongkou lane, bamboo pole lifts white cotton shirt.

    - Same grey sleeve withdraws at frame 1..15 revealing dark-green handlebar & gleaming silver bell.
    - Crisp white cotton shirt (#F3EBDD) hanging on a bamboo pole blocks the cool blue-grey brick lane (#526360).
    - Bell ring #1 (t=0.0s): pole nudges; bell ring #2 (t=0.5s): upstairs hand lifts pole & shirt high overhead,
      revealing shikumen stone door, sunlit lane, and morning sky; bike rolls smoothly underneath!
    - Clean dark brick shadow in bottom-left reserved naturally for '中国　上海'.
    """
    setup_act_lighting(scene, act=1, sun_azimuth_deg=28.0, enable_volume=False)
    col = ensure_collection("HongkouLane")
    n_frames = scene.frame_end  # 150

    m_brick = mat_brick("#526360", "#435350", "#293533", scale=4.2, name="Mat_HongkouBrick")
    m_stone = mat_matte("#868A85", roughness=0.78, name="Mat_LaneStoneArch")
    m_pave = mat_matte("#3A4645", roughness=0.74, name="Mat_LaneSlate")
    m_wood = mat_wood("#4B3427", roughness=0.65, name="Mat_LaneShutter")
    m_bamboo = mat_wood("#9C8A5B", roughness=0.45, name="Mat_BambooPole")
    m_shirt = mat_cotton("#F3EBDD", name="Mat_WhiteCottonShirt", sheen=0.75)

    # 1. Narrow Shikumen lane walls (width 3.6m, length 28m) + dark stone paving
    bm_fl = bmesh.new()
    bmesh.ops.create_grid(bm_fl, x_segments=6, y_segments=12, size=1.0, matrix=Matrix.Translation((0, 12, 0)) @ Matrix.Diagonal((4.2, 32.0, 1, 1)))
    _mesh_from_bm("Lane_Floor", bm_fl, m_pave, col, smooth=False)

    bm_w = bmesh.new()
    bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((-2.0, 12, 4.2)) @ Matrix.Diagonal((0.4, 30, 8.4, 1)))
    bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((2.0, 12, 4.2)) @ Matrix.Diagonal((0.4, 30, 8.4, 1)))
    _mesh_from_bm("Lane_Walls", bm_w, m_brick, col, smooth=False)
    # Bright morning sky light spilling down the lane exit so the alley opens into luminous daylight!
    add_light("LaneMorningSky", "AREA", location=(0.0, 22.0, 8.0), rotation_deg=(48.0, 0.0, 180.0), energy=650.0, color_hex="#EBF4F6", size=6.0)

    # Shikumen stone door arches, wooden balconies & upstairs windows along both walls
    bm_st = bmesh.new()
    bm_wd = bmesh.new()
    for y_door in (4.5, 10.5, 16.5):
        for sx in (-1.75, 1.75):
            bmesh.ops.create_cube(bm_st, size=1.0, matrix=Matrix.Translation((sx, y_door, 2.45)) @ Matrix.Diagonal((0.18, 1.8, 0.35, 1)))
            bmesh.ops.create_cube(bm_wd, size=1.0, matrix=Matrix.Translation((sx, y_door, 1.2)) @ Matrix.Diagonal((0.12, 1.35, 2.3, 1)))
            # Upstairs timber balcony & shutter window
            bmesh.ops.create_cube(bm_wd, size=1.0, matrix=Matrix.Translation((sx * 0.92, y_door, 3.85)) @ Matrix.Diagonal((0.45, 2.2, 0.14, 1)))
            bmesh.ops.create_cube(bm_wd, size=1.0, matrix=Matrix.Translation((sx, y_door, 4.9)) @ Matrix.Diagonal((0.12, 1.2, 1.4, 1)))
    _mesh_from_bm("Lane_StoneArches", bm_st, m_stone, col, smooth=False)
    _mesh_from_bm("Lane_WoodDoors", bm_wd, m_wood, col, smooth=False)

    # 2. Bamboo drying pole pivoted at right upstairs balcony (X = +1.85, Y = 3.2, Z = 2.65) carrying a crisp white cotton shirt!
    pole_pivot = bpy.data.objects.new("BambooPole_Pivot", None)
    link_obj(pole_pivot, col)
    pole_pivot.location = Vector((1.85, 3.2, 2.65))

    bm_bp = bmesh.new()
    _add_tube(bm_bp, Vector((0.15, 0, 0)), Vector((-3.6, 0, -0.35)), 0.024, 0.017, 12)
    _mesh_from_bm("BambooPole", bm_bp, m_bamboo, col, parent=pole_pivot)

    # Draped white cotton shirt hanging from pole at local X = -1.85m (centered right in front of the lane!)
    shirt_pivot = bpy.data.objects.new("WhiteShirt_Pivot", None)
    link_obj(shirt_pivot, col)
    shirt_pivot.parent = pole_pivot
    shirt_pivot.location = Vector((-1.85, 0.0, -0.18))

    bm_sh = bmesh.new()
    # Sculpted hanging shirt body with gentle vertical fabric folds & open draped sleeves
    bmesh.ops.create_grid(
        bm_sh, x_segments=16, y_segments=14, size=1.0,
        matrix=Matrix.Translation((0.0, 0.0, -0.45)) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Diagonal((0.76, 0.88, 1.0, 1.0)),
    )
    for v in bm_sh.verts:
        v.co.y += 0.045 * math.sin(v.co.x * 16.0) * (1.0 + 0.5 * abs(v.co.z))
    bmesh.ops.solidify(bm_sh, geom=bm_sh.faces[:], thickness=0.012)
    # Two soft hanging sleeves
    _add_tube(bm_sh, Vector((-0.36, 0, -0.12)), Vector((-0.52, 0.03, -0.54)), 0.095, 0.072, 12)
    _add_tube(bm_sh, Vector((0.36, 0, -0.12)), Vector((0.52, -0.02, -0.54)), 0.095, 0.072, 12)
    _mesh_from_bm("WhiteCottonShirt", bm_sh, m_shirt, col, parent=shirt_pivot)

    # 3. Hero dark-green bike rolling gently forward down the lane once the shirt clears overhead!
    bike = build_commuter_bike("LaneBike", paint_hex="#203F3C", location=(0.0, 1.1, 0.0), rotation_z_deg=0.0)
    broot = bike["root"]

    # Grey sleeve withdrawing cleanly right at frame 1..18 (matching Shot 01's wipe!)
    arm = build_sleeve_and_hand("LaneSleeve", jacket_hex="#959B97")
    arm_root = arm["root"]
    arm_root.parent = broot
    arm_root.rotation_euler = (math.radians(10), math.radians(-10), math.radians(172))
    keyframe_transform(arm_root, 1, location=(-0.06, 0.22, 1.24))
    keyframe_transform(arm_root, 16, location=(0.38, 0.25, 1.18))
    keyframe_transform(arm_root, 35, location=(0.65, 0.25, 1.10))

    # 4. Animate bamboo pole nudge (ring 1) -> high lift (ring 2) -> lagging shirt pendulum sway -> bike rolls through!
    for f in range(1, n_frames + 1, 2):
        t = (f - 1) / 30.0
        # Ring 1 (0.15..0.55s): small twitch (+4 deg); Ring 2 (0.65..2.0s): lifted high (+34 deg)!
        twitch = 4.5 * math.sin(math.pi * min(1.0, max(0.0, (t - 0.15) / 0.40)))
        lift = 36.0 * damped_step(t, 0.65, 2.05, overshoot=0.04)
        keyframe_transform(pole_pivot, f, rotation_euler=(0.0, math.radians(twitch + lift), 0.0))

        # Lagged shirt pendulum sway (physical inertial lag behind pole lift!)
        sway_x = math.radians(18.0 * math.sin(max(0.0, t - 0.75) * 3.8) * math.exp(-max(0.0, t - 0.75) * 0.85))
        keyframe_transform(shirt_pivot, f, rotation_euler=(sway_x, -math.radians((twitch + lift) * 0.82), 0.0))

        # Bike & rider roll slowly forward after t = 1.65s (passing cleanly beneath the lifted shirt!)
        roll_u = damped_step(t, 1.65, 5.0, overshoot=0.0)
        dist = 3.4 * roll_u
        keyframe_transform(broot, f, location=(0.0, 1.1 + dist, 0.0))
        w_ang = -dist / WHEEL_RADIUS
        keyframe_transform(bike["wheel_front"], f, rotation_euler=(w_ang, 0.0, 0.0))
        keyframe_transform(bike["wheel_rear"], f, rotation_euler=(w_ang, 0.0, 0.0))

    # 5. 28mm POV camera slightly behind & above the dark-green handlebar showing handlebar, lifted white shirt & bright lane!
    cam, focus = create_cinema_camera(
        name="Cam_Shot02",
        lens_mm=28.0,
        location=(0.0, -0.35, 1.38),
        target=(0.0, 9.5, 1.62),
        fstop=4.0,
        use_dof=True,
        clip_start=0.05,
        clip_end=300.0,
    )
    cam.parent = broot
    focus.parent = broot
    keyframe_transform(cam, 1, location=(0.0, -0.38, 1.36))
    keyframe_transform(cam, n_frames, location=(0.0, -0.22, 1.38))
    return cam


def build_shot_03(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 03 (00:08-00:11, 3s / 90f, 85mm macro, Cycles Hero): 脆底朝上 — Shengjian bao pan & golden crispy crust."""
    setup_act_lighting(scene, act=1, sun_azimuth_deg=45.0, enable_volume=False)
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.25
    col = ensure_collection("ShengjianShop")
    n_frames = scene.frame_end  # 90

    m_iron = mat_painted_metal("#181C20", roughness=0.42, metallic=0.82, name="Mat_CastIronPan")
    m_steel = mat_painted_metal("#CFD4D8", roughness=0.18, metallic=0.96, name="Mat_SpatulaSteel")
    m_dough = mat_cotton("#F2E5C9", name="Mat_ShengjianDough", sheen=0.35)
    m_crust = mat_wood("#B86E28", roughness=0.48, name="Mat_CrispyHoneycombCrust")
    m_sesame = mat_matte("#161412", roughness=0.35, name="Mat_BlackSesame")
    m_scallion = mat_matte("#3D7A3C", roughness=0.45, name="Mat_ScallionGreen")

    # Warm breakfast-stall overhead tungsten + cool morning alley side light
    add_light("StallWarmKey", "AREA", location=(-0.35, -0.30, 0.65), rotation_deg=(35, -28, 0), energy=22.0, color_hex="#FFE0AC", size=0.45)
    add_light("MorningCoolRim", "AREA", location=(0.45, 0.35, 0.45), rotation_deg=(-45, 35, 0), energy=14.0, color_hex="#C6DFEB", size=0.6)

    # 1. Large circular cast-iron pan positioned so its dark curved rim arcs through the LOWER-LEFT
    #    (matching the bicycle front wheel arc entering Shot 04!)
    bm_pan = bmesh.new()
    segs = 64
    r_in, r_out, h_rim = 0.32, 0.355, 0.055
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * ((i + 1) % segs) / segs
        p00 = Vector((r_in * math.cos(a0), r_in * math.sin(a0), 0.0))
        p01 = Vector((r_in * math.cos(a0), r_in * math.sin(a0), h_rim))
        p10 = Vector((r_out * math.cos(a0), r_out * math.sin(a0), h_rim))
        q00 = Vector((r_in * math.cos(a1), r_in * math.sin(a1), 0.0))
        q01 = Vector((r_in * math.cos(a1), r_in * math.sin(a1), h_rim))
        q10 = Vector((r_out * math.cos(a1), r_out * math.sin(a1), h_rim))
        v = [bm_pan.verts.new(pt) for pt in (p00, p01, p10, q00, q01, q10)]
        bm_pan.faces.new((v[0], v[3], v[4], v[1]))
        bm_pan.faces.new((v[1], v[4], v[5], v[2]))
    bmesh.ops.create_cone(bm_pan, cap_ends=True, segments=64, radius1=r_out, radius2=r_out, depth=0.012, matrix=Matrix.Translation((0, 0, -0.006)))
    pan = _mesh_from_bm("CastIronPan", bm_pan, m_iron, col)
    pan.location = Vector((-0.14, 0.12, 0.0))

    # 2. Steel iron spatula sliding smoothly beneath 3 hero shengjian bao
    spat_root = bpy.data.objects.new("Spatula_Root", None)
    link_obj(spat_root, col)
    bm_sp = bmesh.new()
    bmesh.ops.create_cube(bm_sp, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.002)) @ Matrix.Diagonal((0.11, 0.14, 0.002, 1)))
    _add_tube(bm_sp, Vector((0.0, 0.07, 0.004)), Vector((0.02, 0.28, 0.095)), 0.007, 0.009, 10)
    _mesh_from_bm("Spatula_Blade", bm_sp, m_steel, col, parent=spat_root, smooth=False)

    # 3. Three plump Shengjian Bao (white steamed tops, crispy golden bottoms, black sesame + scallions)
    def _make_bao(bname: str, loc: Sequence[float], parent) -> bpy.types.Object:
        br = bpy.data.objects.new(bname, None)
        link_obj(br, col)
        br.parent = parent
        br.location = Vector(loc)
        # Soft pillowy upper bun (raised cleanly above golden crust base so crust stays 100% golden)
        bm_top = bmesh.new()
        bmesh.ops.create_uvsphere(bm_top, u_segments=28, v_segments=16, radius=0.028, matrix=Matrix.Translation((0, 0, 0.027)) @ Matrix.Diagonal((1.05, 1.05, 0.76, 1)))
        _mesh_from_bm(f"{bname}_Top", bm_top, m_dough, col, parent=br)
        # Golden crispy pan-fried base disc
        bm_bot = bmesh.new()
        bmesh.ops.create_cone(bm_bot, cap_ends=True, segments=28, radius1=0.0265, radius2=0.0285, depth=0.012, matrix=Matrix.Translation((0, 0, 0.006)))
        _mesh_from_bm(f"{bname}_Crust", bm_bot, m_crust, col, parent=br)
        # Black sesame seeds & green scallion rings sprinkled on crown
        rng = random.Random(hash(bname) & 0xFFFF)
        bm_ses = bmesh.new()
        bm_sc = bmesh.new()
        for _ in range(18):
            a = rng.uniform(0, 2 * math.pi)
            rr = rng.uniform(0.003, 0.019)
            bmesh.ops.create_icosphere(bm_ses, subdivisions=1, radius=0.0014, matrix=Matrix.Translation((rr * math.cos(a), rr * math.sin(a), 0.043 - rr * 0.25)) @ Matrix.Diagonal((1.4, 0.8, 0.6, 1)))
        for _ in range(10):
            a = rng.uniform(0, 2 * math.pi)
            rr = rng.uniform(0.002, 0.018)
            bmesh.ops.create_cube(bm_sc, size=0.003, matrix=Matrix.Translation((rr * math.cos(a), rr * math.sin(a), 0.043 - rr * 0.22)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((1.6, 0.8, 0.4, 1)))
        _mesh_from_bm(f"{bname}_Sesame", bm_ses, m_sesame, col, parent=br)
        _mesh_from_bm(f"{bname}_Scallion", bm_sc, m_scallion, col, parent=br, smooth=False)
        return br

    bao_front = _make_bao("Bao_HeroFront", (-0.015, -0.032, 0.003), spat_root)
    _make_bao("Bao_Mid", (0.028, 0.005, 0.003), spat_root)
    _make_bao("Bao_Back", (-0.024, 0.025, 0.003), spat_root)

    # Extra background buns sitting in the cast-iron pan for depth
    for bx, by in ((-0.12, 0.08), (-0.06, 0.14), (0.04, 0.13), (-0.16, 0.01)):
        _make_bao(f"Bao_Bg_{bx:.2f}", (bx, by, 0.002), pan)

    # Two falling sesame seeds detaching from the tilting hero bun back into the pan!
    seeds = []
    for si in range(2):
        bm_s = bmesh.new()
        bmesh.ops.create_icosphere(bm_s, subdivisions=1, radius=0.0016, matrix=Matrix.Diagonal((1.5, 0.9, 0.7, 1)))
        seeds.append(_mesh_from_bm(f"FallingSesame_{si}", bm_s, m_sesame, col))

    # Animate spatula sliding in (f 1..30) -> lifting up & hero bun tilting sideways exposing golden crispy bottom (f 30..80)!
    for f in range(1, n_frames + 1, 2):
        t = (f - 1) / 30.0
        slide = damped_step(t, 0.10, 0.95, overshoot=0.0)
        lift = damped_step(t, 0.85, 2.35, overshoot=0.03)
        keyframe_transform(spat_root, f, location=(0.0, 0.08 * (1.0 - slide), 0.004 + 0.042 * lift), rotation_euler=(math.radians(-10.0 * lift), 0.0, 0.0))
        # Hero bun tilts sideways ~68 deg exposing its crispy golden bottom toward the 85mm camera!
        tilt = damped_step(t, 1.05, 2.25, overshoot=0.04)
        keyframe_transform(bao_front, f, location=(-0.015 - 0.012 * tilt, -0.032 - 0.008 * tilt, 0.003 + 0.014 * tilt), rotation_euler=(math.radians(-68.0 * tilt), math.radians(22.0 * tilt), 0.0))

        # Parabolic gravity trajectories for the 2 falling sesame seeds!
        for si, sd in enumerate(seeds):
            t_drop = max(0.0, t - (1.35 + si * 0.22))
            z_sd = max(0.004, 0.068 - 0.5 * 1.4 * (t_drop * t_drop))
            x_sd = -0.015 - 0.015 * si - 0.035 * t_drop
            y_sd = -0.045 - 0.02 * t_drop
            keyframe_transform(sd, f, location=(x_sd, y_sd, z_sd), interpolation="LINEAR")

    # 85mm macro tracking slightly left-to-right along pan edge, focus razor-sharp on golden crispy crust!
    cam, focus = create_cinema_camera(
        name="Cam_Shot03",
        lens_mm=85.0,
        location=(0.04, -0.30, 0.125),
        target=(-0.015, -0.025, 0.038),
        fstop=2.8,
        use_dof=True,
        clip_start=0.01,
        clip_end=50.0,
    )
    keyframe_transform(cam, 1, location=(-0.02, -0.31, 0.125))
    keyframe_transform(cam, n_frames, location=(0.08, -0.28, 0.135))
    return cam


def build_shot_04(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 04 (00:11-00:16, 5s / 150f, 24mm): 楼像一艘船 — Iconic 30° prow Wukang Mansion behind sycamore trees."""
    setup_act_lighting(scene, act=1, sun_azimuth_deg=52.0, enable_volume=False)
    col = ensure_collection("WukangMansion")
    n_frames = scene.frame_end  # 150

    # Crisp morning sun catching Wukang Mansion's warm terracotta red brick & balcony greenery
    add_light("WukangMorningSun", "SUN", location=(0, 0, 40), rotation_deg=(64.0, 0.0, 58.0), energy=3.8, color_hex="#FFF1D6", size=1.5)

    m_redbrick = mat_brick("#9E5442", "#844335", "#5C352C", scale=3.8, name="Mat_WukangRedBrick")
    m_stone_base = mat_matte("#B6A998", roughness=0.72, name="Mat_WukangArcadeStone")
    m_cornice = mat_matte("#D2C6B5", roughness=0.65, name="Mat_WukangCornice")
    m_win = mat_painted_metal("#24333E", roughness=0.14, metallic=0.35, name="Mat_WukangWindow")
    m_road = mat_matte("#3B454B", roughness=0.78, name="Mat_HuaihaiRoad")
    m_bark = mat_wood("#5A5448", roughness=0.85, name="Mat_SycamoreBark")
    m_leaf = mat_matte("#5D7348", roughness=0.72, name="Mat_SycamoreLeaf")

    # Road intersection ground
    bm_rd = bmesh.new()
    bmesh.ops.create_grid(bm_rd, x_segments=6, y_segments=6, size=140.0, matrix=Matrix.Translation((0, 35, 0)))
    _mesh_from_bm("WukangRoad", bm_rd, m_road, col, smooth=False)

    # 1. Iconic 30-degree triangular ship-prow Wukang Mansion (8 floors, ~28m tall, prow pointing toward -Y camera!)
    wukang_root = bpy.data.objects.new("WukangMansion_Root", None)
    link_obj(wukang_root, col)
    wukang_root.location = Vector((3.0, 34.0, 0.0))

    bm_base = bmesh.new()
    bm_brick = bmesh.new()
    bm_trim = bmesh.new()
    bm_win = bmesh.new()

    # Triangular footprint: prow apex at (0, 0), left wing (-13, 38), right wing (+14, 36)
    def _add_wedge(bm, z0: float, z1: float, expand: float = 0.0):
        pts = [
            Vector((0.0, -expand)),
            Vector((-13.5 - expand, 38.0 + expand)),
            Vector((14.5 + expand, 36.0 + expand)),
        ]
        bot = [bm.verts.new((p.x, p.y, z0)) for p in pts]
        top = [bm.verts.new((p.x, p.y, z1)) for p in pts]
        bm.faces.new(list(reversed(bot)))
        bm.faces.new(top)
        for i in range(3):
            ni = (i + 1) % 3
            bm.faces.new((bot[i], bot[ni], top[ni], top[i]))

    # Ground-floor rusticated stone colonnade base (0..6.5m) + red brick main body (6.5..24.5m) + attic roof (24.5..29m)
    _add_wedge(bm_base, 0.0, 6.5, expand=0.15)
    _add_wedge(bm_brick, 6.5, 24.8, expand=0.0)
    _add_wedge(bm_base, 24.8, 28.8, expand=0.08)

    # Signature classical horizontal stone string-courses & wide projecting cornice ledges
    for cz, exp_w in ((6.5, 0.55), (15.5, 0.40), (24.6, 0.85), (28.8, 0.65)):
        _add_wedge(bm_trim, cz - 0.35, cz + 0.35, expand=exp_w)

    # Prow ship-balconies + potted green plant catching morning sunlight on 3rd floor prow!
    for bz in (10.2, 19.2):
        bmesh.ops.create_cone(bm_trim, cap_ends=True, segments=18, radius1=2.1, radius2=2.2, depth=1.1, matrix=Matrix.Translation((0.0, 0.4, bz)))
    # Potted sunlit green plant on the prow balcony
    bm_pl = bmesh.new()
    bmesh.ops.create_icosphere(bm_pl, subdivisions=2, radius=0.85, matrix=Matrix.Translation((0.2, -0.8, 11.4)) @ Matrix.Diagonal((1.1, 1.1, 0.85, 1)))
    _mesh_from_bm("WukangProwPlant", bm_pl, m_leaf, col, parent=wukang_root)

    # Recessed French Renaissance windows lining both ship-hull street facades!
    for side_vec in (Vector((-13.5, 38.0)), Vector((14.5, 36.0))):
        n_bays = 9
        dir_v = side_vec.normalized()
        yaw = math.atan2(dir_v.y, dir_v.x)
        for ib in range(1, n_bays):
            u = ib / n_bays
            p = side_vec * u
            for fz in (9.0, 12.6, 16.5, 20.2, 23.0):
                mat_w = Matrix.Translation((p.x, p.y, fz)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Diagonal((1.4, 0.45, 2.0, 1))
                bmesh.ops.create_cube(bm_win, size=1.0, matrix=mat_w)

    _mesh_from_bm("Wukang_StoneBase", bm_base, m_stone_base, col, parent=wukang_root, smooth=False)
    _mesh_from_bm("Wukang_RedBrick", bm_brick, m_redbrick, col, parent=wukang_root, smooth=False)
    _mesh_from_bm("Wukang_Cornices", bm_trim, m_cornice, col, parent=wukang_root, smooth=False)
    _mesh_from_bm("Wukang_Windows", bm_win, m_win, col, parent=wukang_root, smooth=False)

    # 2. Iconic French Concession plane trees (sycamores) framing foreground & wiping across early frames!
    bm_tr = bmesh.new()
    bm_lf = bmesh.new()
    rng = random.Random(404)
    tree_spots = [(-4.8, 8.2, 0.36), (-12.0, 16.0, 0.42), (12.5, 14.0, 0.40), (-16.0, 26.0, 0.45)]
    for tx, ty, tr in tree_spots:
        _add_tube(bm_tr, Vector((tx, ty, 0)), Vector((tx + 0.3, ty, 5.2)), tr * 1.15, tr * 0.78, 12)
        for bi in range(4):
            a = bi * 1.55 + 0.4
            tip = Vector((tx + 2.8 * math.cos(a), ty + 2.8 * math.sin(a), 8.5 + rng.uniform(0, 2.0)))
            _add_tube(bm_tr, Vector((tx + 0.3, ty, 5.0)), tip, tr * 0.55, tr * 0.18, 8)
            bmesh.ops.create_icosphere(bm_lf, subdivisions=2, radius=rng.uniform(2.2, 3.2), matrix=Matrix.Translation(tip) @ Matrix.Diagonal((1.3, 1.3, 0.65, 1)))
    _mesh_from_bm("Sycamore_Trunks", bm_tr, m_bark, col)
    _mesh_from_bm("Sycamore_Canopy", bm_lf, m_leaf, col)

    # 3. Foreground bicycle gliding across bottom frame edge in seconds 0..1.5 (matching Shot 03's curved pan rim!)
    bike = build_commuter_bike("WukangBike", paint_hex="#203F3C", location=(-4.5, 4.2, 0.0), rotation_z_deg=-90.0)
    for f in range(1, 60, 3):
        t = (f - 1) / 30.0
        dist = t * 3.8
        keyframe_transform(bike["root"], f, location=(-4.5 + dist, 4.2, 0.0), rotation_euler=(0, 0, math.radians(-90)), interpolation="LINEAR")
        keyframe_transform(bike["wheel_front"], f, rotation_euler=(-dist / WHEEL_RADIUS, 0, 0), interpolation="LINEAR")
        keyframe_transform(bike["wheel_rear"], f, rotation_euler=(-dist / WHEEL_RADIUS, 0, 0), interpolation="LINEAR")

    # 4. 24mm low roadside lateral pan sweeping past foreground sycamore trunk & tilting up to reveal prow!
    cam, focus = create_cinema_camera(
        name="Cam_Shot04",
        lens_mm=24.0,
        location=(-7.2, 2.5, 1.45),
        target=(3.0, 34.0, 12.0),
        fstop=8.0,
        use_dof=False,
        clip_start=0.1,
        clip_end=500.0,
    )
    keyframe_transform(cam, 1, location=(-7.2, 2.5, 1.45))
    keyframe_transform(cam, 75, location=(-1.8, 3.5, 1.55))
    keyframe_transform(cam, n_frames, location=(0.8, 4.2, 1.65))
    keyframe_transform(focus, 1, location=(6.0, 34.0, 10.5))
    keyframe_transform(focus, 75, location=(3.0, 34.0, 14.5))
    keyframe_transform(focus, n_frames, location=(2.8, 34.0, 15.2))
    return cam


def build_shot_05(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 05 (00:16-00:20, 4s / 120f, 50mm, Cycles Hero): 咖啡凉了一点 — Yuyuan Rd cafe window reflection & coffee ripple."""
    setup_act_lighting(scene, act=1, sun_azimuth_deg=60.0, enable_volume=False)
    col = ensure_collection("YuyuanCafe")
    n_frames = scene.frame_end  # 120

    m_glass = mat_glass("#DDE9EE", roughness=0.015, name="Mat_CafeWindowGlass")
    m_wood = mat_wood("#5A4131", roughness=0.45, name="Mat_CafeTable")
    m_ceramic = mat_matte("#EFE8DC", roughness=0.18, name="Mat_PorcelainCup")
    m_coffee = mat_water("#1A0E08", wave_scale=4.5, bump_strength=0.14, roughness=0.02, animate_frames=(1, n_frames), name="Mat_CoffeeSurface")
    m_villa = mat_brick("#A88D73", "#947A62", "#6A5644", scale=3.2, name="Mat_YuyuanVilla")
    m_frame = mat_wood("#2C241E", roughness=0.52, name="Mat_CafeFrame")

    # 1. Warm cafe table & two porcelain cups inside the glass window (Y > 0.0)
    bm_tb = bmesh.new()
    bmesh.ops.create_cube(bm_tb, size=1.0, matrix=Matrix.Translation((0.0, 0.55, 0.72)) @ Matrix.Diagonal((1.4, 0.85, 0.045, 1)))
    _mesh_from_bm("CafeTable", bm_tb, m_wood, col, smooth=False)

    # Dark cozy cafe interior wall behind table so reflections on glass & coffee surface read crisply!
    bm_bg = bmesh.new()
    bmesh.ops.create_cube(bm_bg, size=1.0, matrix=Matrix.Translation((0.0, 2.8, 1.5)) @ Matrix.Diagonal((6.0, 0.2, 3.6, 1)))
    _mesh_from_bm("CafeInteriorWall", bm_bg, mat_matte("#1C2228", roughness=0.85, name="Mat_CafeWallDark"), col, smooth=False)

    def _make_cup(cname: str, loc: Sequence[float]) -> bpy.types.Object:
        cr = bpy.data.objects.new(cname, None)
        link_obj(cr, col)
        cr.location = Vector(loc)
        # Saucer + open porcelain cup rim + glossy dark coffee surface clearly visible inside!
        bm_c = bmesh.new()
        bmesh.ops.create_cone(bm_c, cap_ends=True, segments=32, radius1=0.055, radius2=0.072, depth=0.008, matrix=Matrix.Translation((0, 0, 0.004)))
        bmesh.ops.create_cone(bm_c, cap_ends=False, segments=32, radius1=0.036, radius2=0.048, depth=0.068, matrix=Matrix.Translation((0, 0, 0.040)))
        bmesh.ops.solidify(bm_c, geom=bm_c.faces[:], thickness=0.004)
        _mesh_from_bm(f"{cname}_Porcelain", bm_c, m_ceramic, col, parent=cr)
        bm_cf = bmesh.new()
        bmesh.ops.create_cone(bm_cf, cap_ends=True, segments=32, radius1=0.045, radius2=0.045, depth=0.002, matrix=Matrix.Translation((0, 0, 0.069)))
        _mesh_from_bm(f"{cname}_Coffee", bm_cf, m_coffee, col, parent=cr)
        return cr

    cup_stay = _make_cup("CoffeeCup_Hero", (0.04, 0.45, 0.742))
    cup_lift = _make_cup("CoffeeCup_Taken", (-0.20, 0.52, 0.742))

    # Cup #2 lifted smoothly away at t=0.6..1.6s
    keyframe_transform(cup_lift, 1, location=(-0.20, 0.52, 0.742))
    keyframe_transform(cup_lift, 22, location=(-0.20, 0.52, 0.742))
    keyframe_transform(cup_lift, 55, location=(-0.48, 0.65, 1.05))
    keyframe_transform(cup_lift, n_frames, location=(-0.62, 0.75, 1.15))

    # 2. Streetfront cafe glass pane (at Y = 0.0) + warm oak mullions
    bm_gl = bmesh.new()
    bmesh.ops.create_cube(bm_gl, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 1.35)) @ Matrix.Diagonal((2.8, 0.014, 2.2, 1)))
    _mesh_from_bm("CafeWindowGlass", bm_gl, m_glass, col, smooth=False)

    bm_fr = bmesh.new()
    bmesh.ops.create_cube(bm_fr, size=1.0, matrix=Matrix.Translation((-0.72, 0.0, 1.35)) @ Matrix.Diagonal((0.05, 0.07, 2.2, 1)))
    bmesh.ops.create_cube(bm_fr, size=1.0, matrix=Matrix.Translation((0.72, 0.0, 1.35)) @ Matrix.Diagonal((0.05, 0.07, 2.2, 1)))
    bmesh.ops.create_cube(bm_fr, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.68)) @ Matrix.Diagonal((2.8, 0.07, 0.06, 1)))
    _mesh_from_bm("CafeWindowMullions", bm_fr, m_frame, col, smooth=False)

    # 3. Garden villa & leafy tree branches behind camera (Y = -8m) so they reflect genuinely on the window & coffee!
    bm_vl = bmesh.new()
    bmesh.ops.create_cube(bm_vl, size=1.0, matrix=Matrix.Translation((0.0, -9.5, 3.8)) @ Matrix.Diagonal((12.0, 1.2, 7.6, 1)))
    _mesh_from_bm("Yuyuan_GardenVilla", bm_vl, m_villa, col, smooth=False)

    # Warm cafe interior pendant light + passing street silhouette reflection flash at t=2.2s
    add_light("CafeWarmPendant", "AREA", location=(0.0, 0.65, 1.48), rotation_deg=(0, 0, 0), energy=14.0, color_hex="#FFE2B3", size=0.4)

    # 4. 50mm camera pushing slowly closer from outside window down toward the rippling coffee rim!
    cam, aim, dof = create_aim_and_focus_rig(
        name="Cam_Shot05",
        lens_mm=50.0,
        location=(-0.08, -0.95, 1.15),
        aim_target=(0.04, 0.45, 0.80),
        focus_point=(0.0, 0.0, 1.05),
        fstop=2.2,
        clip_start=0.02,
        clip_end=150.0,
    )
    keyframe_transform(cam, 1, location=(-0.08, -0.95, 1.15))
    keyframe_transform(cam, n_frames, location=(0.03, -0.18, 0.98))
    # Rack focus from glass window villa reflection (f 1..38) through glass onto the rippling coffee surface (f 45..120)!
    keyframe_transform(dof, 1, location=(0.0, 0.0, 1.05))
    keyframe_transform(dof, 38, location=(0.0, 0.0, 1.05))
    keyframe_transform(dof, 75, location=(0.04, 0.45, 0.81))
    keyframe_transform(dof, n_frames, location=(0.04, 0.45, 0.81))
    return cam
