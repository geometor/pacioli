"""Build all-60 side-by-side comparison sheets and interactive HTML gallery (1498 Ms. l.e. 210 vs. Da Vinci renders).

Pairs every plate's original 1498 Milan manuscript scan (`ms_le210_pXX.jpg`) with our rendered
`leonardo` view (plus `axonometric` and `exploded` toggles in HTML), annotating calibration
status (`CALIBRATED` vs. `BASELINE`), camera angles, and chamfer alignment metrics.
"""

from __future__ import annotations

import argparse
import html
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

PILOT_PLATES: tuple[int, ...] = (1, 2, 7, 8, 15, 16, 21, 22, 27, 28, 35, 36)


def _load_font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a clean sans-serif TrueType font if available, else fall back to Pillow default."""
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


def _resolve_still(stills_dir: Path, plate_num: int, mode: str, view: str) -> Path | None:
    """Resolve rendered still path (.png or .webp) for a given plate, mode, and view."""
    prefix = f"plate_{plate_num:02d}_"
    candidates: list[str] = []
    if view == "leonardo":
        if mode == "vacuum":
            candidates = ["_vacuum_leonardo_edge_bars.png", "_vacuum_leonardo_edge_bars.webp"]
        else:
            candidates = ["_solidum_leonardo.png", "_solidum_leonardo.webp"]
    elif view == "axonometric":
        if mode == "vacuum":
            candidates = ["_vacuum_axonometric_edge_bars.png", "_vacuum_axonometric_edge_bars.webp"]
        else:
            candidates = ["_solidum_axonometric.png", "_solidum_axonometric.webp"]
    elif view == "exploded" and mode == "vacuum":
        candidates = [
            "_vacuum_axonometric_edge_bars_exploded.png",
            "_vacuum_axonometric_edge_bars_exploded.webp",
        ]

    for suffix in candidates:
        matches = sorted(stills_dir.glob(f"{prefix}*{suffix}"))
        if matches:
            return matches[0]
    return None


def _is_light_background(im: Image.Image) -> bool:
    """Return True when image corners show a light limestone-plaster or white backdrop."""
    w, h = im.size
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    cw, ch = min(40, w // 4), min(40, h // 4)
    corners = np.concatenate(
        [
            arr[:ch, :cw].reshape(-1, 3),
            arr[:ch, -cw:].reshape(-1, 3),
            arr[-ch:, :cw].reshape(-1, 3),
            arr[-ch:, -cw:].reshape(-1, 3),
        ],
        axis=0,
    )
    return float(np.median(corners)) > 140.0


def _align_render_to_folio(
    render_path: Path,
    srec: dict[str, Any],
    prec: dict[str, Any],
) -> Image.Image:
    """Crop/pad and center clean render so the polyhedron matches the 1498 folio's exact position and scale."""
    with Image.open(render_path) as raw:
        src_im = ImageOps.exif_transpose(raw).convert("RGB")

    src_w, src_h = src_im.size
    preset = srec["presets"]["leonardo_1498"]
    pos = np.array(preset["position"], dtype=float)
    tgt = np.array(preset["target"], dtype=float)
    dist = max(float(np.linalg.norm(tgt - pos)), 0.5)
    fov_y = math.radians(float(preset["fov_deg"]))
    r_px_per_unit = (src_h * 0.5) / (dist * math.tan(fov_y * 0.5))

    ms_w = float(prec.get("width_px", 1300))
    ms_h = float(prec.get("height_px", 1825))
    out_h = src_h
    out_w = max(1, round(out_h * (ms_w / ms_h)))

    pc = prec["camera"]
    cx_norm = float(pc.get("cx_norm", 0.5))
    cy_norm = float(pc.get("cy_norm", 0.62))
    scale_norm = float(pc.get("scale_norm", 0.25))
    k = (scale_norm * out_w) / r_px_per_unit

    if abs(k - 1.0) > 0.015:
        sw = max(1, round(src_w * k))
        sh = max(1, round(src_h * k))
        work_im = src_im.resize((sw, sh), Image.Resampling.LANCZOS)
    else:
        sw, sh = src_w, src_h
        work_im = src_im

    src_arr = np.asarray(work_im, dtype=np.uint8)
    paste_x = round(cx_norm * out_w - sw * 0.5)
    paste_y = round(cy_norm * out_h - sh * 0.5)

    out_arr = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    dx0 = max(0, paste_x)
    dy0 = max(0, paste_y)
    dx1 = min(out_w, paste_x + sw)
    dy1 = min(out_h, paste_y + sh)
    sx0 = dx0 - paste_x
    sy0 = dy0 - paste_y
    sx1 = sx0 + (dx1 - dx0)
    sy1 = sy0 + (dy1 - dy0)

    if dx1 > dx0 and dy1 > dy0:
        out_arr[dy0:dy1, dx0:dx1] = src_arr[sy0:sy1, sx0:sx1]

    if dx0 > 0 and dx1 > dx0:
        left_col = np.median(out_arr[dy0:dy1, dx0 : min(dx1, dx0 + 12)], axis=1, keepdims=True).astype(np.uint8)
        out_arr[dy0:dy1, :dx0] = left_col
    if dx1 < out_w and dx1 > dx0:
        right_col = np.median(out_arr[dy0:dy1, max(dx0, dx1 - 12) : dx1], axis=1, keepdims=True).astype(np.uint8)
        out_arr[dy0:dy1, dx1:] = right_col
    if dy1 < out_h and dy1 > dy0:
        bot_row = np.median(out_arr[max(dy0, dy1 - 12) : dy1, :], axis=0, keepdims=True).astype(np.uint8)
        out_arr[dy1:, :] = bot_row
    if dy0 > 0 and dy1 > dy0:
        # Per-column median preserves both plaster lighting gradient and dead-vertical crimson silk cord.
        top_row = np.median(out_arr[dy0 : min(dy1, dy0 + 12), :], axis=0, keepdims=True).astype(np.uint8)
        out_arr[:dy0, :] = top_row

    return Image.fromarray(out_arr, mode="RGB")


