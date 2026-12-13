"""Tests for the source-first Pacioli folio-to-codex assembler and art-plate invariants."""

from __future__ import annotations

import json
import os
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

from geometor.pacioli.assemble import (
    COMMENTARY_UNITS,
    EDITION_SLUG,
    PROVENANCE_COLOPHON_MARKER,
    PROVENANCE_HEADING,
    assemble_edition,
    discover_chapter_units,
    discover_plate_units,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
RES_DIR = REPO_ROOT / "resources" / EDITION_SLUG
FOLIOS_DIR = RES_DIR / "folios"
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


def _clone_edition_sources(src_edition: Path, dst_edition: Path) -> None:
    """Copy/hardlink source-first edition assets (excluding large PDFs) into ``dst_edition``."""
    dst_edition.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_edition / "structure_map.json", dst_edition / "structure_map.json")
    for folder in (
        "folios",
        "architectura",
        "polyhedra",
        "geneva_1498",
        "en",
        "it",
        "de",
        "la",
        "summaries",
        "notes",
        "frontmatter",
    ):
        src_dir = src_edition / folder
        if not src_dir.is_dir():
            continue
        dst_dir = dst_edition / folder
        for src_file in src_dir.rglob("*"):
            if not src_file.is_file():
                continue
            dst_file = dst_dir / src_file.relative_to(src_dir)
            dst_file.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(src_file, dst_file)
            except OSError:
                shutil.copy2(src_file, dst_file)


def test_structure_map_and_folio_map_cover_all_318_paganini_scans() -> None:
    """Every 1509 Paganini scan must live under canonical ``folios/`` and be mapped in both manifests."""
    smap = json.loads((RES_DIR / "structure_map.json").read_text(encoding="utf-8"))
    assert smap.get("scan_dir") == "folios"
    folios = smap["folios"]
    disk_scans = {p.stem for p in FOLIOS_DIR.glob("[0-9][0-9][0-9][0-9].png")}
    assert len(disk_scans) == 318
    assert set(folios.keys()) == disk_scans

    fmap = json.loads((RES_DIR / "folio_map.json").read_text(encoding="utf-8"))
    fmap_entries = fmap.get("folios", {})
    for fid in sorted(disk_scans):
        expected_url = (
            f"https://raw.githubusercontent.com/geometor/pacioli/main/"
            f"resources/de_divina_proportione/folios/{fid}.png"
        )
        assert fmap_entries.get(fid) == expected_url, fid


def test_assembler_check_mode_is_clean() -> None:
    """Deterministic assembler --check mode must report ok=True with zero diffs."""
    res = assemble_edition(REPO_ROOT, check=True)
    assert res["audit"]["ok"] is True, res["audit"]
    assert res["diffs"] == [], res["diffs"][:10]
    assert res["ok"] is True
    assert res["collections_count"] == 7
    assert res["synced_svgs"] == 112
    assert res["inverted_plates"] == 23
    assert res["color_plates"] == 65


