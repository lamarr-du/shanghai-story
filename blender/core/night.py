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


def bund_at_night(scene, *, finale=False):
    """Low chroma in distant night air; restrained cloud lit by the city below."""
    nt = scene.world.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    tex = next(n for n in nt.nodes if n.type == "TEX_COORD")
    ramp = next(n for n in nt.nodes if n.type == "VALTORGB")
    axis = next(n for n in nt.nodes if n.type == "SEPXYZ")
    span = next(n for n in nt.nodes if n.type == "MAP_RANGE")
    links = nt.links
    links.new(tex.outputs["Generated"], axis.inputs[0])
    span.inputs["From Min"].default_value = -0.21
    span.inputs["From Max"].default_value = 0.75
    for e in list(ramp.color_ramp.elements)[1:-1]:
        ramp.color_ramp.elements.remove(e)
    shades = (
        ("292D36", "403C45", "49444D", "2E303C", "282D3A")
        if finale
        else ("272A34", "323541", "42495A", "343D50", "223041")
    )
    # The original zenith stop is at 0.42. Move both endpoints before
    # inserting internal stops: looking up [-1] after insertion at 0.57
    # would overwrite the new stop and leave an accidental blue spike.
    endpoints = ramp.color_ramp.elements
    endpoints[0].position = 0
    endpoints[-1].position = 1
    endpoints[0].color = hex_to_linear(shades[0])
    endpoints[-1].color = hex_to_linear(shades[-1])
    for pos, c in zip((0.175, 0.295, 0.57), shades[1:-1]):
        endpoints.new(pos).color = hex_to_linear(c)
    bg.inputs["Strength"].default_value = 0.78 if finale else 0.85
    n = nt.nodes.new("ShaderNodeVectorMath")
    n.operation = "MULTIPLY"
    n.inputs[1].default_value = (1.87, 2.41, 6.12)
    links.new(tex.outputs["Generated"], n.inputs[0])
    cloud = nt.nodes.new("ShaderNodeTexNoise")
    links.new(n.outputs[0], cloud.inputs["Vector"])
    cloud.inputs["Scale"].default_value = 3.67
    cloud.inputs["Detail"].default_value = 3.53
    cloud.inputs["Distortion"].default_value = 0.76
    cloudmap = nt.nodes.new("ShaderNodeMapRange")
    links.new(cloud.outputs["Fac"], cloudmap.inputs["Value"])
    cloudmap.inputs["From Min"].default_value = 0.35
    cloudmap.inputs["From Max"].default_value = 0.64
    cloudmap.inputs["To Min"].default_value = 0.95 if finale else 0.91
    cloudmap.inputs["To Max"].default_value = 1.055 if finale else 1.102
    sky = nt.nodes.new("ShaderNodeMixRGB")
    sky.blend_type = "MULTIPLY"
    sky.inputs["Fac"].default_value = 1
    # Preserve any existing night star treatment, then attenuate it in city skyglow.
    links.new(bg.inputs["Color"].links[0].from_socket, sky.inputs[1])
    links.new(cloudmap.outputs[0], sky.inputs[2])
    links.new(sky.outputs[0], bg.inputs["Color"])


def _broken_reach_crests(g, texture, y=-2100):
    """Mixed wind directions and interrupted crests in advected metres."""
    turn = g.noise(0.98, y, detail=2.7, vector=texture, distort=0.41)
    steer = g.map(turn, -0.69, 0.68, 0.29, 0.71, x=-902, y=y + 83)
    vortex = g.node("VectorRotate", -745, y)
    vortex.rotation_type = "AXIS_ANGLE"
    vortex.inputs["Axis"].default_value = (0, 0, 1)
    g.wire(texture, vortex.inputs["Vector"])
    g.wire(steer, vortex.inputs["Angle"])
    uv = g.stretch((1.8, 1.41, 0.84), y=y - 126, coord=vortex.outputs["Vector"])
    small = g.noise(2.46, y - 155, detail=2.3, vector=uv, distort=0.84)
    low = g.noise(
        1.94,
        y - 370,
        detail=2.4,
        vector=g.stretch((2.88, 1.65, 0.93), y=y - 348, coord=texture),
        distort=0.83,
    )
    gate = g.map(low, 0.021, 1, 0.346, 0.656, x=-501, y=y - 362)
    thin = g.map(small, 0.003, 1.14, 0.483, 0.746, x=-498, y=y - 142)
    t = g.node("Math", -298, y - 182)
    t.operation = "MULTIPLY"
    g.wire(gate, t.inputs[0])
    g.wire(thin, t.inputs[1])
    return t.outputs["Value"], low


