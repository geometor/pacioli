"""Calibrate all 42 Part I-II folio SVGs to exact scan pixel coordinates and 5-layer standards."""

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

CANONICAL_LAYERS = ("graphics", "highlights", "elements", "points", "labels")


def _tag(name: str) -> str:
    return f"{{{SVG_NS}}}{name}"


def _local_name(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _parse_viewbox(svg_root: ET.Element) -> tuple[float, float, float, float]:
    vb = svg_root.get("viewBox", "")
    parts = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", vb)]
    if len(parts) == 4:
        return parts[0], parts[1], parts[2], parts[3]
    w = float(re.sub(r"[^0-9.]", "", svg_root.get("width", "320")) or 320)
    h = float(re.sub(r"[^0-9.]", "", svg_root.get("height", "320")) or 320)
    return 0.0, 0.0, w, h


def _parse_pts_str(s: str) -> list[tuple[float, float]]:
    nums = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", s)]
    return [(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]


def _parse_path_d(d: str) -> tuple[str, list]:
    """Parse M/L/Z or M/A paths into tokenized commands for coordinate transforms."""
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
    return d, cmds


def _format_num(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def _rebuild_segment_path(x0: float, y0: float, x1: float, y1: float) -> str:
    xm = (x0 + x1) / 2.0
    ym = (y0 + y1) / 2.0
    return (
        f"M {_format_num(x0)} {_format_num(y0)} "
        f"L {_format_num(xm)} {_format_num(ym)} "
        f"L {_format_num(x1)} {_format_num(y1)}"
    )


def _format_cmds(cmds: list, sx: float, sy: float, tx: float, ty: float) -> str:
    out: list[str] = []
    # If simple 3-vertex line segment M x0 y0 L xm ym L x1 y1, recompute exact midpoint
    if (
        len(cmds) == 3
        and cmds[0][0] == "M"
        and cmds[1][0] == "L"
        and cmds[2][0] == "L"
        and abs(cmds[1][1] - 0.5 * (cmds[0][1] + cmds[2][1])) < 0.25
        and abs(cmds[1][2] - 0.5 * (cmds[0][2] + cmds[2][2])) < 0.25
    ):
        x0 = cmds[0][1] * sx + tx
        y0 = cmds[0][2] * sy + ty
        x1 = cmds[2][1] * sx + tx
        y1 = cmds[2][2] * sy + ty
        return _rebuild_segment_path(x0, y0, x1, y1)

    for c in cmds:
        op = c[0]
        if op in ("Z", "z"):
            out.append(op)
        elif op in ("M", "L"):
            out.append(f"{op} {_format_num(c[1] * sx + tx)} {_format_num(c[2] * sy + ty)}")
        elif op == "A":
            rx = c[1] * abs(sx)
            ry = c[2] * abs(sy)
            ex = c[6] * sx + tx
            ey = c[7] * sy + ty
            out.append(
                f"A {_format_num(rx)} {_format_num(ry)} {_format_num(c[3])} "
                f"{c[4]} {c[5]} {_format_num(ex)} {_format_num(ey)}"
            )
    return " ".join(out)


def _extract_svg_features(svg_root: ET.Element) -> dict:
    """Extract geometric ink primitives (lines, circles, arcs, text boxes) in source SVG coords."""
    lines: list[tuple[float, float, float, float]] = []
    circles: list[tuple[float, float, float]] = []
    arcs: list[tuple[float, float, float, float, float, int, int, float, float]] = []
    labels: list[tuple[float, float, str, float]] = []
    xs: list[float] = []
    ys: list[float] = []

    for g in svg_root.findall(_tag("g")):
        gid = g.get("id", "")
        if gid == "highlights":
            continue
        for el in g:
            cls = el.get("class", "")
            if "geom-overlay" in cls:
                continue
            tag = _local_name(el.tag)
            if tag == "line":
                x1, y1 = float(el.get("x1", 0)), float(el.get("y1", 0))
                x2, y2 = float(el.get("x2", 0)), float(el.get("y2", 0))
                lines.append((x1, y1, x2, y2))
                xs.extend((x1, x2))
                ys.extend((y1, y2))
            elif tag == "circle":
                cx, cy, r = float(el.get("cx", 0)), float(el.get("cy", 0)), float(el.get("r", 0))
                if gid == "points" or "geom-point" in cls:
                    xs.append(cx)
                    ys.append(cy)
                else:
                    circles.append((cx, cy, r))
                    xs.extend((cx - r, cx + r))
                    ys.extend((cy - r, cy + r))
            elif tag == "ellipse":
                cx, cy = float(el.get("cx", 0)), float(el.get("cy", 0))
                rx, ry = float(el.get("rx", 0)), float(el.get("ry", 0))
                xs.extend((cx - rx, cx + rx))
                ys.extend((cy - ry, cy + ry))
                # Approximate ellipse as 24 segments for registration
                for k in range(24):
                    a0 = 2 * math.pi * k / 24
                    a1 = 2 * math.pi * (k + 1) / 24
                    lines.append((
                        cx + rx * math.cos(a0),
                        cy + ry * math.sin(a0),
                        cx + rx * math.cos(a1),
                        cy + ry * math.sin(a1),
                    ))
            elif tag == "polygon":
                pts = _parse_pts_str(el.get("points", ""))
                for px, py in pts:
                    xs.append(px)
                    ys.append(py)
                # Only use outline if not already covered by segments
                if "fill-opacity: 0" not in el.get("style", "") and len(pts) >= 3:
                    pass
            elif tag == "path":
                _, cmds = _parse_path_d(el.get("d", ""))
                cur = (0.0, 0.0)
                start = (0.0, 0.0)
                for c in cmds:
                    if c[0] == "M":
                        cur = (c[1], c[2])
                        start = cur
                        xs.append(cur[0])
                        ys.append(cur[1])
                    elif c[0] == "L":
                        nxt = (c[1], c[2])
                        lines.append((cur[0], cur[1], nxt[0], nxt[1]))
                        cur = nxt
                        xs.append(cur[0])
                        ys.append(cur[1])
                    elif c[0] == "A":
                        rx, ry, rot, large, sweep, ex, ey = c[1:]
                        arcs.append((cur[0], cur[1], rx, ry, rot, large, sweep, ex, ey))
                        xs.extend((cur[0], ex))
                        ys.extend((cur[1], ey))
                        cur = (ex, ey)
                    elif c[0] in ("Z", "z"):
                        if cur != start:
                            lines.append((cur[0], cur[1], start[0], start[1]))
                        cur = start
            elif tag == "text":
                tx = float(el.get("x", 0))
                ty = float(el.get("y", 0))
                txt = (el.text or "").strip()
                fs = 11.0 if "geom-label-sm" in cls else 13.5
                labels.append((tx, ty, txt, fs))
                xs.extend((tx - fs * 0.4 * max(1, len(txt)), tx + fs * 0.4 * max(1, len(txt))))
                ys.extend((ty - fs, ty + 2))

    return {
        "lines": lines,
        "circles": circles,
        "arcs": arcs,
        "labels": labels,
        "bbox": (min(xs), min(ys), max(xs), max(ys)) if xs else (0.0, 0.0, 1.0, 1.0),
    }


def _render_features_mask(
    feats: dict, w: int, h: int, sx: float, sy: float, tx: float, ty: float
) -> np.ndarray:
    """Fast PIL rasterization of SVG features under affine (sx, sy, tx, ty)."""
    img = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(img)

    for x1, y1, x2, y2 in feats["lines"]:
        draw.line(
            (x1 * sx + tx, y1 * sy + ty, x2 * sx + tx, y2 * sy + ty),
            fill=255,
            width=2,
        )

    for cx, cy, r in feats["circles"]:
        cxp, cyp = cx * sx + tx, cy * sy + ty
        rx, ry = r * abs(sx), r * abs(sy)
        draw.ellipse((cxp - rx, cyp - ry, cxp + rx, cyp + ry), outline=255, width=2)

    for x0, y0, rx, ry, _rot, _large, sweep, x1, y1 in feats["arcs"]:
        # Sample SVG arc parametrically
        rxp, ryp = max(1e-3, rx * abs(sx)), max(1e-3, ry * abs(sy))
        p0x, p0y = x0 * sx + tx, y0 * sy + ty
        p1x, p1y = x1 * sx + tx, y1 * sy + ty
        r_mean = 0.5 * (rxp + ryp)
        dx, dy = p1x - p0x, p1y - p0y
        d = math.hypot(dx, dy)
        if d > 1e-3:
            r_use = max(r_mean, 0.5 * d)
            mx, my = 0.5 * (p0x + p1x), 0.5 * (p0y + p1y)
            h_chord = math.sqrt(max(0.0, r_use * r_use - 0.25 * d * d))
            nx, ny = -dy / d, dx / d
            # Approximate center using sweep
            sign = 1.0 if sweep == 0 else -1.0
            acx, acy = mx + sign * h_chord * nx, my + sign * h_chord * ny
            a0 = math.atan2(p0y - acy, p0x - acx)
            a1 = math.atan2(p1y - acy, p1x - acx)
            da = a1 - a0
            if sweep == 1 and da < 0:
                da += 2 * math.pi
            elif sweep == 0 and da > 0:
                da -= 2 * math.pi
            pts = [
                (
                    acx + r_use * math.cos(a0 + da * t / 16.0),
                    acy + r_use * math.sin(a0 + da * t / 16.0),
                )
                for t in range(17)
            ]
            draw.line(pts, fill=255, width=2)

    for lx, ly, txt, fs in feats["labels"]:
        lxp, lyp = lx * sx + tx, ly * sy + ty
        half_w = max(3.5, 0.32 * fs * len(txt) * abs(sx))
        h_box = max(5.0, 0.72 * fs * abs(sy))
        draw.rectangle((lxp - half_w, lyp - h_box, lxp + half_w, lyp), fill=255)

    return np.asarray(img) > 0


def _score_f1(svg_mask: np.ndarray, scan_mask: np.ndarray, scan_dil: np.ndarray) -> float:
    svg_dil = np.asarray(
        Image.fromarray((svg_mask.astype(np.uint8)) * 255).filter(ImageFilter.MaxFilter(9))
    ) > 0
    svg_cnt = int(svg_mask.sum())
    scan_cnt = int(scan_mask.sum())
    if svg_cnt == 0 or scan_cnt == 0:
        return 0.0
    p = float((svg_mask & scan_dil).sum()) / svg_cnt
    r = float((scan_mask & svg_dil).sum()) / scan_cnt
    return (2 * p * r / (p + r)) if (p + r) > 0 else 0.0


def _fit_affine_to_scan(feats: dict, png_path: Path) -> tuple[float, float, float, float, float]:
    """Find best (sx, sy, tx, ty) aligning SVG primitives to PNG ink."""
    gray = np.asarray(Image.open(png_path).convert("L"))
    h, w = gray.shape
    scan_mask = gray < 175
    scan_dil = np.asarray(
        Image.fromarray((scan_mask.astype(np.uint8)) * 255).filter(ImageFilter.MaxFilter(9))
    ) > 0

    ys, xs = np.where(scan_mask)
    if len(xs) == 0:
        return 1.0, 1.0, 0.0, 0.0, 0.0
    sbx0, sby0, sbx1, sby1 = float(xs.min()), float(ys.min()), float(xs.max()), float(ys.max())
    vx0, vy0, vx1, vy1 = feats["bbox"]
    vw = max(1.0, vx1 - vx0)
    vh = max(1.0, vy1 - vy0)

    sx0 = (sbx1 - sbx0) / vw
    sy0 = (sby1 - sby0) / vh
    tx0 = sbx0 - vx0 * sx0
    ty0 = sby0 - vy0 * sy0

    # Also test isotropic scale centered on scan bbox
    s_iso = min(sx0, sy0)
    tx_iso = 0.5 * (sbx0 + sbx1) - 0.5 * (vx0 + vx1) * s_iso
    ty_iso = 0.5 * (sby0 + sby1) - 0.5 * (vy0 + vy1) * s_iso

    best_params = (sx0, sy0, tx0, ty0)
    best_f1 = _score_f1(_render_features_mask(feats, w, h, *best_params), scan_mask, scan_dil)

    f1_iso = _score_f1(_render_features_mask(feats, w, h, s_iso, s_iso, tx_iso, ty_iso), scan_mask, scan_dil)
    if f1_iso > best_f1:
        best_f1 = f1_iso
        best_params = (s_iso, s_iso, tx_iso, ty_iso)

    # Coordinate descent refinement on (sx, sy, tx, ty)
    sx, sy, tx, ty = best_params
    cx_src = 0.5 * (vx0 + vx1)
    cy_src = 0.5 * (vy0 + vy1)
    for step_t, step_s in ((4.0, 0.05), (2.0, 0.025), (1.0, 0.01), (0.5, 0.004)):
        improved = True
        iters = 0
        while improved and iters < 8:
            improved = False
            iters += 1
            for dsx, dsy, dtx, dty in (
                (0, 0, step_t, 0),
                (0, 0, -step_t, 0),
                (0, 0, 0, step_t),
                (0, 0, 0, -step_t),
                (step_s, 0, -cx_src * step_s, 0),
                (-step_s, 0, cx_src * step_s, 0),
                (0, step_s, 0, -cy_src * step_s),
                (0, -step_s, 0, cy_src * step_s),
                (step_s, step_s, -cx_src * step_s, -cy_src * step_s),
                (-step_s, -step_s, cx_src * step_s, cy_src * step_s),
            ):
                nsx, nsy = sx + dsx, sy + dsy
                if nsx <= 0.1 or nsy <= 0.1:
                    continue
                ntx, nty = tx + dtx, ty + dty
                f1 = _score_f1(_render_features_mask(feats, w, h, nsx, nsy, ntx, nty), scan_mask, scan_dil)
                if f1 > best_f1 + 1e-4:
                    best_f1 = f1
                    sx, sy, tx, ty = nsx, nsy, ntx, nty
                    improved = True

    return sx, sy, tx, ty, best_f1


def _transform_svg_tree(svg_root: ET.Element, pw: int, ph: int, sx: float, sy: float, tx: float, ty: float) -> ET.Element:
    """Apply affine transform, update root attrs, and enforce 5 canonical data-layer order."""
    svg_root.set("viewBox", f"0 0 {pw} {ph}")
    svg_root.set("width", str(pw))
    svg_root.set("height", str(ph))
    svg_root.set("data-coord-space", "pixel")

    # Separate style/defs and <g> layers
    non_groups: list[ET.Element] = []
    groups: dict[str, ET.Element] = {}
    for child in list(svg_root):
        if _local_name(child.tag) == "g":
            gid = child.get("id", "")
            groups[gid] = child
        else:
            non_groups.append(child)
        svg_root.remove(child)

    for el in non_groups:
        svg_root.append(el)

    s_mean = 0.5 * (abs(sx) + abs(sy))

    for layer_name in CANONICAL_LAYERS:
        g = groups.get(layer_name)
        if g is None:
            g = ET.Element(_tag("g"), {"id": layer_name, "data-layer": layer_name})
        else:
            g.set("data-layer", layer_name)
        for el in g:
            tag = _local_name(el.tag)
            if tag == "line":
                el.set("x1", _format_num(float(el.get("x1", 0)) * sx + tx))
                el.set("y1", _format_num(float(el.get("y1", 0)) * sy + ty))
                el.set("x2", _format_num(float(el.get("x2", 0)) * sx + tx))
                el.set("y2", _format_num(float(el.get("y2", 0)) * sy + ty))
            elif tag == "circle":
                el.set("cx", _format_num(float(el.get("cx", 0)) * sx + tx))
                el.set("cy", _format_num(float(el.get("cy", 0)) * sy + ty))
                cls = el.get("class", "")
                if layer_name != "points" and "geom-point" not in cls:
                    el.set("r", _format_num(float(el.get("r", 0)) * s_mean))
            elif tag == "ellipse":
                el.set("cx", _format_num(float(el.get("cx", 0)) * sx + tx))
                el.set("cy", _format_num(float(el.get("cy", 0)) * sy + ty))
                el.set("rx", _format_num(float(el.get("rx", 0)) * abs(sx)))
                el.set("ry", _format_num(float(el.get("ry", 0)) * abs(sy)))
            elif tag == "polygon":
                pts = _parse_pts_str(el.get("points", ""))
                el.set("points", " ".join(f"{_format_num(px * sx + tx)},{_format_num(py * sy + ty)}" for px, py in pts))
            elif tag == "path":
                _, cmds = _parse_path_d(el.get("d", ""))
                el.set("d", _format_cmds(cmds, sx, sy, tx, ty))
            elif tag == "text":
                el.set("x", _format_num(float(el.get("x", 0)) * sx + tx))
                el.set("y", _format_num(float(el.get("y", 0)) * sy + ty))
        svg_root.append(g)

    return svg_root


def main() -> None:
    svgs = sorted(FOLIOS_DIR.glob("*.svg"))
    for svg_path in svgs:
        png_path = svg_path.with_suffix(".png")
        with Image.open(png_path) as im:
            pw, ph = im.size
        tree = ET.parse(svg_path)
        root = tree.getroot()
        feats = _extract_svg_features(root)
        sx, sy, tx, ty, sim_f1 = _fit_affine_to_scan(feats, png_path)
        _transform_svg_tree(root, pw, ph, sx, sy, tx, ty)
        ET.indent(tree, space="  ")
        xml_str = ET.tostring(root, encoding="unicode")
        svg_path.write_text(xml_str + "\n", encoding="utf-8")
        print(f"{svg_path.name:12s} ({pw:3d}x{ph:4d}) sx={sx:.3f} sy={sy:.3f} tx={tx:6.1f} ty={ty:6.1f} simF1={sim_f1*100:5.1f}%")


if __name__ == "__main__":
    main()
