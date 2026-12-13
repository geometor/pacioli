"""Source-first deterministic folio-to-codex assembler for Fra Luca Pacioli.

Deterministically compiles 100% of ``docsrc/de_divina_proportione/`` strictly from
the canonical source-first tree under ``resources/de_divina_proportione/`` (and
maintains footer-only folio provenance across ``docsrc/summa_1494/``):

- ``structure_map.json`` — classifies all 318 Paganini 1509 scans (168 content,
  150 non-content) and declares all 7 ``.. collection::`` container pages.
- ``folios/`` — 318 300-DPI scans, ``<NNNN>.rst``, ``<NNNN>.notes.rst``,
  ``<NNNN>.json``, 42 calibrated ``.euclid-graphic`` vector SVGs, and 88
  full-page Renaissance woodcut art plates (23 Roman geometric alphabet plates,
  5 architectural plates, and Leonardo da Vinci's 60 polyhedra plates).
- ``en/``, ``it/``, ``de/``, ``la/`` — synchronized editorial reading tracks for
  all 92 treatise chapters, 2 Winterberg commentary units, and 88 art plates.
- ``summaries/`` — 101 summaries (7 container summaries + 94 unit summaries).
- ``notes/`` — 92 clean critical commentary prose sources augmented at assembly
  time with compact ``.. container:: provenance-colophon`` links pointing to
  ``resources/de_divina_proportione/folios/<NNNN>.*``.
- ``frontmatter/`` — standalone edition root pages (``title-it.rst``,
  ``glossary.rst``).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

try:
    from photon_platform.publish.folio_assemble import (
        FolioRecord,
        assemble_collection_containers,
        audit_edition_structure,
        invert_archival_plate,
        load_structure_map,
        migrate_inline_folios_to_frontmatter,
        parse_folio_rst,
        render_provenance_colophon,
    )
except ModuleNotFoundError:  # Fallback to sibling photon-platform/publish checkout in monorepo
    _publish_src = Path(__file__).resolve().parents[5] / "photon-platform" / "publish" / "src"
    if _publish_src.is_dir() and str(_publish_src) not in sys.path:
        sys.path.insert(0, str(_publish_src))
    from photon_platform.publish.folio_assemble import (
        FolioRecord,
        assemble_collection_containers,
        audit_edition_structure,
        invert_archival_plate,
        load_structure_map,
        migrate_inline_folios_to_frontmatter,
        parse_folio_rst,
        render_provenance_colophon,
    )

__all__ = [
    "COMMENTARY_UNITS",
    "EDITION_SLUG",
    "PLATE_TRACK_SPECS",
    "PROVENANCE_HEADING",
    "assemble_edition",
    "discover_chapter_units",
    "discover_plate_units",
    "main",
]

EDITION_SLUG = "de_divina_proportione"
GH_ORG = "geometor"
GH_REPO = "pacioli"
GH_BRANCH = "main"

COMMENTARY_UNITS: tuple[str, ...] = ("intro", "plates/anmerkungen")

PLATE_TRACK_SPECS: dict[str, tuple[tuple[str, str], ...]] = {
    "alphabet": (("en", "en.rst"), ("it", "it.rst"), ("de", "de.rst")),
    "architectural": (("en", "en.rst"), ("it", "it.rst"), ("de", "de.rst")),
    "polyhedra": (("en", "en.rst"), ("la", "la.rst")),
}
_PLATE_CATEGORY_ORDER: dict[str, int] = {
    "alphabet": 0,
    "architectural": 1,
    "polyhedra": 2,
}

PROVENANCE_HEADING = "Folio Audit Trail & Scholarly Provenance"
PROVENANCE_COLOPHON_MARKER = ".. container:: provenance-colophon"

_FIGURE_PNG_BLOCK_RE = re.compile(
    r"(?:^|\n)\.\.\s+figure::\s+(?P<file>\d{4}\.g\d+\.png)\n(?P<body>(?:[ \t]+.*\n|\n)*)",
    re.MULTILINE,
)
_INLINE_FOLIO_RE = re.compile(r"^\.\.\s+folio::\s*(.+?)\s*$", re.MULTILINE)
_LOCAL_SVG_DIRECTIVE_RE = re.compile(
    r"^\.\.\s+(?:picture|figure|image)::\s+([\w.-]+\.svg)\s*$",
    re.MULTILINE,
)
_LOCAL_PNG_DIRECTIVE_RE = re.compile(
    r"^\.\.\s+(?:picture|figure|image)::\s+(\d{4}\.g\d+\.png)\s*$",
    re.MULTILINE,
)


def _sha256_bytes(data: bytes) -> str:
    """Return hex SHA-256 digest of ``data``."""
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    """Return hex SHA-256 digest of file contents."""
    return _sha256_bytes(path.read_bytes())


def discover_chapter_units(smap: dict[str, Any]) -> list[tuple[str, list[str]]]:
    """Return ordered ``(rel_unit, folio_ids)`` pairs for all treatise chapters from ``structure_map.json``."""
    ordered: list[str] = []
    by_unit: dict[str, list[str]] = {}
    folios_map = smap.get("folios", {}) if isinstance(smap, dict) else {}
    for fid, info in sorted(folios_map.items()):
        if not isinstance(info, dict):
            continue
        raw_units = info.get("units") or ([info["unit"]] if info.get("unit") else [])
        for raw_u in raw_units:
            unit = str(raw_u).strip().strip("/")
            if not unit.startswith(("compendio/", "architectura/")):
                continue
            if unit not in by_unit:
                ordered.append(unit)
                by_unit[unit] = []
            if fid not in by_unit[unit]:
                by_unit[unit].append(fid)
    return [(unit, by_unit[unit]) for unit in ordered]


def discover_plate_units(smap: dict[str, Any]) -> list[tuple[str, str, str]]:
    """Return ordered ``(rel_unit, category, folio_id)`` tuples for all curated art plates."""
    plates: list[tuple[str, str, str]] = []
    folios_map = smap.get("folios", {}) if isinstance(smap, dict) else {}
    for fid, info in sorted(folios_map.items()):
        if not isinstance(info, dict) or info.get("kind") != "plate":
            continue
        unit = str(info.get("unit") or "").strip().strip("/")
        parts = unit.split("/")
        if len(parts) == 3 and parts[0] == "plates" and parts[1] in PLATE_TRACK_SPECS:
            plates.append((unit, parts[1], fid))
    plates.sort(key=lambda item: (_PLATE_CATEGORY_ORDER[item[1]], item[0]))
    return plates


def _strip_superseded_figure_blocks(rst_text: str, svg_stems: set[str]) -> str:
    """Remove ``.. figure:: <NNNN>.g<k>.png`` blocks whose calibrated ``.svg`` is present."""
    if not svg_stems:
        return rst_text

    def _replace(match: re.Match[str]) -> str:
        fname = match.group("file")
        if Path(fname).stem in svg_stems:
            return "\n"
        return match.group(0)

    cleaned = _FIGURE_PNG_BLOCK_RE.sub(_replace, rst_text)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.rstrip() + "\n"


def _ensure_archival_plate_class(rst_text: str) -> str:
    """Ensure every ``.. figure:: <NNNN>.g1.png`` art plate declares ``:class: archival-plate``."""
    lines = rst_text.splitlines()
    out: list[str] = []
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if re.match(r"^\.\.\s+figure::\s+\d{4}\.g\d+\.png\s*$", line.strip()):
            out.append(line)
            idx += 1
            opt_lines: list[str] = []
            while idx < len(lines) and lines[idx].startswith("   ") and lines[idx].lstrip().startswith(":"):
                opt_lines.append(lines[idx])
                idx += 1
            has_class = any(ln.lstrip().startswith(":class:") for ln in opt_lines)
            out.extend(opt_lines)
            if not has_class:
                out.append("   :class: archival-plate")
            continue
        out.append(line)
        idx += 1
    return "\n".join(out).rstrip() + "\n"


def _update_notes_provenance(
    notes_text: str,
    provenance_block: str,
) -> str:
    """Replace or append the archival provenance colophon in a chapter's ``notes.rst``."""
    for marker_line in (PROVENANCE_COLOPHON_MARKER, PROVENANCE_HEADING):
        marker = f"\n{marker_line}\n"
        if marker in notes_text:
            head = notes_text.split(marker, 1)[0].rstrip()
            return f"{head}\n\n{provenance_block.strip()}\n"
        if notes_text.startswith(f"{marker_line}\n"):
            return f"{provenance_block.strip()}\n"
    return f"{notes_text.rstrip()}\n\n{provenance_block.strip()}\n"


