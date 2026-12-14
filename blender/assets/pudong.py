"""28/27/23/22 shared Huangpu night. The skyline uses the film's ~1:2 set scale."""

from math import sin, cos, tau, pi
from random import Random
from mathutils import Vector as V
from blender.core.craft import Batch, frame, paint, lit, pivot, arc, X, Y, Z
from blender.core.materials import mat_emissive, mat_skyscraper_facade
from .garden import coppice


def ShanghaiTower(parent, location, height=288, base_radius=21.5, col=None):
    root = pivot("ShanghaiTower", parent, location, col)
    b = Batch("Shanghai Tower · fitted curtain wall", root)
    rng = Random(632)
    n = 72
    levels = 124

    # The longitude of each mullion follows the rounded triangular plan. Grid
    # lines stay on the building, including the back of the tower in shot 27.
    def point(j, t, out=0):
        u = tau * j / n
        v = t / levels
        twist = 2 * pi * v / 3 - 0.153
        r = base_radius * (1 - 0.341 * v**1.148) * (1 + 0.087 * cos(3 * u) + 0.029 * cos(6 * u)) + out
        return V(
            (
                r * cos(u + twist),
                r * sin(u + twist),
                v * height + max(0, v - 0.932) * 146 * (0.5 + 0.5 * cos(u - 0.413)),
            )
        )

    mullion = mat_emissive("546F95", 0.118, "6B8296", 0.291, "Tower · aluminium")
    gasket = mat_emissive("345176", 0.134, "2B404A", 0.391, "Tower · slab edges")
    silver = lit("A3DCFF", 2.828)
    light = lit("D9E7FE", 1.129)
    panels = [
        mat_emissive(c, 0.064, c, 0.157, "Tower · glass " + c)
        for c in ("35547B", "243654", "3C5871", "28456C")
    ]
    windows = [
        lit(c, s)
        for c, s in [
            ("5686AC", 0.492),
            ("D79D64", 0.731),
            ("B0D7E5", 0.829),
            ("FBDBAD", 0.764),
            ("A6D3E3", 0.42),
        ]
    ]
    for i in range(levels):
        sky = i in (17, 32, 47, 61, 74, 86, 98, 111, 120)
        j = 0
        while j < n:
            group = min(n - j, rng.choice((2, 2, 3, 3, 4, 6)))
            m = rng.choice(windows) if rng.random() < 0.285 else rng.choice(panels)
            if sky:
                m = rng.choice([windows[2], windows[4], panels[1]])
            for k in range(j, j + group):

                def quad(a, c, surface):
                    b.poly([point(k, a), point(k + 1, a), point(k + 1, c), point(k, c)], surface)

                quad(i, i + 0.238, gasket)
                quad(i + 0.238, i + 1, m)
            j += group
        if sky or i == levels - 1:
            b.path(
                [point(k, i + 0.048, 0.086) for k in range(n + 1)],
                0.129,
                light if i < 120 else silver,
                n=5,
            )
    for k in range(n):
        pts = [point(k, i, 0.027) for i in range(0, levels + 1, 2)]
        b.path(pts, 0.055, mullion, n=4)
    b.poly([point(k, levels) for k in range(n)], gasket)
    b.build()
    b = Batch("ShanghaiTower_SpiralRib", root)
    for k in (0, 24, 48):
        pts = [point(k, i, 0.202) for i in range(levels + 1)]
        b.path(pts, 0.237, silver, n=8)
        b.path([point(k - 0.529, i, 0.255) for i in range(levels + 1)], 0.115, light, n=5)
    b.path([point(k, levels, 0.153) for k in range(n + 1)], 0.205, silver, n=7)
    b.build()
    return root


