"""Exact 3D symbolic constructions and 5-layer SVGs for Leonardo's 60 polyhedra plates."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import sympy as sp
from geometor.polyhedra import (
    Point3D,
    Solid3D,
    build_catalog_solid,
    elevate,
    render_solid_svg,
    vacuate,
)

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)

CANONICAL_LAYERS = ("graphics", "highlights", "elements", "points", "labels")


@dataclass(frozen=True)
class Plate3DSpec:
    """Metadata and construction spec for one of Leonardo's 60 polyhedra plates."""

    plate_num: int
    folio: str
    title_latin: str
    title_en: str
    mode: str  # "solidum" or "vacuum"
    catalog_slug: str | None
    local_kind: str | None
    compendio_ref: str
    field_tex: str
    dual_desc: str
    note_en: str


def _regular_polygon_xy(n: int, radius: sp.Expr = sp.Integer(1)) -> list[tuple[sp.Expr, sp.Expr]]:
    """Return exact SymPy (x, y) vertices of a regular n-gon."""
    pts: list[tuple[sp.Expr, sp.Expr]] = []
    for k in range(n):
        ang = 2 * sp.pi * k / n
        pts.append((sp.simplify(radius * sp.cos(ang)), sp.simplify(radius * sp.sin(ang))))
    return pts


def build_regular_prism(n: int, *, radius: sp.Expr = sp.Integer(1), height: sp.Expr = sp.Rational(5, 2)) -> Solid3D:
    """Build an outward-oriented exact regular n-gonal prism centered at the origin."""
    hz = height / 2
    ring = _regular_polygon_xy(n, radius)
    verts = tuple(
        [Point3D(x, y, -hz) for x, y in ring] + [Point3D(x, y, hz) for x, y in ring]
    )
    bottom = tuple(reversed(range(n)))
    top = tuple(range(n, 2 * n))
    sides = tuple((i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n))
    return Solid3D(
        slug=f"prism-{n}",
        title=f"{n}-gonal Prism",
        vertices=verts,
        faces=(bottom, top) + sides,
    )


def build_regular_pyramid(n: int, *, radius: sp.Expr = sp.Integer(1), height: sp.Expr = sp.Rational(11, 4)) -> Solid3D:
    """Build an outward-oriented exact regular n-gonal pyramid centered on z."""
    z_base = -height / 3
    z_apex = 2 * height / 3
    ring = _regular_polygon_xy(n, radius)
    verts = tuple([Point3D(x, y, z_base) for x, y in ring] + [Point3D(sp.Integer(0), sp.Integer(0), z_apex)])
    apex_idx = n
    base = tuple(reversed(range(n)))
    sides = tuple((i, (i + 1) % n, apex_idx) for i in range(n))
    return Solid3D(
        slug=f"pyramid-{n}",
        title=f"{n}-gonal Pyramid",
        vertices=verts,
        faces=(base,) + sides,
    )


def build_scalene_triangular_pyramid() -> Solid3D:
    """Build an irregular (scalene) triangular pyramid (Plates LV-LVI)."""
    verts = (
        Point3D(sp.Rational(6, 5), sp.Rational(-1, 5), sp.Rational(-5, 6)),
        Point3D(sp.Rational(-1, 2), sp.Rational(6, 5), sp.Rational(-5, 6)),
        Point3D(sp.Rational(-4, 5), sp.Rational(-4, 5), sp.Rational(-5, 6)),
        Point3D(sp.Rational(1, 5), sp.Rational(1, 10), sp.Rational(3, 2)),
    )
    faces = ((0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3))
    return Solid3D(slug="scalene-tetrahedron", title="Scalene Triangular Pyramid", vertices=verts, faces=faces)


