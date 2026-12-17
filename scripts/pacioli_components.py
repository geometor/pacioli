"""Reusable Blender components for Pacioli's 60 wooden & pasteboard polyhedra.

Provides modular Cycles/Principled BSDF materials (including 1498 handmade rag
pasteboard with hand-crafted edge seams, oiled boxwood, warm inner walnut,
beech vertex biscuits, black amber beads, and vermilion silk cord), per-plate
component builders, and an Asset-Library `.blend` exporter.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import math
from pathlib import Path
from types import ModuleType
from typing import Any


def set_bsdf_input(bsdf: object, name: str, value: object) -> None:
    """Set a Principled BSDF input socket safely across Blender 4.x/5.x versions."""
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
        set_bsdf_input(bsdf, "Base Color", base_color)
        set_bsdf_input(bsdf, "Roughness", roughness)
        set_bsdf_input(bsdf, "Metallic", metallic)
        set_bsdf_input(bsdf, "Coat Weight", coat_weight)
        set_bsdf_input(bsdf, "Sheen Weight", sheen_weight)
    return mat


def create_procedural_wood_material(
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
    bump_distance: float = 0.00025,
    ring_sharpness: float = 0.72,
    end_grain_rings: bool = False,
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

    gain = 0.88 + 0.24 * tone_seed
    warm = 0.96 + 0.08 * math.sin(tone_seed * 6.28318)
    c_light = (
        min(1.0, light_rgb[0] * gain * warm),
        min(1.0, light_rgb[1] * gain),
        min(1.0, light_rgb[2] * gain / warm),
        1.0,
    )
    c_mid = (
        min(1.0, 0.5 * (c_light[0] + dark_rgb[0] * gain)),
        min(1.0, 0.5 * (c_light[1] + dark_rgb[1] * gain)),
        min(1.0, 0.5 * (c_light[2] + dark_rgb[2] * gain)),
        1.0,
    )
    c_dark = (
        min(1.0, dark_rgb[0] * gain),
        min(1.0, dark_rgb[1] * gain),
        min(1.0, dark_rgb[2] * gain),
        1.0,
    )

    tex_coord = nodes.new("ShaderNodeTexCoord")

    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (tone_seed * 4.7, tone_seed * 2.3, tone_seed * 1.9)
    mapping.inputs["Scale"].default_value = (
        0.35 * grain_scale,
        3.2 * grain_scale,
        3.2 * grain_scale,
    )
    links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    wave = nodes.new("ShaderNodeTexWave")
    if end_grain_rings:
        wave.wave_type = "RINGS"
        wave.rings_direction = "X"
    else:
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

    base_r = min(0.75, max(0.24, roughness + (tone_seed - 0.5) * 0.08))
    rough_map = nodes.new("ShaderNodeMapRange")
    rough_map.clamp = True
    rough_map.inputs["From Min"].default_value = 0.0
    rough_map.inputs["From Max"].default_value = 1.0
    rough_map.inputs["To Min"].default_value = min(0.85, base_r + 0.14)
    rough_map.inputs["To Max"].default_value = max(0.18, base_r - 0.08)
    links.new(add_grain.outputs["Value"], rough_map.inputs["Value"])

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
    set_bsdf_input(bsdf, "Coat Weight", coat_weight)
    return mat


def create_pasteboard_material(
    bpy: ModuleType,
    name: str,
    *,
    light_rgb: tuple[float, float, float] = (0.85, 0.78, 0.66),
    dark_rgb: tuple[float, float, float] = (0.72, 0.63, 0.49),
    roughness: float = 0.84,
    coat_weight: float = 0.0,
    bump_strength: float = 0.14,
    bump_distance: float = 0.00025,
    fiber_scale: float = 85.0,
    ao_tint: tuple[float, float, float] = (0.56, 0.46, 0.32),
) -> object:
    """Create a 1498 handmade rag pasteboard (cartone) or gummed seam shader."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        return mat

    tex_coord = nodes.new("ShaderNodeTexCoord")

    # Broad organic brush/sizing wash mottling across pasted sheets
    wash = nodes.new("ShaderNodeTexNoise")
    wash.inputs["Scale"].default_value = 3.2
    wash.inputs["Detail"].default_value = 5.0
    wash.inputs["Roughness"].default_value = 0.65
    links.new(tex_coord.outputs["Object"], wash.inputs["Vector"])

    # Fine handmade linen/cotton rag pulp fibers
    pulp = nodes.new("ShaderNodeTexNoise")
    pulp.inputs["Scale"].default_value = fiber_scale
    pulp.inputs["Detail"].default_value = 12.0
    pulp.inputs["Roughness"].default_value = 0.78
    links.new(tex_coord.outputs["Object"], pulp.inputs["Vector"])

    mix_fac = nodes.new("ShaderNodeMath")
    mix_fac.operation = "MULTIPLY_ADD"
    mix_fac.inputs[1].default_value = 0.62
    mix_fac.use_clamp = True
    links.new(wash.outputs["Fac"], mix_fac.inputs[0])

    mul_pulp = nodes.new("ShaderNodeMath")
    mul_pulp.operation = "MULTIPLY"
    mul_pulp.inputs[1].default_value = 0.38
    links.new(pulp.outputs["Fac"], mul_pulp.inputs[0])
    links.new(mul_pulp.outputs["Value"], mix_fac.inputs[2])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*dark_rgb, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (*light_rgb, 1.0)
    links.new(mix_fac.outputs["Value"], ramp.inputs["Fac"])

    # Subtle Ambient Occlusion crease patina near vertices and mitered joints
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.035

    ao_mix = nodes.new("ShaderNodeMix")
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MIX"
    ao_mix.inputs["Factor"].default_value = 1.0
    links.new(ao.outputs["AO"], ao_mix.inputs["Factor"])
    ao_mix.inputs["A"].default_value = (*ao_tint, 1.0)
    links.new(ramp.outputs["Color"], ao_mix.inputs["B"])

    rough_map = nodes.new("ShaderNodeMapRange")
    rough_map.clamp = True
    rough_map.inputs["From Min"].default_value = 0.0
    rough_map.inputs["From Max"].default_value = 1.0
    rough_map.inputs["To Min"].default_value = min(0.95, roughness + 0.06)
    rough_map.inputs["To Max"].default_value = max(0.30, roughness - 0.08)
    links.new(pulp.outputs["Fac"], rough_map.inputs["Value"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = bump_distance
    links.new(pulp.outputs["Fac"], bump.inputs["Height"])

    links.new(ao_mix.outputs["Result"], bsdf.inputs["Base Color"])
    links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf_input(bsdf, "Coat Weight", coat_weight)
    return mat


def build_bottega_materials(bpy: ModuleType, *, wood_variants: int = 8) -> dict[str, Any]:
    """Construct shared wood, handmade pasteboard, seam, and rigging materials.

    Interior reveal and walnut shades are calibrated for sunlit lime-plaster rooms
    so inner joinery and vertex biscuits stay clearly discernible without crushing.
    """
    outer_frame = create_procedural_wood_material(
        bpy,
        "Oiled_Boxwood_Base",
        light_rgb=(0.48, 0.25, 0.062),
        dark_rgb=(0.26, 0.12, 0.025),
        roughness=0.33,
        coat_weight=0.14,
        wave_scale=6.5,
        bump_strength=0.14,
        tone_seed=0.5,
        grain_scale=1.6,
        pore_scale=160.0,
    )
    window_reveal = create_procedural_wood_material(
        bpy,
        "Sawn_Boxwood_Reveal",
        light_rgb=(0.36, 0.18, 0.045),
        dark_rgb=(0.20, 0.09, 0.020),
        roughness=0.46,
        coat_weight=0.05,
        wave_scale=8.5,
        bump_strength=0.17,
        tone_seed=0.32,
        grain_scale=1.8,
        pore_scale=180.0,
    )
    inner_frame = create_procedural_wood_material(
        bpy,
        "Warm_Walnut_Inner",
        light_rgb=(0.24, 0.12, 0.038),
        dark_rgb=(0.12, 0.055, 0.016),
        roughness=0.50,
        coat_weight=0.06,
        wave_scale=6.0,
        bump_strength=0.15,
        tone_seed=0.25,
        grain_scale=1.5,
        pore_scale=150.0,
    )
    end_grain = create_procedural_wood_material(
        bpy,
        "HandPlaned_Miter_EndGrain",
        light_rgb=(0.32, 0.16, 0.042),
        dark_rgb=(0.15, 0.07, 0.018),
        roughness=0.56,
        coat_weight=0.03,
        wave_scale=12.0,
        bump_strength=0.22,
        tone_seed=0.45,
        grain_scale=2.2,
        pore_scale=240.0,
        end_grain_rings=True,
    )
    biscuit = create_procedural_wood_material(
        bpy,
        "Beech_Joinery_Biscuit",
        light_rgb=(0.38, 0.20, 0.055),
        dark_rgb=(0.22, 0.10, 0.025),
        roughness=0.44,
        coat_weight=0.04,
        wave_scale=18.0,
        bump_strength=0.18,
        tone_seed=0.42,
        grain_scale=4.2,
        pore_scale=260.0,
    )

    boxwood_pool: list[object] = []
    walnut_pool: list[object] = []
    for i in range(max(1, wood_variants)):
        seed = (i + 0.5) / float(max(1, wood_variants))
        boxwood_pool.append(
            create_procedural_wood_material(
                bpy,
                f"Boxwood_Pool_{i:02d}",
                light_rgb=(0.48, 0.25, 0.062),
                dark_rgb=(0.26, 0.12, 0.025),
                roughness=0.33,
                coat_weight=0.14,
                wave_scale=6.5,
                bump_strength=0.14,
                tone_seed=seed,
                grain_scale=1.6,
                pore_scale=160.0,
            )
        )
        walnut_pool.append(
            create_procedural_wood_material(
                bpy,
                f"Walnut_Pool_{i:02d}",
                light_rgb=(0.24, 0.12, 0.038),
                dark_rgb=(0.12, 0.055, 0.016),
                roughness=0.50,
                coat_weight=0.06,
                wave_scale=6.0,
                bump_strength=0.15,
                tone_seed=(seed + 0.17) % 1.0,
                grain_scale=1.5,
                pore_scale=150.0,
            )
        )

    pasteboard_face = create_pasteboard_material(
        bpy,
        "Handmade_Pasteboard_Face",
        light_rgb=(0.64, 0.54, 0.38),
        dark_rgb=(0.50, 0.41, 0.27),
        roughness=0.85,
        coat_weight=0.0,
        bump_strength=0.18,
        fiber_scale=95.0,
        ao_tint=(0.34, 0.26, 0.16),
    )
    pasteboard_truncation = create_pasteboard_material(
        bpy,
        "Handmade_Pasteboard_Truncation",
        light_rgb=(0.54, 0.44, 0.30),
        dark_rgb=(0.42, 0.33, 0.21),
        roughness=0.87,
        coat_weight=0.0,
        bump_strength=0.18,
        fiber_scale=110.0,
        ao_tint=(0.28, 0.21, 0.13),
    )
    pasteboard_seam = create_pasteboard_material(
        bpy,
        "Pasteboard_Crafted_Seam",
        light_rgb=(0.36, 0.28, 0.18),
        dark_rgb=(0.26, 0.19, 0.12),
        roughness=0.88,
        coat_weight=0.0,
        bump_strength=0.20,
        fiber_scale=145.0,
        ao_tint=(0.18, 0.13, 0.08),
    )

    return {
        "outer_frame": outer_frame,
        "window_reveal": window_reveal,
        "inner_frame": inner_frame,
        "end_grain": end_grain,
        "biscuit": biscuit,
        "boxwood_pool": boxwood_pool,
        "walnut_pool": walnut_pool,
        "pasteboard_face": pasteboard_face,
        "pasteboard_truncation": pasteboard_truncation,
        "pasteboard_seam": pasteboard_seam,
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
            roughness=0.56,
            sheen_weight=0.45,
        ),
        "jet_bead": _create_principled_material(
            bpy,
            "Black_Amber_Jet_Bead",
            (0.022, 0.018, 0.016, 1.0),
            roughness=0.14,
            coat_weight=0.65,
        ),
        "iron": _create_principled_material(
            bpy,
            "Forged_Iron_Hook",
            (0.11, 0.10, 0.095, 1.0),
            roughness=0.48,
            metallic=0.86,
        ),
    }


def _zero_flat_shadow_terminator(obj: object) -> None:
    """Zero shadow terminator offsets on flat wooden/pasteboard meshes to avoid dark polygon pops."""
    for target in (obj, getattr(obj, "cycles", None)):
        if target is None:
            continue
        if hasattr(target, "shadow_terminator_geometry_offset"):
            target.shadow_terminator_geometry_offset = 0.0
        if hasattr(target, "shadow_terminator_shading_offset"):
            target.shadow_terminator_shading_offset = 0.0


def _link_to_collection(obj: object, collection: object) -> None:
    """Ensure ``obj`` is linked exclusively to ``collection``."""
    for col in list(obj.users_collection):  # type: ignore[attr-defined]
        col.objects.unlink(obj)
    collection.objects.link(obj)  # type: ignore[attr-defined]


def _piece_material_set(
    bpy: ModuleType,
    piece_idx: int,
    tone_seed: float,
    mats: dict[str, Any],
    *,
    detail_level: str,
) -> list[object]:
    """Return [outer_face, window_reveal, inner_face, end_grain] materials."""
    if detail_level == "hero":
        outer_mat = create_procedural_wood_material(
            bpy,
            f"Hero_Boxwood_{piece_idx:02d}",
            light_rgb=(0.48, 0.25, 0.062),
            dark_rgb=(0.26, 0.12, 0.025),
            roughness=0.33,
            coat_weight=0.14,
            wave_scale=6.5,
            bump_strength=0.14,
            tone_seed=tone_seed,
            grain_scale=1.6,
            pore_scale=160.0,
        )
        inner_mat = create_procedural_wood_material(
            bpy,
            f"Hero_Walnut_{piece_idx:02d}",
            light_rgb=(0.24, 0.12, 0.038),
            dark_rgb=(0.12, 0.055, 0.016),
            roughness=0.50,
            coat_weight=0.06,
            wave_scale=6.0,
            bump_strength=0.15,
            tone_seed=(tone_seed + 0.17) % 1.0,
            grain_scale=1.5,
            pore_scale=150.0,
        )
        return [outer_mat, mats["window_reveal"], inner_mat, mats["end_grain"]]

    b_pool = mats["boxwood_pool"]
    w_pool = mats["walnut_pool"]
    idx = int(abs(tone_seed) * len(b_pool) * 17.0 + piece_idx) % len(b_pool)
    return [b_pool[idx], mats["window_reveal"], w_pool[idx], mats["end_grain"]]


def _create_grain_aligned_piece_object(
    bpy: ModuleType,
    bmesh: ModuleType,
    piece: dict[str, Any],
    piece_idx: int,
    mats: dict[str, Any],
    *,
    explode: float,
    parent: object,
    collection: object,
    detail_level: str,
) -> object:
    """Create a grain-aligned beveled wooden piece inside ``collection``."""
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
    for m in _piece_material_set(bpy, piece_idx, float(piece["tone_seed"]), mats, detail_level=detail_level):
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
    collection.objects.link(piece_obj)  # type: ignore[attr-defined]
    piece_obj.location = origin + exp_vec
    piece_obj.rotation_euler = rot_m.to_euler()
    piece_obj.parent = parent

    bevel = piece_obj.modifiers.new(name="HandBevel", type="BEVEL")
    bevel.width = 0.0022
    bevel.segments = 2 if detail_level == "hero" else 1
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(24.0)
    _zero_flat_shadow_terminator(piece_obj)
    return piece_obj


def build_polyhedron_component(
    bpy: ModuleType,
    bmesh: ModuleType,
    rec: dict[str, Any],
    mats: dict[str, Any],
    *,
    joinery_mode: str = "edge_bars",
    explode: float = 0.0,
    scale_m: float = 0.22,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    sway_rad: tuple[float, float] = (0.0, 0.0),
    cord_top_z_world: float | None = None,
    detail_level: str = "hero",
    solid_material: str = "pasteboard",
    collection: object | None = None,
    name_prefix: str = "",
) -> dict[str, Any]:
    """Build a reusable Pacioli polyhedron component inside a dedicated Collection.

    - ``vacuum`` plates assemble grain-aligned oiled boxwood edge bars + warm walnut
      inner faces + perpendicular beech vertex biscuits + toggle bar + silk cord.
    - ``solidum`` plates use authentic 1498 handmade rag pasteboard (``cartone``) with
      dedicated burnished gummed edge-seam strips on beveled dihedral seams (or warm
      alabaster if ``solid_material='alabaster'``), plus brass eyelet & silk cord.
    - When ``detail_level == 'hero'``, adds two turned black amber (jet) beads on the
      cord (*fra doi ambre negre*, Compendio Cap. LXX).
    """
    from mathutils import Vector

    pnum = int(rec["plate_num"])
    slug = str(rec["slug"])
    col_name = f"{name_prefix}Plate_{pnum:02d}_{slug}"
    if collection is None:
        comp_col = bpy.data.collections.new(col_name)
        bpy.context.scene.collection.children.link(comp_col)
    else:
        comp_col = collection

    pivot = bpy.data.objects.new(f"{name_prefix}Component_Plate_{pnum:02d}_{slug}", None)
    pivot.empty_display_type = "PLAIN_AXES"
    pivot.empty_display_size = 0.15
    comp_col.objects.link(pivot)  # type: ignore[attr-defined]
    pivot.location = location
    pivot.scale = (scale_m, scale_m, scale_m)
    pivot.rotation_euler = (sway_rad[0], sway_rad[1], math.radians(yaw_deg))

    joinery = rec.get("joinery")
    use_multi_piece = bool(joinery and joinery_mode in {"edge_bars", "face_boards"})
    n_verts_biscuit = 40 if detail_level == "hero" else 18

    if use_multi_piece:
        for idx, piece in enumerate(joinery[joinery_mode]):
            _create_grain_aligned_piece_object(
                bpy,
                bmesh,
                piece,
                idx,
                mats,
                explode=explode,
                parent=pivot,
                collection=comp_col,
                detail_level=detail_level,
            )
        biscuit_list = joinery.get("vertex_biscuits", [])
        for bisc in biscuit_list:
            c_pt = Vector(bisc["center"]) + Vector(bisc["explode_dir"]) * (float(explode) * 0.90)
            ax = Vector(bisc["axis"]).normalized()
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=n_verts_biscuit,
                radius=float(bisc["radius"]),
                depth=float(bisc["thickness"]),
                location=(0.0, 0.0, 0.0),
            )
            b_obj = bpy.context.active_object
            _link_to_collection(b_obj, comp_col)
            b_obj.name = f"{name_prefix}Biscuit_{bisc['id']}"
            b_obj.location = c_pt
            b_obj.rotation_euler = ax.to_track_quat("Z", "Y").to_euler()
            b_obj.data.materials.append(mats["biscuit"])
            b_obj.parent = pivot
            bevel = b_obj.modifiers.new(name="BiscuitBevel", type="BEVEL")
            bevel.width = 0.0012
            bevel.segments = 1
            bevel.limit_method = "ANGLE"
            bevel.angle_limit = math.radians(30.0)
            _zero_flat_shadow_terminator(b_obj)
    else:
        mesh_data = bpy.data.meshes.new(f"{name_prefix}Mesh_{slug}")
        if solid_material == "pasteboard":
            slot_mats = {
                "base": mats["pasteboard_face"],
                "outer_frame": mats["outer_frame"],
                "window_reveal": mats["window_reveal"],
                "inner_frame": mats["inner_frame"],
                "truncation": mats["pasteboard_truncation"],
                "seam": mats["pasteboard_seam"],
            }
            role_order = ["base", "outer_frame", "window_reveal", "inner_frame", "truncation", "seam"]
        else:
            slot_mats = mats
            role_order = ["base", "outer_frame", "window_reveal", "inner_frame", "truncation"]

        for role in role_order:
            mesh_data.materials.append(slot_mats[role])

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

        poly_obj = bpy.data.objects.new(f"{name_prefix}Polyhedron_{slug}", mesh_data)
        comp_col.objects.link(poly_obj)  # type: ignore[attr-defined]
        poly_obj.parent = pivot

        bevel = poly_obj.modifiers.new(name="CraftBevel", type="BEVEL")
        bevel.width = 0.0050 if solid_material == "pasteboard" else 0.0055
        bevel.segments = 2 if detail_level == "hero" else 1
        bevel.limit_method = "ANGLE"
        bevel.angle_limit = math.radians(24.0)
        if solid_material == "pasteboard" and hasattr(bevel, "material"):
            bevel.material = role_order.index("seam")
        _zero_flat_shadow_terminator(poly_obj)

    # Rigging: toggle bar + knot (hollow) or brass eyelet (solid) + silk cord to rafter
    susp = rec["suspension"]
    if susp.get("crossbar"):
        s_pt = Vector(susp["crossbar"]["start"])
        e_pt = Vector(susp["crossbar"]["end"])
        vec = e_pt - s_pt
        mid = (s_pt + e_pt) * 0.5
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=16,
            radius=float(susp["crossbar"]["radius"]) * 1.15,
            depth=vec.length * 0.96,
            location=(0.0, 0.0, 0.0),
        )
        bar_obj = bpy.context.active_object
        _link_to_collection(bar_obj, comp_col)
        bar_obj.name = f"{name_prefix}ToggleBar_{slug}"
        bar_obj.location = mid
        bar_obj.rotation_euler = vec.normalized().to_track_quat("Z", "Y").to_euler()
        bar_obj.data.materials.append(mats["inner_frame"])
        bar_obj.parent = pivot

        bpy.ops.mesh.primitive_torus_add(
            major_radius=float(susp["crossbar"]["radius"]) * 1.38,
            minor_radius=0.0068,
            major_segments=20,
            minor_segments=10,
            location=(0.0, 0.0, 0.0),
        )
        knot_obj = bpy.context.active_object
        _link_to_collection(knot_obj, comp_col)
        knot_obj.name = f"{name_prefix}SilkKnot_{slug}"
        knot_obj.location = (float(mid.x), float(mid.y), float(mid.z))
        knot_obj.rotation_euler = (0.0, math.radians(90.0), 0.0)
        knot_obj.data.materials.append(mats["cord"])
        knot_obj.parent = pivot
        cord_start_z = float(mid.z) + float(susp["crossbar"]["radius"]) * 1.38
    else:
        eye_c = susp["eyelet_center"]
        bpy.ops.mesh.primitive_torus_add(
            major_radius=float(susp["eyelet_radius"]) * 0.85,
            minor_radius=float(susp["eyelet_tube"]),
            major_segments=28,
            minor_segments=12,
            location=(0.0, 0.0, 0.0),
        )
        eye_obj = bpy.context.active_object
        _link_to_collection(eye_obj, comp_col)
        eye_obj.name = f"{name_prefix}Brass_Eyelet_{slug}"
        eye_obj.location = tuple(eye_c)
        eye_obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        eye_obj.data.materials.append(mats["brass"])
        eye_obj.parent = pivot
        cord_start_z = float(susp["cord_bottom"][2])

    # Determine local cord top in pivot coordinates
    if cord_top_z_world is not None:
        cord_top_local_z = max(cord_start_z + 0.15, (float(cord_top_z_world) - float(location[2])) / max(scale_m, 1e-4))
    else:
        cord_top_local_z = float(susp["cord_top"][2])

    # Keep physical silk cord radius ~2.0 mm in world meters
    cord_radius_local = max(float(susp["cord_radius"]), 0.0018 / max(scale_m, 1e-4))
    c_len = max(0.05, cord_top_local_z - cord_start_z)
    c_mid_z = cord_start_z + c_len * 0.5
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=14,
        radius=cord_radius_local,
        depth=c_len,
        location=(0.0, 0.0, 0.0),
    )
    cord_obj = bpy.context.active_object
    _link_to_collection(cord_obj, comp_col)
    cord_obj.name = f"{name_prefix}Silk_Cord_{slug}"
    cord_obj.location = (0.0, 0.0, c_mid_z)
    cord_obj.data.materials.append(mats["cord"])
    cord_obj.parent = pivot

    # Two turned black amber (jet) beads (*fra doi ambre negre*) on hero components
    if detail_level == "hero":
        max_v_z = max(float(v[2]) for v in rec["mesh"]["vertices"])
        bead_base_z = max_v_z + (0.20 / max(scale_m, 1e-4))
        bead_offsets = (bead_base_z, bead_base_z + (0.065 / max(scale_m, 1e-4)))
        for bi, bz in enumerate(bead_offsets):
            if bz >= cord_top_local_z - 0.15:
                continue
            bpy.ops.mesh.primitive_uv_sphere_add(
                segments=20,
                ring_count=12,
                radius=0.0085 / max(scale_m, 1e-4),
                location=(0.0, 0.0, 0.0),
            )
            bead_obj = bpy.context.active_object
            _link_to_collection(bead_obj, comp_col)
            bead_obj.name = f"{name_prefix}JetBead_{bi + 1}_{slug}"
            bead_obj.location = (0.0, 0.0, bz)
            bead_obj.scale = (1.0, 1.0, 0.82)
            bead_obj.data.materials.append(mats["jet_bead"])
            bead_obj.parent = pivot

    # Small forged ceiling rafter eyelet when connected to ceiling height
    if cord_top_z_world is not None:
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.011 / max(scale_m, 1e-4),
            minor_radius=0.0024 / max(scale_m, 1e-4),
            major_segments=18,
            minor_segments=8,
            location=(0.0, 0.0, 0.0),
        )
        hook_obj = bpy.context.active_object
        _link_to_collection(hook_obj, comp_col)
        hook_obj.name = f"{name_prefix}Ceiling_Hook_{slug}"
        hook_obj.location = (0.0, 0.0, cord_top_local_z)
        hook_obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        hook_obj.data.materials.append(mats["iron"])
        hook_obj.parent = pivot

    return {
        "pivot": pivot,
        "collection": comp_col,
        "plate_num": pnum,
        "slug": slug,
        "cord_top_world_z": location[2] + cord_top_local_z * scale_m,
        "radius_m": scale_m,
    }


