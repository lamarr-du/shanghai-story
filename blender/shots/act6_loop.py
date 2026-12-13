"""Act VI (Shots 29-30) and shared Pudong Binjiang silver-bell reflection scene (Shots 01 & 29)."""
from __future__ import annotations

import math
import random
import bmesh
import bpy
from mathutils import Matrix, Vector

from blender.assets.bike_rider import build_commuter_bike, build_sleeve_and_hand
from blender.assets.landmarks import (
    build_bund_waterfront,
    build_distant_ferry,
    build_huangpu_river,
)
from blender.core.camera import create_cinema_camera, keyframe_transform
from blender.core.lighting import add_light, setup_act_lighting
from blender.core.materials import mat_emissive, mat_matte
from blender.core.scene import damped_step, ensure_collection, link_obj


def _build_pudong_bokeh_backdrop(col: bpy.types.Collection) -> None:
    """Subtle 3D distant riverside lamps & bridge lights behind the bike for true optical bokeh in Shot 29."""
    rng = random.Random(619)
    m_warm = mat_emissive("#FFD288", strength=9.0, name="Mat_BokehWarm")
    m_amber = mat_emissive("#FF9F5A", strength=7.5, name="Mat_BokehAmber")
    m_cool = mat_emissive("#8BC2E8", strength=6.0, name="Mat_BokehCool")

    bm_w, bm_a, bm_c = bmesh.new(), bmesh.new(), bmesh.new()
    for i in range(65):
        x = rng.uniform(-16.0, 16.0)
        y = rng.uniform(5.5, 28.0)
        z = rng.uniform(0.3, 4.2)
        rad = rng.uniform(0.06, 0.16)
        target = bm_w if i % 3 == 0 else (bm_a if i % 3 == 1 else bm_c)
        bmesh.ops.create_icosphere(target, subdivisions=1, radius=rad, matrix=Matrix.Translation((x, y, z)))

    # Dark river parapet wall behind bike so Shot 29 has rich deep-blue depth
    bm_wall = bmesh.new()
    bmesh.ops.create_cube(bm_wall, size=1.0, matrix=Matrix.Translation((0.0, 3.2, 0.45)) @ Matrix.Diagonal((24.0, 0.4, 0.9, 1.0)))

    for name, bm, mat in (
        ("Bokeh_Warm", bm_w, m_warm),
        ("Bokeh_Amber", bm_a, m_amber),
        ("Bokeh_Cool", bm_c, m_cool),
        ("Riverside_Parapet", bm_wall, mat_matte("#101D2E", roughness=0.82, name="Mat_ParapetDark")),
    ):
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        link_obj(obj, col)
        obj.data.materials.append(mat)