def build_dome_72_solid(*, meridians: int = 12, bands: int = 6, radius: sp.Expr = sp.Rational(7, 5)) -> Solid3D:
    """Build Pacioli's 72-base faceted latitude-longitude sphere (Plates XXXIX-XL, LIX)."""
    # bands latitudes split into bands intervals: north pole + (bands-1) rings + south pole
    # With meridians=12 and bands=6 -> 12 north tris + 4*12 quads + 12 south tris = 72 faces!
    verts_list: list[Point3D] = [Point3D(sp.Integer(0), sp.Integer(0), radius)]
    for b in range(1, bands):
        phi = sp.pi * b / bands
        z = sp.simplify(radius * sp.cos(phi))
        r_ring = sp.simplify(radius * sp.sin(phi))
        for m in range(meridians):
            theta = 2 * sp.pi * m / meridians
            verts_list.append(Point3D(sp.simplify(r_ring * sp.cos(theta)), sp.simplify(r_ring * sp.sin(theta)), z))
    south_idx = len(verts_list)
    verts_list.append(Point3D(sp.Integer(0), sp.Integer(0), -radius))

    faces_list: list[tuple[int, ...]] = []
    # North pole cap (12 triangles, outward normal)
    for m in range(meridians):
        m_next = (m + 1) % meridians
        faces_list.append((0, 1 + m, 1 + m_next))
    # Middle quad rings
    for b in range(bands - 2):
        r0 = 1 + b * meridians
        r1 = 1 + (b + 1) * meridians
        for m in range(meridians):
            m_next = (m + 1) % meridians
            faces_list.append((r0 + m, r1 + m, r1 + m_next, r0 + m_next))
    # South pole cap
    last_r = 1 + (bands - 2) * meridians
    for m in range(meridians):
        m_next = (m + 1) % meridians
        faces_list.append((south_idx, last_r + m_next, last_r + m))

    return Solid3D(
        slug=f"dome-{meridians * bands}",
        title=f"{meridians * bands}-Base Faceted Sphere",
        vertices=tuple(verts_list),
        faces=tuple(faces_list),
    )


def _wrap_5_layers(raw_svg: str, graphic_id: str) -> str:
    """Normalize svg3d output into strict 5-layer STANDARDS.md SVG."""
    root = ET.fromstring(raw_svg)
    root.set("class", "euclid-graphic")
    root.set("data-graphic-id", graphic_id)
    root.set("data-coord-space", "pixel")

    style_el: ET.Element | None = None
    hidden_children: list[ET.Element] = []
    face_children: list[ET.Element] = []
    for child in list(root):
        tag_local = child.tag.split("}", 1)[-1]
        if tag_local == "style":
            style_el = child
            css = child.text or ""
            if "--geom-bg" not in css:
                child.text = (
                    "\n    :root { --geom-bg: #ffffff; --geom-fg: #18181b; }\n"
                    "    @media (prefers-color-scheme: dark) { :root { --geom-bg: #1e1e20; --geom-fg: #d6cfc5; } }\n"
                    "    .euclid-graphic { background-color: var(--geom-bg); }\n"
                    + css
                )
        elif tag_local == "g":
            gid = child.get("id", "")
            if gid == "hidden-edges":
                hidden_children.extend(list(child))
            else:
                face_children.extend(list(child))
        root.remove(child)

    if style_el is not None:
        root.append(style_el)

    g_gfx = ET.SubElement(root, f"{{{SVG_NS}}}g", {"id": "graphics", "data-layer": "graphics"})
    for idx, el in enumerate(hidden_children):
        el.set("id", f"el-hid-{idx}")
        g_gfx.append(el)

    ET.SubElement(root, f"{{{SVG_NS}}}g", {"id": "highlights", "data-layer": "highlights", "style": "pointer-events: none;"})
    g_el = ET.SubElement(root, f"{{{SVG_NS}}}g", {"id": "elements", "data-layer": "elements"})
    for idx, el in enumerate(face_children):
        el.set("id", f"el-face-{idx}")
        g_el.append(el)
    ET.SubElement(root, f"{{{SVG_NS}}}g", {"id": "points", "data-layer": "points"})
    ET.SubElement(root, f"{{{SVG_NS}}}g", {"id": "labels", "data-layer": "labels"})

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    return ET.tostring(root, encoding="unicode") + "\n"


