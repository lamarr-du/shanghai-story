"""03 & 05 · Two small circles. Crispy bases on a griddle, then a porcelain rim."""

from math import sin, cos, pi, tau, sqrt
from random import Random
from mathutils import Vector as V, Euler, Matrix
from blender.core.craft import (
    Batch,
    pivot,
    frame,
    lit,
    paint,
    aim,
    X,
    Y,
    Z,
    arc,
    cubic,
    locate,
    schedule,
)
from blender.core.surfacing import surface
from blender.core.lighting import setup_act_lighting, add_light
from blender.core.materials import mat_glass, mat_cotton, mat_skin_stylized
from blender.core.camera import create_cinema_camera
from blender.core.scene import damped_step
from blender.assets.garden import plant, tree
from blender.assets.streets import rowhouses


from blender.assets.hands import cuff, digit, palm


def macro_light(scene):
    setup_act_lighting(scene, 1, sun_azimuth_deg=45, enable_volume=False)
    for n in scene.world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs["Strength"].default_value = 0.19
        elif n.type == "TEX_SKY":
            n.sun_disc = False
    # At small scales a few watts already give an intense sidelight.
    aim(
        add_light(
            "Counter · amber shade",
            "AREA",
            (0.33, 0.29, 0.551),
            energy=7.1,
            color_hex="FFD095",
            size=0.34,
        ),
        (0, 0, 0.05),
    )
    aim(
        add_light(
            "Counter · open street",
            "AREA",
            (-0.35, -0.26, 0.319),
            energy=4.7,
            color_hex="FFEACC",
            size=0.5,
        ),
        (0, 0, 0.012),
    )


def dumpling(name, parent, at, seed, hero=False):
    rng = Random(seed)
    root = pivot(name, parent, at)
    dough = surface("Milk dough", "EECF9B", "pastry", 0.49, contrast=0.57)
    crust = surface("Griddle · crisp base", "BC581B", "crisp", 0.38, scale=1.4, contrast=0.83)
    b = Batch(name + " · folded seams", root)
    # From browned bottom to twisted pinch. An irregular radial seam undulates
    # increasingly as it approaches the top; there is no separate biscuit layer.
    profile = [
        (0.000, 0.000, 0),
        (0.012, 0.0003, 0),
        (0.021, 0.0005, 0),
        (0.025, 0.0009, 0),
        (0.027, 0.0022, 0),
        (0.028, 0.004, 0.027),
        (0.029, 0.007, 0.033),
        (0.030, 0.012, 0.044),
        (0.0312, 0.019, 0.059),
        (0.031, 0.025, 0.087),
        (0.03, 0.031, 0.122),
        (0.026, 0.038, 0.17),
        (0.021, 0.043, 0.22),
        (0.014, 0.046, 0.24),
        (0.009, 0.048, 0.32),
        (0.005, 0.047, 0.35),
        (0.004, 0.044, 0.14),
        (0.0001, 0.044, 0.15),
    ]
    n = 117 if hero else 78
    start = rng.uniform(0, pi)

    def point(i, t):
        r, z, w = profile[i]
        s = t * 13 + start + i * 0.39 + 0.25 * sin(4 * t)
        ridge = (0.6 + 0.4 * cos(s)) ** 3
        rr = r * (1 + 0.018 * cos(5 * t) + 0.028 * sin(3 * t) - w * 0.34 * ridge)
        return V(
            (
                rr * cos(t),
                rr * sin(t),
                z + (0.00062 * sin(3 * t) + 0.00058 * cos(7 * t)) * (i > 4) - ridge * w * 0.008,
            )
        )

    rows = [[point(i, tau * j / n) for j in range(n)] for i in range(len(profile))]
    b.rings(rows[:7], crust)
    b.rings(rows[6:], dough)
    # Oil blisters cling to the uneven sidewall, with both toasted and pale crumbs.
    for j in range(243 if hero else 53):
        t = rng.random() * tau
        p = point(rng.choice((3, 4, 5, 5, 6)), t)
        r = rng.uniform(0.00016, 0.00094)
        b.ball(p, (r, r, r * 0.64), rng.choice(("9E4319", "D97919", "F1BB55", "823710", "BB541B")), 6, 4)
    if hero:
        for j in range(301):
            r = 0.0246 * sqrt(rng.random())
            t = rng.random() * tau
            x = r * cos(t)
            y = r * sin(t)
            z = r * 0.027
            rr = rng.uniform(0.00010, 0.00109)
            b.ball(
                (x, y, z),
                (rr, rr, 0.00027),
                rng.choice(("BC5118", "EEAC4D", "883915", "D96924", "AA4F18")),
                7,
                4,
            )
    for i in range(30 if hero else 18):
        t = rng.random() * tau
        p = point(rng.choice((10, 11, 12, 13, 14)), t)
        normal = V((cos(t), sin(t), 1.18)).normalized()
        Q = normal.to_track_quat("Z", "Y").to_matrix() @ frame(rng.random() * pi)
        b.ball(
            p + 0.00032 * normal,
            (0.00154, 0.00075, 0.00056),
            rng.choice(("281B11", "EFE1B4", "141410")),
            9,
            5,
            Q,
        )
    for j in range(13 if hero else 7):
        t = rng.random() * tau
        p = point(rng.choice((8, 9, 10, 11, 12, 13)), t)
        Q = Euler((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.1, 5))).to_matrix()
        b.lathe(
            p,
            [(0.002, -0.001), (0.002, 0.0013), (0.00143, 0.00129), (0.00144, -0.001), (0.002, -0.001)],
            rng.choice(("317326", "679335", "B8C64A", "3C761C")),
            12,
            Q,
        )
    b.build()
    return root


