"""Remote Linux GPU render orchestrator (sandboxed inside a user-configured remote base directory).

All remote files, caches, temp dirs, synced code, and rendered frames live strictly under the
configured `remote_base` directory (never writing to default /home or /tmp). Before rendering,
checks `nvidia-smi` to ensure sufficient free VRAM remains alongside any co-tenant GPU workloads.

Configuration precedence (no host, username, or path is hardcoded in source):
  1. CLI flags: --host, --remote-base, --remote-python
  2. Environment variables: SH_REMOTE_HOST, SH_REMOTE_BASE, SH_REMOTE_PY
  3. Gitignored local config file: remote_render.local.json (in repo root, or --config)
     Example remote_render.local.json:
       {
         "host": "user@gpu-server",
         "remote_base": "/path/to/remote/sandbox"
       }

Examples:
  python blender/remote_render.py sync
  python blender/remote_render.py bench
  python blender/remote_render.py render --profile preview --engine auto --device optix --resume
  python blender/remote_render.py status --profile preview
  python blender/remote_render.py pull --profile preview
"""
from __future__ import annotations

import argparse
import io
import json
import os
import shlex
import subprocess
import sys
import tarfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = ROOT / "remote_render.local.json"


@dataclass(frozen=True)
class RemoteConfig:
    host: str
    base: str
    python: str
    repo: str

    def sandbox_env_exports(self) -> str:
        b = shlex.quote(self.base)
        repo = shlex.quote(self.repo)
        return "\n".join([
            f"REMOTE_BASE={b}",
            f"REMOTE_REPO={repo}",
            'export HOME="${REMOTE_BASE}/.home"',
            'export TMPDIR="${REMOTE_BASE}/.tmp"',
            'export TEMP="${REMOTE_BASE}/.tmp"',
            'export TMP="${REMOTE_BASE}/.tmp"',
            'export XDG_CACHE_HOME="${REMOTE_BASE}/.cache"',
            'export XDG_CONFIG_HOME="${REMOTE_BASE}/.config"',
            'export CUDA_CACHE_PATH="${REMOTE_BASE}/.cache/cuda"',
            'export OPTIX_CACHE_PATH="${REMOTE_BASE}/.cache/optix"',
            'export CYCLES_OPTIX_CACHE_DIR="${REMOTE_BASE}/.cache/optix"',
            "export SH_VERBOSE=1",
            'mkdir -p "${REMOTE_BASE}/.home" "${REMOTE_BASE}/.tmp" "${REMOTE_BASE}/.cache/cuda" '
            '"${REMOTE_BASE}/.cache/optix" "${REMOTE_BASE}/.config" "${REMOTE_REPO}"',
        ])