def build_bell_bund_scene(scene: bpy.types.Scene, is_opening_shot01: bool) -> bpy.types.Object:
    """Shared 3D waterfront scene for Shot 01 (macro mystery) & Shot 29 (wider reveal).

    Optics layout:
    - Hero dark-green commuter bike parked on Pudong Binjiang near origin; right silver bell dome
      sits near world (0, 0, 1.05).
    - Camera sits on -Y side looking toward +Y at the bell dome, so specular rays reflect back
      toward -Y onto the real 3D Bund waterfront (Customs House clocktower, Peace Hotel, HSBC)
      and animated Huangpu River + passing ferry boat!
    - Identical reflection geometry, identical crescent scratch position, and synchronized sleeve motion.
    """
    setup_act_lighting(scene, act=6, enable_volume=False)
    env_col = ensure_collection("BellScene")

    # 1. Real 3D Bund waterfront positioned behind the camera (Y = -74m, facing +Y toward bell)
    # Slightly elevated (Z = -1.5m) & close enough so Customs House clocktower + golden colonnades
    # span cleanly across the middle arc of the chrome bell dome with river ripples below!
    build_bund_waterfront(location=(0.0, -74.0, -1.0), rotation_z_deg=0.0, scale=1.08, night_boost=1.25)

    # 2. Animated Huangpu River stretching between Bund (-74m) and Pudong shore (-4m)
    build_huangpu_river(
        center=(0.0, -39.0, 0.0),
        width=650.0,
        length=95.0,
        animate_frames=(1, 90),
        wave_scale=2.2,
        bump_strength=0.22,
    )

    # 3. Passing ferry boat on the reflected river (glides gently so reflected water glints move)
    boat = build_distant_ferry(name="ReflectedFerry", location=(-28.0, -44.0, 0.0), rotation_z_deg=0.0, scale=0.85)
    keyframe_transform(boat, 1, location=(-30.0, -44.0, 0.0), interpolation="LINEAR")
    keyframe_transform(boat, 90, location=(-10.0, -44.0, 0.0), interpolation="LINEAR")

    # 4. Distant riverside bokeh backdrop behind the bike (visible in Shot 29's wider frame)
    _build_pudong_bokeh_backdrop(env_col)

    # 5. Hero dark-green commuter bike positioned so its right-hand silver bell lands right near origin
    bike = build_commuter_bike(name="HeroBike", paint_hex="#203F3C", location=(0.0, 0.0, 0.0), rotation_z_deg=0.0)
    bpy.context.view_layer.update()
    bell_root = bike["bell"]["root"]
    bell_world = bell_root.matrix_world.translation.copy()
    target_bell_pos = Vector((0.0, 0.0, 1.05))
    bike["root"].location = target_bell_pos - bell_world
    bpy.context.view_layer.update()

    # Tilt bell gently forward (+16 deg X) so the upper-front chrome dome reflects the Bund
    # clocktower squarely across the center of the dome (instead of hugging the lower rim)!
    bell_root.rotation_euler = (math.radians(16.0), 0.0, 0.0)
    bpy.context.view_layer.update()
    bell_center = bell_root.matrix_world.translation + Vector((0.0, 0.0, 0.014))

    # 6. Warm grazing riverside streetlamp lighting — disable visible_glossy so softbox rectangles
    # NEVER blot out the pure reflected Bund skyline on the mirror chrome bell!
    key_lt = add_light(
        "RiversideKey", "AREA",
        location=(0.55, -0.45, 2.25), rotation_deg=(35.0, 18.0, 0.0),
        energy=18.0, color_hex="#FFE2B3", size=0.65,
    )
    key_lt.visible_glossy = False
    rim_lt = add_light(
        "CoolNightRim", "AREA",
        location=(-0.75, 0.55, 1.85), rotation_deg=(-45.0, -25.0, 0.0),
        energy=10.0, color_hex="#7BA8D9", size=0.9,
    )
    rim_lt.visible_glossy = False

    # 7. Camera: shared sightline direction, macro crop in Shot 01 vs wider reveal in Shot 29
    bell_origin = bell_root.matrix_world.translation.copy()
    if is_opening_shot01:
        # 100mm macro, f/8.0: tightly cropped INSIDE the chrome bell dome (edges & bar outside frame!)
        # Aimed directly at the lower-middle curved reflection band where Customs House clocktower,
        # flanking golden Bund facades, shimmering river ripples & crescent scratch align crisply!
        aim_pt = bell_origin + Vector((0.002, 0.0, 0.010))
        cam_loc_start = aim_pt + Vector((0.0, -0.095, 0.002))
        cam_loc_end = aim_pt + Vector((0.0008, -0.092, 0.002))
        cam, focus = create_cinema_camera(
            name="Cam_Shot01",
            lens_mm=100.0,
            location=cam_loc_start,
            target=aim_pt,
            fstop=8.0,
            use_dof=True,
            clip_start=0.005,
            clip_end=1500.0,
        )
        # Convex mirror virtual image sits at R/2 (~15mm) behind front surface (surface at Y=-0.030 -> virtual at Y=-0.015)
        focus.location = aim_pt + Vector((0.0, -0.015, 0.0))
        keyframe_transform(cam, 1, location=cam_loc_start)
        keyframe_transform(cam, 60, location=cam_loc_start.lerp(cam_loc_end, 0.7))
        keyframe_transform(cam, 90, location=cam_loc_end)
    else:
        # Shot 29: same reflection sightline, wider framing revealing full bell, green handlebar, grip & bokeh!
        aim_pt = bell_origin + Vector((0.016, 0.0, 0.010))
        cam_loc_start = aim_pt + Vector((0.008, -0.245, 0.014))
        cam_loc_end = aim_pt + Vector((0.012, -0.265, 0.016))
        cam, focus = create_cinema_camera(
            name="Cam_Shot29",
            lens_mm=65.0,
            location=cam_loc_start,
            target=aim_pt,
            fstop=2.8,
            use_dof=True,
            clip_start=0.005,
            clip_end=1500.0,
        )
        focus.location = bell_origin + Vector((0.0, -0.015, 0.012))
        keyframe_transform(cam, 1, location=cam_loc_start)
        keyframe_transform(cam, 90, location=cam_loc_end)

    # 8. Grey cotton jacket sleeve + hand (shared character element)
    arm = build_sleeve_and_hand(name="RiderSleeve", jacket_hex="#959B97")
    arm_root = arm["root"]
    thumb_pivot = arm["thumb_pivot"]

    if is_opening_shot01:
        # Shot 01: Frames 1-58 clear reflection; Frames 58-90 grey sleeve sweeps right-to-left
        # directly across lens to form a natural physical dark cloth wipe transition to Shot 02!
        p_wait = bell_origin + Vector((0.36, -0.056, 0.014))
        p_mid = bell_origin + Vector((0.04, -0.052, 0.012))
        p_cover = bell_origin + Vector((-0.09, -0.050, 0.010))
        arm_root.rotation_euler = (math.radians(8.0), math.radians(-12.0), math.radians(175.0))
        keyframe_transform(arm_root, 1, location=p_wait)
        keyframe_transform(arm_root, 58, location=p_wait)
        keyframe_transform(arm_root, 76, location=p_mid)
        keyframe_transform(arm_root, 90, location=p_cover)
    else:
        # Shot 29: Sleeve sweeps gracefully past bell and hand settles firmly onto right leather grip
        # positioned naturally along the handlebar to the right so bell + green bar stay crisp & open!
        p_start = bell_origin + Vector((0.24, -0.025, 0.055))
        p_pass = bell_origin + Vector((0.18, -0.012, 0.012))
        p_grip = bell_origin + Vector((0.155, -0.005, -0.024))
        rot_start = (math.radians(-14.0), math.radians(-10.0), math.radians(162.0))
        rot_grip = (math.radians(-18.0), math.radians(-8.0), math.radians(152.0))
        keyframe_transform(arm_root, 1, location=p_start, rotation_euler=rot_start)
        keyframe_transform(arm_root, 32, location=p_pass, rotation_euler=rot_grip)
        keyframe_transform(arm_root, 55, location=p_grip, rotation_euler=rot_grip)
        keyframe_transform(arm_root, 90, location=p_grip, rotation_euler=rot_grip)

        # Thumb rests until frame 74 (01:54.5 distant bell), then lifts onto bell striker lever
        keyframe_transform(thumb_pivot, 1, rotation_euler=(0.0, 0.0, 0.0))
        keyframe_transform(thumb_pivot, 73, rotation_euler=(0.0, 0.0, 0.0))
        keyframe_transform(thumb_pivot, 86, rotation_euler=(math.radians(12.0), math.radians(-10.0), math.radians(26.0)))
        keyframe_transform(thumb_pivot, 90, rotation_euler=(math.radians(10.0), math.radians(-8.0), math.radians(24.0)))

    return cam


def build_shot_29(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 29 (01:52-01:55, 3s): Reveal that opening reflection was the silver bicycle bell."""
    return build_bell_bund_scene(scene, is_opening_shot01=False)
