"""Full-frame 36mm cinema camera rig, Focus_Target Empty DOF binding, and motion helpers."""
from __future__ import annotations

import math
from typing import Sequence
import bpy
from mathutils import Vector

from .scene import ensure_collection, link_obj


def create_cinema_camera(
    name: str = "MainCam",
    lens_mm: float = 35.0,
    location: Sequence[float] = (0.0, -5.0, 1.6),
    target: Sequence[float] = (0.0, 0.0, 1.5),
    fstop: float = 4.0,
    use_dof: bool = True,
    clip_start: float = 0.01,
    clip_end: float = 5000.0,
    track_target: bool = True,
    roll_deg: float = 0.0,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Create a 36mm full-frame camera paired with a Focus_Target Empty.

    Returns (cam_obj, focus_target_empty).
    If track_target is True, the camera tracks Focus_Target via TRACK_TO constraint
    so animating camera location and target produces natural optical framing.
    """
    cam_col = ensure_collection("CameraRig")

    cam_data = bpy.data.cameras.new(name=f"{name}_Data")
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.sensor_width = 36.0  # Full-frame 35mm cinema standard
    cam_data.lens = float(lens_mm)
    cam_data.clip_start = float(clip_start)
    cam_data.clip_end = float(clip_end)

    cam_obj = bpy.data.objects.new(name, cam_data)
    link_obj(cam_obj, cam_col)
    cam_obj.location = Vector(location)

    focus_empty = bpy.data.objects.new(f"{name}_FocusTarget", None)
    focus_empty.empty_display_type = "PLAIN_AXES"
    focus_empty.empty_display_size = 0.25
    link_obj(focus_empty, cam_col)
    focus_empty.location = Vector(target)

    # Bind physical Depth of Field to Focus_Target Empty
    cam_data.dof.use_dof = bool(use_dof)
    cam_data.dof.focus_object = focus_empty
    cam_data.dof.aperture_fstop = float(fstop)
    cam_data.dof.aperture_blades = 7
    cam_data.dof.aperture_ratio = 1.0

    if track_target:
        con = cam_obj.constraints.new(type="TRACK_TO")
        con.target = focus_empty
        con.track_axis = "TRACK_NEGATIVE_Z"
        con.up_axis = "UP_Y"
    else:
        direction = Vector(target) - Vector(location)
        rot_quat = direction.to_track_quat("-Z", "Y")
        cam_obj.rotation_euler = rot_quat.to_euler()
        if roll_deg:
            cam_obj.rotation_euler.rotate_axis("Z", math.radians(roll_deg))

    bpy.context.scene.camera = cam_obj
    return cam_obj, focus_empty


def create_aim_and_focus_rig(
    name: str = "MainCam",
    lens_mm: float = 40.0,
    location: Sequence[float] = (0.0, -5.0, 1.6),
    aim_target: Sequence[float] = (0.0, 10.0, 1.6),
    focus_point: Sequence[float] = (0.0, 1.0, 1.4),
    fstop: float = 2.0,
    clip_start: float = 0.01,
    clip_end: float = 5000.0,
) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    """Create camera with SEPARATE Aim_Target and Focus_Target empties.

    Essential for rack-focus shots (e.g. Shot 05, 11, 18, 22) where the camera
    aims toward the horizon/skyline while focusing tightly on a foreground object.
    Returns (cam_obj, aim_empty, focus_empty).
    """
    cam_obj, aim_empty = create_cinema_camera(
        name=name,
        lens_mm=lens_mm,
        location=location,
        target=aim_target,
        fstop=fstop,
        use_dof=True,
        clip_start=clip_start,
        clip_end=clip_end,
        track_target=True,
    )
    cam_col = ensure_collection("CameraRig")
    focus_empty = bpy.data.objects.new(f"{name}_DOF", None)
    focus_empty.empty_display_type = "SPHERE"
    focus_empty.empty_display_size = 0.15
    link_obj(focus_empty, cam_col)
    focus_empty.location = Vector(focus_point)
    cam_obj.data.dof.focus_object = focus_empty
    return cam_obj, aim_empty, focus_empty


def keyframe_transform(
    obj: bpy.types.Object,
    frame: int,
    location: Sequence[float] | None = None,
    rotation_euler: Sequence[float] | None = None,
    interpolation: str = "BEZIER",
) -> None:
    """Set object transform at `frame` and insert smoothly interpolated keyframes."""
    if location is not None:
        obj.location = Vector(location)
        obj.keyframe_insert(data_path="location", frame=frame)
    if rotation_euler is not None:
        obj.rotation_euler = rotation_euler
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                if abs(kp.co.x - frame) < 0.1:
                    kp.interpolation = interpolation
                    if interpolation == "BEZIER":
                        kp.handle_left_type = "AUTO_CLAMPED"
                        kp.handle_right_type = "AUTO_CLAMPED"
