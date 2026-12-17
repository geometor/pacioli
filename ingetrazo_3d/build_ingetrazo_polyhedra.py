"""Fra Luca Pacioli & Leonardo da Vinci Polyhedra — Fabrica + IngeTrazo 3D CAD Builder.

Reads ``docsrc/_static/leonardo_studio/studio_scene.json`` and constructs
watertight SI-metre (``SCALE_M = 0.10`` -> ``Ø 0.200 m = 200 mm`` tabletop scale)
IngeTrazo ``.igz`` assemblies using ``phiarchitect.fabrica.ingetrazo_kit``:

1. Registers custom ``PACIOLI_FAB_MATERIALS`` and ``Capas 2.0`` architectural
   joinery layers (``01_Wood_Edge_Struts``, ``02_Vertex_Miter_Biscuits``,
   ``03_Suspension_Rigging``, ``04_Wood_Face_Rings``).
2. Builds every hollow solid as individual IFC-tagged 2-manifold ``Group`` parts
   (mitered wooden struts, one round hardwood biscuit perpendicular to each
   inner-to-outer vertex joint edge, toggle crossbar / silk cord, and toggleable
   beveled face rings).
3. Verifies ``audit_scene_solids(scene)["non_solid_count"] == 0`` via
   IngeTrazo's native ``core.solids.solid_report``.
4. Writes per-plate ``.igz`` files under ``ingetrazo_3d/models/`` and
   ``docsrc/_static/leonardo_studio/models/``, plus the unified 6-solid
   ``ingetrazo_3d/pacioli_leonardo_workshop.igz`` (.IGZ + .OBJ) and
   ``ingetrazo_3d/fabrica_audit.json``.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
FABRICA_SRC = Path("/home/phi/PROJECTS/phiarchitect/fabrica/src")
if str(FABRICA_SRC) not in sys.path:
    sys.path.insert(0, str(FABRICA_SRC))

from phiarchitect.fabrica.ingetrazo_kit import (  # noqa: E402
    audit_scene_solids,
    ensure_ingetrazo_on_path,
    ensure_offscreen_qt,
    register_fabrica_materials,
)

SCALE_M = 0.10  # Unit circumradius = 100 mm = 0.10 m (Ø 200 mm tabletop craft scale)

PACIOLI_FAB_MATERIALS: dict[str, dict[str, Any]] = {
    "pacioli_boxwood_outer": {
        "color": (0.78, 0.50, 0.16),
        "opacity": 1.0,
        "finish": "satin",
        "render": {"roughness": 0.34, "coat": 0.10, "edge_radius": 0.0008, "bump": 0.14},
    },
    "pacioli_boxwood_reveal": {
        "color": (0.56, 0.34, 0.11),
        "opacity": 1.0,
        "finish": "matte",
        "render": {"roughness": 0.48, "coat": 0.04, "edge_radius": 0.0006, "bump": 0.17},
    },
    "pacioli_walnut_inner": {
        "color": (0.38, 0.21, 0.08),
        "opacity": 1.0,
        "finish": "satin",
        "render": {"roughness": 0.52, "coat": 0.05, "edge_radius": 0.0006, "bump": 0.15},
    },
    "pacioli_miter_endgrain": {
        "color": (0.46, 0.26, 0.09),
        "opacity": 1.0,
        "finish": "matte",
        "render": {"roughness": 0.56, "coat": 0.03, "bump": 0.22},
    },
    "pacioli_beech_biscuit": {
        "color": (0.50, 0.28, 0.10),
        "opacity": 1.0,
        "finish": "varnished",
        "render": {"roughness": 0.44, "coat": 0.10, "edge_radius": 0.0004, "bump": 0.18},
    },
    "pacioli_pasteboard_face": {
        "color": (0.78, 0.69, 0.54),
        "opacity": 1.0,
        "finish": "matte",
        "render": {"roughness": 0.85, "bump": 0.18},
    },
    "pacioli_pasteboard_truncation": {
        "color": (0.69, 0.60, 0.46),
        "opacity": 1.0,
        "finish": "matte",
        "render": {"roughness": 0.87, "bump": 0.18},
    },
    "pacioli_pasteboard_seam": {
        "color": (0.64, 0.54, 0.40),
        "opacity": 1.0,
        "finish": "matte",
        "render": {"roughness": 0.88, "edge_radius": 0.0005, "bump": 0.20},
    },
    "pacioli_brass_eyelet": {
        "color": (0.85, 0.65, 0.24),
        "opacity": 1.0,
        "finish": "metal",
        "render": {"roughness": 0.24, "edge_radius": 0.0004},
    },
    "pacioli_silk_cord": {
        "color": (0.68, 0.11, 0.08),
        "opacity": 1.0,
        "finish": "fabric",
        "render": {"roughness": 0.58, "sheen": 0.45, "bump": 0.18},
    },
    "pacioli_jet_bead": {
        "color": (0.022, 0.018, 0.016),
        "opacity": 1.0,
        "finish": "gloss",
        "render": {"roughness": 0.14, "coat": 0.65},
    },
}

ROLE_TO_MAT = {
    "outer_face": "pacioli_boxwood_outer",
    "window_reveal": "pacioli_boxwood_reveal",
    "inner_face": "pacioli_walnut_inner",
    "miter_end_grain": "pacioli_miter_endgrain",
    "dihedral_seam": "pacioli_miter_endgrain",
    "base": "pacioli_pasteboard_face",
    "truncation": "pacioli_pasteboard_truncation",
    "seam": "pacioli_pasteboard_seam",
}

JOINERY_LAYERS: tuple[tuple[str, tuple[int, int, int], bool, str | None], ...] = (
    ("01_Wood_Edge_Struts", (209, 166, 99), True, "wood_grain"),
    ("02_Vertex_Miter_Biscuits", (92, 52, 25), True, "wood_end"),
    ("03_Suspension_Rigging", (173, 28, 20), True, "bronze"),
    ("04_Wood_Face_Rings", (156, 116, 66), False, "wood_boards"),
)


def _register_pacioli_materials(scene: object) -> dict[str, dict[str, Any]]:
    """Register PACIOLI_FAB_MATERIALS with IngeTrazo 0.6.5.1 finishes and render PBR overrides."""
    from core.finish import clean as clean_finish_render

    attrs = register_fabrica_materials(scene, PACIOLI_FAB_MATERIALS)
    if hasattr(scene, "materials"):
        for name, spec in PACIOLI_FAB_MATERIALS.items():
            mat = scene.materials.get(name)
            if mat is None:
                continue
            mat.finish = spec.get("finish")
            mat.render = clean_finish_render(spec.get("render"))
    return attrs


def _register_pacioli_layers(scene: object) -> None:
    """Register canonical Capas 2.0 layers with native IngeTrazo 0.6.5.1 section hatches."""
    from core.layers import Layer

    existing = {lyr.name for lyr in getattr(scene, "layers", [])}
    for name, color_rgb, visible, hatch_key in JOINERY_LAYERS:
        if name in existing:
            continue
        scene.layers.append(
            Layer(
                name=name,
                visible=visible,
                locked=False,
                color=color_rgb,
                lineweight=0.25,
                cut_weight=0.35,
                printable=visible,
                hatch=hatch_key,
            )
        )


def _orthonormal_basis(axis: tuple[float, float, float]) -> tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]:
    """Build right-handed basis ``(u, v, w)`` with ``w`` along ``axis``."""
    ax, ay, az = axis
    ln = math.sqrt(ax * ax + ay * ay + az * az) or 1.0
    wx, wy, wz = ax / ln, ay / ln, az / ln
    rx, ry, rz = (0.0, 0.0, 1.0) if abs(wz) < 0.9 else (1.0, 0.0, 0.0)
    # u = normalize(r x w)
    ux = ry * wz - rz * wy
    uy = rz * wx - rx * wz
    uz = rx * wy - ry * wx
    uln = math.sqrt(ux * ux + uy * uy + uz * uz) or 1.0
    ux, uy, uz = ux / uln, uy / uln, uz / uln
    # v = w x u
    vx = wy * uz - wz * uy
    vy = wz * ux - wx * uz
    vz = wx * uy - wy * ux
    return (ux, uy, uz), (vx, vy, vz), (wx, wy, wz)


def _add_closed_cylinder_mesh(
    center: tuple[float, float, float],
    axis: tuple[float, float, float],
    radius: float,
    length: float,
    segments: int,
    attrs: dict[str, Any],
    offset: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> object:
    """Create a strictly closed outward-oriented N-gon prism cylinder in IngeTrazo."""
    from core.mesh import Mesh
    from PySide6.QtGui import QVector3D

    u_ax, v_ax, w_ax = _orthonormal_basis(axis)
    cx, cy, cz = center[0] + offset[0], center[1] + offset[1], center[2] + offset[2]
    half_l = 0.5 * length

    bot_ring: list[QVector3D] = []
    top_ring: list[QVector3D] = []
    for k in range(segments):
        ang = (2.0 * math.pi * k) / float(segments)
        ca, sa = math.cos(ang), math.sin(ang)
        rx = (u_ax[0] * ca + v_ax[0] * sa) * radius
        ry = (u_ax[1] * ca + v_ax[1] * sa) * radius
        rz = (u_ax[2] * ca + v_ax[2] * sa) * radius
        bot_ring.append(QVector3D(cx + rx - half_l * w_ax[0], cy + ry - half_l * w_ax[1], cz + rz - half_l * w_ax[2]))
        top_ring.append(QVector3D(cx + rx + half_l * w_ax[0], cy + ry + half_l * w_ax[1], cz + rz + half_l * w_ax[2]))

    mesh = Mesh()
    f_bot = mesh.add_face(list(reversed(bot_ring)))
    if f_bot is not None:
        f_bot.attrs.update(attrs)
    f_top = mesh.add_face(top_ring)
    if f_top is not None:
        f_top.attrs.update(attrs)

    for k in range(segments):
        kn = (k + 1) % segments
        f_side = mesh.add_face([bot_ring[k], bot_ring[kn], top_ring[kn], top_ring[k]])
        if f_side is not None:
            f_side.attrs.update(attrs)
    return mesh


def _add_closed_torus_mesh(
    center: tuple[float, float, float],
    major_r: float,
    minor_r: float,
    attrs: dict[str, Any],
    offset: tuple[float, float, float] = (0.0, 0.0, 0.0),
    major_seg: int = 16,
    minor_seg: int = 8,
) -> object:
    """Create a watertight genus-1 vertical eyelet ring lying in the XZ plane."""
    from core.mesh import Mesh
    from PySide6.QtGui import QVector3D

    cx, cy, cz = center[0] + offset[0], center[1] + offset[1], center[2] + offset[2]
    grid: list[list[QVector3D]] = []
    for i in range(major_seg):
        th = (2.0 * math.pi * i) / float(major_seg)
        ct, st = math.cos(th), math.sin(th)
        row: list[QVector3D] = []
        for j in range(minor_seg):
            ph = (2.0 * math.pi * j) / float(minor_seg)
            cp, sp_v = math.cos(ph), math.sin(ph)
            rad = major_r + minor_r * cp
            row.append(QVector3D(cx + rad * ct, cy + minor_r * sp_v, cz + rad * st))
        grid.append(row)

    mesh = Mesh()
    for i in range(major_seg):
        inxt = (i + 1) % major_seg
        for j in range(minor_seg):
            jnxt = (j + 1) % minor_seg
            f = mesh.add_face([grid[i][j], grid[i][jnxt], grid[inxt][jnxt], grid[inxt][j]])
            if f is not None:
                f.attrs.update(attrs)
    return mesh


def _build_piece_group(
    piece: dict[str, Any],
    name: str,
    layer_name: str,
    face_attrs: dict[str, dict[str, Any]],
    offset_m: tuple[float, float, float],
    extra_meta: dict[str, Any],
) -> object:
    """Build a watertight IngeTrazo ``Group`` for an individual wooden piece."""
    from core.bim import tag_group
    from core.group import Group
    from core.mesh import Mesh
    from PySide6.QtGui import QVector3D

    ox, oy, oz = offset_m
    mesh = Mesh()
    qverts = [
        QVector3D(v[0] * SCALE_M + ox, v[1] * SCALE_M + oy, v[2] * SCALE_M + oz)
        for v in piece["vertices"]
    ]
    roles = piece["face_roles"]
    for fi, face_indices in enumerate(piece["faces"]):
        mat_key = ROLE_TO_MAT.get(roles[fi], "pacioli_boxwood_outer")
        f = mesh.add_face([qverts[idx] for idx in face_indices])
        if f is not None:
            f.attrs.update(face_attrs[mat_key])

    grp = Group(mesh, name=name)
    grp.layer = layer_name
    grp.material = {"color": face_attrs["pacioli_boxwood_outer"]["color"], "opacity": 1.0}
    grp.ext = {"fabrica_joinery": extra_meta}
    tag_group(grp, "IfcMember", name)
    return grp


def populate_polyhedron_in_scene(
    scene: object,
    rec: dict[str, Any],
    face_attrs: dict[str, dict[str, Any]],
    *,
    offset_m: tuple[float, float, float] = (0.0, 0.0, 0.0),
    prefix: str = "",
) -> None:
    """Populate a single hollow Leonardo/Pacioli polyhedron assembly into ``scene``."""
    from core.bim import tag_group
    from core.group import Group

    joinery = rec["joinery"]
    cs = rec["cut_sheet"]
    edge_mm = float(cs["edge_length_mm"])
    bevel_deg = float(cs["dihedrals"][0]["edge_bevel_deg"])
    miter_deg = float(cs["face_specs"][0]["miter_angle_deg"])
    ox, oy, oz = offset_m
    pfx = f"{prefix}_" if prefix else ""

    # 1. Mitered Boxwood Edge Struts (01_Wood_Edge_Struts)
    for bar in joinery["edge_bars"]:
        step = int(bar["assembly_step"])
        g_name = f"{pfx}Strut_{step:02d}_{bar['id']}"
        grp = _build_piece_group(
            bar,
            g_name,
            "01_Wood_Edge_Struts",
            face_attrs,
            offset_m,
            {
                "plate_num": int(rec["plate_num"]),
                "joinery_kind": "edge_bar",
                "assembly_step": step,
                "tier_label": bar["tier_label"],
                "edge_mm": edge_mm,
                "bevel_deg": bevel_deg,
                "miter_deg": miter_deg,
            },
        )
        scene.groups.append(grp)

    # 2. One-Per-Vertex Round Miter Biscuits perpendicular to radial edge (02_Vertex_Miter_Biscuits)
    for vb in joinery["vertex_biscuits"]:
        c_m = (vb["center"][0] * SCALE_M, vb["center"][1] * SCALE_M, vb["center"][2] * SCALE_M)
        ax = (float(vb["axis"][0]), float(vb["axis"][1]), float(vb["axis"][2]))
        rad_m = float(vb["radius"]) * SCALE_M
        thk_m = float(vb["thickness"]) * SCALE_M
        b_mesh = _add_closed_cylinder_mesh(
            c_m,
            ax,
            rad_m,
            thk_m,
            24,
            face_attrs["pacioli_beech_biscuit"],
            offset=offset_m,
        )
        b_name = f"{pfx}Biscuit_V{int(vb['vertex_index']):02d}"
        b_grp = Group(b_mesh, name=b_name)
        b_grp.layer = "02_Vertex_Miter_Biscuits"
        b_grp.material = {"color": face_attrs["pacioli_beech_biscuit"]["color"], "opacity": 1.0}
        b_grp.ext = {
            "fabrica_joinery": {
                "joinery_kind": "vertex_biscuit",
                "vertex_index": int(vb["vertex_index"]),
                "seat_step_bars": int(vb["seat_step_bars"]),
                "lock_step_bars": int(vb["lock_step_bars"]),
                "radius_mm": round(rad_m * 1000.0, 2),
                "thickness_mm": round(thk_m * 1000.0, 2),
            }
        }
        tag_group(b_grp, "IfcMechanicalFastener", b_name)
        scene.groups.append(b_grp)

    # 3. Suspension Rigging (03_Suspension_Rigging)
    susp = rec["suspension"]
    if susp.get("crossbar"):
        s_pt = [c * SCALE_M for c in susp["crossbar"]["start"]]
        e_pt = [c * SCALE_M for c in susp["crossbar"]["end"]]
        vec = (e_pt[0] - s_pt[0], e_pt[1] - s_pt[1], e_pt[2] - s_pt[2])
        v_len = math.sqrt(vec[0] ** 2 + vec[1] ** 2 + vec[2] ** 2)
        mid = (0.5 * (s_pt[0] + e_pt[0]), 0.5 * (s_pt[1] + e_pt[1]), 0.5 * (s_pt[2] + e_pt[2]))
        t_rad = float(susp["crossbar"]["radius"]) * 1.15 * SCALE_M
        t_mesh = _add_closed_cylinder_mesh(
            mid, vec, t_rad, v_len * 0.96, 14, face_attrs["pacioli_walnut_inner"], offset=offset_m
        )
        t_grp = Group(t_mesh, name=f"{pfx}ToggleBar")
        t_grp.layer = "03_Suspension_Rigging"
        t_grp.material = {"color": face_attrs["pacioli_walnut_inner"]["color"], "opacity": 1.0}
        tag_group(t_grp, "IfcBuildingElementProxy", t_grp.name)
        scene.groups.append(t_grp)
        cord_bot_z = mid[2] + t_rad
    else:
        eye_c = [c * SCALE_M for c in susp["eyelet_center"]]
        e_mesh = _add_closed_torus_mesh(
            (eye_c[0], eye_c[1], eye_c[2]),
            float(susp["eyelet_radius"]) * 0.85 * SCALE_M,
            float(susp["eyelet_tube"]) * SCALE_M,
            face_attrs["pacioli_brass_eyelet"],
            offset=offset_m,
        )
        e_grp = Group(e_mesh, name=f"{pfx}BrassEyelet")
        e_grp.layer = "03_Suspension_Rigging"
        e_grp.material = {"color": face_attrs["pacioli_brass_eyelet"]["color"], "opacity": 1.0}
        tag_group(e_grp, "IfcBuildingElementProxy", e_grp.name)
        scene.groups.append(e_grp)
        cord_bot_z = float(susp["cord_bottom"][2]) * SCALE_M

    c_top_z = float(susp["cord_top"][2]) * SCALE_M
    c_len = max(0.01, c_top_z - cord_bot_z)
    c_mesh = _add_closed_cylinder_mesh(
        (0.0, 0.0, cord_bot_z + 0.5 * c_len),
        (0.0, 0.0, 1.0),
        float(susp["cord_radius"]) * SCALE_M,
        c_len,
        12,
        face_attrs["pacioli_silk_cord"],
        offset=offset_m,
    )
    c_grp = Group(c_mesh, name=f"{pfx}SilkCord")
    c_grp.layer = "03_Suspension_Rigging"
    c_grp.material = {"color": face_attrs["pacioli_silk_cord"]["color"], "opacity": 1.0}
    tag_group(c_grp, "IfcBuildingElementProxy", c_grp.name)
    scene.groups.append(c_grp)

    # 4. Alternative Beveled Face Rings on Hidden Comparison Layer (04_Wood_Face_Rings)
    for brd in joinery["face_boards"]:
        step = int(brd["assembly_step"])
        f_name = f"{pfx}FaceRing_{step:02d}_{brd['id']}"
        f_grp = _build_piece_group(
            brd,
            f_name,
            "04_Wood_Face_Rings",
            face_attrs,
            offset_m,
            {
                "plate_num": int(rec["plate_num"]),
                "joinery_kind": "face_board",
                "assembly_step": step,
                "tier_label": brd["tier_label"],
            },
        )
        scene.groups.append(f_grp)


def build_all_ingetrazo_models(*, live: bool = False) -> dict[str, Any]:
    """Generate and audit all per-solid ``.igz`` files and unified 6-solid workshop."""
    ensure_ingetrazo_on_path()
    ensure_offscreen_qt()

    from core.scene import Scene
    from formats.igz import save_scene
    from formats.obj import save_obj

    scene_json_path = REPO_ROOT / "docsrc" / "_static" / "leonardo_studio" / "studio_scene.json"
    scene_data = json.loads(scene_json_path.read_text(encoding="utf-8"))
    hollow_solids = [s for s in scene_data["solids"] if s["mode"] == "vacuum"]

    out_root = REPO_ROOT / "ingetrazo_3d"
    models_out = out_root / "models"
    static_models_out = REPO_ROOT / "docsrc" / "_static" / "leonardo_studio" / "models"
    models_out.mkdir(parents=True, exist_ok=True)
    static_models_out.mkdir(parents=True, exist_ok=True)

    audit_summary: dict[str, Any] = {"scale_m": SCALE_M, "plates": []}

    # Combined 6-solid workshop gallery scene
    workshop = Scene()
    _register_pacioli_layers(workshop)
    ws_attrs = _register_pacioli_materials(workshop)

    spacing_m = 0.28
    half_span = 0.5 * (len(hollow_solids) - 1) * spacing_m

    for idx, rec in enumerate(hollow_solids):
        sc = Scene()
        _register_pacioli_layers(sc)
        attrs = _register_pacioli_materials(sc)
        populate_polyhedron_in_scene(sc, rec, attrs)

        audit = audit_scene_solids(sc)
        if audit["non_solid_count"] != 0:
            raise RuntimeError(
                f"Plate {rec['plate_num']} failed IngeTrazo solid_report audit: {audit['non_solid_names']}"
            )

        igz_name = f"{rec['slug']}.igz"
        save_scene(sc, models_out / igz_name)
        save_scene(sc, static_models_out / igz_name)
        audit_summary["plates"].append(
            {
                "plate_num": int(rec["plate_num"]),
                "slug": rec["slug"],
                "igz": igz_name,
                **audit,
            }
        )
        print(
            f"[IGZ] {igz_name}: groups={audit['group_count']}, "
            f"solids={audit['solid_count']}, non_solid={audit['non_solid_count']}, "
            f"vol={audit['total_volume_m3']} m3"
        )

        x_off = idx * spacing_m - half_span
        populate_polyhedron_in_scene(
            workshop,
            rec,
            ws_attrs,
            offset_m=(x_off, 0.0, 0.0),
            prefix=f"P{int(rec['plate_num']):02d}",
        )

    ws_audit = audit_scene_solids(workshop)
    if ws_audit["non_solid_count"] != 0:
        raise RuntimeError(f"Workshop failed solid_report audit: {ws_audit['non_solid_names']}")

    ws_igz = out_root / "pacioli_leonardo_workshop.igz"
    ws_obj = out_root / "pacioli_leonardo_workshop.obj"
    save_scene(workshop, ws_igz)
    save_obj(workshop, ws_obj)
    audit_summary["workshop"] = {"igz": ws_igz.name, "obj": ws_obj.name, **ws_audit}
    (out_root / "fabrica_audit.json").write_text(
        json.dumps(audit_summary, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"[WORKSHOP] {ws_igz.name}: groups={ws_audit['group_count']}, "
        f"solids={ws_audit['solid_count']}, non_solid={ws_audit['non_solid_count']}"
    )

    if live:
        import ingetrazo_mcp

        code = (
            f"import sys; sys.path.insert(0, '{REPO_ROOT}'); "
            "from ingetrazo_3d.build_ingetrazo_polyhedra import populate_polyhedron_in_scene, _register_pacioli_layers, PACIOLI_FAB_MATERIALS; "
            "from phiarchitect.fabrica.ingetrazo_kit import register_fabrica_materials; "
            "import json; "
            f"data = json.loads(open('{scene_json_path}').read()); "
            "rec = next(s for s in data['solids'] if s['plate_num'] == 28); "
            "scene.clear(); _register_pacioli_layers(scene); attrs = register_fabrica_materials(scene, PACIOLI_FAB_MATERIALS); "
            "populate_polyhedron_in_scene(scene, rec, attrs); viewport.update(); print('Loaded Plate 28')"
        )
        print("Live IngeTrazo response:", ingetrazo_mcp._bridge("run_python", {"code": code}))

    return audit_summary


def main() -> int:
    """CLI entrypoint for Pacioli Fabrica + IngeTrazo CAD builds."""
    parser = argparse.ArgumentParser(description="Build Pacioli polyhedra in Fabrica + IngeTrazo (.igz)")
    parser.add_argument("--live", action="store_true", help="Push Plate 28 live to running IngeTrazo TCP bridge")
    args = parser.parse_args()
    build_all_ingetrazo_models(live=args.live)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
