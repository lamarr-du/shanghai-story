"""Six-act physical lighting, Nishita sky atmosphere, and restrained volumetric haze.

Strictly implements the Script Chapter 4 color palette:
- Act 1 (借个道): Cool morning low-contrast #526360 + white cotton #F3EBDD (no orange sunset)
- Act 2 (鸟飞出戏台): High-clarity air + low backlit reed gold #647F87 / #D6BC86
- Act 3 (新衣裳): Restrained indigo #293F50 so vermilion #B45143 is the sole high-sat anchor
- Act 4 (去坐轮渡): Golden-to-blue hour transition #435566 + stone dusk #C58D5F
- Act 5 (灯火过江): Deep Huangpu night blue #142B45 + warm gold window lights #EAC486
- Act 6 (灯火回环): Deep night blue #142B45 + ink-green #203F3C + warm silver #F1E9D6
"""

from __future__ import annotations

import math
from typing import Sequence
import bpy

from .materials import hex_to_linear
from .scene import ensure_collection, link_obj


def _build_gradient_night_world(
    scene: bpy.types.Scene,
    zenith_hex: str,
    horizon_hex: str,
    nadir_hex: str,
    strength: float = 0.55,
    stars: bool = True,
    vol_density: float = 0.0,
    vol_hex: str = "#1C3554",
    elevated: bool = False,
) -> bpy.types.World:
    world = bpy.data.worlds.new("World_Night")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (700, 0)

    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (400, 100)
    bg.inputs["Strength"].default_value = strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-750, 100)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-550, 100)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Map Z (-0.1..0.6) -> gradient
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-280, 140)
    e0 = ramp.color_ramp.elements[0]
    e0.position = 0.0
    e0.color = hex_to_linear(nadir_hex)
    e1 = ramp.color_ramp.elements[1]
    e1.position = 0.42
    e1.color = hex_to_linear(zenith_hex)
    eh = ramp.color_ramp.elements.new(0.05)
    eh.color = hex_to_linear(horizon_hex)

    # Clamp Z from [-0.08, 0.85] -> [0, 1]
    mrange = nt.nodes.new("ShaderNodeMapRange")
    mrange.location = (-420, 140)
    mrange.inputs["From Min"].default_value = -0.05
    mrange.inputs["From Max"].default_value = 0.70
    if elevated:
        # A camera at 200 m sees several degrees below the astronomical horizon.
        # Extend the haze into the nadir; the shore must not end against a black bar.
        mrange.inputs["From Min"].default_value = -0.65
        mrange.inputs["From Max"].default_value = 0.78
        e1.position = 0.707
        eh.position = 0.456
        eh.color = hex_to_linear("#425778")
        ramp.color_ramp.elements.new(0.308).color = hex_to_linear("#263E59")
        ramp.color_ramp.elements.new(0.535).color = hex_to_linear("#223F60")
        ramp.color_ramp.interpolation = "B_SPLINE"
    nt.links.new(sep.outputs["Z"], mrange.inputs["Value"])
    nt.links.new(mrange.outputs["Result"], ramp.inputs["Fac"])

    if stars:
        # Restrained pinpoint stars only above horizon
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.location = (-450, -140)
        vor.inputs["Scale"].default_value = 260.0
        nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])

        sramp = nt.nodes.new("ShaderNodeValToRGB")
        sramp.location = (-240, -140)
        sramp.color_ramp.elements[0].position = 0.0
        sramp.color_ramp.elements[0].color = (0.95, 0.93, 0.86, 1.0)
        sramp.color_ramp.elements[1].position = 0.032
        sramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        nt.links.new(vor.outputs["Distance"], sramp.inputs["Fac"])

        # Mask stars by elevation Z > 0.08
        mask = nt.nodes.new("ShaderNodeMapRange")
        mask.location = (-240, -320)
        mask.inputs["From Min"].default_value = 0.07
        mask.inputs["From Max"].default_value = 0.25
        nt.links.new(sep.outputs["Z"], mask.inputs["Value"])

        star_mul = nt.nodes.new("ShaderNodeMix")
        star_mul.data_type = "RGBA"
        star_mul.blend_type = "MULTIPLY"
        star_mul.location = (0, -180)
        star_mul.inputs["Factor"].default_value = 1.0
        nt.links.new(sramp.outputs["Color"], star_mul.inputs[6])
        nt.links.new(mask.outputs["Result"], star_mul.inputs[7])

        add_sky = nt.nodes.new("ShaderNodeMix")
        add_sky.data_type = "RGBA"
        add_sky.blend_type = "ADD"
        add_sky.location = (200, 100)
        add_sky.inputs["Factor"].default_value = 0.65
        nt.links.new(ramp.outputs["Color"], add_sky.inputs[6])
        nt.links.new(star_mul.outputs[2], add_sky.inputs[7])
        nt.links.new(add_sky.outputs[2], bg.inputs["Color"])
    else:
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])

    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if vol_density > 0.0:
        vol = nt.nodes.new("ShaderNodeVolumeScatter")
        vol.location = (400, -140)
        vol.inputs["Color"].default_value = hex_to_linear(vol_hex)
        vol.inputs["Density"].default_value = vol_density
        vol.inputs["Anisotropy"].default_value = 0.45
        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    return world


