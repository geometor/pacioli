"""Sphinx configuration for GEOMETOR Pacioli."""
from __future__ import annotations

import os
from pathlib import Path
import sys

_REPO_ROOT = Path(__file__).resolve().parents[1]
_WORKSPACE_ROOT = _REPO_ROOT.parent
for _extra_path in (
    _REPO_ROOT / "src",
    _WORKSPACE_ROOT / "model" / "src",
    _WORKSPACE_ROOT / ".venv" / "lib" / "python3.13" / "site-packages",
):
    if _extra_path.exists() and str(_extra_path) not in sys.path:
        sys.path.insert(0, str(_extra_path))

from photon_platform.publish.global_conf import *  # noqa: E402, F403
import geometor.pacioli as module  # noqa: E402

version = module.__version__

org = "geometor"
org_name = "GEOMETOR"

repo = "pacioli"
repo_name = "pacioli"

setup_globals(org, org_name, repo, repo_name)  # noqa: F405

site_title = "Fra Luca Pacioli"
html_static_path = ["_static"]
html_extra_path = ["_extra"]
html_css_files = [*globals().get("html_css_files", []), "css/custom.css"]

autoapi_dirs = [str(_REPO_ROOT / "src" / "geometor")]

# Restrict intersphinx_mapping strictly to offline local inventories present on disk:
for _key in list(intersphinx_mapping.keys()):  # noqa: F405
    _entry = intersphinx_mapping[_key]  # noqa: F405
    _target = _entry[1] if isinstance(_entry, tuple) and len(_entry) >= 2 else None
    _local_file = _target[0] if isinstance(_target, tuple) and _target else _target
    if not (isinstance(_local_file, str) and Path(_local_file).is_file()):
        intersphinx_mapping.pop(_key, None)  # noqa: F405

for _sister in (
    "euclid",
    "aristotle",
    "archimedes",
    "plato",
    "ptolemy",
    "heron",
    "pappus",
    "fibonacci",
    "piero",
    "durer",
    "kepler",
    "cusa",
    "pascal",
    "polyhedra",
    "divine",
    "knott",
    "livio",
    "kepes",
    "wildberger",
):
    if _sister == repo:
        continue
    _inv = _WORKSPACE_ROOT / _sister / "docs" / "objects.inv"
    intersphinx_mapping[_sister] = (  # noqa: F405
        f"https://geometor.github.io/{_sister}",
        (os.fspath(_inv), None) if _inv.is_file() else None,
    )

_orders_inv = _WORKSPACE_ROOT.parent / "photon-platform" / "orders" / "docs" / "objects.inv"
if _orders_inv.is_file():
    intersphinx_mapping["orders"] = (  # noqa: F405
        "https://photon-platform.github.io/orders",
        (os.fspath(_orders_inv), None),
    )

if "intro.rst" not in exclude_patterns:  # noqa: F405
    exclude_patterns.append("intro.rst")  # noqa: F405
if "_extra" not in exclude_patterns:  # noqa: F405
    exclude_patterns.append("_extra")  # noqa: F405
suppress_warnings = ["autoapi.python_import_resolution", "toc.not_included"]


def setup(app: object) -> None:
    """Copy canonical Leonardo overlay and 3D craft studio assets into built ``_static/``."""
    import shutil

    def _copy_leonardo_assets(sphinx_app: object, exception: Exception | None) -> None:
        if exception is not None:
            return
        res_ddp = _REPO_ROOT / "resources" / "de_divina_proportione"
        dst_root = Path(sphinx_app.outdir) / "_static" / "leonardo_compare"
        dst_overlays = dst_root / "overlays"
        dst_overlays.mkdir(parents=True, exist_ok=True)
        poses_src = res_ddp / "geneva_1498" / "poses.json"
        if poses_src.is_file():
            shutil.copy2(poses_src, dst_root / "poses.json")
        overlays_src = res_ddp / "overlays"
        if overlays_src.is_dir():
            for svg in overlays_src.glob("overlay_*.svg"):
                shutil.copy2(svg, dst_overlays / svg.name)
            proof = overlays_src / "proof_pilot_12.jpg"
            if proof.is_file():
                shutil.copy2(proof, dst_root / "proof_pilot_12.jpg")

        craft_src = res_ddp / "craft_models"
        dst_models = Path(sphinx_app.outdir) / "_static" / "leonardo_studio" / "models"
        if craft_src.is_dir():
            dst_models.mkdir(parents=True, exist_ok=True)
            for asset in craft_src.iterdir():
                if asset.is_file() and asset.suffix in {".obj", ".mtl", ".stl"}:
                    shutil.copy2(asset, dst_models / asset.name)

    app.connect("build-finished", _copy_leonardo_assets)