def _plate_specs() -> list[Plate3DSpec]:
    """Return exact specifications for all 60 polyhedra plates (plate_01..plate_60)."""
    # Ordered matching discover_plate_units -> en/plates/polyhedra/plate_01..plate_60
    defs: list[tuple] = [
        (1, "0187", "Tetraedron Planum Solidum", "Solid Tetrahedron", "solidum", "tetrahedron", None, "compendio-cap_26-en", r"\mathbb{Z}", "Self-dual", "The first Platonic solid: four equilateral triangles meeting three by three at four solid angles."),
        (2, "0189", "Tetraedron Planum Vacuum", "Hollow Tetrahedron", "vacuum", "tetrahedron", None, "compendio-cap_26-en", r"\mathbb{Z}", "Self-dual", "Skeletal open-frame construction of the regular tetrahedron displaying interior face bevels."),
        (3, "0191", "Tetraedron Abscisum Solidum", "Solid Truncated Tetrahedron", "solidum", "truncated-tetrahedron", None, "compendio-cap_48-en", r"\mathbb{Q}", "Triakis Tetrahedron", "Obtained by slicing each vertex at one-third edge length, yielding 4 hexagonal and 4 triangular bases."),
        (4, "0193", "Tetraedron Abscisum Vacuum", "Hollow Truncated Tetrahedron", "vacuum", "truncated-tetrahedron", None, "compendio-cap_48-en", r"\mathbb{Q}", "Triakis Tetrahedron", "Hollowed open-framework of the truncated tetrahedron revealing the interior symmetry of the 4 hexagons."),
        (5, "0195", "Tetraedron Elevatum Solidum", "Solid Elevated Tetrahedron", "solidum", "tetrahedron-elevatum", None, "compendio-cap_49-en", r"\mathbb{Q}", "Truncated Tetrahedron", "First stellation/augmentation formed by erecting regular tetrahedral pyramids on all four triangular faces."),
        (6, "0197", "Tetraedron Elevatum Vacuum", "Hollow Elevated Tetrahedron", "vacuum", "tetrahedron-elevatum", None, "compendio-cap_49-en", r"\mathbb{Q}", "Truncated Tetrahedron", "Openwork skeletal projection of the four exterior tetrahedral spires erected on the tetrahedral core."),
        (7, "0199", "Hexaedron Planum Solidum", "Solid Cube (Hexahedron)", "solidum", "hexahedron", None, "compendio-cap_27-en", r"\mathbb{Z}", "Octahedron", "The second Platonic solid: six equal square faces meeting three by three at eight orthogonal vertices."),
        (8, "0201", "Hexaedron Planum Vacuum", "Hollow Cube (Hexahedron)", "vacuum", "hexahedron", None, "compendio-cap_27-en", r"\mathbb{Z}", "Octahedron", "Leonardo's iconic hollow-frame cube demonstrating linear perspective through square apertures."),
        (9, "0203", "Hexaedron Abscisum Solidum", "Solid Cuboctahedron", "solidum", "cuboctahedron", None, "compendio-cap_48-en", r"\mathbb{Q}", "Rhombic Dodecahedron", "Formed by truncating the cube at edge midpoints (rectification), yielding 6 squares and 8 equilateral triangles."),
        (10, "0205", "Hexaedron Abscisum Vacuum", "Hollow Cuboctahedron", "vacuum", "cuboctahedron", None, "compendio-cap_48-en", r"\mathbb{Q}", "Rhombic Dodecahedron", "Skeletal cuboctahedron revealing the four mutually intersecting regular hexagonal great circles."),
        (11, "0207", "Hexaedron Elevatum Solidum", "Solid Elevated Cube", "solidum", "hexahedron-elevatum", None, "compendio-cap_49-en", r"\mathbb{Q}(\sqrt{2})", "Truncated Octahedron", "Formed by erecting six square pyramids on the faces of the cube (24 triangular faces)."),
        (12, "0209", "Hexaedron Elevatum Vacuum", "Hollow Elevated Cube", "vacuum", "hexahedron-elevatum", None, "compendio-cap_49-en", r"\mathbb{Q}(\sqrt{2})", "Truncated Octahedron", "Hollowed elevation of the cube with open triangular windows across all six pyramid caps."),
        (13, "0211", "Hexaedron Abscisum Elevatum Solidum", "Solid Elevated Cuboctahedron", "solidum", "cuboctahedron-elevatum", None, "compendio-cap_50-en", r"\mathbb{Q}", "Architectural augmentation", "Augmented cuboctahedron capped with square pyramids over its 6 squares and tetrahedra over its 8 triangles."),
        (14, "0217", "Hexaedron Abscisum Elevatum Vacuum", "Hollow Elevated Cuboctahedron", "vacuum", "cuboctahedron-elevatum", None, "compendio-cap_50-en", r"\mathbb{Q}", "Architectural augmentation", "Hollow skeletal framework of the 48-face augmented cuboctahedron."),
        (15, "0219", "Octaedron Planum Solidum", "Solid Octahedron", "solidum", "octahedron", None, "compendio-cap_28-en", r"\mathbb{Z}", "Cube (Hexahedron)", "The third Platonic solid: eight equilateral triangles meeting four by four at six vertices."),
        (16, "0221", "Octaedron Planum Vacuum", "Hollow Octahedron", "vacuum", "octahedron", None, "compendio-cap_28-en", r"\mathbb{Z}", "Cube (Hexahedron)", "Hollow skeletal octahedron revealing three orthogonal circumscribing squares."),
        (17, "0223", "Octaedron Abscisum Solidum", "Solid Truncated Octahedron", "solidum", "truncated-octahedron", None, "compendio-cap_50-en", r"\mathbb{Q}", "Tetrakis Hexahedron", "Archimedean 14-faced space-filling solid composed of 6 squares and 8 regular hexagons."),
        (18, "0225", "Octaedron Abscisum Vacuum", "Hollow Truncated Octahedron", "vacuum", "truncated-octahedron", None, "compendio-cap_50-en", r"\mathbb{Q}", "Tetrakis Hexahedron", "Hollowed Kelvin-cell framework exhibiting open hexagonal and square windows."),
        (19, "0227", "Octaedron Elevatum Solidum", "Solid Stella Octangula", "solidum", "stella-octangula", None, "compendio-cap_51-en", r"\mathbb{Z}", "Self-dual (compound)", "Compound of two interpenetrating regular tetrahedra formed by elevating all eight faces of the octahedron."),
        (20, "0229", "Octaedron Elevatum Vacuum", "Hollow Stella Octangula", "vacuum", "stella-octangula", None, "compendio-cap_51-en", r"\mathbb{Z}", "Self-dual (compound)", "Openwork compound of two interlocking hollow tetrahedra (Kepler's Stella Octangula)."),
        (21, "0231", "Icosaedron Planum Solidum", "Solid Icosahedron", "solidum", "icosahedron", None, "compendio-cap_29-en", r"\mathbb{Q}(\phi)", "Dodecahedron", "The fourth Platonic solid: twenty equilateral triangles governed by three mutually orthogonal golden rectangles."),
        (22, "0233", "Icosaedron Planum Vacuum", "Hollow Icosahedron", "vacuum", "icosahedron", None, "compendio-cap_29-en", r"\mathbb{Q}(\phi)", "Dodecahedron", "Hollow icosahedron revealing the golden-ratio diagonal planes across its twelve vertices."),
        (23, "0235", "Icosaedron Abscisum Solidum", "Solid Truncated Icosahedron", "solidum", "truncated-icosahedron", None, "compendio-cap_51-en", r"\mathbb{Q}(\phi)", "Pentakis Dodecahedron", "Thirty-two-faced Archimedean solid composed of 12 regular pentagons and 20 regular hexagons."),
        (24, "0237", "Icosaedron Abscisum Vacuum", "Hollow Truncated Icosahedron", "vacuum", "truncated-icosahedron", None, "compendio-cap_51-en", r"\mathbb{Q}(\phi)", "Pentakis Dodecahedron", "Skeletal truncated icosahedron displaying all pentagonal and hexagonal aperture frames."),
        (25, "0239", "Icosaedron Elevatum Solidum", "Solid Elevated Icosahedron", "solidum", "icosahedron-elevatum", None, "compendio-cap_52-en", r"\mathbb{Q}(\phi, \sqrt{2})", "Truncated Dodecahedron", "Formed by erecting regular tetrahedral pyramids upon all twenty faces of the icosahedron (60 faces)."),
        (26, "0241", "Icosaedron Elevatum Vacuum", "Hollow Elevated Icosahedron", "vacuum", "icosahedron-elevatum", None, "compendio-cap_52-en", r"\mathbb{Q}(\phi, \sqrt{2})", "Truncated Dodecahedron", "Hollowed 60-face elevated icosahedron exhibiting twenty open trihedral spires."),
        (27, "0243", "Dodecaedron Planum Solidum", "Solid Dodecahedron", "solidum", "dodecahedron", None, "compendio-cap_30-en", r"\mathbb{Q}(\phi)", "Icosahedron", "The fifth Platonic solid—image of the heavens—bounded by twelve regular pentagons governed by φ."),
        (28, "0245", "Dodecaedron Planum Vacuum", "Hollow Dodecahedron", "vacuum", "dodecahedron", None, "compendio-cap_30-en", r"\mathbb{Q}(\phi)", "Icosahedron", "Leonardo's hollow pentagonal dodecahedron exposing the interior diagonal cube structure."),
        (29, "0247", "Dodecaedron Abscisum Solidum", "Solid Icosidodecahedron", "solidum", "icosidodecahedron", None, "compendio-cap_52-en", r"\mathbb{Q}(\phi)", "Rhombic Triacontahedron", "Rectified dodecahedron/icosahedron bounded by 12 pentagons and 20 equilateral triangles along 6 great decagons."),
        (30, "0249", "Dodecaedron Abscisum Vacuum", "Hollow Icosidodecahedron", "vacuum", "icosidodecahedron", None, "compendio-cap_52-en", r"\mathbb{Q}(\phi)", "Rhombic Triacontahedron", "Hollow icosidodecahedron revealing its six central decagonal rings."),
        (31, "0251", "Dodecaedron Elevatum Solidum", "Solid Elevated Dodecahedron", "solidum", "dodecahedron-elevatum", None, "compendio-cap_53-en", r"\mathbb{Q}(\sqrt{5 - \sqrt{5}})", "Truncated Icosahedron", "Twelve pentagonal pyramids erected upon the faces of the dodecahedron (60 triangular faces)."),
        (32, "0253", "Dodecaedron Elevatum Vacuum", "Hollow Elevated Dodecahedron", "vacuum", "dodecahedron-elevatum", None, "compendio-cap_53-en", r"\mathbb{Q}(\sqrt{5 - \sqrt{5}})", "Truncated Icosahedron", "Openwork hollow framework of the 60-face elevated dodecahedron."),
        (33, "0255", "Dodecaedron Abscisum Elevatum Solidum", "Solid Elevated Icosidodecahedron", "solidum", "icosidodecahedron-elevatum", None, "compendio-cap_53-en", r"\mathbb{Q}(\sqrt{5 - \sqrt{5}}, \sqrt{2})", "Architectural augmentation", "120-face augmented solid crowning the 12 pentagons and 20 triangles of the icosidodecahedron."),
        (34, "0257", "Dodecaedron Abscisum Elevatum Vacuum", "Hollow Elevated Icosidodecahedron", "vacuum", "icosidodecahedron-elevatum", None, "compendio-cap_53-en", r"\mathbb{Q}(\sqrt{5 - \sqrt{5}}, \sqrt{2})", "Architectural augmentation", "Hollow skeletal 120-face elevated icosidodecahedron."),
        (35, "0259", "Vigintisex Basium Planum Solidum", "Solid Rhombicuboctahedron", "solidum", "rhombicuboctahedron", None, "compendio-cap_54-en", r"\mathbb{Q}(\sqrt{2})", "Deltoidal Icositetrahedron", "Pacioli's celebrated 26-base body (18 squares and 8 equilateral triangles), modeled by Leonardo as a glass lantern."),
        (36, "0261", "Vigintisex Basium Planum Vacuum", "Hollow Rhombicuboctahedron", "vacuum", "rhombicuboctahedron", None, "compendio-cap_54-en", r"\mathbb{Q}(\sqrt{2})", "Deltoidal Icositetrahedron", "Hollow frame of the 26-base rhombicuboctahedron demonstrating three orthogonal octagonal cross-sections."),
        (37, "0263", "Vigintisex Basium Elevatum Solidum", "Solid Elevated Rhombicuboctahedron", "solidum", None, "elev-rhombicuboctahedron", "compendio-cap_54-en", r"\mathbb{Q}(\sqrt{2})", "Architectural augmentation", "Constructed by elevating pyramids over all 18 square and 8 triangular faces of the rhombicuboctahedron (96 faces)."),
        (38, "0265", "Vigintisex Basium Elevatum Vacuum", "Hollow Elevated Rhombicuboctahedron", "vacuum", None, "elev-rhombicuboctahedron", "compendio-cap_54-en", r"\mathbb{Q}(\sqrt{2})", "Architectural augmentation", "Openwork skeletal elevation of the 96-face augmented rhombicuboctahedron."),
        (39, "0267", "Septuaginta Duarum Basium Solidum", "Solid 72-Base Architectural Sphere", "solidum", None, "dome-72", "compendio-cap_55-en", r"\mathbb{Q}(\sqrt{3})", "Architectural dome", "Seventy-two faceted architectural cupola of 12 meridian ribs across 6 latitude zones (48 quads + 24 polar triangles)."),
        (40, "0269", "Septuaginta Duarum Basium Vacuum", "Hollow 72-Base Architectural Sphere", "vacuum", None, "dome-72", "compendio-cap_55-en", r"\mathbb{Q}(\sqrt{3})", "Architectural dome", "Hollow rib-and-ring framework of the 72-base Brunelleschi-style architectural sphere."),
        (41, "0271", "Columna Laterata Triangula Solida", "Solid Triangular Prism", "solidum", None, "prism-3", "compendio-cap_59-en", r"\mathbb{Q}(\sqrt{3})", "Triangular Dipyramid", "Pacioli's corpus seratile (three-sided lateral column) bounded by 2 equilateral bases and 3 rectangles."),
        (42, "0273", "Columna Laterata Triangula Vacua", "Hollow Triangular Prism", "vacuum", None, "prism-3", "compendio-cap_59-en", r"\mathbb{Q}(\sqrt{3})", "Triangular Dipyramid", "Hollow open-frame triangular column exposing the interior triangular apertures."),
        (43, "0275", "Pyramis Laterata Triangula Solida", "Solid Triangular Pyramid", "solidum", None, "pyramid-3", "compendio-cap_65-en", r"\mathbb{Q}(\sqrt{3})", "Self-dual (topologically)", "Tall three-sided lateral pyramid rising from an equilateral triangle to an opposite apex."),
        (44, "0277", "Pyramis Laterata Triangula Vacua", "Hollow Triangular Pyramid", "vacuum", None, "pyramid-3", "compendio-cap_65-en", r"\mathbb{Q}(\sqrt{3})", "Self-dual (topologically)", "Hollow skeletal projection of the elongated three-sided pyramid."),
        (45, "0279", "Columna Laterata Quadrangula Solida", "Solid Quadrangular Prism", "solidum", None, "prism-4", "compendio-cap_60-en", r"\mathbb{Z}", "Square Dipyramid", "Four-sided lateral column on parallel square bases bounded laterally by 4 congruent rectangles."),
        (46, "0281", "Columna Laterata Quadrangula Vacua", "Hollow Quadrangular Prism", "vacuum", None, "prism-4", "compendio-cap_60-en", r"\mathbb{Z}", "Square Dipyramid", "Openwork four-sided prismatic column displaying interior rectangular openings."),
        (47, "0283", "Pyramis Laterata Quadrangula Solida", "Solid Quadrangular Pyramid", "solidum", "kepler-pyramid", None, "compendio-cap_65-en", r"\mathbb{Q}(\sqrt{\phi})", "Self-dual (topologically)", "Four-sided lateral pyramid over a square base, whose meridian cross-section encodes the Kepler right triangle."),
        (48, "0285", "Pyramis Laterata Quadrangula Solida (bis)", "Solid Quadrangular Pyramid (Duplicate Witness)", "solidum", "kepler-pyramid", None, "compendio-cap_65-en", r"\mathbb{Q}(\sqrt{\phi})", "Self-dual (topologically)", "Second witness impression of the solid quadrangular pyramid shown from an alternate azimuthal angle."),
        (49, "0287", "Pyramis Laterata Quadrangula Vacua", "Hollow Quadrangular Pyramid", "vacuum", "kepler-pyramid", None, "compendio-cap_65-en", r"\mathbb{Q}(\sqrt{\phi})", "Self-dual (topologically)", "Hollow skeletal four-sided pyramid showing open triangular faces and square base frame."),
        (50, "0289", "Columna Laterata Penthagona Solida", "Solid Pentagonal Prism", "solidum", None, "prism-5", "compendio-cap_61-en", r"\mathbb{Q}(\phi)", "Pentagonal Dipyramid", "Five-sided lateral column bounded by 2 parallel regular pentagons and 5 rectangular lateral faces."),
        (51, "0291", "Columna Laterata Penthagona Vacua", "Hollow Pentagonal Prism", "vacuum", None, "prism-5", "compendio-cap_61-en", r"\mathbb{Q}(\phi)", "Pentagonal Dipyramid", "Hollow five-sided prismatic column exposing interior pentagonal and rectangular apertures."),
        (52, "0293", "Pyramis Laterata Penthagona Solida", "Solid Pentagonal Pyramid", "solidum", "pentagonal-pyramid", None, "compendio-cap_65-en", r"\mathbb{Q}(\phi)", "Self-dual (topologically)", "Five-sided pyramid over a regular pentagonal base, forming the cap of the elevated dodecahedron."),
        (53, "0295", "Pyramis Laterata Penthagona Vacua", "Hollow Pentagonal Pyramid", "vacuum", "pentagonal-pyramid", None, "compendio-cap_65-en", r"\mathbb{Q}(\phi)", "Self-dual (topologically)", "Skeletal open-frame five-sided pyramid revealing interior perspective bevels."),
        (54, "0297", "Columna Laterata Exagona Solida", "Solid Hexagonal Prism", "solidum", None, "prism-6", "compendio-cap_61-en", r"\mathbb{Q}(\sqrt{3})", "Hexagonal Dipyramid", "Six-sided lateral column bounded by 2 regular hexagons and 6 rectangular lateral faces."),
        (55, "0299", "Columna Laterata Exagona Vacua", "Hollow Hexagonal Prism", "vacuum", None, "prism-6", "compendio-cap_61-en", r"\mathbb{Q}(\sqrt{3})", "Hexagonal Dipyramid", "Hollow six-sided hexagonal prism demonstrating open perspective framing."),
        (56, "0301", "Pyramis Laterata Triangula Inaequilatera Solida", "Solid Scalene Triangular Pyramid", "solidum", None, "scalene-pyramid", "compendio-cap_65-en", r"\mathbb{Q}", "Self-dual (topologically)", "Oblique triangular pyramid standing on an irregular scalene base (triangulus anisopleuros)."),
        (57, "0303", "Pyramis Laterata Triangula Inaequilatera Vacua", "Hollow Scalene Triangular Pyramid", "vacuum", None, "scalene-pyramid", "compendio-cap_65-en", r"\mathbb{Q}", "Self-dual (topologically)", "Hollow skeletal construction of the asymmetric scalene triangular pyramid."),
        (58, "0305", "Columna Rotunda Solida", "Solid Round Column (Cylinder)", "solidum", None, "cylinder-20", "compendio-cap_58-en", r"\mathbb{Q}(\cos\frac{\pi}{10})", "Limit of n-gonal prism", "Right circular cylinder generated by revolving a rectangle around its fixed vertical axis."),
        (59, "0307", "Pyramis Rotunda Solida", "Solid Round Pyramid (Cone)", "solidum", None, "cone-20", "compendio-cap_64-en", r"\mathbb{Q}(\cos\frac{\pi}{10})", "Limit of n-gonal pyramid", "Right circular cone traced by revolving a right triangle around one perpendicular leg."),
        (60, "0309", "Sphera Solida", "Solid Sphere", "solidum", None, "sphere-96", "compendio-cap_56-en", r"\mathbb{Q}(\cos\frac{\pi}{8}, \cos\frac{\pi}{6})", "Self-symmetric under SO(3)", "Perfect solid sphere generated by rotating a semicircle about its diameter, modeled via latitude-longitude tessellation."),
    ]
    return [Plate3DSpec(*row) for row in defs]


