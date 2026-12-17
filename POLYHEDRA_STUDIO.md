# Polyhedra 3D Modeling, Woodworking Joinery & Studio Rendering Playbook

This document captures the end-to-end architecture, conventions, commands, and continuation roadmap for modeling, verifying, CAD-exporting, and rendering Leonardo da Vinci & Fra Luca Pacioli's 60 physical polyhedra (*De Divina Proportione*, *Ms. l.e. 210* 1498 & Paganini 1509) inside `geometor/pacioli`.

---

## 1. Archival Grounding & Physical Scale

- **Historical Craftsman:** Primary textual witness names **Fra Luca Pacioli** as the hand-craftsman (*de mie proprie mani* — *Compendio Cap. LXX*, fol. `0059` & *Architectura Cap. VI*, fol. `0072`) who built three 60-model presentation sets (*forme materiali*) for Ludovico Sforza, Galeazzo Sanseverino, and Piero Soderini out of wooden laths and pasteboard (*vil materia*), suspended by a cord (*pendenti nel suo cordiglio*) with a bilingual label fixed between two black amber (jet) beads (*fra doi ambre negre*).
- **Workshop Tabletop Scale:** All symbolic cut sheets, WebGL studio scenes, and IngeTrazo CAD assemblies normalize to **Ø 200 mm circumsphere diameter** (`WORKSHOP_CIRCUMDIAMETER_MM = 200`, `WORKSHOP_CIRCUMRADIUS_MM = 100`, SI metres `SCALE_M = 0.10`), default radial shell ratio `DEFAULT_SHELL = 4/5`, and calibrated per-plate window apertures from Leonardo's 1498 drawings (`poses.json`).

---

## 2. Architecture & File Map

| Component | Path | Responsibility |
| :--- | :--- | :--- |
| **Symbolic Solids & 5-Layer SVGs** | `src/geometor/pacioli/polyhedra_3d.py` | Exact `SymPy` / `geometor.polyhedra` constructions (`Plate3DSpec`, `build_catalog_solid`, `elevate`, `vacuate`, `build_regular_prism`, `build_regular_pyramid`, `build_scalene_triangular_pyramid`, `build_dome_72_solid`, `render_solid_svg`). |
| **1498 Watercolor Pose Registration** | `src/geometor/pacioli/overlay_compare.py` | Pinhole camera calibration (`CameraPose`, `PILOT_PLATES = (1, 2, 7, 8, 15, 16, 21, 22, 27, 28, 35, 36)`), 1:1 drawing overlays against *Ms. l.e. 210* (1498) and Paganini (1509), storing calibrated yaw/pitch/roll/aperture parameters in `poses.json`. |
| **Gravity-Plumb Joinery & Bundle Builder** | `src/geometor/pacioli/craft_studio.py` | Vertical gravity-plumb (`-Z`) cord suspension (`PlumbConfig`), multi-piece woodworking decomposition (`edge_bars`, `decompose_face_boards`), one-per-vertex perpendicular round miter biscuits (`_build_vertex_biscuits`), bottom-up connected assembly ordering (`_order_bench_assembly`), 5-stop short-travel `study_tour`, `CutSheet`, and CLI `build_renaissance_studio_bundle` emitting `docsrc/_static/leonardo_studio/studio_scene.json` + `.obj`/`.mtl`/`.stl`. |
| **Fabrica + IngeTrazo CAD Pipeline (`.IGZ`)** | `ingetrazo_3d/build_ingetrazo_polyhedra.py` | Consumes `phiarchitect.fabrica.ingetrazo_kit` and `phi-WORKS/ingetrazo` to emit watertight SI-metre `.igz` assemblies organized into semantic `Capas 2.0` layers and IFC types, verified via `audit_scene_solids(scene)["non_solid_count"] == 0` in `ingetrazo_3d/fabrica_audit.json`. |
| **Blender 5.x Cycles Chiaroscuro Studio** | `scripts/render_renaissance_studio.py` | Reads `studio_scene.json` and renders 1080/1440×1800 stills, 5-stop symmetry-axis study tours (`--loop-frames`), piece-by-piece bench assembly milestones (`--assembly-step`), stop-motion bench assembly loops (`--assembly-frames`), and turntables (`--turntable`). |
| **Interactive WebGL Workbench** | `docsrc/_extra/leonardo-studio-3d.html` | Three.js interactive studio with `▶ Axis Loop` (`T`), `⚒ Build` (`A`, step slider, ghost wireframe, amber arrival glow), `📷 Snapshot` (`S`), alignment presets, `Edge Struts / Face Rings / Unified` mode switching, `0–35%` explode slider, and `⇩ .IGZ` / `⇩ .STL` / `⇩ .OBJ` downloads. |
| **Studies Documentation** | `docsrc/studies/leonardo_studio/index.rst` | Published studio page embedding `leonardo-studio-3d.html?plate=28`, `plate_28_axis_loop.mp4`, `plate_28_assembly.mp4`, Cycles render gallery, cut-sheet tables, and direct `.igz` links. |
| **Unit Verification** | `tests/test_craft_studio.py` | Six deterministic tests verifying exact symbolic solids, plumb suspension, 2-manifold piece decomposition (`chi = 2` struts, `chi = 0` face rings), `vertex_biscuits`, `_order_bench_assembly` connectivity, `study_tour` hop bounds (`< 65°`), and `.obj`/`.stl` exports. |

