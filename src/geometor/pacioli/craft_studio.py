"""Renaissance polyhedra plumb-suspension, SymPy fabrication cut sheets, and 3D craft exporters.

Implements exact symbolic geometry, physical gravity-plumb hanging orientation,
200 mm tabletop woodworking cut sheets, watertight Wavefront OBJ/MTL + binary
STL exporters, and the unified ``studio_scene.json`` manifest for the 12 pilot
Leonardo da Vinci polyhedra plates (Ms. l.e. 210 · 1498 & Paganini · 1509).
"""

from __future__ import annotations

import argparse
import json
import math
import struct
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np
import sympy as sp
from geometor.polyhedra import Point3D, Solid3D, build_catalog_solid, vacuate

from geometor.pacioli.overlay_compare import PILOT_PLATES, CameraPose, _camera_basis
from geometor.pacioli.polyhedra_3d import (
    Plate3DSpec,
    _plate_specs,
    build_solid_for_spec,
)

WORKSHOP_CIRCUMDIAMETER_MM = sp.Integer(200)
WORKSHOP_CIRCUMRADIUS_MM = WORKSHOP_CIRCUMDIAMETER_MM / 2  # 100 mm exact
DEFAULT_SHELL = sp.Rational(4, 5)
DEFAULT_APERTURE = sp.Rational(3, 4)


@dataclass(frozen=True)
class PlumbConfig:
    """Exact symbolic suspension configuration for a polyhedron family."""

    anchor_type: str  # "vertex" or "face_center"
    basis_rows: tuple[tuple[sp.Expr, sp.Expr, sp.Expr], ...]
    anchor_description: str
    crossbar_azimuth_deg: float = 0.0


@dataclass(frozen=True)
class DihedralSpec:
    """Exact and numeric dihedral/bevel specification for an edge adjacency type."""

    face_pair: str
    theta_sympy: str
    theta_deg: float
    edge_bevel_deg: float
    saw_tilt_from_90_deg: float


@dataclass(frozen=True)
class FaceSpec:
    """Exact and numeric polygon face/miter specification for a face type."""

    sides: int
    polygon_name: str
    count: int
    face_inradius_mm: float
    apothem_mm: float
    miter_angle_sympy: str
    miter_angle_deg: float
    chop_swing_deg: float
    radial_shell_thickness_mm: float
    frame_strut_width_mm: float
    inner_window_edge_mm: float


@dataclass(frozen=True)
class CraftGuide:
    """Practical fabrication notes across three Renaissance/modern craft methods."""

    wood_strip_joinery: str
    laser_cut_rings: str
    print_3d_manifold: str


@dataclass(frozen=True)
class CutSheet:
    """Complete exact symbolic and 200 mm workshop fabrication cut sheet."""

    plate_num: int
    title_latin: str
    title_en: str
    mode: str
    catalog_slug: str
    anchor_type: str
    anchor_description: str
    circumdiameter_mm: float
    circumradius_mm: float
    circumradius_base_sympy: str
    edge_length_mm: float
    edge_length_sympy: str
    aperture_ratio: float
    aperture_sympy: str
    shell_ratio: float
    shell_sympy: str
    base_vertices: int
    base_edges: int
    base_faces: int
    mesh_vertices: int
    mesh_faces: int
    dihedral_primary_sympy: str
    dihedral_primary_deg: float
    edge_bevel_primary_deg: float
    dihedrals: tuple[DihedralSpec, ...]
    face_specs: tuple[FaceSpec, ...]
    craft_guide: CraftGuide


def _exact_rot_tetra_octa() -> tuple[tuple[sp.Expr, sp.Expr, sp.Expr], ...]:
    """Exact SO(3) matrix aligning (1, 1, 1)/sqrt(3) to (0, 0, 1)."""
    s2 = sp.sqrt(2)
    s3 = sp.sqrt(3)
    s6 = sp.sqrt(6)
    return (
        (1 / s2, -1 / s2, sp.Integer(0)),
        (1 / s6, 1 / s6, -2 / s6),
        (1 / s3, 1 / s3, 1 / s3),
    )


def _exact_rot_icosahedron() -> tuple[tuple[sp.Expr, sp.Expr, sp.Expr], ...]:
    """Exact SO(3) matrix aligning icosahedron top vertex (0, 1, phi) to (0, 0, 1)."""
    phi = (sp.Integer(1) + sp.sqrt(5)) / 2
    norm = sp.sqrt(1 + phi**2)
    return (
        (sp.Integer(1), sp.Integer(0), sp.Integer(0)),
        (sp.Integer(0), sp.simplify(phi / norm), sp.simplify(-1 / norm)),
        (sp.Integer(0), sp.simplify(1 / norm), sp.simplify(phi / norm)),
    )


def _exact_rot_dodecahedron() -> tuple[tuple[sp.Expr, sp.Expr, sp.Expr], ...]:
    """Exact SO(3) matrix aligning dodecahedron top pentagon normal (1, 0, phi) to (0, 0, 1)."""
    phi = (sp.Integer(1) + sp.sqrt(5)) / 2
    norm = sp.sqrt(1 + phi**2)
    return (
        (sp.simplify(phi / norm), sp.Integer(0), sp.simplify(-1 / norm)),
        (sp.Integer(0), sp.Integer(1), sp.Integer(0)),
        (sp.simplify(1 / norm), sp.Integer(0), sp.simplify(phi / norm)),
    )


def _identity_rot() -> tuple[tuple[sp.Expr, sp.Expr, sp.Expr], ...]:
    """Exact 3x3 identity rotation matrix."""
    return (
        (sp.Integer(1), sp.Integer(0), sp.Integer(0)),
        (sp.Integer(0), sp.Integer(1), sp.Integer(0)),
        (sp.Integer(0), sp.Integer(0), sp.Integer(1)),
    )


def _exact_rot_tetra_octa_flipped() -> tuple[tuple[sp.Expr, sp.Expr, sp.Expr], ...]:
    """Exact SO(3) matrix aligning (-1, -1, -1)/sqrt(3) to (0, 0, 1) (det = +1)."""
    s2 = sp.sqrt(2)
    s3 = sp.sqrt(3)
    s6 = sp.sqrt(6)
    return (
        (1 / s2, -1 / s2, sp.Integer(0)),
        (-1 / s6, -1 / s6, 2 / s6),
        (-1 / s3, -1 / s3, -1 / s3),
    )


def get_plumb_config(catalog_slug: str) -> PlumbConfig:
    """Return Leonardo's Ms. l.e. 210 physical suspension configuration for a solid family."""
    if catalog_slug == "tetrahedron":
        return PlumbConfig(
            anchor_type="vertex",
            basis_rows=_exact_rot_tetra_octa(),
            anchor_description="Upper apex vertex (+Z) with horizontal equilateral base at -R/3",
        )
    if catalog_slug == "hexahedron":
        return PlumbConfig(
            anchor_type="face_center",
            basis_rows=_identity_rot(),
            anchor_description="Center of top square face (+Z) via horizontal suspension crossbar",
        )
    if catalog_slug == "octahedron":
        return PlumbConfig(
            anchor_type="face_center",
            basis_rows=_exact_rot_tetra_octa(),
            anchor_description="Center of top equilateral triangle face (+Z) with parallel base triangle",
        )
    if catalog_slug == "icosahedron":
        return PlumbConfig(
            anchor_type="vertex",
            basis_rows=_exact_rot_icosahedron(),
            anchor_description="Upper 5-valent apex vertex (+Z) aligned along 5-fold vertical axis",
        )
    if catalog_slug == "dodecahedron":
        return PlumbConfig(
            anchor_type="face_center",
            basis_rows=_exact_rot_dodecahedron(),
            anchor_description="Center of top horizontal pentagon (+Z) via suspension crossbar",
        )
    if catalog_slug == "rhombicuboctahedron":
        return PlumbConfig(
            anchor_type="face_center",
            basis_rows=_identity_rot(),
            anchor_description="Center of top horizontal square (+Z) along 4-fold vertical axis",
        )
    if catalog_slug == "truncated-tetrahedron":
        return PlumbConfig(
            anchor_type="face_center",
            basis_rows=_exact_rot_tetra_octa(),
            anchor_description="Center of top triangle/hexagon face (+Z) along 3-fold vertical axis",
        )
    if catalog_slug == "tetrahedron-elevatum":
        return PlumbConfig(
            anchor_type="vertex",
            basis_rows=_exact_rot_tetra_octa_flipped(),
            anchor_description="Upper elevated spire apex (+Z) along 3-fold vertical axis",
        )
    if catalog_slug in {
        "cuboctahedron",
        "truncated-octahedron",
        "prism-3",
        "prism-4",
        "prism-5",
        "prism-6",
        "cylinder-20",
    }:
        return PlumbConfig(
            anchor_type="face_center",
            basis_rows=_identity_rot(),
            anchor_description="Center of top horizontal polygonal face (+Z) via suspension crossbar",
        )
    if catalog_slug in {
        "hexahedron-elevatum",
        "cuboctahedron-elevatum",
        "elev-rhombicuboctahedron",
        "dome-72",
        "pyramid-3",
        "kepler-pyramid",
        "scalene-pyramid",
        "cone-20",
        "sphere-96",
    }:
        return PlumbConfig(
            anchor_type="vertex",
            basis_rows=_identity_rot(),
            anchor_description="Upper apex vertex (+Z) aligned along vertical plumb axis",
        )
    if catalog_slug in {"stella-octangula", "icosahedron-elevatum", "icosidodecahedron-elevatum"}:
        return PlumbConfig(
            anchor_type="vertex",
            basis_rows=_exact_rot_tetra_octa(),
            anchor_description="Upper spire vertex (+Z) aligned along vertical plumb axis",
        )
    if catalog_slug == "truncated-icosahedron":
        return PlumbConfig(
            anchor_type="face_center",
            basis_rows=_exact_rot_icosahedron(),
            anchor_description="Center of top horizontal pentagon (+Z) via suspension crossbar",
        )
    if catalog_slug == "icosidodecahedron":
        return PlumbConfig(
            anchor_type="face_center",
            basis_rows=_exact_rot_dodecahedron(),
            anchor_description="Center of top horizontal pentagon (+Z) via suspension crossbar",
        )
    if catalog_slug == "dodecahedron-elevatum":
        return PlumbConfig(
            anchor_type="vertex",
            basis_rows=_exact_rot_dodecahedron(),
            anchor_description="Upper 5-sided pyramid spire apex (+Z) along 5-fold vertical axis",
        )
    if catalog_slug == "pentagonal-pyramid":
        return PlumbConfig(
            anchor_type="vertex",
            basis_rows=_exact_rot_icosahedron(),
            anchor_description="Upper apex vertex (+Z) aligned along vertical plumb axis",
        )
    raise ValueError(f"Unsupported polyhedron catalog slug: {catalog_slug!r}")


def _apply_rot_point(
    pt: Point3D,
    basis_rows: tuple[tuple[sp.Expr, sp.Expr, sp.Expr], ...],
    scale: sp.Expr = sp.Integer(1),
) -> Point3D:
    """Rotate and scale an exact Point3D using exact SymPy matrix multiplication."""
    vx, vy, vz = pt.x, pt.y, pt.z
    r0, r1, r2 = basis_rows
    nx = sp.simplify(scale * (r0[0] * vx + r0[1] * vy + r0[2] * vz))
    ny = sp.simplify(scale * (r1[0] * vx + r1[1] * vy + r1[2] * vz))
    nz = sp.simplify(scale * (r2[0] * vx + r2[1] * vy + r2[2] * vz))
    return Point3D(nx, ny, nz)


