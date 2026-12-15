"""08 · A still white dish and an unsettled field. Distances are metres."""

from math import cos, sin, tau, pi
from mathutils import Vector as V
from random import Random
from blender.core.craft import Batch, frame, pivot, paint, X, Y, Z, cubic, schedule, arc
from blender.core.surfacing import surface
from blender.core.camera import create_cinema_camera
from blender.assets.garden import blade, coppice
from blender.assets.streets import rowhouses
from blender.assets.bike_rider import build_commuter_figure
from .canals import day


def structure():
    root = pivot("Tianma · observatory", at=(6.3, 284, 0))
    b = Batch("Tianma · azimuth track, access stairs and service building", root)
    steel = surface("Tianma · painted frame", "E3E5DC", "paint", 0.35, 0.19)
    grey = surface("Tianma · structural steel", "A0B1B6", "steel", 0.37, 0.48)
    navy = paint("32505F", 0.31, 0.43)
    b.lathe(
        (0, 0, 0),
        [
            (14, 0.12),
            (14, 11.9),
            (14.45, 12.1),
            (14.45, 12.68),
            (14.1, 12.88),
            (14.0, 14.2),
            (13.5, 14.8),
        ],
        steel,
        48,
        cap=True,
    )
    for z, r in [
        (1, 0.23),
        (10, 0.11),
        (10.4, 0.07),
        (12, 0.093),
        (13.1, 0.13),
        (14.91, 0.34),
        (16.21, 0.08),
    ]:
        b.path(arc((0, 0, z), X * 14.2, Y * 14.2, n=56), r, navy)
    for i in range(40):
        a = i * tau / 40
        v = V((cos(a), sin(a), 0))
        b.rod(v * 14.21 + Z * 14.8, v * 14.21 + Z * 16.25, 0.076, grey, n=6)
        b.box(v * 14.04 + Z * 8.4, (0.22, 1.75, 1.41), navy, a)
        b.box(v * 14.16 + Z * 8.4, (0.22, 0.095, 1.41), steel, a)
    for k in (-1, 1):
        x = k * 9.76
        for e in (-1, 1):
            foot = V((x, e * 9.0, 14))
            top = V((x, e * 1.61, 35.8))
            b.beam(foot, top, 1.42, steel)
            for j in range(5):
                a = foot.lerp(top, j / 5)
                c = foot.lerp(top, (j + 1) / 5)
                b.beam(a, V((x, -c.y, c.z)), 0.44, grey)
                b.beam(a, V((x, -a.y, a.z)), 0.48, steel)
            b.beam(foot, V((-x, -e * 4.0, 20)), 0.69, grey)
        for z in (18, 22, 26, 30, 33):
            b.box((x, -3, z), (3, 9, 0.23), steel)
            b.box((x, -3, z + 1.04), (0.12, 8.5, 0.1), navy)
        b.rod((x - 1, 0, 36), (x + 1, 0, 36), 3.12, steel, n=24)
        b.rod((x - 1.07, 0, 36), (x + 1.07, 0, 36), 2.21, navy, n=24)
    b.rod((-11, 0, 36), (11, 0, 36), 1.43, grey, n=16)
    b.box((-24, -4.2, 3.47), (19, 18, 6.94), steel)
    for z in (2.4, 5.15):
        for x in range(-32, -15, 2):
            b.box((x, -13.27, z), (1.26, 0.28, 1.26), navy)
    # Doorway rails, maintenance ladder and fastenings around the azimuth deck.
    cat = surface("Tianma · floor grating", "69777C", "steel", 0.58, 0.62, scale=0.422)
    for j in range(47):
        z = 7.94 + j * 0.173
        b.rod((3.06, -13.17, z), (3.75, -13.17, z), 0.024, grey, n=6)
        if j % 5 == 0:
            for x in (3.06, 3.75):
                b.rod((x, -13.17, z), (x, -14.05, z), 0.027, steel, n=5)
    for x in (3.06, 3.75):
        b.rod((x, -13.17, 7.89), (x, -13.17, 16.7), 0.039, grey, n=8)
    for i in range(48):
        angle = tau * i / 48
        d = V((cos(angle), sin(angle), 0))
        p = d * 14.241 + Z * 13.02
        b.beam(p - d * 0.249 + Z * 1.13, p + d * 0.35 - Z * 0.37, 0.053, grey, 0.119)
        b.ball(p + Z * 0.31, (0.05, 0.038, 0.064), cat, 8, 4)
        if i % 8 in (1, 2, 5):
            b.box(p - d * 0.622 + Z * 2.612, (0.739, 0.357, 0.375), cat, angle)
            b.rod(p + Z * 2.614, p + Z * 3.464, 0.048, steel, n=7)
    b.build()
    dish = pivot("Tianma_DishPivot", root, (0, 0, 36.1))
    dish.rotation_euler = (0.466, -0.224, -0.396)
    b = Batch("Tianma · radial panel joints, ribs, catwalk and quadrupod", dish)
    cream = surface("Tianma · aluminium face", "E9EBE8", "paint", 0.42, 0.23)
    offwhite = paint("D8DEDC", 0.36, 0.27)

    def p(r, t, off=0):
        return V((r * cos(t), r * sin(t), r * r / 93 + off))

    # Finer trapezoidal subdivisions at the rim. Split the surface into panels
    # separated by a narrow seam; lattice is open on the underside.
    rng = Random(416)
    for i in range(11):
        lo = i * 32.5 / 11
        hi = (i + 1) * 32.5 / 11
        n = 12 if i < 2 else (24 if i < 4 else (48 if i < 8 else 96))
        for j in range(n):
            a = j * tau / n
            c = (j + 1) * tau / n
            b.rings(
                [[p(r, a + (c - a) * k / 4) for k in range(5)] for r in (hi, lo + 0.003)],
                rng.choice((cream, cream, cream, offwhite)),
                loop=False,
            )
            b.rod(p(lo, a), p(hi, a), 0.037, grey, n=5)
            if i >= 4 and j % 3 == 0:
                for u in (lo + 0.427, hi - 0.427):
                    o = p(u, a + 0.0017, 0.058)
                    b.rod(o - Z * 0.101, o + Z * 0.036, 0.067, offwhite, 0.052, n=6)
        b.path([p(hi, tau * k / 128) for k in range(129)], 0.068, grey, n=6)
    for i in range(48):
        t = i * tau / 48
        for j in range(6):
            r = j * 5.3 + 0.7
            u = r + 5.3
            depth = -6.1 + 0.136 * r
            c = depth + 0.136 * 5.3
            b.rod(p(r, t, depth), p(u, t, c), 0.155, grey, n=6)
            b.rod(p(r, t, depth), p(r, t), 0.098, steel, n=6)
            b.rod(p(r, t, depth), p(u, t), 0.105, steel, n=6)
            b.rod(p(r, t, depth), p(u, t + tau / 48, c), 0.081, grey, n=5)
            b.rod(p(u, t, c), p(u, t + tau / 48, c), 0.13, steel, n=5)
    for z in (0, -0.79, -1.78):
        b.path([p(32.5, tau * j / 136, z) for j in range(137)], 0.149, steel, n=7)
    for i in range(4):
        a = i * pi / 2 + pi / 4
        for r in (18.3, 21):
            b.rod(p(r, a), (-0.22, 0.11, 24.86), 0.251, steel, n=8)
    b.lathe(
        (0, 0, 23.4),
        [(0.48, 0.12), (3.75, 0.84), (3.92, 1.46), (2.83, 1.6), (0.986, 3.19)],
        steel,
        26,
        cap=True,
    )
    b.build()


