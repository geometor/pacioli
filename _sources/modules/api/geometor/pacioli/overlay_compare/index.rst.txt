geometor.pacioli.overlay_compare
================================

.. py:module:: geometor.pacioli.overlay_compare

.. autoapi-nested-parse::

   3D-to-drawing perspective calibration, overlay SVG generation, and proof sheets for Leonardo's polyhedra.



Attributes
----------

.. autoapisummary::

   geometor.pacioli.overlay_compare.SVG_NS
   geometor.pacioli.overlay_compare.PILOT_PLATES
   geometor.pacioli.overlay_compare.PLATONIC_PLATES
   geometor.pacioli.overlay_compare.ARCHIMEDEAN_PLATES
   geometor.pacioli.overlay_compare.ELEVATED_PLATES


Classes
-------

.. autoapisummary::

   geometor.pacioli.overlay_compare.CameraPose
   geometor.pacioli.overlay_compare.AlignmentMetrics
   geometor.pacioli.overlay_compare.SolidMesh
   geometor.pacioli.overlay_compare.ProjectedMesh
   geometor.pacioli.overlay_compare.InkEvidence


Functions
---------

.. autoapisummary::

   geometor.pacioli.overlay_compare.plate_category
   geometor.pacioli.overlay_compare.build_base_solid_for_spec
   geometor.pacioli.overlay_compare.solid_to_mesh
   geometor.pacioli.overlay_compare.vacuate_base_mesh
   geometor.pacioli.overlay_compare.project_points_3d
   geometor.pacioli.overlay_compare.project_mesh
   geometor.pacioli.overlay_compare.jfa_distance_transform
   geometor.pacioli.overlay_compare.extract_drawing_ink
   geometor.pacioli.overlay_compare.evaluate_alignment
   geometor.pacioli.overlay_compare.calibrate_plate_pose
   geometor.pacioli.overlay_compare.render_overlay_svg
   geometor.pacioli.overlay_compare.render_pilot_diagnostic_tile
   geometor.pacioli.overlay_compare.load_geneva_mapping
   geometor.pacioli.overlay_compare.build_pilot_and_manifest
   geometor.pacioli.overlay_compare.load_calibrated_poses
   geometor.pacioli.overlay_compare.main


Module Contents
---------------

.. py:data:: SVG_NS
   :value: 'http://www.w3.org/2000/svg'


.. py:data:: PILOT_PLATES
   :type:  tuple[int, ...]
   :value: (1, 2, 7, 8, 15, 16, 21, 22, 27, 28, 35, 36)


.. py:data:: PLATONIC_PLATES
   :type:  frozenset[int]

.. py:data:: ARCHIMEDEAN_PLATES
   :type:  frozenset[int]

.. py:data:: ELEVATED_PLATES
   :type:  frozenset[int]

.. py:class:: CameraPose

   Pinhole perspective camera pose registering a 3D solid onto a drawing image.


   .. py:attribute:: yaw_deg
      :type:  float
      :value: 32.0



   .. py:attribute:: pitch_deg
      :type:  float
      :value: 22.0



   .. py:attribute:: roll_deg
      :type:  float
      :value: 0.0



   .. py:attribute:: camera_dist
      :type:  float
      :value: 5.2



   .. py:attribute:: focal_length
      :type:  float
      :value: 4.4



   .. py:attribute:: cx_norm
      :type:  float
      :value: 0.5



   .. py:attribute:: cy_norm
      :type:  float
      :value: 0.62



   .. py:attribute:: scale_norm
      :type:  float
      :value: 0.25



   .. py:attribute:: shift_x
      :type:  float
      :value: 0.0



   .. py:attribute:: shift_y
      :type:  float
      :value: 0.0



   .. py:attribute:: aperture
      :type:  float
      :value: 0.6



   .. py:attribute:: shell
      :type:  float
      :value: 0.8



   .. py:method:: to_dict() -> dict[str, float]

      Serialize pose fields rounded to clean precision.



   .. py:method:: from_dict(data: dict[str, Any]) -> CameraPose
      :classmethod:


      Deserialize pose from a JSON mapping.



.. py:class:: AlignmentMetrics

   Quantitative registration metrics between projected model edges and drawing ink.


   .. py:attribute:: chamfer_px
      :type:  float


   .. py:attribute:: chamfer_model_to_draw_px
      :type:  float


   .. py:attribute:: chamfer_draw_to_model_px
      :type:  float


   .. py:attribute:: edge_overlap
      :type:  float


   .. py:attribute:: edge_overlap_4px
      :type:  float


   .. py:method:: to_dict() -> dict[str, float]

      Serialize metrics rounded for JSON manifest storage.



.. py:class:: SolidMesh

   Precomputed float64 mesh representation of a Solid3D for fast camera projection.


   .. py:attribute:: verts_norm
      :type:  numpy.ndarray


   .. py:attribute:: faces
      :type:  tuple[tuple[int, ...], ...]


   .. py:attribute:: face_roles
      :type:  tuple[str, ...]


   .. py:attribute:: face_normals
      :type:  numpy.ndarray


   .. py:attribute:: face_centroids
      :type:  numpy.ndarray


   .. py:attribute:: edges
      :type:  numpy.ndarray


   .. py:attribute:: edge_faces
      :type:  tuple[tuple[int, ...], ...]


   .. py:attribute:: mode
      :type:  str


