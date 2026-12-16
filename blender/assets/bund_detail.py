"""River-facing traditional Bund fittings. All dimensions are in scene metres.

Geometry for skyline details meets the same façade in the mirror, from the air,
and on the bicycle path. No screen-facing elements or photographic resources.
"""

from math import cos, sin, tau, pi
from random import Random
from blender.core.craft import Batch, V, X, Y, Z, frame, arc, lit, paint, schedule
from blender.core.surfacing import surface
from blender.core.night import facade_spot
from .garden import coppice, tree, foliage


def flag(b, p, length, height, phase, red, brass):
    p = V(p)
    b.rod(p - Z * (height * 3.62), p + Z * (0.14 * height), height * 0.028, brass, n=9)
    b.ball(p + Z * (0.12 * height), height * 0.064, brass, n=10)
    rows = []
    for nx in range(12):
        u = nx / 11
        row = []
        for ny in range(7):
            v = ny / 6
            x = length * u
            y = length * 0.16 * u * sin(u * 5.8 + v * 1.14 + phase)
            z = -height * (v + 0.16 * u + 0.052 * sin(u * 6 + phase))
            row.append(p + V((x, y, z)))
        rows.append(row)
    b.rings(rows, red, loop=False, soft=True)


def balustrade(b, p, half, stone, bronze, stride, arched=True):
    p = V(p)
    b.box(p + Z * 0.135, (2 * half, 0.367, 0.27), stone)
    b.box(p + Z * 1.204, (2 * half, 0.46, 0.17), stone)
    step = round(2 * half / stride)
    for j in range(step + 1):
        x = half * (2 * j / step - 1)
        if j % 7 == 0 or j == step:
            b.box(p + V((x, 0, 0.666)), (0.49, 0.48, 0.94), stone)
        elif arched:
            b.lathe(
                p + V((x, 0, 0.25)),
                [
                    (0.125, 0),
                    (0.105, 0.14),
                    (0.071, 0.36),
                    (0.115, 0.51),
                    (0.137, 0.68),
                    (0.086, 0.86),
                ],
                stone,
                n=8,
                cap=True,
            )
        else:
            b.rod(p + V((x, 0, 0.2)), p + V((x, 0, 1.13)), 0.068, bronze, n=7)


