"""13–14 · One set of terraces gives way to another. Both are inhabited."""

from math import cos, sin, pi, tau
from random import Random
from mathutils import Vector as V
from blender.core.craft import Batch, pivot, arc, cubic, X, Y, Z, lit, paint, schedule, locate
from blender.core.surfacing import masonry, surface
from blender.core.camera import create_cinema_camera
from blender.core.lighting import add_light, setup_act_lighting
from blender.assets.garden import tree, blade, coppice, foliage
from blender.assets.people import stride, grip
from blender.assets.bike_rider import build_commuter_figure
from blender.assets.streets import lettering, city_block
from .canals import water, high_cloud


def noon(scene):
    setup_act_lighting(scene, 3, sun_azimuth_deg=98, enable_volume=False)
    for n in scene.world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs["Strength"].default_value = 0.427
        elif n.type == "TEX_SKY":
            n.sun_disc = False
    high_cloud(scene, 0.834)
    add_light("River · hard white rim", "SUN", (0, 0, 136), (59, 0, -38), 4.39, "FFE8C4", 1.12)
    water(scene, "1E4148", extent=879)


def ferry(scene):
    noon(scene)
    rng = Random(613)
    blue = surface("Liner · lower hull", "182C43", "paint", 0.29, 0.24)
    white = surface("Liner · topsides", "E6E3D9", "paint", 0.32, 0.13)
    pale = paint("F3F0E5", 0.35, 0.11)
    brass = paint("BF914A", 0.22, 0.56)
    orange = surface("Capsule · orange", "CA5721", "paint", 0.38, 0.17)
    iron = surface("Terminal · steel", "445460", "steel", 0.29, 0.6)
    lines = surface("Hawser", "C7B69B", "silk", 0.68, scale=0.014)
    glass = [paint(c, 0.17, 0.54) for c in ("162E40", "294757", "152D3A", "395E69", "41626B")]
    b = Batch("Wusong · faired bow, hull plating and promenade decks")

    # Longitudinal stations. Beam shrinks and the stem rakes forward at the bow.
    def station(s, z, off=0):
        w = 15.7 * (1 - (1 - s) ** 3.2)
        x = -69 + 97 * s + max(0, 14 - z) * 0.546 * (1 - s) ** 4
        return V((x, 81.0 - w * (0.886 + 0.114 * min(1, z / 14)) - off, z))

    for z0, z1, c in [
        (-5.32, 1.33, "75372E"),
        (1.33, 6.62, blue),
        (6.62, 7.14, brass),
        (7.14, 7.4, blue),
        (7.40, 14.11, white),
    ]:
        for k in (-1, 1):
            rows = []
            for z in (z0, 0.5 * (z0 + z1), z1):
                row = [station(j / 52, z) for j in range(53)]
                row.append(row[-1] + X * 98)
                for p in row:
                    p.y = 81 + k * (81 - p.y)
                rows.append(row)
            b.rings(rows, c, loop=False)
    hull = [station(j / 52, 14.1) for j in range(53)]
    hull.extend([hull[-1] + 98 * X, hull[-1] + 98 * X + 31.4 * Y])
    hull += [V((p.x, 162 - p.y, p.z)) for p in reversed(hull[:53])]
    b.poly(hull, white)
    for z in (9.18, 12.26):
        for i in range(59):
            s = 0.128 + i * 0.0144
            p = station(s, z, 0.08)
            tangent = (station(s + 0.001, z) - p - Y * 0.08).normalized()
            out = tangent.cross(Z).normalized()
            b.rod(p, p + out * 0.149, 0.457, pale, n=14)
            b.rod(p + out * 0.151, p + out * 0.191, 0.354, rng.choice(glass), n=15)
    for z in (14.22, 14.71, 15.19):
        b.path([station(i / 60, 14.0, 0.04) + Z * (z - 14) for i in range(61)], 0.049, pale)
    for i in range(72):
        p = station(i / 72, 14)
        b.rod(p, p + Z * 1.2, 0.047, pale, n=6)
    b.rod((-65.2, 81, 14), (-65.2, 81, 23.5), 0.15, pale, 0.055, 10)
    b.rod((-65.2, 79.3, 20.8), (-65.2, 82.7, 20.8), 0.071, iron, n=8)
    b.rod((-65.2, 81, 22), (-48, 81, 26), 0.036, iron, n=5)
    # Seven stepped decks with balcony dividers, glass returns and recessed cabin doors.
    for deck in range(7):
        x0 = (-47, -44.5, -42, -39, -37, -33, -30)[deck]
        z = 14.11 + 3.144 * deck
        front = 65.7 + deck * 0.462
        b.box(((105 + x0) / 2, 81, z + 0.126), (105 - x0, 2 * (81 - front), 0.269), pale)
        b.box(((106 + x0) / 2, 81, z + 1.654), (102 - x0, 2 * (79.18 - front), 2.95), white)
        for j in range(44):
            x = x0 + 2.89 + j * 3.129
            if x > 93:
                break
            pane = rng.choice(glass)
            b.box((x, front + 1.733, z + 1.517), (2.58, 0.26, 2.244), pane)
            b.box((x - 0.282, front + 1.573, z + 1.517), (0.072, 0.108, 2.28), pale)
            b.box((x, front + 1.579, z + 2.373), (2.58, 0.111, 0.075), pale)
            b.box((x - 1.47, front + 0.856, z + 1.45), (0.123, 1.607, 2.45), white)
            b.box((x, front + 0.06, z + 0.789), (3.15, 0.101, 0.95), paint("456872", 0.23, 0.43))
            b.box((x, front - 0.018, z + 1.273), (3.19, 0.084, 0.079), "B69465")
            b.box((x - 1.43, front - 0.005, z + 0.821), (0.071, 0.147, 1.09), pale)
            if rng.random() < 0.22:
                b.box((x - 0.725, front + 1.526, z + 1.381), (0.842, 0.092, 1.883), "C2BDA9")
            if deck == 0 and j % 3 == 0:
                b.ball((x, front - 1.408, z - 0.23), (4.066, 1.31, 1.366), orange, 20)
                b.ball((x, front - 1.405, z + 0.183), (3.971, 1.22, 0.98), pale, 20)
                for k in range(6):
                    b.box(
                        (x - 2.67 + k * 1.036, front - 2.55, z + 0.326), (0.839, 0.109, 0.426), glass[2]
                    )
                for k in (-1, 1):
                    b.beam(
                        (x + 2.93 * k, front, z + 2.36),
                        (x + 2.93 * k, front - 1.36, z + 1.33),
                        0.193,
                        white,
                    )
        for k in range(6):
            b.box(
                (x0 + 1.87, front + 3.771 + 3.4 * k, z + 1.51),
                (0.308, 2.746, 1.966),
                glass[(k + deck) % 5],
            )
    # Bridge wings, observation windows, radar and exhaust stack.
    b.box((19, 81, 36.414), (110, 29.8, 2.59), white)
    b.box((-33, 81, 36.76), (6.48, 34.39, 2.26), glass[2])
    for y in (63.77, 98.26):
        b.box((-33, y, 37.97), (7.5, 0.73, 0.32), pale)
        for z in (36.95, 37.68):
            b.box((-33, y, z), (6.71, 0.14, 0.115), pale)
    for i in range(9):
        x = -36.18 + i * 0.88
        b.box((x, 63.734, 36.772), (0.102, 0.154, 2.318), pale)
    for i in range(61):
        x = -36.31 + i * 1.61
        b.box((x, 66.021, 36.61), (1.36, 0.18, 1.609), glass[3])
    b.box((8, 81, 38.24), (91, 30.5, 0.346), pale)
    for x in (-24, -13, 25):
        b.rod((x, 73, 38.34), (x, 73, 42.5), 0.71, pale, 0.496, 16)
        b.ball((x, 73, 42.47), 2.356, pale, 20)
    for y in (69, 72, 75):
        b.rod((8, y, 38.13), (10, y, 45.04), 1.52, orange, n=12)
        b.rod((10, y, 45.04), (10.3, y, 46.55), 1.54, blue, n=12)
    graze = surface("Liner · rain seams and exhaust tint", "B8B8AB", "paint", 0.469, 0.19, scale=0.524)
    tread = surface("Liner · teak safety deck", "AC8C6E", "wood", 0.704, scale=0.681)
    primer = surface("Liner · dark hatch seal", "665E54", "paint", 0.671, 0.16)
    for z in (1.328, 7.108, 8.364, 10.6, 13.82):
        pnts = [station(j / 72, z, 0.028) for j in range(3, 73)]
        b.path(pnts, 0.042 if z in (8.364, 13.82) else 0.027, graze if z > 7.3 else primer, n=6)
    for i in range(37):
        t = 0.0771 + 0.0247 * i
        if i % 3 != 0:
            a = station(t, 7.403, 0.042)
            c = station(t, 14.11, 0.042)
            b.path(cubic(a, a + Z * 1.221, c - Z * 0.811, c, 9), 0.013, graze, n=5, cap=False)
        p = station(t, 14.137, 0.066)
        b.rod(p, p + Z * 0.213, 0.128, iron, n=7)
        b.rod(p + Z * 0.192, p + Z * 0.239, 0.173, pale, n=8)
        if i in (4, 13, 23, 34):
            y = p.y + 0.41
            x = p.x
            b.path(arc((x, y, 14.681), X * 0.371, Z * 0.371, n=33), 0.083, orange, n=8)
            for k in (-1, 1):
                b.box((x + k * 0.3, y + 0.08, 14.55), (0.068, 0.147, 0.249), pale)
            for k in range(17):
                b.box((x - 1.445 + k * 0.172, y + 0.637, 14.19), (0.163, 1.167, 0.094), tread)
    for i in range(8):
        x = -38.21 + i * 1.24
        b.rod((x, 64.11, 35.63), (x, 64.518, 36.82), 0.025, iron, n=6)
        b.rod((x - 0.423, 64.51, 36.87), (x + 0.36, 64.50, 36.87), 0.021, iron, n=6)
    for y in (71.9, 90.17):
        b.rod((-36.85, y, 37.85), (-35.26, y, 39.95), 0.082, iron, n=9)
        for k in range(4):
            b.rod(
                (-36.724 + k * 0.296, y - 0.418, 38.147 + k * 0.381),
                (-36.724 + k * 0.296, y + 0.418, 38.147 + k * 0.381),
                0.048,
                pale,
                n=6,
            )
    b.build()
    lettering("W U S O N G", (-22, 65.07, 10.714), 1.07, blue)
    wharf = Batch("Baoshan · bollards and ferry landing")
    cement = surface("Wusong · quay", "97917E", "stone")
    wharf.box((-92, 67, 0.82), (47, 97, 2.4), cement)
    for i in range(13):
        y = 22 + i * 4.26
        wharf.box((-68.25, y, 1.14), (0.921, 1.23, 2.21), "1D2A31")
        wharf.box((-68.24, y, 2.221), (0.959, 1.26, 0.325), "CE9334")
        wharf.rod((-70, y, 1.91), (-70, y, 2.84), 0.248, iron, n=12)
        wharf.rod((-70, y, 2.81), (-70, y, 3.03), 0.37, "BD7C32", n=12)
    for j in range(4):
        p = station(0.136 + j * 0.013, 11.36, 0.219)
        q = V((-70, 22 + (j + 4) * 4.26, 2.714))
        wharf.path(cubic(p, p + V((-5, -7, -6)), q + V((2, 3, -1)), q), 0.078, lines, n=7)
    wharf.box((20, 14, 0.986), (249, 5, 2.417), cement)
    for z in (2.43, 2.77, 3.066):
        wharf.rod((-104, 12, z), (144, 12, z), 0.04, iron, n=9)
    for i in range(99):
        x = -103 + i * 2.5
        wharf.rod((x, 12, 2), (x, 12, 3.14), 0.045, iron, n=8)
    wharf.build()
    for i, c in enumerate(("C9852B", "314959", "B55631")):
        actor = build_commuter_figure(
            "Far · longshore " + str(i),
            jacket_hex=c,
            location=(-70.92, 43.82 + i * 4.16, 2.039),
            rotation_z_deg=-84,
            cap=True,
        )
        actor["head"].rotation_euler.x = 0.163
    cam, focus = create_cinema_camera(
        "Cam_Shot13", 50, (32, 1, 5.67), (22, 65, 21.33), 7, False, 0.07, 1340
    )
    locate(cam, (1, (32, 1, 5.67)), (64, (-29, -6.42, 6.47)), (120, (-75, -20, 6.82)))
    locate(focus, (1, (22, 65, 21.33)), (65, (-21.7, 65, 19.12)), (120, (-52.75, 68, 16.694)))
    return cam


