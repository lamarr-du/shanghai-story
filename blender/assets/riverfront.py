"""Layered pedestrian banks, estuarine lobes, and surfaced lamps."""

from math import sin, exp, cos
from random import Random

from mathutils import Vector as V
from blender.core.craft import Batch, X, Y, Z, lit
from blender.core.night import facade_spot
from blender.core.surfacing import masonry, surface
from .garden import coppice


def terrace(root, bank):
    """Quay depth changes by segment; streets do not meet the water directly."""
    west = bank == "puxi"
    length = 347 if west else 528
    sample = 7.8 if west else 9.14
    rng = Random(73 if west else 181)
    b = Batch(bank + " · urban terrace waterline", root)
    upper = masonry(
        bank + " · promenade worn stone",
        "777673",
        "686A67",
        "454645",
        size=(1.41, 0.83),
        joint=0.015,
        relief=0.013,
        vertical=False,
    )
    lower = masonry(
        bank + " · mudline", "4B5359", "4F595B", "373E42", size=(1.42, 0.61), joint=0.019, relief=0.014
    )
    granite = surface(bank + " · cut edges", "969183" if west else "858C8C", "stone", 0.76)
    road = surface(bank + " · damp side streets", "444445", "street", 0.676, scale=0.742)
    planted = surface(bank + " · river planting beds", "485244", "terrain", 0.815, scale=0.653)
    rail = surface(bank + " · railing bronze", "625946", "steel", 0.53, 0.534)
    glow = lit("F2BE81" if west else "F4DAB3", 2.71)
    blue = lit("95B8D2", 0.83)

    def edge(x):
        if west:
            historic = -25.117 + 0.000039 * x * x + 0.293 * sin(0.028 * x)
            out = (
                1.60
                + 1.21 * sin(x * 0.038)
                + 2.41 * exp(-(((x + 96) / 20) ** 2))
                + 2.11 * exp(-(((x - 110) / 29) ** 2))
            )
            return historic - out
        old = -16.35 + 0.33 * sin(x * 0.0295) + 0.005 * (x / 28.1) ** 2
        tail = (
            3.79
            + 2.32 * sin(0.021 * x)
            + 4.39 * exp(-(((x - 106) / 56) ** 2))
            + 3.4 * exp(-(((x + 152) / 74) ** 2))
        )
        return old - tail

    count = int(length * 2 / sample)
    points = [-length + i * sample for i in range(count + 1)]
    for i, (a, c) in enumerate(zip(points, points[1:])):
        f0, f1 = edge(a), edge(c)
        x = 0.5 * (a + c)
        y = 0.5 * (f0 + f1)
        rise = (0.42 + 0.24 * sin(x * 0.026)) if west else (1.28 + 0.31 * sin(x * 0.021))
        w0 = 2.1 + (i % 9) * 0.015 + (0.12 if west else 0.50)
        garden_d = 6.4 + 1.64 * sin(x * 0.032)
        b.prism(
            [(a, f0, -1.741), (c, f1, -1.741), (c, f1 + w0 + 1.1, -1.741), (a, f0 + w0 + 1.1, -1.741)],
            Z * (rise + 1.797),
            lower,
        )
        b.prism(
            [
                (a, f0 + 0.15, rise),
                (c, f1 + 0.15, rise),
                (c, f1 + w0 + 2.45, rise),
                (a, f0 + w0 + 2.45, rise),
            ],
            Z * 0.148,
            upper,
        )
        s0 = V((a, f0 + 0.19, rise + 0.182))
        s1 = V((c, f1 + 0.19, rise + 0.182))
        b.beam(s0, s1, 0.28, granite, 0.39)
        for k in range(1, 4):
            pt = s0.lerp(s1, k / 4)
            b.rod(pt, pt + Z * 0.837, 0.034, rail, n=5)
        b.rod(s0 + Z * 0.823, s1 + Z * 0.823, 0.038, rail, n=5)
        y0 = y + (9.1 if west else 10.4)
        if i % 7 not in (1, 5):
            d0 = garden_d * (0.96 if i % 5 else 0.63)
            pv = V((x, y0, rise + 0.081))
            b.box(pv, (sample * 0.81, d0, 0.315), granite)
            b.box(pv + Z * 0.208, (sample * 0.738, d0 - 0.53, 0.18), planted)
            if (i + (1 if west else 0)) % 4 != 0:
                xx = x + rng.uniform(-1.0, 1.0)
                coppice(
                    b,
                    (xx, y0 + 0.54, rise + 0.267),
                    3.4 + rng.random() * 2.6,
                    1.63 + rng.random() * 0.79,
                    7803 + i,
                    count=3,
                    dense=False,
                )
        # The vehicular break behind the pedestrian belt catches pools, not
        # a continuous graphic stroke all the way to the horizon.
        yroad = y0 + garden_d * 0.60 + (3.2 if west else 4.8)
        b.box((x, yroad, 0.074), (sample * 0.992, 5.42 if west else 7.86, 0.16), road)
        if i % 4 in (0, 2):
            p = V((x, y + 4.47, rise + 0.139))
            h = 3.32 if west else 4.55
            b.rod(p, p + Z * h, 0.044, rail, n=6)
            b.rod(p + Z * h, p + Z * h - Y * 0.70, 0.033, rail, n=6)
            top = p + Z * (h - 0.025) - Y * 0.77
            b.box(top, (0.223, 0.258, 0.186), rail)
            b.ball(top - Z * 0.10, (0.113, 0.132, 0.055), glow if i % 8 else blue, 8, 5)
            if i % 8 in (2, 4, 6) and abs(x) < 310:
                facade_spot(
                    root,
                    bank + " · broken footpath pool",
                    top + Z * 0.01,
                    top - Z * h,
                    290 if west else 343,
                    "E9BF88",
                    61,
                    0.126,
                )
        if i % 9 in (3, 4):
            # Steps drop to a recessed landing; no hidden water mesh
            # inside a square building, and no physically tall fence.
            for k in range(5):
                z = rise - 0.145 * k
                b.box((x, y - 0.04 - 0.344 * k, z), (sample * 0.73, 0.43, 0.201), upper)
            b.box((x, y - 1.93, rise - 0.71), (sample * 0.79, 1.17, 0.248), granite)
    return b.build()


