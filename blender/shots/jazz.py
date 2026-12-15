"""18 · Three pearl valves. A brass rim. The second pair of shoes misses the beat."""

from math import tau, sin, cos, pi, sqrt
from mathutils import Vector as V, Matrix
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
)
from blender.core.surfacing import surface
from blender.core.lighting import add_light, setup_act_lighting
from blender.core.camera import create_aim_and_focus_rig
from blender.core.materials import mat_skin_stylized, mat_cotton
from blender.core.fibres import leather
from blender.assets.hands import cuff, digit, palm
from blender.assets.tailor import stitch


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
    hem = mat_cotton("BAAEA0", "Jazz · threadbound shirt cuff", 0.19)
    cuff(
        b,
        (-0.105, -0.097, 0.061),
        (-0.357, -0.143, -0.117),
        wool,
        hem,
        wide=0.055,
        ring=0.034,
        phase=0.251,
    )
    palm(
        b,
        [
            (V((-0.129, -0.109, 0.048)), 0.022, 0.019),
            (V((-0.103, -0.096, 0.058)), 0.024, 0.019),
            (V((-0.084, -0.086, 0.075)), 0.031, 0.021),
            (V((-0.064, -0.079, 0.087)), 0.031, 0.019),
            (V((-0.046, -0.071, 0.078)), 0.030, 0.014),
        ],
        Z,
        skin,
    )
    digit(
        b,
        [
            (-0.104, -0.084, 0.061),
            (-0.099, -0.054, 0.045),
            (-0.078, -0.022, 0.024),
            (-0.055, -0.013, 0.011),
            (-0.033, -0.007, 0.014),
        ],
        (0.016, 0.014, 0.012, 0.009, 0.0023),
        (0.012, 0.013, 0.010, 0.009, 0.002),
        skin,
        -Y,
        quality=2,
        nail_color="BF8B6E",
    )
    # The left hand supports the valve casings; fingertips curl as a single graded sweep.
    cuff(
        b,
        (-0.067, 0.046, -0.067),
        (-0.187, 0.016, -0.279),
        wool,
        hem,
        wide=0.048,
        ring=0.030,
        phase=2.904,
    )
    palm(
        b,
        [
            (V((-0.071, 0.048, -0.081)), 0.022, 0.016),
            (V((-0.059, 0.047, -0.046)), 0.030, 0.019),
            (V((-0.038, 0.046, -0.029)), 0.037, 0.018),
            (V((-0.001, 0.042, -0.038)), 0.025, 0.012),
        ],
        Y,
        skin,
    )
    digit(
        b,
        [
            (-0.066, 0.047, -0.049),
            (-0.052, 0.032, -0.013),
            (-0.039, 0.022, 0.023),
            (-0.036, 0.020, 0.042),
            (-0.041, 0.012, 0.044),
        ],
        (0.0128, 0.011, 0.01, 0.008, 0.0025),
        (0.011, 0.009, 0.008, 0.007, 0.0025),
        skin,
        Y,
        nail_color="BF8B6E",
    )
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
        b.rod(
            p + V((-0.0025, -0.0136, 0.026)),
            p + V((0.0025, -0.0136, 0.026)),
            0.0005,
            nickel,
            n=6,
        )
        digit(
            b,
            [
                p + V((-0.021, 0.056, -0.060)),
                p + V((0.005, 0.041, -0.069)),
                p + V((0.010, 0.001, -0.058)),
                p + V((0.009, -0.019, -0.052)),
                p + V((-0.002, -0.023, -0.048)),
            ],
            [0.0118, 0.0105, 0.0093, 0.0081, 0.0026],
            [0.0118, 0.010, 0.009, 0.0079, 0.0026],
            skin,
            -Z,
            quality=2,
            nail_color="BF8B6E",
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
        c.build()
        schedule(
            valve,
            "location",
            [(f, p + Z * (0.073 - 0.0129 * st[i])) for f, st in states],
        )
        # The lower pad follows the button. The proximal phalanx stays anchored
        # inside the palm. Matching topology lets the bend interpolate smoothly.
        base = V((-0.092 + i * 0.025, -0.092 + 0.006 * i, 0.073 + 0.011 * i))
        for v0 in (0, 1):
            dz = 0.0129 * v0
            key = Batch("Trumpet · articulated finger " + str(i), root)
            pp = [
                base,
                base + V((0.012, 0.013, 0.011)),
                p + V((-0.018, -0.049, 0.117 - 0.20 * dz)),
                p + V((-0.008, -0.023, 0.122 - 0.47 * dz)),
                p + V((-0.001, -0.006, 0.103 - 0.84 * dz)),
                p + V((0, 0.002, 0.0798 - dz)),
            ]
            digit(
                key,
                pp,
                (0.0141, 0.0128, 0.0109, 0.0089, 0.0031),
                (0.0131, 0.0121, 0.0105, 0.0087, 0.0028),
                skin,
                Z + X * 0.21,
                quality=2,
                nail_color="C49375",
            )
            if v0 == 0:
                finger = key.build()
                finger.shape_key_add(name="At rest")
            else:
                flex = finger.shape_key_add(name="On the valve")
                for item, pt in zip(flex.data, key.p):
                    item.co = pt
                schedule(flex, "value", [(f, float(st[i])) for f, st in states])
        witness = pivot("Trumpet_Pad_" + str(i), root, p + V((0, 0.002, 0.0798)))
        schedule(
            witness,
            "location",
            [(f, p + V((0, 0.002, 0.0798 - 0.0129 * st[i]))) for f, st in states],
        )
    digit(
        b,
        [
            (-0.031, -0.082, 0.067),
            (-0.009, -0.082, 0.081),
            (0.018, -0.060, 0.091),
            (0.034, -0.047, 0.081),
            (0.048, -0.042, 0.078),
        ],
        (0.0116, 0.0106, 0.009, 0.0078, 0.0024),
        (0.011, 0.010, 0.0088, 0.0077, 0.0024),
        skin,
        Z,
        quality=2,
        nail_color="C49375",
    )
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


def derby(b, uppers, sign):
    # A single continuous last is swept along the heel-to-toe axis. The outsole
    # rises behind its floor witness so the heel pivot does not drive it down.
    sections = [
        (0.023, 0.020, 0.064),
        (0.016, 0.034, 0.099),
        (-0.005, 0.044, 0.124),
        (-0.035, 0.050, 0.127),
        (-0.064, 0.053, 0.118),
        (-0.090, 0.057, 0.105),
        (-0.123, 0.060, 0.092),
        (-0.153, 0.061, 0.080),
        (-0.180, 0.060, 0.072),
        (-0.206, 0.056, 0.065),
        (-0.227, 0.048, 0.053),
        (-0.245, 0.036, 0.040),
        (-0.256, 0.019, 0.030),
        (-0.262, 0.006, 0.022),
    ]
    base = 0.0168
    rubber = surface("Lounge · stippled sole", "242126", "paint", 0.78, 0.025, scale=0.82)
    welt = surface("Lounge · scored welt", "473A31", "wood", 0.61, scale=0.71)
    seam = paint("927255", 0.61)
    lace = mat_cotton("453933", "Lounge · waxed laces", 0.19)
    tongue = surface("Lounge · waxed tongue", "32282A", "paint", 0.49, 0.03, scale=0.91)

    def shift(y):
        return 0.0061 * sign * sin((y + 0.263) * 13.44)

    def foot(side, p, delta, z):
        y, rx, _ = p
        return V((shift(y) + side * (rx + delta), y, z + max(0, y) * 0.276))

    edges = [(side, p) for side in (-1, 1) for p in (sections if side == -1 else sections[::-1])]
    rings = [
        [foot(side, p, delta, z) for side, p in edges]
        for (delta, z) in (
            (-0.0017, 0.0007),
            (0.0004, 0.0030),
            (0.0037, 0.0118),
            (0.0030, 0.0168),
        )
    ]
    b.rings(rings, rubber, cap=True)
    lip = [foot(side, p, 0.0017, 0.0203) for side, p in edges]
    b.rings([rings[-1], lip], welt)
    stitch(b, lip + lip[:1], seam, 0.00391, 0.59, 0.00056)

    last = []
    for y, rx, ztop in sections:
        mid = (ztop + base) * 0.5
        amp = (ztop - base) * 0.5
        last.append(
            [
                V((shift(y) + rx * cos(a), y, mid + amp * sin(a)))
                for a in (i * tau / 48 for i in range(48))
            ]
        )
    b.rings(last, uppers, cap=True)

    def dorsal(x, y, raised=0):
        for (a, w0, h0), (z, w1, h1) in zip(sections, sections[1:]):
            if a >= y >= z:
                blend = (a - y) / (a - z)
                w = w0 + blend * (w1 - w0)
                h = h0 + blend * (h1 - h0)
                surface_z = base + 0.5 * (h - base) * (1 + sqrt(max(0, 1 - (x / w) ** 2)))
                return V((shift(y) + x, y, surface_z + raised))
        raise ValueError(y)

    tongue_rows = [
        [dorsal(x, y, 0.0009) for x in (-0.029, -0.015, 0, 0.015, 0.029)]
        for y in (-0.052, -0.066, -0.08, -0.094, -0.113, -0.127, -0.14)
    ]
    b.rings(tongue_rows, tongue, loop=False)
    for index in (0, -1):
        b.path([r[index] for r in tongue_rows], 0.00076, seam, n=6)
    toe_seam = [dorsal(i * 0.0045, -0.164 + (i / 11) ** 2 * 0.018, 0.0006) for i in range(-11, 12)]
    b.path(toe_seam, 0.00046, welt, n=6)
    stitch(b, toe_seam, seam, 0.0035, 0.45, 0.00036)
    for j in range(5):
        y = -0.064 - j * 0.015
        for side in (-1, 1):
            q = dorsal(side * 0.0218, y, 0.0018)
            b.path(arc(q, X * 0.0029, Y * 0.0029, n=14), 0.00085, welt, n=6)
        b.path(
            [
                dorsal(x, y + dx, 0.0033)
                for x, dx in (
                    (-0.022, 0),
                    (-0.009, -0.002),
                    (0.004, -0.005),
                    (0.022, -0.009),
                )
            ],
            0.00187,
            lace,
            n=8,
        )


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
        [[(r * cos(tau * i / 32), 0.147 * sin(tau * i / 32), z) for i in range(32)] for z, r in contour],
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
        b.rod(
            (0, 0, 1.71 + j * 0.05),
            (0.10 * (-1) ** j, 0, 1.71 + j * 0.05),
            0.012,
            wire,
            n=8,
        )
    b.ball((0, -0.07, 1.912), (0.056, 0.088, 0.066), amber, 16)
    b.build()
    schedule(
        root,
        "rotation_euler",
        [(f, (0, 0.071 * sin(f * 0.078), -0.16)) for f in range(1, 126, 5)],
    )

    def trousers(b, p, sign, wool, hem):
        rings = []
        for j, (z, width) in enumerate(
            (
                (0.076, 0.064),
                (0.087, 0.070),
                (0.105, 0.068),
                (0.123, 0.071),
                (0.145, 0.066),
                (0.196, 0.065),
                (0.296, 0.063),
                (0.404, 0.068),
                (0.497, 0.077),
            )
        ):
            ring = []
            for i in range(36):
                a = i * tau / 36
                slack = (0.004 - j * 0.00034) * sin(4 * a + j * 0.57)
                cloth = width + slack + 0.0013 * cos(8 * a + j * 0.91)
                ring.append(
                    p
                    + V(
                        (
                            cloth * cos(a),
                            0.040 * z + cloth * sin(a) * 0.95,
                            z + 0.0038 * sin(2 * a - 0.41 * j),
                        )
                    )
                )
            rings.append(ring)
        b.rings(rings, wool)
        for j in (0, 2):
            b.path(rings[j] + rings[j][:1], 0.00148 if j == 0 else 0.00076, hem, n=6)
        stitch(b, rings[1] + rings[1][:1], hem, 0.00453, 0.58, 0.00046)
        outside = 0 if sign == 1 else 18
        b.path([r[outside] for r in rings], 0.00109, hem, n=6)

    # Two seated listeners. Ankles stay covered by the pleated trouser hems;
    # heel pivots sit exactly on the floor, never at the centre of a shoe.
    for j, sx in enumerate((0.118, 0.65)):
        trouser = mat_cotton("3B3B44" if j == 0 else "784E39", "Lounge · trousers " + str(j))
        facing = mat_cotton("463D42" if j == 0 else "7A5844", "Lounge · hem thread " + str(j))
        uppers = leather("3C2926" if j else "29272D", "Lounge · dyed leather " + str(j))
        b = Batch("Club · low stool and legs " + str(j))
        b.rod((sx, 2.316, 0.0), (sx, 2.316, 0.498), 0.027, wire, n=12)
        b.ball((sx, 2.316, 0.489), (0.201, 0.203, 0.042), rose, 20)
        for k in (-1, 1):
            p = V((sx + 0.116 * k, 2.016 + 0.043 * k, 0.0))
            trousers(b, p, k, trouser, facing)
            b.rod(
                p + Z * 0.473,
                p + V((-0.027 * k, 0.401, 0.541)),
                0.082,
                trouser,
                0.099,
                16,
            )
            shoe = pivot("ListenerShoe_" + str(j) + "_" + str(k), at=p + Y * 0.044)
            foot = Batch("Club · shaped last and saddle stitched welt", shoe)
            derby(foot, uppers, k)
            foot.build()
            if k == (-1 if j else 1):
                schedule(
                    shoe,
                    "rotation_euler",
                    [
                        (
                            f,
                            (
                                -0.274 * max(0, sin((f - 73 - j * 4.5) * pi / 12)) ** 2,
                                0,
                                0.052 * k,
                            ),
                        )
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
        aim(
            add_light("Jazz · tungsten strip", "AREA", p, energy=w, color_hex=c, size=s),
            q,
        )
    cam, look, focus = create_aim_and_focus_rig(
        "Cam_Shot18",
        75,
        (0.222, -0.536, 1.573),
        (0, 0.321, 1.468),
        (0, 0.321, 1.468),
        5.42,
        0.009,
        48,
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
