:type: summary
:layout: book
:canonical_id: Summa I, Dist. I
:folio: [prelim. fol. 1r–1v]
:folios: [prelim. fol. 1r–1v], [prelim. fols. 2r–3r], Part I fols. 1r–1v, Part I fol. 8r
:title: First Distinction — Summary
:subtitle: Summary
:breadcrumb_title: Distinction I

.. _summa-unit-01-summary:

First Distinction — Summary
===========================

.. rubric:: Bibliographic Architecture, Boethian Division of Quantity, and Figurate and Perfect Numbers

1. Bibliographic & Dedicatory Architecture
------------------------------------------

- **Imprint**: Venice, :person:`Paganino de' Paganini <paganino-de-paganini>`, November 10, 1494 (*Part II* colophon) and November 20, 1494 (*Part I* register), folio (`[8], 224, 76` leaves).
- **Dual Patronage**:
  - *Courtly & Humanist*: :person:`Guidobaldo da Montefeltro <guidobaldo-da-montefeltro>`, Duke of Urbino (`[prelim. fols. 2r–3r]`).
  - *Venetian Patrician & Scientific*: :person:`Marco Sanudo <marco-sanudo>` (`[prelim. fol. 1v]`), whose financial support made the presswork and woodcut marginalia possible.
- **Default Source Convention (`Part I, fol. 1v`)**: Unattributed propositions and algorithms throughout the *Summa* derive from :person:`Leonardo Pisano's <leonardo-pisano>` :cite:`*Liber Abaci* <leonardo-pisano:liber-abaci>` and :cite:`*Practica Geometriae* <leonardo-pisano:practica-geometriae>`.

2. Boethian Division of Quantity & Quadrivium (`fols. 1r–1v`)
-------------------------------------------------------------

.. list-table:: Pacioli's Bifurcation of Quantity (*La quantità è immediata bimembre*)
   :header-rows: 1
   :widths: 22 28 25 25

   * - Genus
     - Mode of Consideration
     - Mathematical Science
     - Primary Ancient Authority
   * - **Discrete** (*Moltitudo*)
     - Absolute (*per sé*)
     - **Arithmetic**
     - :person:`Euclid <euclid>` VII–IX, :person:`Boethius <boethius>`
   * - **Discrete** (*Moltitudo*)
     - Relative (*ad altro*)
     - **Music** (:term:`proportione <proportione>`)
     - :person:`Boethius <boethius>`, :person:`Prosdocimo <prosdocimo-de-beldomandi>`
   * - **Continuous** (*Magnitudo*)
     - Immobile (*immobile*)
     - **Geometry** ( & Perspective)
     - :person:`Euclid <euclid>` I–VI, XI–XIII, :person:`Piero <piero-della-francesca>`
   * - **Continuous** (*Magnitudo*)
     - Mobile (*mobile celeste*)
     - **Astronomy** (*Astrologia*)
     - :person:`Ptolemy <ptolemy>`, :person:`Sacrobosco <sacrobosco>`

3. Figurate & Perfect Number Identities (`fols. 6r–18v`)
--------------------------------------------------------

- **Polygonal Numbers**: For :math:`s`-gonal numbers of side rank :math:`k \ge 1`,

  .. math::

     P(s, k) = \frac{(s - 2)k^2 - (s - 4)k}{2}, \qquad T_k = P(3, k) = \frac{k(k+1)}{2}

- **Euclid's Even Perfect Number Formula** (:just:`IX.36`, `fol. 8r`):

  .. math::

     M_p = 2^p - 1 \text{ prime} \implies P_p = 2^{p-1}(2^p - 1) \text{ satisfies } \sigma(P_p) = 2 P_p

  For :math:`p \in \{2, 3, 5, 7, 13\}`, this yields :math:`6`, :math:`28`, :math:`496`, :math:`8128`, and :math:`33{,}550{,}336` (:math:`p = 9` and :math:`p = 11` fail because :math:`2^9 - 1 = 511 = 7 \cdot 73` and :math:`2^{11} - 1 = 2047 = 23 \cdot 89` are composite).
