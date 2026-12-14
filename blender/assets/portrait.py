"""Parametric, small-scale portrait modelling in the local +Y direction.

The head is one continuous loft, with a shaped mandible and Gaussian soft tissue
at the nose, philtrum, eye sockets and cheekbones. Eyelids share the facial
surface function; the iris and both lash rims blink together. Hair is a swept
cap with a variable hairline, individual locks and a pinned chignon.
"""

from math import pi, tau, sin, cos, exp
from random import Random
from mathutils import Vector as V
from blender.core.craft import Batch, Z, Y, arc, paint, lit, frame, schedule, cubic
from blender.core.materials import mat_skin_stylized, mat_cotton, hex_to_linear
from blender.core.surfacing import Surface

# height, half-width, forward most coordinate (without nose), rear
PROFILE = [
    (0.033, 0.005, 0.083, 0.073),
    (0.037, 0.021, 0.097, 0.057),
    (0.047, 0.032, 0.103, 0.022),
    (0.067, 0.050, 0.104, -0.019),
    (0.09, 0.064, 0.100, -0.057),
    (0.112, 0.073, 0.098, -0.078),
    (0.130, 0.077, 0.098, -0.086),
    (0.151, 0.077, 0.099, -0.09),
    (0.176, 0.078, 0.099, -0.091),
    (0.203, 0.074, 0.092, -0.085),
    (0.223, 0.064, 0.080, -0.074),
    (0.241, 0.041, 0.06, -0.052),
    (0.252, 0.018, 0.034, -0.028),
    (0.253, 0.003, 0.008, -0.003),
]


def _profile(z):
    i = next((i for i in range(len(PROFILE) - 1) if z <= PROFILE[i + 1][0]), len(PROFILE) - 2)
    a, b = PROFILE[i], PROFILE[i + 1]
    t = max(0, min(1, (z - a[0]) / (b[0] - a[0])))
    return [a[k] + t * (b[k] - a[k]) for k in (1, 2, 3)]


def _face(x, z):
    width, front, back = _profile(z)
    q = min(0.999, abs(x) / width)
    base = (front + back) * 0.5 + (front - back) * 0.5 * (1 - q**2.32) ** 0.50

    def bell(u, v, sw, sh):
        return exp(-(((abs(x) - u) / sw) ** 2) - ((z - v) / sh) ** 2)

    # Dorsum, tip and nasal alae are part of the face, not attached balls.
    return (
        base
        + 0.013 * bell(0, 0.121, 0.010, 0.031)
        + 0.017 * bell(0, 0.103, 0.010, 0.010)
        + 0.0075 * bell(0.009, 0.101, 0.007, 0.006)
        - 0.004 * bell(0.031, 0.139, 0.018, 0.010)
        + 0.0047 * bell(0.035, 0.117, 0.019, 0.013)
        + 0.0021 * bell(0.034, 0.154, 0.025, 0.008)
        + 0.003 * bell(0, 0.078, 0.027, 0.018)
        - 0.0015 * bell(0, 0.088, 0.003, 0.007)
        + 0.0035 * bell(0, 0.052, 0.017, 0.009)
    )


def _complexion(figure, skin, base_color):
    """Local metric pigmentation; never put the face's colour map on the hands."""
    rgb = hex_to_linear(base_color)
    tint = figure.data.color_attributes.new(name="Complexion", type="FLOAT_COLOR", domain="POINT")
    for v in figure.data.vertices:
        x, y, z = v.co

        def bell(a, b, c, d):
            return exp(-(((abs(x) - a) / c) ** 2) - ((z - b) / d) ** 2)

        front = max(0, min(1, (y - 0.025) / 0.035))
        rose = front * (bell(0.040, 0.116, 0.022, 0.014) + 0.56 * bell(0, 0.103, 0.013, 0.008))
        crease = front * (bell(0.032, 0.144, 0.022, 0.006) + 0.56 * bell(0.031, 0.133, 0.022, 0.004))
        shade = (
            1
            - 0.145 * crease
            - 0.068 * front * bell(0, 0.087, 0.006, 0.008)
            - 0.098 * bell(0.014, 0.026, 0.059, 0.022)
        )
        tint.data[v.index].color = (
            rgb[0] * (1 + 0.061 * rose) * shade,
            rgb[1] * (1 - 0.30 * rose - 0.16 * crease) * shade,
            rgb[2] * (1 - 0.21 * rose - 0.11 * crease) * shade,
            1.0,
        )
    g = Surface(skin)
    vertex = g.node("VertexColor", -530, 441)
    vertex.layer_name = "Complexion"
    g.finish(
        vertex.outputs["Color"], g.map(g.noise(132), 0.43, 0.608), g.bump(g.noise(500), 0.000087, 0.22)
    )


