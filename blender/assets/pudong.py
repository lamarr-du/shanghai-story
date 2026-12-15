"""Commercial district and stone piers framing the four Lujiazui landmarks."""

from math import pi, sin
from random import Random
from mathutils import Vector as V
from blender.core.craft import Batch, frame, lit, X, Z
from blender.core.surfacing import surface
from .curtain import glass
from .garden import coppice


def city(root):
    """Lower courts at the shore; roofs diminish into blue atmosphere."""
    rng = Random(415)
    wall = glass("Pudong · stone elevation in blue dusk", "51687B", "8296A4", 0.395, 0.694)
    near = surface("Pudong · sprayed granite", "687C85", "stone", 0.81, scale=0.562)
    district(
        root,
        [
            (
                x * 32 + rng.uniform(-8.11, 8.0),
                79 + row * 56 + rng.uniform(-4, 4),
                rng.uniform(15, 34),
                rng.uniform(14, 36),
                rng.uniform(21, 85) * (1 - 0.158 * row),
            )
            for row in range(3)
            for x in range(-20, 20)
            if row or abs(x) > 10
        ],
        distant=True,
    )
    warm = lit("DFC28B", 1.63)
    cold = lit("ABCEDF", 0.92)
    shore = Batch("Lujiazui · piazza and uneven river edge", root)
    for j in range(-20, 20):
        x = j * 28.1
        y = -16.35 + 0.33 * sin(j * 0.827) + 0.005 * j**2
        height = rng.uniform(1.6, 2.7)
        shore.box((x, y + 6.88, 0.5 * height - 1), (28.12, 13.61, height + 1.1), near)
        shore.box((x, y + 1.123, height - 0.261), (28.075, 2.364, 0.486), wall)
        shore.box((x, y + 0.318, height - 0.584), (28.102, 0.402, 0.418), wall)
        for k in range(7):
            a = x + (k - 3) * 4.12
            shore.rod((a, y + 0.587, height - 0.226), (a, y + 0.587, height + 0.789), 0.082, wall, n=5)
            shore.rod(
                (a - 2.07, y + 0.588, height + 0.760),
                (a + 2.07, y + 0.588, height + 0.760),
                0.044,
                wall,
                n=5,
            )
            if k in (1, 4, 6):
                shore.box(
                    (a, y + 0.31, height - 0.29), (2.09, 0.095, 0.134), warm if j % 6 < 4 else cold
                )
        if j % 4 not in (0, 1):
            for k in range(2):
                at = (x - 6 + 13 * k, y + 5.83, height - 0.474)
                coppice(shore, at, 4.83 + rng.random(), 2.1 + rng.random(), 6200 + j * 2 + k, count=4)
        if j % 3 == 0:
            shore.box((x, y + 15.124, height + 1.76), (23.81, 9.19, 3.523), wall)
            for k in range(10):
                shore.box(
                    (x - 10.0 + k * 2.22, y + 10.45, height + 1.121),
                    (1.71, 0.095, 2.086),
                    cold if (k % 4 == 0) else wall,
                )
    park = surface("Pudong · patterned gardens", "3E5048", "terrain", 0.833, scale=0.68)
    asphalt = surface("Pudong · dry apron and road", "47545D", "street", 0.69, scale=0.75)
    ledge = surface("Pudong · worn path of limestone", "777D79", "stone", 0.81, scale=0.711)
    for i in range(-24, 25):
        x = i * 22.9
        y = 13.59 + 3.369 * sin(i * 0.43)
        shore.box((x, y, 0.115), (22.56, 7.62, 0.244), asphalt)
        shore.box((x, y + 0.116, 0.238), (22.43, 1.93, 0.194), ledge)
        if i % 7 not in (0, 4):
            shore.box((x + 3.82, y + 5.836, 0.31), (15.23, 7.29, 0.646), park)
            for k in range(2):
                coppice(
                    shore,
                    (x + 9.381 - k * 5.42, y + 5.31, 0.65),
                    3.7 + 0.71 * k,
                    1.62,
                    4750 + i * 2 + k,
                    count=4,
                )
        for k in range(3):
            if (i + k) % 4 == 2:
                shore.box(
                    (x + 6.21 - k * 6.72, y - 1.238, 0.231),
                    (2.128, 0.211, 0.068),
                    warm if i % 3 else cold,
                )
    shore.box((0, 148, -1.109), (1189, 300, 2.23), asphalt)
    shore.build()


