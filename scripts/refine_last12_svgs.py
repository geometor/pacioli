"""Stage 3: Exact topology fix for 0049.g1/0066.g1 + cubic-bezier & local snap on last 12 SVGs."""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from refine_42_svgs import _distance_penalty, _fmt, _local, _parse_pts

FOLIOS_DIR = Path("/home/phi/PROJECTS/geometor/pacioli/resources/de_divina_proportione/folios")
SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)


def _tag(name: str) -> str:
    return f"{{{SVG_NS}}}{name}"


def _seg(x0: float, y0: float, x1: float, y1: float) -> str:
    return f"M {_fmt(x0)} {_fmt(y0)} L {_fmt(0.5*(x0+x1))} {_fmt(0.5*(y0+y1))} L {_fmt(x1)} {_fmt(y1)}"


def _rewrite_0049_g1() -> None:
    """Exact 20-ray Leonardo/Pacioli star-pentagon rosette on 0049.g1 (338x350)."""
    svg_path = FOLIOS_DIR / "0049.g1.svg"
    root = ET.parse(svg_path).getroot()
    for g in list(root):
        if g.tag.endswith("g"):
            root.remove(g)

    O = [167.0, 186.0]
    V = [[172.0, 11.0], [326.0, 133.0], [271.0, 326.0], [91.0, 336.0], [12.0, 141.0]]
    M = [[0.5 * (V[i][0] + V[(i + 1) % 5][0]), 0.5 * (V[i][1] + V[(i + 1) % 5][1])] for i in range(5)]

    # Angle rays measured directly on 0049.g1.png:
    # A_i sits between O->V_i and O->M_i at ~58% radius; B_i sits between O->M_i and O->V_{i+1} at ~58% radius
    def lerp_angle(p0: list[float], p1: list[float], frac: float = 0.58) -> list[float]:
        a0 = math.atan2(p0[1] - O[1], p0[0] - O[0])
        a1 = math.atan2(p1[1] - O[1], p1[0] - O[0])
        da = a1 - a0
        if da > math.pi:
            da -= 2 * math.pi
        elif da < -math.pi:
            da += 2 * math.pi
        am = a0 + 0.5 * da
        r_m = frac * 0.5 * (math.hypot(p0[0] - O[0], p0[1] - O[1]) + math.hypot(p1[0] - O[0], p1[1] - O[1]))
        return [O[0] + r_m * math.cos(am), O[1] + r_m * math.sin(am)]

    A = [lerp_angle(V[i], M[i], 0.62) for i in range(5)]
    B = [lerp_angle(M[i], V[(i + 1) % 5], 0.62) for i in range(5)]

    g_gfx = ET.SubElement(root, _tag("g"), {"id": "graphics", "data-layer": "graphics"})
    g_hl = ET.SubElement(root, _tag("g"), {"id": "highlights", "data-layer": "highlights", "style": "pointer-events: none;"})
    ET.SubElement(root, _tag("g"), {"id": "elements", "data-layer": "elements"})
    g_pts = ET.SubElement(root, _tag("g"), {"id": "points", "data-layer": "points"})
    ET.SubElement(root, _tag("g"), {"id": "labels", "data-layer": "labels"})

    def add_seg(eid: str, ref: str, p0: list[float], p1: list[float], cls: str = "geom-line") -> None:
        d = _seg(p0[0], p0[1], p1[0], p1[1])
        ET.SubElement(g_gfx, _tag("path"), {"id": f"el-{eid}", "data-ref": ref, "data-type": "segment", "class": cls, "d": d})
        ET.SubElement(g_hl, _tag("path"), {"id": f"hl-{eid}", "data-ref": ref, "class": f"{cls} geom-overlay", "d": d})

    pts_str = " ".join(f"{_fmt(x)},{_fmt(y)}" for x, y in V)
    ET.SubElement(g_gfx, _tag("polygon"), {"id": "el-pent", "data-ref": "< V0 V1 V2 V3 V4 >", "data-type": "polygon", "points": pts_str, "class": "geom-polygon"})
    ET.SubElement(g_hl, _tag("polygon"), {"id": "hl-pent", "data-ref": "< V0 V1 V2 V3 V4 >", "points": pts_str, "class": "geom-polygon geom-overlay"})

    for i in range(5):
        ni = (i + 1) % 5
        add_seg(f"s{i}", f"/ V{i} V{ni} /", V[i], V[ni], "geom-bold")
        add_seg(f"ov{i}", f"/ O V{i} /", O, V[i])
        add_seg(f"om{i}", f"/ O M{i} /", O, M[i])
        add_seg(f"oa{i}", f"/ O A{i} /", O, A[i])
        add_seg(f"ob{i}", f"/ O B{i} /", O, B[i])
        add_seg(f"va{i}", f"/ V{i} A{i} /", V[i], A[i])
        add_seg(f"am{i}", f"/ A{i} M{i} /", A[i], M[i])
        add_seg(f"mb{i}", f"/ M{i} B{i} /", M[i], B[i])
        add_seg(f"bv{i}", f"/ B{i} V{ni} /", B[i], V[ni])

    ET.SubElement(g_pts, _tag("circle"), {"id": "el-pt-O", "data-ref": "O", "data-type": "point", "cx": _fmt(O[0]), "cy": _fmt(O[1]), "r": "3.2", "class": "geom-point"})
    for i, (vx, vy) in enumerate(V):
        ET.SubElement(g_pts, _tag("circle"), {"id": f"el-pt-V{i}", "data-ref": f"V{i}", "data-type": "point", "cx": _fmt(vx), "cy": _fmt(vy), "r": "3.2", "class": "geom-point"})

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    svg_path.write_text(ET.tostring(root, encoding="unicode") + "\n", encoding="utf-8")


