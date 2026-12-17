"""Render comparative vertex-joinery cross-section & biscuit proof (6-sided vs 4-sided vs L-shaped).

Places three physical woodworking realizations of the same polyhedron vertex side by side:
  1. 6-Sided Concentric Chevron (current dual-half wedge bar in `studio_scene_all60.json`)
  2. 4-Sided Kite / Square Rod (solid quadrilateral prism bar)
  3. L-Shaped Two-Strip Lap (two 4-sided rectangular face-laths lapped along the dihedral ridge)

All three variants share the exact same single radial-perpendicular round beech vertex biscuit,
demonstrating compatibility across all three member cross-sections for both 90° Cube (Plate 08)
and 116.57° Dodecahedron (Plate 28) corner joints.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import math
import sys
import time
from pathlib import Path
from types import ModuleType
from typing import Any

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from pacioli_components import (  # noqa: E402
    _link_to_collection,
    _zero_flat_shadow_terminator,
    build_bottega_materials,
)


def _configure_cycles(bpy: ModuleType, width: int, height: int, samples: int, device: str) -> None:
    """Configure GPU-only Cycles OptiX (or requested device) on bright plaster studio bench."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    req = (device or "optix").strip().lower()
    if req == "cpu":
        scene.cycles.device = "CPU"
    else:
        backends = ("OPTIX", "CUDA") if req == "auto" else (req.upper(),)
        prefs = bpy.context.preferences.addons["cycles"].preferences
        chosen = None
        for dev_type in backends:
            prefs.compute_device_type = dev_type
            prefs.get_devices()
            gpu_devs = [d for d in prefs.devices if d.type == dev_type]
            if gpu_devs:
                for d in prefs.devices:
                    d.use = d.type == dev_type
                scene.cycles.device = "GPU"
                with contextlib.suppress(AttributeError, TypeError, ValueError):
                    scene.cycles.denoising_use_gpu = True
                chosen = dev_type
                print(f"[cycles] Device GPU ({dev_type}) -> {', '.join(d.name for d in gpu_devs)}", flush=True)
                break
        if chosen is None:
            if req != "auto":
                raise RuntimeError(f"Requested GPU backend '{req}' unavailable.")
            scene.cycles.device = "CPU"

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 5
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Base Contrast"


