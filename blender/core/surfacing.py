"""Physical-scale surfacing shared by the six acts.

Everything is evaluated from object-space position. Neither the grain nor the wear can
swim across windblown cloth or moving vehicles. Colour, specular breakup and relief
are separate scales; avoid a single screen-space 'grain' pretending to be texture.
"""

from __future__ import annotations
import bpy
from .materials import _new_mat, hex_to_linear


def _tint(hex_code, value):
    return tuple(x * value for x in hex_to_linear(hex_code)[:3]) + (1.0,)


class Surface:
    def __init__(self, mat):
        self.mat = mat
        self.tree = mat.node_tree
        self.bs = next(x for x in self.tree.nodes if x.type == "BSDF_PRINCIPLED")
        self.coord = self.node("TexCoord", -1450, 80).outputs["Object"]

    def node(self, kind, x, y):
        n = self.tree.nodes.new("ShaderNode" + kind)
        n.location = x, y
        return n

    def wire(self, val, sock):
        if isinstance(val, bpy.types.NodeSocket):
            self.tree.links.new(val, sock)
        else:
            sock.default_value = val

    def noise(self, scale, y=240, *, detail=4, vector=None, distort=0.15):
        n = self.node("TexNoise", -850, y)
        self.wire(vector or self.coord, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = 0.63
        n.inputs["Distortion"].default_value = distort
        return n.outputs["Fac"]

    def stretch(self, vec, y=120, coord=None):
        n = self.node("VectorMath", -1140, y)
        n.operation = "MULTIPLY"
        self.wire(coord or self.coord, n.inputs[0])
        n.inputs[1].default_value = vec
        return n.outputs[0]

    def col(self, fac, stops, x=-560, y=280):
        n = self.node("ValToRGB", x, y)
        self.wire(fac, n.inputs[0])
        for i, (point, c) in enumerate(stops):
            e = n.color_ramp.elements[i] if i < 2 else n.color_ramp.elements.new(point)
            e.position = point
            e.color = hex_to_linear(c) if isinstance(c, str) else c
        return n.outputs[0]

    def blend(self, a, b, factor=1, op="MULTIPLY", x=-240, y=150):
        n = self.node("MixRGB", x, y)
        n.blend_type = op
        self.wire(factor, n.inputs[0])
        self.wire(a, n.inputs[1])
        self.wire(b, n.inputs[2])
        return n.outputs[0]

    def map(self, fac, lo, hi, f0=0.25, f1=0.75, x=-500, y=-200):
        n = self.node("MapRange", x, y)
        self.wire(fac, n.inputs["Value"])
        for k, v in zip(("From Min", "From Max", "To Min", "To Max"), (f0, f1, lo, hi)):
            n.inputs[k].default_value = v
        return n.outputs[0]

    def bump(self, fac, dist, strength=0.4, prior=None, invert=False, x=-70, y=-450):
        n = self.node("Bump", x, y)
        n.inputs["Strength"].default_value = strength
        n.inputs["Distance"].default_value = dist
        n.invert = invert
        self.wire(fac, n.inputs["Height"])
        if prior:
            self.wire(prior, n.inputs["Normal"])
        return n.outputs["Normal"]

    def finish(self, color, rough, bump=None, metal=0, coat=0):
        for name, value in [
            ("Base Color", color),
            ("Roughness", rough),
            ("Metallic", metal),
            ("Coat Weight", coat),
        ]:
            self.wire(value, self.bs.inputs[name])
        if bump:
            self.wire(bump, self.bs.inputs["Normal"])
        return self.mat


def surface(name, base, kind="stone", rough=None, metal=0, *, scale=1, contrast=1):
    """Spatial frequencies are cycles/m in unscaled, metric local meshes."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, _, _ = _new_mat(name)
    mat.diffuse_color = hex_to_linear(base)
    g = Surface(mat)
    # grain, relief distance, tonal contrast, roughness, several metres of wear variation
    fine, dist, amp, default, macro = {
        "stone": (16, 0.017, 0.51, 0.72, 0.92),
        "street": (38, 0.014, 0.84, 0.67, 0.48),
        "lime": (21, 0.008, 0.33, 0.78, 0.65),
        "bark": (8, 0.042, 0.85, 0.88, 0.65),
        "mud": (14, 0.019, 0.89, 0.52, 0.12),
        "wood": (18, 0.004, 0.64, 0.43, 1.9),
        "paint": (53, 0.0015, 0.25, 0.34, 3.6),
        "steel": (180, 0.00035, 0.17, 0.27, 12.0),
        "clay": (80, 0.0014, 0.32, 0.56, 6.5),
        "paper": (280, 0.00024, 0.24, 0.63, 30.0),
        "pastry": (430, 0.0017, 0.62, 0.55, 68.0),
        "crisp": (320, 0.0021, 1.16, 0.39, 83.0),
        "terrain": (1.1, 0.24, 0.98, 0.80, 0.035),
        "silk": (580, 0.00022, 0.30, 0.42, 16.0),
    }[kind]
    rough = default if rough is None else rough
    amp *= contrast
    mapping = {
        "wood": (0.085, 1.0, 0.4),
        "bark": (1, 1, 0.22),
        "mud": (1, 0.4, 1),
        "steel": (0.12, 1, 0.18),
        "street": (0.95, 0.62, 1),
        "silk": (0.55, 1, 1),
        "terrain": (1, 0.34, 1),
    }
    vec = g.stretch(mapping[kind]) if kind in mapping else g.coord
    broad = g.noise(macro * scale, 480, vector=vec, distort=0.32)
    finefield = g.noise(fine * scale, -90, vector=vec, detail=3, distort=0.27)
    tint = g.col(
        broad, [(0.26, _tint(base, max(0.1, 1 - 0.75 * amp))), (0.70, _tint(base, 1 + 0.74 * amp))]
    )
    gain = g.map(finefield, max(0.08, 1 - 0.95 * amp), 1 + 0.83 * amp, 0.29, 0.73, x=-565, y=60)
    if kind == "crisp":
        tint = g.col(broad, [(0.25, "6D2B0D"), (0.48, "C96820"), (0.57, "E5993B"), (0.73, "FFCD68")])
    elif kind == "bark":
        tint = g.col(
            broad,
            [
                (0.25, "44372F"),
                (0.44, "6A5947"),
                (0.48, "868260"),
                (0.56, "A59A78"),
                (0.59, "C1B99A"),
                (0.72, "C8B996"),
            ],
        )
    elif kind == "street":
        # tar patches and variations in moisture, not glossy uniform vinyl
        roughness = g.map(broad, max(0.18, rough - 0.38), min(0.95, rough + 0.16), 0.34, 0.58)
    elif kind == "silk":
        g.bs.inputs["Sheen Weight"].default_value = 0.34
        g.bs.inputs["Anisotropic"].default_value = 0.52
    if kind != "street":
        roughness = g.map(finefield, max(0.07, rough - 0.21), min(0.98, rough + 0.14), 0.28, 0.71)
    return g.finish(
        g.blend(tint, gain),
        roughness,
        g.bump(finefield, dist / scale, 0.44),
        metal,
        0.12 if kind in ("paint", "steel", "wood", "silk") else 0,
    )


def masonry(
    name,
    face,
    alt,
    mortar,
    *,
    size=(0.245, 0.082),
    joint=0.005,
    vertical=True,
    offset=0.5,
    rough=0.76,
    distress=0.42,
    relief=0.006,
):
    """Metric staggered brick / flagstone. XY for pavement, X+Y and Z for walls."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, _, _ = _new_mat(name)
    mat.diffuse_color = hex_to_linear(face)
    g = Surface(mat)
    vec = g.coord
    if vertical:
        xyz = g.node("SeparateXYZ", -1410, 550)
        g.wire(vec, xyz.inputs[0])
        uv = g.node("CombineXYZ", -1060, 600)
        h = g.node("Math", -1230, 560)
        h.operation = "ADD"
        g.wire(xyz.outputs["X"], h.inputs[0])
        g.wire(xyz.outputs["Y"], h.inputs[1])
        g.wire(h.outputs[0], uv.inputs["X"])
        g.wire(xyz.outputs["Z"], uv.inputs["Y"])
        vec = uv.outputs[0]
    brick = g.node("TexBrick", -860, 720)
    brick.offset = offset
    brick.offset_frequency = 2
    g.wire(vec, brick.inputs["Vector"])
    for k, v in [
        ("Color1", hex_to_linear(face)),
        ("Color2", hex_to_linear(alt)),
        ("Mortar", hex_to_linear(mortar)),
        ("Scale", 1.0),
        ("Mortar Size", joint),
        ("Mortar Smooth", 0.65),
        ("Brick Width", size[0]),
        ("Row Height", size[1]),
    ]:
        brick.inputs[k].default_value = v
    broad = g.noise(1.7 if vertical else 0.84, 155, detail=5)
    fine = g.noise(41 if vertical else 29, -200, detail=3)
    wear = g.map(broad, 1 - distress, 1 + 0.70 * distress, 0.32, 0.68, x=-560, y=240)
    tex = g.blend(brick.outputs[0], wear, x=-325, y=480)
    pock = g.map(fine, 1 - distress * 0.82, 1 + 0.72 * distress, 0.27, 0.76, x=-560, y=12)
    pitted = g.blend(tex, pock, x=-95, y=350)
    micro = g.bump(fine, relief * 0.4, 0.41, x=-310, y=-460)
    chamfer = g.bump(brick.outputs["Fac"], relief, 0.55, micro, True, x=-65, y=-460)
    return g.finish(pitted, g.map(broad, max(0.18, rough - 0.29), min(0.95, rough + 0.14)), chamfer)


def aged_matte(name, color, rough):
    """Upgrade existing named sets without changing emissive or special optical shaders."""
    low = name.lower()
    if any(
        s in low
        for s in (
            "laneSlate".lower(),
            "paving",
            "walkway",
            "cyclingpath",
            "museumplaza",
            "boardingpier",
            "dongchangpier",
        )
    ):
        return masonry(
            name,
            color,
            _tint_hex(color, 1.24),
            "222A2E",
            size=(0.68, 0.37),
            joint=0.006,
            vertical=False,
            rough=rough,
            distress=0.57,
            relief=0.009,
        )
    mapping = {
        "street": ("street", "asphalt", "road"),
        "lime": ("wall", "villa", "column", "pillar"),
        "stone": ("stone", "granite", "concrete", "pier", "embankment", "arch", "pave"),
        "terrain": ("terrain", "land", "ground", "paddyearth", "park", "island"),
        "mud": ("mud",),
        "crisp": ("crisp",),
        "bark": ("bark",),
        "clay": ("porcelain",),
        "paint": ("hull", "telescope"),
    }
    for kind, tags in mapping.items():
        if any(s in low for s in tags):
            return surface(name, color, kind, rough)
    return None


def _tint_hex(color, factor):
    c = color.lstrip("#")
    return "".join("%02x" % min(255, round(int(c[i : i + 2], 16) * factor)) for i in (0, 2, 4))
