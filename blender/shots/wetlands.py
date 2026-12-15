"""10–12 · An egret's first downstroke, a knotted net, tidal light."""

from random import Random
from math import sin, cos, pi, tau
from mathutils import Vector as V
from blender.core.craft import (
    Batch,
    X,
    Y,
    Z,
    arc,
    cubic,
    pivot,
    lit,
    paint,
    schedule,
    locate,
    aim,
    frame,
)
from blender.core.surfacing import surface, masonry
from blender.core.camera import create_cinema_camera, create_aim_and_focus_rig
from blender.core.scene import damped_step
from blender.core.lighting import add_light
from blender.assets.garden import blade, coppice, foliage
from blender.assets.nature import build_dongtan_bird_flock_gn
from .canals import day, water
from .qibao import pin_wing


def feather(b, p, q, width, mat, rib=None):
    p = V(p)
    q = V(q)
    d = q - p
    side = d.cross(Z).normalized() * width

    def pos(u, v):
        return p + d * u + side * v * (sin(u * pi) ** 0.51) + Z * (0.017 * (1 - v * v) - 0.051 * u * u)

    b.rings([[pos(i / 8, k * 0.5) for k in range(-2, 3)] for i in range(9)], mat, loop=False)
    if rib:
        b.path([pos(i / 9, 0) for i in range(9)], 0.0013, rib, 4)
    return pos(1, 0)


