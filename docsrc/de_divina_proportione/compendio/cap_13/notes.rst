:type: notes
:tracks: English: index | Italian: it | German: de | Summary: summary | Notes: notes
:layout: book
:canonical_id: Cap. XIII
:folio: 0027
:folios: 0027

.. _compendio-cap_13-notes:

CHAPTER XIII — Critical Commentary & Notes
==========================================

.. rubric:: On Its Fourth Ineffable Effect

Historical and Philological Commentary
--------------------------------------

1. **Campanus XIII.4 vs. Heiberg** :ref:`Euclid XIII.5 <euclid:xiii.5>` **(Ordering Inversion in Book XIII)**: In :person:`Campanus of Novara <campanus>`'s Latin edition of *Elements* :ref:`Book XIII <euclid:book-xiii>`, Heiberg's Propositions :ref:`XIII.4 <euclid:xiii.4>` and :ref:`XIII.5 <euclid:xiii.5>` are transposed! Specifically:

   - :cite:`**Campanus XIII.4** <campanus:euclid:XIII.4>` (= Heiberg :cite:`Euclid XIII.5 <euclid:elements:XIII.5>`): If a straight line :math:`AB` is cut in :term:`extreme and mean ratio <extrema-et-media-ratio>` at :math:`C` (with greater segment :math:`AC`), and :math:`AD = AC` is added to :math:`AB`, then the whole :math:`BD = AB + AC` is cut in :term:`extreme and mean ratio <extrema-et-media-ratio>` at :math:`A`, with greater segment :math:`AB`.
   - :cite:`**Campanus XIII.5** <campanus:euclid:XIII.5>` (= Heiberg :cite:`Euclid XIII.4 <euclid:elements:XIII.4>`): If a straight line :math:`AB` is cut in :term:`extreme and mean ratio <extrema-et-media-ratio>`, the sum of the squares on the whole :math:`AB` and the lesser segment :math:`BC` is triple the square on the greater segment :math:`AC`.

   :person:`Pacioli <pacioli>` follows :person:`Campanus <campanus>`'s numbering strictly in Chapters XIII and XIV: Chapter XIII gives Heiberg :cite:`Euclid XIII.5 <euclid:elements:XIII.5>` (citing :cite:`*la quarta del terzodecimo* <euclid:elements:XIII.4>`), and Chapter XIV gives Heiberg :cite:`Euclid XIII.4 <euclid:elements:XIII.4>` (citing *la quinta del 13.*).

2. **Difference of Squares Identity**: Notice how cleanly the product of the conjugate binomial and :term:`apotome <residuo>` evaluates: :math:`(\sqrt{125} - 5)(\sqrt{125} + 5) = 125 - 25 = 100 = 10^2`.

Constantin Winterberg's Commentary (1889 Edition)
-------------------------------------------------

.. rubric:: Note 4 (Cap. XIII): Algebraic Proof of the Fourth Effect (Euclid XIII.5) (:ref:`Sachliche Anmerkungen #4 <plates-anmerkungen-en>`, Cap. XIII, p. 203, l. 7 from bottom)

In algebraic form, let the segment :math:`bc` be divided in :term:`extreme and mean ratio <extrema-et-media-ratio>` at :math:`d` (:math:`cd > bd`), and let :math:`ac = cd` be adjoined to form the whole line :math:`ad = ac + bc`:

- **Hypothesis**: :math:`cd^2 = bc \cdot bd` and :math:`ac = cd`.
- **Claim**: :math:`bc^2 = ad \cdot cd = ad \cdot ac`.
- **Proof**: By hypothesis, :math:`cd^2 = bc(bc - cd) = bc^2 - bc \cdot cd`, whence

  .. math::

     bc^2 = cd^2 + bc \cdot cd = cd(cd + bc) = cd(ac + bc) = ad \cdot cd. \quad \text{Q.E.D.}

.. rubric:: Anmerkung 4 (Cap. XIII, S. 203): Mathematischer Nachweis des vierten Effects (Euklid XIII.5)

In mathematischer Form (wenn :math:`bc` in :math:`d` stetig getheilt und :math:`ac = cd` angesetzt wird):

- **Voraussetzung**: :math:`cd^2 = bc \cdot bd` und :math:`ac = cd`.
- **Behauptung**: :math:`bc^2 = ad \cdot cd`.
- **Beweis**: Nach Voraussetzung ist :math:`cd^2 = bc(bc - cd)`, folglich:

  .. math::

     ad \cdot cd = (ac + bc)\,cd = cd^2 + bc \cdot cd = bc^2. \quad \text{w. z. b. w.}

Philological and Folio Apparatus
--------------------------------

- **1509 Paganini Witness Folios**: 0027 (f. 6r–f. 6r)
- **Winterberg 1889 Italian Source**: ``winterberg/01_divina_proportione_italian/013_cap_XIII.txt``
- **Winterberg 1889 German Source**: ``winterberg/03_divina_proportione_german/013_cap_XIII.txt``
- **Marginal Woodcut Diagrams**: 0 figure(s) extracted from the 1509 Venice witness.

Folio Audit Trail & Scholarly Provenance
----------------------------------------

Every paragraph and figure in this section is compiled directly from visually vetted per-folio transcriptions. Scholars can inspect the original 300-DPI scan, diplomatic transcription, and philological decision log for each folio below, or propose refinements directly via a GitHub Pull Request:

.. list-table:: Primary-Source Folio Traceability
   :header-rows: 1
   :widths: 14 14 14 58

   * - Folio
     - Printed Page
     - Signature
     - Source Witness & Decision Log (GitHub)
   * - ``0027``
     - f. 6r
     - —
     - `Scan (.png) <https://raw.githubusercontent.com/geometor/pacioli/main/resources/de_divina_proportione/paganini_1509/0027.png>`_ · `Transcription (.rst) <https://github.com/geometor/pacioli/blob/main/resources/de_divina_proportione/paganini_1509/0027.rst>`_ · `Folio Notes (.notes.rst) <https://github.com/geometor/pacioli/blob/main/resources/de_divina_proportione/paganini_1509/0027.notes.rst>`_ · `Graphics (.json) <https://github.com/geometor/pacioli/blob/main/resources/de_divina_proportione/paganini_1509/0027.json>`_

* **Contribute or Audit on GitHub**: Browse or edit this unit's files at `de_divina_proportione/compendio/cap_13 <https://github.com/geometor/pacioli/blob/main/docsrc/de_divina_proportione/compendio/cap_13>`_.
