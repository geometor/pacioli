# GEOMETOR Pacioli

A system for tracking and analyzing the works of Fra Luca Pacioli.

## Mission

To provide a structured, digital environment for studying the works of Fra Luca Pacioli, integrating text analysis with the geometric and mathematical insights found in his treatises.

## Overview

`geometor.pacioli` combines text processing with a modern terminal user interface (TUI) to facilitate the study of historical texts. It handles the ingestion, parsing, and structured display of these works.


## Key Outcomes
- **Multi-Track Book Codex of *De Divina Proportione* (`docsrc/de_divina_proportione/`)**: Complete multi-language Book Codex edition of *De Divina Proportione* (Winterberg's 1889 *Critical Introduction*, Part I *Compendio* Cap. I–LXXI, Part II *Architectura* Prohemio & Cap. I–XX, and Appendices I–IV including Winterberg's 17 *Sachliche Anmerkungen*) with synchronized **English**, **Italiano (1509)**, **Deutsch (1889)**, **Latin / Greek (1509)**, and **Critical Notes** tracks and scholarly apparatus (`bibliography.rst`, `persons.rst`, `glossary.rst`).
- **1509 Paganini Edition Folios & Source-First Tree (`resources/de_divina_proportione/`)**: Canonical flat `folios/` directory holding all 318 Paganini 1509 scans, `<NNNN>.rst` diplomatic transcriptions, `<NNNN>.notes.rst` logs, `<NNNN>.json` manifests, 482 woodcut graphics (214 illuminated initial caps, 180 marginal geometric diagrams with 42 calibrated `.euclid-graphic` SVGs, and 88 full-page alphabet, architectural, and Leonardo da Vinci polyhedra plates), alongside source-first editorial trees (`en/`, `it/`, `de/`, `la/`, `summaries/`, `notes/`, `frontmatter/`), `structure_map.json`, and `folio_map.json` compiled 100% deterministically into `docsrc/de_divina_proportione/` via `geometor.pacioli.assemble` (`publish assemble`).
- **Multi-Track Book Codex & Symbolic Engine of *Summa* (1494) (`docsrc/summa_1494/`, `resources/summa_1494/`)**: Folio-verified 4-track Book Codex (**English**, **Italiano 1494**, **Summary**, **Notes**) of *Summa de arithmetica, geometria, proportioni et proportionalita* (Venice: Paganino de' Paganini, Nov. 10–20, 1494) across 5 canonical units with 9 interactive `.euclid-graphic` vector SVGs, dedicated apparatus registries (`sources_manifest.json`, `concordance.json`, `persons.json`, `citations.json`, `glossary.json`), exact `SymPy` / `geometor.model` modules, `pytest` unit suite, and CLI demonstrations (`demos/`).
- **Leonardo & Pacioli 3D Craft Studio & `Fabrica + IngeTrazo` CAD (`docsrc/studies/leonardo_studio/`, `ingetrazo_3d/`, `POLYHEDRA_STUDIO.md`)**: Gravity-plumb (`-Z`) hanging-cord wooden reconstructions of 12 pilot solids (*forme materiali* made by Pacioli *de mie proprie mani*, *Compendio Cap. LXX* & *Architectura Cap. VI*), multi-piece joinery (`edge_bars`, beveled `face_boards`, one-per-vertex perpendicular round miter biscuits), Blender 5.3 Cycles Chiaroscuro renders/MP4 loops, interactive Three.js workbench (`leonardo-studio-3d.html`), and `audit_scene_solids`-verified (`300/300` solids, `non_solid_count == 0`) SI-metre `.igz` exports.

## Key Modules
-   `POLYHEDRA_STUDIO.md`: Authoritative continuation playbook for modeling, joinery, `Fabrica + IngeTrazo` `.igz` builds, and Blender Cycles rendering across the 60 polyhedra plates.
-   `polyhedra_3d.py`: Exact `SymPy` / `geometor.polyhedra` 3D constructions and 5-layer SVGs for Leonardo's 60 plates.
-   `overlay_compare.py`: 1:1 perspective pose calibration against Leonardo's 1498 Milan watercolors (*Ms. l.e. 210*) and 1509 Paganini woodcuts (`poses.json`).
-   `craft_studio.py`: Gravity-plumb cord suspension, 2-manifold wooden `edge_bars` / `face_boards`, one-per-vertex perpendicular `_build_vertex_biscuits`, bottom-up `_order_bench_assembly`, Ø 200 mm cut sheets, and `studio_scene.json` / `.obj` / `.stl` exporter.
-   `ingetrazo_3d/build_ingetrazo_polyhedra.py`: Native `phiarchitect.fabrica` + `IngeTrazo` `.igz` CAD builder (`Capas 2.0`, `SCALE_M = 0.10`, `audit_scene_solids == 0`).
-   `scripts/pacioli_components.py`: Reusable Blender 5.x Cycles polyhedra assembly and calibrated boxwood/walnut/rag-pasteboard/amber material library.
-   `scripts/render_renaissance_studio.py`: Blender 5.x Cycles Chiaroscuro renderer (`--camera`, `--joinery`, `--explode`, `--assembly-step`, `--assembly-frames`, `--loop-frames`).
-   `scripts/render_davinci_clean.py`: Shadow-free sunlit plaster clean Da Vinci backdrop renderer (`wall_dist = 10.5 m`, one-sided rear `Wall_Even_Wash`) and `scripts/render_lookdev_proof.py` / `scripts/render_cross_section_study.py` / `scripts/render_bottega_scene.py` lookdev proofs.
-   `scripts/build_drawing_comparison.py`: 1498 Milan folio position crop alignment (`--align-framing`) and 60-plate contact sheets.
-   `scripts/build_folio_restoration_lab.py` & `scripts/build_pacioli_study_app.py`: 59-folio mold triage, geometry-locked (`0.0%` ink drift) restoration forensics, and the One-Form-at-a-Time Form Study Studio (`renders/index.html`).
-   `scripts/colab_dispatch.py`: Google Colab CLI batch packing, push/pull, and resume status dispatcher.
-   `assemble.py`: Source-first deterministic folio-to-codex assembler (`publish assemble`) compiling all 816 files of `docsrc/de_divina_proportione/` from `resources/de_divina_proportione/{structure_map.json,folios,en,it,de,la,summaries,notes,frontmatter}/` and enforcing footer-only `:folios:` provenance across `docsrc/summa_1494/`.
-   `proportions.py`: Exact Boethian five-genus ratio taxonomy, Euclidean six *modi arguendi*, semicircle construction of arithmetic/geometric/harmonic means (`Part I, Dist. VI, fol. 73v`), and Euclid `II.11` extreme-and-mean division of $10$ (`XIII.1`).
-   `tractatus_geometriae.py`: Exact `geometor.model` constructions (`auto_intersect=False`, `@proposition`) for Heron's `(13, 14, 15)` triangle (`Part II, fol. 9v`), *De divisione superficierum*, Cossic quadratic gnomons (`Part I, fols. 145r–146r`), Archimedes's $96$-gon circle bounds (`fol. 31r`), and regular/Archimedean solids inscribed in a sphere (`fols. 68v–70r`).
-   `ledger_conservation.py`: Exact Venetian `l. s. g. p.` money-of-account arithmetic, `Per // A` double-entry ledger conservation ($F^T = -F$), *Cassa* non-negativity, *Bilancio del Libro*, and *Problem of Points* (`fol. 197r`).
-   `svg_woodcut.py`: Exact symbolic generator for the 9 theme-adaptive `.euclid-graphic` SVGs in `docsrc/summa_1494/`.
-   `parser.py`: Core logic for parsing text and extracting structure.
-   `parse_winterberg.py`: Specialized parser for the Winterberg edition.
-   `extraction.py`: Extraction of high-resolution folio pages from PDF editions (`pacioli-extract`).
-   `graphics.py`: Automated detection, background normalization (`clean_image`), calibration, cropping, and indexing of woodcut illustrations (`pacioli-graphics`).
-   `scripts/recalibrate_graphics.py`: Bounding-box recalibrator and false-positive filter for all 482 woodcut graphics across the 318 Paganini folios.
-   `scripts/build_docsrc.py`: Compiler for the multi-language Book Codex (`docsrc/de_divina_proportione/`).
-   `scripts/winterberg_commentary.py`: Bilingual English/German module for Constantin Winterberg's 1889 *Vorwort & Einleitung*, 17 *Sachliche Anmerkungen*, and critical chapter/plate footnotes.
-   `scripts/build_apparatus_registry.py`: Generator for `citations.json`, `persons.json`, `glossary.json`, and `:cite:` / `:person:` / `:term:` role injection.
-   `app.py`: Entry point for the Textual-based TUI.
-   `run_parse.py`: Script for executing parse routines.

-   **Source Code**: https://github.com/geometor/pacioli
-   **Issues**: https://github.com/geometor/pacioli/issues