def egret():
    bird = pivot("HeroEgret_Root")
    white = surface("Egret · ivory", "F1EEE0", "silk", 0.51, scale=0.3, contrast=0.51)
    silver = surface("Egret · white-grey", "C7D3D5", "silk", 0.46, scale=0.32)
    warm = paint("E7D2AD", 0.41)
    black = paint("262525", 0.36)
    eye = paint("101619", 0.21, 0.23)
    gold = paint("CCA233", 0.37)
    b = Batch("Egret · neck, plumes, cere and eye", bird)
    # Torso loft, from the tail to the shoulder, pitched into flight.
    rings = []
    for x, w, h, z in [
        (-0.374, 0.015, 0.013, 0.034),
        (-0.23, 0.085, 0.061, 0.018),
        (-0.139, 0.115, 0.09, 0.002),
        (0.006, 0.124, 0.118, 0),
        (0.109, 0.109, 0.109, 0.005),
        (0.177, 0.073, 0.081, 0.025),
        (0.212, 0.044, 0.049, 0.045),
    ]:
        rings.append([(x, w * cos(tau * j / 22), z + h * sin(tau * j / 22)) for j in range(22)])
    b.rings(rings, white, cap=True)
    for s in (-1, 1):
        for i in range(14):
            a = i / 14
            p = V((0.056, s * 0.104, -0.026 + 0.051 * a))
            q = V((-0.307 - 0.076 * sin(a * pi), s * (0.014 + 0.076 * a), 0.013 + 0.099 * a))
            b.path(
                cubic(p, p - X * 0.18 + Z * 0.034, q - X * 0.035, q, 10),
                [0.0093 * (1 - j / 12) for j in range(11)],
                silver if i % 5 == 0 else white,
                5,
            )
    neck = cubic((0.165, 0, 0.011), (0.411, 0, -0.019), (0.151, 0, 0.206), (0.269, 0, 0.251), 19)[
        :-1
    ] + cubic((0.269, 0, 0.251), (0.324, 0, 0.274), (0.404, 0, 0.298), (0.459, 0, 0.298), 16)
    b.path(
        neck,
        [0.064 - 0.033 * min(1, i / 16) + 0.007 * max(0, i - 25) / 10 for i in range(36)],
        white,
        16,
    )
    b.ball((0.477, 0, 0.301), (0.087, 0.048, 0.055), white, 28, 14)
    for j in range(5):
        q = V((0.413, 0.011 * (j - 2), 0.327))
        b.path(
            cubic(
                q, q - X * 0.045 + Z * 0.031, q - X * 0.082, q - X * (0.169 - 0.011 * j) - Z * 0.053, 13
            ),
            [0.0035 * (1 - k / 15) for k in range(14)],
            white,
            5,
        )
    for s in (-1, 1):
        b.ball((0.516, s * 0.035, 0.302), (0.052, 0.01, 0.022), gold, 15)
        b.ball((0.498, s * 0.045, 0.308), (0.012, 0.006, 0.012), gold, 16)
        b.ball((0.498, s * 0.051, 0.308), (0.0071, 0.003, 0.0071), eye, 14)
        b.ball((0.501, s * 0.054, 0.311), 0.0018, lit("FFFAD7", 2), 8)
    b.rod((0.523, 0, 0.305), (0.739, 0, 0.288), 0.019, "D99023", 0.0011, 12)
    b.rod((0.523, 0, 0.285), (0.729, 0, 0.287), 0.013, "976526", 0.0008, 12)
    for s in (-1, 1):
        b.rod((0.546, 0.017 * s, 0.295), (0.736, 0, 0.287), 0.0028, black, 0.0009, 6)
    b.build()
    wings = []
    legs = []
    tip = None
    for side in (-1, 1):
        joint = pivot("Egret · shoulder " + str(side), bird, (0.058, side * 0.031, 0.056))
        hand = pivot("Egret · wrist " + str(side), joint, (0.043, side * 0.352, 0.096))
        wings.append((joint, hand, side))
        f = Batch("Egret · secondaries " + str(side), joint)
        f.path(
            [(0, 0, 0), (-0.066, 0.154 * side, 0.061), (0.044, 0.352 * side, 0.096)],
            [0.069, 0.05, 0.024],
            white,
            14,
        )
        for i in range(15):
            t = i / 14
            p = (0.016 * t, 0.353 * t * side, 0.089 * t)
            q = (
                -0.285 - 0.084 * sin(pi * t) + 0.104 * t,
                (0.131 + 0.334 * t) * side,
                0.045 + 0.106 * t,
            )
            feather(f, p, q, 0.037, white if i % 3 else silver, warm)
        f.build()
        f = Batch("Egret · primaries " + str(side), hand)
        for i in range(12):
            t = i / 11
            p = (0.028 * t, 0.151 * t * side, 0.021 * t)
            q = (
                -0.292 * (1 - t) - 0.139 * t,
                side * (0.129 + 0.385 * sin(pi * t / 2)),
                0.012 + 0.014 * cos(pi * t),
            )
            pos = feather(f, p, q, 0.041 - 0.015 * t, white if i % 5 else silver, warm)
            if i == 11 and side == -1:
                tip = pivot("Egret · matched feather", hand, pos)
        f.build()
        leg = pivot("Egret · long shank " + str(side), bird, (-0.132, side * 0.039, -0.058))
        legs.append((leg, side))
        b = Batch("Egret · feet", leg)
        b.path([(0, 0, 0), (-0.13, 0, -0.177), (-0.16, 0, -0.427)], [0.014, 0.01, 0.007], black, 9)
        b.build()
        toes = pivot("Egret · toes " + str(side), leg, (-0.16, 0, -0.427))
        fl = Batch("Egret · curled toes", toes)
        for k in (-1, 0, 1):
            fl.path(
                [(0, 0, 0), (0.05, 0.018 * k, -0.02), (0.112, 0.042 * k, -0.022)],
                [0.006, 0.004, 0.001],
                gold,
                6,
            )
        fl.build()
        schedule(
            toes,
            "rotation_euler",
            [(1, (0, 0, 0)), (16, (0, 1.98, 0)), (32, (0, 2.12, 0)), (90, (0, 2.14, 0))],
        )
    return bird, wings, legs, tip


def rush(b, p, size, rng):
    for j in range(9):
        q = V(p) + V((rng.uniform(-0.11, 0.11), rng.uniform(-0.11, 0.11), 0))
        d = frame(rng.random() * tau) @ X
        h = size * rng.uniform(0.49, 1)
        blade(
            b,
            q,
            (d * 0.21 + Z * 0.84) * h,
            0.031 * h,
            rng.choice(("6C6C32", "BCA04E", "D5A763", "8E7D3B", "6B8037")),
        )
        if j % 5 == 0:
            b.rod(q, q + (Z + d * 0.09) * h, 0.006 * h, "AD9453", n=4)
            b.rod(q + (Z + d * 0.09) * h, q + (Z * 1.14 + d * 0.14) * h, 0.024 * h, "D9B775", 0.008, 5)


