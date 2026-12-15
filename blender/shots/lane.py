"""02 · The bamboo pole has to clear the rider before the bicycle moves."""

from math import sin, cos, pi, radians, exp
from random import Random
from mathutils import Vector as V
from blender.core.craft import Batch, pivot, Z, Y, X, frame, paint, lit, arc, cubic, locate, aim
from blender.core.surfacing import surface, masonry
from blender.core.materials import mat_cotton, mat_skin_stylized
from blender.core.lighting import setup_act_lighting, add_light
from blender.core.camera import create_cinema_camera
from blender.core.scene import damped_step
from blender.assets.garden import plant, tree
from blender.assets.streets import lettering, sash, rowhouses, street_lamp
from blender.assets.bike_rider import WHEEL_RADIUS, build_commuter_bike
from blender.assets.people import hand, drivetrain
from blender.assets.hands import gripped_handlebar, cuff


def houses():
    b = Batch("Shanyin road · sills and shutters")
    rng = Random(233)
    wall = masonry(
        "Shanyin · blue-grey brick", "6A7B79", "475455", "838979", size=(0.238, 0.087), joint=0.0067
    )
    pave = masonry(
        "Shanyin · variegated flagstones",
        "777E76",
        "434D4C",
        "363734",
        size=(0.82, 0.475),
        joint=0.0095,
        vertical=False,
        rough=0.56,
    )
    trim = surface("Shikumen · worn ornamental stone", "B7AC92", "stone")
    timber = surface("Shikumen · oiled timber", "5F3624", "wood")
    low = surface("Shikumen · granite base", "66655A", "stone")
    iron = paint("263D40", 0.38, 0.46)
    knob = paint("B88F5E", 0.215, 0.76)
    glass = paint("294144", 0.22, 0.48)
    b.box((0, 12, -0.118), (16, 50, 0.235), pave)
    for k in (-1, 1):
        R = frame(-k * pi / 2)

        def p(y, d, z):
            return V((k * (1.88 - d), y, z))

        def box(y, d, z, w, t, h, m):
            b.box(p(y, d, z), (w, t, h), m, R)

        box(11, -0.5, 3.54, 29, 1, 7.07, wall)
        box(11, 0.04, 0.232, 29, 0.17, 0.467, low)
        box(11, 0.12, 6.97, 29, 0.42, 0.214, timber)
        for j in range(22):
            box(j * 1.25, 0.41, 0.034, 1.238, 0.82, 0.068, low)
            for n in range(9):
                box(j * 1.25 + n * 0.12, 0.875, 0.004, 0.074, 0.14, 0.012, "233431")
        for i in range(5):
            y = 3.98 + 4.84 * i + k * 0.42
            # Paired stone piers, stepped pediment and a lintel of inset rosettes.
            box(y, 0.126, 1.19, 1.33, 0.083, 2.24, timber)
            for e in (-1, 1):
                box(y + 0.75 * e, 0.147, 1.254, 0.208, 0.307, 2.42, trim)
                box(y + 0.63 * e, 0.199, 1.174, 0.075, 0.053, 2.26, "877454")
                box(y + 0.75 * e, 0.2, 0.219, 0.286, 0.31, 0.32, low)
                for j in range(3):
                    box(y + e * (0.745 + 0.061 * j), 0.264, 2.23 + 0.065 * j, 0.322, 0.19, 0.064, trim)
                box(y + 0.316 * e, 0.182, 1.12, 0.552, 0.047, 2.024, "3D271E")
                for z, h in ((0.57, 0.77), (1.55, 0.94)):
                    box(y + 0.317 * e, 0.205, z, 0.475, 0.049, h, timber)
                b.path(arc(p(y + 0.142 * e, 0.263, 1.117), Y * 0.056, Z * 0.063, n=20), 0.0095, knob)
                b.ball(p(y + 0.142 * e, 0.235, 1.176), 0.024, knob, 10)
                box(y + 1.2 * e, 0.145, 1.13, 0.067, 0.213, 2.27, iron)
            for dz, w, d in (
                (2.41, 1.95, 0.36),
                (2.48, 2.04, 0.39),
                (2.67, 1.91, 0.29),
                (2.78, 2.12, 0.45),
            ):
                box(y, 0.158, dz, w, d, 0.14 if dz != 2.67 else 0.33, trim)
            box(y, 0.203, 2.62, 1.55, 0.222, 0.138, low)
            for j in range(-4, 5):
                b.ball(p(y + j * 0.154, 0.316, 2.622), (0.024, 0.053, 0.052), trim, 9)
            box(y, 0.26, 0.105, 1.72, 0.57, 0.104, trim)
            box(y - 0.939, 0.14, 1.74, 0.332, 0.053, 0.156, "225054")
            lettering(
                str(22 + i * 2 + (k + 1) // 2),
                p(y - 0.939, 0.171, 1.736),
                0.124,
                "FCF3D9",
                yaw=-k * pi / 2,
            )
            # Shop glow, wrought-iron balcony, varied shutters, water pipes.
            for z, dy in ((1.52, 2.28), (3.852, 2.28), (4.53, 0), (6.02, 0), (5.98, 2.28)):
                pane = glass if rng.random() > 0.25 else lit("FFCD80", 1.41)
                sash(
                    b,
                    p(y + dy, 0.04, z),
                    -k * pi / 2,
                    1.37 if dy else 1.31,
                    1.18 if z > 2 else 1.41,
                    pane,
                    trim,
                    timber,
                    3,
                    3,
                    blind=rng.uniform(0.05, 0.39),
                )
            for m in range(2):
                dx = 1.137 + 2.26 * m
                b.rod(p(y + dx, 0.139, 0.127), p(y + dx, 0.139, 6.988), 0.054, iron, n=10)
                for z in (0.475, 2.556, 3.93, 6.51):
                    b.rod(p(y + dx, 0.139, z), p(y + dx, 0.139, z + 0.083), 0.063, "6C776A", n=10)
            box(y, 0.37, 3.821, 2.48, 0.87, 0.095, low)
            for z in (3.891, 4.45, 4.515):
                box(y, 0.762, z, 2.43, 0.042, 0.047, iron)
            for j in range(-10, 11):
                box(y + j * 0.116, 0.762, 4.18, 0.021, 0.026, 0.67, iron)
            for e in (-1, 1):
                b.beam(p(y + e * 0.92, 0.057, 3.24), p(y + e * 0.92, 0.74, 3.8), 0.07, timber)
            for z in (5.02, 5.18, 5.37):
                b.path(
                    cubic(
                        p(y - 2.42, 0.36, z),
                        p(y - 1.24, 0.38, z - 0.33),
                        p(y + 1.22, 0.39, z - 0.18),
                        p(y + 2.42, 0.36, z),
                    ),
                    0.009,
                    "303938",
                    5,
                )
            for r in range(2):
                plant(
                    b,
                    p(y + 1.4 + r * 0.57, 0.46, 0.087),
                    rng.uniform(0.55, 1.28),
                    151 + i * 8 + r + k,
                    r % 2 == 0,
                )
            plant(b, p(y - 0.8, 0.47, 3.88), 0.74, 36 + i, flowers=True)
            b.rod(p(y - 0.985, 0.018, 2.36), p(y - 0.985, 0.461, 2.36), 0.018, iron, n=6)
            b.rod(p(y - 0.985, 0.461, 2.36), p(y - 0.985, 0.461, 2.202), 0.018, iron, n=6)
            b.lathe(
                p(y - 0.985, 0.461, 2.195),
                [(0.146, -0.025), (0.137, 0.0), (0.054, 0.042), (0.031, 0.069)],
                iron,
                14,
                cap=True,
            )
            b.ball(p(y - 0.985, 0.461, 2.155), (0.072, 0.072, 0.086), lit("FFCB7F", 6), 16)
            if i < 3:
                add_light(
                    "Lane · porcelain lamp",
                    "POINT",
                    p(y - 0.985, 0.506, 2.083),
                    energy=13,
                    color_hex="FFC68A",
                    size=0.102,
                )
        for j in range(3):
            y = 7.12 + j * 6.31
            z = 3.99 + rng.random()
            b.path(
                cubic(
                    p(y, 0.02, z),
                    p(y + 0.36, 0.791, z - 0.76),
                    p(y, 2.67, z - 0.33),
                    p(y + 0.08, 3.76, z + 0.03),
                ),
                0.009,
                iron,
                4,
            )
    rowhouses(b, (-17.8, 34, 0.0), 0.072, 8, 4.76, 7.85, 723, colonial=True)
    street_lamp(b, (0.94, 27.5, 0))
    b.build()
    for i in range(3):
        tree(((-1) ** i * (2.1 + i), 26 + i, 0), 6.2, 2.5, 407 + i)
    for i, s in enumerate((-1, 1)):
        build_commuter_bike(
            "Lane · parked " + str(i), location=(s * 1.16, 6.15 + i * 4, 0.008), rotation_z_deg=180 * i
        )


def cotton():
    pole = pivot("BambooPole_Pivot", at=(1.32, 3.14, 2.327))
    b = Batch("Bamboo · knuckles", pole)
    bamboo = surface("Bamboo", "BE9253", "wood")
    a = V((0.51, 0, 0.026))
    c = V((-2.98, 0, -0.221))
    b.rod(a, c, 0.026, bamboo, 0.019, 13)
    for j in range(15):
        p = a.lerp(c, (j + 0.25) / 15)
        b.rod(p, p + X * 0.013, 0.028 - j * 0.00037, "8E6234", n=10)
    b.build()
    # A hand reaches beyond the transom. Dress the wrist and curl the fingers.
    b = Batch("Helping hand", pole)
    cuff(
        b,
        (0.008, 0, 0.047),
        (0.77, -0.012, 0.112),
        mat_cotton("C5BEAF", "Lane cuff"),
        mat_cotton("ABA495", "Lane cuff seam"),
        wide=0.062,
        ring=0.039,
        tilt=0.028,
    )
    hand(b, (-0.051, 0, 0.037), -1, mat_skin_stylized(name="Pole hand"), grip=True)
    b.build()
    shirt = pivot("WhiteShirt_Pivot", pole, (-1.33, 0, -0.104))
    b = Batch("White cotton · curved yoke, placket and loose hem", shirt)
    hanger = "915830"
    linen = mat_cotton("F5F0DB", "White cotton", 0.64)
    bone = paint("ECDDBE", 0.34)
    b.path(arc((0, 0, -0.012), Y * 0.041, Z * 0.051, -1.6, 3.31, n=18), 0.0061, "534C30")
    b.path(
        [(0, 0, -0.05), (0, 0, -0.12), (-0.34, 0, -0.214), (0.34, 0, -0.214), (0, 0, -0.12)],
        0.009,
        hanger,
    )
    profile = [
        (-1.073, 0.35, 0.076),
        (-1.057, 0.345, 0.074),
        (-0.98, 0.36, 0.073),
        (-0.89, 0.345, 0.077),
        (-0.72, 0.319, 0.072),
        (-0.61, 0.322, 0.068),
        (-0.515, 0.346, 0.075),
        (-0.442, 0.367, 0.076),
        (-0.256, 0.362, 0.078),
        (-0.19, 0.326, 0.071),
        (-0.154, 0.178, 0.076),
        (-0.147, 0.092, 0.073),
    ]

    def shape(t, z, w, d):
        return V(
            (
                w * cos(t),
                d * sin(t) + 0.024 * sin(9 * cos(t) + z * 1.8) + 0.013 * cos(17 * cos(t) - z * 1.16),
                z + 0.023 * sin(4 * t) * max(0, -z - 0.56),
            )
        )

    b.rings([[shape(j * pi / 36, z, w, d) for j in range(72)] for z, w, d in profile], linen, cap=True)
    for k in (-1, 1):
        b.path(
            [
                (k * 0.22, 0.0, -0.24),
                (k * 0.329, 0.009, -0.29),
                (k * 0.445, 0.026, -0.478),
                (k * 0.508, 0.033, -0.711),
                (k * 0.521, 0.051, -0.89),
            ],
            [0.121, 0.131, 0.106, 0.085, 0.076],
            linen,
            16,
        )
        b.rod((k * 0.521, 0.051, -0.886), (k * 0.526, 0.057, -0.947), 0.082, linen, n=18)
        b.ball((k * 0.523, -0.023, -0.919), 0.011, bone, 10)
        b.prism(
            [
                (0.012 * k, -0.113, -0.188),
                (0.154 * k, -0.132, -0.285),
                (0.197 * k, -0.091, -0.158),
                (0.088 * k, -0.073, -0.113),
            ],
            Y * 0.011,
            linen,
        )
        b.path([shape(-pi / 2 + k * 0.05, z, w, d) - Y * 0.011 for z, w, d in profile], 0.0091, linen)
    for i in range(6):
        z = -0.278 - i * 0.126
        b.ball(shape(-pi / 2, z, 0.32, 0.081) - Y * 0.022, (0.012, 0.004, 0.012), bone, 10)
    b.path(
        [
            (0.136, -0.111, -0.351),
            (0.15, -0.111, -0.536),
            (0.216, -0.111, -0.581),
            (0.274, -0.106, -0.533),
            (0.283, -0.091, -0.351),
            (0.134, -0.111, -0.351),
        ],
        0.0022,
        bone,
    )
    b.build()
    return pole, shirt


def build(scene):
    setup_act_lighting(scene, 1, sun_azimuth_deg=28, enable_volume=False)
    houses()
    pole, shirt = cotton()
    aim(
        add_light("Lane · sky", "AREA", (0, 7.42, 7), energy=423, color_hex="D9EDFF", size=3.35),
        (0, 5, 1),
    )
    aim(
        add_light("Lane · morning", "AREA", (-0.4, 1.1, 3.65), energy=113, color_hex="FFF1D0", size=2.4),
        (0, 4, 1.22),
    )
    bike = build_commuter_bike("LaneBike", location=(0, 1.12, 0))
    root = bike["root"]
    drivetrain(bike)
    for sign in (-1, 1):
        pivot_hand = pivot("Lane · grey cuff", root, (sign * 0.26, 0.259, 1.061))
        b = Batch("Lane · trigger hand", pivot_hand)
        # Actual local grip endpoints of the swept stem from bike_rider.py.
        g = (sign * 0.0025, 0.007, -0.043)
        gripped_handlebar(b, g, (sign * 0.085, -0.082, -0.008), (sign * 0.075, -0.445, 0.073), sign)
        pivot("Lane · grip registration " + str(sign), pivot_hand, g)
        b.build()
        if sign > 0:
            locate(
                pivot_hand,
                (1, (0.027, -0.211, 1.254)),
                (12, (0.18, 0.099, 1.159)),
                (22, (0.26, 0.259, 1.061)),
            )
    cam, focus = create_cinema_camera(
        "Cam_Shot02", 26, (0, -0.542, 1.243), (0, 3.1, 1.25), 6.3, True, 0.03, 300
    )
    cam.parent = root
    focus.parent = root
    locate(
        focus,
        (1, (0, 3.1, 1.251)),
        (29, (0.241, 3.17, 1.91)),
        (47, (0.107, 3.1, 1.874)),
        (61, (0, 3.1, 1.28)),
        (150, (0, 3.1, 1.274)),
    )
    for f in range(1, 151):
        t = (f - 1) / 30
        twitch = 4.5 * sin(pi * min(1, max(0, (t - 0.09) / 0.4)))
        lift = 39 * damped_step(t, 0.56, 1.89, overshoot=0.035)
        tilt = radians(twitch + lift)
        sway = 0.236 * sin(max(0, t - 0.56) * 4.96) * exp(-max(0, t - 0.56) * 0.97)
        pole.rotation_euler.y = tilt
        pole.keyframe_insert(data_path="rotation_euler", frame=f)
        shirt.rotation_euler = (sway, -tilt * 0.89, 0)
        shirt.keyframe_insert(data_path="rotation_euler", frame=f)
        dist = 5.6 * damped_step(t, 1.65, 5.0, overshoot=0)
        root.location = (0.028 * sin(dist * 2), 1.12 + dist, 0)
        root.keyframe_insert(data_path="location", frame=f)
        for wheel in ("wheel_front", "wheel_rear"):
            bike[wheel].rotation_euler.x = -dist / WHEEL_RADIUS
            bike[wheel].keyframe_insert(data_path="rotation_euler", frame=f)
    return cam
