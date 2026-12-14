"""CLI orchestrator & isolated single-shot worker for Blender 4.5 LTS rendering.

Architecture guarantee (preventing VRAM/datablock leaks):
- In orchestrator mode (default), each requested shot is spawned in a dedicated child Python
  subprocess (`--worker`) so Blender's memory and GPU state start 100% clean per shot.
- Supports resume (skipping complete PNGs of the expected size and bit depth), keyframe still checks
  (`--stills 0.2 0.6 0.9`), and custom frame ranges (`--frame-start` / `--frame-end`).

Examples:
  # Render keyframe stills for Stage 1 hero shots (draft 960x540)
  python blender/render_shot.py 1 22 23 29 --profile draft --stills 0.15 0.55 0.9

  # Render full 1080p preview sequence for Shot 22 & 23
  python blender/render_shot.py 22 23 --profile preview --resume

  # Render Shot 01 in Cycles on CPU/OptiX
  python blender/render_shot.py 1 --profile preview --engine cycles --device auto
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


from blender.core.png import valid_png


def _render_single_shot_worker(args: argparse.Namespace) -> None:
    """Runs inside an isolated child process for exactly one shot."""
    import bpy
    from blender.core.scene import FRAMES_ROOT, init_scene, shot_frame_count
    from blender.shots import get_shot_builder

    shot_num = args.shots[0]
    t0 = time.perf_counter()

    scene = init_scene(
        shot_num=shot_num,
        profile_name=args.profile,
        engine=args.engine,
        device=args.device,
        samples=args.samples,
    )
    if args.denoiser is not None and scene.render.engine == "CYCLES":
        scene.cycles.denoiser = args.denoiser
    if args.color_depth is not None:
        scene.render.image_settings.color_depth = args.color_depth

    builder = get_shot_builder(shot_num)
    builder(scene)

    n_frames = shot_frame_count(shot_num)

    size = (
        scene.render.resolution_x,
        scene.render.resolution_y,
        int(scene.render.image_settings.color_depth),
    )
    if args.stills:
        out_dir = Path(args.out_dir) if args.out_dir else (ROOT / "work" / "stills" / args.profile)
        out_dir.mkdir(parents=True, exist_ok=True)
        for frac in args.stills:
            f = max(1, min(n_frames, int(round(1 + frac * (n_frames - 1)))))
            out_path = out_dir / f"shot{shot_num:02d}_f{f:04d}.png"
            if args.resume and valid_png(out_path, *size):
                print(f"[skip] {out_path}", flush=True)
                continue
            scene.frame_set(f)
            scene.render.filepath = str(out_path)
            tf = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            print(
                f"[still] shot {shot_num:02d} frame {f:04d}/{n_frames} -> {out_path.name} ({time.perf_counter() - tf:.2f}s)",
                flush=True,
            )
    else:
        f_start = max(1, args.frame_start or 1)
        f_end = min(n_frames, args.frame_end or n_frames)
        step = max(1, args.step)
        out_dir = (
            Path(args.out_dir)
            if args.out_dir
            else (FRAMES_ROOT / args.profile / f"shot_{shot_num:02d}")
        )
        out_dir.mkdir(parents=True, exist_ok=True)

        rendered = 0
        skipped = 0
        for f in range(f_start, f_end + 1, step):
            out_path = out_dir / f"{f:04d}.png"
            if args.resume and valid_png(out_path, *size):
                skipped += 1
                continue
            scene.frame_set(f)
            scene.render.filepath = str(out_path)
            tf = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            rendered += 1
            if rendered == 1 or rendered % 10 == 0 or f == f_end:
                print(
                    f"[frame] shot {shot_num:02d} f={f:04d}/{f_end} ({time.perf_counter() - tf:.2f}s, done={rendered}, skip={skipped})",
                    flush=True,
                )

    print(f"[done] shot {shot_num:02d} total={time.perf_counter() - t0:.2f}s", flush=True)


def _orchestrate(args: argparse.Namespace) -> None:
    """Spawn one clean Python process per shot so VRAM/datablocks never accumulate."""
    shots = args.shots or list(range(1, 31))
    script = str(Path(__file__).resolve())
    for s in shots:
        cmd = [
            sys.executable,
            script,
            str(s),
            "--worker",
            "--profile",
            args.profile,
            "--engine",
            args.engine,
            "--device",
            args.device,
            "--step",
            str(args.step),
        ]
        if args.resume:
            cmd.append("--resume")
        if args.samples is not None:
            cmd += ["--samples", str(args.samples)]
        if args.denoiser is not None:
            cmd += ["--denoiser", args.denoiser]
        if args.color_depth is not None:
            cmd += ["--color-depth", args.color_depth]
        if args.frame_start is not None:
            cmd += ["--frame-start", str(args.frame_start)]
        if args.frame_end is not None:
            cmd += ["--frame-end", str(args.frame_end)]
        if args.out_dir:
            target = Path(args.out_dir)
            if not args.stills and len(shots) > 1:
                target /= f"shot_{s:02d}"
            cmd += ["--out-dir", str(target)]
        if args.stills:
            cmd += ["--stills"] + [str(x) for x in args.stills]

        print(
            f"=== Launching isolated worker for Shot {s:02d} ({args.profile}, {args.engine}) ===",
            flush=True,
        )
        env = os.environ.copy()
        env.setdefault("SH_VERBOSE", "1")
        res = subprocess.run(cmd, env=env)
        if res.returncode != 0:
            raise SystemExit(f"Worker failed on Shot {s:02d} with exit code {res.returncode}")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Render Shanghai · A World in Motion Blender shots.")
    p.add_argument("shots", nargs="*", type=int, help="Shot numbers (1..30). Empty = all 30.")
    p.add_argument("--profile", choices=("scout", "draft", "preview", "final"), default="preview")
    p.add_argument("--engine", choices=("auto", "eevee", "cycles"), default="cycles")
    p.add_argument("--device", choices=("auto", "cpu", "cuda", "optix"), default="auto")
    p.add_argument("--samples", type=int, default=None, help="Override sample count")
    p.add_argument(
        "--denoiser",
        choices=("OPENIMAGEDENOISE", "OPTIX"),
        default=None,
        help="Override Cycles denoiser",
    )
    p.add_argument("--color-depth", choices=("8", "16"), default=None, help="Override PNG bit depth")
    p.add_argument(
        "--stills",
        nargs="+",
        type=float,
        default=None,
        help="Fractions in [0, 1] to render as check stills",
    )
    p.add_argument("--frame-start", type=int, default=None)
    p.add_argument("--frame-end", type=int, default=None)
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--out-dir", type=str, default=None)
    p.add_argument("--resume", action="store_true", help="Skip already-rendered frames")
    p.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = p.parse_args()
    if any(i < 1 or i > 30 for i in args.shots):
        p.error("Each shot must be in 1..30")
    if args.step < 1 or (args.samples is not None and args.samples < 1):
        p.error("--step and --samples must be positive")
    if args.stills and any(not 0 <= x <= 1 for x in args.stills):
        p.error("--stills fractions must be in [0, 1]")
    if args.frame_start is not None and args.frame_start < 1:
        p.error("--frame-start must be at least 1")
    if args.frame_end is not None and args.frame_end < (args.frame_start or 1):
        p.error("--frame-end precedes --frame-start")
    return args


if __name__ == "__main__":
    ns = parse_args()
    if ns.worker:
        _render_single_shot_worker(ns)
    else:
        _orchestrate(ns)
