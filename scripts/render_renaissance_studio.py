r"""Blender 5.x Cycles Chiaroscuro Studio renderer for Leonardo's hand-crafted wooden polyhedra.

Reads ``docsrc/_static/leonardo_studio/studio_scene.json`` and renders still
plates or turntable frames with separate hand-crafted wooden pieces
(``edge_bars`` or ``face_boards``), lengthwise procedural boxwood/walnut woodgrain,
sawn miter end-grain, hardwood corner dowel pins, whittled suspension toggles,
knotted vermilion silk cord, and optional exploded assembly.

Usage::

    blender --background --python scripts/render_renaissance_studio.py -- \
        --plates 08,28,36 --camera leonardo --joinery edge_bars --samples 64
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
        choices=(
            "leonardo",
            "axonometric",
            "face_axis",
            "edge_axis",
            "vertex_axis",
            "joinery_detail",
        ),
        default="leonardo",
        help="Camera preset or axis-aligned snapshot mode.",
    )
    parser.add_argument(
        "--joinery",
        choices=("edge_bars", "face_boards", "monolithic"),
        default="edge_bars",
        help="Woodworking piece decomposition for hollow plates (default: edge_bars).",
    )
    parser.add_argument(
        "--explode",
        type=float,
        default=0.0,
        help="Radial explode distance in unit sphere coordinates to expose miter/bevel joinery.",
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=64,
        help="Cycles render samples per frame.",
    )
    parser.add_argument(
        "--res",
        type=int,
        default=0,
        help="Square render resolution N x N (default 0 preserves 1440x1800 still / 1920x1080 video).",
    )
    parser.add_argument(
        "--width",
        type=int,
        default=0,
        help="Explicit render width in pixels (paired with --height; overrides --res).",
    )
    parser.add_argument(
        "--height",
        type=int,
        default=0,
        help="Explicit render height in pixels (paired with --width; overrides --res).",
    )
    parser.add_argument(
        "--device",
        choices=("auto", "optix", "cuda", "cpu"),
        default="auto",
        help="Cycles compute device preference (default: auto).",
    )
    parser.add_argument(
        "--adaptive-threshold",
        type=float,
        default=0.025,
        help="Cycles adaptive sampling noise threshold (default: 0.025).",
    )
    parser.add_argument(
        "--max-bounces",
        type=int,
        default=8,
        help="Maximum Cycles ray bounces (default: 8).",
    )
    parser.add_argument(
        "--turntable",
        type=int,
        default=0,
        help="If > 0, render N turntable frames rotating around the vertical silk cord.",
    )
    parser.add_argument(
        "--loop-frames",
        type=int,
        default=0,
        help="If > 0, render N seamless looping axis-tour frames with gentle human motion.",
    )
    parser.add_argument(
        "--assembly-step",
        type=float,
        default=-1.0,
        help="If >= 0, render progressive bench assembly state at fractional piece progress.",
    )
    parser.add_argument(
        "--assembly-frames",
        type=int,
        default=0,
        help="If > 0, render N stop-motion piece-by-piece bench assembly video frames.",
    )
    parser.add_argument(
        "--frame-start",
        type=int,
        default=0,
        help="Inclusive 0-based start frame index for animation sequences.",
    )
    parser.add_argument(
        "--frame-end",
        type=int,
        default=-1,
        help="Inclusive 0-based end frame index (-1 renders through final frame).",
    )
    parser.add_argument(
        "--stride",
        type=int,
        default=1,
        help="Frame stride for animation sequences (default: 1).",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Skip rendering existing PNG outputs with size >= 4096 bytes.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=repo_default / "renders" / "renaissance_studio",
        help="Output directory for rendered PNG plates.",
    )
    return parser.parse_args(argv)


def _clear_scene(bpy: ModuleType) -> None:
    """Reset to an empty Blender scene."""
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
    """Create a simple Principled BSDF material."""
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


def _create_procedural_wood_material(
    bpy: ModuleType,
    name: str,
    *,
    light_rgb: tuple[float, float, float],
    dark_rgb: tuple[float, float, float],
    roughness: float = 0.36,
    coat_weight: float = 0.06,
    wave_scale: float = 6.5,
    bump_strength: float = 0.14,
    tone_seed: float = 0.5,
    grain_scale: float = 1.6,
    pore_scale: float = 160.0,
    bump_distance: float = 0.0004,
    ring_sharpness: float = 0.72,
) -> object:
    """Build crisp macro-scale lengthwise Object-space procedural woodgrain shader."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        return mat

    # Deterministic per-piece subtle warmth shift so adjacent sticks look individually planed
    gain = 0.88 + 0.24 * tone_seed
    warm = 0.96 + 0.08 * math.sin(tone_seed * 6.28318)
    c_light = (
        min(1.0, light_rgb[0] * gain * warm),
        min(1.0, light_rgb[1] * gain),
        min(1.0, light_rgb[2] * gain / warm),
        1.0,
    )
    c_mid = (
        0.5 * (c_light[0] + dark_rgb[0] * gain),
        0.5 * (c_light[1] + dark_rgb[1] * gain),
        0.5 * (c_light[2] + dark_rgb[2] * gain),
        1.0,
    )
    c_dark = (
        min(1.0, dark_rgb[0] * gain),
        min(1.0, dark_rgb[1] * gain),
        min(1.0, dark_rgb[2] * gain),
        1.0,
    )

    tex_coord = nodes.new("ShaderNodeTexCoord")

    # Primary growth rings oriented lengthwise along X
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (tone_seed * 4.7, tone_seed * 2.3, tone_seed * 1.9)
    mapping.inputs["Scale"].default_value = (
        0.35 * grain_scale,
        3.2 * grain_scale,
        3.2 * grain_scale,
    )
    links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    wave = nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.wave_profile = "SAW"
    wave.inputs["Scale"].default_value = wave_scale
    wave.inputs["Distortion"].default_value = 4.2
    wave.inputs["Detail"].default_value = 6.0
    wave.inputs["Detail Scale"].default_value = 2.0
    if "Detail Roughness" in wave.inputs:
        wave.inputs["Detail Roughness"].default_value = 0.62
    links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

    # High-frequency micro-fibers & open pores along X for macro sharpness
    fiber_map = nodes.new("ShaderNodeMapping")
    fiber_map.inputs["Location"].default_value = (tone_seed * 7.1, 0.0, tone_seed * 3.3)
    fiber_map.inputs["Scale"].default_value = (
        0.10 * grain_scale,
        6.5 * grain_scale,
        6.5 * grain_scale,
    )
    links.new(tex_coord.outputs["Object"], fiber_map.inputs["Vector"])

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = pore_scale
    noise.inputs["Detail"].default_value = 12.0
    noise.inputs["Roughness"].default_value = 0.72
    links.new(fiber_map.outputs["Vector"], noise.inputs["Vector"])

    # Color blend: 0.62 wave + 0.38 fiber_noise
    mul_wave_col = nodes.new("ShaderNodeMath")
    mul_wave_col.operation = "MULTIPLY"
    mul_wave_col.inputs[1].default_value = 0.62
    links.new(wave.outputs["Fac"], mul_wave_col.inputs[0])

    mul_noise_col = nodes.new("ShaderNodeMath")
    mul_noise_col.operation = "MULTIPLY"
    mul_noise_col.inputs[1].default_value = 0.38
    links.new(noise.outputs["Fac"], mul_noise_col.inputs[0])

    add_grain = nodes.new("ShaderNodeMath")
    add_grain.operation = "ADD"
    add_grain.use_clamp = True
    links.new(mul_wave_col.outputs["Value"], add_grain.inputs[0])
    links.new(mul_noise_col.outputs["Value"], add_grain.inputs[1])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = c_dark
    mid_el = ramp.color_ramp.elements.new(0.52)
    mid_el.color = c_mid
    ramp.color_ramp.elements[2].position = 0.82
    ramp.color_ramp.elements[2].color = c_light
    links.new(add_grain.outputs["Value"], ramp.inputs["Fac"])

    # Grain-mapped Roughness: pores stay matte while polished latewood catches crisp highlights
    base_r = min(0.75, max(0.24, roughness + (tone_seed - 0.5) * 0.08))
    rough_map = nodes.new("ShaderNodeMapRange")
    rough_map.clamp = True
    rough_map.inputs["From Min"].default_value = 0.0
    rough_map.inputs["From Max"].default_value = 1.0
    rough_map.inputs["To Min"].default_value = min(0.85, base_r + 0.14)
    rough_map.inputs["To Max"].default_value = max(0.18, base_r - 0.08)
    links.new(add_grain.outputs["Value"], rough_map.inputs["Value"])

    # Fine-pore bump blend: 0.75 fiber_noise + 0.25 wave at realistic 0.03-0.05 mm scale
    mul_wave_bmp = nodes.new("ShaderNodeMath")
    mul_wave_bmp.operation = "MULTIPLY"
    mul_wave_bmp.inputs[1].default_value = 1.0 - ring_sharpness if ring_sharpness < 0.5 else 0.25
    links.new(wave.outputs["Fac"], mul_wave_bmp.inputs[0])

    mul_noise_bmp = nodes.new("ShaderNodeMath")
    mul_noise_bmp.operation = "MULTIPLY"
    mul_noise_bmp.inputs[1].default_value = 0.75
    links.new(noise.outputs["Fac"], mul_noise_bmp.inputs[0])

    add_bump = nodes.new("ShaderNodeMath")
    add_bump.operation = "ADD"
    add_bump.use_clamp = True
    links.new(mul_noise_bmp.outputs["Value"], add_bump.inputs[0])
    links.new(mul_wave_bmp.outputs["Value"], add_bump.inputs[1])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = bump_distance
    links.new(add_bump.outputs["Value"], bump.inputs["Height"])

    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    _set_bsdf_input(bsdf, "Coat Weight", coat_weight)
    return mat


