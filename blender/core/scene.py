"""Core Blender scene setup, timing table, AgX color pipeline, and render profiles."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal
import bpy

# Exact 30-shot durations (seconds) matching frame.py & score.py (total = 120s = 3600 frames @ 30fps)
LENGTHS: list[int] = [
    3, 5, 3, 5, 4,   # Act I   (01-05): 20s
    4, 5, 4, 4, 3, 3, 5,  # Act II  (06-12): 28s
    4, 4, 4, 3, 5, 4,     # Act III (13-18): 24s
    4, 4, 3, 5,           # Act IV  (19-22): 16s
    5, 3, 4, 4, 4, 4,     # Act V   (23-28): 24s
    3, 5,                 # Act VI  (29-30): 8s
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


def configure_cycles_device(scene: bpy.types.Scene, device_pref: str = "auto") -> str:
    """Configure Cycles compute device cleanly.

    auto policy:
    - Prefer OPTIX if an RTX / OptiX GPU is available (e.g., remote RTX 5090).
    - Otherwise, if CUDA GPU is present and NOT a low-end GT 1030 (which is slower than
      modern multi-core CPUs), use CUDA; on GT 1030, CPU (e.g. Ryzen 9 9900X) is ~2.7x faster.
    - Explicit 'cuda', 'optix', or 'cpu' overrides auto.
    """
    prefs = bpy.context.preferences.addons["cycles"].preferences
    pref = device_pref.lower().strip()

    if pref == "cpu":
        scene.cycles.device = "CPU"
        return "CPU"

    def _try_backend(backend: str, skip_weak_gpu: bool = False) -> str | None:
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpu_devs = [d for d in prefs.devices if d.type == backend]
            if not gpu_devs:
                return None
            if skip_weak_gpu and all(
                any(tag in d.name.upper() for tag in ("GT 1030", "GT 710", "MX150", "MX250"))
                for d in gpu_devs
            ):
                return None
            for d in prefs.devices:
                d.use = (d.type == backend)
            scene.cycles.device = "GPU"
            return f"{backend} ({gpu_devs[0].name})"
        except Exception:
            return None

    if pref == "optix":
        res = _try_backend("OPTIX", skip_weak_gpu=False)
        if res:
            return res
    elif pref == "cuda":
        res = _try_backend("CUDA", skip_weak_gpu=False)
        if res:
            return res
    else:
        # auto: OPTIX -> capable CUDA -> CPU
        res = _try_backend("OPTIX", skip_weak_gpu=True)
        if res:
            return res
        res = _try_backend("CUDA", skip_weak_gpu=True)
        if res:
            return res

    scene.cycles.device = "CPU"
    return "CPU"


def init_scene(
    shot_num: int,
    profile_name: str = "preview",
    engine: str = "auto",
    device: str = "auto",
    look: str = "AgX - Medium High Contrast",
    exposure: float = 0.0,
) -> bpy.types.Scene:
    """Reset Blender to a clean empty scene and apply unified color, timing & render settings."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    prof = PROFILES[profile_name]
    n_frames = shot_frame_count(shot_num)

    # Timeline (1-based Blender frames: 1 .. n_frames)
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    scene.frame_start = 1
    scene.frame_end = n_frames
    scene.frame_current = 1

    # Resolution & output format
    scene.render.resolution_x = prof.width
    scene.render.resolution_y = prof.height
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = 1.0
    scene.render.pixel_aspect_y = 1.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = prof.color_depth
    scene.render.image_settings.compression = 15

    # Unified AgX Color Management (strictly no Standard/Filmic fallback)
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = look
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = exposure
    scene.view_settings.gamma = 1.0

    # Motion blur (physical 180-degree shutter = 0.5)
    scene.render.use_motion_blur = prof.motion_blur
    scene.render.motion_blur_shutter = 0.5

    # Resolve engine
    eng_key = engine.lower().strip()
    if eng_key == "auto":
        resolved_engine = default_engine_for_shot(shot_num)
    elif eng_key in ("cycles", "cycle"):
        resolved_engine = "CYCLES"
    elif eng_key in ("eevee", "eevee_next", "blender_eevee_next"):
        resolved_engine = "BLENDER_EEVEE_NEXT"
    else:
        raise ValueError(f"Unsupported engine: {engine}")

    scene.render.engine = resolved_engine

    if resolved_engine == "CYCLES":
        used_dev = configure_cycles_device(scene, device)
        scene.cycles.samples = prof.cycles_samples
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = prof.adaptive_threshold
        scene.cycles.use_denoising = prof.use_denoising
        scene.cycles.denoiser = "OPTIX" if used_dev.startswith("OPTIX") else "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        scene.render.use_persistent_data = True
        if hasattr(scene.cycles, "use_auto_tile"):
            scene.cycles.use_auto_tile = prof.width > 2560
        scene.cycles.max_bounces = 8
        scene.cycles.diffuse_bounces = 3
        scene.cycles.glossy_bounces = 4
        scene.cycles.transmission_bounces = 6
        scene.cycles.transparent_max_bounces = 8
        scene.cycles.volume_bounces = 1
        scene.cycles.sample_clamp_direct = 12.0
        scene.cycles.sample_clamp_indirect = 6.0
        scene.cycles.use_light_tree = True
        if os.environ.get("SH_VERBOSE"):
            print(f"[scene] Shot {shot_num:02d} -> CYCLES on {used_dev}, {prof.width}x{prof.height}, {prof.cycles_samples}spp")
    else:
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = prof.eevee_samples
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = True
        if hasattr(scene.eevee, "use_gtao"):
            scene.eevee.use_gtao = True
        if hasattr(scene.eevee, "use_shadows"):
            scene.eevee.use_shadows = True
        if hasattr(scene.eevee, "volumetric_tile_size"):
            scene.eevee.volumetric_tile_size = "4"
        if os.environ.get("SH_VERBOSE"):
            print(f"[scene] Shot {shot_num:02d} -> EEVEE_NEXT, {prof.width}x{prof.height}, {prof.eevee_samples}spp")

    return scene


