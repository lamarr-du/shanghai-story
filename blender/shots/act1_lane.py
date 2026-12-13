"""Act I (Shots 01-05): 借个道 — Opening bell reflection, lane, shengjian, Wukang, Yuyuan coffee."""
from __future__ import annotations

import bpy
from .act6_loop import build_bell_bund_scene


def build_shot_01(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 01 (00:00-00:03, 3s): Palm-sized Bund reflected in the curved silver bell, grey sleeve wipe."""
    return build_bell_bund_scene(scene, is_opening_shot01=True)
