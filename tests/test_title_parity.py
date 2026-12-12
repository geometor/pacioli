"""Publication-grade title, track-language, and RST structural parity tests for Pacioli codices."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCSRC = REPO_ROOT / "docsrc"
BOOK_DIRS = (
    DOCSRC / "de_divina_proportione",
    DOCSRC / "summa_1494",
)

# Bare chapter/prohemio headers stripped of authentic rubrics
_BARE_CHAPTER_RE = re.compile(
    r"^(?:CAPITOLO|CAPITEL|CHAPTER)\s+[IVXLCDM]+\.?\s*$"
    r"|^(?:PROHEMIO|WIDMUNG|DEDICATION)\s*$",
    re.IGNORECASE,
)

# Forbidden bibliographic or track-language parenthetical suffixes in H1
_BIBLIO_SUFFIX_RE = re.compile(
    r"(?:—|\u2014|-)\s*(?:Italian|Italiano|German|Deutsch|Latin|English)\b"
    r"|\((?:1494|1509|1889|Deutsch|Italian|Italiano|Latin|Folio\s+\d{4}|Plate\s+\d{4}|Winterberg\s+1889|printed\s+[IVXLCDM]+|Duplicate\s+Scan[^)]*)\)"
    r"|\(10\s+NOVEMBRE\s+1494\)",
    re.IGNORECASE,
)

# Obvious English markers that must never appear in Italian, German, or Latin H1s
_ENGLISH_IN_NON_EN_RE = re.compile(
    r"\b(?:Chapter|Appendix|Summary|Notes|Printed|Letter|Plate|Duplicate|Witness|Introduction|Commentary|First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Distinction|Treatise)\b"
)

# Legacy ALL-CAPS prefixes or screaming titles
_LEGACY_CAPS_PREFIX_RE = re.compile(
    r"^(?:AI SUMMARY|TRANSLATION NOTES|CHAPTER\s+[IVXLCDM]+|DEDICATION\s+[—-]|HISTORICAL,|MATHEMATICAL\s+&|CONSERVATION\s+ALGEBRA|GEOMETRIC\s+&|DEDICATIONS,|DEDICATORIE,|ALGORISMUS,|ALGORISMO,|TRACTATUS\s+[A-Z]+|PARTICULARIS\s+DE)\b"
)

# Known OCR defects from 1889 Winterberg scans that must never recur in headings
_OCR_GARBAGE_RE = re.compile(
    r"\b(?:proheraio|extrerai|diametruni|soHdo|longhezzä|corame|coione|jecciarino|Pacioti|unnennbareö|Hieronvmo|Cüp\.)\b"
    r"|<ils\b"
    r"|\bDel\s+IO\.\b"
    r"|\bDel\s+suo\s+II\.\b"
    r"|[A-Za-zÀ-ÿ]-\s+[a-zà-ÿ]"
)

_UNDERLINE_CHARS = set("=-~^\"'`+#*")


def _extract_h1_and_meta(rst_path: Path) -> tuple[str, dict[str, str]]:
    """Return ``(h1_text, frontmatter_meta)`` from an RST document."""
    lines = rst_path.read_text(encoding="utf-8").splitlines()
    meta: dict[str, str] = {}
    for ln in lines[:40]:
        if not ln.strip():
            if meta:
                break
            continue
        m = re.match(r"^:([a-zA-Z0-9_-]+):\s*(.*)$", ln)
        if m:
            meta[m.group(1)] = m.group(2).strip()
        elif meta:
            break

    h1 = ""
    for i in range(len(lines) - 1):
        line = lines[i].strip()
        nxt = lines[i + 1].strip()
        if line and not line.startswith(":") and not line.startswith(".."):
            if nxt and set(nxt) <= {"="} and len(nxt) >= 3:
                h1 = line
                break
    return h1, meta


def _is_all_caps_title(text: str) -> bool:
    """Return True if ``text`` has >= 12 alphabetic chars and is entirely uppercase."""
    letters = [c for c in text if c.isalpha()]
    return len(letters) >= 12 and all(c.isupper() for c in letters)


def _book_rst_files() -> list[Path]:
    files: list[Path] = []
    for book_dir in BOOK_DIRS:
        for p in sorted(book_dir.rglob("*.rst")):
            rel_parts = p.relative_to(book_dir).parts
            if any(part in ("people", "bibliography", "concordance", "sources") for part in rel_parts):
                continue
            files.append(p)
    return files


def test_no_bare_chapter_rubrics_on_it_or_de_tracks() -> None:
    """Every Italian (1509) and German (1889) chapter track must include its authentic rubric."""
    offenders: list[str] = []
    for p in _book_rst_files():
        if p.name not in ("it.rst", "de.rst"):
            continue
        h1, meta = _extract_h1_and_meta(p)
        rel = p.relative_to(DOCSRC).as_posix()
        if not h1 or _BARE_CHAPTER_RE.match(h1):
            offenders.append(f"{rel}: H1={h1!r}")
        title_meta = meta.get("title", "")
        if title_meta and _BARE_CHAPTER_RE.match(title_meta):
            offenders.append(f"{rel}: :title:={title_meta!r}")
    assert offenders == [], offenders[:15]


def test_track_language_purity_on_non_english_tracks() -> None:
    """Italian, German, and Latin tracks must not contain English words or bibliographic suffixes in H1."""
    offenders: list[str] = []
    for p in _book_rst_files():
        if p.name not in ("it.rst", "de.rst", "la.rst", "title-it.rst"):
            continue
        h1, meta = _extract_h1_and_meta(p)
        rel = p.relative_to(DOCSRC).as_posix()
        if _ENGLISH_IN_NON_EN_RE.search(h1):
            offenders.append(f"english_in_h1:{rel}: {h1!r}")
        if _BIBLIO_SUFFIX_RE.search(h1):
            offenders.append(f"biblio_suffix:{rel}: {h1!r}")
        if _OCR_GARBAGE_RE.search(h1):
            offenders.append(f"ocr_defect:{rel}: {h1!r}")
        if _is_all_caps_title(h1):
            offenders.append(f"all_caps:{rel}: {h1!r}")
        bc = meta.get("breadcrumb_title", "")
        if bc and _ENGLISH_IN_NON_EN_RE.search(bc):
            offenders.append(f"english_in_breadcrumb:{rel}: {bc!r}")
    assert offenders == [], offenders[:15]


def test_english_summary_and_notes_titles_are_clean_and_authentic() -> None:
    """English, summary, and notes H1s must have no ALL-CAPS titles, no :math:, and no bibliographic suffixes."""
    offenders: list[str] = []
    for p in _book_rst_files():
        if p.name not in ("index.rst", "en.rst", "summary.rst", "notes.rst"):
            continue
        h1, _ = _extract_h1_and_meta(p)
        rel = p.relative_to(DOCSRC).as_posix()
        if not h1:
            offenders.append(f"missing_h1:{rel}")
            continue
        if _is_all_caps_title(h1):
            offenders.append(f"all_caps:{rel}: {h1!r}")
        if _LEGACY_CAPS_PREFIX_RE.search(h1):
            offenders.append(f"legacy_caps_prefix:{rel}: {h1!r}")
        if ":math:" in h1:
            offenders.append(f"math_in_h1:{rel}: {h1!r}")
        if _BIBLIO_SUFFIX_RE.search(h1):
            offenders.append(f"biblio_suffix:{rel}: {h1!r}")
    assert offenders == [], offenders[:15]


def test_all_docsrc_rst_heading_underlines_match_length() -> None:
    """Every RST heading underline across all of docsrc/ must be at least as long as its heading text."""
    short_underlines: list[str] = []
    for rst in sorted(DOCSRC.rglob("*.rst")):
        lines = rst.read_text(encoding="utf-8").splitlines()
        in_code_block = False
        for i in range(len(lines) - 1):
            line = lines[i]
            nxt = lines[i + 1]
            if line.lstrip().startswith(".. code-block::"):
                in_code_block = True
                continue
            if in_code_block and line and not line.startswith(" "):
                in_code_block = False
            if in_code_block:
                continue
            if (
                line.strip()
                and not line.startswith((" ", "\t", "..", ":", "|", "*", "-", "+"))
                and nxt
                and len(nxt) >= 3
                and len(set(nxt)) == 1
                and nxt[0] in _UNDERLINE_CHARS
                and nxt != "----"
            ):
                if len(nxt) < len(line):
                    rel = rst.relative_to(DOCSRC).as_posix()
                    short_underlines.append(
                        f"{rel}:{i + 1}: underline {len(nxt)} < heading {len(line)} ({line!r})"
                    )
    assert short_underlines == [], short_underlines[:15]
