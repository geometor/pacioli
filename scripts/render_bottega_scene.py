"""Render Pacioli polyhedra components inside a sunlit Milanese Renaissance plaster bottega.

Recreates "what Da Vinci likely saw":
- Upper-right tall casement window on the right plaster wall (matching left-handed
  Leonardo's upper-right daylight in 1498 Ms. l.e. 210 Plates VII, XXVII, XXVIII,
  XXXV, XXXVI).
- High-albedo troweled lime plaster walls and warm reflected ambient illumination so
  interior wooden reveals, miter seams, and beech biscuits remain clearly legible.
- Hero hanging model by the window oriented at its exact Da Vinci horizontal azimuth,
  threaded with two black amber beads (*fra doi ambre negre*), beside an A-frame
  walnut easel displaying the matching 1498 manuscript scan on matte rag parchment.
- 18 curated background polyhedron components suspended from overhead oak beams.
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

# Ensure sibling scripts/ imports work regardless of Blender's sys.path
_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from pacioli_components import (  # noqa: E402
    _link_to_collection,
    build_bottega_materials,
    build_polyhedron_component,
    set_bsdf_input,
)

# 19 curated background candidates across Platonic, Archimedean, Elevated, Dome/Prism
# (active hero plate is skipped and plate 28 / 10 fills in if needed -> always 18 bg models)
BG_CANDIDATE_PLATES: tuple[int, ...] = (
    1,
    2,
    4,
    6,
    7,
    8,
    12,
    16,
    18,
    20,
    22,
    24,
    27,
    28,
    30,
    32,
    36,
    40,
    10,
)

# Curated hanging slots across 4 rear beam lines (X, Y_beam, Z_center, scale_m, yaw_offset_deg)
BG_HANGING_SLOTS: tuple[tuple[float, float, float, float, float], ...] = (
    (-1.95, 1.50, 2.20, 0.19, 18.0),
    (-1.10, 1.50, 2.48, 0.17, -28.0),
    (-0.20, 1.50, 2.55, 0.16, 42.0),
    (0.78, 1.50, 2.38, 0.18, -15.0),
    (1.25, 2.55, 2.45, 0.18, 35.0),
    (-2.25, 2.55, 1.88, 0.21, -22.0),
    (-1.35, 2.55, 2.32, 0.19, 55.0),
    (-0.48, 2.55, 1.98, 0.20, -40.0),
    (0.42, 2.55, 2.42, 0.18, 24.0),
    (1.42, 2.55, 1.85, 0.20, -32.0),
    (-2.05, 3.60, 2.25, 0.20, 62.0),
    (-1.15, 3.60, 1.78, 0.22, -18.0),
    (-0.25, 3.60, 2.35, 0.19, 12.0),
    (0.68, 3.60, 1.86, 0.22, 48.0),
    (1.48, 3.60, 2.28, 0.18, -52.0),
    (-1.60, 4.35, 2.05, 0.21, -35.0),
    (-0.42, 4.35, 2.18, 0.20, 28.0),
    (0.82, 4.35, 2.08, 0.21, -12.0),
)

BEAM_Y_POSITIONS: tuple[float, ...] = (-1.10, 0.20, 1.50, 2.55, 3.60, 4.35)


def _configure_cycles_device(bpy: ModuleType, device: str = "optix") -> str:
    """Configure GPU-only Cycles execution when an accelerated backend is requested."""
    scene = bpy.context.scene
    req = (device or "optix").strip().lower()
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
    print("[cycles] Compute device: CPU (fallback)", flush=True)
    return "CPU"


def _create_plaster_material(bpy: ModuleType) -> object:
    """High-albedo warm troweled Milanese lime plaster for bright indirect bounce."""
    mat = bpy.data.materials.new("Intonaco_Lime_Plaster")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        return mat

    tex_coord = nodes.new("ShaderNodeTexCoord")

    broad = nodes.new("ShaderNodeTexNoise")
    broad.inputs["Scale"].default_value = 0.85
    broad.inputs["Detail"].default_value = 4.0
    broad.inputs["Roughness"].default_value = 0.62
    links.new(tex_coord.outputs["Object"], broad.inputs["Vector"])

    sand = nodes.new("ShaderNodeTexNoise")
    sand.inputs["Scale"].default_value = 42.0
    sand.inputs["Detail"].default_value = 10.0
    sand.inputs["Roughness"].default_value = 0.78
    links.new(tex_coord.outputs["Object"], sand.inputs["Vector"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.65, 0.59, 0.50, 1.0)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.76, 0.70, 0.61, 1.0)
    links.new(broad.outputs["Fac"], ramp.inputs["Fac"])

    rough = nodes.new("ShaderNodeMapRange")
    rough.clamp = True
    rough.inputs["To Min"].default_value = 0.76
    rough.inputs["To Max"].default_value = 0.90
    links.new(sand.outputs["Fac"], rough.inputs["Value"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.0015
    links.new(sand.outputs["Fac"], bump.inputs["Height"])

    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _create_terracotta_floor_material(bpy: ModuleType) -> object:
    """Worn Lombard cotto terracotta tile floor with mortar seams."""
    mat = bpy.data.materials.new("Lombard_Cotto_Floor")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        return mat

    tex_coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.6, 1.6, 1.6)
    links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    brick = nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Scale"].default_value = 3.2
    brick.inputs["Mortar Size"].default_value = 0.022
    brick.inputs["Mortar Smooth"].default_value = 0.12
    brick.inputs["Color1"].default_value = (0.46, 0.24, 0.14, 1.0)
    brick.inputs["Color2"].default_value = (0.37, 0.19, 0.11, 1.0)
    brick.inputs["Mortar"].default_value = (0.58, 0.53, 0.45, 1.0)
    links.new(mapping.outputs["Vector"], brick.inputs["Vector"])

    patina = nodes.new("ShaderNodeTexNoise")
    patina.inputs["Scale"].default_value = 6.0
    patina.inputs["Detail"].default_value = 8.0
    links.new(tex_coord.outputs["Object"], patina.inputs["Vector"])

    rough = nodes.new("ShaderNodeMapRange")
    rough.clamp = True
    rough.inputs["To Min"].default_value = 0.42
    rough.inputs["To Max"].default_value = 0.68
    links.new(patina.outputs["Fac"], rough.inputs["Value"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.002
    links.new(brick.outputs["Fac"], bump.inputs["Height"])

    links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _create_parchment_drawing_material(bpy: ModuleType, image_path: Path) -> object:
    """Create matte 1498 rag-paper material mapped to a Ms. l.e. 210 manuscript scan."""
    mat = bpy.data.materials.new(f"Parchment_{image_path.stem}")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        return mat

    tex_coord = nodes.new("ShaderNodeTexCoord")

    tex_img = nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(image_path), check_existing=True)
    tex_img.image = img
    tex_img.extension = "EXTEND"
    links.new(tex_coord.outputs["UV"], tex_img.inputs["Vector"])

    gamma = nodes.new("ShaderNodeGamma")
    gamma.inputs["Gamma"].default_value = 1.18
    links.new(tex_img.outputs["Color"], gamma.inputs["Color"])

    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 95.0
    grain.inputs["Detail"].default_value = 10.0
    grain.inputs["Roughness"].default_value = 0.72
    links.new(tex_coord.outputs["Object"], grain.inputs["Vector"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.09
    bump.inputs["Distance"].default_value = 0.00025
    links.new(grain.outputs["Fac"], bump.inputs["Height"])

    links.new(gamma.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf_input(bsdf, "Roughness", 0.86)
    set_bsdf_input(bsdf, "Coat Weight", 0.0)
    return mat


def _add_box(
    bpy: ModuleType,
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    material: object,
    collection: object,
    *,
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> object:
    """Create an exact axis-sized rectangular solid using primitive cube scaling."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    obj = bpy.context.active_object
    _link_to_collection(obj, collection)
    obj.name = name
    obj.scale = size
    obj.location = center
    obj.rotation_euler = rotation
    obj.data.materials.append(material)
    return obj


