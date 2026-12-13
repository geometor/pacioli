r"""Blender 5.x Cycles Chiaroscuro Studio renderer for Leonardo's suspended polyhedra.

Reads ``docsrc/_static/leonardo_studio/studio_scene.json`` and renders still
plates or turntable frames using oiled boxwood, aged walnut, warm alabaster,
burnished brass eyelet, and vermilion silk cord materials under a 1498 Milan
bottega three-point chiaroscuro lighting rig.

Usage::

    blender --background --python scripts/render_renaissance_studio.py -- \
        --plates 02,08,22,28,36 --camera leonardo --samples 128
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from types import ModuleType
from typing import Any  # noqa: F401


def _parse_args(argv: list[str]) -> argparse.Namespace:
    """Parse CLI arguments passed after Blender's ``--`` separator."""
    repo_default = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(
        description="Render Leonardo Renaissance polyhedra plates in Blender 5.x Cycles."
    )
    parser.add_argument(
        "--scene",
        type=Path,
        default=repo_default / "docsrc" / "_static" / "leonardo_studio" / "studio_scene.json",
        help="Path to studio_scene.json manifest.",
    )
    parser.add_argument(
        "--plates",
        type=str,
        default="02,08,22,28,36",
        help="Comma-separated pilot plate numbers to render (e.g. 02,08,22,28,36).",
    )
    parser.add_argument(
        "--camera",
        choices=("leonardo", "axonometric"),
        default="leonardo",
        help="Camera preset: leonardo (1498 Pose) or axonometric (Orthographic 3/4).",
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=128,
        help="Cycles render samples per frame.",
    )
    parser.add_argument(
        "--turntable",
        type=int,
        default=0,
        help="If > 0, render N turntable frames rotating around the vertical silk cord.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=repo_default / "renders" / "renaissance_studio",
        help="Output directory for rendered PNG plates.",
    )
    return parser.parse_args(argv)


def _clear_scene(bpy: ModuleType) -> None:
    """Remove all objects, meshes, materials, and lights from the active Blender scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _set_bsdf_input(bsdf: object, name: str, value: object) -> None:
    """Set a Principled BSDF socket safely across Blender 4.x/5.x versions."""
    sock = bsdf.inputs.get(name)  # type: ignore[attr-defined]
    if sock is not None:
        sock.default_value = value


def _create_principled_material(
    bpy: ModuleType,
    name: str,
    base_color: tuple[float, float, float, float],
    *,
    roughness: float,
    metallic: float = 0.0,
    coat_weight: float = 0.0,
    sheen_weight: float = 0.0,
) -> object:
    """Create a Principled BSDF material with optional subtle procedural wood grain."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is not None:
        _set_bsdf_input(bsdf, "Base Color", base_color)
        _set_bsdf_input(bsdf, "Roughness", roughness)
        _set_bsdf_input(bsdf, "Metallic", metallic)
        _set_bsdf_input(bsdf, "Coat Weight", coat_weight)
        _set_bsdf_input(bsdf, "Sheen Weight", sheen_weight)
    return mat


def _build_bottega_materials(bpy: ModuleType) -> dict[str, object]:
    """Construct the 1498 Milan Bottega material palette."""
    return {
        "outer_frame": _create_principled_material(
            bpy,
            "Oiled_Boxwood",
            (0.76, 0.59, 0.34, 1.0),
            roughness=0.38,
            coat_weight=0.18,
        ),
        "window_reveal": _create_principled_material(
            bpy,
            "Aged_Walnut_Reveal",
            (0.32, 0.21, 0.12, 1.0),
            roughness=0.48,
        ),
        "inner_frame": _create_principled_material(
            bpy,
            "Aged_Walnut_Inner",
            (0.18, 0.11, 0.06, 1.0),
            roughness=0.56,
        ),
        "base": _create_principled_material(
            bpy,
            "Warm_Alabaster",
            (0.88, 0.84, 0.75, 1.0),
            roughness=0.30,
            coat_weight=0.10,
        ),
        "truncation": _create_principled_material(
            bpy,
            "Sandstone_Truncation",
            (0.80, 0.72, 0.59, 1.0),
            roughness=0.38,
        ),
        "brass": _create_principled_material(
            bpy,
            "Burnished_Brass",
            (0.85, 0.65, 0.24, 1.0),
            roughness=0.22,
            metallic=0.92,
        ),
        "cord": _create_principled_material(
            bpy,
            "Vermilion_Silk_Cord",
            (0.68, 0.11, 0.08, 1.0),
            roughness=0.58,
            sheen_weight=0.45,
        ),
        "backdrop": _create_principled_material(
            bpy,
            "Dark_Walnut_Backdrop",
            (0.045, 0.034, 0.026, 1.0),
            roughness=0.86,
        ),
    }