def forest(scene):
    day(scene, 136)
    water(scene, "152F30", strength=0.046)
    rng = Random(1010)
    b = Batch("Fengxian · cypress knees and bank")
    soil = surface("Forest · damp edge", "544E32", "mud", 0.65)
    bark = surface("Redwood · fluted bark", "734631", "bark", 0.81, scale=3.1)
    b.box((8, 28, -0.264), (168, 47, 1.079), soil)
    for i in range(236):
        p = V((rng.uniform(-23, 32), rng.uniform(4.85, 22), 0.19))
        h = rng.uniform(8.3, 19)
        r = rng.uniform(0.102, 0.34)
        b.path(
            [p - Z * 0.28, p + Z * 0.21, p + Z * 0.82, p + Z * 2.06, p + Z * h],
            [r * 2.01, r * 1.6, r * 1.12, r, r * 0.29],
            bark,
            10,
        )
        for j in range(4):
            d = frame(j * 1.57 + 1.7 * i) @ X
            b.rod(p + d * r * 2.5, p + Z * 0.73, r * 0.53, bark, r * 0.074, 6)
            a = p + Z * rng.uniform(1.89, 6.52)
            b.rod(a, a + d * 0.89 + Z * 0.64, r * 0.26, bark, 0.031, 6)
    for i in range(148):
        x = rng.uniform(-11, 24)
        y = rng.uniform(3.72, 6.65)
        b.ball((x, y, 0.053), (0.694, 0.622, rng.uniform(0.13, 0.38)), soil, 8)
        rush(b, (x, y, 0.16), rng.uniform(0.52, 1.19), rng)
    for i in range(30):
        coppice(
            b,
            (rng.uniform(-29, 29), 25, 0.22),
            rng.uniform(5.9, 12.3),
            rng.uniform(2.3, 5.4),
            352 + i,
            count=5,
        )
    for i in range(98):
        p = V((rng.uniform(-12, 23), rng.uniform(2, 9), rng.uniform(1.1, 4.1)))
        foliage(
            b,
            rng,
            p,
            (0.526, 0.668, 0.314),
            98,
            ["243F22", "5C762E", "98A542", "748C23", "C2943C"],
            0.113,
        )
    for i in range(216):
        p = V((rng.uniform(-5, 16), rng.uniform(-1.84, 4.1), 0.008))
        blade(b, p, (0.077, 0.024, 0.007), 0.027, rng.choice(("88673C", "C89B46", "7E8034")))
    for x, y, r in (
        (-1.36, -3.6, 0.281),
        (3.384, -3.64, 0.16),
        (8.136, -3.16, 0.22),
        (11.71, -4.3, 0.47),
    ):
        b.rod((x, y, -0.47), (x - 0.21, y, 8), r, bark, r * 0.69, 13)
    b.build()
    aim(
        add_light(
            "Waterway · bounce", "AREA", (6, -3.8, 7.0), energy=156, color_hex="E7F3FF", size=8.37
        ),
        (5, 0, 0.564),
    )
    bird, wings, legs, tip = egret()
    cam, focus = create_cinema_camera(
        "Cam_Shot10", 85, (-0.1, -6.56, 0.876), (0.25, 0, 0.628), 4.6, True, 0.012, 500
    )
    for f in range(1, 91):
        t = (f - 1) / 30
        phase = 7.16 * t
        air = damped_step(t, 0.012, 0.582, overshoot=0)
        x = 0.48 + 3.66 * t
        z = 0.509 + 0.476 * t + 0.064 * sin(phase)
        bird.location = (x, 0, z)
        bird.rotation_euler = (0, -0.063 * sin(phase) - 0.013, 0.042)
        bird.keyframe_insert(data_path="location", frame=f)
        bird.keyframe_insert(data_path="rotation_euler", frame=f)
        for joint, hand, k in wings:
            joint.rotation_euler.x = k * (0.817 * cos(phase + 0.13) + 0.035)
            hand.rotation_euler.x = k * (0.43 * cos(phase - 0.659) - 0.163)
            joint.keyframe_insert(data_path="rotation_euler", frame=f)
            hand.keyframe_insert(data_path="rotation_euler", frame=f)
        for leg, k in legs:
            leg.rotation_euler.y = air * (1.04 + 0.11 * k) + 0.026 * sin(phase)
            leg.keyframe_insert(data_path="rotation_euler", frame=f)
        cam.location = (x - 0.774, -6.56, 0.858 + 0.338 * t)
        focus.location = (x - 0.104, 0.0, 0.614 + 0.463 * t)
        cam.keyframe_insert(data_path="location", frame=f)
        focus.keyframe_insert(data_path="location", frame=f)
    for i in range(6):
        b = Batch("Kick-off ripple " + str(i))
        b.path(arc((0, 0, 0), X * 0.36, Y * 0.295, n=49), 0.0042, paint("8BABA5", 0.19, 0.54), 6)
        o = b.build(loc=(0.242 + 0.162 * (i % 2), 0.039 * (-1) ** i, 0.009))
        f = 1 + i * 2
        schedule(
            o, "scale", [(f - 1, (0, 0, 0)), (f + 3, (0.29, 0.29, 0.54)), (f + 29, (1.84, 1.84, 0.1))]
        )
    pin_wing(scene, cam, tip, 1, 22, "shot10_wing")
    return cam


