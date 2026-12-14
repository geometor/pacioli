:title: Leonardo & Pacioli 3D Craft Studio
:order: 1
:breadcrumb_title: 3D Craft Studio
:excerpt: Hand-crafted multi-piece wooden joinery (edge bars, beveled face rings, one-per-vertex perpendicular round miter biscuits), hanging-cord gravity suspension, interactive Three.js exploded workshop, native Fabrica + IngeTrazo .IGZ CAD export, and SymPy Ø 200 mm fabrication cut sheets.
:card_image: studies/leonardo_studio/plate_08_hexahedron_vacuum_leonardo_edge_bars.png

.. _studio-index:
.. _study-leonardo-studio:

Leonardo & Pacioli 3D Craft Studio
==================================

.. rubric:: Hanging-String Gravity Suspension, Multi-Piece Wood Joinery & SymPy Fabrication Cut Sheets (Ø 200 mm Tabletop Scale)

Inspect all **twelve pilot polyhedra** from *De Divina Proportione* suspended by braided vermilion silk cord and wooden toggle bars along their true vertical gravity plumb axis (:math:`-Z`), decomposed into individual boxwood edge struts, beveled face rings, and one-per-vertex perpendicular round miter biscuits alongside exact SymPy woodworking cut sheets and watertight 200 mm ``.IGZ`` / ``.STL`` / ``.OBJ`` CAD downloads.

.. raw:: html

   <p style="margin:1rem 0;">
     <a href="../../leonardo-studio-3d.html" style="display:inline-flex;align-items:center;gap:8px;padding:9px 16px;border-radius:8px;background:rgba(234,179,8,0.18);border:1px solid #eab308;color:#fef08a;text-decoration:none;font-weight:700;">&#9670; Launch Full-Screen Leonardo 3D &amp; Craft Studio</a>
   </p>
   <div style="margin:1.25rem 0;border-radius:12px;overflow:hidden;border:1px solid rgba(212,175,112,0.34);background:#100d0b;box-shadow:0 16px 40px rgba(0,0,0,0.4);">
     <iframe src="../../leonardo-studio-3d.html?plate=28" title="Leonardo Renaissance 3D &amp; Craft Studio" style="width:100%;height:680px;border:0;display:block;" loading="lazy"></iframe>
   </div>

Historical Craftsman & Material Witness
---------------------------------------

The archival record names the hand-craftsman explicitly: :person:`Fra Luca Pacioli <pacioli>` himself built all three physical sets of sixty models (*forme materiali*) **with his own hands** (*de mie proprie mani*) out of lightweight wooden laths and pasteboard (*vil materia*, in humility before noble gems):

* **Three Presentation Sets of 60 Solids** (:ref:`Architectura Cap. VI <architectura-cap_06-en>`, fol. ``0072``): One set fashioned in Milan (1496–1499) for Duke :person:`Ludovico Sforza <ludovico-sforza>`, a second set for Captain General :person:`Galeazzo Sanseverino <galeazzo-sanseverino>`, and a third set made later in Florence for Perpetual Gonfaloniere :person:`Piero Soderini <piero-soderini>`, kept inside the Palazzo della Signoria (Palazzo Vecchio).
* **Cord, Jet Beads & Bilingual Tag** (:ref:`Compendio Cap. LXX <compendio-cap_70-en>`, fol. ``0059``): Every polyhedron hung suspended by its cord (*pendenti nel suo cordiglio*), carrying a parchment label (*un breve*) fixed between two black amber (jet) beads (*fra doi ambre negre*) with its Roman numeral (``I–LX``) and name in Greek and Latin.
* **Milanese Observation & Tuscan Woodcraft**: :person:`Leonardo da Vinci <leonardo>` (*Ms. l.e. 210*, 1498) drew the suspended physical solids purely by observant perspective from suspended vantages rather than computational projection, standing inside the Renaissance wood-intarsia tradition of :person:`Lorenzo Canozi da Lendinara <lorenzo-canozi>` and :person:`Giovan Marco Canozi <giovan-marco-canozi>` praised by Pacioli in the *Architectura* dedication.

