0.6.0 (2026-12-12)
------------------

- **Apparatus & Concordance v2 Separation Across Two Codices**: Upgraded ``resources/`` registries to ``geometor.concordance.v2`` with strict authorial Bibliography vs. contemporary/subsequent Concordance separation across both *De Divina Proportione* (1509) and *Summa de Arithmetica* (1494), assembled independent per-book Back Matter registers and top-level website union rollups, achieved 100% ``:person:`` / ``:cite:`` accountability (``0`` issues on ``publish audit-book --strict``), and stamped commit-verified provenance across EPUB 3 and Print PDF releases.

0.5.5 (2026-12-08)
------------------

- **fixed**: Scrubbed plate and alphabet caption folio leaks across EN/IT/DE resource tracks and purged stale HTML outputs; verified zero-diff ``publish assemble --check`` on *De Divina Proportione* and clean Sphinx HTML.

0.5.4 (2026-12-06)
------------------

- **Publication-Grade Title & Track-Language Parity**: Restored all 94 authentic 1509 Paganino de' Paganini Italian chapter rubrics across *De Divina Proportione* (*Compendio* Caps. I–LXXI, *Trattato dell'Architettura* Caps. I–XX, and *Plates*) on ``it.rst`` (eliminating bare stripped ``CAPITOLO I``–``LXXI`` headings), aligned Winterberg 1889 German rubrics on ``de.rst``, paired every chapter with faithful direct English translations on ``index.rst``, and remediated ALL-CAPS digest headings across *Summa de Arithmetica* (1494) into clean Venetian Italian and English Title Case while keeping rich topic descriptions in ``:excerpt:`` cards, ``summary.rst``, and ``notes.rst``.
- **Provenance Colophon & Hygiene**: Upgraded ``src/geometor/pacioli/assemble.py`` to emit compact ``.. container:: provenance-colophon`` blocks via ``render_provenance_colophon``, preserved clean ``docsrc/sources/`` without ``_stats.rst.inc``, and added ``tests/test_title_parity.py`` (4 regression tests).
- **Verification**: Passed ``publish assemble --check`` (``diffs=[]``, 182 units), ``publish audit-book --strict`` (``0`` errors/warnings), ``publish folio-links`` (1007/1007 badges resolved), ``pytest`` (26 passed), ``ruff`` (``0`` issues), title-parity validation (``0`` issues), and ``publish build --clean`` (``0`` warnings).

0.5.3 (2026-12-03)
------------------

- **Canonical Flat ``folios/`` & Source-First Assembly Architecture**:
  - Normalized ``resources/de_divina_proportione/paganini_1509/`` into the canonical flat ``resources/de_divina_proportione/folios/`` directory (removing the legacy ``volume_I`` symlink) so ``publish folio`` discovers all 318 Paganini 1509 scans, transcriptions, notes, graphics manifests, calibrated SVGs, and art plates cleanly.
  - Populated ``resources/de_divina_proportione/folio_map.json`` with all 318 canonical ``folios/<NNNN>.png`` raw GitHub URLs (preserving the 4 Winterberg 1889 commentary loci) and updated ``structure_map.json`` (``scan_dir: "folios"``) and ``resources/folio_reviews.json``.
  - Migrated all 679 non-folio editorial tracks from ``docsrc/de_divina_proportione/`` into canonical source-first trees under ``resources/de_divina_proportione/{en,it,de,la,summaries,notes,frontmatter}/`` (with clean ``notes/`` prose stripped of generated provenance tables).
  - Upgraded ``src/geometor/pacioli/assemble.py`` to deterministically compile 100% of the 816 files in ``docsrc/de_divina_proportione/`` strictly from ``resources/de_divina_proportione/`` (all 7 ``.. collection::`` containers, 42 calibrated SVGs, 88 white-on-black inverted Renaissance woodcut plates, and 92 chapter GitHub PR provenance tables pointing to ``resources/de_divina_proportione/folios/<NNNN>.*``) and added full cold-rebuild byte-for-byte parity tests in ``tests/test_assemble.py``.

0.5.2 (2026-12-01)
------------------

- **Declarative Collection Container Assembly**: Wired all 7 Book Codex ``.. collection::`` container pages into ``structure_map.json["collections"]`` so ``publish assemble`` deterministically builds every book/chapter container and live ``docsrc/sources/_stats.rst.inc`` coverage stats from source (0 diffs under ``--check``).

0.5.1 (2026-12-01)
------------------

- **changed**: Refine Book Codex collection navigation (removing contrived manual TOCs while preserving authentic historical printed tables of contents), enrich collection cards with curated plain-text ``:excerpt:`` descriptions and representative ``:card_image:`` graphics, and wire Euclid references to canonical ``geometor/euclid`` InterSphinx records via ``publish v0.11.0``.

0.5.0 (2026-11-30)
------------------

