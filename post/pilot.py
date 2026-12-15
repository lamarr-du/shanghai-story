"""Independently finish an exact contiguous frame range with the project's compositor."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("repo", type=Path)
p.add_argument("frames", type=Path, help="Root of shot_XX/NNNN.png, render sequence layout.")
p.add_argument("soundtrack", type=Path)
p.add_argument("output", type=Path)
p.add_argument("--start", type=int, default=2610, help="First zero-based global frame.")
p.add_argument("--end", type=int, default=2670, help="Exclusive zero-based global frame.")
p.add_argument("--profile", default="preview", choices=("scout", "draft", "preview", "final"))
p.add_argument("--crf", default="17")
p.add_argument("--preset", default="fast")
a = p.parse_args()
sys.path.insert(0, str(a.repo.resolve()))
from post.composite import process_frame, read_png
from blender.core.timing import FPS, LENGTHS, PROFILES, TOTAL_FRAMES

if not 0 <= a.start < a.end <= TOTAL_FRAMES:
    p.error("Invalid global frame interval")
profile = PROFILES[a.profile]
width, height = profile.width, profile.height
rows, offset = [], 0
for shot, sec in enumerate(LENGTHS, 1):
    frames = FPS * sec
    for g in range(max(offset, a.start), min(offset + frames, a.end)):
        rows.append((g, shot, a.frames / f"shot_{shot:02d}" / f"{g - offset + 1:04d}.png"))
    offset += frames
if len(rows) != a.end - a.start:
    raise RuntimeError("Unexpected timing manifest length")
missing = [str(path) for _, _, path in rows if not path.is_file()]
if missing:
    raise FileNotFoundError(f"Missing {len(missing)} source frames; first is {missing[0]}")
with wave.open(str(a.soundtrack)) as wav:
    sr = wav.getframerate()
    if sr != 48000 or wav.getnchannels() != 2 or sr % FPS:
        raise ValueError("Expected project 48 kHz stereo soundtrack")
    if wav.getnframes() != sum(LENGTHS) * sr:
        raise ValueError("Expected the full mixed soundtrack")
sample_start, sample_end = a.start * sr // FPS, a.end * sr // FPS
n = len(rows)
a.output.parent.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix="cut-pilot-", dir=a.output.parent) as tmp:
    mp4 = Path(tmp) / "cut.mp4"
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pixel_format",
        "bgr24",
        "-video_size",
        f"{width}x{height}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(a.soundtrack),
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-af",
        f"atrim=start_sample={sample_start}:end_sample={sample_end},asetpts=PTS-STARTPTS",
        "-vf",
        "scale=out_color_matrix=bt709:flags=lanczos,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
        "-c:v",
        "libx264",
        "-preset",
        a.preset,
        "-crf",
        a.crf,
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-g",
        str(FPS * 2),
        "-c:a",
        "aac",
        "-b:a",
        "320k",
        "-metadata",
        "comment=Continuous film excerpt; not a full master",
        "-movflags",
        "+faststart",
        "-movie_timescale",
        "48000",
        "-video_track_timescale",
        "30000",
        str(mp4),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        for g, shot, path in rows:
            img = read_png(path)
            if img.shape != (height, width, 3) or img.dtype.itemsize != (int(profile.color_depth) // 8):
                raise ValueError(
                    f"Frame does not match profile: {path} shape={img.shape} dtype={img.dtype}"
                )
            enc.stdin.write(process_frame(img, shot, g, width, height, subs=True).tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("FFmpeg encode failed")
    probe = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", str(mp4)]
        )
    )
    video, audio = (
        next(x for x in probe["streams"] if x["codec_type"] == kind) for kind in ("video", "audio")
    )
    assert int(video["nb_read_frames"]) == n
    assert Fraction(video["r_frame_rate"]) == FPS
    assert (video["width"], video["height"]) == (width, height)
    assert video["color_space"] == video["color_primaries"] == video["color_transfer"] == "bt709"
    assert int(audio["sample_rate"]) == sr and audio["channels"] == 2
    expected_duration = Fraction(n, FPS)
    for stream in (video, audio):
        assert Fraction(stream["start_time"]) == 0
        assert Fraction(stream["duration_ts"]) * Fraction(stream["time_base"]) == expected_duration
    mp4.replace(a.output)
print(
    json.dumps(
        dict(
            frames=n,
            first=str(rows[0][2]),
            last=str(rows[-1][2]),
            audio_samples=[sample_start, sample_end],
            duration=str(expected_duration),
            profile=a.profile,
            file=str(a.output),
        ),
        ensure_ascii=False,
    )
)
