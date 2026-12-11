:tracks: English: index | Italian: it | German: de | Summary: summary | Notes: notes
:layout: book
:canonical_id: Cap. XXVII
:folio: 0032
:folios: 0032, 0033
:title: Chapter XXVII
:subtitle: On the Formation of the Cube and Its Proportion to the Sphere
:breadcrumb_title: Chapter XXVII
:excerpt: Spherical construction of the regular hexahedron or cube (Euclid XIII.15) and proof that the square on the sphere diameter is triple the square on the cube edge.
:card_image: de_divina_proportione/compendio/cap_27/0033.g1.svg

.. _compendio-cap_27:
.. _compendio-cap_27-en:

Chapter XXVII
=============

.. rubric:: *Capitolo XXVII. Dela fabrica del cubo e sua proportione ala spera*

Following the order of :person:`Campanus <campanus>` in the thirteenth book (where the cube is placed as the fourteenth proposition, :just:`XIII.15` in the Greek text), we now show how to form the second regular body, called the **cubo** or :term:`**exacedron** <exahedron>`, which has six square faces, eight :term:`solid angles <angulo-solido>`, and twelve equal edges (:just:`XIII.15`).

.. enunciation:: Construction of the Cube in a Given Sphere (:just:`XIII.15` [Campanus XIII.14])

   Given the diameter of a sphere, to find the side of the cube inscribed in it, and to show that the square on the diameter of the sphere is triple (:math:`3 : 1`) the square on the side of the cube.

.. rubric:: Construction and Proof (:just:`XIII.15`, :just:`VI.8`, :just:`III.31`, :just:`I.47`, :just:`XI.6`, :just:`XI.33`)

.. picture:: 0033.g1.svg
   :alt: Cube side construction semicircle with divided diameter segments (Paganini 1509, f. 9r)

.. picture:: 0033.g2.svg
   :alt: Comparison of tetrahedron, cube, and sphere diameter in semicircle (Paganini 1509, f. 9r)

.. assertion::

   1. Let :g:`ab <0033.g1:/ B A />` be the diameter of the given sphere, and divide :g:`ab <0033.g1:/ B A />` at point :math:`c` so that :math:`ac` is double :math:`cb` (:math:`ac = 2\,cb`, hence :math:`ab = 3\,cb`).
   2. Describe the semicircle :g:`adb <0033.g1:( O A )>` on diameter :g:`ab <0033.g1:/ B A />`, draw :g:`cd <0033.g1:/ C F />` perpendicular to :g:`ab <0033.g1:/ B A />` meeting the arc at :math:`d`, and join :g:`db <0033.g1:/ C B />` and :math:`da`.
   3. By the :just:`thirty-first of the third <III.31>` and the :just:`eighth of the sixth <VI.8>`, in the right triangle :g:`adb <0033.g1:( O A )>`, :math:`ab : cb = db^{2} : cb^{2}` and :math:`ab : db = db : cb`, so :math:`db^{2} = ab \cdot cb`. Since :math:`ab = 3\,cb`, the square on :g:`ab <0033.g1:/ B A />` is triple the square on :g:`db <0033.g1:/ C B />`:

      .. math::

         ab^{2} = 3\,db^{2}

   4. Now construct a cube whose side (edge) equals :g:`db <0033.g1:/ C B />`: form the square base :math:`efgh` with each side equal to :g:`db <0033.g1:/ C B />`, erect four perpendiculars :math:`ek, fl, gm, hn` of length :g:`db <0033.g1:/ C B />` from the four corners of the base (:just:`XI.12`), which are parallel to one another (:just:`XI.6`), and join their upper extremities to complete the six square faces.
   5. Draw the diagonal :math:`eg` of the base square :math:`efgh`, and join the space diagonal :math:`en` from the lower corner :math:`e` to the opposite upper corner :math:`n`.
   6. Because :math:`efgh` is a square of side :g:`db <0033.g1:/ C B />`, by the :just:`penultimate of the first <I.47>` the square on the face diagonal :math:`eg` is double the square on the edge (:math:`eg^{2} = ef^{2} + fg^{2} = 2\,db^{2}`).
   7. And because the vertical edge :math:`gn` is perpendicular to the base plane, :math:`\angle egn` is a right angle (:just:`XI.Def.3`); hence in the right triangle :math:`egn`, the square on the space diagonal :math:`en` equals :math:`eg^{2} + gn^{2} = 2\,db^{2} + db^{2} = 3\,db^{2}`.
   8. Since we already proved in Step 3 that :math:`ab^{2} = 3\,db^{2}`, it follows that :math:`en^{2} = ab^{2}`, and therefore the space diagonal :math:`en` of the cube equals the diameter :g:`ab <0033.g1:/ B A />` of the sphere!
   9. If a semicircle is described on the space diagonal :math:`en` as diameter and revolved around :math:`en`, by the :just:`thirty-first of the third <III.31>` the semicircle passes through :math:`g` and through every one of the eight right-angled vertices of the cube.

Thus the cube has been constructed and inscribed in the given sphere, and the square on the sphere's diameter is **triple** (:math:`3 : 1`) the square on the edge of the cube. For example, if the diameter of the sphere is :math:`6` (whose square is :math:`36`), the square on the side of the cube is one-third of :math:`36`, namely :math:`12`, and the side of the cube in length is :math:`\sqrt{12}` (*radice de 12*), while the face diagonal is :math:`\sqrt{24}` (equal to the edge of the :term:`tetracedron <tetrahedron>` in the same sphere!).

.. qed::