def bend_background():
    """A meander in depth, beyond the passing craft, with irregular green headlands."""
    # Art-directed depth from the original camera, not a surveyed riverbank.
    b = Batch("Huangpu · river bend and distant headlands")
    muted = surface("Huangpu · distant humid silt", "263A43", "terrain", 0.85, scale=0.52)
    soil = surface("Huangpu · distant green headland", "253934", "terrain", 0.87, scale=0.44)
    cement = surface("Huangpu · distant harbor cap", "4D5155", "stone", 0.8)
    lamps = lit("D1A787", 0.481)
    for bank in (-1, 1):

        def x(y):
            u = (y - 611) / 361
            return (
                (-173 + 135 * u + 157 * sin(u * 1.58) ** 2)
                if bank == -1
                else (211 + 27 * sin(u * 2.2) + 175 * u * u + 0.21 * (y - 611))
            )

        for i in range(28):
            a = 611 + 17.75 * i
            c = a + 17.75
            xa, xc = x(a), x(c)
            if bank == -1:
                outer = min(xa, xc) - 214
            else:
                outer = max(xa, xc) + 183
            b.prism(
                [(xa, a, -0.61), (xc, c, -0.61), (outer, c, -0.61), (outer, a, -0.61)], Z * 2.21, muted
            )
            b.prism(
                [
                    (xa + bank * 3.12, a, 1.54),
                    (xc + bank * 3.12, c, 1.54),
                    (outer, c, 1.54),
                    (outer, a, 1.54),
                ],
                Z * 0.282,
                soil,
            )
            p = V((xa, a, 1.647))
            q = V((xc, c, 1.647))
            b.beam(p, q, 0.26, cement, 0.38)
            if i % 3 != 1:
                k = p.lerp(q, 0.49) + Z * 0.89 + X * (bank * 0.71)
                b.ball(k, (0.25, 0.325, 0.21), lamps, 8, 5)
                if i % 4 == 0:
                    for j in range(3):
                        pt = k + X * (bank * (5.1 + 4.1 * j)) + Y * (j * 2.39) - Z * 0.89
                        coppice(b, pt, 3.26 + 0.42 * j, 1.69 + 0.21 * j, 9551 + i + j, count=3)
    return b.build()


