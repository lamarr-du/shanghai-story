"""Recreate the review set, not a substitute for rendering the whole film.

    python review.py --render --device cpu
    python review.py --timing   # after score.py; requires the review set

Use a fresh folder whenever the code changes. No model, texture, remote host
or cache from the development machine is needed. Never reuse production frames.
"""

from __future__ import annotations
from argparse import ArgumentParser
from pathlib import Path
import hashlib
import json
import subprocess as sp
import sys
import cv2 as cv
import numpy as np

from blender.core.timing import FPS, LENGTHS, shot_frame_count
from post.composite import read_png, build_stills_contact_sheet, write_jpg
from verify import signature, motion

ROOT = Path(__file__).resolve().parent
SHOTS = range(1, len(LENGTHS) + 1)
# Inclusive. Frames are consecutive; titles, grain and interpolation are all off.
REELS = {
    2: (12, 28),
    4: (70, 81),
    5: (17, 33),
    7: (65, 78),
    11: (45, 57),
    16: (36, 51),
    17: (40, 57),
    18: (42, 53),
    21: (26, 37),
    22: (72, 86),
    23: (64, 77),
    25: (69, 83),
    27: (58, 69),
    28: (68, 81),
    29: (72, 89),
    30: (17, 31),
}
CAP = {n: 9 for n in SHOTS}
REEL_SPP = 4


def reel_intervals():
    for n, (first, last) in REELS.items():
        yield n, f"{n:02d}", first, last
        if n == 18:
            # The camera leaves the horn and finds the two offset foot taps.
            yield n, "18-derby", 101, 112


def run(*argv):
    print("+", *argv, flush=True)
    sp.run([sys.executable, *map(str, argv)], check=True)


def render(base: Path, device: str, *, resume=False):
    def call(shots, profile, target, *flags):
        run(
            ROOT / "blender/render_shot.py",
            *shots,
            "--engine",
            "cycles",
            "--device",
            device,
            "--profile",
            profile,
            "--out-dir",
            target,
            *flags,
            *(("--resume",) if resume else ()),
        )

    call(SHOTS, "draft", base / "proof", "--stills", ".50", "--samples", 9)
    call(SHOTS, "scout", base / "extrema", "--stills", ".08", ".92", "--samples", REEL_SPP)
    for n, group, a, b in reel_intervals():
        call(
            [n],
            "scout",
            base / "reels" / group,
            "--frame-start",
            a,
            "--frame-end",
            b,
            "--samples",
            REEL_SPP,
        )


def still(base: Path, n: int, fraction: float) -> Path:
    frame = round(1 + fraction * (shot_frame_count(n) - 1))
    group = "proof" if fraction == 0.5 else "extrema"
    return base / group / f"shot{n:02d}_f{frame:04d}.png"


def frame_check(base: Path, path: Path, size: tuple[int, int], results: dict) -> np.ndarray:
    data = read_png(path)
    if data.dtype != np.uint8 or data.shape[:2] != size[::-1]:
        raise ValueError(f"{path}: unexpected resolution/depth")
    levels = cv.cvtColor(data, cv.COLOR_BGR2GRAY)
    lo, hi = np.percentile(levels, (1, 99))
    if hi - lo < 6 or levels.mean() < 2:
        raise ValueError(f"{path}: empty or severely clipped image")
    results[path.relative_to(base).as_posix()] = dict(
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        p01=round(float(lo), 2),
        p99=round(float(hi), 2),
    )
    return data