def _fit_panel_image(im: Image.Image, box_w: int, box_h: int, bg_rgb: tuple[int, int, int]) -> Image.Image:
    """Aspect-fit an RGB image centered inside `(box_w, box_h)`."""
    canvas = Image.new("RGB", (box_w, box_h), bg_rgb)
    resized = im.copy()
    resized.thumbnail((box_w, box_h), Image.Resampling.LANCZOS)
    ox = (box_w - resized.width) // 2
    oy = (box_h - resized.height) // 2
    canvas.paste(resized, (ox, oy))
    return canvas


def _fit_panel(img_path: Path, box_w: int, box_h: int, bg_rgb: tuple[int, int, int]) -> Image.Image:
    """Open an image and aspect-fit it centered inside `(box_w, box_h)`."""
    with Image.open(img_path) as raw:
        im = ImageOps.exif_transpose(raw).convert("RGB")
        return _fit_panel_image(im, box_w, box_h, bg_rgb)


def _save_thumb_image(im: Image.Image, dst: Path, max_w: int = 520, max_h: int = 660, quality: int = 86) -> None:
    """Save a crisp web JPEG thumbnail from an in-memory RGB image."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    resized = im.copy()
    resized.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
    resized.save(dst, format="JPEG", quality=quality, optimize=True)


def _save_thumb(src: Path, dst: Path, max_w: int = 520, max_h: int = 660, quality: int = 86) -> None:
    """Generate a crisp web JPEG thumbnail for fast interactive gallery loading."""
    with Image.open(src) as raw:
        im = ImageOps.exif_transpose(raw).convert("RGB")
        _save_thumb_image(im, dst, max_w=max_w, max_h=max_h, quality=quality)


def _render_pair_tile(
    entry: dict[str, Any],
    ms_path: Path,
    render_source: Path | Image.Image,
    *,
    panel_w: int = 340,
    panel_h: int = 440,
) -> Image.Image:
    """Render one side-by-side comparison tile: 1498 Ms. l.e. 210 (left) vs. Da Vinci Render (right)."""
    pad = 12
    header_h = 56
    footer_h = 34
    tile_w = panel_w * 2 + pad * 3
    tile_h = header_h + panel_h + footer_h + pad

    tile = Image.new("RGB", (tile_w, tile_h), (24, 21, 18))
    draw = ImageDraw.Draw(tile)

    font_title = _load_font(17, bold=True)
    font_sub = _load_font(13, bold=False)
    font_badge = _load_font(12, bold=True)

    pnum = entry["plate_num"]
    roman = entry["ms_roman"] or str(pnum)
    title = f"Plate {pnum:02d} ({roman}) — {entry['title_en']}"
    if len(title) > 54:
        title = title[:51] + "..."
    draw.text((pad, 8), title, fill=(244, 236, 222), font=font_title)

    sub = f"{entry['mode'].upper()} · {entry['category']} · {entry['ms_file']}"
    draw.text((pad, 32), sub, fill=(185, 174, 158), font=font_sub)

    is_cal = entry["status"] == "calibrated"
    badge_txt = "CALIBRATED" if is_cal else "BASELINE"
    badge_bg = (34, 118, 72) if is_cal else (164, 102, 26)
    badge_w = 104 if is_cal else 88
    bx0 = tile_w - pad - badge_w
    draw.rounded_rectangle((bx0, 12, tile_w - pad, 36), radius=5, fill=badge_bg)
    draw.text((bx0 + 11, 17), badge_txt, fill=(255, 252, 245), font=font_badge)

    left_im = _fit_panel(ms_path, panel_w, panel_h, (238, 234, 224))
    tile.paste(left_im, (pad, header_h))

    if isinstance(render_source, Image.Image):
        render_im = render_source
    else:
        with Image.open(render_source) as raw:
            render_im = ImageOps.exif_transpose(raw).convert("RGB")
    right_bg = (206, 202, 195) if _is_light_background(render_im) else (18, 15, 12)
    right_im = _fit_panel_image(render_im, panel_w, panel_h, right_bg)
    tile.paste(right_im, (pad * 2 + panel_w, header_h))

    draw.rectangle((pad, header_h, pad + panel_w - 1, header_h + panel_h - 1), outline=(92, 82, 68), width=1)
    draw.rectangle(
        (pad * 2 + panel_w, header_h, pad * 2 + panel_w * 2 - 1, header_h + panel_h - 1),
        outline=(92, 82, 68),
        width=1,
    )

    cam = entry["camera"]
    met = entry["metrics"]
    chamfer = met.get("chamfer_px")
    ov4 = met.get("edge_overlap_4px")
    chamfer_s = f"{chamfer:.1f}px" if isinstance(chamfer, (int, float)) else "n/a"
    ov_s = f"{ov4 * 100:.0f}%" if isinstance(ov4, (int, float)) else "n/a"

    fy = header_h + panel_h + 9
    draw.text((pad, fy), "1498 Milan Ms. l.e. 210", fill=(210, 198, 178), font=font_sub)
    telemetry = f"yaw={cam['yaw_deg']:.1f}° pitch={cam['pitch_deg']:.1f}° · ch={chamfer_s} ov4={ov_s}"
    draw.text((pad * 2 + panel_w, fy), telemetry, fill=(210, 198, 178), font=font_sub)
    return tile


def _assemble_sheet(
    tiles: list[Image.Image],
    title: str,
    subtitle: str,
    out_path: Path,
    *,
    cols: int = 3,
) -> None:
    """Pack comparison tiles into a clean multi-column JPEG contact sheet."""
    if not tiles:
        return
    tw, th = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    gap = 18
    banner_h = 74
    sheet_w = cols * tw + (cols + 1) * gap
    sheet_h = banner_h + rows * th + (rows + 1) * gap

    sheet = Image.new("RGB", (sheet_w, sheet_h), (14, 12, 10))
    draw = ImageDraw.Draw(sheet)
    font_h1 = _load_font(26, bold=True)
    font_h2 = _load_font(15, bold=False)

    draw.text((gap, 14), title, fill=(248, 240, 224), font=font_h1)
    draw.text((gap, 47), subtitle, fill=(182, 170, 152), font=font_h2)

    for idx, tile in enumerate(tiles):
        r, c = divmod(idx, cols)
        x = gap + c * (tw + gap)
        y = banner_h + gap + r * (th + gap)
        sheet.paste(tile, (x, y))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="JPEG", quality=90, optimize=True)


def _write_interactive_html(entries: list[dict[str, Any]], out_html: Path, *, light_bg: bool = False) -> None:
    """Write a standalone interactive HTML gallery for auditing all 60 plates."""
    render_box_bg = "#cec9c0" if light_bg else "#14110e"
    payload_json = json.dumps(entries, indent=2)
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>GEOMETOR × Leonardo (1498) — All-60 Drawing vs. Da Vinci View Audit</title>
<style>
  :root {{
    --bg: #12100d;
    --panel: #1b1814;
    --border: #383128;
    --text: #f3eadc;
    --muted: #b8aa96;
    --accent: #d4a359;
    --cal: #257a4c;
    --base: #a8681c;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
  }}
  header {{
    position: sticky;
    top: 0;
    z-index: 20;
    background: rgba(18, 16, 13, 0.96);
    border-bottom: 1px solid var(--border);
    padding: 14px 20px;
    display: flex;
    flex-wrap: wrap;
    gap: 12px 18px;
    align-items: center;
    justify-content: space-between;
  }}
  h1 {{ margin: 0; font-size: 1.12rem; letter-spacing: 0.02em; }}
  .sub {{ font-size: 0.84rem; color: var(--muted); margin-top: 3px; }}
  .controls {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
  button, select {{
    background: var(--panel);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 0.84rem;
    cursor: pointer;
  }}
  button.active {{ background: var(--accent); color: #16120c; border-color: var(--accent); font-weight: 600; }}
  label.ctl {{ font-size: 0.82rem; color: var(--muted); display: inline-flex; align-items: center; gap: 6px; }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(560px, 1fr));
    gap: 16px;
    padding: 18px 20px 42px;
  }}
  .card {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
  }}
  .card-head {{
    padding: 10px 14px;
    border-bottom: 1px solid var(--border);
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
  }}
  .card-title {{ font-weight: 650; font-size: 0.95rem; }}
  .card-meta {{ font-size: 0.78rem; color: var(--muted); margin-top: 2px; }}
  .badge {{
    font-size: 0.72rem;
    font-weight: 700;
    padding: 3px 8px;
    border-radius: 999px;
    letter-spacing: 0.04em;
    white-space: nowrap;
  }}
  .badge.calibrated {{ background: var(--cal); color: #f6fff9; }}
  .badge.baseline {{ background: var(--base); color: #fffaf0; }}
  .pair {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    padding: 10px;
    background: #0e0c0a;
  }}
  .pair.overlay {{
    display: block;
    position: relative;
    height: 440px;
  }}
  .img-box {{
    position: relative;
    aspect-ratio: 3 / 4;
    background: {render_box_bg};
    border: 1px solid #2c261f;
    border-radius: 6px;
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
  }}
  .img-box.parchment {{ background: #eeeae0; }}
  .img-box img {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
  .pair.overlay .img-box {{
    position: absolute;
    inset: 10px;
    aspect-ratio: auto;
  }}
  .pair.overlay .img-box.render-box {{
    background: transparent;
    border-color: transparent;
  }}
  .card-foot {{
    padding: 8px 14px 10px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 0.78rem;
    color: var(--muted);
    gap: 8px;
    flex-wrap: wrap;
  }}
  .view-tabs {{ display: inline-flex; gap: 5px; }}
  .view-tabs button {{ padding: 3px 8px; font-size: 0.74rem; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>GEOMETOR × Leonardo da Vinci (1498 Ms. l.e. 210) — All-60 Drawing Comparison</h1>
    <div class="sub" id="statsLine">Loading 60 plates…</div>
  </div>
  <div class="controls">
    <select id="statusFilter">
      <option value="all">All 60 Plates</option>
      <option value="calibrated">Calibrated Pilot (12)</option>
      <option value="baseline">Baseline Uncalibrated (48)</option>
    </select>
    <select id="modeFilter">
      <option value="all">Solidum + Vacuum</option>
      <option value="vacuum">Vacuum Only (28)</option>
      <option value="solidum">Solidum Only (32)</option>
    </select>
    <select id="catFilter">
      <option value="all">All Categories</option>
      <option value="platonic">Platonic</option>
      <option value="archimedean">Archimedean</option>
      <option value="elevated">Elevated</option>
      <option value="prism_pyramid">Prism / Pyramid / Sphere</option>
    </select>
    <select id="sortOrder">
      <option value="plate">Sort: Plate 01→60</option>
      <option value="chamfer_desc">Sort: Highest Chamfer Error First</option>
      <option value="chamfer_asc">Sort: Tightest Match First</option>
    </select>
    <button id="overlayToggle">Onion-Skin Overlay: OFF</button>
    <label class="ctl" id="opacityWrap" style="display:none;">
      Render Opacity <input id="opacitySlider" type="range" min="0" max="100" value="55" />
    </label>
  </div>
</header>
<main class="grid" id="grid"></main>
<script>
const PLATES = {payload_json};
let overlayMode = false;
let renderOpacity = 0.55;

const grid = document.getElementById('grid');
const statsLine = document.getElementById('statsLine');
const statusFilter = document.getElementById('statusFilter');
const modeFilter = document.getElementById('modeFilter');
const catFilter = document.getElementById('catFilter');
const sortOrder = document.getElementById('sortOrder');
const overlayToggle = document.getElementById('overlayToggle');
const opacityWrap = document.getElementById('opacityWrap');
const opacitySlider = document.getElementById('opacitySlider');

function render() {{
  let list = PLATES.filter(p => {{
    if (statusFilter.value !== 'all' && p.status !== statusFilter.value) return false;
    if (modeFilter.value !== 'all' && p.mode !== modeFilter.value) return false;
    if (catFilter.value !== 'all' && p.category !== catFilter.value) return false;
    return true;
  }});

  if (sortOrder.value === 'chamfer_desc') {{
    list.sort((a, b) => (b.metrics.chamfer_px ?? -1) - (a.metrics.chamfer_px ?? -1));
  }} else if (sortOrder.value === 'chamfer_asc') {{
    list.sort((a, b) => (a.metrics.chamfer_px ?? 9999) - (b.metrics.chamfer_px ?? 9999));
  }} else {{
    list.sort((a, b) => a.plate_num - b.plate_num);
  }}

  const nCal = list.filter(p => p.status === 'calibrated').length;
  const nBase = list.length - nCal;
  statsLine.textContent = `Showing ${{list.length}} / ${{PLATES.length}} plates (${{nCal}} calibrated · ${{nBase}} baseline yaw=32° pitch=22°)`;

  grid.innerHTML = '';
  for (const p of list) {{
    const card = document.createElement('article');
    card.className = 'card';
    const chamfer = p.metrics.chamfer_px != null ? p.metrics.chamfer_px.toFixed(1) + 'px' : 'n/a';
    const ov4 = p.metrics.edge_overlap_4px != null ? Math.round(p.metrics.edge_overlap_4px * 100) + '%' : 'n/a';
    const expBtn = p.thumbs.exploded ? `<button data-view="exploded">Exploded</button>` : '';
    card.innerHTML = `
      <div class="card-head">
        <div>
          <div class="card-title">Plate ${{String(p.plate_num).padStart(2,'0')}} (${{p.ms_roman}}) — ${{p.title_en}}</div>
          <div class="card-meta">${{p.title_latin}} · ${{p.mode}} · ${{p.ms_file}}</div>
        </div>
        <span class="badge ${{p.status}}">${{p.status.toUpperCase()}}</span>
      </div>
      <div class="pair ${{overlayMode ? 'overlay' : ''}}">
        <div class="img-box parchment"><img loading="lazy" src="${{p.thumbs.ms}}" alt="1498 drawing Plate ${{p.plate_num}}" /></div>
        <div class="img-box render-box" style="${{overlayMode ? 'opacity:' + renderOpacity : ''}}">
          <img loading="lazy" class="render-img" src="${{p.thumbs.leonardo}}" alt="Render Plate ${{p.plate_num}}" />
        </div>
      </div>
      <div class="card-foot">
        <span>yaw=${{p.camera.yaw_deg.toFixed(1)}}° · pitch=${{p.camera.pitch_deg.toFixed(1)}}° · chamfer=${{chamfer}} · ov4=${{ov4}}</span>
        <div class="view-tabs">
          <button class="active" data-view="leonardo">Da Vinci</button>
          <button data-view="axonometric">Axon</button>
          ${{expBtn}}
        </div>
      </div>
    `;
    const imgEl = card.querySelector('.render-img');
    card.querySelectorAll('.view-tabs button').forEach(btn => {{
      btn.addEventListener('click', () => {{
        card.querySelectorAll('.view-tabs button').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        const v = btn.dataset.view;
        if (p.thumbs[v]) imgEl.src = p.thumbs[v];
      }});
    }});
    grid.appendChild(card);
  }}
}}

statusFilter.addEventListener('change', render);
modeFilter.addEventListener('change', render);
catFilter.addEventListener('change', render);
sortOrder.addEventListener('change', render);
overlayToggle.addEventListener('click', () => {{
  overlayMode = !overlayMode;
  overlayToggle.classList.toggle('active', overlayMode);
  overlayToggle.textContent = `Onion-Skin Overlay: ${{overlayMode ? 'ON' : 'OFF'}}`;
  opacityWrap.style.display = overlayMode ? 'inline-flex' : 'none';
  render();
}});
opacitySlider.addEventListener('input', () => {{
  renderOpacity = Number(opacitySlider.value) / 100;
  document.querySelectorAll('.render-box').forEach(el => {{
    if (overlayMode) el.style.opacity = String(renderOpacity);
  }});
}});

render();
</script>
</body>
</html>
"""
    out_html.write_text(doc, encoding="utf-8")