def export_component_library(
    scene_json: Path,
    out_blend: Path,
    plates: list[int] | None,
    *,
    scale_m: float = 0.22,
    detail_level: str = "studio",
) -> None:
    """Export requested Pacioli polyhedra as named Blender Asset Collections in a ``.blend`` file."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    payload = json.loads(scene_json.read_text(encoding="utf-8"))
    by_num = {int(s["plate_num"]): s for s in payload["solids"]}
    target_nums = plates if plates is not None else sorted(by_num)

    mats = build_bottega_materials(bpy)
    built = 0
    for pnum in target_nums:
        rec = by_num.get(pnum)
        if rec is None:
            continue
        info = build_polyhedron_component(
            bpy,
            bmesh,
            rec,
            mats,
            joinery_mode="edge_bars",
            scale_m=scale_m,
            location=(0.0, 0.0, 0.0),
            detail_level=detail_level,
            solid_material="pasteboard",
        )
        with contextlib.suppress(AttributeError, RuntimeError):
            info["collection"].asset_mark()
        built += 1

    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend), compress=True)
    print(f"[EXPORTED] {out_blend} ({built} polyhedron component collections)", flush=True)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for exporting Pacioli polyhedron Blender component libraries."""
    import sys

    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []

    repo_default = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Export reusable Pacioli polyhedron Blender component library.")
    parser.add_argument("--scene", type=Path, default=repo_default / "renders" / "studio_scene_all60.json")
    parser.add_argument(
        "--export-library",
        type=Path,
        default=repo_default / "renders" / "components" / "pacioli_components_pilot12.blend",
    )
    parser.add_argument("--plates", default="all", help="Comma-separated plate numbers or 'all'")
    parser.add_argument("--scale-m", type=float, default=0.22)
    parser.add_argument("--detail-level", choices=("hero", "studio"), default="studio")
    args = parser.parse_args(argv)

    plates = (
        None
        if args.plates.strip().lower() == "all"
        else [int(t.strip()) for t in args.plates.split(",") if t.strip()]
    )
    export_component_library(
        args.scene.resolve(),
        args.export_library.resolve(),
        plates,
        scale_m=args.scale_m,
        detail_level=args.detail_level,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
