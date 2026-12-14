"""04 · Two streets, one ship's bow. A rounded street frontage with a deep arcade."""

from math import sin, cos, pi, radians
from random import Random
from mathutils import Vector as V
from blender.core.craft import Batch, pivot, frame, Z, X, Y, paint, arc, lit, schedule, cubic, locate
from blender.core.camera import create_cinema_camera
from blender.core.surfacing import masonry, surface
from blender.core.lighting import setup_act_lighting, add_light
from blender.assets.garden import tree, plant, blade
from blender.assets.streets import sash, lancet, rowhouses, street_lamp, cn_road_sign, city_block


def mansion():
    rng = Random(1924)
    root = pivot("Wukang · 1924", at=(2.0, 32, 0), yaw=radians(-7))
    body = Batch("Wukang · round prow and six bands", root)
    trim = Batch("Wukang · dressed stone and stone balusters", root)
    fen = Batch("Wukang · double French windows", root)
    shops = Batch("Wukang · recessed arcade", root)
    gardens = Batch("Wukang · hanging gardens", root)
    base = masonry("Limestone courses", "C7B79E", "9F907F", "776E63", size=(1.10, 0.44), joint=0.013)
    brick = masonry(
        "Normandy running bond",
        "BD6343",
        "824133",
        "B99379",
        size=(0.34, 0.119),
        joint=0.0072,
        distress=0.45,
    )
    cornice = surface("Cut limestone", "D4C4AA", "lime")
    pale = surface("Light ashlar", "E9D5B1", "lime")
    deep = surface("Wet carved sandstone", "897358", "stone")
    iron = paint("24342F", 0.33, 0.43)
    panes = [
        paint(c, 0.245, 0.47)
        for c in ["203A44", "45616C", "405767", "26393D", "634C37", "264550", "54707B"]
    ]
    radius = 3.7
    length = 67.5
    a = radians(67)
    bays = 18
    bw = length / bays

    def edge(t, r=0, z=0):
        return V(((radius + r) * sin(t), radius - (radius + r) * cos(t), z))

    def rim(z, r):
        return (
            [edge(-a, r, z) + frame(-a) @ X * (-length)]
            + [edge(-a + 2 * a * i / 48, r, z) for i in range(49)]
            + [edge(a, r, z) + frame(a) @ X * length]
        )

    def band(lo, hi, r, m):
        body.prism(rim(lo, r), Z * (hi - lo), m)

    band(0.0, 4.72, -1.44, iron)
    band(4.69, 7.84, 0.03, base)
    band(7.80, 24.64, 0, brick)
    band(24.6, 27.88, 0, base)
    for z, t, r, m in [
        (4.61, 0.17, 0.32, deep),
        (4.76, 0.17, 0.38, pale),
        (5.03, 0.10, 0.13, cornice),
        (7.33, 0.32, 0.43, deep),
        (7.57, 0.24, 0.89, cornice),
        (7.8, 0.14, 1.05, pale),
        (11.22, 0.11, 0.16, cornice),
        (21.25, 0.13, 0.18, cornice),
        (24.22, 0.13, 0.29, deep),
        (24.42, 0.26, 0.62, cornice),
        (24.65, 0.18, 0.91, pale),
        (24.87, 0.11, 0.45, deep),
        (27.66, 0.18, 0.27, deep),
        (27.87, 0.15, 0.52, pale),
        (28.05, 0.14, 0.61, cornice),
    ]:
        band(z, z + t, r, m)

    def bay(p, angle, width, num, front=False):
        R = frame(angle)

        def pt(x, out, z):
            return p + R @ V((x, -out, z))

        def box(x, d, z, w, l, h, m, b=trim):
            b.box(pt(x, d, z), (w, l, h), m, R)

        # Real void behind the arches. The shop sits 1.36 m inside.
        arcw = width * 0.765
        rise = arcw * 0.47
        spring = 4.18 - rise
        lancet(shops, pt(0, 0.31, spring), angle, arcw, rise, 1.31, cornice, pale, True)
        for i in range(14):
            a0 = i * pi / 14
            a1 = (i + 1) * pi / 14
            left = arcw * 0.5 * cos(a1)
            right = arcw * 0.5 * cos(a0)
            top0 = spring + rise * sin(a0)
            top1 = spring + rise * sin(a1)
            shops.prism(
                [
                    pt(left, 0.13, top1),
                    pt(right, 0.13, top0),
                    pt(right, 0.13, 4.74),
                    pt(left, 0.13, 4.74),
                ],
                R @ Y * 1.14,
                base,
            )
        for k in (-1, 1):
            x = k * (width + arcw) * 0.25
            box(x, -0.38, 2.34, (width - arcw) * 0.5 + 0.014, 1.08, 4.68, base, shops)
            for z, ht, d in (
                (0.16, 0.32, 0.34),
                (0.45, 0.12, 0.32),
                (spring - 0.09, 0.2, 0.36),
                (spring + 0.12, 0.11, 0.29),
            ):
                box(x, d - 0.2, z, (width - arcw) * 0.5 + 0.085, 0.49, ht, cornice, shops)
        box(0, -1.35, 1.8, width * 0.98, 0.19, 3.62, rng.choice(panes), shops)
        for k in range(-2, 3):
            box(k * width * 0.18, -1.218, 1.51, 0.055, 0.057, 2.99, "916740", shops)
        box(0, -1.205, 2.8, width * 0.98, 0.055, 0.08, lit("FFD28C", 2.4), shops)
        box(0, -0.56, 3.59, 0.44, 0.52, 0.084, lit("FFCE87", 4), shops)
        zones = [
            (5.99, 1.68),
            (9.33, 2.30),
            (12.64, 2.07),
            (15.93, 2.04),
            (19.23, 2.04),
            (22.57, 2.06),
            (26.20, 1.86),
        ]
        for j, (z, h) in enumerate(zones):
            w = width * (0.565 if front else (0.535 if j == 0 else 0.485))
            sash(
                fen,
                pt(0, 0.11 if front else 0.051, z),
                angle,
                w,
                h,
                rng.choice(panes),
                cornice,
                iron if j % 3 == 0 else "AE997E",
                3 if not front else 2,
                4,
                blind=(h * rng.uniform(0.1, 0.56) if rng.random() < 0.47 else 0),
            )
            if j == 1:
                box(0, 0.28, z + h * 0.5 + 0.17, w + 0.48, 0.48, 0.15, pale)
                if num % 2 == 0:
                    for k in (-1, 1):
                        trim.beam(
                            pt(0, 0.32, z + h * 0.5 + 0.57),
                            pt(k * (w * 0.5 + 0.25), 0.32, z + h * 0.5 + 0.19),
                            0.145,
                            pale,
                            0.35,
                        )
                    trim.prism(
                        [
                            pt(-w * 0.5, 0.21, z + h * 0.5 + 0.18),
                            pt(w * 0.5, 0.21, z + h * 0.5 + 0.18),
                            pt(0, 0.21, z + h * 0.5 + 0.49),
                        ],
                        R @ Y * 0.19,
                        deep,
                    )
            if j in (2, 3, 4, 5) and not front and (num % 3 == 1 or (num % 3 == 2 and j in (2, 5))):
                floor = z - h * 0.5 - 0.15
                box(0, 0.49, floor, 2.33, 1.06, 0.165, cornice)
                for k in (-1, 1):
                    trim.beam(
                        pt(k * 0.86, 0.01, floor - 0.52),
                        pt(k * 0.86, 0.79, floor - 0.11),
                        0.13,
                        deep,
                        0.14,
                    )
                    box(k * 1.1, 0.51, floor + 0.91, 0.06, 0.95, 0.067, iron)
                for iz in (0.22, 0.75, 0.92):
                    box(0, 0.98, floor + iz, 2.21, 0.055, 0.05, iron)
                for k in range(-6, 7):
                    box(k * 0.178, 0.98, floor + 0.54, 0.035, 0.045, 0.85, iron)
                if abs(num) < 5 and rng.random() < 0.35:
                    plant(gardens, pt(0.28, 0.63, floor + 0.081), 0.88, num * 101 + j, True)
            if j == 0:
                for k in (-1, 1):
                    box(k * (width * 0.5 - 0.15), 0.099, z, 0.22, 0.18, 2.4, deep)
        for i in range(6):
            box((i - 2.5) * width / 6, 0.31, 24.18, 0.19, 0.43, 0.23, cornice)
        if num % 4 == 0 and not front:
            trim.rod(pt(-width * 0.46, 0.18, 4.8), pt(-width * 0.46, 0.18, 24.28), 0.048, iron, n=8)
            for z in range(6, 24, 2):
                box(-width * 0.46, 0.13, z, 0.16, 0.24, 0.055, iron)
        if not front:
            # Third-floor stone balustrade; individual turned balusters.
            for z, h in ((8.12, 0.18), (8.91, 0.135)):
                box(0, 0.92, z, width, 0.23, h, cornice)
            for k in range(10):
                x = (k - 4.5) * width / 10
                trim.lathe(
                    pt(x, 0.92, 8.18),
                    [
                        (0.079, 0),
                        (0.059, 0.13),
                        (0.104, 0.21),
                        (0.067, 0.46),
                        (0.049, 0.59),
                        (0.092, 0.67),
                    ],
                    pale,
                    6,
                    cap=True,
                )
            if num % 2 == 1:
                box(width * 0.44, 0.91, 8.53, 0.26, 0.28, 0.88, deep)

    for i in range(-1, 2):
        angle = i * 2 * a / 3
        bay(edge(angle, 0.012), angle, 2 * radius * sin(a / 3), i, True)
    for side in (-1, 1):
        for i in range(bays):
            bay(
                edge(a * side) + frame(a * side) @ X * (side * (i + 0.5) * bw),
                a * side,
                bw,
                side * (i + 1),
            )
    for j, z in enumerate((7.94, 11.48, 14.81, 18.11, 21.42)):
        ext = 1.08 if not j else 0.84
        rows = [edge(-a + 2 * a * k / 48, ext, z - 0.09) for k in range(49)]
        rows += [edge(a - 2 * a * k / 48, -0.12, z - 0.09) for k in range(49)]
        trim.prism(rows, Z * 0.18, cornice)
        for dz, thick in ((0.18, 0.05), (0.84, 0.044), (0.96, 0.055)):
            trim.path(
                [edge(-a + 2 * a * k / 60, ext - 0.06, z + dz) for k in range(61)],
                thick,
                iron if j else pale,
                8,
            )
        for i in range(41):
            th = -a + 2 * a * i / 40
            trim.rod(
                edge(th, ext - 0.06, z + 0.09),
                edge(th, ext - 0.06, z + 0.94),
                0.024 if j else 0.049,
                iron if j else pale,
                n=6,
            )
        if j in (0, 1, 3):
            for k in (-1, 0, 1):
                plant(
                    gardens,
                    edge(0.28 * k - 0.20, 0.42, z + 0.09),
                    rng.uniform(1.13, 1.70),
                    300 + j * 20 + k,
                    k == 0,
                )
    body.build()
    shops.build()
    trim.build()
    fen.build()
    gardens.build()
    return root