def _load_remote_config(args: argparse.Namespace) -> RemoteConfig:
    cfg_data: dict[str, str] = {}
    cfg_path = Path(args.config) if args.config else DEFAULT_CONFIG_PATH
    if cfg_path.is_file():
        loaded = json.loads(cfg_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            cfg_data = {str(k): str(v) for k, v in loaded.items() if v is not None}

    host = (args.host or os.environ.get("SH_REMOTE_HOST") or cfg_data.get("host") or "").strip()
    base = (args.remote_base or os.environ.get("SH_REMOTE_BASE") or cfg_data.get("remote_base") or "").strip().rstrip("/")
    if not host or not base:
        raise SystemExit(
            "Missing remote render configuration. Provide --host and --remote-base, "
            "set SH_REMOTE_HOST / SH_REMOTE_BASE, or create gitignored remote_render.local.json "
            'with {"host": "user@gpu-server", "remote_base": "/path/to/remote/sandbox"}.'
        )
    remote_py = (
        args.remote_python
        or os.environ.get("SH_REMOTE_PY")
        or cfg_data.get("remote_python")
        or f"{base}/venv/bin/python"
    ).strip()
    remote_repo = f"{base}/repo"
    return RemoteConfig(host=host, base=base, python=remote_py, repo=remote_repo)


def _ssh_bash(cfg: RemoteConfig, script: str, stream: bool = True) -> int:
    """Execute a clean LF-only bash script over stdin on the remote host."""
    full_script = "set -e\n" + cfg.sandbox_env_exports() + "\n" + script.lstrip("\ufeff")
    full_script = full_script.replace("\r\n", "\n")
    cmd = ["ssh", "-o", "BatchMode=yes", "-o", "ServerAliveInterval=30", cfg.host, "bash -s"]
    if stream:
        proc = subprocess.run(cmd, input=full_script.encode("utf-8"))
        return proc.returncode
    proc = subprocess.run(cmd, input=full_script.encode("utf-8"), capture_output=True)
    sys.stdout.write(proc.stdout.decode("utf-8", errors="replace"))
    sys.stderr.write(proc.stderr.decode("utf-8", errors="replace"))
    return proc.returncode


def cmd_sync(args: argparse.Namespace, cfg: RemoteConfig) -> None:
    """Pack local blender/ source tree (no __pycache__) and extract into remote repo."""
    buf = io.BytesIO()
    count = 0
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for p in sorted((ROOT / "blender").rglob("*")):
            if "__pycache__" in p.parts or p.suffix in (".pyc", ".pyo"):
                continue
            if p.is_file():
                rel = p.relative_to(ROOT).as_posix()
                tf.add(p, arcname=rel)
                count += 1
    data = buf.getvalue()
    print(f"[sync] streaming {count} files ({len(data) / 1024:.1f} KiB) -> remote repo", flush=True)
    q_repo = shlex.quote(cfg.repo)
    remote_cmd = (
        f"mkdir -p {q_repo} && "
        f"rm -rf {q_repo}/blender && "
        f"tar -xzf - -C {q_repo}"
    )
    proc = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", cfg.host, remote_cmd],
        input=data,
    )
    if proc.returncode != 0:
        raise SystemExit(f"Sync failed with exit code {proc.returncode}")
    print("[sync] done.", flush=True)


def cmd_status(args: argparse.Namespace, cfg: RemoteConfig) -> None:
    """Inspect remote GPU VRAM & rendered frame counts."""
    prof = shlex.quote(args.profile)
    q_py = shlex.quote(cfg.python)
    script = f"""
echo "=== GPU Status ==="
nvidia-smi --query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu --format=csv
echo "=== Disk Usage ==="
du -sh "${{REMOTE_REPO}}/work/frames/{args.profile}" 2>/dev/null || echo "0 (no frames yet)"
echo "=== Frame Counts ({args.profile}) ==="
{q_py} - {prof} <<'PY'
from pathlib import Path
import os, sys
repo = Path(os.environ["REMOTE_REPO"]) if "REMOTE_REPO" in os.environ else Path.cwd()
sys.path.insert(0, str(repo))
from blender.core.scene import LENGTHS, FPS
prof = sys.argv[1]
base = repo / "work" / "frames" / prof
total_done = 0
total_need = sum(LENGTHS) * FPS
for i, sec in enumerate(LENGTHS, 1):
    need = sec * FPS
    d = base / f"shot_{{i:02d}}"
    n = sum(1 for p in d.glob("*.png") if p.stat().st_size > 1024) if d.is_dir() else 0
    total_done += n
    if n < need:
        print(f"  shot {{i:02d}}: {{n:3d}}/{{need:3d}}")
print(f"TOTAL: {{total_done}}/{{total_need}} ({{100.0*total_done/total_need:.1f}}%)")
PY
"""
    script = 'export REMOTE_REPO\n' + script
    rc = _ssh_bash(cfg, script)
    if rc != 0:
        raise SystemExit(rc)