---

## 3. Core Modeling & Joinery Standards

### A. Multi-Piece Wooden Decomposition
1. **Individual Edge Bars (`edge_bars`):** Each polyhedron edge yields a closed **12-vertex prism (`Euler chi = 2`)** bounded by `outer_face`, `inner_face`, beveled `window_reveal`, and dual compound-miter `miter_end_grain` cheeks, with lengthwise `grain_axis` and outward `explode_dir`.
2. **Beveled Face Rings (`decompose_face_boards`):** Each `k`-gon face yields a closed **genus-1 annular ring (`Euler chi = 0`)** bounded by `4k` quads (`outer_face`, `inner_face`, `window_reveal`, `dihedral_seam`) using a `seam_inset = 0.0018` tolerance along the outward unit normal.

### B. One-Per-Vertex Perpendicular Round Miter Biscuits
- `_build_vertex_biscuits(base_plumb, aperture_float=..., shell_float=...)` generates **exactly one hardwood wafer per polyhedron vertex** (`4, 8, 6, 12, 20, 24` across the six hollow pilot solids `02, 08, 16, 22, 28, 36`):
  - **Center:** Midpoint along the shared radial inner-to-outer miter line: `center = 0.5 * (1.0 + shell_float) * v_pt`.
  - **Orientation:** Normal strictly perpendicular to the converging radial vertex edge: `axis = normalize(v_pt)`.
  - **Geometry Containment:** Radius and thickness are bounded against the tightest adjacent shell and aperture clearance (`radius = min(0.72 * min(rho_shell_f, rho_win_f), 0.068)`, `thickness = min(0.015, 0.24 * (1 - shell_float))`) so closed miters stay completely flush with zero wood poke-through.

### C. Connected Bench Assembly & Symmetry-Axis Study Tours
- `_order_bench_assembly` orders struts and face rings strictly bottom-up from the lowest workbench contact piece so every installed element shares a previously seated vertex or edge (zero floating pieces) and tracks `seat_step_bars`, `lock_step_bars`, `seat_step_boards`, and `lock_step_boards` for each vertex biscuit.
- `_alignment_presets` and `study_tour` keep all 5 camera stops strictly inside Leonardo's front hemisphere (`< 65°` adjacent hop) for glitch-free WebGL and Blender `Axis Loop` transitions.

---

## 4. Standard Regeneration & Export Pipelines

### Step 1: Regenerate `studio_scene.json` & `.OBJ`/`.STL` Assets (In-Repo / Offline Sandbox OK)
```bash
/home/phi/PROJECTS/geometor/.venv/bin/python -m geometor.pacioli.craft_studio --repo /home/phi/PROJECTS/geometor/pacioli
```

### Step 2: Build & Audit Native `.IGZ` Models via `Fabrica + IngeTrazo`
Uses `phi-WORKS/ingetrazo` and `phiarchitect/fabrica` (outside `geometor/pacioli`, so run with `/home/phi/PROJECTS/phi-WORKS/ingetrazo/.venv/bin/python` outside the default workspace sandbox):
```bash
/home/phi/PROJECTS/phi-WORKS/ingetrazo/.venv/bin/python /home/phi/PROJECTS/geometor/pacioli/ingetrazo_3d/build_ingetrazo_polyhedra.py
```
- Registers `PACIOLI_FAB_MATERIALS` and `Capas 2.0` layers: `01_Wood_Edge_Struts`, `02_Vertex_Miter_Biscuits`, `03_Suspension_Rigging`, `04_Wood_Face_Rings`.
- Enforces `audit_scene_solids(scene)["non_solid_count"] == 0` (`300/300` solids audited across Plates `02, 08, 16, 22, 28, 36` + combined `pacioli_leonardo_workshop.igz`).
- Writes live downloads to `docsrc/_static/leonardo_studio/models/plate_XX_*_vacuum.igz` and `ingetrazo_3d/fabrica_audit.json` (git-ignored duplicate copies live in `ingetrazo_3d/models/` and `ingetrazo_3d/pacioli_leonardo_workshop.{igz,obj,mtl}`).
- Pass `--live` when running with an active IngeTrazo TCP bridge session to push Plate 28 straight into the viewport.

