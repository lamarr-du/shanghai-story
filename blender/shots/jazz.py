"""18 · Three pearl valves. A brass rim. The second pair of shoes misses the beat."""

from math import tau, sin, cos, pi
from mathutils import Vector as V, Matrix
from blender.core.craft import Batch, X, Y, Z, arc, cubic, pivot, lit, paint, schedule, locate, aim
from blender.core.surfacing import surface
from blender.core.lighting import add_light, setup_act_lighting
from blender.core.camera import create_aim_and_focus_rig
from blender.core.materials import mat_skin_stylized, mat_cotton


def horn():
    root = pivot("Trumpet_Root", at=(0, 0.338, 1.441), yaw=-0.284)
    brass = surface("Jazz · lacquered brass", "E8B051", "steel", 0.196, 0.871, scale=1.77)
    nickel = paint("D3CEBF", 0.188, 0.928)
    ivory = paint("F8DFAF", 0.213, 0.09)
    shadow = paint("754223", 0.36, 0.51)
    b = Batch("Trumpet · bell flare and return slides", root)
    b.lathe(
        (0.087, 0.025, 0.023),
        [
            (0.0069, 0),
            (0.008, 0.074),
            (0.009, 0.124),
            (0.0114, 0.161),
            (0.0154, 0.19),
            (0.0214, 0.207),
            (0.0313, 0.223),
            (0.044, 0.231),
            (0.0641, 0.236),
            (0.0651, 0.238),
            (0.0644, 0.2397),
            (0.0618, 0.2393),
            (0.042, 0.232),
            (0.029, 0.224),
            (0.019, 0.21),
            (0.013, 0.189),
            (0.0097, 0.16),
            (0.0073, 0.124),
            (0.0061, 0.074),
        ],
        brass,
        58,
        Matrix.Rotation(pi / 2, 3, "Y"),
    )
    b.path(arc((0.326, 0.025, 0.023), Y * 0.0644, Z * 0.0644, n=66), 0.00164, brass, n=9)
    b.path(
        [(0.091, 0.025, 0.023), (-0.127, 0.025, 0.023)]
        + arc((-0.127, 0.025, -0.016), X * 0.039, Z * 0.039, pi / 2 + 0.019, 1.5 * pi, 20)
        + [(0.117, 0.025, -0.055)],
        0.0075,
        brass,
        14,
    )
    b.path(
        [(-0.191, -0.017, 0.012), (0.113, -0.017, 0.012)]
        + arc((0.113, -0.017, -0.019), X * 0.031, Z * 0.031, pi / 2 - 0.019, -pi / 2, 24)
        + [(0.011, -0.017, -0.05)],
        0.0074,
        brass,
        14,
    )
    b.rod((-0.239, -0.017, 0.012), (-0.144, -0.017, 0.012), 0.0069, nickel, 0.008, 16)
    for y, z, l in ((-0.026, -0.019, 0.061), (0.031, -0.014, 0.081)):
        p = V((0, y, z))
        b.path(
            [p - Z * 0.012, p + X * l - Z * 0.012]
            + arc(p + X * l, X * 0.012, Z * 0.012, -pi / 2 + 0.018, pi / 2, 16)
            + [p + Z * 0.012],
            0.0057,
            brass,
            11,
        )
    skin = mat_skin_stylized("BB805B", "Jazz · hand")
    wool = mat_cotton("262C35", "Jazz · wool")
    b.rod((-0.356, -0.144, -0.098), (-0.103, -0.095, 0.052), 0.057, wool, 0.041, 16)
    b.rod((-0.126, -0.101, 0.042), (-0.094, -0.091, 0.061), 0.039, ivory, n=14)
    b.ball((-0.058, -0.079, 0.078), (0.062, 0.033, 0.032), skin, 24)
    b.path(
        [
            (-0.101, -0.083, 0.057),
            (-0.096, -0.042, 0.044),
            (-0.073, -0.006, 0.011),
            (-0.031, -0.007, 0.013),
        ],
        [0.017, 0.014, 0.012, 0.009],
        skin,
        12,
    )
    # Supporting hand, between the slides.
    b.rod((-0.188, 0.016, -0.27), (-0.066, 0.054, -0.068), 0.051, wool, 0.037, 16)
    b.ball((-0.039, 0.047, -0.044), (0.047, 0.028, 0.039), skin, 17)
    for i in range(3):
        p = V((-0.027 + i * 0.027, 0, 0))
        b.lathe(
            p,
            [
                (0.0112, -0.062),
                (0.012, -0.059),
                (0.012, -0.053),
                (0.0104, -0.051),
                (0.0104, 0.013),
                (0.0119, 0.016),
                (0.0118, 0.044),
                (0.0128, 0.046),
                (0.0129, 0.051),
                (0.011, 0.053),
                (0.004, 0.053),
            ],
            brass,
            24,
            cap=True,
        )
        for z in (-0.055, -0.042, 0.012, 0.047, 0.051):
            b.path(arc(p + Z * z, X * 0.0125, Y * 0.0125, n=24), 0.00089, nickel, 7)
        b.ball(p + V((0, -0.01185, 0.026)), (0.00517, 0.0013, 0.0061), shadow, 12)
        b.rod(p + V((-0.0025, -0.0136, 0.026)), p + V((0.0025, -0.0136, 0.026)), 0.0005, nickel, n=6)
        b.path(
            [
                p + V((-0.018, 0.057, -0.054)),
                p + V((0.008, 0.01, -0.052)),
                p + V((0.008, -0.018, -0.048)),
                p + V((-0.008, -0.022, -0.036)),
            ],
            [0.013, 0.01, 0.01, 0.008],
            skin,
            8,
        )
        valve = pivot("Valve_" + str(i), root, p + Z * 0.073)
        c = Batch("Valve · ivory and finger " + str(i), valve)
        c.rod((0, 0, -0.034), (0, 0, 0), 0.00383, nickel, n=16)
        c.lathe(
            (0, 0, 0),
            [(0.005, -0.004), (0.0118, -0.002), (0.0122, 0.001), (0.011, 0.003)],
            brass,
            24,
            cap=True,
        )
        c.ball((0, 0, 0.002), (0.0099, 0.0099, 0.0018), ivory, 20)
        # The fingertip is parented to the valve; it cannot hover over a depressed key.
        start = V((-0.043 + i * 0.006, -0.061, 0.016))
        c.ball(start, (0.015, 0.016, 0.016), skin, 15)
        c.path([(-0.066 + i * 0.004, -0.078, 0.003), start], [0.017, 0.014], skin, 12)
        c.path(
            cubic(start, start + V((0.021, 0.019, 0.033)), (-0.007, -0.006, 0.036), (0, 0, 0.011), 18),
            [0.0125 - 0.0044 * j / 18 for j in range(19)],
            skin,
            10,
        )
        c.ball((0, 0, 0.011), (0.008, 0.008, 0.008), skin, 12)
        c.ball((0.006, -0.003, 0.015), (0.002, 0.0048, 0.0058), paint("E2A178", 0.34), 10)
        c.build()
        states = [
            (1, (1, 0, 1)),
            (15, (1, 0, 1)),
            (18, (0, 1, 0)),
            (30, (0, 1, 0)),
            (33, (1, 1, 0)),
            (45, (1, 1, 0)),
            (48, (0, 0, 1)),
            (64, (0, 0, 1)),
            (71, (0, 0, 0)),
            (120, (0, 0, 0)),
        ]
        schedule(valve, "location", [(f, p + Z * (0.073 - 0.0129 * st[i])) for f, st in states])
    b.build()
    schedule(
        root,
        "rotation_euler",
        [
            (
                f,
                (
                    0.013 * sin(f * 0.079),
                    -0.028 + 0.026 * cos(f * 0.11),
                    -0.284 + 0.021 * sin(0.17 * f),
                ),
            )
            for f in range(1, 123, 4)
        ],
    )
    return root