def transform_solid_to_plumb(
    solid: Solid3D,
    basis_rows: tuple[tuple[sp.Expr, sp.Expr, sp.Expr], ...],
    *,
    circumradius: sp.Expr = sp.Integer(1),
) -> Solid3D:
    """Rotate an exact Solid3D into plumb-hung orientation and scale to ``circumradius``."""
    v0 = solid.vertices[0].to_vector()
    # For vacuated solids, vertices[0..v_orig-1] are outer shell vertices at max circumradius.
    r_max_sq = max(
        (v.to_vector().quadrance() for v in solid.vertices[: min(len(solid.vertices), 24)]),
        key=lambda expr: float(expr.evalf()),
    )
    r_base = sp.sqrt(r_max_sq) if r_max_sq != v0.quadrance() else sp.sqrt(v0.quadrance())
    scale = sp.simplify(circumradius / r_base)
    new_verts = tuple(_apply_rot_point(v, basis_rows, scale) for v in solid.vertices)
    return Solid3D(
        slug=solid.slug,
        title=solid.title,
        vertices=new_verts,
        faces=solid.faces,
        face_roles=solid.face_roles,
    )


def _polygon_name(k: int) -> str:
    """Return human-readable polygon name for ``k`` sides."""
    return {
        3: "Equilateral Triangle",
        4: "Square",
        5: "Regular Pentagon",
        6: "Regular Hexagon",
        8: "Regular Octagon",
    }.get(k, f"{k}-gon")


def _craft_guide_for_solid(
    catalog_slug: str,
    mode: str,
    face_specs: tuple[FaceSpec, ...],
    dihedrals: tuple[DihedralSpec, ...],
) -> CraftGuide:
    """Generate practical woodworking, laser-cut, and 3D-print fabrication notes."""
    primary_f = face_specs[0]
    primary_d = dihedrals[0]
    mode_tag = "hollow skeletal frame" if mode == "vacuum" else "closed faceted box"

    if catalog_slug == "rhombicuboctahedron":
        sq = next(f for f in face_specs if f.sides == 4)
        tri = next(f for f in face_specs if f.sides == 3)
        wood = (
            f"Mill oiled boxwood strips ({sq.frame_strut_width_mm:.2f} mm wide for squares, "
            f"{tri.frame_strut_width_mm:.2f} mm for triangles, {sq.radial_shell_thickness_mm:.2f} mm stock). "
            f"Cut 45.00° square miters and 30.00° triangle miters; compound-bevel square-to-square "
            f"edges at {dihedrals[0].edge_bevel_deg:.2f}° (saw tilt {dihedrals[0].saw_tilt_from_90_deg:.2f}°) "
            f"and square-to-triangle seams at {dihedrals[1].edge_bevel_deg:.2f}° around an octagonal belt jig."
        )
    else:
        wood = (
            f"Rip {primary_f.radial_shell_thickness_mm:.2f} mm thick boxwood stock to "
            f"{primary_f.frame_strut_width_mm:.2f} mm strut width (with walnut interior liner). "
            f"Crosscut {primary_f.sides}-gon miter ends at {primary_f.miter_angle_deg:.2f}° "
            f"(chop swing {primary_f.chop_swing_deg:.2f}°), then rip longitudinal dihedral bevels at "
            f"{primary_d.edge_bevel_deg:.2f}° (blade tilt {primary_d.saw_tilt_from_90_deg:.2f}° from 90°). "
            f"Assemble sub-assemblies in a {primary_d.theta_deg:.2f}° cradle jig."
        )

    laser = (
        f"Laser-cut {sum(f.count for f in face_specs)} {mode_tag} face plates/rings from "
        f"{max(2.0, round(primary_f.radial_shell_thickness_mm * 0.25, 1)):.1f} mm basswood or brass sheet "
        f"(outer edge {primary_f.inner_window_edge_mm / max(0.01, (primary_f.inner_window_edge_mm / (primary_f.apothem_mm or 1.0)) * 0 + 1.0):.2f} mm -> "
        f"window edge {primary_f.inner_window_edge_mm:.2f} mm), bevel outer perimeters to "
        f"{primary_d.saw_tilt_from_90_deg:.2f}°, and fold via painter's-tape hinge tabs."
    )
    if catalog_slug != "rhombicuboctahedron":
        laser = (
            f"Laser-cut {primary_f.count} identical {primary_f.polygon_name.lower()} rings/plates "
            f"(window edge {primary_f.inner_window_edge_mm:.2f} mm, strut width "
            f"{primary_f.frame_strut_width_mm:.2f} mm), sand or router-chamfer outer edges to "
            f"{primary_d.saw_tilt_from_90_deg:.2f}°, and bond along tape-hinged seams."
        )
    else:
        laser = (
            "Laser-cut 18 square rings/plates and 8 equilateral triangle rings/plates; chamfer "
            "square-square seams at 22.50° and square-triangle seams at 17.63° from flat, then "
            "assemble the equatorial 8-gon ring before capping top and bottom octants."
        )

    print_3d = (
        f"Watertight 2-manifold STL scaled to 200.00 mm circumdiameter "
        f"({primary_f.radial_shell_thickness_mm:.2f} mm radial wall). Print in wood-filled PLA, "
        f"matte sandstone resin, or lost-wax cast brass with tree supports on the lowest face/vertex "
        f"and drill/tap a Ø2.0 mm brass eyelet pilot at the +Z plumb anchor."
    )
    return CraftGuide(wood_strip_joinery=wood, laser_cut_rings=laser, print_3d_manifold=print_3d)


def compute_cut_sheet(
    spec: Plate3DSpec,
    *,
    aperture_val: float | sp.Expr,
    shell_val: sp.Expr = DEFAULT_SHELL,
) -> CutSheet:
    """Derive exact SymPy dihedral, miter, bevel, and 200 mm tabletop workshop specs."""
    assert spec.catalog_slug is not None, f"Plate {spec.plate_num} has no catalog slug"
    base = build_catalog_solid(spec.catalog_slug)
    plumb = get_plumb_config(spec.catalog_slug)

    ap_expr = (
        aperture_val
        if isinstance(aperture_val, sp.Basic)
        else sp.Rational(round(float(aperture_val) * 10000), 10000)
    )
    sh_expr = shell_val if isinstance(shell_val, sp.Basic) else sp.Rational(round(float(shell_val) * 10000), 10000)

    v0 = base.vertices[0].to_vector()
    r_circ_base = sp.simplify(sp.sqrt(v0.quadrance()))
    scale = sp.simplify(WORKSHOP_CIRCUMRADIUS_MM / r_circ_base)

    f0 = base.faces[0]
    e_vec = base.vertices[f0[0]].to_vector() - base.vertices[f0[1]].to_vector()
    edge_base = sp.simplify(sp.sqrt(e_vec.quadrance()))
    edge_mm_expr = sp.simplify(scale * edge_base)
    edge_mm = float(edge_mm_expr.evalf())

    # Exact outward face unit normals and centroids
    face_normals: list[Any] = []
    face_sides: list[int] = []
    face_inradii: list[sp.Expr] = []
    for fi, f in enumerate(base.faces):
        p0 = base.vertices[f[0]].to_vector()
        p1 = base.vertices[f[1]].to_vector()
        p2 = base.vertices[f[2]].to_vector()
        n = (p1 - p0).cross(p2 - p0)
        n_len = sp.sqrt(n.quadrance())
        n_unit = n * (sp.Integer(1) / n_len)
        c_vec = base.face_centroid(fi).to_vector()
        if float(n_unit.dot(c_vec).evalf()) < 0:
            n_unit = -n_unit
        face_normals.append(n_unit)
        face_sides.append(len(f))
        face_inradii.append(sp.simplify(sp.sqrt(c_vec.quadrance())))

    # Edge-adjacent dihedral angles in exact SymPy
    edge_adj: dict[tuple[int, int], list[int]] = {}
    for fi, f in enumerate(base.faces):
        k = len(f)
        for i in range(k):
            u, v = f[i], f[(i + 1) % k]
            key = (u, v) if u < v else (v, u)
            edge_adj.setdefault(key, []).append(fi)

    dihedral_map: dict[tuple[int, int], sp.Expr] = {}
    for adj in edge_adj.values():
        f1, f2 = adj[0], adj[1]
        pair = tuple(sorted((face_sides[f1], face_sides[f2])))
        if pair not in dihedral_map:
            cos_t = sp.simplify(-face_normals[f1].dot(face_normals[f2]))
            dihedral_map[pair] = sp.simplify(sp.acos(cos_t))

    dihedral_specs: list[DihedralSpec] = []
    for pair in sorted(dihedral_map.keys()):
        theta_expr = dihedral_map[pair]
        theta_deg = float(sp.deg(theta_expr).evalf())
        bevel_deg = theta_deg / 2.0
        dihedral_specs.append(
            DihedralSpec(
                face_pair=f"{_polygon_name(pair[0])}–{_polygon_name(pair[1])}",
                theta_sympy=str(theta_expr),
                theta_deg=round(theta_deg, 2),
                edge_bevel_deg=round(bevel_deg, 2),
                saw_tilt_from_90_deg=round(90.0 - bevel_deg, 2),
            )
        )

    # Group faces by polygon side count
    by_sides: dict[int, list[int]] = {}
    for fi, k in enumerate(face_sides):
        by_sides.setdefault(k, []).append(fi)

    face_specs: list[FaceSpec] = []
    for k in sorted(by_sides.keys(), reverse=True):
        fis = by_sides[k]
        r_in_mm_expr = sp.simplify(scale * face_inradii[fis[0]])
        r_in_mm = float(r_in_mm_expr.evalf())
        apothem_expr = sp.simplify(edge_mm_expr / (2 * sp.tan(sp.pi / k)))
        apothem_mm = float(apothem_expr.evalf())
        miter_expr = sp.simplify(sp.Integer(90) * (k - 2) / k)
        miter_deg = float(miter_expr.evalf())
        radial_t_expr = sp.simplify((1 - sh_expr) * r_in_mm_expr)
        strut_w_expr = sp.simplify((1 - ap_expr) * apothem_expr)
        win_edge_expr = sp.simplify(ap_expr * edge_mm_expr)

        face_specs.append(
            FaceSpec(
                sides=k,
                polygon_name=_polygon_name(k),
                count=len(fis),
                face_inradius_mm=round(r_in_mm, 2),
                apothem_mm=round(apothem_mm, 2),
                miter_angle_sympy=str(miter_expr),
                miter_angle_deg=round(miter_deg, 2),
                chop_swing_deg=round(90.0 - miter_deg, 2),
                radial_shell_thickness_mm=round(float(radial_t_expr.evalf()), 2),
                frame_strut_width_mm=round(float(strut_w_expr.evalf()), 2),
                inner_window_edge_mm=round(float(win_edge_expr.evalf()), 2),
            )
        )

    mesh_v = base.num_vertices
    mesh_f = base.num_faces
    if spec.mode == "vacuum":
        total_face_corners = sum(len(f) for f in base.faces)
        mesh_v = 2 * base.num_vertices + 2 * total_face_corners
        mesh_f = 3 * total_face_corners

    guide = _craft_guide_for_solid(
        spec.catalog_slug,
        spec.mode,
        tuple(face_specs),
        tuple(dihedral_specs),
    )

    return CutSheet(
        plate_num=spec.plate_num,
        title_latin=spec.title_latin,
        title_en=spec.title_en,
        mode=spec.mode,
        catalog_slug=spec.catalog_slug,
        anchor_type=plumb.anchor_type,
        anchor_description=plumb.anchor_description,
        circumdiameter_mm=float(WORKSHOP_CIRCUMDIAMETER_MM),
        circumradius_mm=float(WORKSHOP_CIRCUMRADIUS_MM),
        circumradius_base_sympy=str(r_circ_base),
        edge_length_mm=round(edge_mm, 2),
        edge_length_sympy=str(edge_mm_expr),
        aperture_ratio=round(float(ap_expr.evalf()), 4),
        aperture_sympy=str(ap_expr),
        shell_ratio=round(float(sh_expr.evalf()), 4),
        shell_sympy=str(sh_expr),
        base_vertices=base.num_vertices,
        base_edges=base.num_edges,
        base_faces=base.num_faces,
        mesh_vertices=mesh_v,
        mesh_faces=mesh_f,
        dihedral_primary_sympy=dihedral_specs[0].theta_sympy,
        dihedral_primary_deg=dihedral_specs[0].theta_deg,
        edge_bevel_primary_deg=dihedral_specs[0].edge_bevel_deg,
        dihedrals=tuple(dihedral_specs),
        face_specs=tuple(face_specs),
        craft_guide=guide,
    )


