:type: notes
:tracks: English: index | Italian: it | German: de | Summary: summary | Notes: notes
:layout: book
:canonical_id: Cap. XIV
:folio: 0027
:folios: 0027
:title: Chapter XIV — Critical Notes
:subtitle: On Its Fifth Marvelous Effect
:breadcrumb_title: Chapter XIV

.. _compendio-cap_14-notes:

Chapter XIV — Critical Notes
============================

.. rubric:: On Its Fifth Marvelous Effect

Historical and Philological Commentary
--------------------------------------

1. **Algebraic Identity Behind the Fifth Effect** (:ref:`Euclid XIII.4 <euclid:xiii.4>`): Since :math:`b(a+b) = a^2` and :math:`b = (a+b) - a`, we have:

   .. math::

      b^2 + (a+b)^2 = b^2 + (a+b)^2 = (a+b)^2 - 2(a+b)b + b^2 + 2(a+b)b = a^2 + 2a^2 = 3a^2

   In :person:`Pacioli's <pacioli>` single-radical notation, multiplying :math:`\sqrt{12500}` by :math:`3` brings :math:`3^2 = 9` inside the radical: :math:`\sqrt{9 \times 12500} = \sqrt{112500}`.

Constantin Winterberg's Commentary (1889 Edition)
-------------------------------------------------

.. rubric:: Note 5 (Cap. XIV): Algebraic Proof of the Fifth Effect (Euclid XIII.4) (:ref:`Sachliche Anmerkungen #5 <plates-anmerkungen-en>`, Cap. XIV, p. 204, l. 14 from top)

In general algebraic form, for the line :math:`bc` divided in :term:`extreme and mean ratio <extrema-et-media-ratio>` at :math:`d` (:math:`cd > bd`):

- **Hypothesis**: :math:`cd^2 = bc \cdot bd`.
- **Claim**: :math:`bd^2 + bc^2 = 3\,cd^2`.
- **Proof**:
  a) From Note 4, :math:`bc^2 = bc \cdot cd + cd^2`.
  b) Expanding :math:`bd^2 = (bc - cd)^2 = bc^2 - 2\,bc \cdot cd + cd^2`.
  Adding (a) and (b) together and substituting :math:`bc^2 - bc \cdot cd = bc(bc - cd) = bc \cdot bd = cd^2` gives:

  .. math::

     bd^2 + bc^2 = 2\,cd^2 + bc(bc - cd) = 2\,cd^2 + bc \cdot bd = 3\,cd^2. \quad \text{Q.E.D.}

.. rubric:: Anmerkung 5 (Cap. XIV, S. 204): Mathematischer Nachweis des fünften Effects (Euklid XIII.4)

In allgemeiner Form unter der früheren Voraussetzung (:math:`cd^2 = bc \cdot bd`):

- **Behauptung**: :math:`bd^2 + bc^2 = 3\,cd^2`.
- **Beweis**:
  a) :math:`bc^2 = bc \cdot cd + cd^2` (nach Anm. 4).
  b) :math:`bd^2 = (bc - cd)^2 = bc^2 - 2\,bc \cdot cd + cd^2`.
  Durch Addition von a) und b) erhält man:

  .. math::

     bd^2 + bc^2 = 2\,cd^2 + bc(bc - cd) = 2\,cd^2 + bc \cdot bd = 3\,cd^2. \quad \text{w. z. b. w.}

Philological and Folio Apparatus
--------------------------------

- **1509 Paganini Witness Folios**: 0027 (f. 6r–f. 6r)
- **Winterberg 1889 Italian Source**: ``winterberg/01_divina_proportione_italian/014_cap_XIV.txt``
- **Winterberg 1889 German Source**: ``winterberg/03_divina_proportione_german/014_cap_XIV.txt``
- **Marginal Woodcut Diagrams**: 0 figure(s) extracted from the 1509 Venice witness.

.. container:: provenance-colophon

   **Archival Provenance:** Folio ``0027`` (p. f. 6r) · `Inspect witness scans & transcriptions on GitHub <https://github.com/geometor/pacioli/tree/main/resources/de_divina_proportione/folios>`_ · `Edit this unit <https://github.com/geometor/pacioli/tree/main/docsrc/de_divina_proportione/compendio/cap_14>`_.
