"""Metric procedurals for woven cloth, leather and skin.

The fields deform with the object. Fine normal relief fades at distance rather
than acquiring screen-space stripes between frames.
"""

from __future__ import annotations
from .materials import _new_mat, hex_to_linear
from .surfacing import Surface


def _math(g, op, a, b=None, x=0, y=0):
    n = g.node("Math", x, y)
    n.operation = op
    g.wire(a, n.inputs[0])
    if b is not None:
        g.wire(b, n.inputs[1])
    return n.outputs[0]


def _distance(g, close, far, low=0.07):
    d = g.node("CameraData", -1450, -900)
    return g.map(d.outputs["View Distance"], 1, low, close, far, x=-1175, y=-900)


def _tint(c, v):
    return tuple(x * v for x in c[:3]) + (1,)


def fabric(color, name, sheen, *, pitch=0.0026, rough=0.72, wool=True):
    m, _, bs = _new_mat(name)
    rgb = hex_to_linear(color)
    m.diffuse_color = rgb
    g = Surface(m)
    # Vertical warp and two horizontal directions blend by the local normal.
    sep = g.node("SeparateXYZ", -1430, 370)
    g.wire(g.coord, sep.inputs[0])
    geo = g.node("NewGeometry", -1830, 240)
    xyz = g.node("VectorTransform", -1660, 100)
    xyz.vector_type = "NORMAL"
    xyz.convert_from = "WORLD"
    xyz.convert_to = "OBJECT"
    g.wire(geo.outputs["Normal"], xyz.inputs[0])
    ax = g.node("SeparateXYZ", -1490, 25)
    g.wire(xyz.outputs[0], ax.inputs[0])
    nx = _math(g, "ABSOLUTE", ax.outputs[0], x=-1320, y=-25)
    nz = _math(g, "ABSOLUTE", ax.outputs[2], x=-1320, y=-300)
    yarn = g.noise(89, 450, detail=2, distort=0.19)
    wav = _math(g, "MULTIPLY", yarn, 0.584, x=-1230, y=490)
    nums = []
    for i in range(3):
        sag = _math(
            g,
            "ADD",
            _math(
                g, "MULTIPLY", sep.outputs[i], (0.71, 0.862, 0.902)[i] / pitch, x=-1230, y=300 - i * 220
            ),
            wav,
            x=-1060,
            y=300 - i * 220,
        )
        angle = _math(g, "MULTIPLY", sag, 6.28318530718, x=-890, y=320 - i * 250)
        nums.append(_math(g, "COSINE", angle, x=-710, y=320 - i * 250))
    warp, cross, up = nums
    horizontal = g.blend(warp, cross, nx, "MIX", x=-510, y=500)
    fine = _math(g, "MULTIPLY", horizontal, 0.32, x=-330, y=500)
    vertical = g.blend(up, cross, nz, "MIX", x=-510, y=245)
    vi = _math(g, "MULTIPLY", vertical, 0.26, x=-330, y=245)
    stitches = _math(g, "MULTIPLY", horizontal, vertical, x=-330, y=28)
    around = _math(g, "MULTIPLY", stitches, 0.255, x=-120, y=28)
    relief = _math(g, "ADD", _math(g, "ADD", fine, vi, x=-120, y=370), around, x=80, y=280)
    # Heather variation is slower than the interlacing. It reads even in medium shots.
    mottled = g.noise(24 if wool else 38, 710, detail=3, distort=0.32)
    dye = g.col(
        mottled,
        [(0.18, _tint(rgb, 0.625 if wool else 0.705)), (0.51, rgb), (0.87, _tint(rgb, 1.30))],
        x=-691,
        y=810,
    )
    dyed_yarn = g.map(relief, 0.79, 1.114, -0.63, 0.82, x=12, y=695)
    micro = g.noise(1190, -490, detail=2, distort=0.13)
    lint = g.bump(micro, 0.000102 if wool else 0.000078, 0.27, x=161, y=-366)
    # Avoid a moiré-heavy fabric panel once a thread is clearly sub-pixel.
    visible = _distance(g, 0.64, 3.2)
    normal = g.bump(
        relief,
        0.00048 if wool else 0.00037,
        _math(g, "MULTIPLY", visible, 0.57 if wool else 0.63, x=35, y=-620),
        lint,
        x=360,
        y=-190,
    )
    g.finish(
        g.blend(dye, dyed_yarn, visible, x=270, y=659),
        g.map(mottled, rough - 0.107, min(0.981, rough + 0.14)),
        normal,
    )
    for label, value in (
        ("Sheen Weight", sheen * 0.92),
        ("Sheen Roughness", 0.628),
        ("Specular IOR Level", 0.236 if wool else 0.301),
        ("Anisotropic", 0.17 if wool else 0.38),
    ):
        bs.inputs[label].default_value = value
    return m