def _build_nishita_world(
    scene: bpy.types.Scene,
    sun_elevation_deg: float,
    sun_rotation_deg: float,
    strength: float = 0.65,
    air_density: float = 1.2,
    dust_density: float = 1.0,
    ozone_density: float = 1.4,
    tint_hex: str | None = None,
    tint_factor: float = 0.0,
    vol_density: float = 0.0,
    vol_hex: str = "#9EB5BE",
) -> bpy.types.World:
    world = bpy.data.worlds.new("World_Nishita")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (620, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (380, 80)
    bg.inputs["Strength"].default_value = strength

    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.location = (-200, 100)
    sky.sky_type = "NISHITA"
    sky.sun_disc = True
    sky.sun_size = math.radians(0.65)
    sky.sun_intensity = 0.85
    sky.sun_elevation = math.radians(sun_elevation_deg)
    sky.sun_rotation = math.radians(sun_rotation_deg)
    sky.altitude = 12.0
    sky.air_density = air_density
    sky.dust_density = dust_density
    sky.ozone_density = ozone_density

    if tint_hex and tint_factor > 0.0:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MIX"
        mix.location = (120, 100)
        mix.inputs["Factor"].default_value = tint_factor
        mix.inputs[7].default_value = hex_to_linear(tint_hex)
        nt.links.new(sky.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bg.inputs["Color"])
    else:
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])

    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if vol_density > 0.0:
        vol = nt.nodes.new("ShaderNodeVolumeScatter")
        vol.location = (380, -140)
        vol.inputs["Color"].default_value = hex_to_linear(vol_hex)
        vol.inputs["Density"].default_value = vol_density
        vol.inputs["Anisotropy"].default_value = 0.52
        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    return world


def add_light(
    name: str,
    light_type: str = "AREA",
    location: Sequence[float] = (0.0, 0.0, 5.0),
    rotation_deg: Sequence[float] = (0.0, 0.0, 0.0),
    energy: float = 100.0,
    color_hex: str = "#FFE4BC",
    size: float = 1.0,
    spot_size_deg: float = 45.0,
) -> bpy.types.Object:
    """Create a physically scaled light in the Lighting collection."""
    lcol = ensure_collection("Lighting")
    ldata = bpy.data.lights.new(name=f"{name}_Data", type=light_type)
    ldata.energy = float(energy)
    rgba = hex_to_linear(color_hex)
    ldata.color = (rgba[0], rgba[1], rgba[2])
    if light_type == "AREA":
        ldata.size = float(size)
    elif light_type == "POINT":
        ldata.shadow_soft_size = float(size)
    elif light_type == "SPOT":
        ldata.shadow_soft_size = float(size)
        ldata.spot_size = math.radians(spot_size_deg)
        ldata.spot_blend = 0.35
    elif light_type == "SUN":
        ldata.angle = math.radians(max(0.5, size))

    lobj = bpy.data.objects.new(name, ldata)
    link_obj(lobj, lcol)
    lobj.location = location
    lobj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    return lobj


def setup_act_lighting(
    scene: bpy.types.Scene,
    act: int,
    sun_azimuth_deg: float = 35.0,
    enable_volume: bool = False,
    elevated: bool = False,
) -> bpy.types.World:
    """Apply the canonical lighting & atmosphere preset for Act 1..6."""
    if act == 1:
        # 借个道: Crisp cool-neutral early morning, low contrast, no orange sunset cast
        return _build_nishita_world(
            scene,
            sun_elevation_deg=14.0,
            sun_rotation_deg=sun_azimuth_deg,
            strength=0.58,
            air_density=1.3,
            dust_density=0.7,
            ozone_density=1.8,
            tint_hex="#687D7B",
            tint_factor=0.14,
            vol_density=0.0012 if enable_volume else 0.0,
            vol_hex="#8EA3A0",
        )
    elif act == 2:
        # 鸟飞出戏台: Clear open suburban air, low warm backlit reed gold
        return _build_nishita_world(
            scene,
            sun_elevation_deg=11.0,
            sun_rotation_deg=sun_azimuth_deg,
            strength=0.68,
            air_density=1.0,
            dust_density=1.15,
            ozone_density=1.3,
            tint_hex="#739099",
            tint_factor=0.08,
            vol_density=0.0008 if enable_volume else 0.0,
            vol_hex="#B5C2B8",
        )
    elif act == 3:
        # 新衣裳: Restrained desaturated indigo-slate environment so vermilion #B45143 sings
        return _build_nishita_world(
            scene,
            sun_elevation_deg=20.0,
            sun_rotation_deg=sun_azimuth_deg,
            strength=0.45,
            air_density=1.4,
            dust_density=0.9,
            ozone_density=2.2,
            tint_hex="#293F50",
            tint_factor=0.30,
            vol_density=0.0015 if enable_volume else 0.0,
            vol_hex="#465D70",
        )
    elif act == 4:
        # 去坐轮渡: Late golden hour slipping into luminous blue hour, steel blue sky + residual dusk horizon
        return _build_gradient_night_world(
            scene,
            zenith_hex="#183254",
            horizon_hex="#7A656B",
            nadir_hex="#0C1829",
            strength=1.15,
            stars=False,
            vol_density=0.0005 if enable_volume else 0.0,
            vol_hex="#2F465E",
        )
    elif act == 5:
        # 灯火过江: Deep luminous Huangpu night blue #142B45 with rich dusk-indigo horizon sheen
        return _build_gradient_night_world(
            scene,
            zenith_hex="#0F2340",
            horizon_hex="#3A4F73",
            nadir_hex="#071222",
            strength=1.15,
            stars=True,
            vol_density=0.0003 if enable_volume else 0.0,
            vol_hex="#18304D",
            elevated=elevated,
        )
    elif act == 6:
        # 灯火回环: Deep luminous riverside night matching opening bell reflection
        return _build_gradient_night_world(
            scene,
            zenith_hex="#0E213C",
            horizon_hex="#334B6E",
            nadir_hex="#06101E",
            strength=1.05,
            stars=True,
            vol_density=0.0,
        )
    else:
        raise ValueError(f"Invalid act number: {act}")
