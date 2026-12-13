"""Shot registry mapping shot numbers (1..30) to their builder functions."""
from __future__ import annotations

from typing import Callable
import bpy

ShotBuilder = Callable[[bpy.types.Scene], bpy.types.Object]


def get_shot_builder(shot_num: int) -> ShotBuilder:
    """Lazily import and return the builder function for shot 1..30."""
    if 1 <= shot_num <= 5:
        from . import act1_lane as mod
    elif 6 <= shot_num <= 12:
        from . import act2_bird as mod
    elif 13 <= shot_num <= 18:
        from . import act3_cloth as mod
    elif 19 <= shot_num <= 22:
        from . import act4_ferry as mod
    elif 23 <= shot_num <= 28:
        from . import act5_river as mod
    elif 29 <= shot_num <= 30:
        from . import act6_loop as mod
    else:
        raise ValueError(f"Shot number must be in 1..30, got {shot_num}")

    fn_name = f"build_shot_{shot_num:02d}"
    fn = getattr(mod, fn_name, None)
    if fn is None:
        raise NotImplementedError(f"Shot {shot_num:02d} ({fn_name}) is not implemented yet.")
    return fn
