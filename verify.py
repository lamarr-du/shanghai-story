"""Strictly decode and check one or more finished films.

    python verify.py final/Shanghai.mp4
    python verify.py --timing-proof work/Shanghai-timing-SPARSE-384x216.mp4

A held-frame proof can test the clock, sound and type. Never certify it as a
motion render. Decoded motion is a warning heuristic used as a release gate,
not a substitute for the raw Blender trajectory checks in check_story.py.
"""

from __future__ import annotations
from argparse import ArgumentParser
from fractions import Fraction
from pathlib import Path
import json
import subprocess as sp
import cv2 as cv
import numpy as np

from blender.core.timing import FPS, LENGTHS, TOTAL_FRAMES, TOTAL_SECONDS

WIDTH, HEIGHT = 320, 180
LAG = 7
MIN_MOTION = 0.58


def probe(path: Path) -> dict:
    return json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
            encoding="utf-8",
        )
    )


def require(value, message):
    if not value:
        raise ValueError(message)


def check_streams(md: dict, timing: bool) -> tuple[dict, dict]:
    video = [s for s in md["streams"] if s["codec_type"] == "video"]
    audio = [s for s in md["streams"] if s["codec_type"] == "audio"]
    require(len(video) == len(audio) == 1, "Expected one picture and one sound stream.")
    v, a = video[0], audio[0]
    require(
        v["codec_name"] == "h264" and v["width"] * 9 == v["height"] * 16, "Expected 16:9 H.264 video."
    )
    require(
        int(v["nb_frames"]) == TOTAL_FRAMES
        and Fraction(v["avg_frame_rate"]) == Fraction(v["r_frame_rate"]) == FPS,
        "Duration or frame rate is not 3600 frames at 30 fps.",
    )
    require(
        a["codec_name"] == "aac" and a["channels"] == 2 and int(a["sample_rate"]) == 48000,
        "Expected 48 kHz stereo AAC.",
    )
    require(
        abs(float(a["duration"]) - TOTAL_SECONDS) < 0.025
        and abs(float(v["duration"]) - TOTAL_SECONDS) < 0.001,
        "A/V length mismatch.",
    )
    held = "SPARSE TIMING PROOF" in md["format"].get("tags", {}).get("comment", "")
    require(
        held == timing, "Held frames: use --timing-proof only for labelled SPARSE TIMING PROOF films."
    )
    return v, a


def signature(frame: np.ndarray) -> np.ndarray:
    """Average sub-pixel-level grain *before* differencing; mask moving titles."""
    y = cv.cvtColor(frame, cv.COLOR_BGR2GRAY).astype(np.float32)
    # Neither lower-left location cards nor the top title may count as action.
    band = y[int(y.shape[0] * 0.31) : int(y.shape[0] * 0.76), :]
    small = cv.resize(band, (48, 14), interpolation=cv.INTER_AREA)
    return cv.GaussianBlur(small, (3, 3), 0.68)


def motion(series: list[np.ndarray]) -> tuple[float, float]:
    x = np.stack(series)
    d = np.abs(x[LAG:] - x[:-LAG]).mean(axis=(1, 2))
    return float(np.median(d)), float(np.max(d))


def audio_rms(path: Path) -> list[float]:
    raw = sp.check_output(
        ["ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-map", "0:a:0", "-f", "s16le", "pipe:1"]
    )
    samples = np.frombuffer(raw, dtype="<i2").reshape(-1, 2)
    require(abs(len(samples) - 48000 * TOTAL_SECONDS) <= 1536, "Decoded sound length mismatch.")
    rms = [float(np.sqrt(np.mean((track.astype(np.float32) / 32768.0) ** 2))) for track in samples.T]
    require(min(rms) > 0.00003, "Silent audio channel.")
    return [round(r, 6) for r in rms]


def test(path: Path, timing: bool = False, out_dir: Path = Path("work")) -> dict:
    v, a = check_streams(probe(path), timing)
    sound = audio_rms(path)
    cmd = [
        "ffmpeg",
        "-xerror",
        "-hide_banner",
        "-v",
        "error",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-vf",
        f"scale={WIDTH}:{HEIGHT}:flags=area",
        "-pix_fmt",
        "bgr24",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    cells, shots, dark = [], [], []
    i = 0
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        try:
            for n, length in enumerate(LENGTHS, 1):
                series = []
                levels = []
                N = length * FPS
                for local in range(N):
                    data = proc.stdout.read(WIDTH * HEIGHT * 3)
                    require(len(data) == WIDTH * HEIGHT * 3, f"Incomplete frame {i}.")
                    frame = np.frombuffer(data, np.uint8).reshape(HEIGHT, WIDTH, 3)
                    levels.append(float(frame.mean()))
                    # Disregard the deliberate opening and closing fades.
                    if 15 <= i < TOTAL_FRAMES - 16:
                        if levels[-1] < 2:
                            dark.append(i)
                        series.append(signature(frame))
                    if local == int(0.58 * N):
                        cells.append(frame)
                    i += 1
                med, peak = motion(series)
                shots.append(
                    dict(
                        shot=n,
                        frames=N,
                        lag7_median=round(med, 4),
                        lag7_peak=round(peak, 4),
                        min_mean=round(min(levels), 3),
                        max_mean=round(max(levels), 3),
                    )
                )
            require(not proc.stdout.read(1), "Excess frames after the cut.")
            require(proc.wait() == 0, "FFmpeg decode failed.")
        finally:
            if proc.poll() is None:
                proc.kill()
    slow = [d["shot"] for d in shots if d["lag7_median"] < MIN_MOTION]
    ok = not dark and (timing or not slow)
    kind = "timing-proof" if timing else "finished-film"
    result = dict(
        file=path.name,
        kind=kind,
        passed=ok,
        width=v["width"],
        height=v["height"],
        fps=FPS,
        decoded_frames=i,
        video_seconds=float(v["duration"]),
        audio_seconds=float(a["duration"]),
        stereo_rms=sound,
        interior_dark=dark,
        motion_threshold=MIN_MOTION,
        low_motion=slow,
        shots=shots,
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"qa-{path.stem}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    sheet = np.vstack([np.hstack(cells[j : j + 5]) for j in range(0, len(cells), 5)])
    cv.imencode(".jpg", sheet, [cv.IMWRITE_JPEG_QUALITY, 95])[1].tofile(
        str(out_dir / f"contact-{path.stem}.jpg")
    )
    print(
        f"{path.name}: {kind}, {i} decoded frames, {a['duration']} s stereo. "
        f"Dark interior: {dark}. Low motion: {slow}."
    )
    require(ok, "Inspect the indicated shots; the result is not certified.")
    return result


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("files", nargs="*", type=Path)
    p.add_argument(
        "--timing-proof",
        action="store_true",
        help="Check timing/audio only; requires a marked sparse movie.",
    )
    p.add_argument("--out-dir", type=Path, default=Path("work"))
    args = p.parse_args()
    files = args.files or sorted(Path("final").glob("*.mp4"))
    if not files:
        p.error("Supply an MP4 or place one in final/.")
    for path in files:
        test(path, args.timing_proof, args.out_dir)


if __name__ == "__main__":
    main()
