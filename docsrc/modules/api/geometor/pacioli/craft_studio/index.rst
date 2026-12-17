geometor.pacioli.craft_studio
=============================

.. py:module:: geometor.pacioli.craft_studio

.. autoapi-nested-parse::

   Renaissance polyhedra plumb-suspension, SymPy fabrication cut sheets, and 3D craft exporters.

   Implements exact symbolic geometry, physical gravity-plumb hanging orientation,
   200 mm tabletop woodworking cut sheets, watertight Wavefront OBJ/MTL + binary
   STL exporters, and the unified ``studio_scene.json`` manifest for the 12 pilot
   Leonardo da Vinci polyhedra plates (Ms. l.e. 210 · 1498 & Paganini · 1509).



Attributes
----------

.. autoapisummary::

   geometor.pacioli.craft_studio.WORKSHOP_CIRCUMDIAMETER_MM
   geometor.pacioli.craft_studio.WORKSHOP_CIRCUMRADIUS_MM
   geometor.pacioli.craft_studio.DEFAULT_SHELL
   geometor.pacioli.craft_studio.DEFAULT_APERTURE
   geometor.pacioli.craft_studio.PLUMB_LEONARDO_CAMERA_OVERRIDES
   geometor.pacioli.craft_studio.SLENDER_PILOT_PROFILES


Classes
-------

.. autoapisummary::

   geometor.pacioli.craft_studio.PlumbConfig
   geometor.pacioli.craft_studio.DihedralSpec
   geometor.pacioli.craft_studio.FaceSpec
   geometor.pacioli.craft_studio.CraftGuide
   geometor.pacioli.craft_studio.CutSheet


Functions
---------

.. autoapisummary::

   geometor.pacioli.craft_studio.get_plumb_config
   geometor.pacioli.craft_studio.transform_solid_to_plumb
   geometor.pacioli.craft_studio.compute_cut_sheet
   geometor.pacioli.craft_studio.build_plumb_solid
   geometor.pacioli.craft_studio.verify_watertight_manifold
   geometor.pacioli.craft_studio.export_craft_obj_mtl
   geometor.pacioli.craft_studio.export_craft_stl_binary
   geometor.pacioli.craft_studio.decompose_edge_bars
   geometor.pacioli.craft_studio.decompose_face_boards
   geometor.pacioli.craft_studio.build_renaissance_studio_bundle
   geometor.pacioli.craft_studio.apply_slender_orthogonal_bars
   geometor.pacioli.craft_studio.build_all60_studio_scene
   geometor.pacioli.craft_studio.main


Module Contents
---------------

.. py:data:: WORKSHOP_CIRCUMDIAMETER_MM

.. py:data:: WORKSHOP_CIRCUMRADIUS_MM

.. py:data:: DEFAULT_SHELL

.. py:data:: DEFAULT_APERTURE

.. py:class:: PlumbConfig

   Exact symbolic suspension configuration for a polyhedron family.


   .. py:attribute:: anchor_type
      :type:  str


   .. py:attribute:: basis_rows
      :type:  tuple[tuple[sympy.Expr, sympy.Expr, sympy.Expr], ...]


   .. py:attribute:: anchor_description
      :type:  str


   .. py:attribute:: crossbar_azimuth_deg
      :type:  float
      :value: 0.0



.. py:class:: DihedralSpec

   Exact and numeric dihedral/bevel specification for an edge adjacency type.


   .. py:attribute:: face_pair
      :type:  str


   .. py:attribute:: theta_sympy
      :type:  str


   .. py:attribute:: theta_deg
      :type:  float


   .. py:attribute:: edge_bevel_deg
      :type:  float


   .. py:attribute:: saw_tilt_from_90_deg
      :type:  float


.. py:class:: FaceSpec

   Exact and numeric polygon face/miter specification for a face type.


   .. py:attribute:: sides
      :type:  int


   .. py:attribute:: polygon_name
      :type:  str


   .. py:attribute:: count
      :type:  int


   .. py:attribute:: face_inradius_mm
      :type:  float


   .. py:attribute:: apothem_mm
      :type:  float


   .. py:attribute:: miter_angle_sympy
      :type:  str


   .. py:attribute:: miter_angle_deg
      :type:  float


   .. py:attribute:: chop_swing_deg
      :type:  float


   .. py:attribute:: radial_shell_thickness_mm
      :type:  float


   .. py:attribute:: frame_strut_width_mm
      :type:  float


   .. py:attribute:: inner_window_edge_mm
      :type:  float


.. py:class:: CraftGuide

   Practical fabrication notes across three Renaissance/modern craft methods.


   .. py:attribute:: wood_strip_joinery
      :type:  str


   .. py:attribute:: laser_cut_rings
      :type:  str


   .. py:attribute:: print_3d_manifold
      :type:  str


.. py:class:: CutSheet

   Complete exact symbolic and 200 mm workshop fabrication cut sheet.


   .. py:attribute:: plate_num
      :type:  int


   .. py:attribute:: title_latin
      :type:  str


   .. py:attribute:: title_en
      :type:  str


   .. py:attribute:: mode
      :type:  str


   .. py:attribute:: catalog_slug
      :type:  str


   .. py:attribute:: anchor_type
      :type:  str


   .. py:attribute:: anchor_description
      :type:  str


   .. py:attribute:: circumdiameter_mm
      :type:  float


   .. py:attribute:: circumradius_mm
      :type:  float


   .. py:attribute:: circumradius_base_sympy
      :type:  str


   .. py:attribute:: edge_length_mm
      :type:  float


   .. py:attribute:: edge_length_sympy
      :type:  str


   .. py:attribute:: aperture_ratio
      :type:  float


   .. py:attribute:: aperture_sympy
      :type:  str


   .. py:attribute:: shell_ratio
      :type:  float


   .. py:attribute:: shell_sympy
      :type:  str


   .. py:attribute:: base_vertices
      :type:  int


   .. py:attribute:: base_edges
      :type:  int


   .. py:attribute:: base_faces
      :type:  int


   .. py:attribute:: mesh_vertices
      :type:  int


   .. py:attribute:: mesh_faces
      :type:  int


   .. py:attribute:: dihedral_primary_sympy
      :type:  str


   .. py:attribute:: dihedral_primary_deg
      :type:  float


   .. py:attribute:: edge_bevel_primary_deg
      :type:  float


   .. py:attribute:: dihedrals
      :type:  tuple[DihedralSpec, ...]


   .. py:attribute:: face_specs
      :type:  tuple[FaceSpec, ...]


   .. py:attribute:: craft_guide
      :type:  CraftGuide