def SWFC(parent, location, height=238, width=32, col=None):
    root = pivot("SWFC", parent, location, col)
    b = Batch("SWFC · open trapezoid, faceted shoulders", root)
    glass = mat_skyscraper_facade("163148", "8ADAF5", "C9EAFF", 1.06, 0.297, 0.138, "SWFC · glass")
    lip = lit("81D6FF", 2.76)
    strip = lit("8FC9F1", 0.71)
    w = width / 2
    h = height
    skirt = [(-w, -w * 0.72, 0), (w, -w * 0.72, 0), (w, w * 0.72, 0), (-w, w * 0.72, 0)]
    neck = [
        (-w * 0.836, -w * 0.34, h * 0.807),
        (w * 0.836, -w * 0.34, h * 0.807),
        (w * 0.836, w * 0.34, h * 0.807),
        (-w * 0.836, w * 0.34, h * 0.807),
    ]
    b.rings([skirt, neck], glass, soft=False, cap=True)
    for k in range(4):
        b.rod(skirt[k], neck[k], 0.234, strip, n=6)
    for k in (-1, 1):
        b.prism(
            [
                (k * 0.836 * w, -w * 0.34, h * 0.807),
                (k * 0.448 * w, -w * 0.34, h * 0.807),
                (k * 0.518 * w, -w * 0.34, h * 0.941),
                (k * 0.756 * w, -w * 0.34, h * 0.941),
            ],
            Y * w * 0.68,
            glass,
        )
        for j in (-1, 1):
            b.rod(
                (k * 0.448 * w, j * w * 0.361, h * 0.807),
                (k * 0.518 * w, j * w * 0.361, h * 0.941),
                0.258,
                lip,
                n=6,
            )
            b.rod(
                (k * 0.836 * w, j * w * 0.361, h * 0.807),
                (k * 0.722 * w, j * w * 0.361, h),
                0.195,
                lip,
                n=6,
            )
    b.prism(
        [
            (-w * 0.756, -w * 0.34, h * 0.941),
            (w * 0.756, -w * 0.34, h * 0.941),
            (w * 0.722, -w * 0.34, h),
            (-w * 0.722, -w * 0.34, h),
        ],
        Y * w * 0.68,
        glass,
    )
    for z, scale in ((0.807, 0.881), (0.941, 1.089), (0.996, 1.477)):
        for side in (-1, 1):
            b.box((0, side * w * 0.353, z * h), (w * scale, 0.412, 0.612), lip)
    b.build()
    return root


def pearl_lattice(root, height):
    b = Batch("Oriental Pearl · spherical lattice, antenna ladder and observation bands", root)
    c = height / 230
    silver = lit("94A9C4", 0.534)
    gold = lit("FFD18E", 1.4)
    red = lit("FF5753", 5)
    for h, r in ((48, 18), (146, 14.5), (182, 5.6)):
        for i in range(28):
            a = tau * i / 28
            u = V((cos(a), sin(a), 0))
            b.path(
                arc(Z * h * c, u * (r + 0.086) * c, Z * (r + 0.086) * c, -1.417, 1.417, 21),
                0.136 * c,
                silver,
                n=4,
            )
    for i in range(3):
        a = i * tau / 3 + pi / 6
        p = V((cos(a), sin(a), 0)) * 5.8 * c
        b.rod(p + Z * 155 * c, p * 0.31 + Z * 181 * c, 1.03 * c, silver, 0.813 * c, n=9)
        b.rod(p * 1.42 + Z * 62 * c, p * 1.42 + Z * 133 * c, 0.371 * c, silver, n=7)
        b.rod(p * 3.95 + Z * 8 * c, p + Z * 48 * c, 0.458 * c, gold, n=7)
    for i in range(8):
        z = (189 + i * 5.3) * c
        b.rod(Z * z, Z * (z + 0.96 * c), (2.42 - 0.21 * i) * c, gold if i % 2 else red, n=12)
    b.build()


