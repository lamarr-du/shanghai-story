"""Photometric blue-hour sky, river and localized facade lights.

Pure Cycles scene lighting. Directions live in world coordinates and are not
billboards attached to the camera. No luminous or photographic backdrop mesh.
"""

from .craft import aim
from .lighting import add_light
from .materials import hex_to_linear
from .surfacing import Surface


def river_night(scene, *, aerial=False, dusk=False):
    nt = scene.world.node_tree
    nodes, links = nt.nodes, nt.links
    ramp = next(n for n in nodes if n.bl_idname == "ShaderNodeValToRGB")
    bg = next(n for n in nodes if n.type == "BACKGROUND")
    coord = next(n for n in nodes if n.type == "TEX_COORD")
    axis = next(n for n in nodes if n.type == "SEPXYZ")
    span = next(n for n in nodes if n.type == "MAP_RANGE")
    # Cycles exposes the world look ray through Generated. Existing signed
    # direction is retained; one band covers shore-facing down-rays in air.
    links.new(coord.outputs["Generated"], axis.inputs[0])
    span.inputs["From Min"].default_value = -0.49 if aerial else -0.23
    span.inputs["From Max"].default_value = 0.61 if aerial else 0.35
    stops = (
        [
            (0, "101D34"),
            (0.19, "22344E"),
            (0.37, "364863"),
            (0.49, "424F6D"),
            (0.63, "30446C"),
            (1, "192949"),
        ]
        if aerial
        else [
            (0, "0A172B"),
            (0.21, "1B2A48"),
            (0.35, "465778"),
            (0.46, "374D7A"),
            (0.64, "2A4274"),
            (1, "172F5F"),
        ]
    )
    if dusk:
        stops[2] = (stops[2][0], "535971")
        stops[3] = (stops[3][0], "435777")
    while len(ramp.color_ramp.elements) > 2:
        ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
    for i, (t, c) in enumerate(stops):
        node = ramp.color_ramp.elements[i] if i < 2 else ramp.color_ramp.elements.new(t)
        node.position = t
        node.color = hex_to_linear(c)
    ramp.color_ramp.interpolation = "EASE"
    meter = nodes.new("ShaderNodeVectorMath")
    meter.operation = "DOT_PRODUCT"
    links.new(coord.outputs["Generated"], meter.inputs[0])
    meter.inputs[1].default_value = (0.91, 0.403, 0)
    side = nodes.new("ShaderNodeMapRange")
    side.inputs["From Min"].default_value = -1
    side.inputs["From Max"].default_value = 1
    side.inputs["To Min"].default_value = 0.52
    side.inputs["To Max"].default_value = 1.23
    links.new(meter.outputs["Value"], side.inputs["Value"])
    links.new(side.outputs["Result"], bg.inputs["Strength"])
    prior = bg.inputs["Color"].links[0].from_socket
    vec = nodes.new("ShaderNodeVectorMath")
    vec.operation = "MULTIPLY"
    links.new(coord.outputs["Generated"], vec.inputs[0])
    vec.inputs[1].default_value = (1.1, 1.45, 6.3)
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 2.2
    noise.inputs["Distortion"].default_value = 0.75
    links.new(vec.outputs[0], noise.inputs["Vector"])
    cloud = nodes.new("ShaderNodeMapRange")
    cloud.interpolation_type = "SMOOTHERSTEP"
    cloud.inputs["From Min"].default_value = 0.46
    cloud.inputs["From Max"].default_value = 0.70
    cloud.inputs["To Min"].default_value = 0.951 if aerial else 0.937
    cloud.inputs["To Max"].default_value = 1.083 if aerial else 1.124
    links.new(noise.outputs["Fac"], cloud.inputs["Value"])
    screen = nodes.new("ShaderNodeMixRGB")
    screen.blend_type = "MULTIPLY"
    screen.inputs[0].default_value = 1
    links.new(prior, screen.inputs[1])
    links.new(cloud.outputs[0], screen.inputs[2])
    links.new(screen.outputs[0], bg.inputs["Color"])
    sky = add_light(
        "Night · residual western skylight",
        "SUN",
        energy=0.24 if aerial else 0.29,
        color_hex="A9C1F2",
        rotation_deg=(70, 21, -53),
        size=10,
    )
    sky.data.specular_factor = 0.79
    sky = add_light(
        "Night · cool opposite sky",
        "SUN",
        energy=0.081,
        color_hex="7698D2",
        rotation_deg=(60, -24, 138),
        size=16,
    )
    sky.data.specular_factor = 0.65