def paddy():
    rng = Random(825)
    stems = ["97732D", "BE9246", "D9A03E", "D3B263", "EDC970", "84743A", "9E8A49"]
    b = Batch("Songjiang · paddies, embankment houses and distant trees")
    b.box((0, 184, -0.105), (920, 560, 0.2), surface("Paddy", "AE8D44", "terrain"))
    rowhouses(b, (-134, 228, 0), 0.038, 16, 5.48, 6.12, 745)
    rowhouses(b, (45, 258, 0), -0.16, 21, 5.14, 5.71, 413)
    b.box((0, 68, 0.49), (160, 2, 0.97), "887845")
    for i in range(72):
        x = rng.uniform(-111, 113)
        y = rng.uniform(308, 364)
        h = rng.uniform(6.0, 15.1)
        coppice(b, (x, y, 0), h, rng.uniform(2.32, 5.96), 931 + i, count=7)
    for i in range(5600):
        y = rng.uniform(7, 121)
        x = rng.uniform(-0.37 * y, 0.37 * y)
        rr = rng.uniform(0.019, 0.061)
        blade(b, (x, y, 0), (0.17, 0.09, rng.uniform(0.71, 1.14)), rr, rng.choice(stems))
    b.build()
    build_commuter_figure(
        "Far · on the levee",
        jacket_hex="AE4932",
        height=1.712,
        cap=True,
        location=(-8.237, 68, 0.981),
        rotation_z_deg=-90,
    )
    for strip in range(5):
        grp = pivot("Paddy · wind wave", at=(0, strip * 2.3, 0))
        b = Batch("Paddy · grains and blades", grp)
        for j in range(561):
            x = rng.uniform(-5.31, 7.13)
            y = rng.uniform(0, 3)
            h = rng.uniform(0.633, 1.034)
            if strip == 0 and j == 0:
                x = 3.92
                y = 0.171
                h = 1.55
            stem = V((x, y, 0))
            top = V((x + 0.097, y + 0.006, h))
            d = frame(rng.random() * tau) @ X
            b.rod(stem, top, 0.0046, rng.choice(stems), 0.0026, n=4)
            for k in (-1, 1):
                blade(b, stem.lerp(top, 0.334), Z * h * 0.641 + d * k * 0.227, 0.025, rng.choice(stems))
            if strip < 2:
                ear = cubic(
                    top,
                    top + d * 0.069 + Z * 0.211,
                    top + d * 0.241 + Z * 0.084,
                    top + d * 0.282 - Z * 0.012,
                    9,
                )
                b.path(ear, 0.0028, "AB803B", 4)
                for k in range(2, 10):
                    q = ear[k]
                    b.rod(q, q + d * 0.016 - Z * 0.036, 0.0102, rng.choice(stems[2:5]), 0.002, 4)
        b.build()
        schedule(
            grp,
            "rotation_euler",
            [
                (f, (0.021 * sin(f * 0.09 + strip), 0.061 * sin(f * 0.086 - strip), 0))
                for f in range(1, 127, 7)
            ],
        )


def tianma(scene):
    day(scene, 118)
    structure()
    paddy()
    cam, focus = create_cinema_camera(
        "Cam_Shot08", 67, (-3.92, -2.7, 1.167), (0, 284, 29.88), 14, True, 0.03, 1550
    )
    schedule(cam, "location", [(1, (-3.92, -2.7, 1.167)), (120, (5.12, -2.7, 1.143))], linear=True)
    return cam
