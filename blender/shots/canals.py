"""06 / 07 · Waterside towns built from the waterline up, not freestanding props."""

from math import sin, cos, pi, atan2
from mathutils import Vector as V
from random import Random
from blender.core.craft import Batch, arc, cubic, X, Y, Z, lit, paint, frame, pivot, locate, schedule
from blender.core.surfacing import surface, masonry
from blender.core.materials import mat_water, mat_cotton
from blender.core.lighting import setup_act_lighting, add_light
from blender.core.camera import create_cinema_camera
from blender.assets.garden import plant, tree, coppice, willow
from blender.assets.streets import rowhouses, lancet, street_lamp
from blender.assets.bike_rider import build_commuter_figure


def day(scene, angle=66):
    setup_act_lighting(scene, 2, sun_azimuth_deg=angle, enable_volume=False)
    for n in scene.world.node_tree.nodes:
        if n.type == "TEX_SKY":
            n.sun_disc = False
            n.sun_elevation = 0.286
        if n.type == "BACKGROUND":
            n.inputs["Strength"].default_value = 0.39
    high_cloud(scene)
    add_light("Canal · warm over roofs", "SUN", (0, 0, 42), (1.08 * 57, 0, angle), 4.6, "FFE0B4", 2.7)


def water(scene, hex="244342", extent=440, strength=0.128, wavelength=1.43):
    b = Batch("Canal · moving water")
    m = mat_water(
        hex,
        wave_scale=wavelength,
        bump_strength=strength,
        roughness=0.032,
        animate_frames=(1, scene.frame_end),
    )
    b.poly([(-extent, -extent, 0), (extent, -extent, 0), (extent, extent, 0), (-extent, extent, 0)], m)
    return b.build()


