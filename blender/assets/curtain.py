"""Lujiazui glazing palette. Quiet glazing is the main surface, not a field of lit pixels."""

from __future__ import annotations

from math import cos, sin, tau, pi
from random import Random

from mathutils import Vector as V

from blender.core.craft import Batch, X, Y, Z, arc, lit, pivot
from blender.core.materials import _new_mat, hex_to_linear
from blender.core.surfacing import Surface
from blender.core.night import facade_spot, facade_area


def glass(name, base, sky=None, glow=0.21, polished=0.27):
    """A physically shaded muted pane with a broad atmospheric reflection floor.

    Storm-dark bays and rented floor lights share a calibrated gamut. Large
    spectral variation occurs by building and reflected direction, not per square.
    """
    m, _, bs = _new_mat(name)
    g = Surface(m)
    c = hex_to_linear(base)
    hz = hex_to_linear(sky or base)
    diffuse = g.noise(0.053, 420, detail=2, distort=0.02)
    spec = g.noise(0.678, -260, detail=2, distort=0.06)
    col = g.col(
        diffuse, [(0.1, (*[x * 0.64 for x in c[:3]], 1)), (0.92, (*[x * 1.21 for x in c[:3]], 1))]
    )
    g.finish(col, g.map(spec, polished * 0.68, polished * 1.4), g.bump(spec, 0.0034, 0.115), 0.32, 0.29)
    bs.inputs["Coat Roughness"].default_value = 0.232
    bs.inputs["IOR"].default_value = 1.467
    fall = g.node("LayerWeight", -1060, 630)
    fall.inputs[0].default_value = 0.568
    g.wire(
        g.blend(hz, c, g.map(fall.outputs["Facing"], 0.431, 0.826), "MIX", x=-233, y=654),
        bs.inputs["Emission Color"],
    )
    g.wire(g.map(diffuse, glow * 0.22, glow * 0.83, 0.13, 0.81, y=-10), bs.inputs["Emission Strength"])
    m.diffuse_color = c
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "DITHERED"
    return m


def _ring(b, p, w, d, z, m, pit=0):
    return [
        p
        + V(
            (
                w * (cos(t) * 0.7 + 0.3 * (1 if cos(t) > 0 else -1)),
                d * (sin(t) * 0.7 + 0.3 * (1 if sin(t) > 0 else -1)),
                z + pit * cos(t + pi / 2),
            )
        )
        for t in (tau * j / m + pi / (2 * m) for j in range(m))
    ]


