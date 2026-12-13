"""Act V (Shots 23-28): 灯火过江 — Lujiazui reveal, disembark, Nanpu spiral, Astronomy Museum, Bund+Pudong."""
from __future__ import annotations

import math
import random
import bmesh
import bpy
from mathutils import Matrix, Vector

from blender.assets.bike_rider import WHEEL_RADIUS, build_commuter_bike
from blender.assets.landmarks import (
    build_astronomy_museum,
    build_bund_waterfront,
    build_distant_ferry,
    build_ferry_deck,
    build_huangpu_river,
    build_lujiazui_skyline,
    build_nanpu_spiral,
)
from blender.core.camera import create_cinema_camera, keyframe_transform
from blender.core.lighting import add_light, setup_act_lighting
from blender.core.materials import mat_emissive, mat_matte, mat_painted_metal
from blender.core.scene import damped_step, ensure_collection, link_obj


def build_shot_23(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 23 (01:28-01:33, 5s / 150 frames): 眼前一下子全是上海 — Main climax Lujiazui reveal!

    - Instant optical cut from Shot 22 at global frame 2640 (01:28.0 main orchestral downbeat).
    - 24mm f/5.6, sharp focus across the entire Huangpu River onto Lujiazui (Oriental Pearl,
      open sky breathing room, Jin Mao, twisted Shanghai Tower, SWFC).
    - Keeps a crisp foreground slice of ferry handrail along the bottom and left canopy stanchion
      exiting screen-left during seconds 2..5 as the viewer steps slightly right into the view.
    - Animated water breaks skyline lights into dozens of golden shimmers; passing ferry glides across.
    """
    setup_act_lighting(scene, act=5, enable_volume=False)
    n_frames = scene.frame_end  # 150

    # 1. Huangpu River with lively animated ripples shattering skyline reflections into dark blue water
    build_huangpu_river(
        center=(0.0, 240.0, 0.0),
        width=1800.0,
        length=720.0,
        animate_frames=(1, n_frames),
        wave_scale=2.2,
        bump_strength=0.28,
    )

    # 2. Full Lujiazui skyline positioned across the river (495m ahead so all 4 towers + open night sky
    # above Shanghai Tower fit cleanly with majestic architectural headroom!)
    build_lujiazui_skyline(location=(-8.0, 495.0, 0.0), rotation_z_deg=0.0, scale=1.0)

    # 3. Passing ferry boat gliding left-to-right mid-river with glowing cabin windows & V-wake
    boat = build_distant_ferry(name="HuangpuFerryBoat", location=(-95.0, 235.0, 0.0), rotation_z_deg=0.0, scale=1.05)
    keyframe_transform(boat, 1, location=(-95.0, 235.0, 0.0), interpolation="LINEAR")
    keyframe_transform(boat, n_frames, location=(25.0, 228.0, 0.0), interpolation="LINEAR")

    # 4. Foreground East-Fuxing Ferry deck (continuing straight from Shot 22!)
    ferry = build_ferry_deck(name="Ferry_Root", location=(0.0, 0.0, 1.35))
    ferry_root = ferry["root"]

    # Gentle ferry cruise across river + soft wave pitch/roll
    for f in range(1, n_frames + 1, 5):
        t = (f - 1) / 30.0
        fx = 0.0 + t * 3.8
        fy = 0.0 + t * 4.2
        fz = 1.35 + 0.025 * math.sin(t * 1.5 + 0.8)
        pitch = math.radians(0.45 * math.sin(t * 1.25))
        roll = math.radians(0.35 * math.cos(t * 1.05))
        keyframe_transform(ferry_root, f, location=(fx, fy, fz), rotation_euler=(pitch, roll, 0.0))

    # Subtle warm grazing light on the foreground wooden handrail & left stanchion so they read with rich 3D depth
    rail_light = add_light(
        "FerryHandrailWarm", "AREA",
        location=(-0.3, 1.2, 2.2), rotation_deg=(-38.0, 0.0, 0.0),
        energy=42.0, color_hex="#FFCC82", size=1.4,
    )
    rail_light.parent = ferry_root

    # 5. Camera (24mm f/5.6) at standing passenger eye height behind the front railing (Y = 2.45m, handrail Z = 1.07m)
    # Left stanchion sits at X = -0.92m, Y = 2.42m.
    # For frames 1..60 (0..2s): steady framing with stanchion framing screen-left edge and wooden handrail along bottom!
    # For frames 60..150 (2..5s): viewer steps smoothly right (+0.56m) so left stanchion glides out of frame!
    cam, focus = create_cinema_camera(
        name="Cam_Shot23",
        lens_mm=24.0,
        location=(-0.08, 1.05, 1.40),
        target=(6.0, 495.0, 68.0),
        fstop=5.6,
        use_dof=True,
        clip_start=0.05,
        clip_end=3500.0,
    )
    cam.parent = ferry_root
    focus.parent = ferry_root

    for f in range(1, n_frames + 1, 3):
        t = (f - 1) / 30.0
        sidestep = damped_step(t, 1.85, 4.75, overshoot=0.0)
        cx = -0.08 + 0.56 * sidestep
        cy = 1.05 + 0.22 * sidestep
        cz = 1.40 + 0.02 * sidestep
        keyframe_transform(cam, f, location=(cx, cy, cz))
        # Subtle horizon aim pan keeping skyline balanced and wooden handrail along bottom edge
        keyframe_transform(focus, f, location=(8.0 + 4.0 * sidestep, 495.0, 66.0))

    return cam


def build_shot_24(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 24 (01:33-01:36, 3s / 90f, 65mm): 上岸，轮子又转了 — Front wheel rolling off ferry onto Pudong pier.

    - Timed to score.py seams(94): front tire crosses Dongchang Rd pier gangplank seam at t=1.0s (frame 30),
      rear tire at t=1.75s (frame 53).
    - Warm shore lamp glints intermittently through the rotating 24 spokes.
    - Final frames center the spinning circular front wheel rim cleanly near screen center (0.5, 0.5)
      for the exact circular Match Cut into Nanpu Bridge's spiral circle in Shot 25!
    """
    setup_act_lighting(scene, act=5, enable_volume=False)
    col = ensure_collection("DongchangPier")
    n_frames = scene.frame_end  # 90

    m_pier = mat_matte("#212C38", roughness=0.72, name="Mat_DongchangPier")
    m_seam = mat_painted_metal("#D4983E", roughness=0.45, metallic=0.35, name="Mat_DongchangSeam")
    m_lamp = mat_emissive("#FFD288", strength=16.0, name="Mat_PierShoreLamp")

    # Pier apron + gangplank + glowing shore lamp positioned behind the spinning front wheel spokes!
    bm_p = bmesh.new()
    bmesh.ops.create_cube(bm_p, size=1.0, matrix=Matrix.Translation((2.0, 0.0, -0.15)) @ Matrix.Diagonal((16.0, 6.0, 0.3, 1)))
    mp = bpy.data.meshes.new("DongchangPierSlab")
    bm_p.to_mesh(mp)
    bm_p.free()
    op = bpy.data.objects.new("DongchangPierSlab", mp)
    link_obj(op, col)
    op.data.materials.append(m_pier)

    bm_sm = bmesh.new()
    bmesh.ops.create_cube(bm_sm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.014)) @ Matrix.Diagonal((0.28, 5.5, 0.028, 1)))
    ms = bpy.data.meshes.new("DongchangSeam")
    bm_sm.to_mesh(ms)
    bm_sm.free()
    os_ = bpy.data.objects.new("DongchangSeam", ms)
    link_obj(os_, col)
    os_.data.materials.append(m_seam)

    # Warm shore lamp globe behind the spinning spokes (at Y = +3.6m)
    bm_lp = bmesh.new()
    bmesh.ops.create_icosphere(bm_lp, subdivisions=2, radius=0.22, matrix=Matrix.Translation((1.6, 3.6, 0.62)))
    mlp = bpy.data.meshes.new("DongchangShoreLamp")
    bm_lp.to_mesh(mlp)
    bm_lp.free()
    olp = bpy.data.objects.new("DongchangShoreLamp", mlp)
    link_obj(olp, col)
    olp.data.materials.append(m_lamp)

    add_light("PierWheelKey", "AREA", location=(1.2, -1.8, 1.4), rotation_deg=(55, 0, 0), energy=55.0, color_hex="#FFD592", size=1.2)
    add_light("PierSpokeBack", "POINT", location=(1.6, 2.2, 0.55), energy=90.0, color_hex="#FFE2A8", size=0.18)

    # Hero dark-green bike rolling left-to-right (+X) off ferry onto steady Pudong pier!
    speed = 1.06 / 0.75
    bike = build_commuter_bike("PierBike", paint_hex="#203F3C", location=(-1.94, 0.0, 0.0), rotation_z_deg=-90.0)
    for f in range(1, n_frames + 1, 2):
        t = (f - 1) / 30.0
        dist = t * speed
        x_center = -0.53 - 1.0 * speed + dist  # Front axle at X = x_center + 0.53 crosses X=0 at t=1.0s!
        bump_f = math.exp(-((t - 1.00) * 14.0) ** 2)
        bump_r = math.exp(-((t - 1.75) * 14.0) ** 2)
        dz = 0.016 * (bump_f + bump_r)
        keyframe_transform(bike["root"], f, location=(x_center, 0.0, dz), rotation_euler=(0.0, 0.0, math.radians(-90.0)), interpolation="LINEAR")
        keyframe_transform(bike["wheel_front"], f, rotation_euler=(-dist / WHEEL_RADIUS, 0.0, 0.0), interpolation="LINEAR")
        keyframe_transform(bike["wheel_rear"], f, rotation_euler=(-dist / WHEEL_RADIUS, 0.0, 0.0), interpolation="LINEAR")

    # 65mm side tracking camera keeping the spinning front wheel rim centered cleanly in frame for Match Cut -> Shot 25!
    cam, focus = create_cinema_camera(
        name="Cam_Shot24",
        lens_mm=65.0,
        location=(-1.4, -1.65, 0.42),
        target=(-1.4, 0.0, WHEEL_RADIUS),
        fstop=2.8,
        use_dof=True,
        clip_start=0.05,
        clip_end=300.0,
    )
    keyframe_transform(cam, 1, location=(-1.41, -1.65, 0.40), interpolation="LINEAR")
    keyframe_transform(cam, 62, location=(1.50, -1.45, 0.36), interpolation="LINEAR")
    keyframe_transform(cam, n_frames, location=(2.82, -1.28, 0.34), interpolation="LINEAR")
    keyframe_transform(focus, 1, location=(-1.41, 0.0, WHEEL_RADIUS), interpolation="LINEAR")
    keyframe_transform(focus, 62, location=(1.50, 0.0, WHEEL_RADIUS), interpolation="LINEAR")
    keyframe_transform(focus, n_frames, location=(2.82, 0.0, WHEEL_RADIUS), interpolation="LINEAR")
    return cam


