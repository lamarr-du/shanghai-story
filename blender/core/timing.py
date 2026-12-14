"""The cut and render profiles: safe to import from FFmpeg tooling without bpy."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

# Exact 30-shot durations (seconds) matching frame.py & score.py (total = 120s = 3600 frames @ 30fps)
LENGTHS: list[int] = [
    3,
    5,
    3,
    5,
    4,  # Act I   (01-05): 20s
    4,
    5,
    4,
    4,
    3,
    3,
    5,  # Act II  (06-12): 28s
    4,
    4,
    4,
    3,
    5,
    4,  # Act III (13-18): 24s
    4,
    4,
    3,
    5,  # Act IV  (19-22): 16s
    5,
    3,
    4,
    4,
    4,
    4,  # Act V   (23-28): 24s
    3,
    5,  # Act VI  (29-30): 8s
]
FPS: int = 30
TOTAL_SECONDS: int = sum(LENGTHS)
TOTAL_FRAMES: int = TOTAL_SECONDS * FPS

# Shots designated as Cycles Hero shots (reflections, refractions, macro metal/glass, night vistas)
CYCLES_HERO_SHOTS: set[int] = {1, 3, 5, 16, 17, 23, 27, 28, 29}

ROOT_DIR: Path = Path(__file__).resolve().parents[2]
FRAMES_ROOT: Path = ROOT_DIR / "work" / "frames"


@dataclass(frozen=True)
class RenderProfile:
    name: str
    width: int
    height: int
    cycles_samples: int
    eevee_samples: int
    color_depth: str  # "8" or "16"
    use_denoising: bool
    adaptive_threshold: float
    motion_blur: bool


PROFILES: dict[str, RenderProfile] = {
    # Motion inspection only. Same meshes, shaders and keyframes, smaller rays.
    "scout": RenderProfile("scout", 384, 216, 2, 8, "8", True, 0.10, False),
    "draft": RenderProfile(
        name="draft",
        width=960,
        height=540,
        cycles_samples=20,
        eevee_samples=16,
        color_depth="8",
        use_denoising=True,
        adaptive_threshold=0.04,
        motion_blur=False,
    ),
    "preview": RenderProfile(
        name="preview",
        width=1920,
        height=1080,
        cycles_samples=36,
        eevee_samples=24,
        color_depth="8",
        use_denoising=True,
        adaptive_threshold=0.025,
        motion_blur=True,
    ),
    "final": RenderProfile(
        name="final",
        width=3840,
        height=2160,
        cycles_samples=64,
        eevee_samples=36,
        color_depth="8",
        use_denoising=True,
        adaptive_threshold=0.02,
        motion_blur=True,
    ),
}


def shot_start_second(shot_num: int) -> int:
    return sum(LENGTHS[: shot_num - 1])


def shot_duration(shot_num: int) -> int:
    return LENGTHS[shot_num - 1]


def shot_frame_count(shot_num: int) -> int:
    return LENGTHS[shot_num - 1] * FPS


def shot_global_start_frame(shot_num: int) -> int:
    return shot_start_second(shot_num) * FPS


def default_engine_for_shot(shot_num: int) -> Literal["CYCLES", "BLENDER_EEVEE_NEXT"]:
    return "CYCLES" if shot_num in CYCLES_HERO_SHOTS else "BLENDER_EEVEE_NEXT"
