"""Build and render contrast + slender member cross-section lookdev proofs (Plates 35 & 28).

Modes:
  --build-scenes  Run locally inside SymPy/geometor Python to build `proof_scenes.json`.
  --render        Run inside `blender-5.2` on Colab GPU to render the 5 Cycles OptiX proofs.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

_REPO = Path(__file__).resolve().parents[1]
_SCRIPTS = Path(__file__).resolve().parent


def build_proof_scenes(out_json: Path) -> None:
    """Compile Plate 35 contrast + Plate 28 slender cross-section test scenes into JSON."""
    if str(_REPO / "src") not in sys.path:
        sys.path.insert(0, str(_REPO / "src"))

    import numpy as np

    from geometor.pacioli.craft_studio import (
        _build_vertex_biscuits,
        _suspension_geometry,
        build_plumb_solid,
        decompose_edge_bars,
    )
    from geometor.pacioli.polyhedra_3d import _plate_specs

    all60 = json.loads((_REPO / "renders" / "studio_scene_all60.json").read_text(encoding="utf-8"))
    by_num = {int(s["plate_num"]): s for s in all60["solids"]}

    specs = {s.plate_num: s for s in _plate_specs()}
    raw27, plumb27 = build_plumb_solid(specs[27])

    ap_slender = 0.875
    sh_slender = 0.91
    biscuits = _build_vertex_biscuits(raw27, aperture_float=ap_slender, shell_float=sh_slender)
    susp = _suspension_geometry(
        raw27,
        plumb27,
        mode="vacuum",
        shell_float=sh_slender,
    )

    p35 = dict(by_num[35])
    p35["proof_key"] = "plate_35_contrast"
    p35["explode"] = 0.0
    p35["width"] = 1440
    p35["height"] = 1800
    p35["samples"] = 96

    items: list[dict[str, Any]] = [p35]

    for suffix, sec_mode in (
        ("ortho6", "orthogonal_chevron"),
        ("kite4", "kite_4sided"),
        ("flat5", "flat_back_5sided"),
    ):
        rec = json.loads(json.dumps(by_num[28]))
        rec["proof_key"] = f"plate_28_{suffix}"
        rec["section_mode"] = sec_mode
        rec["aperture"] = ap_slender
        rec["shell"] = sh_slender
        rec["joinery"] = {
            **rec.get("joinery", {}),
            "aperture": ap_slender,
            "shell": sh_slender,
            "edge_bars": decompose_edge_bars(
                raw27,
                aperture_float=ap_slender,
                shell_float=sh_slender,
                section_mode=sec_mode,
            ),
            "vertex_biscuits": biscuits,
        }
        rec["suspension"] = susp
        rec["explode"] = 0.0
        rec["width"] = 1440
        rec["height"] = 1800
        rec["samples"] = 96
        items.append(rec)

    # Exploded cross-section vertex macro on slender 6-sided orthogonal chevron
    macro = json.loads(json.dumps(items[1]))
    macro["proof_key"] = "plate_28_ortho6_macro"
    macro["explode"] = 0.055
    macro["width"] = 1440
    macro["height"] = 1440
    macro["samples"] = 96
    pts = np.array([[float(v.x.evalf()), float(v.y.evalf()), float(v.z.evalf())] for v in raw27.vertices], dtype=float)
    leo_pos = np.array(macro["presets"]["leonardo_1498"]["position"], dtype=float)
    v_dir = leo_pos / max(float(np.linalg.norm(leo_pos)), 1e-12)
    hero_v = pts[int(np.argmax(pts @ v_dir))]
    world_up = np.array([0.0, 0.0, 1.0])
    right = np.cross(-v_dir, world_up)
    right /= max(float(np.linalg.norm(right)), 1e-12)
    up = np.cross(right, -v_dir)
    cam_pos = (hero_v * 0.95 + v_dir * 1.15 + right * 0.22 + up * 0.14).tolist()
    tgt_pos = (hero_v * 0.95).tolist()
    macro["presets"]["leonardo_1498"] = {
        "label": "Cross-Section Joinery Macro",
        "ortho": False,
        "position": [round(float(x), 5) for x in cam_pos],
        "target": [round(float(x), 5) for x in tgt_pos],
        "up": [0.0, 0.0, 1.0],
        "fov_deg": 24.0,
    }
    macro["leonardo_camera"] = {
        **macro.get("leonardo_camera", {}),
        "shift_x": 0.0,
        "shift_y": 0.0,
    }
    items.append(macro)

    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps({"items": items}, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Built {len(items)} lookdev proof scenes -> {out_json}")


def render_proofs_blender(scenes_json: Path, out_dir: Path, *, device: str) -> None:
    """Render all items in `proof_scenes.json` inside Blender Cycles."""
    if str(_SCRIPTS) not in sys.path:
        sys.path.insert(0, str(_SCRIPTS))

    import bmesh
    import bpy
    from mathutils import Vector
    from pacioli_components import build_bottega_materials, build_polyhedron_component
    from render_davinci_clean import (
        _configure_cycles_render,
        _create_clean_plaster_material,
        _setup_camera_and_backwall_lighting,
    )

    payload = json.loads(scenes_json.read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)

    for rec in payload["items"]:
        key = str(rec["proof_key"])
        out_png = out_dir / f"{key}.png"
        t0 = time.monotonic()

        bpy.ops.wm.read_factory_settings(use_empty=True)
        cm = bpy.context.scene.view_settings
        cm.view_transform = "AgX"
        try:
            cm.look = "AgX - Medium High Contrast"
        except Exception:
            cm.look = "None"
        cm.exposure = 0.0

        _configure_cycles_render(
            bpy,
            samples=int(rec["samples"]),
            max_bounces=10,
            device=device,
            adaptive_threshold=0.015,
        )

        mats = build_bottega_materials(bpy, wood_variants=8)
        plaster_mat = _create_clean_plaster_material(bpy)
        explode = float(rec.get("explode", 0.0))
        width = int(rec["width"])
        height = int(rec["height"])

        cam_obj, _ = _setup_camera_and_backwall_lighting(
            bpy,
            rec,
            "leonardo",
            plaster_mat,
            explode=explode,
            width=width,
            height=height,
        )

        is_vac = str(rec.get("mode", "")) == "vacuum"
        preset = rec["presets"]["leonardo_1498"]
        fov_rad = math.radians(float(preset["fov_deg"]))
        c_dist = (Vector(preset["target"]) - Vector(preset["position"])).length
        top_z = max(2.2, c_dist * math.tan(fov_rad * 0.5) * 1.15)

        build_polyhedron_component(
            bpy,
            bmesh,
            rec,
            mats,
            joinery_mode="edge_bars" if is_vac else "solid",
            explode=explode,
            scale_m=1.0,
            location=(0.0, 0.0, 0.0),
            yaw_deg=0.0,
            sway_rad=(0.0, 0.0),
            cord_top_z_world=top_z,
            detail_level="hero",
            solid_material="pasteboard",
            name_prefix="Proof_",
        )

        # Ensure camera aims accurately for macro too
        if "macro" in key:
            _ = cam_obj

        bpy.context.scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        print(f"[PROOF_RENDERED] {out_png.name} -> {time.monotonic() - t0:.2f}s", flush=True)


def main() -> int:
    """Entry point supporting both local scene building and Blender GPU rendering."""
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = argv[1:]

    parser = argparse.ArgumentParser(description="Build/render lookdev & cross-section proofs.")
    parser.add_argument("--build-scenes", action="store_true")
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--scenes", type=Path, default=_REPO / "renders" / "lookdev_proof" / "proof_scenes.json")
    parser.add_argument("--out-dir", type=Path, default=_REPO / "renders" / "lookdev_proof")
    parser.add_argument("--device", default="optix")
    args = parser.parse_args(argv)

    if args.build_scenes:
        build_proof_scenes(args.scenes.resolve())
    if args.render:
        render_proofs_blender(args.scenes.resolve(), args.out_dir.resolve(), device=args.device)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