def bass_and_beat():
    amber = surface("Bass · maple", "944520", "wood", 0.29, scale=2.4, contrast=0.85)
    rose = surface("Bass · fingerboard", "301812", "wood", 0.36)
    ivory = paint("ECD4AE", 0.36)
    wire = paint("ECE6D7", 0.23, 0.8)
    root = pivot("DoubleBass_Root", at=(0.999, 2.63, 0.0))
    b = Batch("Double bass · bouts, bridge, strings and f-holes", root)
    contour = [
        (0.176, 0.04),
        (0.206, 0.154),
        (0.263, 0.239),
        (0.39, 0.317),
        (0.501, 0.333),
        (0.621, 0.293),
        (0.742, 0.191),
        (0.843, 0.154),
        (0.935, 0.192),
        (0.979, 0.246),
        (1.16, 0.223),
        (1.257, 0.157),
        (1.314, 0.053),
    ]
    b.rings(
        [
            [(r * cos(tau * i / 32), 0.147 * sin(tau * i / 32), z) for i in range(32)]
            for z, r in contour
        ],
        amber,
        cap=True,
    )
    b.rod((0, 0, 0), (0, 0, 0.221), 0.013, wire, n=10)
    b.box((0, -0.166, 1.366), (0.082, 0.078, 0.959), rose)
    b.box((0, -0.198, 0.694), (0.183, 0.06, 0.058), ivory)
    b.box((0, -0.168, 0.422), (0.119, 0.085, 0.224), rose)
    for k in (-1, 1):
        b.path(
            cubic(
                (k * 0.171, -0.138, 0.811),
                (k * 0.227, -0.148, 0.712),
                (k * 0.096, -0.16, 0.717),
                (k * 0.183, -0.156, 0.602),
            ),
            0.009,
            rose,
        )
    for j in range(4):
        x = 0.014 * (j - 1.5)
        b.path([(x, -0.21, 0.411), (x, -0.234, 0.694), (x, -0.207, 1.87)], 0.00256, wire, 6)
        b.rod((0, 0, 1.71 + j * 0.05), (0.10 * (-1) ** j, 0, 1.71 + j * 0.05), 0.012, wire, n=8)
    b.ball((0, -0.07, 1.912), (0.056, 0.088, 0.066), amber, 16)
    b.build()
    schedule(
        root, "rotation_euler", [(f, (0, 0.071 * sin(f * 0.078), -0.16)) for f in range(1, 126, 5)]
    )
    # Two seated listeners. Ankles stay covered by the pleated trouser hems;
    # heel pivots sit exactly on the floor, never at the centre of a shoe.
    for j, sx in enumerate((0.118, 0.65)):
        trouser = mat_cotton("3B3B44" if j == 0 else "784E39", "Lounge · trousers " + str(j))
        leather = paint("322322" if j else "24232B", 0.29, 0.29)
        b = Batch("Club · low stool and legs " + str(j))
        b.rod((sx, 2.316, 0.0), (sx, 2.316, 0.498), 0.027, wire, n=12)
        b.ball((sx, 2.316, 0.489), (0.201, 0.203, 0.042), rose, 20)
        for k in (-1, 1):
            p = V((sx + 0.116 * k, 2.016 + 0.043 * k, 0.0))
            b.rod(p + Z * 0.068, p + Z * 0.497, 0.067, trouser, 0.081, 14)
            b.rod(p + Z * 0.132, p + Z * 0.159, 0.073, trouser, n=14)
            b.rod(p + Z * 0.473, p + V((-0.027 * k, 0.401, 0.541)), 0.082, trouser, 0.099, 16)
            shoe = pivot("ListenerShoe_" + str(j) + "_" + str(k), at=p + Y * 0.044)
            f = Batch("Club · sole and derby vamp", shoe)
            f.ball((0, -0.116, 0.027), (0.063, 0.151, 0.023), paint("211D1E", 0.35), 18, 8)
            f.box((0, -0.037, 0.016), (0.086, 0.066, 0.031), "211B1A")
            f.ball((0, -0.117, 0.067), (0.061, 0.149, 0.049), leather, 20)
            f.ball((0, -0.056, 0.093), (0.059, 0.061, 0.051), leather, 18)
            # Saddle-stitch welt and eyelets, set into the curved leather.
            f.path(arc((0, -0.116, 0.047), X * 0.058, Y * 0.145, n=32), 0.00271, "7A4A2E", n=5)
            f.ball((0, -0.107, 0.108), (0.036, 0.069, 0.0195), leather, 20)
            for m in range(5):
                for side in (-1, 1):
                    p = V((side * 0.022, -0.088 - 0.012 * m, 0.124 - 0.0016 * m))
                    f.ball(p, (0.0047, 0.0047, 0.002), "8D7754", 8)
                    f.rod(p, p + V((-side * 0.044, -0.011, 0.0011)), 0.00177, "997B54", n=5)
            f.build()
            if k == (-1 if j else 1):
                schedule(
                    shoe,
                    "rotation_euler",
                    [
                        (f, (-0.274 * max(0, sin((f - 73 - j * 4.5) * pi / 12)) ** 2, 0, 0.052 * k))
                        for f in range(1, 122, 2)
                    ],
                )
        b.build()


