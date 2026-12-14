"""Shanghai street façades. One bay faces local -Y. Dimensions in metres."""

import bpy
from math import cos, sin, tau, pi
from random import Random
from mathutils import Vector as V, Matrix
from blender.core.craft import Y, Z, frame, paint, lit
from blender.core.surfacing import surface, masonry


def lettering(text, at, size, material, parent=None, yaw=0, name="Enamel lettering", extrude=0.001):
    """Blender's bundled outline font for the small Latin signs."""
    from blender.core.scene import link_obj, ensure_collection

    curve = bpy.data.curves.new(name, "FONT")
    curve.align_x = curve.align_y = "CENTER"
    curve.body = text
    curve.size = size
    curve.resolution_u = 5
    curve.extrude = extrude
    curve.materials.append(paint(material))
    o = link_obj(bpy.data.objects.new(name, curve), ensure_collection("Street_Lettering"))
    o.parent = parent
    o.location = at
    o.rotation_euler = (pi / 2, 0, yaw)
    return o


def cn_road_sign(b, p, angle, scale=1):
    """Three-character 武康路 stroke sign: no external CJK font needed in the scene."""
    r = frame(angle)
    p = V(p)

    def pt(x, y, z):
        return p + r @ (V((x, y, z)) * scale)

    b.box(p, V((1.84, 0.054, 0.48)) * scale, "EEE5CC", r)
    b.box(pt(0, -0.03, 0), V((1.78, 0.021, 0.427)) * scale, "1B675D", r)
    glyphs = [
        [
            [(1, 8), (4.4, 8)],
            [(0, 6.3), (9.5, 6.3)],
            [(1.6, 4.6), (1.6, 1.5)],
            [(4, 6), (4, 1.7)],
            [(4, 4), (6, 4)],
            [(0, 1), (6, 2.2)],
            [(6.25, 9.7), (6.45, 5), (7.2, 2), (8.9, 0.3), (9.6, 2.35)],
            [(8, 9.2), (9.2, 7.8)],
        ],
        [
            [(0.3, 0.25), (1.35, 3.9), (1.35, 8.3), (9.7, 8.3)],
            [(4.7, 9.8), (5.6, 8.7)],
            [(2.6, 6.8), (8.25, 6.8), (8.25, 4), (2.6, 4)],
            [(1.4, 5.43), (9.8, 5.43)],
            [(5.36, 8.1), (5.36, 0.42), (4, 0.42)],
            [(2.3, 3.5), (3.6, 2.5)],
            [(1.6, 0.8), (4.4, 2)],
            [(6.1, 2.36), (8.9, 3.5)],
            [(5.2, 3.4), (7.2, 1.6), (9.6, 0.68)],
        ],
        [
            [(0.7, 9), (3.8, 9), (3.8, 5.9), (0.7, 5.9), (0.7, 9)],
            [(2.4, 5.9), (2.4, 1.56)],
            [(0.55, 4.6), (0.55, 1.15)],
            [(2.4, 4.15), (4.1, 4.15)],
            [(0.05, 0.8), (4.1, 2)],
            [(6.24, 9.85), (4.42, 7.1)],
            [(5.55, 8.6), (9, 8.6), (7.6, 6.35), (4.27, 4.5)],
            [(5.2, 7.95), (7.1, 5.95), (9.98, 4.47)],
            [(5.1, 0.15), (5.1, 3.9), (9, 3.9), (9, 0.2)],
            [(5.1, 0.7), (9, 0.7)],
        ],
    ]
    for gi, paths in enumerate(glyphs):
        for stroke in paths:
            b.path(
                [
                    pt((gi - 1) * 0.36 + (x - 5) * 0.023, -0.044, 0.071 + (z - 5) * 0.024)
                    for x, z in stroke
                ],
                0.009 * scale,
                "F8F0D9",
                5,
            )
    lettering("W U K A N G   R D", pt(0, -0.05, -0.126), 0.098 * scale, "FAEACD", b.parent, angle)
    for sign in (-1, 1):
        b.box(pt(0.765 * sign, -0.051, 0.019), V((0.12, 0.012, 0.023)) * scale, "F8ECCC", r)
        for k in (-1, 1):
            b.beam(
                pt(0.83 * sign, -0.05, 0.019),
                pt(0.779 * sign, -0.05, 0.019 + 0.044 * k),
                0.02 * scale,
                "FAEBCC",
            )


