"""Act I · The bell, a lane, breakfast, the corner of Huaihai Road and a café."""

from .bell import build_bell_bund_scene
from .lane import build as build_shot_02
from .morning import breakfast as build_shot_03
from .wukang import build as build_shot_04


def build_shot_01(scene):
    return build_bell_bund_scene(scene, is_opening_shot01=True)


def build_shot_05(scene):
    from .morning import cafe

    return cafe(scene)


__all__ = ["build_shot_01", "build_shot_02", "build_shot_03", "build_shot_04", "build_shot_05"]