def _eval_polyline(pts: list[Vector], u: float) -> tuple[Vector, Vector]:
    """Interpolate position & tangent along polyline for u in [0, 1]."""
    u = max(0.0, min(0.9999, u))
    fidx = u * (len(pts) - 1)
    i = int(fidx)
    frac = fidx - i
    p0, p1 = pts[i], pts[min(len(pts) - 1, i + 1)]
    pos = p0.lerp(p1, frac)
    tan = (p1 - p0).normalized() if (p1 - p0).length > 1e-5 else Vector((1, 0, 0))
    return pos, tan


def _build_car(name: str, body_hex: str, col: bpy.types.Collection) -> bpy.types.Object:
    """Compact sleek night vehicle with bright white headlights & glowing ruby taillights."""
    root = bpy.data.objects.new(name, None)
    link_obj(root, col)

    bm_b = bmesh.new()
    bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((0, 0, 0.72)) @ Matrix.Diagonal((1.9, 4.3, 1.15, 1)))
    bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((0, -0.25, 1.42)) @ Matrix.Diagonal((1.65, 2.1, 0.65, 1)))
    mesh_b = bpy.data.meshes.new(f"{name}_Body")
    bm_b.to_mesh(mesh_b)
    bm_b.free()
    ob_b = bpy.data.objects.new(f"{name}_Body", mesh_b)
    link_obj(ob_b, col)
    ob_b.data.materials.append(mat_painted_metal(body_hex, roughness=0.25, metallic=0.65, name=f"Mat_Car_{body_hex.lstrip('#')}"))
    ob_b.parent = root

    # Headlights (+Y front) & Taillights (-Y rear)
    for tag, y_pos, col_hex, strength in (
        ("Head", 2.18, "#FFF4DA", 22.0),
        ("Tail", -2.18, "#FF3328", 18.0),
    ):
        bm_l = bmesh.new()
        for sx in (-0.65, 0.65):
            bmesh.ops.create_cube(bm_l, size=1.0, matrix=Matrix.Translation((sx, y_pos, 0.68)) @ Matrix.Diagonal((0.42, 0.12, 0.24, 1)))
        ml = bpy.data.meshes.new(f"{name}_{tag}")
        bm_l.to_mesh(ml)
        bm_l.free()
        ol = bpy.data.objects.new(f"{name}_{tag}", ml)
        link_obj(ol, col)
        ol.data.materials.append(mat_emissive(col_hex, strength=strength, name=f"Mat_Car{tag}Light"))
        ol.parent = root
    return root