def street_lamp(b, at, h=4.4, scale=1, night=False):
    p = V(at)
    iron = paint("213339", 0.35, 0.56)
    bronze = paint("95754C", 0.35, 0.66)
    warm = lit("FFE8B4", 12) if night else "E2D9BF"
    b.lathe(
        p,
        [
            (r * scale, z)
            for r, z in [
                (0.17, 0),
                (0.17, 0.13),
                (0.125, 0.18),
                (0.112, 0.68),
                (0.13, 0.71),
                (0.082, 0.8),
                (0.059, h - 0.6),
                (0.118, h - 0.54),
                (0.108, h - 0.44),
                (0.24, h - 0.4),
                (0.206, h - 0.366),
            ]
        ],
        iron,
        12,
        cap=True,
    )
    b.rod(p + Z * (h - 0.37), p + Z * (h + 0.09), 0.175 * scale, warm, 0.246 * scale, 8, False)
    for i in range(8):
        a = tau * i / 8
        dx = V((cos(a), sin(a), 0)) * scale
        b.rod(p + Z * (h - 0.38) + dx * 0.18, p + Z * (h + 0.11) + dx * 0.249, 0.016 * scale, iron, n=5)
    b.lathe(
        p,
        [
            (0.32 * scale, h + 0.08),
            (0.315 * scale, h + 0.14),
            (0.116 * scale, h + 0.29),
            (0.042 * scale, h + 0.34),
            (0.025, h + 0.45),
        ],
        iron,
        8,
        cap=True,
    )
    b.ball(p + Z * (h + 0.44), 0.045 * scale, bronze, 8)


def sash(b, p, yaw, w, h, pane, trim, frame_mat, divs=2, rows=3, reveal=0.13, blind=0, with_sill=True):
    """Recessed windows: stone reveals, sill, timber rails and a partly lowered shade."""
    p = V(p)
    R = frame(yaw)

    def box(x, y, z, l, d, h0, m):
        b.box(p + R @ V((x, y, z)), (l, d, h0), m, R)

    box(0, -0.018, 0, w, 0.038, h, pane)
    edge = max(0.038, min(0.105, w * 0.053))
    for s in (-1, 1):
        box(s * (w + edge) * 0.5, -reveal * 0.47, 0, edge, reveal, h + edge * 2, trim)
        box(0, -reveal * 0.48, s * (h + edge) * 0.5, w + 2 * edge, reveal, edge, trim)
        box(s * (w * 0.5 - edge * 0.23), -0.045, 0, edge * 0.53, 0.055, h, frame_mat)
        box(0, -0.045, s * (h * 0.5 - edge * 0.22), w, 0.055, edge * 0.53, frame_mat)
    if blind:
        box(
            0,
            -0.042,
            h * 0.5 - blind * 0.5,
            w * 0.97,
            0.006,
            blind,
            "8D856F" if blind < h * 0.4 else "B6ADA0",
        )
    for i in range(1, divs):
        box(w * (i / divs - 0.5), -0.063, 0, 0.044, 0.066, h, frame_mat)
    for j in range(1, rows):
        box(0, -0.067, h * (j / rows - 0.5), w, 0.069, 0.039, frame_mat)
    if with_sill:
        box(0, -reveal * 0.69, -h * 0.5 - edge * 1.55, w + 0.45, reveal * 2.42, 0.096, trim)


def lancet(b, p, angle, width, rise, depth, stone, alternate, keystone=True, n=13):
    """Cut voussoirs centred on the spring line with a protruding crown stone."""
    p = V(p)
    rot = frame(angle)

    def q(t, r, y=0):
        return p + rot @ V(((width * 0.5 + r) * cos(t), y, (rise + r) * sin(t)))

    joint = 0.010
    for i in range(n):
        a = pi * i / n + joint
        c = pi * (i + 1) / n - joint
        key = keystone and i == n // 2
        extension = -0.08 if key else 0
        trim = width * (0.136 if key else 0.091)
        b.prism(
            [
                q(a, -0.095 if key else 0, extension),
                q(a, trim, extension),
                q(c, trim, extension),
                q(c, -0.095 if key else 0, extension),
            ],
            rot @ Y * (depth - extension),
            alternate if key or i % 4 == 2 else stone,
        )


