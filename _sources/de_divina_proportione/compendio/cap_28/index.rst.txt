:tracks: English: index | Italian: it | German: de | Summary: summary | Notes: notes
:layout: book
:canonical_id: Cap. XXVIII
:folio: 0033
:folios: 0033, 0034
:title: Chapter XXVIII
:subtitle: How the Octahedron Exactly Inscribable in the Sphere Is Formed, and Its Proportion to the Sphere
:breadcrumb_title: Chapter XXVIII
:excerpt: Construction of the regular octahedron from two square pyramids joined at their base (Euclid XIII.14), proving the sphere diameter squared is double the octahedron edge squared.
:card_image: de_divina_proportione/compendio/cap_28/0033.g3.svg

.. _compendio-cap_28:
.. _compendio-cap_28-en:

Chapter XXVIII
==============

.. rubric:: *Capitolo XXVIII. Commo se formi lo octocedron in spera aponto collocabile e sua proportione ala spera*

Next we show how to form the third regular body, called the :term:`**octocedron** <octahedron>`, which is bounded by eight equilateral triangles meeting four by four at six :term:`solid angles <angulo-solido>` along twelve equal edges (:just:`XIII.14` [:cite:`Campanus XIII.15 <campanus:euclid:XIII.15>`]).

.. enunciation:: Construction of the Regular Octahedron in a Given Sphere (:just:`XIII.14`)

   Given the diameter of a sphere, to find the side of the regular body of eight equilateral triangular bases (:term:`*octocedron* <octahedron>`) inscribed in it, and to show that the square on the diameter of the sphere is double (:math:`2 : 1`) the square on the side of the :term:`octocedron <octahedron>`.

.. rubric:: Construction and Proof (:just:`XIII.14`, :just:`III.31`, :just:`I.47`, :just:`IV.6`)

.. picture:: 0033.g3.svg
   :alt: Octahedron construction semicircle adb with perpendicular radius cd (Paganini 1509, f. 9r)

.. picture:: 0033.g4.svg
   :alt: Square base efgh with diagonals eg, fh and dual cube/octahedron axes (Paganini 1509, f. 9r)

.. assertion::

   1. Let :g:`ab <0033.g3:/ B A />` be the diameter of the given sphere, and bisect :g:`ab <0033.g3:/ B A />` at its midpoint :math:`c` (:math:`ac = cb = \frac{1}{2}ab`).
   2. Describe the semicircle :g:`adb <0033.g3:< B D A >>` upon diameter :g:`ab <0033.g3:/ B A />`, draw :g:`cd <0033.g3:/ C D />` from the center :math:`c` perpendicular to :g:`ab <0033.g3:/ B A />` meeting the circumference at :math:`d`, and join the chord :g:`db <0033.g3:/ D A />` (and :math:`da`).
   3. Because :math:`ac = cb = cd` (all three being radii of the semicircle :g:`adb <0033.g3:< B D A >>`), in the right triangle :math:`dcb` (:just:`I.47`), :math:`db^{2} = dc^{2} + cb^{2} = 2\,cb^{2}`. Meanwhile :math:`ab = 2\,cb \implies ab^{2} = 4\,cb^{2}`. Therefore the square on the diameter of the sphere (:math:`ab^{2}`) is **double** the square on :g:`db <0033.g3:/ D A />`:

      .. math::

         ab^{2} = 2\,db^{2}

   4. Now construct in a plane a square :g:`efgh <0033.g4:/ E H />` whose four sides :math:`ef, fg, gh, he` each equal :g:`db <0033.g3:/ D A />` (or equivalently, inscribe the square :g:`efgh <0033.g4:/ E H />` in a circle of diameter :g:`ab <0033.g3:/ B A />` by the :just:`sixth of the fourth <IV.6>`), and draw its two diagonals :g:`eg <0033.g4:/ E G />` and :g:`fh <0033.g4:/ F N />` intersecting at center :math:`k`.
   5. Because :math:`ef = db` and :math:`ab^{2} = 2\,db^{2}`, each diagonal :g:`eg <0033.g4:/ E G />` and :g:`fh <0033.g4:/ F N />` of the square :g:`efgh <0033.g4:/ E H />` equals :g:`ab <0033.g3:/ B A />`, and each half-diagonal :math:`ke, kf, kg, kh` equals the radius :math:`cb = cd` of the sphere.
   6. Through the center :math:`k` of the square :g:`efgh <0033.g4:/ E H />`, draw a straight line :math:`lm` perpendicular to the plane of the square :g:`efgh <0033.g4:/ E H />` on both sides (:just:`XI.12`), making each half-axis :g:`kl <0033.g4:/ L K />` and :math:`km` equal to :math:`ke = kf = kg = kh = cb` (the radius of the sphere).
   7. Join the upper pole :math:`l` and the lower pole :math:`m` by eight straight lines :math:`le, lf, lg, lh` and :math:`me, mf, mg, mh` to the four corners of the central square :g:`efgh <0033.g4:/ E H />`.
   8. Since :g:`kl <0033.g4:/ L K />` and :math:`km` are perpendicular to the plane :g:`efgh <0033.g4:/ E H />`, all eight triangles :math:`kle, klf, \dots, kmh` are right-angled at :math:`k` with legs equal to :math:`cb`; hence by :just:`I.47` each of the eight slant edges equals :g:`db <0033.g3:/ D A />`, matching the four edges :math:`ef, fg, gh, he` of the equatorial square.
   9. Thus all twelve edges are equal to :g:`db <0033.g3:/ D A />`, all eight faces are equilateral triangles, and since the six distances :math:`ke, kf, kg, kh, kl, km` from the center :math:`k` are all equal to the radius :math:`cb` of the sphere, the semicircle described on the axis :math:`lm` passes through all six vertices :math:`l, m, e, f, g, h` as it revolves.

Therefore the :term:`octocedron <octahedron>` is formed and inscribed in the sphere, and the square on the diameter of the sphere is **double** (:math:`2 : 1`) the square on the edge of the :term:`octocedron <octahedron>`. In numbers, if the diameter of the sphere is :math:`6` (whose square is :math:`36`), the square on the edge of the :term:`octocedron <octahedron>` is half of :math:`36`, namely :math:`18`, and its edge in length is :math:`\sqrt{18}` (*radice de 18*).

.. qed::

.. picture:: 0034.g1.svg
   :alt: Semicircle adb verifying octahedron edge db against sphere diameter ab (Paganini 1509, f. 9v)