def _fix_0066_g1_clean() -> None:
    from fix_last12_svgs import _skeletonize_binary, _trace_skeleton_polylines, _rewrite_svg

    png_path = FOLIOS_DIR / "0066.g1.png"
    gray = np.asarray(Image.open(png_path).convert("L"))
    h, w = gray.shape
    scan_mask = gray < 175

    cols = [36.5, 82.5, 131.0, 178.5, 223.0, 269.0, 315.0]
    rows = [85.5, 143.0, 198.5, 253.5, 312.0, 349.5, 386.5, 422.0]
    gfx: list[tuple[str, dict]] = []
    for ci, cx in enumerate(cols):
        gfx.append(("path", {"id": f"el-gv{ci}", "data-ref": f"/ G V {ci} /", "data-type": "segment", "class": "geom-line", "d": _seg(cx, 85.5, cx, 422.0)}))
    for ri, ry in enumerate(rows):
        x_left = 82.5 if ri in (5, 6) else 36.5
        gfx.append(("path", {"id": f"el-gh{ri}", "data-ref": f"/ G H {ri} /", "data-type": "segment", "class": "geom-line", "d": _seg(x_left, ry, 315.0, ry)}))

    gfx.extend([
        ("path", {"id": "el-AM", "data-ref": "/ A M /", "data-type": "segment", "class": "geom-line", "d": _seg(36.5, 253.5, 315.0, 85.5)}),
        ("path", {"id": "el-AK", "data-ref": "/ A K /", "data-type": "segment", "class": "geom-line", "d": _seg(36.5, 253.5, 315.0, 422.0)}),
        ("path", {"id": "el-AF", "data-ref": "/ A F /", "data-type": "segment", "class": "geom-line", "d": _seg(36.5, 253.5, 223.0, 594.0)}),
        ("path", {"id": "el-BF", "data-ref": "/ B F /", "data-type": "segment", "class": "geom-line", "d": _seg(24.0, 422.0, 223.0, 594.0)}),
        ("path", {"id": "el-col-b", "data-ref": "/ B D /", "data-type": "segment", "class": "geom-line", "d": _seg(36.5, 422.0, 36.5, 434.0)}),
        ("path", {"id": "el-col-c", "data-ref": "/ C D /", "data-type": "segment", "class": "geom-line", "d": _seg(82.5, 422.0, 82.5, 474.0)}),
        ("path", {"id": "el-col-d", "data-ref": "/ D E /", "data-type": "segment", "class": "geom-line", "d": _seg(131.0, 422.0, 131.0, 515.0)}),
        ("path", {"id": "el-col-e", "data-ref": "/ E F /", "data-type": "segment", "class": "geom-line", "d": _seg(178.5, 422.0, 178.5, 555.0)}),
        ("path", {"id": "el-col-f", "data-ref": "/ F N /", "data-type": "segment", "class": "geom-line", "d": _seg(223.0, 422.0, 223.0, 594.0)}),
    ])

    # Erase grid lines and ONLY small localized label patches (keeping dome & back-of-head curve!)
    grid_img = Image.new("L", (w, h), 0)
    gdraw = ImageDraw.Draw(grid_img)
    for _, attrs in gfx:
        pts = [float(x) for x in attrs["d"].replace("M", "").replace("L", "").split()]
        gdraw.line((pts[0], pts[1], pts[4], pts[5]), fill=255, width=7)

    labels = [
        ("lbl-s", "S", 38, 60, "s", 16.0),
        ("lbl-r", "R", 81, 41, "r", 16.0),
        ("lbl-q", "Q", 131, 27, "q", 16.0),
        ("lbl-p", "P", 177, 25, "p", 16.0),
        ("lbl-o", "O", 224, 30, "o", 16.0),
        ("lbl-n", "N", 271, 46, "n", 16.0),
        ("lbl-m", "M", 322, 70, "m", 16.0),
        ("lbl-l", "L", 332, 204, "l", 16.0),
        ("lbl-k", "K", 316, 444, "k", 16.0),
        ("lbl-a", "A", 19, 258, "a", 16.0),
        ("lbl-b-col", "B", 271, 444, "b", 16.0),
        ("lbl-b", "B", 32, 488, "b", 16.0),
        ("lbl-c", "C", 79, 526, "c", 16.0),
        ("lbl-d", "D", 129, 562, "d", 16.0),
        ("lbl-e", "E", 177, 592, "e", 16.0),
        ("lbl-f", "F", 242, 622, "f", 16.0),
        ("lbl-g", "G", 240, 524, "g", 16.0),
    ]
    excl = np.zeros_like(scan_mask)
    for _, _, lx, ly, _, _ in labels:
        x0, x1 = max(0, int(lx - 14)), min(w, int(lx + 15))
        y0, y1 = max(0, int(ly - 18)), min(h, int(ly + 6))
        excl[y0:y1, x0:x1] = True

    contour_mask = scan_mask & (~(np.asarray(grid_img) > 0)) & (~excl)
    skel = _skeletonize_binary(contour_mask)
    polylines = _trace_skeleton_polylines(skel, min_len=4)

    elems: list[tuple[str, dict]] = []
    for idx, poly in enumerate(polylines):
        d_str = "M " + " L ".join(f"{x} {y}" for x, y in poly)
        elems.append(("path", {"id": f"el-head-curve-{idx}", "class": "geom-curve", "d": d_str}))

    _rewrite_svg(svg_path=png_path.with_suffix(".svg"), graphics_els=gfx, element_els=elems, point_els=[], label_els=labels)