def bay(scene):
    day(scene, 96)
    water(scene, "1D4852", extent=1100, strength=0.123, wavelength=1.77)
    rng = Random(931)
    b = Batch("Jinshan · islands, breakwater and two converging wakes")
    for centre, y0, w, h, col in [
        (-112, 596, 96, 13, "8A9890"),
        (72, 566, 92, 25, "8CA29D"),
        (15, 403, 78, 18, "4D6A6C"),
        (-58, 381, 35, 10, "4A6165"),
        (32, 354, 49, 11, "3B5D5A"),
    ]:
        rows = []
        for k in range(8):
            row = []
            for j in range(121):
                u = j / 60 - 1
                top = (
                    h
                    * max(0, 1 - u * u) ** 0.71
                    * (0.751 + 0.231 * cos(7 * u + y0) + 0.12 * sin(19 * u) + 0.024 * cos(55 * u))
                )
                row.append(
                    (
                        centre + u * w,
                        y0 - 8 * k + rng.uniform(-1.1, 1.1),
                        top * (1 - k / 7) + rng.uniform(-0.669, 0.66) - 0.66,
                    )
                )
            rows.append(row)
        b.rings(rows, col, soft=True, loop=False)
    slate = masonry(
        "Jinshan · wet seawall", "57534B", "48483B", "242B30", size=(1.27, 0.31), joint=0.026
    )
    b.box((0, 0.711, 0.15), (12, 0.851, 0.412), slate)
    for i in range(6):
        x = -0.989 + i * 0.607
        b.rod((x, 0.41, 0.16), (x + 0.044, 0.48, 0.777), 0.061, "735038", n=8)
    for i in range(2):
        for j in range(4):
            off = (j - 1.5) * 0.192
            pts = cubic(
                (-18 + i * 36 + off, 13, 0.012),
                (-12 + i * 24, 22 + off, 0.018),
                (-4 + i * 8, 43 + off, 0.013),
                (3 - i * 6 + off, 65, 0.0021),
                46,
            )
            b.path(
                pts,
                [0.017 + 0.071 * sin(j * pi / 46) ** 2 for j in range(47)],
                paint("D1E2D5", 0.31, 0.5),
                5,
            )
    b.build()
    from .canals import sampan

    for i in range(2):
        boat = sampan("Jinshan · boat " + str(i))
        boat.rotation_euler.z = 1.39 if i != 1 else -1.39
        x = (-9.1, 16, -20)[i]
        y = (74, 109, 97)[i]
        locate(boat, (1, (x, y, 0.006)), (90, (x + (4 if i != 1 else -5), y - 1.1, 0.093)))
    # Slub twine is rendered as a three-ply helix at the readable knots.
    root = pivot("Jinshan · mended net", at=(0, 0, 1.395))
    b = Batch("Jinshan · bundled knots and scalloped edge", root)
    twine = surface("Twine · sisal", "7E5C3A", "silk", 0.64, scale=0.67)
    strand = "B59969"
    red = "A34326"

    dew = paint("526B65", 0.104, 0.38)
    fleck = surface("Net · frayed bright ends", "AC926B", "silk", 0.792, scale=0.87)
    salts = Random(41831)

    def knot(i, j):
        return V((i * 0.109, -0.026 * cos(i * 0.82 + j * 0.49) + 0.004 * sin(j * 3), j * 0.095))

    def line(p, q, m, thick=False):
        d = q - p
        b.rod(p, q, 0.0048 if thick else 0.0031, m, n=8)
        if thick:
            side = Y.cross(d).normalized()
            b.path(
                [
                    p + d * (k / 29) + 0.0044 * (Y * sin(1.58 * k) + side * cos(1.58 * k))
                    for k in range(30)
                ],
                0.0013,
                strand,
                4,
            )

    for i in range(-8, 4):
        for j in range(-6, 7):
            if (i + j) % 2:
                continue
            if i == 0 and j == 0:
                continue
            p = knot(i, j)
            near = abs(i) < 4 and abs(j) < 4
            b.ball(p, (0.009, 0.006, 0.009), twine, 9)
            for k in (-1, 1):
                if i == 3 or (i + 1 == 0 and j + k == 0):
                    continue
                q = knot(i + 1, j + k)
                line(p, q, twine, near)
            if near:
                b.path(arc(p, X * 0.008, Y * 0.006 + Z * 0.006, n=12), 0.0024, strand, 5)
                b.rod(p, p + V((0.014, 0.001, 0.011)), 0.0019, twine, 0.00043, 5)
                for k in range(7):
                    ex = V(
                        (
                            salts.uniform(-0.011, 0.011),
                            salts.uniform(-0.004, 0.004),
                            salts.uniform(-0.019, 0.015),
                        )
                    )
                    a = p + ex * 0.225
                    b.path([a, a + ex * 0.67, a + ex], [0.00083, 0.00045, 0.00009], fleck, n=4)
                if (i + j) % 6 == 2:
                    r = salts.uniform(0.0019, 0.0037)
                    b.ball(p + V((r, -0.004, -0.011)), (r, r * 0.94, r * 1.43), dew, n=12, lat=7)
    repair = [
        knot(-2, 0),
        knot(-1, 1),
        knot(0, 2),
        knot(1, 1),
        knot(2, 0),
        knot(1, -1),
        knot(0, -2),
        knot(-1, -1),
        knot(-2, 0),
    ]
    for p, q in zip(repair, repair[1:]):
        line(p - Y * 0.006, q - Y * 0.006, red, True)
    for j in range(-5, 5):
        line(knot(3, j), knot(3, j + 1), twine, True)
    b.build()
    buoy = pivot("Jinshan · red float", root, knot(1, 1))
    b = Batch("Buoy · chipped seam and eyelet", buoy)
    orange = surface("Net cork", "C04526", "paint", 0.38, scale=1.75, contrast=1.18)
    b.rod((0, 0, 0.007), (0, -0.036, -0.044), 0.0047, twine, n=8)
    b.ball((0, -0.035, -0.079), (0.033, 0.033, 0.057), orange, 22, 13)
    b.lathe((0, -0.035, -0.079), [(0.03342, -0.008), (0.03386, 0.007)], "E7CA8C", 26)
    b.path(arc((0, -0.035, -0.041), X * 0.027, Y * 0.027, n=21), 0.00276, twine)
    b.build()
    for f in range(1, 92, 3):
        root.location.y = 0.041 * sin(f * 0.104)
        root.rotation_euler = (0.119 * sin(f * 0.078), 0.081 * sin(f * 0.089), -0.05)
        root.keyframe_insert(data_path="location", frame=f)
        root.keyframe_insert(data_path="rotation_euler", frame=f)
        buoy.rotation_euler = (0.151 * sin(f * 0.106), -0.39 + 0.37 * sin(f * 0.149), -0.063)
        buoy.keyframe_insert(data_path="rotation_euler", frame=f)
    cam, look, focus = create_aim_and_focus_rig(
        "Cam_Shot11", 50, (-0.048, -0.924, 1.39), (0.0, 84, 0.417), (0.0, 0, 1.39), 5.95, 0.009, 1510
    )
    locate(
        cam,
        (1, (-0.048, -0.924, 1.39)),
        (37, (0.02, -0.817, 1.4)),
        (62, (0.221, -0.704, 1.46)),
        (90, (0.618, -0.647, 1.51)),
    )
    locate(look, (1, (0, 85, 0.252)), (90, (1.84, 85, -2.01)))
    locate(
        focus,
        (1, (0, -0.008, 1.394)),
        (28, (0.01, -0.037, 1.398)),
        (46, (0.022, -0.012, 1.4)),
        (53, (0.035, 1.87, 1.42)),
        (61, (0.051, 14.87, 1.473)),
        (90, (4.9, 177, 1.925)),
    )
    return cam