def _normalize_optional_inline_folios(rst_text: str) -> str:
    """Migrate inline ``.. folio::`` directives only when present so non-numeric ``:folio:`` spans stay intact."""
    if _INLINE_FOLIO_RE.search(rst_text):
        return migrate_inline_folios_to_frontmatter(rst_text)
    return rst_text


def _normalize_summa_folio_token(raw: str) -> str:
    """Convert a legacy comma-bearing *Summa* folio label into its comma-free canonical alias."""
    return raw.strip().replace(", ", " ").replace("; ", " / ")


def _extract_summa_folios(rst_text: str) -> list[str]:
    """Collect ordered unique comma-free folio IDs from inline directives or frontmatter."""
    found: list[str] = []
    seen: set[str] = set()
    for match in _INLINE_FOLIO_RE.finditer(rst_text):
        tok = _normalize_summa_folio_token(match.group(1))
        if tok and tok not in seen:
            seen.add(tok)
            found.append(tok)
    if found:
        return found
    m_folios = re.search(r"^:folios:\s*(.+)$", rst_text, re.MULTILINE)
    if m_folios:
        for part in re.split(r"[,;]+", m_folios.group(1)):
            tok = part.strip()
            if tok and tok not in seen:
                seen.add(tok)
                found.append(tok)
        return found
    m_folio = re.search(r"^:folio:\s*(.+)$", rst_text, re.MULTILINE)
    if m_folio:
        tok = _normalize_summa_folio_token(m_folio.group(1))
        if tok:
            found.append(tok)
    return found


