"""Build the non-destructive 1498 Folio Restoration Lab, pixel-diff forensics, and triage report.

Reads strictly from `resources/de_divina_proportione/geneva_1498/` (never modifying originals),
runs 60-folio damage triage, evaluates Nano Banana conservation edits (`Pass A` blotch-only,
`Pass B` blotch + diplomatic text restoration), generates transparent pixel-diff overlays,
computes Geometry-Locked Hybrid composites preserving 100% of Leonardo's polyhedron ink
strokes, and outputs an interactive HTML/CSS/JS layered workbench + audit contact sheet.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

GREEK_RUBRICS: dict[int, dict[str, str]] = {
    1: {
        "greek": "Τετράεδρον ἐπίπεδον στερεόν",
        "translit": "Tetráedron epípedon stereón",
        "gloss": "Τετράεδρον (tetrahedron) · ἐπίπεδον (plane-faced = planus) · στερεόν (solid = solidus)",
        "translation": "Solid plane-faced Tetrahedron",
        "note": "Red Lombardic initial Τ followed by dark iron-gall humanist minuscule Greek translation of the Latin cartouche.",
    },
    22: {
        "greek": "Εἰκοσάεδρον ἐπίπεδον κενόν",
        "translit": "Eikosáedron epípedon kenón",
        "gloss": "Εἰκοσάεδρον (icosahedron) · ἐπίπεδον (plane-faced = planus) · κενόν (hollow/empty = vacuus)",
        "translation": "Hollow plane-faced Icosahedron",
        "note": "Red initial Ε with spiritus lenis & acute breathing mark; minuscule Greek mirroring YCOCEDRON PLANVS VACVVS.",
    },
    28: {
        "greek": "Δωδεκάεδρον ἐπίπεδον κενόν",
        "translit": "Dōdekáedron epípedon kenón",
        "gloss": "Δωδεκάεδρον (dodecahedron) · ἐπίπεδον (plane-faced = planus) · κενόν (hollow/empty = vacuus)",
        "translation": "Hollow plane-faced Dodecahedron",
        "note": "Red initial Δ followed by ωδεκάεδρον ἐπίπεδον κενόν in 15th-century Milanese humanist Greek hand.",
    },
}


def _load_font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def compute_damage_triage(ms_dir: Path, out_path: Path) -> dict[str, Any]:
    """Quantify dark circular mold/foxing stain severity across all 1498 folio scans."""
    records: list[dict[str, Any]] = []
    for img_path in sorted(ms_dir.glob("ms_le210_p[0-9][0-9].jpg")):
        pnum = int(img_path.stem.split("_p")[-1])
        with Image.open(img_path) as raw:
            im = ImageOps.exif_transpose(raw).convert("RGB")
            w_orig, h_orig = im.size
            small = im.resize((320, 448), Image.Resampling.BILINEAR)
            blurred = small.filter(ImageFilter.BoxBlur(radius=3))
            arr = np.asarray(blurred, dtype=np.float32)

        y = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
        sat = arr.max(axis=2) - arr.min(axis=2)
        paper_y = float(np.percentile(y, 75))
        darkness = paper_y - y

        # Mold/water rings appear as broad low-saturation grey/brown patches vs thin ochre/red ink
        mold_mask = (darkness > 24.0) & (sat < 26.0)
        severe_mask = (darkness > 44.0) & (sat < 28.0)

        # Exclude outermost 4% scanner shadow margin
        my, mx = int(y.shape[0] * 0.04), int(y.shape[1] * 0.04)
        core_mold = mold_mask[my:-my, mx:-mx]
        core_severe = severe_mask[my:-my, mx:-mx]

        blotch_pct = float(core_mold.mean() * 100.0)
        severe_pct = float(core_severe.mean() * 100.0)
        score = round(blotch_pct * 1.0 + severe_pct * 2.5, 2)
        records.append(
            {
                "plate_num": pnum,
                "file": img_path.name,
                "size": [w_orig, h_orig],
                "blotch_pct": round(blotch_pct, 2),
                "severe_pct": round(severe_pct, 2),
                "severity_score": score,
            }
        )

    ranked = sorted(records, key=lambda r: r["severity_score"], reverse=True)
    payload = {
        "total_scans": len(records),
        "top_15_most_damaged": ranked[:15],
        "cleanest_10": sorted(records, key=lambda r: r["severity_score"])[:10],
        "all_plates": records,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def _estimate_shift_fft(orig_y: np.ndarray, edit_y: np.ndarray) -> tuple[float, float]:
    """Estimate sub-pixel (dx, dy) translation drift via FFT phase correlation on Sobel edges."""
    h, w = orig_y.shape
    y0, y1 = int(h * 0.15), int(h * 0.85)
    x0, x1 = int(w * 0.15), int(w * 0.85)

    def grad_mag(patch: np.ndarray) -> np.ndarray:
        gx = np.abs(np.diff(patch, axis=1, prepend=patch[:, :1]))
        gy = np.abs(np.diff(patch, axis=0, prepend=patch[:1, :]))
        g = gx + gy
        g -= g.mean()
        return g

    g1 = grad_mag(orig_y[y0:y1, x0:x1])
    g2 = grad_mag(edit_y[y0:y1, x0:x1])

    f1 = np.fft.rfft2(g1)
    f2 = np.fft.rfft2(g2)
    cross = f1 * np.conj(f2)
    denom = np.abs(cross) + 1e-8
    cc = np.fft.irfft2(cross / denom, s=g1.shape)

    max_idx = np.unravel_index(int(np.argmax(cc)), cc.shape)
    dy, dx = int(max_idx[0]), int(max_idx[1])
    ch, cw = cc.shape
    if dy > ch // 2:
        dy -= ch
    if dx > cw // 2:
        dx -= cw
    return float(dx), float(dy)


def _analyze_variant(
    orig_im: Image.Image,
    edit_path: Path,
    pose_rec: dict[str, Any],
    out_prefix: Path,
) -> dict[str, Any]:
    """Compute diff overlays, geometry drift metrics, and geometry-locked hybrid for one edit."""
    w, h = orig_im.size
    orig_f = np.asarray(orig_im, dtype=np.float32)

    with Image.open(edit_path) as raw:
        raw_rgb = ImageOps.exif_transpose(raw).convert("RGB")
        edit_w, edit_h = raw_rgb.size
        if (edit_w, edit_h) != (w, h):
            edit_im = raw_rgb.resize((w, h), Image.Resampling.LANCZOS)
        else:
            edit_im = raw_rgb
    edit_f = np.asarray(edit_im, dtype=np.float32)

    orig_y = 0.299 * orig_f[:, :, 0] + 0.587 * orig_f[:, :, 1] + 0.114 * orig_f[:, :, 2]
    edit_y = 0.299 * edit_f[:, :, 0] + 0.587 * edit_f[:, :, 1] + 0.114 * edit_f[:, :, 2]

    dx, dy = _estimate_shift_fft(orig_y, edit_y)

    # Register translated edit onto original frame before pixel-diff & hybrid masking
    shift_x, shift_y = int(round(dx)), int(round(dy))
    if abs(shift_x) > 0 or abs(shift_y) > 0:
        reg_f = np.empty_like(edit_f)
        src_x0 = max(0, -shift_x)
        src_y0 = max(0, -shift_y)
        dst_x0 = max(0, shift_x)
        dst_y0 = max(0, shift_y)
        cw = w - abs(shift_x)
        ch = h - abs(shift_y)
        reg_f[:] = orig_f
        if cw > 0 and ch > 0:
            reg_f[dst_y0 : dst_y0 + ch, dst_x0 : dst_x0 + cw] = edit_f[src_y0 : src_y0 + ch, src_x0 : src_x0 + cw]
        edit_f = reg_f
        edit_im = Image.fromarray(np.clip(edit_f, 0, 255).astype(np.uint8), mode="RGB")
        edit_y = 0.299 * edit_f[:, :, 0] + 0.587 * edit_f[:, :, 1] + 0.114 * edit_f[:, :, 2]

    diff = edit_f - orig_f
    abs_max = np.max(np.abs(diff), axis=2)
    lum_delta = edit_y - orig_y

    # 1. Resized & registered full-res edit PNG
    edited_png = Path(f"{out_prefix}_edited.png")
    edit_im.save(edited_png, format="PNG")

    # 2. Amplified Heatmap
    heat_arr = np.clip(np.abs(diff) * 4.5, 0, 255).astype(np.uint8)
    heat_png = Path(f"{out_prefix}_diff_heatmap.png")
    Image.fromarray(heat_arr, mode="RGB").save(heat_png, format="PNG")

    # 3. Transparent Forensic Diff Overlay (Cyan = lifted stains, Magenta = darkened/restored ink)
    overlay = np.zeros((h, w, 4), dtype=np.uint8)
    changed = abs_max > 11.0
    lifted = changed & (lum_delta >= 0.0)
    darkened = changed & (lum_delta < 0.0)

    overlay[lifted, 0] = 0
    overlay[lifted, 1] = 195
    overlay[lifted, 2] = 255
    overlay[lifted, 3] = np.clip((abs_max[lifted] - 11.0) * 3.8, 0, 220).astype(np.uint8)

    overlay[darkened, 0] = 235
    overlay[darkened, 1] = 40
    overlay[darkened, 2] = 135
    overlay[darkened, 3] = np.clip((abs_max[darkened] - 11.0) * 4.2, 0, 235).astype(np.uint8)

    diff_overlay_png = Path(f"{out_prefix}_diff_overlay_rgba.png")
    Image.fromarray(overlay, mode="RGBA").save(diff_overlay_png, format="PNG")

    # 4. Polyhedron geometry mask & metrics from poses.json
    cam = pose_rec.get("camera", {})
    cx = float(cam.get("cx_norm", 0.5)) * w
    cy = float(cam.get("cy_norm", 0.62)) * h
    rad = max(w, h) * float(cam.get("scale_norm", 0.25)) * 0.58
    yy, xx = np.ogrid[:h, :w]
    poly_mask = ((xx - cx) ** 2 + (yy - cy) ** 2) <= (rad**2)

    pct_mod_total = float(changed.mean() * 100.0)
    pct_mod_poly = float(changed[poly_mask].mean() * 100.0)
    mean_delta_poly = float(abs_max[poly_mask].mean())
    mean_delta_outside = float(abs_max[~poly_mask].mean())

    # 5. Strict Geometry & Ink-Line Locked Hybrid Composite:
    # Keep 100% original pixels unless localized change > threshold. Inside polyhedron circle:
    # - Lock dark high-pass ink pen lines (dilated 1px) strictly to 1498 original (0% line drift!)
    # - Lock shading/darkening inside polyhedron (`lum_delta < -8`)
    # - Permit lifting neutral mold spots off open face paper
    # - Lock top-left modern library pencil foliation margin so numbers like "104" never drift.
    local_mean = np.asarray(orig_im.convert("L").filter(ImageFilter.BoxBlur(radius=9)), dtype=np.float32)
    orig_ink = (local_mean - orig_y) > 12.0
    ink_dilated_im = Image.fromarray((orig_ink.astype(np.uint8) * 255), mode="L").filter(ImageFilter.MaxFilter(size=3))
    ink_dilated = np.asarray(ink_dilated_im, dtype=np.uint8) > 0

    raw_mask = np.clip((abs_max - 15.0) / 28.0, 0.0, 1.0)
    poly_ink_lock = poly_mask & ((lum_delta < -8.0) | ink_dilated)
    pencil_margin_lock = (yy < int(0.06 * h)) & (xx < int(0.08 * w))
    hard_lock = poly_ink_lock | pencil_margin_lock
    raw_mask[hard_lock] = 0.0

    mask_im = Image.fromarray((raw_mask * 255.0).astype(np.uint8), mode="L")
    # Morphological opening strips 1-2px residual alignment jitter while keeping stains & cartouche blocks intact
    mask_im = mask_im.filter(ImageFilter.MinFilter(size=5))
    mask_im = mask_im.filter(ImageFilter.MaxFilter(size=9))
    mask_im = mask_im.filter(ImageFilter.GaussianBlur(radius=4.5))
    alpha = (np.asarray(mask_im, dtype=np.float32) / 255.0)[:, :, None]
    alpha[hard_lock, 0] = 0.0

    hybrid_arr = np.clip(orig_f * (1.0 - alpha) + edit_f * alpha, 0, 255).astype(np.uint8)
    hybrid_png = Path(f"{out_prefix}_hybrid.png")
    Image.fromarray(hybrid_arr, mode="RGB").save(hybrid_png, format="PNG")

    hybrid_diff = np.max(np.abs(hybrid_arr.astype(np.float32) - orig_f), axis=2)
    pct_hybrid = float((hybrid_diff > 11.0).mean() * 100.0)
    poly_ink_pixels = poly_mask & orig_ink
    ink_altered_pct = (
        float((hybrid_diff[poly_ink_pixels] > 4.0).mean() * 100.0) if np.any(poly_ink_pixels) else 0.0
    )
    qa_passed = bool(abs(dx) <= 3.0 and abs(dy) <= 3.0 and mean_delta_poly <= 12.0)

    return {
        "source_edit_size": [edit_w, edit_h],
        "target_size": [w, h],
        "aspect_match": abs((edit_w / max(edit_h, 1)) - (w / max(h, 1))) < 0.02,
        "estimated_shift_px": [round(dx, 2), round(dy, 2)],
        "qa_passed": qa_passed,
        "pct_pixels_modified": round(pct_mod_total, 2),
        "pct_polyhedron_region_modified": round(pct_mod_poly, 2),
        "mean_delta_inside_polyhedron": round(mean_delta_poly, 2),
        "mean_delta_outside_polyhedron": round(mean_delta_outside, 2),
        "pct_hybrid_pixels_modified": round(pct_hybrid, 2),
        "polyhedron_ink_strokes_altered_pct": round(ink_altered_pct, 3),
        "files": {
            "edited": edited_png.name,
            "diff_heatmap": heat_png.name,
            "diff_overlay_rgba": diff_overlay_png.name,
            "hybrid": hybrid_png.name,
        },
    }


def _best_variant_key(variants: dict[str, Any]) -> str:
    """Return `passB` when QA-passed, otherwise fall back safely to `passA`."""
    if "passB" in variants and variants["passB"].get("qa_passed", False):
        return "passB"
    if "passA" in variants:
        return "passA"
    return "passB"


def _fit_col(im: Image.Image, box_w: int, box_h: int, bg_rgb: tuple[int, int, int]) -> Image.Image:
    canvas = Image.new("RGB", (box_w, box_h), bg_rgb)
    copy = im.convert("RGB")
    copy.thumbnail((box_w, box_h), Image.Resampling.LANCZOS)
    canvas.paste(copy, ((box_w - copy.width) // 2, (box_h - copy.height) // 2))
    return canvas


def _build_audit_sheet(
    rows: list[dict[str, Any]],
    lab_dir: Path,
    out_jpg: Path,
) -> None:
    """Build 5-column forensic contact sheet: Original | Restored | Diff Layer | Hybrid | 3D Aligned."""
    if not rows:
        return
    col_w, col_h = 340, 476
    pad = 14
    header_h = 84
    row_head = 34
    row_foot = 28
    cols = 5
    sheet_w = cols * col_w + (cols + 1) * pad
    row_total_h = row_head + col_h + row_foot + pad
    sheet_h = header_h + len(rows) * row_total_h + pad

    sheet = Image.new("RGB", (sheet_w, sheet_h), (18, 16, 14))
    draw = ImageDraw.Draw(sheet)
    f_h1 = _load_font(26, bold=True)
    f_h2 = _load_font(15, bold=False)
    f_row = _load_font(17, bold=True)
    f_col = _load_font(13, bold=False)

    draw.text((pad, 14), "1498 Leonardo Manuscript Archival Restoration Lab — Forensic Layer Audit", fill=(246, 238, 222), font=f_h1)
    draw.text(
        (pad, 48),
        "Columns: [1] 1498 Original (Untouched)  |  [2] Nano Banana Pass B  |  [3] Diff Overlay (Cyan=Lifted, Magenta=Ink)  |  [4] Geometry-Locked Hybrid  |  [5] Aligned 3D Cycles",
        fill=(186, 174, 154),
        font=f_h2,
    )

    col_titles = [
        "1. 1498 Original Scan",
        "2. Nano Banana Conservation",
        "3. Modification Diff Layer",
        "4. Geometry-Locked Hybrid",
        "5. Aligned 3D Cycles Model",
    ]

    for r_idx, row in enumerate(rows):
        y0 = header_h + r_idx * row_total_h
        pnum = row["plate_num"]
        best_key = _best_variant_key(row["variants"])
        vdata = row["variants"][best_key]
        label = (
            f"Plate {pnum:02d} ({row['ms_roman']}) — {row['title_en']}  ·  {row['ms_cartouche']}  "
            f"[mod={vdata['pct_pixels_modified']}% -> hybrid={vdata['pct_hybrid_pixels_modified']}%, "
            f"poly_delta={vdata['mean_delta_inside_polyhedron']}, shift={vdata['estimated_shift_px']}]"
        )
        draw.text((pad, y0 + 6), label, fill=(238, 214, 162), font=f_row)

        orig_im = Image.open(row["orig_path"]).convert("RGB")
        edit_im = Image.open(lab_dir / "plates" / vdata["files"]["edited"]).convert("RGB")
        ov_rgba = Image.open(lab_dir / "plates" / vdata["files"]["diff_overlay_rgba"]).convert("RGBA")
        # Composite diff overlay onto dimmed original so cyan/magenta highlights pop clearly
        dim_orig = Image.blend(orig_im, Image.new("RGB", orig_im.size, (18, 16, 14)), 0.35).convert("RGBA")
        diff_vis = Image.alpha_composite(dim_orig, ov_rgba).convert("RGB")
        hybrid_im = Image.open(lab_dir / "plates" / vdata["files"]["hybrid"]).convert("RGB")

        imgs = [orig_im, edit_im, diff_vis, hybrid_im]
        if row.get("aligned_3d_path") and Path(row["aligned_3d_path"]).is_file():
            imgs.append(Image.open(row["aligned_3d_path"]).convert("RGB"))
        else:
            imgs.append(Image.new("RGB", (col_w, col_h), (40, 38, 35)))

        py = y0 + row_head
        for c_idx, im in enumerate(imgs):
            px = pad + c_idx * (col_w + pad)
            bg = (206, 202, 195) if c_idx == 4 else (238, 234, 224)
            fitted = _fit_col(im, col_w, col_h, bg)
            sheet.paste(fitted, (px, py))
            draw.rectangle((px, py, px + col_w - 1, py + col_h - 1), outline=(88, 78, 66), width=1)
            draw.text((px, py + col_h + 6), col_titles[c_idx], fill=(195, 184, 168), font=f_col)

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_jpg, format="JPEG", quality=92, optimize=True)


def _write_workbench_html(
    rows: list[dict[str, Any]],
    triage: dict[str, Any],
    out_html: Path,
) -> None:
    """Write standalone Mount Angel photo-match style pan/zoom layered conservation workbench."""
    payload = {
        "plates": [
            {
                "plate_num": r["plate_num"],
                "ms_roman": r["ms_roman"],
                "ms_folio": r["ms_folio"],
                "title_en": r["title_en"],
                "ms_cartouche": r["ms_cartouche"],
                "greek_rubric": r.get("greek_rubric", {}),
                "variants": r["variants"],
                "has_aligned_3d": r["has_aligned_3d"],
            }
            for r in rows
        ],
        "top_damaged": triage.get("top_15_most_damaged", []),
    }
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>GEOMETOR × Leonardo (1498) — Archival Restoration & Photo-Match Inspector</title>
<style>
  :root {{
    --bg: #11100e; --panel: #1a1814; --bar: #151310; --border: #363026;
    --text: #f3ebdd; --muted: #b5a792; --accent: #d8a657;
    --cyan: #00c3ff; --mag: #eb2887;
  }}
  * {{ box-sizing: border-box; }}
  html, body {{ height: 100vh; margin: 0; overflow: hidden; background: var(--bg); color: var(--text); font-family: system-ui, -apple-system, Segoe UI, sans-serif; }}
  body {{ display: flex; flex-direction: column; }}
  header {{
    flex: 0 0 auto; padding: 10px 18px; border-bottom: 1px solid var(--border); background: var(--bar);
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px;
  }}
  h1 {{ margin: 0; font-size: 1.05rem; }}
  .sub {{ font-size: 0.78rem; color: var(--muted); margin-top: 2px; }}
  .hdr-right {{ display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }}
  .nav-link {{
    color: var(--accent); text-decoration: none; font-size: 0.78rem; border: 1px solid var(--border);
    padding: 5px 9px; border-radius: 6px; background: #211d18;
  }}
  .nav-link:hover {{ background: #2b251e; }}
  .workspace {{ flex: 1 1 auto; display: flex; min-height: 0; }}
  aside {{
    flex: 0 0 340px; border-right: 1px solid var(--border); background: var(--panel); padding: 12px;
    display: flex; flex-direction: column; gap: 10px; overflow-y: auto;
  }}
  .box {{ border: 1px solid var(--border); border-radius: 8px; padding: 10px; background: #14120f; }}
  .box h2 {{ margin: 0 0 6px; font-size: 0.80rem; color: var(--accent); text-transform: uppercase; letter-spacing: 0.04em; }}
  .tabs {{ display: flex; gap: 6px; flex-wrap: wrap; }}
  button, select {{
    background: #24201b; color: var(--text); border: 1px solid var(--border);
    border-radius: 5px; padding: 5px 9px; font-size: 0.79rem; cursor: pointer;
  }}
  button:hover {{ border-color: #6b5e4b; }}
  button.active {{ background: var(--accent); color: #16120c; border-color: var(--accent); font-weight: 700; }}
  .greek-box {{ margin-top: 6px; padding-top: 6px; border-top: 1px dashed #2e2920; font-size: 0.78rem; line-height: 1.45; }}
  .greek-poly {{ font-family: Georgia, "Times New Roman", serif; font-size: 0.96rem; color: #f6dcb2; }}
  .metric-line {{ font-size: 0.76rem; color: var(--muted); line-height: 1.42; }}
  input[type=range] {{ accent-color: var(--accent); vertical-align: middle; }}
  .legend {{ display: flex; gap: 10px; font-size: 0.74rem; color: var(--muted); margin-top: 4px; }}
  .dot {{ width: 9px; height: 9px; border-radius: 50%; display: inline-block; margin-right: 4px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.74rem; }}
  th, td {{ text-align: left; padding: 3px 5px; border-bottom: 1px solid #2b261e; }}

  .viewer-col {{ flex: 1 1 auto; display: flex; flex-direction: column; min-width: 0; min-height: 0; background: #0c0b09; }}
  .sticky-bar {{
    flex: 0 0 auto; padding: 8px 14px; border-bottom: 1px solid var(--border); background: #171511;
    display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center; justify-content: space-between; z-index: 15;
  }}
  .grp {{ display: inline-flex; align-items: center; gap: 5px; flex-wrap: wrap; font-size: 0.78rem; color: var(--muted); }}
  .stage-wrap {{
    flex: 1 1 auto; min-height: 0; display: flex; gap: 10px; padding: 10px;
    align-items: stretch; justify-content: center; overflow: hidden;
  }}
  .viewport {{
    position: relative; flex: 1 1 auto; background: #14120f; border: 1px solid #3c3429;
    border-radius: 8px; overflow: hidden; cursor: grab; user-select: none;
  }}
  .viewport.dragging {{ cursor: grabbing; }}
  .viewport.hidden {{ display: none; }}
  .pan-layer {{
    position: absolute; left: 50%; top: 50%; transform-origin: 0 0; will-change: transform;
  }}
  .img-stack {{
    position: relative; width: 640px; height: 890px; background: #eeeae0;
    box-shadow: 0 12px 36px rgba(0,0,0,0.55);
  }}
  .img-stack img {{
    position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; pointer-events: none;
  }}
  .wipe-clip {{ position: absolute; inset: 0; pointer-events: none; }}
  .wipe-line {{
    position: absolute; top: 0; bottom: 0; width: 2px; background: var(--accent);
    z-index: 8; pointer-events: auto; cursor: ew-resize;
  }}
  .wipe-knob {{
    position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
    width: 28px; height: 28px; border-radius: 50%; background: var(--accent); color: #16120c;
    font-weight: 800; font-size: 12px; display: flex; align-items: center; justify-content: center;
    box-shadow: 0 2px 10px rgba(0,0,0,0.6); cursor: ew-resize;
  }}
  .pane-badge {{
    position: absolute; top: 10px; left: 10px; z-index: 9; padding: 4px 8px; border-radius: 5px;
    background: rgba(18, 16, 13, 0.86); border: 1px solid var(--border); font-size: 0.74rem; color: var(--text);
    pointer-events: none;
  }}
  .hint-bar {{
    flex: 0 0 auto; padding: 5px 14px; border-top: 1px solid var(--border); background: #14120f;
    font-size: 0.74rem; color: var(--muted); display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px;
  }}
</style>
</head>
<body>
<header>
  <div>
    <h1>GEOMETOR × Leonardo (1498 Ms. l.e. 210) — Photo-Match Conservation Workbench</h1>
    <div class="sub">Sticky pan/zoom inspection (`1–5` compare modes · wheel zoom · drag pan · Space quick-peek · 0% drawing line alteration)</div>
  </div>
  <div class="hdr-right">
    <div class="tabs" id="plateTabs"></div>
    <a class="nav-link" href="/lookdev_proof/contrast_and_cross_section_proof.jpg" target="_blank">Contrast &amp; Cross-Section Proof ↗</a>
    <a class="nav-link" href="/compare_60/index.html" target="_blank">All-60 Gallery ↗</a>
  </div>
</header>

<div class="workspace">
  <aside>
    <div class="box">
      <h2>Folio &amp; Inscriptions</h2>
      <div id="plateMeta" class="metric-line"></div>
      <div id="greekMeta" class="greek-box"></div>
    </div>

    <div class="box">
      <h2>Compare Layers (A vs. B)</h2>
      <div style="display:grid;gap:6px;font-size:0.78rem;">
        <label>Base (Layer A):
          <select id="layerASelect" style="width:100%;margin-top:2px;">
            <option value="orig" selected>Layer 0: 1498 Original Scan (Untouched)</option>
            <option value="passA">Pass A: Blotch Removal Only</option>
            <option value="passB">Pass B: Blotches + Text Clarification</option>
            <option value="hybrid">Geometry-Locked Hybrid</option>
          </select>
        </label>
        <label>Compare (Layer B):
          <select id="layerBSelect" style="width:100%;margin-top:2px;">
            <option value="hybrid" selected>Geometry-Locked Hybrid (0% Line Lock)</option>
            <option value="passB">Pass B: Blotches + Text Clarification</option>
            <option value="passA">Pass A: Blotch Removal Only</option>
            <option value="aligned3d">Aligned 3D SymPy/Cycles Model</option>
            <option value="orig">Layer 0: 1498 Original Scan</option>
          </select>
        </label>
      </div>
      <div class="legend">
        <span><i class="dot" style="background:var(--cyan)"></i>Lifted Stain</span>
        <span><i class="dot" style="background:var(--mag)"></i>Restored / Altered Ink</span>
      </div>
    </div>

    <div class="box">
      <h2>Pixel-Diff &amp; Line-Lock Forensics</h2>
      <div id="forensicStats" class="metric-line"></div>
    </div>

    <div class="box">
      <h2>60-Folio Mold Triage (Top 10)</h2>
      <table>
        <thead><tr><th>Plate</th><th>Blotch%</th><th>Severe%</th><th>Score</th></tr></thead>
        <tbody id="triageBody"></tbody>
      </table>
    </div>
  </aside>

  <section class="viewer-col">
    <div class="sticky-bar">
      <div class="grp" id="modeBtns">
        <span>Mode:</span>
        <button data-mode="swipe" class="active">1 · Swipe</button>
        <button data-mode="flip">2 · Flip / Blink</button>
        <button data-mode="onion">3 · Onion Skin</button>
        <button data-mode="split">4 · Side-by-Side</button>
        <button data-mode="diff">5 · Diff Forensics</button>
      </div>

      <div class="grp" id="modeCtl"></div>

      <div class="grp">
        <span>Detail:</span>
        <button data-focus="full">Full Leaf</button>
        <button data-focus="cartouche">Cartouche</button>
        <button data-focus="lines">Drawing Lines</button>
        <button data-focus="greek">Bottom Greek Text</button>
      </div>

      <div class="grp">
        <button id="zoomOut">−</button>
        <span id="zoomPct" style="min-width:44px;text-align:center;color:var(--text);">100%</span>
        <button id="zoomIn">+</button>
        <button id="zoomFit">Fit</button>
      </div>
    </div>

    <div class="stage-wrap" id="stageWrap">
      <div class="viewport" id="vpMain">
        <div class="pane-badge" id="badgeMain">A: 1498 Original | B: Geometry-Locked Hybrid</div>
        <div class="pan-layer" id="panMain">
          <div class="img-stack" id="stackMain">
            <img id="imgA" alt="Layer A" />
            <div class="wipe-clip" id="wipeWrap">
              <img id="imgB" alt="Layer B" />
            </div>
            <img id="imgDiff" alt="Diff Forensics" style="opacity:0;" />
          </div>
        </div>
        <div class="wipe-line" id="wipeLine"><div class="wipe-knob">↔</div></div>
      </div>

      <div class="viewport hidden" id="vpRight">
        <div class="pane-badge" id="badgeRight">B: Geometry-Locked Hybrid</div>
        <div class="pan-layer" id="panRight">
          <div class="img-stack" id="stackRight">
            <img id="imgRight" alt="Layer B Side-by-Side" />
          </div>
        </div>
      </div>
    </div>

    <div class="hint-bar">
      <span id="statusHint">Wheel: zoom to cursor · Drag: pan · Drag gold bar: swipe · Hold Space: peek Layer A</span>
      <span>Shortcuts: `1` Swipe · `2` Flip · `3` Onion · `4` Side-by-Side · `5` Diff · `F` Flip toggle</span>
    </div>
  </section>
</div>

<script>
const DATA = {json.dumps(payload, indent=2)};
let curIdx = 0;
let cmpMode = 'swipe';
let wipePct = 55;
let onionPct = 60;
let diffPct = 75;
let flipShowingB = true;
let blinkTimer = null;

// Pan/zoom in stage-stack center-relative coords (scale=1 -> fits viewport cleanly)
let viewScale = 1.0;
let panX = 0;
let panY = 0;
let fitScale = 0.85;

const plateTabs = document.getElementById('plateTabs');
const plateMeta = document.getElementById('plateMeta');
const greekMeta = document.getElementById('greekMeta');
const forensicStats = document.getElementById('forensicStats');
const triageBody = document.getElementById('triageBody');
const layerASelect = document.getElementById('layerASelect');
const layerBSelect = document.getElementById('layerBSelect');
const modeCtl = document.getElementById('modeCtl');
const vpMain = document.getElementById('vpMain');
const vpRight = document.getElementById('vpRight');
const panMain = document.getElementById('panMain');
const panRight = document.getElementById('panRight');
const stackMain = document.getElementById('stackMain');
const stackRight = document.getElementById('stackRight');
const imgA = document.getElementById('imgA');
const imgB = document.getElementById('imgB');
const imgDiff = document.getElementById('imgDiff');
const imgRight = document.getElementById('imgRight');
const wipeWrap = document.getElementById('wipeWrap');
const wipeLine = document.getElementById('wipeLine');
const badgeMain = document.getElementById('badgeMain');
const badgeRight = document.getElementById('badgeRight');
const zoomPct = document.getElementById('zoomPct');

for (const r of DATA.top_damaged.slice(0, 10)) {{
  const tr = document.createElement('tr');
  tr.innerHTML = `<td>p${{String(r.plate_num).padStart(2,'0')}}</td><td>${{r.blotch_pct}}%</td><td>${{r.severe_pct}}%</td><td>${{r.severity_score}}</td>`;
  triageBody.appendChild(tr);
}}

function bestVariantKey(p) {{
  if (p.variants.passB && p.variants.passB.qa_passed) return 'passB';
  if (p.variants.passA) return 'passA';
  return 'passB';
}}

function resolveSrc(p, key) {{
  const k = bestVariantKey(p);
  if (key === 'orig') return `plates/p${{String(p.plate_num).padStart(2,'0')}}_orig.png`;
  if (key === 'hybrid') return `plates/${{p.variants[k].files.hybrid}}`;
  if (key === 'passA' && p.variants.passA) return `plates/${{p.variants.passA.files.edited}}`;
  if (key === 'passB' && p.variants.passB) return `plates/${{p.variants.passB.files.edited}}`;
  if (key === 'aligned3d' && p.has_aligned_3d) return `plates/p${{String(p.plate_num).padStart(2,'0')}}_aligned3d.png`;
  return `plates/p${{String(p.plate_num).padStart(2,'0')}}_orig.png`;
}}

function applyTransform() {{
  const t = `translate(-50%, -50%) translate(${{panX.toFixed(1)}}px, ${{panY.toFixed(1)}}px) scale(${{viewScale.toFixed(4)}})`;
  panMain.style.transform = t;
  panRight.style.transform = t;
  zoomPct.textContent = `${{Math.round((viewScale / fitScale) * 100)}}%`;
  updateSwipeCurtain();
}}

function resetFit() {{
  const w = vpMain.clientWidth || 700;
  const h = vpMain.clientHeight || 820;
  fitScale = Math.min((w - 28) / 640, (h - 28) / 890);
  viewScale = fitScale;
  panX = 0;
  panY = 0;
  applyTransform();
}}

function focusRegion(kind) {{
  if (kind === 'full') {{
    resetFit();
    return;
  }}
  let mult = 2.6;
  let normY = 0.5;
  if (kind === 'cartouche') {{ mult = 2.7; normY = 0.16; }}
  else if (kind === 'lines') {{ mult = 2.6; normY = 0.62; }}
  else if (kind === 'greek') {{ mult = 3.2; normY = 0.90; }}
  viewScale = fitScale * mult;
  panX = 0;
  panY = (0.5 - normY) * 890 * viewScale;
  applyTransform();
}}

function updateSwipeCurtain() {{
  if (cmpMode !== 'swipe') {{
    wipeLine.style.display = 'none';
    wipeWrap.style.clipPath = 'none';
    return;
  }}
  wipeLine.style.display = 'block';
  const vpRect = vpMain.getBoundingClientRect();
  const lineX = (wipePct / 100) * vpRect.width;
  wipeLine.style.left = `${{lineX}}px`;

  // Map screen lineX to exact normalized x inside scaled img-stack so curtain stays locked under zoom/pan!
  const imgRect = stackMain.getBoundingClientRect();
  const screenX = vpRect.left + lineX;
  const relPct = Math.max(0, Math.min(100, ((screenX - imgRect.left) / Math.max(1, imgRect.width)) * 100));
  wipeWrap.style.clipPath = `inset(0 0 0 ${{relPct.toFixed(2)}}%)`;
}}

function stopBlink() {{
  if (blinkTimer) {{
    clearInterval(blinkTimer);
    blinkTimer = null;
  }}
}}

function renderModeControls() {{
  stopBlink();
  document.querySelectorAll('#modeBtns button').forEach(b => b.classList.toggle('active', b.dataset.mode === cmpMode));
  vpRight.classList.toggle('hidden', cmpMode !== 'split');

  const lblA = layerASelect.options[layerASelect.selectedIndex].text.split(':')[0];
  const lblB = layerBSelect.options[layerBSelect.selectedIndex].text.split(':')[0];
  badgeRight.textContent = `Right · ${{lblB}}`;

  if (cmpMode === 'swipe') {{
    wipeWrap.style.display = 'block';
    imgB.style.opacity = '1';
    imgDiff.style.opacity = '0';
    badgeMain.textContent = `Swipe · Left: ${{lblA}}  |  Right: ${{lblB}}`;
    modeCtl.innerHTML = `<label>Curtain <input id="slWipe" type="range" min="0" max="100" value="${{wipePct}}" style="width:130px;"/></label>`;
    document.getElementById('slWipe').addEventListener('input', (e) => {{ wipePct = Number(e.target.value); updateSwipeCurtain(); }});
  }} else if (cmpMode === 'flip') {{
    wipeWrap.style.display = 'block';
    imgDiff.style.opacity = '0';
    const syncFlip = () => {{
      imgB.style.opacity = flipShowingB ? '1' : '0';
      badgeMain.textContent = flipShowingB ? `Showing Layer B: ${{lblB}}` : `Showing Layer A: ${{lblA}}`;
      const btn = document.getElementById('btnFlip');
      if (btn) btn.textContent = flipShowingB ? 'Show A (Original)' : 'Show B (Conserved)';
    }};
    modeCtl.innerHTML = `<button id="btnFlip"></button><button id="btnBlink">Auto-Blink 1Hz</button>`;
    syncFlip();
    document.getElementById('btnFlip').addEventListener('click', () => {{ flipShowingB = !flipShowingB; syncFlip(); }});
    document.getElementById('btnBlink').addEventListener('click', (e) => {{
      if (blinkTimer) {{
        stopBlink();
        e.target.classList.remove('active');
      }} else {{
        e.target.classList.add('active');
        blinkTimer = setInterval(() => {{ flipShowingB = !flipShowingB; syncFlip(); }}, 650);
      }}
    }});
  }} else if (cmpMode === 'onion') {{
    wipeWrap.style.display = 'block';
    imgB.style.opacity = String(onionPct / 100);
    imgDiff.style.opacity = '0';
    badgeMain.textContent = `Onion · ${{lblA}} + ${{onionPct}}% ${{lblB}}`;
    modeCtl.innerHTML = `<label>Opacity B <input id="slOnion" type="range" min="0" max="100" value="${{onionPct}}" style="width:130px;"/><span id="lblOnion">${{onionPct}}%</span></label>`;
    document.getElementById('slOnion').addEventListener('input', (e) => {{
      onionPct = Number(e.target.value);
      imgB.style.opacity = String(onionPct / 100);
      document.getElementById('lblOnion').textContent = `${{onionPct}}%`;
      badgeMain.textContent = `Onion · ${{lblA}} + ${{onionPct}}% ${{lblB}}`;
    }});
  }} else if (cmpMode === 'split') {{
    wipeWrap.style.display = 'none';
    imgDiff.style.opacity = '0';
    badgeMain.textContent = `Left · ${{lblA}}`;
    modeCtl.innerHTML = `<span style="color:var(--accent);">Synchronized pan &amp; zoom active across both panes</span>`;
    requestAnimationFrame(resetFit);
  }} else if (cmpMode === 'diff') {{
    wipeWrap.style.display = 'block';
    imgB.style.opacity = '0';
    imgDiff.style.opacity = String(diffPct / 100);
    badgeMain.textContent = `Diff Forensics · Cyan=Lifted Stain, Magenta=Restored Ink (${{diffPct}}%)`;
    modeCtl.innerHTML = `<label>Diff <input id="slDiff" type="range" min="0" max="100" value="${{diffPct}}" style="width:130px;"/><span id="lblDiff">${{diffPct}}%</span></label>`;
    document.getElementById('slDiff').addEventListener('input', (e) => {{
      diffPct = Number(e.target.value);
      imgDiff.style.opacity = String(diffPct / 100);
      document.getElementById('lblDiff').textContent = `${{diffPct}}%`;
      badgeMain.textContent = `Diff Forensics · Cyan=Lifted Stain, Magenta=Restored Ink (${{diffPct}}%)`;
    }});
  }}
  updateSwipeCurtain();
}}

function refreshImages() {{
  const p = DATA.plates[curIdx];
  const k = bestVariantKey(p);
  imgA.src = resolveSrc(p, layerASelect.value);
  const bSrc = resolveSrc(p, layerBSelect.value);
  imgB.src = bSrc;
  imgRight.src = bSrc;
  imgDiff.src = `plates/${{p.variants[k].files.diff_overlay_rgba}}`;
  renderModeControls();
}}

function selectPlate(idx) {{
  curIdx = idx;
  const p = DATA.plates[idx];
  document.querySelectorAll('#plateTabs button').forEach((b, i) => b.classList.toggle('active', i === idx));

  const hasA = Boolean(p.variants.passA);
  const hasB = Boolean(p.variants.passB);
  layerASelect.querySelector('option[value="passA"]').disabled = !hasA;
  layerASelect.querySelector('option[value="passB"]').disabled = !hasB;
  layerBSelect.querySelector('option[value="passA"]').disabled = !hasA;
  layerBSelect.querySelector('option[value="passB"]').disabled = !hasB;

  plateMeta.innerHTML = `<strong>Plate ${{String(p.plate_num).padStart(2,'0')}} (${{p.ms_roman}})</strong> · Folio ${{p.ms_folio}}<br>${{p.title_en}}<br>Latin Cartouche: <code>${{p.ms_cartouche}}</code>`;
  const g = p.greek_rubric || {{}};
  greekMeta.innerHTML = g.greek
    ? `<div><strong>Bottom Greek Rubric:</strong></div><div class="greek-poly">${{g.greek}}</div><div><em>${{g.translit}}</em></div><div>${{g.gloss}}</div><div style="margin-top:3px;color:var(--text);">Translation: <strong>${{g.translation}}</strong></div><div style="margin-top:4px;"><button id="btnZoomGreek">Zoom to Bottom Greek Text</button></div>`
    : '';
  const btnGreek = document.getElementById('btnZoomGreek');
  if (btnGreek) btnGreek.addEventListener('click', () => focusRegion('greek'));

  let statsHtml = '';
  for (const [vk, vr] of Object.entries(p.variants)) {{
    const qaTag = vr.qa_passed
      ? `<span style="color:#4cd98c;font-weight:700;">[QA PASS]</span>`
      : `<span style="color:#ff6b6b;font-weight:700;">[DRIFT WARNING]</span>`;
    statsHtml += `<div style="margin-bottom:6px;"><strong>${{vk}}</strong> ${{qaTag}}: mod=${{vr.pct_pixels_modified}}% · hybrid=${{vr.pct_hybrid_pixels_modified}}%<br>ink_lines_altered=<strong>${{vr.polyhedron_ink_strokes_altered_pct}}%</strong> · shift=(${{vr.estimated_shift_px[0]}}, ${{vr.estimated_shift_px[1]}})px</div>`;
  }}
  forensicStats.innerHTML = statsHtml;
  refreshImages();
  resetFit();
}}

// Pan & Zoom interactions on both viewports
function setupPanZoom(vp) {{
  let dragging = false;
  let sx = 0, sy = 0, startPanX = 0, startPanY = 0;

  vp.addEventListener('wheel', (e) => {{
    e.preventDefault();
    const rect = vp.getBoundingClientRect();
    const cx = e.clientX - (rect.left + rect.width * 0.5);
    const cy = e.clientY - (rect.top + rect.height * 0.5);
    const factor = e.deltaY < 0 ? 1.15 : 1 / 1.15;
    const nextScale = Math.max(fitScale * 0.7, Math.min(fitScale * 7.0, viewScale * factor));
    const ratio = nextScale / viewScale;
    panX = cx - (cx - panX) * ratio;
    panY = cy - (cy - panY) * ratio;
    viewScale = nextScale;
    applyTransform();
  }}, {{ passive: false }});

  vp.addEventListener('pointerdown', (e) => {{
    if (e.target === wipeLine || e.target.classList.contains('wipe-knob')) return;
    dragging = true;
    vp.classList.add('dragging');
    vp.setPointerCapture(e.pointerId);
    sx = e.clientX;
    sy = e.clientY;
    startPanX = panX;
    startPanY = panY;
  }});

  vp.addEventListener('pointermove', (e) => {{
    if (!dragging) return;
    panX = startPanX + (e.clientX - sx);
    panY = startPanY + (e.clientY - sy);
    applyTransform();
  }});

  const endDrag = () => {{
    dragging = false;
    vp.classList.remove('dragging');
  }};
  vp.addEventListener('pointerup', endDrag);
  vp.addEventListener('pointercancel', endDrag);
}}

setupPanZoom(vpMain);
setupPanZoom(vpRight);

// Draggable on-canvas vertical swipe handle
(() => {{
  let wiping = false;
  wipeLine.addEventListener('pointerdown', (e) => {{
    e.stopPropagation();
    wiping = true;
    wipeLine.setPointerCapture(e.pointerId);
  }});
  wipeLine.addEventListener('pointermove', (e) => {{
    if (!wiping) return;
    const rect = vpMain.getBoundingClientRect();
    wipePct = Math.max(0, Math.min(100, ((e.clientX - rect.left) / Math.max(1, rect.width)) * 100));
    const sl = document.getElementById('slWipe');
    if (sl) sl.value = String(Math.round(wipePct));
    updateSwipeCurtain();
  }});
  const stopWipe = () => {{ wiping = false; }};
  wipeLine.addEventListener('pointerup', stopWipe);
  wipeLine.addEventListener('pointercancel', stopWipe);
}})();

document.querySelectorAll('#modeBtns button').forEach(btn => {{
  btn.addEventListener('click', () => {{ cmpMode = btn.dataset.mode; renderModeControls(); }});
}});
document.querySelectorAll('[data-focus]').forEach(btn => {{
  btn.addEventListener('click', () => focusRegion(btn.dataset.focus));
}});
document.getElementById('zoomIn').addEventListener('click', () => {{
  viewScale = Math.min(fitScale * 7.0, viewScale * 1.25);
  applyTransform();
}});
document.getElementById('zoomOut').addEventListener('click', () => {{
  viewScale = Math.max(fitScale * 0.7, viewScale / 1.25);
  applyTransform();
}});
document.getElementById('zoomFit').addEventListener('click', resetFit);

layerASelect.addEventListener('change', refreshImages);
layerBSelect.addEventListener('change', refreshImages);

window.addEventListener('resize', resetFit);
window.addEventListener('keydown', (e) => {{
  if (e.target.tagName === 'SELECT' || e.target.tagName === 'INPUT') return;
  if (e.key === '1') {{ cmpMode = 'swipe'; renderModeControls(); }}
  else if (e.key === '2') {{ cmpMode = 'flip'; renderModeControls(); }}
  else if (e.key === '3') {{ cmpMode = 'onion'; renderModeControls(); }}
  else if (e.key === '4') {{ cmpMode = 'split'; renderModeControls(); }}
  else if (e.key === '5') {{ cmpMode = 'diff'; renderModeControls(); }}
  else if (e.key.toLowerCase() === 'f') {{
    cmpMode = 'flip';
    flipShowingB = !flipShowingB;
    renderModeControls();
  }} else if (e.code === 'Space' && !e.repeat) {{
    e.preventDefault();
    wipeWrap.style.opacity = '0';
  }}
}});
window.addEventListener('keyup', (e) => {{
  if (e.code === 'Space') {{
    wipeWrap.style.opacity = '1';
  }}
}});

DATA.plates.forEach((p, idx) => {{
  const btn = document.createElement('button');
  btn.textContent = `Plate ${{String(p.plate_num).padStart(2,'0')}} (${{p.ms_roman}})`;
  btn.addEventListener('click', () => selectPlate(idx));
  plateTabs.appendChild(btn);
}});

selectPlate(0);
</script>
</body>
</html>
"""
    out_html.write_text(doc, encoding="utf-8")