def build_solid_for_spec(
    spec: Plate3DSpec,
    *,
    aperture: sp.Expr | None = None,
    shell: sp.Expr | None = None,
) -> Solid3D:
    """Construct the exact symbolic Solid3D (solid or vacuated frame) for a plate spec."""
    if spec.catalog_slug is not None:
        base = build_catalog_solid(spec.catalog_slug)
    elif spec.local_kind == "elev-rhombicuboctahedron":
        base = elevate(build_catalog_solid("rhombicuboctahedron"))
    elif spec.local_kind == "dome-72":
        base = build_dome_72_solid(meridians=12, bands=6)
    elif spec.local_kind == "prism-3":
        base = build_regular_prism(3)
    elif spec.local_kind == "pyramid-3":
        base = build_regular_pyramid(3)
    elif spec.local_kind == "prism-4":
        base = build_regular_prism(4)
    elif spec.local_kind == "prism-5":
        base = build_regular_prism(5)
    elif spec.local_kind == "prism-6":
        base = build_regular_prism(6)
    elif spec.local_kind == "scalene-pyramid":
        base = build_scalene_triangular_pyramid()
    elif spec.local_kind == "cylinder-20":
        base = build_regular_prism(20)
    elif spec.local_kind == "cone-20":
        base = build_regular_pyramid(20)
    elif spec.local_kind == "sphere-96":
        base = build_dome_72_solid(meridians=16, bands=6)
    else:
        raise ValueError(f"Unknown polyhedron spec for plate_{spec.plate_num:02d}")

    if spec.mode == "vacuum":
        ap_val = aperture if aperture is not None else sp.Rational(3, 5)
        sh_val = shell if shell is not None else sp.Rational(4, 5)
        return vacuate(base, aperture=ap_val, shell=sh_val)
    return base


