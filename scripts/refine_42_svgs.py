"""Stage 2: Per-vertex, circle/ellipse/arc, and residual-ink label calibration for Folio SVGs."""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

FOLIOS_DIR = Path("/home/phi/PROJECTS/geometor/pacioli/resources/de_divina_proportione/folios")
SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)


def _local(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _fmt(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def _parse_pts(s: str) -> list[tuple[float, float]]:
    nums = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", s)]
    return [(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]


def _parse_path(d: str) -> list:
    tokens = re.findall(r"[MLAZmlaz]|[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", d)
    cmds: list = []
    i = 0
    cmd = ""
    while i < len(tokens):
        t = tokens[i]
        if t.isalpha():
            cmd = t
            i += 1
            if cmd in ("Z", "z"):
                cmds.append((cmd,))
            continue
        if cmd in ("M", "L"):
            cmds.append((cmd, float(tokens[i]), float(tokens[i + 1])))
            i += 2
        elif cmd == "A":
            cmds.append((
                "A",
                float(tokens[i]),
                float(tokens[i + 1]),
                float(tokens[i + 2]),
                int(float(tokens[i + 3])),
                int(float(tokens[i + 4])),
                float(tokens[i + 5]),
                float(tokens[i + 6]),
            ))
            i += 7
        else:
            i += 1
    return cmds


def _distance_penalty(scan_mask: np.ndarray) -> np.ndarray:
    """Compute signed distance penalty field: 0 on ink, fast BFS chamfer outside."""
    h, w = scan_mask.shape
    dist = np.full((h, w), 999.0, dtype=np.float32)
    dist[scan_mask] = 0.0
    # 2-pass chamfer distance (3-4 metric / 3 approximation)
    for y in range(h):
        for x in range(w):
            v = dist[y, x]
            if v == 0.0:
                continue
            if y > 0:
                v = min(v, dist[y - 1, x] + 1.0)
                if x > 0:
                    v = min(v, dist[y - 1, x - 1] + 1.414)
                if x + 1 < w:
                    v = min(v, dist[y - 1, x + 1] + 1.414)
            if x > 0:
                v = min(v, dist[y, x - 1] + 1.0)
            dist[y, x] = v
    for y in range(h - 1, -1, -1):
        for x in range(w - 1, -1, -1):
            v = dist[y, x]
            if v == 0.0:
                continue
            if y + 1 < h:
                v = min(v, dist[y + 1, x] + 1.0)
                if x > 0:
                    v = min(v, dist[y + 1, x - 1] + 1.414)
                if x + 1 < w:
                    v = min(v, dist[y + 1, x + 1] + 1.414)
            if x + 1 < w:
                v = min(v, dist[y, x + 1] + 1.0)
            dist[y, x] = v
    return dist


def _sample_seg_loss(
    x0: float, y0: float, x1: float, y1: float, dist: np.ndarray, w: int, h: int
) -> float:
    n = max(8, int(math.hypot(x1 - x0, y1 - y0)))
    xs = np.clip(np.round(np.linspace(x0, x1, n)).astype(int), 0, w - 1)
    ys = np.clip(np.round(np.linspace(y0, y1, n)).astype(int), 0, h - 1)
    d = dist[ys, xs]
    # Penalize deviation beyond 1px, heavily penalize > 4px, plus mild out-of-bounds penalty
    oob = (
        max(0.0, 2.0 - x0)
        + max(0.0, x0 - (w - 3.0))
        + max(0.0, 2.0 - x1)
        + max(0.0, x1 - (w - 3.0))
        + max(0.0, 2.0 - y0)
        + max(0.0, y0 - (h - 3.0))
        + max(0.0, 2.0 - y1)
        + max(0.0, y1 - (h - 3.0))
    )
    return float(np.mean(d + 0.35 * np.maximum(0.0, d - 3.0) ** 2)) + 5.0 * oob


def _sample_circle_loss(
    cx: float, cy: float, r: float, dist: np.ndarray, w: int, h: int
) -> float:
    if r < 5.0:
        return 1e6
    n = max(36, int(2 * math.pi * r))
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    xs = np.round(cx + r * np.cos(ang)).astype(int)
    ys = np.round(cy + r * np.sin(ang)).astype(int)
    valid = (xs >= 0) & (xs < w) & (ys >= 0) & (ys < h)
    oob = float((~valid).sum()) * 25.0
    xs_c = np.clip(xs, 0, w - 1)
    ys_c = np.clip(ys, 0, h - 1)
    d = dist[ys_c, xs_c]
    return float(np.mean(d + 0.35 * np.maximum(0.0, d - 3.0) ** 2)) + oob / n


def _sample_ellipse_loss(
    cx: float, cy: float, rx: float, ry: float, dist: np.ndarray, w: int, h: int
) -> float:
    if rx < 5.0 or ry < 3.0:
        return 1e6
    n = 72
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    xs = np.round(cx + rx * np.cos(ang)).astype(int)
    ys = np.round(cy + ry * np.sin(ang)).astype(int)
    valid = (xs >= 0) & (xs < w) & (ys >= 0) & (ys < h)
    oob = float((~valid).sum()) * 25.0
    xs_c = np.clip(xs, 0, w - 1)
    ys_c = np.clip(ys, 0, h - 1)
    d = dist[ys_c, xs_c]
    return float(np.mean(d + 0.35 * np.maximum(0.0, d - 3.0) ** 2)) + oob / n


def _sample_arc_loss(
    x0: float,
    y0: float,
    rx: float,
    ry: float,
    sweep: int,
    x1: float,
    y1: float,
    dist: np.ndarray,
    w: int,
    h: int,
) -> float:
    if rx < 5.0 or ry < 5.0:
        return 1e6
    # Sample elliptical/circular arc cleanly
    dx, dy = x1 - x0, y1 - y0
    d_ch = math.hypot(dx, dy)
    if d_ch < 1e-3:
        return 1e6
    # Transform chord into unit-circle space scaled by (rx, ry)
    ux, uy = dx / rx, dy / ry
    du = math.hypot(ux, uy)
    if du > 2.0:
        scale = du / 2.0 * 1.001
        rx *= scale
        ry *= scale
        ux, uy = dx / rx, dy / ry
        du = math.hypot(ux, uy)
    mx, my = 0.5 * (x0 / rx + x1 / rx), 0.5 * (y0 / ry + y1 / ry)
    h_u = math.sqrt(max(0.0, 1.0 - 0.25 * du * du))
    nx, ny = -uy / du, ux / du
    sign = 1.0 if sweep == 0 else -1.0
    ucx, ucy = mx + sign * h_u * nx, my + sign * h_u * ny
    a0 = math.atan2(y0 / ry - ucy, x0 / rx - ucx)
    a1 = math.atan2(y1 / ry - ucy, x1 / rx - ucx)
    da = a1 - a0
    if sweep == 1 and da < 0:
        da += 2 * math.pi
    elif sweep == 0 and da > 0:
        da -= 2 * math.pi
    ts = np.linspace(0.0, 1.0, 64)
    ang = a0 + da * ts
    xs = np.round((ucx + np.cos(ang)) * rx).astype(int)
    ys = np.round((ucy + np.sin(ang)) * ry).astype(int)
    valid = (xs >= 0) & (xs < w) & (ys >= 0) & (ys < h)
    oob = float((~valid).sum()) * 30.0
    xs_c = np.clip(xs, 0, w - 1)
    ys_c = np.clip(ys, 0, h - 1)
    d = dist[ys_c, xs_c]
    return float(np.mean(d + 0.35 * np.maximum(0.0, d - 3.0) ** 2)) + oob / 64.0


def _refine_svg(svg_path: Path) -> None:
    png_path = svg_path.with_suffix(".png")
    gray = np.asarray(Image.open(png_path).convert("L"))
    h, w = gray.shape
    scan_mask = gray < 175
    dist = _distance_penalty(scan_mask)

    tree = ET.parse(svg_path)
    root = tree.getroot()
    groups = {g.get("id", ""): g for g in root if _local(g.tag) == "g"}

    # Step 1: Collect unique vertex clusters from segments & polygons in graphics/elements (not labels)
    nodes: list[list[float]] = []

    def get_node_idx(x: float, y: float) -> int:
        for i, (nx, ny) in enumerate(nodes):
            if math.hypot(x - nx, y - ny) < 1.2:
                return i
        nodes.append([x, y])
        return len(nodes) - 1

    # Track elements bound to nodes:
    # seg_refs: (el, hl_el_or_none, idx0, idx1)
    seg_elems: list[tuple[ET.Element, int, int, bool]] = []
    poly_elems: list[tuple[ET.Element, list[int]]] = []
    pt_elems: list[tuple[ET.Element, int]] = []
    arc_elems: list[tuple[ET.Element, int, int, float, float, int]] = []
    circle_elems: list[ET.Element] = []
    ellipse_elems: list[ET.Element] = []

    for lname in ("graphics", "highlights", "elements", "points"):
        g = groups.get(lname)
        if g is None:
            continue
        for el in g:
            tag = _local(el.tag)
            if tag == "path":
                cmds = _parse_path(el.get("d", ""))
                if (
                    len(cmds) in (2, 3)
                    and cmds[0][0] == "M"
                    and all(c[0] == "L" for c in cmds[1:])
                ):
                    i0 = get_node_idx(cmds[0][1], cmds[0][2])
                    i1 = get_node_idx(cmds[-1][1], cmds[-1][2])
                    is_hl = lname == "highlights"
                    seg_elems.append((el, i0, i1, is_hl))
                elif len(cmds) == 2 and cmds[0][0] == "M" and cmds[1][0] == "A":
                    i0 = get_node_idx(cmds[0][1], cmds[0][2])
                    i1 = get_node_idx(cmds[1][6], cmds[1][7])
                    arc_elems.append((el, i0, i1, cmds[1][1], cmds[1][2], cmds[1][5]))
            elif tag == "polygon":
                pts = _parse_pts(el.get("points", ""))
                idxs = [get_node_idx(px, py) for px, py in pts]
                poly_elems.append((el, idxs))
            elif tag == "circle":
                if lname == "points" or "geom-point" in el.get("class", ""):
                    idx = get_node_idx(float(el.get("cx", 0)), float(el.get("cy", 0)))
                    pt_elems.append((el, idx))
                elif lname != "highlights":
                    circle_elems.append(el)
            elif tag == "ellipse" and lname != "highlights":
                ellipse_elems.append(el)

    # Record before-positions of nodes so labels can inherit local displacement
    orig_nodes = [(nx, ny) for nx, ny in nodes]

    # Build adjacency from nodes -> non-highlight segments & arcs
    node_segs: list[list[int]] = [[] for _ in nodes]
    for el, i0, i1, is_hl in seg_elems:
        if not is_hl and i0 != i1:
            node_segs[i0].append(i1)
            node_segs[i1].append(i0)

    # Optimize circles first (keeps circles super crisp)
    hl_by_ref: dict[str, list[ET.Element]] = {}
    if "highlights" in groups:
        for el in groups["highlights"]:
            ref = el.get("data-ref", "")
            if ref:
                hl_by_ref.setdefault(ref, []).append(el)

    for cel in circle_elems:
        cx = float(cel.get("cx", 0))
        cy = float(cel.get("cy", 0))
        r = float(cel.get("r", 10))
        best = _sample_circle_loss(cx, cy, r, dist, w, h)
        for step in (6.0, 3.0, 1.5, 0.7):
            for _ in range(8):
                moved = False
                for dcx, dcy, dr in (
                    (step, 0, 0), (-step, 0, 0), (0, step, 0), (0, -step, 0),
                    (0, 0, step), (0, 0, -step),
                    (step, step, 0), (-step, -step, 0), (step, -step, 0), (-step, step, 0),
                ):
                    val = _sample_circle_loss(cx + dcx, cy + dcy, r + dr, dist, w, h)
                    if val < best - 1e-4:
                        best = val
                        cx += dcx
                        cy += dcy
                        r += dr
                        moved = True
                if not moved:
                    break
        cel.set("cx", _fmt(cx))
        cel.set("cy", _fmt(cy))
        cel.set("r", _fmt(r))
        for hel in hl_by_ref.get(cel.get("data-ref", ""), []):
            if _local(hel.tag) == "circle":
                hel.set("cx", _fmt(cx))
                hel.set("cy", _fmt(cy))
                hel.set("r", _fmt(r))

    # Optimize ellipses
    for eel in ellipse_elems:
        cx = float(eel.get("cx", 0))
        cy = float(eel.get("cy", 0))
        rx = float(eel.get("rx", 10))
        ry = float(eel.get("ry", 10))
        best = _sample_ellipse_loss(cx, cy, rx, ry, dist, w, h)
        for step in (6.0, 3.0, 1.5, 0.7):
            for _ in range(10):
                moved = False
                for dcx, dcy, drx, dry in (
                    (step, 0, 0, 0), (-step, 0, 0, 0), (0, step, 0, 0), (0, -step, 0, 0),
                    (0, 0, step, 0), (0, 0, -step, 0), (0, 0, 0, step), (0, 0, 0, -step),
                ):
                    val = _sample_ellipse_loss(cx + dcx, cy + dcy, rx + drx, ry + dry, dist, w, h)
                    if val < best - 1e-4:
                        best = val
                        cx += dcx
                        cy += dcy
                        rx += drx
                        ry += dry
                        moved = True
                if not moved:
                    break
        eel.set("cx", _fmt(cx))
        eel.set("cy", _fmt(cy))
        eel.set("rx", _fmt(rx))
        eel.set("ry", _fmt(ry))
        for hel in hl_by_ref.get(eel.get("data-ref", ""), []):
            if _local(hel.tag) == "ellipse":
                hel.set("cx", _fmt(cx))
                hel.set("cy", _fmt(cy))
                hel.set("rx", _fmt(rx))
                hel.set("ry", _fmt(ry))

    # Optimize arcs (especially 0049.g2, 0066.g1) - clamp rx/ry within w/h
    for idx_a, (ael, i0, i1, rx, ry, sweep) in enumerate(arc_elems):
        x0, y0 = nodes[i0]
        x1, y1 = nodes[i1]
        best = _sample_arc_loss(x0, y0, rx, ry, sweep, x1, y1, dist, w, h)
        # Try scaling down rx if currently pushing outside image
        for cand_rx in (rx, 0.5 * rx, 0.65 * rx, 0.75 * rx, 0.85 * rx, w * 0.65, w * 0.75):
            val = _sample_arc_loss(x0, y0, cand_rx, ry, sweep, x1, y1, dist, w, h)
            if val < best:
                best = val
                rx = cand_rx
        for step in (8.0, 4.0, 2.0, 1.0):
            for _ in range(10):
                moved = False
                for drx, dry in ((step, 0), (-step, 0), (0, step), (0, -step)):
                    val = _sample_arc_loss(x0, y0, rx + drx, ry + dry, sweep, x1, y1, dist, w, h)
                    if val < best - 1e-4:
                        best = val
                        rx += drx
                        ry += dry
                        moved = True
                if not moved:
                    break
        arc_elems[idx_a] = (ael, i0, i1, rx, ry, sweep)

    # Optimize shared nodes locally against incident edges (plus incident arcs!)
    def node_loss(ni: int, px: float, py: float) -> float:
        loss = 0.0
        for nb in node_segs[ni]:
            nx, ny = nodes[nb]
            loss += _sample_seg_loss(px, py, nx, ny, dist, w, h)
        for ael, i0, i1, rx, ry, sweep in arc_elems:
            if ni == i0:
                loss += 2.0 * _sample_arc_loss(px, py, rx, ry, sweep, nodes[i1][0], nodes[i1][1], dist, w, h)
            elif ni == i1:
                loss += 2.0 * _sample_arc_loss(nodes[i0][0], nodes[i0][1], rx, ry, sweep, px, py, dist, w, h)
        return loss

    # Only refine nodes when diagram isn't a dense regular grid (preserve 0066.g1/0069.g1 grid regularity!)
    if svg_path.stem not in ("0066.g1", "0069.g1"):
        for step in (6.0, 3.0, 1.5, 0.75):
            for _ in range(3):
                for ni in range(len(nodes)):
                    if not node_segs[ni] and not any(ni in (a[1], a[2]) for a in arc_elems):
                        continue
                    px, py = nodes[ni]
                    best = node_loss(ni, px, py)
                    for dx, dy in (
                        (step, 0), (-step, 0), (0, step), (0, -step),
                        (step, step), (-step, -step), (step, -step), (-step, step),
                    ):
                        val = node_loss(ni, px + dx, py + dy)
                        if val < best - 1e-3:
                            best = val
                            px += dx
                            py += dy
                    nodes[ni] = [px, py]

    # Write back refined nodes to segments, polygons, points, arcs
    for el, i0, i1, _ in seg_elems:
        x0, y0 = nodes[i0]
        x1, y1 = nodes[i1]
        xm, ym = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        el.set("d", f"M {_fmt(x0)} {_fmt(y0)} L {_fmt(xm)} {_fmt(ym)} L {_fmt(x1)} {_fmt(y1)}")
    for el, idxs in poly_elems:
        el.set("points", " ".join(f"{_fmt(nodes[i][0])},{_fmt(nodes[i][1])}" for i in idxs))
    for el, idx in pt_elems:
        el.set("cx", _fmt(nodes[idx][0]))
        el.set("cy", _fmt(nodes[idx][1]))
    for ael, i0, i1, rx, ry, sweep in arc_elems:
        x0, y0 = nodes[i0]
        x1, y1 = nodes[i1]
        ael.set("d", f"M {_fmt(x0)} {_fmt(y0)} A {_fmt(rx)} {_fmt(ry)} 0 0 {sweep} {_fmt(x1)} {_fmt(y1)}")

    # Refine text labels onto residual scan ink (pixels NOT covered by lines/circles/arcs)!
    geom_img = Image.new("L", (w, h), 0)
    gdraw = ImageDraw.Draw(geom_img)
    for el, i0, i1, is_hl in seg_elems:
        if not is_hl:
            gdraw.line((*nodes[i0], *nodes[i1]), fill=255, width=6)
    for cel in circle_elems:
        cx, cy, r = float(cel.get("cx", 0)), float(cel.get("cy", 0)), float(cel.get("r", 0))
        gdraw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=255, width=6)
    for eel in ellipse_elems:
        cx, cy = float(eel.get("cx", 0)), float(eel.get("cy", 0))
        rx, ry = float(eel.get("rx", 0)), float(eel.get("ry", 0))
        gdraw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=255, width=6)
    geom_mask = np.asarray(geom_img) > 0
    resid_ink = scan_mask & (~geom_mask)
    resid_dist = _distance_penalty(resid_ink) if resid_ink.sum() > 10 else dist

    if "labels" in groups:
        for tel in groups["labels"]:
            if _local(tel.tag) != "text":
                continue
            lx = float(tel.get("x", 0))
            ly = float(tel.get("y", 0))
            txt = (tel.text or "").strip()
            # Shift slightly by nearest node displacement first
            if orig_nodes:
                nearest = min(range(len(orig_nodes)), key=lambda i: math.hypot(lx - orig_nodes[i][0], ly - orig_nodes[i][1]))
                if math.hypot(lx - orig_nodes[nearest][0], ly - orig_nodes[nearest][1]) < 35.0:
                    lx += nodes[nearest][0] - orig_nodes[nearest][0]
                    ly += nodes[nearest][1] - orig_nodes[nearest][1]
            # Snap label box center (lx, ly - 5) onto residual scan ink within ±14px
            def lbl_loss(tx: float, ty: float) -> float:
                hw = max(3.5, 3.8 * len(txt))
                xs = np.clip(np.round(np.linspace(tx - hw, tx + hw, 5)).astype(int), 0, w - 1)
                ys = np.clip(np.round(np.linspace(ty - 9.0, ty - 1.0, 5)).astype(int), 0, h - 1)
                gx, gy = np.meshgrid(xs, ys)
                d = resid_dist[gy, gx]
                oob = max(0.0, 2.0 - (tx - hw)) + max(0.0, (tx + hw) - (w - 2.0)) + max(0.0, 8.0 - ty) + max(0.0, ty - (h - 2.0))
                return float(np.mean(d)) + 5.0 * oob

            best = lbl_loss(lx, ly)
            for step in (5.0, 2.5, 1.0):
                for _ in range(4):
                    moved = False
                    for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step)):
                        val = lbl_loss(lx + dx, ly + dy)
                        if val < best - 1e-3:
                            best = val
                            lx += dx
                            ly += dy
                            moved = True
                    if not moved:
                        break
            tel.set("x", _fmt(lx))
            tel.set("y", _fmt(ly))

    ET.indent(tree, space="  ")
    svg_path.write_text(ET.tostring(root, encoding="unicode") + "\n", encoding="utf-8")


def main() -> None:
    targets = [
        "0049.g2", "0032.g3", "0049.g1", "0036.g1", "0032.g2", "0053.g1", "0066.g1",
        "0033.g4", "0055.g1", "0032.g1", "0035.g1", "0069.g1", "0054.g8", "0055.g2",
        "0056.g2", "0056.g7", "0029.g2", "0035.g2", "0029.g1", "0056.g5", "0033.g3",
        "0033.g1", "0052.g1", "0054.g7", "0033.g2",
    ]
    for gid in targets:
        _refine_svg(FOLIOS_DIR / f"{gid}.svg")
        print("Refined", gid)


if __name__ == "__main__":
    main()