def main() -> int:
    """Run 60-folio damage triage and build layered restoration forensics lab."""
    repo_default = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Build 1498 folio restoration & diff forensics lab.")
    parser.add_argument("--repo", type=Path, default=repo_default)
    parser.add_argument("--lab-dir", type=Path, default=repo_default / "renders" / "restoration_lab")
    args = parser.parse_args()

    repo = args.repo.resolve()
    lab_dir = args.lab_dir.resolve()
    raw_dir = lab_dir / "raw_edits"
    plates_dir = lab_dir / "plates"
    lab_dir.mkdir(parents=True, exist_ok=True)
    plates_dir.mkdir(parents=True, exist_ok=True)

    ms_dir = repo / "resources" / "de_divina_proportione" / "geneva_1498"
    triage = compute_damage_triage(ms_dir, lab_dir / "damage_triage.json")

    mapping = {
        int(p["plate_num"]): p
        for p in json.loads((ms_dir / "mapping.json").read_text(encoding="utf-8"))["plates"]
    }
    poses = {
        int(p["plate_num"]): p
        for p in json.loads((ms_dir / "poses.json").read_text(encoding="utf-8"))["plates"]
    }
    aligned_dir = repo / "renders" / "davinci_clean_aligned"

    rows: list[dict[str, Any]] = []
    for pnum in (1, 28, 22):
        orig_path = ms_dir / f"ms_le210_p{pnum:02d}.jpg"
        with Image.open(orig_path) as raw:
            orig_im = ImageOps.exif_transpose(raw).convert("RGB")
        orig_im.save(plates_dir / f"p{pnum:02d}_orig.png", format="PNG")

        variants: dict[str, Any] = {}
        for vkey in ("passA", "passB"):
            matches = sorted(raw_dir.glob(f"p{pnum:02d}_{vkey}.*"))
            if matches:
                variants[vkey] = _analyze_variant(
                    orig_im,
                    matches[0],
                    poses[pnum],
                    plates_dir / f"p{pnum:02d}_{vkey}",
                )

        if not variants:
            continue

        aligned_matches = sorted(aligned_dir.glob(f"plate_{pnum:02d}_*leonardo*.webp"))
        has_3d = False
        aligned_out = plates_dir / f"p{pnum:02d}_aligned3d.png"
        if aligned_matches:
            with Image.open(aligned_matches[0]) as r3d:
                r3d.convert("RGB").resize(orig_im.size, Image.Resampling.LANCZOS).save(aligned_out, format="PNG")
            has_3d = True

        mrec = mapping[pnum]
        rows.append(
            {
                "plate_num": pnum,
                "ms_roman": str(mrec.get("ms_roman", "")),
                "ms_folio": str(mrec.get("ms_folio", "")),
                "title_en": str(poses[pnum].get("title_en", "")),
                "ms_cartouche": str(mrec.get("ms_cartouche", "")),
                "greek_rubric": GREEK_RUBRICS.get(pnum, {}),
                "orig_path": str(orig_path),
                "aligned_3d_path": str(aligned_out) if has_3d else None,
                "has_aligned_3d": has_3d,
                "variants": variants,
            }
        )

    forensics_out = {
        "pilot_plates": rows,
        "damage_triage_top10": triage["top_15_most_damaged"][:10],
    }
    (lab_dir / "forensics_report.json").write_text(json.dumps(forensics_out, indent=2) + "\n", encoding="utf-8")

    if rows:
        _build_audit_sheet(rows, lab_dir, lab_dir / "restoration_audit_sheet.jpg")
        _write_workbench_html(rows, triage, lab_dir / "index.html")

    print(
        f"[OK] Triage scanned {triage['total_scans']} folios (top damaged: "
        f"{', '.join('p' + str(r['plate_num']).zfill(2) for r in triage['top_15_most_damaged'][:5])}); "
        f"processed {len(rows)} restored pilot plates -> {lab_dir}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
