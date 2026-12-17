#!/usr/bin/env python3
"""Headless Google Colab L4+ Dual-Worker Dispatch & Queue Manager for ``geometor/pacioli``.

Maintains a prioritized full-resolution render queue (stills first, then QHD
``2560x1440 @ 30fps`` videos) across all polyhedra compiled into
``docsrc/_static/leonardo_studio/studio_scene.json``, plus two warm Colab GPU
worker notebooks (``1_of_2`` and ``2_of_2``) designed for Colab's 2-session
constraint:

- Strictly rejects weak T4 GPUs via ``runtime.unassign()`` before Drive auth or
  Blender install, keeping L4 / G4 / A100 workers active.
- Zero-popup ``RCLONE_CONF_B64`` Drive auth with ``drive.mount`` fallback.
- Continuous Drive-polled worker loop: automatically hot-reloads updated
  ``pacioli_studio_bundle.tar.gz`` payloads pushed from local waves (Pilot 12
  -> Archimedean -> Elevated -> Architectural) without restarting Colab tabs.
- 25-frame Drive checkpointing + 2 KB sentinel ``--resume`` + automatic remote
  ``ffmpeg`` CRF 16 QHD MP4 encoding on Colab CPU.

Subcommands:
  queue               Build ``renders/render_queue.json`` from ``studio_scene.json``.
  pack                Build ``renders/pacioli_studio_bundle.tar.gz`` (~0.5 MB).
  generate-notebooks  Emit Worker 1 & Worker 2 ``.ipynb`` notebooks in ``scripts/``.
  push                Sync bundle, queue, and worker notebooks to ``gdrive:PHOTON-MEDIA/pacioli_colab``.
  status              Report completed vs. remaining stills and videos on Google Drive.
  pull                Pull finished stills and MP4 videos from Google Drive via ``rclone``.
"""

from __future__ import annotations

import argparse
import json
import py_compile
import shutil
import subprocess
import tarfile
import tempfile
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCENE_JSON_PATH = REPO_ROOT / "docsrc" / "_static" / "leonardo_studio" / "studio_scene.json"
DEFAULT_QUEUE_OUT = REPO_ROOT / "renders" / "render_queue.json"
DEFAULT_BUNDLE_OUT = REPO_ROOT / "renders" / "pacioli_studio_bundle.tar.gz"
DEFAULT_NB_WORKER1 = REPO_ROOT / "scripts" / "colab_render_pacioli_worker1.ipynb"
DEFAULT_NB_WORKER2 = REPO_ROOT / "scripts" / "colab_render_pacioli_worker2.ipynb"
DEFAULT_CLI_WORKER2 = REPO_ROOT / "renders" / "run_pacioli_worker2.py"
DEFAULT_GDRIVE_REMOTE = "gdrive:PHOTON-MEDIA/pacioli_colab"

BUNDLE_FILES: tuple[Path, ...] = (
    Path("scripts/render_renaissance_studio.py"),
    Path("docsrc/_static/leonardo_studio/studio_scene.json"),
    Path("renders/render_queue.json"),
)


def _still_filename(
    rec: dict[str, Any],
    camera: str,
    joinery: str,
    explode: float = 0.0,
    assembly_step: float = -1.0,
) -> str:
    """Return the exact output PNG filename produced by ``render_renaissance_studio.py``."""
    pnum = int(rec["plate_num"])
    cslug = rec["catalog_slug"]
    mode = rec["mode"]
    if assembly_step >= 0.0:
        step_code = int(round(assembly_step * 10.0))
        return f"plate_{pnum:02d}_{cslug}_{mode}_build_{step_code:03d}.png"
    suffix_parts = [camera]
    if rec.get("joinery") and joinery != "monolithic":
        suffix_parts.append(joinery)
    if explode > 1e-4:
        suffix_parts.append("exploded")
    suffix = "_".join(suffix_parts)
    return f"plate_{pnum:02d}_{cslug}_{mode}_{suffix}.png"


def _anim_subdir(pnum: int, camera: str, joinery: str, mode_tag: str, has_joinery: bool) -> str:
    """Return the exact frame directory name produced by ``render_renaissance_studio.py``."""
    suffix_parts = [camera]
    if has_joinery and joinery != "monolithic":
        suffix_parts.append(joinery)
    return f"plate_{pnum:02d}_{'_'.join(suffix_parts)}_{mode_tag}"