def build(scene):
    setup_act_lighting(scene, 1, sun_azimuth_deg=117, enable_volume=False)
    for n in scene.world.node_tree.nodes:
        if n.type == "TEX_SKY":
            n.sun_disc = False
            n.sun_elevation = radians(23)
            n.ozone_density = 1.15
        if n.type == "BACKGROUND":
            n.inputs["Strength"].default_value = 0.42
    add_light("Huaihai sun", "SUN", (0, 0, 50), (61, 0, 56), 6.4, "FFDDA1", 1.78)
    mansion()
    rng = Random(127)
    road = Batch("Road · weathered zebra and utility covers")
    asphalt = surface("Huaihai · tar", "535550", "street", 0.61, scale=0.50, contrast=1.18)
    stripe = surface("Road paint", "DCD5B6", "street", 0.80, scale=1.6, contrast=0.61)
    road.box((0, 36, -0.11), (320, 270, 0.22), asphalt)
    for k in range(-20, 21):
        road.box((k * 1.23 - 1, 17.0, 0.004), (0.57, 5.6, 0.007), stripe, 0.22)
    for i in range(-10, 10):
        for y in (9.8, 22.4):
            road.box((i * 5.0, y, 0.008), (2.2, 0.11, 0.01), stripe)
    for i in range(-20, 22):
        road.box((i * 2, 27.4, 0.101), (1.99, 0.28, 0.204), "BAB4A1")
    for k in range(2):
        x = 5 + k * 9
        road.rod((x, 12.4, 0), (x, 12.4, 0.021), 0.43, "343937", n=28)
        for i in range(6):
            road.path(
                arc((x, 12.4, 0.023), X * (0.06 + i * 0.065), Y * (0.06 + i * 0.065), n=28),
                0.007,
                "827864",
                4,
            )
    for i in range(220):
        p = V((rng.uniform(-18, 18), rng.uniform(2, 31), 0.027))
        blade(
            road,
            p,
            V((rng.uniform(-0.15, 0.14), 0.12, 0.018)),
            0.055,
            rng.choice(("D5A457", "805539", "B68843", "CAB271")),
            0,
            True,
        )
    # Repair resin and chips of worn road paint; a private seed keeps the
    # existing falling leaves and façades in exactly the same positions.
    scars = Random(973)
    binder = surface("Bitumen joint", "32363A", "street", 0.49, scale=1.3)
    for x, y, count, heading in ((-4.7, 2.25, 18, 0.66), (6.5, 4, 24, 2.75), (-4, 11, 19, 4.68)):
        p = V((x, y, 0.002))
        for j in range(count):
            a = heading + scars.uniform(-0.53, 0.53)
            q = p + V((cos(a), sin(a), 0)) * scars.uniform(0.14, 0.4)
            n = V((-sin(a), cos(a), 0)) * scars.uniform(0.009, 0.022)
            road.poly([p - n, q - n, q + n, p + n], binder)
            if j % 8 == 2:
                r = p + n * 18
                road.poly([p - n, p + n, r + V((0.009, 0, 0))], binder)
            p = q
    for k in range(-13, 14):
        for _ in range(15):
            x = scars.choice((-1, 1)) * scars.uniform(0.21, 0.26)
            y = scars.uniform(-2.65, 2.65)
            p = V((k * 1.23 - 1, 17, 0.008)) + frame(0.22) @ V((x, y, 0))
            road.poly(
                [
                    p + frame(0.22) @ V((u, v, 0)) * scars.uniform(0.032, 0.076)
                    for u, v in ((-0.75, -1), (0.4, -0.9), (0.76, 0.23), (0.07, 1.2), (-0.59, 0.41))
                ],
                asphalt,
            )
    road.build()
    blocks = Batch("Huaihai · street corners")
    rowhouses(blocks, (-68, 35, 0), 0.13, 8, 5.7, 13, 37, colonial=True)
    rowhouses(blocks, (29, 39, 0), -0.12, 8, 5.7, 10.5, 38)
    for side in (-1, 1):
        for i in range(3):
            city_block(
                blocks,
                (side * (31 + i * 17), 79 + i * 4, 0),
                5,
                rng.randint(6, 11),
                49 + side + i * 4,
                yaw=side * -0.23,
            )
        city_block(blocks, (side * (22 + side * 1), 121, 0), 6, 7, 22 + side)
    sidewalk = masonry(
        "Sidewalk", "9F988B", "A59380", "6C6A62", size=(0.78, 0.39), joint=0.011, vertical=False
    )
    for j, (x, y) in enumerate(((-8, 4.5), (7.4, 5.3), (-16, 17), (15, 17), (-11, 29), (10.7, 30))):
        side = 1 if x > 0 else -1
        if j < 2:
            blocks.box((x + side * 8, y - 2, 0.087), (18.8, 5.97, 0.17), sidewalk)
            for k in range(12):
                for m in range(4):
                    p = V((x - side * (0.98 - 0.072 * m), y - 0.1 + 0.074 * k, 0.172))
                    blocks.rod(p, p + Z * 0.009, 0.018, "D1AE6F", 0.015, 8)
            for i in range(17):
                blocks.box((x + side * (i * 1.1 - 0.9), y + 1.01, 0.11), (1.09, 0.21, 0.208), "C0B8AA")
        elif j < 4:
            blocks.box((x + side * 5, y - 1, 0.075), (12.4, 10.6, 0.14), sidewalk)
        else:
            blocks.box((x + side * 2, y + 1, 0.087), (11, 5.6, 0.17), sidewalk)
        blocks.rod((x, y, 0.166), (x, y, 0.184), 0.72, "685F4C", n=22)
        for r in (0.27, 0.48, 0.67):
            blocks.path(arc((x, y, 0.191), X * r, Y * r, n=32), 0.019, "383936", 5)
        for i in range(16):
            a = i * pi / 8
            blocks.rod((x, y, 0.19), (x + 0.68 * cos(a), y + 0.68 * sin(a), 0.19), 0.013, "424238", n=5)
    blocks.box((-5.8, 16.7, 0.084), (1.22, 1, 0.16), "BCB2A1")
    for i, x in enumerate((-13.9, -8.8, 8.8, 14.5, 20)):
        street_lamp(blocks, (x, 27.7, 0.03), 4.5)
    pole = paint("334448", 0.34, 0.58)
    for x in (-11, 12.3):
        blocks.rod((x, 23.3, 0), (x, 23.3, 9.55), 0.109, pole, 0.063, 9)
        blocks.box((x, 23.3, 8.4), (1.6, 0.18, 0.095), pole)
    for k in range(3):
        blocks.path(
            cubic((-80, 22 + k, 14), (-29, 22 + k, 6.7), (31, 23 + k, 6.4), (80, 24 + k, 17), 42),
            0.021,
            pole,
            4,
        )
    blocks.rod((-5.8, 16.7, 0), (-5.8, 16.7, 3.75), 0.051, pole, n=9)
    cn_road_sign(blocks, (-5.8, 16.7, 3.28), 0.17, 1.14)
    for x in (-7.3, 8.85):
        blocks.rod((x, 24, 0), (x, 24, 5.1), 0.083, pole, n=12)
        blocks.box((x, 23.93, 4.34), (0.49, 0.31, 1.34), "202C2E")
        for k, c in enumerate(("41231C", "554532", lit("4AF7BE", 3))):
            blocks.rod((x, 23.72, 4.72 - 0.4 * k), (x, 23.77, 4.72 - 0.4 * k), 0.139, c, n=16)
    blocks.build()
    for i, (x, y, h, c) in enumerate(
        [
            (-8, 4.5, 8.3, 4.3),
            (7.4, 5.3, 8.1, 4.3),
            (-16, 17, 9, 4.5),
            (15, 17, 10, 5),
            (-11, 29, 7.5, 3.8),
            (10.7, 30, 7.9, 3.4),
            (-15, 38, 10, 4),
            (17.5, 39, 10.3, 4),
            (23, 52, 12, 5),
            (-19, 49, 9, 4),
        ]
    ):
        tree((x, y, 0), h, c, 602 + i, near=i < 2)
    for j in range(5):
        b = Batch(f"Drifting plane leaf {j}")
        blade(b, (0, 0, 0), (0.123, 0, 0), 0.067, rng.choice(("C89232", "996627", "BF8E42")), 0, True)
        leaf = b.build()
        x, y = rng.uniform(-8, 4), rng.uniform(8, 23)
        f0 = rng.randint(-50, 70)
        locate(
            leaf,
            (f0, (x, y, 5.2)),
            (f0 + 87, (x + 1.65, y + 0.26, 2.51)),
            (f0 + 174, (x + 3.31, y + 1, 0.07)),
        )
        schedule(leaf, "rotation_euler", [(f0, (0, 0, 0)), (f0 + 174, (6.4, 9.0, 2.4))], linear=True)
    from blender.assets.people import cycle_by

    cycle_by("Wukang", (-11, 6.75, 0), 4.5, 150, hero=True)
    cycle_by("WukangFriend", (-14.75, 9.8, 0), 4.2, 150, hero=False)
    from blender.assets.people import stride
    from blender.assets.bike_rider import build_commuter_figure

    for i, (x, y, d, c) in enumerate(
        [(-9.0, 28.75, 2.9, "874C3A"), (9.4, 29, -1.83, "DFD4B4"), (9.9, 29.75, -1.9, "614C38")]
    ):
        actor = build_commuter_figure(
            "Far · passer " + str(i),
            jacket_hex=c,
            height=1.65 + i * 0.03,
            cap=i == 2,
            hair_bun=i == 1,
            rotation_z_deg=-90 if d > 0 else 90,
        )
        for f in range(1, 151, 3):
            u = (f - 1) / 149
            bob = -0.025 + 0.018 * sin(11.6 * abs(d) * u)
            actor["root"].location = (x + u * d, y, 0.174 + bob)
            actor["root"].keyframe_insert(data_path="location", frame=f)
            stride(actor, f, abs(u * d), bob=bob)
    cam, focus = create_cinema_camera(
        "Cam_Shot04", 23.5, (-8, -6.6, 1.24), (-0.5, 33, 7), 6.3, False, 0.05, 750
    )
    locate(cam, (1, (-8, -6.6, 1.24)), (77, (-2.9, -5.6, 1.55)), (150, (0.3, -4.3, 1.83)))
    locate(focus, (1, (-3.5, 33, 6.7)), (71, (2.1, 33, 10.2)), (150, (2.55, 33, 12.04)))
    return cam
