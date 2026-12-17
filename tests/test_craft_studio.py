"""Tests for Renaissance plumb suspension, SymPy cut sheets, watertight meshes, and studio_scene.json."""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path

import numpy as np
import pytest
import sympy as sp

from geometor.pacioli.craft_studio import (
    DEFAULT_SHELL,
    WORKSHOP_CIRCUMRADIUS_MM,
    _verify_piece_manifold,
    build_plumb_solid,
    compute_cut_sheet,
    verify_watertight_manifold,
)
from geometor.pacioli.overlay_compare import PILOT_PLATES
from geometor.pacioli.polyhedra_3d import _plate_specs

REPO_ROOT = Path(__file__).resolve().parents[1]
RES_DDP = REPO_ROOT / "resources" / "de_divina_proportione"
CRAFT_DIR = RES_DDP / "craft_models"
SCENE_PATH = REPO_ROOT / "docsrc" / "_static" / "leonardo_studio" / "studio_scene.json"

REQUIRED_PRESETS = {
    "leonardo_1498",
    "axonometric_34",
    "plumb_symmetry",
    "golden_plane",
    "low_angle_cord",
}


def test_exact_sympy_dihedral_and_miter_cut_sheets() -> None:
    """Verify exact SymPy dihedral angles, bevels, and polygon miter angles across the 6 geometries."""
    specs = {s.plate_num: s for s in _plate_specs()}

    tet = compute_cut_sheet(specs[2], aperture_val=sp.Rational(4, 5))
    assert sp.simplify(sp.sympify(tet.dihedral_primary_sympy) - sp.acos(sp.Rational(1, 3))) == 0
    assert tet.edge_length_mm == pytest.approx(200.0 * math.sqrt(6) / 3.0, abs=0.02)
    assert tet.edge_bevel_primary_deg == pytest.approx(35.26, abs=0.02)
    assert tet.face_specs[0].miter_angle_deg == pytest.approx(30.0, abs=0.01)

    cube = compute_cut_sheet(specs[8], aperture_val=sp.Rational(43, 50))
    assert sp.simplify(sp.sympify(cube.dihedral_primary_sympy) - sp.pi / 2) == 0
    assert cube.edge_length_mm == pytest.approx(200.0 / math.sqrt(3.0), abs=0.02)
    assert cube.edge_bevel_primary_deg == pytest.approx(45.0, abs=0.01)
    assert cube.face_specs[0].miter_angle_deg == pytest.approx(45.0, abs=0.01)

    octa = compute_cut_sheet(specs[16], aperture_val=sp.Rational(4, 5))
    assert sp.simplify(sp.sympify(octa.dihedral_primary_sympy) - sp.acos(sp.Rational(-1, 3))) == 0
    assert octa.edge_length_mm == pytest.approx(100.0 * math.sqrt(2.0), abs=0.02)
    assert octa.face_specs[0].miter_angle_deg == pytest.approx(30.0, abs=0.01)

    ico = compute_cut_sheet(specs[22], aperture_val=sp.Rational(3, 4))
    assert sp.simplify(sp.sympify(ico.dihedral_primary_sympy) - sp.acos(-sp.sqrt(5) / 3)) == 0
    assert ico.edge_bevel_primary_deg == pytest.approx(69.09, abs=0.02)

    dodec = compute_cut_sheet(specs[28], aperture_val=sp.Rational(4, 5))
    assert sp.simplify(sp.sympify(dodec.dihedral_primary_sympy) - sp.acos(-sp.sqrt(5) / 5)) == 0
    assert dodec.face_specs[0].miter_angle_deg == pytest.approx(54.0, abs=0.01)

    rhombi = compute_cut_sheet(specs[36], aperture_val=sp.Rational(7, 10))
    assert len(rhombi.dihedrals) == 2
    thetas = {round(d.theta_deg, 2) for d in rhombi.dihedrals}
    assert thetas == {135.0, 144.74}
    assert {f.sides for f in rhombi.face_specs} == {3, 4}