def district(root, towers, distant=False):
    """Separate window palettes and three facade grammars, with finite occupied suites."""
    rng = Random(39491 if distant else 3948)
    b = Batch("Lujiazui · soft office strips below broader reflections", root)
    tones = [
        glass("District · reflective substrate " + h, h, g, v, p)
        for h, g, v, p in [
            ("42566E", "7D8FA0", 0.43, 0.39),
            ("3D5465", "7791A3", 0.355, 0.31),
            ("3D4F5E", "68878F", 0.351, 0.4),
            ("4D4A46", "8C8974", 0.388, 0.39),
            ("45586D", "728999", 0.427, 0.354),
            ("566370", "8597A3", 0.441, 0.457),
        ]
    ]
    dark = glass("District · darker shelter trim", "374951", "758693", 0.351, 0.467)
    frame_mat = glass("District · oxidized vertical framing", "63727A", "97A2AF", 0.438, 0.444)
    stripes = [
        lit(h, v) for h, v in (("B0C8D8", 0.42), ("DFC6A4", 0.394), ("8FAABB", 0.312), ("ABADB0", 0.29))
    ]
    inner = [
        lit(h, v * (0.67 if distant else 1))
        for h, v in (
            ("CBC0A9", 0.489),
            ("ABC6D7", 0.451),
            ("9BB9CF", 0.372),
            ("D0B090", 0.47),
            ("879CA9", 0.313),
            ("B5B2A7", 0.305),
        )
    ]
    for i, (x, y, w, d, h) in enumerate(towers):
        style = (i * 3 + (x > 18) * 2) % 5
        tone = tones[(i + 2) % len(tones)] if not distant else tones[(i + 4) % len(tones)]
        w2, d2 = w * (0.947 + 0.011 * (i % 5)), d * (0.951 + 0.013 * (i % 4))
        t = h * (1 - 0.193 * (i % 4 == 1))
        podium = min(13.9, t * 0.25)
        p = V((x, y, 0))
        b.box(p + Z * podium * 0.27, (w * 1.119, d * 1.121, podium * 0.54), dark)
        b.box(p + Z * t * 0.5, (w2, d2, t), tone)
        if t < h:
            b.box(p + Z * (t + h) * 0.5, (w2 * 0.821, d2 * 0.862, h - t), tone)
        b.box(p + Z * (h + 0.226), (w2 * 0.943, d2 * 0.912, 0.489), dark)
        for k in range(3 if not distant else 1):
            x0 = -w2 * 0.28 + k * w2 * 0.21
            b.box(p + V((x0, 0.02, h + rng.uniform(0.8, 1.6))), (w2 * 0.151, d2 * 0.336, 2.86), dark)
        for side in (0, 1, 2, 3):
            R = frame(side * pi / 2)
            width, depth = (w2, d2) if side % 2 == 0 else (d2, w2)
            if style == 2 and side % 2 == 1:
                width *= 0.994

            def band(x0, z, w0, h0, m, lev=0.048):
                a = p + R @ V((x0, -0.5 * depth - lev, z))
                v = R @ X * w0
                u = Z * h0
                b.poly([a, a + v, a + v + u, a + u], m)

            count = int(t / (2.23 if not distant else 1.94))
            ht = t / count
            for j in range(count):
                z = (j + 0.46) * ht
                if j % 2 == 0:
                    band(-width * 0.5, z - ht * 0.396, width, 0.158, dark)
                if j in (3, count - 2) or (style in (0, 3) and j % 13 == 8):
                    band(-width * 0.499, z - ht * 0.26, width, 0.231, stripes[(i // 3 + j) % 4], 0.068)
                if distant and j % 4 == 1:
                    continue
                for k in range(2 if distant else 3):
                    left = (-0.46 + k * (0.45 if distant else 0.31)) + 0.035 * sin(
                        1.24 * side + k + j / 19
                    )
                    f = (j + i * 2 + side + 3 * k) % 12
                    lit_suite = f in (1, 2, 3, 7) and rng.random() < (0.46 if distant else 0.68)
                    m = inner[(i + k * 2 + j // 5) % len(inner)] if lit_suite else tone
                    band(
                        width * left,
                        z,
                        width * (0.28 if distant else 0.242),
                        ht * (0.281 if distant else 0.436),
                        m,
                        0.078,
                    )
            for k in range(4 if distant else (9 + style)):
                u = (k + 0.5) / (4 if distant else (9 + style)) - 0.5
                width0 = 0.097 if k % 3 else 0.223
                band(width * u - width0 * 0.5, 0, width0, t, frame_mat if k % 3 == 0 else dark, 0.117)
            if style in (0, 2) and not distant:
                for k in (-1, 1):
                    band(
                        width * 0.386 * k,
                        podium,
                        width * 0.011,
                        t - podium,
                        stripes[(i + side) % 4],
                        0.142,
                    )
            if style == 4:
                band(-width * 0.311, podium + 0.31, width * 0.197, t - podium - 0.4, dark, 0.14)
            for j in range(5 if not distant else 1):
                x0 = -width * 0.48 + width * 0.195 * j
                band(x0, 1.881, width * 0.177, 2.46, inner[(i + side + j) % 5], 0.157)
        if i % 7 in (0, 1):
            b.rod(p + Z * h, p + Z * (h + 10.92), 0.13, frame_mat, 0.09, n=6)
            b.ball(p + Z * (h + 11.01), 0.211, lit("C96866", 1.7), 8)
    b.build()