def _parse_cubic_cmds(d: str) -> list[tuple] | None:
    """Parse path starting with M and followed by C segments: returns [(x0,y0), (c1x,c1y,c2x,c2y,x,y), ...]."""
    toks = re.findall(r"[MC]|[-+]?\d*\.?\d+", d)
    if not toks or toks[0] != "M" or "C" not in toks:
        return None
    pts: list[tuple] = [(float(toks[1]), float(toks[2]))]
    i = 3
    while i < len(toks):
        if toks[i] == "C":
            pts.append(tuple(float(toks[i + k]) for k in range(1, 7)))
            i += 7
        else:
            return None
    return pts


def _sample_cubic_loss(cubic_pts: list[tuple], dist: np.ndarray, w: int, h: int) -> float:
    p0 = cubic_pts[0]
    losses: list[float] = []
    for seg in cubic_pts[1:]:
        x1, y1, x2, y2, x3, y3 = seg
        ts = np.linspace(0.0, 1.0, 48)
        omt = 1.0 - ts
        xs = omt**3 * p0[0] + 3 * omt**2 * ts * x1 + 3 * omt * ts**2 * x2 + ts**3 * x3
        ys = omt**3 * p0[1] + 3 * omt**2 * ts * y1 + 3 * omt * ts**2 * y2 + ts**3 * y3
        xi = np.clip(np.round(xs).astype(int), 0, w - 1)
        yi = np.clip(np.round(ys).astype(int), 0, h - 1)
        d = dist[yi, xi]
        oob = np.maximum(0.0, 1.0 - xs) + np.maximum(0.0, xs - (w - 2.0)) + np.maximum(0.0, 1.0 - ys) + np.maximum(0.0, ys - (h - 2.0))
        losses.append(float(np.mean(d + 0.35 * np.maximum(0.0, d - 3.0) ** 2 + 5.0 * oob)))
        p0 = (x3, y3)
    return float(np.mean(losses)) if losses else 0.0