def build_render_queue(
    scene_path: Path = SCENE_JSON_PATH,
    out_path: Path = DEFAULT_QUEUE_OUT,
    *,
    still_samples: int = 128,
    macro_samples: int = 160,
    video_samples: int = 64,
    loop_frames: int = 300,
    assembly_frames: int = 300,
    turntable_frames: int = 240,
) -> dict[str, Any]:
    """Generate prioritized stills-then-videos render queue from ``studio_scene.json``."""
    if not scene_path.is_file():
        raise FileNotFoundError(
            f"Missing studio_scene.json at {scene_path}. "
            "Run `python -m geometor.pacioli.craft_studio` first."
        )

    scene_data = json.loads(scene_path.read_text(encoding="utf-8"))
    solids: list[dict[str, Any]] = scene_data.get("solids", [])

    still_jobs: list[dict[str, Any]] = []
    hollow_video_jobs: list[dict[str, Any]] = []
    solid_video_jobs: list[dict[str, Any]] = []

    for rec in solids:
        pnum = int(rec["plate_num"])
        slug = str(rec["slug"])
        mode = str(rec["mode"])
        has_joinery = bool(rec.get("joinery"))

        if mode == "vacuum" and has_joinery:
            # Portrait hero & axonometric renders
            for cam, exp in (
                ("leonardo", 0.0),
                ("axonometric", 0.0),
                ("axonometric", 0.065),
            ):
                fname = _still_filename(rec, cam, "edge_bars", explode=exp)
                still_jobs.append(
                    {
                        "job_id": Path(fname).stem,
                        "kind": "still",
                        "plate_num": pnum,
                        "slug": slug,
                        "camera": cam,
                        "joinery": "edge_bars",
                        "explode": exp,
                        "assembly_step": -1.0,
                        "width": 2160,
                        "height": 2700,
                        "samples": still_samples,
                        "max_bounces": 8,
                        "output_file": fname,
                    }
                )

            # Face-board comparison portrait
            fb_name = _still_filename(rec, "leonardo", "face_boards")
            still_jobs.append(
                {
                    "job_id": Path(fb_name).stem,
                    "kind": "still",
                    "plate_num": pnum,
                    "slug": slug,
                    "camera": "leonardo",
                    "joinery": "face_boards",
                    "explode": 0.0,
                    "assembly_step": -1.0,
                    "width": 2160,
                    "height": 2700,
                    "samples": still_samples,
                    "max_bounces": 8,
                    "output_file": fb_name,
                }
            )

            # Square symmetry-axis & high-sample macro joinery stills
            for cam, exp, spp in (
                ("joinery_detail", 0.065, macro_samples),
                ("face_axis", 0.0, still_samples),
                ("edge_axis", 0.0, still_samples),
                ("vertex_axis", 0.0, still_samples),
            ):
                fname = _still_filename(rec, cam, "edge_bars", explode=exp)
                still_jobs.append(
                    {
                        "job_id": Path(fname).stem,
                        "kind": "still",
                        "plate_num": pnum,
                        "slug": slug,
                        "camera": cam,
                        "joinery": "edge_bars",
                        "explode": exp,
                        "assembly_step": -1.0,
                        "width": 2160,
                        "height": 2160,
                        "samples": spp,
                        "max_bounces": 8,
                        "output_file": fname,
                    }
                )

            # 4 progressive bench assembly milestones (20%, 50%, 80%, 98%)
            n_bars = len(rec["joinery"]["edge_bars"])
            seen_codes: set[int] = set()
            for frac in (0.20, 0.50, 0.80, 0.98):
                step_val = round(max(1.0, min(float(n_bars), n_bars * frac)), 1)
                code = int(round(step_val * 10.0))
                if code in seen_codes:
                    continue
                seen_codes.add(code)
                fname = _still_filename(rec, "axonometric", "edge_bars", assembly_step=step_val)
                still_jobs.append(
                    {
                        "job_id": Path(fname).stem,
                        "kind": "still",
                        "plate_num": pnum,
                        "slug": slug,
                        "camera": "axonometric",
                        "joinery": "edge_bars",
                        "explode": 0.0,
                        "assembly_step": step_val,
                        "width": 2160,
                        "height": 2160,
                        "samples": still_samples,
                        "max_bounces": 8,
                        "output_file": fname,
                    }
                )

            # QHD 30fps videos for hollow solid: axis_loop + bench assembly
            hollow_video_jobs.append(
                {
                    "job_id": f"{slug}_axis_loop_qhd",
                    "kind": "video",
                    "video_mode": "loop",
                    "plate_num": pnum,
                    "slug": slug,
                    "camera": "leonardo",
                    "joinery": "edge_bars",
                    "explode": 0.0,
                    "n_frames": loop_frames,
                    "fps": 30,
                    "width": 2560,
                    "height": 1440,
                    "samples": video_samples,
                    "max_bounces": 6,
                    "frames_subdir": _anim_subdir(pnum, "leonardo", "edge_bars", "loop", has_joinery),
                    "mp4_file": f"{slug}_axis_loop_qhd.mp4",
                }
            )
            hollow_video_jobs.append(
                {
                    "job_id": f"{slug}_assembly_qhd",
                    "kind": "video",
                    "video_mode": "assembly",
                    "plate_num": pnum,
                    "slug": slug,
                    "camera": "axonometric",
                    "joinery": "edge_bars",
                    "explode": 0.0,
                    "n_frames": assembly_frames,
                    "fps": 30,
                    "width": 2560,
                    "height": 1440,
                    "samples": video_samples,
                    "max_bounces": 6,
                    "frames_subdir": _anim_subdir(
                        pnum, "axonometric", "edge_bars", "assembly", has_joinery
                    ),
                    "mp4_file": f"{slug}_assembly_qhd.mp4",
                }
            )
        else:
            # Solidum plates: Leonardo & axonometric stills + QHD hanging-cord turntable
            for cam in ("leonardo", "axonometric"):
                fname = _still_filename(rec, cam, "monolithic")
                still_jobs.append(
                    {
                        "job_id": Path(fname).stem,
                        "kind": "still",
                        "plate_num": pnum,
                        "slug": slug,
                        "camera": cam,
                        "joinery": "monolithic",
                        "explode": 0.0,
                        "assembly_step": -1.0,
                        "width": 2160,
                        "height": 2700,
                        "samples": still_samples,
                        "max_bounces": 8,
                        "output_file": fname,
                    }
                )

            solid_video_jobs.append(
                {
                    "job_id": f"{slug}_turntable_qhd",
                    "kind": "video",
                    "video_mode": "turntable",
                    "plate_num": pnum,
                    "slug": slug,
                    "camera": "leonardo",
                    "joinery": "monolithic",
                    "explode": 0.0,
                    "n_frames": turntable_frames,
                    "fps": 30,
                    "width": 2560,
                    "height": 1440,
                    "samples": video_samples,
                    "max_bounces": 6,
                    "frames_subdir": _anim_subdir(pnum, "leonardo", "monolithic", "turntable", False),
                    "mp4_file": f"{slug}_turntable_qhd.mp4",
                }
            )

    all_jobs = still_jobs + hollow_video_jobs + solid_video_jobs
    queue_payload = {
        "schema_version": "geometor.pacioli.render_queue.v1",
        "plate_count": len(solids),
        "still_count": len(still_jobs),
        "video_count": len(hollow_video_jobs) + len(solid_video_jobs),
        "total_jobs": len(all_jobs),
        "jobs": all_jobs,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(queue_payload, indent=2) + "\n", encoding="utf-8")
    print(
        f"[queue] Wrote {out_path} ({len(solids)} plates: "
        f"{len(still_jobs)} stills + {len(hollow_video_jobs) + len(solid_video_jobs)} QHD videos)"
    )
    return queue_payload


def pack_bundle(
    out_tar: Path = DEFAULT_BUNDLE_OUT,
    queue_path: Path = DEFAULT_QUEUE_OUT,
) -> Path:
    """Package lean, self-contained Blender Cycles render bundle for Colab L4+ workers."""
    build_render_queue(SCENE_JSON_PATH, queue_path)

    out_tar.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    n_files = 0
    with tarfile.open(out_tar, "w:gz", compresslevel=6) as tf:
        for rel in BUNDLE_FILES:
            src = REPO_ROOT / rel
            if not src.is_file():
                raise FileNotFoundError(f"Missing required bundle file: {src}")
            tf.add(src, arcname=str(rel))
            n_files += 1

    kb = out_tar.stat().st_size / 1024.0
    print(f"[pack] {out_tar} ({n_files} files, {kb:.1f} KB) in {time.perf_counter() - t0:.2f}s")
    return out_tar