def _build_bottega_materials(bpy: ModuleType) -> dict[str, object]:
    """Construct the shared 1498 Milan Bottega non-piece materials."""
    return {
        "outer_frame": _create_procedural_wood_material(
            bpy,
            "Oiled_Boxwood_Base",
            light_rgb=(0.82, 0.65, 0.39),
            dark_rgb=(0.58, 0.41, 0.21),
            roughness=0.36,
            coat_weight=0.06,
            wave_scale=6.5,
            bump_strength=0.14,
            tone_seed=0.5,
            grain_scale=1.6,
            pore_scale=160.0,
            bump_distance=0.00035,
        ),
        "window_reveal": _create_procedural_wood_material(
            bpy,
            "Sawn_Boxwood_Reveal",
            light_rgb=(0.48, 0.33, 0.18),
            dark_rgb=(0.30, 0.19, 0.10),
            roughness=0.52,
            coat_weight=0.03,
            wave_scale=8.5,
            bump_strength=0.18,
            tone_seed=0.32,
            grain_scale=1.8,
            pore_scale=180.0,
            bump_distance=0.00045,
        ),
        "inner_frame": _create_procedural_wood_material(
            bpy,
            "Aged_Walnut_Inner",
            light_rgb=(0.24, 0.15, 0.08),
            dark_rgb=(0.13, 0.08, 0.04),
            roughness=0.58,
            coat_weight=0.04,
            wave_scale=6.0,
            bump_strength=0.15,
            tone_seed=0.25,
            grain_scale=1.5,
            pore_scale=150.0,
            bump_distance=0.0004,
        ),
        "end_grain": _create_procedural_wood_material(
            bpy,
            "HandPlaned_Miter_EndGrain",
            light_rgb=(0.44, 0.28, 0.14),
            dark_rgb=(0.24, 0.14, 0.06),
            roughness=0.62,
            coat_weight=0.02,
            wave_scale=14.0,
            bump_strength=0.24,
            tone_seed=0.45,
            grain_scale=2.8,
            pore_scale=240.0,
            bump_distance=0.0005,
        ),
        "biscuit": _create_procedural_wood_material(
            bpy,
            "Beech_Joinery_Biscuit",
            light_rgb=(0.36, 0.21, 0.10),
            dark_rgb=(0.20, 0.11, 0.05),
            roughness=0.48,
            coat_weight=0.03,
            wave_scale=18.0,
            bump_strength=0.20,
            tone_seed=0.42,
            grain_scale=4.2,
            pore_scale=260.0,
            bump_distance=0.0003,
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
            roughness=0.24,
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


def _piece_material_set(bpy: ModuleType, piece_idx: int, tone_seed: float, mats: dict[str, object]) -> list[object]:
    """Create a per-piece wood shader set aligned to [outer_face, window_reveal, inner_face, miter/seam]."""
    outer_mat = _create_procedural_wood_material(
        bpy,
        f"Boxwood_Piece_{piece_idx:02d}",
        light_rgb=(0.83, 0.66, 0.39),
        dark_rgb=(0.56, 0.39, 0.19),
        roughness=0.36,
        coat_weight=0.06,
        wave_scale=6.5,
        bump_strength=0.14,
        tone_seed=tone_seed,
        grain_scale=1.6,
        pore_scale=160.0,
        bump_distance=0.00035,
    )
    inner_mat = _create_procedural_wood_material(
        bpy,
        f"Walnut_Piece_{piece_idx:02d}",
        light_rgb=(0.30, 0.19, 0.10),
        dark_rgb=(0.16, 0.095, 0.045),
        roughness=0.55,
        coat_weight=0.04,
        wave_scale=6.0,
        bump_strength=0.15,
        tone_seed=(tone_seed + 0.17) % 1.0,
        grain_scale=1.5,
        pore_scale=150.0,
        bump_distance=0.0004,
    )
    return [outer_mat, mats["window_reveal"], inner_mat, mats["end_grain"]]


def _setup_chiaroscuro_lighting(
    bpy: ModuleType,
    mats: dict[str, object],
    *,
    include_bench: bool = True,
    bench_z: float = -1.55,
) -> None:
    """Create dark walnut backdrop and warm-window / parchment-fill / cool-rim lights."""
    scene = bpy.context.scene

    world = bpy.data.worlds.new("Milan_Bottega_World")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (0.024, 0.019, 0.014, 1.0)
        bg.inputs["Strength"].default_value = 0.72
    scene.world = world

    if include_bench:
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=2.6, depth=0.06, location=(0.0, 0.0, bench_z))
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

    add_area_light("North_Window_Key", (3.6, -4.2, 4.4), (0.0, 0.0, 0.0), 305.0, (1.0, 0.91, 0.78), 2.4)
    add_area_light("Parchment_Fill", (-4.4, -2.5, 1.4), (0.0, 0.0, 0.0), 98.0, (0.96, 0.89, 0.76), 3.6)
    add_area_light("Dusk_Rim", (-2.6, 4.8, 2.8), (0.0, 0.0, 0.1), 125.0, (0.66, 0.80, 1.0), 1.8)


def _create_grain_aligned_piece_object(
    bpy: ModuleType,
    bmesh: ModuleType,
    piece: dict[str, Any],
    piece_idx: int,
    mats: dict[str, object],
    *,
    explode: float,
    parent: object,
) -> object:
    """Create a separate beveled Blender object oriented so local +X follows ``grain_axis``."""
    from mathutils import Matrix, Vector

    e_x = Vector(piece["grain_axis"]).normalized()
    ref_up = Vector((0.0, 0.0, 1.0)) if abs(e_x.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    e_y = ref_up.cross(e_x).normalized()
    e_z = e_x.cross(e_y).normalized()
    rot_m = Matrix((e_x, e_y, e_z)).transposed()
    inv_rot = rot_m.inverted()

    origin = Vector(piece["centroid"])
    exp_vec = Vector(piece["explode_dir"]) * float(explode)

    mesh_data = bpy.data.meshes.new(f"Mesh_{piece['id']}")
    mat_slots = _piece_material_set(bpy, piece_idx, float(piece["tone_seed"]), mats)
    for m in mat_slots:
        mesh_data.materials.append(m)

    role_map = {
        "outer_face": 0,
        "window_reveal": 1,
        "inner_face": 2,
        "miter_end_grain": 3,
        "dihedral_seam": 3,
    }

    bm = bmesh.new()
    verts = [bm.verts.new(inv_rot @ (Vector(v) - origin)) for v in piece["vertices"]]
    bm.verts.ensure_lookup_table()
    roles = piece["face_roles"]
    for fi, face_indices in enumerate(piece["faces"]):
        face = bm.faces.new([verts[idx] for idx in face_indices])
        face.material_index = role_map.get(roles[fi], 0)
    bm.normal_update()
    bm.to_mesh(mesh_data)
    bm.free()

    piece_obj = bpy.data.objects.new(f"Wood_{piece['id']}", mesh_data)
    bpy.context.collection.objects.link(piece_obj)
    piece_obj.location = origin + exp_vec
    piece_obj.rotation_euler = rot_m.to_euler()
    piece_obj.parent = parent

    bevel = piece_obj.modifiers.new(name="HandBevel", type="BEVEL")
    bevel.width = 0.0038
    bevel.segments = 2
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(24.0)
    _zero_flat_shadow_terminator(piece_obj)
    return piece_obj


def _zero_flat_shadow_terminator(obj: object) -> None:
    """Zero shadow terminator offsets on flat wooden meshes to prevent dark polygon pops."""
    for target in (obj, getattr(obj, "cycles", None)):
        if target is None:
            continue
        if hasattr(target, "shadow_terminator_geometry_offset"):
            target.shadow_terminator_geometry_offset = 0.0
        if hasattr(target, "shadow_terminator_shading_offset"):
            target.shadow_terminator_shading_offset = 0.0


def _create_polyhedron_objects(
    bpy: ModuleType,
    bmesh: ModuleType,
    rec: dict[str, Any],
    mats: dict[str, object],
    *,
    joinery_mode: str,
    explode: float,
) -> tuple[object, list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Build suspended wooden joinery pieces, treenail pins, toggle bar, and knotted silk cord."""
    from mathutils import Vector

    pivot = bpy.data.objects.new(f"Suspended_{rec['slug']}", None)
    bpy.context.collection.objects.link(pivot)

    piece_records: list[dict[str, Any]] = []
    pin_records: list[dict[str, Any]] = []
    cord_records: list[dict[str, Any]] = []

    joinery = rec.get("joinery")
    use_multi_piece = bool(joinery and joinery_mode in {"edge_bars", "face_boards"})

    if use_multi_piece:
        pieces = joinery[joinery_mode]
        for idx, piece in enumerate(pieces):
            piece_obj = _create_grain_aligned_piece_object(
                bpy,
                bmesh,
                piece,
                idx,
                mats,
                explode=explode,
                parent=pivot,
            )
            piece_records.append(
                {
                    "obj": piece_obj,
                    "step": int(piece.get("assembly_step", idx + 1)),
                    "base_loc": Vector(piece["centroid"]),
                    "explode_dir": Vector(piece["explode_dir"]),
                }
            )
        biscuit_list = joinery.get("vertex_biscuits", [])
        b_key = "seat_step_boards" if joinery_mode == "face_boards" else "seat_step_bars"
        # Add one round hardwood biscuit per vertex joint, perpendicular to inner-to-outer edge
        for bisc in biscuit_list:
            c_pt = Vector(bisc["center"]) + Vector(bisc["explode_dir"]) * (float(explode) * 0.90)
            ax = Vector(bisc["axis"]).normalized()
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=48,
                radius=float(bisc["radius"]),
                depth=float(bisc["thickness"]),
                location=c_pt,
            )
            b_obj = bpy.context.active_object
            b_obj.name = f"Biscuit_{bisc['id']}"
            b_obj.rotation_euler = ax.to_track_quat("Z", "Y").to_euler()
            b_obj.data.materials.append(mats["biscuit"])
            b_obj.parent = pivot
            bevel = b_obj.modifiers.new(name="BiscuitBevel", type="BEVEL")
            bevel.width = 0.0012
            bevel.segments = 1
            bevel.limit_method = "ANGLE"
            bevel.angle_limit = math.radians(30.0)
            _zero_flat_shadow_terminator(b_obj)
            pin_records.append(
                {
                    "obj": b_obj,
                    "step": int(bisc.get(b_key, 1)),
                    "base_loc": Vector(bisc["center"]),
                    "explode_dir": Vector(bisc["explode_dir"]),
                }
            )
    else:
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
        _zero_flat_shadow_terminator(poly_obj)

    susp = rec["suspension"]
    if susp.get("crossbar"):
        # Hand-whittled wooden toggle bar spanning top face aperture + vermilion silk lashing knot
        s_pt = Vector(susp["crossbar"]["start"])
        e_pt = Vector(susp["crossbar"]["end"])
        vec = e_pt - s_pt
        mid = (s_pt + e_pt) * 0.5
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=16,
            radius=float(susp["crossbar"]["radius"]) * 1.15,
            depth=vec.length * 0.96,
            location=mid,
        )
        bar_obj = bpy.context.active_object
        bar_obj.name = f"ToggleBar_{rec['slug']}"
        bar_obj.rotation_euler = vec.normalized().to_track_quat("Z", "Y").to_euler()
        bar_obj.data.materials.append(mats["inner_frame"])
        bar_obj.parent = pivot
        cord_records.append({"obj": bar_obj, "base_loc": bar_obj.location.copy()})

        # Knotted silk collar around toggle bar midpoint
        bpy.ops.mesh.primitive_torus_add(
            major_radius=float(susp["crossbar"]["radius"]) * 1.38,
            minor_radius=0.0068,
            major_segments=24,
            minor_segments=12,
            location=(float(mid.x), float(mid.y), float(mid.z)),
            rotation=(0.0, math.radians(90.0), 0.0),
        )
        knot_obj = bpy.context.active_object
        knot_obj.name = f"SilkKnot_{rec['slug']}"
        knot_obj.data.materials.append(mats["cord"])
        knot_obj.parent = pivot
        cord_records.append({"obj": knot_obj, "base_loc": knot_obj.location.copy()})
        cord_start_z = float(mid.z) + float(susp["crossbar"]["radius"]) * 1.38
    else:
        # Vertex-hung solid keeps a tiny hammered brass eyelet ring at +Z apex
        eye_c = susp["eyelet_center"]
        bpy.ops.mesh.primitive_torus_add(
            major_radius=float(susp["eyelet_radius"]) * 0.85,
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
        cord_records.append({"obj": eye_obj, "base_loc": eye_obj.location.copy()})
        cord_start_z = float(susp["cord_bottom"][2])

    c_top = susp["cord_top"]
    c_len = float(c_top[2]) - cord_start_z
    c_mid_z = cord_start_z + c_len * 0.5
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
    cord_records.append({"obj": cord_obj, "base_loc": cord_obj.location.copy()})

    return pivot, piece_records, pin_records, cord_records


def _resolve_camera_spec(rec: dict[str, Any], camera_mode: str) -> dict[str, Any]:
    """Resolve preset or study-tour stop dictionary for ``camera_mode``."""
    if camera_mode == "axonometric":
        return dict(rec["presets"]["axonometric_34"])
    if camera_mode == "leonardo":
        return dict(rec["presets"]["leonardo_1498"])
    return dict(rec["study_tour"]["by_key"][camera_mode])


def _smootherstep(p: float) -> float:
    """Quintic C2 smootherstep on ``[0, 1]``."""
    t = max(0.0, min(1.0, p))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def _compute_loop_frame_state(
    stops: list[dict[str, Any]],
    total_frames: int,
    frame_idx: int,
) -> tuple[object, object, float, float, float]:
    """Compute seamless periodic camera + model sway state at ``frame_idx``."""
    from mathutils import Quaternion, Vector

    total_sec = sum(float(s.get("hold_sec", 3.0)) + float(s.get("move_sec", 1.9)) for s in stops)
    t_cur = (frame_idx / float(max(total_frames, 1))) * total_sec

    acc = 0.0
    cur_idx = 0
    in_move = False
    local_frac = 0.0
    for idx, s in enumerate(stops):
        h_sec = float(s.get("hold_sec", 3.0))
        m_sec = float(s.get("move_sec", 1.9))
        if t_cur < acc + h_sec:
            cur_idx = idx
            in_move = False
            local_frac = (t_cur - acc) / max(h_sec, 1e-6)
            break
        acc += h_sec
        if t_cur < acc + m_sec:
            cur_idx = idx
            in_move = True
            local_frac = (t_cur - acc) / max(m_sec, 1e-6)
            break
        acc += m_sec

    s0 = stops[cur_idx]
    s1 = stops[(cur_idx + 1) % len(stops)]
    blend = _smootherstep(local_frac) if in_move else 0.0

    pos0, tgt0 = Vector(s0["position"]), Vector(s0["target"])
    pos1, tgt1 = Vector(s1["position"]), Vector(s1["target"])
    off0, off1 = pos0 - tgt0, pos1 - tgt1
    len0, len1 = max(off0.length, 0.2), max(off1.length, 0.2)
    dir0, dir1 = off0.normalized(), off1.normalized()

    q_step = dir0.rotation_difference(dir1)
    q_cur = Quaternion().slerp(q_step, blend)
    dir_cur = (q_cur @ dir0).normalized()
    len_cur = len0 + (len1 - len0) * blend
    tgt_cur = tgt0.lerp(tgt1, blend)
    fov_cur = float(s0.get("fov_deg", 34.0)) + (float(s1.get("fov_deg", 34.0)) - float(s0.get("fov_deg", 34.0))) * blend

    # Periodic integer harmonics guarantee zero-seam closure across frame N-1 -> 0
    phase = 2.0 * math.pi * (frame_idx / float(max(total_frames, 1)))
    dwell_env = 0.0 if in_move else math.sin(math.pi * local_frac)
    amp = 0.35 + 0.65 * dwell_env

    z_up = Vector((0.0, 0.0, 1.0))
    right_ax = dir_cur.cross(z_up)
    if right_ax.length < 1e-5:
        right_ax = Vector((1.0, 0.0, 0.0))
    else:
        right_ax.normalize()
    local_up = right_ax.cross(dir_cur).normalized()

    yaw_rad = math.radians(1.1) * math.sin(3.0 * phase) * amp
    pitch_rad = math.radians(0.7) * math.cos(2.0 * phase) * amp
    dist_scale = 0.014 * math.sin(4.0 * phase) * amp
    tgt_bias_z = 0.008 * math.sin(2.0 * phase) * dwell_env

    q_yaw = Quaternion(z_up, yaw_rad)
    q_pitch = Quaternion(right_ax, pitch_rad)
    dir_cur = (q_pitch @ (q_yaw @ dir_cur)).normalized()
    len_cur *= 1.0 + dist_scale
    tgt_cur = tgt_cur + local_up * tgt_bias_z

    pos_cur = tgt_cur + dir_cur * len_cur
    sway_y = 0.012 * math.sin(2.0 * phase)
    sway_x = 0.008 * math.cos(3.0 * phase)
    return pos_cur, tgt_cur, fov_cur, sway_x, sway_y


def _setup_camera(
    bpy: ModuleType,
    rec: dict[str, Any],
    camera_mode: str,
    *,
    is_turntable: bool,
    explode: float,
    res: int = 0,
    width: int = 0,
    height: int = 0,
) -> tuple[object, object]:
    """Configure Cycles camera from preset or ``study_tour`` axis view."""
    from mathutils import Matrix, Vector

    preset = _resolve_camera_spec(rec, camera_mode)

    render = bpy.context.scene.render
    if width > 0 and height > 0:
        res_x, res_y = width, height
    elif res > 0:
        res_x, res_y = res, res
    elif is_turntable:
        res_x, res_y = 1920, 1080
    else:
        res_x, res_y = 1440, 1800
    render.resolution_x = res_x
    render.resolution_y = res_y
    render.resolution_percentage = 100
    render.image_settings.file_format = "PNG"

    cam_data = bpy.data.cameras.new("Studio_Camera")
    pos = Vector(preset["position"])
    tgt = Vector(preset["target"])

    if preset.get("ortho"):
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = 2.85 + float(explode) * 2.2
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
            r_vec = Vector(leo["right"]).normalized()
            u_vec = Vector(leo["up"]).normalized()
            f_vec = Vector(leo.get("forward") or (tgt - pos)).normalized()
            dist = max((tgt - pos).length, 0.5)
            cam_obj.location = pos - r_vec * sx - u_vec * sy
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
    return cam_obj, cam_data


def _configure_cycles_device(bpy: ModuleType, device: str = "auto") -> str:
    """Configure Cycles compute device (`auto`, `optix`, `cuda`, `hip`, `metal`, or `cpu`).

    When a GPU backend is detected, enables GPU-only execution (disabling CPU
    devices so the GPU never stalls on slower CPU tiles) and GPU OIDN.
    """
    scene = bpy.context.scene
    req = (device or "auto").strip().lower()
    if req == "cpu":
        scene.cycles.device = "CPU"
        print("[cycles] Compute device: CPU (requested)", flush=True)
        return "CPU"

    backends = ("OPTIX", "CUDA", "HIP", "METAL") if req == "auto" else (req.upper(),)
    try:
        cycles_addon = bpy.context.preferences.addons.get("cycles")
        prefs = cycles_addon.preferences if cycles_addon is not None else None
    except (AttributeError, KeyError, RuntimeError, TypeError):
        prefs = None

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
                    names = ", ".join(d.name for d in gpu_devs)
                    print(f"[cycles] Compute device: GPU ({dev_type}) -> {names}", flush=True)
                    return dev_type
            except (AttributeError, KeyError, RuntimeError, TypeError, ValueError) as exc:
                print(f"[cycles] Backend {dev_type} unavailable: {exc}", flush=True)

    if req != "auto":
        raise RuntimeError(
            f"[cycles] Requested GPU backend '{req}' unavailable — refusing silent CPU fallback."
        )

    scene.cycles.device = "CPU"
    print(f"[cycles] Compute device: CPU (fallback from '{req}')", flush=True)
    return "CPU"


def _configure_cycles(
    bpy: ModuleType,
    samples: int,
    max_bounces: int = 8,
    *,
    device: str = "auto",
    adaptive_threshold: float = 0.025,
) -> None:
    """Enable Cycles with adaptive sampling, OIDN albedo+normal denoising, and GPU-only routing."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    _configure_cycles_device(bpy, device=device)

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = adaptive_threshold
    scene.cycles.adaptive_min_samples = min(24, max(16, samples // 2))
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.cycles.use_animated_seed = True
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True

    scene.cycles.use_denoising = True
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"

    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.cycles.filter_width = 1.5

    scene.cycles.max_bounces = max_bounces
    scene.cycles.diffuse_bounces = min(max_bounces, 4)
    scene.cycles.glossy_bounces = min(max_bounces, 4)
    scene.cycles.sample_clamp_direct = 18.0
    scene.cycles.sample_clamp_indirect = 10.0
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False

    scene.render.use_persistent_data = True
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Base Contrast"


def _apply_assembly_progress(
    piece_records: list[dict[str, Any]],
    pin_records: list[dict[str, Any]],
    cord_records: list[dict[str, Any]],
    progress: float,
    *,
    explode: float = 0.0,
) -> None:
    """Show/seat pieces ``1..progress`` along bench assembly order, sliding the arriving piece in."""
    from mathutils import Vector

    n_total = len(piece_records)
    whole = int(math.floor(progress))
    frac = progress - float(whole)

    for p in piece_records:
        step = int(p["step"])
        obj = p["obj"]
        if step <= whole:
            obj.hide_render = False
            obj.hide_viewport = False
            obj.location = p["base_loc"] + p["explode_dir"] * float(explode)
        elif step == whole + 1 and frac > 1e-4 and step <= n_total:
            obj.hide_render = False
            obj.hide_viewport = False
            off = (1.0 - _smootherstep(frac)) * 0.42
            obj.location = p["base_loc"] + p["explode_dir"] * (float(explode) + off)
        else:
            obj.hide_render = True
            obj.hide_viewport = True

    for pn in pin_records:
        pstep = int(pn["step"])
        obj = pn["obj"]
        if pstep <= whole:
            obj.hide_render = False
            obj.hide_viewport = False
            obj.location = pn["base_loc"] + pn["explode_dir"] * (float(explode) * 0.90)
        elif pstep == whole + 1 and frac > 1e-4 and whole < n_total:
            obj.hide_render = False
            obj.hide_viewport = False
            off = (1.0 - _smootherstep(frac)) * 0.42
            obj.location = pn["base_loc"] + pn["explode_dir"] * (float(explode) * 0.90 + off)
        else:
            obj.hide_render = True
            obj.hide_viewport = True

    cord_visible = progress > float(n_total) + 1e-4
    c_frac = max(0.0, min(1.0, progress - float(n_total)))
    z_lift = (1.0 - _smootherstep(c_frac)) * 0.48
    for c in cord_records:
        obj = c["obj"]
        obj.hide_render = not cord_visible
        obj.hide_viewport = not cord_visible
        if cord_visible:
            obj.location = c["base_loc"] + Vector((0.0, 0.0, z_lift))


def render_studio_plates(args: argparse.Namespace) -> None:
    """Execute Blender Cycles studio rendering for requested plates."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector

    scene_payload = json.loads(args.scene.read_text(encoding="utf-8"))
    by_num = {int(s["plate_num"]): s for s in scene_payload["solids"]}
    requested = [int(tok.strip()) for tok in args.plates.split(",") if tok.strip()]

    args.output_dir.mkdir(parents=True, exist_ok=True)

    for pnum in requested:
        if pnum not in by_num:
            print(f"[SKIP] Plate {pnum:02d} not found in {args.scene}")
            continue
        rec = by_num[pnum]
        _clear_scene(bpy)
        mats = _build_bottega_materials(bpy)
        cam_spec = _resolve_camera_spec(rec, args.camera)
        cam_z = float(cam_spec["position"][2])
        leo_sy = (
            float(rec.get("leonardo_camera", {}).get("shift_y", 0.0))
            if args.camera == "leonardo"
            else 0.0
        )
        is_bench_assembly = args.assembly_step >= 0.0 or args.assembly_frames > 0
        include_bench = True if (args.loop_frames > 0 or is_bench_assembly) else (cam_z - leo_sy) > -0.20
        min_v_z = min(float(v[2]) for v in rec["mesh"]["vertices"])
        bench_z = (min_v_z - 0.031) if is_bench_assembly else -1.55
        _setup_chiaroscuro_lighting(bpy, mats, include_bench=include_bench, bench_z=bench_z)
        pivot, piece_records, pin_records, cord_records = _create_polyhedron_objects(
            bpy,
            bmesh,
            rec,
            mats,
            joinery_mode=args.joinery,
            explode=args.explode,
        )
        cam_obj, cam_data = _setup_camera(
            bpy,
            rec,
            args.camera,
            is_turntable=(args.turntable > 0 or args.loop_frames > 0 or args.assembly_frames > 0),
            explode=args.explode,
            res=args.res,
            width=args.width,
            height=args.height,
        )
        _configure_cycles(
            bpy,
            args.samples,
            max_bounces=args.max_bounces,
            device=args.device,
            adaptive_threshold=args.adaptive_threshold,
        )

        suffix_parts = [args.camera]
        if rec.get("joinery") and args.joinery != "monolithic":
            suffix_parts.append(args.joinery)
        if args.explode > 1e-4:
            suffix_parts.append("exploded")
        suffix = "_".join(suffix_parts)

        def _is_done(path: Path) -> bool:
            return args.resume and path.is_file() and path.stat().st_size >= 4096

        def _frame_range(n_frames: int) -> range:
            f_start = max(0, args.frame_start)
            f_end = (n_frames - 1) if args.frame_end < 0 else min(n_frames - 1, args.frame_end)
            step = max(1, args.stride)
            return range(f_start, f_end + 1, step)

        if args.assembly_frames > 0:
            asm_dir = args.output_dir / f"plate_{pnum:02d}_{suffix}_assembly"
            asm_dir.mkdir(parents=True, exist_ok=True)
            n_total = len(piece_records)
            n_frames = args.assembly_frames
            cam_data.type = "PERSP"
            cam_data.shift_x = 0.0
            cam_data.shift_y = 0.0
            cam_data.sensor_fit = "VERTICAL"
            cam_data.angle_y = math.radians(34.0)
            base_pos = Vector((3.35, -3.55, 2.35))
            tgt_pt = Vector((0.0, 0.0, -0.04))
            base_az = math.atan2(base_pos.y, base_pos.x)
            rad_xy = math.hypot(base_pos.x, base_pos.y)
            half_arc = math.radians(14.0)

            for idx in _frame_range(n_frames):
                out_file = asm_dir / f"frame_{idx:04d}.png"
                if _is_done(out_file):
                    continue
                u = idx / float(max(n_frames - 1, 1))
                if u <= 0.86:
                    progress = (u / 0.86) * float(n_total)
                elif u <= 0.94:
                    progress = float(n_total) + (u - 0.86) / 0.08
                else:
                    progress = float(n_total) + 1.0
                _apply_assembly_progress(
                    piece_records,
                    pin_records,
                    cord_records,
                    progress,
                    explode=args.explode,
                )
                az = base_az - half_arc + (2.0 * half_arc) * _smootherstep(u)
                pos_f = Vector((rad_xy * math.cos(az), rad_xy * math.sin(az), base_pos.z))
                cam_obj.location = pos_f
                cam_obj.rotation_euler = (tgt_pt - pos_f).normalized().to_track_quat("-Z", "Y").to_euler()
                t0 = time.perf_counter()
                bpy.context.scene.render.filepath = str(out_file)
                bpy.ops.render.render(write_still=True)
                print(f"[p{pnum:02d}] {out_file.name} -> {time.perf_counter() - t0:.2f}s", flush=True)
            print(f"[ASSEMBLY_RENDERED] {asm_dir} ({n_frames} frames)", flush=True)
        elif args.loop_frames > 0:
            loop_dir = args.output_dir / f"plate_{pnum:02d}_{suffix}_loop"
            loop_dir.mkdir(parents=True, exist_ok=True)
            stops = rec["study_tour"]["stops"]
            bench_obj = bpy.data.objects.get("Bottega_Bench")
            cam_data.type = "PERSP"
            cam_data.shift_x = 0.0
            cam_data.shift_y = 0.0
            cam_data.sensor_fit = "VERTICAL"
            for idx in _frame_range(args.loop_frames):
                out_file = loop_dir / f"frame_{idx:04d}.png"
                if _is_done(out_file):
                    continue
                pos_f, tgt_f, fov_f, sway_x, sway_y = _compute_loop_frame_state(
                    stops, args.loop_frames, idx
                )
                cam_obj.location = pos_f
                cam_obj.rotation_euler = (tgt_f - pos_f).normalized().to_track_quat("-Z", "Y").to_euler()
                cam_data.angle_y = math.radians(fov_f)
                pivot.rotation_euler = (sway_x, sway_y, 0.0)
                if bench_obj is not None:
                    bench_obj.hide_render = pos_f[2] <= -0.20
                t0 = time.perf_counter()
                bpy.context.scene.render.filepath = str(out_file)
                bpy.ops.render.render(write_still=True)
                print(f"[p{pnum:02d}] {out_file.name} -> {time.perf_counter() - t0:.2f}s", flush=True)
            print(f"[LOOP_RENDERED] {loop_dir} ({args.loop_frames} frames)", flush=True)
        elif args.turntable > 0:
            tt_dir = args.output_dir / f"plate_{pnum:02d}_{suffix}_turntable"
            tt_dir.mkdir(parents=True, exist_ok=True)
            for idx in _frame_range(args.turntable):
                out_file = tt_dir / f"frame_{idx:04d}.png"
                if _is_done(out_file):
                    continue
                pivot.rotation_euler[2] = (2.0 * math.pi * idx) / float(args.turntable)
                t0 = time.perf_counter()
                bpy.context.scene.render.filepath = str(out_file)
                bpy.ops.render.render(write_still=True)
                print(f"[p{pnum:02d}] {out_file.name} -> {time.perf_counter() - t0:.2f}s", flush=True)
            print(f"[TURNTABLE_RENDERED] {tt_dir} ({args.turntable} frames)", flush=True)
        elif args.assembly_step >= 0.0:
            _apply_assembly_progress(
                piece_records,
                pin_records,
                cord_records,
                args.assembly_step,
                explode=args.explode,
            )
            step_code = int(round(args.assembly_step * 10.0))
            out_file = args.output_dir / f"plate_{pnum:02d}_{rec['catalog_slug']}_{rec['mode']}_build_{step_code:03d}.png"
            if not _is_done(out_file):
                t0 = time.perf_counter()
                bpy.context.scene.render.filepath = str(out_file)
                bpy.ops.render.render(write_still=True)
                print(f"[RENDERED] {out_file} -> {time.perf_counter() - t0:.2f}s", flush=True)
            else:
                print(f"[RESUME_SKIP] {out_file}", flush=True)
        else:
            out_file = args.output_dir / f"plate_{pnum:02d}_{rec['catalog_slug']}_{rec['mode']}_{suffix}.png"
            if not _is_done(out_file):
                t0 = time.perf_counter()
                bpy.context.scene.render.filepath = str(out_file)
                bpy.ops.render.render(write_still=True)
                print(f"[RENDERED] {out_file} -> {time.perf_counter() - t0:.2f}s", flush=True)
            else:
                print(f"[RESUME_SKIP] {out_file}", flush=True)


def main() -> int:
    """Entry point invoked inside Blender ``--background --python``."""
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    args = _parse_args(argv)
    render_studio_plates(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
