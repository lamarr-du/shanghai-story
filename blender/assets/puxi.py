"""The same Customs House in the street, from the air and in the bell.

All elevations are in metres above the quay. Model the facade toward -Y, rotate
the assembly at the root to honour the old +Y asset convention.
"""

from math import cos, sin, pi, tau, radians
from random import Random
from blender.core.craft import Batch, pivot, V, X, Y, Z, lit, paint, frame, arc, aim
from blender.core.lighting import add_light
from blender.core.materials import mat_emissive, hex_to_linear, mat_glass
from blender.core.surfacing import Surface, masonry, surface
from .streets import sash, street_lamp, lettering
from .garden import coppice
from .bund_detail import customs_crown, flag, balustrade, quay_life, storefront


def _clock(b, yaw, stone, bronze, pane, light):
    r = frame(yaw)
    p = V((0, 8, 69.56)) + r @ V((0, -6.14, 0))

    def q(x, y, z):
        return p + r @ V((x, y, z))

    b.rod(q(0, 0.012, 0), q(0, -0.073, 0), 2.83, pane, n=80)
    b.path(arc(q(0, -0.122, 0), r @ X * 2.788, Z * 2.788, n=72), 0.131, paint("2E241B", 0.48, 0.25), n=8)
    ink = paint("1C1716", 0.56, 0.11)
    for radius, w, m in (
        (2.846, 0.163, stone),
        (2.756, 0.092, bronze),
        (2.408, 0.032, bronze),
        (2.009, 0.034, bronze),
        (1.965, 0.018, light),
    ):
        b.path(arc(q(0, -0.107, 0), r @ X * radius, Z * radius, n=60), w, m, n=7)
    for j in range(60):
        a = tau * j / 60
        u = r @ V((sin(a), 0, cos(a)))
        t = r @ V((cos(a), 0, -sin(a)))
        o = q(0, -0.115, 0)
        b.rod(
            o + 2.707 * u,
            o + (2.43 if j % 5 == 0 else 2.57) * u,
            0.066 if j % 5 == 0 else 0.031,
            ink,
            n=5,
        )
        if j % 5:
            continue
        b.rod(o + u * 1.97, o + u * 0.182, 0.018, bronze, n=5)
        # Roman hour marks are geometry, not a font in a texture.
        code = (
            "XII",
            "I",
            "II",
            "III",
            "IV",
            "V",
            "VI",
            "VII",
            "VIII",
            "IX",
            "X",
            "XI",
        )[j // 5]
        for k, ch in enumerate(code):
            v = o + t * (k - 0.5 * (len(code) - 1)) * 0.152
            for sign in (0,) if ch == "I" else (-1, 1):
                b.rod(
                    v + u * 2.066 - t * 0.058 * sign * (ch == "X"),
                    v + u * 2.349 + t * 0.058 * sign,
                    0.048,
                    ink,
                    n=5,
                )
    for a, d, w in ((tau * 39 / 60, 2.27, 0.165), (tau * 6.65 / 12, 1.72, 0.207)):
        u = r @ V((sin(a), 0, cos(a)))
        o = q(0, -0.197, 0)
        b.rod(o - u * 0.406, o + u * d, w, ink, 0.051, 8)
    b.ball(q(0, -0.268, 0), 0.196, bronze, n=14)


def _orders(b, x, y, z, h, r, stone, trim, detail=False):
    p = V((x, y, z))
    b.box(p + Z * 0.31, (r * 2.65, r * 2.65, 0.62), trim)
    b.lathe(
        p,
        [
            (r * 1.266, 0.616),
            (r * 1.26, 0.779),
            (r * 1.126, 0.852),
            (r * 1.03, 0.91),
            (r, h * 0.31),
            (0.893 * r, h - 0.996),
            (r, h - 0.937),
            (r, h - 0.779),
            (r * 1.176, h - 0.552),
            (r * 1.186, h - 0.387),
        ],
        stone,
        n=26,
        cap=True,
    )
    if detail:
        for i in range(18):
            v = V((cos(tau * i / 18), sin(tau * i / 18), 0))
            b.rod(p + v * r + Z * 0.917, p + v * r * 0.883 + Z * (h - 0.97), 0.061, trim, 0.047, n=6)
    b.box(p + Z * (h - 0.192), (r * 2.6, r * 2.6, 0.389), trim)


def _first_pane():
    m = mat_emissive("FFCB74", 0, base_hex="1D3143", roughness=0.224, name="FirstIlluminatedWindow")
    socket = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[
        "Emission Strength"
    ]
    for f, v in ((1, 0.01), (22, 0.01), (27, 6.83), (33, 4.41), (120, 4.41)):
        socket.default_value = v
        socket.keyframe_insert(data_path="default_value", frame=f)
    return m


def _grazed(mat, colour, gain, scale=0.068):
    """Dim indirect fill in recessed surfaces. Primary facade relief comes from real fixtures."""
    if not gain:
        return mat
    g = Surface(mat)
    paint_socket = g.bs.inputs["Base Color"]
    fill = (
        paint_socket.links[0].from_socket
        if paint_socket.is_linked
        else tuple(paint_socket.default_value)
    )
    g.wire(g.blend(fill, hex_to_linear(colour), factor=0.72, y=560), g.bs.inputs["Emission Color"])
    noise = g.noise(scale, 990, detail=2, distort=0.002)
    g.wire(g.map(noise, gain * 0.32, gain * 1.17, 0.17, 0.77, y=850), g.bs.inputs["Emission Strength"])
    return mat


def _fixture(root, name, p, q, power, color, angle=46, blur=1.5):
    l = add_light(name, "SPOT", p, energy=power, color_hex=color, spot_size_deg=angle)
    l.data.spot_blend = 0.73
    l.data.specular_factor = 0.48
    l.data.shadow_soft_size = blur
    aim(l, V(q))
    l.parent = root
    return l


def _cut_window(
    b,
    p,
    span,
    rise,
    w,
    h,
    wall,
    jamb,
    inner,
    pane,
    iron,
    yaw=0,
    arch=False,
    depth=0.89,
    mullions=2,
    trim_style=0,
    blind=0,
    slender=False,
    rows=3,
):
    """A stone bay surrounds an open casing running deep into the facade.

    The free aperture is part of the mesh; slabs and panes do not overlap the wall.
    """
    p = V(p)
    R = frame(yaw)

    def q(x, y, z):
        return p + R @ V((x, y, z))

    def box(x, y, z, dx, dy, dz, m):
        if min(dx, dy, dz) > 1e-5:
            b.box(q(x, y, z), (dx, dy, dz), m, R)

    cap_h = h * 0.32 if arch else 0
    cap_y = h / 2 - cap_h
    edge = (span - w) / 2
    box(0, 0.329, -(rise + h) / 4, span, 0.66, (rise - h) / 2, wall)
    box(0, 0.329, (rise + h) / 4, span, 0.66, (rise - h) / 2, wall)
    for sign in (-1, 1):
        box(sign * (w / 2 + edge / 2), 0.329, 0, edge, 0.66, h, wall)
        box(sign * w * 0.493, 0.41, -0.06, 0.09, depth + 0.11, h - 0.12, jamb if sign == -1 else inner)
        if slender:
            box(sign * (w * 0.5 + 0.051), -0.031, -0.012, 0.109, 0.114, h + 0.052, jamb)
            box(sign * (w * 0.5 - 0.023), 0.273, -0.047, 0.06, 0.276, h - 0.115, inner)
        else:
            box(sign * (w / 2 + 0.118), -0.107, -0.02, 0.242, 0.228, h + 0.08, jamb)
    box(0, 0.422, -h / 2 + 0.069, w, 0.919, 0.14, inner)
    box(0, 0.422, h / 2 - 0.077, w, 0.91, 0.16, inner)
    if arch:
        # The clear opening narrows on a real archivolt. Carved voussoirs and a
        # projecting keystone cast a shadow on the inner return.
        for i in range(15):
            a = i * pi / 15
            c = (i + 1) * pi / 15
            u, v = w * 0.5 * cos(a), w * 0.5 * cos(c)
            zu, zv = cap_y + cap_h * sin(a), cap_y + cap_h * sin(c)
            b.prism([q(u, 0, zu), q(v, 0, zv), q(v, 0, h / 2), q(u, 0, h / 2)], R @ Y * 0.7, wall)
            if i == 7:
                b.prism(
                    [
                        q(u, -0.13, zu),
                        q(v, -0.13, zv),
                        q(v - 0.04, -0.13, zv + 0.34),
                        q(u + 0.04, -0.13, zu + 0.34),
                    ],
                    R @ Y * 0.19,
                    jamb,
                )
        b.path(
            arc(q(0, -0.141, cap_y), R @ X * w * 0.506, Z * cap_h * 1.02, 0, pi, 28), 0.138, jamb, n=7
        )
    # Curtain and checker breaks happen behind mullions. A quiet black reflection is not a hole.
    sash(
        b,
        q(0, depth, -0.074 if arch else 0),
        yaw,
        w * 0.964,
        h * 0.946,
        pane,
        inner,
        iron,
        mullions,
        rows,
        0.086 if slender else 0.13,
        blind,
        False,
    )
    forms = (
        ((-0.091, -h * 0.5 - 0.106, 0.225, 0.102), (-0.036, -h * 0.5 - 0.182, 0.181, 0.067))
        if slender
        else ((-0.21, -h / 2 - 0.18, 0.57, 0.16), (-0.08, -h / 2 - 0.327, 0.39, 0.132))
    )
    for y, z, widen, t in forms:
        box(0, y, z, w + widen, 0.284 if slender else 0.499, t, jamb)
    if slender and not arch:
        box(0, -0.036, h * 0.5 + 0.047, w + 0.134, 0.132, 0.071, jamb)
    if trim_style == 1 and not arch:
        box(0, -0.205, h / 2 + 0.122, w + 0.411, 0.464, 0.177, jamb)
        box(0, -0.312, h / 2 + 0.242, w + 0.522, 0.684, 0.122, jamb)
    if trim_style == 2 and not arch:
        b.prism(
            [
                q(-w * 0.66, -0.24, h / 2 + 0.143),
                q(w * 0.66, -0.24, h / 2 + 0.143),
                q(0, -0.24, h / 2 + 0.643),
            ],
            R @ Y * 0.19,
            jamb,
        )
        b.rod(q(-w * 0.66, -0.323, h / 2 + 0.14), q(w * 0.66, -0.323, h / 2 + 0.14), 0.078, jamb, n=6)


def _band(b, x, y, z, width, stone, cavity, *, detailed=False):
    # Shadows between a thin roll, fascia, dentils and a separate drip.
    for o, d, h, m in (
        (-0.12, 0.41, 0.138, cavity),
        (0.062, 0.661, 0.209, stone),
        (0.222, 0.493, 0.153, cavity),
        (0.377, 0.966, 0.216, stone),
        (0.495, 1.017, 0.093, stone),
        (0.579, 0.373, 0.10, cavity),
    ):
        b.box((x, y - d / 2 + 0.082, z + o), (width + 0.329, d, h), m)
    if detailed:
        for i in range(int(width / 0.82)):
            b.box((x - width / 2 + 0.47 + i * 0.82, y - 0.447, z + 0.214), (0.248, 0.412, 0.23), stone)


def _roof(b, x, y, z, w, d, stone, dark, rng):
    b.box((x, y, z + 0.07), (w, d, 0.293), dark)
    # No windows or glowing points on the roof. Stair heads, rain goods and flues.
    for s in (-1, 1):
        b.box((x + s * (w / 2 - 0.213), y, z + 0.64), (0.421, d, 1.13), stone)
        b.box((x, y + s * (d / 2 - 0.214), z + 0.654), (w, 0.421, 1.17), stone)
        b.box((x, y + s * (d / 2 - 0.212), z + 1.23), (w + 0.11, 0.533, 0.17), stone)
    for k in range(6):
        xx = x + rng.uniform(-0.39, 0.39) * w
        yy = y + rng.uniform(-0.38, 0.38) * d
        h = rng.uniform(0.61, 2.15)
        b.box((xx, yy, z + h * 0.5), (rng.uniform(0.72, 2.43), rng.uniform(0.91, 2.992), h), dark)
        for f in (-1, 1):
            b.rod(
                (xx + f * 0.56, yy, z + h - 0.021), (xx + f * 0.56, yy, z + h + 0.891), 0.122, stone, n=6
            )


def _plaza(root, close, trim, granite, iron, rng, *, near=False):
    b = Batch("Bund · battered granite quay, bedding and promenade", root)
    wall = masonry(
        "Quay · dressed tide slabs",
        "78808A",
        "626772",
        "434B4E",
        size=(2.14, 0.55),
        joint=0.021,
        relief=0.024,
        distress=0.62,
    )
    raised = masonry(
        "Quay · promenade ashlar",
        "B6AA9C",
        "8F8A81",
        "555554",
        size=(1.2, 0.56),
        joint=0.012,
        relief=0.017,
        distress=0.53,
        vertical=False,
    )
    wall = _grazed(wall, "B59F89", 0.418)
    tide = _grazed(
        surface("Quay · algae and waterstain", "535D59", "mud", 0.57, scale=0.89), "8C8874", 0.289
    )
    walkway = surface("Quay · warm granite chips", "988B76", "stone", 0.76, scale=0.59)
    green = surface("Quay · planted soil", "475043", "terrain", 0.813)
    bronze = surface("Bund · cast bronze rail", "475050", "steel", 0.52, 0.55)
    low_lamp = lit("E9B884", 0.94)
    if close:
        # The street shot already contains the pedestrian island and carriageway.
        return
    reach = 690
    b.box((0, 26, -1.51), (reach, 99, 3.02), granite)
    b.box((0, -16.6, 0.084), (reach, 15.6, 0.171), raised)
    b.box((0, -14.65 if near else -15.0, -0.01), (reach, 19.55 if near else 25.6, 0.08), walkway)
    ground_variant = _grazed(
        surface("Quay · patched riprap", "867B70", "stone", 0.74, scale=0.62), "C6A886", 0.39
    )
    tide_joints = _grazed(
        masonry(
            "Quay · water-scoured basalt foundation",
            "574D45",
            "403E39",
            "333532",
            size=(1.59, 0.45),
            joint=0.016,
            relief=0.025,
            distress=0.55,
        ),
        "A89278",
        0.11,
    )
    base_steps = _grazed(
        masonry(
            "Quay · worn chamfered intermediate granite",
            "807569",
            "666057",
            "494541",
            size=(1.331, 0.443),
            joint=0.012,
            relief=0.014,
            distress=0.44,
        ),
        "C29D78",
        0.17,
    )
    dressed = _grazed(
        masonry(
            "Quay · individual polished top blocks",
            "A78D75",
            "756454",
            "514840",
            size=(2.05, 0.294),
            joint=0.011,
            relief=0.014,
            distress=0.26,
        ),
        "DAB68F",
        0.16,
    )
    cap = surface("Quay · beige polished coping cap", "BB9F84", "stone", 0.68, scale=0.88)
    shadow_slot = surface("Quay · dipped waterline grout", "45423C", "mud", 0.71)
    steps = {-17, -16, -4, -3, 7, 8, 18, 19}
    for i in range(-30, 31):
        x = i * 11.13
        y = -25.117 + 0.000039 * x * x + 0.293 * sin(x * 0.028)
        if near and abs(i) <= 18:
            b.box((x, y + 1.262, -1.41), (11.35, 2.83, 3.09), wall)
        else:
            b.box((x, y + 1.007, -1.38), (11.36, 4.063, 3.071), wall)
            for k in range(3):
                b.box(
                    (x, y + 0.114 - 0.401 * k, -0.885 - 0.568 * k),
                    (11.41, 1.093, 0.739),
                    tide if k == 2 else wall,
                )
            for j in range(6):
                xx = x + (j - 2.5) * 1.855
                for row in range(3):
                    b.box(
                        (xx + (-1) ** row * 0.401, y - 0.845 - 0.399 * row, -0.845 - 0.568 * row),
                        (1.771, 0.085, 0.518),
                        ground_variant if (j + row) % 7 == 1 else wall,
                    )
        if near and abs(i) <= 18:
            # Sequential stone layers (toe / bench / riser / cap); the
            # retrofitted material faces do not extend farther into the
            # vessel route than the earlier embankment geometry.
            b.box((x, y - 1.275, -2.083), (11.24, 0.229, 0.419), tide_joints)
            b.box((x, y - 1.247, -1.821), (11.34, 0.255, 0.106), shadow_slot)
            b.box((x, y - 1.125, -1.697), (11.26, 0.268, 0.140), base_steps)
            b.box((x, y - 0.985, -1.560), (11.26, 0.417, 0.192), tide_joints)
            b.box((x, y - 0.933, -1.298), (11.3, 0.228, 0.268), base_steps)
            b.box((x, y - 0.816, -1.14), (11.28, 0.489, 0.104), cap)
            b.box((x, y - 0.806, -1.037), (11.28, 0.395, 0.082), shadow_slot)
            b.box((x, y - 0.726, -0.754), (11.29, 0.244, 0.464), base_steps)
            b.box((x, y - 0.685, -0.496), (11.29, 0.314, 0.104), dressed)
            b.box((x, y - 0.621, -0.350), (11.26, 0.367, 0.166), dressed)
            b.box((x, y - 0.569, -0.179), (11.24, 0.387, 0.18), shadow_slot)
            b.box((x, y - 0.463, -0.005), (11.23, 0.492, 0.281), dressed)
            b.box((x, y - 0.345, 0.171), (11.23, 0.612, 0.1), cap)
            b.box((x, y - 0.286, 0.246), (11.25, 0.585, 0.051), shadow_slot)
            b.box((x, y - 0.231, 0.356), (11.24, 0.595, 0.16), cap)
            for k in range(9):
                dx = (k - 4) * 1.239
                b.box(
                    (x + dx + 0.157 * sin(i + k), y - 0.714, -0.021),
                    (1.119, 0.066, 0.197),
                    cap if (k + 3 * i) % 11 in (0, 8) else dressed,
                )
                if (k + i) % 3 == 0:
                    b.box((x + dx, y - 0.952, -1.338), (1.029, 0.084, 0.217), dressed)
            for q in range(2):
                lx = x + (q - 0.5) * 5.51
                if (i * 2 + q) % 3 == 1:
                    bright = lit("EBD0A8", 1.06)
                    b.box((lx, y - 0.238, 0.633), (0.341, 0.176, 0.118), bronze)
                    b.box((lx, y - 0.329, 0.64), (0.163, 0.018, 0.052), bright)
                    if abs(i) < 15:
                        _fixture(
                            root,
                            "Bund · thin coping underside and stone riser",
                            (lx - 0.581, y - 0.61, 0.692),
                            (lx + 0.421, y - 0.831, -0.327),
                            131 + 32 * (i % 3),
                            ("F5D6B3", "D1C5B0", "FFD0A6")[i % 3],
                            80,
                            0.26,
                        )
        b.box((x, y + 0.22, 0.298), (11.41, 1.008, 0.292), trim)
        b.box((x, y + 0.24, 0.507), (11.196, 2.16, 0.157), raised)
        if i in steps:
            for j in range(11):
                yy = y + 1.01 + j * 0.425
                b.box((x, yy, 0.494 - j * 0.043), (10.94, 0.479, 0.158), walkway)
            b.box((x, y - 1.33, -0.392), (11.1, 1.48, 0.256), granite)
        for j in range(3):
            xx = x + (j - 1) * 3.71
            b.box((xx, y + 0.205, 0.648), (0.318, 0.561, 0.344), granite)
            b.lathe(
                (xx, y + 0.192, 0.802),
                [
                    (0.094, 0),
                    (0.092, 0.112),
                    (0.071, 0.122),
                    (0.066, 0.70 if near else 0.93),
                    (0.103, 0.77 if near else 1.03),
                ],
                bronze,
                n=8,
                cap=True,
            )
            for k in (0.903, 1.203, 1.435) if near else (0.94, 1.23, 1.689):
                b.rod((xx - 1.864, y + 0.19, k), (xx + 1.864, y + 0.19, k), 0.044, bronze, n=6)
            if j == 0 and i % 2:
                if abs(i) < 21:
                    color = "F5BF97" if i % 3 else "ADBCCF"
                    _fixture(
                        root,
                        "Bund · concealed embankment wash",
                        (xx, y - 2.54, 0.52),
                        (xx + 0.31, y - 0.69, -1.371),
                        112 if i % 3 else 153,
                        color,
                        66,
                        0.248,
                    )
                b.box((xx, y + 0.411, 0.398), (0.48, 0.39, 0.163), iron)
                b.box((xx, y + 0.213, 0.411), (0.361, 0.17, 0.061), low_lamp)
        if i % 5 in (0, 1, 3):
            dx = rng.uniform(-0.581, 0.59)
            y0 = y + 5.9 + rng.uniform(-0.61, 0.72)
            b.box((x + dx, y0, 0.18), (9.33, 3.01, 0.46), granite)
            b.box((x + dx, y0, 0.42), (8.81, 2.65, 0.15), green)
            coppice(
                b, (x + dx - 2.1, y0, 0.50), rng.uniform(5.26, 7.29), 2.74, 801 + i, count=4, dense=True
            )
            if i % 3 != 0:
                coppice(b, (x + dx + 2.03, y0, 0.50), 5.86, 2.41, 700 + i, count=4, dense=True)
            for z in (0.583, 0.873):
                b.box((x + dx, y0 - 1.329, z), (3.013, 0.278, 0.111), "554437")
        if i % 2 == 0:
            street_lamp(b, (x + 2.1, y + 3.877, 0.495), 3.94, 0.76, night=True)
            if abs(i) < 15:
                _fixture(
                    root,
                    "Quay · undercap reflector",
                    (x + 2.1, y + 3.877, 4.19),
                    (x + 1.36, y + 1.561, 0.32),
                    174,
                    "F2D4AC",
                    70,
                    0.18,
                )
    for s in (-1, 1):
        for j in range(21):
            x = s * (11 + j * 12.2)
            y = -7.822 + 0.816 * sin(j * 0.226)
            b.box((x, y, 0.093), (3.112, 0.13, 0.022), "ACA28A")
    b.build()
    # Immediately behind the historic row, replace the previous 24 equal
    # city-block placeholders with a separate built-up service quarter.
    from .urban import neighbourhood

    rear = Batch("Bund · mixed historic back courts", root)
    x = -344.6
    lots = []
    for i in range(29):
        w = rng.uniform(12.6, 33.8)
        d = rng.uniform(14.2, 31.7)
        x += w * 0.52
        y = 49.6 + rng.uniform(-7.6, 12.8)
        h = rng.choice((15.7, 18.9, 24.7, 32.4, 42.7)) * rng.uniform(0.84, 1.22)
        if i % 9 != 4:
            lots.append((x, y, w, d, h))
        x += w * 0.55 + rng.uniform(4.6, 12.7)
    neighbourhood(rear, lots, "puxi", depth=0, seed=86713)
    rear.build()


def _customs_river_elevation(b, root, *, night, wall, fascia, casing, quiet, brass, glazing, roof_trim):
    """Asymmetric river rooms between vertical limestone piers.

    Masonry and window sills are independent metric assemblies. The spaces
    behind the glass are a floor-by-floor model, not variations painted onto
    an unbroken luminous frame. Scale is set from the height of the building
    and width of the entrance already in the story model.
    """
    light_pier = surface("Customs · pale fluted pier ashlar", "B9A68F", "stone", 0.719, scale=0.85)
    cool_pier = surface(
        "Customs · pale pier return in blue sky shadow", "958677", "stone", 0.787, scale=0.831
    )
    stone_contacts = masonry(
        "Customs · masonry panel between piers",
        "7B6956",
        "685747",
        "51443B",
        size=(1.199, 0.491),
        joint=0.008,
        relief=0.006,
        distress=0.17,
    )
    stile = surface("Customs · painted window stiles", "9D805F", "paint", 0.677, 0.064)
    louvre = surface("Customs · light-catching wood frame", "9C876F", "wood", 0.70, scale=0.7)
    curtains = [lit("989489", night * 0.079), lit("82715E", night * 0.058)]
    room_glass = mat_glass("C4CAD2", 0.124, "Customs · older cylinder glass in casement")
    varnish = surface("Customs room · dark old hardwood", "56443B", "wood", 0.633)
    powdered = surface("Customs room · plaster distinct from stone", "918073", "stone", 0.79)
    cotton = surface("Customs room · translucent fabric in warmer room", "836F5E", "silk", 0.71)
    indirect = lit("B5A18E", 0.11 * night)
    inner_warm = tuple(
        lit(c, night * v)
        for c, v in (
            ("E4C39F", 0.25),
            ("E3D4C0", 0.183),
            ("A2B0BA", 0.121),
        )
    )
    main = 53.15 / 53.21
    width = [3.61, 3.74, 4.24, 4.39, 4.27, 4.33, 4.49, 4.25, 4.09, 4.36, 4.21, 3.73, 3.5]
    width = [w * main for w in width]
    left = -sum(width) * 0.5
    places = []
    for k, w in enumerate(width):
        x = left + w * 0.5
        places.append((left, w, x))
        left += w
        for j, (z0, z1) in enumerate(
            (
                (11.0, 15.10),
                (15.10, 19.12),
                (19.12, 23.22),
                (23.22, 27.16),
                (27.16, 31.24),
                (31.24, 34.18),
            )
        ):
            # Servant-room casements, shallow living-room lintels and
            # taller balcony openings, with fewer regular subdivisions.
            z = (z0 + z1) * 0.5 + (0.115 if j == 0 else -0.11 if j == 5 else 0)
            doorway = j == 0 and k in (2, 4, 5, 7, 8, 10)
            wopen = w * (
                (0.590 if doorway else 0.515)
                + (0.046 * ((3 * k + 2 * j) % 4 - 1.4))
                - 0.044 * (k in (0, 12))
            )
            hop = (z1 - z0) * (0.59 + 0.055 * (j == 0) + (0.037 * ((k + 3 * j) % 3 - 1)))
            if j == 5:
                hop *= 0.76
            ww = 72 * k + 51 * j + 11 * (k % 3)
            depth = 0.94 + 0.129 * ((3 * k + 2 * j) % 4)
            trim_line = quiet if (k + j * 5) % 6 in (1, 4) else casing
            _cut_window(
                b,
                (x, 0, z),
                w,
                z1 - z0,
                wopen,
                hop,
                stone_contacts if (k + j) % 4 else wall,
                trim_line,
                quiet,
                inner_warm[(k + j * 2) % 3]
                if (k * 13 + j * 17) % 23 in (4, 5, 10) and j not in (0, 5)
                else glazing(k + j % 2, j, 4),
                stile,
                depth=depth,
                mullions=2 + ((k * 3 + j) % 4 == 2),
                rows=3 if doorway else 2,
                blind=(0.31 if ww % 13 < 2 and j in (0, 1, 3) else 0),
                slender=True,
            )
            # Three independently fitted sashes. Profiles only in front of
            # glazing, not a brightly painted exterior on the stone reveal.
            if (k + 2 * j) % 5 != 1:
                sub = wopen * 0.31
                for side in (-1, 0, 1):
                    sx = x + side * sub
                    for d in (-1, 1):
                        b.box(
                            (sx + d * sub * 0.434, depth - 0.081, z - 0.016),
                            (0.064, 0.102, hop * 0.89),
                            louvre,
                        )
                    b.box((sx, depth - 0.074, z + hop * 0.129), (sub * 0.85, 0.109, 0.064), stile)
                if ww % 11 in (1, 2, 3, 8):
                    for side in (-1, 1) if ww % 3 else (-1,):
                        b.box(
                            (x + side * wopen * 0.342, depth - 0.04, z - hop * 0.068),
                            (wopen * 0.208, 0.04, hop * (0.51 + 0.135 * (ww % 2))),
                            curtains[ww % 2],
                        )
            if ww % 5 in (1, 3) and j not in (0, 5):
                # Each small parcel of top glazing spans only two panes,
                # not the entire façade. It sits between layered sash and
                # fitted curtain. A back mattress of dark stone remains.
                pane_width = wopen * (0.215 if j % 2 else 0.237)
                for side in (-1, 1):
                    xx = x + side * wopen * 0.263
                    g_y = depth - 0.278 - 0.073 * ((k + j + side) % 3)
                    b.box((xx, g_y, z + 0.191 * hop), (pane_width, 0.027, hop * 0.516), room_glass)
                    cc = xx - side * pane_width * 0.219
                    b.box(
                        (cc, depth - 0.127, z - hop * 0.343),
                        (pane_width * 0.67, 0.071, hop * 0.088),
                        varnish,
                    )
                    b.box(
                        (cc, depth - 0.109, z - hop * 0.434),
                        (pane_width * 0.74, 0.086, hop * 0.067),
                        powdered,
                    )
                    if (ww + j + side) % 4 < 2:
                        for h1 in range(7):
                            lx = xx + side * (0.034 + (h1 - 3) * pane_width * 0.071)
                            yy = depth - 0.18 + 0.035 * cos(0.84 * h1)
                            b.rod(
                                (lx, yy, z - hop * 0.238),
                                (lx - side * 0.091, yy + 0.081, z + hop * 0.41),
                                0.028,
                                cotton,
                                0.024,
                                n=7,
                            )
                    if (ww + k * 7) % 8 == 3:
                        b.box(
                            (xx - side * 0.16, depth - 0.095, z - hop * 0.24),
                            (0.161, 0.083, 0.258),
                            indirect,
                        )
                        b.box(
                            (xx - side * 0.13, depth - 0.177, z - hop * 0.336),
                            (0.242, 0.178, 0.025),
                            varnish,
                        )
            # Pale stone is used sparingly in a few real drip caps, not a
            # rectangular gray frame around every pane.
            if doorway and k in (2, 5, 8, 10):
                dx = wopen * 0.52
                b.box((x, -0.366, z - hop * 0.53 - 0.198), (wopen + 0.32, 0.832, 0.169), light_pier)
                for q in range(6):
                    pp = x + dx * (q / 2.5 - 1.0)
                    b.rod(
                        (pp, -0.763, z - hop * 0.53 - 0.117),
                        (pp, -0.763, z - hop * 0.53 + 0.616),
                        0.041,
                        brass,
                        n=5,
                    )
                b.rod(
                    (x - dx - 0.064, -0.763, z - hop * 0.53 + 0.64),
                    (x + dx + 0.064, -0.763, z - hop * 0.53 + 0.64),
                    0.05,
                    brass,
                    n=7,
                )
            if j in (1, 3) and ww % 7 in (2, 6):
                b.box((x + wopen * 0.30, -0.078, z + hop * 0.514), (wopen * 0.120, 0.11, 0.076), quiet)
    for k, (x, w, _) in enumerate(places):
        # Piers are real raised stone masses from the principal floor to
        # the eave, with planar returns casting shaded vertical valleys.
        width = 0.907 + 0.076 * ((k * 5) % 3) + (0.17 if k in (0, 6, 7, 12) else 0)
        push = 0.687 + 0.135 * ((k + 3) % 4)
        # A very narrow edge facing the river can catch side light while the
        # remainder returns into the stone party wall.
        cross = [
            (x - width * 0.49, -0.188, 10.76),
            (x + width * 0.50, -0.188, 10.76),
            (x + width * 0.40, -push * 0.66, 10.76),
            (x + width * 0.281, -push, 10.76),
            (x - width * 0.279, -push, 10.76),
            (x - width * 0.426, -push * 0.62, 10.76),
        ]
        b.prism(
            cross, Z * 23.92, light_pier if k % 5 in (0, 3, 4) else cool_pier if k % 4 == 1 else fascia
        )
        b.box((x - width * 0.438, -push * 0.61, 22.47), (0.118, 0.144, 22.46), cool_pier)
        b.box((x + width * 0.29, -push * 0.95, 22.62), (0.066, 0.163, 22.22), light_pier)
        for j in range(19):
            z = 11.6 + j * 1.19
            b.box((x, -push - 0.002, z), (0.601 * width, 0.054, 0.039), cool_pier)
        b.box((x, -push * 0.52, 10.83), (width * 1.41, push * 1.329, 0.384), casing)
        b.box((x, -push * 0.68, 34.69), (width * 1.34, push * 1.384, 0.466), roof_trim)
        if k % 2 == 0:
            _fixture(
                root,
                "Customs · hidden at the foot of a real limestone pier",
                (x + 0.96, -2.40, 10.80),
                (x - 0.181, -0.393, 24.67 if k % 3 == 0 else 26.31),
                night * (13402 + 745 * ((k + 1) % 3)),
                ("FFF0CE", "FFD29E", "FFE4B6")[k % 3],
                12.1,
                0.73,
            )
    # Small, separate attic strip rather than a seventh full-sized lattice.
    for k, (a, w, x) in enumerate(places):
        h = 0.72 + (k % 3) * 0.041
        _cut_window(
            b,
            (x, 0.232, 35.547),
            w,
            1.21,
            w * (0.61 if k in (1, 3, 8, 11) else 0.46),
            h,
            casing,
            casing,
            quiet,
            glazing(k, 8, 5),
            brass,
            depth=0.774,
            slender=True,
            mullions=3 if k % 3 else 2,
            rows=1,
        )


def _hsbc_stone_front(
    b,
    root,
    cx,
    y,
    width,
    height,
    depth,
    night,
    rng,
    *,
    wall,
    jamb,
    fascia,
    case,
    shade,
    base,
    bronze,
    trim,
    roof,
    pane,
):
    """Seven-level HSBC base, giant-order porch, real recessed interior wall.
    The lateral wings don't share the Customs House floor/window ratio.
    """
    columns = surface("HSBC · pale shaft face limestone", "C9B49D", "stone", 0.699, scale=0.91)
    backwall = surface("HSBC · occluded lobby stone and shadow", "665648", "stone", 0.769, scale=0.79)
    plinth_dark = masonry(
        "HSBC · relief of dark granite lower band",
        "857464",
        "695B50",
        "514539",
        size=(1.231, 0.539),
        joint=0.015,
        relief=0.022,
        distress=0.47,
    )
    translucent_blinds = [
        lit(c, night * v)
        for c, v in (
            ("8B847B", 0.081),
            ("9B8671", 0.111),
            ("AD9B83", 0.092),
            ("807F80", 0.063),
        )
    ]
    mullion_bronze = surface("HSBC · matte painted sash", "8A7566", "paint", 0.66, 0.19)

    def hsbc_glazing(k, f, wing=0):
        # Linen bay shades under soft indoor light: visible behind the
        # sill in some rooms, entirely dark elsewhere.
        h = (k * 19 + f * 37 + wing * 13) % 17
        return translucent_blinds[(k + f + wing) % 4] if h < 6 and f > 0 else pane(k, f, wing)

    half = width * 0.5
    centre = 17.94
    slip = half - centre
    tiers = (
        (0.0, 4.706),
        (4.706, 8.29),
        (8.29, 12.0),
        (12.0, 17.03),
        (17.03, 21.78),
        (21.78, 26.4),
        (26.40, 31.64),
    )
    for sign in (-1, 1):
        # Corners use five heavy bays separated by shallow pilaster blocks.
        bays = 5
        module = slip / bays
        for k in range(bays):
            x = cx + sign * (centre + (k + 0.5) * module)
            for f, (lo, hi) in enumerate(tiers):
                z = (hi + lo) * 0.5
                h = hi - lo
                w = module * (0.53 if f == 0 else 0.43 if f in (1, 6) else 0.38)
                aw = w + (0.09 * ((2 * k + f) % 4 - 1.3))
                ah = h * (0.56 if f in (0, 1, 6) else 0.61)
                if f in (3, 4) and k in (0, 1, 3, 4):
                    sub = module * 0.5
                    for sign2 in (-1, 1):
                        px = x + sign2 * sub * 0.5
                        _cut_window(
                            b,
                            (px, y, z),
                            sub,
                            h,
                            sub * (0.41 if k in (0, 4) else 0.49),
                            ah * 0.97,
                            wall,
                            case,
                            shade,
                            hsbc_glazing(k + sign2 * 4, f, 5),
                            mullion_bronze,
                            depth=1.16,
                            mullions=1,
                            rows=2,
                            slender=True,
                        )
                    b.box((x, y - 0.157, z), (0.348, 0.388, ah * 1.28), fascia)
                    continue
                _cut_window(
                    b,
                    (x, y, z),
                    module,
                    h,
                    aw,
                    ah,
                    plinth_dark if f < 2 else wall if k in (1, 3) else fascia,
                    case,
                    shade,
                    hsbc_glazing(k + 2 * sign, f, 1),
                    mullion_bronze,
                    arch=(f == 0 and k in (0, 1, 4)) or (f == 1 and k == 2) or (f == 5 and k in (0, 2)),
                    depth=0.95 + 0.128 * ((f * 7 + k * 3) % 3),
                    mullions=2 if f in (0, 1, 6) else 3,
                    trim_style=2 if f == 2 and k in (0, 4) else 1 if f == 3 and k == 4 else 0,
                    slender=True,
                    rows=2,
                )
                if f == 2 and k in (0, 4):
                    b.box((x, y - 0.34, z - ah * 0.5), (aw + 0.51, 0.75, 0.188), jamb)
                    for side in (-1, 1):
                        b.box(
                            (x + side * (aw * 0.54), y - 0.366, z - 0.224), (0.13, 0.43, ah * 0.79), case
                        )
            if k % 2 == 0:
                x1 = x + sign * module * 0.46
                b.box((x1, y - 0.157, 17.46), (0.456, 0.60, 16.81), fascia)
                for k0 in (-1, 1):
                    b.box((x1 + k0 * 0.168, y - 0.426, 17.41), (0.048, 0.17, 15.82), case)
                b.box((x1, y - 0.303, 25.66), (0.874, 0.921, 0.366), trim)
                b.box((x1, y - 0.371, 9.361), (0.60, 0.819, 0.227), jamb)
        # Concealed returns at the extremities are set back by real quoins.
        for k in range(27):
            x = cx + sign * (half - 0.365)
            z = 0.6 + k * 1.147
            b.box(
                (x, y + 0.027, z),
                (0.518, 0.74 + (0.18 if k % 2 else 0), 1.108),
                base if k < 6 else fascia,
            )
            if k % 2 == 0:
                b.box((x + sign * 0.33, y + 0.097, z), (0.162, 0.921, 1.019), case)
    # The centre is not a blank block between columns. Behind the colonnade
    # is a recessed wall with alternating dark openings and softer stone.
    for i in range(7):
        x = cx + (i - 3) * (2 * centre / 7)
        step = 2 * centre / 7
        for f, (lo, hi) in enumerate(tiers):
            h = hi - lo
            if f in (3, 4):
                continue
            z = (lo + hi) * 0.5
            wide = step * (0.63 if f == 0 else 0.49 if f < 3 else 0.54)
            _cut_window(
                b,
                (x, y + 1.228 if f in (2, 5) else y, z),
                step,
                h,
                wide,
                h * (0.79 if f == 0 else 0.61),
                base if f < 2 else fascia,
                case,
                shade,
                hsbc_glazing(2 * i, f, 2),
                mullion_bronze,
                arch=f == 0,
                depth=0.93,
                mullions=3,
                slender=True,
                rows=2,
            )
        # Two intermediate story bays in shadow behind the shaft, rich vertical
        # backing about 4m behind the front of the engaged columns.
        _cut_window(
            b,
            (x, y + 1.34, 16.881),
            step,
            9.78,
            step * 0.45,
            7.74,
            backwall,
            case,
            shade,
            pane(i + 1, 4, 2),
            bronze,
            depth=0.96,
            mullions=3,
            slender=True,
            rows=4,
        )
    for xx in (-15.20, -9.12, -3.04, 3.04, 9.12, 15.20):
        x = cx + xx
        _orders(b, x, y - 2.63, 8.559, 16.07, 0.892, columns, trim, True)
        b.box((x, y - 2.61, 8.39), (2.32, 2.03, 0.493), base)
        b.box((x, y - 2.54, 9.047), (1.74, 1.78, 0.315), jamb)
        for j in (-1, 1):
            b.rod(
                (x + j * 0.775, y - 3.221, 10.11), (x + j * 0.664, y - 3.223, 23.16), 0.046, shade, n=7
            )
    for f, z in enumerate((4.86, 7.918, 8.458, 23.844, 24.466, 25.167, 26.38, 30.81, 32.02)):
        if f in (3, 4, 5):
            _band(b, cx, y - 2.12, z, 37.74, trim if f in (4, 5) else jamb, case, detailed=True)
        else:
            _band(b, cx, y - 0.08, z, width + 0.21, jamb if f < 6 else trim, case, detailed=f >= 5)
    for k in range(4):
        z = 29.72 + k * 0.76
        b.box((cx, y + 4.17, z), (26.1 - k * 2.43, 6.2 - k * 0.69, 0.51), wall if k % 2 else fascia)
        b.box((cx, y + 1.15 + k * 0.32, z + 0.278), (26.34 - k * 2.43, 0.79, 0.169), trim)
    for sign in (-1, 1):
        balustrade(b, (cx + sign * 25.604, y - 0.19, 31.49), 6.7, jamb, bronze, 0.719)
    _roof(b, cx, y + depth * 0.5, height + 0.23, width - 0.42, depth - 0.21, jamb, roof, rng)
    # City's old granite glows from punctual asymmetric pale amber fixtures;
    # lamps are on the façade and in the entrance, not a broad camera wash.
    for j, dx in enumerate((-28.2, -17.4, -9.2, 3.44, 10.2, 18.9, 27.6)):
        _fixture(
            root,
            "HSBC · recessed façade and shaft light",
            (cx + dx - 0.65, y - 4.77, 8.43 if j in (1, 2, 3, 4, 5) else 1.12),
            (cx + dx + 1.87, y - 0.3, 19.5 if j in (1, 2, 3, 4, 5) else 11.71),
            night * (3290.0 if j in (1, 2, 3, 4, 5) else 1780.0),
            ("FFE2BE", "FFC88D", "F5CE9E")[j % 3],
            30,
            0.57,
        )
    for j, dx in enumerate((-12.4, 1.06, 11.3)):
        _fixture(
            root,
            "HSBC · deep doorway",
            (cx + dx, y - 4.20, 0.51),
            (cx + dx + 0.31, y, 3.73),
            night * 1450,
            ("FFD6AC", "FCCE9E", "E9C4A3")[j],
            44,
            0.49,
        )


def build_bund_waterfront(
    location=(0, 0, 0),
    rotation_z_deg=0,
    scale=1,
    night_boost=1,
    col=None,
    *,
    embankment=False,
):
    close = night_boost < 0.5
    root = pivot("Bund_Root", at=location, col=col, yaw=pi + radians(rotation_z_deg))
    root.scale = (scale,) * 3
    rng = Random(1927)
    b = Batch("Bund · ashlar, cornices and open window bays", root, col)
    n = 0 if close else night_boost
    mid = "B8A997" if close else "9B826B"
    edge = "A09788" if close else "75604D"
    gash = "736A61" if close else "4B3A2D"
    wall = _grazed(
        masonry(
            "Customs · ashlar dressing",
            mid,
            edge,
            gash,
            size=(1.1, 0.519),
            joint=0.017,
            relief=0.015,
            distress=0.48,
        ),
        "B98A62",
        0.067 * n,
    )
    jamb = _grazed(
        surface(
            "Bund · carved limestone",
            "BEB2A0" if close else "AF9275",
            "stone",
            0.709,
            scale=0.68,
        ),
        "D19D70",
        0.078 * n,
    )
    trim = _grazed(
        surface(
            "Bund · edges of the cornice",
            "D1C5B4" if close else "BF9D75",
            "stone",
            0.65,
            scale=0.81,
        ),
        "E8BA8A",
        0.124 * n,
    )
    granite = _grazed(
        masonry(
            "Bund · granite plinth coursing",
            "7C7770",
            "635D54",
            "4C4843",
            size=(1.379, 0.631),
            joint=0.012,
            relief=0.019,
            distress=0.4,
        ),
        "BBB2A2",
        0.045 * n,
    )
    weststone = _grazed(
        surface("Bund · soot-set masonry edges", "91887F", "stone", 0.73, scale=0.79),
        "B29A80",
        0.039 * n,
    )
    shade = _grazed(
        surface("Bund · reveal weather shadow", "737679", "stone", 0.698),
        "9AABBF",
        0.021 * n,
    )
    bronze = surface("Bund · patinated glazing frame", "464442", "paint", 0.425, 0.471)
    roof = surface("Bund · zinc drainage and tiles", "515258", "paint", 0.59, 0.284, scale=0.61)
    copper = _grazed(
        surface("Bund · aged copper seams", "5E7A69", "steel", 0.59, 0.47),
        "82958C",
        0.037 * n,
    )
    dark = [paint(c, 0.51, 0.08) for c in ("15191A", "1C2428", "1B201F", "23231F", "222928")]
    for m in dark:
        Surface(m).bs.inputs["Specular IOR Level"].default_value = 0.16
    warm = [
        lit(c, v * n + 0.014)
        for c, v in (
            ("C58D55", 0.55),
            ("BC9F7B", 0.21),
            ("75859A", 0.30),
            ("A17F5E", 0.23),
        )
    ]
    first = _first_pane() if close else warm[0]
    clock = lit("FFEAC7", 0.77 if close else 0.44 * night_boost)
    red = _grazed(surface("Bund · woven crimson bunting", "B3342A", "silk", 0.60), "D44736", 0.22 * n)
    ring = _grazed(
        surface("Clock · brass fastener", "AC8460", "steel", 0.48, 0.62),
        "EAC391",
        0.07 * n,
    )

    def pane(i, k, style):
        occupied = not close and (
            ((k + 2 * style) % 6 == 4 and i % 5 in (1, 2))
            or (rng.random() < (0.13 if style in (1, 2) else 0.19))
        )
        return (warm if occupied else dark)[(i // 2 + k + style) % len(warm if occupied else dark)]

    insetstone = surface(
        "Bund · narrow window dressings in shadow", "806A57", "stone", 0.766, scale=0.71
    )
    fascia = surface("Bund · sandy unpolished upper register", "AB9077", "stone", 0.721, scale=0.86)
    portalstone = masonry(
        "Customs · dark granite portico division",
        "897367",
        "62524B",
        "474442",
        size=(1.67, 0.492),
        joint=0.011,
        relief=0.017,
        distress=0.37,
    )
    amber_peach = lit("D7B690", 0.191 * n)
    westgray = lit("8EA2A9", 0.291 * n)
    dim_glaze = [
        paint(c, 0.481, 0.054) for c in ("17191A", "29272A", "1F2B31", "2D2523", "3B342C", "233034")
    ]
    for m in dim_glaze:
        Surface(m).bs.inputs["Specular IOR Level"].default_value = 0.24
    mica = surface("Bund · small face stone in weather shadow", "74655C", "stone", 0.748, scale=0.83)

    def opening(k, j, wing=0):
        tag = (k * 73 + j * 53 + wing * 19 + (37 if k % 3 else 13)) % 100
        if 0 < n < 1 and ((k + wing) % 7 in (0, 1, 5) or j in (0, 2, 5)):
            return dim_glaze[(k + j + 2 * wing) % len(dim_glaze)]
        return westgray if tag < 6 else amber_peach if tag < 13 else dim_glaze[tag % len(dim_glaze)]

    # A structural volume sits safely behind the empty cadastral apertures.
    b.box((0, 14.13, 18.71), (53.96, 25.39, 37.43), wall)
    for dy in (0, 27):
        for sign in (-1, 1):
            if dy == 0:
                # Return with a slight shoulder and ashlar quoining, not a front-facing card.
                x = sign * 27.08
                for k in range(17):
                    b.box(
                        (x, 1.43, 1.01 + k * 2.12),
                        (0.48, 1.26 + 0.30 * (k % 2), 2.10),
                        jamb,
                    )
                for f in range(6):
                    z = 11.65 + f * 3.69
                    for k in range(6):
                        sash(
                            b,
                            (x, 3.12 + k * 3.59, z),
                            sign * pi / 2,
                            1.94,
                            2.501,
                            pane(k, f, 0),
                            trim,
                            bronze,
                            2,
                            3,
                            0.291,
                            0,
                            True,
                        )
        if dy:
            _band(b, 0, 27.19, 35.09, 54, jamb, shade, detailed=True)
    for z in (7.02, 9.67, 10.5, 32.09, 34.49, 36.33) if close else (10.5, 32.09, 34.42, 36.33):
        _band(b, 0, 0, z, 54.17, jamb if z < 34 else trim, shade, detailed=z > 32)
    for k in range(9):
        x = (k - 4) * 5.91
        main = not close and k in (3, 4, 5)
        rural = not close and k in (0, 8)
        z = 4.01
        _cut_window(
            b,
            (x, 0.0, z),
            5.91,
            8.02,
            (3.21 if main else 2.93 if rural else 3.52),
            (6.31 if main else 4.98 if rural else 5.89),
            granite if close else portalstone,
            jamb if close else insetstone,
            shade,
            first if close and k == 3 else pane(k, 0, 0) if close else opening(k, 0, 12),
            bronze,
            arch=k not in (3, 4, 5),
            depth=1.043 if close else 1.173,
            mullions=3,
            slender=not close,
            rows=4 if main else 3,
        )
    if not close and embankment:
        for k in (-4, -1, 0, 1, 3):
            storefront(
                b,
                (k * 5.91, 0.724, 0.72),
                3.31,
                4.84,
                jamb,
                bronze,
                night=n,
                seed=k + 41,
            )
    for j in range(11):
        b.box(
            (0, -2.07, 0.074 + 0.146 * j),
            (23.99 - j * 0.093, 5.09 - j * 0.386, 0.15),
            granite if j < 4 else jamb,
        )
    if close:
        for x in (-8.45, -2.82, 2.82, 8.45):
            _orders(b, x, -3.033, 1.62, 8.137, 0.926, jamb, trim, True)
        b.box((0, -1.798, 10.068), (22.79, 4.81, 0.76), trim)
        b.box((0, -2.15, 10.583), (22.81, 4.93, 0.25), jamb)
        b.box((0, -2.17, 11.114), (20.4, 4.61, 0.21), granite)
    else:
        # Dark portico and plain blocks, not an upper-floor window grid
        # continued to the paving. The weathered entrance doors sit 1.2m in.
        for x in (-10.37, -3.48, 3.48, 10.37):
            b.box((x, -0.462, 4.871), (0.62, 0.934, 6.61), fascia)
            b.box((x, -0.60, 1.572), (0.91, 1.047, 0.31), portalstone)
            b.box((x, -0.552, 8.11), (0.928, 0.948, 0.304), jamb)
            b.box((x, -0.681, 4.97), (0.091, 0.408, 6.23), insetstone)
        for k in (-1, 0, 1):
            x = k * 5.91
            for side in (-1, 1):
                b.box((x + side * 1.66, -0.066, 4.01), (0.175, 0.42, 6.39), fascia)
                b.box((x + side * 1.45, 0.52, 4.01), (0.114, 0.394, 6.05), bronze)
            b.box((x, -0.234, 7.477), (3.82, 0.507, 0.361), fascia)
            b.box((x, -0.181, 1.146), (2.911, 0.493, 0.263), portalstone)
        for z, d, w in ((8.73, 0.447, 23.09), (9.114, 0.294, 21.67), (9.47, 0.161, 27.82)):
            b.box((0, -0.593, z), (w, d, 0.263), fascia)
            b.box((0, -0.678, z - 0.191), (w + 0.06, 0.461, 0.081), insetstone)
    if close or embankment == "near":
        lettering(
            "CUSTOMS HOUSE",
            (0, -4.226 if close else -0.83, 10.214 if close else 9.57),
            0.44 if close else 0.387,
            bronze,
            root,
            0,
            "Cut brass · Customs lintel",
            0.019,
        )
    if close:
        for k in range(13):
            w = 53.15 / 13
            x = (k - 6) * w
            for j in range(6):
                z = 11.01 + 4.043 * (0.5 + j)
                thin = not close
                # The hierarchy is vertical: continuous piers, individual
                # masonry panels, thinner window surrounds and darker glazing.
                aw = (
                    (
                        2.67 + (0.11 * ((k * 3 + j) % 3 - 1))
                        if j == 0
                        else 2.51
                        + 0.16 * (j % 2)
                        + (0.12 * ((k + j * 2) % 4 - 1.5))
                        - 0.22 * (k in (0, 12))
                    )
                    if thin
                    else 2.827
                )
                ah = (2.31 + 0.224 * (j in (0, 3)) - 0.149 * ((k + 2 * j) % 4 == 2)) if thin else 2.96
                deep = (0.92 + 0.103 * ((k * 5 + j * 7) % 4)) if thin else 0.884
                _cut_window(
                    b,
                    (x, 0, z),
                    w,
                    4.043,
                    aw,
                    ah,
                    (wall if j not in (0, 5) or close else fascia),
                    insetstone if thin else trim,
                    shade,
                    opening(k, j) if thin else pane(k, j, 0),
                    bronze,
                    depth=deep,
                    mullions=3 + (thin and (k + j) % 5 == 1),
                    trim_style=0 if thin else (k % 2 if j == 0 else 0),
                    blind=(0.29 if (k * 7 + 5 * j) % 12 == 3 else 0)
                    if thin
                    else (0.43 if (k + 2 * j) % 8 == 0 else 0),
                    slender=thin,
                    rows=2 if thin and j % 3 else 3,
                )
                if thin:
                    # Each spandrel is recessed under the lip. Small flashed
                    # weeps and irregular shades belong to those individual bays.
                    b.box(
                        (x, 0.037, z - ah * 0.5 - 0.366),
                        (aw + 0.14, 0.143, 0.399),
                        mica if (k + j) % 6 == 1 else fascia,
                    )
                    if j < 5 and k % 4 == 1:
                        b.box(
                            (x + aw * 0.352, -0.171, z - ah * 0.5 - 0.151), (0.133, 0.223, 0.060), bronze
                        )
            if 0 < k < 12:
                px = x + w / 2
                b.box(
                    (px, -0.215, 21.55),
                    (0.472 if close else 0.692, 0.85 if close else 0.69, 19.99),
                    jamb if close else fascia,
                )
                b.box((px, -0.49, 11.856), (0.75, 1.247, 0.19), granite)
                b.box((px, -0.515, 31.557), (0.902, 1.194, 0.411), trim)
                for d in (-0.122, 0, 0.122):
                    b.rod((px + d, -0.659, 12.13), (px + d, -0.659, 31.35), 0.023, shade, n=5)
            if not close:
                # Shorter upper casements sit below the roof, interrupted at
                # stair and maintenance bays; railings have pins and kick plates.
                _cut_window(
                    b,
                    (x, 0.212, 35.18),
                    w,
                    1.46,
                    w * (0.63 if k not in (2, 9) else 0.39),
                    0.886,
                    wall,
                    insetstone,
                    shade,
                    opening(k, 7),
                    bronze,
                    depth=0.71,
                    slender=True,
                    mullions=3,
                    rows=1,
                )
                if 1 < k < 11 and k % 4 != 3:
                    b.box((x, -0.75, 15.047), (w * 0.613, 0.738, 0.201), fascia)
                    for u in (-0.28, -0.14, 0, 0.14, 0.28):
                        b.rod((x + w * u, -1.12, 15.11), (x + w * u, -1.12, 15.72), 0.034, bronze, n=5)
                    b.rod((x - 0.33 * w, -1.12, 15.7), (x + 0.33 * w, -1.12, 15.7), 0.047, bronze, n=6)
    else:
        _customs_river_elevation(
            b,
            root,
            night=n,
            wall=wall,
            fascia=fascia,
            casing=insetstone,
            quiet=shade,
            brass=bronze,
            glazing=opening,
            roof_trim=trim,
        )
    for t in (0, 1, 2, 3):
        z0, z1, w = (
            (37.61, 43.4, 21.2),
            (43.4, 54.28, 16.81),
            (54.28, 65.12, 14.15),
            (65.12, 74.25, 12.24),
        )[t]
        b.box((0, 8, 0.5 * (z0 + z1)), (w - 1.58, w - 1.58, z1 - z0), wall)
        for k in range(4):
            a = k * pi / 2
            R = frame(a)
            p = V((0, 8, 0.5 * (z0 + z1))) - R @ Y * (w / 2)
            if t == 3:
                b.box(p + R @ Y * 0.11, (w, 0.24, z1 - z0), wall, R)
                b.path(
                    arc(
                        p - R @ Y * 0.123,
                        X * 3.18 if k % 2 == 0 else Y * 3.18,
                        Z * 3.18,
                        n=50,
                    ),
                    0.091,
                    trim,
                    n=5,
                )
            else:
                for j in (-1, 0, 1):
                    _cut_window(
                        b,
                        p + R @ X * (j * w / 3),
                        w / 3,
                        z1 - z0,
                        2.35 if t else 2.32,
                        6.81 if t else 2.51,
                        wall,
                        trim,
                        shade,
                        pane(j, t, 1) if not t else dark[0],
                        bronze,
                        a,
                        t in (1, 2),
                        depth=0.73,
                        mullions=2,
                    )
                    if t:
                        for l in range(10):
                            b.box(
                                p + R @ V((j * w / 3, 0.221, -2.86 + l * 0.566)),
                                (2.223, 0.268, 0.169),
                                bronze if close else insetstone,
                                R,
                            )
            for sign in (-1, 1):
                q = p + R @ X * (sign * (w / 2 - 0.475))
                b.box(q - R @ Y * 0.112, (0.589, 0.68, z1 - z0), jamb, R)
                b.box(
                    q - R @ Y * 0.205 - Z * (0.5 * (z1 - z0) - 0.28),
                    (0.824, 0.89, 0.61),
                    granite,
                    R,
                )
                b.box(
                    q - R @ Y * 0.198 + Z * (0.5 * (z1 - z0) - 0.52),
                    (0.871, 1.142, 0.458),
                    trim,
                    R,
                )
        for dz, ext in (
            (-0.76, 0.333),
            (-0.385, 1.455),
            (-0.204, 1.214),
            (-0.015, 0.698),
        ):
            b.box((0, 8, z1 + dz), (w + ext, w + ext, 0.207), jamb if dz < -0.25 else trim)
    for a in (0, pi / 2, pi, 3 * pi / 2):
        _clock(b, a, trim, bronze, clock, ring)
    if close:
        _roof(b, 0, 8, 74.486, 10.376, 10.376, jamb, roof, rng)
    else:
        customs_crown(
            b, trim, wall, dark[0], copper, bronze, red, optical=2.44 if embankment == "near" else 1.12
        )
        for z, w in ((37.19, 25.6), (43.2, 11.05), (54.14, 8.45), (64.92, 7.13)):
            y = -0.16 if z < 38 else 8 - w - 0.17
            balustrade(b, (0, y, z), w, trim, bronze, 0.61)
            b.box((0, y + 0.02, z - 0.27), (2 * w + 0.25, 0.55, 0.196), weststone)
            for which in (-1, 1):
                b.box((which * (w - 0.58), y - 0.19, z - 0.86), (0.45, 0.75, 1.66), trim)
        # The edge moldings and gradual weathering break the large limestone pilasters.
        for x in [
            -24.18,
            -20.08,
            -15.98,
            -11.9,
            -7.75,
            -3.67,
            0.43,
            4.53,
            8.63,
            12.73,
            16.83,
            20.93,
            25.03,
        ]:
            for z in (10.11, 31.48, 33.43, 35.39, 36.4):
                b.box((x, -0.404, z), (0.984, 0.882, 0.21), jamb)
        mast_cast = surface("Customs · roof flagstaff ivory castings", "ABA091", "steel", 0.58, 0.37)
        for x in (-21.42, 21.31):
            # Shaft and shoe penetrate the actual Customs roof stone;
            # avoid detached pieces of red bunting against the night.
            b.box((x, 1.98, 37.1), (0.436, 0.539, 0.319), jamb)
            b.rod((x, 1.98, 37.17), (x, 1.98, 39.79), 0.058, mast_cast, n=9)
            flag(b, (x, 1.98, 39.72), 1.48, 0.58, x * 0.17, red, mast_cast)
        for x in (-20.6, 20.2):
            flag(b, (x, -6.96, 10.23), 2.17, 0.81, x * 0.12, red, bronze)
    # Neighbours differ in height, footprints, structural bays and architectural language.
    for i, (cx, width, h, y, style) in enumerate(
        [
            (-67, 73, 32, 1.54, 1),
            (54.8, 49, 31.6, 0.66, 2),
            (105, 47, 44, 3.44, 3),
            (-134, 57, 30, 3.22, 4),
            (163, 65, 34, 0.81, 5),
            (-193, 54, 36, 1.252, 6),
            (-251, 53, 28, 1, 4),
            (226, 56, 31, 2, 5),
            (284, 54, 36, 1, 2),
            (-307, 52, 31, 1.14, 3),
        ]
    ):
        if close and abs(cx) > 154:
            continue
        d = rng.uniform(27.8, 36.2)
        cwall = wall if style in (1, 2, 5) else granite if style == 3 else jamb
        body_x = cx if style in (1, 2, 4) else cx + 0.86
        body_return = 3.63 if style == 1 and not close else 0.612
        b.box((body_x, y + d * 0.5 + body_return, h * 0.5), (width - 1.1, d - 1.36, h), cwall)
        for sign in (-1, 1):
            yaw = sign * pi / 2
            for j in range(6):
                for k in range(4):
                    sash(
                        b,
                        (
                            body_x + sign * (width * 0.5 - 0.439),
                            y + 2.27 + j * d * 0.139,
                            4.6 + k * 4.87,
                        ),
                        yaw,
                        2.27,
                        3.012,
                        pane(j, k, style),
                        jamb,
                        bronze,
                        2,
                        2,
                        0.28,
                        0,
                        True,
                    )
        if style == 1 and not close:
            _hsbc_stone_front(
                b,
                root,
                cx,
                y,
                width,
                h,
                d,
                n,
                rng,
                wall=wall,
                jamb=jamb,
                fascia=fascia,
                case=insetstone,
                shade=shade,
                base=portalstone,
                bronze=bronze,
                trim=trim,
                roof=roof,
                pane=opening,
            )
            continue
        bays = int(width / (4.879 if style == 1 else 4.12))
        floors = round((h - 3.7) / 4.22)
        sh = h / floors
        dx = width / bays
        for k in range(bays):
            x = cx - width / 2 + (k + 0.5) * dx
            for j in range(floors):
                _cut_window(
                    b,
                    (x, y, (j + 0.5) * sh),
                    dx,
                    sh,
                    dx * (0.65 if not j else 0.52 + 0.04 * (style % 2)),
                    sh * (0.77 if j == 0 else 0.65),
                    cwall,
                    trim,
                    shade,
                    pane(k, j, style),
                    bronze,
                    arch=j == 0 and style in (1, 4, 5),
                    depth=0.93 if style < 3 else 0.68,
                    mullions=3 if style == 1 else 2,
                    trim_style=((1 + k % 2) if j == 1 and style in (1, 2, 4) else 0),
                    blind=0.41 if (k + 2 * j + i) % 13 == 0 else 0,
                )
            if not close and embankment and i < 4 and k % 4 in (0, 3):
                storefront(
                    b,
                    (x, y + 0.779, 0.381),
                    dx * 0.63,
                    sh * 0.72,
                    jamb,
                    bronze,
                    night=n,
                    seed=i * 100 + k,
                )
            if style in (1, 5) and k % 2 == 1:
                h0 = h * 0.43
                b.box((x + dx / 2, y - 0.165, h0 + 0.81), (0.723, 0.838, h * 0.764), jamb)
                b.box((x + dx / 2, y - 0.443, h * 0.836), (1.093, 0.953, 0.532), trim)
            if style == 3 and k in (1, bays - 2):
                b.box(
                    (x + dx * 0.273, y - 0.447, h * 0.51),
                    (0.724, 0.951, h * 0.953),
                    granite,
                )
        if not close:
            for i0 in range(floors):
                zh = sh * (i0 + 0.87)
                if (i0 + style) % 3 == 0 or style in (2, 3):
                    b.box((cx, y - 0.410, zh), (width + 0.114, 0.89, 0.231), jamb)
                    b.box((cx, y - 0.462, zh - 0.215), (width + 0.19, 0.834, 0.111), shade)
            if style in (2, 3):
                for kk in range(bays + 1):
                    xx = cx + dx * (kk - bays / 2)
                    if kk % (2 if style == 2 else 3) == 0:
                        b.box((xx, y - 0.31, h * 0.56), (0.431, 0.73, h * 0.80), weststone)
                        b.box((xx, y - 0.478, h * 0.91), (0.964, 1.06, 0.228), trim)
        for zh in (sh - 0.17, h - 2.18, h - 0.17):
            _band(b, cx, y, zh, width, trim, shade, detailed=zh > h - 2)
        _roof(b, body_x, y + d / 2, h + 0.34, width - 0.17, d, jamb, roof, rng)
        if style in (0, 2, 4, 5, 6):
            # Each secondary building has its own mechanical and roof bay.
            # Existing HSBC, Customs and the dark Green Pyramidal crest are left intact.
            axis = (-0.18 if i % 2 else 0.12) * width
            ox, oy = body_x + axis, y + d * 0.57
            applied = copper if style in (2, 5) else roof
            if style in (0, 2, 6):
                hh = 2.1 + 1.25 * (i % 4)
                ww = width * (0.37 if i % 2 else 0.59)
                p0 = V((ox, oy, h + 0.55))
                section = [
                    p0 + V((a, k, z))
                    for a, k, z in (
                        (-ww / 2, -d * 0.227, 0),
                        (ww / 2, -d * 0.227, 0),
                        (ww * 0.40, -d * 0.202, hh * 0.73),
                        (ww * 0.28, -d * 0.184, hh),
                        (-ww * 0.24, -d * 0.184, hh),
                        (-ww * 0.42, -d * 0.19, hh * 0.64),
                    )
                ]
                b.prism(section, Y * d * 0.37, applied)
                for j in range(4):
                    oo = ox + ww * (-0.28 + j * 0.17)
                    b.box((oo, oy - d * 0.242, h + hh * 0.364), (1.21, 1.08, 1.316), shade)
                    b.box(
                        (oo, oy - d * 0.282, h + hh * 0.363),
                        (0.891, 0.31, 0.996),
                        warm[(i + j) % len(warm)]
                        if not close and (i + j) % 5 == 2
                        else dark[(i + j) % len(dark)],
                    )
            else:
                for j in range(2):
                    d0 = d * (0.22 + 0.04 * j)
                    w0 = width * (0.35 - 0.05 * j)
                    hpos = h + 0.561 + (1 - j) * 1.97
                    b.box(
                        (ox + (-1) ** i * width * 0.103 * j, oy + d * 0.117 * j, hpos),
                        (w0, d0, 2.28 - 0.58 * j),
                        jamb,
                    )
                    b.box(
                        (
                            ox + (-1) ** i * width * 0.103 * j,
                            oy + d * 0.117 * j,
                            hpos + 1.14 - 0.29 * j,
                        ),
                        (w0 + 1.19, d0 + 0.84, 0.330),
                        applied,
                    )
        if style == 1:
            # The HSBC block has a projecting six-order centre and recessed wings.
            for x in (cx - 14.9, cx - 8.94, cx - 2.98, cx + 2.98, cx + 8.94, cx + 14.9):
                _orders(b, x, y - 2.59, 4.137, 19.3, 1.351, jamb, trim, close)
            b.box((cx, y - 1.43, 23.67), (35.29, 5.61, 0.831), jamb)
            b.box((cx, y - 1.62, 24.14), (35.56, 5.72, 0.353), trim)
            for k in range(30):
                b.box(
                    (cx - 16.95 + k * 1.171, y - 4.471, 24.137),
                    (0.369, 0.412, 0.275),
                    granite,
                )
        if style == 3 and i == 2:
            pt = V((cx, y + d * 0.516, h))
            for k in range(4):
                w = 27.26 - k * 3.22
                r = w * 0.5
                b.box(pt + Z * (1.606 + k * 2.691), (w, w * 0.979, 3.618), wall)
                for q in range(4):
                    R = frame(q * pi / 2)
                    for j in (-1, 0, 1):
                        sash(
                            b,
                            pt + R @ V((j * r * 0.58, -r - 0.066, 1.85 + k * 2.691)),
                            q * pi / 2,
                            1.877,
                            2.026,
                            pane(j, k, 2),
                            trim,
                            bronze,
                            2,
                            2,
                            0.199,
                        )
                b.box(pt + Z * (3.23 + k * 2.691), (w + 1.232, w + 1.286, 0.425), granite)
            for k in range(4):
                R = frame(k * pi / 2)
                b.rod(
                    pt + R @ V((-10.1, -10.1, 11.3)),
                    pt + R @ V((0, -0.76, 26.2)),
                    0.119,
                    trim,
                    0.071,
                    n=6,
                )
            verdigris = surface(
                "Bund · green stepped roof verdigris", "4F795F", "steel", 0.56, 0.41, scale=0.74
            )
            if embankment == "near":
                vv = Surface(verdigris).bs.inputs
                vv["Emission Color"].default_value = hex_to_linear("679984")
                vv["Emission Strength"].default_value = 0.071 * n
            b.lathe(
                pt,
                [
                    (13.97, 11.34),
                    (12.94, 12.25),
                    (9.94, 16.64),
                    (6.28, 21.4),
                    (2.62, 25.0),
                    (1.129, 26.344),
                ],
                verdigris if embankment == "near" else copper,
                n=4,
                rot=frame(pi / 4),
                cap=True,
            )
            b.rod(pt + Z * 26.35, pt + Z * 29.18, 0.078, bronze, n=6)
            if not close:
                _fixture(
                    root,
                    "Bund · far corner copper crest",
                    pt + V((-8, -21, 7)),
                    pt + V((0, -2, 21)),
                    21400 * n,
                    "99CDB5",
                    39,
                    1.1,
                )
                for level, w0 in ((11.23, 20.15), (11.83, 19.16), (13.0, 18.23)):
                    for j in range(4):
                        rot = frame(j * pi / 2)
                        p1 = pt + rot @ V((-w0 * 0.5, -w0 * 0.5, level))
                        p2 = pt + rot @ V((w0 * 0.5, -w0 * 0.5, level))
                        b.rod(p1, p2, 0.143, trim, n=7)
                _fixture(
                    root,
                    "Bund · green pyramidal roof and warm foot",
                    pt + V((4.72, -11.2, 12.71)),
                    pt + V((-0.91, -3.97, 22.89)),
                    14120 * n,
                    "D9EBD2",
                    35,
                    1.03,
                )
                if embankment == "near":
                    for k, (xy, pq, power, size, tint) in enumerate(
                        (
                            ((7.86, -18.89, 16.43), (1.85, -5.43, 19.36), 27490, 11.78, "C6E1CF"),
                            ((-7.22, -13.16, 21.24), (-4.14, -5.86, 21.86), 11700, 6.11, "A2DCC2"),
                            ((3.79, -13.31, 9.8), (0.11, -10.92, 11.4), 5180, 10.2, "F1CC92"),
                        )
                    ):
                        rooflamp = add_light(
                            "Bund · verdigris and cornice relief %d" % k,
                            "AREA",
                            pt + V(xy),
                            energy=power * n,
                            color_hex=tint,
                            size=size,
                        )
                        rooflamp.parent = root
                        rooflamp.data.shape = "RECTANGLE"
                        rooflamp.data.size_y = 2.37 if k < 2 else 0.59
                        rooflamp.data.specular_factor = 0.10
                        rooflamp.visible_glossy = False
                        rooflamp.visible_camera = False
                        aim(rooflamp, pt + V(pq))
                flag(b, pt + Z * 29.28, 1.69, 0.65, 1.8, red, bronze)
        if not close:
            tint = (
                "FFD0A4",
                "FFE6CE",
                "FFBE88",
                "FFCB9C",
                "F1DFCB",
                "D1D8DE",
                "FFDAAB",
            )[style]
            for j in range(3 if i < 6 else 2):
                xx = cx + (j - 1 if i < 6 else j - 0.5) * width * 0.31
                _fixture(
                    root,
                    "Bund · neighbour cornice grazer",
                    (xx, y - 4.71, sh),
                    (xx + (0.45 if j == 1 else -0.55), y, h * 0.775),
                    n * (11200 if style == 1 else 8200),
                    tint,
                    37,
                    1.25,
                )
    p = V((-67, 12, 32))
    b.lathe(
        p,
        [
            (14.2, 0),
            (14.26, 1.087),
            (13.12, 1.56),
            (12.065, 2.52),
            (11.79, 5.823),
            (12.061, 6.45),
            (12.259, 6.718),
            (11.875, 7.254),
            (11.745, 7.62),
        ],
        jamb,
        n=58,
        cap=True,
    )
    for i in range(26):
        a = i * tau / 26
        v = V((cos(a), sin(a), 0))
        b.box(p + v * 11.85 + Z * 4.587, (0.419, 1.322, 3.412), shade, frame(a))
        b.box(
            p + v * 12.04 + Z * 4.578,
            (0.131, 1.173, 3.151),
            dark[i % len(dark)],
            frame(a),
        )
        b.rod(p + v * 12.147 + Z * 3.07, p + v * 12.147 + Z * 6.153, 0.087, bronze, n=6)
        _orders(
            b,
            p.x + v.x * 12.04,
            p.y + v.y * 12.04,
            p.z + 2.57,
            3.889,
            0.271,
            trim,
            trim,
        )
    if not close:
        # The copper ribs meet a limestone pavilion, not a hemisphere planted
        # onto the roof. Its four margins frame the dark cylinder behind.
        for r0, r1, zz in (
            (16.99, 16.80, 0.042),
            (16.35, 16.02, 0.258),
            (15.86, 15.58, 0.732),
            (15.06, 14.71, 1.13),
            (14.93, 14.732, 2.89),
        ):
            b.lathe(p, [(r0, zz), (r1, zz + 0.192)], fascia, n=12, rot=frame(pi / 12))
        for face in range(8):
            ang = face * tau / 8 - pi * 0.5
            radial = V((cos(ang), sin(ang), 0))
            side = Z.cross(radial)
            q = p + radial * 13.431
            rot = frame(ang + pi / 2)
            for sign in (-1, 1):
                z0 = q + side * sign * 1.64 + Z * 1.389
                base0 = z0 + radial * 0.424
                b.box(base0 + Z * 0.20, (0.693, 0.738, 0.43), mica, rot)
                b.rod(base0 + Z * 0.39, base0 + Z * 3.89, 0.193, fascia, n=14)
                b.box(base0 + Z * 3.90, (0.614, 0.77, 0.394), jamb, rot)
                b.box(base0 + Z * 4.109, (0.743, 0.83, 0.131), trim, rot)
            b.box(q + radial * 0.42 + Z * 5.621, (4.901, 1.22, 0.521), fascia, rot)
            b.box(q + radial * 0.47 + Z * 5.967, (5.177, 1.31, 0.192), trim, rot)
            b.box(q + radial * 0.028 + Z * 3.546, (1.825, 0.321, 2.53), dim_glaze[face % 6], rot)
            b.path(
                arc(q + radial * 0.249 + Z * 4.582, side * 0.943, Z * 0.731, 0, pi, 20),
                0.104,
                insetstone,
                n=7,
            )
        for j in range(8):
            a = j * tau / 8
            d = V((cos(a), sin(a), 0))
            q = p + d * 14.24 + Z * 7.20
            b.lathe(
                q,
                [(0.44, 0), (0.47, 0.26), (0.341, 0.512), (0.501, 1.12), (0.24, 1.634), (0.161, 2.089)],
                jamb,
                n=14,
                cap=True,
            )
    if not close:
        b.lathe(
            p,
            [(12.6, 6.48), (12.82, 6.77), (12.75, 7.16), (12.31, 7.44), (12.24, 7.73)],
            trim,
            n=66,
            cap=False,
        )
        for j in range(26):
            a = tau * j / 26
            n0 = V((cos(a), sin(a), 0))
            t = Z.cross(n0)
            q = p + n0 * 12.18 + Z * 4.65
            b.path(arc(q - Z * 0.642, t * 0.634, Z * 0.997, 0, pi, 17), 0.115, trim, n=7)
            b.rod(q + t * 0.708 - Z * 1.998, q + t * 0.708 + Z * 1.413, 0.108, jamb, n=7)
        b.lathe(p, [(12.02, 7.77), (12.23, 8.04), (11.89, 8.21)], trim, n=72, cap=False)
    dome = [(11.8 * cos(j * pi / 43), 7.316 + 11.318 * sin(j * pi / 43)) for j in range(22)]
    b.lathe(p, dome, copper, n=84, cap=True)
    for i in range(32):
        a = i * tau / 32
        b.path(
            [p + V(((r + 0.027) * cos(a), (r + 0.027) * sin(a), z)) for r, z in dome],
            0.108,
            copper if i % 3 else trim,
            n=5,
        )
    for z, r in ((7.62, 11.85), (12.34, 10.6), (17.12, 5.9)):
        b.path(arc(p + Z * z, X * r, Y * r, n=90), 0.085, copper, n=5)
    b.lathe(
        p,
        [
            (3.24, 18.02),
            (3.24, 18.76),
            (2.37, 19.35),
            (2.37, 20.88),
            (2.715, 21.31),
            (0.348, 23.32),
        ],
        jamb,
        n=22,
        cap=True,
    )
    if not close:
        for z0, r0 in ((18.71, 3.27), (19.09, 3.17), (20.88, 2.78), (21.41, 2.71)):
            b.path(arc(p + Z * z0, X * r0, Y * r0, n=60), 0.11, trim, n=7)
        for i0 in range(10):
            ang = tau * i0 / 10
            d = V((cos(ang), sin(ang), 0))
            side = Z.cross(d)
            col = p + d * 2.43 + Z * 19.173
            b.rod(col, col + Z * 1.608, 0.144, fascia, n=9)
            b.box(col + Z * 0.056, (0.353, 0.398, 0.152), trim, frame(ang))
            b.box(col + Z * 1.54, (0.36, 0.381, 0.168), trim, frame(ang))
            b.box(col + side * 0.432 + Z * 0.838, (0.206, 0.616, 1.357), dim_glaze[i0 % 6], frame(ang))
        b.lathe(
            p, [(0.39, 22.489), (0.81, 22.732), (0.521, 23.039), (0.24, 23.51)], trim, n=20, cap=True
        )
    b.rod(p + Z * 23.322, p + Z * 29.817, 0.081, bronze, n=7)
    if not close:
        flag(b, p + Z * 29.16, 1.51, 0.57, 2.23, red, bronze)
        roof_pole = surface(
            "Bund · silver-gray flag poles on their masonry sockets", "AC9C87", "steel", 0.61, 0.31
        )
        for x, y, roof, h in (
            (-95.0, 3.13, 32.32, 2.99),
            (-43.0, 3.57, 32.36, 2.81),
            (36.0, 2.14, 31.66, 3.21),
            (65.0, 3.21, 31.69, 2.97),
            (102.9, 5.82, 43.89, 3.36),
            (158.0, 3.72, 33.94, 2.87),
        ):
            b.box((x, y, roof + 0.22), (0.448, 0.47, 0.44), jamb)
            b.box((x, y, roof + 0.473), (0.255, 0.26, 0.13), trim)
            b.rod((x, y, roof + 0.481), (x, y, roof + h + 0.12), 0.069, roof_pole, 0.043, n=9)
            b.rod((x + 0.106, y, roof + 0.51), (x + 0.054, y, roof + h - 0.046), 0.012, bronze, n=6)
            flag(b, (x, y, roof + h), 1.39, 0.54, x * 0.41, red, roof_pole)
    _plaza(root, close, trim, granite, bronze, rng, near=embankment == "near")
    if not close and embankment:
        quay_life(root, trim, shade, bronze, n, near=embankment == "near")
        if embankment == "near":
            for j, x in enumerate((-107, -82, -54, 36, 56, 72, 104, 119)):
                _fixture(
                    root,
                    "Bund · leaves catch old lamp",
                    (x + 2.51, -22.47, 4.39),
                    (x, -17.58, 6.15),
                    1065 + 120 * (j % 3),
                    "FFD9A5",
                    88,
                    0.44,
                )
    b.build()
    if not close:
        for x, span, energy, pz, color in [
            (-70, 29, 128000, 15.4, "FFE8D1"),
            (3, 29, 136000, 13.2, "FFD5A2"),
            (56, 20, 72200, 14.2, "F1D4B8"),
            (106, 21, 86400, 18.1, "FFE0B9"),
            (-135, 25, 79100, 15.2, "F8D6AA"),
            (-197, 25, 65100, 18.8, "FFE1BD"),
            (161, 34, 78400, 17.7, "F7D9B5"),
            (225, 29, 65400, 16.2, "F5D1AD"),
            (-260, 45, 80400, 18.1, "DCC2AA"),
            (280, 27, 66000, 18.1, "E7C8AC"),
            (0, 10, 52300, 59.8, "FFD0A0"),
            (-67, 16, 50900, 40.9, "FFDFAC"),
        ]:
            lamp = add_light(
                "Bund · bounced architectural wash",
                "AREA",
                (x - 1.51, -17.43, pz + 0.91),
                energy=energy * n * (0.051 if x == 3 else 0.059 if x in (-70, -67) else 0.106),
                color_hex=color,
                size=span,
            )
            lamp.visible_camera = False
            lamp.visible_glossy = False
            lamp.visible_transmission = False
            lamp.data.shape = "RECTANGLE"
            lamp.data.size_y = 4.27
            lamp.data.specular_factor = 0.0 if x == 3 else 0.12
            aim(lamp, (x, -0.49, pz + 3.82))
            lamp.parent = root
        if embankment == "near":
            # Quiet large-aperture returns from all three storefront groups.
            # Directed in local architecture coordinates and hidden in glossy
            # transport: the bell sees building surfaces, not luminaire cards.
            for xx, dx, zz, strength, span, chroma in (
                (-75.2, -16.78, 15.9, 17500, 43.1, "E4D6C4"),
                (-40.3, -23.14, 15.6, 9500, 28.2, "DECEBC"),
                (-9.3, 12.54, 15.9, 9900, 36.5, "E6D0B4"),
                (19.2, 6.01, 16.4, 7380, 29.1, "E0C7AE"),
                (60.4, 13.71, 18.5, 14200, 39.2, "ECE1CD"),
                (101.5, 11.75, 17.8, 11750, 31.2, "F2E9D9"),
            ):
                bounce = add_light(
                    "Bund · soft skylight returned from pale waterfront stone",
                    "AREA",
                    (xx + dx, -29.65, zz - 5.71),
                    energy=strength * n,
                    color_hex=chroma,
                    size=span,
                )
                bounce.parent = root
                bounce.data.shape = "RECTANGLE"
                bounce.data.size_y = 10.7
                bounce.data.specular_factor = 0.045
                bounce.visible_glossy = False
                bounce.visible_camera = False
                bounce.visible_transmission = False
                aim(bounce, (xx, -1.53, zz))
        if embankment == "near":
            # A handful of actual pavement zones of the opening arcade
            # pick up a little reflected storefront heat. Empty stretches
            # stay dark, so individually occupied rooms separate from ashlar.
            for j, (x, y, z, key, tint) in enumerate(
                (
                    (-60.83, -9.62, 2.95, 430, "F8D8AE"),
                    (-44.38, -8.83, 3.27, 288, "F9DCB8"),
                    (11.73, -9.13, 3.11, 345, "EAC79F"),
                    (33.06, -11.32, 3.43, 283, "F3DAB9"),
                    (55.78, -10.28, 3.87, 435, "FFE3BF"),
                )
            ):
                a = add_light(
                    "Bund · evening room and street sill return",
                    "AREA",
                    (x, y, z),
                    energy=key * n,
                    color_hex=tint,
                    size=2.73,
                )
                a.parent = root
                a.visible_glossy = False
                a.visible_camera = False
                a.visible_transmission = False
                a.data.specular_factor = 0.088
                aim(a, (x - 1.43, y + 2.09, 0.53))
        # Film fixtures are shielded and placed where the real relief matters:
        # the granite gently below, tall pilasters at an angle, crown as an accent.
        for j, x in enumerate((-23.29, -15.53, -7.762, 0, 7.762, 15.53, 23.29)):
            _fixture(
                root,
                "Customs · pilaster wash",
                (x - 1.9, -2.83, 11.10),
                (x + 0.65, -0.05, 26.15),
                n * (6700 if j % 2 else 8700),
                ("FFE2B7", "F8C38C", "FFDBA8")[j % 3],
                18,
                0.539,
            )
            if j % 2:
                _fixture(
                    root,
                    "Customs · portico wash",
                    (x + 0.84, -9.65, 0.123),
                    (x - 1.128, -1.46, 6.123),
                    n * 2380,
                    "FFDBB3",
                    53,
                    0.96,
                )
        if embankment == "near":
            # Balanced low wattage fixtures below each cornice. Lamps skim
            # the architrave at low incidence rather than light its glass.
            for sx, tz, sy, watts, span in (
                (0.3, 15.02, -0.7, 1260, 37),
                (-0.6, 35.14, -1.5, 2660, 34),
                (0.3, 45.73, -3.4, 1730, 13),
                (0.5, 56.24, -2.5, 1290, 11.4),
                (0.2, 67.09, -1.1, 1670, 11.0),
                (-67.1, 32.6, -1.9, 1850, 26.1),
            ):
                wash = add_light(
                    "Bund · concealed grazing lintel strip",
                    "AREA",
                    (sx - 0.45, sy - 2.87, tz - 1.27),
                    energy=watts * n,
                    color_hex="F9DBB4",
                    size=span,
                )
                wash.parent = root
                wash.data.shape = "RECTANGLE"
                wash.data.size_y = 0.41
                wash.visible_glossy = False
                wash.visible_transmission = False
                aim(wash, (sx, sy, tz + 0.47))
            for j, xx in enumerate((-22.65, -13.97, -5.21, 3.89, 12.41, 21.19)):
                _fixture(
                    root,
                    "Customs · upper pilaster foot inset",
                    (xx - 0.86, -2.69, 21.43),
                    (xx + 0.38, -0.037, 29.71),
                    n * (3340 if j % 2 else 4750),
                    ("FFDDAC", "FFEDCE", "FFD49C")[j % 3],
                    19,
                    0.494,
                )
        for x in (-7.83, 8.84):
            _fixture(
                root,
                "Customs · tower flood",
                (x, -2.19, 38.16),
                (x * 0.35, 2.524, 72.94),
                n * 22900,
                "FFD39E",
                31,
                0.62,
            )
        _fixture(
            root,
            "Clock crown · fine golden edge",
            (-4, -6, 71),
            (0, 7, 92 if embankment == "near" else 83),
            n * 18200,
            "FFD193",
            38,
            1.14,
        )
        _fixture(
            root,
            "Clock crown · copper side",
            (6, 2, 75),
            (1, 8, 94 if embankment == "near" else 84),
            n * 9600,
            "EAD7A0",
            39,
            0.59,
        )
        if embankment == "near":
            _fixture(
                root,
                "Customs · tiny lantern and stone mast uplight",
                (6.42, -1.32, 81.8),
                (0, 7.21, 99.5),
                9800 * n,
                "FFD6A2",
                29,
                0.38,
            )
        if embankment == "near":
            _fixture(
                root,
                "Customs · pale warm lantern exterior",
                (-8.2, -9.4, 100.31),
                (0.12, 7.39, 97.74),
                24510 * n,
                "FFDEB0",
                35,
                1.12,
            )
            _fixture(
                root,
                "Customs · cap and clearly visible mast",
                (7.81, -2.88, 105.77),
                (0.649, 7.61, 104.18),
                13710 * n,
                "FFE7C2",
                36,
                0.77,
            )
            _fixture(
                root,
                "HSBC · near portico cupola and side steps",
                (-74.7, -6.1, 45.81),
                (-68.91, 9.6, 56.32),
                8730 * n,
                "F1DBC6",
                39,
                1.15,
            )
        for k in range(4):
            a = k * tau / 4 + 0.37
            d = V((cos(a), sin(a), 0))
            _fixture(
                root,
                "HSBC · copper dome grazed",
                p + d * 14.63 + Z * 5.13,
                p + d * 6.05 + Z * 15.26,
                n * (5100 if embankment == "near" else 8700),
                "E9C9A8",
                44,
                0.942,
            )
        for k, (xx, zz, span) in enumerate(
            (
                (0, 33.88, 19.9),
                (106, 43.7, 22.4),
                (-67, 31.42, 37.0),
                (57, 31.1, 15.3),
                (165, 33.5, 16.8),
            )
        ):
            lamp = add_light(
                "Bund · hidden eave kicker",
                "AREA",
                (xx - 3.1, -3.51, zz - 2.81),
                energy=(894 if k == 0 else 1120 if k == 2 else 2650 if k < 3 else 1770) * n,
                color_hex="FFD1A3",
                size=span,
            )
            lamp.visible_camera = False
            lamp.visible_glossy = False
            lamp.visible_transmission = False
            lamp.data.shape = "RECTANGLE"
            lamp.data.size_y = 0.81
            lamp.data.specular_factor = 0.0 if k == 0 else 0.11
            aim(lamp, (xx - 0.24, -0.147, zz))
            lamp.parent = root
    return root


def west_bank(root, wide=True):
    """Layer real building volumes and quiet roof silhouettes behind the historic Bund."""
    from .pudong import district
    from .curtain import glass
    from .garden import coppice
    from blender.core.night import facade_spot

    b = Batch("Puxi · roof line and side-streets", root)
    rng = Random(1560)
    slate = surface("Puxi · slate roads", "41454E", "street", 0.71, scale=0.71)
    painted = glass("Puxi · older roofs", "4D5361", "65788E", 0.251, 0.59)
    sodium = lit("E5B784", 0.634)
    cold = lit("7F9DAA", 0.41)
    b.box((-64, 332, -1.84), (1270, 680, 3.653), slate)
    b.box((-64, -7.11, 0.057), (1270, 3.866, 0.089), painted)
    hh, shoulder = [], []
    for row in range(4 if wide else 2):
        y0 = 12 if row == 0 else 49 + row * 42
        for j in range(-17, 15):
            if row == 0 and -9 <= j <= 9:
                continue
            h = rng.choice((13.5, 18.6, 22.9, 27.9, 36.1, 46.1)) + row * rng.uniform(2, 12)
            h *= 1 + 0.43 * sin(j * 0.647 + row * 0.991) ** 4
            w = rng.uniform(12.9, 33.4)
            d = rng.uniform(15.6, 36.1)
            x = j * 37 + 7.11 * sin(j * 0.684 + row * 2.5) + rng.uniform(-1.9, 2.2)
            y = y0 + rng.uniform(-7, 7) + d / 2
            if (j + row * 6) % 19 == 5:
                h *= 1.66
                w *= 0.77
            if row > 0 and -2 <= j <= 0:
                h *= 1.21
            (shoulder if row < 2 else hh).append((x, y, w, d, h))
            if (row + j) % 7 == 0:
                # Older rear roofs keep varied profiles below the towers.
                st = 10 + rng.random() * 13
                b.box((x - 13.39, y - 3.8, st * 0.5), (14.64, 18.41, st), painted)
                b.prism(
                    [
                        (x - 20.64, y - 12.18, st),
                        (x - 6.12, y - 12.18, st),
                        (x - 13.67, y - 12.18, st + 3.64),
                    ],
                    Y * 17.094,
                    painted,
                )
        if row:
            b.box((-24, y0 - 11, 0.031), (1177, 8.83, 0.07), painted)
            for k in range(68):
                x = rng.uniform(-609, 544)
                b.box(
                    (x, y0 - 11 + rng.choice((-2.1, 2.1)), 0.42),
                    (rng.uniform(0.58, 1.82), 0.354, 0.499),
                    rng.choice((sodium, cold)),
                )
    quiet = None
    if not wide:
        # The finale sees side light from several quiet blocks, not the
        # broadcast skyline on the opposite side. Mixed matte cladding cool
        # in the sky, with differently warmed returning walls.
        def dim_wall(prefix, a, boost):
            m = surface(prefix + a, a, "stone", 0.68)
            sh = Surface(m).bs.inputs
            sh["Emission Color"].default_value = hex_to_linear(a)
            sh["Emission Strength"].default_value = boost
            return m

        quiet = (
            tuple(
                dim_wall("Puxi afternoon gray cladding ", a, 0.135)
                for a in ("4B5266", "546778", "4A575E", "6B6875", "596C7B")
            ),
            tuple(
                dim_wall("Puxi warmly recessed west return ", a, 0.093)
                for a in ("6E5A52", "725C4C", "736555", "8C7973", "796A62")
            ),
            paint("303039", 0.83),
            tuple(
                lit(a, v)
                for a, v in (
                    ("DBC3A4", 0.63),
                    ("E2BC8E", 0.61),
                    ("A9BED3", 0.442),
                    ("C7CDD4", 0.48),
                    ("C49872", 0.57),
                    ("CFBBAB", 0.68),
                    ("919FBA", 0.42),
                    ("C5D1E0", 0.58),
                )
            ),
        )
        # Finale-only trim: the copper roof catches a cooler directional
        # skim, the Portland-stone sills catch warm practical light, and
        # most windows and wall panels retain the darker key.
        for i, (x, y, z, w, power, tint) in enumerate(
            (
                (105, 1.43, 44.0, 17.4, 3450, "FBE2AD"),
                (0.1, -0.77, 36.31, 22.7, 2270, "F2D29E"),
                (-64.8, -0.57, 31.67, 29.6, 3230, "ECCC9B"),
                (162.8, -0.19, 34.27, 14.9, 2360, "EFCCA5"),
                (-138.1, 1.82, 30.23, 21.2, 2210, "F3D2A7"),
            )
        ):
            lamp = add_light(
                "Puxi finale · eave return %s" % i,
                "AREA",
                (x - 1.09, y - 2.08, z - 1.41),
                energy=power,
                size=w,
                color_hex=tint,
            )
            lamp.parent = root
            lamp.data.shape = "RECTANGLE"
            lamp.data.size_y = 0.31
            lamp.data.specular_factor = 0.037
            lamp.visible_glossy = False
            lamp.visible_transmission = False
            aim(lamp, (x + 0.17, y, z + 0.13))
        lime = _fixture(
            root,
            "Puxi finale · green crest side rake",
            (100.11, 2.01, 55.6),
            (104.2, 18.99, 63.81),
            24800,
            "B9E3C6",
            28,
            0.92,
        )
        lime.data.specular_factor = 0.109
        # Sparse identifiable lanterns at the water-facing lip. The
        # actual small practical specular response is carried by the
        # existing river BSDF, no change to the locked water shader.
        globe = tuple(lit(c, v) for c, v in (("F6D3A7", 8.8), ("EBC8A0", 6.7), ("F1E3C7", 9.1)))
        stem = paint("565248", 0.6, 0.23)
        for j, xx in enumerate((-179, -157, -132, -104, -73, -49, -18, 15, 44, 71, 97, 138, 166, 211)):
            yy = -25.117 + 0.000039 * xx * xx + 0.293 * sin(xx * 0.028)
            h = 3.17 + 0.22 * sin(j * 2.18)
            b.rod((xx, yy + 0.454, 0.46), (xx, yy + 0.454, h), 0.052, stem, n=8)
            b.box((xx, yy + 0.45, h + 0.18), (0.525, 0.475, 0.144), stem)
            b.ball((xx, yy + 0.331, h), (0.199, 0.178, 0.126), globe[j % 3], n=12)
            if j % 3 == 1:
                lp = facade_spot(
                    root,
                    "Puxi · riverfront practical glint",
                    (xx, yy + 0.052, h),
                    (xx + 0.66, yy - 6.29, -0.51),
                    544 + 49 * j,
                    ("EAC7A0", "FADBB0", "F1E9D6")[j % 3],
                    39,
                    0.112,
                )
                lp.data.specular_factor = 0.94
        # Occasional gold wash at individual waterfront doors; darkness
        # separates each real building section in the longer finale view.
        for j, (x, size, key, shade) in enumerate(
            (
                (-166, 12.9, 3270, "F4CF9C"),
                (-134, 9.3, 2810, "E9C599"),
                (-74, 21.6, 4020, "F7D6AB"),
                (-55, 10.8, 3260, "E6BE93"),
                (-25, 12.1, 3010, "F6DAB4"),
                (19, 13.6, 3400, "E8C29B"),
                (51, 18.6, 3600, "FFDFB3"),
                (102, 17.9, 3980, "EBCDAB"),
                (145, 13.3, 3870, "F3CCA4"),
                (182, 9.6, 2660, "F4D8B9"),
            )
        ):
            y = -25.117 + 0.000039 * x * x + 0.293 * sin(x * 0.028)
            # Miniature shielded box fixtures integrated in lamp bases.
            b.box((x, y + 0.321, 1.187), (0.597, 0.285, 0.223), stem)
            b.box((x, y + 0.194, 1.192), (0.421, 0.017, 0.089), globe[j % 3])
            warm = add_light(
                "Puxi · individual waterfront plinth warm wash",
                "AREA",
                (x + 2.93, y + 2.47, 2.73),
                energy=key,
                color_hex=shade,
                size=size,
            )
            warm.parent = root
            warm.data.shape = "RECTANGLE"
            warm.data.size_y = 1.19
            warm.data.specular_factor = 0.19
            warm.visible_glossy = False
            aim(warm, (x - 0.92, y + 10.25, 3.96))
            if j % 3 != 1:
                low = facade_spot(
                    root,
                    "Puxi · broken warm shimmer below exterior entrance",
                    (x + 0.47, y - 0.51, 3.13),
                    (x + 1.29, y - 4.68, -0.76),
                    148 + 34 * (j % 3),
                    shade,
                    48,
                    0.127,
                )
                low.data.specular_factor = 0.71
        for i, (xx, yy, h, watts) in enumerate(
            (
                (-326, 92, 31, 4500),
                (-278, 105, 43, 5500),
                (-171, 118, 40, 4800),
                (46, 102, 34, 5110),
                (114, 110, 38, 5200),
                (177, 118, 42, 5110),
                (234, 95, 42, 5700),
                (306, 103, 38, 6110),
                (341, 108, 47, 4890),
            )
        ):
            a = add_light(
                "Puxi · distinct side and plinth of a distant block",
                "AREA",
                (xx + 9.54, yy - 8.161, 4.26),
                energy=2.4 * watts,
                color_hex=("F1CFAC", "DAAA8B", "9EB8D4", "BCC8CC")[i % 4],
                size=10.7,
            )
            a.parent = root
            a.data.shape = "RECTANGLE"
            a.data.size_y = 2.68
            a.data.specular_factor = 0.036
            a.visible_glossy = False
            aim(a, (xx - 3.31, yy + 8.38, h * 0.38))
    district(root, shoulder, distant=False, bank="puxi", quiet=quiet)
    # Landmark-adjacent neighbourhood anchors. These are invented individual
    # buildings, not inaccurately named replicas of particular addresses.
    if wide:
        from .urban import palette, building

        acc = palette("puxi", 0)
        for i, (x, y, w, d, h, t, a) in enumerate(
            (
                (-234, 78, 28, 23, 55, 3, 0.17),
                (-166, 111, 32, 23, 69, 5, -0.11),
                (-77, 130, 34, 26, 76, 2, 0.08),
                (14, 73, 32, 22, 46, 0, 0.013),
                (85, 146, 25, 32, 101, 7, -0.136),
                (144, 83, 28, 30, 51, 1, 0.12),
                (207, 133, 31, 28, 73, 5, 0.048),
                (273, 108, 29, 37, 60, 4, -0.072),
                (346, 159, 26, 29, 69, 6, 0.23),
            )
        ):
            building(b, 8301 + i * 79, (x, y, w, d, h), acc, yaw=a, typ=t, depth=0)

    if hh:
        district(root, hh, distant=True, bank="puxi")
    # Courtyard lanes behind the famous first row: their small light pools
    # articulate the darker side of the street, rather than painting roofs.
    garden = surface("Puxi · plane-tree pocket courtyards", "475251", "terrain", 0.74)
    iron = paint("485155", 0.52, 0.34)
    for i in range(-34, 34):
        x = i * 17.6
        y = 77.2 + 2.21 * sin(i * 0.651)
        if i % 5 in (0, 4):
            b.box((x, y, 0.20), (15.1, 3.44, 0.366), garden)
            coppice(b, (x - 0.6, y, 0.43), 3.56 + (i % 4) * 0.55, 1.77, 94000 + i, count=3)
        if i % 3 == 0:
            q = (x, y - 1.31, 4.81)
            b.rod((x, y - 1.31, 0.18), q, 0.047, iron, n=6)
            b.ball(q, (0.147, 0.164, 0.096), sodium, 8, 6)
            if i % 6 == 0:
                facade_spot(
                    root,
                    "Puxi · courtyard pools",
                    q,
                    (x - 0.18, y - 1.55, 0.024),
                    340,
                    "EAC391",
                    69,
                    0.21,
                )

    # Bund Center's quiet lotus crown is visible above the older houses in wide views.
    if wide:
        p = V((-119.5, 92.7, 0))
        height = 113.9
        b.lathe(
            p,
            [(13.9, 0), (12.642, 25.92), (12.64, 84.73), (10.48, 98.32), (10.48, 109.2)],
            glass("Puxi · Bund Center recessed gray glass", "434C59", "8391A0", 0.383, 0.425),
            n=12,
            cap=True,
        )
        for j in range(56):
            z = 3.905 + 1.814 * j
            rr = 12.674 if z < 84 else 10.591
            b.path(arc(p + Z * z, X * rr, Y * rr, n=24), 0.063, painted, n=5)
            if j % 4 in (0, 1):
                for k in (1, 4, 7, 9):
                    a = tau * k / 12
                    light = sodium if (j + k) % 7 in (1, 2, 3) else cold
                    u = V((cos(a), sin(a), 0))
                    v = V((-sin(a), cos(a), 0))
                    l = 4.21 if j < 45 else 2.67
                    b.box(p + u * (rr - 0.288) + Z * (z + 0.731), (0.154, l, 0.66), light, frame(a))
        for j in range(12):
            a = tau * (j + 0.51) / 12
            v = V((cos(a), sin(a), 0))
            for r0, z0, z1 in ((13.72, 0, 24.8), (12.56, 26.0, 84.8), (10.45, 99.3, 108.71)):
                b.rod(p + v * r0 + Z * z0, p + v * r0 + Z * z1, 0.078, painted, n=6)
        for j in range(12):
            a = tau * j / 12
            d = V((cos(a), sin(a), 0))
            pts = [
                p + d * r + Z * z
                for r, z in ((8.01, 103.51), (9.72, 107.18), (13.07, 111.57), (16.85, 114.34))
            ]
            b.path(pts, (0.359, 0.446, 0.384, 0.228), sodium if j % 2 else painted, n=8)
        b.path(arc(p + Z * 109.33, X * 10.84, Y * 10.84, n=60), 0.160, sodium, n=6)
        b.ball(p + Z * height, 0.229, lit("E8736D", 1.42), 8)
    b.build()
