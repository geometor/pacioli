geometor.pacioli.assemble
=========================

.. py:module:: geometor.pacioli.assemble

.. autoapi-nested-parse::

   Deterministic folio-to-codex assembler for Fra Luca Pacioli's *De Divina Proportione* (1509).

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



Attributes
----------

.. autoapisummary::

   geometor.pacioli.assemble.EDITION_SLUG
   geometor.pacioli.assemble.GH_ORG
   geometor.pacioli.assemble.GH_REPO
   geometor.pacioli.assemble.GH_BRANCH


Functions
---------

.. autoapisummary::

   geometor.pacioli.assemble.assemble_edition
   geometor.pacioli.assemble.main


Module Contents
---------------

.. py:data:: EDITION_SLUG
   :value: 'de_divina_proportione'


.. py:data:: GH_ORG
   :value: 'geometor'


.. py:data:: GH_REPO
   :value: 'pacioli'


.. py:data:: GH_BRANCH
   :value: 'main'


.. py:function:: assemble_edition(repo_root: pathlib.Path | str | None = None, *, check: bool = False, notes_only: bool = False) -> dict[str, Any]

   Assemble and verify the Pacioli Book Codices deterministically.

   :param repo_root: Repository root directory (defaults to package ancestor).
   :param check: If ``True``, report drift without writing any files.
   :param notes_only: If ``True``, update/verify only chapter ``notes.rst`` provenance tables.

   :returns: Structured summary dictionary consumed by ``publish assemble``.


.. py:function:: main(argv: list[str] | None = None) -> int

   CLI entry point for ``python -m geometor.pacioli.assemble``.