def ensure_collection(name: str, parent: bpy.types.Collection | None = None) -> bpy.types.Collection:
    """Get or create a named collection linked to the active scene."""
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
    else:
        col = bpy.data.collections.new(name)
    root = parent or bpy.context.scene.collection
    if col.name not in root.children:
        root.children.link(col)
    return col


def link_obj(obj: bpy.types.Object, collection: bpy.types.Collection | None = None) -> bpy.types.Object:
    """Ensure object is linked exclusively to the specified collection (or scene root)."""
    target = collection or bpy.context.scene.collection
    for col in list(obj.users_collection):
        col.objects.unlink(obj)
    target.objects.link(obj)
    return obj


def set_smooth_keyframe(obj: bpy.types.Object, data_path: str, frame: int, interpolation: str = "BEZIER") -> None:
    """Insert keyframe and configure smooth Bezier handles."""
    obj.keyframe_insert(data_path=data_path, frame=frame)
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            if fc.data_path == data_path:
                for kp in fc.keyframe_points:
                    if abs(kp.co.x - frame) < 0.1:
                        kp.interpolation = interpolation
                        if interpolation == "BEZIER":
                            kp.handle_left_type = "AUTO_CLAMPED"
                            kp.handle_right_type = "AUTO_CLAMPED"


def damped_step(t: float, t0: float, t1: float, overshoot: float = 0.04) -> float:
    """Second-order slightly underdamped response curve in [0, 1] with natural settle."""
    if t <= t0:
        return 0.0
    if t >= t1:
        return 1.0
    u = (t - t0) / max(1e-6, t1 - t0)
    # Smooth start + gentle critically/slightly underdamped settle
    s = u * u * (3.0 - 2.0 * u)
    if overshoot > 0.0:
        import math
        s += overshoot * math.sin(math.pi * u) * math.sin(math.pi * u * 1.45) * (1.0 - u)
    return max(0.0, min(1.0 + overshoot, s))