def _setup_chiaroscuro_lighting(
    bpy: ModuleType,
    mats: dict[str, object],
    *,
    include_bench: bool = True,
) -> None:
    """Create dark walnut backdrop and warm-window / parchment-fill / cool-rim lights."""
    scene = bpy.context.scene

    # World dark bottega ambient
    world = bpy.data.worlds.new("Milan_Bottega_World")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (0.024, 0.019, 0.014, 1.0)
        bg.inputs["Strength"].default_value = 0.72
    scene.world = world

    # Dark walnut floor pedestal disc below hanging model (omit for upward low-angle shots)
    if include_bench:
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=2.6, depth=0.06, location=(0.0, 0.0, -1.55))
        floor_obj = bpy.context.active_object
        floor_obj.name = "Bottega_Bench"
        floor_obj.data.materials.append(mats["backdrop"])

    def add_area_light(
        name: str,
        loc: tuple[float, float, float],
        target: tuple[float, float, float],
        energy: float,
        color: tuple[float, float, float],
        size: float,
    ) -> None:
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.color = color
        ldata.size = size
        lobj = bpy.data.objects.new(name, ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.location = loc
        direction = (target[0] - loc[0], target[1] - loc[1], target[2] - loc[2])
        from mathutils import Vector

        lobj.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()

    # Warm north-window key light
    add_area_light("North_Window_Key", (3.6, -4.2, 4.4), (0.0, 0.0, 0.0), 300.0, (1.0, 0.91, 0.78), 2.4)
    # Soft parchment bounce fill
    add_area_light("Parchment_Fill", (-4.4, -2.5, 1.4), (0.0, 0.0, 0.0), 95.0, (0.96, 0.89, 0.76), 3.6)
    # Cool dusk rim separating walnut & boxwood silhouettes from dark backdrop
    add_area_light("Dusk_Rim", (-2.6, 4.8, 2.8), (0.0, 0.0, 0.1), 120.0, (0.66, 0.80, 1.0), 1.8)


def _create_polyhedron_objects(
    bpy: ModuleType,
    bmesh: ModuleType,
    rec: dict[str, Any],
    mats: dict[str, object],
) -> object:
    """Build suspended polyhedron mesh, brass eyelet, crossbar, and silk cord under a parent empty."""
    pivot = bpy.data.objects.new(f"Suspended_{rec['slug']}", None)
    bpy.context.collection.objects.link(pivot)

    # 1. Polyhedron Mesh with material slots by face role
    mesh_data = bpy.data.meshes.new(f"Mesh_{rec['slug']}")
    role_order = ["base", "outer_frame", "window_reveal", "inner_frame", "truncation"]
    for role in role_order:
        mesh_data.materials.append(mats[role])

    bm = bmesh.new()
    verts = [bm.verts.new(tuple(v)) for v in rec["mesh"]["vertices"]]
    bm.verts.ensure_lookup_table()
    roles = rec["mesh"]["face_roles"]
    for fi, face_indices in enumerate(rec["mesh"]["faces"]):
        face = bm.faces.new([verts[idx] for idx in face_indices])
        face.material_index = role_order.index(roles[fi]) if roles[fi] in role_order else 0
    bm.normal_update()
    bm.to_mesh(mesh_data)
    bm.free()

    poly_obj = bpy.data.objects.new(f"Polyhedron_{rec['slug']}", mesh_data)
    bpy.context.collection.objects.link(poly_obj)
    poly_obj.parent = pivot

    bevel = poly_obj.modifiers.new(name="CraftBevel", type="BEVEL")
    bevel.width = 0.0055
    bevel.segments = 2
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(25.0)

    # 2. Optional Crossbar across hollow top opening
    susp = rec["suspension"]
    if susp.get("crossbar"):
        from mathutils import Vector

        s_pt = Vector(susp["crossbar"]["start"])
        e_pt = Vector(susp["crossbar"]["end"])
        vec = e_pt - s_pt
        mid = (s_pt + e_pt) * 0.5
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=20,
            radius=float(susp["crossbar"]["radius"]),
            depth=vec.length,
            location=mid,
        )
        bar_obj = bpy.context.active_object
        bar_obj.name = f"Crossbar_{rec['slug']}"
        bar_obj.rotation_euler = vec.normalized().to_track_quat("Z", "Y").to_euler()
        bar_obj.data.materials.append(mats["inner_frame"])
        bar_obj.parent = pivot

    # 3. Brass Eyelet Torus & Collar
    eye_c = susp["eyelet_center"]
    bpy.ops.mesh.primitive_torus_add(
        major_radius=float(susp["eyelet_radius"]),
        minor_radius=float(susp["eyelet_tube"]),
        major_segments=32,
        minor_segments=14,
        location=tuple(eye_c),
        rotation=(math.radians(90.0), 0.0, 0.0),
    )
    eye_obj = bpy.context.active_object
    eye_obj.name = f"Brass_Eyelet_{rec['slug']}"
    eye_obj.data.materials.append(mats["brass"])
    eye_obj.parent = pivot

    # 4. Vermilion Silk Cord extending upward
    c_bot = susp["cord_bottom"]
    c_top = susp["cord_top"]
    c_len = float(c_top[2]) - float(c_bot[2])
    c_mid_z = float(c_bot[2]) + c_len * 0.5
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=16,
        radius=float(susp["cord_radius"]),
        depth=c_len,
        location=(0.0, 0.0, c_mid_z),
    )
    cord_obj = bpy.context.active_object
    cord_obj.name = f"Silk_Cord_{rec['slug']}"
    cord_obj.data.materials.append(mats["cord"])
    cord_obj.parent = pivot

    return pivot