def build_colab_notebook(
    *,
    worker_lane: str = "1_of_2",
    job_filter: str = "all",
    gpu_type: str = "G4",
    keep_warm_idle_minutes: int = 25,
    poll_interval_sec: int = 45,
    stepping_waves: bool = False,
) -> dict[str, Any]:
    """Construct nbformat 4.5 Colab L4+ continuous queue-worker notebook."""
    worker_label = {
        "1_of_2": "Worker 1 (Even Queue Lane + Reverse Overflow)",
        "2_of_2": "Worker 2 (Odd Queue Lane + Forward Overflow)",
        "all": "Single Standalone Worker (All Pending Jobs)",
    }.get(worker_lane, worker_lane)

    cells = [
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                f"# GEOMETOR Pacioli — Leonardo Polyhedra Cycles OptiX ({worker_label})\n",
                "\n",
                (
                    "Continuous queue-driven Blender 5.2.2 LTS Cycles OptiX worker built for Colab's "
                    "2-session cap (RT-core `L4` / `G4` / `RTX` enforced; weak `T4` and non-RT `A100` "
                    "auto-unassigned). Renders crisp full-resolution stills (`2160x2700` / `2160x2160`) "
                    "and `2560x1440 @ 30fps` QHD loops across all polyhedra in `studio_scene.json`.\n"
                ),
                "\n",
                (
                    "**Warm Continuous Dispatch**: Once all current queue jobs finish, the worker stays warm "
                    "for `KEEP_WARM_IDLE_MINUTES` polling `gdrive:PHOTON-MEDIA/pacioli_colab/pacioli_studio_bundle.tar.gz` "
                    "so newly calibrated waves (Archimedean, Elevated, Dome) begin rendering automatically."
                ),
            ],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "#@title 1. Fast RT-Core GPU Tier Guard (L4 / G4 Required) & Zero-Popup Drive Auth (`RCLONE_CONF_B64`)\n",
                "MIN_GPU_TIER = 'L4' #@param ['L4', 'G4_RTX', 'ANY']\n",
                "AUTO_UNASSIGN_IF_BELOW = True #@param {type:'boolean'}\n",
                "\n",
                "import base64, re, shutil, subprocess, time\n",
                "from pathlib import Path\n",
                "\n",
                "print(subprocess.check_output(['nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv'], text=True))\n",
                "GPU_INFO = subprocess.check_output(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader'], text=True).strip()\n",
                "_g_up = GPU_INFO.upper()\n",
                "_no_rt_note = ''\n",
                "if any(k in _g_up for k in ('A100', 'H100', 'V100', 'P100', 'K80')):\n",
                "    _gpu_rank = 0\n",
                "    _no_rt_note = ' (no RT cores — slower than T4 for Cycles OptiX)'\n",
                "elif any(k in _g_up for k in ('G4', 'L40', 'RTX', 'BLACKWELL')):\n",
                "    _gpu_rank = 2\n",
                "elif re.search(r'\\bL4\\b', _g_up):\n",
                "    _gpu_rank = 1\n",
                "else:\n",
                "    _gpu_rank = 0\n",
                "_min_rank = {'ANY': 0, 'L4': 1, 'G4_RTX': 2}[MIN_GPU_TIER]\n",
                "if _gpu_rank < _min_rank:\n",
                "    print(f\"[GPU_REJECT] Allocated '{GPU_INFO}'{_no_rt_note} (tier={_gpu_rank}) is below MIN_GPU_TIER='{MIN_GPU_TIER}'. Halting before Drive auth / Blender install.\", flush=True)\n",
                "    if AUTO_UNASSIGN_IF_BELOW:\n",
                "        print('[GPU_REJECT] Calling google.colab.runtime.unassign() to release weak GPU immediately...', flush=True)\n",
                "        try:\n",
                "            from google.colab import runtime\n",
                "            runtime.unassign()\n",
                "        except Exception as _exc:\n",
                "            print(f'[GPU_REJECT] runtime.unassign() note: {_exc}', flush=True)\n",
                "        time.sleep(1.0)\n",
                "    raise RuntimeError(f'[GPU_REJECT] {GPU_INFO} < {MIN_GPU_TIER}')\n",
                "print(f\"[GPU_OK] Allocated '{GPU_INFO}' (tier={_gpu_rank}) meets MIN_GPU_TIER='{MIN_GPU_TIER}' — proceeding to Drive auth.\", flush=True)\n",
                "\n",
                f"REMOTE_BASE = {DEFAULT_GDRIVE_REMOTE!r}\n",
                "REMOTE_RENDERS = f'{REMOTE_BASE}/renders'\n",
                "STORAGE_MODE = 'rclone'\n",
                "BUNDLE_LOCAL = Path('/content/pacioli_studio_bundle.tar.gz')\n",
                "\n",
                "def _load_rclone_secret() -> str | None:\n",
                "    try:\n",
                "        from google.colab import userdata\n",
                "    except Exception:\n",
                "        return None\n",
                "    for key, is_b64 in (('RCLONE_CONF_B64', True), ('RCLONE_CONF', False)):\n",
                "        try:\n",
                "            val = userdata.get(key)\n",
                "        except Exception:\n",
                "            val = None\n",
                "        if val and val.strip():\n",
                "            return base64.b64decode(val.strip()).decode('utf-8') if is_b64 else val\n",
                "    return None\n",
                "\n",
                "rclone_cfg_txt = _load_rclone_secret()\n",
                "if rclone_cfg_txt:\n",
                "    if shutil.which('rclone') is None:\n",
                "        subprocess.run(['bash', '-c', 'apt-get update -qq && apt-get install -y -qq rclone'], check=True)\n",
                "    cfg_path = Path('/root/.config/rclone/rclone.conf')\n",
                "    cfg_path.parent.mkdir(parents=True, exist_ok=True)\n",
                "    cfg_path.write_text(rclone_cfg_txt, encoding='utf-8')\n",
                "    cfg_path.chmod(0o600)\n",
                "    out_ls = subprocess.check_output(['rclone', 'lsf', f'{REMOTE_BASE}/pacioli_studio_bundle.tar.gz'], text=True).strip()\n",
                "    assert out_ls, f'Bundle not found on {REMOTE_BASE}'\n",
                "    print(f'[auth] Permanent rclone secret active (zero OAuth popups!) -> {REMOTE_BASE}/{out_ls}')\n",
                "else:\n",
                "    from google.colab import drive\n",
                "    STORAGE_MODE = 'drive_fuse'\n",
                "    drive.mount('/content/drive', force_remount=False)\n",
                "    DRIVE_BASE = Path('/content/drive/MyDrive/PHOTON-MEDIA/pacioli_colab')\n",
                "    DRIVE_RENDERS = DRIVE_BASE / 'renders'\n",
                "    for sub in ('stills', 'videos', 'frames'):\n",
                "        (DRIVE_RENDERS / sub).mkdir(parents=True, exist_ok=True)\n",
                "    BUNDLE_PATH = DRIVE_BASE / 'pacioli_studio_bundle.tar.gz'\n",
                "    assert BUNDLE_PATH.exists(), f'Bundle not found: {BUNDLE_PATH}'\n",
                "    print(f'[auth] Drive FUSE mounted -> {BUNDLE_PATH} ({BUNDLE_PATH.stat().st_size / 1e3:.1f} KB)')\n",
            ],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "#@title 2. Install Headless Blender 5.2.2 LTS & ffmpeg (~35s)\n",
                "import subprocess\n",
                "from pathlib import Path\n",
                "\n",
                "BLENDER_BIN = Path('/usr/local/bin/blender-5.2')\n",
                "if not BLENDER_BIN.exists():\n",
                "    subprocess.run([\n",
                "        'bash', '-c',\n",
                "        'set -euo pipefail; '\n",
                "        'apt-get update -qq && apt-get install -y -qq --no-install-recommends '\n",
                "        'libx11-6 libxxf86vm1 libxfixes3 libxi6 libxrender1 libgl1 libxkbcommon0 libsm6 libice6 ffmpeg; '\n",
                "        'curl -fSL https://download.blender.org/release/Blender5.2/blender-5.2.2-linux-x64.tar.xz -o /tmp/blender.tar.xz; '\n",
                "        'mkdir -p /opt/blender-5.2 && tar -xf /tmp/blender.tar.xz --strip-components=1 -C /opt/blender-5.2; '\n",
                "        'ln -sf /opt/blender-5.2/blender /usr/local/bin/blender-5.2 && rm -f /tmp/blender.tar.xz'\n",
                "    ], check=True)\n",
                "print(subprocess.check_output(['blender-5.2', '--version'], text=True))\n",
            ],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "#@title 3. Pull & Unpack Pacioli Studio Bundle to Fast Local NVMe (/content/pacioli)\n",
                "import hashlib, json, shutil, subprocess, tarfile\n",
                "from pathlib import Path\n",
                "\n",
                "LOCAL_REPO = Path('/content/pacioli')\n",
                "ACTIVE_BUNDLE_SIG = ''\n",
                "\n",
                "def _remote_bundle_sig() -> str:\n",
                "    if STORAGE_MODE == 'rclone':\n",
                "        raw = subprocess.check_output(['rclone', 'lsjson', f'{REMOTE_BASE}/pacioli_studio_bundle.tar.gz'], text=True)\n",
                "        items = json.loads(raw)\n",
                "        if not items:\n",
                "            return ''\n",
                "        it = items[0]\n",
                "        return f\"{it.get('Size', 0)}:{it.get('ModTime', '')}\"\n",
                "    st = BUNDLE_PATH.stat()\n",
                "    return f'{st.st_size}:{st.st_mtime_ns}'\n",
                "\n",
                "def sync_bundle_if_updated(*, force: bool = False) -> bool:\n",
                "    global ACTIVE_BUNDLE_SIG\n",
                "    sig = _remote_bundle_sig()\n",
                "    if not force and sig and sig == ACTIVE_BUNDLE_SIG and (LOCAL_REPO / 'renders/render_queue.json').is_file():\n",
                "        return False\n",
                "    if LOCAL_REPO.exists():\n",
                "        shutil.rmtree(LOCAL_REPO)\n",
                "    LOCAL_REPO.mkdir(parents=True, exist_ok=True)\n",
                "    if STORAGE_MODE == 'rclone':\n",
                "        subprocess.run(['rclone', 'copyto', f'{REMOTE_BASE}/pacioli_studio_bundle.tar.gz', str(BUNDLE_LOCAL)], check=True)\n",
                "        src_tar = BUNDLE_LOCAL\n",
                "    else:\n",
                "        src_tar = BUNDLE_PATH\n",
                "    with tarfile.open(src_tar, 'r:gz') as tf:\n",
                "        tf.extractall(LOCAL_REPO)\n",
                "    ACTIVE_BUNDLE_SIG = sig or hashlib.sha256(src_tar.read_bytes()).hexdigest()[:16]\n",
                "    q = json.loads((LOCAL_REPO / 'renders/render_queue.json').read_text(encoding='utf-8'))\n",
                "    print(f'[bundle] Unpacked {src_tar.stat().st_size / 1e3:.1f} KB (sig={ACTIVE_BUNDLE_SIG}): {q[\"plate_count\"]} plates, {q[\"still_count\"]} stills, {q[\"video_count\"]} videos', flush=True)\n",
                "    return True\n",
                "\n",
                "sync_bundle_if_updated(force=True)\n",
            ],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "#@title 4. Continuous Warm L4+ Queue Worker (Stills -> QHD Videos + Hot-Reload Polling)\n",
                f"WORKER_LANE = {worker_lane!r} #@param ['1_of_2', '2_of_2', 'all']\n",
                f"JOB_FILTER = {job_filter!r} #@param ['all', 'stills', 'videos']\n",
                f"KEEP_WARM_IDLE_MINUTES = {keep_warm_idle_minutes} #@param {{type:'integer'}}\n",
                f"POLL_INTERVAL_SEC = {poll_interval_sec} #@param {{type:'integer'}}\n",
                "STRIDE = 1 #@param {type:'integer'}\n",
                f"STEPPING_WAVES = {stepping_waves!r} #@param {{type:'boolean'}}\n",
                "AUTO_ENCODE_MP4 = True #@param {type:'boolean'}\n",
                "AUTO_UNASSIGN_ON_EXIT = True #@param {type:'boolean'}\n",
                "\n",
                "import json, re, shutil, subprocess, time\n",
                "from pathlib import Path\n",
                "\n",
                "def _list_remote_names(rel_remote: str) -> set[str]:\n",
                "    if STORAGE_MODE == 'rclone':\n",
                "        res = subprocess.run(['rclone', 'lsf', f'{REMOTE_RENDERS}/{rel_remote}'], capture_output=True, text=True, check=False)\n",
                "        if res.returncode != 0:\n",
                "            return set()\n",
                "        return {ln.strip() for ln in res.stdout.splitlines() if ln.strip() and not ln.strip().endswith('/')}\n",
                "    d = DRIVE_RENDERS / rel_remote\n",
                "    if not d.exists():\n",
                "        return set()\n",
                "    return {p.name for p in d.iterdir() if p.is_file()}\n",
                "\n",
                "def _copy_file_up(local_file: Path, rel_remote_file: str) -> None:\n",
                "    if STORAGE_MODE == 'rclone':\n",
                "        subprocess.run(['rclone', 'copyto', str(local_file), f'{REMOTE_RENDERS}/{rel_remote_file}'], check=True)\n",
                "    else:\n",
                "        dst = DRIVE_RENDERS / rel_remote_file\n",
                "        dst.parent.mkdir(parents=True, exist_ok=True)\n",
                "        shutil.copy2(local_file, dst)\n",
                "\n",
                "def _sync_frames_up(local_dir: Path, rel_remote: str, *, check: bool = False) -> None:\n",
                "    if STORAGE_MODE == 'rclone':\n",
                "        subprocess.run([\n",
                "            'rclone', 'copy', str(local_dir), f'{REMOTE_RENDERS}/{rel_remote}',\n",
                "            '--ignore-existing', '--min-size', '4k', '--transfers', '8', '--checkers', '16',\n",
                "        ], check=check)\n",
                "    else:\n",
                "        dst = DRIVE_RENDERS / rel_remote\n",
                "        dst.mkdir(parents=True, exist_ok=True)\n",
                "        subprocess.run(['rsync', '-a', '--ignore-existing', '--min-size=4096', f'{local_dir}/', f'{dst}/'], check=check)\n",
                "\n",
                "def _sync_frames_down(rel_remote: str, local_dir: Path) -> None:\n",
                "    local_dir.mkdir(parents=True, exist_ok=True)\n",
                "    if STORAGE_MODE == 'rclone':\n",
                "        subprocess.run([\n",
                "            'rclone', 'copy', f'{REMOTE_RENDERS}/{rel_remote}', str(local_dir),\n",
                "            '--ignore-existing', '--transfers', '16', '--checkers', '16',\n",
                "        ], check=False)\n",
                "    else:\n",
                "        src = DRIVE_RENDERS / rel_remote\n",
                "        if src.exists():\n",
                "            subprocess.run(['rsync', '-a', '--ignore-existing', f'{src}/', f'{local_dir}/'], check=False)\n",
                "\n",
                "def _pick_next_job(jobs: list[dict], done_stills: set[str], done_videos: set[str]) -> dict | None:\n",
                "    pending: list[tuple[int, dict]] = []\n",
                "    for idx, j in enumerate(jobs):\n",
                "        if JOB_FILTER == 'stills' and j['kind'] != 'still':\n",
                "            continue\n",
                "        if JOB_FILTER == 'videos' and j['kind'] != 'video':\n",
                "            continue\n",
                "        if j['kind'] == 'still' and j['output_file'] in done_stills:\n",
                "            continue\n",
                "        if j['kind'] == 'video' and j['mp4_file'] in done_videos:\n",
                "            continue\n",
                "        pending.append((idx, j))\n",
                "    if not pending:\n",
                "        return None\n",
                "    if WORKER_LANE in ('1_of_2', '2_of_2'):\n",
                "        lane_mod = 0 if WORKER_LANE == '1_of_2' else 1\n",
                "        own = [j for idx, j in pending if idx % 2 == lane_mod]\n",
                "        if own:\n",
                "            return own[0]\n",
                "        # Overflow steal: Worker 2 takes from tail to avoid colliding with Worker 1\n",
                "        return pending[-1][1] if WORKER_LANE == '2_of_2' else pending[0][1]\n",
                "    return pending[0][1]\n",
                "\n",
                "def _run_still_job(job: dict) -> None:\n",
                "    out_dir = Path('/content/renders/stills')\n",
                "    out_dir.mkdir(parents=True, exist_ok=True)\n",
                "    out_file = out_dir / job['output_file']\n",
                "    cmd = [\n",
                "        'blender-5.2', '--background', '--python-exit-code', '1',\n",
                "        '--python', str(LOCAL_REPO / 'scripts' / 'render_renaissance_studio.py'), '--',\n",
                "        '--scene', str(LOCAL_REPO / 'docsrc' / '_static' / 'leonardo_studio' / 'studio_scene.json'),\n",
                "        '--plates', str(job['plate_num']),\n",
                "        '--camera', job['camera'],\n",
                "        '--joinery', job['joinery'],\n",
                "        '--explode', str(job['explode']),\n",
                "        '--width', str(job['width']),\n",
                "        '--height', str(job['height']),\n",
                "        '--samples', str(job['samples']),\n",
                "        '--max-bounces', str(job['max_bounces']),\n",
                "        '--device', 'optix',\n",
                "        '--output-dir', str(out_dir),\n",
                "    ]\n",
                "    if float(job.get('assembly_step', -1.0)) >= 0.0:\n",
                "        cmd.extend(['--assembly-step', str(job['assembly_step'])])\n",
                "    t_s = time.perf_counter()\n",
                "    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)\n",
                "    in_tb = False\n",
                "    for line in proc.stdout:\n",
                "        if 'Traceback' in line:\n",
                "            in_tb = True\n",
                "        if in_tb or any(k in line for k in ('[cycles]', '[RENDERED]', 'ERROR', 'Error')):\n",
                "            print(line, end='', flush=True)\n",
                "    rc = proc.wait()\n",
                "    if rc != 0:\n",
                "        raise RuntimeError(f\"Blender exited with {rc} on {job['output_file']}\")\n",
                "    assert out_file.is_file() and out_file.stat().st_size >= 4096, f'Missing render output: {out_file}'\n",
                "    _copy_file_up(out_file, f\"stills/{job['output_file']}\")\n",
                "    print(f\"[STILL_DONE] {job['output_file']} ({out_file.stat().st_size / 1e3:.1f} KB) in {time.perf_counter() - t_s:.1f}s\", flush=True)\n",
                "\n",
                "def _run_video_job(job: dict) -> None:\n",
                "    job_id = job['job_id']\n",
                "    n_frames = int(job['n_frames'])\n",
                "    rel_frames = f'frames/{job_id}'\n",
                "    out_root = Path('/content/renders/videos_work') / job_id\n",
                "    local_frames = out_root / job['frames_subdir']\n",
                "    local_frames.mkdir(parents=True, exist_ok=True)\n",
                "\n",
                "    already_names = _list_remote_names(rel_frames)\n",
                "    already_idx = {int(m.group(1)) for nm in already_names if (m := re.match(r'^frame_(\\d{4})\\.png$', nm))}\n",
                "    skipped = 0\n",
                "    for fi in range(n_frames):\n",
                "        if fi in already_idx:\n",
                "            fp = local_frames / f'frame_{fi:04d}.png'\n",
                "            if not fp.exists():\n",
                "                fp.write_bytes(b'REMOTE_DONE\\n' + b'\\x00' * 2036)\n",
                "                skipped += 1\n",
                "    if skipped:\n",
                "        print(f'[resume] {job_id}: seeded {skipped}/{n_frames} existing Drive frames', flush=True)\n",
                "\n",
                "    mode_flag = {\n",
                "        'loop': '--loop-frames',\n",
                "        'assembly': '--assembly-frames',\n",
                "        'turntable': '--turntable',\n",
                "    }[job['video_mode']]\n",
                "\n",
                "    wave_strides = (4, 2, 1) if (STEPPING_WAVES and int(STRIDE) == 1) else (int(STRIDE),)\n",
                "    bench_times: list[float] = []\n",
                "    bench_printed = False\n",
                "\n",
                "    for wave_stride in wave_strides:\n",
                "        if len(wave_strides) > 1:\n",
                "            print(f'[wave] {job_id}: rendering stride={wave_stride} pass...', flush=True)\n",
                "        cmd = [\n",
                "            'blender-5.2', '--background', '--python-exit-code', '1',\n",
                "            '--python', str(LOCAL_REPO / 'scripts' / 'render_renaissance_studio.py'), '--',\n",
                "            '--scene', str(LOCAL_REPO / 'docsrc' / '_static' / 'leonardo_studio' / 'studio_scene.json'),\n",
                "            '--plates', str(job['plate_num']),\n",
                "            '--camera', job['camera'],\n",
                "            '--joinery', job['joinery'],\n",
                "            '--explode', str(job['explode']),\n",
                "            mode_flag, str(n_frames),\n",
                "            '--stride', str(wave_stride),\n",
                "            '--width', str(job['width']),\n",
                "            '--height', str(job['height']),\n",
                "            '--samples', str(job['samples']),\n",
                "            '--max-bounces', str(job['max_bounces']),\n",
                "            '--device', 'optix',\n",
                "            '--resume',\n",
                "            '--output-dir', str(out_root),\n",
                "        ]\n",
                "        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)\n",
                "        rendered_n = 0\n",
                "        in_tb = False\n",
                "        for line in proc.stdout:\n",
                "            if 'Traceback' in line:\n",
                "                in_tb = True\n",
                "            if in_tb or any(k in line for k in ('[cycles]', 'frame_', '_RENDERED', 'ERROR', 'Error')):\n",
                "                print(line, end='', flush=True)\n",
                "            if 'frame_' in line:\n",
                "                rendered_n += 1\n",
                "                if m_dt := re.search(r'->\\s*([0-9]+\\.[0-9]+)s', line):\n",
                "                    bench_times.append(float(m_dt.group(1)))\n",
                "                    if not bench_printed and len(bench_times) >= 10:\n",
                "                        avg10 = sum(bench_times[:10]) / 10.0\n",
                "                        est_min = (avg10 * n_frames) / 60.0\n",
                "                        print(f'[BENCHMARK] job={job_id} | GPU={GPU_INFO} | 10-frame avg={avg10:.2f} s/frame | est={est_min:.1f} min', flush=True)\n",
                "                        bench_printed = True\n",
                "                if rendered_n % 25 == 0:\n",
                "                    _sync_frames_up(local_frames, rel_frames, check=False)\n",
                "        rc = proc.wait()\n",
                "        if rc != 0:\n",
                "            raise RuntimeError(f'Blender exited with {rc} on {job_id} (stride={wave_stride})')\n",
                "        real_upload_dir = local_frames\n",
                "        if len(wave_strides) > 1 and wave_stride != wave_strides[-1]:\n",
                "            # Preserve sentinel stubs locally only for skipped frames; sync real frames >= 4 KB\n",
                "            _sync_frames_up(real_upload_dir, rel_frames, check=True)\n",
                "            if STEPPING_WAVES and wave_stride == 4 and AUTO_ENCODE_MP4:\n",
                "                _sync_frames_down(rel_frames, local_frames)\n",
                "                preview_fps = max(1, round(int(job.get('fps', 30)) / 4))\n",
                "                prev_local = Path('/content') / f'{job_id}_wave4_preview.mp4'\n",
                "                subprocess.run([\n",
                "                    'ffmpeg', '-y', '-framerate', str(preview_fps),\n",
                "                    '-pattern_type', 'glob', '-i', str(local_frames / 'frame_*.png'),\n",
                "                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-movflags', '+faststart', str(prev_local),\n",
                "                ], check=True)\n",
                "                _copy_file_up(prev_local, f'previews/{prev_local.name}')\n",
                "                print(f'[PREVIEW_WAVE4] {prev_local.name} ({prev_local.stat().st_size / 1e6:.2f} MB)', flush=True)\n",
                "                prev_local.unlink(missing_ok=True)\n",
                "            continue\n",
                "        for stub in local_frames.glob('frame_*.png'):\n",
                "            if stub.stat().st_size < 4096:\n",
                "                stub.unlink()\n",
                "        _sync_frames_up(local_frames, rel_frames, check=True)\n",
                "\n",
                "    if AUTO_ENCODE_MP4:\n",
                "        remote_all = {int(m.group(1)) for nm in _list_remote_names(rel_frames) if (m := re.match(r'^frame_(\\d{4})\\.png$', nm))}\n",
                "        print(f'[status] {job_id}: {len(remote_all)} / {n_frames} frames synced to Drive', flush=True)\n",
                "        if len(remote_all) >= n_frames:\n",
                "            _sync_frames_down(rel_frames, local_frames)\n",
                "            mp4_local = Path('/content') / job['mp4_file']\n",
                "            subprocess.run([\n",
                "                'ffmpeg', '-y', '-framerate', str(job.get('fps', 30)),\n",
                "                '-i', str(local_frames / 'frame_%04d.png'),\n",
                "                '-c:v', 'libx264', '-profile:v', 'high', '-level', '5.1',\n",
                "                '-pix_fmt', 'yuv420p', '-crf', '16', '-preset', 'medium',\n",
                "                '-r', str(job.get('fps', 30)), '-movflags', '+faststart', str(mp4_local),\n",
                "            ], check=True)\n",
                "            _copy_file_up(mp4_local, f\"videos/{job['mp4_file']}\")\n",
                "            print(f\"[VIDEO_DONE] {job['mp4_file']} ({mp4_local.stat().st_size / 1e6:.2f} MB)\", flush=True)\n",
                "            mp4_local.unlink(missing_ok=True)\n",
                "    shutil.rmtree(out_root, ignore_errors=True)\n",
                "\n",
                "idle_since: float | None = None\n",
                "completed_count = 0\n",
                "still_times: list[float] = []\n",
                "still_bench_printed = False\n",
                "while True:\n",
                "    sync_bundle_if_updated(force=False)\n",
                "    queue_doc = json.loads((LOCAL_REPO / 'renders/render_queue.json').read_text(encoding='utf-8'))\n",
                "    done_stills = _list_remote_names('stills')\n",
                "    done_videos = _list_remote_names('videos')\n",
                "    nxt = _pick_next_job(queue_doc['jobs'], done_stills, done_videos)\n",
                "    if nxt is None:\n",
                "        if idle_since is None:\n",
                "            idle_since = time.monotonic()\n",
                "        idle_min = (time.monotonic() - idle_since) / 60.0\n",
                "        print(f'[warm] Queue clear ({len(done_stills)} stills, {len(done_videos)} videos on Drive). Keeping GPU warm ({idle_min:.1f}/{KEEP_WARM_IDLE_MINUTES} min)...', flush=True)\n",
                "        if idle_min >= float(KEEP_WARM_IDLE_MINUTES):\n",
                "            print('[done] Keep-warm window elapsed with empty queue. Worker exiting cleanly.', flush=True)\n",
                "            if AUTO_UNASSIGN_ON_EXIT:\n",
                "                try:\n",
                "                    from google.colab import runtime\n",
                "                    print('[done] Calling google.colab.runtime.unassign() to avoid idle CU burn...', flush=True)\n",
                "                    runtime.unassign()\n",
                "                except Exception as _exc:\n",
                "                    print(f'[done] runtime.unassign() note: {_exc}', flush=True)\n",
                "            break\n",
                "        time.sleep(max(10, int(POLL_INTERVAL_SEC)))\n",
                "        continue\n",
                "\n",
                "    idle_since = None\n",
                "    print(f\"=== [{WORKER_LANE}] Starting {nxt['kind'].upper()}: {nxt['job_id']} (Plate {nxt['plate_num']:02d} @ {nxt['width']}x{nxt['height']} {nxt['samples']}spp) ===\", flush=True)\n",
                "    t_job = time.perf_counter()\n",
                "    if nxt['kind'] == 'still':\n",
                "        _run_still_job(nxt)\n",
                "        still_times.append(time.perf_counter() - t_job)\n",
                "        if not still_bench_printed and len(still_times) >= 5:\n",
                "            avg5 = sum(still_times[:5]) / 5.0\n",
                "            rem_stills = max(0, sum(1 for j in queue_doc['jobs'] if j['kind'] == 'still' and j['output_file'] not in done_stills) - 1)\n",
                "            print(f'[BENCHMARK] stills | GPU={GPU_INFO} | 5-still avg={avg5:.2f} s/still | est_remaining_stills={avg5 * rem_stills / 60.0:.1f} min', flush=True)\n",
                "            still_bench_printed = True\n",
                "    else:\n",
                "        _run_video_job(nxt)\n",
                "    completed_count += 1\n",
                "    print(f'=== [{WORKER_LANE}] Completed {completed_count} jobs this session ===', flush=True)\n",
            ],
        },
    ]

    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "colab": {
                "provenance": [],
                "gpuType": gpu_type,
                "machine_shape": "hm",
            },
            "kernelspec": {
                "name": "python3",
                "display_name": "Python 3",
            },
            "accelerator": "GPU",
        },
        "cells": cells,
    }