def test_source_first_resources_completeness() -> None:
    """Verify canonical ``resources/de_divina_proportione/{folios,en,it,de,la,summaries,notes,frontmatter}/``."""
    smap = json.loads((RES_DIR / "structure_map.json").read_text(encoding="utf-8"))
    chapters = [u for u, _ in discover_chapter_units(smap)]
    plates = discover_plate_units(smap)
    assert len(chapters) == 92
    assert len(plates) == 88

    # Clean notes prose: 92 files with zero generated provenance tables leaked in
    notes_files = sorted(
        p.relative_to(RES_DIR / "notes").with_suffix("").as_posix()
        for p in (RES_DIR / "notes").rglob("*.rst")
    )
    assert notes_files == sorted(chapters)
    for rel in chapters:
        notes_src = (RES_DIR / "notes" / f"{rel}.rst").read_text(encoding="utf-8")
        assert PROVENANCE_HEADING not in notes_src, f"Generated provenance leaked into {rel}"
        assert PROVENANCE_COLOPHON_MARKER not in notes_src, f"Generated provenance colophon leaked into {rel}"
        assert "paganini_1509" not in notes_src, f"Legacy path leaked into {rel}"
        compiled_notes = (BOOK_DIR / rel / "notes.rst").read_text(encoding="utf-8")
        assert PROVENANCE_COLOPHON_MARKER in compiled_notes, f"Missing provenance colophon in {rel}/notes.rst"
        assert PROVENANCE_HEADING not in compiled_notes, f"Legacy provenance table in {rel}/notes.rst"

    # Summaries: 7 containers + 92 chapters + 2 Winterberg commentary units = 101
    expected_summaries: set[str] = {f"{rel}.rst" for rel in (*chapters, *COMMENTARY_UNITS)}
    for coll in smap["collections"]:
        rel_c = str(coll.get("path") or "").strip().strip("/")
        expected_summaries.add(f"{rel_c}/index.rst" if rel_c else "index.rst")
    actual_summaries = {
        p.relative_to(RES_DIR / "summaries").as_posix()
        for p in (RES_DIR / "summaries").rglob("*.rst")
    }
    assert actual_summaries == expected_summaries
    assert len(actual_summaries) == 101

    # Language tracks: en=182, it=120, de=122, la=60, frontmatter=2
    assert len(list((RES_DIR / "en").rglob("*.rst"))) == 182
    assert len(list((RES_DIR / "it").rglob("*.rst"))) == 120
    assert len(list((RES_DIR / "de").rglob("*.rst"))) == 122
    assert len(list((RES_DIR / "la").rglob("*.rst"))) == 60
    assert sorted(p.name for p in (RES_DIR / "frontmatter").glob("*.rst")) == [
        "glossary.rst",
        "title-it.rst",
    ]


def test_source_first_cold_rebuild_and_idempotence(tmp_path: Path) -> None:
    """Verify 100% of ``docsrc/de_divina_proportione/`` rebuilds byte-for-byte from source."""
    tmp_repo = tmp_path / "pacioli"
    _clone_edition_sources(RES_DIR, tmp_repo / "resources" / EDITION_SLUG)
    (tmp_repo / "docsrc").mkdir(parents=True, exist_ok=True)

    # Empty docsrc fails --check with all 952 expected files reported as diffs
    pre_check = assemble_edition(tmp_repo, check=True)
    assert pre_check["ok"] is False
    assert len(pre_check["diffs"]) == 952

    # Cold assembly builds the entire codex cleanly from scratch
    built = assemble_edition(tmp_repo, check=False)
    assert built["ok"] is True
    assert built["audit"]["ok"] is True
    assert built["collections_count"] == 7
    assert built["synced_svgs"] == 112
    assert built["inverted_plates"] == 23
    assert built["color_plates"] == 65
    assert len(built["units"]) == 182

    # Immediate --check confirms zero diffs (100% idempotence)
    post_check = assemble_edition(tmp_repo, check=True)
    assert post_check["ok"] is True
    assert post_check["diffs"] == []

    # Every single compiled edition file matches committed docsrc/de_divina_proportione/ byte-for-byte
    # (excluding book-scoped people/, bibliography/, concordance/ registers compiled by assemble_repo_apparatus)
    rebuilt_book = tmp_repo / "docsrc" / EDITION_SLUG
    _apparatus_dirs = {"people", "bibliography", "concordance", "sources"}
    expected_rel = sorted(
        p.relative_to(BOOK_DIR).as_posix()
        for p in BOOK_DIR.rglob("*")
        if p.is_file() and p.relative_to(BOOK_DIR).parts[0] not in _apparatus_dirs
    )
    rebuilt_rel = sorted(
        p.relative_to(rebuilt_book).as_posix() for p in rebuilt_book.rglob("*") if p.is_file()
    )
    assert rebuilt_rel == expected_rel
    assert len(rebuilt_rel) == 952

    for rel in expected_rel:
        assert (rebuilt_book / rel).read_bytes() == (BOOK_DIR / rel).read_bytes(), (
            f"Cold-rebuild mismatch at {rel}"
        )

    # Mutating a compiled file is caught by --check and healed by check=False
    sample = rebuilt_book / "compendio" / "cap_01" / "notes.rst"
    sample.write_text(sample.read_text(encoding="utf-8") + "\ndrift\n", encoding="utf-8")
    drift_check = assemble_edition(tmp_repo, check=True)
    assert drift_check["ok"] is False
    assert f"text_drift:docsrc/{EDITION_SLUG}/compendio/cap_01/notes.rst" in drift_check["diffs"]

    healed = assemble_edition(tmp_repo, check=False)
    assert healed["ok"] is True
    assert assemble_edition(tmp_repo, check=True)["diffs"] == []