def _setup_camera(
    bpy: ModuleType,
    rec: dict[str, Any],
    camera_mode: str,
    *,
    is_turntable: bool,
) -> object:
    """Configure Cycles camera from ``leonardo_1498`` or ``axonometric_34`` preset."""
    from mathutils import Matrix, Vector

    preset_key = "axonometric_34" if camera_mode == "axonometric" else "leonardo_1498"
    preset = rec["presets"][preset_key]

    render = bpy.context.scene.render
    res_x = 1920 if is_turntable else 1440
    res_y = 1080 if is_turntable else 1800
    render.resolution_x = res_x
    render.resolution_y = res_y
    render.resolution_percentage = 100
    render.image_settings.file_format = "PNG"

    cam_data = bpy.data.cameras.new("Studio_Camera")
    pos = Vector(preset["position"])
    tgt = Vector(preset["target"])

    if preset.get("ortho"):
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = 2.85
        cam_obj = bpy.data.objects.new("Studio_Camera", cam_data)
        bpy.context.collection.objects.link(cam_obj)
        cam_obj.location = pos
        direction = (tgt - pos).normalized()
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    else:
        fov_deg = float(preset["fov_deg"])
        fov_rad = math.radians(fov_deg)
        cam_data.type = "PERSP"
        cam_data.angle_y = fov_rad
        cam_data.sensor_fit = "VERTICAL"

        leo = rec.get("leonardo_camera", {})
        sx = float(leo.get("shift_x", 0.0)) if camera_mode == "leonardo" else 0.0
        sy = float(leo.get("shift_y", 0.0)) if camera_mode == "leonardo" else 0.0

        cam_obj = bpy.data.objects.new("Studio_Camera", cam_data)
        bpy.context.collection.objects.link(cam_obj)

        if (abs(sx) > 1e-4 or abs(sy) > 1e-4) and leo.get("right") and leo.get("up"):
            # True architectural one-point perspective: preserve forward parallel planes,
            # displace eye along (-sx, -sy), and apply matching Blender frustum shift.
            r_vec = Vector(leo["right"]).normalized()
            u_vec = Vector(leo["up"]).normalized()
            f_vec = Vector(leo.get("forward") or (tgt - pos)).normalized()
            dist = max((tgt - pos).length, 0.5)
            pos_shifted = pos - r_vec * sx - u_vec * sy
            cam_obj.location = pos_shifted
            rot_m = Matrix((r_vec, u_vec, -f_vec)).transposed()
            cam_obj.rotation_euler = rot_m.to_euler()
            span_max = 2.0 * dist * math.tan(fov_rad * 0.5) * max(1.0, res_x / float(res_y))
            cam_data.shift_x = sx / span_max
            cam_data.shift_y = sy / span_max
        else:
            cam_obj.location = pos
            direction = (tgt - pos).normalized()
            cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    bpy.context.scene.camera = cam_obj
    return cam_obj