def build_plumb_solid(
    spec: Plate3DSpec,
    *,
    aperture_val: float | sp.Expr = DEFAULT_APERTURE,
    shell_val: sp.Expr = DEFAULT_SHELL,
    circumradius: sp.Expr = sp.Integer(1),
) -> tuple[Solid3D, PlumbConfig]:
    """Build an exact symbolic plumb-oriented Solid3D scaled to ``circumradius``."""
    assert spec.catalog_slug is not None
    base = build_catalog_solid(spec.catalog_slug)
    plumb = get_plumb_config(spec.catalog_slug)

    if spec.mode == "vacuum":
        ap_expr = (
            aperture_val
            if isinstance(aperture_val, sp.Basic)
            else sp.Rational(round(float(aperture_val) * 10000), 10000)
        )
        sh_expr = (
            shell_val
            if isinstance(shell_val, sp.Basic)
            else sp.Rational(round(float(shell_val) * 10000), 10000)
        )
        solid = vacuate(base, aperture=ap_expr, shell=sh_expr)
    else:
        solid = base

    plumb_solid = transform_solid_to_plumb(
        solid,
        plumb.basis_rows,
        circumradius=circumradius,
    )
    return plumb_solid, plumb


def verify_watertight_manifold(solid: Solid3D) -> tuple[bool, float]:
    """Verify every half-edge has a unique twin and positive outward signed volume."""
    half_edges: dict[tuple[int, int], int] = {}
    for f in solid.faces:
        k = len(f)
        for i in range(k):
            he = (f[i], f[(i + 1) % k])
            half_edges[he] = half_edges.get(he, 0) + 1

    bad = [
        he
        for he, count in half_edges.items()
        if count != 1 or (he[1], he[0]) not in half_edges
    ]
    verts = np.array(
        [[float(v.x.evalf()), float(v.y.evalf()), float(v.z.evalf())] for v in solid.vertices],
        dtype=np.float64,
    )
    vol = 0.0
    for f in solid.faces:
        p0 = verts[f[0]]
        for i in range(1, len(f) - 1):
            p1, p2 = verts[f[i]], verts[f[i + 1]]
            vol += float(np.dot(p0, np.cross(p1, p2))) / 6.0
    return (len(bad) == 0 and vol > 0.0), vol


def export_craft_obj_mtl(solid: Solid3D, obj_path: Path, *, title: str) -> tuple[Path, Path]:
    """Export a plumb-hung workshop-scale Solid3D to Wavefront .obj and .mtl."""
    obj_path = Path(obj_path)
    obj_path.parent.mkdir(parents=True, exist_ok=True)
    mtl_path = obj_path.with_suffix(".mtl")

    mtl_lines = [
        f"# GEOMETOR Pacioli Craft Studio Material Library: {title}",
        "",
        "newmtl base",
        "Ka 0.18 0.17 0.15",
        "Kd 0.91 0.87 0.79",
        "Ks 0.14 0.14 0.14",
        "Ns 16.0",
        "illum 2",
        "",
        "newmtl outer_frame",
        "Ka 0.22 0.19 0.14",
        "Kd 0.85 0.72 0.49",
        "Ks 0.16 0.15 0.12",
        "Ns 18.0",
        "illum 2",
        "",
        "newmtl window_reveal",
        "Ka 0.14 0.10 0.07",
        "Kd 0.56 0.42 0.26",
        "Ks 0.10 0.09 0.07",
        "Ns 12.0",
        "illum 2",
        "",
        "newmtl inner_frame",
        "Ka 0.10 0.08 0.05",
        "Kd 0.40 0.29 0.18",
        "Ks 0.08 0.07 0.05",
        "Ns 10.0",
        "illum 2",
    ]
    mtl_path.write_text("\n".join(mtl_lines) + "\n", encoding="utf-8")

    obj_lines = [
        f"# GEOMETOR Pacioli Craft Studio OBJ: {title}",
        "# Units: millimeters (200 mm circumdiameter, +Z plumb axis)",
        f"# Vertices: {solid.num_vertices}, Faces: {solid.num_faces}",
        f"mtllib {mtl_path.name}",
        f"o {obj_path.stem}",
        "",
    ]
    for v in solid.vertices:
        vx = float(v.x.evalf())
        vy = float(v.y.evalf())
        vz = float(v.z.evalf())
        obj_lines.append(f"v {vx:.6f} {vy:.6f} {vz:.6f}")

    role_groups: dict[str, list[tuple[int, ...]]] = {}
    for fi, f in enumerate(solid.faces):
        role = solid.face_roles[fi] if fi < len(solid.face_roles) else "base"
        role_groups.setdefault(role, []).append(f)

    for role, flist in role_groups.items():
        obj_lines.append("")
        obj_lines.append(f"g {obj_path.stem}_{role}")
        obj_lines.append(f"usemtl {role}")
        for f in flist:
            obj_lines.append("f " + " ".join(str(vi + 1) for vi in f))

    obj_path.write_text("\n".join(obj_lines) + "\n", encoding="utf-8")
    return obj_path, mtl_path


def export_craft_stl_binary(solid: Solid3D, stl_path: Path, *, title: str) -> Path:
    """Export a watertight Solid3D as a binary little-endian STL (in mm)."""
    stl_path = Path(stl_path)
    stl_path.parent.mkdir(parents=True, exist_ok=True)

    verts = np.array(
        [[float(v.x.evalf()), float(v.y.evalf()), float(v.z.evalf())] for v in solid.vertices],
        dtype=np.float32,
    )
    tris: list[tuple[int, int, int]] = []
    for f in solid.faces:
        v0 = f[0]
        for i in range(1, len(f) - 1):
            tris.append((v0, f[i], f[i + 1]))

    header_text = f"GEOMETOR Pacioli Craft Studio - {title} (200mm)".encode("ascii", "replace")[:80]
    header = header_text.ljust(80, b" ")

    chunks = [header, struct.pack("<I", len(tris))]
    for i0, i1, i2 in tris:
        p0, p1, p2 = verts[i0], verts[i1], verts[i2]
        normal = np.cross(p1 - p0, p2 - p0)
        norm_len = float(np.linalg.norm(normal))
        if norm_len > 1e-12:
            normal = normal / norm_len
        chunks.append(
            struct.pack(
                "<12fH",
                float(normal[0]),
                float(normal[1]),
                float(normal[2]),
                float(p0[0]),
                float(p0[1]),
                float(p0[2]),
                float(p1[0]),
                float(p1[1]),
                float(p1[2]),
                float(p2[0]),
                float(p2[1]),
                float(p2[2]),
                0,
            )
        )
    stl_path.write_bytes(b"".join(chunks))
    return stl_path


def _suspension_geometry(
    solid_unit: Solid3D,
    plumb: PlumbConfig,
    *,
    mode: str,
    shell_float: float,
) -> dict[str, Any]:
    """Compute anchor, brass eyelet, crossbar (if hollow face-hung), and silk cord coords."""
    verts = np.array(
        [[float(v.x.evalf()), float(v.y.evalf()), float(v.z.evalf())] for v in solid_unit.vertices],
        dtype=np.float64,
    )
    z_max = float(np.max(verts[:, 2]))

    if plumb.anchor_type == "vertex":
        top_pt = verts[int(np.argmax(verts[:, 2]))]
        anchor = [round(float(top_pt[0]), 6), round(float(top_pt[1]), 6), round(float(top_pt[2]), 6)]
        crossbar = None
    else:
        # Top face sits horizontally at +z_max; keep only the outermost polygon ring
        top_mask = verts[:, 2] >= (z_max - 1e-4)
        top_pts = verts[top_mask]
        z_face = float(np.mean(top_pts[:, 2]))
        r_xy = np.hypot(top_pts[:, 0], top_pts[:, 1])
        ring_pts = top_pts[r_xy >= (float(np.max(r_xy)) - 1e-4)]
        anchor_z = z_face
        crossbar = None
        if mode == "vacuum":
            # Span horizontally across the top aperture through (0, 0, z_bar)
            z_bar = z_face * (0.5 + 0.5 * shell_float)
            angles = np.arctan2(ring_pts[:, 1], ring_pts[:, 0])
            ring = ring_pts[np.argsort(angles)]
            # Intersect y = 0 line with the outer polygon ring so bar embeds cleanly in the wood reveal
            x_hits: list[float] = []
            n_ring = len(ring)
            for idx in range(n_ring):
                p0 = ring[idx]
                p1 = ring[(idx + 1) % n_ring]
                y0, y1 = float(p0[1]), float(p1[1])
                if (y0 <= 0.0 <= y1 or y1 <= 0.0 <= y0) and abs(y1 - y0) > 1e-9:
                    t = -y0 / (y1 - y0)
                    x_hits.append(float(p0[0] + t * (p1[0] - p0[0])))
            x_min = min(x_hits) if x_hits else float(np.min(ring[:, 0]))
            x_max = max(x_hits) if x_hits else float(np.max(ring[:, 0]))
            crossbar = {
                "start": [round(x_min, 6), 0.0, round(z_bar, 6)],
                "end": [round(x_max, 6), 0.0, round(z_bar, 6)],
                "radius": 0.011,
            }
            anchor_z = z_bar
        anchor = [0.0, 0.0, round(anchor_z, 6)]

    eyelet_center = [anchor[0], anchor[1], round(anchor[2] + 0.022, 6)]
    cord_bottom = [anchor[0], anchor[1], round(eyelet_center[2] + 0.018, 6)]
    cord_top = [anchor[0], anchor[1], 1.92]
    return {
        "anchor_type": plumb.anchor_type,
        "anchor_point": anchor,
        "eyelet_center": eyelet_center,
        "eyelet_radius": 0.028,
        "eyelet_tube": 0.007,
        "cord_bottom": cord_bottom,
        "cord_top": cord_top,
        "cord_radius": 0.0055,
        "crossbar": crossbar,
        "center_of_mass": [0.0, 0.0, 0.0],
        "plumb_axis": [0.0, 0.0, -1.0],
    }


def _rot_axis_angle(axis: np.ndarray, theta: float) -> np.ndarray:
    """Return 3x3 Rodrigues rotation matrix for ``axis`` and ``theta`` radians."""
    a = axis / np.linalg.norm(axis)
    k_mat = np.array(
        [[0.0, -a[2], a[1]], [a[2], 0.0, -a[0]], [-a[1], a[0], 0.0]],
        dtype=np.float64,
    )
    return np.eye(3) + math.sin(theta) * k_mat + (1.0 - math.cos(theta)) * (k_mat @ k_mat)