def _build_bottega_architecture(
    bpy: ModuleType,
    mats: dict[str, Any],
    room_col: object,
) -> None:
    """Construct the sunlit 1498 Milan workshop with right-wall splayed casement window."""
    plaster = _create_plaster_material(bpy)
    cotto = _create_terracotta_floor_material(bpy)
    oak_beam = mats["inner_frame"]
    ceiling_plank = mats["end_grain"]
    bench_walnut = mats["inner_frame"]
    sill_stone = mats["truncation"]

    # Room bounds: X in [-3.0, +2.2], Y in [-2.8, +4.8], Z in [0.0, 3.65]
    # Floor & plank ceiling
    _add_box(bpy, "Bottega_Floor", (-0.40, 1.00, -0.025), (5.6, 8.0, 0.05), cotto, room_col)
    _add_box(bpy, "Bottega_Ceiling", (-0.40, 1.00, 3.68), (5.6, 8.0, 0.06), ceiling_plank, room_col)

    # Transverse dark oak rafters (cords attach cleanly to Z = 3.40 m underside)
    for idx, y_beam in enumerate(BEAM_Y_POSITIONS):
        _add_box(bpy, f"Ceiling_Beam_{idx:02d}", (-0.40, y_beam, 3.51), (5.4, 0.18, 0.22), oak_beam, room_col)

    # Left, Back, and behind-camera Front plaster walls
    _add_box(bpy, "Wall_Left_Plaster", (-3.10, 1.00, 1.825), (0.20, 8.0, 3.65), plaster, room_col)
    _add_box(bpy, "Wall_Back_Plaster", (-0.40, 4.90, 1.825), (5.6, 0.20, 3.65), plaster, room_col)
    _add_box(bpy, "Wall_Front_BehindCam", (-0.40, -2.90, 1.825), (5.6, 0.20, 3.65), plaster, room_col)

    # Right Wall (X_inner = +2.20, depth 0.36 outward to X = +2.56) with pierced window opening:
    # Window opening: Y in [-0.65, +1.05], Z in [0.92, 3.05]
    wx = 2.38
    wt = 0.36
    # Below sill (Z 0.0..0.92)
    _add_box(bpy, "Wall_Right_Lower", (wx, 1.00, 0.46), (wt, 8.0, 0.92), plaster, room_col)
    # Above lintel (Z 3.05..3.65)
    _add_box(bpy, "Wall_Right_Upper", (wx, 1.00, 3.35), (wt, 8.0, 0.60), plaster, room_col)
    # South/Front pier (Y -3.0..-0.65, Z 0.92..3.05)
    _add_box(bpy, "Wall_Right_Pier_Front", (wx, -1.825, 1.985), (wt, 2.35, 2.13), plaster, room_col)
    # North/Back pier (Y +1.05..+5.0, Z 0.92..3.05)
    _add_box(bpy, "Wall_Right_Pier_Back", (wx, 3.025, 1.985), (wt, 3.95, 2.13), plaster, room_col)

    # Limestone window sill & aged oak casement frame + mullion crossbars
    _add_box(bpy, "Window_Sill", (2.34, 0.20, 0.91), (0.42, 1.78, 0.04), sill_stone, room_col)
    _add_box(bpy, "Window_Mullion_V", (2.36, 0.20, 1.985), (0.045, 0.05, 2.10), oak_beam, room_col)
    _add_box(bpy, "Window_Transom_H", (2.36, 0.20, 2.12), (0.045, 1.68, 0.05), oak_beam, room_col)
    _add_box(bpy, "Window_Frame_Front", (2.36, -0.625, 1.985), (0.05, 0.05, 2.10), oak_beam, room_col)
    _add_box(bpy, "Window_Frame_Back", (2.36, 1.025, 1.985), (0.05, 0.05, 2.10), oak_beam, room_col)
    _add_box(bpy, "Window_Frame_Top", (2.36, 0.20, 3.025), (0.05, 1.70, 0.05), oak_beam, room_col)

    # Craftsperson workbench under the right window
    _add_box(bpy, "Bench_Top", (1.76, 0.22, 0.81), (0.76, 2.10, 0.05), bench_walnut, room_col)
    for idx, (lx, ly) in enumerate(((1.44, -0.72), (2.06, -0.72), (1.44, 1.16), (2.06, 1.16))):
        _add_box(bpy, f"Bench_Leg_{idx}", (lx, ly, 0.39), (0.075, 0.075, 0.78), bench_walnut, room_col)
    _add_box(bpy, "Bench_Stretcher", (1.76, 0.22, 0.20), (0.06, 1.88, 0.06), bench_walnut, room_col)