def shorebird(col):
    """Use geometry slots, not world Z, for a dark back and pale underwing."""
    b = Batch("DongtanBird_Proto", col=col)
    back = paint("3B423D", 0.64)
    belly = lit("F9F4DA", 1.82)
    b.ball((-0.011, 0, 0.018), (0.365, 0.106, 0.086), back, 10, 5)
    b.ball((0.196, 0, -0.031), (0.209, 0.074, 0.056), belly, 8, 4)
    b.rod((0.341, 0, 0.019), (0.544, 0, 0.025), 0.023, "3D3126", 0.004, n=5)
    for k in (-1, 1):
        for z, m in ((0.017, back), (-0.017, belly)):
            ring = [
                (0.177, 0, 0.041 + z),
                (0.143, k * 0.422, 0.084 + z),
                (-0.145, k * 0.947, 0.117 + z),
                (-0.22, k * 1.01, 0.124 + z),
                (-0.214, k * 0.74, 0.104 + z),
                (-0.209, k * 0.42, 0.071 + z),
                (-0.199, 0, 0.019 + z),
            ]
            b.poly(ring if (k * z > 0) else ring[::-1], m)
        b.poly([(-0.316, 0, 0.017), (-0.531, 0.104 * k, 0.075), (-0.448, 0, 0.07)], back)
    return b.build()


