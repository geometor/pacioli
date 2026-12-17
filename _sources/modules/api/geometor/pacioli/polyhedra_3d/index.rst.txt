geometor.pacioli.polyhedra_3d
=============================

.. py:module:: geometor.pacioli.polyhedra_3d

.. autoapi-nested-parse::

   Exact 3D symbolic constructions and 5-layer SVGs for Leonardo's 60 polyhedra plates.



Attributes
----------

.. autoapisummary::

   geometor.pacioli.polyhedra_3d.SVG_NS
   geometor.pacioli.polyhedra_3d.CANONICAL_LAYERS


Classes
-------

.. autoapisummary::

   geometor.pacioli.polyhedra_3d.Plate3DSpec


Functions
---------

.. autoapisummary::

   geometor.pacioli.polyhedra_3d.build_regular_prism
   geometor.pacioli.polyhedra_3d.build_regular_pyramid
   geometor.pacioli.polyhedra_3d.build_scalene_triangular_pyramid
   geometor.pacioli.polyhedra_3d.build_dome_72_solid
   geometor.pacioli.polyhedra_3d.build_solid_for_spec
   geometor.pacioli.polyhedra_3d.load_calibrated_poses_manifest
   geometor.pacioli.polyhedra_3d.generate_all_60_polyhedra_svgs


Module Contents
---------------

.. py:data:: SVG_NS
   :value: 'http://www.w3.org/2000/svg'


.. py:data:: CANONICAL_LAYERS
   :value: ('graphics', 'highlights', 'elements', 'points', 'labels')


.. py:class:: Plate3DSpec

   Metadata and construction spec for one of Leonardo's 60 polyhedra plates.


   .. py:attribute:: plate_num
      :type:  int


   .. py:attribute:: folio
      :type:  str


   .. py:attribute:: title_latin
      :type:  str


   .. py:attribute:: title_en
      :type:  str


   .. py:attribute:: mode
      :type:  str


   .. py:attribute:: catalog_slug
      :type:  str | None


   .. py:attribute:: local_kind
      :type:  str | None


   .. py:attribute:: compendio_ref
      :type:  str


   .. py:attribute:: field_tex
      :type:  str


   .. py:attribute:: dual_desc
      :type:  str


   .. py:attribute:: note_en
      :type:  str


.. py:function:: build_regular_prism(n: int, *, radius: sympy.Expr = sp.Integer(1), height: sympy.Expr = sp.Rational(5, 2)) -> geometor.polyhedra.Solid3D

   Build an outward-oriented exact regular n-gonal prism centered at the origin.


.. py:function:: build_regular_pyramid(n: int, *, radius: sympy.Expr = sp.Integer(1), height: sympy.Expr = sp.Rational(11, 4)) -> geometor.polyhedra.Solid3D

   Build an outward-oriented exact regular n-gonal pyramid centered on z.


.. py:function:: build_scalene_triangular_pyramid() -> geometor.polyhedra.Solid3D

   Build an irregular (scalene) triangular pyramid (Plates LV-LVI).


.. py:function:: build_dome_72_solid(*, meridians: int = 12, bands: int = 6, radius: sympy.Expr = sp.Rational(7, 5)) -> geometor.polyhedra.Solid3D

   Build Pacioli's 72-base faceted latitude-longitude sphere (Plates XXXIX-XL, LIX).


.. py:function:: build_solid_for_spec(spec: Plate3DSpec, *, aperture: sympy.Expr | None = None, shell: sympy.Expr | None = None) -> geometor.polyhedra.Solid3D

   Construct the exact symbolic Solid3D (solid or vacuated frame) for a plate spec.


.. py:function:: load_calibrated_poses_manifest(poses_path: pathlib.Path) -> dict[int, dict[str, Any]]

   Load calibrated camera pose dictionaries keyed by ``plate_num`` from ``poses.json``.


.. py:function:: generate_all_60_polyhedra_svgs(out_dir: pathlib.Path, *, poses_path: pathlib.Path | None = None, plate_nums: set[int] | None = None) -> list[tuple[Plate3DSpec, geometor.polyhedra.Solid3D, pathlib.Path]]

   Render interactive 3D polyhedra SVGs into ``out_dir``, using calibrated poses when present.


