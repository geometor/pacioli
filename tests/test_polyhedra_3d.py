"""Tests for exact symbolic 3D polyhedra reconstructions and 5-layer SVGs."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from geometor.pacioli.polyhedra_3d import _plate_specs, build_solid_for_spec

POLY_DIR = Path(__file__).resolve().parents[1] / "resources" / "de_divina_proportione" / "polyhedra"


def test_all_60_polyhedra_specs_build_valid_solids() -> None:
    """Verify all 60 polyhedra plate specs build valid symbolic Solid3D instances."""
    specs = _plate_specs()
    assert len(specs) == 60
    for spec in specs:
        solid = build_solid_for_spec(spec)
        assert solid.num_vertices >= 4
        assert solid.num_edges >= 6
        assert solid.num_faces >= 4


def test_all_60_polyhedra_svgs_conform_to_5_layer_contract() -> None:
    """Verify all 60 generated 3D polyhedra SVGs obey the 5-layer STANDARDS.md contract."""
    svgs = sorted(POLY_DIR.glob("poly_*.svg"))
    assert len(svgs) == 60
    for svg in svgs:
        root = ET.fromstring(svg.read_text(encoding="utf-8"))
        assert root.attrib.get("data-coord-space") == "pixel"
        assert root.attrib.get("class") == "euclid-graphic"
        layers = [
            g.attrib.get("data-layer")
            for g in root
            if g.tag.split("}", 1)[-1] == "g"
        ]
        assert layers == ["graphics", "highlights", "elements", "points", "labels"], svg.name
        for el in root.iter():
            eid = el.attrib.get("id", "")
            assert ":" not in eid, f"Colon in SVG id {eid} inside {svg.name}"
