"""Commercial district and stone piers framing the four Lujiazui landmarks."""

from math import sin
from random import Random
from blender.core.craft import Batch, lit
from blender.core.surfacing import surface
from .curtain import glass
from .urban import district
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
    warm = lit("FFCD8B", 2.70)
    amber = lit("EDB77B", 3.27)
    luminous = lit("E5D8B6", 1.81)
    scarlet = lit("D34048", 1.9)
    cold = lit("A2CDEA", 1.58)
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
    # Distinct street-level podium pieces: warm glazed lobby, red cultural
    # media wall, cool atrium. Tree belts partly obscure stippled walk lamps.
    for x, y, w, h, mat in (
        (-263, 22, 37, 7, warm),
        (-218, 27, 45, 11, scarlet),
        (-171, 18, 33, 9, luminous),
        (-101, 11, 42, 7, amber),
        (-49, 27, 46, 11, cold),
        (11, 13, 45, 8, warm),
        (76, 24, 35, 10, luminous),
        (115, 12, 33, 8, cold),
        (169, 17, 46, 10, warm),
        (241, 24, 41, 8, scarlet),
        (275, 10, 26, 5, amber),
        (310, 22, 34, 7, luminous),
    ):
        shore.box((x, y, h * 0.5), (w, 18.3, h), wall)
        shore.box((x, y, h + 0.41), (w + 1.02, 18.86, 0.38), ledge)
        for i in range(9):
            xx = x + w * (i / 9 - 0.442)
            shore.box(
                (xx, y - 9.173, h * 0.51),
                (w * 0.079, 0.085, h * 0.64),
                mat if rng.random() < 0.78 else wall,
            )
            shore.box((xx + w * 0.048, y - 9.301, h * 0.54), (0.12, 0.31, h * 0.84), wall)
        for r in (-1, 1):
            for i in range(4):
                shore.box(
                    (x + w * 0.501 * r, y + i * 3.9 - 5.9, h * 0.57),
                    (0.075, 2.2, h * 0.37),
                    mat if i % 3 else wall,
                )
    for i in range(-60, 61):
        x = i * 9.2
        y = -12.9 + 0.0048 * (i / 3) ** 2
        if i % 13 in (5, 8):
            continue
        h = 4.8 + (i % 5) * 0.19
        shore.rod((x, y, 1.32), (x, y, h), 0.063, wall, n=6)
        shore.rod((x, y, h), (x, y - 0.59, h), 0.041, wall, n=6)
        shore.ball((x, y - 0.69, h - 0.10), (0.147, 0.199, 0.093), warm if i % 12 else cold, 9, 5)
    shore.box((0, 148, -1.109), (1189, 300, 2.23), asphalt)
    shore.build()