def sampan(name, rowing=False):
    """Axes: the bow is at -Y. Strip-built hull, roof battens and a moving scull."""
    root = pivot(name)
    b = Batch(name + " · planks, rails and shelter", root)
    dark = surface("Boat · lacquer", "472E21", "wood", 0.32)
    rail = surface("Boat · rubbed edge", "AE6834", "wood", 0.34)
    mat = mat_cotton("CEAA72", "Woven mat", 0.26)

    def hull(t, u):
        y = 3.77 * t
        w = 0.27 + 0.79 * max(0, 1 - t * t) ** 0.73
        return V((w * u, y, 0.465 + 0.37 * t**4))

    rows = []
    for y in (-1, -0.9, -0.75, -0.46, 0, 0.44, 0.76, 0.91, 1):
        p = hull(y, 1)
        w = p.x
        rows.append(
            [
                (w * u, p.y, z)
                for u, z in (
                    (-1, p.z),
                    (-0.989, 0.18 + 0.31 * y**4),
                    (-0.72, -0.18 + 0.18 * y**4),
                    (0, -0.247 + 0.149 * y**4),
                    (0.72, -0.18 + 0.18 * y**4),
                    (0.989, 0.18 + 0.31 * y**4),
                    (1, p.z),
                )
            ]
        )
    b.rings(rows, dark, loop=False)
    for j in (0, -1):
        b.poly(rows[j], dark)
    for k in (-1, 1):
        for off, r, color in ((0, 0.043, rail), (0.12, 0.022, "BF914B"), (0.182, 0.013, "A04730")):
            b.path([V(row[0 if k == -1 else -1]) - Z * off for row in rows], r, color)
        for i in range(4):
            b.rod(
                (k * 0.883, -1.94 + i * 1.14, 0.381),
                (k * 0.883, -1.94 + i * 1.14, 1.61),
                0.052,
                dark,
                n=8,
            )
        b.rod((k * 0.88, -2.1, 0.75), (k * 0.88, 1.56, 0.75), 0.041, rail, n=8)
    for i in range(34):
        t = -0.96 + i * 0.058
        b.box((0, t * 3.77, 0.389 + 0.37 * t**4), (hull(t, 1).x * 1.92, 0.204, 0.048), rail)

    def hoop(y):
        return arc((0, y, 1.496), X * 1.13, Z * 0.494, 0, pi, n=26)

    for i in range(21):
        y = -2.25 + i * 0.182
        b.rings([hoop(y), hoop(y + 0.18)], mat, loop=False)
        b.path(hoop(y), 0.013 if i % 4 else 0.028, rail if i % 4 else dark)
    for y in (-2.15, 1.49):
        b.rod((-1.1, y, 1.49), (1.1, y, 1.49), 0.069, dark, n=9)
    # Board strakes are slightly overlapping; the gunwale cap has separate edge wear.
    raw = surface("Canal boat · rubbed wet pay", "76583B", "wood", 0.43, scale=1.19)
    wet = surface("Canal boat · boot top stripe", "373531", "wood", 0.364, scale=1.25)
    woven = surface("Canal boat · split bamboo ribs", "9F7749", "wood", 0.67, scale=1.19)
    for sign in (-1, 1):
        side = 0 if sign == -1 else -1
        for z0, m, rr in (
            (0.029, rail, 0.022),
            (0.152, raw, 0.013),
            (0.282, wet, 0.011),
            (0.397, wet, 0.012),
        ):
            b.path([V(row[side]) + V((sign * 0.002, 0, -z0)) for row in rows], rr, m, n=7)
        for k in range(22):
            y = -3.71 + 0.325 * k
            t = y / 3.77
            pp = hull(t, sign) + V((-0.025 * sign, 0, -0.103))
            b.rod(pp, pp + X * 0.017 * sign, 0.0098, "867A61", n=7)
        for i in range(12):
            yy = -2.206 + 0.308 * i
            rail0 = hoop(yy)
            b.path([V(pt) + Z * 0.014 for pt in rail0], 0.009, woven, n=5)
    for y in (-3.69, 3.521):
        b.path(arc((0, y, 0.651), X * 0.121, Z * 0.172, 0, pi, n=14), 0.027, raw, n=6)
    for j in range(7):
        x = -0.71 + 0.242 * j
        b.box((x, -2.437, 0.452), (0.219, 0.715, 0.056), woven)
    b.box((0, -2.5, 0.512), (1.379, 0.48, 0.092), raw)
    b.box((0, 1.738, 0.721), (0.908, 0.416, 0.103), rail)
    b.build()
    if rowing:
        actor = build_commuter_figure(
            "Far · sculler",
            jacket_hex="334E53",
            height=1.64,
            location=(0, 2.43, 0.478),
            rotation_z_deg=158,
        )
        actor["root"].parent = root
        for s in ("l", "r"):
            sh, el = actor["arm_" + s]
            sh.rotation_euler = (0.64, (-1 if s == "r" else 1) * 0.26, 0)
            el.rotation_euler.x = 0.94
        hat = Batch("Sculler · straw hat", actor["head"])
        hat.lathe(
            (0, 0, 0),
            [(0.251, 0.175), (0.242, 0.19), (0.032, 0.306), (0.001, 0.309)],
            "CDA366",
            22,
            cap=True,
        )
        hat.build()
        oar = pivot("Scull · stroke", root, (0.362, 2.65, 1.23))
        b = Batch("Scull · ash wood", oar)
        b.rod((-0.347, -0.945, 0.763), (0.71, 1.937, -1.52), 0.033, rail, n=10)
        b.beam((0.53, 1.46, -1.15), (0.744, 2.046, -1.611), 0.134, rail, 0.035)
        b.build()
        schedule(
            oar,
            "rotation_euler",
            [(f, (0.129 * sin(f * 0.108), 0, 0.174 * cos(f * 0.108))) for f in range(1, 156, 3)],
        )
        b = Batch("Scull · V wake", root)
        for side in (-1, 1):
            for i in range(4):
                pts = cubic(
                    (side * 0.765, -2.41 + i, 0),
                    (side * 1.094, -0.6 + i, 0.032),
                    (side * (1.6 + i * 0.15), 3, 0.012),
                    (side * (2.57 + i * 0.31), 6 + i, 0.004),
                    28,
                )
                b.path(
                    pts,
                    [0.008 + 0.035 * sin(j * pi / 28) ** 2 for j in range(29)],
                    paint("A1C2B0", 0.23, 0.58),
                    5,
                )
        b.build()
    return root