### Step 3: Blender 5.2+ Cycles Rendering, Colab L4+ Workers & Video Encoding
> [!IMPORTANT]
> Run only **one** local CPU Cycles `/home/phi/.local/bin/blender-5.2` process at a time to avoid thrashing threads, and inspect every new output frame/still visually (`read_file`) to confirm crisp grain, flush miters, and zero biscuit poke-through before copying into `docsrc/studies/leonardo_studio/`. For full-resolution batch stills and QHD `2560x1440 @ 30fps` videos across all plates, use `scripts/colab_dispatch.py` with two warm Colab L4/G4/A100 GPU worker notebooks.

```bash
# Local CPU macro/lookdev test still
/home/phi/.local/bin/blender-5.2 --background --python-exit-code 1 \
  --python /home/phi/PROJECTS/geometor/pacioli/scripts/render_renaissance_studio.py -- \
  --plates 28 --camera joinery_detail --joinery edge_bars --explode 0.065 --device cpu --res 1080 --samples 96

# Local milestone or explicit-dimensions render
/home/phi/.local/bin/blender-5.2 --background --python-exit-code 1 \
  --python /home/phi/PROJECTS/geometor/pacioli/scripts/render_renaissance_studio.py -- \
  --plates 28 --camera axonometric --joinery edge_bars --assembly-step 15.0 --width 1440 --height 1800 --samples 64

# Stop-motion / QHD video frames -> H.264 MP4 (frames emitted as frame_%04d.png)
/usr/bin/ffmpeg -y -framerate 30 \
  -i /home/phi/PROJECTS/geometor/pacioli/renders/renaissance_studio/plate_28_axonometric_edge_bars_assembly/frame_%04d.png \
  -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart \
  /home/phi/PROJECTS/geometor/pacioli/docsrc/_static/leonardo_studio/plate_28_assembly.mp4

# Headless Colab CLI queue dispatch (1 active L4 CLI session limit observed; pass --stepping-waves for 4->2->1 QA previews)
/home/phi/PROJECTS/geometor/.venv/bin/python /home/phi/PROJECTS/geometor/pacioli/scripts/colab_dispatch.py pack
/home/phi/PROJECTS/geometor/.venv/bin/python /home/phi/PROJECTS/geometor/pacioli/scripts/colab_dispatch.py write-worker-script --out /home/phi/PROJECTS/geometor/pacioli/renders/run_pacioli_worker.py --lane all
/home/phi/PROJECTS/geometor/.venv/bin/python /home/phi/PROJECTS/geometor/pacioli/scripts/colab_dispatch.py push
studio colab start pacioli-w1 --gpu L4 --min-tier L4
studio colab exec pacioli-w1 -f /home/phi/PROJECTS/geometor/pacioli/renders/run_pacioli_worker.py
# Mandatory teardown when finished:
studio colab stop pacioli-w1
```

---

## 5. Verification Gates (Must All Pass After Edits)

Run singly (offline sandbox safe):
1. `ruff check --no-cache /home/phi/PROJECTS/geometor/pacioli/src /home/phi/PROJECTS/geometor/pacioli/tests /home/phi/PROJECTS/geometor/pacioli/scripts/render_renaissance_studio.py /home/phi/PROJECTS/geometor/pacioli/ingetrazo_3d/build_ingetrazo_polyhedra.py`
2. `uv run --directory /home/phi/PROJECTS/geometor/pacioli --no-sync pytest tests/test_craft_studio.py`
3. `publish assemble --check --repo /home/phi/PROJECTS/geometor/pacioli`
4. `publish audit-book --strict --repo /home/phi/PROJECTS/geometor/pacioli`
5. `publish build --repo /home/phi/PROJECTS/geometor/pacioli`

---

## 6. Continuation Roadmap (Remaining 48 of 60 Plates)

Currently calibrated and in full multi-piece woodcraft production: **12 pilot plates** (`01/02` Tetrahedron, `07/08` Hexahedron, `15/16` Octahedron, `21/22` Icosahedron, `27/28` Dodecahedron, `35/36` Rhombicuboctahedron).

Next agent priorities across the remaining **48 plates** of *De Divina Proportione*:
1. **Remaining Archimedean Solids** (`03/04, 09/10, 17/18, 23/24, 29/30`, etc.) — extend `poses.json` registrations via `overlay_compare.py`, then promote from `PILOT_PLATES` into `craft_studio.py` so compound-angle edge bars, beveled rings, and one-per-vertex perpendicular round biscuits export cleanly to `studio_scene.json` and `ingetrazo_3d/`.
2. **Stellated / Augmented Solids (`ELEVATED_PLATES`, *Abscisus* & *Elevatus*)** — verify dihedral/pyramid-cap joinery where regular faces carry pyramidal elevations without hollow collision.
3. **72-Faced Sphere (`build_dome_72_solid`), Prisms, Pyramids & Architectural Tori** — add multi-zone wooden stave/ring decomposition and calibrated Cycles lighting presets matching the existing chiaroscuro studio.
