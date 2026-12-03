geometor.pacioli.assemble
=========================

.. py:module:: geometor.pacioli.assemble

.. autoapi-nested-parse::

   Source-first deterministic folio-to-codex assembler for Fra Luca Pacioli.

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
     time with auditable GitHub PR ``Folio Audit Trail & Scholarly Provenance``
     tables pointing to ``resources/de_divina_proportione/folios/<NNNN>.*``.
   - ``frontmatter/`` — standalone edition root pages (``title-it.rst``,
     ``glossary.rst``).



Attributes
----------

.. autoapisummary::

   geometor.pacioli.assemble.EDITION_SLUG
   geometor.pacioli.assemble.COMMENTARY_UNITS
   geometor.pacioli.assemble.PLATE_TRACK_SPECS
   geometor.pacioli.assemble.PROVENANCE_HEADING


Functions
---------

.. autoapisummary::

   geometor.pacioli.assemble.discover_chapter_units
   geometor.pacioli.assemble.discover_plate_units
   geometor.pacioli.assemble.assemble_edition
   geometor.pacioli.assemble.main


Module Contents
---------------

.. py:data:: EDITION_SLUG
   :value: 'de_divina_proportione'


.. py:data:: COMMENTARY_UNITS
   :type:  tuple[str, ...]
   :value: ('intro', 'plates/anmerkungen')


.. py:data:: PLATE_TRACK_SPECS
   :type:  dict[str, tuple[tuple[str, str], ...]]

.. py:data:: PROVENANCE_HEADING
   :value: 'Folio Audit Trail & Scholarly Provenance'


.. py:function:: discover_chapter_units(smap: dict[str, Any]) -> list[tuple[str, list[str]]]

   Return ordered ``(rel_unit, folio_ids)`` pairs for all treatise chapters from ``structure_map.json``.


.. py:function:: discover_plate_units(smap: dict[str, Any]) -> list[tuple[str, str, str]]

   Return ordered ``(rel_unit, category, folio_id)`` tuples for all curated art plates.


.. py:function:: assemble_edition(repo_root: pathlib.Path | str | None = None, *, check: bool = False, notes_only: bool = False) -> dict[str, Any]

   Assemble and verify the Pacioli Book Codices deterministically from source.

   :param repo_root: Repository root directory (defaults to package ancestor).
   :param check: If ``True``, report drift without writing any files.
   :param notes_only: If ``True``, update/verify only chapter ``notes.rst`` provenance tables.

   :returns: Structured summary dictionary consumed by ``publish assemble``.


.. py:function:: main(argv: list[str] | None = None) -> int

   CLI entry point for ``python -m geometor.pacioli.assemble``.