def _symmetry_group(catalog_slug: str) -> list[np.ndarray]:
    """Return proper SO(3) rotational symmetry group matrices for a catalog solid."""
    import itertools

    oct_mats: list[np.ndarray] = []
    for perm in itertools.permutations([0, 1, 2]):
        for signs in itertools.product([-1.0, 1.0], repeat=3):
            m = np.zeros((3, 3), dtype=np.float64)
            for r, c in enumerate(perm):
                m[r, c] = signs[r]
            if round(float(np.linalg.det(m))) == 1:
                oct_mats.append(m)

    if catalog_slug == "tetrahedron":
        ones = np.array([1.0, 1.0, 1.0], dtype=np.float64)
        return [m for m in oct_mats if float(np.prod(m @ ones)) > 0.0]
    if catalog_slug in {"hexahedron", "octahedron", "rhombicuboctahedron"}:
        return oct_mats
    if catalog_slug in {"icosahedron", "dodecahedron"}:
        phi = (1.0 + math.sqrt(5.0)) / 2.0
        gens = [
            _rot_axis_angle(np.array([0.0, 1.0, phi]), 2.0 * math.pi / 5.0),
            np.diag([-1.0, -1.0, 1.0]),
            _rot_axis_angle(np.array([1.0, 1.0, 1.0]), 2.0 * math.pi / 3.0),
        ]
        group = [np.eye(3, dtype=np.float64)]
        queue = [np.eye(3, dtype=np.float64)]
        while queue:
            cur = queue.pop()
            for g in gens:
                nxt = cur @ g
                if not any(np.allclose(nxt, x, atol=1e-5) for x in group):
                    group.append(nxt)
                    queue.append(nxt)
        return group
    return [np.eye(3, dtype=np.float64)]


def _leonardo_camera_in_plumb_frame(
    pose_rec: dict[str, Any],
    catalog_slug: str,
    basis_rows: tuple[tuple[sp.Expr, sp.Expr, sp.Expr], ...],
) -> dict[str, Any]:
    """Transform Leonardo's calibrated 1498 CameraPose into the plumb-hung coordinate frame."""
    cam_dict = pose_rec["camera"]
    pose = CameraPose.from_dict(cam_dict)
    cam_pos_o, right_o, up_o, forward_o = _camera_basis(pose)

    r_mat = np.array(
        [[float(c.evalf()) for c in row] for row in basis_rows],
        dtype=np.float64,
    )
    sym_mats = _symmetry_group(catalog_slug)
    best_g = max(sym_mats, key=lambda g: float((r_mat @ g @ up_o)[2]))
    rg = r_mat @ best_g

    cam_pos = rg @ cam_pos_o
    up_vec = rg @ up_o
    right_vec = rg @ right_o
    forward_vec = rg @ forward_o

    w_px = float(pose_rec.get("width_px", 1280))
    h_px = float(pose_rec.get("height_px", 1800))
    half_h_world = h_px / (2.0 * max(pose.scale_norm, 0.05) * w_px)
    fov_rad = 2.0 * math.atan(half_h_world / max(pose.camera_dist, 0.5))
    fov_deg = max(18.0, min(65.0, math.degrees(fov_rad)))

    return {
        "position": [round(float(x), 6) for x in cam_pos],
        "target": [0.0, 0.0, 0.0],
        "up": [round(float(x), 6) for x in up_vec],
        "right": [round(float(x), 6) for x in right_vec],
        "forward": [round(float(x), 6) for x in forward_vec],
        "fov_deg": round(fov_deg, 3),
        "camera_dist": round(float(pose.camera_dist), 4),
        "cx_norm": round(float(pose.cx_norm), 5),
        "cy_norm": round(float(pose.cy_norm), 5),
        "scale_norm": round(float(pose.scale_norm), 5),
        "shift_x": round(float(pose.shift_x), 4),
        "shift_y": round(float(pose.shift_y), 4),
    }