def _setup_leonardo_daylight(bpy: ModuleType) -> None:
    """Configure upper-right Milanese daylight (sky + portal + sun + warm plaster ambient bounce)."""
    from mathutils import Vector

    scene = bpy.context.scene
    world = bpy.data.worlds.new("Bottega_Daylight_World")
    world.use_nodes = True
    nt = world.node_tree
    nodes = nt.nodes
    links = nt.links

    bg = nodes.get("Background")
    if bg is None:
        bg = nodes.new("ShaderNodeBackground")
    sky = nodes.new("ShaderNodeTexSky")
    sky_types = [item.identifier for item in sky.bl_rna.properties["sky_type"].enum_items]
    if "NISHITA" in sky_types:
        sky.sky_type = "NISHITA"
    elif "MULTIPLE_SCATTERING" in sky_types:
        sky.sky_type = "MULTIPLE_SCATTERING"
    elif "SINGLE_SCATTERING" in sky_types:
        sky.sky_type = "SINGLE_SCATTERING"
    else:
        sky.sky_type = sky_types[0]

    if hasattr(sky, "sun_disc"):
        sky.sun_disc = False
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(36.0)
    if hasattr(sky, "air_density"):
        sky.air_density = 1.15
    if hasattr(sky, "dust_density"):
        sky.dust_density = 1.25

    links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.62
    scene.world = world

    def _aim_light(obj: object, loc: tuple[float, float, float], target: tuple[float, float, float]) -> None:
        obj.location = loc  # type: ignore[attr-defined]
        direction = Vector((target[0] - loc[0], target[1] - loc[1], target[2] - loc[2]))
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()  # type: ignore[attr-defined]

    # 1. Right-hand upper morning Milanese sun streaming through the window opening
    sun_data = bpy.data.lights.new("Milan_Morning_Sun", type="SUN")
    sun_data.energy = 4.6
    sun_data.color = (1.0, 0.93, 0.82)
    sun_data.angle = math.radians(4.2)
    sun_obj = bpy.data.objects.new("Milan_Morning_Sun", sun_data)
    bpy.context.collection.objects.link(sun_obj)
    _aim_light(sun_obj, (3.6, -0.55, 3.05), (0.15, 0.28, 1.48))

    # 2. Sky-Portal Area Light in the right window opening guiding sky dome rays cleanly
    portal_data = bpy.data.lights.new("Window_Sky_Portal", type="AREA")
    portal_data.shape = "RECTANGLE"
    portal_data.size = 1.66
    portal_data.size_y = 2.08
    if hasattr(portal_data, "cycles") and hasattr(portal_data.cycles, "is_portal"):
        portal_data.cycles.is_portal = True
    portal_obj = bpy.data.objects.new("Window_Sky_Portal", portal_data)
    bpy.context.collection.objects.link(portal_obj)
    _aim_light(portal_obj, (2.22, 0.20, 1.98), (-0.5, 0.20, 1.65))

    # 3. Soft diffuse window sky fill just outside the mullions (directional upper-right glow)
    wfill_data = bpy.data.lights.new("Right_Window_SkyFill", type="AREA")
    wfill_data.shape = "RECTANGLE"
    wfill_data.size = 1.55
    wfill_data.size_y = 1.95
    wfill_data.energy = 42.0
    wfill_data.color = (0.94, 0.96, 1.0)
    wfill_data.spread = math.radians(130.0)
    wfill_obj = bpy.data.objects.new("Right_Window_SkyFill", wfill_data)
    bpy.context.collection.objects.link(wfill_obj)
    _aim_light(wfill_obj, (2.68, 0.20, 2.02), (0.0, 0.35, 1.50))

    # 4. Warm plaster wall bounce from left interior wall so inner joinery & biscuits stay crisp
    left_bounce = bpy.data.lights.new("Left_Plaster_Bounce", type="AREA")
    left_bounce.shape = "RECTANGLE"
    left_bounce.size = 3.2
    left_bounce.size_y = 2.2
    left_bounce.energy = 28.0
    left_bounce.color = (1.0, 0.92, 0.80)
    left_bounce.spread = math.radians(150.0)
    lb_obj = bpy.data.objects.new("Left_Plaster_Bounce", left_bounce)
    bpy.context.collection.objects.link(lb_obj)
    _aim_light(lb_obj, (-2.85, 0.65, 1.85), (0.25, 0.45, 1.55))

    # 5. Subtle warm front fill near camera wall to lift shaded hollows without flattening modeling
    front_fill = bpy.data.lights.new("Studio_Front_Ambient_Bounce", type="AREA")
    front_fill.shape = "RECTANGLE"
    front_fill.size = 2.8
    front_fill.size_y = 1.8
    front_fill.energy = 14.0
    front_fill.color = (0.98, 0.94, 0.88)
    front_fill.spread = math.radians(145.0)
    ff_obj = bpy.data.objects.new("Studio_Front_Ambient_Bounce", front_fill)
    bpy.context.collection.objects.link(ff_obj)
    _aim_light(ff_obj, (-0.15, -2.55, 1.82), (0.0, 0.55, 1.52))


