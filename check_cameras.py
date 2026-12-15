"""Fingerprint camera and focus paths against a separately checked-out revision."""

from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys


def traces(root, numbers):
    # Call in a fresh interpreter for each repository tree.
    sys.path.insert(0, str(root.resolve()))
    import bpy
    from blender.core.scene import init_scene, shot_frame_count
    from blender.shots import get_shot_builder

    rows = {}
    for n in numbers:
        scene = init_scene(n, "scout", "cycles", "cpu")
        get_shot_builder(n)(scene)
        count = shot_frame_count(n)
        sha = hashlib.sha256()
        for f in range(1, count + 1):
            scene.frame_set(f)
            deps = bpy.context.evaluated_depsgraph_get()
            cam = scene.camera.evaluated_get(deps)
            d = cam.data
            target = d.dof.focus_object
            focus = target.evaluated_get(deps).matrix_world.translation if target else (0, 0, 0)
            # Float32 to match Blender data. Include optical fields, focus rig,
            # shutter-independent framing, and the full evaluated transform.
            values = (
                *(v for row in cam.matrix_world for v in row),
                d.lens,
                d.shift_x,
                d.shift_y,
                d.sensor_width,
                d.sensor_height,
                d.clip_start,
                d.clip_end,
                d.ortho_scale,
                d.dof.focus_distance,
                d.dof.aperture_fstop,
                *focus,
            )
            sha.update(d.type.encode("ascii") + bytes((target is not None, d.dof.use_dof)))
            sha.update(struct.pack(f"<{len(values)}f", *values))
        rows[str(n)] = {"frames": count, "sha256_camera_and_focus": sha.hexdigest()}
    return rows


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("shots", nargs="*", type=int)
    p.add_argument("--checkout", type=Path, default=Path(__file__).resolve().parent)
    p.add_argument(
        "--reference-trace", type=Path, help="Compare against a trace from the base checkout."
    )
    p.add_argument("--out", type=Path, default=Path("work/camera-paths.json"))
    p.add_argument(
        "--resume",
        action="store_true",
        help="Reuse rows only from the same unchanged checkout and settings.",
    )
    p.add_argument("--worker", action="store_true", help=__import__("argparse").SUPPRESS)
    a = p.parse_args()
    numbers = a.shots or list(range(1, 31))
    if not all(1 <= n <= 30 for n in numbers):
        p.error("Each shot is in 1..30.")
    if a.worker:
        print(json.dumps(traces(a.checkout, numbers)), flush=True)
        return
    # A hard process boundary frees scenes with large animated tree and city
    # geometry. Running all 60 versions inside one bpy instance is wasteful.
    rows = {}
    if a.resume and a.out.exists():
        rows = json.loads(a.out.read_text(encoding="utf-8"))["shots"]
    a.out.parent.mkdir(exist_ok=True, parents=True)
    for n in numbers:
        if str(n) not in rows:
            result = subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).resolve()),
                    str(n),
                    "--worker",
                    "--checkout",
                    str(a.checkout.resolve()),
                ],
                text=True,
                check=True,
                stdout=subprocess.PIPE,
            )
            rows.update(json.loads(result.stdout.splitlines()[-1]))
        print(n, rows[str(n)], flush=True)
        result = {"shots": rows, "frames": sum(z["frames"] for z in rows.values())}
        a.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if a.reference_trace:
        ref = json.loads(a.reference_trace.read_text(encoding="utf-8"))
        changed = sorted(set(ref["shots"]) | set(rows), key=int)
        changed = [n for n in changed if ref["shots"].get(n) != rows.get(n)]
        result["different_shots"] = changed
        a.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{result['frames']} camera frames: {'DIFFER' if changed else 'IDENTICAL'}", flush=True)
        if changed:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