def validate_notebook_syntax(nb: dict[str, Any], label: str) -> None:
    """Validate every code cell in a generated notebook with ``py_compile``."""
    with tempfile.TemporaryDirectory() as tmp:
        for idx, cell in enumerate(nb.get("cells", [])):
            if cell.get("cell_type") != "code":
                continue
            src = "".join(cell.get("source", []))
            p = Path(tmp) / f"{label}_cell_{idx}.py"
            p.write_text(src, encoding="utf-8")
            py_compile.compile(str(p), doraise=True)


def build_cli_worker_script(
    *,
    worker_lane: str = "2_of_2",
    job_filter: str = "all",
    keep_warm_idle_minutes: int = 25,
    poll_interval_sec: int = 45,
    stepping_waves: bool = False,
) -> str:
    """Build a standalone pure-Python worker script for ``colab exec`` / ``studio colab exec``."""
    nb = build_colab_notebook(
        worker_lane=worker_lane,
        job_filter=job_filter,
        keep_warm_idle_minutes=keep_warm_idle_minutes,
        poll_interval_sec=poll_interval_sec,
        stepping_waves=stepping_waves,
    )
    # Reuse Cell 3 (bundle sync) and Cell 4 (worker loop) while using pure rclone CLI setup
    cell3_src = "".join(nb["cells"][3]["source"]).replace(
        "if STORAGE_MODE == 'rclone':\n", "if True:\n"
    )
    cell4_src = "".join(nb["cells"][4]["source"]).replace(
        "if STORAGE_MODE == 'rclone':\n", "if True:\n"
    )
    header = "\n".join(
        [
            '"""Standalone headless Pacioli Colab CLI worker (`colab exec` / `studio colab exec`)."""',
            "",
            "from __future__ import annotations",
            "",
            "import subprocess",
            "from pathlib import Path",
            "",
            f"REMOTE_BASE = {DEFAULT_GDRIVE_REMOTE!r}",
            "REMOTE_RENDERS = f'{REMOTE_BASE}/renders'",
            "STORAGE_MODE = 'rclone'",
            "BUNDLE_LOCAL = Path('/content/pacioli_studio_bundle.tar.gz')",
            "BUNDLE_PATH = BUNDLE_LOCAL",
            "DRIVE_RENDERS = Path('/content/drive/MyDrive/PHOTON-MEDIA/pacioli_colab/renders')",
            "GPU_INFO = subprocess.check_output(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader'], text=True).strip()",
            "assert Path('/root/.config/rclone/rclone.conf').is_file(), 'Missing /root/.config/rclone/rclone.conf — run `studio colab start` first.'",
            "assert Path('/usr/local/bin/blender-5.2').exists(), 'Missing /usr/local/bin/blender-5.2 — run `studio colab start` first.'",
            "",
        ]
    )
    return header + "\n" + cell3_src + "\n" + cell4_src