def _build_easel_with_drawing(
    bpy: ModuleType,
    bmesh: ModuleType,
    ms_image_path: Path,
    mats: dict[str, Any],
    collection: object,
    *,
    location: tuple[float, float, float] = (-0.46, 0.40, 0.0),
    yaw_deg: float = 18.0,
) -> object:
    """Build an authentic Renaissance 3-legged walnut easel holding Leonardo's 1498 drawing."""
    easel_root = bpy.data.objects.new("Renaissance_Easel_Root", None)
    collection.objects.link(easel_root)  # type: ignore[attr-defined]
    easel_root.location = location
    easel_root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))

    walnut = mats["inner_frame"]
    limewood = mats["outer_frame"]
    brass = mats["brass"]
    parchment = _create_parchment_drawing_material(bpy, ms_image_path)

    def _add_easel_part(
        name: str,
        loc: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: object,
        *,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        parent: object = easel_root,
    ) -> object:
        obj = _add_box(bpy, name, loc, size, mat, collection, rotation=rot)
        obj.parent = parent
        return obj

    # Tilted front A-frame assembly (pitched 10 degrees back around X so board leans gently)
    frame_tilt = bpy.data.objects.new("Easel_Front_Frame", None)
    collection.objects.link(frame_tilt)  # type: ignore[attr-defined]
    frame_tilt.parent = easel_root
    frame_tilt.location = (0.0, 0.0, 0.0)
    frame_tilt.rotation_euler = (math.radians(-10.0), 0.0, 0.0)

    # Two front splayed legs (in frame_tilt coordinates)
    _add_easel_part(
        "Easel_Leg_Left",
        (-0.22, 0.0, 0.94),
        (0.036, 0.036, 1.90),
        walnut,
        rot=(0.0, math.radians(6.5), 0.0),
        parent=frame_tilt,
    )
    _add_easel_part(
        "Easel_Leg_Right",
        (0.22, 0.0, 0.94),
        (0.036, 0.036, 1.90),
        walnut,
        rot=(0.0, math.radians(-6.5), 0.0),
        parent=frame_tilt,
    )
    # Center mast & horizontal crossbars
    _add_easel_part("Easel_Center_Mast", (0.0, 0.008, 1.12), (0.040, 0.032, 1.66), walnut, parent=frame_tilt)
    _add_easel_part("Easel_Brace_Low", (0.0, 0.0, 0.36), (0.58, 0.032, 0.040), walnut, parent=frame_tilt)
    _add_easel_part("Easel_Brace_Mid", (0.0, 0.0, 0.92), (0.46, 0.032, 0.040), walnut, parent=frame_tilt)

    # Rear support leg hinged cleanly behind tilted front frame (Y=+0.58 puts apex at +0.28,+1.46)
    _add_easel_part(
        "Easel_Leg_Rear",
        (0.0, 0.58, 0.73),
        (0.036, 0.036, 1.58),
        walnut,
        rot=(math.radians(22.0), 0.0, 0.0),
        parent=easel_root,
    )

    # Drawing board resting on wooden shelf ledge at Z ~ 1.12..1.80
    board_z = 1.47
    _add_easel_part("Easel_Shelf_Ledge", (0.0, -0.042, 1.115), (0.56, 0.072, 0.028), walnut, parent=frame_tilt)
    _add_easel_part("Easel_Board", (0.0, -0.028, board_z), (0.50, 0.018, 0.68), limewood, parent=frame_tilt)

    # UV-mapped upright 1498 Ms. l.e. 210 parchment sheet on front face (normal facing -Y)
    sheet_w, sheet_h = 0.435, 0.605
    y_front = -0.039
    mesh = bpy.data.meshes.new("Mesh_Parchment_Drawing")
    mesh.materials.append(parchment)

    bm = bmesh.new()
    v0 = bm.verts.new((-sheet_w * 0.5, y_front, board_z - sheet_h * 0.5))
    v1 = bm.verts.new((sheet_w * 0.5, y_front, board_z - sheet_h * 0.5))
    v2 = bm.verts.new((sheet_w * 0.5, y_front, board_z + sheet_h * 0.5))
    v3 = bm.verts.new((-sheet_w * 0.5, y_front, board_z + sheet_h * 0.5))
    face = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    sheet_obj = bpy.data.objects.new("Easel_Drawing_Parchment", mesh)
    collection.objects.link(sheet_obj)  # type: ignore[attr-defined]
    sheet_obj.parent = frame_tilt

    # Subtle solidify thickness so sheet casts a micro shadow onto the limewood board
    sol = sheet_obj.modifiers.new("PaperThickness", type="SOLIDIFY")
    sol.thickness = 0.0022
    sol.offset = 1.0

    # Four tiny brass corner pins holding parchment sheet onto drawing board
    for idx, (px, pz) in enumerate((
        (-sheet_w * 0.46, board_z - sheet_h * 0.46),
        (sheet_w * 0.46, board_z - sheet_h * 0.46),
        (sheet_w * 0.46, board_z + sheet_h * 0.46),
        (-sheet_w * 0.46, board_z + sheet_h * 0.46),
    )):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.0055, depth=0.004, location=(0.0, 0.0, 0.0))
        pin = bpy.context.active_object
        _link_to_collection(pin, collection)
        pin.name = f"Easel_Pin_{idx}"
        pin.location = (px, y_front - 0.002, pz)
        pin.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        pin.data.materials.append(brass)
        pin.parent = frame_tilt

    return easel_root