def bund_ripples(river, *, finale=False):
    """Capillary texture across the direction of travel with independent broad wind chop."""
    moving_water(river)
    g = Surface(river.data.materials[0])
    nt = g.tree
    g.bs.inputs["Coat Weight"].default_value = 0.17
    g.bs.inputs["Coat Roughness"].default_value = 0.088
    prior = g.bs.inputs["Normal"].links[0].from_socket
    texture = next(n for n in nt.nodes if n.type == "MAPPING").outputs["Vector"]
    vector = g.stretch((0.71, 1.15, 1), y=-1104, coord=texture)
    broad = g.noise(0.225, -1114, vector=vector, detail=3.18, distort=0.65)
    texture_node = next(n for n in nt.nodes if n.type == "MAPPING")
    texture_node.inputs["Scale"].default_value = (0.63, 2.65, 0.88)
    ripple = g.noise(1.79, -1199, vector=vector, detail=4.40, distort=0.93)
    ripple_strength = g.map(broad, 0.267, 0.657, 0.54, 0.88, y=-1247)
    g.wire(
        g.bump(ripple, 0.092 if finale else 0.153, ripple_strength, prior, x=550, y=-1205),
        g.bs.inputs["Normal"],
    )
    g.wire(g.bs.inputs["Normal"].links[0].from_socket, g.bs.inputs["Coat Normal"])
    g.wire(
        g.map(broad, 0.064 if finale else 0.047, 0.155 if finale else 0.124, 0.26, 0.73, y=-1310),
        g.bs.inputs["Roughness"],
    )
    g.bs.inputs["Base Color"].default_value = hex_to_linear("12171B")
    g.bs.inputs["Coat Weight"].default_value = 0.54
    g.bs.inputs["Coat Roughness"].default_value = 0.063 if finale else 0.055
    # A second short, slightly diagonal front races ahead of the broader wave
    # field; resolved crests read as small specular glints, not whole columns.
    angular = g.node("VectorMath", -1200, -1460)
    angular.operation = "ADD"
    weave = g.stretch((1.47, 0.77, 1), y=-1520, coord=texture)
    g.wire(weave, angular.inputs[0])
    g.wire(g.noise(0.84, -1430, detail=3, vector=texture, distort=0.22), angular.inputs[1])
    crest = g.noise(4.25, -1500, detail=2.82, vector=angular.outputs["Vector"], distort=1.03)
    last = g.bs.inputs["Normal"].links[0].from_socket
    out = g.bump(crest, 0.043 if finale else 0.071, 0.69, last, x=660, y=-1460)
    # A compact ridge field concentrates highlights into tiny broken, asymmetric
    # fronts aligned with local flow. Keep both specular lobes on these normals.
    tight = g.stretch((0.81, 2.71, 1), y=-1638, coord=texture)
    sharp = g.node("TexWave", -666, -1680)
    sharp.wave_type = "BANDS"
    sharp.bands_direction = "Y"
    sharp.wave_profile = "SIN"
    g.wire(tight, sharp.inputs["Vector"])
    sharp.inputs["Scale"].default_value = 1.41
    sharp.inputs["Distortion"].default_value = 8.7
    sharp.inputs["Detail"].default_value = 4.6
    sharp.inputs["Detail Scale"].default_value = 2.71
    strength = g.map(
        g.noise(0.89, y=-1770, vector=tight, detail=2.7, distort=0.44), 0.18, 0.83, 0.24, 0.68, y=-1765
    )
    out = g.bump(sharp.outputs["Fac"], 0.013 if finale else 0.026, strength, out, x=822, y=-1641)
    g.wire(out, g.bs.inputs["Normal"])
    # Saltwater Fresnel is sharper than the reflected city glow. Its
    # tangential crests and broader base respond independently.
    capillary = g.bump(sharp.outputs["Fac"], 0.018 if finale else 0.023, 0.62, last, x=811, y=-1832)
    g.wire(capillary, g.bs.inputs["Coat Normal"])
    # Short capillary fronts break in patches across the wind rather than
    # running as an uninterrupted comb. World-coordinate noise is advected
    # with the existing river texture, not fixed in screen space.
    branch = g.stretch((3.14, 1.53, 1), y=-1931, coord=texture)
    small = g.noise(6.42, -1950, detail=2.6, vector=branch, distort=0.81)
    seam = g.noise(
        1.79, -2100, detail=3.2, vector=g.stretch((1.24, 1.65, 1), y=-2100, coord=texture), distort=0.64
    )
    gain = g.map(seam, 0.12, 0.82, 0.34, 0.64, x=602, y=-2201)
    fine = g.bump(small, 0.012 if finale else 0.028, gain, capillary, x=1041, y=-1934)
    g.wire(fine, g.bs.inputs["Coat Normal"])
    if not finale:
        # Demote coherent strip reflection to the underlying coat. Local
        # facets alone define the intermittent narrow crests.
        discrete, dark = _broken_reach_crests(g, texture, -2470)
        nr = g.bump(discrete, 0.033, 0.74, fine, x=1211, y=-2201)
        g.wire(nr, g.bs.inputs["Coat Normal"])
        g.wire(g.bump(dark, 0.018, 0.52, out, x=1133, y=-2060), g.bs.inputs["Normal"])
        g.wire(g.map(dark, 0.065, 0.162, 0.303, 0.714, x=967, y=-2450), g.bs.inputs["Roughness"])
        g.wire(g.map(dark, 0.043, 0.101, 0.39, 0.699, x=966, y=-2630), g.bs.inputs["Coat Roughness"])
        g.bs.inputs["Coat Weight"].default_value = 0.46
    if finale:
        flecks, wind = _broken_reach_crests(g, texture, -2470)
        # Finale has a much longer view of the water. Closer low relief
        # flecks should interrupt the reflection, not raise the whole reach.
        g.wire(g.bump(flecks, 0.009, 0.41, fine, x=1130, y=-2380), g.bs.inputs["Coat Normal"])
        g.wire(g.map(wind, 0.076, 0.172, 0.34, 0.703, x=995, y=-2550), g.bs.inputs["Roughness"])
    g.bs.inputs["Specular IOR Level"].default_value = 0.71 if finale else 0.55


