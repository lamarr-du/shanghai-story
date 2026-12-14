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

from blender.core.timing import FPS, LENGTHS, PROFILES, TOTAL_SECONDS
from blender.core.png import png_envelope

# Exact title/subtitle schedule from Script Chapter 4 (zero text on Shots 23 & 28!)
LABELS: dict[int, tuple[float, float, str, str]] = {
    2: (5.0, 7.5, "中国  上海", "SHANGHAI, CHINA"),
    4: (12.5, 15.5, "武康大楼", "WUKANG MANSION"),
    7: (25.5, 28.5, "朱家角 · 放生桥", "FANGSHENG BRIDGE"),
    12: (45.0, 47.5, "崇明东滩", "CHONGMING DONGTAN"),
    30: (116.0, 120.0, "上海·万象流转", "SHANGHAI · A WORLD IN MOTION"),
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
    """Pick a font with actual title coverage, not a fallback full of missing glyphs."""
    chinese = kind == "cn"
    flag = "SH_FONT_CN" if chinese else "SH_FONT_EN"
    required = {
        c for row in LABELS.values() for c in row[2 if chinese else 3] if not c.isspace() and c != "·"
    }
    names = (
        [
            "NotoSerifSC-Medium.otf",
            "NotoSerifSC-Medium.ttf",
            "NotoSerifCJKsc-Medium.otf",
            "NotoSerifCJK-Regular.ttc",
            "NotoSerifCJK-Bold.ttc",
            "NotoSansCJK-Regular.ttc",
            "STZHONGS.TTF",
            "simsun.ttc",
            "Songti.ttc",
            "msyh.ttc",
        ]
        if chinese
        else [
            "Newsreader-Regular.ttf",
            "Newsreader_24pt-Regular.ttf",
            "Newsreader_400Regular.ttf",
            "PlayfairDisplay_400Regular.ttf",
            "BASKVILL.TTF",
            "georgia.ttf",
            "DejaVuSerif.ttf",
            "LiberationSerif-Regular.ttf",
            "Times New Roman.ttf",
        ]
    )
    roots = (
        ROOT / "fonts",
        Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts",
        Path("/usr/share/fonts/opentype/noto"),
        Path("/usr/share/fonts/truetype/artifacts/newsreader"),
        Path("/usr/share/fonts/truetype/artifacts/playfair-display"),
        Path("/usr/share/fonts/truetype/dejavu"),
        Path("/usr/share/fonts/truetype/liberation2"),
        Path("/System/Library/Fonts/Supplemental"),
        Path("/System/Library/Fonts"),
    )
    explicit = os.getenv(flag)
    candidates = [Path(explicit)] if explicit else [p / name for name in names for p in roots]
    for path in candidates:
        if not path.is_file():
            continue
        # Noto CJK collections put SC in face 2. A standalone SC OTF uses face 0.
        noto_cjk = "notoserifcjk" in path.name.lower() or "notosanscjk" in path.name.lower()
        index = 2 if chinese and noto_cjk and path.suffix.lower() == ".ttc" else 0
        font = skia.Typeface.MakeFromFile(str(path), index)
        if font is not None and all(font.unicharToGlyph(ord(c)) for c in required):
            return font
    if not chinese and not explicit:
        font = skia.Typeface.MakeDefault()
        if font and all(font.unicharToGlyph(ord(c)) for c in required):
            return font
    raise RuntimeError(
        f"No usable title font. Set {flag} to a local font file "
        + ("with Chinese glyphs (e.g. Noto Serif SC)." if chinese else "with Latin glyphs.")
    )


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
    y, x = np.ogrid[-1 : 1 : h * 1j, -1 : 1 : w * 1j]
    # Gentle cinema lens vignette (much subtler than old version)
    falloff = np.uint8(np.minimum(255, 255 * (1.0 - 0.055 * (x * x + y * y) ** 1.7)))
    noise = np.random.default_rng(1001).normal(0, 1.35, (h + 128, w + 128))
    return cv2.merge([falloff] * 3), np.uint8(np.clip(noise + 6, 0, 12))


@lru_cache(12)
def _title_layer(cn: str, en: str, large: bool, width: int) -> np.ndarray:
    """Downsample premultiplied glyphs once, not bilinear point samples per frame.

    At 540p a letter's hairline can fall entirely between point samples.
    Area filtering preserves coverage. A one-source-pixel optical correction
    keeps small serif location names readable on the draft as well.
    """
    layer = np.asarray(_render_title_bitmap(cn, en, large))
    if width <= 1280:
        layer = cv2.dilate(layer, np.ones((2, 2), np.uint8))
    if width == 3840:
        return layer
    h, w = layer.shape[:2]
    return cv2.resize(
        layer,
        (max(1, round(w * width / 3840)), max(1, round(h * width / 3840))),
        interpolation=cv2.INTER_AREA if width < 3840 else cv2.INTER_LANCZOS4,
    )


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
            layer = _title_layer(cn_txt, en_txt, lg, width)
            sc = width / 3840.0
            x = round((420 if lg else 235) * sc)
            y = round(((140 if lg else 1690) + 14.0 * (1 - op)) * sc)
            h, w = layer.shape[:2]
            region = img[y : y + h, x : x + w]
            # N32 surfaces are premultiplied BGRA on the supported platforms.
            if op < 1:
                layer = cv2.convertScaleAbs(layer, alpha=op)
            inv_a = 255 - layer[:, :, 3]
            cv2.multiply(region, cv2.cvtColor(inv_a, cv2.COLOR_GRAY2BGR), scale=1.0 / 255.0, dst=region)
            cv2.add(region, cv2.cvtColor(layer, cv2.COLOR_BGRA2BGR), dst=region)

    # Opening fade-in (0.44s) & closing fade-out (0.50s -> pure black frame 3599)
    fade_val = min(_ease(timecode / 0.44), _ease((TOTAL_SECONDS - timecode - 1.0 / FPS) / 0.50))
    if fade_val < 1.0:
        cv2.convertScaleAbs(img, alpha=fade_val, dst=img)
    return img


def frame_plan(folder: Path, count: int, sparse: bool = False) -> list[Path]:
    """Prove completeness before encoding. Only explicit sparse mode holds frames."""
    expected = [folder / f"{i:04d}.png" for i in range(1, count + 1)]
    available = [i for i, p in enumerate(expected) if p.is_file()]
    if not available:
        raise FileNotFoundError(f"No numbered PNG frames in {folder}")
    if len(available) == count:
        return expected
    if not sparse:
        first = next(p for p in expected if not p.is_file())
        raise FileNotFoundError(
            f"{first} missing ({len(available)}/{count}). "
            "Use --allow-sparse only for a marked timing proof."
        )
    return [expected[min(available, key=lambda j: abs(j - i))] for i in range(count)]


def read_png(path: Path) -> np.ndarray:
    """Decode at original precision; reject corrupt frames instead of freezing the previous one."""
    data = path.read_bytes()
    if not png_envelope(data):
        raise ValueError(f"Invalid or truncated PNG: {path}")
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
    if image is None or image.ndim != 3 or image.shape[2] not in (3, 4):
        raise ValueError(f"Invalid RGB(A) PNG: {path}")
    if image.shape[1] * 9 != image.shape[0] * 16:
        raise ValueError(f"Expected a 16:9 frame: {path}")
    return image[:, :, :3]


def write_jpg(path: Path, image: np.ndarray, quality: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, data = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise OSError(f"JPEG encoder failed for {path}")
    path.write_bytes(data.tobytes())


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
    if not audio_wav.is_file():
        raise FileNotFoundError(f"Missing soundtrack: {audio_wav}. Run python score.py first.")
    if width <= 0 or height <= 0 or width * 9 != height * 16 or width % 2 or height % 2:
        raise ValueError("Output must be even and 16:9 (width a multiple of 32).")
    plans = [
        frame_plan(frames_root / f"shot_{n:02d}", sec * FPS, allow_still_fallback)
        for n, sec in enumerate(LENGTHS, 1)
    ]
    for key in ("cn", "en"):
        _load_typeface(key)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    tmp_mp4 = out_mp4.with_suffix(".part.mp4")

    cmd = [
        "ffmpeg",
        "-y",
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
        str(audio_wav),
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-vf",
        "scale=out_color_matrix=bt709:flags=lanczos,format=yuv420p",
        "-c:v",
        "libx264",
        "-preset",
        preset,
        "-crf",
        str(crf),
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
        "title=上海·万象流转 | Shanghai · A World in Motion",
        "-metadata",
        "comment=" + ("SPARSE TIMING PROOF" if allow_still_fallback else "Full render"),
        "-movflags",
        "+faststart",
        str(tmp_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    global_f = 0
    try:
        for shot_num, plan in enumerate(plans, 1):
            previous = None
            expected_shape = None
            for lf, fpath in enumerate(plan, 1):
                if fpath != previous:
                    last_img = read_png(fpath)
                    previous = fpath
                    shape = (last_img.shape, last_img.dtype)
                    if expected_shape and shape != expected_shape:
                        raise ValueError(f"Inconsistent frame size or bit depth: {fpath}")
                    expected_shape = shape
                out_frame = process_frame(last_img, shot_num, global_f, width, height, subs=True)
                if allow_still_fallback:
                    scale = max(0.3, width / 2000.0)
                    cv2.putText(
                        out_frame,
                        "TIMING PROOF / HELD FRAMES",
                        (8, max(12, int(height * 0.041))),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        scale,
                        (155, 191, 217),
                        max(1, round(scale * 1.5)),
                        cv2.LINE_AA,
                    )
                if lf == int(len(plan) * 0.58):
                    prev_dir = (
                        ROOT / "work" / "sparse-preview" if allow_still_fallback else ROOT / "preview"
                    )
                    write_jpg(
                        prev_dir / f"{shot_num:02d}.jpg",
                        cv2.resize(out_frame, (1280, 720), interpolation=cv2.INTER_AREA),
                        94,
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
        proc.wait()
        tmp_mp4.unlink(missing_ok=True)


def build_stills_contact_sheet(stills_dir: Path, out_jpg: Path, tile_w: int = 384) -> None:
    """Create a 6x5 (30-shot) contact sheet from rendered stills directory."""
    tile_h = tile_w * 9 // 16
    tiles = []
    for s in range(1, 31):
        matches = sorted(stills_dir.glob(f"shot{s:02d}_*.png"))
        if matches:
            im = read_png(matches[len(matches) // 2])
            if im.dtype == np.uint16:
                im = (im / 257.0).round().astype(np.uint8)
            tile = cv2.resize(im, (tile_w, tile_h), interpolation=cv2.INTER_AREA)
        else:
            raise FileNotFoundError(f"Missing still for shot {s:02d}")
        cv2.putText(
            tile, f"{s:02d}", (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (230, 240, 250), 2, cv2.LINE_AA
        )
        tiles.append(tile)
    sheet = np.vstack([np.hstack(tiles[r : r + 5]) for r in range(0, 30, 5)])
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    write_jpg(out_jpg, sheet, 95)
    print(f"[contact] wrote {out_jpg} ({sheet.shape[1]}x{sheet.shape[0]})", flush=True)


def build_cover_from_frame(frame_png: Path, out_jpg: Path, small_jpg: Path | None = None) -> None:
    """Create a 3840x2160 cinema cover JPEG from a Blender hero frame + clean serif title card."""
    raw = read_png(frame_png)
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
    c.drawImage(
        tx, 420.0, 110.0, skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=0.96)
    )
    layer = np.asarray(sub.makeImageSnapshot())
    inv_a = 255 - layer[:, :, 3]
    cv2.multiply(img, cv2.cvtColor(inv_a, cv2.COLOR_GRAY2BGR), scale=1.0 / 255.0, dst=img)
    cv2.add(img, cv2.cvtColor(layer, cv2.COLOR_BGRA2BGR), dst=img)

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    write_jpg(out_jpg, img, 96)
    print(f"[cover] wrote {out_jpg} (3840x2160)", flush=True)
    if small_jpg is not None:
        small_jpg.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(
            str(small_jpg),
            cv2.resize(img, (1088, 612), interpolation=cv2.INTER_AREA),
            [cv2.IMWRITE_JPEG_QUALITY, 94],
        )


def main() -> None:
    p = argparse.ArgumentParser(
        description="Composite Blender PNG frames + typography + audio into MP4."
    )
    p.add_argument("--profile", choices=tuple(PROFILES), default="preview")
    p.add_argument("--frames-dir", type=str, default=None)
    p.add_argument("--audio", type=str, default=str(ROOT / "soundtrack.wav"))
    p.add_argument("--out", type=str, default=None)
    p.add_argument("--width", type=int, default=None)
    p.add_argument("--crf", type=str, default="17")
    p.add_argument("--preset", type=str, default="fast")
    p.add_argument(
        "--allow-sparse",
        action="store_true",
        help="Hold nearest rendered frame for sparse rough-cut assembly",
    )
    p.add_argument(
        "--stills-contact",
        type=str,
        default=None,
        help="Build 30-shot contact sheet from stills folder",
    )
    p.add_argument(
        "--cover", type=str, default=None, help="Build 3840x2160 Cover.jpg from a hero PNG frame"
    )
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
    w = args.width if args.width is not None else prof.width
    if w <= 0 or w % 32:
        p.error("--width must be a positive multiple of 32")
    h = w * 9 // 16
    frames_dir = Path(args.frames_dir) if args.frames_dir else (ROOT / "work" / "frames" / args.profile)
    stem = "Shanghai-timing-SPARSE" if args.allow_sparse else "Shanghai-blender"
    out_mp4 = Path(args.out) if args.out else (ROOT / "work" / f"{stem}-{w}x{h}.mp4")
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