def portrait(
    name,
    head,
    *,
    bun=False,
    cap=False,
    companion=False,
    hair="231C21",
    shade="E4AA84",
    hat_color="243846",
    detail=True,
):
    n = 104 if detail else 50
    close = name.startswith(("Zhangyuan_", "FerryCommuter"))
    skin = mat_skin_stylized(shade, name=("Portrait_" if close else "Skin_") + name)
    human = Batch(f"{name} · sculpt and ears", head)
    rows = []
    for j in range(89 if detail else 35):
        z = 0.033 + 0.22 * j / (88 if detail else 34)
        w, front, back = _profile(z)
        row = []
        for i in range(n):
            t = tau * i / n
            x = w * cos(t)
            y = (front + back) * 0.5 + (front - back) * 0.5 * sin(t)
            if sin(t) > 0:
                y = _face(x, z)
            row.append((x, y, z))
        rows.append(row)
    human.rings(rows, skin, cap=True)
    human.rings(
        [
            [(rx * cos(tau * i / 24), cy + ry * sin(tau * i / 24), z) for i in range(24)]
            for z, rx, ry, cy in (
                (-0.062, 0.047, 0.042, 0),
                (-0.002, 0.049, 0.044, 0),
                (0.031, 0.046, 0.044, 0.004),
                (0.054, 0.042, 0.046, 0.007),
                (0.086, 0.044, 0.048, 0.013),
                (0.115, 0.047, 0.05, 0.009),
            )
        ],
        skin,
        cap=True,
    )
    for sign in (-1, 1):
        human.ball((0.074 * sign, 0.005, 0.116), (0.012, 0.016, 0.026), skin, 16, 10)
        human.ball((0.084 * sign, 0.006, 0.119), (0.003, 0.010, 0.015), "B57660", 12)
        human.path(
            arc((0.084 * sign, 0.004, 0.12), Y * 0.013, Z * 0.020, -1.2, 4.72, n=16), 0.00195, skin, 6
        )
        y = _face(sign * 0.0075, 0.098)
        human.ball((sign * 0.0075, y + 0.00005, 0.098), (0.0032, 0.0019, 0.0013), "814835", 10)
    figure = human.build()
    if close:
        _complexion(figure, skin, shade)

    cosmetics = Batch(f"{name} · lips brows and jewellery", head)
    upper = "A3473F" if bun else "9B543F"
    lower = "CB665A" if bun else "BA765D"
    brow = "3A2724"
    lash = "2B1B22"
    width = 0.023 if bun else 0.021
    liprows = []
    for j in range(5):
        row = []
        for i in range(33):
            u = i / 16 - 1
            wt = 1 - u * u
            x = width * u
            z = (
                0.073
                + 0.0039 * u * u
                + (
                    (
                        -0.0055,
                        -0.0032,
                        0,
                        0.0028 + 0.0017 * exp(-(((abs(u) - 0.31) * 6) ** 2)),
                        0.004 + 0.0022 * exp(-(((abs(u) - 0.29) * 6) ** 2)),
                    )[j]
                )
                * wt
            )
            y = _face(x, z) + 0.00033 + (0.0001, 0.0035, 0.0024, 0.0039, 0.00005)[j] * wt
            row.append((x, y, z))
        liprows.append(row)
    # Reverse across x for normals pointing toward +Y.
    cosmetics.rings([r[::-1] for r in liprows[:3]], lower, loop=False)
    cosmetics.rings([r[::-1] for r in liprows[2:]], upper, loop=False)
    cosmetics.path([V(q) + Y * 0.00084 for q in liprows[2]], 0.00063, "75352D", 6)
    cosmetics.path([V(q) + Y * 0.00043 for q in liprows[1][13:21]], 0.00045, "F6B096", 5)
    for side in (-1, 1):
        # Brows follow the orbital ridge.
        path = []
        for i in range(18):
            u = i / 17
            x = side * (0.012 + 0.044 * u)
            z = 0.156 + 0.005 * sin(pi * u) - 0.0014 * u
            path.append((x, _face(x, z) + 0.00125, z))
        cosmetics.path(path, [0.0023 * (1 - 0.79 * (i / 17) ** 3) for i in range(18)], brow, 7)
        eye = Batch(f"{name} · almond {'L' if side == -1 else 'R'}", head)
        xc = 0.0315 * side
        zc = 0.138

        def rim(u, d):
            x = xc + side * 0.017 * u
            a = 1 - u * u
            z = zc + 0.00155 * u + d * (0.0071 if d > 0 else 0.0045) * a
            return V((x, _face(x, z) + 0.0011 + 0.0021 * a * (1 - d * d), z - zc))

        eye.rings(
            [
                [rim(i / 10 - 1, d) for i in (range(20, -1, -1) if side == 1 else range(21))]
                for d in (-1, -0.5, 0, 0.55, 1)
            ],
            paint("E0C9BA", 0.3),
            loop=False,
        )
        # Iris discs, catchlights and brows are intentionally not painted onto a texture.
        at = rim(0.005, 0)
        if name == "Zhangyuan_Hero":
            at.x += 0.00142
        # Tangency matters in profile: the lateral iris follows the yaw of
        # the cheek instead of disappearing edge-on when the passenger turns.
        iris_rot = frame(-side * 0.414) if name == "FerryCommuter1" else None
        iris = Batch(f"{name} · glance {side}") if close else eye
        grow = 1.09 if close else 1.0
        iris.ball(
            at + Y * 0.00033,
            (grow * 0.0056, 0.00155, grow * 0.00582),
            paint("25181A", 0.20),
            18,
            10,
            rot=iris_rot,
        )
        iris.ball(
            at + Y * 0.00152,
            (grow * 0.0045, 0.0008, grow * 0.00471),
            paint("643925", 0.30),
            16,
            9,
            rot=iris_rot,
        )
        iris.ball(
            at + Y * 0.0021, (0.00335, 0.0006, 0.00423), paint("160E12", 0.18), 16, 9, rot=iris_rot
        )
        iris.ball(
            at + V((-0.00165, 0.00292, 0.0024)), (0.00118, 0.00068, 0.00118), lit("FFF2D9", 1.4), 8
        )
        eye.path(
            [rim(i / 10 - 1, 1) + Y * 0.0009 for i in range(21)],
            [0.00058 + 0.00082 * sin(i * pi / 24) for i in range(21)],
            lash,
            6,
        )
        eye.path([rim(i / 10 - 1, -1) + Y * 0.00075 for i in range(21)], 0.00048, "91523F", 5)
        for k in range(4):
            p = rim(0.67 + k * 0.08, 1) + Y * 0.00095
            eye.rod(p, p + V((side * 0.0035, 0.0004, 0.0025 + k * 0.00027)), 0.00069, lash, 0.00008, 5)
        if close:
            crease = []
            for i in range(15):
                x, y, z = rim(i / 10 - 0.69, 1)
                z += 0.0029 + 0.0004 * sin(i * pi / 14)
                crease.append((x, _face(x, z + zc) + 0.00045, z))
            eye.path(crease, [0.00023 + 0.00028 * sin(i * pi / 14) for i in range(15)], "A56953", 5)
        e = eye.build(loc=(0, 0, zc))
        if close:
            pupil = iris.build()
            pupil.parent = e
            if name == "Zhangyuan_Hero":
                # A small anticipatory saccade before the head settles.
                def sight(x):
                    return (x, _face(at.x + x, zc) - _face(at.x, zc), 0.00018)

                schedule(
                    pupil,
                    "location",
                    [
                        (1, sight(-0.0016)),
                        (34, sight(-0.0016)),
                        (40, sight(0.0012)),
                        (69, sight(0.0005)),
                        (111, sight(0.0005)),
                        (140, sight(-0.0016)),
                    ],
                )
        f = 34 + (sum(map(ord, name)) % 13)
        schedule(
            e,
            "scale",
            [
                (f - 3, (1, 1, 1)),
                (f, (1, 1, 0.06)),
                (f + 3, (1, 1, 1)),
                (f + 43, (1, 1, 0.88)),
                (f + 67, (1, 1, 1)),
                (f + 70, (1, 1, 0.06)),
                (f + 73, (1, 1, 1)),
            ],
        )
        if bun or companion:
            brass = paint("E7BB72", 0.19, 0.84)
            cosmetics.ball((side * 0.081, 0.012, 0.097), 0.0047, brass, 12)
            cosmetics.rod(
                (side * 0.081, 0.012, 0.096), (side * 0.081, 0.011, 0.081), 0.00105, brass, n=6
            )
            cosmetics.ball(
                (side * 0.081, 0.011, 0.081), (0.0048, 0.0049, 0.0066), paint("F7E4BD", 0.22, 0.13), 12
            )
    make_up = cosmetics.build()
    if name.startswith("Zhangyuan"):
        # Shift lip corners and soften the arches of both eyebrows. Move
        # vertices along the face as well as up, so no detached mouth strokes.
        make_up.shape_key_add(name="Relaxed")
        grin = make_up.shape_key_add(name="Recognition")
        for v in grin.data:
            x, y, z = v.co
            if y > 0.04 and abs(x) < 0.025 and 0.062 < z < 0.084:
                z2 = z + 0.0039 * (abs(x) / 0.023) ** 1.7
                v.co = (x, y + _face(x, z2) - _face(x, z), z2)
            elif y > 0.04 and 0.151 < z < 0.171:
                v.co.z += 0.00148 * (1 - min(1, abs(x) / 0.056))
        for f, amount in ((40, 0), (64, 0.14), (84, 1), (99, 0.91), (133, 0.05)):
            grin.value = amount
            grin.keyframe_insert(data_path="value", frame=f)
    coiffure = Batch(f"{name} · swept hair", head)
    dark = paint(hair, 0.41)
    strands = [dark, paint("332226", 0.36), paint("452E29", 0.33), paint("251A20", 0.38)]
    rng = Random(920)

    def scalp(t, f):
        # A deep nape and raised asymmetric part, tapering around the temples.
        front = (cos(t) + 1) * 0.5
        edge = -0.62 + 0.99 * front**3 + 0.095 * sin(t * 3) + 0.05 * sin(t * 5)
        a = edge + (pi / 2 - edge) * f
        return V((0.086 * cos(a) * sin(t), 0.004 + 0.111 * cos(a) * cos(t), 0.152 + 0.115 * sin(a)))

    coiffure.rings([[scalp(-tau * i / 64, j / 22) for i in range(64)] for j in range(23)], dark)
    for side in (-1, 1):
        for i in range(15 if detail else 7):
            t = i / 15
            a = V((-0.019 + 0.022 * t, 0.067 + 0.017 * t, 0.245 - 0.016 * t))
            b = V((side * (0.069 + 0.020 * t), 0.132 - 0.018 * t, 0.25 - 0.071 * t))
            c = V((side * (0.092 - 0.003 * t), 0.035 - 0.063 * t, 0.15 + 0.033 * t))
            d = V((side * (0.036 + 0.02 * t), -0.09, 0.13 + t * 0.03))
            line = cubic(a, b, c, d, 22)
            coiffure.path(
                line,
                [(0.004 + 0.004 * sin(pi * j / 22)) * (1 if j < 20 else 0.64) for j in range(23)],
                rng.choice(strands),
                7,
            )
        coiffure.path(
            cubic(
                (side * 0.070, 0.061, 0.198),
                (side * 0.088, 0.044, 0.18),
                (side * 0.070, 0.032, 0.137),
                (side * 0.071, 0.027, 0.12),
                14,
            ),
            [0.0065 * (1 - 0.96 * j / 14) for j in range(15)],
            dark,
            7,
        )
    if detail:
        for i in range(74):
            t = (i + rng.uniform(-0.41, 0.37)) * tau / 74
            bend = 0.31 + 0.2 * cos(t * 2.6)
            pts = [
                scalp(t + bend * f + 0.039 * sin(pi * f), f) * 1.002
                for f in (j / 16 for j in range(16))
            ]
            coiffure.path(pts, rng.uniform(0.00029, 0.001), rng.choice(strands), 5)
    if close and bun:
        # Fine flyaways interrupt the much heavier graphic waves at the temples.
        for side in (-1, 1):
            for i in range(7):
                pts = cubic(
                    (side * 0.056, 0.073, 0.215 + i * 0.0014),
                    (side * 0.092, 0.064, 0.191 - i * 0.0012),
                    (side * (0.073 + i * 0.0016), 0.041, 0.141),
                    (side * 0.074, 0.042 + i * 0.001, 0.13 - i * 0.0041),
                    16,
                )
                coiffure.path(pts, [0.00067 * (1 - j / 17) for j in range(17)], strands[i % 4], 5)
    if bun:
        coiffure.ball((0, -0.107, 0.155), (0.071, 0.063, 0.063), dark, 32, 18)
        for j in range(19):
            a = j * 2.4
            c = V((0, -0.109, 0.156))
            u = V((cos(a), sin(a), 0.09)) * 0.069
            v = V((sin(a) * 0.42, -cos(a) * 0.42, 1)) * 0.060
            coiffure.path(arc(c, u, v, 0, tau, 24), 0.0034, rng.choice(strands), 6)
        pin = paint("E8B365", 0.2, 0.8)
        coiffure.rod((-0.103, -0.105, 0.11), (0.101, -0.12, 0.198), 0.0029, pin, n=10)
        for i in range(3):
            coiffure.ball(
                (0.097 + 0.009 * i, -0.121, 0.197 + 0.004 * i), 0.0065, paint("F2D39A", 0.2, 0.24), 12
            )
    elif companion:
        coiffure.ball((0, -0.049, 0.106), (0.088, 0.071, 0.122), dark, 24, 16)
        for k in range(23):
            x = rng.uniform(-0.079, 0.079)
            coiffure.path(
                cubic(
                    (x, -0.053, 0.185),
                    (x, -0.12, 0.131),
                    (x, -0.14, 0.042),
                    (x, -0.085 + rng.uniform(-0.018, 0.018), -0.028),
                    12,
                ),
                rng.uniform(0.006, 0.013),
                rng.choice(strands),
                7,
            )
    if cap or companion:
        fabric = mat_cotton(hat_color if cap else "CCAA75", name="Hat_" + name, sheen=0.25)
        if companion:
            coiffure.lathe(
                (0, 0, 0),
                [
                    (0.148, 0.193),
                    (0.148, 0.198),
                    (0.104, 0.205),
                    (0.094, 0.27),
                    (0.079, 0.275),
                    (0.009, 0.272),
                ],
                fabric,
                48,
                cap=True,
            )
            coiffure.lathe((0, 0, 0), [(0.1048, 0.207), (0.102, 0.226)], "6D4129", 40)
        else:
            coiffure.ball((0, 0.007, 0.214), (0.095, 0.116, 0.068), fabric, 28, 16)
            coiffure.ball((0, 0.116, 0.19), (0.090, 0.090, 0.008), fabric, 28, 10)
            for i in range(6):
                t = i * tau / 6
                coiffure.path(
                    arc(
                        (0, 0.007, 0.214),
                        V((0.096 * cos(t), 0.116 * sin(t), 0)),
                        Z * 0.068,
                        -0.25,
                        pi / 2,
                        12,
                    ),
                    0.0012,
                    "45545C",
                    5,
                )
            coiffure.ball((0, 0.007, 0.283), 0.007, fabric)
    return coiffure.build()