.. py:class:: ProjectedMesh

   2D perspective projection of a SolidMesh with HLR front/back edge separation.


   .. py:attribute:: screen_xy
      :type:  numpy.ndarray


   .. py:attribute:: verts_depth
      :type:  numpy.ndarray


   .. py:attribute:: front_edges
      :type:  numpy.ndarray


   .. py:attribute:: back_edges
      :type:  numpy.ndarray


   .. py:attribute:: visible_faces
      :type:  list[tuple[float, int, str, float, numpy.ndarray]]


.. py:class:: InkEvidence

   Extracted ruled ink contours and Euclidean distance field from a manuscript page.


   .. py:attribute:: width_px
      :type:  int


   .. py:attribute:: height_px
      :type:  int


   .. py:attribute:: downsample
      :type:  int


   .. py:attribute:: ink_mask
      :type:  numpy.ndarray


   .. py:attribute:: ink_pts_full
      :type:  numpy.ndarray


   .. py:attribute:: dist_map_full
      :type:  numpy.ndarray


.. py:function:: plate_category(plate_num: int) -> str

   Return high-level geometric family tag for a polyhedron plate number.


.. py:function:: build_base_solid_for_spec(spec: geometor.pacioli.polyhedra_3d.Plate3DSpec) -> geometor.polyhedra.Solid3D

   Build the unvacuated exact symbolic Solid3D for a plate specification.


.. py:function:: solid_to_mesh(solid: geometor.polyhedra.Solid3D, mode: str) -> SolidMesh

   Convert an exact Solid3D into a normalized unit-radius float64 SolidMesh.


.. py:function:: vacuate_base_mesh(base_solid: geometor.polyhedra.Solid3D, aperture: float, shell: float) -> SolidMesh

   Fast numeric float64 equivalent of ``geometor.polyhedra.vacuate`` for calibration.


.. py:function:: project_points_3d(pts_3d: numpy.ndarray, pose: CameraPose, width: int, height: int) -> tuple[numpy.ndarray, numpy.ndarray]

   Project normalized 3D points into drawing pixel coordinates ``(N, 2)`` and depths ``(N,)``.


.. py:function:: project_mesh(mesh: SolidMesh, pose: CameraPose, width: int, height: int, *, use_hlr: bool = True, z_ds: int = 4) -> ProjectedMesh

   Project a SolidMesh to 2D with visible faces and HLR front/back edges.


.. py:function:: jfa_distance_transform(mask: numpy.ndarray) -> numpy.ndarray

   Compute exact-style 2D Euclidean distance transform using Jump Flooding in pure NumPy.


.. py:function:: extract_drawing_ink(image_path: pathlib.Path, downsample: int = 2) -> InkEvidence

   Extract Leonardo's ruled ink edges while masking cartouche, gloss, red cord, and mold stains.


.. py:function:: evaluate_alignment(mesh: SolidMesh, pose: CameraPose, evidence: InkEvidence, *, use_hlr: bool = True, z_ds: int = 4) -> AlignmentMetrics

   Evaluate quantitative Chamfer distance and edge overlap for ``pose``.


.. py:function:: calibrate_plate_pose(spec: geometor.pacioli.polyhedra_3d.Plate3DSpec, base_solid: geometor.polyhedra.Solid3D, image_path: pathlib.Path, *, seed_pose: CameraPose | None = None) -> tuple[CameraPose, AlignmentMetrics]

   Calibrate perspective camera pose for a plate against its manuscript drawing.


.. py:function:: render_overlay_svg(proj: ProjectedMesh, width: int, height: int, *, plate_num: int) -> str

   Render a 1:1 drawing-registered transparent SVG with toggleable vector layers.


.. py:function:: render_pilot_diagnostic_tile(plate_num: int, title: str, image_path: pathlib.Path, proj: ProjectedMesh, pose: CameraPose, metrics: AlignmentMetrics, *, tile_w: int = 920, tile_h: int = 760) -> PIL.Image.Image

   Render a dual Onion-Skin + Red-Drawing vs. Cyan-Model diagnostic tile.


.. py:function:: load_geneva_mapping(geneva_dir: pathlib.Path) -> dict[int, dict[str, Any]]

   Load ``geneva_1498/mapping.json`` keyed by ``plate_num``.


.. py:function:: build_pilot_and_manifest(repo_root: pathlib.Path, *, calibrate_plates: tuple[int, ...] = PILOT_PLATES, reuse_existing: bool = True) -> dict[str, Any]

   Calibrate pilot plates, generate 60 overlays + ``poses.json``, and build ``proof_pilot_12.jpg``.


.. py:function:: load_calibrated_poses(repo_root: pathlib.Path) -> dict[int, CameraPose]

   Load calibrated ``CameraPose`` instances keyed by ``plate_num`` from ``poses.json``.


.. py:function:: main(argv: list[str] | None = None) -> int

   CLI entry point for calibrating Leonardo polyhedra poses and generating overlays.