Looping Axis Study & Human-Motion Contemplation
-----------------------------------------------

Every pilot solid carries a minimal-travel 5-stop **Symmetry-Axis Study Tour** kept strictly within Leonardo's front hemisphere so the eye glides smoothly without jarring spins: *Leonardo's 1498 Eye* → *Face Axis* → *Edge Bisector* → *Vertex Axis* → *Macro Joinery & Biscuit Detail*. Press **Axis Loop** (``T``) in the Three.js studio above—or watch the Blender Cycles studio loop below—to linger at each symmetry axis with subtle human breathing motion before gliding to the next angle.

.. raw:: html

   <div style="margin:1.25rem 0;border-radius:12px;overflow:hidden;border:1px solid rgba(212,175,112,0.34);background:#100d0b;box-shadow:0 16px 40px rgba(0,0,0,0.4);">
     <video autoplay loop muted playsinline controls style="width:100%;max-width:680px;display:block;margin:0 auto;" src="../../_static/leonardo_studio/plate_28_axis_loop.mp4"></video>
   </div>

.. picture:: plate_28_dodecahedron_vacuum_face_axis_edge_bars.png
   :alt: Hollow Dodecahedron Plate XXVIII viewed directly down its 5-fold pentagonal face normal axis
   :caption: Plate XXVIII (Dodecahedron Vacuum · edge_bars) — 5-Fold Face Axis alignment showing pentagon framing, mitered struts, toggle bar, and silk cord.

.. picture:: plate_28_dodecahedron_vacuum_edge_axis_edge_bars.png
   :alt: Hollow Dodecahedron Plate XXVIII viewed down a 2-fold dihedral edge bisector
   :caption: Plate XXVIII — 2-Fold Edge Bisector alignment revealing symmetric flanking pentagons across the central beveled boxwood strut.

.. picture:: plate_28_dodecahedron_vacuum_vertex_axis_edge_bars.png
   :alt: Hollow Dodecahedron Plate XXVIII viewed directly down its 3-fold trihedral vertex axis
   :caption: Plate XXVIII — 3-Fold Vertex Axis alignment centered on the Y-junction corner where three mitered struts converge.

.. picture:: plate_28_dodecahedron_vacuum_joinery_detail_edge_bars.png
   :alt: Macro Cycles render of a Dodecahedron 3-fold corner joint with one perpendicular round hardwood miter biscuit and lengthwise woodgrain
   :caption: Plate XXVIII — Macro Joinery & Biscuit Detail inspecting the 58.28°/54.00° compound miter seam, lengthwise boxwood grain, and the single perpendicular round hardwood biscuit centered along the radial vertex crease.

Piece-by-Piece Bench Assembly (1 → 30 Struts)
---------------------------------------------

Every hollow solid also stores a physically connected **bottom-up bench build sequence** (:func:`geometor.pacioli.craft_studio._order_bench_assembly`): starting from the lowest front base strut resting flush on the workbench, each subsequent wooden piece shares an already-seated vertex or edge (zero floating parts), seating and locking one perpendicular round miter biscuit at each shared vertex as struts converge before lowering the crown keystone and silk cord. Press **⚒ Build** (``A``) or scrub the **Piece-by-Piece Assembly** slider in the 3D workshop above to assemble any hollow solid strut-by-strut.

.. raw:: html

   <div style="margin:1.25rem 0;border-radius:12px;overflow:hidden;border:1px solid rgba(212,175,112,0.34);background:#100d0b;box-shadow:0 16px 40px rgba(0,0,0,0.4);">
     <video autoplay loop muted playsinline controls style="width:100%;max-width:680px;display:block;margin:0 auto;" src="../../_static/leonardo_studio/plate_28_assembly.mp4"></video>
   </div>

