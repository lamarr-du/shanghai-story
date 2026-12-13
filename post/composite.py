"""Post-production compositor for Blender-rendered PNG sequences.

Reads Blender 8-bit/16-bit PNG frame sequences (`work/frames/<profile>/shot_XX/NNNN.png`),
applies restrained per-act cinema finishing (NO harsh bottom black gradient bars!),
overlays refined typography (Noto Serif SC / Newsreader preferred, with clean fallback),
applies opening/closing fades (0.44s in, 0.50s out -> black frame 3599),
and encodes H.264 BT.709 30fps MP4 muxed with `soundtrack.wav`.

Usage:
  # Assemble full film from Blender frames in work/frames/preview/
  python post/composite.py --profile preview --out final/Shanghai-1920x1080.mp4

  # Assemble 4K UHD final master + 1080p share copy
  python post/composite.py --profile final --out final/Shanghai-3840x2160.mp4

  # Build quick 30-shot contact sheet from rendered stills in work/stills/draft/
  python post/composite.py --stills-contact work/stills/draft --out work/contact-blender-draft.jpg
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
import skia

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from blender.core.scene import FPS, LENGTHS, PROFILES

# Exact title/subtitle schedule from Script Chapter 4 (zero text on Shots 23 & 28!)
LABELS: dict[int, tuple[float, float, str, str]] = {
    2:  (5.0,   7.5,   "中国  上海",       "SHANGHAI, CHINA"),
    4:  (12.5,  15.5,  "武康大楼",         "WUKANG MANSION"),
    7:  (25.5,  28.5,  "朱家角 · 放生桥",  "FANGSHENG BRIDGE"),
    12: (45.0,  47.5,  "崇明东滩",         "CHONGMING DONGTAN"),
    30: (116.0, 120.0, "上海·万象流转",    "SHANGHAI · A WORLD IN MOTION"),
}

# Subtle per-act cinema color polish (BGR channel gains & micro contrast lift, keeping AgX integrity)
ACT_GRADE: dict[int, tuple[float, float, float]] = {
    1: (1.01, 1.00, 0.99),  # Act I: crisp cool morning clarity
    2: (1.00, 1.01, 1.01),  # Act II: open air & reed gold
    3: (1.02, 0.99, 1.01),  # Act III: rich indigo shadow + vermilion pop
    4: (1.01, 1.00, 1.01),  # Act IV: blue-hour steel + sunset warmth
    5: (1.02, 1.00, 1.00),  # Act V: deep Huangpu midnight blue
    6: (1.01, 1.00, 1.00),  # Act VI: luminous night return
}


def _act_for_shot(n: int) -> int:
    if n <= 5:
        return 1
    if n <= 12:
        return 2
    if n <= 18:
        return 3
    if n <= 22:
        return 4
    if n <= 28:
        return 5
    return 6


def _ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


@lru_cache(None)
def _load_typeface(kind: str) -> skia.Typeface:
    """Resolve Chinese/English serif fonts: prefer Noto Serif SC & Newsreader, cleanly fallback."""
    env_key = "SH_FONT_CN" if kind == "cn" else "SH_FONT_EN"
    if os.getenv(env_key):
        p = Path(os.environ[env_key])
        if p.is_file():
            tf = skia.Typeface.MakeFromFile(str(p))
            if tf is not None:
                return tf

    win_fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    local_fonts = ROOT / "fonts"
    candidates = (
        ["NotoSerifSC-Medium.otf", "NotoSerifSC-Medium.ttf", "NotoSerifCJKsc-Medium.otf", "STZHONGS.TTF", "simsun.ttc"]
        if kind == "cn"
        else ["Newsreader-Regular.ttf", "Newsreader_24pt-Regular.ttf", "BASKVILL.TTF", "georgia.ttf"]
    )
    for base in (local_fonts, win_fonts, Path("/usr/share/fonts")):
        for fname in candidates:
            p = base / fname
            if p.is_file():
                tf = skia.Typeface.MakeFromFile(str(p))
                if tf is not None:
                    return tf
    return skia.Typeface.MakeDefault()


def _rgb(col: str) -> int:
    return 0xFF000000 | int(col.strip("#"), 16)


def _paint(col: str, alpha: float = 1.0, stroke: float = 0.0, blur: float = 0.0) -> skia.Paint:
    p = skia.Paint(AntiAlias=True)
    p.setColor(_rgb(col))
    if alpha != 1.0:
        p.setAlphaf(max(0.0, min(1.0, alpha)))
    if stroke > 0:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        p.setStrokeCap(skia.Paint.kRound_Cap)
    if blur > 0:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


@lru_cache(8)
def _render_title_bitmap(main: str, eng: str, large: bool) -> skia.Image:
    """Render crisp 4K-mastered title card bitmap with subtle drop shadow (no opaque background box!)."""
    w, h = (3000, 720) if large else (1420, 320)
    sur = skia.Surface(w, h)
    c = sur.getCanvas()
    c.clear(0)

    def _draw_text(s: str, kind: str, size: float, x: float, y: float, track: float, col: str) -> None:
        ft = skia.Font(_load_typeface(kind), size)
        ft.setEdging(skia.Font.Edging.kAntiAlias)
        widths = [ft.measureText(ch) for ch in s]
        if large:
            x -= (sum(widths) + track * max(0, len(s) - 1)) / 2.0
        for ch, wd in zip(s, widths):
            if ch == "·":
                c.drawCircle(x + wd / 2.0, y - size * 0.315, 5.5 if size < 70 else 9.0, _paint(col))
                x += wd + track
                continue
            # Soft atmospheric drop shadow so text stays effortlessly legible on natural dark frame areas
            c.drawString(ch, x + 2.0, y + 4.5, ft, _paint("050E1D", 0.68, 0, 9.0))
            c.drawString(ch, x, y, ft, _paint(col))
            x += wd + track

    if large:
        # Script spec: 4K title ~172px CN, ~62px EN, slightly dimmer than brightest window lights (#F1E9D6)
        _draw_text(main, "cn", 172, w / 2.0, 345, 28, "F1E9D6")
        _draw_text(eng, "en", 58, w / 2.0, 468, 13, "E8D3AE")
        for sgn in (-1, 1):
            c.drawLine(w / 2.0 + sgn * 52, 548, w / 2.0 + sgn * 220, 548, _paint("E6BE86", 0.72, 2.0))
        c.drawCircle(w / 2.0, 548, 7.0, _paint("F1E9D6", 0.85))
    else:
        # Location subtitle: >= 6% from left, >= 8% from bottom, zero bottom black gradient strip!
        c.drawLine(24, 72, 24, 210, _paint("EAC486", 0.90, 4.5))
        _draw_text(main, "cn", 76, 66, 136, 9, "F5EFE2")
        _draw_text(eng, "en", 34, 70, 206, 7, "E9DFC9")

    return sur.makeImageSnapshot()


@lru_cache(2)
def _finish_buffers(w: int, h: int) -> tuple[np.ndarray, np.ndarray]:
    y, x = np.ogrid[-1:1 : h * 1j, -1:1 : w * 1j]
    # Gentle cinema lens vignette (much subtler than old version)
    falloff = np.uint8(np.minimum(255, 255 * (1.0 - 0.055 * (x * x + y * y) ** 1.7)))
    noise = np.random.default_rng(1001).normal(0, 1.35, (h + 128, w + 128))
    return cv2.merge([falloff] * 3), np.uint8(np.clip(noise + 6, 0, 12))


def process_frame(
    img_bgr: np.ndarray,
    shot_num: int,
    global_frame: int,
    width: int,
    height: int,
    subs: bool = True,
) -> np.ndarray:
    """Apply subtle per-act color polish, gentle film grain, typography, and exact opening/closing fade."""
    if img_bgr.shape[1] != width or img_bgr.shape[0] != height:
        interp = cv2.INTER_LANCZOS4 if width > img_bgr.shape[1] else cv2.INTER_AREA
        img = cv2.resize(img_bgr, (width, height), interpolation=interp)
    else:
        img = img_bgr.copy()

    # Convert 16-bit PNG smoothly to 8-bit BGR for H.264 output
    if img.dtype == np.uint16:
        img = np.uint8(np.clip(img.astype(np.float32) * (255.0 / 65535.0) + 0.5, 0, 255))

    # Subtle per-act channel harmony
    act = _act_for_shot(shot_num)
    gb, gg, gr = ACT_GRADE[act]
    if (gb, gg, gr) != (1.0, 1.0, 1.0):
        f_img = img.astype(np.float32)
        f_img[:, :, 0] *= gb
        f_img[:, :, 1] *= gg
        f_img[:, :, 2] *= gr
        img = np.clip(f_img, 0, 255).astype(np.uint8)

    # Gentle vignette + subtle moving 35mm organic grain
    vign, noise = _finish_buffers(width, height)
    cv2.multiply(img, vign, dst=img, scale=1.0 / 255.0)
    nx = (global_frame * 29) % 119
    ny = (global_frame * 11) % 122
    grain = cv2.cvtColor(noise[ny : height + ny, nx : width + nx], cv2.COLOR_GRAY2BGR)
    cv2.addWeighted(img, 1.0, grain, 1.0, -6.0, dst=img)

    timecode = global_frame / float(FPS)

    # Clean serif typography (NO opaque bottom gradient strip — composited directly onto natural dark shadow zones!)
    if subs and shot_num in LABELS:
        st, en, cn_txt, en_txt = LABELS[shot_num]
        lg = shot_num == 30
        fade_s = 0.50 if lg else 0.35
        op = _ease(min(timecode - st, en - timecode) / fade_s)
        if op > 0.002:
            tx = _render_title_bitmap(cn_txt, en_txt, lg)
            sc = width / 3840.0
            # Location subtitles respect >=6% left (230px @ 4K) & >=8% bottom margin
            px, py = (420.0, 140.0 + 14.0 * (1.0 - op)) if lg else (235.0, 1690.0 + 14.0 * (1.0 - op))
            sub = skia.Surface(width, height)
            c = sub.getCanvas()
            c.clear(0)
            c.scale(sc, sc)
            c.drawImage(tx, px, py, skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=op))
            layer = np.asarray(sub.makeImageSnapshot())
            inv_a = 255 - layer[:, :, 3]
            cv2.multiply(img, cv2.cvtColor(inv_a, cv2.COLOR_GRAY2BGR), scale=1.0 / 255.0, dst=img)
            cv2.add(img, cv2.cvtColor(layer, cv2.COLOR_BGRA2BGR), dst=img)

    # Opening fade-in (0.44s) & closing fade-out (0.50s -> pure black frame 3599)
    fade_val = min(_ease(timecode / 0.44), _ease((120.0 - timecode - 1.0 / FPS) / 0.50))
    if fade_val < 1.0:
        cv2.convertScaleAbs(img, alpha=fade_val, dst=img)
    return img


def assemble_film(
    frames_root: Path,
    out_mp4: Path,
    width: int,
    height: int,
    audio_wav: Path,
    crf: str = "16",
    preset: str = "medium",
    allow_still_fallback: bool = False,
) -> None:
    """Stream all 3,600 composited frames directly into FFmpeg H.264 BT.709 + AAC 320k."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    tmp_mp4 = out_mp4.with_suffix(".part.mp4")

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pixel_format", "bgr24",
        "-video_size", f"{width}x{height}", "-r", str(FPS), "-i", "-",
        "-i", str(audio_wav),
        "-map", "0:v", "-map", "1:a",
        "-vf", "scale=out_color_matrix=bt709:flags=lanczos,format=yuv420p",
        "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
        "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
        "-g", str(FPS * 2),
        "-c:a", "aac", "-b:a", "320k",
        "-metadata", "title=上海·万象流转 | Shanghai · A World in Motion",
        "-movflags", "+faststart",
        str(tmp_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    global_f = 0
    try:
        for shot_num, sec in enumerate(LENGTHS, 1):
            shot_dir = frames_root / f"shot_{shot_num:02d}"
            n_f = sec * FPS
            # Cache available PNGs in case of sparse-step rough cut
            avail = sorted(shot_dir.glob("*.png")) if shot_dir.is_dir() else []
            if not avail and not allow_still_fallback:
                raise FileNotFoundError(f"Missing rendered frames for shot {shot_num:02d} in {shot_dir}")
            last_img = None
            for lf in range(1, n_f + 1):
                fpath = shot_dir / f"{lf:04d}.png"
                if fpath.is_file():
                    raw = cv2.imread(str(fpath), cv2.IMREAD_UNCHANGED)
                    if raw is not None:
                        if raw.ndim == 3 and raw.shape[2] == 4:
                            raw = raw[:, :, :3]
                        last_img = raw
                elif last_img is None and avail:
                    raw = cv2.imread(str(avail[0]), cv2.IMREAD_UNCHANGED)
                    if raw is not None and raw.ndim == 3 and raw.shape[2] == 4:
                        raw = raw[:, :, :3]
                    last_img = raw
                if last_img is None:
                    raise FileNotFoundError(f"Could not load frame {fpath}")

                out_frame = process_frame(last_img, shot_num, global_f, width, height, subs=True)
                # Save representative preview JPEG at ~58% into each shot
                if lf == int(n_f * 0.58):
                    prev_dir = ROOT / "preview"
                    prev_dir.mkdir(exist_ok=True)
                    cv2.imwrite(
                        str(prev_dir / f"{shot_num:02d}.jpg"),
                        cv2.resize(out_frame, (1280, 720), interpolation=cv2.INTER_AREA),
                        [cv2.IMWRITE_JPEG_QUALITY, 94],
                    )
                proc.stdin.write(out_frame.tobytes())
                global_f += 1
            print(f"[composite] shot {shot_num:02d}/30 done (total frames={global_f})", flush=True)
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("FFmpeg encoding failed")
        tmp_mp4.replace(out_mp4)
        print(f"[composite] wrote {out_mp4} ({global_f} frames)", flush=True)
    finally:
        if proc.poll() is None:
            proc.kill()


def build_stills_contact_sheet(stills_dir: Path, out_jpg: Path, tile_w: int = 384) -> None:
    """Create a 6x5 (30-shot) contact sheet from rendered stills directory."""
    tile_h = tile_w * 9 // 16
    tiles = []
    for s in range(1, 31):
        matches = sorted(stills_dir.glob(f"shot{s:02d}_*.png"))
        if matches:
            im = cv2.imread(str(matches[len(matches) // 2]), cv2.IMREAD_COLOR)
            tile = cv2.resize(im, (tile_w, tile_h), interpolation=cv2.INTER_AREA)
        else:
            tile = np.zeros((tile_h, tile_w, 3), dtype=np.uint8)
        cv2.putText(tile, f"{s:02d}", (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (230, 240, 250), 2, cv2.LINE_AA)
        tiles.append(tile)
    sheet = np.vstack([np.hstack(tiles[r : r + 5]) for r in range(0, 30, 5)])
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_jpg), sheet, [cv2.IMWRITE_JPEG_QUALITY, 95])
    print(f"[contact] wrote {out_jpg} ({sheet.shape[1]}x{sheet.shape[0]})", flush=True)


def build_cover_from_frame(frame_png: Path, out_jpg: Path, small_jpg: Path | None = None) -> None:
    """Create a 3840x2160 cinema cover JPEG from a Blender hero frame + clean serif title card."""
    raw = cv2.imread(str(frame_png), cv2.IMREAD_UNCHANGED)
    if raw is None:
        raise FileNotFoundError(f"Could not read cover base frame: {frame_png}")
    if raw.ndim == 3 and raw.shape[2] == 4:
        raw = raw[:, :, :3]
    if raw.dtype == np.uint16:
        raw = np.uint8(np.clip(raw.astype(np.float32) * (255.0 / 65535.0) + 0.5, 0, 255))
    img = cv2.resize(raw, (3840, 2160), interpolation=cv2.INTER_LANCZOS4)

    # Subtle Act V midnight harmony + gentle vignette/grain
    f_img = img.astype(np.float32)
    f_img[:, :, 0] *= 1.02
    img = np.clip(f_img, 0, 255).astype(np.uint8)
    vign, noise = _finish_buffers(3840, 2160)
    cv2.multiply(img, vign, dst=img, scale=1.0 / 255.0)
    grain = cv2.cvtColor(noise[:2160, :3840], cv2.COLOR_GRAY2BGR)
    cv2.addWeighted(img, 1.0, grain, 1.0, -6.0, dst=img)

    # Composite 4K serif main title in upper calm sky band
    tx = _render_title_bitmap("上海·万象流转", "SHANGHAI · A WORLD IN MOTION", True)
    sub = skia.Surface(3840, 2160)
    c = sub.getCanvas()
    c.clear(0)
    c.drawImage(tx, 420.0, 110.0, skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=0.96))
    layer = np.asarray(sub.makeImageSnapshot())
    inv_a = 255 - layer[:, :, 3]
    cv2.multiply(img, cv2.cvtColor(inv_a, cv2.COLOR_GRAY2BGR), scale=1.0 / 255.0, dst=img)
    cv2.add(img, cv2.cvtColor(layer, cv2.COLOR_BGRA2BGR), dst=img)

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_jpg), img, [cv2.IMWRITE_JPEG_QUALITY, 96])
    print(f"[cover] wrote {out_jpg} (3840x2160)", flush=True)
    if small_jpg is not None:
        small_jpg.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(small_jpg), cv2.resize(img, (1088, 612), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 94])


