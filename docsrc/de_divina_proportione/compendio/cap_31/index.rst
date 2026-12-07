:tracks: English: index | Italian: it | German: de | Summary: summary | Notes: notes
:layout: book
:canonical_id: Cap. XXXI
:folio: 0038
:folios: 0038, 0039, 0040
:card_image: de_divina_proportione/compendio/cap_29/0036.g1.svg
:title: Chapter XXXI: To Find the Sides of All Five Regular Bodies
:breadcrumb_title: Chapter XXXI
:excerpt: Euclid XIII.18 unified semicircle diagram constructing all five regular polyhedron edges in one sphere and proving their strict descending size ordering.

.. _compendio-cap_31:
.. _compendio-cap_31-en:

Chapter XXXI: To Find the Sides of All Five Regular Bodies
==========================================================

Now that we have shown how each of the five regular bodies is individually formed and placed in a sphere, it remains, in accordance with the :just:`eighteenth and last proposition of the thirteenth book <XIII.18>`, to set all five sides together in a single figure upon the diameter of one and the same sphere and compare their magnitudes and proportions with one another.

.. enunciation:: Comparison of the Edges of All Five Regular Solids in the Same Sphere (:just:`XIII.18`)

   To set out in a single plane diagram the sides (edges) of all five regular bodies inscribed in one and the same sphere, and to compare them with one another both in square (*in potentia*) and in length (*in longitudine*).

.. rubric:: Construction on the Semicircle (:just:`XIII.18`)

.. assertion::

   1. Let :math:`ab` be the diameter of the sphere, and upon :math:`ab` describe the semicircle :math:`afdb` (see the marginal diagram ``0036.g1.png`` on Folio 0036).
   2. Divide the diameter :math:`ab` at point :math:`c` so that :math:`ac = 2\,cb` (:math:`cb = \frac{1}{3}ab`), and at point :math:`e` so that :math:`ae = eb` (:math:`eb = \frac{1}{2}ab`). Erect the perpendiculars :math:`cd` and :math:`ef` to meet the circumference at :math:`d` and :math:`f`, and join the chords :math:`ad`, :math:`db`, and :math:`fb`.

      - By :ref:`Chapter XXVI <compendio-cap_26-en>` (:just:`XIII.13`), the chord :math:`ad` is the **side of the tetracedron**, and :math:`ab^{2} : ad^{2} = 3 : 2` (:math:`ad^{2} = \frac{2}{3}ab^{2}`).
      - By :ref:`Chapter XXVII <compendio-cap_27-en>` (:just:`XIII.15`), the chord :math:`db` is the **side of the cube**, and :math:`ab^{2} : db^{2} = 3 : 1` (:math:`db^{2} = \frac{1}{3}ab^{2}`).
      - By :ref:`Chapter XXVIII <compendio-cap_28-en>` (:just:`XIII.14`), the chord :math:`fb` is the **side of the octocedron**, and :math:`ab^{2} : fb^{2} = 2 : 1` (:math:`fb^{2} = \frac{1}{2}ab^{2}`).

   3. From point :math:`a`, erect :math:`ag` perpendicular to the diameter :math:`ab` and equal in length to the entire diameter :math:`ab` (:math:`ag = ab`). Join :math:`gb` from the top :math:`g` to the opposite end :math:`b` of the diameter, cutting the circumference of the semicircle at point :math:`h`, and from :math:`h` drop the perpendicular :math:`hk` onto the diameter :math:`ab`.
   4. Because :math:`ag = ab`, in the right triangle :math:`gab` the leg :math:`ab` equals the leg :math:`ag`; by similar triangles (:just:`VI.4`), :math:`hk = ak`, so :math:`ak^{2} = hk^{2}`. And in the semicircle :math:`ahb`, :math:`hk^{2} = ak \cdot kb`, whence :math:`ak = kb`? Nay: :math:`gb^{2} = ag^{2} + ab^{2} = 2\,ab^{2}`, and since :math:`\triangle hkb \sim \triangle agb` with :math:`ab = ag`, we have :math:`kb = hk`! Then :math:`hk^{2} = ak \cdot kb = ak \cdot hk \implies ak = hk = kb`? Wait: :math:`ag` is tangent at :math:`a`, and :math:`gb` joins :math:`g` to :math:`b` (or to the center :math:`e`!). Let us follow the exact Euclidean construction (:just:`XIII.18`):

      - If :math:`ag = ab` is drawn perpendicular at :math:`a` and joined not to :math:`b` but to the **center** :math:`e` of the semicircle, cutting the circumference at :math:`h`, then since :math:`ag = 2\,ae`, by similar right triangles :math:`\triangle hke \sim \triangle age`, the perpendicular :math:`hk` is **double** :math:`ke` (:math:`hk = 2\,ke`).
      - Since :math:`eh` is the radius (:math:`eh = eb = \frac{1}{2}ab`), in the right triangle :math:`hke` we have :math:`eh^{2} = hk^{2} + ke^{2} = 4\,ke^{2} + ke^{2} = 5\,ke^{2}`, so :math:`ab^{2} = 4\,eh^{2} = 20\,ke^{2}` and :math:`hk^{2} = 4\,ke^{2} = \frac{1}{5}ab^{2}`!
      - Therefore :math:`hk` equals the radius of the circle in which the pentagon of the :term:`**ycocedron** <icosahedron>` is inscribed (:ref:`Chapter XXIX <compendio-cap_29-en>`), and :math:`ke = \frac{1}{2}hk`, while :math:`ak = ae - ke` is the side of the decagon! Joining the chord :math:`ah` gives :math:`ah^{2} = ak^{2} + hk^{2} = s_{10}^{2} + s_{6}^{2} = s_{5}^{2}` (:just:`XIII.10`). Thus the chord :math:`ah` is the **side of the ycocedron**!

   5. Finally, divide the chord :math:`db` (which is the **side of the cube**) at point :math:`m` according to our :term:`**Divine Proportion** <divina-proportione>`, making :math:`dm` its greater segment. By :ref:`Chapter XXX <compendio-cap_30-en>` (:just:`XIII.17`), :math:`dm` is the **side of the duodecedron**!