def _configure_cycles(bpy: ModuleType, samples: int) -> None:
    """Enable Cycles with denoising and automatic GPU/CPU fallback."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA", "HIP", "METAL"):
            prefs.compute_device_type = dev_type
            prefs.get_devices()
            if any(d.type == dev_type for d in prefs.devices):
                scene.cycles.device = "GPU"
                break
        else:
            scene.cycles.device = "CPU"
    except Exception:
        scene.cycles.device = "CPU"


def render_studio_plates(args: argparse.Namespace) -> None:
    """Execute Blender Cycles studio rendering for requested plates."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    scene_payload = json.loads(args.scene.read_text(encoding="utf-8"))
    by_num = {int(s["plate_num"]): s for s in scene_payload["solids"]}
    requested = [int(tok.strip()) for tok in args.plates.split(",") if tok.strip()]

    args.output_dir.mkdir(parents=True, exist_ok=True)
    preset_key = "axonometric_34" if args.camera == "axonometric" else "leonardo_1498"

    for pnum in requested:
        if pnum not in by_num:
            print(f"[SKIP] Plate {pnum:02d} not found in {args.scene}")
            continue
        rec = by_num[pnum]
        _clear_scene(bpy)
        mats = _build_bottega_materials(bpy)
        cam_z = float(rec["presets"][preset_key]["position"][2])
        leo_sy = float(rec.get("leonardo_camera", {}).get("shift_y", 0.0)) if args.camera == "leonardo" else 0.0
        include_bench = (cam_z - leo_sy) > -0.20
        _setup_chiaroscuro_lighting(bpy, mats, include_bench=include_bench)
        pivot = _create_polyhedron_objects(bpy, bmesh, rec, mats)
        _setup_camera(bpy, rec, args.camera, is_turntable=args.turntable > 0)
        _configure_cycles(bpy, args.samples)

        if args.turntable > 0:
            tt_dir = args.output_dir / f"plate_{pnum:02d}_{args.camera}_turntable"
            tt_dir.mkdir(parents=True, exist_ok=True)
            for idx in range(args.turntable):
                pivot.rotation_euler[2] = (2.0 * math.pi * idx) / float(args.turntable)
                out_file = tt_dir / f"frame_{idx:03d}.png"
                bpy.context.scene.render.filepath = str(out_file)
                bpy.ops.render.render(write_still=True)
        else:
            out_file = args.output_dir / f"plate_{pnum:02d}_{rec['catalog_slug']}_{rec['mode']}_{args.camera}.png"
            bpy.context.scene.render.filepath = str(out_file)
            bpy.ops.render.render(write_still=True)
            print(f"[RENDERED] {out_file}")


def main() -> int:
    """Entry point invoked inside Blender ``--background --python``."""
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    args = _parse_args(argv)
    render_studio_plates(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