def customs_crown(b, trim, wall, dark, copper, bronze, red, *, optical=1):
    """Stepped sandstone drum, eight lantern pilasters, dome and finial."""
    start = len(b.p)
    p = V((0, 8, 0))
    for z, w, h in (
        (74.24, 12.84, 0.25),
        (74.55, 12.07, 0.23),
        (74.98, 11.21, 0.32),
        (75.38, 10.63, 0.51),
    ):
        b.box(p + Z * z, (w, w, h), trim if z < 75.1 else wall)
    for k in range(4):
        a = k * pi / 2
        r = frame(a)
        centre = p + r @ V((0, -5.13, 75.3))
        for j in range(4):
            x = (j - 1.5) * 2.27
            b.box(centre + r @ V((x, 0, 0.46)), (0.45, 0.55, 1.11), trim, r)
            b.box(centre + r @ V((x, 0, 1.04)), (0.57, 0.62, 0.16), trim, r)
            if j < 3:
                for l in range(1, 6):
                    xx = x + 0.36 + l * 0.265
                    b.lathe(
                        centre + r @ V((xx, 0, 0.08)),
                        [
                            (0.089, 0),
                            (0.083, 0.22),
                            (0.12, 0.46),
                            (0.082, 0.69),
                            (0.101, 0.88),
                        ],
                        trim,
                        n=8,
                    )
        b.box(centre + Z * 1.153, (10.49, 0.58, 0.23), trim, r)
    b.lathe(
        p,
        [
            (4.61, 75.42),
            (4.51, 76.7),
            (4.15, 77.71),
            (3.91, 78.25),
            (3.81, 80.64),
            (4.11, 80.9),
            (4.11, 81.11),
            (3.79, 81.35),
        ],
        wall,
        n=16,
        cap=True,
    )
    for j in range(8):
        a = tau * j / 8
        d = V((cos(a), sin(a), 0))
        side = Z.cross(d)
        base = p + d * 3.79 + Z * 78.21
        b.box(base + Z * 1.18, (0.22, 1.09, 2.36), dark, frame(a))
        b.path(arc(base + Z * 1.63, side * 0.56, Z * 0.59, 0, pi, 13), 0.106, trim, n=6)
        for side_sign in (-1, 1):
            q = base + d * 0.102 + side * side_sign * 0.61
            b.rod(q, q + Z * 2.52, 0.137, trim, n=8)
            b.box(q + Z * 0.082, (0.289, 0.287, 0.185), trim)
        b.box(base + d * 0.13 + Z * 1.21, (0.15, 1.02, 0.099), bronze, frame(a))
    roof = [(3.72 * cos(j * pi / 34), 81.27 + 3.61 * sin(j * pi / 34)) for j in range(18)]
    lantern_stone = surface(
        "Customs · pale roof pavilion and ribs", "C8AD89", "stone", 0.672, scale=0.84
    )
    b.lathe(p, roof, lantern_stone, n=40, cap=True)
    for j in range(16):
        a = tau * j / 16
        b.path(
            [p + V(((r + 0.042) * cos(a), (r + 0.042) * sin(a), z)) for r, z in roof],
            0.072,
            trim,
            n=5,
        )
    b.lathe(
        p,
        [(0.43, 84.8), (0.54, 85.24), (0.22, 85.78), (0.3, 86.05)],
        trim,
        n=16,
        cap=True,
    )
    top = 89.22
    mast = surface("Customs · pole brass and ivory hardware", "B8A892", "steel", 0.58, 0.36)
    wire = paint("7E6959", 0.51, 0.53)
    b.rod(p + Z * 85.93, p + Z * (top + 0.08), 0.068, mast, 0.045, n=10)
    b.ball(p + Z * (top + 0.15), 0.106, trim, n=12)
    b.rod(p + V((0.181, 0, 86.04)), p + V((0.11, 0, top - 0.138)), 0.014, wire, n=6)
    flag(b, p + Z * top, 3.07, 0.856, 1.81, red, mast)
    if optical != 1:
        # A forced-perspective lantern above the real clock band in the
        # convex reflection only: works by geometry, not in post. Baseline
        # camera, building footprint and dial height remain untouched.
        for i in range(start, len(b.p)):
            v = V(b.p[i])
            if v.z > 74.98:
                v.z = 74.98 + (v.z - 74.98) * optical
            b.p[i] = v


