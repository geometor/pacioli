:order: 23
:nav_title: 3D Studio

.. _studio-index:

Leonardo Renaissance 3D & Craft Studio
======================================

.. rubric:: Hanging-String Gravity Suspension, Interactive Three.js Workshop & SymPy Fabrication Cut Sheets (Ø 200 mm Tabletop Scale)

Inspect all **twelve pilot Leonardo polyhedra** suspended by braided vermilion silk cord and burnished brass eyelets along their true vertical gravity plumb axis (:math:`-Z`), paired with exact SymPy woodworking cut sheets and watertight 200 mm STL/OBJ downloads.

.. raw:: html

   <p style="margin:1rem 0;">
     <a href="../leonardo-studio-3d.html" style="display:inline-flex;align-items:center;gap:8px;padding:9px 16px;border-radius:8px;background:rgba(234,179,8,0.18);border:1px solid #eab308;color:#fef08a;text-decoration:none;font-weight:700;">&#9670; Launch Full-Screen Leonardo 3D &amp; Craft Studio</a>
   </p>
   <div style="margin:1.25rem 0;border-radius:12px;overflow:hidden;border:1px solid rgba(212,175,112,0.34);background:#100d0b;box-shadow:0 16px 40px rgba(0,0,0,0.4);">
     <iframe src="../leonardo-studio-3d.html?plate=28" title="Leonardo Renaissance 3D &amp; Craft Studio" style="width:100%;height:680px;border:0;display:block;" loading="lazy"></iframe>
   </div>

Direct Studio Launch by Polyhedron
----------------------------------

Open any of the twelve calibrated **1498 Milan (*Ms. l.e. 210*)** solid/hollow pairs directly in the interactive Three.js workshop:

.. list-table::
   :header-rows: 1
   :widths: 24 18 18 20 20

   * - Polyhedron Family
     - Solidum (Solid)
     - Vacuum (Hollow)
     - Hanging Anchor
     - 1498 Folio Witness
   * - **Tetrahedron**
     - `Plate I (01) <../leonardo-studio-3d.html?plate=1>`_
     - `Plate II (02) <../leonardo-studio-3d.html?plate=2>`_
     - Upper apex vertex (``+Z``)
     - :doc:`Plate I <../de_divina_proportione/plates/polyhedra/plate_01/en>` · :doc:`Plate II <../de_divina_proportione/plates/polyhedra/plate_02/en>`
   * - **Cube (Hexahedron)**
     - `Plate VII (07) <../leonardo-studio-3d.html?plate=7>`_
     - `Plate VIII (08) <../leonardo-studio-3d.html?plate=8>`_
     - Top square center + crossbar
     - :doc:`Plate VII <../de_divina_proportione/plates/polyhedra/plate_07/en>` · :doc:`Plate VIII <../de_divina_proportione/plates/polyhedra/plate_08/en>`
   * - **Octahedron**
     - `Plate XV (15) <../leonardo-studio-3d.html?plate=15>`_
     - `Plate XVI (16) <../leonardo-studio-3d.html?plate=16>`_
     - Top triangle center + crossbar
     - :doc:`Plate XV <../de_divina_proportione/plates/polyhedra/plate_15/en>` · :doc:`Plate XVI <../de_divina_proportione/plates/polyhedra/plate_16/en>`
   * - **Icosahedron**
     - `Plate XXI (21) <../leonardo-studio-3d.html?plate=21>`_
     - `Plate XXII (22) <../leonardo-studio-3d.html?plate=22>`_
     - Upper 5-valent vertex (``+Z``)
     - :doc:`Plate XXI <../de_divina_proportione/plates/polyhedra/plate_21/en>` · :doc:`Plate XXII <../de_divina_proportione/plates/polyhedra/plate_22/en>`
   * - **Dodecahedron**
     - `Plate XXVII (27) <../leonardo-studio-3d.html?plate=27>`_
     - `Plate XXVIII (28) <../leonardo-studio-3d.html?plate=28>`_
     - Top pentagon center + crossbar
     - :doc:`Plate XXVII <../de_divina_proportione/plates/polyhedra/plate_27/en>` · :doc:`Plate XXVIII <../de_divina_proportione/plates/polyhedra/plate_28/en>`
   * - **Rhombicuboctahedron**
     - `Plate XXXV (35) <../leonardo-studio-3d.html?plate=35>`_
     - `Plate XXXVI (36) <../leonardo-studio-3d.html?plate=36>`_
     - Top square center + crossbar
     - :doc:`Plate XXXV <../de_divina_proportione/plates/polyhedra/plate_35/en>` · :doc:`Plate XXXVI <../de_divina_proportione/plates/polyhedra/plate_36/en>`