def fahua(b, at):
    """Seven *square* brick-and-wood storeys. The historic tower is not octagonal."""
    brick = masonry("Fahua · limewash", "B59E82", "897F6F", "746955", size=(0.39, 0.15), joint=0.009)
    red = surface("Fahua · eave beams", "833B2A", "wood")
    dark = surface("Fahua · tile", "27383E", "stone")
    clay = "41555A"
    skin = "CFB389"
    timber = "553523"
    at = V(at)
    R = frame(-0.34)

    def pt(x, y, z):
        return at + R @ V((x, y, z))

    b.box(pt(0, 0, 0.75), (11.9, 11.9, 1.5), brick, R)
    for tier in range(7):
        z = 1.48 + 4.78 * tier
        r = 4.12 - tier * 0.332
        b.box(pt(0, 0, z + 2.32), (2 * r, 2 * r, 4.76), brick, R)
        for k in range(4):
            yaw = -0.34 + 0.5 * pi * k
            F = frame(yaw)

            def p(x, d, h):
                return at + F @ V((x, -r - d, z + h))

            def box(x, d, h, w, l, t, m):
                b.box(p(x, d, h), (w, l, t), m, F)

            box(0, 0.056, 1.896, 1.24, 0.153, 2.236, "282624")
            b.poly(
                [p(0.62 * cos(j * pi / 24), 0.128, 3.01 + 0.48 * sin(j * pi / 24)) for j in range(25)],
                "282624",
            )
            lancet(b, p(0, 0.193, 3.01), yaw, 1.24, 0.48, 0.12, timber, red, True, 11)
            for e in (-1, 1):
                for i in range(3):
                    x = (r - 0.13) * e * (i + 1) / 3
                    box(x, 0.081, 2.146, 0.15, 0.17, 3.53, red)
                    for j in range(3):
                        box(
                            x,
                            0.38 + j * 0.187,
                            3.327 + j * 0.153,
                            0.26 + j * 0.14,
                            0.753 + j * 0.306,
                            0.142,
                            red,
                        )
                box(e * 0.689, 0.106, 1.98, 0.158, 0.155, 2.433, timber)
            for h, t, depth, m in (
                (0.22, 0.197, 1.04, red),
                (0.42, 0.143, 1.29, skin),
                (0.54, 0.12, 1.25, timber),
                (1.11, 0.098, 1.142, red),
                (1.332, 0.096, 1.155, red),
                (3.62, 0.11, 0.38, skin),
            ):
                box(
                    0,
                    depth * 0.5 if h < 0.7 or h > 2 else depth,
                    h,
                    2 * (r + depth),
                    depth if h < 0.7 or h > 2 else 0.093,
                    t,
                    m,
                )
            for i in range(19):
                box((r + 1.127) * (i / 9 - 1), 1.131, 0.966, 0.079, 0.088, 0.832, red)

            # Swept roof mitres rise toward each of the four corners.
            def eave(u, v):
                edge = r + 1.746
                span = edge * (1 - v) + (r - 0.24 if tier < 6 else 0.013) * v
                h = 3.871 + 0.54 * abs(u) ** 4 * (1 - v) + v * v * (0.96 if tier < 6 else 2.445)
                return p(u * span, span - r, h)

            roof = [[eave(i / 20 - 1, j / 7) for i in range(41)] for j in range(8)]
            b.rings(roof, dark, loop=False)
            b.path(roof[0], 0.104, clay, n=7)
            for i in range(41):
                b.path([row[i] for row in roof], 0.042 if i % 40 else 0.126, clay, n=5)
            fin = eave(1, 0)
            b.rod(fin, fin - Z * 0.385, 0.019, timber, n=5)
            b.ball(fin - Z * 0.398, (0.075, 0.075, 0.122), "D39242", 9)
    z = 1.48 + 6 * 4.78 + 6.23
    b.rod(pt(0, 0, z - 0.42), pt(0, 0, 40.83), 0.26, timber, 0.043, 12)
    for i in range(10):
        b.ball(pt(0, 0, z + 0.16 + i * 0.346), (0.64 - 0.046 * i, 0.64 - 0.046 * i, 0.105), "A16B39", 14)