def quay_life(root, stone, dark, metal, night, *, near=False):
    rng = Random(49509)
    b = Batch("Bund · plane groves, promenade visitors and glazing thresholds", root)
    clothes = tuple(
        surface("Visitor · " + c, c, "silk", rough=0.71)
        for c in (
            "24272C",
            "343634",
            "313943",
            "786A53",
            "4F3033",
            "A9A394",
            "273934",
            "585965",
            "85847D",
            "BBB1A0",
            "9B7865",
            "806A56",
            "9C9890",
            "62525B",
            "92A6A9",
            "A79678",
            "765047",
        )
    )
    shoes = paint("201E21", 0.74)
    skin = tuple(paint(c, 0.64) for c in ("977860", "6B5045", "BC9573", "8D6354"))
    metal_off = paint("343A3F", 0.49, 0.57)
    canopies = ("192B23", "24322A", "344437", "535444", "6C6350")
    light = lit("FFE1B0", 4.0 * night)
    cage = surface("Embankment · patinated lamp fixture", "3A3634", "steel", 0.49, 0.53)
    platform = surface("Bund · terraced promenade chiseled flags", "82736A", "stone", 0.735, scale=0.75)
    deckstone = surface("Bund · upper granite ledge", "756B62", "stone", 0.664, scale=0.84)
    panel = surface("Bund · little street kiosk framing", "4A4A47", "paint", 0.562)
    green = surface("Bund · embankment planter earth", "383029", "mud", 0.84)
    if near:
        for k in range(-11, 15):
            xx = k * 12.31 + 1.08
            yy = -25.117 + 0.000039 * xx * xx + 0.293 * sin(xx * 0.028)
            b.box((xx, yy + 2.88, 0.249), (12.52, 4.3, 0.184), platform)
            b.box((xx, yy + 0.806, 0.338), (12.48, 0.227, 0.172), deckstone)
            b.box((xx, yy + 4.638, 0.462), (12.48, 0.42, 0.241), deckstone)
            for j in range(6):
                for row in range(3):
                    u = xx + (j - 2.5) * 2.036 + (row % 2) * 0.186
                    shade = deckstone if (k + j * 3 + row) % 7 in (2, 5) else platform
                    b.box((u, yy + 2.373 + row * 0.631, 0.36), (2.021, 0.613, 0.05), shade)
            if k in (2, 3, 4, 6, 7, 8, 9):
                b.box((xx, yy + 5.991, 0.298), (10.83, 1.38, 0.554), stone)
                b.box((xx, yy + 5.991, 0.600), (10.52, 1.21, 0.107), green)
                coppice(
                    b,
                    (xx + 0.63, yy + 5.97, 0.658),
                    2.28,
                    1.1,
                    seed=k + 335,
                    count=4,
                    dense=True,
                    palette=canopies,
                )
            if k in (-4, 5, 10):
                b.box((xx, yy + 5.759, 1.43), (2.1, 1.1, 2.59), panel)
                b.box((xx, yy + 5.177, 1.49), (1.73, 0.114, 1.64), lit("B9D7E0", 1.27 * night))
                b.box((xx, yy + 5.081, 2.452), (2.13, 0.245, 0.53), stone)
                b.box((xx, yy + 4.915, 2.573), (1.348, 0.14, 0.139), panel)
                for dx in (-0.68, 0.008, 0.68):
                    b.box((xx + dx, yy + 5.093, 1.507), (0.055, 0.094, 1.502), panel)
        for j, (xx, c, power) in enumerate(
            (
                (108, "FFE0B7", 3110),
                (90, "E4CE9F", 2480),
                (71, "EFCCA0", 1580),
                (55, "FFF1CA", 1954),
                (39, "FBC487", 2112),
                (12, "FFCBA2", 871),
                (-34, "D9E6EB", 1100),
                (-70, "F4D4A0", 1240),
            )
        ):
            yy = -25.117 + 0.000039 * xx * xx + 0.293 * sin(xx * 0.028)
            facade_spot(
                root,
                "Bund · visitors under alternating warm tree and stone washes",
                (xx - 1.08, yy - 0.25, 2.29),
                (xx + 0.73, yy + 3.72, 1.41),
                power,
                c,
                78,
                0.72,
            )
            if j in (0, 1, 3, 4, 6):
                facade_spot(
                    root,
                    "Bund · real volume of leaves from beneath",
                    (xx - 0.94, yy + 1.24, 4.59),
                    (xx + 0.86, yy + 5.19, 7.84),
                    power * 0.81,
                    c,
                    76,
                    0.33,
                )
    if near:
        # Broken rhythm of actual quay lights: independently exposed installed
        # luminaires produce small sources on water and warm pools on quay.
        for j, (xx, jitter) in enumerate(
            (
                (-84.0, 0.48),
                (-58.0, -0.71),
                (-36.0, 0.34),
                (-17.0, -0.26),
                (9.6, 0.56),
                (29.6, -0.41),
                (51.7, 0.68),
                (73.0, -0.18),
                (86.4, 0.22),
                (110.0, 0.37),
                (134.1, -0.54),
            )
        ):
            yy = -25.117 + 0.000039 * xx * xx + 0.293 * sin(xx * 0.028)
            h = 0.94 + 0.15 * cos(j * 1.64)
            mist = ("FFCB8D", "F6DAAF", "FFE6BC", "F1D1B4")[j % 4]
            active = lit(mist, (11.0 + 6.2 * (0.5 + 0.5 * sin(j * 2.19))) * night)
            b.box((xx, yy - 0.13, h), (0.472, 0.284, 0.19), cage)
            b.box((xx + jitter * 0.036, yy - 0.283, h - 0.007), (0.221, 0.025, 0.089), active)
            facade_spot(
                root,
                "Bund · quay lip cast",
                (xx, yy - 0.498, h),
                (xx + jitter * 2.29, yy - 4.62, -0.512),
                228 + 72 * (j % 4),
                mist,
                53,
                0.11,
            )
        for j, xx in enumerate((-113, -83, -56, -24, 4, 39, 63, 109, 135)):
            yy = -25.117 + 0.000039 * xx * xx + 0.293 * sin(xx * 0.028)
            # A powder-coated raised pier sustains each sodium LED cluster.
            # Individual warm source sizes generate discrete highlight streaks.
            pp = (xx, yy + 0.81, 2.87 + 0.22 * sin(j * 2.64))
            zz = pp[2]
            shade = ("FFE3B5", "FFCA89", "FCE1AC", "F4CCAA")[j % 4]
            b.lathe(
                (xx, yy + 0.81, 0.58),
                [(0.291, 0), (0.184, 0.16), (0.115, 0.20), (0.102, zz - 0.76)],
                cage,
                n=8,
            )
            b.box((xx, yy + 0.8, zz), (0.55, 0.48, 0.27), cage)
            b.box((xx, yy + 0.538, zz - 0.029), (0.351, 0.019, 0.077), lit(shade, 32.0 * night))
            b.ball((xx + 0.034, yy + 0.56, zz + 0.1), 0.107, lit(shade, 17.0 * night), n=12)
            lamp = facade_spot(
                root,
                "Bund · direct light on the water",
                (xx, yy + 0.39, zz),
                (xx + (0.81 if j % 2 else -2.84), yy - 7.3, -1.08),
                2320 + 317 * (j % 3),
                shade,
                54,
                0.36,
            )
            lamp.data.specular_factor = 0.83
        for j, xx in enumerate((28, 43, 62, 80, 109, 135, -79, -48, -23, 8)):
            yy = -25.117 + 0.000039 * xx * xx + 0.293 * sin(xx * 0.028) + 3.99
            tint = ("FFD296", "FFE1A9", "FFF0C7")[j % 3]
            pole = (xx, yy, 3.76 + 0.29 * sin(j))
            b.rod((xx, yy, 0.21), (xx, yy, pole[2]), 0.064, cage, n=8)
            b.ball(pole, 0.133, lit(tint, 9.7 * night), n=10)
            facade_spot(
                root,
                "Bund · people and stone",
                pole,
                (xx + 1.94, yy - 2.74, 0.21),
                356 + 176 * (j % 3),
                tint,
                99,
                0.189,
            )
            if j in (0, 1, 3, 4, 6):
                facade_spot(
                    root,
                    "Bund · translucent plane leaves",
                    (xx - 0.93, yy + 0.82, 3.76),
                    (xx + 0.86, yy + 2.87, 7.86),
                    1422 + 201 * (j % 3),
                    tint,
                    89,
                    0.28,
                )
    for i, x in enumerate(
        (
            -124,
            -112,
            -102,
            -92,
            -81,
            -59,
            -50,
            26,
            34,
            39,
            44,
            48,
            53,
            59,
            66,
            73,
            81,
            87,
            96,
            111,
            126,
            138,
            155,
            165,
            182,
        )
    ):
        if x in (-50, 87) or (not near and x in (26, 39, 48, 59)):
            continue
        y = -18.8 + rng.uniform(-1.55, 2.23)
        h = rng.uniform(8.6, 12.6)
        grove = near and 26 <= x <= 118
        if grove:
            h *= 1.29 + 0.24 * sin(x * 0.13) ** 2
        # No flat canopy discs: seven separately branched groups occupy the crown.
        r = rng.uniform(4.25, 5.53) * (1.16 + 0.21 * sin(x * 0.28) ** 2 if grove else 1.0)
        if near and x in (-92, -81, 26, 34, 39, 44, 48, 53, 59, 66, 73, 81, 96, 111):
            tree(
                (x, y, 0.28),
                height=h,
                crown=r,
                seed=54019 + i,
                parent=root,
                near=False,
                wind=True,
                colors=canopies,
            )
            for k in range(3):
                a = (k + 0.28 * i) * 2.39996
                foliage(
                    b,
                    rng,
                    (
                        x + r * 0.49 * cos(a),
                        y + r * 0.49 * sin(a),
                        h * (0.68 + 0.04 * k),
                    ),
                    (r * 0.83, r * 0.67, r * 0.43),
                    58,
                    canopies,
                    scale=0.34,
                )
        else:
            coppice(
                b,
                (x, y, 0.28),
                h,
                r,
                seed=54019 + i,
                count=5,
                leaves=False,
                dense=True,
                palette=canopies,
            )
        if i % 3 == 1:
            b.rod((x - 2.0, -21.05, 0.24), (x - 2.0, -21.05, 4.65), 0.071, metal_off, n=7)
            b.ball((x - 2.0, -21.05, 4.68), 0.155, light, n=12)
    # Staggered leafy foregrove at the western terrace. Retain openings into
    # the Customs portico: overhanging branches end at the platform edge.
    if near:
        for i, (x, h, radius) in enumerate(
            ((23.7, 13.29, 5.77), (32.6, 13.64, 5.16), (47.3, 10.75, 5.49))
        ):
            y = -20.176 + i * 0.62
            tree(
                (x, y, 0.38),
                height=h,
                crown=radius,
                seed=90209 + i,
                parent=root,
                near=False,
                wind=True,
                colors=canopies,
            )
            facade_spot(
                root,
                "Bund · shaded lower branches over the terrace",
                (x + 1.85, y - 2.94, 1.48),
                (x - 2.04, y + 0.65, 7.87),
                1450 - 210 * i,
                ("F8CA9A", "FFE6AB", "DAC7AA")[i],
                65,
                0.89,
            )
    positions = []
    if near:
        # A continuous stone overlook, planted intermittent pockets behind
        # it, and two routes at different depths rather than dots attached
        # to the railing. New steps are on the land side of the embankment.
        opens = ((-100, -75), (-66, -35), (-26, -8), (3, 24), (31, 56), (61, 88), (97, 118))
        bench = surface("Waterfront · oak seats and copings", "7A6753", "wood", 0.66)
        nosing = surface("Waterfront · softer top face in pool light", "927C69", "stone", 0.78)
        glass = lit("C9A882", 0.38 * night)
        for row, (a, d) in enumerate(opens):
            num = int((d - a) / 1.62)
            for q in range(num):
                x = a + (d - a) * (q + 0.5) / num
                y = -25.117 + 0.000039 * x * x + 0.293 * sin(x * 0.028)
                b.box((x, y + 2.05, 0.498), ((d - a) / num - 0.013, 2.38, 0.31), platform)
                b.box(
                    (x, y + 0.87, 0.67),
                    ((d - a) / num - 0.017, 0.125, 0.10),
                    nosing if q % 4 != 1 else deckstone,
                )
                b.box((x, y + 3.223, 0.70), ((d - a) / num - 0.022, 0.117, 0.09), stone)
                if q % 4 == 1:
                    b.box((x, y + 3.32, 0.842), (1.17, 0.49, 0.115), bench)
                    for dx in (-0.41, 0.41):
                        b.box((x + dx, y + 3.31, 0.714), (0.088, 0.408, 0.134), cage)
                for k in range(2):
                    sx = x + (-0.42 + 1.17 * k if q % 3 else -0.36 + 0.91 * k)
                    if q % 4 == 0 and k == 0:
                        continue
                    lane = 1.35 + k * 0.923 + 0.23 * sin(x * 0.31 + k)
                    positions.append((sx, y + lane, 0.674, 5 + (q + row + k) % 3))
            for side in (-1, 1):
                x = a + 1.08 if side < 0 else d - 1.15
                y = -25.117 + 0.000039 * x * x + 0.293 * sin(x * 0.028)
                for k in range(4):
                    b.box(
                        (x, y + 3.31 + k * 0.288, 0.515 - 0.054 * k),
                        (1.896, 0.286, 0.31 - 0.042 * k),
                        deckstone,
                    )
                for xside in (-0.81, 0.81):
                    b.rod((x + xside, y + 3.3, 0.621), (x + xside, y + 3.3, 1.391), 0.046, cage, n=8)
                    b.rod((x + xside, y + 3.3, 1.391), (x + xside, y + 4.46, 1.184), 0.039, metal, n=7)
            for k in range(2 if row % 3 else 3):
                x = a + (d - a) * (k + 0.45) / (2 if row % 3 else 3)
                y = -25.117 + 0.000039 * x * x + 0.293 * sin(x * 0.028)
                t = ("FBDCBB", "DDD2B9", "F7CD9D", "D6DBD1")[(row + k) % 4]
                # The lamp is masked from the river by its metal hood. It is
                # physically above the facing-pavement interaction, not a lens overlay.
                b.rod((x, y + 0.52, 0.38), (x, y + 0.52, 3.07), 0.055, cage, n=8)
                b.box((x, y + 0.73, 3.066), (0.337, 0.411, 0.219), cage)
                b.box((x, y + 0.81, 2.947), (0.223, 0.218, 0.038), glass)
                l = facade_spot(
                    root,
                    "Bund · warm oblique lighting for people near the steps",
                    (x, y + 0.83, 2.951),
                    (x + 0.62, y + 2.28, 1.57),
                    635 + 96 * ((row + k) % 3),
                    t,
                    74,
                    0.51,
                )
                l.data.specular_factor = 0.16
    if near:
        # Distinguish readable gatherings from small background passers.
        # The highest waist-height platform is set behind the original stone
        # coping, with its side and risers themselves catching the low lamps.
        clusters = (
            (-102, 1, 7),
            (-63, 2, 9),
            (-31, 1, 9),
            (-12, 0, 7),
            (15, 1, 11),
            (38, 2, 10),
            (61, 1, 9),
            (85, 2, 10),
            (111, 0, 9),
            (126, 1, 6),
            (151, 0, 5),
        )
        for j, (xx, kind, count) in enumerate(clusters):
            tilt = sin(j * 1.65)
            yy = -25.117 + 0.000039 * xx * xx + 0.293 * sin(xx * 0.028)
            w = 7.21 if kind == 1 else 6.33
            b.box((xx, yy + 2.887, 0.425), (w, 4.47, 0.352), platform)
            b.box((xx, yy + 0.546, 0.554), (w + 0.06, 0.354, 0.214), deckstone)
            b.box((xx, yy + 0.372, 0.369), (w + 0.16, 0.47, 0.145), stone)
            if kind == 2:
                b.box((xx - 1.878, yy + 4.081, 0.845), (1.75, 0.574, 0.261), paint("646057", 0.719))
                for dx in (-0.685, 0.685):
                    b.rod(
                        (xx - 1.878 + dx, yy + 4.081, 0.561),
                        (xx - 1.878 + dx, yy + 4.081, 0.819),
                        0.046,
                        cage,
                        n=7,
                    )
            for k in range(count):
                a = (k + 0.42 * j) * 2.39996
                x = xx + cos(a) * (rng.uniform(0.37, w * 0.45))
                y = yy + 2.78 + sin(a) * rng.uniform(0.51, 1.42)
                positions.append((x, y, 0.601, (j + kind) % 4))
            for index, (x, dy, level, tint) in enumerate(
                (
                    (xx - 0.83, -0.62, 2.947, ("FFD099", "E7DFD1", "D2E7DE")[kind]),
                    (xx + 0.987, 1.29, 4.114, ("FDE1B0", "EDD1B2", "FFE4BE")[(j + kind) % 3]),
                )
            ):
                # Near-source cross key puts a layer of clothing and people
                # IN the pool rather than merely outlining black silhouettes.
                l = facade_spot(
                    root,
                    "Bund · local visitor cut light",
                    (x, yy + dy, level),
                    (xx + tilt * 0.52, yy + 2.73, 1.26),
                    650 + 195 * ((j + index) % 3),
                    tint,
                    76 if index else 56,
                    0.55,
                )
                l.data.specular_factor = 0.29
    # A varied discontinuous stream of groups, plus people leaning at the rail.
    for i in range(118 if near else 62):
        a = rng.choice((-111, -64, -40, -19, -8, 13, 32, 50, 62, 98, 124, 157))
        x = a + rng.gauss(0, 4.8)
        yy = -25.11 + 0.000039 * x * x + 0.293 * sin(x * 0.028)
        y = yy + rng.uniform(1.19, 4.33 if near else 6.8)
        z = 0.553 if y < yy + 1.55 else 0.384 if near else 0.19
        positions.append((x, y, z, 4))
    for i, (x, y, z, group) in enumerate(positions):
        h = rng.uniform(1.41, 1.91) if group == 4 else rng.uniform(1.58, 1.96)
        p = V((x, y, z))
        ang = rng.uniform(-pi, pi)
        R = frame(ang)
        along = R @ Y
        across = R @ X
        if group >= 5 and i % 4 != 1 or (group in (0, 2) and i % 4 in (0, 1, 3)):
            coat = clothes[9 + ((i * 3 + group * 2) % (len(clothes) - 9))]
        else:
            coat = rng.choice(clothes[4:] if near and i % 7 in (1, 2, 3) else clothes[:9])
        leg = rng.choice(clothes[:5])
        tone = rng.choice(skin)
        stride = rng.uniform(-0.23, 0.29)
        for sign in (-1, 1):
            sole = p + across * (sign * 0.107) + along * (sign * stride)
            knee = p + across * (sign * 0.11) + along * (sign * stride * 0.51) + Z * (h * 0.292)
            hip = p + across * (sign * 0.087) + Z * (h * 0.522)
            b.path([sole + Z * 0.068, knee, hip], h * 0.043, leg, n=6)
            b.box(
                sole + along * 0.043 + Z * 0.039,
                (h * 0.069, h * 0.126, 0.065),
                shoes,
                R,
            )
        head = p + Z * (h * 0.917)
        chest = p + Z * (h * 0.742)
        b.rings(
            [
                [
                    p
                    + Z * (h * z)
                    + across * (w * h * cos(tau * j / 10))
                    + along * (d * h * sin(tau * j / 10))
                    for j in range(10)
                ]
                for z, w, d in (
                    (0.49, 0.095, 0.052),
                    (0.595, 0.109, 0.056),
                    (0.768, 0.139, 0.076),
                    (0.817, 0.083, 0.047),
                )
            ],
            coat,
            cap=True,
            soft=True,
        )
        for sign in (-1, 1):
            reach = 1 if i % 11 == 0 and sign < 0 else 0
            arm = chest + across * sign * (h * 0.156)
            elbow = arm + Z * (-h * 0.151 + reach * 0.102) + along * (sign * stride * 0.23 + 0.1 * reach)
            hand = elbow - Z * (h * 0.137 - reach * 0.274) + along * (0.061 + 0.118 * reach)
            if group >= 5 and i % 11 == 0 and sign == 1:
                b.rod(arm, elbow, h * 0.044, coat, n=7)
                fore = Batch("Bund · a visitor moves by the rail", root)
                fore.rod((0, 0, 0), hand - elbow, h * 0.044, coat, n=7)
                fore.ball(hand - elbow, h * 0.033, tone, n=8)
                ob = fore.build()
                ob.location = elbow
                f = 15 + i % 37
                schedule(
                    ob,
                    "rotation_euler",
                    [
                        (1, (0, 0, 0)),
                        (f, (0, 0, 0)),
                        (f + 13, (0.195, 0.165, -0.15)),
                        (f + 29, (0.02, 0.057, 0.03)),
                        (90, (0, 0, 0)),
                    ],
                )
            else:
                b.path([arm, elbow, hand], h * 0.044, coat, n=6)
                b.ball(hand, h * 0.033, tone, n=7)
        b.ball(head, (h * 0.055, h * 0.051, h * 0.071), tone, n=10, lat=6)
        b.ball(
            head + Z * (h * 0.037),
            (h * 0.053, h * 0.048, h * 0.041),
            shoes,
            n=10,
            lat=5,
        )
    b.build()