def breakfast(scene):
    macro_light(scene)
    pan = Batch("Shengjian · seasoned iron, oil and bubbles")
    iron = surface("Blackened pan", "1B201F", "steel", 0.32, 0.48)
    oil = paint("544523", 0.153, 0.37)
    steel = surface("Scoop · brushed", "C7C1AE", "steel", 0.26, 0.77)
    pan.lathe(
        (0, 0.081, 0),
        [
            (0.001, -0.012),
            (0.241, -0.012),
            (0.261, 0.006),
            (0.269, 0.047),
            (0.267, 0.052),
            (0.261, 0.052),
            (0.257, 0.043),
            (0.253, 0.013),
            (0.235, -0.00018),
            (0.01, -0.00018),
            (0.0001, -0.00018),
        ],
        iron,
        94,
        cap=True,
    )
    rng = Random(701)
    for j in range(354):
        x = rng.uniform(-0.153, 0.145)
        y = rng.uniform(-0.122, 0.163)
        r = rng.uniform(0.00067, 0.004)
        pan.ball((x, y, 0.00012), (r, r * 0.87, 0.00043), oil, 8, 4)
        if j % 5 == 0:
            pan.ball((x, y, 0.00015), (0.00112, 0.00051, 0.00039), "5D8A37", 7, 5)
    seasoning = surface(
        "Wok · seasoning after successive batches",
        "453626",
        "paint",
        0.44,
        0.443,
        scale=29.4,
        contrast=0.71,
    )
    for j in range(27):
        q = 0.122 + j * 0.00431
        w = 0.016 + rng.random() * 0.104
        phi = rng.random() * tau
        if j % 7:
            p = V((0, 0.081, -0.000041 + max(0, q - 0.224) * 0.24))
            pan.path(arc(p, X * q, Y * q, phi, phi + w, 15), 0.000214, seasoning, n=6, cap=False)
    # Curling edges of oil at the footprint of the buns, not circular garnish.
    for i in range(23):
        x, y = rng.uniform(-0.156, 0.139), rng.uniform(-0.108, 0.157)
        u = rng.uniform(0.0021, 0.0102)
        p = V((x, y, 0.00021))
        arr = [
            p + V((u * cos(a) * (1 + 0.154 * sin(3 * a)), u * sin(a) * 0.67, 0.00018 * sin(a)))
            for a in (tau * k / 13 for k in range(14))
        ]
        pan.path(arr, 0.00032, oil, n=5, cap=False)
    pan.build()
    for j, (x, y) in enumerate(
        [
            (-0.111, 0.007),
            (0.112, 0.011),
            (-0.099, 0.088),
            (0.109, 0.092),
            (-0.136, 0.145),
            (0.144, 0.126),
            (-0.125, -0.069),
            (0.115, -0.064),
            (-0.177, 0.044),
            (0.188, 0.054),
        ]
    ):
        dumpling("Counter · resting " + str(j), None, (x, y, 0.0008), 66 + j)
    lift = pivot("Spatula_Root")
    plate = pivot("Spatula_Blade", lift)
    spat = Batch("The thin leading bevel", plate)
    spat.prism(
        [
            (-0.053, -0.064, 0.00003),
            (0.053, -0.064, 0.00003),
            (0.07, -0.053, 0.00003),
            (0.07, 0.076, 0.00003),
            (0.041, 0.095, 0.00003),
            (-0.041, 0.095, 0.00003),
            (-0.07, 0.076, 0.00003),
            (-0.07, -0.053, 0.00003),
        ],
        Z * 0.00104,
        steel,
    )
    spat.beam((0, 0.085, 0.00051), (0.048, 0.213, 0.098), 0.025, steel, 0.004)
    spat.rod(
        (0.048, 0.213, 0.098),
        (0.087, 0.38, 0.311),
        0.014,
        surface("Spatula · handle", "814B29", "wood"),
        0.021,
        14,
    )
    for x in (-0.017, 0.017):
        spat.ball((x, 0.084, 0.0011), (0.0026, 0.0026, 0.0011), steel, 10)
    spat.build(0.00023)
    bun = dumpling("Bao_HeroFront", lift, (0, -0.042, 0.00108), 612, True)
    for i, s in enumerate((-1, 1)):
        dumpling("Bao_Pair" + str(i), lift, (s * 0.034, 0.032, 0.00108), 325 + i, True)
    cam, focus = create_cinema_camera(
        "Cam_Shot03", 85, (-0.057, -0.368, 0.093), (0, -0.029, 0.036), 9.0, True, 0.003, 50.0
    )

    def pose(f):
        h = 0.059 * damped_step(f, 29, 71, overshoot=0)
        a = 1.19 * damped_step(f, 33, 65, overshoot=0.022)
        # The rolling contact slides to the leading bevel, lifting the front edge.
        return h, a, V((0, -0.042 - 0.004 * sin(a), 0.00108 + 0.027 * sin(a)))

    locate(plate, (1, (0, 0.136, 0)), (29, (0, 0, 0)), (90, (0, 0, 0)))
    for f in range(1, 91):
        h, a, p = pose(f)
        lift.location.z = h
        lift.keyframe_insert(data_path="location", frame=f)
        bun.location = p
        bun.keyframe_insert(data_path="location", frame=f)
        bun.rotation_euler = (-a, 0, -0.84)
        bun.keyframe_insert(data_path="rotation_euler", frame=f)
        cam.location = (-0.181 + 0.245 * f / 90, -0.377, 0.154 - 0.057 * f / 90)
        cam.keyframe_insert(data_path="location", frame=f)
        focus.location = (0, p.y - 0.021, h + p.z + 0.023 - 0.019 * a / 1.19)
        focus.keyframe_insert(data_path="location", frame=f)
    for j, f0 in enumerate((46, 58)):
        b = Batch("Falling sesame " + str(j))
        b.ball((0, 0, 0), (0.00155, 0.00072, 0.00056), "17120F", 10)
        seed = b.build()
        h, a, p = pose(f0)
        start = p + Z * h + frame(-0.84) @ Matrix.Rotation(-a, 3, "X") @ V((-0.012 * j, -0.030, 0.011))
        for f in range(f0 - 1, f0 + 22):
            t = max(0, (f - f0) / 30)
            z = start.z - 4.9 * t * t
            seed.location = (start.x + (0.11 - 0.64 * j) * t, start.y - 0.4 * t, max(0.00063, z))
            seed.scale = (float(f >= f0),) * 3
            seed.rotation_euler = (3 * t, 17 * t, 22 * t)
            for field in ("location", "scale", "rotation_euler"):
                seed.keyframe_insert(data_path=field, frame=f)
    counters = Batch("Dawn · shop details in defocus")
    counters.box((0, 0.63, 0.35), (2, 0.062, 1.41), "3E3227")
    for j in range(21):
        x = (j - 10) * 0.059
        counters.rod(
            (x, 0.44, -0.11),
            (x, 0.44, 0.22 + 0.095 * cos(j * 2)),
            0.019,
            rng.choice(("804926", "684234", "32241E")),
            n=16,
        )
        if j % 3 == 0:
            counters.ball((x, 0.415, 0.196), 0.014, lit("FFD395", 5), 12)
    counters.build()
    return cam


