"""Tests for the deterministic Pacioli folio-to-codex assembler and art-plate invariants."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

from geometor.pacioli.assemble import EDITION_SLUG, assemble_edition

REPO_ROOT = Path(__file__).resolve().parents[1]
RES_DIR = REPO_ROOT / "resources" / EDITION_SLUG
PAG_DIR = RES_DIR / "paganini_1509"
DOCSRC = REPO_ROOT / "docsrc"
BOOK_DIR = DOCSRC / EDITION_SLUG


def _outer_border_median(img_path: Path) -> float:
    """Return median luminance along the outer perimeter of a downsampled 64x64 plate."""
    with Image.open(img_path) as im:
        gray = im.convert("L").resize((64, 64))
        w, h = gray.size
        px = gray.load()
        ring = [px[x, 0] for x in range(w)] + [px[x, h - 1] for x in range(w)]
        ring += [px[0, y] for y in range(1, h - 1)] + [px[w - 1, y] for y in range(1, h - 1)]
        ring.sort()
        return float(ring[len(ring) // 2])


def test_structure_map_covers_all_318_paganini_scans() -> None:
    """Every 1509 Paganini scan must be canonically mapped in structure_map.json."""
    smap = json.loads((RES_DIR / "structure_map.json").read_text(encoding="utf-8"))
    folios = smap["folios"]
    disk_scans = {p.stem for p in PAG_DIR.glob("[0-9][0-9][0-9][0-9].png")}
    assert len(disk_scans) == 318
    assert set(folios.keys()) == disk_scans


def test_assembler_check_mode_is_clean() -> None:
    """Deterministic assembler --check mode must report ok=True with zero diffs."""
    res = assemble_edition(REPO_ROOT, check=True)
    assert res["audit"]["ok"] is True, res["audit"]
    assert res["diffs"] == [], res["diffs"][:10]
    assert res["ok"] is True


def test_zero_inline_folio_directives_in_docsrc() -> None:
    """Source folio provenance must live exclusively in frontmatter :folios:, never inline."""
    offenders: list[str] = []
    for rst in sorted(DOCSRC.rglob("*.rst")):
        if re.search(r"^\.\.\s+folio::", rst.read_text(encoding="utf-8"), re.MULTILINE):
            offenders.append(rst.relative_to(DOCSRC).as_posix())
    assert offenders == [], offenders[:10]


def test_docsrc_pngs_are_strictly_88_inverted_art_plates() -> None:
    """Only the 88 curated woodcut plates may live in docsrc/de_divina_proportione/ and all must be dark-inverted."""
    ddp_pngs = sorted(BOOK_DIR.rglob("*.png"))
    assert len(ddp_pngs) == 88
    # Zero orphaned root plates/*.png and zero chapter diagram/initial PNGs
    assert list((BOOK_DIR / "plates").glob("*.png")) == []
    assert list((BOOK_DIR / "compendio").rglob("*.png")) == []
    assert list((BOOK_DIR / "architectura").rglob("*.png")) == []

    # Sample + full polarity verification: all 88 docsrc plates dark-inverted; resources untouched
    bright_plates = [p.name for p in ddp_pngs if _outer_border_median(p) >= 60.0]
    assert bright_plates == [], bright_plates[:10]
    # Original resources plate remains ink-on-white
    assert _outer_border_median(PAG_DIR / "0245.g1.png") > 180.0


def test_all_svgs_are_valid_xml_and_non_sketch() -> None:
    """All 51 content SVGs must parse cleanly and contain zero Hough-line sketch dumps."""
    svgs = [p for p in sorted(DOCSRC.rglob("*.svg")) if p.name != "medallion.svg"]
    assert len(svgs) == 51
    for svg in svgs:
        root = ET.fromstring(svg.read_text(encoding="utf-8"))
        geom_lines = 0
        circles = 0
        polys = 0
        for el in root.iter():
            tag = el.tag.split("}")[-1]
            if tag == "circle":
                circles += 1
            elif tag == "polygon":
                polys += 1
            elif tag == "path" and "geom-line" in (el.attrib.get("class") or ""):
                geom_lines += 1
        assert not (geom_lines >= 60 and circles == 0 and polys == 0), svg.name