def _add_prism_mesh(
    bpy: ModuleType,
    bmesh: ModuleType,
    name: str,
    pts_world: list[tuple[float, float, float]],
    faces_indices: list[list[int]],
    face_roles: list[str],
    mats_list: list[object],
    role_map: dict[str, int],
    grain_axis: object,
    origin: object,
    parent: object,
    col: object,
    *,
    bevel_width: float = 0.0028,
) -> object:
    """Create a beveled grain-aligned piece mesh with recalculated outward normals."""
    from mathutils import Matrix, Vector

    e_x = Vector(grain_axis).normalized()
    ref_up = Vector((0.0, 0.0, 1.0)) if abs(e_x.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    e_y = ref_up.cross(e_x).normalized()
    e_z = e_x.cross(e_y).normalized()
    rot_m = Matrix((e_x, e_y, e_z)).transposed()
    inv_rot = rot_m.inverted()

    orig_v = Vector(origin)
    mesh = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats_list:
        mesh.materials.append(m)

    bm = bmesh.new()
    verts = [bm.verts.new(inv_rot @ (Vector(p) - orig_v)) for p in pts_world]
    bm.verts.ensure_lookup_table()
    for fi, fidx in enumerate(faces_indices):
        f = bm.faces.new([verts[i] for i in fidx])
        f.material_index = role_map.get(face_roles[fi], 0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)  # type: ignore[attr-defined]
    obj.location = orig_v
    obj.rotation_euler = rot_m.to_euler()
    obj.parent = parent

    bevel = obj.modifiers.new(name="Bevel", type="BEVEL")
    bevel.width = bevel_width
    bevel.segments = 2
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(22.0)
    _zero_flat_shadow_terminator(obj)
    return obj


def _kite_4sided_geometry(bar: dict[str, Any]) -> tuple[list[tuple[float, float, float]], list[list[int]], list[str]]:
    """Extract strictly 4-sided convex kite/square rod geometry from a 12-vertex Chevron bar."""
    v = [tuple(float(c) for c in pt) for pt in bar["vertices"]]
    # Retain outer corners (0,1), inner ridges (2,3), outer window a (4,5), outer window b (8,9)
    sub_pts = [v[0], v[1], v[2], v[3], v[4], v[5], v[8], v[9]]
    faces = [
        [0, 1, 5, 4],  # outer face a
        [1, 0, 7, 6],  # outer face b
        [4, 5, 3, 2],  # inner bevel a
        [6, 2, 3, 7],  # inner bevel b
        [0, 4, 2, 6],  # miter end grain u
        [1, 7, 3, 5],  # miter end grain v
    ]
    roles = ["outer_face", "outer_face", "inner_face", "inner_face", "miter_end_grain", "miter_end_grain"]
    return sub_pts, faces, roles


def _l_shaped_two_strip_geometry(
    bar: dict[str, Any],
) -> tuple[
    tuple[list[tuple[float, float, float]], list[list[int]], list[str]],
    tuple[list[tuple[float, float, float]], list[list[int]], list[str]],
]:
    """Split a dihedral corner bar into two 4-sided rectangular laths in an L-overlap lap."""
    from mathutils import Vector

    v = [Vector(pt) for pt in bar["vertices"]]
    # Face a outer normal points outward from edge->wau cross edge_dir
    vu, vv = v[0], v[1]
    wau, wav = v[4], v[5]
    wbu, wbv = v[8], v[9]
    e_dir = (vv - vu).normalized()

    # Face normal a and thickness perpendicular to face a
    na = (e_dir.cross(wau - vu)).normalized()
    if na.dot(vu + vv) < 0.0:
        na = -na
    nb = ((wbu - vu).cross(e_dir)).normalized()
    if nb.dot(vu + vv) < 0.0:
        nb = -nb

    # Calibrate perpendicular lath thickness to radial shell thickness projected onto na
    t_a = max(0.04, abs((vu - v[2]).dot(na)) * 0.92)
    t_b = max(0.04, abs((vu - v[2]).dot(nb)) * 0.92)

    # Strip A (overlapping flange spanning flush from outside edge over Face A)
    a_pts = [
        tuple(vu),
        tuple(vv),
        tuple(wau),
        tuple(wav),
        tuple(vu - na * t_a),
        tuple(vv - na * t_a),
        tuple(wau - na * t_a),
        tuple(wav - na * t_a),
    ]
    a_faces = [
        [0, 1, 3, 2],  # outer face a
        [2, 3, 7, 6],  # window reveal a
        [5, 4, 6, 7],  # inner face a
        [1, 0, 4, 5],  # exposed edge butt over corner
        [0, 2, 6, 4],  # end grain u
        [1, 5, 7, 3],  # end grain v
    ]
    a_roles = ["outer_face", "window_reveal", "inner_face", "outer_face", "miter_end_grain", "miter_end_grain"]

    # Strip B (4-sided rectangular strip on Face B butted cleanly under Strip A)
    ub_dir = (wbu - vu).normalized()
    cos_step = max(0.35, float(ub_dir.dot(-na)))
    lap_step = t_a / cos_step
    bu_top = vu + ub_dir * lap_step
    bv_top = vv + ub_dir * lap_step

    b_pts = [
        tuple(bu_top),
        tuple(bv_top),
        tuple(wbu),
        tuple(wbv),
        tuple(bu_top - nb * t_b),
        tuple(bv_top - nb * t_b),
        tuple(wbu - nb * t_b),
        tuple(wbv - nb * t_b),
    ]
    b_faces = [
        [0, 1, 3, 2],  # outer face b
        [2, 3, 7, 6],  # window reveal b
        [5, 4, 6, 7],  # inner face b
        [1, 0, 4, 5],  # rabbet/butt joint seam against Strip A
        [0, 2, 6, 4],  # end grain u
        [1, 5, 7, 3],  # end grain v
    ]
    b_roles = ["outer_face", "window_reveal", "inner_face", "miter_end_grain", "miter_end_grain", "miter_end_grain"]

    return (a_pts, a_faces, a_roles), (b_pts, b_faces, b_roles)


def _build_vertex_triplet(
    bpy: ModuleType,
    bmesh: ModuleType,
    rec: dict[str, Any],
    mats: dict[str, Any],
    *,
    vertex_index: int,
    row_y: float,
    explode: float,
    col: object,
) -> None:
    """Build 6-sided Chevron, 4-sided Kite/Square, and L-Shaped Lap variants at `row_y`."""
    from mathutils import Vector

    bars = rec["joinery"]["edge_bars"]
    bisc = next(b for b in rec["joinery"]["vertex_biscuits"] if int(b["vertex_index"]) == vertex_index)
    v_dir = Vector(bisc["axis"]).normalized()
    rot_q = v_dir.rotation_difference(Vector((0.0, 0.0, 1.0)))

    inc_bars = [b for b in bars if vertex_index in b["edge"]]
    role_map = {"outer_face": 0, "window_reveal": 1, "inner_face": 2, "miter_end_grain": 3}

    x_offsets = (-0.98, 0.0, 0.98)
    modes = ("6sided", "4sided", "L_lap")

    for x_off, mode in zip(x_offsets, modes):
        root = bpy.data.objects.new(f"P{rec['plate_num']:02d}_{mode}_Root", None)
        col.objects.link(root)  # type: ignore[attr-defined]
        root.location = (x_off, row_y, 0.0)
        root.scale = (0.56, 0.56, 0.56)

        holder = bpy.data.objects.new(f"P{rec['plate_num']:02d}_{mode}_Orient", None)
        col.objects.link(holder)  # type: ignore[attr-defined]
        holder.parent = root
        holder.rotation_euler = rot_q.to_euler()
        # Shift local origin so the vertex apex sits around Z=0.22 in root coords
        holder.location = -(rot_q @ Vector(bisc["center"])) + Vector((0.0, 0.0, 0.24))

        for bi, bar in enumerate(inc_bars):
            mat_set = [
                mats["boxwood_pool"][bi % len(mats["boxwood_pool"])],
                mats["window_reveal"],
                mats["walnut_pool"][bi % len(mats["walnut_pool"])],
                mats["end_grain"],
            ]
            exp_vec = Vector(bar["explode_dir"]) * explode
            cent = Vector(bar["centroid"]) + exp_vec

            if mode == "6sided":
                pts = [tuple(Vector(p) + exp_vec) for p in bar["vertices"]]
                _add_prism_mesh(
                    bpy,
                    bmesh,
                    f"P{rec['plate_num']:02d}_6s_b{bi}",
                    pts,
                    bar["faces"],
                    bar["face_roles"],
                    mat_set,
                    role_map,
                    bar["grain_axis"],
                    cent,
                    holder,
                    col,
                )
            elif mode == "4sided":
                pts, faces, roles = _kite_4sided_geometry(bar)
                pts = [tuple(Vector(p) + exp_vec) for p in pts]
                _add_prism_mesh(
                    bpy,
                    bmesh,
                    f"P{rec['plate_num']:02d}_4s_b{bi}",
                    pts,
                    faces,
                    roles,
                    mat_set,
                    role_map,
                    bar["grain_axis"],
                    cent,
                    holder,
                    col,
                )
            else:
                strip_a, strip_b = _l_shaped_two_strip_geometry(bar)
                for tag, (pts_raw, faces, roles) in (("A", strip_a), ("B", strip_b)):
                    pts = [tuple(Vector(p) + exp_vec) for p in pts_raw]
                    _add_prism_mesh(
                        bpy,
                        bmesh,
                        f"P{rec['plate_num']:02d}_L{tag}_b{bi}",
                        pts,
                        faces,
                        roles,
                        mat_set,
                        role_map,
                        bar["grain_axis"],
                        cent,
                        holder,
                        col,
                    )

        # Shared perpendicular round beech vertex biscuit (identical in all 3 variants)
        c_pt = Vector(bisc["center"]) + Vector(bisc["explode_dir"]) * (explode * 0.55)
        ax = Vector(bisc["axis"]).normalized()
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=48,
            radius=float(bisc["radius"]),
            depth=float(bisc["thickness"]),
            location=(0.0, 0.0, 0.0),
        )
        b_obj = bpy.context.active_object
        _link_to_collection(b_obj, col)
        b_obj.name = f"P{rec['plate_num']:02d}_{mode}_Biscuit"
        b_obj.location = c_pt
        b_obj.rotation_euler = ax.to_track_quat("Z", "Y").to_euler()
        b_obj.data.materials.append(mats["biscuit"])
        b_obj.parent = holder
        bev = b_obj.modifiers.new("Bevel", type="BEVEL")
        bev.width = 0.0012
        bev.segments = 1
        _zero_flat_shadow_terminator(b_obj)


