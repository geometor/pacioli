:tracks: English: index | Italian: it | German: de | Summary: summary | Notes: notes
:layout: book
:canonical_id: Cap. XXIX
:folio: 0034
:folios: 0034, 0035, 0036
:title: Chapter XXIX
:subtitle: On the Construction and Formation of the Body Called the Icosahedron
:breadcrumb_title: Chapter XXIX
:excerpt: Spherical construction of the twenty-faced regular icosahedron over opposite inscribed pentagons (Euclid XIII.16), identifying its edge as the Euclidean minor irrational line.
:card_image: de_divina_proportione/compendio/cap_29/0034.g2.svg

.. _compendio-cap_29:
.. _compendio-cap_29-en:

Chapter XXIX
============

.. rubric:: *Capitolo XXIX. De la fabrica e formatione del corpo detto ycocedron*

Having constructed the first three regular bodies—whose edges are either commensurable in square with the sphere's diameter—we now come to the fourth regular body, called the :term:`**ycocedron** <icosahedron>`, bounded by twenty equilateral triangles meeting five by five at twelve :term:`solid angles <angulo-solido>` along thirty equal edges. As promised, its construction requires our :term:`**Divine Proportion** <divina-proportione>` (:just:`XIII.16`).

.. enunciation:: Construction of the Regular Icosahedron in a Given Sphere (:just:`XIII.16`)

   Given the diameter of a sphere, to construct the regular body of twenty equilateral triangular bases (:term:`*ycocedron* <icosahedron>`) inscribed in that sphere, and to demonstrate that the side (edge) of the :term:`ycocedron <icosahedron>` is an irrational line of the fourth species of subtraction, called the **Minor** (*linea menore*, :just:`X.76`).

.. rubric:: Construction and Proof (:just:`XIII.16`, :just:`XIII.9`, :just:`XIII.10`, :just:`XIII.3`, :just:`X.16`, :just:`X.76`)

.. picture:: 0034.g2.svg
   :alt: Icosahedron double pentagonal pyramid over inscribed circle (Paganini 1509, f. 9v)

.. picture:: 0035.g1.svg
   :alt: Semicircle with 4:1 diameter division for icosahedron radius and pentagon side (Paganini 1509, f. 10r)

.. picture:: 0035.g2.svg
   :alt: Circle with inscribed pentagon, decagon, and arc verifying icosahedron edge (Paganini 1509, f. 10r)