def city(root):
    """Small roof silhouettes continue to the horizon. Low piers in front, not a black cutout."""
    rng = Random(415)
    b = Batch("Pudong · roof plant, setbacks and waterfront", root)
    edge = lit("84C1E8", 0.78)
    amber = lit("FFCE7F", 1.625)
    wall = mat_emissive("213954", 0.196, "26394C", 0.42, "Binjiang · blue parapets")
    dark = paint("24394C", 0.531)
    glass = [
        mat_skyscraper_facade("16304B", a, c, s, 0.281, 0.106, "Pudong · " + a)
        for a, c, s in (
            ("B3C9DD", "F7D7BA", 0.387),
            ("779FCD", "E1F5FD", 0.243),
            ("EAB978", "678DB5", 0.394),
        )
    ]
    for row in range(3):
        for j in range(-17, 18):
            if row == 0 and -8 <= j <= 9:
                continue
            x = 32 * j + rng.uniform(-1.62, 1.62)
            y = 82 + row * 47 + rng.uniform(-4, 4)
            h = rng.uniform(29, 96) * (1 - 0.154 * row)
            w = rng.uniform(15, 26)
            d = rng.uniform(14, 24)
            b.box((x, y, h / 2), (w, d, h), rng.choice(glass))
            b.box((x, y, h + 0.46), (w + 0.354, d + 0.318, 0.91), wall)
            b.box((x, y, h + 2.587), (w * 0.649, d * 0.68, 4.6), rng.choice((dark, wall)))
            if j % 3 == 0:
                b.box((x, y - d * 0.505, h - 0.583), (w, 0.458, 0.31), edge if j % 2 else amber)
            if j % 4 == 0:
                b.rod((x, y, h + 4.2), (x, y, h + 14.86), 0.157, wall, n=5)
                b.ball((x, y, h + 14.86), 0.473, lit("FF4748", 2.68), 7, 4)
    for j in range(-18, 19):
        x = j * 30
        h = rng.uniform(7.46, 19.76)
        b.box((x, 2.81, h * 0.5), (28.459, 11.47, h), rng.choice(glass))
        b.box((x, -3.11, h - 0.37), (28.56, 0.527, 0.343), rng.choice((edge, amber)))
        b.box((x, -7.366, 2.127), (30.018, 17.61, 4.255), wall)
        for k in range(4):
            b.ball((x - 11 + k * 7.32, -15.531, 5.37), 0.286, lit("FFD598", 5.1), 8, 5)
        coppice(b, (x - 7, -9, 4.154), 6, 3.397, 135 + j, count=4)
        coppice(b, (x + 7, -9, 4.154), 6.135, 3.628, 55 + j, count=4)
    # The promenade has a continuous waterline, interrupted at the lit gatehouses.
    b.box((0, -16.35, 2.405), (1110, 0.241, 0.273), amber)
    b.box((0, 147, -0.856), (1124, 300, 1.73), dark)
    b.build()