def _sync_file_text(path: Path, expected: str, *, check: bool, diffs: list[str], rel_root: Path) -> None:
    """Write ``expected`` to ``path`` or record a diff in ``check`` mode."""
    current = path.read_text(encoding="utf-8") if path.is_file() else None
    if current != expected:
        if check:
            diffs.append(f"text_drift:{path.relative_to(rel_root).as_posix()}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(expected, encoding="utf-8")


def _sync_copied_file(src: Path, dst: Path, *, check: bool, diffs: list[str], rel_root: Path) -> None:
    """Copy ``src`` to ``dst`` deterministically or verify byte equality in ``check`` mode."""
    same = dst.is_file() and _sha256_file(src) == _sha256_file(dst)
    if not same:
        if check:
            diffs.append(f"asset_drift:{dst.relative_to(rel_root).as_posix()}")
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)


def _sync_inverted_plate(
    src_png: Path,
    dst_png: Path,
    *,
    check: bool,
    diffs: list[str],
    rel_root: Path,
    tmp_dir: Path,
) -> bool:
    """Invert archival woodcut ``src_png`` into ``dst_png`` or verify byte match in ``check`` mode."""
    if check and not dst_png.is_file():
        diffs.append(f"plate_drift:{dst_png.relative_to(rel_root).as_posix()}")
        return False
    staged = tmp_dir / f"inv_{src_png.name}"
    did_invert = invert_archival_plate(src_png, staged)
    same = dst_png.is_file() and _sha256_file(staged) == _sha256_file(dst_png)
    if not same:
        if check:
            diffs.append(f"plate_drift:{dst_png.relative_to(rel_root).as_posix()}")
        else:
            dst_png.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(staged, dst_png)
    return did_invert