def build_shot_25(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 25 (01:36-01:40, 4s / 120f, 28mm overhead): 南浦大桥螺旋引桥 — Multi-level spiral traffic.

    - Near-vertical overhead ascending shot centered strictly on the spiral axis `(0, 0)` (matching
      NDC `(0.5, 0.5)` for the Wheel 24 -> Spiral 25 -> Astronomy Oculus 26 circular Match Cut!).
    - Real 3D multi-tier viaduct geometry causes bright cars on lower helix turns to naturally duck
      underneath upper bridge decks and emerge on the far side, with physical shutter motion blur!
    """
    setup_act_lighting(scene, act=5, enable_volume=False)
    col = ensure_collection("NanpuTraffic")
    n_frames = scene.frame_end  # 120

    nanpu = build_nanpu_spiral()
    main_pts = nanpu["main_helix"]
    outer_pts = nanpu["outer_helix"]

    # Populate 28 cars along main ascending helix + 16 cars along outer descending helix (with dark gaps!)
    rng = random.Random(2501)
    palette = ["#D9DEE6", "#394D63", "#C74C3E", "#E6B86E", "#24303D", "#8AA2B5"]

    def _spawn_stream(pts: list[Vector], count: int, speed_u: float, prefix: str, lane_offset: float):
        for i in range(count):
            u0 = (i / count) * 0.88 + rng.uniform(-0.012, 0.012)
            # Hero bright silver car positioned specifically to duck beneath upper deck mid-shot!
            c_hex = "#F4E8D4" if (prefix == "Main" and i == 4) else rng.choice(palette)
            car = _build_car(f"{prefix}Car_{i:02d}", c_hex, col)
            for f in range(1, n_frames + 1, 3):
                t = (f - 1) / 30.0
                u = (u0 + t * speed_u) % 0.96
                pos, tan = _eval_polyline(pts, u)
                side = Vector((-tan.y, tan.x, 0.0)).normalized()
                world_p = pos + side * lane_offset
                yaw = math.atan2(-tan.x, tan.y)
                keyframe_transform(car, f, location=world_p, rotation_euler=(0.0, 0.0, yaw), interpolation="LINEAR")

    _spawn_stream(main_pts, 18, 0.055, "MainIn", lane_offset=-2.4)
    _spawn_stream(main_pts, 14, 0.064, "MainOut", lane_offset=2.4)
    _spawn_stream(outer_pts, 14, 0.072, "Outer", lane_offset=0.0)

    # Bright urban night moonlight + warm amber spiral deck bounce so 3D overlapping decks & central park read richly
    add_light("NanpuTopFill", "AREA", location=(0, 0, 145), rotation_deg=(0, 0, 0), energy=260000.0, color_hex="#6D98CC", size=140.0)
    add_light("NanpuWarmRim", "AREA", location=(65, -55, 80), rotation_deg=(35, 35, 0), energy=140000.0, color_hex="#FFD28A", size=80.0)

    # Near-vertical non-rotating ascending overhead camera (28mm, centered cleanly on spiral axis)
    cam, focus = create_cinema_camera(
        name="Cam_Shot25",
        lens_mm=28.0,
        location=(0.0, -14.0, 138.0),
        target=(0.0, 0.0, 14.0),
        fstop=8.0,
        use_dof=False,
        clip_start=0.5,
        clip_end=1500.0,
    )
    keyframe_transform(cam, 1, location=(0.0, -14.0, 138.0), interpolation="LINEAR")
    keyframe_transform(cam, n_frames, location=(0.0, -10.0, 168.0), interpolation="LINEAR")
    return cam


def build_shot_26(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 26 (01:40-01:44, 4s / 120f, 18mm ultra-wide): 上海天文馆 — Upward oculus parallax past starlight.

    - Starts with the circular oculus centered squarely in frame `(0.5, 0.5)` for an exact Match Cut
      from Nanpu Bridge's circular spiral in Shot 25!
    - 18mm ultra-wide low tracking shot reveals the cantilevered silver architectural wing & curved glass
      drum below (so it feels monumental and grounded, never a detached ring).
    - A bright crisp star sits high above the oculus as the silver rim glides cleanly across it by pure 3D parallax!
    """
    setup_act_lighting(scene, act=5, enable_volume=False)
    col = ensure_collection("AstronomySky")
    n_frames = scene.frame_end  # 120

    build_astronomy_museum()

    # Hero bright guiding star + subtle constellation points high in the midnight zenith sky
    m_star = mat_emissive("#FFF9EB", strength=35.0, name="Mat_HeroStar")
    bm_st = bmesh.new()
    # Positioned so the camera parallax makes the oculus silver rim glide right past it!
    bmesh.ops.create_icosphere(bm_st, subdivisions=2, radius=1.25, matrix=Matrix.Translation((22.0, 16.0, 320.0)))
    rng = random.Random(2626)
    for _ in range(36):
        bmesh.ops.create_icosphere(
            bm_st, subdivisions=1, radius=rng.uniform(0.35, 0.72),
            matrix=Matrix.Translation((rng.uniform(-140, 140), rng.uniform(-140, 140), rng.uniform(280, 360))),
        )
    mesh_st = bpy.data.meshes.new("ZenithStars")
    bm_st.to_mesh(mesh_st)
    bm_st.free()
    ob_st = bpy.data.objects.new("ZenithStars", mesh_st)
    link_obj(ob_st, col)
    ob_st.data.materials.append(m_star)

    # Architectural warm-cool uplights grazing the curved silver soffit & glass facade
    add_light("MuseumUplight1", "AREA", location=(-8.0, -6.0, 1.5), rotation_deg=(155.0, 0.0, 0.0), energy=650.0, color_hex="#C8DDF5", size=6.0)
    add_light("MuseumUplight2", "AREA", location=(9.0, 5.0, 1.5), rotation_deg=(160.0, 0.0, 0.0), energy=420.0, color_hex="#FFE2B8", size=5.0)

    # 18mm ultra-wide low tracking camera beneath the oculus looking up into deep night sky
    cam, focus = create_cinema_camera(
        name="Cam_Shot26",
        lens_mm=18.0,
        location=(-0.5, -1.2, 1.6),
        target=(0.0, 0.0, 16.0),
        fstop=5.6,
        use_dof=False,
        clip_start=0.1,
        clip_end=2000.0,
    )
    keyframe_transform(cam, 1, location=(-0.6, -1.2, 1.65), interpolation="LINEAR")
    keyframe_transform(cam, n_frames, location=(5.2, 2.4, 1.85), interpolation="LINEAR")
    keyframe_transform(focus, 1, location=(0.0, 0.0, 16.0), interpolation="LINEAR")
    keyframe_transform(focus, n_frames, location=(2.2, 1.2, 16.5), interpolation="LINEAR")
    return cam


def build_shot_27(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 27 (01:44-01:48, 4s / 120f, 32mm, Cycles Hero): 陆家嘴楼群 — Rising past twisted Shanghai Tower glass.

    - Elevated 32mm camera glides obliquely upward along Shanghai Tower's helical glass curtain wall & glowing
      spiral rib, curving past its flank to reveal Jin Mao's golden telescoping pagoda, SWFC's pierced portal,
      and a diagonal glint of the dark Huangpu River far below!
    """
    setup_act_lighting(scene, act=5, enable_volume=False)
    n_frames = scene.frame_end  # 120

    build_huangpu_river(center=(0.0, -180.0, 0.0), width=1600.0, length=640.0, animate_frames=(1, n_frames))
    build_lujiazui_skyline(location=(0.0, 0.0, 0.0), rotation_z_deg=0.0, scale=1.0)
    # Distant Bund lights across river visible once we round Shanghai Tower's flank
    build_bund_waterfront(location=(-40.0, -390.0, 0.0), rotation_z_deg=0.0, scale=1.0)

    # Shanghai Tower sits at (84, 26, 0), height 288m; Jin Mao at (32, 52, 0); SWFC at (132, 68, 0)
    cam, focus = create_cinema_camera(
        name="Cam_Shot27",
        lens_mm=32.0,
        location=(52.0, -34.0, 145.0),
        target=(82.0, 26.0, 195.0),
        fstop=5.6,
        use_dof=False,
        clip_start=0.2,
        clip_end=3500.0,
    )
    keyframe_transform(cam, 1, location=(52.0, -34.0, 145.0))
    keyframe_transform(cam, 65, location=(32.0, -28.0, 205.0))
    keyframe_transform(cam, n_frames, location=(-8.0, -45.0, 238.0))

    keyframe_transform(focus, 1, location=(82.0, 26.0, 195.0))
    keyframe_transform(focus, 65, location=(88.0, 38.0, 222.0))
    keyframe_transform(focus, n_frames, location=(74.0, 48.0, 198.0))
    return cam


def build_shot_28(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 28 (01:48-01:52, 4s / 120f, 24mm aerial, Cycles Hero): 把两岸放在一起 — Grand Huangpu River bend!

    - True 3D aerial pullback looking north along the Huangpu River bend:
      - LEFT bank (Puxi): Warm golden classical Bund facades (Customs House, Peace Hotel, HSBC).
      - RIGHT bank (Pudong): Towering cool-silver & warm-gold Lujiazui skyline (Oriental Pearl, Jin Mao, Shanghai Tower, SWFC).
      - CENTER: Wide luminous dark-blue Huangpu River carrying the glowing East-Fuxing ferry & diagonal wake
        bridging both shorelines' reflections!
    """
    setup_act_lighting(scene, act=5, enable_volume=False)
    n_frames = scene.frame_end  # 120

    # Vast dark blue Huangpu River flowing south-to-north seamlessly to the night horizon
    build_huangpu_river(
        center=(0.0, 950.0, 0.0),
        width=3600.0,
        length=3200.0,
        animate_frames=(1, n_frames),
        wave_scale=1.6,
        bump_strength=0.24,
    )

    # LEFT bank (Puxi Bund at X = -195m, rotated -82 deg so golden facades face +X across the river!)
    build_bund_waterfront(location=(-195.0, 240.0, 0.0), rotation_z_deg=-82.0, scale=1.15, night_boost=1.2)

    # RIGHT bank (Pudong Lujiazui at X = +220m, rotated -82 deg so promenade faces -X toward river and
    # Oriental Pearl + Big Three spread majestically along the eastern shoreline!)
    build_lujiazui_skyline(location=(235.0, 325.0, 0.0), rotation_z_deg=-82.0, scale=1.02)

    # Ground land shelves & distant dark urban skyline silhouettes behind both banks (prevents floating-island edge!)
    col = ensure_collection("RiverBendBanks")
    m_land = mat_matte("#09131F", roughness=0.92, name="Mat_RiverBendLand")
    m_city_far = mat_matte("#0E1D30", roughness=0.82, name="Mat_FarCityBlock")
    bm_land = bmesh.new()
    bmesh.ops.create_cube(bm_land, size=1.0, matrix=Matrix.Translation((-580.0, 360.0, -0.4)) @ Matrix.Diagonal((740.0, 1400.0, 1.2, 1.0)))
    bmesh.ops.create_cube(bm_land, size=1.0, matrix=Matrix.Translation((610.0, 380.0, -0.4)) @ Matrix.Diagonal((740.0, 1400.0, 1.2, 1.0)))
    ml = bpy.data.meshes.new("RiverBend_LandShelves")
    bm_land.to_mesh(ml)
    bm_land.free()
    ol = bpy.data.objects.new("RiverBend_LandShelves", ml)
    link_obj(ol, col)
    ol.data.materials.append(m_land)

    rng = random.Random(2828)
    bm_far = bmesh.new()
    for _ in range(90):
        side = -1 if rng.random() < 0.5 else 1
        bx = side * rng.uniform(275.0, 620.0)
        by = rng.uniform(-50.0, 950.0)
        bh = rng.uniform(18.0, 75.0)
        bmesh.ops.create_cube(bm_far, size=1.0, matrix=Matrix.Translation((bx, by, bh * 0.5)) @ Matrix.Diagonal((rng.uniform(18, 36), rng.uniform(18, 36), bh, 1.0)))
    mf = bpy.data.meshes.new("RiverBend_FarCity")
    bm_far.to_mesh(mf)
    bm_far.free()
    of = bpy.data.objects.new("RiverBend_FarCity", mf)
    link_obj(of, col)
    of.data.materials.append(m_city_far)

    # Iconic glowing ferry cutting diagonally across the river between the Bund & Lujiazui reflections
    boat = build_distant_ferry(name="GrandBendFerry", location=(-35.0, 195.0, 0.0), rotation_z_deg=24.0, scale=1.35)
    keyframe_transform(boat, 1, location=(-42.0, 185.0, 0.0), interpolation="LINEAR")
    keyframe_transform(boat, n_frames, location=(48.0, 225.0, 0.0), interpolation="LINEAR")

    # 24mm grand aerial camera looking north from south, pulling smoothly backward with steady level horizon
    cam, focus = create_cinema_camera(
        name="Cam_Shot28",
        lens_mm=24.0,
        location=(0.0, -135.0, 125.0),
        target=(5.0, 320.0, 48.0),
        fstop=8.0,
        use_dof=False,
        clip_start=0.5,
        clip_end=4500.0,
    )
    keyframe_transform(cam, 1, location=(0.0, -135.0, 125.0), interpolation="LINEAR")
    keyframe_transform(cam, n_frames, location=(-4.0, -210.0, 142.0), interpolation="LINEAR")
    keyframe_transform(focus, 1, location=(5.0, 320.0, 48.0), interpolation="LINEAR")
    keyframe_transform(focus, n_frames, location=(5.0, 330.0, 46.0), interpolation="LINEAR")
    return cam