- **Auditable Folio Pipeline & Deterministic Assembler** (``geometor.pacioli.assemble``):
  - Added canonical ``resources/de_divina_proportione/structure_map.json`` and ``resources/folio_reviews.json`` classifying all 318 scans of the 1509 Paganino de' Paganini witness (168 content folios, 52 bound-with *Libellus* folios, 98 blank flyleaves/versos).
  - Synced all 42 calibrated ``.euclid-graphic`` marginal diagram SVGs into ``resources/de_divina_proportione/paganini_1509/`` and wired ``src/geometor/pacioli/assemble.py`` and ``tests/test_assemble.py`` to ``publish assemble``.
- **Curated Inverted Art Plates & Hero Card**:
  - Inverted all 88 full-page Renaissance woodcut art plates (23 Roman geometric alphabet plates, 5 architectural plates, and Leonardo da Vinci's 60 polyhedra plates) white-on-black in ``docsrc/`` with ``:class: archival-plate`` while preserving 100% of original ink-on-paper crops untouched in ``resources/``.
  - Upgraded the *De Divina Proportione* hero card to Leonardo da Vinci's inverted skeletal dodecahedron (``0245.g1.png``, ``:media_style: dark-plate``).
  - Pruned 42 superseded marginal diagram PNGs, unreferenced drop-cap PNGs, and 88 orphaned root plate duplicates from ``docsrc/``.
- **Footer-Only Source Folio Links & GitHub PR Provenance Tables**:
  - Migrated all inline ``.. folio::`` directives across *De Divina Proportione* and *Summa de Arithmetica* into ``:folios:`` frontmatter driving the bottom navigation bar (``nav.book-footer-folios``) with zero inline or top-bar folio pills (1007/1007 resolved).
  - Injected GitHub PR ``Folio Audit Trail & Scholarly Provenance`` tables into all 92 chapter ``notes.rst`` files.
- **Complete Chapter Realignment, Summaries & Apparatus Unification**:
  - Realigned English translations, Winterberg footnotes, and critical commentary for *Compendio* Chapters XXIV and XXXIV–XLVI directly against the 1509 Paganini scans and Winterberg 1889 German text, and repaired OCR/truncation defects in Chapters VII, VIII, XI, XXIII, XLIV, LIX, and *Architectura* XII.
  - Authored all 102 missing ``summary.rst`` tracks across *De Divina Proportione*, *Summa de Arithmetica*, and all chapters/sections, migrated ``plates/anmerkungen_{en,de}.rst`` to folder-per-unit ``plates/anmerkungen/{index,de,summary}.rst``, unified root ``bibliography.rst`` and ``people/index.rst``, and achieved 0 issues / 0 advisories on ``publish audit-book --strict`` and 0 Sphinx warnings.

0.4.4 (2026-11-15)
------------------

- Restructured the Table of Contents and part overviews across *De Divina Proportione* (``docsrc/de_divina_proportione/{index,compendio/index,architectura/index,plates/index}.rst``) and *Summa de Arithmetica* (``docsrc/summa_1494/index.rst``) into clean hierarchical outlines (``.. container:: toc-outline``), resolving collapsed nested sub-lists, inline floating ``:just:`` badge fragmentation, and duplicate visible ``.. toctree::`` lists while preserving ``Prev`` / ``Next`` book navigation.

0.4.3 (2026-11-14)
------------------

- Standardized top-level ``About`` page (``docsrc/about/index.rst`` promoted to top header ``:order: 10``) with the three-pillar GEOMETOR semantic-extraction mission and archival provenance; retired ``docsrc/mission/`` stubs cleanly into Home and ``About``.

0.4.2 (2026-11-14)
------------------

- Standardized Book Title Page, top-level header navigation (``Book``, ``People``, ``Bibliography``, ``Usage``), Reader's Guide (``docsrc/usage/``), featured Author and Translator profiles in People, and English structural terminology.

0.4.1 (2026-11-13)
------------------

*   Added track-aware primary-source folio map (``resources/summa_1494/folio_map.json``) resolving 517/517 folio directives and 400/400 header badges across *De Divina Proportione* (1509) and *Summa de Arithmetica* (1494).

0.4.0 (2026-11-12)
------------------

*   Added the **Summa de Arithmetica, Geometria, Proportioni et Proportionalita (Venice, 1494)** Book Codex (``docsrc/summa_1494/``) alongside *De Divina Proportione* (1509):

    *   Visually verified 32 folios of the November 10–20, 1494 Paganino de' Paganini *editio princeps* across 5 canonical units with 4 synchronized companion tracks (**English**, **Italiano 1494**, **Summary**, and **Notes**) and dedicated apparatus registries (``resources/summa_1494/{sources_manifest,concordance,persons,citations,glossary}.json``).
    *   Generated 9 interactive ``.euclid-graphic`` vector SVGs (``svg_woodcut.py``) wired to ``:g:``, ``:eq:``, and ``:just:`` roles across polygonal/perfect numbers, Cossic quadratic gnomons, Euclid Book X binomials/apotomes, semicircle three means, golden division of ``10``, Venetian *Quaderno* conservation, Heron's ``(13, 14, 15)`` triangle, *De divisione superficierum*, and inscribed polyhedra in the sphere of diameter ``6``.
    *   Added exact ``SymPy`` and ``geometor.model`` symbolic modules (``proportions.py``, ``tractatus_geometriae.py``, ``ledger_conservation.py``, ``svg_woodcut.py``), comprehensive ``pytest`` unit tests (``tests/``), and runnable CLI demonstrations (``demos/summa_*.py``).

0.3.2 (2026-10-29)
------------------

*   Enabled intersphinx cross-referencing to ``geometor/euclid`` across all Euclid proposition, definition, postulate, and common-notion citations (``:just:`` and ``:ref:``):
    *   Added ``resources/de_divina_proportione/enunciations.json`` combining all 642 Euclid Books I–XIII enunciations with Campanus/Hypsicles Books XIV and XV propositions (``XIV.1``–``XIV.10``, ``XV.1``–``XV.12``) for rich hover tooltips.
    *   Expanded rubric-style ``.. assertion::`` step headings in ``scripts/build_docsrc.py`` so inline ``:just:`` roles render as individual interactive intersphinx links to ``https://geometor.github.io/euclid/``.

0.3.1 (2026-10-29)
------------------

*   Integrated Constantin Winterberg's 1889 critical commentary (*Quellenschriften für Kunstgeschichte*, Vienna, 1889) across the Book Codex:
    *   Added Winterberg's *Vorwort & Einleitung* (Preface and Historical-Mathematical Introduction, pp. III–V, 1–15) in synchronized **English** and **Deutsch (1889)** companion tracks (`docsrc/de_divina_proportione/intro/intro_en.rst`, `intro_de.rst`).
    *   Added **Appendix IV: Winterberg's Substantive Mathematical Notes (*Sachliche Anmerkungen* 1–17, pp. 338–352)** (`docsrc/de_divina_proportione/plates/anmerkungen_en.rst`, `anmerkungen_de.rst`), including restored algebraic proofs of the Thirteen Effects, the refutation of Pacioli's Chapter XLVI claim on inscribing the octahedron in the icosahedron, and the polar-reciprocity treatise classifying all 21 mutual inscriptions of the five Platonic solids.
    *   Injected Winterberg's 17 *Sachliche Anmerkungen* and philological chapter footnotes directly into the corresponding `_notes.rst` tracks across Part I (*Compendio*) and Part II (*Architectura*), plus Alphabet plate footnotes on Letters **H**, **N**, and **S**.

0.3.0 (2026-10-29)
------------------

*   Restructured ``docsrc/de_divina_proportione/`` as a ``photon_platform.publish`` Book Codex (``:layout: book``) with synchronized companion language tracks (**English**, **Italiano 1509**, **Deutsch 1889**, **Latin / Greek 1509**, and **Critical Notes**) and track-preserving ``Prev`` / ``Next`` navigation.
*   Built scholarly apparatus registries and RST index pages (``bibliography.rst`` with 113 cited loci, ``persons.rst`` with 98 historical persons, and ``glossary.rst`` with 160 technical terms) with interactive ``:cite:``, ``:person:``, ``:term:``, ``:just:``, and ``:g:`` cross-references across all 318 folios and chapters.
*   Upgraded ``clean_image()`` in ``geometor.pacioli.graphics`` to normalize aged paper and gutter shadows into pure neutral white while preserving woodcut ink and red rubrication on Folios ``0005`` and ``0311``.
*   Recalibrated all 482 woodcut graphics across the 1509 Paganini edition (214 illuminated initial caps, 180 marginal geometric diagrams, and 88 full-page alphabet, architectural, and Leonardo polyhedra plates), removing 28 false-positive detections and mapping initials and diagrams to their exact chapters.

0.2.0 (2026-10-16)
------------------

*   Added high-resolution folio extraction for the 1509 Paganini edition of *De Divina Proportione* (`pacioli-extract`).
*   Implemented automated woodcut diagram and polyhedron detection, bounding-box calibration, and image cropping via OpenCV (`pacioli-graphics`).
*   Extracted all 202 folios and 374 graphics with structured JSON manifests (`<folio>.json` and centralized `graphics_index.json`).
*   Removed legacy inverted graphics in favor of standardized light-mode digital assets.
*   Added CLI commands `pacioli-extract` and `pacioli-graphics`.

0.1.0 (2025-12-10)
------------------

*   Synthesized English translations of *De Divina Proportione* (Book I) Chapters I-LXXI.
*   Implemented `winterberg-parser` to process the 1896 Winterberg bilingual edition.
*   Established file structure for parsed chapters (Italian, German, English).
*   Added `winterberg_en/divina_en_2` directory for synthesized "Euclid-like" translations.
*   Added `PacioliParser` class for text extraction and cleaning.

0.0.2 (2025-??-??)
------------------
*   Initial project setup.