def assemble_edition(
    repo_root: Path | str | None = None,
    *,
    check: bool = False,
    notes_only: bool = False,
) -> dict[str, Any]:
    """Assemble and verify the Pacioli Book Codices deterministically from source.

    Args:
        repo_root: Repository root directory (defaults to package ancestor).
        check: If ``True``, report drift without writing any files.
        notes_only: If ``True``, update/verify only chapter ``notes.rst`` provenance tables.

    Returns:
        Structured summary dictionary consumed by ``publish assemble``.
    """
    root = (
        Path(repo_root).expanduser().resolve()
        if repo_root is not None
        else Path(__file__).resolve().parents[3]
    )
    res_dir = root / "resources" / EDITION_SLUG
    folios_dir = res_dir / "folios"
    en_dir = res_dir / "en"
    it_dir = res_dir / "it"
    de_dir = res_dir / "de"
    la_dir = res_dir / "la"
    summaries_dir = res_dir / "summaries"
    notes_dir = res_dir / "notes"
    frontmatter_dir = res_dir / "frontmatter"

    docsrc = root / "docsrc"
    book_dir = docsrc / EDITION_SLUG

    audit = audit_edition_structure(res_dir)
    smap = load_structure_map(res_dir)
    folios_map: dict[str, Any] = smap.get("folios", {}) if isinstance(smap, dict) else {}

    diffs: list[str] = []
    collections: list[dict[str, Any]] = []
    frontmatter_files: list[str] = []
    container_summaries: list[str] = []
    units_summary: list[dict[str, Any]] = []
    inverted_plates = 0
    color_plates = 0
    synced_svgs = 0
    pruned_pngs = 0

    record_cache: dict[str, FolioRecord] = {}

    def _get_record(fid: str) -> FolioRecord:
        if fid not in record_cache:
            rst_path = folios_dir / f"{fid}.rst"
            record_cache[fid] = parse_folio_rst(
                rst_path,
                structure_entry=folios_map.get(fid, {}),
            )
        return record_cache[fid]

    if not notes_only:
        # 1. Compile all declarative `.. collection::` container index.rst pages from structure_map.json
        collections = assemble_collection_containers(res_dir, book_dir, write=not check)
        if check:
            for item in collections:
                if item.get("changed"):
                    diffs.append(f"collection_drift:docsrc/{EDITION_SLUG}/{item['path']}")

        # 2. Sync standalone frontmatter/apparatus pages (title-it.rst, glossary.rst)
        if frontmatter_dir.is_dir():
            for fm_src in sorted(frontmatter_dir.rglob("*.rst")):
                rel_fm = fm_src.relative_to(frontmatter_dir)
                fm_text = _normalize_optional_inline_folios(fm_src.read_text(encoding="utf-8"))
                _sync_file_text(book_dir / rel_fm, fm_text, check=check, diffs=diffs, rel_root=root)
                frontmatter_files.append(rel_fm.as_posix())

        # 3. Sync container summary.rst pages for all 7 declarative collections
        for coll in smap.get("collections") or []:
            rel_c = str(coll.get("path") or "").strip().strip("/")
            sum_src = (summaries_dir / rel_c / "index.rst") if rel_c else (summaries_dir / "index.rst")
            if not sum_src.is_file():
                raise FileNotFoundError(f"Missing container summary source: {sum_src}")
            sum_dst = (book_dir / rel_c / "summary.rst") if rel_c else (book_dir / "summary.rst")
            sum_text = _normalize_optional_inline_folios(sum_src.read_text(encoding="utf-8"))
            _sync_file_text(sum_dst, sum_text, check=check, diffs=diffs, rel_root=root)
            container_summaries.append(sum_dst.relative_to(book_dir).as_posix())

        # 4. Sync Winterberg 1889 commentary units (intro, plates/anmerkungen)
        for rel_unit in COMMENTARY_UNITS:
            unit_dir = book_dir / rel_unit
            for src_root, dst_name in (
                (en_dir, "index.rst"),
                (de_dir, "de.rst"),
                (summaries_dir, "summary.rst"),
            ):
                src_path = src_root / f"{rel_unit}.rst"
                if not src_path.is_file():
                    raise FileNotFoundError(f"Missing commentary source: {src_path}")
                compiled = _normalize_optional_inline_folios(src_path.read_text(encoding="utf-8"))
                _sync_file_text(unit_dir / dst_name, compiled, check=check, diffs=diffs, rel_root=root)
            units_summary.append({"unit": rel_unit, "folios": [], "svgs": 0})

        # 5. Remove orphaned stale root PNG duplicates under docsrc/de_divina_proportione/plates/*.png
        plates_root = book_dir / "plates"
        if plates_root.is_dir():
            for orphan_png in sorted(plates_root.glob("*.png")):
                pruned_pngs += 1
                if check:
                    diffs.append(f"orphan_png:{orphan_png.relative_to(root).as_posix()}")
                else:
                    orphan_png.unlink()

    # 6. Compile all 92 Compendio (71) and Architectura (21) chapter units strictly from resources/
    for rel_unit, ch_folios in discover_chapter_units(smap):
        ch_dir = book_dir / rel_unit
        records = [_get_record(fid) for fid in ch_folios if (folios_dir / f"{fid}.rst").is_file()]

        # Read chapter editorial tracks from resources/ and discover local calibrated SVGs & plates from prose
        track_sources: list[tuple[str, str]] = []
        referenced_svgs: set[str] = set()
        referenced_pngs: set[str] = set()
        if not notes_only:
            for src_root, dst_name in (
                (en_dir, "index.rst"),
                (it_dir, "it.rst"),
                (de_dir, "de.rst"),
                (summaries_dir, "summary.rst"),
            ):
                src_path = src_root / f"{rel_unit}.rst"
                if not src_path.is_file():
                    raise FileNotFoundError(f"Missing chapter track source: {src_path}")
                raw = src_path.read_text(encoding="utf-8")
                track_sources.append((dst_name, raw))
                if dst_name in ("index.rst", "it.rst", "de.rst"):
                    referenced_svgs.update(_LOCAL_SVG_DIRECTIVE_RE.findall(raw))
                    referenced_pngs.update(_LOCAL_PNG_DIRECTIVE_RE.findall(raw))

            svg_names = sorted(referenced_svgs)
            svg_stems = {Path(name).stem for name in svg_names}
            # Keep only PNGs not superseded by a matching <fid>.g<k>.svg diagram
            kept_png_names = sorted(p for p in referenced_pngs if Path(p).stem not in svg_stems)

            # Sync calibrated SVGs from folios/ or architectura/ -> docsrc chapter dir
            arch_svg_dir = res_dir / "architectura"
            for svg_name in svg_names:
                src_svg = folios_dir / svg_name
                if not src_svg.is_file():
                    src_svg = arch_svg_dir / svg_name
                if not src_svg.is_file():
                    raise FileNotFoundError(f"Missing calibrated SVG in folios/ or architectura/: {svg_name}")
                _sync_copied_file(src_svg, ch_dir / svg_name, check=check, diffs=diffs, rel_root=root)
                synced_svgs += 1

            # Sync explicitly embedded archival plate PNGs into architectura chapters
            for png_name in kept_png_names:
                src_png = folios_dir / png_name
                if not src_png.is_file():
                    raise FileNotFoundError(f"Missing embedded plate PNG in folios/: {src_png}")
                _sync_copied_file(src_png, ch_dir / png_name, check=check, diffs=diffs, rel_root=root)

            # Prune superseded diagram PNGs (*.g*.png) and stale unreferenced SVGs
            if ch_dir.is_dir():
                for stale_svg in sorted(ch_dir.glob("*.svg")):
                    if stale_svg.name not in svg_names:
                        if check:
                            diffs.append(f"stale_svg:{stale_svg.relative_to(root).as_posix()}")
                        else:
                            stale_svg.unlink()
                for png_path in sorted(ch_dir.glob("*.png")):
                    if png_path.name in kept_png_names:
                        continue
                    pruned_pngs += 1
                    if check:
                        diffs.append(f"pruned_png:{png_path.relative_to(root).as_posix()}")
                    else:
                        png_path.unlink()

            for dst_name, raw in track_sources:
                cleaned = _strip_superseded_figure_blocks(raw, svg_stems)
                migrated = migrate_inline_folios_to_frontmatter(
                    cleaned,
                    explicit_folios=ch_folios,
                )
                _sync_file_text(ch_dir / dst_name, migrated, check=check, diffs=diffs, rel_root=root)
        else:
            svg_names = []

        # Compile notes.rst strictly from clean notes/<rel_unit>.rst + archival provenance colophon
        notes_src = notes_dir / f"{rel_unit}.rst"
        if not notes_src.is_file():
            raise FileNotFoundError(f"Missing notes prose source: {notes_src}")
        raw_notes = notes_src.read_text(encoding="utf-8")
        migrated_notes = migrate_inline_folios_to_frontmatter(
            raw_notes,
            explicit_folios=ch_folios,
        )
        if records:
            prov_colophon = render_provenance_colophon(
                records,
                repo_root=root,
                gh_org=GH_ORG,
                gh_repo=GH_REPO,
                gh_branch=GH_BRANCH,
                unit_rel_docsrc=f"{EDITION_SLUG}/{rel_unit}",
            )
            compiled_notes = _update_notes_provenance(migrated_notes, prov_colophon)
        else:
            compiled_notes = migrated_notes
        _sync_file_text(ch_dir / "notes.rst", compiled_notes, check=check, diffs=diffs, rel_root=root)

        units_summary.append(
            {
                "unit": rel_unit,
                "folios": ch_folios,
                "svgs": len(svg_names),
            }
        )

    # 7. Compile all 88 curated fine-art plates (Alphabet 23, Architectural 5, Polyhedra 60)
    if not notes_only:
        track_roots = {"en": en_dir, "it": it_dir, "de": de_dir, "la": la_dir}
        geneva_dir = res_dir / "geneva_1498"
        geneva_map_path = geneva_dir / "mapping.json"
        geneva_by_unit: dict[str, dict[str, Any]] = {}
        geneva_superflua: str | None = None
        if geneva_map_path.is_file():
            gdata = json.loads(geneva_map_path.read_text(encoding="utf-8"))
            for rec in gdata.get("plates", []):
                geneva_by_unit[str(rec["unit"])] = rec
            if isinstance(gdata.get("superflua"), dict):
                geneva_superflua = str(gdata["superflua"].get("file") or "")

        with tempfile.TemporaryDirectory(prefix="pacioli_plates_") as tmp_str:
            tmp_dir = Path(tmp_str)
            for rel_unit, category, fid in discover_plate_units(smap):
                unit_dir = book_dir / rel_unit
                src_plate = folios_dir / f"{fid}.g1.png"
                if not src_plate.is_file():
                    raise FileNotFoundError(f"Missing archival plate crop in folios/: {src_plate}")
                dst_plate = unit_dir / f"{fid}.g1.png"

                # Respect invert_png flag in folios/<fid>.json (preserve warm archival ink when False)
                should_invert = True
                fjson = folios_dir / f"{fid}.json"
                if fjson.is_file():
                    fmeta = json.loads(fjson.read_text(encoding="utf-8"))
                    fgraphics = fmeta.get("graphics") or []
                    if fgraphics and isinstance(fgraphics[0], dict):
                        should_invert = bool(fgraphics[0].get("invert_png", True))

                if should_invert:
                    _sync_inverted_plate(
                        src_plate,
                        dst_plate,
                        check=check,
                        diffs=diffs,
                        rel_root=root,
                        tmp_dir=tmp_dir,
                    )
                    inverted_plates += 1
                else:
                    _sync_copied_file(
                        src_plate,
                        dst_plate,
                        check=check,
                        diffs=diffs,
                        rel_root=root,
                    )
                    color_plates += 1

                if category == "polyhedra":
                    poly_svg_name = f"poly_{unit_dir.name.split('_')[1]}.svg"
                    src_poly_svg = res_dir / "polyhedra" / poly_svg_name
                    if src_poly_svg.is_file():
                        _sync_copied_file(
                            src_poly_svg,
                            unit_dir / poly_svg_name,
                            check=check,
                            diffs=diffs,
                            rel_root=root,
                        )
                        synced_svgs += 1
                    grec = geneva_by_unit.get(rel_unit)
                    if grec:
                        gfile = str(grec["file"])
                        src_g = geneva_dir / gfile
                        if src_g.is_file():
                            _sync_copied_file(
                                src_g,
                                unit_dir / gfile,
                                check=check,
                                diffs=diffs,
                                rel_root=root,
                            )
                    if unit_dir.name == "plate_40" and geneva_superflua:
                        src_sup = geneva_dir / geneva_superflua
                        if src_sup.is_file():
                            _sync_copied_file(
                                src_sup,
                                unit_dir / geneva_superflua,
                                check=check,
                                diffs=diffs,
                                rel_root=root,
                            )

                for track_key, dst_name in PLATE_TRACK_SPECS[category]:
                    src_track = track_roots[track_key] / f"{rel_unit}.rst"
                    if not src_track.is_file():
                        raise FileNotFoundError(f"Missing plate track source: {src_track}")
                    raw = src_track.read_text(encoding="utf-8")
                    migrated = migrate_inline_folios_to_frontmatter(
                        raw,
                        explicit_folios=[fid],
                    )
                    styled = _ensure_archival_plate_class(migrated) if should_invert else migrated
                    _sync_file_text(unit_dir / dst_name, styled, check=check, diffs=diffs, rel_root=root)

                units_summary.append(
                    {
                        "unit": rel_unit,
                        "folios": [fid],
                        "plate_png": f"{fid}.g1.png",
                    }
                )

        # 8. Keep docsrc/summa_1494/ footer-only :folios: consistent when present
        summa_dir = docsrc / "summa_1494"
        if summa_dir.is_dir():
            for unit_dir in sorted(p for p in summa_dir.iterdir() if p.is_dir()):
                en_path = unit_dir / "index.rst"
                it_path = unit_dir / "it.rst"
                en_folios = _extract_summa_folios(en_path.read_text(encoding="utf-8")) if en_path.is_file() else []
                it_folios = _extract_summa_folios(it_path.read_text(encoding="utf-8")) if it_path.is_file() else []
                for track_name, explicit in (
                    ("index.rst", en_folios),
                    ("it.rst", it_folios or en_folios),
                    ("summary.rst", en_folios),
                    ("notes.rst", en_folios),
                ):
                    tp = unit_dir / track_name
                    if not tp.is_file() or not explicit:
                        continue
                    raw = tp.read_text(encoding="utf-8")
                    migrated = migrate_inline_folios_to_frontmatter(
                        raw,
                        explicit_folios=explicit,
                    )
                    _sync_file_text(tp, migrated, check=check, diffs=diffs, rel_root=root)

    return {
        "edition": EDITION_SLUG,
        "ok": bool(audit.get("ok")) and not diffs,
        "mode": "check" if check else "assembled",
        "audit": audit,
        "collections": collections,
        "collections_count": len(collections),
        "frontmatter": frontmatter_files,
        "container_summaries": container_summaries,
        "units": units_summary,
        "synced_svgs": synced_svgs,
        "inverted_plates": inverted_plates,
        "color_plates": color_plates,
        "pruned_pngs": pruned_pngs,
        "diffs": diffs,
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for ``python -m geometor.pacioli.assemble``."""
    parser = argparse.ArgumentParser(description="Assemble and verify GEOMETOR Pacioli codices.")
    parser.add_argument("--repo", default=None, help="Repository root path")
    parser.add_argument("--check", action="store_true", help="Verify deterministic parity without modifying files")
    parser.add_argument("--notes-only", action="store_true", help="Update/verify provenance tables in notes.rst only")
    args = parser.parse_args(argv)
    res = assemble_edition(args.repo, check=args.check, notes_only=args.notes_only)
    print(json.dumps({k: v for k, v in res.items() if k != "units"}, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