def dongtan(scene):
    day(scene, 94)
    water(scene, "285966", extent=540, strength=0.131, wavelength=0.75)
    b = Batch("Dongtan · tidal creek fingers")
    rng = Random(1212)
    peat = surface("Dongtan · mud", "645C4C", "terrain", 0.53, scale=1.37)
    salt = surface("Dongtan · drying bank", "A19065", "terrain", 0.64)
    reed = surface("Dongtan · rust reeds", "9A7435", "terrain", 0.79)
    moss = surface("Dongtan · moss", "72713D", "terrain")

    def height(x, y):
        # Smooth tidal fingers of diminishing width, not independent flat strips.
        channel = 66 + 10 * sin(x * 0.034) + 6 * sin(x * 0.075 + 1.02) + 1.48 * sin(0.181 * x)
        primary = abs(y - channel) - 9.1 - 4.7 * sin(x * 0.062)
        a = abs(x + 20 - 0.36 * (y - 55) - 11 * sin(0.126 * y)) - 2.8
        c = abs(x - 35 + 0.46 * (y - 62) + 7 * cos(0.143 * y)) - 3.71
        d = abs(y - 108 + 15 * sin(x * 0.059) + 8 * cos(x * 0.077)) - 0.94
        side = min(a if y < 88 else 99, c if y > 53 else 99, d)
        rip = (
            0.31 * sin(x * 0.749 + y * 0.543)
            + 0.27 * sin(0.264 * y + x * 0.415)
            + 0.23 * cos(x * 0.39 + y * 0.18)
        )
        outer = max(
            0,
            abs(x) - 68 - 14 * sin(y * 0.087 + x * 0.067),
            y - 165 - 11 * sin(0.129 * x) - 14 * cos(0.061 * x),
        )
        return max(
            -1.3,
            min(1.5, 0.123 * min(primary, side) + rip * 0.32 + 0.045 * cos(y * 0.927)) - outer * 0.083,
        )

    rows = []
    for j in range(188):
        y = 4 + j * 1.123
        row = []
        for i in range(231):
            x = -114 + 1.09 * i
            row.append((x, y, height(x, y)))
        rows.append(row)
    for j in range(len(rows) - 1):
        for i in range(len(rows[0]) - 1):
            p = rows[j][i]
            z = p[2]
            xf, yf = p[:2]
            exposed = z + 0.112 * sin(xf * 0.176 + yf * 0.293) + 0.073 * cos(yf * 0.374)
            mat = (
                peat
                if exposed < 0.378
                else salt
                if exposed < 0.771
                else moss
                if exposed < 1.284
                else reed
            )
            b.poly([p, rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]], mat, True)
    for i in range(2578):
        x = rng.uniform(-61, 98)
        y = rng.uniform(21, 139)
        z = height(x, y)
        if z < 0.53:
            continue
        p = V((x, y, z - 0.114))
        for k in range(6):
            q = p + V((rng.uniform(-0.49, 0.49), rng.uniform(-0.31, 0.31), 0))
            blade(
                b,
                q,
                (rng.uniform(0.04, 0.46), 0.046, rng.uniform(0.74, 1.465)),
                0.049,
                rng.choice(("A58A49", "BE9E61", "BD9E53", "7E783D")),
            )
    b.build()
    build_dongtan_bird_flock_gn(count=420, turn_frame=31, n_frames=150)
    cam, focus = create_cinema_camera(
        "Cam_Shot12", 32, (-18, -24, 49), (1, 68, 2.512), 9, False, 0.071, 2010
    )
    schedule(cam, "location", [(1, (-18, -24, 49)), (150, (16, -17, 51.1))], linear=True)
    schedule(focus, "location", [(1, (1, 68, 2.51)), (150, (28, 72, 4.47))], linear=True)
    return cam