.. py:function:: get_plumb_config(catalog_slug: str) -> PlumbConfig

   Return Leonardo's Ms. l.e. 210 physical suspension configuration for a solid family.


.. py:function:: transform_solid_to_plumb(solid: geometor.polyhedra.Solid3D, basis_rows: tuple[tuple[sympy.Expr, sympy.Expr, sympy.Expr], ...], *, circumradius: sympy.Expr = sp.Integer(1)) -> geometor.polyhedra.Solid3D

   Rotate an exact Solid3D into plumb-hung orientation and scale to ``circumradius``.


.. py:function:: compute_cut_sheet(spec: geometor.pacioli.polyhedra_3d.Plate3DSpec, *, aperture_val: float | sympy.Expr, shell_val: sympy.Expr = DEFAULT_SHELL) -> CutSheet

   Derive exact SymPy dihedral, miter, bevel, and 200 mm tabletop workshop specs.


.. py:function:: build_plumb_solid(spec: geometor.pacioli.polyhedra_3d.Plate3DSpec, *, aperture_val: float | sympy.Expr = DEFAULT_APERTURE, shell_val: sympy.Expr = DEFAULT_SHELL, circumradius: sympy.Expr = sp.Integer(1)) -> tuple[geometor.polyhedra.Solid3D, PlumbConfig]

   Build an exact symbolic plumb-oriented Solid3D scaled to ``circumradius``.


.. py:function:: verify_watertight_manifold(solid: geometor.polyhedra.Solid3D) -> tuple[bool, float]

   Verify every half-edge has a unique twin and positive outward signed volume.


.. py:function:: export_craft_obj_mtl(solid: geometor.polyhedra.Solid3D, obj_path: pathlib.Path, *, title: str) -> tuple[pathlib.Path, pathlib.Path]

   Export a plumb-hung workshop-scale Solid3D to Wavefront .obj and .mtl.


.. py:function:: export_craft_stl_binary(solid: geometor.polyhedra.Solid3D, stl_path: pathlib.Path, *, title: str) -> pathlib.Path

   Export a watertight Solid3D as a binary little-endian STL (in mm).


.. py:function:: decompose_edge_bars(base_plumb: geometor.polyhedra.Solid3D, *, aperture_float: float, shell_float: float, seam_inset: float = 0.002, section_mode: str = 'radial_chevron') -> list[dict[str, Any]]

   Decompose a hollow Solid3D into E individual compound-mitered solid wooden edge bars.

   Supported ``section_mode`` profiles (all closed Euler ``chi = 2`` 2-manifolds):
   - ``"radial_chevron"``: 12-vertex radial-cut 6-sided chevron prism (default).
   - ``"orthogonal_chevron"``: 12-vertex 6-sided flat-plank chevron with 90° square window reveals.
   - ``"kite_4sided"``: 8-vertex 4-sided kite/diamond member.
   - ``"flat_back_5sided"``: 10-vertex 5-sided flat-back lath with 90° reveals.


.. py:function:: decompose_face_boards(base_plumb: geometor.polyhedra.Solid3D, *, aperture_float: float, shell_float: float, seam_inset: float = 0.0018) -> list[dict[str, Any]]

   Decompose a hollow Solid3D into F separate beveled polygonal wooden face frames.

   Each frame ring is a closed genus-1 manifold (Euler ``chi = 0``) bounded by ``4k``
   quads: ``outer_face``, ``inner_face``, ``window_reveal``, and ``dihedral_seam``.


.. py:function:: build_renaissance_studio_bundle(repo_root: pathlib.Path, *, shell: sympy.Expr = DEFAULT_SHELL) -> dict[str, Any]

   Generate 12 craft models (.obj/.mtl/.stl) and unified ``studio_scene.json``.

   :param repo_root: Root directory of ``geometor/pacioli``.
   :param shell: Exact symbolic inner-to-outer shell ratio (default ``4/5``).

   :returns: Full decoded ``studio_scene.json`` payload dictionary.


.. py:data:: PLUMB_LEONARDO_CAMERA_OVERRIDES
   :type:  dict[int, tuple[float, float, float, float]]

.. py:data:: SLENDER_PILOT_PROFILES
   :type:  dict[int, tuple[float, float]]

.. py:function:: apply_slender_orthogonal_bars(rec: dict[str, Any], base_plumb: geometor.polyhedra.Solid3D, plumb: PlumbConfig, *, aperture: float, shell: float) -> dict[str, Any]

   Rebuild vacuum joinery & suspension with slender 6-sided orthogonal members.


.. py:function:: build_all60_studio_scene(repo_root: pathlib.Path, out_path: pathlib.Path | None = None) -> dict[str, Any]

   Compile all 60 plates into ``renders/studio_scene_all60.json`` (preserving 12 pilot entries).


.. py:function:: main(argv: list[str] | None = None) -> int

   CLI entry point to build the Renaissance 3D studio meshes and manifest.