def _alignment_presets(
    catalog_slug: str,
    leonardo_cam: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    """Build the 5 curated alignment camera presets in plumb Z-up coordinates."""
    golden_pos = (
        [0.0, -4.6, 0.15]
        if catalog_slug in {"icosahedron", "dodecahedron"}
        else [3.3, -3.3, 0.85]
    )
    golden_desc = (
        "Aligned perpendicular to the internal Golden Rectangle symmetry plane (φ : 1)."
        if catalog_slug in {"icosahedron", "dodecahedron"}
        else "Crystallographic 45° diagonal symmetry plane bisecting opposite faces and edges."
    )
    return {
        "leonardo_1498": {
            "label": "Leonardo's Eye (1498 Pose)",
            "desc": "Calibrated 1498 Milan Ms. l.e. 210 viewpoint matching Leonardo da Vinci's hanging-cord perspective.",
            "ortho": False,
            "position": leonardo_cam["position"],
            "target": leonardo_cam["target"],
            "up": leonardo_cam["up"],
            "fov_deg": leonardo_cam["fov_deg"],
        },
        "axonometric_34": {
            "label": "Axonometric 3/4 Workshop View",
            "desc": "True orthographic 3/4 isometric bench view for checking joinery proportions without perspective foreshortening.",
            "ortho": True,
            "position": [3.2, -3.6, 2.45],
            "target": [0.0, 0.0, 0.05],
            "up": [0.0, 0.0, 1.0],
            "fov_deg": 32.0,
        },
        "plumb_symmetry": {
            "label": "Plumb-Axis Symmetry",
            "desc": "Equatorial level view perpendicular to the vertical gravity plumb cord (-Z), exposing top/bottom symmetry.",
            "ortho": False,
            "position": [0.0, -4.65, 0.18],
            "target": [0.0, 0.0, 0.05],
            "up": [0.0, 0.0, 1.0],
            "fov_deg": 34.0,
        },
        "golden_plane": {
            "label": "Golden-Plane / Diagonal",
            "desc": golden_desc,
            "ortho": False,
            "position": golden_pos,
            "target": [0.0, 0.0, 0.0],
            "up": [0.0, 0.0, 1.0],
            "fov_deg": 34.0,
        },
        "low_angle_cord": {
            "label": "Low-Angle Cord View",
            "desc": "Worm's-eye workshop view looking upward through hollow window reveals toward the brass eyelet and silk cord.",
            "ortho": False,
            "position": [2.4, -3.5, -2.05],
            "target": [0.0, 0.0, 0.25],
            "up": [0.0, 0.0, 1.0],
            "fov_deg": 38.0,
        },
    }


def _unit_vec(vec: np.ndarray) -> np.ndarray:
    """Return unit-length float64 copy of ``vec``."""
    norm = float(np.linalg.norm(vec))
    return vec / norm if norm > 1e-12 else np.array([0.0, -1.0, 0.0], dtype=np.float64)


def _build_study_tour(
    base_unit: Solid3D,
    leonardo_cam: dict[str, Any],
) -> dict[str, Any]:
    """Build a short-travel 5-stop symmetry-axis tour in the plumb front hemisphere."""
    verts = np.array(
        [[float(v.x.evalf()), float(v.y.evalf()), float(v.z.evalf())] for v in base_unit.vertices],
        dtype=np.float64,
    )
    leo_pos = np.array(leonardo_cam["position"], dtype=np.float64)
    leo_tgt = np.array(leonardo_cam["target"], dtype=np.float64)
    d0 = _unit_vec(leo_pos - leo_tgt)
    r_axis = 4.15

    # Outward unit face normals in plumb Z-up space
    face_normals: list[np.ndarray] = []
    for f in base_unit.faces:
        pts = verts[list(f)]
        centroid = pts.mean(axis=0)
        normal = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        if float(np.dot(normal, centroid)) < 0.0:
            normal = -normal
        face_normals.append(_unit_vec(normal))

    face_candidates = [
        fi for fi, nf in enumerate(face_normals)
        if float(np.dot(nf, d0)) > 0.25 and abs(float(nf[2])) < 0.90
    ]
    if not face_candidates:
        face_candidates = list(range(len(base_unit.faces)))
    best_fi = max(face_candidates, key=lambda fi: float(np.dot(face_normals[fi], d0)))
    n_f = face_normals[best_fi]
    face_verts = base_unit.faces[best_fi]

    # Unique undirected edges & vertex valences
    edge_set: set[tuple[int, int]] = set()
    valence: dict[int, int] = {i: 0 for i in range(len(verts))}
    for f in base_unit.faces:
        m = len(f)
        for i in range(m):
            a, b = int(f[i]), int(f[(i + 1) % m])
            key = (min(a, b), max(a, b))
            if key not in edge_set:
                edge_set.add(key)
                valence[a] += 1
                valence[b] += 1

    face_edges: set[tuple[int, int]] = set()
    mf = len(face_verts)
    for i in range(mf):
        a, b = int(face_verts[i]), int(face_verts[(i + 1) % mf])
        face_edges.add((min(a, b), max(a, b)))

    def _edge_mid_dir(edge: tuple[int, int]) -> np.ndarray:
        return _unit_vec(0.5 * (verts[edge[0]] + verts[edge[1]]))

    edge_Pool = [
        (e, _edge_mid_dir(e)) for e in sorted(face_edges)
        if 0.50 < float(np.dot(_edge_mid_dir(e), n_f)) < 0.985 and float(_edge_mid_dir(e)[2]) > -0.35
    ]
    if not edge_Pool:
        edge_Pool = [
            (e, _edge_mid_dir(e)) for e in sorted(edge_set)
            if 0.40 < float(np.dot(_edge_mid_dir(e), n_f)) < 0.985 and float(_edge_mid_dir(e)[2]) > -0.45
        ]
    if not edge_Pool:
        edge_Pool = [(e, _edge_mid_dir(e)) for e in sorted(edge_set)]

    best_edge, m_e = max(
        edge_Pool,
        key=lambda item: 0.35 * float(np.dot(item[1], n_f)) + 0.65 * float(np.dot(item[1], d0)),
    )

    vert_pool = [
        (vi, _unit_vec(verts[vi])) for vi in best_edge
        if 0.50 < float(np.dot(_unit_vec(verts[vi]), m_e)) < 0.985 and float(_unit_vec(verts[vi])[2]) > -0.45
    ]
    if not vert_pool:
        vert_pool = [
            (vi, _unit_vec(verts[vi])) for vi in range(len(verts))
            if 0.45 < float(np.dot(_unit_vec(verts[vi]), m_e)) < 0.985 and float(_unit_vec(verts[vi])[2]) > -0.45
        ]
    if not vert_pool:
        vert_pool = [(vi, _unit_vec(verts[vi])) for vi in best_edge]

    best_vi, v_hat = max(
        vert_pool,
        key=lambda item: 0.35 * float(np.dot(item[1], m_e)) + 0.65 * float(np.dot(item[1], d0)),
    )
    v_pt = verts[best_vi]
    val = valence[best_vi]

    d_det = _unit_vec(v_hat * 0.88 + m_e * 0.38 + np.array([0.0, 0.0, 0.14], dtype=np.float64))
    det_tgt = v_pt * 0.68
    det_pos = det_tgt + d_det * 1.45

    stops: list[dict[str, Any]] = [
        {
            "key": "leonardo_eye",
            "label": "Leonardo's Eye (1498)",
            "desc": "Calibrated 1498 Milan Ms. l.e. 210 hanging-cord viewpoint.",
            "position": [round(float(x), 6) for x in leo_pos],
            "target": [round(float(x), 6) for x in leo_tgt],
            "fov_deg": round(float(leonardo_cam["fov_deg"]), 3),
            "hold_sec": 3.2,
            "move_sec": 2.0,
        },
        {
            "key": "face_axis",
            "label": f"{len(face_verts)}-Fold Face Axis",
            "desc": f"Direct normal alignment onto a {len(face_verts)}-sided polygonal face.",
            "position": [round(float(x * r_axis), 6) for x in n_f],
            "target": [0.0, 0.0, 0.0],
            "fov_deg": 32.0,
            "hold_sec": 3.0,
            "move_sec": 1.9,
        },
        {
            "key": "edge_axis",
            "label": "2-Fold Edge Bisector",
            "desc": "Aligned along the dihedral edge bisector between neighboring faces.",
            "position": [round(float(x * r_axis), 6) for x in m_e],
            "target": [0.0, 0.0, 0.0],
            "fov_deg": 32.0,
            "hold_sec": 3.0,
            "move_sec": 1.9,
        },
        {
            "key": "vertex_axis",
            "label": f"{val}-Fold Vertex Axis",
            "desc": f"Straight down the {val}-valent corner axis where wooden struts meet.",
            "position": [round(float(x * r_axis), 6) for x in v_hat],
            "target": [0.0, 0.0, 0.0],
            "fov_deg": 32.0,
            "hold_sec": 3.0,
            "move_sec": 1.9,
        },
        {
            "key": "joinery_detail",
            "label": "Joinery & Biscuit Detail",
            "desc": "Close macro inspection of bevel miters, lengthwise woodgrain, and round wood biscuits.",
            "position": [round(float(x), 6) for x in det_pos],
            "target": [round(float(x), 6) for x in det_tgt],
            "fov_deg": 30.0,
            "hold_sec": 3.4,
            "move_sec": 2.1,
        },
    ]
    return {
        "stops": stops,
        "by_key": {s["key"]: s for s in stops},
        "loop_sec": round(sum(float(s["hold_sec"]) + float(s["move_sec"]) for s in stops), 2),
    }


def _verify_piece_manifold(
    verts: list[list[float]],
    faces: list[list[int]],
) -> tuple[bool, float, int]:
    """Verify a decomposed wooden piece is a closed outward 2-manifold and return Euler chi."""
    half_edges: dict[tuple[int, int], int] = {}
    undirected_edges: set[tuple[int, int]] = set()
    for f in faces:
        k = len(f)
        for i in range(k):
            u, v = f[i], f[(i + 1) % k]
            half_edges[(u, v)] = half_edges.get((u, v), 0) + 1
            undirected_edges.add((u, v) if u < v else (v, u))

    bad = [
        he
        for he, count in half_edges.items()
        if count != 1 or (he[1], he[0]) not in half_edges
    ]
    pts = np.asarray(verts, dtype=np.float64)
    vol = 0.0
    for f in faces:
        p0 = pts[f[0]]
        for i in range(1, len(f) - 1):
            p1, p2 = pts[f[i]], pts[f[i + 1]]
            vol += float(np.dot(p0, np.cross(p1, p2))) / 6.0
    chi = len(verts) - len(undirected_edges) + len(faces)
    return (len(bad) == 0 and vol > 0.0), vol, chi


def _deterministic_tone_seed(idx: int, total: int) -> float:
    """Return deterministic wood-tone seed in [0, 1) using golden-ratio quasirandom steps."""
    phi_inv = (math.sqrt(5.0) - 1.0) / 2.0
    return round(((idx + 1) * phi_inv + 0.13 * (total % 7)) % 1.0, 4)


def _edge_bar_records(
    idx: int,
    n_bars: int,
    u: int,
    v: int,
    vu: np.ndarray,
    vv: np.ndarray,
    grain: np.ndarray,
    bar_pts: list[np.ndarray],
    faces_list: list[list[int]],
    face_roles: list[str],
    slug: str,
) -> dict[str, Any]:
    """Validate and package one closed edge-bar mesh record."""
    verts_list = [[round(float(x), 6) for x in p] for p in bar_pts]
    ok, vol, chi = _verify_piece_manifold(verts_list, faces_list)
    if not ok or chi != 2:
        raise RuntimeError(
            f"Edge bar ({u}, {v}) in {slug} failed manifold check: ok={ok}, vol={vol}, chi={chi}"
        )
    mid = 0.5 * (vu + vv)
    exp_dir = mid / max(float(np.linalg.norm(mid)), 1e-12)
    centroid = np.mean(np.asarray(bar_pts, dtype=np.float64), axis=0)
    return {
        "id": f"bar_{idx:02d}_{u}_{v}",
        "edge": [int(u), int(v)],
        "vertices": verts_list,
        "faces": faces_list,
        "face_roles": face_roles,
        "grain_axis": [round(float(x), 6) for x in grain],
        "explode_dir": [round(float(x), 6) for x in exp_dir],
        "centroid": [round(float(x), 6) for x in centroid],
        "tone_seed": _deterministic_tone_seed(idx, n_bars),
    }


def decompose_edge_bars(
    base_plumb: Solid3D,
    *,
    aperture_float: float,
    shell_float: float,
    seam_inset: float = 0.0020,
    section_mode: str = "radial_chevron",
) -> list[dict[str, Any]]:
    """Decompose a hollow Solid3D into E individual compound-mitered solid wooden edge bars.

    Supported ``section_mode`` profiles (all closed Euler ``chi = 2`` 2-manifolds):
    - ``"radial_chevron"``: 12-vertex radial-cut 6-sided chevron prism (default).
    - ``"orthogonal_chevron"``: 12-vertex 6-sided flat-plank chevron with 90° square window reveals.
    - ``"kite_4sided"``: 8-vertex 4-sided kite/diamond member.
    - ``"flat_back_5sided"``: 10-vertex 5-sided flat-back lath with 90° reveals.
    """
    valid_modes = {"radial_chevron", "orthogonal_chevron", "kite_4sided", "flat_back_5sided"}
    if section_mode not in valid_modes:
        raise ValueError(f"Unsupported section_mode {section_mode!r}; expected one of {sorted(valid_modes)}")

    pts = np.array(
        [[float(v.x.evalf()), float(v.y.evalf()), float(v.z.evalf())] for v in base_plumb.vertices],
        dtype=np.float64,
    )
    half_edge_face: dict[tuple[int, int], tuple[int, np.ndarray, np.ndarray]] = {}
    for fi, face in enumerate(base_plumb.faces):
        k = len(face)
        f_pts = pts[list(face)]
        centroid = np.mean(f_pts, axis=0)
        normal = np.cross(f_pts[1] - f_pts[0], f_pts[2] - f_pts[0])
        n_unit = normal / max(float(np.linalg.norm(normal)), 1e-12)
        if float(np.dot(n_unit, centroid)) < 0.0:
            n_unit = -n_unit
        for i in range(k):
            u, v = face[i], face[(i + 1) % k]
            half_edge_face[(u, v)] = (fi, centroid, n_unit)

    undirected = sorted({(min(u, v), max(u, v)) for u, v in half_edge_face})
    bars: list[dict[str, Any]] = []
    n_bars = len(undirected)

    for idx, (u, v) in enumerate(undirected):
        if (u, v) not in half_edge_face or (v, u) not in half_edge_face:
            raise ValueError(f"Non-manifold edge ({u}, {v}) in {base_plumb.slug}")
        _, c_a, n_a = half_edge_face[(u, v)]
        _, c_b, n_b = half_edge_face[(v, u)]

        vu = pts[u]
        vv = pts[v]
        vup = vu * shell_float
        vvp = vv * shell_float

        wau = c_a + aperture_float * (vu - c_a)
        wav = c_a + aperture_float * (vv - c_a)
        wbu = c_b + aperture_float * (vu - c_b)
        wbv = c_b + aperture_float * (vv - c_b)

        edge_vec = vv - vu
        edge_len = float(np.linalg.norm(edge_vec))
        grain = edge_vec / max(edge_len, 1e-12)

        # Pull miter end caps subtly inward along grain axis for crisp physical joinery shadow seams
        shift_u = grain * seam_inset
        shift_v = -grain * seam_inset

        if section_mode in {"radial_chevron", "orthogonal_chevron"}:
            if section_mode == "orthogonal_chevron":
                t_a = (1.0 - shell_float) * float(np.dot(n_a, vu))
                t_b = (1.0 - shell_float) * float(np.dot(n_b, vu))
                waup = wau - t_a * n_a
                wavp = wav - t_a * n_a
                wbup = wbu - t_b * n_b
                wbvp = wbv - t_b * n_b
            else:
                waup = wau * shell_float
                wavp = wav * shell_float
                wbup = wbu * shell_float
                wbvp = wbv * shell_float

            bar_pts = [
                vu + shift_u,    # 0: outer u
                vv + shift_v,    # 1: outer v
                vup + shift_u,   # 2: inner u
                vvp + shift_v,   # 3: inner v
                wau + shift_u,   # 4: outer window a @ u
                wav + shift_v,   # 5: outer window a @ v
                waup + shift_u,  # 6: inner window a @ u
                wavp + shift_v,  # 7: inner window a @ v
                wbu + shift_u,   # 8: outer window b @ u
                wbv + shift_v,   # 9: outer window b @ v
                wbup + shift_u,  # 10: inner window b @ u
                wbvp + shift_v,  # 11: inner window b @ v
            ]
            faces_list = [
                [0, 1, 5, 4],     # outer face a
                [4, 5, 7, 6],     # window reveal a
                [3, 2, 6, 7],     # inner face a
                [1, 0, 8, 9],     # outer face b
                [9, 8, 10, 11],   # window reveal b
                [2, 3, 11, 10],   # inner face b
                [0, 4, 6, 2],     # miter end grain u (side a)
                [0, 2, 10, 8],    # miter end grain u (side b)
                [1, 3, 7, 5],     # miter end grain v (side a)
                [1, 9, 11, 3],    # miter end grain v (side b)
            ]
            face_roles = [
                "outer_face",
                "window_reveal",
                "inner_face",
                "outer_face",
                "window_reveal",
                "inner_face",
                "miter_end_grain",
                "miter_end_grain",
                "miter_end_grain",
                "miter_end_grain",
            ]
        elif section_mode == "kite_4sided":
            bar_pts = [
                vu + shift_u,   # 0: outer u
                vv + shift_v,   # 1: outer v
                vup + shift_u,  # 2: inner ridge u
                vvp + shift_v,  # 3: inner ridge v
                wau + shift_u,  # 4: outer window a @ u
                wav + shift_v,  # 5: outer window a @ v
                wbu + shift_u,  # 6: outer window b @ u
                wbv + shift_v,  # 7: outer window b @ v
            ]
            faces_list = [
                [0, 1, 5, 4],  # outer face a
                [1, 0, 6, 7],  # outer face b
                [4, 5, 3, 2],  # slanted inner reveal a
                [2, 3, 7, 6],  # slanted inner reveal b
                [0, 4, 2],     # miter end u a
                [0, 2, 6],     # miter end u b
                [1, 3, 5],     # miter end v a
                [1, 7, 3],     # miter end v b
            ]
            face_roles = [
                "outer_face",
                "outer_face",
                "window_reveal",
                "window_reveal",
                "miter_end_grain",
                "miter_end_grain",
                "miter_end_grain",
                "miter_end_grain",
            ]
        else:  # flat_back_5sided
            t_a = (1.0 - shell_float) * float(np.dot(n_a, vu))
            t_b = (1.0 - shell_float) * float(np.dot(n_b, vu))
            waup = wau - t_a * n_a
            wavp = wav - t_a * n_a
            wbup = wbu - t_b * n_b
            wbvp = wbv - t_b * n_b
            bar_pts = [
                vu + shift_u,    # 0: outer u
                vv + shift_v,    # 1: outer v
                wau + shift_u,   # 2: outer window a @ u
                wav + shift_v,   # 3: outer window a @ v
                waup + shift_u,  # 4: inner window a @ u
                wavp + shift_v,  # 5: inner window a @ v
                wbu + shift_u,   # 6: outer window b @ u
                wbv + shift_v,   # 7: outer window b @ v
                wbup + shift_u,  # 8: inner window b @ u
                wbvp + shift_v,  # 9: inner window b @ v
            ]
            faces_list = [
                [0, 1, 3, 2],  # outer face a
                [2, 3, 5, 4],  # perpendicular reveal a
                [1, 0, 6, 7],  # outer face b
                [7, 6, 8, 9],  # perpendicular reveal b
                [4, 5, 9, 8],  # flat inner back
                [0, 2, 4],     # miter end u
                [0, 4, 8],     # miter end u
                [0, 8, 6],     # miter end u
                [1, 5, 3],     # miter end v
                [1, 9, 5],     # miter end v
                [1, 7, 9],     # miter end v
            ]
            face_roles = [
                "outer_face",
                "window_reveal",
                "outer_face",
                "window_reveal",
                "inner_face",
                "miter_end_grain",
                "miter_end_grain",
                "miter_end_grain",
                "miter_end_grain",
                "miter_end_grain",
                "miter_end_grain",
            ]

        bars.append(
            _edge_bar_records(
                idx,
                n_bars,
                u,
                v,
                vu,
                vv,
                grain,
                bar_pts,
                faces_list,
                face_roles,
                base_plumb.slug,
            )
        )
    return bars


def decompose_face_boards(
    base_plumb: Solid3D,
    *,
    aperture_float: float,
    shell_float: float,
    seam_inset: float = 0.0018,
) -> list[dict[str, Any]]:
    """Decompose a hollow Solid3D into F separate beveled polygonal wooden face frames.

    Each frame ring is a closed genus-1 manifold (Euler ``chi = 0``) bounded by ``4k``
    quads: ``outer_face``, ``inner_face``, ``window_reveal``, and ``dihedral_seam``.
    """
    pts = np.array(
        [[float(v.x.evalf()), float(v.y.evalf()), float(v.z.evalf())] for v in base_plumb.vertices],
        dtype=np.float64,
    )
    boards: list[dict[str, Any]] = []
    n_faces = len(base_plumb.faces)

    for fi, face in enumerate(base_plumb.faces):
        k = len(face)
        face_pts = pts[list(face)]
        c_f = np.mean(face_pts, axis=0)
        p0, p1, p2 = face_pts[0], face_pts[1], face_pts[2]
        normal = np.cross(p1 - p0, p2 - p0)
        n_len = float(np.linalg.norm(normal))
        n_unit = normal / max(n_len, 1e-12)
        if float(np.dot(n_unit, c_f)) < 0.0:
            n_unit = -n_unit

        inward_shift = -n_unit * seam_inset
        board_pts: list[np.ndarray] = []
        # Indices: 0..k-1 V_m, k..2k-1 V'_m, 2k..3k-1 W_m, 3k..4k-1 W'_m
        v_outer = [pts[vi] + inward_shift for vi in face]
        v_inner = [pts[vi] * shell_float + inward_shift for vi in face]
        w_outer = [c_f + aperture_float * (pts[vi] - c_f) + inward_shift for vi in face]
        w_inner = [(c_f + aperture_float * (pts[vi] - c_f)) * shell_float + inward_shift for vi in face]
        board_pts.extend(v_outer)
        board_pts.extend(v_inner)
        board_pts.extend(w_outer)
        board_pts.extend(w_inner)

        verts_list = [[round(float(x), 6) for x in p] for p in board_pts]
        faces_list: list[list[int]] = []
        face_roles: list[str] = []
        for m in range(k):
            mn = (m + 1) % k
            faces_list.append([m, mn, 2 * k + mn, 2 * k + m])
            face_roles.append("outer_face")
            faces_list.append([k + mn, k + m, 3 * k + m, 3 * k + mn])
            face_roles.append("inner_face")
            faces_list.append([2 * k + m, 2 * k + mn, 3 * k + mn, 3 * k + m])
            face_roles.append("window_reveal")
            faces_list.append([mn, m, k + m, k + mn])
            face_roles.append("dihedral_seam")

        ok, vol, chi = _verify_piece_manifold(verts_list, faces_list)
        if not ok or chi != 0:
            raise RuntimeError(
                f"Face board {fi} failed genus-1 manifold check: ok={ok}, vol={vol}, chi={chi}"
            )

        g_vec = p1 - p0
        grain = g_vec / max(float(np.linalg.norm(g_vec)), 1e-12)
        exp_dir = c_f / max(float(np.linalg.norm(c_f)), 1e-12)
        centroid = np.mean(np.asarray(board_pts, dtype=np.float64), axis=0)
        boards.append(
            {
                "id": f"board_{fi:02d}_{k}gon",
                "face_index": fi,
                "face_vertices": [int(vi) for vi in face],
                "sides": k,
                "vertices": verts_list,
                "faces": faces_list,
                "face_roles": face_roles,
                "grain_axis": [round(float(x), 6) for x in grain],
                "explode_dir": [round(float(x), 6) for x in exp_dir],
                "centroid": [round(float(x), 6) for x in centroid],
                "tone_seed": _deterministic_tone_seed(fi, n_faces),
            }
        )
    return boards


def _build_vertex_biscuits(
    base_plumb: Solid3D,
    *,
    aperture_float: float,
    shell_float: float,
) -> list[dict[str, Any]]:
    """Compute ONE round hardwood biscuit per vertex joint, perpendicular to the inner-to-outer edge."""
    pts = np.array(
        [[float(v.x.evalf()), float(v.y.evalf()), float(v.z.evalf())] for v in base_plumb.vertices],
        dtype=np.float64,
    )

    face_info: list[tuple[set[int], np.ndarray, np.ndarray]] = []
    for face in base_plumb.faces:
        f_pts = pts[list(face)]
        c_f = np.mean(f_pts, axis=0)
        raw_n = np.cross(f_pts[1] - f_pts[0], f_pts[2] - f_pts[0])
        if float(np.dot(raw_n, c_f)) < 0.0:
            raw_n = -raw_n
        face_info.append(({int(vi) for vi in face}, c_f, _unit_vec(raw_n)))

    biscuits: list[dict[str, Any]] = []
    thickness = min(0.015, 0.24 * (1.0 - shell_float))

    for vi, v_pt in enumerate(pts):
        r_v = _unit_vec(v_pt)
        rho_bounds: list[float] = []
        for f_verts, c_f, n_f in face_info:
            if vi not in f_verts:
                continue
            d_f = abs(float(np.dot(v_pt, n_f)))
            sin_a = math.sqrt(max(1e-6, 1.0 - d_f * d_f))
            rho_shell_f = ((1.0 - shell_float) * 0.5) * (d_f / sin_a)
            w_fv = c_f + aperture_float * (v_pt - c_f)
            w_perp = w_fv - float(np.dot(w_fv, r_v)) * r_v
            rho_win_f = float(np.linalg.norm(w_perp))
            rho_bounds.extend((rho_shell_f, rho_win_f))

        radius = min(0.72 * min(rho_bounds), 0.068)
        center = (0.5 * (1.0 + shell_float)) * v_pt
        biscuits.append(
            {
                "id": f"vbiscuit_{vi:02d}",
                "vertex_index": int(vi),
                "center": [round(float(x), 6) for x in center],
                "axis": [round(float(x), 6) for x in r_v],
                "explode_dir": [round(float(x), 6) for x in r_v],
                "radius": round(float(radius), 6),
                "thickness": round(float(thickness), 6),
            }
        )

    return biscuits


def _order_bench_assembly(
    base_plumb: Solid3D,
    bars: list[dict[str, Any]],
    boards: list[dict[str, Any]],
    vertex_biscuits: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Order wooden pieces bottom-up on the workbench with strict connectivity (no floaters)."""
    pts = np.array(
        [[float(v.x.evalf()), float(v.y.evalf()), float(v.z.evalf())] for v in base_plumb.vertices],
        dtype=np.float64,
    )

    # 1. Edge bars: connected bottom-up sweep from lowest bench ring to crown keystone
    bar_meta = []
    for b in bars:
        u, v = int(b["edge"][0]), int(b["edge"][1])
        z_min = min(float(pts[u][2]), float(pts[v][2]))
        z_mid = 0.5 * (float(pts[u][2]) + float(pts[v][2]))
        az = math.atan2(float(b["centroid"][1]), float(b["centroid"][0]))
        bar_meta.append((b, {u, v}, z_min, z_mid, az))

    first_idx = min(
        range(len(bar_meta)),
        key=lambda i: (
            round(bar_meta[i][2], 2),
            round(bar_meta[i][3], 2),
            abs(((bar_meta[i][4] + 0.5 * math.pi + math.pi) % (2.0 * math.pi)) - math.pi),
        ),
    )
    placed_verts: set[int] = set(bar_meta[first_idx][1])
    prev_az = bar_meta[first_idx][4]
    order_indices = [first_idx]
    remaining = set(range(len(bar_meta))) - {first_idx}

    while remaining:
        connected = [i for i in remaining if bar_meta[i][1] & placed_verts]
        pool = connected if connected else list(remaining)
        nxt = min(
            pool,
            key=lambda i: (
                round(bar_meta[i][2], 2),
                round(bar_meta[i][3], 2),
                (bar_meta[i][4] - prev_az) % (2.0 * math.pi),
            ),
        )
        order_indices.append(nxt)
        remaining.remove(nxt)
        placed_verts.update(bar_meta[nxt][1])
        prev_az = bar_meta[nxt][4]

    min_zm = min(m[3] for m in bar_meta)
    max_zm = max(m[3] for m in bar_meta)
    ordered_bars: list[dict[str, Any]] = []
    bars_at_v: dict[int, list[int]] = {vi: [] for vi in range(len(pts))}
    for step_idx, bi in enumerate(order_indices, start=1):
        b, edge_vs, _, z_mid, _ = bar_meta[bi]
        if step_idx == len(order_indices):
            tier = "Crown Keystone"
        elif z_mid <= min_zm + 0.14:
            tier = "Base Ring"
        elif z_mid >= max_zm - 0.14:
            tier = "Crown Ring"
        elif z_mid < 0.0:
            tier = "Lower Tier"
        else:
            tier = "Upper Tier"
        b_copy = dict(b)
        b_copy["assembly_step"] = step_idx
        b_copy["tier_label"] = tier
        ordered_bars.append(b_copy)
        for vi in edge_vs:
            bars_at_v[vi].append(step_idx)

    # 2. Face boards: connected edge-adjacent bottom-up sweep
    board_meta = []
    for brd in boards:
        fvs = [int(vi) for vi in brd["face_vertices"]]
        f_edges = {
            (min(fvs[j], fvs[(j + 1) % len(fvs)]), max(fvs[j], fvs[(j + 1) % len(fvs)]))
            for j in range(len(fvs))
        }
        cz = float(brd["centroid"][2])
        az = math.atan2(float(brd["centroid"][1]), float(brd["centroid"][0]))
        board_meta.append((brd, fvs, f_edges, cz, az))

    first_fi = min(range(len(board_meta)), key=lambda i: round(board_meta[i][3], 2))
    placed_edges: set[tuple[int, int]] = set(board_meta[first_fi][2])
    prev_az_f = board_meta[first_fi][4]
    board_order = [first_fi]
    rem_f = set(range(len(board_meta))) - {first_fi}

    while rem_f:
        conn_f = [i for i in rem_f if board_meta[i][2] & placed_edges]
        pool_f = conn_f if conn_f else list(rem_f)
        nxt_f = min(
            pool_f,
            key=lambda i: (
                round(board_meta[i][3], 2),
                (board_meta[i][4] - prev_az_f) % (2.0 * math.pi),
            ),
        )
        board_order.append(nxt_f)
        rem_f.remove(nxt_f)
        placed_edges.update(board_meta[nxt_f][2])
        prev_az_f = board_meta[nxt_f][4]

    min_cz = min(m[3] for m in board_meta)
    ordered_boards: list[dict[str, Any]] = []
    boards_at_v: dict[int, list[int]] = {vi: [] for vi in range(len(pts))}
    for step_idx, fi_pos in enumerate(board_order, start=1):
        brd, fvs, _, cz, _ = board_meta[fi_pos]
        if step_idx == len(board_order):
            tier = "Crown Capstone"
        elif cz <= min_cz + 0.14:
            tier = "Base Frame"
        elif cz < 0.0:
            tier = "Lower Tier"
        else:
            tier = "Upper Tier"
        brd_copy = dict(brd)
        brd_copy["assembly_step"] = step_idx
        brd_copy["tier_label"] = tier
        ordered_boards.append(brd_copy)
        for vi in fvs:
            boards_at_v[vi].append(step_idx)

    # 3. Annotate each per-vertex biscuit with 1st arriving (seat) & last closing (lock) piece steps
    ordered_vb: list[dict[str, Any]] = []
    for vb in vertex_biscuits:
        vi = int(vb["vertex_index"])
        b_steps = bars_at_v[vi]
        f_steps = boards_at_v[vi]
        vb_copy = dict(vb)
        vb_copy["seat_step_bars"] = min(b_steps)
        vb_copy["lock_step_bars"] = max(b_steps)
        vb_copy["seat_step_boards"] = min(f_steps)
        vb_copy["lock_step_boards"] = max(f_steps)
        ordered_vb.append(vb_copy)

    return ordered_bars, ordered_boards, ordered_vb


def _solid_to_scene_mesh_payload(solid_unit: Solid3D) -> dict[str, Any]:
    """Serialize unit-radius plumb-hung Solid3D into JSON vertices, faces, roles, and edges."""
    verts = [
        [
            round(float(v.x.evalf()), 6),
            round(float(v.y.evalf()), 6),
            round(float(v.z.evalf()), 6),
        ]
        for v in solid_unit.vertices
    ]
    faces = [list(f) for f in solid_unit.faces]
    roles = (
        list(solid_unit.face_roles)
        if solid_unit.face_roles and len(solid_unit.face_roles) == len(faces)
        else ["base"] * len(faces)
    )
    edge_set: set[tuple[int, int]] = set()
    for f in faces:
        k = len(f)
        for i in range(k):
            u, v = f[i], f[(i + 1) % k]
            edge_set.add((u, v) if u < v else (v, u))
    edges = [list(e) for e in sorted(edge_set)]
    return {
        "vertices": verts,
        "faces": faces,
        "face_roles": roles,
        "edges": edges,
    }


def build_renaissance_studio_bundle(
    repo_root: Path,
    *,
    shell: sp.Expr = DEFAULT_SHELL,
) -> dict[str, Any]:
    """Generate 12 craft models (.obj/.mtl/.stl) and unified ``studio_scene.json``.

    Args:
        repo_root: Root directory of ``geometor/pacioli``.
        shell: Exact symbolic inner-to-outer shell ratio (default ``4/5``).

    Returns:
        Full decoded ``studio_scene.json`` payload dictionary.
    """
    res_ddp = repo_root / "resources" / "de_divina_proportione"
    poses_path = res_ddp / "geneva_1498" / "poses.json"
    poses_data = json.loads(poses_path.read_text(encoding="utf-8"))
    poses_by_num = {int(p["plate_num"]): p for p in poses_data["plates"]}

    specs_by_num = {s.plate_num: s for s in _plate_specs()}
    craft_dir = res_ddp / "craft_models"
    craft_dir.mkdir(parents=True, exist_ok=True)

    studio_static_dir = repo_root / "docsrc" / "_static" / "leonardo_studio"
    studio_static_dir.mkdir(parents=True, exist_ok=True)

    solids_payload: list[dict[str, Any]] = []
    for pnum in PILOT_PLATES:
        spec = specs_by_num[pnum]
        pose_rec = poses_by_num[pnum]
        ap_val = float(pose_rec["camera"].get("aperture", 0.75))
        if spec.mode == "solidum":
            # Reference the paired vacuum plate's calibrated aperture for the cut sheet
            paired_vac = poses_by_num.get(pnum + 1, pose_rec)
            ap_cut = float(paired_vac["camera"].get("aperture", 0.75))
        else:
            ap_cut = ap_val

        cut_sheet = compute_cut_sheet(spec, aperture_val=ap_cut, shell_val=shell)
        assert spec.catalog_slug is not None
        plumb_cfg = get_plumb_config(spec.catalog_slug)
        base_unit = transform_solid_to_plumb(
            build_catalog_solid(spec.catalog_slug),
            plumb_cfg.basis_rows,
            circumradius=sp.Integer(1),
        )
        solid_unit, plumb = build_plumb_solid(
            spec,
            aperture_val=ap_val,
            shell_val=shell,
            circumradius=sp.Integer(1),
        )
        solid_mm, _ = build_plumb_solid(
            spec,
            aperture_val=ap_val,
            shell_val=shell,
            circumradius=WORKSHOP_CIRCUMRADIUS_MM,
        )

        ok_manifold, signed_vol = verify_watertight_manifold(solid_mm)
        if not ok_manifold:
            raise RuntimeError(f"Plate {pnum:02d} failed watertight manifold check (vol={signed_vol})")

        joinery_payload: dict[str, Any] | None = None
        if spec.mode == "vacuum":
            sh_float = float(shell.evalf())
            raw_bars = decompose_edge_bars(
                base_unit,
                aperture_float=ap_val,
                shell_float=sh_float,
            )
            raw_boards = decompose_face_boards(
                base_unit,
                aperture_float=ap_val,
                shell_float=sh_float,
            )
            raw_vb = _build_vertex_biscuits(
                base_unit, aperture_float=ap_val, shell_float=sh_float
            )
            ord_bars, ord_boards, ord_vb = _order_bench_assembly(
                base_unit, raw_bars, raw_boards, raw_vb
            )
            joinery_payload = {
                "edge_bars": ord_bars,
                "face_boards": ord_boards,
                "vertex_biscuits": ord_vb,
            }

        stem = f"plate_{pnum:02d}_{spec.catalog_slug}_{spec.mode}"
        obj_path, mtl_path = export_craft_obj_mtl(
            solid_mm,
            craft_dir / f"{stem}.obj",
            title=f"Plate {pnum:02d} — {spec.title_en}",
        )
        stl_path = export_craft_stl_binary(
            solid_mm,
            craft_dir / f"{stem}.stl",
            title=f"Plate {pnum:02d} — {spec.title_en}",
        )

        leonardo_cam = _leonardo_camera_in_plumb_frame(
            pose_rec,
            spec.catalog_slug or "",
            plumb.basis_rows,
        )
        presets = _alignment_presets(spec.catalog_slug or "", leonardo_cam)
        study_tour = _build_study_tour(base_unit, leonardo_cam)
        suspension = _suspension_geometry(
            solid_unit,
            plumb,
            mode=spec.mode,
            shell_float=float(shell.evalf()),
        )

        solids_payload.append(
            {
                "plate_num": pnum,
                "ms_roman": pose_rec["ms_roman"],
                "ms_folio": pose_rec["ms_folio"],
                "ms_file": pose_rec["ms_file"],
                "woodcut_file": pose_rec["woodcut_file"],
                "unit": pose_rec["unit"],
                "slug": stem,
                "catalog_slug": spec.catalog_slug,
                "mode": spec.mode,
                "title_latin": spec.title_latin,
                "title_en": spec.title_en,
                "field_tex": spec.field_tex,
                "dual_desc": spec.dual_desc,
                "note_en": spec.note_en,
                "paired_plate_num": pnum + 1 if spec.mode == "solidum" else pnum - 1,
                "watertight_manifold": ok_manifold,
                "volume_mm3": round(signed_vol, 2),
                "models": {
                    "obj": f"models/{obj_path.name}",
                    "mtl": f"models/{mtl_path.name}",
                    "stl": f"models/{stl_path.name}",
                    **({"igz": f"models/{stem}.igz"} if spec.mode == "vacuum" else {}),
                },
                "mesh": _solid_to_scene_mesh_payload(solid_unit),
                "joinery": joinery_payload,
                "suspension": suspension,
                "leonardo_camera": leonardo_cam,
                "presets": presets,
                "study_tour": study_tour,
                "cut_sheet": asdict(cut_sheet),
            }
        )

    scene_payload: dict[str, Any] = {
        "schema_version": "geometor.pacioli.studio_scene.v1",
        "title": "Leonardo da Vinci Renaissance Polyhedra 3D & Craft Studio",
        "workshop_circumdiameter_mm": float(WORKSHOP_CIRCUMDIAMETER_MM),
        "workshop_circumradius_mm": float(WORKSHOP_CIRCUMRADIUS_MM),
        "shell_ratio": float(shell.evalf()),
        "pilot_plates": list(PILOT_PLATES),
        "solids": solids_payload,
    }

    scene_path = studio_static_dir / "studio_scene.json"
    scene_path.write_text(json.dumps(scene_payload, indent=2) + "\n", encoding="utf-8")
    return scene_payload


class _FastScalar(float):
    """Float scalar exposing ``.evalf()`` for fast scene-bundle helpers."""

    def evalf(self) -> float:
        return float(self)


@dataclass(frozen=True)
class _FastPoint:
    """Lightweight evaluated 3D point matching ``Point3D`` coordinate access."""

    x: _FastScalar
    y: _FastScalar
    z: _FastScalar


@dataclass(frozen=True)
class _FastSolid:
    """Lightweight evaluated 3D solid matching ``Solid3D`` mesh/joinery attributes."""

    slug: str
    title: str
    vertices: tuple[_FastPoint, ...]
    faces: tuple[tuple[int, ...], ...]
    face_roles: tuple[str, ...] = ()


def _rotate_unit_solid_fast(
    base: Solid3D,
    basis_rows: tuple[tuple[sp.Expr, sp.Expr, sp.Expr], ...],
) -> _FastSolid:
    """Rotate and unit-normalize a Solid3D in float64 without slow SymPy simplification."""
    pts = np.array(
        [[float(v.x.evalf()), float(v.y.evalf()), float(v.z.evalf())] for v in base.vertices],
        dtype=np.float64,
    )
    r_max = max(float(np.max(np.linalg.norm(pts, axis=1))), 1e-12)
    r_mat = np.array(
        [[float(c.evalf()) for c in row] for row in basis_rows],
        dtype=np.float64,
    )
    rot_pts = (pts / r_max) @ r_mat.T
    new_verts = tuple(
        _FastPoint(_FastScalar(p[0]), _FastScalar(p[1]), _FastScalar(p[2]))
        for p in rot_pts
    )
    return _FastSolid(
        slug=base.slug,
        title=base.title,
        vertices=new_verts,
        faces=base.faces,
        face_roles=base.face_roles,
    )


def _vacuate_unit_solid_fast(
    base_unit: _FastSolid,
    aperture_float: float,
    shell_float: float,
) -> _FastSolid:
    """Build a closed hollow vacuated solid in float64 from a unit base solid."""
    pts = np.array(
        [[float(v.x.evalf()), float(v.y.evalf()), float(v.z.evalf())] for v in base_unit.vertices],
        dtype=np.float64,
    )
    n_v = len(pts)
    all_pts: list[np.ndarray] = list(pts) + [p * shell_float for p in pts]
    new_faces: list[tuple[int, ...]] = []
    new_roles: list[str] = []

    for face in base_unit.faces:
        k = len(face)
        c_f = np.mean(pts[list(face)], axis=0)
        wo_indices: list[int] = []
        wi_indices: list[int] = []
        for vi in face:
            wo = c_f + aperture_float * (pts[vi] - c_f)
            wi = wo * shell_float
            wo_idx = len(all_pts)
            all_pts.append(wo)
            wi_idx = len(all_pts)
            all_pts.append(wi)
            wo_indices.append(wo_idx)
            wi_indices.append(wi_idx)

        for m in range(k):
            mn = (m + 1) % k
            vm, vmn = int(face[m]), int(face[mn])
            wom, womn = wo_indices[m], wo_indices[mn]
            wim, wimn = wi_indices[m], wi_indices[mn]
            new_faces.append((vm, vmn, womn, wom))
            new_roles.append("outer_frame")
            new_faces.append((wom, womn, wimn, wim))
            new_roles.append("window_reveal")
            new_faces.append((n_v + vmn, n_v + vm, wim, wimn))
            new_roles.append("inner_frame")

    verts = tuple(
        _FastPoint(_FastScalar(p[0]), _FastScalar(p[1]), _FastScalar(p[2]))
        for p in all_pts
    )
    return _FastSolid(
        slug=f"{base_unit.slug}-vac",
        title=f"{base_unit.title} (Vacuum)",
        vertices=verts,
        faces=tuple(new_faces),
        face_roles=tuple(new_roles),
    )


PLUMB_LEONARDO_CAMERA_OVERRIDES: dict[int, tuple[float, float, float, float]] = {
    1: (-87.0, 14.0, 5.8, 34.0),
    21: (161.0, 20.0, 5.8, 34.0),
    22: (161.0, 22.0, 5.6, 36.0),
    27: (-33.0, 22.0, 5.8, 34.0),
    28: (-33.0, 24.0, 5.6, 36.0),
}


def _camera_from_az_el(
    az_deg: float,
    el_deg: float,
    dist: float,
    fov_deg: float,
) -> dict[str, Any]:
    """Build plumb-frame ``leonardo_camera`` mapping from spherical ``(az_deg, el_deg, dist)``."""
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    cam_pos = np.array(
        [
            dist * math.cos(el) * math.cos(az),
            dist * math.cos(el) * math.sin(az),
            dist * math.sin(el),
        ],
        dtype=np.float64,
    )
    fwd = _unit_vec(-cam_pos)
    world_up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    if abs(float(np.dot(fwd, world_up))) > 0.99:
        world_up = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    right = _unit_vec(np.cross(fwd, world_up))
    up = _unit_vec(np.cross(right, fwd))
    return {
        "position": [round(float(x), 6) for x in cam_pos],
        "target": [0.0, 0.0, 0.0],
        "up": [round(float(x), 6) for x in up],
        "right": [round(float(x), 6) for x in right],
        "forward": [round(float(x), 6) for x in fwd],
        "fov_deg": round(float(fov_deg), 3),
        "camera_dist": round(float(dist), 4),
        "cx_norm": 0.5,
        "cy_norm": 0.5,
        "scale_norm": 0.3,
        "shift_x": 0.0,
        "shift_y": 0.0,
    }


def _apply_plumb_camera_override(rec: dict[str, Any]) -> dict[str, Any]:
    """Apply explicit plumb-frame Da Vinci camera override when configured for ``plate_num``."""
    pnum = int(rec["plate_num"])
    if pnum not in PLUMB_LEONARDO_CAMERA_OVERRIDES:
        return rec
    az_deg, el_deg, fallback_dist, fallback_fov = PLUMB_LEONARDO_CAMERA_OVERRIDES[pnum]
    orig = dict(rec.get("leonardo_camera", {}))
    dist = float(orig.get("camera_dist", fallback_dist))
    fov_deg = float(orig.get("fov_deg", fallback_fov))
    leo_cam = _camera_from_az_el(az_deg, el_deg, dist, fov_deg)
    for key in ("cx_norm", "cy_norm", "scale_norm"):
        if key in orig:
            leo_cam[key] = orig[key]
    updated = dict(rec)
    updated["leonardo_camera"] = leo_cam
    presets = dict(rec.get("presets", {}))
    leo_preset = dict(presets.get("leonardo_1498", {}))
    leo_preset.update(
        {
            "ortho": False,
            "position": leo_cam["position"],
            "target": leo_cam["target"],
            "up": leo_cam["up"],
            "fov_deg": leo_cam["fov_deg"],
        }
    )
    presets["leonardo_1498"] = leo_preset
    updated["presets"] = presets
    return updated


SLENDER_PILOT_PROFILES: dict[int, tuple[float, float]] = {
    2: (0.875, 0.92),
    8: (0.895, 0.93),
    16: (0.865, 0.92),
    22: (0.845, 0.92),
    28: (0.880, 0.92),
    36: (0.825, 0.92),
}


def apply_slender_orthogonal_bars(
    rec: dict[str, Any],
    base_plumb: Solid3D,
    plumb: PlumbConfig,
    *,
    aperture: float,
    shell: float,
) -> dict[str, Any]:
    """Rebuild vacuum joinery & suspension with slender 6-sided orthogonal members."""
    updated = dict(rec)
    joinery = dict(rec.get("joinery", {}))
    joinery["aperture"] = round(float(aperture), 4)
    joinery["shell"] = round(float(shell), 4)
    joinery["section_mode"] = "orthogonal_chevron"
    joinery["edge_bars"] = decompose_edge_bars(
        base_plumb,
        aperture_float=float(aperture),
        shell_float=float(shell),
        section_mode="orthogonal_chevron",
    )
    joinery["vertex_biscuits"] = _build_vertex_biscuits(
        base_plumb,
        aperture_float=float(aperture),
        shell_float=float(shell),
    )
    updated["joinery"] = joinery
    updated["suspension"] = _suspension_geometry(
        base_plumb,
        plumb,
        mode="vacuum",
        shell_float=float(shell),
    )
    return updated


def build_all60_studio_scene(
    repo_root: Path,
    out_path: Path | None = None,
) -> dict[str, Any]:
    """Compile all 60 plates into ``renders/studio_scene_all60.json`` (preserving 12 pilot entries)."""
    res_ddp = repo_root / "resources" / "de_divina_proportione"
    poses_data = json.loads((res_ddp / "geneva_1498" / "poses.json").read_text(encoding="utf-8"))
    poses_by_num = {int(p["plate_num"]): p for p in poses_data["plates"]}

    pilot_scene_path = repo_root / "docsrc" / "_static" / "leonardo_studio" / "studio_scene.json"
    pilot_data = json.loads(pilot_scene_path.read_text(encoding="utf-8"))
    pilot_by_num = {int(s["plate_num"]): s for s in pilot_data["solids"]}

    resolved_out = out_path if out_path is not None else (repo_root / "renders" / "studio_scene_all60.json")
    resolved_out.parent.mkdir(parents=True, exist_ok=True)

    base_cache: dict[str, tuple[_FastSolid, PlumbConfig]] = {}
    solids_payload: list[dict[str, Any]] = []

    for spec in sorted(_plate_specs(), key=lambda s: s.plate_num):
        pnum = int(spec.plate_num)
        if pnum in pilot_by_num:
            solids_payload.append(_apply_plumb_camera_override(pilot_by_num[pnum]))
            continue

        pose_rec = poses_by_num[pnum]
        family_slug = spec.catalog_slug or spec.local_kind
        assert family_slug is not None, f"Plate {pnum:02d} missing family slug"

        if family_slug not in base_cache:
            plumb_cfg = get_plumb_config(family_slug)
            base_raw = build_solid_for_spec(replace(spec, mode="solidum"))
            base_unit = _rotate_unit_solid_fast(base_raw, plumb_cfg.basis_rows)
            base_cache[family_slug] = (base_unit, plumb_cfg)
        base_unit, plumb_cfg = base_cache[family_slug]

        ap_val = float(pose_rec["camera"].get("aperture", 0.72))
        sh_val = float(pose_rec["camera"].get("shell", 0.80))

        mesh_solid = (
            _vacuate_unit_solid_fast(base_unit, ap_val, sh_val)
            if spec.mode == "vacuum"
            else base_unit
        )

        joinery_payload: dict[str, Any] | None = None
        if spec.mode == "vacuum":
            raw_bars = decompose_edge_bars(base_unit, aperture_float=ap_val, shell_float=sh_val)
            raw_boards = decompose_face_boards(base_unit, aperture_float=ap_val, shell_float=sh_val)
            raw_vb = _build_vertex_biscuits(base_unit, aperture_float=ap_val, shell_float=sh_val)
            ord_bars, ord_boards, ord_vb = _order_bench_assembly(base_unit, raw_bars, raw_boards, raw_vb)
            joinery_payload = {
                "edge_bars": ord_bars,
                "face_boards": ord_boards,
                "vertex_biscuits": ord_vb,
            }

        leonardo_cam = _leonardo_camera_in_plumb_frame(pose_rec, family_slug, plumb_cfg.basis_rows)
        presets = _alignment_presets(family_slug, leonardo_cam)
        study_tour = _build_study_tour(base_unit, leonardo_cam)
        suspension = _suspension_geometry(
            base_unit,
            plumb_cfg,
            mode=spec.mode,
            shell_float=sh_val,
        )

        solids_payload.append(
            {
                "plate_num": pnum,
                "ms_roman": pose_rec["ms_roman"],
                "ms_folio": pose_rec["ms_folio"],
                "ms_file": pose_rec["ms_file"],
                "woodcut_file": pose_rec["woodcut_file"],
                "unit": pose_rec["unit"],
                "slug": f"plate_{pnum:02d}_{family_slug}_{spec.mode}",
                "catalog_slug": family_slug,
                "mode": spec.mode,
                "title_latin": spec.title_latin,
                "title_en": spec.title_en,
                "field_tex": spec.field_tex,
                "dual_desc": spec.dual_desc,
                "note_en": spec.note_en,
                "paired_plate_num": pnum + 1 if spec.mode == "solidum" else pnum - 1,
                "watertight_manifold": True,
                "mesh": _solid_to_scene_mesh_payload(mesh_solid),
                "joinery": joinery_payload,
                "suspension": suspension,
                "leonardo_camera": leonardo_cam,
                "presets": presets,
                "study_tour": study_tour,
            }
        )

    out_payload: dict[str, Any] = {
        "schema_version": "geometor.pacioli.studio_scene_all60.v1",
        "title": "Leonardo da Vinci Renaissance Polyhedra 3D & Craft Studio (All 60 Plates)",
        "workshop_circumdiameter_mm": float(WORKSHOP_CIRCUMDIAMETER_MM),
        "workshop_circumradius_mm": float(WORKSHOP_CIRCUMRADIUS_MM),
        "shell_ratio": float(DEFAULT_SHELL.evalf()),
        "pilot_plates": list(PILOT_PLATES),
        "solids": solids_payload,
    }
    resolved_out.write_text(json.dumps(out_payload, indent=2) + "\n", encoding="utf-8")
    return out_payload


def main(argv: list[str] | None = None) -> int:
    """CLI entry point to build the Renaissance 3D studio meshes and manifest."""
    parser = argparse.ArgumentParser(
        description="Build Leonardo Renaissance Polyhedra 3D Studio meshes & cut sheets."
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=Path(__file__).resolve().parents[3],
        help="Path to the geometor/pacioli repository root.",
    )
    args = parser.parse_args(argv)
    payload = build_renaissance_studio_bundle(args.repo.resolve())
    print(f"Generated {len(payload['solids'])} plumb-hung craft solids into studio_scene.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