def liquid(root, hero):
    coffee = paint("48220C", 0.061, 0.49)
    b = Batch("Yuyuan · espresso ripple", root)
    n = 112
    rows = [
        [
            V((r * cos(j * tau / n), r * sin(j * tau / n), 0.0669 + 0.00037 * (r / 0.041) ** 18))
            for j in range(n)
        ]
        for r in (0.041 * (i + 0.001) / 55 for i in range(55, -1, -1))
    ]
    b.rings(rows, coffee)
    o = b.build()
    if hero:
        o.shape_key_add(name="Still")
        for k in range(2):
            wave = o.shape_key_add(name="Ripple " + str(k))
            wave.slider_min = -1.0
            for v in wave.data:
                r = (v.co.x**2 + v.co.y**2) ** 0.5
                v.co.z += 0.00039 * sin(399 * r + k * pi / 2) * sin(pi * min(r / 0.041, 1))
            schedule(
                wave,
                "value",
                [
                    (
                        f,
                        cos((f - 58) * 0.24 + k * pi / 2)
                        * damped_step(f, 53, 72, overshoot=0)
                        * (0.95 - 0.009 * max(0, f - 84)),
                    )
                    for f in range(1, 122, 2)
                ],
            )
    foam = Batch("Yuyuan · rim of crema", root)
    honey = surface("Crema", "C0874E", "pastry", 0.46, scale=2.8, contrast=0.64)

    def p(t, r):
        return V((r * cos(t), r * sin(t), 0.06706 + 0.00036 * (r / 0.041) ** 16))

    foam.rings(
        [
            [p(t, r(t)) for t in (i * tau / 160 for i in range(160))]
            for r in (
                lambda t: 0.04127,
                lambda t: 0.038 + 0.0014 * sin(t * 7) + 0.001 * cos(t * 3) + 0.00048 * sin(19 * t),
            )
        ],
        honey,
    )
    rng = Random(830)
    for j in range(327 if hero else 60):
        t = rng.random() * tau
        r = 0.04 - rng.random() ** 3 * 0.0066
        rr = rng.uniform(0.00010, 0.00064)
        foam.ball(
            p(t, r) + Z * 0.000091,
            (rr, rr, 0.00014),
            rng.choice(("B27334", "EBC189", "D49A55", "623718")),
            6,
            4,
        )
    foam.build()


