:date: 26.334-110200
:author: phi ARCHITECT
:type: log
:categories: codex, graphics, release
:tags: pacioli, v0.5.0, auditable-folio-pipeline, art-plates, leonardo-da-vinci

=============================================================================
v0.5.0: Auditable Folio Pipeline, Inverted Leonardo Plates & Full Realignment
=============================================================================

Released ``geometor-pacioli`` **v0.5.0**, modernizing *De Divina Proportione* (1509) and *Summa de Arithmetica* (1494) to the ``publish v0.10.2`` Digital Scriptorium standard.

Highlights
----------

- **Canonical Folio Layer & Deterministic Assembler**: Mapped all 318 Paganini 1509 scans in ``resources/de_divina_proportione/structure_map.json``, synced all 42 calibrated ``.euclid-graphic`` marginal SVGs back into ``paganini_1509/``, and wired ``geometor.pacioli.assemble`` to ``publish assemble`` with ``tests/test_assemble.py`` verification.
- **88 Inverted Renaissance Woodcut Art Plates**: Inverted all 60 :person:`Leonardo da Vinci <leonardo>` polyhedra woodcuts, 23 Roman geometric capitals, and 5 Vitruvian architectural plates white-on-black (``:class: archival-plate``) in ``docsrc/``, promoted Leonardo's skeletal dodecahedron (``0245.g1.png``) as the dark-plate hero card, and pruned all superseded diagram PNGs and orphaned duplicates while keeping original ink-on-paper crops intact in ``resources/``.
- **Footer-Only Source Folios & GitHub Provenance**: Migrated every inline ``.. folio::`` directive across both books into frontmatter ``:folios:`` driving ``nav.book-footer-folios`` (1007/1007 verified) and injected GitHub PR provenance tables into all 92 chapter ``notes.rst`` files.
- **Chapter Realignment & 102 Scholarly Summaries**: Realigned *Compendio* Chapters XXIV and XXXIV–XLVI against the 1509 scans and :person:`Winterberg's <winterberg>` 1889 German edition, authored all 102 missing ``summary.rst`` tracks, migrated ``plates/anmerkungen/`` to folder-per-unit tracks, unified ``bibliography.rst`` and ``people/index.rst``, and achieved zero audit issues, zero advisories, and zero Sphinx warnings.