def storefront(b, at, width, height, limestone, mullion, *, night, seed):
    """Recessed ground-floor retail/foyer fittings: real glass and room beyond."""
    from blender.core.surfacing import Surface
    from bpy import data

    p = V(at)
    materialname = "Bund · safety glazing in shadow"
    glazing = data.materials.get(materialname)
    if glazing is None:
        glazing = surface(materialname, "9CABA9", "steel", 0.241)
        prop = Surface(glazing).bs.inputs
        prop["Metallic"].default_value = 0.036
        prop["Transmission Weight"].default_value = 0.91
        prop["IOR"].default_value = 1.187
    # Entry furnishing is 30–45 cm beyond the glazing, separating depth cues.
    b.box(
        p + V((0, -0.093, height * 0.459)),
        (width * 0.79, 0.022, height * 0.901),
        glazing,
    )
    light = lit("FFDDAD", 1.695 * night if seed % 4 else 0.37 * night)
    dark = paint("46352C", 0.54)
    for k in range(4):
        u = (k / 3 - 0.50) * width * 0.85
        b.box(p + V((u, -0.125, height * 0.461)), (0.081, 0.125, height * 0.922), mullion)
        if k < 3:
            centre = (k / 3 - 1 / 3) * width * 0.85
            b.box(
                p + V((centre, -0.076, height * 0.941)),
                (width * 0.24, 0.27, 0.115),
                light,
            )
            b.box(
                p + V((centre, 0.11, height * 0.295 + (0.104 if k == 1 else 0))),
                (width * 0.22, 0.418, height * 0.22),
                dark,
            )
            b.box(p + V((centre + 0.038, 0.27, height * 0.424)), (0.40, 0.10, 0.57), light)
    for z in (0.074, height * 0.718, height * 0.911):
        b.box(p + V((0, -0.127, z)), (width * 0.913, 0.132, 0.12), mullion)
    b.box(p + V((0, -0.220, height * 0.973)), (width * 0.936, 0.394, 0.136), limestone)