def lounge(scene):
    setup_act_lighting(scene, 3, enable_volume=False)
    for n in scene.world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs["Strength"].default_value = 0.014
    horn()
    bass_and_beat()
    bg = Batch("Lounge · rosewood fluting and amber sconces")
    wood = surface("Lounge · rosewood", "612D1F", "wood", 0.32)
    brass = paint("CF8845", 0.26, 0.61)
    for i in range(42):
        bg.box((0, i * 0.142 - 1.3, -0.033), (9, 0.141, 0.066), wood)
    bg.box((0, 3.61, 1.88), (8, 0.16, 4.1), wood)
    for i in range(35):
        x = -3.5 + i * 0.218
        bg.box((x, 3.434, 1.88), (0.032, 0.127, 3.84), brass)
        if i % 3 == 0:
            bg.rod((x, 3.23, 0.86), (x, 3.23, 1.83), 0.035, brass, n=9)
            bg.ball((x, 3.23, 1.669), (0.079, 0.082, 0.193), lit("FFD294", 7), 14)
    bg.build()
    for p, q, w, c, s in [
        ((-0.29, -0.16, 1.927), (0.0, 0.32, 1.4), 14, "FFE1B2", 0.341),
        ((0.511, 0.648, 1.87), (0.03, 0.34, 1.45), 28, "FFB35E", 0.671),
        ((0.108, 1.216, 1.228), (0.388, 2.16, 0.0), 37, "FFBF75", 0.591),
        ((1.736, 2.031, 2.17), (0.903, 2.63, 1.05), 42, "FFC27F", 0.932),
    ]:
        aim(add_light("Jazz · tungsten strip", "AREA", p, energy=w, color_hex=c, size=s), q)
    cam, look, focus = create_aim_and_focus_rig(
        "Cam_Shot18", 75, (0.222, -0.536, 1.573), (0, 0.321, 1.468), (0, 0.321, 1.468), 5.42, 0.009, 48
    )
    locate(
        cam,
        (1, (0.18, -0.449, 1.578)),
        (53, (0.517, -0.547, 1.556)),
        (77, (0.675, -0.312, 1.408)),
        (98, (0.632, 0.16, 1.021)),
        (120, (0.476, 0.331, 0.756)),
    )
    for target in (look, focus):
        locate(
            target,
            (1, (-0.039, 0.31, 1.475)),
            (35, (0.029, 0.321, 1.481)),
            (61, (0.184, 0.288, 1.46)),
            (71, (0.331, 0.245, 1.438)),
            (83, (0.86, 2.486, 0.963)),
            (100, (0.419, 1.975, 0.245)),
            (120, (0.382, 1.903, 0.123)),
        )
    return cam
