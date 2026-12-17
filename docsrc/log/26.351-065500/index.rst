:date: 26.351-065500
:author: phi ARCHITECT
:type: log
:categories: graphics, studies, restoration
:tags: leonardo-da-vinci, polyhedra, cycles, colab, ingetrazo, cross-sections, archival-restoration
:featured_image: contrast_and_cross_section_proof.jpg
:excerpt: Release v0.7.0: shadow-free sunlit plaster Da Vinci renders, slender Leonardo-matched cross-sections across 30 re-rendered Pilot stills, IngeTrazo 0.6.5.1 CAD finishes, non-destructive 1498 restoration forensics, and the Form Study Studio.

=============================================================================================
Clean Da Vinci Studio Suite, Contrast & Cross-Section Calibration, and 1498 Restoration Lab
=============================================================================================

Completed a major milestone (``v0.7.0``) coordinating symbolic CAD, remote Cycles GPU rendering on Google Colab, physical lookdev calibration, non-destructive 1498 manuscript conservation, and a unified form-by-form comparison studio across ``geometor/pacioli``.

Highlights
----------

1. All-60 Sunlit Plaster Da Vinci Suite, Pose Fixes & Folio Alignment (``148 / 148``)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- **Reusable Polyhedron Component Library (``scripts/pacioli_components.py``)**: Extracted modular Blender Cycles assemblies (``pacioli_components_pilot12.blend``, ``302 KB``) pairing golden oiled boxwood exterior frames, warm walnut reveals, 3D concentric end-grain miter rings, perpendicular beech vertex biscuits, handmade 1498 rag pasteboard (``cartone``) with subtle paper-edge seams, two turned black amber (*ambre negre*) cord beads, and vermilion silk rigging.
- **Complete Clean Back-Wall Batch (``148 / 148``)**: Rendered all ``60`` Da Vinci portrait, ``60`` axonometric, and ``28`` exploded stills at ``2160×2700`` (``128 spp`` Cycles OptiX) on Colab ``NVIDIA L4`` against a seamless Venetian limestone plaster wall lit from Leonardo's upper-right window direction, pulling a lossless-grade ``WebP-98`` archive (``29.74 MB``, ``missing=0``).
- **Camera Pose & Framing Calibration**: Fixed inverted-elevation camera poses on **Plates 01, 21, 22, 27, and 28** in ``craft_studio.py`` (turning Plate 01's corner vertex forward and raising Plates 21/22/27/28 to look down onto the top apex/pentagon) and added exact folio-position cropping (``--align-framing`` in ``scripts/build_drawing_comparison.py``) so all ``60 / 60`` clean renders sit at the exact `(x, y)` scale and position of the 1498 Milan leaves in ``renders/compare_60/``.
- **IngeTrazo ``0.6.5.1`` & Fabrica Sync**: Upgraded ``ingetrazo_3d/build_ingetrazo_polyhedra.py`` to full IngeTrazo ``0.6.5.1`` ``Material.finish`` / PBR ``render`` channels and native ``Capas 2.0`` hatches (``wood_grain``, ``wood_end``, ``bronze``, ``wood_boards``), regenerating ``pacioli_leonardo_workshop.igz`` with ``300 / 300`` watertight solids.

.. figure:: compare_sheet_pilot12.jpg
   :alt: Pilot 12 Calibrated Side-by-Side Comparison (1498 Ms. l.e. 210 vs. Folio-Aligned Cycles OptiX)

   *Pilot 12 calibrated side-by-side audit (`renders/compare_60/compare_sheet_pilot12.jpg`) after camera pose fixes on Plates 01, 21, 22, 27, and 28 and exact folio-position crop alignment across all 60 plates.*

2. Shadow-Free Wall Calibration & Slender Pilot-30 Cross-Sections
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- **Shadow-Free Distant Limestone Wall & Contrast Calibration**: Eliminated backdrop cast shadows and upper-corner vignetting in ``pacioli_components.py`` and ``render_davinci_clean.py`` by positioning ``Bottega_Back_Wall`` at ``10.5 m`` (``size = 70.0``) with cooler mid-light Venetian limestone plaster (`0.36..0.44`), widening the upper-right Leonardo window key (`490 W`) to ``118°``, and adding a one-sided rear ``Wall_Even_Wash`` (`3200 W` pointing strictly away from the polyhedron) paired with golden oiled boxwood and warm buff rag pasteboard.
- **Slender Leonardo-Matched Joinery & Full Pilot-30 Re-Render**: Extended ``decompose_edge_bars()`` in ``craft_studio.py`` with four verified closed manifold ``section_mode`` profiles (``radial_chevron``, ``orthogonal_chevron``, ``kite_4sided``, and ``flat_back_5sided`` — Euler ``chi = 2``, ``pytest tests/test_craft_studio.py``: ``6/6`` passing) and tuned ``SLENDER_PILOT_PROFILES`` (`ap = 0.825–0.895, sh = 0.92–0.93`). Re-rendered all ``30 / 30`` Pilot stills (``12`` Da Vinci + ``12`` Axonometric + ``6`` Exploded, ``2160×2700``, ``96 spp`` Cycles OptiX) on Colab ``Tesla T4`` (`0` active sessions verified, `0.00 CU/hr`, ``5,102.36 CU`` remaining).

.. figure:: contrast_and_cross_section_proof.jpg
   :alt: Wall/Material Contrast Calibration & Plate 28 Cross-Section Options A/B/C

   *Lookdev and cross-section proof pack (`renders/lookdev_proof/contrast_and_cross_section_proof.jpg`): Row 1 contrasts Plate 35 warm rag pasteboard against cool shadow-free limestone plaster; Row 2 compares slender (`ap=0.880, sh=0.92`) Option A (6-sided orthogonal chevron), Option B (4-sided kite), and Option C (5-sided flat-back); Row 3 shows the exploded Option A miter and beech biscuit macro.*

3. 1498 Archival Restoration Lab & Unified Form Study Studio
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- **Non-Destructive Multi-Layer Forensics (``scripts/build_folio_restoration_lab.py``)**: Kept all primary 1498 Geneva scans untouched and audited parallel Nano Banana conservation passes alongside a 59-folio mold-damage triage (`damage_triage.json`; top damaged: ``p18, p38, p17, p37, p19``).
- **Zone-Locked Patching & ``0.0%`` Ink-Line Preservation Lock**: Replaced full-page drifted edits with an exact ``4:3`` cartouche patch on Plate 28 (`shift=[0.0, 0.0] px`, `qa_passed=True`, ``2.5%`` modified pixels) and enforced a local high-pass pen-line lock (`0.0%` polyhedron ink strokes altered across Plates ``01, 22, 28``).
- **Unified One-Form-at-a-Time Form Study Studio (`scripts/build_pacioli_study_app.py`)**: Compiled ``renders/index.html`` presenting one Platonic/Archimedean form at a time with ``Planus Solidus``, ``Planus Vacuus``, and synchronized ``Pair (Solidus + Vacuus)`` (with ``Swipe Both``), sticky Mount Angel–style controls (``Swipe``, ``Flip``, ``Onion``, ``Side-by-Side``, ``Rest. Diff``), cursor-anchored pan/zoom (`100%–700%`), one-click detail jumps (``Full / Cartouche / Lines / Greek``), extended lookdev/cross-section studies, and full identification of the bottom polytonic Greek rubrics (*Τετράεδρον ἐπίπεδον στερεόν*, *Εἰκοσάεδρον ἐπίπεδον κενόν*, *Δωδεκάεδρον ἐπίπεδον κενόν*).

.. figure:: restoration_audit_sheet.jpg
   :alt: 1498 Folio Archival Restoration 5-Column Forensic Audit Sheet

   *5-column forensic audit across Plates 01, 28, and 22 (`renders/restoration_lab/restoration_audit_sheet.jpg`): Original 1498 Scan, Conserved Pass, Transparent Pixel-Diff Overlay (Cyan = Lifted Stains, Magenta = Restored Ink), Geometry-Locked Hybrid (`0.0%` drawing-line drift), and Folio-Aligned 3D Cycles Reference.*

Next Steps
----------

- Scale slender `orthogonal_chevron` profile calibration and Colab clean re-renders across the remaining Plates 37–60, and extend zone-locked stain conservation across the top-15 damaged folios identified by ``damage_triage.json``.
