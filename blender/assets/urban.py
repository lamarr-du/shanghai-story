"""Three-dimensional block, facade, and tenant grammars for the night city.

Shapes are independently seeded per footprint. A floor is partitioned into
leases, some occupied, and roofs belong to the building type below them.
Districts deliberately share a climate, but not a common facade stamp.
"""

from math import pi
from random import Random

from mathutils import Vector as V
from blender.core.craft import Batch, frame, lit, Z
from .curtain import glass


def palette(bank, depth):
    west = bank == "puxi"
    k = (1, 0.66, 0.37)[depth]
    cladding = [
        glass(f"{bank} · {depth} cladding {i}", x, z, v * k, p)
        for i, (x, z, v, p) in enumerate(
            (
                ("555765", "7A8695", 0.39, 0.64),
                ("625E59", "A5A198", 0.46, 0.78),
                ("696963", "929791", 0.41, 0.69),
                ("464853", "666C84", 0.29, 0.70),
                ("404A59", "73829E", 0.43, 0.28),
                ("394E67", "658CAF", 0.46, 0.31),
                ("435869", "82A4AC", 0.49, 0.28),
                ("504B57", "8F8B9F", 0.45, 0.42),
                ("535762", "95A0AC", 0.42, 0.34),
                ("625C52", "958770", 0.36, 0.65),
                ("484F54", "9599A2", 0.26, 0.73),
                ("565766", "829292", 0.37, 0.68),
            )
        )
    ]
    roof = [
        glass(f"{bank} · {depth} roof {i}", q, h, 0.21 * k, 0.60)
        for i, (q, h) in enumerate(
            (
                ("363E4C", "616B79"),
                ("5F554F", "8E7B75"),
                ("484F55", "718493"),
                ("504C58", "7D7B88"),
                ("554F52", "889297"),
            )
        )
    ]
    # Dark (unoccupied) bays are not treated as tiny luminous pixels.
    shade = glass(f"{bank} {depth} boiler-room shadow", "26323E", "51586A", 0.22 * k, 0.34)
    glazing = [
        glass(f"{bank} {depth} sealed bay {i}", pal, zi, k * 0.35, 0.29)
        for i, (pal, zi) in enumerate(
            (
                ("24314A", "566788"),
                ("354758", "627D96"),
                ("3B474E", "596B71"),
                ("474147", "847792"),
                ("535357", "76828A"),
            )
        )
    ]

    def lit_scale(vals):
        return [lit(c, v * k) for c, v in vals]

    living = lit_scale(
        (
            ("EAD2A5", 1.10),
            ("DAB579", 1.14),
            ("DFA869", 1.10),
            ("C7CFDF", 0.87),
            ("FFE7C0", 1.64),
            ("A7B7D7", 0.55),
            ("CFB9AD", 0.74),
            ("ABB7C0", 0.82),
        )
    )
    office = lit_scale(
        (
            ("BACDE1", 1.08),
            ("DBD4C0", 1.29),
            ("F1C98D", 1.42),
            ("C9DDEF", 0.85),
            ("CFBFA9", 0.98),
            ("D9BD96", 1.18),
            ("87B6D7", 0.74),
            ("F5DABC", 1.48),
        )
    )
    feature = lit_scale(
        (
            ("FBC395", 2.2),
            ("E9D4B8", 1.52),
            ("6F9ACE", 1.45),
            ("AE6877", 1.66),
            ("D65B50", 1.94),
            ("AFC8D3", 1.21),
        )
    )
    return cladding, roof, shade, glazing, living if west else office, feature


def profile(w, d, z, cut, sx=0, sy=0):
    a, b = w * 0.5, d * 0.5
    e = min(a, b) * cut
    return [
        V((sx + x, sy + y, z))
        for x, y in (
            (-a + e, -b),
            (a - e, -b),
            (a, -b + e),
            (a, b - e),
            (a - e, b),
            (-a + e, b),
            (-a, b - e),
            (-a, -b + e),
        )
    ]