def write_cli_worker_script(
    out_path: Path = DEFAULT_CLI_WORKER2,
    *,
    worker_lane: str = "2_of_2",
    job_filter: str = "all",
    keep_warm_idle_minutes: int = 25,
    poll_interval_sec: int = 45,
    stepping_waves: bool = False,
) -> Path:
    """Write and syntax-verify a standalone CLI worker script for ``colab exec``."""
    src = build_cli_worker_script(
        worker_lane=worker_lane,
        job_filter=job_filter,
        keep_warm_idle_minutes=keep_warm_idle_minutes,
        poll_interval_sec=poll_interval_sec,
        stepping_waves=stepping_waves,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(src, encoding="utf-8")
    py_compile.compile(str(out_path), doraise=True)
    print(f"[worker-script] Wrote & syntax-verified {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return out_path


def write_notebooks(
    worker1_path: Path = DEFAULT_NB_WORKER1,
    worker2_path: Path = DEFAULT_NB_WORKER2,
    *,
    gpu_type: str = "G4",
    job_filter: str = "all",
    keep_warm_idle_minutes: int = 25,
    stepping_waves: bool = False,
) -> tuple[Path, Path]:
    """Generate and syntax-check both Colab L4+ worker notebooks."""
    specs = (
        (worker1_path, "1_of_2"),
        (worker2_path, "2_of_2"),
    )
    for out_nb, lane in specs:
        nb = build_colab_notebook(
            worker_lane=lane,
            job_filter=job_filter,
            gpu_type=gpu_type,
            keep_warm_idle_minutes=keep_warm_idle_minutes,
            stepping_waves=stepping_waves,
        )
        validate_notebook_syntax(nb, out_nb.stem)
        out_nb.parent.mkdir(parents=True, exist_ok=True)
        out_nb.write_text(json.dumps(nb, indent=2) + "\n", encoding="utf-8")
        print(f"[notebook] Wrote & syntax-verified {out_nb} ({out_nb.stat().st_size / 1024:.1f} KB)")
    return worker1_path, worker2_path


def push_to_drive(
    bundle_path: Path = DEFAULT_BUNDLE_OUT,
    queue_path: Path = DEFAULT_QUEUE_OUT,
    worker1_path: Path = DEFAULT_NB_WORKER1,
    worker2_path: Path = DEFAULT_NB_WORKER2,
    remote: str = DEFAULT_GDRIVE_REMOTE,
) -> None:
    """Sync bundle, queue manifest, and both Colab worker notebooks to Google Drive."""
    if shutil.which("rclone") is None:
        raise RuntimeError("`rclone` not found on PATH; cannot sync to Google Drive.")
    for src in (bundle_path, queue_path, worker1_path, worker2_path):
        if not src.is_file():
            raise FileNotFoundError(f"Cannot push missing file: {src}")
        dst = f"{remote}/{src.name}"
        print(f"[push] {src.name} -> {dst}")
        subprocess.run(["rclone", "copyto", str(src), dst, "--stats-one-line"], check=True)
    print(f"[push] Ready on {remote}/")


def status_on_drive(
    queue_path: Path = DEFAULT_QUEUE_OUT,
    remote: str = DEFAULT_GDRIVE_REMOTE,
) -> None:
    """Report completed vs. pending stills and videos on Google Drive."""
    if shutil.which("rclone") is None:
        raise RuntimeError("`rclone` not found on PATH; cannot query Google Drive.")
    if not queue_path.is_file():
        build_render_queue(SCENE_JSON_PATH, queue_path)
    queue_doc = json.loads(queue_path.read_text(encoding="utf-8"))

    def _lsf(sub: str) -> set[str]:
        res = subprocess.run(
            ["rclone", "lsf", f"{remote}/renders/{sub}"],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            return set()
        return {ln.strip() for ln in res.stdout.splitlines() if ln.strip() and not ln.strip().endswith("/")}

    done_stills = _lsf("stills")
    done_videos = _lsf("videos")
    stills = [j for j in queue_doc["jobs"] if j["kind"] == "still"]
    videos = [j for j in queue_doc["jobs"] if j["kind"] == "video"]
    s_done = sum(1 for j in stills if j["output_file"] in done_stills)
    v_done = sum(1 for j in videos if j["mp4_file"] in done_videos)
    print(
        f"[status] {remote}/renders | "
        f"Stills: {s_done}/{len(stills)} | Videos: {v_done}/{len(videos)} | "
        f"Total: {s_done + v_done}/{len(stills) + len(videos)}"
    )


def pull_from_drive(
    remote_subpath: str = "renders",
    local_dir: Path = REPO_ROOT / "renders" / "colab_pulls",
    remote: str = DEFAULT_GDRIVE_REMOTE,
) -> None:
    """Download completed stills and MP4 masters from Google Drive via ``rclone``."""
    if shutil.which("rclone") is None:
        raise RuntimeError("`rclone` not found on PATH; cannot pull from Google Drive.")
    local_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("stills", "videos") if remote_subpath == "renders" else (remote_subpath,):
        src = f"{remote}/renders/{sub}" if remote_subpath == "renders" else f"{remote}/{sub.strip('/')}"
        dst = local_dir / sub if remote_subpath == "renders" else local_dir
        dst.mkdir(parents=True, exist_ok=True)
        print(f"[pull] {src} -> {dst}")
        subprocess.run(["rclone", "copy", src, str(dst), "--stats-one-line"], check=False)
    print("[pull] Done.")


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for Pacioli Colab dispatch manager."""
    parser = argparse.ArgumentParser(description="Colab L4+ Dual-Worker Render Manager for Pacioli.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_q = sub.add_parser("queue", help="Build render_queue.json from studio_scene.json")
    p_q.add_argument("--scene", type=Path, default=SCENE_JSON_PATH)
    p_q.add_argument("--out", type=Path, default=DEFAULT_QUEUE_OUT)
    p_q.add_argument("--still-samples", type=int, default=128)
    p_q.add_argument("--macro-samples", type=int, default=160)
    p_q.add_argument("--video-samples", type=int, default=64)

    p_pack = sub.add_parser("pack", help="Pack lean render bundle tarball")
    p_pack.add_argument("--out", type=Path, default=DEFAULT_BUNDLE_OUT)
    p_pack.add_argument("--queue", type=Path, default=DEFAULT_QUEUE_OUT)

    p_nb = sub.add_parser("generate-notebooks", help="Generate Worker 1 & Worker 2 Colab notebooks")
    p_nb.add_argument("--worker1", type=Path, default=DEFAULT_NB_WORKER1)
    p_nb.add_argument("--worker2", type=Path, default=DEFAULT_NB_WORKER2)
    p_nb.add_argument("--gpu-type", default="G4", choices=["G4", "L4"])
    p_nb.add_argument("--job-filter", default="all", choices=["all", "stills", "videos"])
    p_nb.add_argument("--keep-warm-minutes", type=int, default=25)
    p_nb.add_argument(
        "--stepping-waves",
        action="store_true",
        help="Enable 4->2->1 stride stepping waves with early Wave-4 QA preview MP4s (off by default for overnight renders).",
    )

    p_push = sub.add_parser("push", help="Push bundle, queue, and notebooks to Google Drive")
    p_push.add_argument("--bundle", type=Path, default=DEFAULT_BUNDLE_OUT)
    p_push.add_argument("--queue", type=Path, default=DEFAULT_QUEUE_OUT)
    p_push.add_argument("--worker1", type=Path, default=DEFAULT_NB_WORKER1)
    p_push.add_argument("--worker2", type=Path, default=DEFAULT_NB_WORKER2)
    p_push.add_argument("--remote", default=DEFAULT_GDRIVE_REMOTE)

    p_stat = sub.add_parser("status", help="Check completed stills and videos on Google Drive")
    p_stat.add_argument("--queue", type=Path, default=DEFAULT_QUEUE_OUT)
    p_stat.add_argument("--remote", default=DEFAULT_GDRIVE_REMOTE)

    p_pull = sub.add_parser("pull", help="Pull finished stills and MP4s from Google Drive")
    p_pull.add_argument("--subpath", default="renders")
    p_pull.add_argument("--local-dir", type=Path, default=REPO_ROOT / "renders" / "colab_pulls")
    p_pull.add_argument("--remote", default=DEFAULT_GDRIVE_REMOTE)

    p_ws = sub.add_parser("write-worker-script", help="Emit standalone pure-Python worker script for colab exec")
    p_ws.add_argument("--out", type=Path, default=DEFAULT_CLI_WORKER2)
    p_ws.add_argument("--lane", default="2_of_2", choices=["1_of_2", "2_of_2", "all"])
    p_ws.add_argument("--job-filter", default="all", choices=["all", "stills", "videos"])
    p_ws.add_argument("--keep-warm-minutes", type=int, default=25)
    p_ws.add_argument("--poll-interval", type=int, default=45)
    p_ws.add_argument(
        "--stepping-waves",
        action="store_true",
        help="Enable 4->2->1 stride stepping waves with early Wave-4 QA preview MP4s (off by default for overnight renders).",
    )

    return parser.parse_args()


def main() -> int:
    """CLI entrypoint."""
    args = parse_args()
    if args.cmd == "queue":
        build_render_queue(
            args.scene,
            args.out,
            still_samples=args.still_samples,
            macro_samples=args.macro_samples,
            video_samples=args.video_samples,
        )
    elif args.cmd == "pack":
        pack_bundle(args.out, args.queue)
    elif args.cmd == "generate-notebooks":
        write_notebooks(
            args.worker1,
            args.worker2,
            gpu_type=args.gpu_type,
            job_filter=args.job_filter,
            keep_warm_idle_minutes=args.keep_warm_minutes,
            stepping_waves=args.stepping_waves,
        )
    elif args.cmd == "push":
        push_to_drive(args.bundle, args.queue, args.worker1, args.worker2, args.remote)
    elif args.cmd == "status":
        status_on_drive(args.queue, args.remote)
    elif args.cmd == "pull":
        pull_from_drive(args.subpath, args.local_dir, args.remote)
    elif args.cmd == "write-worker-script":
        write_cli_worker_script(
            args.out,
            worker_lane=args.lane,
            job_filter=args.job_filter,
            keep_warm_idle_minutes=args.keep_warm_minutes,
            poll_interval_sec=args.poll_interval,
            stepping_waves=args.stepping_waves,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