def pagoda(scene):
    day(scene, 56)
    water(scene, "264644", strength=0.093)
    b = Batch("Fahua · seven tiers, roof brackets, canalside")
    stone = masonry("Canal · quay", "9F9279", "706D61", "5B584B", size=(0.78, 0.328), joint=0.013)
    capping = surface("Stone · landing", "B9A88A", "stone")
    b.box((0, 96, 0.469), (164, 150, 1.875), stone)
    for i in range(-38, 39):
        b.box((i * 1.167, 21.11, 1.51), (1.158, 0.62, 0.203), capping)
    for x in (-18.6, -3.5, 9.3, 21.4):
        for j in range(9):
            b.box((x, 17.99 + j * 0.36, 0.088 + j * 0.161), (3.7, 0.395, 0.183), capping)
        for e in (-1, 1):
            b.beam((x + e * 1.9, 17.84, 0), (x + e * 1.9, 21.179, 1.58), 0.262, stone)
    rowhouses(b, (-48, 23, 1.44), 0.02, 9, 4.76, 6.26, 626)
    rowhouses(b, (5.4, 24.0, 1.45), -0.035, 10, 4.81, 6.71, 987)
    rowhouses(b, (-4.8, 24, 1.404), pi / 2, 6, 5.4, 6.51, 93)
    rowhouses(b, (4.8, 56, 1.404), -pi / 2, 6, 5.4, 6.51, 903)
    fahua(b, (2.26, 66, 1.42))
    for x in (-19.3, -9.4, 7, 15):
        street_lamp(b, (x, 22.14, 1.43), 3.11)
        plant(b, (x + 0.59, 22.0, 1.47), 1.8, int(x + 30), True)
    b.build()
    boat = sampan("Zhouqiao · moored")
    boat.location = (-9.1, 17.41, 0)
    boat.rotation_euler.z = 1.53
    for x, y, h in [(-15, 23, 9), (14, 23, 8.2), (-9.1, 31, 12.8), (9.1, 35, 11.6), (-16, 37, 14.1)]:
        tree((x, y, 1.34), h, 4.66, int(h * 10) + 30)
    # Near roof corner; individual barrel tiles, beam ends and a hanging lantern.
    b = Batch("Zhouqiao · overhanging roof")
    for j in range(43):
        x = -11.3 + j * 0.121
        b.rod((x, -7.6, 6.5), (x, -4.2, 5.41), 0.079, "35454A", n=8)
    b.box((-8.83, -4.43, 5.27), (5.28, 0.28, 0.275), "483728")
    b.rod((-6.57, -4.5, 5.21), (-6.57, -4.5, 4.82), 0.017, "513322", n=5)
    b.ball((-6.57, -4.5, 4.57), (0.257, 0.257, 0.319), lit("CD512B", 0.65), 16)
    b.build()
    cam, focus = create_cinema_camera(
        "Cam_Shot06", 34.5, (-4, -16.7, 2.32), (0, 22, -6.43), 7.1, False, 0.05, 620
    )
    locate(cam, (1, (-4.1, -16.58, 2.32)), (120, (-2.14, -15.21, 2.59)))
    locate(
        focus,
        (1, (0.08, 23, -7.56)),
        (37, (0.91, 40.0, 5.54)),
        (60, (1.2, 61, 17.88)),
        (120, (2.26, 66, 20.823)),
    )
    return cam


