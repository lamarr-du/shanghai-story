"""The same Customs House in the street, from the air and in the bell.

All elevations are in metres above the quay. Model the facade toward -Y, rotate
the assembly at the root to honour the old +Y asset convention.
"""

from math import cos, sin, pi, tau, radians
from random import Random
from blender.core.craft import Batch, pivot, V, X, Y, Z, lit, paint, frame, arc, aim
from blender.core.lighting import add_light
from blender.core.materials import mat_emissive, hex_to_linear
from blender.core.surfacing import Surface, masonry, surface
from .streets import sash, street_lamp, lettering
from .garden import coppice


def _clock(b, yaw, stone, bronze, pane, light):
    r = frame(yaw)
    p = V((0, 8, 69.56)) + r @ V((0, -6.14, 0))

    def q(x, y, z):
        return p + r @ V((x, y, z))

    b.rod(q(0, 0.012, 0), q(0, -0.073, 0), 2.83, pane, n=72)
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
            0.044 if j % 5 == 0 else 0.022,
            bronze,
            n=5,
        )
        if j % 5:
            continue
        b.rod(o + u * 1.97, o + u * 0.182, 0.018, bronze, n=5)
        # Roman hour marks are geometry, not a font in a texture.
        code = ("XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI")[j // 5]
        for k, ch in enumerate(code):
            v = o + t * (k - 0.5 * (len(code) - 1)) * 0.152
            for sign in (0,) if ch == "I" else (-1, 1):
                b.rod(
                    v + u * 2.066 - t * 0.058 * sign * (ch == "X"),
                    v + u * 2.349 + t * 0.058 * sign,
                    0.035,
                    bronze,
                    n=5,
                )
    for a, d, w in ((tau * 39 / 60, 2.15, 0.109), (tau * 6.65 / 12, 1.61, 0.167)):
        u = r @ V((sin(a), 0, cos(a)))
        o = q(0, -0.197, 0)
        b.rod(o - u * 0.406, o + u * d, w, bronze, 0.051, 8)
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
        3,
        0.13,
        blind,
        False,
    )
    for y, z, widen, t in ((-0.21, -h / 2 - 0.18, 0.57, 0.16), (-0.08, -h / 2 - 0.327, 0.39, 0.132)):
        box(0, y, z, w + widen, 0.499, t, jamb)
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


def _plaza(root, close, trim, granite, iron, rng):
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
    b.box((0, -15.0, -0.01), (reach, 25.6, 0.08), walkway)
    ground_variant = _grazed(
        surface("Quay · patched riprap", "867B70", "stone", 0.74, scale=0.62), "C6A886", 0.39
    )
    steps = {-17, -16, -4, -3, 7, 8, 18, 19}
    for i in range(-30, 31):
        x = i * 11.13
        y = -25.117 + 0.000039 * x * x + 0.293 * sin(x * 0.028)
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
                [(0.094, 0), (0.092, 0.112), (0.071, 0.122), (0.066, 0.93), (0.103, 1.03)],
                bronze,
                n=8,
                cap=True,
            )
            for k in (0.94, 1.23, 1.689):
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