def test_plumb_suspension_centering_and_watertight_manifolds() -> None:
    """Verify all 12 pilot solids are float-free, plumb-aligned, centered at origin, and watertight."""
    specs = {s.plate_num: s for s in _plate_specs()}
    for pnum in PILOT_PLATES:
        spec = specs[pnum]
        solid_mm, plumb = build_plumb_solid(
            spec,
            aperture_val=sp.Rational(3, 4),
            shell_val=DEFAULT_SHELL,
            circumradius=WORKSHOP_CIRCUMRADIUS_MM,
        )
        # Ensure zero sp.Float atoms remain in exact symbolic Solid3D
        for pt in solid_mm.vertices:
            assert not pt.x.atoms(sp.Float)
            assert not pt.y.atoms(sp.Float)
            assert not pt.z.atoms(sp.Float)

        ok, vol = verify_watertight_manifold(solid_mm)
        assert ok, f"Plate {pnum:02d} is not a watertight positive-volume manifold (vol={vol})"

        verts = np.array(
            [[float(v.x.evalf()), float(v.y.evalf()), float(v.z.evalf())] for v in solid_mm.vertices],
            dtype=np.float64,
        )
        com = verts.mean(axis=0)
        assert np.allclose(com, [0.0, 0.0, 0.0], atol=1e-6), f"Plate {pnum:02d} COM off-axis: {com}"

        if plumb.anchor_type == "vertex":
            # A vertex lies directly on the +Z plumb axis at R = 100 mm
            top_hits = np.linalg.norm(verts - np.array([0.0, 0.0, 100.0]), axis=1)
            assert float(np.min(top_hits)) < 1e-6
        else:
            # Topmost horizontal face centroid lies directly on +Z axis
            z_max = float(np.max(verts[:, 2]))
            top_pts = verts[verts[:, 2] >= z_max - 1e-4]
            assert abs(float(np.mean(top_pts[:, 0]))) < 1e-6
            assert abs(float(np.mean(top_pts[:, 1]))) < 1e-6
            assert z_max > 30.0


def test_studio_scene_json_and_exported_craft_models() -> None:
    """Verify ``studio_scene.json`` schema, face roles, alignment presets, and binary STLs."""
    assert SCENE_PATH.is_file(), f"Missing studio_scene.json: {SCENE_PATH}"
    data = json.loads(SCENE_PATH.read_text(encoding="utf-8"))
    assert data["schema_version"] == "geometor.pacioli.studio_scene.v1"
    assert data["pilot_plates"] == list(PILOT_PLATES)
    assert len(data["solids"]) == 12

    for rec in data["solids"]:
        pnum = int(rec["plate_num"])
        assert rec["watertight_manifold"] is True
        assert set(rec["presets"].keys()) == REQUIRED_PRESETS
        assert rec["presets"]["axonometric_34"]["ortho"] is True
        assert rec["presets"]["leonardo_1498"]["ortho"] is False

        roles = set(rec["mesh"]["face_roles"])
        if rec["mode"] == "solidum":
            assert "base" in roles
            assert roles.issubset({"base", "truncation"})
        else:
            assert roles == {"outer_frame", "window_reveal", "inner_frame"}

        # Check exported OBJ, MTL, and binary STL in resources/de_divina_proportione/craft_models/
        for key in ("obj", "mtl", "stl"):
            asset = CRAFT_DIR / Path(rec["models"][key]).name
            assert asset.is_file(), f"Missing craft model {asset} for plate {pnum:02d}"

        stl_bytes = (CRAFT_DIR / Path(rec["models"]["stl"]).name).read_bytes()
        tri_count = struct.unpack("<I", stl_bytes[80:84])[0]
        assert len(stl_bytes) == 84 + 50 * tri_count
        # Verify 200 mm circumdiameter scale (max radius == 100 mm)
        max_r = 0.0
        for t in range(tri_count):
            floats = struct.unpack_from("<12f", stl_bytes, 84 + 50 * t)
            for vi in (3, 6, 9):
                r = math.sqrt(floats[vi] ** 2 + floats[vi + 1] ** 2 + floats[vi + 2] ** 2)
                max_r = max(max_r, r)
        assert max_r == pytest.approx(100.0, abs=0.05)


def test_multi_piece_wood_joinery_manifolds_and_counts() -> None:
    """Verify every decomposed wooden edge bar (chi=2) and face board (chi=0) is a watertight manifold."""
    expected_counts = {
        2: (6, 4, 4),
        8: (12, 6, 8),
        16: (12, 8, 6),
        22: (30, 20, 12),
        28: (30, 12, 20),
        36: (48, 26, 24),
    }
    data = json.loads(SCENE_PATH.read_text(encoding="utf-8"))
    by_num = {int(s["plate_num"]): s for s in data["solids"]}

    for pnum, (n_edges, n_faces, n_verts) in expected_counts.items():
        rec = by_num[pnum]
        joinery = rec["joinery"]
        assert joinery is not None
        assert "pins" not in joinery
        assert "edge_biscuits" not in joinery
        assert "board_biscuits" not in joinery
        bars = joinery["edge_bars"]
        boards = joinery["face_boards"]
        vbiscuits = joinery["vertex_biscuits"]
        assert len(bars) == n_edges
        assert len(boards) == n_faces
        assert len(vbiscuits) == n_verts

        for vb in vbiscuits:
            assert math.isclose(math.sqrt(sum(c * c for c in vb["axis"])), 1.0, abs_tol=1e-4)
            assert vb["axis"] == vb["explode_dir"]
            assert 0.005 < vb["radius"] <= 0.068
            assert 0.002 < vb["thickness"] <= 0.015

        for bar in bars:
            ok, vol, chi = _verify_piece_manifold(bar["vertices"], bar["faces"])
            assert ok and vol > 0.0 and chi == 2, f"Plate {pnum} {bar['id']}: ok={ok}, vol={vol}, chi={chi}"
            assert math.isclose(math.sqrt(sum(c * c for c in bar["grain_axis"])), 1.0, abs_tol=1e-4)
            assert math.isclose(math.sqrt(sum(c * c for c in bar["explode_dir"])), 1.0, abs_tol=1e-4)
            assert {"outer_face", "window_reveal", "inner_face", "miter_end_grain"} == set(bar["face_roles"])

        for board in boards:
            ok, vol, chi = _verify_piece_manifold(board["vertices"], board["faces"])
            assert ok and vol > 0.0 and chi == 0, f"Plate {pnum} {board['id']}: ok={ok}, vol={vol}, chi={chi}"
            assert math.isclose(math.sqrt(sum(c * c for c in board["grain_axis"])), 1.0, abs_tol=1e-4)
            assert math.isclose(math.sqrt(sum(c * c for c in board["explode_dir"])), 1.0, abs_tol=1e-4)
            assert {"outer_face", "window_reveal", "inner_face", "dihedral_seam"} == set(board["face_roles"])


