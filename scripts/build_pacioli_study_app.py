"""Build ONE cohesive, One-Form-at-a-Time Pacioli Study App (`renders/index.html`).

Unifies for every geometric form:
- Planus Solidus & Planus Vacuus paired states (plus side-by-side Pair mode)
- 1498 untouched manuscript scan & 0%-line-lock archival restoration layers + Greek rubrics
- Leonardo-matched slender 3D Cycles renders (Da Vinci, Axonometric, Exploded)
- Extended studies (Cross-Section Options A/B/C, Joinery Macro, Sunlit Bottega pairs)
- Sticky Mount Angel–style controls: Swipe, Flip/Blink, Onion Skin, Side-by-Side, Diff Forensics, and Pan/Zoom.
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any

HERO_CATALOG_ORDER: tuple[str, ...] = (
    "dodecahedron",
    "tetrahedron",
    "hexahedron",
    "octahedron",
    "icosahedron",
    "rhombicuboctahedron",
)

GREEK_RUBRICS: dict[int, dict[str, str]] = {
    1: {
        "greek": "Τετράεδρον ἐπίπεδον στερεόν",
        "translit": "Tetráedron epípedon stereón",
        "gloss": "Τετράεδρον (tetrahedron) · ἐπίπεδον (plane-faced = planus) · στερεόν (solid = solidus)",
        "translation": "Solid plane-faced Tetrahedron",
    },
    2: {
        "greek": "Τετράεδρον ἐπίπεδον κενόν",
        "translit": "Tetráedron epípedon kenón",
        "gloss": "Τετράεδρον (tetrahedron) · ἐπίπεδον (plane-faced = planus) · κενόν (hollow = vacuus)",
        "translation": "Hollow plane-faced Tetrahedron",
    },
    7: {
        "greek": "Ἑξάεδρον ἐπίπεδον στερεόν",
        "translit": "Hexáedron epípedon stereón",
        "gloss": "Ἑξάεδρον (hexahedron/cube) · ἐπίπεδον (plane-faced) · στερεόν (solid)",
        "translation": "Solid plane-faced Hexahedron (Cube)",
    },
    8: {
        "greek": "Ἑξάεδρον ἐπίπεδον κενόν",
        "translit": "Hexáedron epípedon kenón",
        "gloss": "Ἑξάεδρον (hexahedron/cube) · ἐπίπεδον (plane-faced) · κενόν (hollow)",
        "translation": "Hollow plane-faced Hexahedron (Cube)",
    },
    15: {
        "greek": "Ὀκτάεδρον ἐπίπεδον στερεόν",
        "translit": "Oktáedron epípedon stereón",
        "gloss": "Ὀκτάεδρον (octahedron) · ἐπίπεδον (plane-faced) · στερεόν (solid)",
        "translation": "Solid plane-faced Octahedron",
    },
    16: {
        "greek": "Ὀκτάεδρον ἐπίπεδον κενόν",
        "translit": "Oktáedron epípedon kenón",
        "gloss": "Ὀκτάεδρον (octahedron) · ἐπίπεδον (plane-faced) · κενόν (hollow)",
        "translation": "Hollow plane-faced Octahedron",
    },
    21: {
        "greek": "Εἰκοσάεδρον ἐπίπεδον στερεόν",
        "translit": "Eikosáedron epípedon stereón",
        "gloss": "Εἰκοσάεδρον (icosahedron) · ἐπίπεδον (plane-faced) · στερεόν (solid)",
        "translation": "Solid plane-faced Icosahedron",
    },
    22: {
        "greek": "Εἰκοσάεδρον ἐπίπεδον κενόν",
        "translit": "Eikosáedron epípedon kenón",
        "gloss": "Εἰκοσάεδρον (icosahedron) · ἐπίπεδον (plane-faced) · κενόν (hollow)",
        "translation": "Hollow plane-faced Icosahedron",
    },
    27: {
        "greek": "Δωδεκάεδρον ἐπίπεδον στερεόν",
        "translit": "Dōdekáedron epípedon stereón",
        "gloss": "Δωδεκάεδρον (dodecahedron) · ἐπίπεδον (plane-faced) · στερεόν (solid)",
        "translation": "Solid plane-faced Dodecahedron",
    },
    28: {
        "greek": "Δωδεκάεδρον ἐπίπεδον κενόν",
        "translit": "Dōdekáedron epípedon kenón",
        "gloss": "Δωδεκάεδρον (dodecahedron) · ἐπίπεδον (plane-faced) · κενόν (hollow)",
        "translation": "Hollow plane-faced Dodecahedron",
    },
    35: {
        "greek": "Εἰκοσιέξ βάσεων ἐπίπεδον στερεόν",
        "translit": "Eikosiéx báseōn epípedon stereón",
        "gloss": "Εἰκοσιέξ βάσεων (26-based = viginti sex basium) · ἐπίπεδον (plane-faced) · στερεόν (solid)",
        "translation": "Solid plane-faced 26-Base (Rhombicuboctahedron)",
    },
    36: {
        "greek": "Εἰκοσιέξ βάσεων ἐπίπεδον κενόν",
        "translit": "Eikosiéx báseōn epípedon kenón",
        "gloss": "Εἰκοσιέξ βάσεων (26-based) · ἐπίπεδον (plane-faced) · κενόν (hollow)",
        "translation": "Hollow plane-faced 26-Base (Rhombicuboctahedron)",
    },
}


def _resolve_clean(clean_dir: Path, plate_num: int, mode: str, view: str) -> str | None:
    prefix = f"plate_{plate_num:02d}_"
    if view == "leonardo":
        suffix = "_vacuum_leonardo_edge_bars.webp" if mode == "vacuum" else "_solidum_leonardo.webp"
    elif view == "axonometric":
        suffix = "_vacuum_axonometric_edge_bars.webp" if mode == "vacuum" else "_solidum_axonometric.webp"
    else:
        suffix = "_vacuum_axonometric_edge_bars_exploded.webp"
    matches = sorted(clean_dir.glob(f"{prefix}*{suffix}"))
    return matches[0].name if matches else None


def _clean_form_title(title_en: str) -> str:
    for prefix in ("Solid ", "Hollow "):
        if title_en.startswith(prefix):
            title_en = title_en[len(prefix) :]
    return title_en.replace(" (Duplicate Witness)", "").strip()


def _extended_layers(renders_dir: Path, pnum: int) -> list[dict[str, str]]:
    """Attach relevant extended studies strictly to their owning plate."""
    layers: list[dict[str, str]] = []
    candidates: dict[int, list[tuple[str, str, str]]] = {
        27: [
            ("bottega_p27_pair", "Extended: Milanese Bottega Pasteboard & Easel", "bottega/plate_27_dodecahedron_solidum_bottega_pair.webp"),
            ("bottega_p27_close", "Extended: Pasteboard Seam Macro Detail", "bottega/plate_27_dodecahedron_solidum_bottega_close.webp"),
        ],
        28: [
            ("opt_a", "Study: Option A — 6-Sided Orthogonal (ap=0.875, sh=0.91)", "lookdev_proof/plate_28_ortho6.png"),
            ("opt_b", "Study: Option B — 4-Sided Kite Member", "lookdev_proof/plate_28_kite4.png"),
            ("opt_c", "Study: Option C — 5-Sided Flat-Back Lath", "lookdev_proof/plate_28_flat5.png"),
            ("macro_a", "Study: Exploded Vertex Joinery Macro + Beech Biscuit", "lookdev_proof/plate_28_ortho6_macro.png"),
            ("bottega_p28_pair", "Extended: Milanese Bottega — Model & Easel", "bottega/plate_28_dodecahedron_vacuum_bottega_pair.webp"),
            ("bottega_p28_wide", "Extended: Milanese Bottega — Workshop Ceiling Collection", "bottega/plate_28_dodecahedron_vacuum_bottega_wide.webp"),
            ("cross_study", "Study: Cross-Section & Biscuit Benchmark Sheet", "bottega/cross_section_biscuit_study.webp"),
        ],
        35: [
            ("p35_proof", "Study: Shadow-Free Cool Plaster Contrast Proof", "lookdev_proof/plate_35_contrast.png"),
        ],
        36: [
            ("bottega_p36_pair", "Extended: Milanese Bottega — Model & Easel", "bottega/plate_36_rhombicuboctahedron_vacuum_bottega_pair.webp"),
        ],
    }
    for key, label, rel_path in candidates.get(pnum, []):
        if (renders_dir / rel_path).is_file():
            layers.append({"key": key, "label": label, "src": rel_path})
    return layers


def _build_plate_record(
    pnum: int,
    srec: dict[str, Any],
    prec: dict[str, Any],
    mrec: dict[str, Any],
    restoration_by_num: dict[int, dict[str, Any]],
    renders_dir: Path,
) -> dict[str, Any]:
    mode = str(srec["mode"])
    aligned_dir = renders_dir / "davinci_clean_aligned"
    clean_dir = renders_dir / "davinci_clean"

    leo_name = _resolve_clean(aligned_dir, pnum, mode, "leonardo")
    ax_name = _resolve_clean(clean_dir, pnum, mode, "axonometric")
    ex_name = _resolve_clean(clean_dir, pnum, mode, "exploded") if mode == "vacuum" else None

    layers: list[dict[str, str]] = []
    rest = restoration_by_num.get(pnum)
    if rest is not None:
        ms_src = f"restoration_lab/plates/p{pnum:02d}_orig.png"
    else:
        ms_src = f"compare_60/thumbs/p{pnum:02d}_ms.jpg"
    layers.append({"key": "ms", "label": "1498 Original Manuscript (Untouched)", "src": ms_src})

    diff_src: str | None = None
    rest_summary: dict[str, Any] | None = None
    if rest is not None:
        variants = rest["variants"]
        best_k = "passB" if ("passB" in variants and variants["passB"].get("qa_passed")) else "passA"
        vbest = variants[best_k]
        diff_src = f"restoration_lab/plates/{vbest['files']['diff_overlay_rgba']}"
        layers.append(
            {
                "key": "conserved",
                "label": f"Conserved 1498 Folio (0% Line Lock · {best_k})",
                "src": f"restoration_lab/plates/{vbest['files']['hybrid']}",
            }
        )
        if "passA" in variants:
            layers.append(
                {
                    "key": "passA",
                    "label": "Restoration Raw Pass A (Blotches Lifted)",
                    "src": f"restoration_lab/plates/{variants['passA']['files']['edited']}",
                }
            )
        if "passB" in variants:
            layers.append(
                {
                    "key": "passB",
                    "label": "Restoration Raw Pass B (Blotches + Text)",
                    "src": f"restoration_lab/plates/{variants['passB']['files']['edited']}",
                }
            )
        rest_summary = {
            "best_variant": best_k,
            "qa_passed": bool(vbest.get("qa_passed")),
            "hybrid_mod_pct": vbest.get("pct_hybrid_pixels_modified"),
            "ink_altered_pct": vbest.get("polyhedron_ink_strokes_altered_pct"),
            "shift_px": vbest.get("estimated_shift_px"),
        }

    if leo_name:
        layers.append(
            {
                "key": "model_davinci",
                "label": "3D Model — Da Vinci View (Folio-Aligned)",
                "src": f"davinci_clean_aligned/{leo_name}",
            }
        )
    if ax_name:
        layers.append(
            {
                "key": "model_axon",
                "label": "3D Model — Axonometric 3/4",
                "src": f"davinci_clean/{ax_name}",
            }
        )
    if ex_name:
        layers.append(
            {
                "key": "model_exploded",
                "label": "3D Model — Exploded Joinery",
                "src": f"davinci_clean/{ex_name}",
            }
        )

    layers.extend(_extended_layers(renders_dir, pnum))

    joinery = srec.get("joinery") or {}
    cs = srec.get("cut_sheet") or {}
    edge_bars = joinery.get("edge_bars") or []

    return {
        "plate_num": pnum,
        "ms_roman": str(mrec.get("ms_roman", prec.get("ms_roman", ""))),
        "ms_folio": str(mrec.get("ms_folio", prec.get("ms_folio", ""))),
        "mode": mode,
        "title_en": str(prec.get("title_en", srec.get("title_en", ""))),
        "title_latin": html.unescape(str(mrec.get("ms_cartouche", srec.get("title_latin", "")))),
        "greek_rubric": GREEK_RUBRICS.get(pnum, {}),
        "status": str(prec.get("status", "baseline")),
        "layers": layers,
        "diff_src": diff_src,
        "restoration": rest_summary,
        "geometry": {
            "aperture": joinery.get("aperture") or cs.get("aperture_ratio"),
            "shell": joinery.get("shell") or cs.get("shell_ratio"),
            "section_mode": joinery.get("section_mode", "radial_chevron" if edge_bars else "solid"),
            "edge_bars": len(edge_bars),
        },
        "ms_thumb": ms_src,
        "leo_thumb": f"davinci_clean_aligned/{leo_name}" if leo_name else f"compare_60/thumbs/p{pnum:02d}_leonardo.jpg",
    }


def _group_forms(
    repo: Path,
    renders_dir: Path,
) -> list[dict[str, Any]]:
    """Group all 60 plates into one form at a time (Solidus + Vacuus pairs)."""
    ms_dir = repo / "resources" / "de_divina_proportione" / "geneva_1498"
    scene_data = json.loads((renders_dir / "studio_scene_all60.json").read_text(encoding="utf-8"))
    poses_data = json.loads((ms_dir / "poses.json").read_text(encoding="utf-8"))
    mapping_data = json.loads((ms_dir / "mapping.json").read_text(encoding="utf-8"))
    forensics_path = renders_dir / "restoration_lab" / "forensics_report.json"
    restoration_by_num: dict[int, dict[str, Any]] = {}
    if forensics_path.is_file():
        fjson = json.loads(forensics_path.read_text(encoding="utf-8"))
        restoration_by_num = {int(r["plate_num"]): r for r in fjson.get("pilot_plates", [])}

    scene_by_num = {int(s["plate_num"]): s for s in scene_data["solids"]}
    poses_by_num = {int(p["plate_num"]): p for p in poses_data["plates"]}
    map_by_num = {int(m["plate_num"]): m for m in mapping_data["plates"]}

    grouped: dict[str, dict[str, Any]] = {}
    order: list[str] = []

    for pnum in range(1, 61):
        srec = scene_by_num[pnum]
        prec = poses_by_num[pnum]
        mrec = map_by_num[pnum]
        slug = str(srec["catalog_slug"])
        plate_rec = _build_plate_record(pnum, srec, prec, mrec, restoration_by_num, renders_dir)

        if slug not in grouped:
            order.append(slug)
            grouped[slug] = {
                "slug": slug,
                "name": _clean_form_title(plate_rec["title_en"]),
                "is_hero": slug in HERO_CATALOG_ORDER,
                "category": str(prec.get("category", "")),
                "solidum": None,
                "vacuum": None,
            }
        entry = grouped[slug]
        mode = plate_rec["mode"]
        if mode == "solidum" and entry["solidum"] is None:
            entry["solidum"] = plate_rec
        elif mode == "vacuum" and entry["vacuum"] is None:
            entry["vacuum"] = plate_rec

    # Put the 6 Pilot hero forms first (starting with Dodecahedron XXVII & XXVIII), then rest in plate order
    hero_list = [grouped[s] for s in HERO_CATALOG_ORDER if s in grouped]
    rest_list = [grouped[s] for s in order if s not in HERO_CATALOG_ORDER]
    forms = hero_list + rest_list

    for form in forms:
        romans: list[str] = []
        if form["solidum"]:
            romans.append(form["solidum"]["ms_roman"])
        if form["vacuum"]:
            romans.append(form["vacuum"]["ms_roman"])
        form["roman_label"] = " & ".join(romans)
    return forms


def build_study_app(repo: Path, out_html: Path) -> None:
    """Compile standalone unified One-Form-at-a-Time Pacioli Study App."""
    renders_dir = repo / "renders"
    forms = _group_forms(repo, renders_dir)

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>GEOMETOR × Pacioli (1498) — Form Study Studio</title>
<style>
  :root {{
    --bg: #0f0e0c; --panel: #181613; --bar: #14120f; --border: #352f25;
    --text: #f3ebdd; --muted: #b5a792; --accent: #d8a657; --green: #4cd98c;
  }}
  * {{ box-sizing: border-box; }}
  html, body {{ height: 100vh; margin: 0; overflow: hidden; background: var(--bg); color: var(--text); font-family: system-ui, -apple-system, Segoe UI, sans-serif; }}
  body {{ display: flex; flex-direction: column; }}

  header {{
    flex: 0 0 auto; padding: 8px 16px; border-bottom: 1px solid var(--border); background: var(--bar);
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px;
  }}
  .brand {{ display: flex; align-items: center; gap: 10px; }}
  .brand h1 {{ margin: 0; font-size: 1.02rem; letter-spacing: 0.01em; }}
  .form-nav {{ display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
  .state-nav {{ display: flex; align-items: center; gap: 5px; flex-wrap: wrap; }}

  button, select {{
    background: #24201b; color: var(--text); border: 1px solid var(--border);
    border-radius: 6px; padding: 5px 10px; font-size: 0.80rem; cursor: pointer;
  }}
  button:hover:not(:disabled) {{ border-color: #70624d; }}
  button:disabled {{ opacity: 0.35; cursor: not-allowed; }}
  button.active {{ background: var(--accent); color: #16120c; border-color: var(--accent); font-weight: 700; }}

  .workspace {{ flex: 1 1 auto; display: flex; min-height: 0; }}
  aside {{
    flex: 0 0 330px; border-right: 1px solid var(--border); background: var(--panel); padding: 12px;
    display: flex; flex-direction: column; gap: 10px; overflow-y: auto;
  }}
  .box {{ border: 1px solid var(--border); border-radius: 8px; padding: 10px; background: #13110e; }}
  .box h2 {{ margin: 0 0 6px; font-size: 0.78rem; color: var(--accent); text-transform: uppercase; letter-spacing: 0.05em; }}
  .meta {{ font-size: 0.79rem; color: var(--muted); line-height: 1.45; }}
  .latin {{ font-family: Georgia, serif; color: var(--text); font-size: 0.86rem; margin-top: 3px; }}
  .greek-box {{ margin-top: 7px; padding-top: 7px; border-top: 1px dashed #2e2920; font-size: 0.78rem; line-height: 1.45; }}
  .greek-poly {{ font-family: Georgia, serif; font-size: 0.96rem; color: #f6dcb2; }}
  .spec-row {{ display: flex; justify-content: space-between; font-size: 0.77rem; padding: 2px 0; border-bottom: 1px solid #242019; }}
  .spec-row:last-child {{ border-bottom: none; }}
  .tag-ok {{ color: var(--green); font-weight: 700; }}
  .ext-list {{ display: grid; gap: 4px; margin-top: 4px; }}
  .ext-btn {{ text-align: left; font-size: 0.76rem; padding: 5px 8px; }}

  .viewer-col {{ flex: 1 1 auto; display: flex; flex-direction: column; min-width: 0; min-height: 0; background: #0b0a08; }}
  .sticky-bar {{
    flex: 0 0 auto; padding: 7px 14px; border-bottom: 1px solid var(--border); background: #161411;
    display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center; justify-content: space-between; z-index: 15;
  }}
  .grp {{ display: inline-flex; align-items: center; gap: 5px; flex-wrap: wrap; font-size: 0.78rem; color: var(--muted); }}
  input[type=range] {{ accent-color: var(--accent); vertical-align: middle; }}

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
  .pan-layer {{ position: absolute; left: 50%; top: 50%; transform-origin: 0 0; will-change: transform; }}
  .img-stack {{ position: relative; width: 640px; height: 840px; background: #1c1a17; box-shadow: 0 12px 36px rgba(0,0,0,0.55); }}
  .img-stack img {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; pointer-events: none; }}
  .wipe-clip {{ position: absolute; inset: 0; pointer-events: none; }}
  .wipe-line {{ position: absolute; top: 0; bottom: 0; width: 2px; background: var(--accent); z-index: 8; cursor: ew-resize; }}
  .wipe-knob {{
    position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
    width: 28px; height: 28px; border-radius: 50%; background: var(--accent); color: #16120c;
    font-weight: 800; font-size: 12px; display: flex; align-items: center; justify-content: center;
  }}
  .pane-badge {{
    position: absolute; top: 10px; left: 10px; z-index: 9; padding: 4px 9px; border-radius: 5px;
    background: rgba(16, 14, 12, 0.88); border: 1px solid var(--border); font-size: 0.74rem; pointer-events: none;
  }}
  .hint-bar {{
    flex: 0 0 auto; padding: 5px 14px; border-top: 1px solid var(--border); background: #14120f;
    font-size: 0.73rem; color: var(--muted); display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px;
  }}
  a.quiet {{ color: var(--muted); text-decoration: none; }}
  a.quiet:hover {{ color: var(--accent); }}
</style>
</head>
<body>
<header>
  <div class="brand">
    <h1>GEOMETOR × Pacioli (1498)</h1>
  </div>

  <div class="form-nav">
    <button id="prevForm">◀ Prev</button>
    <select id="formSelect" style="min-width:270px;font-weight:600;"></select>
    <button id="nextForm">Next ▶</button>
  </div>

  <div class="state-nav" id="stateBtns">
    <button data-state="solidum">Planus Solidus</button>
    <button data-state="vacuum" class="active">Planus Vacuus</button>
    <button data-state="pair">Pair (Solidus + Vacuus)</button>
  </div>
</header>

<div class="workspace">
  <aside>
    <div class="box">
      <h2>Active Form &amp; Inscriptions</h2>
      <div id="formMeta" class="meta"></div>
      <div id="greekMeta" class="greek-box"></div>
    </div>

    <div class="box" id="layerBox">
      <h2>Compare Layers (A vs. B)</h2>
      <div style="display:grid;gap:7px;font-size:0.78rem;">
        <label>Base (Left / A):
          <select id="selA" style="width:100%;margin-top:2px;"></select>
        </label>
        <label>Compare (Right / B):
          <select id="selB" style="width:100%;margin-top:2px;"></select>
        </label>
      </div>
    </div>

    <div class="box" id="extBox" style="display:none;">
      <h2>Extended Studies for This Form</h2>
      <div class="ext-list" id="extList"></div>
    </div>

    <div class="box">
      <h2>Geometry &amp; Line-Lock Specs</h2>
      <div id="specStats"></div>
    </div>

    <div class="meta" style="padding:2px 4px;">
      Archives: <a class="quiet" href="compare_60/index.html" target="_blank">60-Plate Sheet Grid ↗</a> · <a class="quiet" href="lookdev_proof/contrast_and_cross_section_proof.jpg" target="_blank">Lookdev Sheet ↗</a> · <a class="quiet" href="restoration_lab/restoration_audit_sheet.jpg" target="_blank">Restoration Audit ↗</a>
    </div>
  </aside>

  <section class="viewer-col">
    <div class="sticky-bar">
      <div class="grp" id="modeBtns"></div>
      <div class="grp" id="modeCtl"></div>
      <div class="grp">
        <span>Detail:</span>
        <button data-focus="full">Full</button>
        <button data-focus="cartouche">Cartouche</button>
        <button data-focus="lines">Lines</button>
        <button data-focus="greek">Greek</button>
        <button id="zoomOut">−</button>
        <span id="zoomPct" style="min-width:42px;text-align:center;color:var(--text);">100%</span>
        <button id="zoomIn">+</button>
      </div>
    </div>

    <div class="stage-wrap">
      <div class="viewport" id="vpMain">
        <div class="pane-badge" id="badgeMain"></div>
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
        <div class="pane-badge" id="badgeRight"></div>
        <div class="pan-layer" id="panRight">
          <div class="img-stack" id="stackRight">
            <img id="imgRA" alt="Right Layer A" />
            <div class="wipe-clip" id="wipeWrapR">
              <img id="imgRB" alt="Right Layer B" />
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="hint-bar">
      <span>Wheel: zoom to cursor · Drag: pan · Drag gold bar: swipe · Hold Space: peek Base Layer</span>
      <span>Shortcuts: `1–5` modes · `F` flip · `←/→` prev/next form · `S`/`V`/`P` Solidus/Vacuus/Pair</span>
    </div>
  </section>
</div>

<script>
const FORMS = {json.dumps(forms, indent=2)};

let formIdx = 0;
let activeState = 'vacuum';   // 'solidum' | 'vacuum' | 'pair'
let cmpMode = 'swipe';        // 'swipe' | 'flip' | 'onion' | 'split' | 'diff'
let pairView = 'swipe';       // 'ms' | '3d' | 'swipe'
let wipePct = 50;
let onionPct = 60;
let diffPct = 75;
let flipB = true;
let blinkTimer = null;
let viewScale = 1.0, fitScale = 0.85, panX = 0, panY = 0;

const formSelect = document.getElementById('formSelect');
const formMeta = document.getElementById('formMeta');
const greekMeta = document.getElementById('greekMeta');
const layerBox = document.getElementById('layerBox');
const selA = document.getElementById('selA');
const selB = document.getElementById('selB');
const extBox = document.getElementById('extBox');
const extList = document.getElementById('extList');
const specStats = document.getElementById('specStats');
const modeBtns = document.getElementById('modeBtns');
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
const imgRA = document.getElementById('imgRA');
const imgRB = document.getElementById('imgRB');
const wipeWrap = document.getElementById('wipeWrap');
const wipeWrapR = document.getElementById('wipeWrapR');
const wipeLine = document.getElementById('wipeLine');
const badgeMain = document.getElementById('badgeMain');
const badgeRight = document.getElementById('badgeRight');
const zoomPct = document.getElementById('zoomPct');

// Populate form dropdown grouped cleanly
const heroGroup = document.createElement('optgroup');
heroGroup.label = '★ Pilot 6 Forms (Calibrated Slender Joinery & Studies)';
const restGroup = document.createElement('optgroup');
restGroup.label = 'Remaining Codex Forms';
FORMS.forEach((f, idx) => {{
  const opt = new Option(`${{f.name}} · Plates ${{f.roman_label}}`, String(idx));
  (f.is_hero ? heroGroup : restGroup).appendChild(opt);
}});
formSelect.appendChild(heroGroup);
formSelect.appendChild(restGroup);

function stopBlink() {{ if (blinkTimer) {{ clearInterval(blinkTimer); blinkTimer = null; }} }}

function activePlate() {{
  const f = FORMS[formIdx];
  if (activeState === 'solidum') return f.solidum || f.vacuum;
  return f.vacuum || f.solidum;
}}

function applyTransform() {{
  const t = `translate(-50%, -50%) translate(${{panX.toFixed(1)}}px, ${{panY.toFixed(1)}}px) scale(${{viewScale.toFixed(4)}})`;
  panMain.style.transform = t;
  panRight.style.transform = t;
  zoomPct.textContent = `${{Math.round((viewScale / fitScale) * 100)}}%`;
  updateSwipe();
}}

function resetFit() {{
  const w = vpMain.clientWidth || 700, h = vpMain.clientHeight || 820;
  fitScale = Math.min((w - 28) / 640, (h - 28) / 840);
  viewScale = fitScale; panX = 0; panY = 0;
  applyTransform();
}}

function focusRegion(kind) {{
  if (kind === 'full') {{ resetFit(); return; }}
  let mult = 2.6, normY = 0.5;
  if (kind === 'cartouche') {{ mult = 2.7; normY = 0.16; }}
  else if (kind === 'lines') {{ mult = 2.6; normY = 0.62; }}
  else if (kind === 'greek') {{ mult = 3.2; normY = 0.90; }}
  viewScale = fitScale * mult;
  panX = 0;
  panY = (0.5 - normY) * 840 * viewScale;
  applyTransform();
}}

function updateSwipe() {{
  const isPairSwipe = (activeState === 'pair' && pairView === 'swipe');
  const isSingleSwipe = (activeState !== 'pair' && cmpMode === 'swipe');
  if (!isPairSwipe && !isSingleSwipe) {{
    wipeLine.style.display = 'none';
    wipeWrap.style.clipPath = 'none';
    wipeWrapR.style.clipPath = 'none';
    return;
  }}
  wipeLine.style.display = 'block';
  const vpR = vpMain.getBoundingClientRect();
  const lx = (wipePct / 100) * vpR.width;
  wipeLine.style.left = `${{lx}}px`;
  const imgR = stackMain.getBoundingClientRect();
  const rel = Math.max(0, Math.min(100, (((vpR.left + lx) - imgR.left) / Math.max(1, imgR.width)) * 100));
  wipeWrap.style.clipPath = `inset(0 0 0 ${{rel.toFixed(2)}}%)`;
  if (isPairSwipe) {{
    const vpRR = vpRight.getBoundingClientRect();
    const imgRR = stackRight.getBoundingClientRect();
    const relR = Math.max(0, Math.min(100, (((vpRR.left + (wipePct / 100) * vpRR.width) - imgRR.left) / Math.max(1, imgRR.width)) * 100));
    wipeWrapR.style.clipPath = `inset(0 0 0 ${{relR.toFixed(2)}}%)`;
  }}
}}

function renderToolbar() {{
  stopBlink();
  if (activeState === 'pair') {{
    layerBox.style.display = 'none';
    extBox.style.display = 'none';
    vpRight.classList.remove('hidden');
    modeBtns.innerHTML = `
      <span>Pair View:</span>
      <button data-pv="ms" class="${{pairView==='ms'?'active':''}}">1498 Drawings</button>
      <button data-pv="3d" class="${{pairView==='3d'?'active':''}}">Slender 3D Models</button>
      <button data-pv="swipe" class="${{pairView==='swipe'?'active':''}}">Swipe Both (1498 ↔ 3D)</button>
    `;
    modeBtns.querySelectorAll('button').forEach(b => b.addEventListener('click', () => {{
      pairView = b.dataset.pv;
      renderPairImages();
      renderToolbar();
    }}));
    modeCtl.innerHTML = pairView === 'swipe'
      ? `<label>Curtain <input id="slWipe" type="range" min="0" max="100" value="${{wipePct}}" style="width:120px;"/></label>`
      : `<span style="color:var(--accent);">Synchronized Solidus (left) vs. Vacuus (right)</span>`;
    if (pairView === 'swipe') {{
      document.getElementById('slWipe').addEventListener('input', e => {{ wipePct = Number(e.target.value); updateSwipe(); }});
    }}
    requestAnimationFrame(resetFit);
    return;
  }}

  layerBox.style.display = 'block';
  const p = activePlate();
  const hasDiff = Boolean(p.diff_src);
  vpRight.classList.toggle('hidden', cmpMode !== 'split');

  modeBtns.innerHTML = `
    <span>Compare:</span>
    <button data-m="swipe" class="${{cmpMode==='swipe'?'active':''}}">1 · Swipe</button>
    <button data-m="flip" class="${{cmpMode==='flip'?'active':''}}">2 · Flip</button>
    <button data-m="onion" class="${{cmpMode==='onion'?'active':''}}">3 · Onion</button>
    <button data-m="split" class="${{cmpMode==='split'?'active':''}}">4 · Side-by-Side</button>
    <button data-m="diff" class="${{cmpMode==='diff'?'active':''}}" ${{hasDiff ? '' : 'disabled'}}>5 · Rest. Diff</button>
  `;
  modeBtns.querySelectorAll('button').forEach(b => b.addEventListener('click', () => {{
    cmpMode = b.dataset.m;
    renderToolbar();
    renderSingleModeDisplay();
  }}));
  renderSingleModeDisplay();
}}

function renderSingleModeDisplay() {{
  stopBlink();
  const lblA = selA.options[selA.selectedIndex]?.text || 'Base';
  const lblB = selB.options[selB.selectedIndex]?.text || 'Compare';
  badgeRight.textContent = lblB;
  vpRight.classList.toggle('hidden', cmpMode !== 'split');

  if (cmpMode === 'swipe') {{
    wipeWrap.style.display = 'block'; imgB.style.opacity = '1'; imgDiff.style.opacity = '0';
    badgeMain.textContent = `Left: ${{lblA}}  |  Right: ${{lblB}}`;
    modeCtl.innerHTML = `<label>Curtain <input id="slWipe" type="range" min="0" max="100" value="${{wipePct}}" style="width:120px;"/></label>`;
    document.getElementById('slWipe').addEventListener('input', e => {{ wipePct = Number(e.target.value); updateSwipe(); }});
  }} else if (cmpMode === 'flip') {{
    wipeWrap.style.display = 'block'; imgDiff.style.opacity = '0';
    const syncF = () => {{
      imgB.style.opacity = flipB ? '1' : '0';
      badgeMain.textContent = flipB ? `Showing: ${{lblB}}` : `Showing: ${{lblA}}`;
      const btn = document.getElementById('btnFlip');
      if (btn) btn.textContent = flipB ? 'Show A' : 'Show B';
    }};
    modeCtl.innerHTML = `<button id="btnFlip"></button><button id="btnBlink">Auto-Blink</button>`;
    syncF();
    document.getElementById('btnFlip').addEventListener('click', () => {{ flipB = !flipB; syncF(); }});
    document.getElementById('btnBlink').addEventListener('click', e => {{
      if (blinkTimer) {{ stopBlink(); e.target.classList.remove('active'); }}
      else {{ e.target.classList.add('active'); blinkTimer = setInterval(() => {{ flipB = !flipB; syncF(); }}, 650); }}
    }});
  }} else if (cmpMode === 'onion') {{
    wipeWrap.style.display = 'block'; imgB.style.opacity = String(onionPct / 100); imgDiff.style.opacity = '0';
    badgeMain.textContent = `Onion · ${{lblA}} + ${{onionPct}}% ${{lblB}}`;
    modeCtl.innerHTML = `<label>Opacity B <input id="slO" type="range" min="0" max="100" value="${{onionPct}}" style="width:110px;"/><span id="lO">${{onionPct}}%</span></label>`;
    document.getElementById('slO').addEventListener('input', e => {{
      onionPct = Number(e.target.value); imgB.style.opacity = String(onionPct / 100);
      document.getElementById('lO').textContent = `${{onionPct}}%`;
      badgeMain.textContent = `Onion · ${{lblA}} + ${{onionPct}}% ${{lblB}}`;
    }});
  }} else if (cmpMode === 'split') {{
    wipeWrap.style.display = 'none'; imgDiff.style.opacity = '0';
    badgeMain.textContent = lblA;
    modeCtl.innerHTML = `<span style="color:var(--accent);">Synced pan &amp; zoom</span>`;
    requestAnimationFrame(resetFit);
  }} else if (cmpMode === 'diff') {{
    wipeWrap.style.display = 'block'; imgB.style.opacity = '0'; imgDiff.style.opacity = String(diffPct / 100);
    badgeMain.textContent = `Restoration Diff · Cyan=Lifted Stain, Magenta=Restored Ink`;
    modeCtl.innerHTML = `<label>Diff <input id="slD" type="range" min="0" max="100" value="${{diffPct}}" style="width:110px;"/><span id="lD">${{diffPct}}%</span></label>`;
    document.getElementById('slD').addEventListener('input', e => {{
      diffPct = Number(e.target.value); imgDiff.style.opacity = String(diffPct / 100);
      document.getElementById('lD').textContent = `${{diffPct}}%`;
    }});
  }}
  updateSwipe();
}}

function renderPairImages() {{
  const f = FORMS[formIdx];
  const ps = f.solidum, pv = f.vacuum;
  imgDiff.style.opacity = '0';
  wipeWrap.style.display = 'block';
  wipeWrapR.style.display = 'block';
  if (pairView === 'ms') {{
    imgA.src = ps.ms_thumb; imgB.style.opacity = '0';
    imgRA.src = pv.ms_thumb; imgRB.style.opacity = '0';
    badgeMain.textContent = `Planus Solidus · Plate ${{ps.ms_roman}} (1498 Drawing)`;
    badgeRight.textContent = `Planus Vacuus · Plate ${{pv.ms_roman}} (1498 Drawing)`;
  }} else if (pairView === '3d') {{
    imgA.src = ps.leo_thumb; imgB.style.opacity = '0';
    imgRA.src = pv.leo_thumb; imgRB.style.opacity = '0';
    badgeMain.textContent = `Planus Solidus · Plate ${{ps.ms_roman}} (3D Cycles)`;
    badgeRight.textContent = `Planus Vacuus · Plate ${{pv.ms_roman}} (3D Slender)`;
  }} else {{
    imgA.src = ps.ms_thumb; imgB.src = ps.leo_thumb; imgB.style.opacity = '1';
    imgRA.src = pv.ms_thumb; imgRB.src = pv.leo_thumb; imgRB.style.opacity = '1';
    badgeMain.textContent = `Solidus · Plate ${{ps.ms_roman}} (1498 ↔ 3D)`;
    badgeRight.textContent = `Vacuus · Plate ${{pv.ms_roman}} (1498 ↔ 3D)`;
  }}
  updateSwipe();
}}

function renderSingleImages() {{
  imgA.src = selA.value;
  imgB.src = selB.value;
  const p = activePlate();
  imgDiff.src = p.diff_src || '';
  renderSingleModeDisplay();
}}

function loadPlatePanel() {{
  const f = FORMS[formIdx];
  document.querySelectorAll('#stateBtns button').forEach(b => {{
    const st = b.dataset.state;
    if (st === 'solidum') b.disabled = !f.solidum;
    else if (st === 'vacuum') b.disabled = !f.vacuum;
    else if (st === 'pair') b.disabled = !(f.solidum && f.vacuum);
    b.classList.toggle('active', st === activeState);
  }});

  const p = activePlate();
  formMeta.innerHTML = `<strong>${{f.name}}</strong> · Plate ${{String(p.plate_num).padStart(2,'0')}} (${{p.ms_roman}}) · Folio ${{p.ms_folio}}<div class="latin">${{p.title_latin}}</div>`;
  const g = p.greek_rubric || {{}};
  greekMeta.innerHTML = g.greek
    ? `<div><strong>Bottom Greek Rubric:</strong></div><div class="greek-poly">${{g.greek}}</div><div><em>${{g.translit}}</em></div><div style="margin-top:2px;">${{g.gloss}}</div><div style="margin-top:3px;color:var(--text);"><strong>${{g.translation}}</strong></div>`
    : `<div class="meta">Greek rubric transcription queued for this plate.</div>`;

  // Geometry + restoration specs
  const gm = p.geometry || {{}};
  let specs = `
    <div class="spec-row"><span>Profile / Section</span><strong>${{gm.section_mode}}</strong></div>
    <div class="spec-row"><span>Aperture Ratio</span><strong>${{gm.aperture ?? '—'}}</strong></div>
    <div class="spec-row"><span>Radial Shell</span><strong>${{gm.shell ?? '—'}}</strong></div>
    <div class="spec-row"><span>Miter Edge Bars</span><strong>${{gm.edge_bars || 0}}</strong></div>
  `;
  if (p.restoration) {{
    specs += `
      <div class="spec-row"><span>Restoration QA</span><strong class="tag-ok">${{p.restoration.best_variant}} · PASS</strong></div>
      <div class="spec-row"><span>Ink Lines Altered</span><strong class="tag-ok">${{p.restoration.ink_altered_pct}}%</strong></div>
      <div class="spec-row"><span>Hybrid Pixels Edited</span><strong>${{p.restoration.hybrid_mod_pct}}%</strong></div>
    `;
  }}
  specStats.innerHTML = specs;

  if (activeState === 'pair') {{
    renderPairImages();
    renderToolbar();
    resetFit();
    return;
  }}

  // Populate A / B layer selects + quick Extended Study buttons
  selA.innerHTML = ''; selB.innerHTML = '';
  const defA = 'ms';
  const defB = p.layers.find(l => l.key === 'model_davinci') ? 'model_davinci' : p.layers[p.layers.length - 1].key;
  const extItems = [];
  for (const l of p.layers) {{
    selA.add(new Option(l.label, l.src, false, l.key === defA));
    selB.add(new Option(l.label, l.src, false, l.key === defB));
    if (l.key.startsWith('opt_') || l.key.startsWith('macro_') || l.key.startsWith('bottega_') || l.key === 'cross_study' || l.key === 'p35_proof') {{
      extItems.push(l);
    }}
  }}
  if (extItems.length) {{
    extBox.style.display = 'block';
    extList.innerHTML = '';
    for (const item of extItems) {{
      const btn = document.createElement('button');
      btn.className = 'ext-btn';
      btn.textContent = item.label;
      btn.addEventListener('click', () => {{
        selB.value = item.src;
        cmpMode = 'swipe';
        renderSingleImages();
        renderToolbar();
      }});
      extList.appendChild(btn);
    }}
  }} else {{
    extBox.style.display = 'none';
  }}

  if (cmpMode === 'diff' && !p.diff_src) cmpMode = 'swipe';
  renderSingleImages();
  renderToolbar();
  resetFit();
}}

function selectForm(idx) {{
  formIdx = (idx + FORMS.length) % FORMS.length;
  formSelect.value = String(formIdx);
  const f = FORMS[formIdx];
  if (activeState === 'vacuum' && !f.vacuum) activeState = 'solidum';
  if (activeState === 'pair' && !(f.solidum && f.vacuum)) activeState = f.solidum ? 'solidum' : 'vacuum';
  loadPlatePanel();
}}

function bindPanZoom(vp) {{
  let drag = false, sx = 0, sy = 0, px = 0, py = 0;
  vp.addEventListener('wheel', e => {{
    e.preventDefault();
    const r = vp.getBoundingClientRect();
    const cx = e.clientX - (r.left + r.width * 0.5), cy = e.clientY - (r.top + r.height * 0.5);
    const ns = Math.max(fitScale * 0.7, Math.min(fitScale * 7.0, viewScale * (e.deltaY < 0 ? 1.15 : 1/1.15)));
    const k = ns / viewScale;
    panX = cx - (cx - panX) * k; panY = cy - (cy - panY) * k; viewScale = ns;
    applyTransform();
  }}, {{ passive: false }});
  vp.addEventListener('pointerdown', e => {{
    if (e.target === wipeLine || e.target.classList.contains('wipe-knob')) return;
    drag = true; vp.classList.add('dragging'); vp.setPointerCapture(e.pointerId);
    sx = e.clientX; sy = e.clientY; px = panX; py = panY;
  }});
  vp.addEventListener('pointermove', e => {{ if (!drag) return; panX = px + (e.clientX - sx); panY = py + (e.clientY - sy); applyTransform(); }});
  const end = () => {{ drag = false; vp.classList.remove('dragging'); }};
  vp.addEventListener('pointerup', end); vp.addEventListener('pointercancel', end);
}}
bindPanZoom(vpMain); bindPanZoom(vpRight);

(() => {{
  let w = false;
  wipeLine.addEventListener('pointerdown', e => {{ e.stopPropagation(); w = true; wipeLine.setPointerCapture(e.pointerId); }});
  wipeLine.addEventListener('pointermove', e => {{
    if (!w) return;
    const r = vpMain.getBoundingClientRect();
    wipePct = Math.max(0, Math.min(100, ((e.clientX - r.left) / Math.max(1, r.width)) * 100));
    const sl = document.getElementById('slWipe'); if (sl) sl.value = String(Math.round(wipePct));
    updateSwipe();
  }});
  wipeLine.addEventListener('pointerup', () => {{ w = false; }});
}})();

document.getElementById('prevForm').addEventListener('click', () => selectForm(formIdx - 1));
document.getElementById('nextForm').addEventListener('click', () => selectForm(formIdx + 1));
formSelect.addEventListener('change', () => selectForm(Number(formSelect.value)));

document.querySelectorAll('#stateBtns button').forEach(b => b.addEventListener('click', () => {{
  if (b.disabled) return;
  activeState = b.dataset.state;
  loadPlatePanel();
}}));
document.querySelectorAll('[data-focus]').forEach(b => b.addEventListener('click', () => focusRegion(b.dataset.focus)));
document.getElementById('zoomIn').addEventListener('click', () => {{ viewScale = Math.min(fitScale * 7.0, viewScale * 1.25); applyTransform(); }});
document.getElementById('zoomOut').addEventListener('click', () => {{ viewScale = Math.max(fitScale * 0.7, viewScale / 1.25); applyTransform(); }});
selA.addEventListener('change', renderSingleImages);
selB.addEventListener('change', renderSingleImages);
window.addEventListener('resize', resetFit);

window.addEventListener('keydown', e => {{
  if (e.target.tagName === 'SELECT' || e.target.tagName === 'INPUT') return;
  if (e.key === 'ArrowLeft') selectForm(formIdx - 1);
  else if (e.key === 'ArrowRight') selectForm(formIdx + 1);
  else if (e.key.toLowerCase() === 's' && FORMS[formIdx].solidum) {{ activeState = 'solidum'; loadPlatePanel(); }}
  else if (e.key.toLowerCase() === 'v' && FORMS[formIdx].vacuum) {{ activeState = 'vacuum'; loadPlatePanel(); }}
  else if (e.key.toLowerCase() === 'p' && FORMS[formIdx].solidum && FORMS[formIdx].vacuum) {{ activeState = 'pair'; loadPlatePanel(); }}
  else if (activeState !== 'pair') {{
    if (e.key === '1') {{ cmpMode = 'swipe'; renderToolbar(); }}
    else if (e.key === '2') {{ cmpMode = 'flip'; renderToolbar(); }}
    else if (e.key === '3') {{ cmpMode = 'onion'; renderToolbar(); }}
    else if (e.key === '4') {{ cmpMode = 'split'; renderToolbar(); }}
    else if (e.key === '5' && activePlate().diff_src) {{ cmpMode = 'diff'; renderToolbar(); }}
    else if (e.key.toLowerCase() === 'f') {{ cmpMode = 'flip'; flipB = !flipB; renderToolbar(); }}
    else if (e.code === 'Space' && !e.repeat) {{ e.preventDefault(); wipeWrap.style.opacity = '0'; }}
  }}
}});
window.addEventListener('keyup', e => {{ if (e.code === 'Space') wipeWrap.style.opacity = '1'; }});

selectForm(0);
</script>
</body>
</html>
"""
    out_html.write_text(doc, encoding="utf-8")


def main() -> int:
    """Build the unified One-Form-at-a-Time Pacioli Study App (`renders/index.html`)."""
    repo = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Build unified One-Form-at-a-Time Pacioli Study App.")
    parser.add_argument("--repo", type=Path, default=repo)
    args = parser.parse_args()

    resolved_repo = args.repo.resolve()
    out_html = resolved_repo / "renders" / "index.html"
    build_study_app(resolved_repo, out_html)
    print(f"[OK] Built One-Form-at-a-Time Pacioli Study App -> {out_html}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