def main(argv: list[str] | None = None) -> int:
    """Render comparative cross-section & vertex biscuit proof image."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector

    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []

    repo_default = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Render cross-section joinery & biscuit proof plate.")
    parser.add_argument("--scene", type=Path, default=repo_default / "renders" / "studio_scene_all60.json")
    parser.add_argument(
        "--out",
        type=Path,
        default=repo_default / "renders" / "bottega" / "cross_section_biscuit_study.png",
    )
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--samples", type=int, default=128)
    parser.add_argument("--device", default="optix")
    args = parser.parse_args(argv)

    scene_data = json.loads(args.scene.resolve().read_text(encoding="utf-8"))
    by_num = {int(s["plate_num"]): s for s in scene_data["solids"]}

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_bottega_materials(bpy, wood_variants=6)
    col = bpy.data.collections.new("CrossSection_Study")
    bpy.context.scene.collection.children.link(col)

    # Warm cream plaster studio backdrop so all wood contours & biscuits pop with zero crush
    world = bpy.data.worlds.new("Study_World")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (0.76, 0.72, 0.65, 1.0)
        bg.inputs["Strength"].default_value = 0.85
    bpy.context.scene.world = world

    plaster_bench = mats["pasteboard_face"]
    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.25, -0.18))
    floor = bpy.context.active_object
    _link_to_collection(floor, col)
    floor.data.materials.append(plaster_bench)

    # Front row (y = -0.35): Plate 28 Hollow Dodecahedron (116.57° dihedral, top vertex 0)
    # Back row (y = +0.58): Plate 08 Hollow Cube (90° dihedral, top vertex 0)
    _build_vertex_triplet(bpy, bmesh, by_num[28], mats, vertex_index=0, row_y=-0.32, explode=0.14, col=col)
    _build_vertex_triplet(bpy, bmesh, by_num[8], mats, vertex_index=0, row_y=0.55, explode=0.14, col=col)

    def _add_area(name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], energy: float, size: float, color: tuple[float, float, float]) -> None:
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler()

    # Right-upper key (Leonardo light), warm plaster left bounce, and overhead softbox
    _add_area("Key_RightUpper", (2.6, -1.6, 2.4), (0.0, 0.1, 0.2), 260.0, 2.0, (1.0, 0.95, 0.88))
    _add_area("Bounce_Left", (-2.6, -1.0, 1.4), (0.0, 0.1, 0.2), 140.0, 2.6, (0.98, 0.93, 0.86))
    _add_area("Top_Ambient", (0.0, -0.4, 2.8), (0.0, 0.1, 0.2), 95.0, 3.0, (0.95, 0.96, 1.0))

    cam_d = bpy.data.cameras.new("StudyCam")
    cam_d.lens = 52.0
    cam_o = bpy.data.objects.new("StudyCam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    cam_loc = Vector((0.0, -2.55, 1.68))
    tgt_loc = Vector((0.0, 0.08, 0.18))
    cam_o.location = cam_loc
    cam_o.rotation_euler = (tgt_loc - cam_loc).normalized().to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_o

    _configure_cycles(bpy, args.width, args.height, args.samples, args.device)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    bpy.context.scene.render.filepath = str(args.out)
    bpy.ops.render.render(write_still=True)
    print(f"[CROSS_SECTION_RENDERED] {args.out} -> {time.perf_counter() - t0:.2f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