.. picture:: plate_28_dodecahedron_vacuum_build_050.png
   :alt: Hollow Dodecahedron Plate XXVIII Stage 1: five mitered base pentagon struts resting on workbench
   :caption: Plate XXVIII Stage 1 (5 / 30 Struts) — Base Pentagon Ring seated flush on the dark walnut workbench with open V-miter sockets.

.. picture:: plate_28_dodecahedron_vacuum_build_150.png
   :alt: Hollow Dodecahedron Plate XXVIII Stage 2: fifteen struts forming the lower dodecahedral bowl
   :caption: Plate XXVIII Stage 2 (15 / 30 Struts) — Lower Bowl & Equatorial Wall struts joined cleanly from the bench upward without floating pieces.

.. picture:: plate_28_dodecahedron_vacuum_build_250.png
   :alt: Hollow Dodecahedron Plate XXVIII Stage 3: twenty-five struts rising into an open five-arm crown
   :caption: Plate XXVIII Stage 3 (25 / 30 Struts) — Upper Cathedral Crown arms reaching upward with dual compound-mitered end-grain cheeks.

.. picture:: plate_28_dodecahedron_vacuum_build_294.png
   :alt: Hollow Dodecahedron Plate XXVIII Stage 4: final crown keystone strut #30 descending into miter socket
   :caption: Plate XXVIII Stage 4 (Strut #30 Keystone) — The final boxwood strut entering its dual compound-miter pocket at the top of the cage.

Multi-Piece Wood Joinery & Exploded Assembly Gallery
----------------------------------------------------

All six pilot hollow polyhedra (*Vacuum* plates ``02, 08, 16, 22, 28, 36``) decompose into closed watertight wooden pieces matching Renaissance bench joinery: either **E individual edge bars** (each a 12-vertex prism with compound dihedral bevels and dual polygonal miter cheeks) or **F beveled face rings** joined along each polyhedron's dihedral seams, joined at each of the **V vertices** by a single round hardwood miter biscuit centered along the inner-to-outer vertex edge and oriented perpendicular to the radial vertex axis (:math:`\hat{\mathbf{n}} = \mathbf{v}/\|\mathbf{v}\|`).

.. picture:: plate_08_hexahedron_vacuum_leonardo_edge_bars.png
   :alt: Hollow Cube Plate VIII assembled from twelve individual boxwood edge bars in Leonardo perspective
   :caption: Plate VIII (Hexahedron Vacuum · 12 Edge Bars) — Leonardo's shifted one-point perspective revealing 45° corner miters, individual grain direction per strut, and suspended toggle cord.

.. picture:: plate_08_hexahedron_vacuum_axonometric_edge_bars_exploded.png
   :alt: Hollow Cube Plate VIII exploded axonometrically into twelve mitered wooden struts and eight perpendicular round vertex biscuits
   :caption: Plate VIII (Exploded Axonometric · 12 Edge Bars + 8 Vertex Biscuits) — Sawn end-grain miter cheeks, compound bevel profiles, and eight single perpendicular round corner biscuits.

.. picture:: plate_28_dodecahedron_vacuum_leonardo_face_boards.png
   :alt: Hollow Dodecahedron Plate XXVIII built from twelve separate beveled pentagonal wooden face rings
   :caption: Plate XXVIII (Dodecahedron Vacuum · 12 Face Rings) — Twelve independent pentagonal face boards meeting along 58.28° dihedral seams.

.. picture:: plate_36_rhombicuboctahedron_vacuum_axonometric_edge_bars_exploded.png
   :alt: Hollow Rhombicuboctahedron Plate XXXVI exploded into forty-eight boxwood edge bars and twenty-four perpendicular round vertex biscuits
   :caption: Plate XXXVI (Rhombicuboctahedron Vacuum · 48 Edge Bars + 24 Vertex Biscuits) — Compound 67.50° (square–square) and 72.37° (triangle–square) mitered wooden joinery with one perpendicular round biscuit per vertex.

.. list-table::
   :header-rows: 1
   :widths: 28 24 24 24

   * - Hollow Pilot Solid
     - Edge Bars (``chi = 2``)
     - Face Rings (``chi = 0``)
     - Vertex Biscuits (Perpendicular)
   * - Tetrahedron (Plate II)
     - ``6`` mitered struts
     - ``4`` triangular rings
     - ``4`` round biscuits
   * - Cube / Hexahedron (Plate VIII)
     - ``12`` mitered struts
     - ``6`` square rings
     - ``8`` round biscuits
   * - Octahedron (Plate XVI)
     - ``12`` mitered struts
     - ``8`` triangular rings
     - ``6`` round biscuits
   * - Icosahedron (Plate XXII)
     - ``30`` mitered struts
     - ``20`` triangular rings
     - ``12`` round biscuits
   * - Dodecahedron (Plate XXVIII)
     - ``30`` mitered struts
     - ``12`` pentagonal rings
     - ``20`` round biscuits
   * - Rhombicuboctahedron (Plate XXXVI)
     - ``48`` mitered struts
     - ``26`` face rings (18 sq / 8 tri)
     - ``24`` round biscuits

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
     - `Plate I (01) <../../leonardo-studio-3d.html?plate=1>`_
     - `Plate II (02) <../../leonardo-studio-3d.html?plate=2>`_
     - Upper apex vertex (``+Z``)
     - :doc:`Plate I <../../de_divina_proportione/plates/polyhedra/plate_01/en>` · :doc:`Plate II <../../de_divina_proportione/plates/polyhedra/plate_02/en>`
   * - **Cube (Hexahedron)**
     - `Plate VII (07) <../../leonardo-studio-3d.html?plate=7>`_
     - `Plate VIII (08) <../../leonardo-studio-3d.html?plate=8>`_
     - Top square center + crossbar
     - :doc:`Plate VII <../../de_divina_proportione/plates/polyhedra/plate_07/en>` · :doc:`Plate VIII <../../de_divina_proportione/plates/polyhedra/plate_08/en>`
   * - **Octahedron**
     - `Plate XV (15) <../../leonardo-studio-3d.html?plate=15>`_
     - `Plate XVI (16) <../../leonardo-studio-3d.html?plate=16>`_
     - Top triangle center + crossbar
     - :doc:`Plate XV <../../de_divina_proportione/plates/polyhedra/plate_15/en>` · :doc:`Plate XVI <../../de_divina_proportione/plates/polyhedra/plate_16/en>`
   * - **Icosahedron**
     - `Plate XXI (21) <../../leonardo-studio-3d.html?plate=21>`_
     - `Plate XXII (22) <../../leonardo-studio-3d.html?plate=22>`_
     - Upper 5-valent vertex (``+Z``)
     - :doc:`Plate XXI <../../de_divina_proportione/plates/polyhedra/plate_21/en>` · :doc:`Plate XXII <../../de_divina_proportione/plates/polyhedra/plate_22/en>`
   * - **Dodecahedron**
     - `Plate XXVII (27) <../../leonardo-studio-3d.html?plate=27>`_
     - `Plate XXVIII (28) <../../leonardo-studio-3d.html?plate=28>`_
     - Top pentagon center + crossbar
     - :doc:`Plate XXVII <../../de_divina_proportione/plates/polyhedra/plate_27/en>` · :doc:`Plate XXVIII <../../de_divina_proportione/plates/polyhedra/plate_28/en>`
   * - **Rhombicuboctahedron**
     - `Plate XXXV (35) <../../leonardo-studio-3d.html?plate=35>`_
     - `Plate XXXVI (36) <../../leonardo-studio-3d.html?plate=36>`_
     - Top square center + crossbar
     - :doc:`Plate XXXV <../../de_divina_proportione/plates/polyhedra/plate_35/en>` · :doc:`Plate XXXVI <../../de_divina_proportione/plates/polyhedra/plate_36/en>`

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

Photorealistic studio renders—including multi-piece wooden joinery (``edge_bars`` / ``face_boards``), exploded axonometric assemblies, symmetry-axis snapshots, and seamless human-motion looping sequences—are produced by ``scripts/render_renaissance_studio.py`` reading ``docsrc/_static/leonardo_studio/studio_scene.json``:

.. code-block:: bash

   blender --background --python scripts/render_renaissance_studio.py -- \
     --plates 28 --camera face_axis --joinery edge_bars --res 1080 --samples 48

   blender --background --python scripts/render_renaissance_studio.py -- \
     --plates 28 --camera leonardo --joinery edge_bars --loop-frames 120 --res 512 --samples 10

Fabrica + IngeTrazo CAD Pipeline (.IGZ)
---------------------------------------

Every hollow woodworking assembly is also authored and verified as native watertight SI-metre CAD geometry (``SCALE_M = 0.10``, corresponding to ``Ø 200 mm`` circumsphere diameter) via ``ingetrazo_3d/build_ingetrazo_polyhedra.py``, consuming ``phiarchitect.fabrica.ingetrazo_kit`` and ``phi-WORKS/ingetrazo``. Each part is organized across semantic ``Capas 2.0`` layers (``01_Wood_Edge_Struts``, ``02_Vertex_Miter_Biscuits``, ``03_Suspension_Rigging``, ``04_Wood_Face_Rings``) with IFC classification tags and audited via ``audit_scene_solids`` (``0`` non-solids across all ``300`` solids in ``pacioli_leonardo_workshop.igz``):

.. list-table::
   :header-rows: 1
   :widths: 28 18 18 18 18

   * - CAD Assembly (.IGZ)
     - Groups / Solids
     - Non-Solid Count
     - Combined Volume
     - Direct Download
   * - Tetrahedron Vacuum (Plate II)
     - ``16 / 16``
     - ``0``
     - ``< 0.001 m³``
     - `plate_02_tetrahedron_vacuum.igz <../../_static/leonardo_studio/models/plate_02_tetrahedron_vacuum.igz>`_
   * - Hexahedron Vacuum (Plate VIII)
     - ``28 / 28``
     - ``0``
     - ``< 0.001 m³``
     - `plate_08_hexahedron_vacuum.igz <../../_static/leonardo_studio/models/plate_08_hexahedron_vacuum.igz>`_
   * - Octahedron Vacuum (Plate XVI)
     - ``28 / 28``
     - ``0``
     - ``< 0.001 m³``
     - `plate_16_octahedron_vacuum.igz <../../_static/leonardo_studio/models/plate_16_octahedron_vacuum.igz>`_
   * - Icosahedron Vacuum (Plate XXII)
     - ``64 / 64``
     - ``0``
     - ``0.001 m³``
     - `plate_22_icosahedron_vacuum.igz <../../_static/leonardo_studio/models/plate_22_icosahedron_vacuum.igz>`_
   * - Dodecahedron Vacuum (Plate XXVIII)
     - ``64 / 64``
     - ``0``
     - ``0.001 m³``
     - `plate_28_dodecahedron_vacuum.igz <../../_static/leonardo_studio/models/plate_28_dodecahedron_vacuum.igz>`_
   * - Rhombicuboctahedron Vacuum (Plate XXXVI)
     - ``100 / 100``
     - ``0``
     - ``0.002 m³``
     - `plate_36_rhombicuboctahedron_vacuum.igz <../../_static/leonardo_studio/models/plate_36_rhombicuboctahedron_vacuum.igz>`_

See also the :doc:`Leonardo Model-to-Drawing Compare Lab <../leonardo_compare/index>` for 1:1 drawing-overlay registration across all 60 plates.