Exact SymPy Fabrication Cut Sheet (Ø 200 mm Tabletop Scale)
-----------------------------------------------------------

All cut-sheet values are derived symbolically in :mod:`geometor.pacioli.craft_studio` at :math:`D_{\text{circ}} = 200\text{ mm}` (:math:`R_{\text{circ}} = 100\text{ mm}`), using Leonardo's calibrated ``aperture`` ratios from ``poses.json`` and radial shell factor ``shell = 4/5``:

.. list-table::
   :header-rows: 1
   :widths: 18 14 14 12 12 15 15

   * - Solid (Faces / Edges)
     - Dihedral :math:`\theta` (Exact)
     - Dihedral :math:`\theta` / Bevel :math:`\theta/2`
     - Outer Edge (mm)
     - Face Miter (mm / deg)
     - Frame Strut Width (mm)
     - Radial Wall (mm)
   * - **Tetrahedron** (4F / 6E)
     - :math:`\arccos\!\left(\tfrac{1}{3}\right)`
     - ``70.53°`` / ``35.26°``
     - ``163.30``
     - ``30.00°`` (3-gon)
     - ``8.55`` (ap ``0.8186``)
     - ``6.67``
   * - **Cube** (6F / 12E)
     - :math:`\tfrac{\pi}{2}`
     - ``90.00°`` / ``45.00°``
     - ``115.47``
     - ``45.00°`` (4-gon)
     - ``8.08`` (ap ``0.8600``)
     - ``11.55``
   * - **Octahedron** (8F / 12E)
     - :math:`\arccos\!\left(-\tfrac{1}{3}\right)`
     - ``109.47°`` / ``54.74°``
     - ``141.42``
     - ``30.00°`` (3-gon)
     - ``8.67`` (ap ``0.7876``)
     - ``11.55``
   * - **Icosahedron** (20F / 30E)
     - :math:`\arccos\!\left(-\tfrac{\sqrt{5}}{3}\right)`
     - ``138.19°`` / ``69.09°``
     - ``105.15``
     - ``30.00°`` (3-gon)
     - ``8.16`` (ap ``0.7311``)
     - ``15.89``
   * - **Dodecahedron** (12F / 30E)
     - :math:`\arccos\!\left(-\tfrac{\sqrt{5}}{5}\right)`
     - ``116.57°`` / ``58.28°``
     - ``71.36``
     - ``54.00°`` (5-gon)
     - ``10.53`` (ap ``0.7855``)
     - ``15.89``
   * - **Rhombicuboctahedron** (26F / 48E)
     - :math:`\tfrac{3\pi}{4}` (4–4) · :math:`\arccos\!\left(-\tfrac{\sqrt{6}}{3}\right)` (3–4)
     - ``135.00°`` / ``67.50°`` (4–4) · ``144.74°`` / ``72.37°`` (3–4)
     - ``71.48``
     - ``45.00°`` (4-gon) · ``30.00°`` (3-gon)
     - ``10.30`` (4-gon) · ``5.95`` (3-gon) (ap ``0.7118``)
     - ``17.26`` (4-gon) · ``18.22`` (3-gon)

Blender 5.x Chiaroscuro Cycles Studio
--------------------------------------

Photorealistic studio renders of the suspended boxwood, aged walnut, alabaster, and burnished brass models are produced by ``scripts/render_renaissance_studio.py`` reading ``docsrc/_static/leonardo_studio/studio_scene.json``:

.. code-block:: bash

   blender --background --python scripts/render_renaissance_studio.py -- \
     --plates 02,08,22,28,36 --camera leonardo --samples 128

See also the :doc:`Leonardo Compare Lab <../compare/index>` for 1:1 drawing-overlay registration across all 60 plates.