def rowhouses(b, base, yaw, count, bay=4.6, h=7.3, seed=100, *, colonial=False, night=False):
    """Inhabited street edges along canals or reflected across the glass."""
    R = frame(yaw)
    a = V(base)
    rng = Random(seed)
    wall = surface("Street lime", "D5CBB3", "lime")
    clay = masonry("Sienna wall", "95523C", "744239", "ACA18D", size=(0.345, 0.13))
    eaves = surface("Weathered tile", "414947", "stone")
    glass = [paint(c, 0.23, 0.38) for c in ("354A52", "324346", "485B5F", "537172")]
    timber = surface("Rosewood lintels", "503429", "wood")
    litpanes = lit("FFCB89", 1.5)
    for i in range(count):
        hh = h * rng.uniform(0.84, 1.13)

        def q(x, y, z):
            return a + R @ V(((i + 0.5) * bay + x, y, z))

        b.box(q(0, 2.5, hh * 0.5), (bay, 5, hh), clay if colonial or i % 5 == 3 else wall, R)
        for k in (-1, 1):
            rr = R @ Matrix.Rotation(k * (-0.35), 3, "X")
            b.box(q(0, 2.48 + k * 1.46, hh + 0.47), (bay + 0.15, 3.33, 0.19), eaves, rr)
            b.box(q(0, 2.47 + k * 1.46, hh + 0.23), (bay - 0.15, 3.26, 0.44), wall, rr)
        for z in (hh * 0.48, hh - 0.15):
            b.box(q(0, -0.17, z), (bay + 0.15, 0.47, 0.19), timber, R)
        for j in range(2):
            for k in (-1, 1):
                w = bay * 0.27
                z = hh * (0.22 + 0.48 * j)
                pane = litpanes if night or rng.random() < 0.16 else rng.choice(glass)
                sash(
                    b,
                    q(k * bay * 0.222, 0, z),
                    yaw,
                    w,
                    hh * 0.32,
                    pane,
                    wall,
                    timber,
                    2,
                    3,
                    blind=rng.random() * 0.44,
                )
        for k in (-1, 0, 1):
            b.box(q(k * bay * 0.48, -0.16, hh * 0.5), (0.13, 0.24, hh), timber, R)
        if i % 3 == 0:
            b.rod(q(-bay * 0.28, -0.38, hh * 0.48), q(-bay * 0.28, -0.38, hh * 0.34), 0.02, timber, n=5)
            b.ball(q(-bay * 0.28, -0.38, hh * 0.37), (0.21, 0.21, 0.30), lit("EB5827", 0.66), 10)


def city_block(b, at, bays, floors, seed=37, *, yaw=0, bay=3.1, height=3.1, night=False, deep=9):
    """A mid-distance apartment building. Windows wrap onto both returns."""
    rng = Random(seed)
    R = frame(yaw)
    wall = surface(
        "Concrete " + str(seed % 4), ("AD9E87", "998D83", "C9BAA4", "A7A39A")[seed % 4], "lime"
    )
    cornice = "CBBFAC" if not night else "76695D"
    rim = "514F4A"
    window = ["334856", "3C515C", "465D6A", "64645D", "537584", "31454F"]
    panes = [paint(c, 0.285, 0.35) for c in window]
    if night:
        panes = [
            paint("162637", 0.35, 0.44),
            paint("243249", 0.42, 0.35),
            paint("263044", 0.36, 0.26),
            paint("132132", 0.47, 0.29),
            lit("F8BB70", 2.2),
            lit("FFE4AD", 3.85),
            lit("ADA9A1", 0.98),
        ]
    w = bays * bay
    h = floors * height

    def q(x, y, z):
        return V(at) + R @ V((x, y, z))

    b.box(q(0, deep / 2, h / 2), (w, deep, h), wall, R)
    b.box(q(0, deep / 2, h), (w + 0.4, deep + 0.38, 0.27), cornice, R)
    b.box(q(0.11 * w, deep * 0.4, h + 0.85), (w * 0.32, deep * 0.47, 1.7), wall, R)
    for k in range(3):
        b.rod(q(-0.31 * w, 0.38 * deep, h), q(-0.31 * w, 0.38 * deep, h + 4), 0.04, rim, n=5)
        b.rod(
            q(-0.31 * w - 0.62, 0.38 * deep, h + 2.9 + k * 0.42),
            q(-0.31 * w + 0.66, 0.38 * deep, h + 2.9 + k * 0.42),
            0.029,
            rim,
            n=4,
        )
    for offset, a, count, pitch in [
        ((-w * 0.5, 0, 0), 0, bays, bay),
        ((w * 0.5, 0, 0), pi / 2, int(deep / 3), deep / int(deep / 3)),
        ((-w * 0.5, deep, 0), -pi / 2, int(deep / 3), deep / int(deep / 3)),
    ]:
        F = frame(yaw + a)
        for i in range(count):
            x = (i + 0.5) * pitch

            def box(dx, d, z, w, l, h, m):
                b.box(q(*offset) + F @ V((x + dx, -d, z)), (w, l, h), m, F)

            for j in range(floors):
                z = height * (j + 0.5)
                ww = pitch * rng.uniform(0.55, 0.67)
                wh = height * 0.55
                box(0, 0.03, z, ww + 0.2, 0.11, wh + 0.24, rim)
                box(0, 0.097, z, ww, 0.044, wh, rng.choice(panes))
                box(0, 0.134, z, 0.071, 0.069, wh, cornice)
                box(0, 0.139, z + wh * 0.27, ww, 0.071, 0.072, cornice)
                box(0, 0.205, z - wh * 0.5, ww + 0.45, 0.45, 0.135, cornice)
                if rng.random() < 0.17:
                    box(0.43, 0.34, z - wh * 0.77, 0.71, 0.4, 0.48, "B1B3A9")
                    box(0.43, 0.56, z - wh * 0.77, 0.55, 0.055, 0.33, "615E52")
                if (i + seed) % 4 == 0:
                    box(0, 0.32, z - 0.87, pitch * 0.92, 0.86, 0.18, cornice)
                    box(0, 0.72, z - 0.48, pitch * 0.91, 0.10, 0.66, wall)