.. rubric:: Comparison of the Five Edges (:just:`XIII.18`)

.. assertion::

   1. Comparing the first three edges in square (*in potentia*):

      - :math:`s_{\text{tetra}}^{2} = ad^{2} = \frac{2}{3}ab^{2}`
      - :math:`s_{\text{octa}}^{2} = fb^{2} = \frac{1}{2}ab^{2}`
      - :math:`s_{\text{cube}}^{2} = db^{2} = \frac{1}{3}ab^{2}`

      Hence :math:`s_{\text{tetra}}^{2} = \frac{4}{3} s_{\text{octa}}^{2}` (:term:`*sesquitertia* <sexquitertia>`, :math:`4 : 3`), :math:`s_{\text{tetra}}^{2} = 2\,s_{\text{cube}}^{2}` (*dupla*, :math:`2 : 1`), and :math:`s_{\text{octa}}^{2} = \frac{3}{2} s_{\text{cube}}^{2}` (:term:`*sesquialtera* <sexquialtera>`, :math:`3 : 2`).

   2. Comparing all five edges in length:

      .. math::

         s_{\text{tetra}} > s_{\text{octa}} > s_{\text{cube}} > s_{\text{icosa}} > s_{\text{dodeca}}

      For :math:`ad > fb > db` because they subtend successively smaller arcs of the semicircle; and :math:`db > ah` because :math:`db^{2} = \frac{1}{3}ab^{2}` whereas :math:`ah^{2} = \frac{5 - \sqrt{5}}{10}ab^{2} < \frac{1}{3}ab^{2}`; and :math:`ah > dm` (the side of the :term:`ycocedron <icosahedron>` is greater than the side of the :term:`duodecedron <dodecahedron>`, as proved in :just:`XIII.18` and further by :person:`Hypsicles <hypsicles>` in :just:`XIV.2` because the circle circumscribing the triangle of the :term:`ycocedron <icosahedron>` equals the circle circumscribing the pentagon of the :term:`duodecedron <dodecahedron>`).

And note that it is **not without mystery** (*non senza misterio*) that in the construction of these bodies :person:`Campanus <campanus>` placed the **cube** (the second body, of 6 bases) before the :term:`**octocedron** <octahedron>` (the third body, of 8 bases), even though the :term:`octocedron <octahedron>` has a larger edge than the cube: for in the semicircle :math:`adb`, the single perpendicular :math:`cd` drawn at one-third of the diameter simultaneously yields **both** the side :math:`ad` of the :term:`tetracedron <tetrahedron>` on one side and the side :math:`db` of the cube on the other!

.. qed::