def bridge(scene):
    day(scene, 31)
    water(scene, "224847", strength=0.096)
    stone = masonry(
        "Fangsheng · granite",
        "A8A592",
        "716E63",
        "524C43",
        size=(0.845, 0.369),
        joint=0.016,
        relief=0.014,
    )
    dress = [
        surface("Fangsheng " + c, c, "stone", contrast=0.83)
        for c in ("B6AA96", "9B957D", "C4BDA6", "8B887A")
    ]
    blue = surface("Bluestone", "527172", "stone")
    b = Batch("Fangsheng · five clear openings and stepped parapets")
    rng = Random(192)

    # A 70.8 m crossing. Use 13 / 8.8 / 6.2 m as clear spans, not pier centres.
    def deck(x):
        return 7.4 - 0.1865 * max(0, abs(x) - 3)

    def stonework(x1, x2, z1, z2):
        b.prism(
            [(x1, 25.1, z1), (x2, 25.1, z2), (x2, 25.1, deck(x2)), (x1, 25.1, deck(x1))], Y * 5.8, stone
        )

    for xc, r, h in [
        (-22.4, 3.1, 2.43),
        (-13.1, 4.4, 4.14),
        (0, 6.5, 5.92),
        (13.1, 4.4, 4.14),
        (22.4, 3.1, 2.43),
    ]:

        def edge(a, d):
            return V((xc + (r + d) * cos(a), 25.09, 0.313 + (h + d) * sin(a)))

        n = 23 if r < 6 else 39
        for i in range(n):
            a = i * pi / n
            c = (i + 1) * pi / n
            p = edge(c, 0)
            q = edge(a, 0)
            stonework(p.x, q.x, p.z, q.z)
            # Individually jointed voussoirs. Wrap through the underside.
            p0 = edge(c - 0.001, 0)
            p1 = edge(a + 0.001, 0)
            p2 = edge(a + 0.001, 0.485)
            p3 = edge(c - 0.001, 0.485)
            b.prism([p0, p1, p2, p3], Y * 5.833, rng.choice(dress))
            b.rod(p2 - Y * 0.021, p3 - Y * 0.021, 0.037, blue, n=7)
        b.path([edge(pi * i / 42, 0.556) - Y * 0.022 for i in range(43)], 0.048, dress[0], 7)
        # The central dragon-gate stone is represented by a carved disc and eight scrolls.
        if xc == 0:
            p = edge(pi * 0.5, 0.421) - Y * 0.046
            b.rod(p, p - Y * 0.15, 0.351, blue, n=26)
            b.ball(p - Y * 0.167, 0.091, dress[2])
            for i in range(8):
                q = p + V((0.204 * cos(i * pi / 4), -0.164, 0.204 * sin(i * pi / 4)))
                b.path(arc(q, X * 0.073, Z * 0.073, -0.5, 4.87, 9), 0.017, dress[2], 5)
    for left, right in [
        (-35.4, -25.5),
        (-19.3, -17.5),
        (-8.7, -6.5),
        (6.5, 8.7),
        (17.5, 19.3),
        (25.5, 35.4),
    ]:
        stonework(left, right, -1.2, -1.2)
        w = right - left
        x = (right + left) * 0.5
        b.box((x, 28, 0.176), (w + 0.19, 6.29, 0.33), dress[3])
        if w < 3:
            b.prism([(left, 25.13, -0.31), (x, 23.66, -0.31), (right, 25.13, -0.31)], Z * 1.4, stone)
            b.prism(
                [(left - 0.08, 25.139, 1.08), (x, 23.54, 1.08), (right + 0.08, 25.139, 1.08)],
                Z * 0.102,
                dress[2],
            )
            for d in (-1, 1):
                b.box((x + d * 0.371, 25.076, 2.24), (0.096, 0.157, 2.5), blue)
    for k in range(2):
        y = 25.27 + 5.46 * k
        for i in range(40):
            x = -35.4 + 1.77 * i
            p = V((x, y, deck(x)))
            q = V((x + 1.77, y, deck(x + 1.77)))
            b.beam(p + Z * 0.425, q + Z * 0.425, 0.662, rng.choice(dress), 0.192)
            b.beam(p + Z * 0.797, q + Z * 0.797, 0.148, dress[2], 0.28)
            b.beam(p + Z * 0.032, q + Z * 0.032, 0.186, dress[0], 0.36)
            for j in (0, 1):
                b.beam(
                    p + Z * (0.298 + j * 0.249) - Y * 0.108,
                    q + Z * (0.298 + j * 0.249) - Y * 0.108,
                    0.029,
                    blue,
                    0.035,
                )
            b.box(p + Z * 0.52, (0.25, 0.283, 1.13), dress[0])
            for h in (0.16, 0.85, 1.01):
                b.box(p + Z * h, (0.294, 0.312, 0.069), dress[2])
            b.ball(p + Z * 1.23, (0.132, 0.134, 0.18), dress[1], 9)
            b.ball(p + Z * 1.396, (0.102, 0.098, 0.112), dress[0], 10)
    for k in (-1, 1):
        for i in range(57):
            x = k * (3.04 + 0.564 * i)
            b.box((x, 28, deck(x) + 0.052), (0.575, 5.29, 0.124), rng.choice(dress))
        b.box((k * 59.6, 23, 0.419), (57.1, 128, 2.01), stone)
        rowhouses(b, (k * 34, 54 if k == 1 else -17, 1.41), -k * pi / 2, 14, 5.3, 7.87, 97 + k)
    b.box((0, 103, 0.45), (190, 45, 1.91), stone)
    rowhouses(b, (-63, 83, 1.43), 0.04, 24, 5.47, 8.44, 733)
    for i in range(-8, 9):
        b.rod((i * 6.0, 81, 0.31), (i * 6.0, 81, 1.82), 0.212, dress[0], n=9)
    for j in range(35):
        coppice(
            b,
            (-100 + j * 6.03, 93 + rng.uniform(0, 8), 0),
            rng.uniform(14, 25.4),
            rng.uniform(4.18, 7.82),
            j,
            count=7,
        )
    b.build()
    for i, (x, y) in enumerate(
        (
            (-33, 21),
            (31.8, 22),
            (-32, 36),
            (31.6, 40),
            (-31, 51),
            (3, 84),
            (-21, 84),
            (14, 82),
            (23, 84),
        )
    ):
        if i in (2, 3, 4, 7):
            willow((x, y, 1.42), 8.91 + i * 0.171, 3.23, 647 + i)
        else:
            tree((x, y, 1.42), 9 + i * 0.19, 4.35, 472 + i)
    tree((-24, -1, 0), 9.3, 4.1, 906)
    for i, (x, y, c) in enumerate(
        (
            (-16, 27, "6D4D3C"),
            (-9.45, 26.1, "986045"),
            (-8.51, 27.2, "C1B090"),
            (0.93, 25.95, "9B3928"),
            (2.27, 26, "284046"),
            (17.47, 26.8, "524F33"),
        )
    ):
        cast = build_commuter_figure(
            "Far · bridge " + str(i),
            jacket_hex=c,
            location=(x, y, deck(x) + 0.121),
            rotation_z_deg=168,
            height=1.66 + i * 0.021,
            cap=i == 3,
            hair_bun=i in (1, 5),
        )
        if i == 3:
            schedule(
                cast["head"],
                "rotation_euler",
                [(1, (0.02, 0, 0.51)), (77, (-0.36, 0, 0.03)), (150, (-0.245, 0, -0.52))],
            )
    boat = sampan("SampanBoat_Root", True)
    start = V((-0.61, 31.53, 0.0))
    end = V((1.72, 13.28, 0.0))
    travel = end - start
    schedule(boat, "location", [(1, start), (150, end)], linear=True)
    schedule(
        boat,
        "rotation_euler",
        [
            (f, (0.007 * cos(f * 0.088), 0.016 * sin(f * 0.101), atan2(travel.x, -travel.y)))
            for f in range(1, 154, 3)
        ],
    )
    cam, focus = create_cinema_camera(
        "Cam_Shot07", 28, (-18.5, 7.04, 3.612), (0, 27, 2.46), 8, False, 0.05, 800
    )
    locate(
        cam,
        (1, (-18.5, 7.04, 3.612)),
        (53, (-9.2, -11.447, 4.88)),
        (91, (-3.08, -23.95, 6.06)),
        (150, (1.1, -27, 6.72)),
    )
    locate(focus, (1, (0, 26, 2.426)), (78, (0.22, 27, 2.36)), (150, (0.01, 27.2, 2.98)))
    return cam


def high_cloud(scene, scale=1):
    """Anisotropic cirrus in ray directions, not a backdrop attached to the lens."""
    nt = scene.world.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    old = bg.inputs["Color"].links[0].from_socket
    tc = nt.nodes.new("ShaderNodeTexCoord")
    m = nt.nodes.new("ShaderNodeVectorMath")
    m.operation = "MULTIPLY"
    m.inputs[1].default_value = (scale, 0.8 * scale, 6.12 * scale)
    nt.links.new(tc.outputs["Generated"], m.inputs[0])
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 6.03
    n.inputs["Detail"].default_value = 7
    n.inputs["Distortion"].default_value = 0.47
    nt.links.new(m.outputs[0], n.inputs["Vector"])
    col = nt.nodes.new("ShaderNodeValToRGB")
    a, c = col.color_ramp.elements[:]
    a.position = 0.346
    a.color = (0.325, 0.55, 0.706, 1)
    c.position = 0.666
    c.color = (0.95, 0.963, 0.92, 1)
    nt.links.new(n.outputs[0], col.inputs[0])
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.71
    nt.links.new(old, mix.inputs[1])
    nt.links.new(col.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], bg.inputs["Color"])