def cmd_bench(args: argparse.Namespace, cfg: RemoteConfig) -> None:
    """Benchmark sample frames on remote GPU across resolutions/engines/denoisers and report VRAM."""
    q_py = shlex.quote(cfg.python)
    script = f"""
export REMOTE_BASE REMOTE_REPO
cd "${{REMOTE_REPO}}"
nvidia-smi --query-gpu=name,memory.used,memory.free,utilization.gpu --format=csv
{q_py} - <<'PY'
import os, time, subprocess
from pathlib import Path
import bpy
from blender.core.scene import init_scene
from blender.shots import get_shot_builder

def gpu_mem():
    out = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=memory.used,memory.free", "--format=csv,noheader"],
        text=True,
    ).strip()
    return out

out_dir = Path(os.environ["REMOTE_BASE"]) / ".tmp" / "bench"
out_dir.mkdir(parents=True, exist_ok=True)

cases = [
    ("shot23_1080p_optix_32spp_oidn", 23, "preview", "cycles", "optix", 32, "OPENIMAGEDENOISE", "8"),
    ("shot23_1080p_optix_32spp_optixdn", 23, "preview", "cycles", "optix", 32, "OPTIX", "8"),
    ("shot23_4k_optix_48spp_optixdn", 23, "final", "cycles", "optix", 48, "OPTIX", "8"),
    ("shot02_4k_optix_32spp_optixdn", 2, "final", "cycles", "optix", 32, "OPTIX", "8"),
    ("shot02_1080p_optix_32spp_optixdn", 2, "preview", "cycles", "optix", 32, "OPTIX", "8"),
    ("shot02_1080p_eevee", 2, "preview", "eevee", "auto", 24, "OPENIMAGEDENOISE", "8"),
]

for name, shot_num, prof, eng, dev, spp, dn, depth in cases:
    try:
        t0 = time.perf_counter()
        scene = init_scene(shot_num, profile_name=prof, engine=eng, device=dev)
        scene.render.image_settings.color_depth = depth
        if scene.render.engine == "CYCLES":
            scene.cycles.samples = spp
            scene.cycles.denoiser = dn
        elif hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = spp
        get_shot_builder(shot_num)(scene)
        t_build = time.perf_counter() - t0
        scene.frame_set(45)
        scene.render.filepath = str(out_dir / f"{{name}}_f1.png")
        t1 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        dt1 = time.perf_counter() - t1

        scene.frame_set(46)
        scene.render.filepath = str(out_dir / f"{{name}}_f2.png")
        t2 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        dt2 = time.perf_counter() - t2
        sz = (out_dir / f"{{name}}_f2.png").stat().st_size / 1024
        print(f"[BENCH] {{name:34s}} build={{t_build:.2f}}s  f1={{dt1:.2f}}s  f2={{dt2:.2f}}s  png={{sz:.0f}}KB  GPU={{gpu_mem()}}", flush=True)
    except Exception as e:
        print(f"[BENCH] {{name:34s}} FAILED: {{e}}", flush=True)
PY
rm -rf "${{REMOTE_BASE}}/.tmp/bench"
"""
    rc = _ssh_bash(cfg, script)
    if rc != 0:
        raise SystemExit(rc)


def cmd_render(args: argparse.Namespace, cfg: RemoteConfig) -> None:
    """Run isolated single-shot rendering on the remote GPU with VRAM safety guard."""
    shots_arg = " ".join(str(s) for s in args.shots) if args.shots else ""
    extra = [
        f"--profile {shlex.quote(args.profile)}",
        f"--engine {shlex.quote(args.engine)}",
        f"--device {shlex.quote(args.device)}",
        f"--step {int(args.step)}",
    ]
    if args.samples is not None:
        extra.append(f"--samples {int(args.samples)}")
    if args.denoiser is not None:
        extra.append(f"--denoiser {shlex.quote(args.denoiser)}")
    if args.color_depth is not None:
        extra.append(f"--color-depth {shlex.quote(args.color_depth)}")
    if args.resume:
        extra.append("--resume")
    extra_str = " ".join(extra)
    q_py = shlex.quote(cfg.python)

    script = f"""
cd "${{REMOTE_REPO}}"
FREE_MIB=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -n 1 | tr -d ' ')
echo "[remote] GPU free VRAM: ${{FREE_MIB}} MiB (minimum required: {int(args.min_free_mib)} MiB)"
if [ "${{FREE_MIB}}" -lt "{int(args.min_free_mib)}" ]; then
    echo "[remote] ABORT: free VRAM (${{FREE_MIB}} MiB) below safety threshold {int(args.min_free_mib)} MiB" >&2
    exit 2
fi
{q_py} blender/render_shot.py {shots_arg} {extra_str}
"""
    rc = _ssh_bash(cfg, script)
    if rc != 0:
        raise SystemExit(rc)