def leather(color, name):
    m, _, bs = _new_mat(name)
    g = Surface(m)
    c = hex_to_linear(color)
    m.diffuse_color = c
    o = g.node("TexVoronoi", -980, 80)
    o.feature = "DISTANCE_TO_EDGE"
    g.wire(g.stretch((1, 1, 0.694)), o.inputs["Vector"])
    o.inputs["Scale"].default_value = 293
    wr = g.noise(67, 760, detail=3, vector=g.stretch((0.9, 0.27, 1.482), 470), distort=0.62)
    dye = g.col(wr, [(0.25, _tint(c, 0.54)), (0.54, c), (0.73, _tint(c, 1.30))], y=780)
    visible = _distance(g, 0.6, 3.6, 0.11)
    pores = g.bump(o.outputs[0], 0.000263, visible)
    grain = g.bump(wr, 0.00025, 0.47, pores, x=210, y=-430)
    g.finish(dye, g.map(wr, 0.371, 0.662), grain, 0, 0.076)
    bs.inputs["Specular IOR Level"].default_value = 0.311
    bs.inputs["Sheen Weight"].default_value = 0.096
    bs.inputs["Coat Roughness"].default_value = 0.479
    return m


def skin_finish(m, pigment, *, face=False):
    g = Surface(m)
    seeded = g.noise(61, 520, detail=3, distort=0.31)
    spots = g.map(seeded, 0.852, 1.129, 0.21, 0.81, x=-560, y=522)
    activity = g.noise(287, 332, detail=2, distort=0.366)
    cell = g.node("TexVoronoi", -887, -230)
    cell.feature = "F1"
    g.wire(g.stretch((0.91, 1.03, 1.35), 80), cell.inputs["Vector"])
    cell.inputs["Scale"].default_value = 1489 if face else 1049
    # A pore is a minute cavity, not bright speckle added to albedo.
    fine = g.col(
        cell.outputs["Distance"],
        [
            (0.04, (0.43, 0.43, 0.43, 1)),
            (0.182, (0.65, 0.65, 0.65, 1)),
            (0.24, (1, 1, 1, 1)),
            (0.86, (0.98, 0.98, 0.98, 1)),
        ],
        y=-250,
    )
    visible = _distance(g, 0.47, 2.8, 0.12)
    silhouette = g.bump(activity, 0.00036 if face else 0.00047, 0.24, x=-120, y=-540)
    gloss = g.bump(
        fine,
        0.000133 if face else 0.000168,
        _math(g, "MULTIPLY", visible, 0.54, x=-157, y=-653),
        silhouette,
        x=198,
        y=-488,
    )
    g.finish(
        g.blend(pigment, spots, x=-239, y=512), g.map(seeded, 0.403 if face else 0.431, 0.647), gloss
    )
    for k, v in (
        ("Specular IOR Level", 0.295),
        ("Subsurface Weight", 0.19 if face else 0.146),
        ("Subsurface Scale", 0.0062 if face else 0.0047),
        ("Subsurface Radius", (1, 0.42, 0.26)),
    ):
        g.bs.inputs[k].default_value = v
    return m


def skin(color, name):
    m, _, _ = _new_mat(name)
    m.diffuse_color = hex_to_linear(color)
    return skin_finish(m, m.diffuse_color)