.. assertion::

   1. Let :math:`ab` be the diameter of the given sphere, and divide :math:`ab` at point :math:`c` so that :math:`ac` is quadruple :math:`cb` (:math:`ac = 4\,cb`, so :math:`ab = 5\,cb`).
   2. Describe the semicircle :math:`adb` upon diameter :math:`ab`, draw the perpendicular :math:`cd` meeting the arc at :math:`d`, and join :math:`db`. By the :just:`eighth of the sixth <VI.8>`, :math:`ab : cb = ab^{2} : db^{2} = 5 : 1` and :math:`ac : cb = cd^{2} : cb^{2} = 4 : 1`, so :math:`ab^{2} = 5\,db^{2}` and :math:`cd = 2\,cb`.
   3. Set out in a plane a circle :math:`efghk` whose radius (semidiameter) equals :math:`db`. Thus the square on the diameter :math:`ab` of the sphere is **quintuple** (:math:`5 : 1`) the square on the radius :math:`db` of circle :math:`efghk`.
   4. Inscribe in the circle :math:`efghk` the regular pentagon :math:`efghk` (:just:`IV.11`) and the regular decagon by bisecting the five arcs :math:`ef, fg, gh, hk, ke` at their midpoints. Then the side of the hexagon inscribed in circle :math:`efghk` equals the radius :math:`db` (:just:`IV.15` Corollary).
   5. From the five vertices :math:`e, f, g, h, k` of the pentagon, erect five perpendiculars to the plane of the circle (:just:`XI.12`), each of height equal to the radius :math:`db` (the side of the hexagon), and join their upper endpoints to form a second parallel regular pentagon rotated by one decagonal arc (:math:`36^{\circ}`) relative to the lower pentagon.
   6. Joining the alternating vertices of the upper and lower pentagons gives ten lateral triangles forming a pentagonal antiprism (drum). For each lateral slant edge, its horizontal projection in the circle is the chord of one decagonal arc (:math:`s_{10}`), and its vertical rise is the radius (:math:`s_{6} = db`). By the :just:`penultimate of the first <I.47>` and the :just:`tenth of the thirteenth <XIII.10>` (:ref:`Chapter XXIV <compendio-cap_24-en>`):

      .. math::

         s_{6}^{2} + s_{10}^{2} = s_{5}^{2}

      Therefore all ten lateral slant edges equal the side :math:`s_{5}` of the pentagon :math:`efghk`, so the middle drum consists of **ten equilateral triangles** of side :math:`s_{5}`!

   7. Now erect the central axis through the centers of the two parallel circles, and extend it above the upper circle and below the lower circle by a segment equal to the **side of the decagon** (:math:`s_{10}`) at each pole. Joining the upper pole to the five vertices of the upper pentagon and the lower pole to the five vertices of the lower pentagon adds **five upper** and **five lower** triangles. Because the distance from each pole to the center of its adjacent circle is :math:`s_{10}` and the radius of the circle is :math:`s_{6}`, by :just:`I.47` and :just:`XIII.10` each of the ten polar edges again satisfies :math:`s_{10}^{2} + s_{6}^{2} = s_{5}^{2}`!
   8. Thus all **thirty edges** equal :math:`s_{5}`, and all **twenty faces** are equilateral triangles. Moreover, the total length of the axis from pole to pole is the height of the drum (:math:`s_{6}`) plus the two polar extensions (:math:`2\,s_{10}`):

      .. math::

         \text{Axis} = s_{6} + 2\,s_{10}

      By the :just:`ninth of the thirteenth <euclid:xiii.9>`, :math:`s_{6} + s_{10}` is divided in the :term:`Divine Proportion <divina-proportione>` with greater segment :math:`s_{6}`. Splitting the central hexagon segment :math:`s_{6}` at its midpoint gives two halves of length :math:`s_{10} + \frac{1}{2}s_{6}` symmetrically above and below the equatorial center; hence by the :just:`third of the thirteenth <euclid:xiii.3>` (:ref:`Chapter XI <compendio-cap_11-en>`) and the :just:`fourth of the second <euclid:ii.4>`, :math:`(s_{6} + 2\,s_{10})^{2} = 5\,s_{6}^{2} = 5\,db^{2} = ab^{2}`! Therefore the axis from pole to pole equals the sphere's diameter :math:`ab`, and all twelve vertices lie on the sphere.

   9. **Irrationality of the Edge**: If the diameter :math:`ab` of the sphere is assumed rational, then since :math:`ab^{2} = 5\,db^{2}`, the radius :math:`db` (:math:`s_{6}`) is rational only in square (:just:`X.Def.3`), and by the :just:`eleventh of the thirteenth <XIII.11>` (:ref:`Chapter XXIII <compendio-cap_23-en>`), the side :math:`s_{5}` of the pentagon—which is the edge of the :term:`ycocedron <icosahedron>`—is an irrational line called the **Minor** (*linea menore*, :just:`X.76`).

.. rubric:: Numerical Example

If the diameter of the sphere is :math:`10` (so its square is :math:`100`), the square on the radius :math:`db` of the pentagon's circle is one-fifth of :math:`100`, namely :math:`20` (:math:`db = \sqrt{20}`). By :just:`XIII.11`, the edge of the :term:`ycocedron <icosahedron>` is the Minor :math:`\sqrt{50 - \sqrt{500}}` (*radice universale de 50 men radice de 500*).

.. qed::
