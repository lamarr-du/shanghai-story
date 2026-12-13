"""Unified procedural PBR stylized material library for the entire film.

Design principles (per architecture spec):
- All materials built procedurally on Principled BSDF (zero external image textures).
- Albedo uses clean restrained color ramps (avoiding gritty high-frequency noise).
- Roughness, Bump/Normal, Metallic, Sheen, Coat, and Anisotropy follow real physics.
- Shots MUST request materials through this module so look & feel stays cohesive across 30 shots.
"""
from __future__ import annotations

import math
import bpy


def hex_to_linear(hex_str: str) -> tuple[float, float, float, float]:
    """Convert sRGB hex color (e.g. '#526360') to linear RGBA tuple for Blender shaders."""
    h = hex_str.strip().lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0

    def _srgb_to_lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (_srgb_to_lin(r), _srgb_to_lin(g), _srgb_to_lin(b), 1.0)


def _new_mat(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree, bpy.types.Node]:
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            return mat, nt, bsdf
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (250, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


def _set_input(node: bpy.types.Node, names: tuple[str, ...] | str, val) -> None:
    if isinstance(names, str):
        names = (names,)
    for nm in names:
        if nm in node.inputs:
            node.inputs[nm].default_value = val
            return


def mat_chrome_bell(name: str = "Mat_ChromeBell") -> bpy.types.Material:
    """Worn polished silver-chrome bicycle bell with subtle brushed sheen and crescent scratch."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    _set_input(bsdf, "Base Color", hex_to_linear("#EFEAE0"))
    _set_input(bsdf, "Metallic", 1.0)
    _set_input(bsdf, "IOR", 2.5)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.15)
    _set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.04)

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-900, 0)

    # True mirror-chrome roughness with subtle micro-wear (0.003 .. 0.011) so distant
    # architectural clock faces reflect razor-sharp while keeping lived-in metallic sheen
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-600, 120)
    noise.inputs["Scale"].default_value = 38.0
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.location = (-320, 120)
    r_map.inputs["From Min"].default_value = 0.3
    r_map.inputs["From Max"].default_value = 0.75
    r_map.inputs["To Min"].default_value = 0.003
    r_map.inputs["To Max"].default_value = 0.011
    nt.links.new(noise.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    # Delicate circular lathe polish micro-bump
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-600, -140)
    wave.wave_type = "RINGS"
    wave.rings_direction = "Z"
    wave.inputs["Scale"].default_value = 28.0
    wave.inputs["Distortion"].default_value = 0.6
    nt.links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-80, -140)
    bump.inputs["Strength"].default_value = 0.004
    bump.inputs["Distance"].default_value = 0.0003
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def mat_bell_scratch(name: str = "Mat_BellScratch") -> bpy.types.Material:
    """Bright micro-groove glint for the signature crescent scratch on the silver bell."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    _set_input(bsdf, "Base Color", hex_to_linear("#FFF6E5"))
    _set_input(bsdf, "Metallic", 1.0)
    _set_input(bsdf, "Roughness", 0.24)
    _set_input(bsdf, ("Emission Color", "Emission"), hex_to_linear("#FFE9C2"))
    _set_input(bsdf, "Emission Strength", 0.45)
    return mat


def mat_bike_paint(color_hex: str = "#203F3C", name: str = "Mat_BikePaint") -> bpy.types.Material:
    """Deep commuter bicycle enamel paint with metallic flake & clearcoat."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    _set_input(bsdf, "Base Color", hex_to_linear(color_hex))
    _set_input(bsdf, "Metallic", 0.42)
    _set_input(bsdf, "Roughness", 0.22)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.85)
    _set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.06)
    return mat


def mat_rubber(color_hex: str = "#1A1E24", name: str = "Mat_Rubber") -> bpy.types.Material:
    """Matte dark tire/grip rubber with fine grain bump."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    _set_input(bsdf, "Base Color", hex_to_linear(color_hex))
    _set_input(bsdf, "Roughness", 0.78)
    _set_input(bsdf, "Specular IOR Level", 0.3)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 90.0
    noise.inputs["Detail"].default_value = 4.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def mat_leather(color_hex: str = "#4E342A", name: str = "Mat_Leather") -> bpy.types.Material:
    """Warm saddle/grip leather with subtle Voronoi pebble grain."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    _set_input(bsdf, "Base Color", hex_to_linear(color_hex))
    _set_input(bsdf, "Roughness", 0.48)
    _set_input(bsdf, ("Sheen Weight", "Sheen"), 0.12)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 110.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.09
    bump.inputs["Distance"].default_value = 0.0015
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def mat_cotton(color_hex: str = "#B2B7B2", name: str = "Mat_Cotton_Grey", sheen: float = 0.55) -> bpy.types.Material:
    """Stylized pure cotton fabric: clean albedo, high roughness, velvet sheen rim, woven bump."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    base = hex_to_linear(color_hex)
    darker = (base[0] * 0.86, base[1] * 0.86, base[2] * 0.88, 1.0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Soft macro fold modulation (restrained, painterly)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 8.0
    noise.inputs["Detail"].default_value = 3.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = darker
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = base
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    # Fine weave bump
    weave = nt.nodes.new("ShaderNodeTexWave")
    weave.wave_type = "BANDS"
    weave.inputs["Scale"].default_value = 65.0
    weave.inputs["Distortion"].default_value = 1.2
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(tc.outputs["Object"], weave.inputs["Vector"])
    nt.links.new(weave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_input(bsdf, "Roughness", 0.86)
    _set_input(bsdf, ("Sheen Weight", "Sheen"), sheen)
    _set_input(bsdf, "Sheen Roughness", 0.52)
    _set_input(bsdf, "Specular IOR Level", 0.22)
    return mat


def mat_silk_vermilion(color_hex: str = "#B45143", name: str = "Mat_SilkVermilion") -> bpy.types.Material:
    """Signature vermilion silk piping with anisotropic directional specular highlight."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    _set_input(bsdf, "Base Color", hex_to_linear(color_hex))
    _set_input(bsdf, "Roughness", 0.28)
    _set_input(bsdf, "Anisotropic", 0.78)
    _set_input(bsdf, ("Sheen Weight", "Sheen"), 0.45)
    _set_input(bsdf, "Sheen Roughness", 0.35)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.22)
    return mat


def mat_skin_stylized(color_hex: str = "#C99A7A", name: str = "Mat_SkinStylized") -> bpy.types.Material:
    """Clean, warm stylized matte skin with gentle subsurface scattering (non-uncanny)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    _set_input(bsdf, "Base Color", hex_to_linear(color_hex))
    _set_input(bsdf, "Roughness", 0.56)
    _set_input(bsdf, ("Subsurface Weight", "Subsurface"), 0.18)
    _set_input(bsdf, "Subsurface Scale", 0.015)
    return mat


def mat_brick(
    brick_hex: str = "#5A6562",
    brick_alt_hex: str = "#475250",
    mortar_hex: str = "#2F3836",
    scale: float = 5.5,
    name: str = "Mat_AlleyBrick",
) -> bpy.types.Material:
    """Procedural stone/brick wall with mortar AO darkening and clean stylized macro tones."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Color1"].default_value = hex_to_linear(brick_hex)
    brick.inputs["Color2"].default_value = hex_to_linear(brick_alt_hex)
    brick.inputs["Mortar"].default_value = hex_to_linear(mortar_hex)
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Mortar Size"].default_value = 0.025
    brick.inputs["Mortar Smooth"].default_value = 0.25
    brick.inputs["Brick Width"].default_value = 0.55
    brick.inputs["Row Height"].default_value = 0.22
    nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])

    # Multiply with Ambient Occlusion for crisp mortar/corner grounding
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.6
    nt.links.new(brick.outputs["Color"], ao.inputs["Color"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.45
    nt.links.new(brick.outputs["Color"], mix_ao.inputs[6])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_input(bsdf, "Roughness", 0.84)
    return mat


def mat_glass(tint_hex: str = "#DCE8EE", roughness: float = 0.03, name: str = "Mat_Glass") -> bpy.types.Material:
    """Physical architectural / storefront glass (IOR 1.52)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    _set_input(bsdf, "Base Color", hex_to_linear(tint_hex))
    _set_input(bsdf, "Roughness", roughness)
    _set_input(bsdf, "IOR", 1.52)
    _set_input(bsdf, ("Transmission Weight", "Transmission"), 0.92)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.35)
    return mat


def mat_water(
    color_hex: str = "#05101F",
    wave_scale: float = 1.8,
    bump_strength: float = 0.26,
    roughness: float = 0.045,
    animate_frames: tuple[int, int] | None = (1, 180),
    flow_speed: float = 0.065,
    name: str = "Mat_HuangpuWater",
) -> bpy.types.Material:
    """Animated normal-mapped river water producing dark-blue water & broken golden light ripples."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    _set_input(bsdf, "Base Color", hex_to_linear(color_hex))
    _set_input(bsdf, "Metallic", 0.0)
    _set_input(bsdf, "Roughness", roughness)
    _set_input(bsdf, "IOR", 1.333)
    _set_input(bsdf, "Specular IOR Level", 0.52)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.25)
    _set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.04)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    # Strongly anisotropic across Y vs X so skyline reflections slice into crisp horizontal shimmering bars
    mapping.inputs["Scale"].default_value = (0.35, 2.2, 1.0)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    # Dual-scale animated noise: mid-scale river swell + crisp wind ripples
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.noise_dimensions = "4D"
    n1.inputs["Scale"].default_value = wave_scale * 0.45
    n1.inputs["Detail"].default_value = 6.0
    n1.inputs["Roughness"].default_value = 0.52
    nt.links.new(mapping.outputs["Vector"], n1.inputs["Vector"])

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.noise_dimensions = "4D"
    n2.inputs["Scale"].default_value = wave_scale * 1.65
    n2.inputs["Detail"].default_value = 5.0
    n2.inputs["Roughness"].default_value = 0.58
    nt.links.new(mapping.outputs["Vector"], n2.inputs["Vector"])

    mix_h = nt.nodes.new("ShaderNodeMix")
    mix_h.data_type = "FLOAT"
    mix_h.inputs["Factor"].default_value = 0.42
    nt.links.new(n1.outputs["Fac"], mix_h.inputs[2])
    nt.links.new(n2.outputs["Fac"], mix_h.inputs[3])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.22
    nt.links.new(mix_h.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if animate_frames is not None:
        f0, f1 = animate_frames
        dt = (f1 - f0) / 30.0
        for node, rate in ((n1, flow_speed), (n2, flow_speed * 2.2)):
            node.inputs["W"].default_value = 0.0
            node.inputs["W"].keyframe_insert("default_value", frame=f0)
            node.inputs["W"].default_value = dt * rate
            node.inputs["W"].keyframe_insert("default_value", frame=f1)
        mapping.inputs["Location"].default_value = (0.0, 0.0, 0.0)
        mapping.inputs["Location"].keyframe_insert("default_value", frame=f0)
        mapping.inputs["Location"].default_value = (dt * 0.85, dt * 0.35, 0.0)
        mapping.inputs["Location"].keyframe_insert("default_value", frame=f1)
        if nt.animation_data and nt.animation_data.action:
            for fc in nt.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"

    return mat


def mat_emissive(
    color_hex: str = "#EAC486",
    strength: float = 5.0,
    base_hex: str | None = None,
    roughness: float = 0.25,
    name: str = "Mat_Emissive",
) -> bpy.types.Material:
    """Clean emissive architectural window / lamp / beacon shader."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    _set_input(bsdf, "Base Color", hex_to_linear(base_hex or color_hex))
    _set_input(bsdf, "Roughness", roughness)
    _set_input(bsdf, ("Emission Color", "Emission"), hex_to_linear(color_hex))
    _set_input(bsdf, "Emission Strength", strength)
    return mat


def mat_skyscraper_facade(
    glass_hex: str = "#1B3552",
    glow_hex: str = "#EAC486",
    cool_glow_hex: str = "#9ED0F0",
    glow_strength: float = 4.5,
    lit_ratio: float = 0.42,
    floor_scale: float = 0.35,
    name: str = "Mat_SkyscraperFacade",
) -> bpy.types.Material:
    """Procedural 3D curtain-wall skyscraper shader with true horizontal floors & varied lit rooms.

    Swizzles Object (X + Y, Z, 0) into the 2D Brick node so vertical facades on ALL sides
    (including twisted lofted surfaces like Shanghai Tower) get crisp architectural floor-by-floor
    window grids instead of vertical stripes!
    """
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    _set_input(bsdf, "Base Color", hex_to_linear(glass_hex))
    _set_input(bsdf, "Metallic", 0.38)
    _set_input(bsdf, "Roughness", 0.16)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.85)
    _set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.06)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Horizontal coordinate along facade = X + Y (works cleanly on X-facing, Y-facing & curved walls)
    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])

    # Pack (horizontal, vertical Z, 0) for 2D architectural grid
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    # Architectural window frame grid (Mortar Size must stay << Row Height / 2 so panes shine cleanly!)
    grid = nt.nodes.new("ShaderNodeTexBrick")
    grid.offset = 0.0
    grid.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    grid.inputs["Color2"].default_value = (0.90, 0.90, 0.90, 1.0)
    grid.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    grid.inputs["Scale"].default_value = floor_scale
    grid.inputs["Mortar Size"].default_value = 0.045
    grid.inputs["Mortar Smooth"].default_value = 0.01
    grid.inputs["Brick Width"].default_value = 0.55
    grid.inputs["Row Height"].default_value = 0.30
    nt.links.new(comb.outputs["Vector"], grid.inputs["Vector"])

    # Per-office suite occupancy mask (Mortar Size = 0 so suites never black out)
    occ = nt.nodes.new("ShaderNodeTexBrick")
    occ.offset = 0.37
    occ.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    occ.inputs["Color2"].default_value = (0.0, 0.0, 0.0, 1.0)
    occ.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    occ.inputs["Scale"].default_value = floor_scale * 0.42
    occ.inputs["Mortar Size"].default_value = 0.0
    occ.inputs["Brick Width"].default_value = 0.80
    occ.inputs["Row Height"].default_value = 0.30
    occ.inputs["Bias"].default_value = (lit_ratio - 0.45) * 1.4
    nt.links.new(comb.outputs["Vector"], occ.inputs["Vector"])

    # Refined architectural night glass: ~25-32% occupied office suites glowing warmly
    # against deep reflective midnight-blue curtain glass (avoiding noisy all-over brightness)
    occ_ramp = nt.nodes.new("ShaderNodeValToRGB")
    occ_ramp.color_ramp.elements[0].position = 0.70
    occ_ramp.color_ramp.elements[0].color = (0.015, 0.015, 0.015, 1.0)
    occ_ramp.color_ramp.elements[1].position = 0.86
    occ_ramp.color_ramp.elements[1].color = (0.78, 0.78, 0.78, 1.0)
    nt.links.new(occ.outputs["Color"], occ_ramp.inputs["Fac"])

    # Combine window glass cutout * office occupancy
    win_mask = nt.nodes.new("ShaderNodeMath")
    win_mask.operation = "MULTIPLY"
    nt.links.new(grid.outputs["Color"], win_mask.inputs[0])
    nt.links.new(occ_ramp.outputs["Color"], win_mask.inputs[1])

    # Warm gold vs cool office tint per window block
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = floor_scale * 0.45
    vor.inputs["Randomness"].default_value = 0.9
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.25
    col_ramp.color_ramp.elements[0].color = hex_to_linear(glow_hex)
    col_ramp.color_ramp.elements[1].position = 0.80
    col_ramp.color_ramp.elements[1].color = hex_to_linear(cool_glow_hex)
    nt.links.new(vor.outputs["Color"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Emission Color"])

    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"
    mult.inputs[1].default_value = glow_strength
    nt.links.new(win_mask.outputs["Value"], mult.inputs[0])
    nt.links.new(mult.outputs["Value"], bsdf.inputs["Emission Strength"])

    return mat


def mat_bund_stone(
    stone_hex: str = "#B88C62",
    dark_hex: str = "#6B4E38",
    name: str = "Mat_BundStone",
) -> bpy.types.Material:
    """Classical Bund granite facade lit by warm architectural uplights."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.45
    noise.inputs["Detail"].default_value = 4.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = hex_to_linear(dark_hex)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = hex_to_linear(stone_hex)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    # Architectural floodlight warmth baked gently into stone emissive so distant reflections shine crisply
    _set_input(bsdf, ("Emission Color", "Emission"), hex_to_linear("#D69B5E"))
    _set_input(bsdf, "Emission Strength", 0.55)
    _set_input(bsdf, "Roughness", 0.72)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.05
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def mat_painted_metal(
    color_hex: str = "#384A5A",
    roughness: float = 0.38,
    metallic: float = 0.65,
    name: str = "Mat_PaintedMetal",
) -> bpy.types.Material:
    """Ferry hull/railing/bridge painted industrial steel."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    _set_input(bsdf, "Base Color", hex_to_linear(color_hex))
    _set_input(bsdf, "Metallic", metallic)
    _set_input(bsdf, "Roughness", roughness)
    return mat


def mat_wood(color_hex: str = "#5A4232", roughness: float = 0.68, name: str = "Mat_Wood") -> bpy.types.Material:
    """Stylized timber/bamboo/deck wood with clean directional wave grain."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    base = hex_to_linear(color_hex)
    dark = (base[0] * 0.72, base[1] * 0.70, base[2] * 0.68, 1.0)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.inputs["Scale"].default_value = 12.0
    wave.inputs["Distortion"].default_value = 3.5
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = dark
    ramp.color_ramp.elements[1].color = base
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.006
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    _set_input(bsdf, "Roughness", roughness)
    return mat


def mat_matte(color_hex: str, roughness: float = 0.8, name: str = "Mat_Matte") -> bpy.types.Material:
    """Simple clean stylized matte surface."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nt, bsdf = _new_mat(name)
    _set_input(bsdf, "Base Color", hex_to_linear(color_hex))
    _set_input(bsdf, "Roughness", roughness)
    return mat