def cmd_pull(args: argparse.Namespace, cfg: RemoteConfig) -> None:
    """Pull rendered PNG sequences from remote repo into local work/frames/<profile>."""
    prof = args.profile
    local_dir = ROOT / "work" / "frames" / prof
    local_dir.mkdir(parents=True, exist_ok=True)
    shots = args.shots or list(range(1, 31))
    shot_dirs = " ".join(f"shot_{s:02d}" for s in shots)
    print(f"[pull] streaming {prof} frames ({len(shots)} shots) -> {local_dir}", flush=True)

    q_frames = shlex.quote(f"{cfg.repo}/work/frames/{prof}")
    remote_cmd = f"cd {q_frames} && tar -cf - {shot_dirs}"
    proc = subprocess.Popen(
        ["ssh", "-o", "BatchMode=yes", "-o", "ServerAliveInterval=30", cfg.host, remote_cmd],
        stdout=subprocess.PIPE,
    )
    assert proc.stdout is not None
    extracted = 0
    with tarfile.open(fileobj=proc.stdout, mode="r|") as tf:
        for member in tf:
            if not member.isfile():
                continue
            target = local_dir / member.name
            target.parent.mkdir(parents=True, exist_ok=True)
            src = tf.extractfile(member)
            if src is not None:
                target.write_bytes(src.read())
                extracted += 1
                if extracted % 300 == 0:
                    print(f"[pull] extracted {extracted} PNG frames...", flush=True)
    rc = proc.wait()
    if rc != 0:
        raise SystemExit(f"Pull failed with exit code {rc}")
    print(f"[pull] done ({extracted} frames extracted into {local_dir}).", flush=True)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Remote Linux GPU render controller (configure via CLI, env vars, or gitignored remote_render.local.json)."
    )
    p.add_argument("--config", default=None, help="Path to local JSON config (default: remote_render.local.json)")
    p.add_argument("--host", default=None, help="SSH destination (or set SH_REMOTE_HOST)")
    p.add_argument("--remote-base", default=None, help="Sandboxed remote base directory (or set SH_REMOTE_BASE)")
    p.add_argument("--remote-python", default=None, help="Remote Python path (or set SH_REMOTE_PY)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("sync", help="Sync local blender/ code to remote sandbox")

    st = sub.add_parser("status", help="Show remote GPU VRAM and rendered frame counts")
    st.add_argument("--profile", choices=("draft", "preview", "final"), default="final")

    sub.add_parser("bench", help="Benchmark remote GPU Cycles OptiX & EEVEE frame times + VRAM")

    rd = sub.add_parser("render", help="Render shots on remote GPU")
    rd.add_argument("shots", nargs="*", type=int)
    rd.add_argument("--profile", choices=("draft", "preview", "final"), default="final")
    rd.add_argument("--engine", choices=("auto", "eevee", "cycles"), default="cycles")
    rd.add_argument("--device", choices=("auto", "cpu", "cuda", "optix"), default="optix")
    rd.add_argument("--samples", type=int, default=None)
    rd.add_argument("--denoiser", choices=("OPENIMAGEDENOISE", "OPTIX"), default=None)
    rd.add_argument("--color-depth", choices=("8", "16"), default="8")
    rd.add_argument("--step", type=int, default=1)
    rd.add_argument("--resume", action="store_true")
    rd.add_argument("--min-free-mib", type=int, default=4096)

    pl = sub.add_parser("pull", help="Pull rendered PNG frames back to local workspace")
    pl.add_argument("shots", nargs="*", type=int)
    pl.add_argument("--profile", choices=("draft", "preview", "final"), default="final")
    return p.parse_args()


if __name__ == "__main__":
    ns = parse_args()
    rcfg = _load_remote_config(ns)
    {"sync": cmd_sync, "status": cmd_status, "bench": cmd_bench, "render": cmd_render, "pull": cmd_pull}[ns.cmd](ns, rcfg)