def main() -> int:
    """Build contact sheets, interactive HTML gallery, and pose audit summary for all 60 plates."""
    repo_default = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Build all-60 1498 drawing vs. Da Vinci view comparison.")
    parser.add_argument("--repo", type=Path, default=repo_default)
    parser.add_argument("--stills-dir", type=Path, default=repo_default / "renders" / "stills")
    parser.add_argument("--out-dir", type=Path, default=repo_default / "renders" / "compare_60")
    parser.add_argument(
        "--align-framing",
        action="store_true",
        help="Crop/align clean Da Vinci renders to match each 1498 folio's exact cx_norm, cy_norm, and aspect.",
    )
    parser.add_argument(
        "--aligned-out-dir",
        type=Path,
        default=None,
        help="Optional output directory for full-resolution folio-aligned Da Vinci stills.",
    )
    args = parser.parse_args()

    repo = args.repo.resolve()
    out_dir = args.out_dir.resolve()
    thumbs_dir = out_dir / "thumbs"
    aligned_dir = args.aligned_out_dir.resolve() if args.aligned_out_dir is not None else None
    out_dir.mkdir(parents=True, exist_ok=True)
    thumbs_dir.mkdir(parents=True, exist_ok=True)
    if aligned_dir is not None:
        aligned_dir.mkdir(parents=True, exist_ok=True)

    scene_data = json.loads((repo / "renders" / "studio_scene_all60.json").read_text(encoding="utf-8"))
    poses_data = json.loads(
        (repo / "resources" / "de_divina_proportione" / "geneva_1498" / "poses.json").read_text(encoding="utf-8")
    )

    scene_by_num = {int(s["plate_num"]): s for s in scene_data["solids"]}
    poses_by_num = {int(p["plate_num"]): p for p in poses_data["plates"]}
    ms_dir = repo / "resources" / "de_divina_proportione" / "geneva_1498"
    stills_dir = args.stills_dir.resolve()

    entries: list[dict[str, Any]] = []
    tiles_by_num: dict[int, Image.Image] = {}
    missing: list[str] = []
    detected_light = False

    for pnum in range(1, 61):
        srec = scene_by_num[pnum]
        prec = poses_by_num[pnum]
        mode = str(srec["mode"])
        ms_file = str(prec["ms_file"])
        ms_path = ms_dir / ms_file

        leo_path = _resolve_still(stills_dir, pnum, mode, "leonardo")
        axon_path = _resolve_still(stills_dir, pnum, mode, "axonometric")
        exp_path = _resolve_still(stills_dir, pnum, mode, "exploded")

        if not ms_path.is_file():
            missing.append(f"p{pnum:02d}:ms:{ms_file}")
            continue
        if leo_path is None:
            missing.append(f"p{pnum:02d}:leonardo")
            continue

        ms_thumb = thumbs_dir / f"p{pnum:02d}_ms.jpg"
        leo_thumb = thumbs_dir / f"p{pnum:02d}_leonardo.jpg"
        _save_thumb(ms_path, ms_thumb)

        if args.align_framing:
            leo_render: Path | Image.Image = _align_render_to_folio(leo_path, srec, prec)
            _save_thumb_image(leo_render, leo_thumb)
            if pnum == 1:
                detected_light = _is_light_background(leo_render)
            if aligned_dir is not None:
                out_aligned = aligned_dir / leo_path.name
                fmt = "WEBP" if out_aligned.suffix.lower() == ".webp" else "PNG"
                save_kwargs: dict[str, Any] = {"quality": 98, "method": 4} if fmt == "WEBP" else {}
                leo_render.save(out_aligned, format=fmt, **save_kwargs)
        else:
            leo_render = leo_path
            _save_thumb(leo_path, leo_thumb)
            if pnum == 1:
                with Image.open(leo_path) as raw:
                    detected_light = _is_light_background(ImageOps.exif_transpose(raw).convert("RGB"))

        thumbs: dict[str, str] = {
            "ms": f"thumbs/{ms_thumb.name}",
            "leonardo": f"thumbs/{leo_thumb.name}",
        }
        if axon_path is not None:
            ax_thumb = thumbs_dir / f"p{pnum:02d}_axonometric.jpg"
            _save_thumb(axon_path, ax_thumb)
            thumbs["axonometric"] = f"thumbs/{ax_thumb.name}"
        if exp_path is not None:
            ex_thumb = thumbs_dir / f"p{pnum:02d}_exploded.jpg"
            _save_thumb(exp_path, ex_thumb)
            thumbs["exploded"] = f"thumbs/{ex_thumb.name}"

        entry: dict[str, Any] = {
            "plate_num": pnum,
            "ms_roman": str(prec.get("ms_roman", "")),
            "ms_folio": str(prec.get("ms_folio", "")),
            "ms_file": ms_file,
            "title_en": str(prec.get("title_en", srec.get("title_en", ""))),
            "title_latin": html.unescape(str(prec.get("title_latin", srec.get("title_latin", "")))),
            "mode": mode,
            "category": str(prec.get("category", "")),
            "status": str(prec.get("status", "baseline")),
            "camera": dict(prec.get("camera", {})),
            "metrics": dict(prec.get("metrics", {})),
            "thumbs": thumbs,
        }
        entries.append(entry)
        tiles_by_num[pnum] = _render_pair_tile(entry, ms_path, leo_render)

    if missing:
        raise RuntimeError(f"Missing assets for comparison suite: {missing}")

    pilot_tiles = [tiles_by_num[n] for n in PILOT_PLATES]
    _assemble_sheet(
        pilot_tiles,
        "GEOMETOR × Leonardo da Vinci (1498 Ms. l.e. 210) — Pilot 12 Calibrated Comparison",
        "Left: 1498 Milan Ms. l.e. 210 drawing  |  Right: Exact SymPy & Cycles OptiX Da Vinci View (calibrated poses)",
        out_dir / "compare_sheet_pilot12.jpg",
        cols=3,
    )

    for start in range(1, 61, 12):
        end = min(60, start + 11)
        batch_tiles = [tiles_by_num[n] for n in range(start, end + 1)]
        _assemble_sheet(
            batch_tiles,
            f"GEOMETOR × Leonardo da Vinci (1498) — Plates {start:02d}–{end:02d} Side-by-Side Audit",
            "Green badge = Calibrated pose in poses.json  |  Amber badge = Baseline default pose (yaw=32°, pitch=22°)",
            out_dir / f"compare_sheet_{start:02d}_{end:02d}.jpg",
            cols=3,
        )

    _write_interactive_html(entries, out_dir / "index.html", light_bg=detected_light)

    cal_entries = [e for e in entries if e["status"] == "calibrated"]
    base_entries = [e for e in entries if e["status"] != "calibrated"]
    worst_baseline = sorted(
        base_entries,
        key=lambda e: float(e["metrics"].get("chamfer_px") or 0.0),
        reverse=True,
    )
    summary = {
        "total_plates": len(entries),
        "calibrated_count": len(cal_entries),
        "baseline_count": len(base_entries),
        "calibrated_mean_chamfer_px": round(
            sum(float(e["metrics"].get("chamfer_px") or 0.0) for e in cal_entries) / max(len(cal_entries), 1),
            2,
        ),
        "baseline_mean_chamfer_px": round(
            sum(float(e["metrics"].get("chamfer_px") or 0.0) for e in base_entries) / max(len(base_entries), 1),
            2,
        ),
        "top_15_calibration_priority": [
            {
                "plate_num": e["plate_num"],
                "title_en": e["title_en"],
                "mode": e["mode"],
                "chamfer_px": e["metrics"].get("chamfer_px"),
                "edge_overlap_4px": e["metrics"].get("edge_overlap_4px"),
            }
            for e in worst_baseline[:15]
        ],
    }
    (out_dir / "audit_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(
        f"[OK] Generated 6 comparison sheets + index.html + audit_summary.json in {out_dir} "
        f"(calibrated={summary['calibrated_count']} mean={summary['calibrated_mean_chamfer_px']}px, "
        f"baseline={summary['baseline_count']} mean={summary['baseline_mean_chamfer_px']}px)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