def green_hill(scene):
    noon(scene)
    rng = Random(200)
    concrete = surface(
        "Yangpu · board-formed concrete", "A5A79E", "stone", 0.72, scale=0.95, contrast=0.8
    )
    light = surface("Yangpu · renovated coping", "D7D5C6", "lime")
    dark = surface("Yangpu · exposed rib", "625F55", "stone")
    iron = paint("364442", 0.32, 0.53)
    paving = masonry(
        "Yangpu · promenade",
        "938474",
        "A59F8C",
        "656761",
        size=(1.24, 0.49),
        joint=0.011,
        vertical=False,
    )
    b = Batch("Yangpu · terraced warehouse and suspension rods")
    b.box((9, 25, -0.196), (89, 52, 1.47), paving)
    b.box((8, 5.69, 0.55), (70, 3.76, 0.021), surface("Quay · rubber track", "905840", "street"))
    for j in (-1, 1):
        b.box((8, 5.69 + 1.78 * j, 0.564), (70, 0.065, 0.013), "EBDFC1")
    for k in range(23):
        x = -17 + 2.01 * k
        b.box((x, 5.63, 0.563), (0.8, 0.053, 0.012), "DFC9A7")
        b.rod((x, 1.6, 0.532), (x, 1.6, 1.67), 0.038, iron, n=7)
    for z in (0.895, 1.256, 1.61):
        b.rod((-28, 1.6, z), (32, 1.6, z), 0.044, iron, n=8)
    # A surviving warehouse post briefly masks the approaching runner.
    b.box((-7.86, 4.073, 3.57), (0.67, 0.697, 6.05), concrete)
    b.box((-7.86, 4.073, 5.96), (0.784, 0.781, 0.338), dark)
    b.box((-7.86, 6.93, 6.439), (0.605, 6.37, 0.459), concrete)
    b.box((-7.86, 3.714, 2.68), (0.399, 0.082, 0.624), iron)
    lettering("04", (-7.86, 3.668, 2.712), 0.237, "DADFC8")
    glass = paint("354F51", 0.26, 0.53)
    planter = surface("Yangpu · rust steel beds", "70402A", "steel", 0.55, 0.33)
    levels = []
    for j in range(5):
        x0 = -18.7 + 4.63 * j
        x1 = 25.7 - 1.3 * j
        y = 8.4 + 1.38 * j
        z = 0.56 + 4.16 * j
        levels.append((x0, x1, y, z))
        # Clear atrium: leave the middle open so the stairs pass through air.
        for a, c, y0, y1 in ((x0, 2.22, y, 34), (10.42, x1, y, 34), (2.22, 10.42, 23.64, 34.0)):
            if c - a < 0.1:
                continue
            b.box(((a + c) / 2, (y0 + y1) / 2, z - 0.258), (c - a, y1 - y0, 0.49), concrete)
            b.box(((a + c) / 2, y0 - 0.031, z - 0.071), (c - a, 0.15, 0.156), light)
            b.box(((a + c) / 2, y0 + 0.031, z - 0.426), (c - a, 0.097, 0.129), dark)
            for h in (0.13, 0.54, 1.06):
                b.rod((a, y0, z + h), (c, y0, z + h), 0.023 if h < 1 else 0.043, iron, n=6)
            n = max(1, int((c - a) / 0.239))
            for i in range(n + 1):
                x = a + (c - a) * i / n
                b.box((x, y0, z + 0.542), (0.031, 0.035, 1.076), iron)
            for y2 in (y0 + 0.124,):
                for zz in (0.223, 0.328, 0.431, 0.719, 0.827, 0.929):
                    b.rod((a, y2, z + zz), (c, y2, z + zz), 0.0094, iron, n=4)
            for x in (a + 0.147, c - 0.147):
                for h in (0.16, 0.56, 1.05):
                    b.rod((x, y0, z + h), (x, y1, z + h), 0.035, iron, n=5)
            for i in range(int((c - a) / 3.2)):
                b.box((a + 1.6 + i * 3.2, y0 + 0.671, z - 0.536), (2.14, 0.069, 0.04), lit("FFDE95", 2))
        # Irregular structural grid and a deeper glazed service core.
        for x in (-12.6, -8.0, -3.42, 1.13, 11.68, 16.16, 20.71, 24.1):
            if x < x0 or x > x1:
                continue
            if j > 0:
                for yy in (y + 0.714, y + 7.411, 24.68):
                    b.box((x, yy, z - 2.211), (0.531, 0.582, 4.12), concrete)
                    b.box((x, yy, z - 0.704), (0.679, 0.77, 0.537), light)
            if x + 2.97 < x1:
                yy = 28.015
                b.box((x + 1.624, yy, z + 1.864), (3.23, 0.241, 3.784), glass)
                for xx in (x, x + 1.62, x + 3.24):
                    b.box((xx, yy - 0.151, z + 1.86), (0.099, 0.1, 3.77), iron)
                b.box((x + 1.62, yy - 0.151, z + 2.631), (3.21, 0.108, 0.098), iron)
        for a, c in [(x0 + 0.35, 1.05), (11.63, x1 - 0.85)]:
            if c - a < 2.21:
                continue
            b.box(((a + c) / 2, y + 0.862, z + 0.227), (c - a, 1.22, 0.452), planter)
            for k in range(int((c - a) * 1.57)):
                x = a + 0.29 + k * 0.642
                foliage(
                    b,
                    rng,
                    (x, y + 0.739, z + 0.834),
                    (0.562, 0.521, 0.364),
                    62,
                    ["315931", "5E7630", "688339", "8E9C46", "697D28"],
                    0.232,
                )
                if k % 2 == 1:
                    s = V((x, y + 0.283, z + 0.749))
                    for idx in range(8):
                        q = s + V((rng.uniform(-0.29, 0.29), -0.43, -rng.uniform(0.37, 1.042)))
                        b.rod(s, q, 0.006, "416034", n=4)
                        for m in range(7):
                            blade(
                                b,
                                s.lerp(q, m / 6),
                                (0.063 * (-1) ** m, -0.026, -0.113),
                                0.053,
                                "618032",
                            )
    # Double-helix stair with open risers, a swept handrail and tension stays.
    centre = V((6.323, 18.37, 0.532))
    for shift in (0, pi):

        def step(t, r):
            a = shift + tau * t
            return centre + V((cos(a) * r, sin(a) * r, t * 8.32))

        for k in range(96):
            t = k / 48
            b.prism(
                [step(t, 1.75), step(t, 3.756), step(t + 1 / 48, 3.756), step(t + 1 / 48, 1.75)],
                Z * 0.132,
                light,
            )
            for r in (1.814, 3.706):
                b.rod(step(t, r), step(t, r) + Z * 1.156, 0.026, iron, n=5)
        for r in (1.814, 3.706):
            for z, w, col in ((0.023, 0.124, dark), (0.747, 0.031, iron), (1.163, 0.043, iron)):
                b.path([step(k / 96, r) + Z * z for k in range(193)], w, col, 7)
    for k in range(37):
        a = tau * k / 37
        p = centre + V((4.035 * cos(a), 4.035 * sin(a), 0))
        b.rod(p, p + Z * 18.3, 0.026, iron, n=5)
    b.path(arc(centre + Z * 18.3, X * 4.042, Y * 4.042, n=54), 0.15, light, n=10)
    b.build()
    greenery = Batch("Yangpu · crowns and the far bank")
    for j, (a, c, y, z) in enumerate(levels):
        for i, x in enumerate((a + 1.47, a + 5.3, 14.1, c - 1.6)):
            if 1.0 < x < 11.07:
                continue
            coppice(
                greenery,
                (x, y + 1.211, z + 0.453),
                rng.uniform(2.64, 3.513),
                rng.uniform(1.23, 2.07),
                74 + j * 12 + i,
                leaves=True,
            )
    for i in range(4):
        city_block(greenery, (-98 + i * 19, 112, 0), 5, 6 + i, 561 + i)
    greenery.build()
    tree((-13.64, 7.97, 0.56), 6.01, 2.81, 843)
    tree((21.33, 7.97, 0.56), 7.531, 3.2, 888)
    # Reader: both palms sit at the covers. A single page turns independently.
    reader = build_commuter_figure(
        "YangpuReader",
        jacket_hex="DBC5A1",
        height=1.69,
        hair_bun=True,
        location=(1.61, 10.41, 4.72),
        rotation_z_deg=172,
    )
    reader["head"].rotation_euler.x = -0.447
    bookroot = pivot("Yangpu · open book", reader["root"], (0, 0.317, 1.172))
    bookroot.rotation_euler.x = 0.425
    for k, s in ((-1, "l"), (1, "r")):
        grip(reader, s, 1, (0.111 * k, 0.30, 1.168))
    for k in (-1, 1):
        b = Batch("Yangpu · book leaves", bookroot)
        b.box((0.079 * k, 0, 0), (0.158, 0.208, 0.018), "E4D7B9")
        b.box((0.079 * k, 0, -0.011), (0.166, 0.214, 0.005), "B08036")
        b.build()
    page = Batch("Yangpu · turned page", bookroot)
    page.box((0.073, 0, 0.0), (0.146, 0.204, 0.001), "FCF0CE")
    o = page.build(loc=(0, 0, 0.011))
    schedule(
        o,
        "rotation_euler",
        [(1, (0, 0, 0)), (38, (0, 0, 0)), (57, (0, -1.363, 0)), (82, (0, -pi, 0)), (120, (0, -pi, 0))],
    )
    jog = build_commuter_figure(
        "YangpuRunner", jacket_hex="BC4635", height=1.735, cap=True, rotation_z_deg=-90
    )
    for f in range(1, 121):
        d = 4.58 * (f - 1) / 30
        phase = 4 * pi * d / (1.533 * jog["s"])
        bob = -0.069 - 0.06 * cos(phase)
        jog["root"].location = (-7.18 + d, 5.91, 0.564 + bob)
        jog["root"].keyframe_insert(data_path="location", frame=f)
        jog["torso"].rotation_euler.x = -0.17
        stride(jog, f, d, speed=4.58, bob=bob, cycle=1.533)
    cam, focus = create_cinema_camera(
        "Cam_Shot14", 32, (-14.8, -17.1, 4.117), (-2, 14, 6.84), 6.3, False, 0.05, 750
    )
    locate(cam, (1, (-14.8, -17.1, 4.117)), (72, (-6.01, -19, 8.25)), (120, (-2.54, -17.47, 9.46)))
    locate(focus, (1, (-2, 14, 6.84)), (68, (1.69, 14.61, 7.29)), (120, (4.37, 15.62, 8.6)))
    return cam
