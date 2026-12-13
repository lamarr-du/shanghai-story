"""Procedural Match Cut screen-space (NDC) projection, alignment, and verification tools."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Sequence

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

from .scene import ROOT_DIR

MATCHCUT_DIR = ROOT_DIR / "work" / "matchcut"


def world_to_ndc(
    scene: bpy.types.Scene,
    cam: bpy.types.Object,
    world_pt: Sequence[float],
) -> tuple[float, float, float]:
    """Project a 3D world point into camera normalized device coordinates (u, v, depth).

    u in [0, 1] left-to-right, v in [0, 1] bottom-to-top, depth > 0 in front of camera.
    """
    co = world_to_camera_view(scene, cam, Vector(world_pt))
    return (float(co.x), float(co.y), float(co.z))


def screen_angle_deg(
    scene: bpy.types.Scene,
    cam: bpy.types.Object,
    p0: Sequence[float],
    p1: Sequence[float],
) -> float:
    """Compute screen-space angle (degrees) of segment p0->p1 accounting for 16:9 aspect ratio."""
    u0, v0, _ = world_to_ndc(scene, cam, p0)
    u1, v1, _ = world_to_ndc(scene, cam, p1)
    aspect = scene.render.resolution_x / max(1, scene.render.resolution_y)
    return math.degrees(math.atan2(v1 - v0, (u1 - u0) * aspect))


def ray_point_from_ndc(
    scene: bpy.types.Scene,
    cam: bpy.types.Object,
    u: float,
    v: float,
    depth: float,
) -> Vector:
    """Invert camera projection: return 3D world point at distance `depth` along camera ray (u, v).

    Used for Shot 15 (M50 parallax red threads distributed in depth z_i in [2m, 8m] that
    converge into a single collar arc at the pause camera viewpoint) and Match Cut anchoring.
    """
    frame = cam.data.view_frame(scene=scene)
    # view_frame corners in camera local space: [top-right, bottom-right, bottom-left, top-left]
    tr, br, bl, tl = frame
    # Bilinear interpolation on the near view-frame plane
    bottom = bl.lerp(br, u)
    top = tl.lerp(tr, u)
    local_dir = bottom.lerp(top, v)
    # Scale local_dir so camera-space -Z equals `depth`
    scale = depth / max(1e-6, -local_dir.z)
    local_pt = local_dir * scale
    return cam.matrix_world @ local_pt


def save_anchor(name: str, payload: dict) -> Path:
    """Persist computed screen-space anchor data for downstream Match Cut shots."""
    MATCHCUT_DIR.mkdir(parents=True, exist_ok=True)
    path = MATCHCUT_DIR / f"{name}.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def load_anchor(name: str) -> dict | None:
    path = MATCHCUT_DIR / f"{name}.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