def moving_water(river, *, aerial=False):
    mat = river.data.materials[0]
    g = Surface(mat)
    nt = g.tree
    bump = next(n for n in nt.nodes if n.type == "BUMP")
    levels = [n for n in nt.nodes if n.type == "TEX_NOISE" and n.noise_dimensions == "4D"]
    bump.inputs["Strength"].default_value = 0.37 if not aerial else 0.43
    bump.inputs["Distance"].default_value = 0.145 if not aerial else 0.255
    g.bs.inputs["Base Color"].default_value = hex_to_linear("112138" if aerial else "0B1C2F")
    g.bs.inputs["Coat Weight"].default_value = 0.12
    g.bs.inputs["Coat Roughness"].default_value = 0.091
    broad = g.noise(0.069, y=595, detail=3.3, distort=0.21)
    g.wire(g.map(broad, 0.049, 0.097, 0.22, 0.76), g.bs.inputs["Roughness"])
    # Keep the shared animated river clock; harmonics are in the same mapping.
    tex = next(n for n in nt.nodes if n.type == "MAPPING")
    tex.inputs["Scale"].default_value = (0.314, 2.73, 0.88) if not aerial else (0.46, 2.06, 0.96)
    cross = g.node("VectorMath", -1120, -532)
    cross.operation = "MULTIPLY"
    g.wire(tex.outputs["Vector"], cross.inputs[0])
    cross.inputs[1].default_value = (0.40, 1.39, 1) if not aerial else (0.17, 0.39, 1)
    chop = g.noise(1.09 if not aerial else 0.89, -610, detail=2.8, vector=cross.outputs[0], distort=0.37)
    longroll = g.bump(chop, 0.171 if not aerial else 0.335, 0.39, bump.outputs["Normal"], x=180, y=-679)
    # Ship-wave-length ripples stretch across the view, disturbed by wind
    # over tens of metres. The phase rides the *same* animated mapping at
    # both sides of the ferry edit. This does not move the river or wake Z.
    grow = g.node("VectorMath", -972, -848)
    grow.operation = "MULTIPLY"
    g.wire(tex.outputs["Vector"], grow.inputs[0])
    grow.inputs[1].default_value = (0.094, 0.146, 1) if aerial else (0.24, 0.42, 1)
    lightwaves = g.node("TexWave", -691, -823)
    lightwaves.wave_type = "BANDS"
    lightwaves.bands_direction = "Y"
    lightwaves.wave_profile = "SIN"
    g.wire(grow.outputs[0], lightwaves.inputs["Vector"])
    lightwaves.inputs["Scale"].default_value = 0.34 if aerial else 0.63
    lightwaves.inputs["Distortion"].default_value = 2.46 if aerial else 3.09
    lightwaves.inputs["Detail"].default_value = 2.1
    lightwaves.inputs["Detail Scale"].default_value = 0.69
    modulation = g.map(broad, 0.22, 0.64, 0.302, 0.673, y=-911)
    micro = g.bump(
        lightwaves.outputs["Fac"], 0.084 if aerial else 0.047, modulation, longroll, x=390, y=-816
    )
    g.wire(micro, g.bs.inputs["Normal"])
    g.wire(micro, g.bs.inputs["Coat Normal"])
    if aerial:
        # A weak, colored multiple-scattering floor in the water itself,
        # supplemented by a broad open-sky patch reflected across wave crests.
        g.bs.inputs["Emission Color"].default_value = hex_to_linear("213C59")
        absorbed = g.map(broad, 0.046, 0.143, 0.257, 0.758)
        capillary = g.map(lightwaves.outputs["Fac"], 0.681, 1.125, 0.26, 0.78)
        g.wire(g.blend(absorbed, capillary), g.bs.inputs["Emission Strength"])

    for n in levels:
        n.inputs["Detail"].default_value = 3.8


def facade_spot(root, name, p, q, energy, color, angle=50, radius=2):
    lamp = aim(
        add_light(name, "SPOT", p, energy=energy, color_hex=color, spot_size_deg=angle, size=radius), q
    )
    lamp.parent = root
    lamp.data.spot_blend = 0.69
    lamp.data.specular_factor = 0.71
    return lamp


def facade_area(root, name, p, q, energy, color, size, size_y=None):
    lamp = aim(add_light(name, "AREA", p, energy=energy, color_hex=color, size=size), q)
    if size_y is not None:
        lamp.data.shape = "RECTANGLE"
        lamp.data.size_y = size_y
    lamp.parent = root
    lamp.data.specular_factor = 0.73
    return lamp


def humid_basin(name, centre, size, *, density=0.00019, spread=310):
    """Bounded scattering in the part of the basin occupied by humid air.

    Finite height keeps the sky clean instead of dimming the entire world.
    This is an optical medium, not a colored plane or a fitted camera gradient.
    """
    from .materials import _new_mat
    from .craft import Batch

    m, nt, bs = _new_mat(name)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    nt.nodes.remove(bs)
    nodes, links = nt.nodes, nt.links
    geo = nodes.new("ShaderNodeNewGeometry")
    axis = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geo.outputs["Position"], axis.inputs[0])
    h = nodes.new("ShaderNodeMapRange")
    h.interpolation_type = "SMOOTHSTEP"
    h.inputs["From Min"].default_value = 4
    h.inputs["From Max"].default_value = spread
    h.inputs["To Min"].default_value = density
    h.inputs["To Max"].default_value = 0.000005
    links.new(axis.outputs["Z"], h.inputs["Value"])
    vol = nodes.new("ShaderNodeVolumePrincipled")
    links.new(h.outputs["Result"], vol.inputs["Density"])
    links.new(vol.outputs["Volume"], out.inputs["Volume"])
    vol.inputs["Color"].default_value = (0.68, 0.75, 0.90, 1)
    vol.inputs["Anisotropy"].default_value = 0.27
    vol.inputs["Absorption Color"].default_value = (0.25, 0.29, 0.38, 1)
    vol.inputs["Emission Color"].default_value = (0.096, 0.137, 0.238, 1)
    gain = nodes.new("ShaderNodeMath")
    gain.operation = "MULTIPLY"
    gain.inputs[1].default_value = 0.089
    links.new(h.outputs["Result"], gain.inputs[0])
    links.new(gain.outputs[0], vol.inputs["Emission Strength"])
    b = Batch(name)
    b.box(centre, size, m)
    return b.build()