def quay_bounced_radiance(
    river, source_locations, *, distance_scale=1.0, emission="E3B98F", amplitude=1.0
):
    """Approximate just the unresolved reflection tail of the local lamps.

    A BSDF still traces the buildings, cruiser and water normally. This
    supplemental sub-grid term follows the *actual* lamp directions and the
    current ray direction, and is broken by the animated capillary field. It
    is not a screen plane or HDR photograph. Never bake target pixels here.
    """
    g = Surface(river.data.materials[0])
    nt = g.tree
    tex = next(n for n in nt.nodes if n.type == "MAPPING").outputs["Vector"]
    geom = g.node("NewGeometry", -1850, -2150)
    p = geom.outputs["Position"]
    ray = geom.outputs["Incoming"]

    def vec(op, a, b, x, y):
        n = g.node("VectorMath", x, y)
        n.operation = op
        g.wire(a, n.inputs[0])
        if b is not None:
            g.wire(b, n.inputs[1])
        return n.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else "Vector"]

    def f(op, a, b, x, y):
        n = g.node("Math", x, y)
        n.operation = op
        g.wire(a, n.inputs[0])
        g.wire(b, n.inputs[1])
        return n.outputs[0]

    raw = g.bs.inputs["Coat Normal"].links[0].from_socket
    eye = vec("NORMALIZE", ray, None, -1670, -2240)
    scale = g.node("VectorMath", -1740, -2540)
    scale.operation = "MULTIPLY"
    g.wire(eye, scale.inputs[0])
    scale.inputs[1].default_value = (1, 1, 0)
    at = scale.outputs["Vector"]
    eye_plane = vec("NORMALIZE", at, None, -1580, -2540)
    result = 0.0
    column = 0.0
    ambient_sum = 0.0
    for i, (x, y, z, power) in enumerate(source_locations):
        row = -2170 - 132 * i
        delta = vec("SUBTRACT", (x, y, z), p, -1550, row)
        inc = vec("NORMALIZE", delta, None, -1340, row)
        half = vec("NORMALIZE", vec("ADD", inc, eye, -1180, row), None, -1000, row)
        aligned = vec("DOT_PRODUCT", raw, half, -816, row)
        lobe = g.map(aligned, 0.0, 1.0, 0.871, 0.997, x=-663, y=row)
        lobe = f("POWER", lobe, 1.83, -500, row)
        distance = vec("LENGTH", delta, None, -801, row - 62)
        falloff = g.map(
            distance, 1.844, 0.048, 9 * distance_scale, 114 * distance_scale, x=-661, y=row - 62
        )
        term = f("MULTIPLY", f("MULTIPLY", lobe, falloff, -312, row), power, -164, row)
        result = f("ADD", result, term, 12, row)

        # At a given water point the reflected glow of a lamp lies on the
        # bearing between the optical ray and that actual fixed installation.
        # This yields perspective-correct long columns without a plate.
        room = g.node("VectorMath", -953, row - 77)
        room.operation = "MULTIPLY"
        g.wire(delta, room.inputs[0])
        room.inputs[1].default_value = (1, 1, 0)
        horizontal = vec("NORMALIZE", room.outputs["Vector"], None, -810, row - 108)
        bearing = f(
            "ABSOLUTE", vec("DOT_PRODUCT", horizontal, eye_plane, -687, row - 98), 0, -529, row - 98
        )
        angle = g.map(bearing, 0.0, 1.0, 0.946 if i % 3 == 0 else 0.962, 0.9983, x=-409, y=row - 99)
        angle = f("POWER", angle, 3.14 if i in (0, 3, 7) else 2.43, -255, row - 102)
        gain = f("MULTIPLY", falloff, power * (5.12 if i in (1, 4, 6) else 2.92), -154, row - 102)
        chord = f("MULTIPLY", gain, angle, 0, row - 102)
        if distance_scale < 2:
            angle_mask = g.map(aligned, 0.61, 1.045, 0.83, 0.9953, x=-166, y=row - 139)
            chord = f("MULTIPLY", chord, angle_mask, 27, row - 140)
        column = f("ADD", column, chord, 150, row - 105)
        ambient_sum = f(
            "ADD", ambient_sum, f("MULTIPLY", falloff, power * 0.037, 0, row - 84), 150, row - 75
        )
    # Sub-wavelength wavelets: elongated in X, disrupted at several scales in Y.
    uv = g.stretch((1.43, 1.89, 1), y=-2000, coord=tex)
    scatter = g.noise(1.46, -2040, detail=3.62, vector=uv, distort=1.09)
    crest = g.map(scatter, 0.012, 1.12, 0.384, 0.698, x=-540, y=-2020)
    flicker = f("POWER", crest, 3.74, -330, -2040)
    direct = f("MULTIPLY", result, 0.75 if distance_scale < 2 else 0.87, 153, -2150)
    combined = f("ADD", direct, column, 278, -2180)
    if distance_scale < 2:
        discrete, dark = _broken_reach_crests(g, tex, -4250)
        crest_response = g.map(discrete, 0.014, 1.28, 0.137, 0.492, x=191, y=-4360)
        peak = f("POWER", crest_response, 2.43, 314, -4400)
        peak = f("MULTIPLY", peak, 3.01, 389, -4430)
        # Lateral direction follows each actual lamp; only the local
        # breaking microfaces carry the sharp lobe. Give unlit water small
        # roughness variations without inventing a coherent gold strip.
        wave_zone = g.noise(
            0.81,
            -4460,
            detail=3.13,
            vector=g.stretch((1.52, 1.11, 0.83), y=-4490, coord=tex),
            distort=1.01,
        )
        distribution = g.map(wave_zone, 0.12, 0.92, 0.338, 0.648, x=361, y=-4490)
        peak = f("MULTIPLY", peak, distribution, 419, -4470)
        fine = f("MULTIPLY", column, peak, 564, -4410)
        broad = f("MULTIPLY", direct, f("MULTIPLY", flicker, 0.34, 378, -4560), 530, -4560)
        main = f("ADD", fine, broad, 640, -4470)
        ambient = f(
            "MULTIPLY", ambient_sum, g.map(dark, 0.24, 0.73, 0.289, 0.687, x=471, y=-4720), 432, -4670
        )
        gain = f("ADD", main, ambient, 733, -4560)
    else:
        main = f("MULTIPLY", combined, flicker, 438, -2180)
        ambient = f("MULTIPLY", ambient_sum, crest, 432, -2260)
        gain = f("ADD", main, ambient, 623, -2260)
    g.bs.inputs["Emission Color"].default_value = hex_to_linear(emission)
    g.wire(f("MULTIPLY", gain, amplitude, 733, -2240), g.bs.inputs["Emission Strength"])