def _refine_cubic_curves_and_nodes(gid: str) -> None:
    """Run local node + cubic-bezier control-point + label snapping directly on gid.svg."""
    from refine_42_svgs import _refine_svg

    svg_path = FOLIOS_DIR / f"{gid}.svg"
    # First run refine_42_svgs local vertex/ellipse/label snap
    _refine_svg(svg_path)

    # Now optimize any cubic Bezier C paths in elements/graphics (curves + shared endpoints!)
    png_path = svg_path.with_suffix(".png")
    gray = np.asarray(Image.open(png_path).convert("L"))
    h, w = gray.shape
    dist = _distance_penalty(gray < 175)

    tree = ET.parse(svg_path)
    root = tree.getroot()
    groups = {g.get("id", ""): g for g in root if _local(g.tag) == "g"}
    hl_by_ref: dict[str, list[ET.Element]] = {}
    if "highlights" in groups:
        for el in groups["highlights"]:
            r = el.get("data-ref", "")
            if r:
                hl_by_ref.setdefault(r, []).append(el)

    changed = False
    for lname in ("elements", "graphics"):
        g = groups.get(lname)
        if g is None:
            continue
        for el in g:
            if _local(el.tag) != "path":
                continue
            cpts = _parse_cubic_cmds(el.get("d", ""))
            if not cpts:
                continue
            changed = True
            # Keep endpoints fixed (already snapped by _refine_svg) or adjust endpoint if standalone,
            # and optimize intermediate control points (x1, y1, x2, y2) and shared middle node if >1 cubic
            segs = [list(s) for s in cpts[1:]]
            p_start = list(cpts[0])

            def eval_c() -> float:
                return _sample_cubic_loss([tuple(p_start)] + [tuple(s) for s in segs], dist, w, h)

            best = eval_c()
            for step in (12.0, 6.0, 3.0, 1.5, 0.7):
                for _ in range(4):
                    moved = False
                    # Move endpoints if needed? Move start/end and control points!
                    for si in range(len(segs)):
                        # Move control points (0,1) and (2,3), and if middle junction move junction (4,5) + next start
                        idx_pairs = [(0, 1), (2, 3)]
                        if si == len(segs) - 1:
                            idx_pairs.append((4, 5))
                        for ix, iy in idx_pairs:
                            for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step)):
                                segs[si][ix] += dx
                                segs[si][iy] += dy
                                val = eval_c()
                                if val < best - 1e-4:
                                    best = val
                                    moved = True
                                else:
                                    segs[si][ix] -= dx
                                    segs[si][iy] -= dy
                        if si + 1 < len(segs):
                            # Junction vertex segs[si][4:6]
                            for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step)):
                                segs[si][4] += dx
                                segs[si][5] += dy
                                val = eval_c()
                                if val < best - 1e-4:
                                    best = val
                                    moved = True
                                else:
                                    segs[si][4] -= dx
                                    segs[si][5] -= dy
                    # Start point
                    for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step)):
                        p_start[0] += dx
                        p_start[1] += dy
                        val = eval_c()
                        if val < best - 1e-4:
                            best = val
                            moved = True
                        else:
                            p_start[0] -= dx
                            p_start[1] -= dy
                    if not moved:
                        break

            d_new = f"M {_fmt(p_start[0])} {_fmt(p_start[1])} " + " ".join(
                f"C {_fmt(s[0])} {_fmt(s[1])} {_fmt(s[2])} {_fmt(s[3])} {_fmt(s[4])} {_fmt(s[5])}"
                for s in segs
            )
            el.set("d", d_new)
            for hel in hl_by_ref.get(el.get("data-ref", ""), []):
                hel.set("d", d_new)

    if changed:
        ET.indent(tree, space="  ")
        svg_path.write_text(ET.tostring(root, encoding="unicode") + "\n", encoding="utf-8")


def main() -> None:
    _rewrite_0049_g1()
    _fix_0066_g1_clean()
    targets = [
        "0056.g5", "0032.g1", "0054.g8", "0049.g2", "0035.g1",
        "0036.g1", "0049.g1", "0053.g1", "0035.g2", "0056.g2",
        "0069.g1", "0066.g1",
    ]
    for gid in targets:
        _refine_cubic_curves_and_nodes(gid)
        print("Refined Stage 3:", gid)


if __name__ == "__main__":
    main()
