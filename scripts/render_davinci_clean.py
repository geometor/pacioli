"""Render clean Da Vinci portrait plates against a sunlit Milanese lime plaster back wall.

Eliminates dark walnut void, easel, floor/ceiling seams, and background hanging clutter:
each polyhedron component hangs solo on its vermilion silk cord (with turned black amber beads)
just forward of a continuous troweled lime plaster workshop wall, lit from the upper-right
(Leonardo's left-handed daylight) with warm plaster bounce keeping inner joinery & biscuits clear.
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
    build_bottega_materials,
    build_polyhedron_component,
)


def _configure_cycles_device(bpy: ModuleType, device: str = "optix") -> str:
    """Configure GPU-only Cycles execution when an accelerated backend is requested."""
    scene = bpy.context.scene
    req = (device or "optix").strip().lower()
    if req == "cpu":
        scene.cycles.device = "CPU"
        print("[cycles] Compute device: CPU (requested)", flush=True)
        return "CPU"

    backends = ("OPTIX", "CUDA", "HIP", "METAL") if req == "auto" else (req.upper(),)
    prefs = None
    with contextlib.suppress(AttributeError, KeyError, RuntimeError, TypeError):
        cycles_addon = bpy.context.preferences.addons.get("cycles")
        prefs = cycles_addon.preferences if cycles_addon is not None else None

    if prefs is not None:
        for dev_type in backends:
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                gpu_devs = [d for d in prefs.devices if d.type == dev_type]
                if gpu_devs:
                    for d in prefs.devices:
                        d.use = d.type == dev_type
                    scene.cycles.device = "GPU"
                    with contextlib.suppress(AttributeError, TypeError, ValueError):
                        scene.cycles.denoising_use_gpu = True
                    print(f"[cycles] Compute device: GPU ({dev_type}) -> {', '.join(d.name for d in gpu_devs)}", flush=True)
                    return dev_type
            except (AttributeError, KeyError, RuntimeError, TypeError, ValueError) as exc:
                print(f"[cycles] Backend {dev_type} unavailable: {exc}", flush=True)

    if req != "auto":
        raise RuntimeError(f"[cycles] Requested GPU backend '{req}' unavailable — refusing silent CPU fallback.")
    scene.cycles.device = "CPU"
    return "CPU"


def _create_clean_plaster_material(bpy: ModuleType) -> object:
    """Seamless warm Milanese troweled intonaco lime plaster for clean back-wall daylight bounce."""
    mat = bpy.data.materials.new("Clean_Bottega_Intonaco")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        return mat

    tex_coord = nodes.new("ShaderNodeTexCoord")

    broad = nodes.new("ShaderNodeTexNoise")
    broad.inputs["Scale"].default_value = 0.42
    broad.inputs["Detail"].default_value = 4.0
    broad.inputs["Roughness"].default_value = 0.62
    links.new(tex_coord.outputs["Object"], broad.inputs["Vector"])

    sand = nodes.new("ShaderNodeTexNoise")
    sand.inputs["Scale"].default_value = 28.0
    sand.inputs["Detail"].default_value = 10.0
    sand.inputs["Roughness"].default_value = 0.78
    links.new(tex_coord.outputs["Object"], sand.inputs["Vector"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.36, 0.38, 0.40, 1.0)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.44, 0.46, 0.48, 1.0)
    links.new(broad.outputs["Fac"], ramp.inputs["Fac"])

    rough = nodes.new("ShaderNodeMapRange")
    rough.clamp = True
    rough.inputs["To Min"].default_value = 0.76
    rough.inputs["To Max"].default_value = 0.88
    links.new(sand.outputs["Fac"], rough.inputs["Value"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.002
    links.new(sand.outputs["Fac"], bump.inputs["Height"])

    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _resolve_camera_spec(rec: dict[str, Any], camera_mode: str) -> dict[str, Any]:
    """Resolve `leonardo` or `axonometric` camera preset from scene bundle."""
    if camera_mode == "axonometric":
        return dict(rec["presets"]["axonometric_34"])
    if camera_mode == "leonardo":
        return dict(rec["presets"]["leonardo_1498"])
    return dict(rec["study_tour"]["by_key"][camera_mode])


def _setup_camera_and_backwall_lighting(
    bpy: ModuleType,
    rec: dict[str, Any],
    camera_mode: str,
    plaster_mat: object,
    *,
    explode: float,
    width: int,
    height: int,
) -> tuple[object, object]:
    """Configure portrait camera plus camera-aligned sunlit plaster back wall and bounce lights."""
    from mathutils import Matrix, Vector

    preset = _resolve_camera_spec(rec, camera_mode)
    render = bpy.context.scene.render
    render.resolution_x = width
    render.resolution_y = height
    render.resolution_percentage = 100
    render.image_settings.file_format = "PNG"

    cam_data = bpy.data.cameras.new("Clean_Camera")
    pos = Vector(preset["position"])
    tgt = Vector(preset["target"])

    if preset.get("ortho"):
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = 2.85 + float(explode) * 2.2
        cam_obj = bpy.data.objects.new("Clean_Camera", cam_data)
        bpy.context.collection.objects.link(cam_obj)
        cam_obj.location = pos
        f_vec = (tgt - pos).normalized()
        cam_obj.rotation_euler = f_vec.to_track_quat("-Z", "Y").to_euler()
        r_vec = (f_vec.cross(Vector((0.0, 0.0, 1.0)))).normalized()
        u_vec = (r_vec.cross(f_vec)).normalized()
    else:
        fov_deg = float(preset["fov_deg"])
        fov_rad = math.radians(fov_deg)
        cam_data.type = "PERSP"
        cam_data.angle_y = fov_rad
        cam_data.sensor_fit = "VERTICAL"

        leo = rec.get("leonardo_camera", {})
        sx = float(leo.get("shift_x", 0.0)) if camera_mode == "leonardo" else 0.0
        sy = float(leo.get("shift_y", 0.0)) if camera_mode == "leonardo" else 0.0

        cam_obj = bpy.data.objects.new("Clean_Camera", cam_data)
        bpy.context.collection.objects.link(cam_obj)

        if (abs(sx) > 1e-4 or abs(sy) > 1e-4) and leo.get("right") and leo.get("up"):
            r_vec = Vector(leo["right"]).normalized()
            u_vec = Vector(leo["up"]).normalized()
            f_vec = Vector(leo.get("forward") or (tgt - pos)).normalized()
            dist = max((tgt - pos).length, 0.5)
            cam_obj.location = pos - r_vec * sx - u_vec * sy
            rot_m = Matrix((r_vec, u_vec, -f_vec)).transposed()
            cam_obj.rotation_euler = rot_m.to_euler()
            span_max = 2.0 * dist * math.tan(fov_rad * 0.5) * max(1.0, width / float(height))
            cam_data.shift_x = sx / span_max
            cam_data.shift_y = sy / span_max
        else:
            cam_obj.location = pos
            f_vec = (tgt - pos).normalized()
            cam_obj.rotation_euler = f_vec.to_track_quat("-Z", "Y").to_euler()
            world_up = Vector((0.0, 0.0, 1.0)) if abs(f_vec.z) < 0.99 else Vector((0.0, 1.0, 0.0))
            r_vec = f_vec.cross(world_up).normalized()
            u_vec = r_vec.cross(f_vec).normalized()

    bpy.context.scene.camera = cam_obj

    # World cooler limestone plaster daylight sky ambience
    world = bpy.data.worlds.new("Clean_Plaster_World")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (0.58, 0.60, 0.62, 1.0)
        bg.inputs["Strength"].default_value = 0.26
    bpy.context.scene.world = world

    # Seamless lime plaster back wall placed far behind the hanging solid so cast shadows exit frame
    wall_col = bpy.data.collections.new("Clean_Wall")
    bpy.context.scene.collection.children.link(wall_col)
    wall_dist = 10.5 + float(explode) * 1.4
    wall_center = tgt + f_vec * wall_dist
    bpy.ops.mesh.primitive_plane_add(size=70.0, location=(0.0, 0.0, 0.0))
    wall_obj = bpy.context.active_object
    _link_to_collection(wall_obj, wall_col)
    wall_obj.name = "Bottega_Back_Wall"
    wall_obj.location = wall_center
    # Plane normal is local +Z -> align local +Z with -f_vec (facing camera)
    rot_wall = Matrix((r_vec, u_vec, -f_vec)).transposed()
    wall_obj.rotation_euler = rot_wall.to_euler()
    wall_obj.data.materials.append(plaster_mat)

    def _add_area(
        name: str,
        loc: Vector,
        look_at: Vector,
        energy: float,
        color: tuple[float, float, float],
        size: float,
        *,
        spread_deg: float = 135.0,
    ) -> None:
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.size = size
        if hasattr(ld, "spread"):
            ld.spread = math.radians(spread_deg)
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (look_at - loc).normalized().to_track_quat("-Z", "Y").to_euler()

    # Dedicated one-sided wall wash placed behind the model so the plaster backdrop reads smoothly with zero corner vignette
    _add_area(
        "Wall_Even_Wash",
        tgt + f_vec * (wall_dist - 4.2),
        wall_center,
        3200.0,
        (0.94, 0.96, 0.98),
        22.0,
        spread_deg=140.0,
    )
    # Leonardo upper-right window key -> high-contrast warm sunlit wood/pasteboard modeling
    _add_area(
        "Leonardo_UpperRight_Window",
        tgt + r_vec * 2.85 + u_vec * 2.35 - f_vec * 3.85,
        tgt,
        490.0,
        (1.0, 0.94, 0.84),
        1.15,
        spread_deg=118.0,
    )
    # Soft warm plaster left-wall bounce -> reveals hollow inner walnut, miter seams & biscuits cleanly
    _add_area(
        "Plaster_Left_Bounce",
        tgt - r_vec * 3.6 + u_vec * 0.45 - f_vec * 2.0,
        tgt + f_vec * 0.4,
        82.0,
        (1.0, 0.93, 0.84),
        3.8,
        spread_deg=155.0,
    )
    # Gentle lower front ambient lift -> preserves crisp facet separation without crushing shadows
    _add_area(
        "Plaster_Front_Ambient",
        tgt - f_vec * 4.2 - u_vec * 1.65,
        tgt,
        34.0,
        (0.97, 0.94, 0.89),
        3.4,
        spread_deg=155.0,
    )
    return cam_obj, cam_data


def _configure_cycles_render(
    bpy: ModuleType,
    *,
    samples: int,
    max_bounces: int,
    device: str,
    adaptive_threshold: float,
) -> None:
    """Configure Cycles OptiX GPU-only settings with high diffuse bounce for warm plaster light."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    _configure_cycles_device(bpy, device=device)

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = adaptive_threshold
    scene.cycles.adaptive_min_samples = min(24, max(14, samples // 2))
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True

    scene.cycles.use_denoising = True
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"

    scene.cycles.max_bounces = max_bounces
    scene.cycles.diffuse_bounces = min(max_bounces, 6)
    scene.cycles.glossy_bounces = min(max_bounces, 4)
    scene.cycles.sample_clamp_direct = 20.0
    scene.cycles.sample_clamp_indirect = 12.0
    scene.render.use_persistent_data = True
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Base Contrast"


def render_clean_plates(args: argparse.Namespace) -> None:
    """Render clean back-wall Da Vinci / axonometric plates for requested solid numbers."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    scene_data = json.loads(args.scene.read_text(encoding="utf-8"))
    by_num = {int(s["plate_num"]): s for s in scene_data["solids"]}
    requested = (
        sorted(by_num)
        if args.plates.strip().lower() == "all"
        else [int(t.strip()) for t in args.plates.split(",") if t.strip()]
    )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    rendered = 0
    skipped = 0

    for pnum in requested:
        rec = by_num.get(pnum)
        if rec is None:
            print(f"[SKIP] Plate {pnum:02d} missing from {args.scene}", flush=True)
            continue

        suffix_parts = [args.camera]
        if rec.get("joinery") and args.joinery != "monolithic":
            suffix_parts.append(args.joinery)
        if args.explode > 1e-4:
            suffix_parts.append("exploded")
        suffix = "_".join(suffix_parts)
        out_file = args.output_dir / f"plate_{pnum:02d}_{rec['catalog_slug']}_{rec['mode']}_{suffix}.png"

        if args.resume and out_file.is_file() and out_file.stat().st_size >= 4096:
            skipped += 1
            print(f"[RESUME_SKIP] {out_file.name}", flush=True)
            continue

        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats = build_bottega_materials(bpy, wood_variants=8)
        plaster_mat = _create_clean_plaster_material(bpy)

        build_polyhedron_component(
            bpy,
            bmesh,
            rec,
            mats,
            joinery_mode=args.joinery,
            explode=args.explode,
            scale_m=1.0,
            location=(0.0, 0.0, 0.0),
            cord_top_z_world=3.2,
            detail_level="hero",
            solid_material="pasteboard",
        )
        _setup_camera_and_backwall_lighting(
            bpy,
            rec,
            args.camera,
            plaster_mat,
            explode=args.explode,
            width=args.width,
            height=args.height,
        )
        _configure_cycles_render(
            bpy,
            samples=args.samples,
            max_bounces=args.max_bounces,
            device=args.device,
            adaptive_threshold=args.adaptive_threshold,
        )

        t0 = time.perf_counter()
        bpy.context.scene.render.filepath = str(out_file)
        bpy.ops.render.render(write_still=True)
        rendered += 1
        print(f"[CLEAN_RENDERED] {out_file.name} -> {time.perf_counter() - t0:.2f}s", flush=True)

    print(f"[CLEAN_BATCH_COMPLETE] rendered={rendered} skipped={skipped}", flush=True)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint inside Blender `--background --python`."""
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []

    repo_default = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Render clean sunlit plaster back-wall Da Vinci polyhedra.")
    parser.add_argument("--scene", type=Path, default=repo_default / "renders" / "studio_scene_all60.json")
    parser.add_argument("--plates", default="all", help="Comma-separated plate numbers or 'all'")
    parser.add_argument("--camera", choices=("leonardo", "axonometric"), default="leonardo")
    parser.add_argument("--joinery", choices=("edge_bars", "face_boards", "monolithic"), default="edge_bars")
    parser.add_argument("--explode", type=float, default=0.0)
    parser.add_argument("--width", type=int, default=2160)
    parser.add_argument("--height", type=int, default=2700)
    parser.add_argument("--samples", type=int, default=128)
    parser.add_argument("--max-bounces", type=int, default=10)
    parser.add_argument("--adaptive-threshold", type=float, default=0.02)
    parser.add_argument("--device", default="optix")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=repo_default / "renders" / "davinci_clean")
    args = parser.parse_args(argv)

    args.scene = args.scene.resolve()
    args.output_dir = args.output_dir.resolve()
    render_clean_plates(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