def coffee_cup(at, hero):
    table = pivot("Yuyuan · service", at=at, yaw=0 if hero else pi)
    enamel = surface(
        "Yuyuan · handmade warm porcelain", "FAECD4", "clay", 0.223, 0.06, scale=6.57, contrast=0.285
    )
    jade = paint("255856", 0.205, 0.2)
    gold = paint("BB8D4E", 0.21, 0.76)
    saucer = Batch("Yuyuan · saucer and coffee spoon", table)
    saucer.lathe(
        (0, 0, 0),
        [
            (0.00, 0.001),
            (0.027, 0.000),
            (0.036, 0),
            (0.041, 0.002),
            (0.064, 0.008),
            (0.077, 0.015),
            (0.079, 0.017),
            (0.078, 0.019),
            (0.074, 0.019),
            (0.071, 0.017),
            (0.049, 0.009),
            (0.037, 0.006),
            (0.00, 0.0058),
        ],
        enamel,
        68,
        cap=True,
    )
    saucer.path(arc((0, 0, 0.01921), X * 0.076, Y * 0.076, n=84), 0.00081, jade)
    saucer.path(arc((0, 0, 0.01855), X * 0.0738, Y * 0.0738, n=84), 0.00043, gold)
    if hero:
        metal = surface("Yuyuan · silver teaspoon", "C8BFA9", "steel", 0.18, 0.86)
        saucer.ball((0.027, -0.057, 0.015), (0.017, 0.0108, 0.003), metal, 20, 9)
        saucer.path(
            cubic(
                (0.017, -0.057, 0.015),
                (-0.023, -0.069, 0.016),
                (-0.053, -0.055, 0.023),
                (-0.105, -0.062, 0.033),
                18,
            ),
            [0.0019 + 0.00182 * (j / 18) ** 3 for j in range(19)],
            metal,
            9,
        )
        saucer.ball((-0.102, -0.062, 0.032), (0.009, 0.004, 0.0018), metal, 12)
    saucer.build()
    cup = pivot("CoffeeCup_Hero" if hero else "CoffeeCup_Taken", table, at=(0, 0, 0.006))
    b = Batch("Yuyuan · porcelain", cup)
    b.lathe(
        (0, 0, 0),
        [
            (0.0001, 0.0001),
            (0.022, 0),
            (0.025, 0.001),
            (0.025, 0.004),
            (0.031, 0.008),
            (0.035, 0.015),
            (0.039, 0.025),
            (0.042, 0.039),
            (0.044, 0.065),
            (0.0445, 0.073),
            (0.044, 0.0743),
            (0.0429, 0.0748),
            (0.0416, 0.0741),
            (0.041, 0.072),
            (0.040, 0.049),
            (0.038, 0.032),
            (0.034, 0.021),
            (0.028, 0.012),
            (0.0001, 0.009),
        ],
        enamel,
        76,
    )
    for r, z, w, m in (
        (0.04429, 0.068, 0.00078, jade),
        (0.04425, 0.065, 0.00047, gold),
        (0.02544, 0.003, 0.00093, jade),
    ):
        b.path(arc((0, 0, z), X * r, Y * r, n=92), w, m)
    b.path(
        cubic((0.041, 0, 0.056), (0.076, 0, 0.069), (0.081, 0, 0.025), (0.037, 0, 0.019), 32),
        [0.0042 + 0.00177 * (abs(j - 16) / 16) ** 2 for j in range(33)],
        enamel,
        12,
    )
    for k in range(3):
        b.path(
            cubic(
                (-0.007, -0.041, 0.03 + k * 0.005),
                (-0.0006, -0.042, 0.035 + k * 0.005),
                (0.002, -0.042, 0.026 + k * 0.005),
                (0.008, -0.0425, 0.033 + k * 0.005),
                18,
            ),
            0.00065,
            jade,
            6,
        )
    b.build()
    liquid(cup, hero)
    if not hero:
        fingers = pivot("Café · handle contact", cup)
        h = Batch("Café · reaching wrist", fingers)
        skin = mat_skin_stylized("DBA27D", "Yuyuan hand")
        cuff(
            h,
            (0.144, -0.001, 0.072),
            (0.435, -0.054, 0.16),
            mat_cotton("58746B", "Café sleeve", 0.31),
            mat_cotton("476259", "Café bound cuff", 0.185),
            wide=0.049,
            ring=0.029,
            tilt=0.011,
        )
        palm(
            h,
            [
                ((0.152, -0.001, 0.061), 0.024, 0.017),
                ((0.131, -0.001, 0.056), 0.029, 0.018),
                ((0.109, 0.001, 0.047), 0.032, 0.017),
                ((0.094, 0.006, 0.043), 0.026, 0.012),
            ],
            -Y,
            skin,
        )
        # The smallest finger stabilizes the outside. The first two bridge the
        # actual handle C-curve in two different heights rather than crossing clay.
        for i in range(4):
            z = 0.064 - i * 0.0139
            y = 0.002 + i * 0.0019
            x = (0.073, 0.077, 0.077, 0.086)[i]
            digit(
                h,
                [
                    (0.108, y - 0.003, z),
                    (0.095, y + 0.004, z),
                    (0.082, y + 0.011, z - 0.003),
                    (x, y + 0.015, z - 0.003),
                    (x - 0.003, y + 0.013, z - 0.006),
                ],
                (0.0088, 0.0081, 0.0074, 0.0061, 0.0021),
                (0.009, 0.0083, 0.0075, 0.0064, 0.0021),
                skin,
                Y,
                quality=2,
                nail_color="D39D83",
            )
        digit(
            h,
            [
                (0.134, -0.016, 0.059),
                (0.113, -0.022, 0.075),
                (0.095, -0.017, 0.074),
                (0.083, -0.008, 0.066),
                (0.073, -0.006, 0.064),
            ],
            (0.013, 0.0115, 0.0097, 0.0077, 0.0025),
            (0.012, 0.0117, 0.0092, 0.0075, 0.0023),
            skin,
            Z,
            quality=2,
            nail_color="DAA38B",
        )
        h.build()
        locate(fingers, (1, (0.159, 0.04, 0.052)), (21, (0, 0, 0)), (120, (0, 0, 0)))
        locate(
            cup,
            (1, (0, 0, 0.006)),
            (24, (0, 0, 0.006)),
            (35, (0.01, 0, 0.054)),
            (54, (0.233, -0.05, 0.199)),
            (120, (0.45, -0.14, 0.294)),
        )
    return cup


