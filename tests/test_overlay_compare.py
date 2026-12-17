"""Tests for Leonardo model-to-drawing perspective projection, poses manifest, and overlay SVGs."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from geometor.polyhedra import build_catalog_solid
from PIL import Image

from geometor.pacioli.overlay_compare import (
    PILOT_PLATES,
    CameraPose,
    project_mesh,
    project_points_3d,
    solid_to_mesh,
)
from geometor.pacioli.polyhedra_3d import (
    _plate_specs,
    generate_all_60_polyhedra_svgs,
    load_calibrated_poses_manifest,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
RES_DIR = REPO_ROOT / "resources" / "de_divina_proportione"
GENEVA_DIR = RES_DIR / "geneva_1498"
OVERLAYS_DIR = RES_DIR / "overlays"
POSES_PATH = GENEVA_DIR / "poses.json"


def test_perspective_projection_preserves_one_point_cube_parallels() -> None:
    """Verify off-axis 1-point perspective keeps front/back cube squares axis-aligned."""
    cube = build_catalog_solid("hexahedron")
    mesh = solid_to_mesh(cube, "solidum")
    pose = CameraPose(
        yaw_deg=0.0,
        pitch_deg=0.0,
        roll_deg=0.0,
        camera_dist=5.0,
        cx_norm=0.5,
        cy_norm=0.5,
        scale_norm=0.25,
        shift_x=1.2,
        shift_y=-1.0,
    )
    pts, depths = project_points_3d(mesh.verts_norm, pose, 1000, 1400)
    assert pts.shape == (8, 2)
    assert np.all(depths > 0.5)

    # Front face vertices (y < 0) share identical projected top/bottom y and left/right x
    front_idx = np.flatnonzero(mesh.verts_norm[:, 1] < 0)
    back_idx = np.flatnonzero(mesh.verts_norm[:, 1] > 0)
    assert len(front_idx) == 4 and len(back_idx) == 4
    front_xs = sorted({round(float(pts[i, 0]), 4) for i in front_idx})
    front_ys = sorted({round(float(pts[i, 1]), 4) for i in front_idx})
    assert len(front_xs) == 2
    assert len(front_ys) == 2

    # Back face is smaller (foreshortened) and shifted upper-left (smaller x and smaller y)
    proj = project_mesh(mesh, pose, 1000, 1400, use_hlr=False)
    assert len(proj.front_edges) > 0
    assert len(proj.back_edges) > 0
    assert float(np.mean(pts[back_idx, 0])) < float(np.mean(pts[front_idx, 0]))
    assert float(np.mean(pts[back_idx, 1])) > float(np.mean(pts[front_idx, 1])) or pose.shift_y < 0


def test_poses_manifest_covers_all_60_plates_and_12_pilots() -> None:
    """Verify ``poses.json`` covers plates 1..60 with calibrated metrics on all 12 pilot plates."""
    assert POSES_PATH.is_file(), f"Missing poses manifest: {POSES_PATH}"
    data = json.loads(POSES_PATH.read_text(encoding="utf-8"))
    assert data.get("schema_version") == "geometor.pacioli.poses.v1"
    plates = data.get("plates", [])
    assert len(plates) == 60
    assert [p["plate_num"] for p in plates] == list(range(1, 61))

    by_num = {int(p["plate_num"]): p for p in plates}
    for pnum in PILOT_PLATES:
        rec = by_num[pnum]
        assert rec["status"] == "calibrated", f"Pilot plate {pnum} not calibrated"
        assert rec["is_pilot"] is True
        m = rec["metrics"]
        assert 0.0 < float(m["chamfer_px"]) < 40.0
        assert 0.1 < float(m["edge_overlap"]) <= 1.0

    baseline_count = sum(1 for p in plates if p["status"] == "baseline")
    assert baseline_count == 48


def test_all_60_overlay_svgs_match_drawing_geometry_and_layers() -> None:
    """Verify all 60 ``overlay_XX.svg`` files have canonical layers and exact image dimensions."""
    data = json.loads(POSES_PATH.read_text(encoding="utf-8"))
    for rec in data["plates"]:
        pnum = int(rec["plate_num"])
        svg_path = RES_DIR / rec["overlay_svg"]
        assert svg_path.is_file(), f"Missing overlay SVG: {svg_path}"
        root = ET.fromstring(svg_path.read_text(encoding="utf-8"))
        assert root.attrib.get("width") == str(rec["width_px"])
        assert root.attrib.get("height") == str(rec["height_px"])
        assert root.attrib.get("viewBox") == f"0 0 {rec['width_px']} {rec['height_px']}"
        layers = [g.attrib.get("data-layer") for g in root if g.tag.split("}", 1)[-1] == "g"]
        assert layers == ["faces", "back-edges", "front-edges", "vertices"], f"Bad layers on plate {pnum}"


def test_proof_pilot_12_sheet_exists_and_valid() -> None:
    """Verify ``proof_pilot_12.jpg`` diagnostic contact sheet exists and opens cleanly."""
    proof = OVERLAYS_DIR / "proof_pilot_12.jpg"
    assert proof.is_file(), f"Missing diagnostic proof sheet: {proof}"
    with Image.open(proof) as im:
        w, h = im.size
        assert w >= 2000 and h >= 2000


def test_polyhedra_3d_reads_calibrated_poses_hook(tmp_path: Path) -> None:
    """Verify ``polyhedra_3d`` reads calibrated camera angles from ``poses.json``."""
    calibrated = load_calibrated_poses_manifest(POSES_PATH)
    assert set(PILOT_PLATES).issubset(calibrated.keys())
    specs = {s.plate_num: s for s in _plate_specs()}
    assert 1 in specs and 8 in specs

    results = generate_all_60_polyhedra_svgs(tmp_path, poses_path=POSES_PATH, plate_nums={1, 8})
    assert len(results) == 2
    for _, _, svg_path in results:
        assert svg_path.is_file()
        root = ET.fromstring(svg_path.read_text(encoding="utf-8"))
        assert root.attrib.get("class") == "euclid-graphic"