def metric_reach_wave_mesh(river, *, limits=(-100, 100, -77, -4), last=90, keep_wake_y=-46):
    """Replace a flat reach of the bell set by a sampled metric wave surface.

    Long swell drives two basis keys (sin/cos), dependent on frame but not the
    camera. The shore itself and the edge station used by the wake stay at tide
    datum. Smaller wind ripples and phase dispersion remain in the shader.
    """
    import bpy
    import numpy as np

    old = river.data
    lo = np.min([tuple(v.co) for v in old.vertices], axis=0)
    hi = np.max([tuple(v.co) for v in old.vertices], axis=0)
    xl, xr, y0, y1 = limits
    xs = np.concatenate(
        (
            np.linspace(lo[0], xl, 12)[:-1],
            np.linspace(xl, xr, 414),
            np.linspace(xr, hi[0], 12)[1:],
        )
    )
    ys = np.concatenate(
        (
            np.linspace(lo[1], y0, 12)[:-1],
            np.linspace(y0, y1, 219),
            np.linspace(y1, hi[1], 10)[1:],
        )
    )
    nx, ny = len(xs), len(ys)
    X, Y = np.meshgrid(xs, ys)
    fade = np.minimum(np.clip((X - xs[0]) / 12, 0, 1), np.clip((xs[-1] - X) / 12, 0, 1))
    fade *= np.minimum(np.clip((Y - ys[0]) / 22, 0, 1), np.clip((ys[-1] - Y) / 14, 0, 1))
    # Keep the variable field shallow beside the hull & the retaining wall.
    fade *= 0.82 - (0.54 * np.exp(-(((Y - keep_wake_y) / 2.82) ** 2)))
    phase = (
        0.394 * X + 2.94 * Y + 0.93 * np.sin(0.329 * X + 0.42 * Y) + 0.62 * np.sin(0.73 * X - 0.49 * Y)
    )
    cross = -1.02 * X + 3.23 * Y + 0.45 * np.sin(0.46 * X - 0.83 * Y)
    dy0 = fade * (0.025 * np.sin(phase) + 0.011 * np.sin(cross))
    dy1 = fade * (0.025 * np.cos(phase) + 0.011 * np.cos(cross))
    pts = np.column_stack((X.ravel(), Y.ravel(), np.full(nx * ny, lo[2])))
    faces = [(i, i + 1, i + nx + 1, i + nx) for i in range(nx * ny - nx) if i % nx != nx - 1]
    mesh = bpy.data.meshes.new("Huangpu · mirror reach metric wind swell")
    mesh.from_pydata(pts, [], faces)
    mesh.materials.append(old.materials[0])
    mesh.polygons.foreach_set("use_smooth", np.full(len(faces), True))
    mesh.update()
    river.data = mesh
    river.shape_key_add(name="Still tide reference")
    # Signed amplitude represents the two quadratures without any frame retime.
    for name, z, fn in (
        ("Swell quadrature A", dy0, np.cos),
        ("Swell quadrature B", dy1, np.sin),
    ):
        key = river.shape_key_add(name=name, from_mix=False)
        key.slider_min = -1.01
        disp = pts.copy()
        disp[:, 2] += z.ravel()
        key.data.foreach_set("co", disp.astype("float32", copy=False).ravel())
        for f in range(-5, last + 7, 3):
            key.value = float(fn(f * 0.047))
            key.keyframe_insert(data_path="value", frame=f)
    bpy.data.meshes.remove(old)