def building(b, seed, spec, p, *, yaw=0, typ=0, depth=0, quiet=None):
    r = Random(seed)
    x, y, w, d, h = spec
    origin = V((x, y, 0))
    R = frame(yaw)
    tones, roofs, dark, glazing, lights, feature = p
    step = (2.84, 3.02, 3.65, 3.37, 3.44, 3.25, 3.97, 3.53)[typ]
    w *= r.uniform(0.89, 1.06)
    d *= r.uniform(0.89, 1.06)
    cut = (0.045, 0.028, 0.26, 0.091, 0.059, 0.156, 0.11, 0.33)[typ]
    stone = typ in (0, 1, 3, 4, 5)
    tint = r.choice(tones[:4] + tones[9:] if stone else tones[4:9])
    side_tint = r.choice(tones[0:4] if stone else tones[5:9])
    roof = r.choice(roofs)
    if quiet is not None:
        cool, warm, dark, tenants = quiet
        tint = cool[(seed // 17 + typ) % len(cool)]
        side_tint = (
            warm[(seed // 29 + typ) % len(warm)]
            if seed % 7 in (0, 2, 3, 6)
            else cool[(seed + 1) % len(cool)]
        )
        glazing = tuple(cool) + (dark,)
    top = (
        min(h * 0.235, r.uniform(4.9, 10.6))
        if typ in (0, 3, 5)
        else min(h * 0.24, r.uniform(4.45, 7.13))
    )
    w0, d0 = w, d
    if typ in (2, 5, 6, 7):
        w0, d0 = w * r.uniform(1.09, 1.26), d * r.uniform(1.04, 1.28)
    # Each section has a specific deep plan. The second depth of slab/wing
    # is real geometry and interrupts the silhouette and night reflections.
    if typ in (0, 1, 4):
        layers = [(0, w0, d0, 0, 0), (top, w, d, 0, 0), (h, w, d, 0, 0)]
    elif typ in (2, 6):
        layers = [
            (0, w0, d0, 0, 0),
            (top, w0, d0, 0, 0),
            (top + 0.16, w, d, 0, 0),
            (h * 0.78, w, d, 0, 0),
            (h * 0.78 + 0.2, w * 0.86, d * 0.91, -w * 0.046, d * 0.02),
            (h, w * 0.86, d * 0.91, -w * 0.046, d * 0.02),
        ]
    elif typ in (3, 5):
        layers = [
            (0, w0, d0, 0, 0),
            (top, w, d, 0, 0),
            (h * 0.67, w, d, 0, 0),
            (h * 0.67 + 0.22, w * 0.85, d * 0.86, -w * 0.032, d * 0.036),
            (h * 0.89, w * 0.85, d * 0.86, -w * 0.032, d * 0.036),
            (h, w * 0.68, d * 0.75, -w * 0.032, d * 0.036),
        ]
    else:
        layers = [
            (0, w0, d0, 0, 0),
            (top, w0, d0, 0, 0),
            (top + 0.23, w, d, 0, 0),
            (h * 0.65, w * 0.94, d * 0.91, w * 0.044, 0),
            (h, w * 0.72, d * 0.81, w * 0.08, -d * 0.02),
        ]
    if depth < 2 and typ in (1, 4, 5) and h > 25:
        xx = (0.40 if seed % 2 else -0.40) * w
        hh = h * r.uniform(0.53, 0.82)
        b.box(origin + R @ V((xx, d * 0.24, hh * 0.49)), (w * 0.43, d * 0.74, hh), side_tint, R)
        b.box(origin + R @ V((xx, d * 0.24, hh)), (w * 0.45, d * 0.76, 0.58), roof, R)

    def world(v):
        return origin + R @ V(v)

    surfaces = [profile(wi, di, z, cut, xx, yy) for z, wi, di, xx, yy in layers]
    for rank, (a, c) in enumerate(zip(surfaces, surfaces[1:])):
        for face in range(8):
            nxt = (face + 1) % 8
            b.poly(
                [world(z) for z in (a[face], a[nxt], c[nxt], c[face])],
                roof
                if rank == len(layers) - 2 and typ in (3, 5)
                else tint
                if face in (0, 1, 2, 6, 7)
                else side_tint,
            )
    floor_z = layers[-1][0]
    ww, dd = layers[-1][1:3]
    xx, yy = layers[-1][3:]
    b.poly([world(z) for z in surfaces[-1]], roof)
    b.poly([world(z) for z in surfaces[0][::-1]], tint)
    roof_yaw = R @ frame(r.choice((0, pi / 2, 0)))
    ridge = h
    if typ in (0, 3, 5) and depth < 2:
        # Tiled hips, folded mansards and stair-heads rather than box lids.
        we, di = ww * r.uniform(0.78, 0.98), dd * r.uniform(0.79, 0.96)
        high = min(h * 0.14, r.uniform(2.1, 5.2))
        lower = profile(we, di, h, 0.081, xx, yy)
        upper = profile(we * 0.63, di * 0.25, h + high, 0.05, xx, yy)
        b.rings([[world(z) for z in pr] for pr in (lower, upper)], roof, soft=False, cap=True)
        ridge += high
        if depth == 0:
            for i in range(3 if typ == 3 else 2):
                x0 = xx + ww * (-0.24 + i * 0.20)
                box = world((x0, yy - di * 0.32, h + 0.537 * high))
                b.box(box, (we * 0.12, di * 0.22, high * 0.78), tint, R)
                b.box(box + Z * high * 0.474, (we * 0.135, di * 0.257, 0.15), roof, R)
    else:
        eu = [world(z) for z in profile(ww * 0.975, dd * 0.982, floor_z + 0.68, cut, xx, yy)]
        if depth < 2:
            b.path(eu + eu[:1], 0.138 if typ in (2, 6) else 0.249, roof, n=4, soft=False)
        for j in range(3 if depth == 0 else 1):
            p0 = world(
                (
                    xx + r.uniform(-0.31, 0.29) * ww,
                    yy + r.uniform(-0.28, 0.29) * dd,
                    h + r.uniform(0.64, 1.64),
                )
            )
            aa, dd0 = ww * r.uniform(0.12, 0.27), dd * r.uniform(0.12, 0.22)
            b.box(p0, (aa, dd0, r.uniform(1.1, 3.32)), roof, roof_yaw)
            if depth == 0:
                b.box(p0 + Z * 1.61, (aa * 0.85, dd0 * 0.86, 0.33), tint, roof_yaw)
    if typ in (2, 3, 6, 7) and depth < 2 and seed % 5 < 2:
        a = world((xx + ww * 0.247, yy + dd * 0.299, ridge))
        b.rod(a, a + Z * (h * 0.06 + 1.8), 0.11, roof, n=6)
        b.ball(a + Z * (h * 0.06 + 1.88), 0.13, lit("EA7A69", 1.2), 7, 4)

    # Assign each story to a different width-depth section. Surface interpolation
    # follows tapered edge exactly, so ribs and windows never float above it.
    for rank, (low, high) in enumerate(zip(layers, layers[1:])):
        lo, hi = low[0], high[0]
        if hi - lo < 1.4 or (rank == len(layers) - 2 and typ in (3, 5)):
            continue
        floors = max(1, round((hi - lo) / step))
        stride = (hi - lo) / floors
        for side in (0, 2, 4, 6) if depth else range(8):
            j = (side + 1) % 8
            f0, t0 = surfaces[rank][side], surfaces[rank][j]
            f1, t1 = surfaces[rank + 1][side], surfaces[rank + 1][j]
            vec = t0 - f0
            length = vec.length
            if length < 2.1:
                continue
            n = vec.cross(Z).normalized()
            slots = max(1, int(length / (r.uniform(2.25, 3.55) if not depth else 6.9)))
            slots = min(18 if not depth else 10, slots)
            p1 = r.uniform(0.10, 0.26) if stone else r.uniform(0.14, 0.41)
            phase = r.randrange(4, 108)
            highlight = r.choice(lights)
            utility = r.choice(glazing)

            def surface(u, v, stand=0.034):
                t = (v - lo) / (hi - lo)
                return world(f0.lerp(t0, u).lerp(f1.lerp(t1, u), t) + n * stand)

            def pane(u0, u1, v0, v1, m, stand=0.034):
                b.poly([surface(x, y, stand) for x, y in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], m)

            if depth < 2 and typ in (2, 4, 6, 7):
                for k in range(1, slots):
                    a = 0.0018 if not stone else 0.0054
                    pane(k / slots - a, k / slots + a, lo + 0.03, hi - 0.03, roof, 0.083)
            for i in range(floors):
                f = lo + stride * i
                if depth == 2 and (i + phase) % 3 == 1:
                    continue
                if typ in (1, 3, 5) and i % (3 if depth else 2) == 0:
                    pane(0.013, 0.987, f + 0.083, f + 0.22, dark, 0.077)
                pattern = r.random() < p1
                override = r.choice(lights) if pattern and r.random() < 0.46 else highlight
                for suite in range(slots):
                    centre = (suite + 0.5) / slots
                    gap = (0.12 if stone else 0.085) / slots
                    left = centre - 0.5 / slots + gap
                    right = centre + 0.5 / slots - gap
                    draw = r.random()
                    occupied = (pattern and draw < 0.58) or (draw < 0.045 and i % 8 != 7)
                    if depth > 0:
                        occupied = occupied and r.random() > (0.33 if depth == 1 else 0.48)
                    if quiet is not None:
                        # An occupied lease is a contiguous room run across
                        # adjacent bays with quiet buildings between it. The
                        # dark facade stays dark, not one random light per floor.
                        group = suite // (2 + (seed % 3 == 0))
                        floor_group = (i + seed % 3) // 3
                        lease = (
                            seed * 47 + side * 67 + rank * 79 + floor_group * 137 + group * 61 + 157
                        ) % 119
                        occupied = (
                            lease < (10 if seed % 5 else 17)
                            and i % 3 != ((seed + side + group) % 3)
                            and (suite + phase) % 7 != 0
                        )
                        override = tenants[(seed + group * 11 + floor_group * 17) % len(tenants)]
                    mb = override if occupied else utility if (i + suite) % 4 else dark
                    tall = (0.58 if not stone else 0.50) * stride * r.uniform(0.91, 1.06)
                    off = stride * (0.18 if not stone else 0.24)
                    if typ == 1 and not depth and (suite + phase) % 3 < 2:
                        pane(left, right, f + off - 0.24, f + off + tall + 0.08, dark, 0.042)
                        t = 0.065 / slots
                        pane(left + t, right - t, f + off + 0.12, f + off + tall, mb, 0.078)
                        u = surface(left, f + off - 0.073, 0.41)
                        v = surface(right, f + off - 0.073, 0.41)
                        b.beam(u, v, 0.165, roof, 0.75)
                        b.beam(u + Z * 0.65, v + Z * 0.65, 0.071, side_tint, 0.067)
                    elif not occupied and depth == 2:
                        continue
                    else:
                        pane(left, right, f + off, f + off + tall, utility if occupied else mb, 0.044)
                        if occupied:
                            it = right - left
                            sliver = r.uniform(0.023, 0.216) * it
                            ss = 0.12 if stone else 0.26
                            pane(
                                left + sliver,
                                right - r.uniform(0.09, 0.28) * it,
                                f + off + tall * ss,
                                f + off + tall * (0.835 if stone else 0.746),
                                mb,
                                0.058,
                            )
                        if not depth and stone:
                            t = 0.026 / slots
                            pane(centre - t, centre + t, f + off, f + off + tall, roof, 0.077)
                            pane(left, right, f + off - 0.158, f + off - 0.047, roof, 0.112)
                if (
                    depth == 0
                    and i in (0, floors - 1)
                    and side in (0, 2)
                    and typ in (2, 5, 6)
                    and (phase + i) % 3
                    and (quiet is None or seed % 5 == 0)
                ):
                    pane(
                        0.065,
                        0.934,
                        f + 0.06,
                        f + (0.071 * stride),
                        feature[(seed + i) % len(feature)],
                        0.078,
                    )
            if (
                depth == 0
                and typ in (2, 6, 7)
                and side in (0, 2)
                and (seed + side) % 4 == 1
                and quiet is None
            ):
                pane(0.031, 0.04, lo + 0.72, hi - 0.5, feature[(seed + 2) % len(feature)], 0.083)


def neighbourhood(b, specs, bank, *, depth=0, seed=17, quiet=None):
    pals = [palette(bank, j) for j in range(3)]
    rng = Random(seed)
    for idx, spec in enumerate(specs):
        x, y, w, d, h = spec
        typ = rng.choices(
            range(8),
            weights=(19, 22, 7, 14, 15, 12, 7, 4) if bank == "puxi" else (6, 8, 22, 9, 8, 11, 22, 14),
        )[0]
        yaw = rng.choice((-0.18, -0.064, -0.031, 0, 0.029, 0.072, 0.154))
        z = depth
        if depth == 1 and idx > max(5, len(specs) * 0.46):
            z = 2
        building(b, rng.randrange(1000000), spec, pals[z], yaw=yaw, typ=typ, depth=z, quiet=quiet)


def district(root, towers, distant=False, bank="pudong", *, quiet=None):
    b = Batch(f"{bank} · independent block walls, living bays and crown families", root)
    neighbourhood(
        b, towers, bank, depth=1 if distant else 0, seed=42312 if distant else 17203, quiet=quiet
    )
    return b.build()