def frame_strip(images, width=384):
    tiles = []
    for n, f, image in images:
        output = cv.resize(image, (width, width * 9 // 16), interpolation=cv.INTER_AREA)
        cap = np.empty((27, width, 3), np.uint8)
        cap[:] = (34, 26, 19)
        cv.putText(
            cap,
            f"{n:02d}     /     F {f:03d}",
            (9, 19),
            cv.FONT_HERSHEY_SIMPLEX,
            0.47,
            (182, 213, 233),
            1,
            cv.LINE_AA,
        )
        tiles.append(np.vstack([cap, output]))
    return np.hstack(tiles)


def monitor(n: int, f: int, img: np.ndarray) -> np.ndarray:
    """Typeset at output size. Measure the two runs before writing any pixels."""
    canvas = np.empty((486, 768, 3), np.uint8)
    canvas[:54] = (34, 26, 19)
    canvas[54:] = cv.resize(img, (768, 432), interpolation=cv.INTER_LINEAR)
    left, right = f"SHOT {n:02d}   /   F {f:03d}", f"SCOUT 384x216   /   {REEL_SPP} SPP   /   1:3 SPEED"
    face = cv.FONT_HERSHEY_SIMPLEX
    margin = 18
    end = margin + cv.getTextSize(left, face, 0.69, 2)[0][0]
    start = canvas.shape[1] - margin - cv.getTextSize(right, face, 0.55, 1)[0][0]
    if start - end < 24:
        raise ValueError("The motion review header no longer fits.")
    cv.putText(canvas, left, (margin, 35), face, 0.69, (182, 213, 233), 2, cv.LINE_AA)
    cv.putText(canvas, right, (start, 34), face, 0.55, (203, 186, 160), 1, cv.LINE_AA)
    return canvas


def audit(base: Path, target: Path):
    target.mkdir(exist_ok=True, parents=True)
    records = {}
    triptychs = []
    keyframes = []
    for n in SHOTS:
        images = []
        for f in (0.08, 0.5, 0.92):
            path = still(base, n, f)
            data = frame_check(base, path, (960, 540) if f == 0.5 else (384, 216), records)
            images.append((n, int(path.stem[-4:]), data))
        head, tail = map(signature, (images[0][2], images[2][2]))
        delta = float(np.abs(head - tail).mean())
        if delta < 0.15:
            raise ValueError(f"Shot {n}: inspect near-identical head and tail.")
        keyframes.append(dict(shot=n, mid_spp_limit=CAP.get(n, 4), head_tail_delta=round(delta, 3)))
        triptychs.append(frame_strip(images))
        if n % 5 == 0:
            write_jpg(target / f"beats-{n - 4:02d}-{n:02d}.jpg", np.vstack(triptychs), 94)
            triptychs = []
    build_stills_contact_sheet(base / "proof", target / "contact.jpg", tile_w=480)
    samples = []
    mp4 = target / "motion-x033.mp4"
    # The monitor is 2:1 pixel enlargement, *not* a higher-resolution render.
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        "768x486",
        "-r",
        str(FPS // 3),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-crf",
        "15",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(mp4),
    ]
    with sp.Popen(cmd, stdin=sp.PIPE) as encoder:
        try:
            for n, group, start, end in reel_intervals():
                track = []
                for f in range(start, end + 1):
                    path = base / "reels" / group / f"{f:04d}.png"
                    img = frame_check(base, path, (384, 216), records)
                    track.append(signature(img))
                    encoder.stdin.write(monitor(n, f, img).tobytes())
                med, peak = motion(track)
                if med < 0.16:
                    raise ValueError(f"Shot {n}: inspect low raw motion ({med:.3f}).")
                samples.append(
                    dict(
                        shot=n,
                        segment=group,
                        first=start,
                        last=end,
                        lag7_median=round(med, 4),
                        lag7_peak=round(peak, 4),
                    )
                )
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError("Motion review encoding failed.")
        finally:
            if encoder.poll() is None:
                encoder.kill()
    expected = sum(b - a + 1 for _, _, a, b in reel_intervals())
    probed = sp.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-count_frames",
            "-show_entries",
            "stream=nb_read_frames",
            "-of",
            "csv=p=0",
            str(mp4),
        ],
        text=True,
    )
    if int(probed) != expected or len(records) != expected + len(SHOTS) * 3:
        raise ValueError("Frame count verification failed.")
    report = dict(
        shot_count=len(SHOTS),
        rendered_png_count=len(records),
        reel_frames=expected,
        review_fps=FPS // 3,
        raw_reel_profile="scout",
        raw_reel_spp=REEL_SPP,
        same_settings_baseline_spp=9,
        keyframes=keyframes,
        reels=samples,
        files=records,
    )
    (target / "images.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"{len(records)} PNG checks, {len(samples)} motion samples, {expected} decoded review frames.")


def compare(base: Path, before: Path, target: Path, baseline_rev="e8b07bb"):
    """Compare the same local frames using an independently rendered source tree."""
    target.mkdir(exist_ok=True, parents=True)
    records = {}
    for n in SHOTS:
        path = still(base, n, 0.5)
        a = frame_check(before, before / path.name, (960, 540), records)
        b = read_png(path)
        im = np.empty((615, 1932, 3), np.uint8)
        im[:] = (35, 28, 20)
        im[69:609, :960] = a
        im[69:609, 972:] = b
        frame = path.stem[-4:]
        cv.putText(
            im,
            f"SHOT {n:02d}   /   FRAME {int(frame):03d}   /   CYCLES CPU   /   960 x 540   /   9 SPP LIMIT",
            (17, 27),
            cv.FONT_HERSHEY_SIMPLEX,
            0.68,
            (184, 216, 242),
            1,
            cv.LINE_AA,
        )
        for x, words in ((17, "BEFORE / " + baseline_rev), (990, "AFTER / MATERIAL AND DETAIL PASS")):
            cv.putText(im, words, (x, 53), cv.FONT_HERSHEY_SIMPLEX, 0.62, (206, 190, 167), 1, cv.LINE_AA)
        write_jpg(target / f"shot-{n:02d}-before-after.jpg", im, 93)
    (target / "baseline-frames.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")


def timing_test(base: Path, target: Path):
    from tempfile import TemporaryDirectory
    from shutil import copyfile

    # Only this explicit timing test duplicates a still across each whole shot.
    with TemporaryDirectory(dir=target) as temporary:
        for n in SHOTS:
            path = still(base, n, 0.5)
            sub = Path(temporary) / f"shot_{n:02d}"
            sub.mkdir()
            copyfile(path, sub / (path.stem[-4:] + ".png"))
        output = target / "timing-final.mp4"
        run(
            ROOT / "post/composite.py",
            "--profile",
            "scout",
            "--frames-dir",
            temporary,
            "--allow-sparse",
            "--preset",
            "ultrafast",
            "--out",
            output,
        )
        run(ROOT / "verify.py", "--timing-proof", "--out-dir", target, output)
        report = json.loads((target / "qa-timing-final.json").read_text(encoding="utf-8"))
        if report["low_motion"] != list(SHOTS):
            raise ValueError("The grain rejection test did not flag all 30 still scenes.")


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--base", default=ROOT / "work/review", type=Path)
    p.add_argument("--render", action="store_true", help="Rebuild the selected Cycles frames first.")
    p.add_argument(
        "--resume", action="store_true", help="Resume only an unchanged source revision and settings."
    )
    p.add_argument(
        "--baseline", type=Path, help="Optional e8b07bb midpoint PNG directory, 960x540 at 9 spp."
    )
    p.add_argument(
        "--baseline-rev",
        default="e8b07bb",
        help="Short baseline revision to label on comparison sheets.",
    )
    p.add_argument("--device", choices=("cpu", "auto", "cuda", "optix"), default="cpu")
    p.add_argument(
        "--timing", action="store_true", help="Also encode the watermarked held-frame A/V test."
    )
    args = p.parse_args()
    base = args.base.resolve()
    target = base / "report"
    if args.resume and not args.render:
        p.error("--resume requires --render from the same source and settings.")
    if args.render:
        render(base, args.device, resume=args.resume)
    audit(base, target)
    if args.baseline:
        compare(base, args.baseline.resolve(), target / "comparison", args.baseline_rev)
    if args.timing:
        timing_test(base, target)


if __name__ == "__main__":
    main()
