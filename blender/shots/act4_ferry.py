"""Act IV (Shots 19-22): 去坐轮渡 — Waibaidu Bridge, Bund window, boarding, ferry half-step."""
from __future__ import annotations

import math
import bmesh
import bpy
from mathutils import Matrix, Vector

from blender.assets.bike_rider import WHEEL_RADIUS, build_commuter_bike, build_commuter_figure
from blender.assets.landmarks import (
    build_bund_waterfront,
    build_distant_ferry,
    build_ferry_deck,
    build_huangpu_river,
    build_lujiazui_skyline,
)
from blender.core.camera import create_aim_and_focus_rig, create_cinema_camera, keyframe_transform
from blender.core.lighting import add_light, setup_act_lighting
from blender.core.materials import mat_emissive, mat_matte, mat_painted_metal, mat_wood
from blender.core.scene import damped_step, ensure_collection, link_obj


def _mesh_from_bm(name: str, bm: bmesh.types.BMesh, mat, col, parent=None, smooth: bool = False) -> bpy.types.Object:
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


def _add_beam(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, w: float = 0.24) -> None:
    seg = p1 - p0
    if seg.length < 1e-5:
        return
    mid = (p0 + p1) * 0.5
    mat = Matrix.Translation(mid) @ seg.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((w, w, seg.length, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def build_shot_19(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 19 (01:12-01:16, 4s / 120f, 35mm): 车铃又出现了 — Waibaidu Bridge steel trusses & walking our green bike."""
    setup_act_lighting(scene, act=4, enable_volume=False)
    col = ensure_collection("WaibaiduBridge")
    n_frames = scene.frame_end  # 120

    m_steel = mat_painted_metal("#344454", roughness=0.48, metallic=0.72, name="Mat_WaibaiduSteel")
    m_deck = mat_matte("#27313C", roughness=0.78, name="Mat_BridgeWalkway")
    m_lamp = mat_emissive("#FFCC82", strength=10.0, name="Mat_BridgeLamp")

    # Warm dusk sun slanting across steel trusses + cool twilight fill
    add_light("WaibaiduDuskSun", "SUN", location=(0, 0, 30), rotation_deg=(79.0, 0.0, 118.0), energy=3.2, color_hex="#FFB876", size=2.2)

    # Suzhou Creek water gleaming below the bridge
    build_huangpu_river(center=(15.0, 12.0, -4.5), width=260.0, length=120.0, animate_frames=(1, n_frames))

    # 1. Iconic steel Pratt truss spans of Waibaidu Bridge along +X (with 3 foreground diagonal wipe beams!)
    bm_st = bmesh.new()
    bm_dk = bmesh.new()
    bmesh.ops.create_cube(bm_dk, size=1.0, matrix=Matrix.Translation((8.0, 0.0, -0.15)) @ Matrix.Diagonal((48.0, 4.2, 0.3, 1)))
    # Build two parallel steel truss walls (near Y=-1.8m, far Y=+1.9m)
    span_step = 4.6
    for y_side in (-1.8, 1.9):
        for i in range(-2, 9):
            x0 = i * span_step
            x1 = (i + 1) * span_step
            h0 = 4.8 + 0.5 * math.sin(i * 0.45)
            h1 = 4.8 + 0.5 * math.sin((i + 1) * 0.45)
            # Vertical post, top chord, bottom chord & iconic diagonal X-braces!
            _add_beam(bm_st, Vector((x0, y_side, 0)), Vector((x0, y_side, h0)), 0.24)
            _add_beam(bm_st, Vector((x0, y_side, h0)), Vector((x1, y_side, h1)), 0.26)
            _add_beam(bm_st, Vector((x0, y_side, 0.1)), Vector((x1, y_side, 0.1)), 0.22)
            _add_beam(bm_st, Vector((x0, y_side, 0.2)), Vector((x1, y_side, h1)), 0.20)
            _add_beam(bm_st, Vector((x1, y_side, 0.2)), Vector((x0, y_side, h0)), 0.16)
    # Overhead cross-portal girders
    for i in range(-2, 9):
        x0 = i * span_step
        h0 = 4.8 + 0.5 * math.sin(i * 0.45)
        _add_beam(bm_st, Vector((x0, -1.8, h0)), Vector((x0, 1.9, h0)), 0.22)
    _mesh_from_bm("Waibaidu_Trusses", bm_st, m_steel, col)
    _mesh_from_bm("Waibaidu_Deck", bm_dk, m_deck, col)

    # 2. Returning hero grey-jacketed commuter walking beside our dark-green bike along +X!
    bike = build_commuter_bike("BridgeBike", paint_hex="#203F3C", location=(0.0, 0.2, 0.0), rotation_z_deg=-90.0)
    rider = build_commuter_figure("BridgeRider", jacket_hex="#9AA09C", pants_hex="#202B3A", height=1.73, location=(-0.3, 0.65, 0.0), rotation_z_deg=-90.0)
    rider["arm_r"][0].rotation_euler = (math.radians(30), 0, math.radians(15))

    for f in range(1, n_frames + 1, 2):
        t = (f - 1) / 30.0
        dist = t * 2.55  # Calm natural walking speed (~2.5 m/s -> 10.2m across 2.2 truss bays)
        keyframe_transform(bike["root"], f, location=(dist, 0.2, 0.0), rotation_euler=(0, 0, math.radians(-90)), interpolation="LINEAR")
        keyframe_transform(bike["wheel_front"], f, rotation_euler=(-dist / WHEEL_RADIUS, 0, 0), interpolation="LINEAR")
        keyframe_transform(bike["wheel_rear"], f, rotation_euler=(-dist / WHEEL_RADIUS, 0, 0), interpolation="LINEAR")
        # Ground-locked walking stride synced to dist
        phase = dist * 2.8
        bob = 0.022 * abs(math.sin(phase))
        keyframe_transform(rider["root"], f, location=(dist - 0.3, 0.65, bob), rotation_euler=(0, 0, math.radians(-90)), interpolation="LINEAR")
        keyframe_transform(rider["leg_l"], f, rotation_euler=(math.radians(22 * math.sin(phase)), 0, 0), interpolation="LINEAR")
        keyframe_transform(rider["leg_r"], f, rotation_euler=(math.radians(-22 * math.sin(phase)), 0, 0), interpolation="LINEAR")

    # 3. 35mm parallel tracking camera outside near truss wall (Y = -2.65m) so steel diagonals sweep past rhythmically!
    cam, focus = create_cinema_camera(
        name="Cam_Shot19",
        lens_mm=35.0,
        location=(-0.5, -2.65, 1.35),
        target=(0.3, 0.35, 1.15),
        fstop=4.0,
        use_dof=True,
        clip_start=0.05,
        clip_end=500.0,
    )
    keyframe_transform(cam, 1, location=(-0.4, -2.65, 1.35), interpolation="LINEAR")
    keyframe_transform(cam, n_frames, location=(9.8, -2.65, 1.35), interpolation="LINEAR")
    keyframe_transform(focus, 1, location=(0.2, 0.35, 1.15), interpolation="LINEAR")
    keyframe_transform(focus, n_frames, location=(10.4, 0.35, 1.15), interpolation="LINEAR")
    return cam


def build_shot_20(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 20 (01:16-01:20, 4s / 120f, 35mm): 外滩先亮了一扇窗 — Customs House dusk, first window illuminates."""
    setup_act_lighting(scene, act=4, enable_volume=False)
    col = ensure_collection("BundDusk")
    n_frames = scene.frame_end  # 120

    # Last dying golden sunset light grazing only the upper cornice & clocktower!
    add_light("BundLastSunset", "SUN", location=(0, 0, 60), rotation_deg=(81.0, 0.0, 65.0), energy=3.8, color_hex="#FFAA62", size=2.0)

    # Full Puxi Bund waterfront (dimmed night_boost=0.25 so it's twilight before full night illumination!)
    build_bund_waterfront(location=(0.0, 46.0, 0.0), rotation_z_deg=180.0, scale=1.0, night_boost=0.22)

    # ONE single bright warm ground-floor interior window illuminating FIRST on the Customs House facade!
    bm_fw = bmesh.new()
    bmesh.ops.create_cube(bm_fw, size=1.0, matrix=Matrix.Translation((-6.15, 45.6, 5.2)) @ Matrix.Diagonal((2.5, 0.35, 3.0, 1)))
    m_first = mat_emissive("#FFD282", strength=11.0, name="Mat_FirstLitWindow")
    _mesh_from_bm("FirstIlluminatedWindow", bm_fw, m_first, col)

    # Near foreground Bund stone colonnade pillar sliding off-left at start (matching Shot 19 steel beam wipe!)
    bm_col = bmesh.new()
    bmesh.ops.create_cone(bm_col, cap_ends=True, segments=24, radius1=0.65, radius2=0.62, depth=14.0, matrix=Matrix.Translation((-4.8, -19.5, 7.0)))
    _mesh_from_bm("ForegroundBundColumn", bm_col, mat_matte("#5D5045", roughness=0.78, name="Mat_BundNearColumn"), col, smooth=True)

    # Street paving
    bm_st = bmesh.new()
    bmesh.ops.create_grid(bm_st, x_segments=6, y_segments=6, size=180.0, matrix=Matrix.Translation((0, 10, 0)))
    _mesh_from_bm("BundStreet", bm_st, mat_matte("#262D35", roughness=0.75, name="Mat_BundStreet"), col)

    # 35mm low street-level tracking pan framing the FULL Customs House clocktower + first glowing ground window!
    cam, focus = create_cinema_camera(
        name="Cam_Shot20",
        lens_mm=35.0,
        location=(-6.5, -24.0, 2.2),
        target=(-1.5, 46.0, 34.0),
        fstop=5.6,
        use_dof=False,
        clip_start=0.1,
        clip_end=800.0,
    )
    keyframe_transform(cam, 1, location=(-6.5, -24.0, 2.2))
    keyframe_transform(cam, n_frames, location=(4.5, -20.0, 2.6))
    keyframe_transform(focus, 1, location=(-2.0, 46.0, 30.0))
    keyframe_transform(focus, n_frames, location=(0.0, 46.0, 44.0))
    return cam


def build_shot_21(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 21 (01:20-01:23, 3s / 90f, 50mm): 车轮上船 — Boarding East-Fuxing ferry over beveled steel gangplank seam."""
    setup_act_lighting(scene, act=4, enable_volume=False)
    col = ensure_collection("FerryBoarding")
    n_frames = scene.frame_end  # 90

    m_pier = mat_matte("#2E3740", roughness=0.78, name="Mat_BoardingPier")
    m_deck = mat_painted_metal("#24303B", roughness=0.62, metallic=0.45, name="Mat_BoardingDeck")
    m_seam = mat_painted_metal("#D4983E", roughness=0.48, metallic=0.35, name="Mat_GangplankWarningStripe")
    m_rail = mat_painted_metal("#384B5D", roughness=0.42, metallic=0.72, name="Mat_BoardingRail")

    add_light("BoardingLamp", "AREA", location=(0.5, 1.5, 3.6), rotation_deg=(-12, 0, 0), energy=140.0, color_hex="#FFD28A", size=2.2)

    # 1. Pier apron (Y < 0), beveled yellow-striped steel gangplank seam (Y = 0), and ferry steel deck (Y > 0)!
    bm_p = bmesh.new()
    bmesh.ops.create_cube(bm_p, size=1.0, matrix=Matrix.Translation((0, -4.5, -0.15)) @ Matrix.Diagonal((8.0, 9.0, 0.3, 1)))
    _mesh_from_bm("PierApron", bm_p, m_pier, col)

    bm_d = bmesh.new()
    bmesh.ops.create_cube(bm_d, size=1.0, matrix=Matrix.Translation((0, 4.5, -0.15)) @ Matrix.Diagonal((8.0, 9.0, 0.3, 1)))
    _mesh_from_bm("FerryBoardingDeck", bm_d, m_deck, col)

    # Beveled steel seam plate at Y = 0.0
    bm_sm = bmesh.new()
    bmesh.ops.create_cube(bm_sm, size=1.0, matrix=Matrix.Translation((0, 0.0, 0.015)) @ Matrix.Diagonal((7.8, 0.28, 0.032, 1)))
    _mesh_from_bm("GangplankSeam", bm_sm, m_seam, col)

    bm_rl = bmesh.new()
    for ry in range(-3, 7, 2):
        bmesh.ops.create_cube(bm_rl, size=1.0, matrix=Matrix.Translation((1.8, ry, 0.6)) @ Matrix.Diagonal((0.08, 0.08, 1.2, 1)))
    bmesh.ops.create_cube(bm_rl, size=1.0, matrix=Matrix.Translation((1.8, 1.5, 1.15)) @ Matrix.Diagonal((0.08, 12.0, 0.08, 1)))
    _mesh_from_bm("BoardingGuardrail", bm_rl, m_rail, col)

    # 2. Hero dark-green bike + commuter pushing smoothly from pier onto ferry deck!
    #    Timed strictly to score.py seams(81): front wheel hits Y=0 at t=1.0s (frame 30),
    #    rear wheel (wheelbase 1.06m behind) hits Y=0 at t=1.75s (frame 53) -> speed = 1.06 / 0.75 = 1.413 m/s!
    speed = 1.06 / 0.75
    bike = build_commuter_bike("BoardBike", paint_hex="#203F3C", location=(0.0, -1.94, 0.0), rotation_z_deg=0.0)
    rider = build_commuter_figure("BoardRider", jacket_hex="#9AA09C", pants_hex="#202B3A", height=1.73, location=(-0.48, -2.2, 0.0), rotation_z_deg=0.0)
    # Companion ahead on deck looking back warmly
    ahead = build_commuter_figure("BoardAhead", jacket_hex="#7A6552", pants_hex="#1E2836", cap=True, height=1.72, location=(0.25, 1.65, 0.0), rotation_z_deg=15.0)
    keyframe_transform(ahead["head"], 1, rotation_euler=(0, 0, math.radians(-20)))
    keyframe_transform(ahead["head"], 55, rotation_euler=(0, 0, math.radians(-58)))

    for f in range(1, n_frames + 1, 2):
        t = (f - 1) / 30.0
        # Decelerates gently after rear wheel clears seam (t > 2.1s)
        s_lin = t * speed if t < 2.15 else (2.15 * speed + (t - 2.15) * speed * 0.45)
        y_center = -0.53 - 1.0 * speed + s_lin  # Front axle at Y = y_center + 0.53 hits Y=0 at t=1.0s!
        # Subtle physical tire bump over the beveled seam at t=1.0s & t=1.75s!
        bump_f = math.exp(-((t - 1.00) * 14.0) ** 2)
        bump_r = math.exp(-((t - 1.75) * 14.0) ** 2)
        dz = 0.018 * (bump_f + bump_r)
        pitch = math.radians(1.6 * (bump_f - bump_r))
        keyframe_transform(bike["root"], f, location=(0.0, y_center, dz), rotation_euler=(pitch, 0.0, 0.0), interpolation="LINEAR")
        keyframe_transform(bike["wheel_front"], f, rotation_euler=(-s_lin / WHEEL_RADIUS, 0, 0), interpolation="LINEAR")
        keyframe_transform(bike["wheel_rear"], f, rotation_euler=(-s_lin / WHEEL_RADIUS, 0, 0), interpolation="LINEAR")
        ph = s_lin * 2.8
        keyframe_transform(rider["root"], f, location=(-0.48, y_center - 0.25, 0.018 * abs(math.sin(ph))), interpolation="LINEAR")
        keyframe_transform(rider["leg_l"], f, rotation_euler=(math.radians(20 * math.sin(ph)), 0, 0), interpolation="LINEAR")
        keyframe_transform(rider["leg_r"], f, rotation_euler=(math.radians(-20 * math.sin(ph)), 0, 0), interpolation="LINEAR")

    # 3. 50mm low wheel-level side-rear tracking shot following the wheels cleanly across the glowing yellow seam!
    cam, focus = create_cinema_camera(
        name="Cam_Shot21",
        lens_mm=50.0,
        location=(1.35, -1.9, 0.58),
        target=(0.0, -0.4, 0.45),
        fstop=2.8,
        use_dof=True,
        clip_start=0.05,
        clip_end=300.0,
    )
    keyframe_transform(cam, 1, location=(1.35, -2.1, 0.58))
    keyframe_transform(cam, n_frames, location=(1.25, 0.9, 0.62))
    keyframe_transform(focus, 1, location=(0.0, -0.7, 0.42))
    keyframe_transform(focus, n_frames, location=(0.0, 1.6, 0.48))
    return cam


def build_shot_22(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 22 (01:23-01:28, 5s / 150 frames): 往边上挪半步 — Half-step aboard East-Fuxing ferry.

    - Ferry_Root carries deck, railings, passengers, bike & camera with gentle river wave pitch/roll;
      Lujiazui skyline & Huangpu River remain anchored in world space.
    - 40mm f/1.8 locked tightly on foreground commuter shoulder & bike handlebar (zero frontal uncanny face;
      rich Lujiazui bokeh behind).
    - Choreography timed to frame 135 (global 2625 / 01:27.5 musical silence):
      0.0-2.0s sway -> 2.0-2.7s slight backward glance anticipation -> 2.7-4.5s half-step left +
      handlebar turn + settle with 2nd-order damping -> 4.5-5.0s sightline opens cleanly!
    """
    setup_act_lighting(scene, act=4, enable_volume=False)
    n_frames = scene.frame_end  # 150

    # 1. Anchored world: Huangpu River + Lujiazui skyline across the water
    build_huangpu_river(
        center=(0.0, 230.0, 0.0),
        width=1600.0,
        length=620.0,
        animate_frames=(1, n_frames),
        wave_scale=2.0,
        bump_strength=0.26,
    )
    build_lujiazui_skyline(location=(-20.0, 465.0, 0.0), rotation_z_deg=0.0, scale=1.0)
    passing = build_distant_ferry(name="MidRiverBoat", location=(-110.0, 220.0, 0.0), scale=0.95)
    keyframe_transform(passing, 1, location=(-110.0, 220.0, 0.0), interpolation="LINEAR")
    keyframe_transform(passing, n_frames, location=(-55.0, 220.0, 0.0), interpolation="LINEAR")

    # 2. Moving Ferry_Root (deck surface at Z=1.35m above waterline, gliding gently forward & slightly right)
    ferry = build_ferry_deck(name="Ferry_Root", location=(0.0, 0.0, 1.35))
    ferry_root = ferry["root"]

    # Animate gentle ferry forward cruise + natural low-frequency river pitch/roll/heave
    for f in range(1, n_frames + 1, 5):
        t = (f - 1) / 30.0
        fy = t * 2.6
        fx = t * 0.45
        fz = 1.35 + 0.028 * math.sin(t * 1.65)
        pitch = math.radians(0.55 * math.sin(t * 1.35 + 0.4))
        roll = math.radians(0.45 * math.cos(t * 1.10))
        keyframe_transform(ferry_root, f, location=(fx, fy, fz), rotation_euler=(pitch, roll, 0.0))

    # 3. Warm ferry cabin light behind commuters + cool river sky rim from front
    cabin_key = add_light(
        "FerryCabinWarm", "AREA",
        location=(0.2, -0.4, 2.38), rotation_deg=(-22.0, 0.0, 0.0),
        energy=65.0, color_hex="#FFCA7E", size=1.4,
    )
    cabin_key.parent = ferry_root

    rim_river = add_light(
        "RiverRimCool", "AREA",
        location=(0.0, 3.6, 2.1), rotation_deg=(-72.0, 0.0, 180.0),
        energy=45.0, color_hex="#82B2E0", size=2.4,
    )
    rim_river.parent = ferry_root

    rim_gold = add_light(
        "SkylineRimWarm", "AREA",
        location=(1.8, 3.4, 1.9), rotation_deg=(-68.0, 0.0, 155.0),
        energy=55.0, color_hex="#FFBA6A", size=1.6,
    )
    rim_gold.parent = ferry_root

    # 4. Foreground Commuter #1 (left-center, tan/stone short jacket + commuter cap, standing beside bike)
    # Facing mostly forward (+Y, slight 3/4 right turn) so we see back/shoulder silhouette, NEVER frontal uncanny face!
    c1 = build_commuter_figure(
        name="FerryCommuter1",
        jacket_hex="#8C745D",
        pants_hex="#202B3A",
        cap=True,
        cap_hex="#2A3A44",
        height=1.74,
        location=(-0.18, 1.38, 0.0),
        rotation_z_deg=-10.0,
    )
    c1["root"].parent = ferry_root
    # Rest arms forward toward bike handlebar
    c1["arm_l"][0].rotation_euler = (math.radians(28.0), 0.0, math.radians(-8.0))
    c1["arm_l"][1].rotation_euler = (math.radians(32.0), 0.0, 0.0)
    c1["arm_r"][0].rotation_euler = (math.radians(34.0), 0.0, math.radians(10.0))
    c1["arm_r"][1].rotation_euler = (math.radians(38.0), 0.0, 0.0)

    # Commuter's dark-green bicycle parked right in front/side of them
    bike = build_commuter_bike(name="FerryBike", paint_hex="#203F3C", location=(0.02, 1.82, 0.0), rotation_z_deg=-18.0)
    bike["root"].parent = ferry_root

    # Foreground Commuter #2 (right edge silhouette framing the narrow river slit)
    c2 = build_commuter_figure(
        name="FerryCommuter2",
        jacket_hex="#2A3A4E",
        pants_hex="#182230",
        hair_bun=True,
        height=1.66,
        location=(0.56, 1.18, 0.0),
        rotation_z_deg=14.0,
    )
    c2["root"].parent = ferry_root

    # 5. Choreograph "half-step aside" with anticipation, weight shift, and 2nd-order damping
    # Timeline (5.0s = 150 frames):
    # - 0.00..1.90s (f 1..58): calm ferry stance
    # - 1.90..2.60s (f 58..79): slight backward-right glance (head turns ~32 deg, torso ~8 deg)
    # - 2.60..4.50s (f 79..136): half-step left (dx = -0.48m), body weight shift, bike rolled & turned left (+16 deg)
    # - 4.50..5.00s (f 136..150): settled calmly as gap opens at 01:27.5 (f=135)
    for f in range(1, n_frames + 1, 2):
        t = (f - 1) / 30.0
        # Anticipation glance curve: rises 1.85..2.55, holds briefly, returns 3.4..4.3
        glance_in = damped_step(t, 1.85, 2.55, overshoot=0.05)
        glance_out = damped_step(t, 3.35, 4.35, overshoot=0.02)
        glance = max(0.0, glance_in - 0.72 * glance_out)

        # Half-step weight shift & bike push: 2.55..4.45s (completes cleanly at 4.5s = 01:27.5!)
        step_u = damped_step(t, 2.55, 4.45, overshoot=0.035)
        # Step vertical bob during foot transfer (peaks around mid-step t=3.45s)
        step_bob = 0.024 * math.sin(math.pi * min(1.0, max(0.0, (t - 2.55) / 1.75)))
        # Subtle breathing / ship balance sway
        sway = 0.008 * math.sin(t * 2.2)

        # Commuter 1 moves left (-0.18 -> -0.68) and slightly forward (+0.10)
        c1_x = -0.18 - 0.50 * step_u + sway
        c1_y = 1.38 + 0.12 * step_u
        c1_z = step_bob
        c1_yaw = math.radians(-10.0 + 18.0 * step_u)
        keyframe_transform(c1["root"], f, location=(c1_x, c1_y, c1_z), rotation_euler=(0.0, 0.0, c1_yaw))

        # Torso leans gently into the step & turns slightly during glance
        torso_roll = math.radians(4.5 * math.sin(math.pi * min(1.0, step_u)))
        torso_yaw = math.radians(-10.0 * glance + 6.0 * step_u)
        keyframe_transform(c1["torso"], f, rotation_euler=(math.radians(3.0 * step_u), torso_roll, torso_yaw))

        # Head glance (never showing full face — stays within ~3/4 back profile!)
        head_yaw = math.radians(-30.0 * glance)
        head_pitch = math.radians(-4.0 * glance)
        keyframe_transform(c1["head"], f, rotation_euler=(head_pitch, 0.0, head_yaw))

        # Leg step swing (left leg steps out first, right leg follows)
        leg_l_pitch = math.radians(16.0 * math.sin(math.pi * min(1.0, max(0.0, (t - 2.55) / 1.1))))
        leg_r_pitch = math.radians(12.0 * math.sin(math.pi * min(1.0, max(0.0, (t - 3.25) / 1.1))))
        keyframe_transform(c1["leg_l"], f, rotation_euler=(leg_l_pitch, 0.0, 0.0))
        keyframe_transform(c1["leg_r"], f, rotation_euler=(leg_r_pitch, 0.0, 0.0))

        # Commuter 1's bicycle shifts forward-left with true wheel roll & handlebar steering turn!
        bk_x = 0.02 - 0.52 * step_u
        bk_y = 1.82 + 0.24 * step_u
        bk_yaw = math.radians(-18.0 + 22.0 * step_u)
        keyframe_transform(bike["root"], f, location=(bk_x, bk_y, 0.0), rotation_euler=(0.0, 0.0, bk_yaw))

        # Handlebar steers left then settles back smoothly
        steer_ang = math.radians(16.0 * math.sin(math.pi * min(1.0, step_u * 1.05)) + 6.0 * step_u)
        keyframe_transform(bike["steer"], f, rotation_euler=(0.0, 0.0, steer_ang))

        # True wheel rotation angle = travel distance / WHEEL_RADIUS
        dist_m = math.hypot(0.52 * step_u, 0.24 * step_u)
        wheel_ang = -dist_m / WHEEL_RADIUS
        keyframe_transform(bike["wheel_front"], f, rotation_euler=(wheel_ang, 0.0, 0.0))
        keyframe_transform(bike["wheel_rear"], f, rotation_euler=(wheel_ang, 0.0, 0.0))

        # Right commuter shifts very gently right for natural breathing life
        c2_x = 0.56 + 0.09 * damped_step(t, 1.5, 4.8, overshoot=0.0)
        keyframe_transform(c2["root"], f, location=(c2_x, 1.18, 0.0), rotation_euler=(0.0, 0.0, math.radians(14.0)))

    # 6. Camera (38mm f/2.0) standing behind commuters on Ferry_Root: frames shoulders, jacket,
    # dark-green handlebar & railing on left/right with a narrow slit of Lujiazui bokeh between!
    cam, aim, dof = create_aim_and_focus_rig(
        name="Cam_Shot22",
        lens_mm=38.0,
        location=(0.14, -0.22, 1.38),
        aim_target=(0.12, 80.0, 4.5),
        focus_point=(-0.10, 1.38, 1.28),
        fstop=2.0,
        clip_start=0.05,
        clip_end=3000.0,
    )
    cam.parent = ferry_root
    aim.parent = ferry_root
    dof.parent = ferry_root

    # Subtle forward lean as the gap opens in the last 1.5s; DOF stays near foreground shoulder & bike!
    keyframe_transform(cam, 1, location=(0.14, -0.22, 1.38))
    keyframe_transform(cam, 95, location=(0.14, -0.14, 1.38))
    keyframe_transform(cam, 150, location=(0.16, 0.14, 1.40))

    keyframe_transform(dof, 1, location=(-0.10, 1.38, 1.28))
    keyframe_transform(dof, 135, location=(-0.48, 1.48, 1.28))
    keyframe_transform(dof, 150, location=(-0.52, 1.50, 1.28))

    return cam
