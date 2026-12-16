"""Pack a self-contained source tree. Run with --source-only to omit WAV exports."""

from __future__ import annotations
import argparse
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
# Deliberately not "zip .": no machine paths, local settings or intermediate images.
TOP = (
    ".gitignore",
    "README.md",
    "剧本.md",
    "验收报告.md",
    "二轮精修.md",
    "三轮精修.md",
    "四轮精修.md",
    "requirements.txt",
    "bike.py",
    "city.py",
    "cover.py",
    "culture.py",
    "frame.py",
    "future.py",
    "ink.py",
    "landscape.py",
    "make.py",
    "score.py",
    "shanghai.py",
    "street.py",
    "check.py",
    "share.py",
    "verify.py",
    "pack.py",
    "review.py",
    "check_story.py",
    "check_cameras.py",
    "check_bund.py",
    "test_pipeline.py",
)
REPORTS = (
    "validation/kinematics.json",
    "validation/images.json",
    "validation/qa-timing-final.json",
    "validation/round2-kinematics.json",
    "validation/round2-images.json",
    "validation/round2-baseline.json",
    "validation/round2-hd.json",
    "validation/round2-shoe-detail.json",
    "validation/round3-kinematics.json",
    "validation/round3-camera-r2.json",
    "validation/round3-camera-r3.json",
    "validation/round3-images.json",
    "validation/round3-baseline.json",
    "validation/round3-hd.json",
    "validation/round3-pilot.json",
    "validation/round3-qa-timing.json",
    "validation/round4-bund.json",
    "validation/round4-kinematics.json",
    "validation/round4-camera-r3.json",
    "validation/round4-camera-r4.json",
    "validation/round4-images.json",
    "validation/round4-pilot.json",
    "validation/round2-qa-timing.json",
)


def source_files(root: Path = ROOT) -> list[str]:
    names = set(TOP)
    for pkg in ("blender", "post"):
        for path in (root / pkg).rglob("*.py"):
            if not any(p.startswith(".") or p == "__pycache__" for p in path.relative_to(root).parts):
                names.add(path.relative_to(root).as_posix())
    for doc in REPORTS:
        if (root / doc).is_file():
            names.add(doc)
    for name in names:
        path = root / name
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"Missing or unsafe package member: {name}")
    return sorted(names)


def pack(root: Path, dest: Path) -> Path:
    names = source_files(root)
    dest.mkdir(parents=True, exist_ok=True)
    output = dest / "Shanghai-source.zip"
    tmp = output.with_suffix(".part.zip")
    try:
        with ZipFile(tmp, "w") as z:
            for name in names:
                data = (root / name).read_bytes()
                if name.endswith(".py"):
                    compile(data, name, "exec")
                info = ZipInfo(name, (2026, 12, 14, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        with ZipFile(tmp) as z:
            if z.testzip() or z.namelist() != names:
                raise ValueError("ZIP CRC or manifest mismatch.")
            for name in names:
                if z.read(name) != (root / name).read_bytes():
                    raise ValueError(f"Mismatched source bytes: {name}")
        tmp.replace(output)
    finally:
        tmp.unlink(missing_ok=True)
    print(f"{len(names)} files verified: {output}")
    return output


def digest(path: Path):
    with path.open("rb") as f:
        h = sha256()
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-only",
        action="store_true",
        help="No WAVs required; output just the archive and its hash.",
    )
    parser.add_argument("--out-dir", type=Path, default=ROOT / "final")
    args = parser.parse_args()
    dest = args.out_dir.resolve()
    archive = pack(ROOT, dest)
    checksum = f"{digest(archive)}  {archive.name}\n"
    archive.with_suffix(".zip.sha256").write_text(checksum, encoding="utf-8")
    print(checksum.strip())
    if args.source_only:
        return
    for a, b in [
        ("music.wav", "Music.wav"),
        ("soundtrack.wav", "Soundtrack.wav"),
        ("README.md", "README.md"),
    ]:
        if not (ROOT / a).is_file():
            parser.error(f"Run python score.py first. Missing: {a}")
        copyfile(ROOT / a, dest / b)
        if digest(ROOT / a) != digest(dest / b):
            raise ValueError(f"Copy failed: {a}")
    lines = [
        f"{digest(path)}  {path.name}\n"
        for path in sorted(dest.iterdir())
        if path.is_file() and path.name != "SHA256SUMS.txt"
    ]
    (dest / "SHA256SUMS.txt").write_text("".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