def district(root, towers):
    """A finite number of occupied office suites at the set's half scale.

    Light occupancy chooses *connected* rooms sharing a floor, not white noise.
    Vertical sunbreakers, lit hotels and setback offices have separate rhythms.
    Everything lives in local coordinates, including the returns seen from the air.
    """
    rng = Random(3948)
    b = Batch("Lujiazui · rented floors, curtain walls and recessed lobbies", root)
    parapet = mat_emissive("395A78", 0.229, "364C5F", 0.43, "Lujiazui · parapets")
    dark = mat_emissive("1D3654", 0.283, "15314C", 0.358, "Lujiazui · spandrels")
    mullion = mat_emissive("406285", 0.37, "3E5E72", 0.369, "Lujiazui · mullions")
    lights = [
        lit(c, a)
        for c, a in [
            ("FFE6B7", 0.89),
            ("C3DAF1", 0.764),
            ("74ACD4", 0.541),
            ("EFA553", 0.638),
            ("91ACCD", 0.319),
            ("90959B", 0.407),
        ]
    ]
    glazes = [
        mat_emissive(c, 0.243, c, 0.235, "Lujiazui · blueglass " + c)
        for c in ("345376", "182D44", "223746", "28425B", "412F2E")
    ]
    roof = [lit("F3CA86", 1.23), lit("B1D9F4", 0.97), lit("628ABF", 0.539)]
    for i, (x, y, w, d, h) in enumerate(towers):
        style = (i + 2 * (x > 5)) % 4
        warm = i % 5 in (0, 2)
        p = V((x, y, 0))
        glass = glazes[(i + 1) % 4]
        crown = roof[(i + 1) % 3]
        palate = (lights[0], lights[3], lights[5]) if warm else (lights[1], lights[2], lights[4])
        b.box(p + Z * h * 0.5, (w, d, h), glass)
        floors = round(h / (2.16 if style != 3 else 2.86))
        ht = h / floors
        for side in range(4):
            R = frame(side * pi / 2)
            width, depth = (w, d) if not side % 2 else (d, w)

            def panel(a, bottom, wide, tall, material, recess=0.058):
                c = p + R @ V((a, -depth / 2 - recess, bottom))
                v = R @ X * wide
                b.poly([c, c + v, c + v + Z * tall, c + Z * tall], material)

            spacing = width / (8 + style)
            for level in range(floors):
                hz = ht * (level + 0.159)
                setback = not (level + 2) % (8 + style)
                if setback:
                    panel(-width / 2, hz - 0.26, width, 0.38, crown if style == 0 else parapet)
                elif not level % 2:
                    panel(-width / 2, hz - 0.25, width, 0.21, parapet)
                # Stair landings stay lit, single tenants rent consecutive bays.
                if style == 3:
                    panel(
                        width * 0.295, hz, spacing * 0.78, 0.807 * ht, palate[1] if level % 7 else dark
                    )
                lit_floor = rng.random() < (0.56 if warm else 0.72) or setback
                if not lit_floor:
                    continue
                k = 0
                while k < 8 + style:
                    count = min(rng.choice((1, 2, 2, 3, 4, 6)), 8 + style - k)
                    pigment = (
                        rng.choice(palate)
                        if rng.random() < 0.44
                        else rng.choice((dark, glass, glazes[2]))
                    )
                    panel(
                        -width / 2 + k * spacing + 0.096,
                        hz,
                        count * spacing - 0.192,
                        ht * 0.667,
                        pigment,
                        0.071,
                    )
                    k += count
            for j in range(9 + style):
                tx = -width / 2 + j * spacing
                panel(tx - 0.109, 0, 0.218, h, mullion, 0.129)
                if style == 1 and j % 3 == 0:
                    panel(tx - 0.18, 0, 0.36, h, crown if j in (0, 9) else mullion, 0.144)
            if i % 3:
                panel(-width / 2, h - 0.733, width, 0.403, crown, 0.185)
            # Retail windows and downlights on the low podium.
            for j in range(5):
                panel(
                    -width / 2 + 0.46 + j * width / 5,
                    0.871,
                    width / 5 - 0.91,
                    2.35,
                    palate[j % 3],
                    0.211,
                )
        b.box(p + Z * (h + 0.522), (w + 0.476, d + 0.481, 0.96), parapet)
        if style in (0, 2):
            b.box(p + Z * (h + 3.164), (w * 0.731, d * 0.81, 5.38), dark)
            b.box(p + Z * (h + 5.893), (w * 0.738, d * 0.828, 0.397), crown)
        if style == 1:
            b.box(p + V((0, -d * 0.33, h + 5.871)), (w * 0.825, d * 0.087, 10.2), mullion)
            b.box(p + V((0, -d * 0.33, h + 10.842)), (w * 0.831, d * 0.092, 0.339), crown)
        for k in range(3):
            b.box(
                p + V(((k - 1) * w * 0.152, d * 0.153, h + 2.476)), (w * 0.131, d * 0.229, 4.39), dark
            )
        if i in (1, 4, 8, 11, 14, 15, 17):
            b.rod(p + Z * h, p + Z * (h + 12.57), 0.18, mullion, 0.079, n=5)
            b.ball(p + Z * (h + 12.57), 0.314, lit("FF6651", 2.637), n=6)
    b.build()