def _shot_camera_params(shot: str) -> dict[str, Any]:
    """Return camera location, target, focal length, and f-stop preset for a bottega shot."""
    if shot == "bottega_wide":
        return {
            "location": (-1.18, -2.28, 1.62),
            "target": (0.28, 0.55, 1.54),
            "lens_mm": 30.0,
            "fstop": 5.6,
        }
    if shot == "bottega_close":
        return {
            "location": (-0.02, -1.34, 1.55),
            "target": (0.02, 0.30, 1.52),
            "lens_mm": 54.0,
            "fstop": 4.2,
        }
    # Default: bottega_pair
    return {
        "location": (-0.20, -2.14, 1.54),
        "target": (0.08, 0.28, 1.49),
        "lens_mm": 38.0,
        "fstop": 4.5,
    }


def _compute_leonardo_azimuth_yaw_deg(
    rec: dict[str, Any],
    hero_loc: tuple[float, float, float],
    cam_loc: tuple[float, float, float],
) -> float:
    """Align vertical plumb rotation so studio camera sees the exact Da Vinci azimuth."""
    leo = rec.get("leonardo_camera") or {}
    pos = leo.get("position") or [4.0, -4.0, 1.0]
    leo_az = math.atan2(float(pos[1]), float(pos[0]))
    cam_az = math.atan2(cam_loc[1] - hero_loc[1], cam_loc[0] - hero_loc[0])
    return math.degrees(cam_az - leo_az)


