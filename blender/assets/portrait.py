"""Parametric, small-scale portrait modelling in the local +Y direction.

The head is one continuous loft, with a shaped mandible and Gaussian soft tissue
at the nose, philtrum, eye sockets and cheekbones. Eyelids share the facial
surface function; the iris and both lash rims blink together. Hair is a swept
cap with a variable hairline, individual locks and a pinned chignon.
"""

from math import pi, tau, sin, cos, exp
from random import Random
from mathutils import Vector as V
from blender.core.craft import Batch, Z, Y, arc, paint, lit, schedule, cubic
from blender.core.materials import mat_skin_stylized, mat_cotton, hex_to_linear
from blender.core.surfacing import Surface
from blender.core.fibres import skin_finish
from .anatomy import Skull, eyelids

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
        + 0.0151 * bell(0, 0.102, 0.0104, 0.0098)
        + 0.0069 * bell(0.0097, 0.101, 0.007, 0.006)
        - 0.004 * bell(0.031, 0.139, 0.018, 0.010)
        + 0.0043 * bell(0.0365, 0.117, 0.022, 0.0138)
        - 0.0018 * bell(0.058, 0.096, 0.016, 0.023)
        + 0.0012 * sin(83 * x + 3 * z) * bell(0.027, 0.137, 0.036, 0.042)
        + 0.0021 * bell(0.034, 0.154, 0.025, 0.008)
        + 0.003 * bell(0, 0.078, 0.027, 0.018)
        - 0.0015 * bell(0, 0.088, 0.003, 0.007)
        + 0.0035 * bell(0, 0.052, 0.017, 0.009)
    )


