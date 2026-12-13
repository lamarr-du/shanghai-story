"""Act V (Shots 23-28): 灯火过江 — Lujiazui reveal, disembark, Nanpu spiral, Astronomy Museum, Bund+Pudong."""
from __future__ import annotations

import math
import bpy

from blender.assets.landmarks import (
    build_distant_ferry,
    build_ferry_deck,
    build_huangpu_river,
    build_lujiazui_skyline,
)
from blender.core.camera import create_cinema_camera, keyframe_transform
from blender.core.lighting import add_light, setup_act_lighting
from blender.core.scene import damped_step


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
