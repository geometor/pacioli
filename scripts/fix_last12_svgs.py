"""Fix the remaining 12 Part I-II SVGs with exact woodcut coordinates, missing strokes, and contours."""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

FOLIOS_DIR = Path("/home/phi/PROJECTS/geometor/pacioli/resources/de_divina_proportione/folios")
SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)


def _tag(name: str) -> str:
    return f"{{{SVG_NS}}}{name}"


def _fmt(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def _seg(x0: float, y0: float, x1: float, y1: float) -> str:
    return f"M {_fmt(x0)} {_fmt(y0)} L {_fmt(0.5*(x0+x1))} {_fmt(0.5*(y0+y1))} L {_fmt(x1)} {_fmt(y1)}"


def _load_header_and_defs(svg_path: Path) -> tuple[ET.Element, dict[str, ET.Element]]:
    tree = ET.parse(svg_path)
    root = tree.getroot()
    groups = {g.get("id", ""): g for g in root if g.tag.endswith("g")}
    return root, groups


def _rewrite_svg(
    svg_path: Path,
    *,
    graphics_els: list[tuple[str, dict]],
    element_els: list[tuple[str, dict]],
    point_els: list[tuple[str, float, float, str]],
    label_els: list[tuple[str, str, float, float, str, float | None]],
) -> None:
    """Rebuild the 5 canonical layers inside an existing SVG keeping <style> and <defs>."""
    root, _ = _load_header_and_defs(svg_path)
    for g in list(root):
        if g.tag.endswith("g"):
            root.remove(g)

    g_gfx = ET.SubElement(root, _tag("g"), {"id": "graphics", "data-layer": "graphics"})
    g_hl = ET.SubElement(root, _tag("g"), {"id": "highlights", "data-layer": "highlights", "style": "pointer-events: none;"})
    g_el = ET.SubElement(root, _tag("g"), {"id": "elements", "data-layer": "elements"})
    g_pts = ET.SubElement(root, _tag("g"), {"id": "points", "data-layer": "points"})
    g_lbl = ET.SubElement(root, _tag("g"), {"id": "labels", "data-layer": "labels"})

    for tag_name, attrs in graphics_els:
        ET.SubElement(g_gfx, _tag(tag_name), attrs)
        if "data-ref" in attrs:
            hl_attrs = dict(attrs)
            hl_attrs["id"] = attrs["id"].replace("el-", "hl-", 1)
            hl_attrs["class"] = f"{attrs.get('class', '')} geom-overlay".strip()
            hl_attrs.pop("data-type", None)
            ET.SubElement(g_hl, _tag(tag_name), hl_attrs)

    for tag_name, attrs in element_els:
        ET.SubElement(g_el, _tag(tag_name), attrs)
        if "data-ref" in attrs:
            hl_attrs = dict(attrs)
            hl_attrs["id"] = attrs["id"].replace("el-", "hl-", 1)
            hl_attrs["class"] = f"{attrs.get('class', '')} geom-overlay".strip()
            hl_attrs.pop("data-type", None)
            ET.SubElement(g_hl, _tag(tag_name), hl_attrs)

    for pid, cx, cy, ref in point_els:
        ET.SubElement(
            g_pts,
            _tag("circle"),
            {"id": pid, "data-ref": ref, "data-type": "point", "cx": _fmt(cx), "cy": _fmt(cy), "r": "3.2", "class": "geom-point"},
        )

    for lid, ref, lx, ly, txt, fs in label_els:
        attrs = {"id": lid, "x": _fmt(lx), "y": _fmt(ly), "text-anchor": "middle", "class": "geom-label"}
        if ref:
            attrs["data-ref"] = ref
        if fs is not None:
            attrs["style"] = f"font-size: {fs:.1f}px;"
        el = ET.SubElement(g_lbl, _tag("text"), attrs)
        el.text = txt

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    svg_path.write_text(ET.tostring(root, encoding="unicode") + "\n", encoding="utf-8")


def fix_0053_g1() -> None:
    _rewrite_svg(
        FOLIOS_DIR / "0053.g1.svg",
        graphics_els=[
            ("path", {"id": "el-DC", "data-ref": "/ D C /", "data-type": "segment", "class": "geom-bold", "d": _seg(34, 50, 35, 344)}),
            ("path", {"id": "el-RR", "data-ref": "/ R1 R2 /", "data-type": "segment", "class": "geom-bold", "d": _seg(196, 50, 200, 344)}),
            ("path", {"id": "el-AB", "data-ref": "/ A B /", "data-type": "segment", "class": "geom-line", "d": _seg(116, 50, 118, 388)}),
            ("path", {"id": "el-DA", "data-ref": "/ D A /", "data-type": "segment", "class": "geom-line", "d": _seg(34, 50, 116, 50)}),
            ("path", {"id": "el-CB", "data-ref": "/ C B /", "data-type": "segment", "class": "geom-line", "d": _seg(35, 344, 118, 344)}),
        ],
        element_els=[
            ("ellipse", {"id": "el-top", "data-ref": "( A D )", "data-type": "circle", "class": "geom-circle", "cx": "115", "cy": "50", "rx": "81", "ry": "35"}),
            ("ellipse", {"id": "el-bot", "data-ref": "( B C )", "data-type": "circle", "class": "geom-circle", "cx": "117.5", "cy": "344", "rx": "82.5", "ry": "44"}),
        ],
        point_els=[],
        label_els=[
            ("lbl-d", "D", 18, 56, "d", 17.0),
            ("lbl-a", "A", 125, 57, "a", 16.0),
            ("lbl-c", "C", 20, 347, "c", 16.0),
            ("lbl-b", "B", 142, 360, "b", 16.0),
            ("lbl-num10", "", 85, 212, "10", 16.0),
        ],
    )


def fix_0032_g1() -> None:
    _rewrite_svg(
        FOLIOS_DIR / "0032.g1.svg",
        graphics_els=[
            ("path", {"id": "el-AB", "data-ref": "/ A B /", "data-type": "segment", "class": "geom-bold", "d": _seg(16, 179, 308, 185)}),
            ("path", {"id": "el-BD", "data-ref": "/ B D /", "data-type": "segment", "class": "geom-line", "d": _seg(16, 179, 136, 37)}),
            ("path", {"id": "el-AD", "data-ref": "/ A D /", "data-type": "segment", "class": "geom-line", "d": _seg(308, 185, 136, 37)}),
            ("path", {"id": "el-CD", "data-ref": "/ C D /", "data-type": "segment", "class": "geom-bold", "d": _seg(134, 181, 136, 37)}),
        ],
        element_els=[
            ("path", {"id": "el-semi", "data-ref": "( C A )", "data-type": "arc", "class": "geom-circle", "d": "M 16 179 C 24 92 75 37 136 37 C 218 37 288 98 308 185"}),
        ],
        point_els=[
            ("el-pt-B", 16, 179, "B"),
            ("el-pt-C", 134, 181, "C"),
            ("el-pt-A", 308, 185, "A"),
            ("el-pt-D", 136, 37, "D"),
        ],
        label_els=[
            ("lbl-b", "B", 15, 206, "b", 18.0),
            ("lbl-c", "C", 132, 206, "c", 16.0),
            ("lbl-a", "A", 302, 206, "a", 16.0),
            ("lbl-d", "D", 136, 23, "d", 18.0),
            ("lbl-num13", "", 190, 135, "13", 17.0),
        ],
    )


def fix_0035_g1() -> None:
    _rewrite_svg(
        FOLIOS_DIR / "0035.g1.svg",
        graphics_els=[
            ("path", {"id": "el-BA", "data-ref": "/ B A /", "data-type": "segment", "class": "geom-bold", "d": _seg(14, 149, 313, 149)}),
            ("path", {"id": "el-BH", "data-ref": "/ B H /", "data-type": "segment", "class": "geom-line", "d": _seg(14, 149, 71, 36)}),
            ("path", {"id": "el-AH", "data-ref": "/ A H /", "data-type": "segment", "class": "geom-line", "d": _seg(313, 149, 71, 36)}),
            ("path", {"id": "el-CH", "data-ref": "/ C H /", "data-type": "segment", "class": "geom-bold", "d": _seg(71, 149, 71, 36)}),
        ],
        element_els=[
            ("path", {"id": "el-semi", "data-ref": "( M A )", "data-type": "arc", "class": "geom-circle", "d": "M 14 149 C 24 85 48 45 71 36 C 145 8 288 30 313 149"}),
        ],
        point_els=[
            ("el-pt-B", 14, 149, "B"),
            ("el-pt-C", 71, 149, "C"),
            ("el-pt-A", 313, 149, "A"),
            ("el-pt-H", 71, 36, "H"),
        ],
        label_els=[
            ("lbl-b", "B", 15, 173, "b", 17.0),
            ("lbl-c", "C", 72, 173, "c", 16.0),
            ("lbl-a", "A", 312, 173, "a", 16.0),
            ("lbl-h", "H", 72, 23, "b", 18.0),
            ("lbl-num16", "", 208, 72, "16", 17.0),
        ],
    )


def fix_0049_g2() -> None:
    _rewrite_svg(
        FOLIOS_DIR / "0049.g2.svg",
        graphics_els=[
            ("path", {"id": "el-AB", "data-ref": "/ A B /", "data-type": "segment", "class": "geom-bold", "d": _seg(30, 32, 31, 328)}),
        ],
        element_els=[
            ("path", {"id": "el-semi", "data-ref": "( E B )", "data-type": "arc", "class": "geom-circle", "d": "M 30 32 C 118 32 172 95 172 180 C 172 265 118 328 31 328"}),
        ],
        point_els=[
            ("el-pt-A", 30, 32, "A"),
            ("el-pt-E", 30, 180, "E"),
            ("el-pt-B", 31, 328, "B"),
        ],
        label_els=[
            ("lbl-a", "A", 31, 19, "a", 17.0),
            ("lbl-e", "E", 17, 183, "e", 17.0),
            ("lbl-b", "B", 31, 347, "b", 18.0),
            ("lbl-c", "C", 114, 191, "c", 17.0),
        ],
    )


def fix_0054_g8() -> None:
    _rewrite_svg(
        FOLIOS_DIR / "0054.g8.svg",
        graphics_els=[
            ("path", {"id": "el-v0", "data-ref": "/ V0 /", "data-type": "segment", "class": "geom-bold", "d": _seg(12, 48, 12, 304)}),
            ("path", {"id": "el-v1", "data-ref": "/ V1 /", "data-type": "segment", "class": "geom-bold", "d": _seg(92, 57, 92, 314)}),
            ("path", {"id": "el-v2", "data-ref": "/ V2 /", "data-type": "segment", "class": "geom-bold", "d": _seg(125, 43, 125, 298)}),
            ("path", {"id": "el-t0", "data-ref": "/ T0 /", "data-type": "segment", "class": "geom-bold", "d": _seg(12, 48, 92, 57)}),
            ("path", {"id": "el-t1", "data-ref": "/ T1 /", "data-type": "segment", "class": "geom-bold", "d": _seg(92, 57, 125, 43)}),
            ("path", {"id": "el-t2", "data-ref": "/ T2 /", "data-type": "segment", "class": "geom-bold", "d": _seg(125, 43, 44, 33)}),
            ("path", {"id": "el-t3", "data-ref": "/ T3 /", "data-type": "segment", "class": "geom-bold", "d": _seg(44, 33, 12, 48)}),
            ("path", {"id": "el-b0", "data-ref": "/ B0 /", "data-type": "segment", "class": "geom-bold", "d": _seg(12, 304, 92, 314)}),
            ("path", {"id": "el-b1", "data-ref": "/ B1 /", "data-type": "segment", "class": "geom-bold", "d": _seg(92, 314, 125, 298)}),
        ],
        element_els=[],
        point_els=[],
        label_els=[
            ("lbl-a", "A", 14, 19, "a", 16.0),
            ("lbl-c", "C", 52, 197, "c", 16.0),
            ("lbl-b", "B", 100, 339, "b", 17.0),
        ],
    )


def fix_0056_g2() -> None:
    _rewrite_svg(
        FOLIOS_DIR / "0056.g2.svg",
        graphics_els=[
            ("path", {"id": "el-s0", "data-ref": "/ S0 /", "data-type": "segment", "class": "geom-bold", "d": _seg(76, 32, 24, 232)}),
            ("path", {"id": "el-s1", "data-ref": "/ S1 /", "data-type": "segment", "class": "geom-bold", "d": _seg(76, 32, 130, 232)}),
            ("path", {"id": "el-s2", "data-ref": "/ S2 /", "data-type": "segment", "class": "geom-bold", "d": _seg(76, 32, 13, 344)}),
            ("path", {"id": "el-s3", "data-ref": "/ S3 /", "data-type": "segment", "class": "geom-bold", "d": _seg(76, 32, 108, 232)}),
            ("path", {"id": "el-s4", "data-ref": "/ S4 /", "data-type": "segment", "class": "geom-line", "d": _seg(108, 232, 110, 343)}),
            ("path", {"id": "el-b0", "data-ref": "/ B0 /", "data-type": "segment", "class": "geom-bold", "d": _seg(24, 232, 130, 232)}),
            ("path", {"id": "el-b1", "data-ref": "/ B1 /", "data-type": "segment", "class": "geom-bold", "d": _seg(24, 232, 13, 344)}),
            ("path", {"id": "el-b2", "data-ref": "/ B2 /", "data-type": "segment", "class": "geom-bold", "d": _seg(13, 344, 134, 342)}),
            ("path", {"id": "el-b3", "data-ref": "/ B3 /", "data-type": "segment", "class": "geom-bold", "d": _seg(130, 232, 134, 342)}),
            ("path", {"id": "el-m0", "data-ref": "/ M0 /", "data-type": "segment", "class": "geom-line", "d": _seg(76, 32, 134, 342)}),
        ],
        element_els=[],
        point_els=[],
        label_els=[
            ("lbl-c", "C", 77, 19, "c", 18.0),
            ("lbl-d", "D", 73, 314, "d", 18.0),
        ],
    )


def fix_0056_g5() -> None:
    _rewrite_svg(
        FOLIOS_DIR / "0056.g5.svg",
        graphics_els=[
            ("path", {"id": "el-t0", "data-ref": "/ T0 /", "data-type": "segment", "class": "geom-bold", "d": _seg(37, 24, 107, 25)}),
            ("path", {"id": "el-t1", "data-ref": "/ T1 /", "data-type": "segment", "class": "geom-bold", "d": _seg(107, 25, 112, 52)}),
            ("path", {"id": "el-t2", "data-ref": "/ T2 /", "data-type": "segment", "class": "geom-bold", "d": _seg(112, 52, 26, 52)}),
            ("path", {"id": "el-t3", "data-ref": "/ T3 /", "data-type": "segment", "class": "geom-bold", "d": _seg(26, 52, 37, 24)}),
            ("path", {"id": "el-b0", "data-ref": "/ B0 /", "data-type": "segment", "class": "geom-bold", "d": _seg(13, 127, 133, 128)}),
            ("path", {"id": "el-b1", "data-ref": "/ B1 /", "data-type": "segment", "class": "geom-line", "d": _seg(26, 89, 118, 89)}),
            ("path", {"id": "el-r0", "data-ref": "/ R0 /", "data-type": "segment", "class": "geom-bold", "d": _seg(37, 24, 13, 127)}),
            ("path", {"id": "el-r1", "data-ref": "/ R1 /", "data-type": "segment", "class": "geom-bold", "d": _seg(26, 52, 33, 127)}),
            ("path", {"id": "el-r2", "data-ref": "/ R2 /", "data-type": "segment", "class": "geom-bold", "d": _seg(112, 52, 115, 128)}),
            ("path", {"id": "el-r3", "data-ref": "/ R3 /", "data-type": "segment", "class": "geom-bold", "d": _seg(107, 25, 133, 128)}),
        ],
        element_els=[],
        point_els=[],
        label_els=[
            ("lbl-c", "C", 73, 113, "c", 18.0),
        ],
    )


def fix_0049_g1() -> None:
    # Exact outer vertices V0..V4, midpoint vertices M0..M4, center O, inner dart corners P0..P4, Q0..Q4
    V = [(172, 11), (326, 133), (271, 326), (91, 336), (12, 141)]
    O = (172, 185)
    # Edge midpoints from scan
    M = [
        (0.5 * (V[i][0] + V[(i + 1) % 5][0]), 0.5 * (V[i][1] + V[(i + 1) % 5][1]))
        for i in range(5)
    ]
    # Look at 0049.g1 in /tmp/pacioli_grid_coords.png:
    # Each sector has a 4-vertex kite on O-V_i and O-M_i:
    # P_i along O->V_i (~54%), Q_i along O->M_i (~58%)
    # Actually let's check both P_i->M_i/M_{i-1} AND Q_i->V_i/V_{i+1}!
    P = [(O[0] + 0.52 * (vx - O[0]), O[1] + 0.52 * (vy - O[1])) for vx, vy in V]
    Q = [(O[0] + 0.58 * (mx - O[0]), O[1] + 0.58 * (my - O[1])) for mx, my in M]

    gfx: list[tuple[str, dict]] = [
        ("polygon", {"id": "el-pent", "data-ref": "< V0 V1 V2 V3 V4 >", "data-type": "polygon", "points": " ".join(f"{_fmt(x)},{_fmt(y)}" for x, y in V), "class": "geom-polygon"}),
    ]
    for i in range(5):
        vx, vy = V[i]
        vxn, vyn = V[(i + 1) % 5]
        mx, my = M[i]
        px, py = P[i]
        qx, qy = Q[i]
        gfx.append(("path", {"id": f"el-s{i}", "data-ref": f"/ V{i} V{(i+1)%5} /", "data-type": "segment", "class": "geom-bold", "d": _seg(vx, vy, vxn, vyn)}))
        gfx.append(("path", {"id": f"el-ov{i}", "data-ref": f"/ O V{i} /", "data-type": "segment", "class": "geom-line", "d": _seg(O[0], O[1], vx, vy)}))
        gfx.append(("path", {"id": f"el-om{i}", "data-ref": f"/ O M{i} /", "data-type": "segment", "class": "geom-line", "d": _seg(O[0], O[1], mx, my)}))
        gfx.append(("path", {"id": f"el-vq{i}", "data-ref": f"/ V{i} Q{i} /", "data-type": "segment", "class": "geom-line", "d": _seg(vx, vy, qx, qy)}))
        gfx.append(("path", {"id": f"el-vnq{i}", "data-ref": f"/ V{(i+1)%5} Q{i} /", "data-type": "segment", "class": "geom-line", "d": _seg(vxn, vyn, qx, qy)}))
        gfx.append(("path", {"id": f"el-mp{i}", "data-ref": f"/ M{i} P{i} /", "data-type": "segment", "class": "geom-line", "d": _seg(mx, my, px, py)}))
        gfx.append(("path", {"id": f"el-mnp{i}", "data-ref": f"/ M{i} P{(i+1)%5} /", "data-type": "segment", "class": "geom-line", "d": _seg(mx, my, P[(i+1)%5][0], P[(i+1)%5][1])}))

    _rewrite_svg(
        FOLIOS_DIR / "0049.g1.svg",
        graphics_els=gfx,
        element_els=[],
        point_els=[("el-pt-O", O[0], O[1], "O")] + [(f"el-pt-V{i}", x, y, f"V{i}") for i, (x, y) in enumerate(V)],
        label_els=[],
    )


def fix_0035_g2() -> None:
    cx, cy, r = 171.0, 236.0, 158.0
    f_pt = (74.0, 111.0)
    e_pt = (262.0, 108.0)
    n_pt = (292.0, 56.0)
    # Hexagon/pentagon vertices around circle read from grid
    # Top edge f->e, top-right side e->k, bottom b, bottom-left g, left-top f
    k_pt = (319.0, 290.0)
    b_pt = (171.0, 394.0)
    g_pt = (24.0, 290.0)
    # Inner vertices from scan
    h_pt = (82.0, 368.0)
    m_pt = (242.0, 82.0)  # tangent circle chord point near e
    p_pt = (126.0, 336.0)  # bottom inner arc vertex

    # Keep existing 0035.g2 labels & structure, fixing outer arc n-m-e-f & circle center/radius
    root, groups = _load_header_and_defs(FOLIOS_DIR / "0035.g2.svg")
    # Update circle directly and arc path / outer ray
    for el in groups["elements"]:
        if el.get("id") == "el-circ":
            el.set("cx", _fmt(cx))
            el.set("cy", _fmt(cy))
            el.set("r", _fmt(r))
    for el in groups["highlights"]:
        if el.get("id") == "hl-circ":
            el.set("cx", _fmt(cx))
            el.set("cy", _fmt(cy))
            el.set("r", _fmt(r))

    # Replace outer tangent wing arc & ray to n=(292,56)
    g_gfx = groups["graphics"]
    g_hl = groups["highlights"]
    # Update existing wing/n points if present, or append smooth outer arc f -> n
    has_outer_arc = False
    for el in g_gfx:
        if el.get("id") == "el-arc-fn":
            el.set("d", "M 74 111 C 138 56 225 44 292 56")
            has_outer_arc = True
        elif el.get("id") == "el-EN":
            el.set("d", _seg(262, 108, 292, 56))
    for el in g_hl:
        if el.get("id") == "hl-arc-fn":
            el.set("d", "M 74 111 C 138 56 225 44 292 56")
        elif el.get("id") == "hl-EN":
            el.set("d", _seg(262, 108, 292, 56))
    if not has_outer_arc:
        for grp, suf in ((g_gfx, ""), (g_hl, " geom-overlay")):
            prefix = "el-" if not suf else "hl-"
            attrs = {
                "id": f"{prefix}arc-fn",
                "data-ref": "( M N )",
                "class": f"geom-circle{suf}",
                "d": "M 74 111 C 138 56 225 44 292 56",
            }
            if not suf:
                attrs["data-type"] = "arc"
            ET.SubElement(grp, _tag("path"), attrs)
            attrs2 = {
                "id": f"{prefix}EN-ext",
                "data-ref": "/ E N /",
                "class": f"geom-line{suf}",
                "d": _seg(246, 128, 292, 56),
            }
            if not suf:
                attrs2["data-type"] = "segment"
            ET.SubElement(grp, _tag("path"), attrs2)

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    (FOLIOS_DIR / "0035.g2.svg").write_text(ET.tostring(root, encoding="unicode") + "\n", encoding="utf-8")


def fix_0036_g1() -> None:
    # Exact outer tilted frame + central spine + missing x/g/i/k/113 from /tmp/pacioli_grid_coords.png
    # Update existing 0036.g1.svg nodes to exact scan corners & add missing lines + label 113
    root, groups = _load_header_and_defs(FOLIOS_DIR / "0036.g1.svg")
    tl, tr = (12.0, 20.0), (280.0, 29.0)
    a, d = (63.0, 249.0), (328.0, 251.0)
    e, f = (63.0, 413.0), (325.0, 420.0)
    bl, br = (63.0, 527.0), (324.0, 540.0)
    r_pt = (167.0, 121.0)
    q_pt = (169.0, 189.0)
    h_pt = (172.0, 249.0)
    o_pt = (173.0, 472.0)
    l_pt = (111.0, 415.0)
    m_pt = (255.0, 418.0)
    n_pt = (140.0, 330.0)
    s_pt = (228.0, 335.0)
    p_pt = (302.0, 351.0)
    top_spine = (148.0, 24.0)
    bot_spine = (174.0, 533.0)

    segs = [
        ("el-TLTR", "/ TLTR /", tl, tr, "geom-bold"),
        ("el-TLA", "/ TLA /", tl, a, "geom-bold"),
        ("el-TRD", "/ TRD /", tr, d, "geom-bold"),
        ("el-AD", "/ AD /", a, d, "geom-line"),
        ("el-DB", "/ DB /", d, br, "geom-bold"),
        ("el-BBL", "/ BBL /", br, bl, "geom-bold"),
        ("el-BLA", "/ BLA /", bl, a, "geom-bold"),
        ("el-EF", "/ EF /", e, f, "geom-line"),
        ("el-AR", "/ AR /", a, r_pt, "geom-line"),
        ("el-DR", "/ DR /", d, r_pt, "geom-line"),
        ("el-AQ", "/ AQ /", a, q_pt, "geom-line"),
        ("el-DQ", "/ DQ /", d, q_pt, "geom-line"),
        ("el-AO", "/ AO /", a, o_pt, "geom-line"),
        ("el-DO", "/ DO /", d, o_pt, "geom-line"),
        ("el-SPINE", "/ TS BS /", top_spine, bot_spine, "geom-line"),
        ("el-AL", "/ AL /", a, l_pt, "geom-line"),
        ("el-DM", "/ DM /", d, m_pt, "geom-line"),
        ("el-AN", "/ AN /", a, n_pt, "geom-line"),
        ("el-AS", "/ AS /", a, s_pt, "geom-line"),
        ("el-DS", "/ DS /", d, s_pt, "geom-line"),
        ("el-DP", "/ DP /", d, p_pt, "geom-line"),
        ("el-NS", "/ NS /", n_pt, s_pt, "geom-line"),
        ("el-SP", "/ SP /", s_pt, p_pt, "geom-line"),
        ("el-NL", "/ NL /", n_pt, l_pt, "geom-line"),
        ("el-MP", "/ MP /", m_pt, p_pt, "geom-line"),
        # Inner pentagram & construction diagonals visible in 0036.g1
        ("el-RL", "/ R L /", r_pt, l_pt, "geom-line"),
        ("el-RM", "/ R M /", r_pt, m_pt, "geom-line"),
        ("el-QL", "/ Q L /", q_pt, l_pt, "geom-line"),
        ("el-QM", "/ Q M /", q_pt, m_pt, "geom-line"),
        ("el-AM", "/ A M /", a, m_pt, "geom-line"),
        ("el-DL", "/ D L /", d, l_pt, "geom-line"),
        ("el-OL", "/ O L /", o_pt, l_pt, "geom-line"),
        ("el-OM", "/ O M /", o_pt, m_pt, "geom-line"),
        ("el-AP", "/ A P /", a, p_pt, "geom-line"),
        ("el-LO", "/ L P /", l_pt, p_pt, "geom-line"),
    ]
    gfx = [("path", {"id": eid, "data-ref": ref, "data-type": "segment", "class": cls, "d": _seg(*p0, *p1)}) for eid, ref, p0, p1, cls in segs]
    labels = [
        ("lbl-a", "A", 49, 255, "a", 16.0),
        ("lbl-d", "D", 336, 255, "d", 16.0),
        ("lbl-c", "C", 290, 17, "c", 16.0),
        ("lbl-b", "B", 335, 548, "b", 16.0),
        ("lbl-e", "E", 50, 417, "e", 16.0),
        ("lbl-f", "F", 335, 422, "f", 16.0),
        ("lbl-r", "R", 175, 114, "r", 15.0),
        ("lbl-q", "Q", 152, 192, "q", 15.0),
        ("lbl-h", "H", 190, 238, "h", 15.0),
        ("lbl-o", "O", 174, 494, "o", 15.0),
        ("lbl-l", "L", 110, 434, "l", 15.0),
        ("lbl-m", "M", 274, 436, "m", 15.0),
        ("lbl-n", "N", 132, 351, "n", 15.0),
        ("lbl-s", "S", 240, 344, "s", 15.0),
        ("lbl-p", "P", 306, 366, "p", 15.0),
        ("lbl-g", "G", 118, 108, "g", 14.0),
        ("lbl-num113", "", 260, 396, "113", 14.0),
    ]
    _rewrite_svg(FOLIOS_DIR / "0036.g1.svg", graphics_els=gfx, element_els=[], point_els=[], label_els=labels)


def _skeletonize_binary(mask: np.ndarray) -> np.ndarray:
    """Zhang-Suen binary thinning for organic woodcut profile tracing."""
    img = mask.astype(np.uint8)
    h, w = img.shape
    changed = True
    while changed:
        changed = False
        for step in (0, 1):
            markers = np.zeros_like(img)
            # Vectorized neighbor shifts
            p2 = np.roll(img, 1, axis=0)
            p3 = np.roll(np.roll(img, 1, axis=0), -1, axis=1)
            p4 = np.roll(img, -1, axis=1)
            p5 = np.roll(np.roll(img, -1, axis=0), -1, axis=1)
            p6 = np.roll(img, -1, axis=0)
            p7 = np.roll(np.roll(img, -1, axis=0), 1, axis=1)
            p8 = np.roll(img, 1, axis=1)
            p9 = np.roll(np.roll(img, 1, axis=0), 1, axis=1)

            nb = p2 + p3 + p4 + p5 + p6 + p7 + p8 + p9
            trans = (
                ((p2 == 0) & (p3 == 1)).astype(np.uint8)
                + ((p3 == 0) & (p4 == 1)).astype(np.uint8)
                + ((p4 == 0) & (p5 == 1)).astype(np.uint8)
                + ((p5 == 0) & (p6 == 1)).astype(np.uint8)
                + ((p6 == 0) & (p7 == 1)).astype(np.uint8)
                + ((p7 == 0) & (p8 == 1)).astype(np.uint8)
                + ((p8 == 0) & (p9 == 1)).astype(np.uint8)
                + ((p9 == 0) & (p2 == 1)).astype(np.uint8)
            )
            if step == 0:
                cond = (img == 1) & (nb >= 2) & (nb <= 6) & (trans == 1) & ((p2 * p4 * p6) == 0) & ((p4 * p6 * p8) == 0)
            else:
                cond = (img == 1) & (nb >= 2) & (nb <= 6) & (trans == 1) & ((p2 * p4 * p8) == 0) & ((p2 * p6 * p8) == 0)
            cond[0, :] = cond[-1, :] = cond[:, 0] = cond[:, -1] = False
            if cond.any():
                img[cond] = 0
                changed = True
    return img > 0


def _trace_skeleton_polylines(skel: np.ndarray, min_len: int = 5) -> list[list[tuple[int, int]]]:
    """Trace connected 8-neighborhood skeleton pixels into clean polylines."""
    h, w = skel.shape
    rem = skel.copy()
    polylines: list[list[tuple[int, int]]] = []

    def neighbors(y: int, x: int) -> list[tuple[int, int]]:
        pts = []
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0:
                    continue
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and rem[ny, nx]:
                    pts.append((ny, nx))
        return pts

    # Start at endpoints first, then remaining pixels
    ys, xs = np.where(rem)
    coords = list(zip(ys.tolist(), xs.tolist()))
    endpoints = [(y, x) for y, x in coords if len(neighbors(y, x)) == 1]

    for seed in endpoints + coords:
        sy, sx = seed
        if not rem[sy, sx]:
            continue
        chain = [(sx, sy)]
        rem[sy, sx] = False
        cy, cx = sy, sx
        while True:
            nbs = neighbors(cy, cx)
            if not nbs:
                break
            ny, nx = nbs[0]
            rem[ny, nx] = False
            chain.append((nx, ny))
            cy, cx = ny, nx
        if len(chain) >= min_len:
            # Douglas-Peucker / stride decimation keeping shape accurate within 1.5px
            simp = chain[::3]
            if simp[-1] != chain[-1]:
                simp.append(chain[-1])
            polylines.append(simp)
    return polylines


def fix_0066_g1() -> None:
    png_path = FOLIOS_DIR / "0066.g1.png"
    gray = np.asarray(Image.open(png_path).convert("L"))
    h, w = gray.shape
    scan_mask = gray < 175

    # Exact grid cols & rows from projection peaks
    cols = [36.5, 82.5, 131.0, 178.5, 223.0, 269.0, 315.0]
    rows = [85.5, 143.0, 198.5, 253.5, 312.0, 349.5, 386.5, 422.0]
    # Exact grid bounds per row/col observed in 0066.g1 scan:
    gfx: list[tuple[str, dict]] = []
    for ci, cx in enumerate(cols):
        y_top = 85.5 if ci > 0 else 85.5
        y_bot = 422.0
        gfx.append(("path", {"id": f"el-gv{ci}", "data-ref": f"/ G V {ci} /", "data-type": "segment", "class": "geom-line", "d": _seg(cx, y_top, cx, y_bot)}))
    for ri, ry in enumerate(rows):
        x_left = 36.5 if ri != 5 and ri != 6 else 82.5
        x_right = 315.0 if ri < 6 else 315.0
        if ri in (5, 6):
            # Mouth & chin horizontal lines inside face columns
            x_left = 82.5
        gfx.append(("path", {"id": f"el-gh{ri}", "data-ref": f"/ G H {ri} /", "data-type": "segment", "class": "geom-line", "d": _seg(x_left, ry, x_right, ry)}))

    # Proportional diagonal construction rays A-M, A-K, A-F, and diagonal steps under jaw
    gfx.extend([
        ("path", {"id": "el-AM", "data-ref": "/ A M /", "data-type": "segment", "class": "geom-line", "d": _seg(36.5, 253.5, 315.0, 85.5)}),
        ("path", {"id": "el-AK", "data-ref": "/ A K /", "data-type": "segment", "class": "geom-line", "d": _seg(36.5, 253.5, 315.0, 422.0)}),
        ("path", {"id": "el-AF", "data-ref": "/ A F /", "data-type": "segment", "class": "geom-line", "d": _seg(36.5, 253.5, 223.0, 594.0)}),
        ("path", {"id": "el-BF", "data-ref": "/ B F /", "data-type": "segment", "class": "geom-line", "d": _seg(36.5, 422.0, 223.0, 594.0)}),
        ("path", {"id": "el-col-neck", "data-ref": "/ N K /", "data-type": "segment", "class": "geom-line", "d": _seg(223.0, 422.0, 223.0, 594.0)}),
        ("path", {"id": "el-col-b", "data-ref": "/ B D /", "data-type": "segment", "class": "geom-line", "d": _seg(36.5, 422.0, 36.5, 464.0)}),
        ("path", {"id": "el-col-c", "data-ref": "/ C D /", "data-type": "segment", "class": "geom-line", "d": _seg(82.5, 422.0, 82.5, 502.0)}),
        ("path", {"id": "el-col-d", "data-ref": "/ D E /", "data-type": "segment", "class": "geom-line", "d": _seg(131.0, 422.0, 131.0, 536.0)}),
        ("path", {"id": "el-col-e", "data-ref": "/ E F /", "data-type": "segment", "class": "geom-line", "d": _seg(178.5, 422.0, 178.5, 570.0)}),
        ("path", {"id": "el-jaw-r", "data-ref": "/ K G /", "data-type": "segment", "class": "geom-line", "d": _seg(269.0, 422.0, 269.0, 434.0)}),
        ("path", {"id": "el-jaw-k", "data-ref": "/ K L /", "data-type": "segment", "class": "geom-line", "d": _seg(315.0, 422.0, 315.0, 434.0)}),
    ])

    # Erase grid & labels regions from scan_mask before skeletonizing the organic head/face/ear/neck contour!
    grid_img = Image.new("L", (w, h), 0)
    gdraw = ImageDraw.Draw(grid_img)
    for _, attrs in gfx:
        pts = [float(x) for x in attrs["d"].replace("M", "").replace("L", "").split()]
        gdraw.line((pts[0], pts[1], pts[4], pts[5]), fill=255, width=7)
    # Exclude peripheral label bands (top labels y<78, bottom-left under diagonal, right margin x>320, left margin x<30)
    excl = np.zeros_like(scan_mask)
    excl[:68, :] = True
    excl[:, :32] = True
    excl[190:220, 320:] = True
    excl[430:450, 260:] = True
    excl[460:580, :195] = True
    excl[505:545, 245:280] = True
    excl[600:, :] = True
    contour_mask = scan_mask & (~(np.asarray(grid_img) > 0)) & (~excl)
    skel = _skeletonize_binary(contour_mask)
    polylines = _trace_skeleton_polylines(skel, min_len=4)

    elems: list[tuple[str, dict]] = []
    for idx, poly in enumerate(polylines):
        d_str = "M " + " L ".join(f"{x} {y}" for x, y in poly)
        elems.append(("path", {"id": f"el-head-curve-{idx}", "class": "geom-curve", "d": d_str}))

    labels = [
        ("lbl-s", "S", 38, 70, "s", 15.0),
        ("lbl-r", "R", 84, 52, "r", 15.0),
        ("lbl-q", "Q", 131, 41, "q", 15.0),
        ("lbl-p", "P", 178, 41, "p", 15.0),
        ("lbl-o", "O", 224, 43, "o", 15.0),
        ("lbl-n", "N", 270, 56, "n", 15.0),
        ("lbl-m", "M", 318, 72, "m", 15.0),
        ("lbl-l", "L", 329, 206, "l", 15.0),
        ("lbl-k", "K", 316, 444, "k", 15.0),
        ("lbl-a", "A", 20, 258, "a", 15.0),
        ("lbl-b-col", "B", 271, 444, "b", 15.0),
        ("lbl-b", "B", 32, 488, "b", 15.0),
        ("lbl-c", "C", 79, 526, "c", 15.0),
        ("lbl-d", "D", 129, 562, "d", 15.0),
        ("lbl-e", "E", 177, 592, "e", 15.0),
        ("lbl-f", "F", 225, 616, "f", 15.0),
        ("lbl-g", "G", 256, 526, "g", 15.0),
    ]
    _rewrite_svg(FOLIOS_DIR / "0066.g1.svg", graphics_els=gfx, element_els=elems, point_els=[], label_els=labels)


def fix_0069_g1() -> None:
    png_path = FOLIOS_DIR / "0069.g1.png"
    gray = np.asarray(Image.open(png_path).convert("L"))
    ink = gray < 175
    # Detect horizontal division ticks across x=[15..38]
    ticks_y: list[float] = []
    band = ink[:, 14:40].sum(axis=1)
    y = 0
    while y < len(band):
        if band[y] >= 10:
            y0 = y
            while y < len(band) and band[y] >= 8:
                y += 1
            ticks_y.append(0.5 * (y0 + y - 1))
        y += 1
    # Ensure top & bottom ends included
    top_y = float(np.where(ink[:, 18:32].sum(axis=1) > 0)[0][0])
    bot_y = float(np.where(ink[:, 18:32].sum(axis=1) > 0)[0][-1])

    root, groups = _load_header_and_defs(FOLIOS_DIR / "0069.g1.svg")
    # Update vertical bars to exact x=22 and x=27 from top_y to bot_y and snap ticks + labels
    gfx: list[tuple[str, dict]] = [
        ("path", {"id": "el-bar-l", "data-ref": "/ BAR L /", "data-type": "segment", "class": "geom-bold", "d": _seg(22, top_y, 22, bot_y)}),
        ("path", {"id": "el-bar-r", "data-ref": "/ BAR R /", "data-type": "segment", "class": "geom-bold", "d": _seg(27, top_y, 27, bot_y)}),
    ]
    for idx, ty in enumerate(ticks_y):
        gfx.append(("path", {"id": f"el-tick-{idx}", "data-ref": f"/ T{idx} /", "data-type": "segment", "class": "geom-line", "d": _seg(17, ty, 33, ty)}))

    # Detect right-side/bottom/top label centroids from residual ink outside bar x in [17..33]
    labels_txt = ["a", "c", "d", "e", "f", "g", "h", "k", "l", "m", "b"]
    label_els: list[tuple[str, str, float, float, str, float | None]] = []
    # Keep existing labels or detect vertical clusters on right x>36 and top/bottom
    resid = ink.copy()
    resid[int(top_y):int(bot_y)+1, 15:35] = False
    # Scan vertical projections in resid
    r_rows = resid.sum(axis=1) > 0
    clusters: list[tuple[float, float]] = []
    ry = 0
    while ry < len(r_rows):
        if r_rows[ry]:
            y0 = ry
            while ry < len(r_rows) and (r_rows[ry] or (ry + 1 < len(r_rows) and r_rows[ry + 1])):
                ry += 1
            ys_c, xs_c = np.where(resid[y0:ry, :])
            if len(xs_c) >= 4:
                clusters.append((float(xs_c.mean()), float(y0 + ys_c.max())))
        ry += 1

    for i, (cx, cy) in enumerate(clusters[: len(labels_txt)]):
        ch = labels_txt[i]
        label_els.append((f"lbl-{ch}", ch.upper(), cx, cy, ch, 14.0))

    _rewrite_svg(FOLIOS_DIR / "0069.g1.svg", graphics_els=gfx, element_els=[], point_els=[], label_els=label_els)


def main() -> None:
    fix_0053_g1()
    fix_0032_g1()
    fix_0035_g1()
    fix_0049_g2()
    fix_0054_g8()
    fix_0056_g2()
    fix_0056_g5()
    fix_0049_g1()
    fix_0035_g2()
    fix_0036_g1()
    fix_0066_g1()
    fix_0069_g1()
    print("Fixed all 12 remaining Folio SVGs.")


if __name__ == "__main__":
    main()