def shanghai_tower(parent, location, height=288, base_radius=21.5, col=None):
    """Stacked inner cores, sky lobby voids, twisted rounded-triangular weather skin."""
    root = pivot("ShanghaiTower", parent, location, col)
    core = Batch("Shanghai Tower · indoor zones and separated outer weather skin", root, col)
    fin = Batch("ShanghaiTower_SpiralRib", root, col)
    levels = 124
    sectors = 90
    glazing = [
        glass("Tower · tint %d" % i, c, "71889F", v, p)
        for i, (c, v, p) in enumerate(
            (
                ("435D7C", 0.352, 0.228),
                ("476080", 0.367, 0.236),
                ("4F6784", 0.378, 0.241),
                ("4F697E", 0.389, 0.222),
            )
        )
    ]
    atrium = glass("Tower · double wall atrium", "536880", "788FA3", 0.287, 0.181)
    at_bs = next(n for n in atrium.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    at_bs.inputs["Transmission Weight"].default_value = 0.474
    truss = glass("Tower · dark aluminium spandrel", "36566A", "688094", 0.407, 0.324)
    trim = glass("Tower · anodised stainless", "728591", "A6B8C5", 0.387, 0.29)
    crease = lit("B3D1EA", 0.66)
    secondary = lit("9BBAC9", 0.48)
    core_dull = glass("Tower · interior dark floors", "475868", "6F8290", 0.33, 0.381)
    lights = [
        lit(c, s)
        for c, s in [
            ("B8D1E5", 1.22),
            ("ABC9DD", 0.83),
            ("EAC894", 1.22),
            ("8BACBF", 0.601),
            ("E3CD9B", 1.91),
            ("A3BBCB", 0.412),
            ("E2CAAE", 0.45),
        ]
    ]
    skies = (16, 31, 47, 61, 75, 88, 101, 113, 120)
    voids = set(skies) | {i + 1 for i in skies}

    def point(j, i, out=0, inner=False):
        u = tau * j / sectors
        v = i / levels
        spin = tau / 3 * (v * 0.94 + 0.06 * v * v) - 0.146
        rr = base_radius * (1 - 0.334 * v**1.29) * (1 + 0.102 * cos(3 * u) + 0.037 * cos(6 * u))
        rr = rr * 0.84 if inner else rr + out
        h = v * height + (max(0, v - 0.933) * 123) * (0.5 + 0.5 * cos(u - 0.41))
        return V((rr * cos(u + spin), rr * sin(u + spin), h))

    for i in range(levels):
        core.rings(
            [[point(j, x, inner=True) for j in range(sectors)] for x in (i + 0.034, i + 0.234)],
            core_dull,
            cap=True,
        )
        major = i in skies
        interior = i in voids
        # Colour runs through some contiguous suites, not dozens of equally bright panels.
        offsets = (
            (20 + 3 * (i // 7)) % sectors,
            (52 + 2 * (i // 7)) % sectors,
            (76 + 4 * (i // 9)) % sectors,
        )
        for k in range(sectors):
            g = glazing[(k // 23 + (i // 32) % 3) % len(glazing)]
            north = (k + 5) % sectors
            tenant = next(
                (
                    j
                    for j, off in enumerate(offsets)
                    if (north - off) % sectors < (12 if interior else 11)
                ),
                None,
            )
            # Glass and light floors are separate layers. For normal floors use quiet
            # reflection plus a small occupied strip whose luminance is near the glazing.
            u = (i + 41 * (k // 15) + i // 19 + (k // 26) * 3) % 17
            occupied = (interior and tenant is not None) or (
                tenant is not None and u in (4, 6, 9, 15) and (i + k * 11) % 7 != 0
            )
            mesh_points = lambda a, z, o=0: (
                point(k, a, o),
                point(k + 1, a, o),
                point(k + 1, z, o),
                point(k, z, o),
            )
            core.poly(mesh_points(i, i + 0.154), truss, True)
            if interior and (k + 5) % 18 < 6:
                core.poly(mesh_points(i + 0.154, i + 1), atrium, True)
                core.poly(
                    [
                        point(k, i + 0.149, inner=True),
                        point(k + 1, i + 0.149, inner=True),
                        point(k + 1, i + 0.966, inner=True),
                        point(k, i + 0.966, inner=True),
                    ],
                    lights[(k // 7 + i) % len(lights)] if occupied else core_dull,
                    True,
                )
            else:
                core.poly(mesh_points(i + 0.154, i + 1), g, True)
            if occupied:
                tint = (
                    lights[(int(tenant) + i // 20) % len(lights)]
                    if interior
                    else lights[(int(tenant) + i // 6) % 4]
                )
                tint = lights[5] if u in (4, 9) and not interior else tint
                tint = lights[4] if i > 116 and k % 9 < 7 else tint
                lower = 0.44 if interior else 0.338
                upper = 0.67 if interior else 0.688
                # Recessed blind slat edges give intermittent relief within the strip.
                core.poly(
                    [
                        point(k + 0.035, i + lower, 0.022),
                        point(k + 0.965, i + lower, 0.022),
                        point(k + 0.965, i + upper, 0.022),
                        point(k + 0.035, i + upper, 0.022),
                    ],
                    tint,
                    True,
                )
                if interior and k % 4 == 0:
                    core.poly(mesh_points(i + 0.82, i + 0.884, 0.030), secondary, True)
        if major:
            core.path(
                [point(j, i + 0.099, 0.119) for j in range(sectors + 1)],
                0.081,
                secondary if i not in (16, 61, 101, 120) else crease,
                n=5,
            )
            for j in range(0, sectors, 6):
                a = point(j, i + 0.25, inner=True)
                b = point(j, i + 0.342, 0.069)
                core.beam(a, b, 0.148, truss, 0.159)
                core.rod(b, point(j, i + 2.163, 0.069), 0.092, trim, n=6)
        if i in (0, 1, 2):
            for k in range(0, sectors, 3):
                core.rod(point(k, i, 0.441), point(k, i + 1, 0.441), 0.131, trim, n=6)

    for j in range(sectors):
        fin.path([point(j, i, 0.027) for i in range(0, levels + 1, 2)], 0.035, truss, n=4, cap=False)
    for j in (7, 37, 67):
        fin.path([point(j, i, 0.123) for i in range(levels + 1)], 0.119, trim, n=6)
        fin.path([point(j - 0.29, i, 0.204) for i in range(levels + 1)], 0.085, crease, n=5)
    # Looking up in 27 sees the crown bleed through the same curve; the far camera gets a finished top.
    for i in (levels - 1.03, levels - 0.53, levels + 0.12):
        fin.path(
            [point(k, i, 0.122) for k in range(sectors + 1)],
            0.104,
            trim if i < levels else secondary,
            n=6,
        )
    fin.poly([point(k, levels - 0.79, inner=True) for k in range(sectors)], truss)
    for k in (3, 18, 39, 53, 68, 80):
        x = point(k, levels - 0.583, inner=True)
        fin.box(x + Z * 0.715, (1.52, 1.13, 1.56), core_dull)
        if k % 2:
            fin.ball(x + Z * 1.648, 0.203, lit("FF5E55", 2.1), 9, 5)
    core.build()
    fin.build()
    facade_area(
        root,
        "Shanghai Tower · cool sky reflected in convex flank",
        (-111, -53, 157),
        (-2, -15, 126),
        72600,
        "87B6F1",
        50,
        132,
    )
    facade_area(
        root, "Shanghai Tower · soft crown wash", (53, -35, 293), (0, 0, 273), 22100, "AECDEF", 24, 27
    )
    return root


def pearl(parent, location, height=225, col=None):
    """TV tower with sloping legs, concrete cores and separate spherical exoskeletons."""
    root = pivot("OrientalPearl_Root", parent, location, col)
    b = Batch("Oriental Pearl · concrete cores and structural lantern spheres", root, col)
    c = height / 468
    concrete = glass("Pearl · shot faced pale concrete", "5E637C", "888CAC", 0.34, 0.459)
    ring = glass("Pearl · polished steel triangular frame", "808087", "9BA2B4", 0.381, 0.306)
    tinted = glass("Pearl · window band glass", "815E7C", "B895AC", 0.421, 0.293)
    gaskets = glass("Pearl · darker joint reveals", "6A5667", "A488A9", 0.514, 0.427)
    infrared = lit("FF716B", 2.19)
    balcony = lit("FFCB8C", 2.24)
    orchid = lit("AD75E8", 1.57)
    violet = glass("Pearl · recessed light baffles", "372E56", "8A6EE1", 0.46, 0.35)
    candy = [
        glass("Pearl · coloured spherical panels %d" % i, f, b, v, p)
        for i, (f, b, v, p) in enumerate(
            (
                ("361E3F", "9A5280", 0.51, 0.247),
                ("603754", "A5517F", 0.58, 0.27),
                ("7E4161", "B9699E", 0.61, 0.274),
                ("6F4266", "A579AD", 0.62, 0.279),
                ("593F65", "9E71BD", 0.49, 0.561),
                ("ADA4B3", "E4C8CC", 0.616, 0.421),
            )
        )
    ]
    for i in range(3):
        a = tau * i / 3 + 0.236
        d = V((cos(a), sin(a), 0))
        v0 = d * 11.3 * c
        v1 = d * 12.0 * c
        b.rod(d * 64.5 * c, v1 + Z * (99 * c), 3.5 * c, concrete, 3.5 * c, n=26)
        b.rod(v0, v0 + Z * (288 * c), 4.49 * c, concrete, 4.49 * c, n=30)
        f = (d * 63.9) * c
        b.lathe(
            f, [(5.38 * c, -0.4 * c), (5.38 * c, 1.366 * c), (4.71 * c, 2.67 * c)], ring, n=16, cap=True
        )
        for k in range(1, 11):
            u = k / 11
            p = (d * 64.5 * c).lerp(v1 + Z * 99 * c, u)
            q = (d * 64.5 * c).lerp(v1 + Z * 99 * c, u + 0.023)
            b.rod(p, q, 3.501 * c, ring, n=19)
        for z in (112, 154, 204, 239, 278):
            b.rod(v0 + Z * (z * c), v0 + Z * ((z + 1.842) * c), 4.57 * c, ring, n=18)
            b.rod(v0 + Z * ((z + 1.842) * c), v0 + Z * ((z + 2.381) * c), 4.61 * c, concrete, n=18)
        for z in (134, 176, 215, 251):
            g = v0 + d * 3.08 * c + Z * (z * c)
            b.box(g, (2.3 * c, 0.52 * c, 7.3 * c), violet)
            if i != 1:
                b.rod(g - Z * 2.18 * c, g + Z * 2.71 * c, 0.295 * c, orchid, n=8)
        facade_spot(
            root,
            "Pearl · lavender leg uplight",
            tuple(d * 68 * c + Z * 0.81),
            tuple(d * 34 * c + Z * 31 * c),
            54000,
            "A37BF9",
            31,
            1.84,
        )
        b.rod(v0 * 0.918 + Z * (276 * c), v0 * 0.16 + Z * (343 * c), 3.073 * c, concrete, 2.82 * c, n=20)
        b.rod(v0 * 0.962 + Z * (277 * c), v0 * 0.196 + Z * (338 * c), 0.52 * c, ring, 0.47 * c, n=6)
    # Dimensions at set scale derived from the two principal balls and upper Space Capsule.
    # Mount spacing is slightly compressed to preserve the storyboard's silhouette.
    for si, (center, r) in enumerate(((93, 25), (273, 22.5), (342.5, 7))):
        R = r * c
        mid = Z * (center * c)
        n, rows = (58, 26) if si < 2 else (34, 16)

        def point(j, k, bias=0):
            u = tau * (j + 0.5 * (k % 2)) / n
            v = pi * (-0.497 + 0.994 * k / rows)
            return mid + V((cos(u) * cos(v), sin(u) * cos(v), sin(v))) * (R + bias)

        for j in range(rows):
            for k in range(n):
                a, p, q, d = (point(k, j), point(k + 1, j), point(k + 1, j + 1), point(k, j + 1))
                tone = 0.5 + 0.5 * cos(tau * k / n + 0.56 + 0.3 * cos(j * pi / rows))
                if j < rows * 0.20:
                    m = candy[5 if si == 0 else 4]
                elif j >= rows * 0.69:
                    m = candy[1 if tone < 0.40 else 2 if tone < 0.79 else 3]
                else:
                    m = candy[0 if tone < 0.36 else 2 if tone < 0.72 else 3]
                faces = [(a, p, q), (q, d, a)] if j % 2 else [(a, p, d), (d, p, q)]
                for k0, tri in enumerate(faces):
                    b.poly(tri, candy[4] if k % 17 == 0 and j in (8, 9) and k0 else m, True)
                # Fine (not high-contrast neon) load-bearing triangles.
                if j > 1 and j % 2 == 0:
                    b.rod(a, d, 0.071 * c, gaskets, n=4, cap=False)
                    b.rod(a, q, 0.053 * c, gaskets, n=4, cap=False)
        for bp, thickness in ((-0.39, 0.055), (-0.192, 0.083), (0.056, 0.098), (0.34, 0.044)):
            z = bp * R
            r2 = (R**2 - z * z) ** 0.5
            b.rod(
                mid + Z * (z - R * thickness * 0.5),
                mid + Z * (z + R * thickness * 0.5),
                r2 + 0.098 * c,
                tinted if bp in (-0.39, 0.34) else ring,
                n=n,
            )
            for k in range(n):
                a = k * tau / n
                d = V((cos(a), sin(a), 0))
                if (k + si) % 5 not in (1, 2, 3):
                    b.path(
                        arc(
                            mid + Z * (z + 0.011 * c),
                            X * (r2 + 0.118 * c),
                            Y * (r2 + 0.118 * c),
                            a + 0.018,
                            a + tau / n - 0.015,
                            3,
                        ),
                        0.063 * c,
                        balcony if bp in (-0.192, 0.056) else orchid,
                        n=4,
                        cap=False,
                    )
        if si != 2:
            for z in (-0.58, 0.15, 0.48):
                rr = (R**2 - (R * z) ** 2) ** 0.5 + 0.13 * c
                b.path(arc(mid + Z * (z * R), X * rr, Y * rr, n=96), 0.081 * c, ring, n=4)
    # Separate elevator pods stagger their heights. Central utilities remain below the capsule.
    for j, z in enumerate((153, 187, 220)):
        for i in range(3):
            a = tau * i / 3 + 0.236
            d = V((cos(a), sin(a), 0))
            q = d * 14.7 * c + Z * ((z + (j % 2) * i * 4) * c)
            b.ball(q, (3.56 * c, 3.59 * c, 3.87 * c), candy[(j + i) % 4], 19, 12)
            b.path(arc(q, X * 3.55 * c, Y * 3.55 * c, n=25), 0.082 * c, ring, n=5)
            b.rod(q - d * 3.12 * c, q - d * 7.21 * c, 0.404 * c, concrete, n=8)
    rotor = [
        (337, 4.1),
        (351, 3.87),
        (366, 3.32),
        (374, 2.41),
        (396, 1.88),
        (413, 1.74),
        (427, 1.09),
        (451, 0.78),
        (467, 0.32),
    ]
    b.lathe((0, 0, 0), [(r * c, h * c) for h, r in rotor], ring, n=19, cap=True)
    for j in range(7):
        u = j / 7
        z = (355 + 95 * u) * c
        r = (3.9 - 3.21 * u) * c
        b.rod(Z * (z - 1.034 * c), Z * (z + 1.034 * c), r + 0.198 * c, gaskets, n=16)
        if j not in (1, 4):
            b.ball(Z * (z + 0.889 * c) + Y * r, 0.599 * c, infrared, 10, 6)
        for k in (0, 1, 2):
            a = k * tau / 3
            d = V((cos(a), sin(a), 0))
            b.rod(Z * z + d * r * 0.91, Z * (z + 7.71 * c) + d * r * 1.03, 0.087 * c, ring, n=5)
    b.ball(Z * 467.589 * c, 0.619 * c, infrared, n=10)
    b.build()
    facade_area(root, "Pearl · lower violet wash", (-25, -36, 29), (0, 0, 43), 49000, "AD73EE", 21, 12)
    facade_area(root, "Pearl · cool stem falloff", (16, -42, 88), (0, 0, 106), 99000, "7D91FF", 17, 42)
    facade_area(
        root,
        "Pearl · reflected pink upper lantern",
        (-26, -20, 139),
        (0, 0, 129),
        21000,
        "EC8FC7",
        16,
        11,
    )
    return root


def jin_mao(parent, location, height=205, base_w=28, col=None):
    root = pivot("JinMaoTower", parent, location, col)
    b = Batch("Jin Mao · octagonal tiers, stainless fins and stepped crown", root, col)
    silver = glass("Jin Mao · mullions", "938576", "C0A67C", 0.45, 0.266)
    darker = glass("Jin Mao · cross-axial indent", "545E64", "889AAB", 0.373, 0.341)
    panel = glass("Jin Mao · glass", "526171", "91A4B4", 0.421, 0.276)
    warm = lit("FFD28D", 2.65)
    suite = lit("DAB385", 1.21)
    white = lit("F3DABA", 0.77)
    rng = Random(8642)

    def plan(radius, z):
        return [
            V((x * radius, y * radius, z))
            for x, y in (
                (-0.654, -1),
                (0.654, -1),
                (1, -0.654),
                (1, 0.654),
                (0.654, 1),
                (-0.654, 1),
                (-1, 0.654),
                (-1, -0.654),
            )
        ]

    h = 0
    ranges = [0.258, 0.126, 0.092, 0.078, 0.068, 0.054, 0.044, 0.037, 0.032, 0.028, 0.025]
    for i, ratio in enumerate(ranges):
        th = height * ratio
        width = base_w * 0.5 * (1 - 0.63 * (i / (len(ranges) - 1)) ** 0.93)
        L = plan(width, h)
        U = plan(width * 0.997, h + th)
        b.rings([L, U], panel, soft=False, cap=True)
        for j in range(8):
            a, c = L[j], L[(j + 1) % 8]
            front = (c - a).cross(Z).normalized()
            wset = (c - a).length
            lead = (c - a).normalized()
            count = 7 if j % 2 == 0 else 4
            floors = max(2, int(th / 2.10))
            for f in range(floors):
                y = f * th / floors
                for k in range(count):
                    m = (
                        suite
                        if (j + i + f // 3) % 9 in (1, 2) and 1 < k < 5
                        else white
                        if rng.random() < 0.033
                        else darker
                        if k % 3
                        else panel
                    )
                    p = (
                        a
                        + lead * wset * (k + 0.11) / count
                        + front * 0.041
                        + Z * (y + th * 0.16 / floors)
                    )
                    off = lead * wset * 0.783 / count
                    over = Z * th * 0.574 / floors
                    b.poly([p, p + off, p + off + over, p + over], m)
                if f % 2 == 1:
                    b.rod(
                        a + front * 0.089 + Z * (y + 0.092),
                        c + front * 0.089 + Z * (y + 0.092),
                        0.052,
                        silver,
                        n=4,
                        cap=False,
                    )
            for k in range(count + 1):
                p = a + lead * wset * k / count + front * 0.066
                b.beam(p, p + Z * th, 0.067 if k % 2 else 0.159, silver, 0.083)
            for k in (0.0, 0.148, 0.846):
                p = a + (c - a) * k + front * 0.163
                b.beam(p + Z * 0.144, p + Z * (th - 0.524), 0.271 if j % 2 else 0.347, silver, 0.191)
                if k == 0.0 and i < 10:
                    b.rod(
                        p + Z * 0.761,
                        p + Z * (th - 0.464),
                        0.106,
                        warm if j in (0, 1, 7) and (i + j) % 5 != 3 else silver,
                        n=5,
                    )
                b.beam(
                    p + Z * (th - 0.885),
                    p - front * 0.321 + Z * (th + height * 0.0081),
                    0.233,
                    white,
                    0.218,
                )
        for off, f, material in (
            (-0.733, 1.023, darker),
            (-0.331, 1.078, silver),
            (0.01, 1.079, warm if i % 2 == 1 or i == 0 else white),
        ):
            rr = plan(width * f, h + th + off)
            b.path(rr + [rr[0]], 0.139 if off < 0 else 0.118, material, n=5)
        h += th
    top = height - h
    for t in range(6):
        w = base_w * 0.087 * (1 - t * 0.141)
        b.rings(
            [plan(w, h + t * top * 0.079), plan(w * 0.922, h + (t + 1) * top * 0.079)],
            silver,
            soft=False,
            cap=True,
        )
    b.rod(Z * (h + 0.418 * top), Z * height, 0.44, silver, 0.098, n=13)
    for j in range(9):
        z = h + (0.478 + 0.051 * j) * top
        b.rod(Z * z, Z * (z + 0.101), max(0.073, 0.277 - 0.023 * j), warm, n=7)
    b.ball(Z * height, 0.077, lit("FFAA6F", 2.46), 8)
    b.build()
    facade_area(
        root,
        "Jin Mao · amber light returns from podium roof",
        (-18, -28, 18),
        (0, 0, 65),
        35900,
        "FFCC88",
        14,
        24,
    )
    facade_area(
        root, "Jin Mao · warmer stepped crown", (-16, -27, 160), (0, 0, 145), 24700, "FFCD94", 16, 48
    )
    return root


def swfc(parent, location, height=238, width=32, col=None):
    root = pivot("SWFC", parent, location, col)
    b = Batch("SWFC · weather skin, inclined chamfers and skybridge through-opening", root, col)
    skins = [
        glass("SWFC · facade %d" % i, c, "83B1C4", a, p)
        for i, (c, a, p) in enumerate(
            (
                ("426D84", 0.52, 0.245),
                ("547D91", 0.532, 0.282),
                ("35576F", 0.413, 0.248),
                ("345D6E", 0.485, 0.292),
            )
        )
    ]
    steel = glass("SWFC · aluminium reveals", "6E8795", "A3B8C6", 0.579, 0.27)
    light = lit("86D5EF", 1.95)
    rim = lit("76D6F6", 1.68)
    joints = glass("SWFC · slab ends", "365869", "93ABB5", 0.394, 0.358)
    suites = [
        lit(c, s) for c, s in (("BED3DC", 0.64), ("8FBBC7", 0.531), ("DACEB4", 0.51), ("C5D2D6", 0.286))
    ]
    rng = Random(7024)
    w = width * 0.50

    def plan(f):
        radius = w * (1 - 0.29 * f)
        depth = w * (0.83 - 0.46 * f)
        cut = radius * (0.09 + 0.19 * f)
        return [
            V((x, y, f * height))
            for x, y in (
                (-radius + cut, -depth),
                (radius - cut, -depth),
                (radius, -depth + cut * 0.48),
                (radius, depth - cut * 0.48),
                (radius - cut, depth),
                (-radius + cut, depth),
                (-radius, depth - cut * 0.48),
                (-radius, -depth + cut * 0.48),
            )
        ]

    neck = 0.806
    brow = 0.939
    floors = 94
    for j in range(8):
        for i in range(floors):
            a = neck * i / floors
            c = neck * (i + 1) / floors
            p = plan(a)
            q = plan(c)
            A, C = p[j], p[(j + 1) % 8]
            B, D = q[j], q[(j + 1) % 8]
            b.poly([A, C, D, B], skins[(j + 2) % 4])
            n = (C - A).cross(Z).normalized()
            # Visually quiet thin bands, not square tiles. Occupied suites form elongated rooms.
            if i % 2 == 0:
                b.rod(A + n * 0.037, C + n * 0.037, 0.038, joints, n=4, cap=False)
            if j % 2 == 0 and i % 3:
                for k in range(2):
                    u = (0.134 if not k else 0.658) + 0.04 * cos((j + i * 0.093) * 1.5)
                    if (i // 3 + j + k) % 6 not in (2, 3) or rng.random() > 0.72:
                        continue
                    A0 = A.lerp(C, u) + n * 0.045 + Z * 0.48
                    C0 = A.lerp(C, u + 0.194) + n * 0.045 + Z * 0.48
                    b.poly(
                        [A0, C0, C0 + Z * 0.38, A0 + Z * 0.38], suites[(i // 8 + k + j) % len(suites)]
                    )
        for k in range(1, 8 if not j % 2 else 3):
            i = k / (8 if not j % 2 else 3)
            A = plan(0)
            C = plan(neck)
            b.rod(
                A[j].lerp(A[(j + 1) % 8], i), C[j].lerp(C[(j + 1) % 8], i), 0.065, steel, n=5, cap=False
            )
        b.rod(plan(0)[j], plan(neck)[j], 0.129, steel, n=6, cap=False)
        if j in (0, 1, 4, 5):
            a = plan(0.12)[j]
            bb = plan(neck)[j]
            offset = V((0.098 if a.x > 0 else -0.098, 0.079 if a.y > 0 else -0.079, 0))
            b.rod(a + offset, bb + offset, 0.086, light, n=5, cap=False)

    n = plan(neck)
    r = plan(brow)
    T = plan(1.0)
    end_h = height * brow
    start_h = height * neck
    for s in (-1, 1):
        q = s * 1
        # The slanted structural arms do not fill the void, including from oblique views.
        for side in (-1, 1):
            y0 = side * abs(n[0].y)
            y1 = side * abs(r[0].y)
            A = V((q * 0.419 * w, y0, start_h))
            B = V((q * 0.516 * w, y1, end_h))
            C = V((q * 0.756 * w, y0, start_h))
            D = V((q * 0.716 * w, y1, end_h))
            E = V((q * 0.713 * w, side * abs(T[0].y), height))
            b.poly([A, C, D, B], skins[0 if s > 0 else 2])
            b.rod(A - Y * side * 0.001, B + Y * side * 0.003, 0.162, rim if side == -1 else steel, n=6)
            for u in (0.18, 0.47, 0.67, 0.91):
                b.rod(A.lerp(C, u), B.lerp(D, u), 0.044, steel, n=5)
            b.rod(C, D, 0.114, steel, n=6)
            b.rod(D, E, 0.096, steel, n=6)
        b.rings(
            [
                [
                    (q * x, y, z)
                    for x, y, z in (
                        (0.419 * w, -abs(n[0].y), start_h),
                        (0.419 * w, abs(n[0].y), start_h),
                        (0.756 * w, abs(n[0].y), start_h),
                        (0.756 * w, -abs(n[0].y), start_h),
                    )
                ],
                [
                    (q * x, y, z)
                    for x, y, z in (
                        (0.516 * w, -abs(r[0].y), end_h),
                        (0.516 * w, abs(r[0].y), end_h),
                        (0.716 * w, abs(r[0].y), end_h),
                        (0.716 * w, -abs(r[0].y), end_h),
                    )
                ],
            ],
            skins[3],
            cap=True,
        )
    b.rings([r, plan(0.951), plan(0.982), T], skins[1], cap=True)
    for f in (neck - 0.008, brow + 0.004, 0.952, 0.987):
        ring = plan(f)
        ring = [p + V((0, 0, 0.137)) for p in ring]
        b.path(
            ring + [ring[0]], 0.147 if f > 0.92 else 0.113, light if f in (0.952, 0.987) else steel, n=6
        )
    for s in (-1, 1):
        y = s * abs(r[0].y)
        for k in range(12):
            x = w * (k / 11 - 0.5) * 0.685
            b.rod((x, y, end_h + 0.215), (x, y, end_h + 1.9), 0.069, steel, n=6)
    b.build()
    facade_area(
        root, "SWFC · off-axis cool gradient", (-29, -44, 143), (-2, 0, 156), 19500, "77ADC9", 16, 87
    ).data.specular_factor = 0.27
    facade_area(root, "SWFC · secondary chamfer", (36, -3, 102), (0, 0, 112), 16600, "9BCFCE", 11, 71)
    return root