def cafe(scene):
    setup_act_lighting(scene, 1, sun_azimuth_deg=38, enable_volume=False)
    for n in scene.world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs["Strength"].default_value = 0.307
        if n.type == "TEX_SKY":
            n.sun_disc = False
    walnut = surface("Café · grain", "835034", "wood", 0.36, scale=2.06)
    b = Batch("Yuyuan · café alcove")
    b.box((-0.04, 0.393, 0.723), (1.265, 0.755, 0.051), walnut)
    for j in range(11):
        b.box((-0.04, 0.071 + j * 0.066, 0.751), (1.264, 0.0656, 0.008), walnut)
    varnish = surface(
        "Café · scratches in the finish", "875C40", "wood", 0.493, scale=3.25, contrast=0.371
    )
    for x, y, a in (
        (0.063, 0.112, -0.83),
        (-0.162, 0.258, 0.95),
        (0.267, 0.219, 1.63),
        (-0.395, 0.381, 2.115),
    ):
        for j in range(3):
            r = 0.0514 + j * 0.0018
            b.path(
                arc((x, y, 0.75595), X * r, Y * r, a + j * 0.21, a + 2.87 + j * 0.17, 36),
                0.00016,
                varnish,
                n=4,
                cap=False,
            )
    for j in range(10):
        x = -0.627 + j * 0.119
        b.path(
            cubic(
                (x, 0.026, 0.75595),
                (x + 0.031, 0.074, 0.7561),
                (x + 0.067, 0.098, 0.75598),
                (x + 0.135, 0.099, 0.75598),
                10,
            ),
            0.00015,
            varnish,
            n=4,
            cap=False,
        )
    b.box((0, 1.39, 1.13), (5, 0.15, 2.52), surface("Café · plaster", "725642", "lime"))
    b.box((0, 0.5, 2.61), (5.4, 2.97, 0.12), "594231")
    for k in range(-3, 4):
        b.box((k * 0.56 - 0.32, 0, 1.39), (0.039, 0.058, 2.56), "372621")
        b.box((k * 0.56 - 0.32, -0.03, 1.39), (0.009, 0.005, 2.56), "AC8548")
    for k in range(3):
        z = 1.034 + k * 0.324
        b.box((0, 1.23, z), (4, 0.28, 0.026), walnut)
        for i in range(-13, 14):
            x = 0.104 * i
            b.lathe(
                (x, 1.21, z + 0.014),
                [(0.032, 0), (0.036, 0.07), (0.03, 0.099), (0.013, 0.119), (0.013, 0.165)],
                ("4A3023", "525646", "BE7840", "263D32")[(k + i) % 4],
                10,
                cap=True,
            )
            b.rod((x, 1.21, z + 0.07), (x, 1.21, z + 0.106), 0.0364, "DCC9A2", n=9)
    for j, x in enumerate((-0.47, -0.28, 0.032, 0.406, 0.54)):
        b.rod((x, 0.788, 1.197 + 0.176 * sin(6 * j)), (x, 0.788, 2.61), 0.005, "2F271F", n=7)
        b.ball((x, 0.788, 1.19 + 0.176 * sin(6 * j)), 0.032, lit("FFBB64", 8), 14)
    for j in range(5):
        plant(b, (0.279 + 0.038 * j, 0.458 + 0.014 * j, 0.752), 0.86, 102 + j)
    rowhouses(b, (8, -5, 0), pi, 4, 4.71, 7.87, 761, colonial=True)
    b.build()
    tree((0.76, -1.92, 0), 4.24, 2.31, 147)
    window = Batch("Yuyuan · actual glass")
    window.box((0, 0, 1.433), (4.4, 0.006, 2.82), mat_glass("F6FCFB", 0.011, "Yuyuan shop glass"))
    window.build()
    # The cyclist is outside the café, in the reflected half-space.
    from blender.assets.people import cycle_by

    cycle_by("Yuyuan", (-7.12, -1.05, 0), 3.43, 120)
    coffee_cup((0.039, 0.109, 0.755), True)
    coffee_cup((-0.153, 0.255, 0.755), False)
    tray = Batch("Yuyuan · receipt and almond biscuit")
    tray.box((-0.134, 0.082, 0.756), (0.078, 0.089, 0.001), surface("Receipt", "DCCFB5", "paper"), 0.24)
    for i in range(10):
        tray.box(
            (-0.127 - 0.00174 * i, 0.067 + 0.0069 * i, 0.7569),
            (0.044 - 0.009 * (i % 4), 0.00072, 0.00023),
            "855D3C",
            0.24,
        )
    tray.ball(
        (0.146, 0.114, 0.769),
        (0.023, 0.022, 0.013),
        surface("Café · small pastry", "BC703D", "crisp"),
        24,
    )
    for i in range(7):
        a = tau * i / 7
        tray.ball(
            (0.146 + 0.011 * cos(a), 0.114 + 0.012 * sin(a), 0.7792),
            (0.005, 0.0029, 0.0011),
            "F4CD87",
            10,
            rot=(0.12, 0, a),
        )
    # A branch on the far side casts a silhouette into the moving coffee.
    branch = V((0.237, 0.435, 1.17))
    for j in range(15):
        a = 0.57 * j
        d = V((-0.128 + 0.093 * cos(a), 0.024 * sin(a), 0.047 * cos(j)))
        p = branch + d
        tray.rod(branch, p, 0.0017, "534327", 0.0007, n=5)
        from blender.assets.garden import blade

        blade(tray, p, V((-0.046, 0.013 * sin(a), 0.019 * cos(a))), 0.023, "445A2D", 0.23, True)
    tray.build()
    for p, target, tint, power, size in [
        ((-0.38, 0.29, 1.26), (0.02, 0.109, 0.808), "FFE0B5", 14, 0.41),
        ((0.336, 0.595, 1.17), (0.086, 0.15, 0.822), "FFBE6B", 18, 0.32),
    ]:
        light = aim(
            add_light("Yuyuan · warm interior", "AREA", p, energy=power, color_hex=tint, size=size),
            target,
        )
        light.visible_glossy = False
    cam, focus = create_cinema_camera(
        "Cam_Shot05", 50, (-0.1, -0.725, 1.124), (-0.035, 0.165, 0.821), 5.6, True, 0.004, 150
    )
    locate(
        cam,
        (1, (-0.149, -0.723, 1.094)),
        (52, (-0.046, -0.376, 1.097)),
        (86, (0.023, -0.152, 1.018)),
        (120, (0.05, -0.014, 0.972)),
    )
    locate(
        focus,
        (1, (-0.047, 0.144, 0.816)),
        (43, (-0.032, 0.16, 0.819)),
        (72, (0.028, 0.117, 0.815)),
        (120, (0.03, 0.12, 0.828)),
    )
    return cam