def _complexion(figure, skin, base_color, install=False):
    """Local metric pigmentation; never put the face's colour map on the hands."""
    rgb = hex_to_linear(base_color)
    tint = figure.data.color_attributes.new(name="Complexion", type="FLOAT_COLOR", domain="POINT")
    for v in figure.data.vertices:
        x, y, z = v.co

        def bell(a, b, c, d):
            return exp(-(((abs(x) - a) / c) ** 2) - ((z - b) / d) ** 2)

        front = max(0, min(1, (y - 0.025) / 0.035))
        side = 0.5 + 0.5 * sin(39 * x + 6 * z)
        rose = front * (
            0.72 * bell(0.040, 0.116, 0.021, 0.013)
            + 0.38 * bell(0, 0.103, 0.012, 0.008)
            + 0.29 * bell(0.017, 0.085, 0.022, 0.005)
            + 0.30 * bell(0.056, 0.110, 0.014, 0.013)
        )
        crease = front * (
            0.82 * bell(0.032, 0.145, 0.019, 0.006)
            + 0.84 * bell(0.032, 0.132, 0.020, 0.004)
            + 0.34 * bell(0.01, 0.16, 0.021, 0.004)
        )
        muted = 0.045 * bell(0.06, 0.08, 0.023, 0.027) + 0.125 * bell(0.014, 0.021, 0.054, 0.022)
        nasolabial = front * exp(
            -(((abs(x) - (0.019 + 0.48 * (0.103 - z))) / 0.0026) ** 2) - ((z - 0.089) / 0.012) ** 2
        )
        warm = 1 - 0.15 * crease - 0.080 * nasolabial - muted
        diff = exp(-(((z - 0.111) / 0.054) ** 2)) * (
            0.014 * sin(x * 578 + z * 314) * sin(z * 159 - x * 87) + 0.009 * sin(x * 118 + z * 76)
        )
        tint.data[v.index].color = (
            rgb[0] * (1 + 0.081 * rose + 0.025 * side + diff) * warm,
            rgb[1] * (1 - 0.212 * rose - 0.052 * crease + diff * 0.77) * warm,
            rgb[2] * (1 - 0.14 * rose + 0.035 * crease + diff * 0.71) * warm,
            1.0,
        )
    if install:
        g = Surface(skin)
        vertex = g.node("VertexColor", -530, 441)
        vertex.layer_name = "Complexion"
        skin_finish(skin, vertex.outputs["Color"], face=True)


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
    if close:
        shade = {
            "Zhangyuan_Hero": "DDB090",
            "Zhangyuan_Companion": "D1A588",
            "FerryCommuter1": "C69878",
            "FerryCommuter2": "D1A587",
        }.get(name, shade)
    skin = mat_skin_stylized(shade, name=("Portrait_" if close else "Skin_") + name)
    skull = Skull.from_name(name)
    face = skull.face if close else _face
    profile = skull.profile if close else _profile
    human = Batch(f"{name} · sculpt and ears", head)
    rows = []
    for j in range(89 if detail else 35):
        z = 0.033 + 0.22 * j / (88 if detail else 34)
        w, front, back = profile(z)
        row = []
        for i in range(n):
            t = tau * i / n
            x = w * cos(t)
            y = (front + back) * 0.5 + (front - back) * 0.5 * sin(t)
            if sin(t) > 0:
                y = face(x, z)
            row.append((x, y, z))
        rows.append(row)
    human.rings(rows, skin, cap=True)
    human.rings(
        [
            [
                (
                    rx * cos(t) * (1 + 0.043 * cos(3 * t + 0.12)),
                    cy
                    + ry * sin(t)
                    + (
                        0.0017 * exp(-(((z - 0.052) / 0.031) ** 2)) * max(0, sin(t)) ** 16
                        if close
                        else 0
                    ),
                    z + 0.0021 * sin(t) * exp(-(((z - 0.035) / 0.047) ** 2)),
                )
                for t in (tau * i / 32 for i in range(32))
            ]
            for z, rx, ry, cy in (
                (-0.062, 0.047, 0.042, 0),
                (-0.002, 0.045 if close else 0.049, 0.043, 0),
                (0.031, 0.040 if close else 0.046, 0.044, 0.004),
                (0.054, 0.040 if close else 0.042, 0.046, 0.011),
                (0.086, 0.046 if close else 0.044, 0.048, 0.014),
                (0.115, 0.047, 0.05, 0.009),
            )
        ],
        skin,
        cap=True,
    )
    for sign in (-1, 1):
        if close:
            rows = []
            for j in range(12):
                k = j / 11
                ring = []
                for i in range(42):
                    t = tau * i / 42
                    y = 0.004 + 0.0163 * cos(t) * k - 0.0035 * sin(t) * k
                    z = 0.116 + 0.0274 * sin(t) * k
                    x = sign * (
                        0.0783
                        + 0.0021 * k
                        + 0.0057 * sin(pi * k) * (0.70 + 0.30 * cos(t))
                        - 0.0033 * k**6
                    )
                    ring.append(V((x, y, z)))
                rows.append(ring[::sign])
            human.rings(rows, skin, cap=True)
            human.path(
                [
                    V(
                        (
                            sign * (0.0829 + 0.0027 * sin(t)),
                            0.006 + 0.0123 * cos(t),
                            0.118 + 0.0215 * sin(t),
                        )
                    )
                    for t in (tau * j / 27 - 0.82 for j in range(26))
                ],
                [0.0014 + 0.00092 * sin(pi * j / 26) ** 0.5 for j in range(26)],
                skin,
                n=7,
            )
            human.path(
                cubic(
                    (sign * 0.080, 0.011, 0.102),
                    (sign * 0.085, 0.011, 0.116),
                    (sign * 0.085, -0.004, 0.121),
                    (sign * 0.081, -0.009, 0.136),
                    15,
                ),
                0.00121,
                skin,
                n=7,
            )
            q = V((sign * 0.0817, 0.011, 0.114))
            human.ball(q, (0.00139, 0.0036, 0.00615), paint("956C60", 0.61), 15, 8)
            human.ball(q + V((sign * 0.001, 0.003, -0.003)), (0.0023, 0.0024, 0.0041), skin, 17, 9)
            pts = []
            for k in range(28):
                t = tau * k / 28
                x = sign * (0.00762 + 0.00275 * cos(t))
                z = 0.09732 + 0.00121 * sin(t) + 0.00051 * cos(t)
                pts.append((x, face(x, z) + 0.00016, z))
            human.poly(pts[::sign], paint("654038", 0.67))
        else:
            human.ball((0.074 * sign, 0.005, 0.116), (0.012, 0.016, 0.026), skin, 16, 10)
            human.ball((0.084 * sign, 0.006, 0.119), (0.003, 0.010, 0.015), "B57660", 12)
            human.path(
                arc((0.084 * sign, 0.004, 0.12), Y * 0.013, Z * 0.020, -1.2, 4.72, n=16),
                0.00195,
                skin,
                6,
            )
            y = face(sign * 0.0075, 0.098)
            human.ball((sign * 0.0075, y + 0.00005, 0.098), (0.0032, 0.0019, 0.0013), "814835", 10)
    figure = human.build()
    if close:
        _complexion(figure, skin, shade, install=True)
        if name.startswith("Zhangyuan"):
            figure.shape_key_add(name="At rest")
            relax = figure.shape_key_add(name="Recognition in the cheeks")
            for v in relax.data:
                x, y, z = v.co
                if y < 0.056:
                    continue
                amplitude = exp(-(((abs(x) - 0.0306) / 0.018) ** 2) - ((z - 0.107) / 0.022) ** 2)
                if z > 0.113:
                    amplitude *= max(0, 1 - (z - 0.113) / 0.015)
                if z < 0.086:
                    amplitude *= max(0, 1 - (0.086 - z) / 0.009)
                v.co = (x, y + 0.00189 * amplitude, z + 0.00141 * amplitude)
            schedule(relax, "value", [(40, 0), (64, 0.14), (84, 1), (99, 0.91), (133, 0.05)])

    cosmetics = Batch(f"{name} · lips brows and jewellery", head)
    upper = paint(("A06653" if close else "A76052") if bun else "996B5D", 0.492)
    lower = paint(("B27567" if close else "BC7569") if bun else "AF796B", 0.468)
    for lip in (upper, lower):
        g = Surface(lip)
        ridges = g.noise(1649, detail=2, vector=g.stretch((1, 0.53, 0.1336)), distort=0.21)
        g.wire(g.bump(ridges, 0.000093, 0.408), g.bs.inputs["Normal"])
        g.bs.inputs["Subsurface Weight"].default_value = 0.105
        g.bs.inputs["Subsurface Scale"].default_value = 0.0029
    brow = "57423A"
    lash = "2B1B22"
    width = (0.0226 + 0.0004 * skull.asym) if close else 0.023 if bun else 0.021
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
            if close:
                z += 0.0013 * skull.asym * sin(u * pi) * wt
                y = face(x, z) + 0.00011 + (0.00015, 0.0031, 0.00235, 0.00282, 0.00017)[j] * wt
            else:
                y = face(x, z) + 0.00033 + (0.0001, 0.0035, 0.0024, 0.0039, 0.00005)[j] * wt
            row.append((x, y, z))
        liprows.append(row)
    # Reverse across x for normals pointing toward +Y.
    cosmetics.rings([r[::-1] for r in liprows[:3]], lower, loop=False)
    cosmetics.rings([r[::-1] for r in liprows[2:]], upper, loop=False)
    cosmetics.path([V(q) + Y * 0.00024 for q in liprows[2]], 0.00013 if close else 0.00030, "704437", 6)
    if not close:
        cosmetics.path([V(q) + Y * 0.00043 for q in liprows[1][13:21]], 0.00026, "C59083", 5)
    for side in (-1, 1):
        # Brows follow the orbital ridge.
        path = []
        for i in range(18):
            u = i / 17
            x = side * (0.012 + 0.044 * u)
            z = 0.156 + 0.005 * sin(pi * u) - 0.0014 * u
            path.append((x, face(x, z) + 0.00125, z))
        if not close:
            cosmetics.path(path, [0.00138 * (1 - 0.792 * (i / 17) ** 3) for i in range(18)], brow, 7)
        if close:
            cosmetics.path(path, [0.00047 * (1 - 0.81 * (i / 17) ** 3) for i in range(18)], "655147", 6)
            rnd = Random(550 + side)
            for i in range(129):
                t = rnd.uniform(0.01, 1)
                x = side * (0.0116 + 0.0442 * t)
                z = 0.1548 + 0.0053 * sin(pi * t) - 0.0017 * t + 0.00125 * rnd.uniform(-1.1, 0.85)
                q0 = V((x, face(x, z) + 0.00082, z))
                z1 = z + rnd.uniform(0.0012, 0.0033) * (1 - 0.25 * t)
                x1 = x + side * (0.00135 + 0.0038 * t)
                q1 = V((x1, face(x1, z1) + 0.00063, z1))
                cosmetics.rod(
                    q0,
                    q1,
                    rnd.uniform(0.000065, 0.000168),
                    rnd.choice(("3E2C28", "58413B", "594137")),
                    0.000075,
                    n=5,
                )
        if close:
            eyelids(name, head, side, face, skull, skin, lambda obj: _complexion(obj, skin, shade))
        else:
            eye = Batch(f"{name} · almond {side}", head)
            zc = 0.138
            xc = 0.0315 * side

            def rim(u, d):
                x = xc + side * 0.017 * u
                z = zc + 0.0019 * u + d * (0.00643 if d > 0 else 0.0038) * (1 - u * u)
                return V((x, face(x, z) + 0.0011 + 0.0021 * (1 - u * u) * (1 - d * d), z - zc))

            eye.rings(
                [
                    [rim(i / 10 - 1, d) for i in (range(20, -1, -1) if side == 1 else range(21))]
                    for d in (-1, -0.5, 0, 0.55, 1)
                ],
                paint("CFC0B0", 0.316),
                loop=False,
            )
            at = rim(0.005, 0)
            eye.ball(at + Y * 0.00033, (0.0056, 0.00155, 0.00582), paint("25181A", 0.20), 18, 10)
            eye.ball(at + Y * 0.00152, (0.0045, 0.0008, 0.00471), paint("643925", 0.30), 16, 9)
            eye.ball(at + Y * 0.0021, (0.00335, 0.0006, 0.00423), paint("160E12", 0.18), 16, 9)
            eye.ball(
                at + V((-0.00165, 0.00292, 0.0024)), (0.00074, 0.00039, 0.00064), lit("FFF2D9", 0.47), 8
            )
            eye.path(
                [rim(i / 10 - 1, 1) + Y * 0.0009 for i in range(21)],
                [0.00039 + 0.00048 * sin(i * pi / 24) for i in range(21)],
                lash,
                6,
            )
            eye.path([rim(i / 10 - 1, -1) + Y * 0.00075 for i in range(21)], 0.00031, "A56854", 5)
            for k in range(4):
                p = rim(0.67 + k * 0.08, 1) + Y * 0.00095
                eye.rod(
                    p, p + V((side * 0.0035, 0.0004, 0.0025 + k * 0.00027)), 0.00033, lash, 0.000052, 5
                )
            e = eye.build(loc=(0, 0, zc))
            f = 34 + (sum(map(ord, name)) % 13)
            schedule(
                e,
                "scale",
                [
                    (f - 3, (1, 1, 1)),
                    (f, (1, 1, 0.09)),
                    (f + 4, (1, 1, 1)),
                    (f + 66, (1, 1, 1)),
                    (f + 70, (1, 1, 0.09)),
                    (f + 74, (1, 1, 1)),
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
                v.co = (x, y + face(x, z2) - face(x, z), z2)
            elif y > 0.04 and 0.151 < z < 0.171:
                v.co.z += 0.00148 * (1 - min(1, abs(x) / 0.056))
        for f, amount in ((40, 0), (64, 0.14), (84, 1), (99, 0.91), (133, 0.05)):
            grin.value = amount
            grin.keyframe_insert(data_path="value", frame=f)
    coiffure = Batch(f"{name} · swept hair", head)
    dark = paint(hair, 0.41)
    strands = (
        [dark, paint("2C2523", 0.42), paint("332825", 0.42), paint("292226", 0.44)]
        if close
        else [dark, paint("332226", 0.36), paint("452E29", 0.33), paint("251A20", 0.38)]
    )
    if close:
        for m in strands:
            g = Surface(m)
            g.wire(
                g.map(
                    g.noise(803, 580, detail=2.7, vector=g.stretch((1.4, 0.8, 0.38))),
                    0.365,
                    0.58,
                    0.18,
                    0.82,
                ),
                g.bs.inputs["Roughness"],
            )
            g.bs.inputs["Specular IOR Level"].default_value = 0.35
            g.bs.inputs["Anisotropic"].default_value = 0.36
    rng = Random(920)

    def scalp(t, f):
        # A deep nape and raised asymmetric part, tapering around the temples.
        front = (cos(t) + 1) * 0.5
        edge = -0.62 + 0.99 * front**3 + 0.095 * sin(t * 3) + 0.05 * sin(t * 5)
        a = edge + (pi / 2 - edge) * f
        return V((0.086 * cos(a) * sin(t), 0.004 + 0.111 * cos(a) * cos(t), 0.152 + 0.115 * sin(a)))

    coiffure.rings([[scalp(-tau * i / 64, j / 22) for i in range(64)] for j in range(23)], dark)
    if close:
        # Sweep along the scalp surface from an off-centre part. Sub-millimetre
        # strands disturb the cap, rather than detached broad plastic locks.
        for side in (-1, 1):
            for i in range(203):
                u = (i + 0.12 + rng.random() * 0.77) / 203
                want = side * (0.29 + 2.91 * u)
                top = 0.92 - 0.21 * u + rng.uniform(-0.014, 0.017)
                line = []
                for j in range(21):
                    a = j / 20
                    f = top * (1 - a) + 0.033 * sin(pi * a)
                    t = (
                        -0.13
                        + (want + 0.13) * (0.25 + 0.75 * a) ** 0.76
                        + 0.027 * sin(a * pi * 2.1 + i * 0.37)
                    )
                    p = scalp(t, f)
                    p = 0.004 * Y + (p - 0.004 * Y) * (1.006 + 0.008 * sin(pi * a) * sin(u * pi))
                    line.append(p)
                size = rng.uniform(0.000105, 0.000333)
                coiffure.path(
                    line,
                    [size * (0.41 + 0.59 * sin(pi * j / 20) ** 0.48) for j in range(21)],
                    rng.choice(strands),
                    5,
                )
            for i in range(8):
                u = i / 8
                pts = cubic(
                    (side * (0.044 + 0.002 * i), 0.072, 0.203 + u * 0.021),
                    (side * (0.077 + 0.003 * u), 0.074, 0.186 + u * 0.019),
                    (side * (0.079 + 0.0014 * u), 0.045, 0.154 - 0.009 * u),
                    (side * (0.073 + 0.0011 * u), 0.035, 0.126 + 0.004 * u),
                    16,
                )
                coiffure.path(
                    pts, [0.000689 * (1 - 0.89 * j / 16) for j in range(17)], strands[i % 4], 6
                )
    else:
        for side in (-1, 1):
            group = 25 if close else 15 if detail else 7
            for i in range(group):
                t = i / group
                a = V((-0.019 + 0.022 * t, 0.067 + 0.017 * t, 0.245 - 0.016 * t))
                b = V((side * (0.069 + 0.020 * t), 0.132 - 0.018 * t, 0.25 - 0.071 * t))
                c = V((side * (0.092 - 0.003 * t), 0.035 - 0.063 * t, 0.15 + 0.033 * t))
                d = V((side * (0.036 + 0.02 * t), -0.09, 0.13 + t * 0.03))
                line = cubic(a, b, c, d, 22)
                coiffure.path(
                    line,
                    [
                        (
                            (0.00191 + 0.00261 * sin(pi * j / 22))
                            if close
                            else (0.00245 + 0.00338 * sin(pi * j / 22))
                        )
                        * (1 if j < 20 else 0.69)
                        for j in range(23)
                    ],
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
            count = 273 if close else 129
            for i in range(count):
                t = (i + rng.uniform(-0.41, 0.37)) * tau / count
                bend = 0.31 + 0.2 * cos(t * 2.6)
                pts = [
                    scalp(t + bend * f + 0.039 * sin(pi * f), f) * 1.002
                    for f in (j / 16 for j in range(16))
                ]
                coiffure.path(
                    pts,
                    rng.uniform(0.000108 if close else 0.00014, 0.00037 if close else 0.00053),
                    rng.choice(strands),
                    5,
                )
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
        if close:
            c = V((0, -0.106, 0.153))
            rx, ry, rz = 0.062, 0.051, 0.056
            coiffure.ball(c, (rx, ry, rz), dark, 48, 28)
            for k in range(178):
                ang = tau * (k / 178) + rng.uniform(-0.009, 0.013)
                path = []
                for j in range(25):
                    q = j / 24
                    r = 0.99 - 0.88 * q
                    t = ang + 1.43 * q + 0.19 * sin(2.63 * q + ang * 3)
                    dy = -(max(0, 1 - r * r) ** 0.5)
                    path.append(
                        c
                        + V(
                            (
                                (rx + 0.00023) * r * cos(t),
                                (ry + 0.00040) * dy,
                                (rz + 0.00038) * r * sin(t),
                            )
                        )
                    )
                coiffure.path(path, rng.uniform(0.000103, 0.000301), strands[k % len(strands)], 5)
        else:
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