def _configure_cycles_render(
    bpy: ModuleType,
    *,
    width: int,
    height: int,
    samples: int,
    max_bounces: int,
    device: str,
    adaptive_threshold: float,
) -> None:
    """Configure Cycles render settings for high-bounce luminous interior plaster realism."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    _configure_cycles_device(bpy, device=device)

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.use_persistent_data = True

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = adaptive_threshold
    scene.cycles.adaptive_min_samples = min(24, max(12, samples // 2))
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True

    scene.cycles.use_denoising = True
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"

    scene.cycles.max_bounces = max_bounces
    scene.cycles.diffuse_bounces = min(max_bounces, 6)
    scene.cycles.glossy_bounces = min(max_bounces, 4)
    scene.cycles.sample_clamp_direct = 20.0
    scene.cycles.sample_clamp_indirect = 12.0

    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Base Contrast"


def render_bottega_studies(args: argparse.Namespace) -> None:
    """Assemble and render hero + workshop polyhedra studies inside the sunlit Milan bottega."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector

    scene_data = json.loads(args.scene.read_text(encoding="utf-8"))
    by_num = {int(s["plate_num"]): s for s in scene_data["solids"]}

    hero_plates = (
        [int(t.strip()) for t in args.hero_plates.split(",") if t.strip()]
        if args.hero_plates
        else [int(args.hero_plate)]
    )
    shots = (
        [s.strip() for s in args.shots.split(",") if s.strip()]
        if args.shots
        else [args.shot]
    )
    args.output_dir.mkdir(parents=True, exist_ok=True)

    for hero_pnum in hero_plates:
        rec_hero = by_num.get(hero_pnum)
        if rec_hero is None:
            print(f"[SKIP] Hero plate {hero_pnum:02d} missing from {args.scene}", flush=True)
            continue

        ms_path = args.ms_dir / str(rec_hero["ms_file"])
        if not ms_path.is_file():
            raise FileNotFoundError(f"Missing 1498 manuscript image for plate {hero_pnum:02d}: {ms_path}")

        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats = build_bottega_materials(bpy, wood_variants=8)

        room_col = bpy.data.collections.new("Bottega_Architecture")
        hero_col = bpy.data.collections.new("Bottega_Hero_Pairing")
        bg_col = bpy.data.collections.new("Bottega_Suspended_Collection")
        for c in (room_col, hero_col, bg_col):
            bpy.context.scene.collection.children.link(c)

        _build_bottega_architecture(bpy, mats, room_col)
        _setup_leonardo_daylight(bpy)

        # Build easel + 1498 drawing next to the hero model
        _build_easel_with_drawing(
            bpy,
            bmesh,
            ms_path,
            mats,
            hero_col,
            location=(-0.46, 0.40, 0.0),
            yaw_deg=18.0,
        )

        # Build 18 background suspended polyhedra components hanging from rear rafters
        bg_nums = [n for n in BG_CANDIDATE_PLATES if n != hero_pnum and n in by_num][: len(BG_HANGING_SLOTS)]
        for bg_num, (bx, by, bz, bscale, byaw) in zip(bg_nums, BG_HANGING_SLOTS):
            bg_rec = by_num[bg_num]
            leo_yaw = _compute_leonardo_azimuth_yaw_deg(bg_rec, (bx, by, bz), (-0.06, -2.02, 1.54))
            build_polyhedron_component(
                bpy,
                bmesh,
                bg_rec,
                mats,
                joinery_mode="edge_bars",
                scale_m=bscale,
                location=(bx, by, bz),
                yaw_deg=leo_yaw + byaw * 0.25,
                cord_top_z_world=3.40,
                detail_level="studio",
                solid_material="pasteboard",
                collection=bg_col,
                name_prefix=f"BG_{bg_num:02d}_",
            )

        # Build Hero hanging component beside the right window
        hero_loc = (0.50, 0.20, 1.56)
        hero_comp = build_polyhedron_component(
            bpy,
            bmesh,
            rec_hero,
            mats,
            joinery_mode="edge_bars",
            scale_m=0.25,
            location=hero_loc,
            yaw_deg=0.0,
            cord_top_z_world=3.40,
            detail_level="hero",
            solid_material="pasteboard",
            collection=hero_col,
            name_prefix="HERO_",
        )

        # Camera setup
        cam_data = bpy.data.cameras.new("Bottega_Camera")
        cam_obj = bpy.data.objects.new("Bottega_Camera", cam_data)
        bpy.context.collection.objects.link(cam_obj)
        bpy.context.scene.camera = cam_obj

        _configure_cycles_render(
            bpy,
            width=args.width,
            height=args.height,
            samples=args.samples,
            max_bounces=args.max_bounces,
            device=args.device,
            adaptive_threshold=args.adaptive_threshold,
        )

        for shot in shots:
            spec = _shot_camera_params(shot)
            cam_loc = tuple(spec["location"])
            tgt_loc = tuple(spec["target"])

            cam_data.lens = float(spec["lens_mm"])
            cam_data.dof.use_dof = True
            cam_data.dof.focus_distance = (Vector(tgt_loc) - Vector(cam_loc)).length
            cam_data.dof.aperture_fstop = float(spec["fstop"])

            cam_obj.location = cam_loc
            cam_obj.rotation_euler = (Vector(tgt_loc) - Vector(cam_loc)).normalized().to_track_quat("-Z", "Y").to_euler()

            # Orient hero polyhedron to match Leonardo's viewing azimuth from this studio camera
            hero_yaw = _compute_leonardo_azimuth_yaw_deg(rec_hero, hero_loc, cam_loc)
            hero_comp["pivot"].rotation_euler = (0.0, 0.0, math.radians(hero_yaw))

            out_file = args.output_dir / f"plate_{hero_pnum:02d}_{rec_hero['catalog_slug']}_{rec_hero['mode']}_{shot}.png"
            if args.save_blend and shot == shots[0]:
                args.save_blend.parent.mkdir(parents=True, exist_ok=True)
                bpy.ops.wm.save_as_mainfile(filepath=str(args.save_blend))
                print(f"[SAVED_BLEND] {args.save_blend}", flush=True)

            t0 = time.perf_counter()
            bpy.context.scene.render.filepath = str(out_file)
            bpy.ops.render.render(write_still=True)
            print(f"[BOTTEGA_RENDERED] {out_file} -> {time.perf_counter() - t0:.2f}s", flush=True)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for rendering sunlit Renaissance bottega studies."""
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []

    repo_default = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Render sunlit Renaissance bottega polyhedra scenes.")
    parser.add_argument("--scene", type=Path, default=repo_default / "renders" / "studio_scene_all60.json")
    parser.add_argument(
        "--ms-dir",
        type=Path,
        default=repo_default / "resources" / "de_divina_proportione" / "geneva_1498",
    )
    parser.add_argument("--hero-plate", type=int, default=28)
    parser.add_argument("--hero-plates", default="", help="Optional comma-separated hero plate numbers")
    parser.add_argument("--shot", choices=("bottega_pair", "bottega_wide", "bottega_close"), default="bottega_pair")
    parser.add_argument("--shots", default="", help="Optional comma-separated shots to batch per hero plate")
    parser.add_argument("--output-dir", type=Path, default=repo_default / "renders" / "bottega")
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--samples", type=int, default=128)
    parser.add_argument("--max-bounces", type=int, default=10)
    parser.add_argument("--adaptive-threshold", type=float, default=0.02)
    parser.add_argument("--device", default="optix")
    parser.add_argument("--save-blend", type=Path, default=None)
    args = parser.parse_args(argv)

    args.scene = args.scene.resolve()
    args.ms_dir = args.ms_dir.resolve()
    args.output_dir = args.output_dir.resolve()
    if args.save_blend is not None:
        args.save_blend = args.save_blend.resolve()

    render_bottega_studies(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
