"""09 · A pierced Qibao-style bird. All apertures, pivots and control rods are geometry."""

import bpy
from math import sin, cos, pi
from mathutils import Vector as V
from random import Random
from blender.core.craft import Batch, pivot, arc, cubic, X, Y, Z, aim, locate, schedule
from blender.core.surfacing import surface
from blender.core.scene import damped_step
from blender.core.lighting import setup_act_lighting, add_light
from blender.core.camera import create_cinema_camera
from blender.core.matchcut import world_to_ndc, save_anchor


def petal(b, at, d, w, base, fill, rim):
    """Piercing between two arcs reveals a slit of lit screen between them."""
    p = V(at)
    d = V(d)
    side = d.cross(Y).normalized() * w

    def edge(k, s):
        return [p + d * (f * s) + side * (k * sin(pi * f) ** 0.73) for f in (i / 15 for i in range(16))]

    for sign in (-1, 1):
        a = edge(sign, 1)
        b.rings(
            [
                a,
                [
                    p + d * (0.14 + 0.65 * i / 15) + side * (sign * 0.34 * sin(pi * i / 15))
                    for i in range(16)
                ],
            ],
            base,
            loop=False,
        )
        b.path([q - Y * 0.0008 for q in a], 0.00161, rim, 5)
        b.path(
            [
                p + d * (0.05 + 0.87 * i / 15) + side * (sign * 0.613 * sin(pi * i / 15)) - Y * 0.0013
                for i in range(16)
            ],
            0.00145,
            fill,
            5,
        )
    b.rod(p - Y * 0.001, p + d * 0.86 - Y * 0.001, 0.00127, rim, n=5)