def build_bund_waterfront(location=(0, 0, 0), rotation_z_deg=0, scale=1, night_boost=1, col=None):
    close = night_boost < 0.5
    root = pivot("Bund_Root", at=location, col=col, yaw=pi + radians(rotation_z_deg))
    root.scale = (scale,) * 3
    rng = Random(1927)
    b = Batch("Bund · ashlar, cornices and open window bays", root, col)
    n = 0 if close else night_boost
    wall = _grazed(
        masonry(
            "Customs · ashlar dressing",
            "B8A997",
            "A09788",
            "736A61",
            size=(1.1, 0.519),
            joint=0.017,
            relief=0.015,
            distress=0.48,
        ),
        "D9BAA0",
        0.203 * n,
    )
    jamb = _grazed(
        surface("Bund · carved limestone", "BEB2A0", "stone", 0.709, scale=0.68), "F1CDA2", 0.241 * n
    )
    trim = _grazed(
        surface("Bund · edges of the cornice", "D1C5B4", "stone", 0.65, scale=0.81), "F5D8AF", 0.312 * n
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
        0.091 * n,
    )
    shade = _grazed(
        surface("Bund · reveal weather shadow", "737679", "stone", 0.698), "9AABBF", 0.044 * n
    )
    bronze = surface("Bund · patinated glazing frame", "464442", "paint", 0.425, 0.471)
    roof = surface("Bund · zinc drainage and tiles", "515258", "paint", 0.59, 0.284, scale=0.61)
    copper = _grazed(
        surface("Bund · aged copper seams", "5E7A69", "steel", 0.59, 0.47), "82958C", 0.083 * n
    )
    dark = [paint(c, 0.258, 0.261) for c in ("29363C", "42535C", "424240", "313633", "3A4245")]
    warm = [
        lit(c, v * n + 0.014)
        for c, v in (("EEC393", 0.74), ("EBCDA9", 0.39), ("C3D2DF", 0.46), ("B7AF97", 0.33))
    ]
    first = _first_pane() if close else warm[0]
    clock = lit("FFEAC7", 0.77 if close else 1.47 * night_boost)
    ring = _grazed(surface("Clock · brass fastener", "CAA282", "steel", 0.48, 0.62), "EAC391", 0.19 * n)

    def pane(i, k, style):
        occupied = not close and (
            ((k + 2 * style) % 6 == 4 and i % 5 in (1, 2))
            or (rng.random() < (0.13 if style in (1, 2) else 0.19))
        )
        return (warm if occupied else dark)[(i // 2 + k + style) % len(warm if occupied else dark)]

    # A structural volume sits safely behind the empty cadastral apertures.
    b.box((0, 14.13, 18.71), (53.96, 25.39, 37.43), wall)
    for dy in (0, 27):
        for sign in (-1, 1):
            if dy == 0:
                # Return with a slight shoulder and ashlar quoining, not a front-facing card.
                x = sign * 27.08
                for k in range(17):
                    b.box((x, 1.43, 1.01 + k * 2.12), (0.48, 1.26 + 0.30 * (k % 2), 2.10), jamb)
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
    for z in (7.02, 9.67, 10.5, 32.09, 34.49, 36.33):
        _band(b, 0, 0, z, 54.17, jamb if z < 34 else trim, shade, detailed=z > 32)
    for k in range(9):
        x = (k - 4) * 5.91
        z = 4.01
        _cut_window(
            b,
            (x, 0.0, z),
            5.91,
            8.02,
            3.52,
            5.89,
            granite,
            jamb,
            shade,
            first if k == 3 else pane(k, 0, 0),
            bronze,
            arch=k not in (3, 4, 5),
            depth=1.043,
            mullions=3,
        )
    for j in range(11):
        b.box(
            (0, -2.07, 0.074 + 0.146 * j),
            (23.99 - j * 0.093, 5.09 - j * 0.386, 0.15),
            granite if j < 4 else jamb,
        )
    for x in (-8.45, -2.82, 2.82, 8.45):
        _orders(b, x, -3.033, 1.62, 8.137, 0.926, jamb, trim, True)
    b.box((0, -1.798, 10.068), (22.79, 4.81, 0.76), trim)
    b.box((0, -2.15, 10.583), (22.81, 4.93, 0.25), jamb)
    b.box((0, -2.17, 11.114), (20.4, 4.61, 0.21), granite)
    if close:
        lettering(
            "CUSTOMS HOUSE",
            (0, -4.226, 10.214),
            0.44,
            bronze,
            root,
            0,
            "Cut brass · Customs lintel",
            0.019,
        )
    for k in range(13):
        w = 53.15 / 13
        x = (k - 6) * w
        for j in range(6):
            _cut_window(
                b,
                (x, 0, 11.01 + 4.043 * (0.5 + j)),
                w,
                4.043,
                2.827,
                2.96,
                wall,
                trim,
                shade,
                pane(k, j, 0),
                bronze,
                depth=0.884,
                mullions=3,
                trim_style=(k % 2 if j == 0 else 0),
                blind=0.43 if (k + 2 * j) % 8 == 0 else 0,
            )
        if 0 < k < 12:
            px = x + w / 2
            b.box((px, -0.215, 21.55), (0.472, 0.85, 19.99), jamb)
            b.box((px, -0.49, 11.856), (0.75, 1.247, 0.19), granite)
            b.box((px, -0.515, 31.557), (0.902, 1.194, 0.411), trim)
            for d in (-0.122, 0, 0.122):
                b.rod((px + d, -0.659, 12.13), (px + d, -0.659, 31.35), 0.023, shade, n=5)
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
                    arc(p - R @ Y * 0.123, X * 3.18 if k % 2 == 0 else Y * 3.18, Z * 3.18, n=50),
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
                                p + R @ V((j * w / 3, 0.332, -3.01 + l * 0.622)),
                                (2.223, 0.365, 0.197),
                                bronze,
                                R,
                            )
            for sign in (-1, 1):
                q = p + R @ X * (sign * (w / 2 - 0.475))
                b.box(q - R @ Y * 0.112, (0.589, 0.68, z1 - z0), jamb, R)
                b.box(q - R @ Y * 0.205 - Z * (0.5 * (z1 - z0) - 0.28), (0.824, 0.89, 0.61), granite, R)
                b.box(q - R @ Y * 0.198 + Z * (0.5 * (z1 - z0) - 0.52), (0.871, 1.142, 0.458), trim, R)
        for dz, ext in ((-0.76, 0.333), (-0.385, 1.455), (-0.204, 1.214), (-0.015, 0.698)):
            b.box((0, 8, z1 + dz), (w + ext, w + ext, 0.207), jamb if dz < -0.25 else trim)
    for a in (0, pi / 2, pi, 3 * pi / 2):
        _clock(b, a, trim, bronze, clock, ring)
    _roof(b, 0, 8, 74.486, 10.376, 10.376, jamb, roof, rng)
    b.lathe(
        (0, 8, 75.10),
        [(4.47, 0), (4.47, 0.773), (3.918, 1.784), (3.917, 2.454), (3.418, 3.118)],
        copper,
        n=4,
        rot=frame(pi / 4),
        cap=True,
    )
    b.rod((0, 8, 78.22), (0, 8, 84.7), 0.085, bronze, 0.067, n=8)
    b.rings(
        [
            [(0, 8.077, 83.779), (0, 8.077, 84.51)],
            [(1.19, 8.203, 83.67), (1.22, 8.17, 84.44)],
            [(2.162, 8.128, 83.614), (2.207, 8.211, 84.33)],
        ],
        "924545",
        loop=False,
    )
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
        b.box((body_x, y + d / 2 + 0.612, h / 2), (width - 1.1, d - 1.36, h), cwall)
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
            if style in (1, 5) and k % 2 == 1:
                h0 = h * 0.43
                b.box((x + dx / 2, y - 0.165, h0 + 0.81), (0.723, 0.838, h * 0.764), jamb)
                b.box((x + dx / 2, y - 0.443, h * 0.836), (1.093, 0.953, 0.532), trim)
            if style == 3 and k in (1, bays - 2):
                b.box((x + dx * 0.273, y - 0.447, h * 0.51), (0.724, 0.951, h * 0.953), granite)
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
                        (ox + (-1) ** i * width * 0.103 * j, oy + d * 0.117 * j, hpos + 1.14 - 0.29 * j),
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
                b.box((cx - 16.95 + k * 1.171, y - 4.471, 24.137), (0.369, 0.412, 0.275), granite)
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
                copper,
                n=4,
                rot=frame(pi / 4),
                cap=True,
            )
            b.rod(pt + Z * 26.35, pt + Z * 29.18, 0.078, bronze, n=6)
        if not close:
            tint = ("FFD0A4", "FFE6CE", "FFBE88", "FFCB9C", "F1DFCB", "D1D8DE", "FFDAAB")[style]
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
        b.box(p + v * 12.04 + Z * 4.578, (0.131, 1.173, 3.151), dark[i % len(dark)], frame(a))
        b.rod(p + v * 12.147 + Z * 3.07, p + v * 12.147 + Z * 6.153, 0.087, bronze, n=6)
        _orders(b, p.x + v.x * 12.04, p.y + v.y * 12.04, p.z + 2.57, 3.889, 0.271, trim, trim)
    dome = [(11.8 * cos(j * pi / 43), 7.316 + 11.318 * sin(j * pi / 43)) for j in range(22)]
    b.lathe(p, dome, copper, n=84, cap=True)
    for i in range(32):
        a = i * tau / 32
        b.path(
            [p + V(((r + 0.027) * cos(a), (r + 0.027) * sin(a), z)) for r, z in dome], 0.067, roof, n=5
        )
    for z, r in ((7.62, 11.85), (12.34, 10.6), (17.12, 5.9)):
        b.path(arc(p + Z * z, X * r, Y * r, n=90), 0.085, copper, n=5)
    b.lathe(
        p,
        [(3.24, 18.02), (3.24, 18.76), (2.37, 19.35), (2.37, 20.88), (2.715, 21.31), (0.348, 23.32)],
        jamb,
        n=22,
        cap=True,
    )
    b.rod(p + Z * 23.322, p + Z * 29.817, 0.081, bronze, n=7)
    _plaza(root, close, trim, granite, bronze, rng)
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
            (0, 10, 58400, 59.8, "FFCD92"),
            (-67, 16, 50900, 40.9, "FFDFAC"),
        ]:
            lamp = add_light(
                "Bund · bounced architectural wash",
                "AREA",
                (x - 1.51, -17.43, pz + 0.91),
                energy=energy * n * (0.361 if x in (-70, 3, 0, -67) else 0.275),
                color_hex=color,
                size=span,
            )
            lamp.data.shape = "RECTANGLE"
            lamp.data.size_y = 4.27
            aim(lamp, (x, -0.49, pz + 3.82))
            lamp.parent = root
        # Film fixtures are shielded and placed where the real relief matters:
        # the granite gently below, tall pilasters at an angle, crown as an accent.
        for j, x in enumerate((-23.29, -15.53, -7.762, 0, 7.762, 15.53, 23.29)):
            _fixture(
                root,
                "Customs · pilaster wash",
                (x - 1.12, -4.865, 10.87),
                (x + 0.3, -0.05, 27.35),
                n * (15980 if j % 2 else 17420),
                "FFD6A8",
                27,
                1.12,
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
        for x in (-7.83, 8.84):
            _fixture(
                root,
                "Customs · tower flood",
                (x, -2.19, 38.16),
                (x * 0.35, 2.524, 72.94),
                n * 37500,
                "FFD39E",
                33,
                1.42,
            )
        for k in range(4):
            a = k * tau / 4 + 0.37
            d = V((cos(a), sin(a), 0))
            _fixture(
                root,
                "HSBC · copper dome grazed",
                p + d * 14.63 + Z * 5.13,
                p + d * 6.05 + Z * 15.26,
                n * 13500,
                "F7C68B",
                51,
                0.942,
            )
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
    district(root, shoulder, distant=False, bank="puxi")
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
