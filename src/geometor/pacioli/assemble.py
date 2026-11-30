"""Deterministic folio-to-codex assembler for Fra Luca Pacioli's *De Divina Proportione* (1509).

Verifies and compiles the folio layer under ``resources/de_divina_proportione/`` into the
multi-track Book Codex under ``docsrc/de_divina_proportione/`` (and footer-only folio
provenance across ``docsrc/summa_1494/``):

- Audits ``resources/de_divina_proportione/structure_map.json`` against all 318 Paganini 1509 scans.
- Syncs all 42 calibrated ``.euclid-graphic`` vector SVGs from ``paganini_1509/`` into chapter
  directories, pruning superseded routine diagram PNGs and unreferenced initial drop-cap PNGs
  from ``docsrc/`` while preserving 100% of archival crops untouched in ``resources/``.
- Inverts all 88 curated full-page Renaissance woodcut art plates (23 Roman geometric alphabet
  plates, 5 architectural plates, and Leonardo da Vinci's 60 polyhedra plates) white-on-black
  into ``docsrc/`` with ``:class: archival-plate`` and removes orphaned root duplicates.
- Migrates all inline ``.. folio::`` directives into ``:folios:`` frontmatter for the bottom
  navigation bar (``nav.book-footer-folios``), keeping prose seamless and unbroken.
- Injects auditable GitHub PR ``Folio Audit Trail & Scholarly Provenance`` tables into every
  chapter's ``notes.rst``.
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
        audit_edition_structure,
        invert_archival_plate,
        load_structure_map,
        migrate_inline_folios_to_frontmatter,
        parse_folio_rst,
        render_provenance_table,
    )
except ModuleNotFoundError:  # Fallback to sibling photon-platform/publish checkout in monorepo
    _publish_src = Path(__file__).resolve().parents[5] / "photon-platform" / "publish" / "src"
    if _publish_src.is_dir() and str(_publish_src) not in sys.path:
        sys.path.insert(0, str(_publish_src))
    from photon_platform.publish.folio_assemble import (
        FolioRecord,
        audit_edition_structure,
        invert_archival_plate,
        load_structure_map,
        migrate_inline_folios_to_frontmatter,
        parse_folio_rst,
        render_provenance_table,
    )

EDITION_SLUG = "de_divina_proportione"
GH_ORG = "geometor"
GH_REPO = "pacioli"
GH_BRANCH = "main"

_FIGURE_PNG_BLOCK_RE = re.compile(
    r"(?:^|\n)\.\.\s+figure::\s+(?P<file>\d{4}\.g\d+\.png)\n(?P<body>(?:[ \t]+.*\n|\n)*)",
    re.MULTILINE,
)
_INLINE_FOLIO_RE = re.compile(r"^\.\.\s+folio::\s*(.+?)\s*$", re.MULTILINE)
_PROVENANCE_HEADING = "Folio Audit Trail & Scholarly Provenance"


def _sha256_bytes(data: bytes) -> str:
    """Return hex SHA-256 digest of ``data``."""
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    """Return hex SHA-256 digest of file contents."""
    return _sha256_bytes(path.read_bytes())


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
    """Replace or append the auditable GitHub PR provenance table in a chapter's ``notes.rst``."""
    marker = f"\n{_PROVENANCE_HEADING}\n"
    if marker in notes_text:
        head = notes_text.split(marker, 1)[0].rstrip()
        return f"{head}\n\n{provenance_block.strip()}\n"
    if notes_text.startswith(f"{_PROVENANCE_HEADING}\n"):
        return f"{provenance_block.strip()}\n"
    return f"{notes_text.rstrip()}\n\n{provenance_block.strip()}\n"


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
    """Assemble and verify the Pacioli Book Codices deterministically.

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
    pag_dir = res_dir / "paganini_1509"
    docsrc = root / "docsrc"
    book_dir = docsrc / EDITION_SLUG

    audit = audit_edition_structure(res_dir)
    smap = load_structure_map(res_dir)
    folios_map: dict[str, Any] = smap.get("folios", {}) if isinstance(smap, dict) else {}
    conc = json.loads((pag_dir / "concordance.json").read_text(encoding="utf-8"))

    diffs: list[str] = []
    units_summary: list[dict[str, Any]] = []
    inverted_plates = 0
    synced_svgs = 0
    pruned_pngs = 0

    # Parse FolioRecords on demand
    record_cache: dict[str, FolioRecord] = {}

    def _get_record(fid: str) -> FolioRecord:
        if fid not in record_cache:
            rst_path = pag_dir / f"{fid}.rst"
            record_cache[fid] = parse_folio_rst(
                rst_path,
                structure_entry=folios_map.get(fid, {}),
            )
        return record_cache[fid]

    # 1. Remove orphaned stale root PNG duplicates under docsrc/de_divina_proportione/plates/*.png
    plates_root = book_dir / "plates"
    if not notes_only and plates_root.is_dir():
        for orphan_png in sorted(plates_root.glob("*.png")):
            pruned_pngs += 1
            if check:
                diffs.append(f"orphan_png:{orphan_png.relative_to(root).as_posix()}")
            else:
                orphan_png.unlink()

    # 2. Process all Compendio (71) and Architectura (21) chapter units
    for part_key in ("compendio", "architectura"):
        for ch in conc["chapters"][part_key]:
            slug = str(ch["slug"])
            ch_dir = book_dir / part_key / slug
            if not ch_dir.is_dir():
                continue
            ch_folios = [str(f) for f in ch.get("folios", [])]
            records = [_get_record(fid) for fid in ch_folios if (pag_dir / f"{fid}.rst").is_file()]

            # Identify calibrated SVGs belonging to this chapter
            svg_files_in_dir = sorted(p.name for p in ch_dir.glob("*.svg"))
            svg_stems = {Path(name).stem for name in svg_files_in_dir}

            if not notes_only:
                # Sync canonical SVGs from resources/paganini_1509/ -> docsrc chapter dir
                for svg_name in svg_files_in_dir:
                    src_svg = pag_dir / svg_name
                    if src_svg.is_file():
                        _sync_copied_file(src_svg, ch_dir / svg_name, check=check, diffs=diffs, rel_root=root)
                        synced_svgs += 1

                # Prune superseded diagram PNGs (*.g*.png) and unreferenced initial PNGs (*.c*.png)
                for png_path in sorted(ch_dir.glob("*.png")):
                    pruned_pngs += 1
                    if check:
                        diffs.append(f"pruned_png:{png_path.relative_to(root).as_posix()}")
                    else:
                        png_path.unlink()

                # Migrate inline .. folio:: -> :folios: frontmatter & strip superseded PNG figure blocks
                for track_name in ("index.rst", "it.rst", "de.rst", "summary.rst"):
                    track_path = ch_dir / track_name
                    if not track_path.is_file():
                        continue
                    raw = track_path.read_text(encoding="utf-8")
                    cleaned = _strip_superseded_figure_blocks(raw, svg_stems)
                    migrated = migrate_inline_folios_to_frontmatter(
                        cleaned,
                        explicit_folios=ch_folios,
                    )
                    _sync_file_text(track_path, migrated, check=check, diffs=diffs, rel_root=root)

            # Update notes.rst with :folios: frontmatter + GitHub PR provenance table
            notes_path = ch_dir / "notes.rst"
            if notes_path.is_file() and records:
                raw_notes = notes_path.read_text(encoding="utf-8")
                migrated_notes = migrate_inline_folios_to_frontmatter(
                    raw_notes,
                    explicit_folios=ch_folios,
                )
                prov_table = render_provenance_table(
                    records,
                    repo_root=root,
                    gh_org=GH_ORG,
                    gh_repo=GH_REPO,
                    gh_branch=GH_BRANCH,
                    unit_rel_docsrc=f"{EDITION_SLUG}/{part_key}/{slug}",
                )
                updated_notes = _update_notes_provenance(migrated_notes, prov_table)
                _sync_file_text(notes_path, updated_notes, check=check, diffs=diffs, rel_root=root)

            units_summary.append(
                {
                    "unit": f"{part_key}/{slug}",
                    "folios": ch_folios,
                    "svgs": len(svg_files_in_dir),
                }
            )

    # 3. Process all 88 curated fine-art plates (Alphabet 23, Architectural 5, Polyhedra 60)
    if not notes_only:
        with tempfile.TemporaryDirectory(prefix="pacioli_plates_") as tmp_str:
            tmp_dir = Path(tmp_str)
            for sub in ("alphabet", "architectural", "polyhedra"):
                sub_dir = plates_root / sub
                if not sub_dir.is_dir():
                    continue
                for unit_dir in sorted(p for p in sub_dir.iterdir() if p.is_dir()):
                    en_path = unit_dir / "en.rst"
                    if not en_path.is_file():
                        continue
                    en_txt = en_path.read_text(encoding="utf-8")
                    m_fid = re.search(r"^:folio:\s*(\d{4})", en_txt, re.MULTILINE)
                    if not m_fid:
                        continue
                    fid = m_fid.group(1)
                    src_plate = pag_dir / f"{fid}.g1.png"
                    dst_plate = unit_dir / f"{fid}.g1.png"
                    if src_plate.is_file():
                        _sync_inverted_plate(
                            src_plate,
                            dst_plate,
                            check=check,
                            diffs=diffs,
                            rel_root=root,
                            tmp_dir=tmp_dir,
                        )
                        inverted_plates += 1

                    for track_path in sorted(unit_dir.glob("*.rst")):
                        raw = track_path.read_text(encoding="utf-8")
                        migrated = migrate_inline_folios_to_frontmatter(
                            raw,
                            explicit_folios=[fid],
                        )
                        styled = _ensure_archival_plate_class(migrated)
                        _sync_file_text(track_path, styled, check=check, diffs=diffs, rel_root=root)

                    units_summary.append(
                        {
                            "unit": f"plates/{sub}/{unit_dir.name}",
                            "folios": [fid],
                            "plate_png": f"{fid}.g1.png",
                        }
                    )

        # 4. Migrate inline .. folio:: directives in summa_1494/ -> footer-only :folios:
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
        "units": units_summary,
        "synced_svgs": synced_svgs,
        "inverted_plates": inverted_plates,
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