def load_calibrated_poses_manifest(poses_path: Path) -> dict[int, dict[str, Any]]:
    """Load calibrated camera pose dictionaries keyed by ``plate_num`` from ``poses.json``."""
    if not poses_path.is_file():
        return {}
    data = json.loads(poses_path.read_text(encoding="utf-8"))
    out: dict[int, dict[str, Any]] = {}
    for rec in data.get("plates", []):
        if rec.get("status") == "calibrated" and isinstance(rec.get("camera"), dict):
            out[int(rec["plate_num"])] = rec["camera"]
    return out


def generate_all_60_polyhedra_svgs(
    out_dir: Path,
    *,
    poses_path: Path | None = None,
    plate_nums: set[int] | None = None,
) -> list[tuple[Plate3DSpec, Solid3D, Path]]:
    """Render interactive 3D polyhedra SVGs into ``out_dir``, using calibrated poses when present."""
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved_poses = poses_path if poses_path is not None else out_dir.parent / "geneva_1498" / "poses.json"
    calibrated = load_calibrated_poses_manifest(resolved_poses)

    results: list[tuple[Plate3DSpec, Solid3D, Path]] = []
    for spec in _plate_specs():
        if plate_nums is not None and spec.plate_num not in plate_nums:
            continue
        cam = calibrated.get(spec.plate_num)
        if cam is not None:
            yaw = float(cam.get("yaw_deg", 32.0))
            pitch = float(cam.get("pitch_deg", 22.0))
            roll = float(cam.get("roll_deg", 0.0))
            dist = float(cam.get("camera_dist", 5.2))
            focal = float(cam.get("focal_length", 4.4))
            ap_expr = sp.Rational(float(cam["aperture"])).limit_denominator(20) if "aperture" in cam else None
            sh_expr = sp.Rational(float(cam["shell"])).limit_denominator(20) if "shell" in cam else None
            solid = build_solid_for_spec(spec, aperture=ap_expr, shell=sh_expr)
        else:
            yaw = 48.0 if spec.plate_num == 48 else 32.0
            pitch = 24.0 if spec.plate_num == 48 else 22.0
            roll = 0.0
            dist = 5.2
            focal = 4.4
            solid = build_solid_for_spec(spec)

        style = "woodcut_vacuum" if spec.mode == "vacuum" else "woodcut_solidum"
        raw = render_solid_svg(
            solid,
            yaw_deg=yaw,
            pitch_deg=pitch,
            roll_deg=roll,
            camera_dist=dist,
            focal_length=focal,
            width=380,
            height=360,
            style=style,
            show_hidden_edges=True,
            graphic_id=f"poly_{spec.plate_num:02d}",
        )
        wrapped = _wrap_5_layers(raw, f"poly_{spec.plate_num:02d}")
        dst = out_dir / f"poly_{spec.plate_num:02d}.svg"
        dst.write_text(wrapped, encoding="utf-8")
        results.append((spec, solid, dst))
    return results