def test_study_tour_short_travel_and_axes() -> None:
    """Verify every pilot solid carries a 5-stop short-travel symmetry-axis tour."""
    expected_keys = ["leonardo_eye", "face_axis", "edge_axis", "vertex_axis", "joinery_detail"]
    data = json.loads(SCENE_PATH.read_text(encoding="utf-8"))
    for rec in data["solids"]:
        tour = rec["study_tour"]
        stops = tour["stops"]
        assert [s["key"] for s in stops] == expected_keys
        assert set(tour["by_key"].keys()) == set(expected_keys)
        assert tour["loop_sec"] > 10.0

        dirs: list[tuple[float, float, float]] = []
        for s in stops:
            dx = float(s["position"][0]) - float(s["target"][0])
            dy = float(s["position"][1]) - float(s["target"][1])
            dz = float(s["position"][2]) - float(s["target"][2])
            norm = math.sqrt(dx * dx + dy * dy + dz * dz)
            assert norm > 0.8
            dirs.append((dx / norm, dy / norm, dz / norm))

        for i in range(len(dirs)):
            a = dirs[i]
            b = dirs[(i + 1) % len(dirs)]
            dot = max(-1.0, min(1.0, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]))
            ang_deg = math.degrees(math.acos(dot))
            assert ang_deg < 65.0, (
                f"Plate {rec['plate_num']} step {expected_keys[i]}->{expected_keys[(i + 1) % len(dirs)]} "
                f"exceeded short-travel bound: {ang_deg:.2f} deg"
            )


def test_bench_assembly_connectivity_and_order() -> None:
    """Verify connected bottom-up bench assembly order on all 6 hollow pilot solids."""
    data = json.loads(SCENE_PATH.read_text(encoding="utf-8"))
    by_num = {int(s["plate_num"]): s for s in data["solids"]}

    for pnum in (2, 8, 16, 22, 28, 36):
        joinery = by_num[pnum]["joinery"]
        bars = joinery["edge_bars"]
        boards = joinery["face_boards"]
        vbiscuits = joinery["vertex_biscuits"]

        assert [b["assembly_step"] for b in bars] == list(range(1, len(bars) + 1))
        assert [f["assembly_step"] for f in boards] == list(range(1, len(boards) + 1))

        seen_verts: set[int] = set(bars[0]["edge"])
        for bar in bars[1:]:
            ev = set(bar["edge"])
            assert ev & seen_verts, f"Plate {pnum} bar step {bar['assembly_step']} floats!"
            seen_verts.update(ev)

        def _face_edges(vs: list[int]) -> set[tuple[int, int]]:
            return {(min(vs[i], vs[(i + 1) % len(vs)]), max(vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))}

        seen_edges = _face_edges(boards[0]["face_vertices"])
        for board in boards[1:]:
            fe = _face_edges(board["face_vertices"])
            assert fe & seen_edges, f"Plate {pnum} face step {board['assembly_step']} floats!"
            seen_edges.update(fe)

        for vb in vbiscuits:
            assert 1 <= vb["seat_step_bars"] < vb["lock_step_bars"] <= len(bars)
            assert 1 <= vb["seat_step_boards"] < vb["lock_step_boards"] <= len(boards)

        q = max(1, len(bars) // 4)
        first_z = sum(b["centroid"][2] for b in bars[:q]) / q
        last_z = sum(b["centroid"][2] for b in bars[-q:]) / q
        assert first_z < last_z, f"Plate {pnum} is not ordered bottom-up ({first_z:.3f} vs {last_z:.3f})"
