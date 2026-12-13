:title: Leonardo Model-to-Drawing Compare Lab
:order: 2
:breadcrumb_title: Compare Lab
:excerpt: Interactive Swipe, Onion-Skin, Flip, and calibrated vector-overlay registration comparing exact 3D symbolic polyhedra against Leonardo da Vinci's 1498 Milan watercolors (Ms. l.e. 210) and 1509 Venice woodcuts.
:card_image: _static/leonardo_compare/proof_pilot_12.jpg

.. _compare-index:
.. _study-leonardo-compare:

Leonardo Model-to-Drawing Compare Lab
=====================================

.. rubric:: Interactive Swipe, Onion-Skin, Flip & Vector-Overlay Registration (Ms. l.e. 210 · 1498 & Paganini · 1509)

Compare :person:`GEOMETOR <geometor>`'s exact symbolic 3D polyhedra reconstructions (:mod:`geometor.polyhedra` and :mod:`geometor.pacioli.polyhedra_3d`) directly against :person:`Leonardo da Vinci <leonardo>`'s **1498 Milan presentation drawings** (Bibliothèque de Genève, *Ms. l.e. 210*) and the **1509 Venice woodcuts** (*De Divina Proportione*, Paganini).

Every plate reads its perspective camera pose (``yaw``, ``pitch``, ``roll``, ``camera_dist``, ``shift_x``, ``shift_y``, and hollow ``aperture`` ratio) from canonical ``poses.json``, rendering a 1:1 drawing-registered transparent vector overlay (``overlay_XX.svg``) with toggleable **Front Edges**, **Back Edges**, and **Faces** layers. Switch globally or per card between **Swipe**, **Onion Skin** (``Normal`` / ``Difference`` / ``Multiply``), **Flip** (``Space`` or click), and **Side-by-Side** full-resolution inspection, or switch witnesses between the **1498 Watercolor** and **1509 Woodcut** editions. For free-orbit hanging-cord inspection and 200 mm woodworking cut sheets, open the :doc:`Leonardo & Pacioli 3D Craft Studio <../leonardo_studio/index>`.

.. raw:: html

   <link rel="stylesheet" href="../../_static/css/leonardo_compare_lab.css" />
   <div id="leonardoCompareLab"></div>
   <script src="../../_static/js/leonardo_compare_lab.js"></script>

12-Plate Pilot Calibration & Edge Diagnostic Sheet
--------------------------------------------------

Quantitative pinhole calibration across the twelve flagship pilot plates—the ten Platonic solid/hollow pairs (Tetrahedron ``01–02``, Cube ``07–08``, Octahedron ``15–16``, Icosahedron ``21–22``, Dodecahedron ``27–28``) plus the Solid and Hollow Rhombicuboctahedron (``35–36``)—comparing **Onion-Skin** overlays (left) against **Red-Drawing vs. Cyan-Model** edge alignment diagnostics (right).

.. figure:: /_static/leonardo_compare/proof_pilot_12.jpg
   :alt: Twelve-plate Leonardo da Vinci Ms. l.e. 210 onion-skin and red-drawing vs cyan-model edge diagnostic proof sheet

   Full 12-plate pilot calibration proof sheet showing Onion-Skin overlays (left) and Red-Drawing ink vs. Cyan-Model projected edges (right) across Plates ``01–02``, ``07–08``, ``15–16``, ``21–22``, ``27–28``, and ``35–36``.