def base_podiums(root):
    """Architectural lit lower scale in front of the taller Pudong offices."""
    b = Batch("Pudong · glass lobby plinths and porous front volumes", root)
    stone = surface("Pudong · buff podium limestone", "9D8B73", "stone", 0.73)
    dark = surface("Pudong · charcoal base joints", "273341", "stone", 0.66)
    glass = lit("F6D4A6", 1.15)
    copper = lit("DFB585", 1.59)
    interior = lit("B4CBCF", 0.84)
    rng = Random(616)
    for i, (x, y, w, d, h, t) in enumerate(
        (
            (-299, 20, 27, 18, 13, 0),
            (-244, 16, 33, 19, 11, 1),
            (-183, 7, 41, 26, 12, 2),
            (-130, 15, 37, 27, 13, 1),
            (-72, 19, 32, 25, 12, 0),
            (-36, 13, 28, 18, 15, 2),
            (-1, 12, 28, 19, 9, 1),
            (57, 18, 38, 16, 11, 2),
            (115, 20, 42, 20, 9, 0),
            (162, 9, 22, 22, 14, 2),
            (207, 15, 43, 22, 12, 1),
            (261, 9, 34, 22, 14, 0),
        )
    ):
        # The ground floor has columns and a real recess, the upper sections
        # form individual simple podium silhouettes against their towers.
        if t != 2:
            b.box((x, y + 0.62, h * 0.57), (w, d, h * 0.76), dark)
            b.box((x, y + 0.12, h * 0.655), (w * 1.012, d * 0.983, h * 0.382), stone)
        else:
            b.lathe(
                (x, y, 0),
                [(w * 0.54, 1.2), (w * 0.54, 5.25), (w * 0.51, 8.32), (w * 0.43, h)],
                stone,
                36,
                cap=True,
            )
            b.path(
                [
                    (x + w * 0.534 * cos(j * 0.143), y + d * 0.68 * sin(j * 0.143), 5.28)
                    for j in range(45)
                ],
                0.124,
                copper,
                n=6,
            )
        ya = y - d * 0.51
        for j in range(9):
            at = x + w * ((j + 0.44) / 9 - 0.5)
            b.box(
                (at, ya, 2.83),
                (w * 0.081, 0.24, 2.61),
                [glass, copper, interior][(i + j // 3) % 3] if rng.random() < 0.81 else dark,
            )
            b.box((at + w * 0.051, ya - 0.41, 2.74), (0.285, 0.92, 5.08), stone)
            if i % 3:
                b.box(
                    (at, ya + 0.14, h * 0.53),
                    (w * 0.063, 0.082, 0.81),
                    [glass, copper, interior][(i + j) % 3] if j % 4 == 1 else dark,
                )
        b.box((x, ya + 0.072, 5.029), (w * 1.052, 1.92, 0.38), stone)
        if i % 3 == 1:
            facade_spot(
                root,
                "Pudong · facade colonnade",
                [x - 2.1, ya - 4.2, 1.8],
                [x, ya, 4.1],
                1180,
                "F5C998",
                64,
                0.26,
            )
    return b.build()


def harbour_landings(root, bank):
    """A handful of projecting landings sized to read in the aerial frame."""
    west = bank == "puxi"
    b = Batch(bank + " · aerial projecting docks", root)
    waterblock = masonry(
        bank + " · pier wet blocks",
        "536068",
        "4D5C63",
        "333B3E",
        size=(2.19, 0.54),
        joint=0.018,
        relief=0.021,
    )
    slab = masonry(
        bank + " · patterned plaza stone",
        "83807D",
        "666C6C",
        "535453",
        size=(1.03, 0.74),
        joint=0.018,
        relief=0.019,
        vertical=False,
    )
    lamp = lit("F8C58E" if west else "DFCFB6", 3.05)
    trim = surface(bank + " · brushed landing balustrade", "817568", "steel", 0.56, 0.24)
    earth = surface(bank + " · waterside lawn", "3D4E45", "terrain", 0.78)
    for i, (x, y, w, depth) in enumerate(
        ((-211, -22, 44, 24), (-80, -25, 33, 17), (78, -22, 42, 23), (201, -24, 37, 17))
        if west
        else ((-136, -18, 41, 17), (-26, -17, 35, 19), (123, -19, 47, 22), (249, -17, 35, 22))
    ):
        deck = 0.81 if west else 1.47

        def contour(offset=0, z=deck):
            return [
                V((x + u * (w + offset), y - v * (depth + offset), z))
                for u, v in (
                    (-0.59, -0.28),
                    (0.57, -0.28),
                    (0.54, 0.19),
                    (0.48, 0.66),
                    (0.19, 1),
                    (-0.23, 1.035),
                    (-0.49, 0.78),
                    (-0.57, 0.36),
                )
            ]

        pts = contour(0, -1.21)
        b.prism(pts, Z * (deck + 1.20), waterblock)
        b.prism(contour(0.45, deck), Z * 0.209, slab)
        top = contour(0.51, deck + 0.29)
        for j, (a, c) in enumerate(zip(top, top[1:] + top[:1])):
            if j < 2 or j == 7:
                continue
            b.beam(a, c, 0.252, trim, 0.462)
            for k in range(3):
                p = a.lerp(c, k / 3) + Z * 0.04
                dz = Z * (2.87 if k == 1 else 0.82)
                b.rod(p, p + dz, 0.051 if k == 1 else 0.066, trim, n=6)
                if k == 1:
                    b.ball(p + dz, (0.18, 0.25, 0.099), lamp, 9, 5)
                    if j in (2, 4):
                        facade_spot(
                            root,
                            bank + " · dock-head reflector",
                            p + dz,
                            p + V((0.21, 1.4, 0.17)),
                            427,
                            "F5C99B",
                            66,
                            0.162,
                        )
        for j in (-1, 0, 1):
            pp = (x + j * w * 0.244, y - depth * (0.73 + 0.09 * j), deck + 5.27)
            facade_spot(
                root,
                bank + " · shielded plaza pool",
                pp,
                (pp[0] + j * 2.13, pp[1] + 0.23, deck + 0.13),
                965 if west else 1160,
                "F6CE99" if west else "CAD5DB",
                73,
                0.32,
            )
            a = (x + j * w * 0.194, y - depth * 0.412 + 0.421 * j, deck + 0.227)
            b.box(a, (w * 0.151, depth * 0.484, 0.179), earth)
            coppice(
                b,
                (a[0], a[1], deck + 0.281),
                3.87 + 0.69 * (j + i) % 3,
                2.4,
                26481 + i * 37 + j,
                count=4,
            )
    return b.build()