def test_zero_inline_folio_directives_in_docsrc() -> None:
    """Source folio provenance must live exclusively in frontmatter :folios:, never inline."""
    offenders: list[str] = []
    for rst in sorted(DOCSRC.rglob("*.rst")):
        if re.search(r"^\.\.\s+folio::", rst.read_text(encoding="utf-8"), re.MULTILINE):
            offenders.append(rst.relative_to(DOCSRC).as_posix())
    assert offenders == [], offenders[:10]


def test_docsrc_pngs_are_strictly_88_inverted_art_plates() -> None:
    """Verify 23 dark-inverted alphabet plates, 65 warm archival color plates, 5 inline arch embeds, and 61 Geneva drawings."""
    plate_pngs = sorted((BOOK_DIR / "plates").rglob("*.png"))
    assert len(plate_pngs) == 88
    arch_pngs = sorted((BOOK_DIR / "architectura").rglob("*.png"))
    assert [p.name for p in arch_pngs] == [
        "0137.g1.png",
        "0213.g1.png",
        "0213.g1.png",
        "0215.g1.png",
        "0185.g1.png",
    ]
    # Zero orphaned root plates/*.png and zero compendio raster PNGs
    assert list((BOOK_DIR / "plates").glob("*.png")) == []
    assert list((BOOK_DIR / "compendio").rglob("*.png")) == []

    # Alphabet A-Y (23) remain dark-inverted; Architectural (5) + Polyhedra (60) remain warm ink-on-parchment
    alphabet_pngs = sorted((BOOK_DIR / "plates" / "alphabet").rglob("*.png"))
    warm_plate_pngs = sorted((BOOK_DIR / "plates" / "architectural").rglob("*.png")) + sorted(
        (BOOK_DIR / "plates" / "polyhedra").rglob("*.png")
    )
    assert len(alphabet_pngs) == 23
    assert len(warm_plate_pngs) == 65
    assert [p.name for p in alphabet_pngs if _outer_border_median(p) >= 60.0] == []
    assert [p.name for p in warm_plate_pngs if _outer_border_median(p) <= 150.0] == []
    assert [p.name for p in arch_pngs if _outer_border_median(p) <= 150.0] == []
    # Original resources plate remains ink-on-parchment
    assert _outer_border_median(FOLIOS_DIR / "0245.g1.png") > 180.0
    # Geneva 1498 full-color drawings synced alongside Leonardo's polyhedra woodcuts
    geneva_jpgs = sorted((BOOK_DIR / "plates" / "polyhedra").rglob("*.jpg"))
    assert len(geneva_jpgs) == 61


def test_all_svgs_are_valid_xml_and_non_sketch() -> None:
    """All 121 content SVGs must parse cleanly and contain zero Hough-line sketch dumps."""
    svgs = [p for p in sorted(DOCSRC.rglob("*.svg")) if p.name != "medallion.svg"]
    assert len(svgs) == 121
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