def shadow(scene):
    setup_act_lighting(scene, 2, enable_volume=False)
    for n in scene.world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs["Strength"].default_value = 0.076
    paper = surface("Qibao · pressed paper", "FFCB72", "paper", 0.84, scale=0.68, contrast=1.34)
    cinnabar = surface("Qibao · dyed oxhide", "AA341B", "clay", 0.57, scale=2.0)
    orange = surface("Qibao · amber", "D76224", "paper")
    wood = surface("Stage frame", "6C2717", "wood")
    red = "8B2718"
    sepia = "4E2015"
    black = "341812"
    teal = "15535B"
    yellow = "FFBF53"
    cream = "FEE0A0"
    b = Batch("Qibao · rice paper and fretwork")
    b.box((0, 0.089, 1.329), (3.82, 0.013, 2.016), paper)
    for sign in (-1, 1):
        z = 1.314 + sign * 0.358
        b.box((0, 0.003, z), (2.76, 0.071, 0.077), wood)
        b.box((0, -0.038, z - sign * 0.03), (2.76, 0.009, 0.006), yellow)
        for i in range(-19, 20):
            c = V((i * 0.065, -0.034, z - sign * 0.006))
            b.box(c, (0.041, 0.009, 0.041), red, (0, pi / 4, 0))
            b.box(c - Y * 0.005, (0.023, 0.008, 0.023), yellow, (0, pi / 4, 0))
            b.box(c - Y * 0.009, (0.015, 0.007, 0.015), teal, (0, pi / 4, 0))
    for sign in (-1, 1):
        x = sign * 0.651
        b.box((x, -0.003, 1.315), (0.087, 0.073, 0.80), wood)
        b.box((x - 0.035 * sign, -0.048, 1.315), (0.007, 0.005, 0.79), yellow)
        for i in range(15):
            b.ball((x, -0.045, 0.958 + i * 0.05), 0.011, "C77732", 10)
    rng = Random(918)
    for j in range(40):
        x = rng.uniform(-0.642, 0.72)
        h = 0.19 - 0.092 * cos(7 * x) + rng.uniform(-0.051, 0.069)
        c = V((x, 0.038, 0.906))
        d = V((rng.uniform(-0.08, 0.17), 0, h))
        stalk = cubic(c, c + Z * (0.46 * h), c + d * 0.85, c + d, 12)
        b.path(stalk, 0.00275, "AD5E25", 5)
        if j % 3 == 0:
            b.path([c + d, c + d + Z * 0.058 + X * 0.016], 0.0092, "A94B1D", 8)
        if j % 2 == 0:
            petal(b, stalk[5], (0.126, 0, 0.103), 0.013, "AF6427", orange, "B36522")
    b.path(
        cubic(
            (-0.437, 0.013, 0.921), (-0.323, 0.013, 1.21), (-0.163, 0.013, 1.157), (0.014, 0.013, 1.16)
        ),
        [0.0098 - 0.000465 * i for i in range(17)],
        sepia,
    )
    # Preserve the flat shadow-play grammar, but let the lacquered frame show its assembly.
    strand = surface("Stage · lacquer rubbed at corners", "946036", "wood", 0.614, scale=2.1)
    for sign in (-1, 1):
        x = sign * 0.648
        for z in (1.011, 1.233, 1.466, 1.614):
            b.path(arc((x, -0.046, z), X * 0.0119, Z * 0.0124, n=17), 0.00157, strand, n=6)
            b.rod(
                (x - 0.0041, -0.048, z - 0.00183), (x + 0.0045, -0.048, z + 0.00174), 0.00111, sepia, n=5
            )
    b.build()
    aim(
        add_light(
            "Stage · paper pool",
            "AREA",
            (-0.046, -0.612, 1.36),
            energy=9.3,
            color_hex="FFDC91",
            size=0.628,
        ),
        (0, 0.088, 1.35),
    )
    aim(
        add_light(
            "Stage · edge", "AREA", (0.31, -0.816, 1.76), energy=4.81, color_hex="FBBF85", size=0.77
        ),
        (0, 0.088, 1.27),
    )
    bird = pivot("Qibao · brass pin", at=(-0.109, -0.042, 1.269))
    body = Batch("Qibao · painted breast and pierced train", bird)

    def circle(at, r, col):
        p = V(at)
        body.rod(p, p - Y * 0.002, r, col, n=40, soft=False)

    for i in range(6):
        a = pi - 0.059 + i * 0.135
        petal(
            body,
            (-0.089, i * 0.00083, -0.016),
            (0.205 * cos(a), 0, 0.197 * sin(a)),
            0.021,
            cinnabar,
            yellow,
            sepia,
        )

    def curve(points):
        return cubic(*[(x, 0, z) for x, z in points], 22)

    rim = (
        curve([(-0.16, 0), (-0.076, -0.136), (0.082, -0.092), (0.152, 0.047)])[:-1]
        + curve([(0.152, 0.047), (0.174, 0.138), (0.109, 0.164), (0.033, 0.084)])[:-1]
        + curve([(0.033, 0.084), (-0.03, 0.058), (-0.122, 0.043), (-0.16, 0)])[:-1]
    )
    body.prism(rim, -Y * 0.005, cinnabar)
    body.path([p - Y * 0.007 for p in rim + [rim[0]]], 0.0039, sepia)
    body.path([p - Y * 0.008 + Z * 0.009 for p in rim[:19]], 0.0027, yellow)
    for i in range(11):
        p = rim[7 + i] - Y * 0.008 + Z * 0.02
        body.path(arc(p, X * 0.009, Z * 0.006, n=12), 0.00183, cream)
    for i in range(4):
        petal(
            body,
            (0.11, -0.011, 0.123),
            (-0.063 - 0.011 * i, 0, 0.012 + i * 0.021),
            0.013,
            orange,
            yellow,
            sepia,
        )
    circle((0.121, -0.005, 0.096), 0.058, sepia)
    circle((0.121, -0.009, 0.096), 0.053, cinnabar)
    for j, (r, m) in enumerate(((0.021, sepia), (0.017, cream), (0.012, "1B1618"), (0.0053, cream))):
        circle((0.137 + 0.004 * (j == 3), -0.013 - j * 0.003, 0.101 + 0.004 * (j == 3)), r, m)
    body.prism(
        [(0.171, -0.012, 0.103), (0.277, -0.012, 0.115), (0.174, -0.012, 0.076)], -Y * 0.002, sepia
    )
    body.poly([(0.178, -0.015, 0.097), (0.251, -0.015, 0.108), (0.18, -0.015, 0.087)], yellow)
    for j in range(2):
        p = V((-0.083 + j * 0.075, -0.009, -0.047))
        body.path(
            [p, p - X * 0.033 - Z * 0.027, p - X * 0.05 - Z * 0.061, p + X * 0.004 - Z * 0.059],
            0.004,
            black,
            7,
        )
    body.build()
    wings = []
    for k in (-1, 1):
        wing = pivot("Qibao · wing " + str(k), bird, (-0.027, 0.029 * k, 0.003))
        f = Batch("Qibao · cut feathers", wing)
        for i in range(12):
            a = 0.998 + 0.106 * i
            r = 0.282 - 0.044 * ((i - 5) / 6) ** 2
            petal(
                f,
                (0, i * 0.00036, 0),
                (r * cos(a), 0, r * sin(a)),
                0.022,
                orange if k == 1 else cinnabar,
                cream,
                sepia,
            )
        d = V((-0.007, -0.009, 0.086))
        for j, (r, c) in enumerate(((0.077, sepia), (0.071, yellow), (0.065, teal))):
            f.rod(d - Y * 0.003 * j, d - Y * 0.003 * (j + 1), r, c, n=42)
        for i in range(8):
            a = i * pi / 4
            petal(f, d - Y * 0.012, (0.048 * cos(a), 0, 0.048 * sin(a)), 0.013, cream, yellow, cream)
        for j, (r, c) in enumerate(((0.014, sepia), (0.011, yellow), (0.006, red))):
            f.rod(d - Y * (0.019 + 0.003 * j), d - Y * (0.022 + 0.003 * j), r, c, n=26)
        f.rod((0, -0.029, 0), (0, -0.037, 0), 0.019, sepia, n=24)
        f.rod((0, -0.037, 0), (0, -0.04, 0), 0.0095, yellow, n=24)
        f.build()
        wings.append(wing)
    tip = pivot("Qibao · raised wing tip", wings[0], (0.282 * cos(1.528), 0.0018, 0.282 * sin(1.528)))
    for j in range(2):
        b = Batch("Qibao · bamboo control " + str(j), bird)
        p = V((-0.041 + 0.109 * j, -0.041, 0.028 * j))
        q = p + V((0.359 if j else -0.477, 0, -0.75))
        b.rod(p, q, 0.0027, sepia, n=7)
        b.build()
    # A glimpse of the operator's dark hand on the lower control rod.
    b = Batch("Qibao · operator at lower edge")
    b.ball((0, 0, 0), (0.044, 0.021, 0.067), black, 18)
    for i in range(4):
        b.path(
            [
                (-0.023, -0.012, -0.012 + i * 0.014),
                (0.034, -0.011, -0.003 + i * 0.014),
                (0.044, 0.014, 0.001 + i * 0.014),
            ],
            [0.011, 0.0089, 0.0081],
            black,
            7,
        )
    b.path([(-0.021, -0.01, 0.017), (-0.009, -0.021, 0.063), (0.022, -0.012, 0.064)], 0.0115, black, 8)
    hand = b.build()
    locate(
        hand,
        (1, (-0.36, -0.106, 0.805)),
        (36, (-0.35, -0.106, 0.832)),
        (57, (-0.281, -0.106, 1.011)),
        (80, (-0.213, -0.106, 0.843)),
    )
    for f in range(1, 121):
        t = (f - 1) / 30
        crouch = damped_step(t, 0.76, 1.19, overshoot=0) * (1 - damped_step(t, 1.20, 1.82, overshoot=0))
        lift = damped_step(t, 2.16, 3.9, overshoot=0)
        bird.location = (-0.109 + 0.389 * lift, -0.042, 1.269 - 0.036 * crouch + 0.172 * lift)
        bird.rotation_euler.y = 0.177 * crouch - 0.129 * lift
        for field in ("location", "rotation_euler"):
            bird.keyframe_insert(data_path=field, frame=f)
        for i, w in enumerate(wings):
            w.rotation_euler.y = (
                -0.69
                + i * 0.24
                - 0.243 * crouch
                + (0.54 + 0.409 * sin((t - 1.02) * 5.38 + i * 0.38))
                * damped_step(t, 1.13, 1.74, overshoot=0)
            )
            w.keyframe_insert(data_path="rotation_euler", frame=f)
    cam, focus = create_cinema_camera(
        "Cam_Shot09", 65, (-0.59, -2.45, 1.30), (0, 0, 1.32), 8, True, 0.01, 108
    )
    locate(cam, (1, (-0.59, -2.45, 1.30)), (67, (-0.144, -2.18, 1.312)), (120, (0.02, -2.162, 1.37)))
    locate(
        focus, (1, (-0.031, -0.047, 1.32)), (63, (-0.034, -0.047, 1.31)), (120, (0.121, -0.046, 1.401))
    )
    pin_wing(scene, cam, tip, 120, 85, "shot09_wing")
    return cam


def pin_wing(scene, cam, tip, f, settle, name):
    """Both sides of the cut hit one designed point even when rendered in isolation."""
    scene.frame_set(f)
    bpy.context.view_layer.update()
    u, v, d = world_to_ndc(scene, cam, tip.matrix_world.translation)
    for k, value in (("shift_x", u - 0.556), ("shift_y", (v - 0.875) * 9 / 16)):
        schedule(cam.data, k, [(f, value), (settle, 0)])
    scene.frame_set(f)
    bpy.context.view_layer.update()
    u, v, d = world_to_ndc(scene, cam, tip.matrix_world.translation)
    save_anchor(name, dict(wingtip_u=u, wingtip_v=v, depth=d))
    scene.frame_set(1)