def main() -> None:
    p = argparse.ArgumentParser(description="Composite Blender PNG frames + typography + audio into MP4.")
    p.add_argument("--profile", choices=("draft", "preview", "final"), default="preview")
    p.add_argument("--frames-dir", type=str, default=None)
    p.add_argument("--audio", type=str, default=str(ROOT / "soundtrack.wav"))
    p.add_argument("--out", type=str, default=None)
    p.add_argument("--width", type=int, default=None)
    p.add_argument("--crf", type=str, default="17")
    p.add_argument("--preset", type=str, default="fast")
    p.add_argument("--allow-sparse", action="store_true", help="Hold nearest rendered frame for sparse rough-cut assembly")
    p.add_argument("--stills-contact", type=str, default=None, help="Build 30-shot contact sheet from stills folder")
    p.add_argument("--cover", type=str, default=None, help="Build 3840x2160 Cover.jpg from a hero PNG frame")
    args = p.parse_args()

    if args.cover:
        out_p = Path(args.out) if args.out else (ROOT / "final" / "Cover.jpg")
        build_cover_from_frame(Path(args.cover), out_p, ROOT / "work" / "cover-small.jpg")
        return

    if args.stills_contact:
        out_p = Path(args.out) if args.out else (ROOT / "work" / "contact-blender.jpg")
        build_stills_contact_sheet(Path(args.stills_contact), out_p)
        return

    prof = PROFILES[args.profile]
    w = args.width or prof.width
    h = w * 9 // 16
    frames_dir = Path(args.frames_dir) if args.frames_dir else (ROOT / "work" / "frames" / args.profile)
    out_mp4 = Path(args.out) if args.out else (ROOT / "work" / f"Shanghai-blender-{w}x{h}.mp4")
    assemble_film(
        frames_root=frames_dir,
        out_mp4=out_mp4,
        width=w,
        height=h,
        audio_wav=Path(args.audio),
        crf=args.crf,
        preset=args.preset,
        allow_still_fallback=args.allow_sparse,
    )


if __name__ == "__main__":
    main()
