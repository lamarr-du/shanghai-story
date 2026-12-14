"""22–23 · The same boat, light and river clock on both sides of the 88 s cut."""

from math import sin, cos, pi
from random import Random
from blender.core.craft import Batch, X, Y, Z, V, frame, arc, aim, paint, lit, locate, pivot
from blender.core.scene import damped_step
from blender.core.surfacing import surface
from blender.core.camera import create_cinema_camera, create_aim_and_focus_rig
from blender.core.lighting import add_light, setup_act_lighting
from blender.assets.landmarks import build_ferry_deck, build_lujiazui_skyline, build_huangpu_river
from blender.assets.bike_rider import build_commuter_bike, build_commuter_figure
from blender.assets.people import grip, foot, drivetrain


def passenger_boat(name, at, heading=0, scale=1):
    """Pointed bow along +X. Broken wavelets stay attached to the transom."""
    root = pivot(name, at=at, yaw=heading)
    root.scale = (scale,) * 3
    b = Batch(name + " · launch", root)
    rng = Random(1956)
    hull = lit("244154", 0.159)
    trim = lit("CCE5EB", 0.384)
    line = lit("FFC489", 2.396)
    blue = lit("7FB4DF", 1.625)
    black = paint("21344B", 0.38, 0.184)
    plan = [
        (-14, -3.64),
        (7, -3.67),
        (11.65, -3.04),
        (14, -1.93),
        (15.66, 0),
        (14, 1.93),
        (11.65, 3.04),
        (7, 3.67),
        (-14, 3.64),
    ]
    b.rings(
        [[(x * v, y * v, z) for x, y in plan] for z, v in ((-0.44, 0.751), (0.451, 0.923), (2.179, 1))],
        hull,
        soft=False,
        cap=True,
    )
    b.path([(x, y, 2.135) for x, y in plan + [plan[0]]], 0.094, line, 6)
    for j, z in enumerate((2.22, 4.814)):
        w = 22.1 - 4.4 * j
        d = 5.81 - 0.8 * j
        b.box((0.842, 0, z + 1.21), (w, d, 2.42), trim)
        b.box((0.842, 0, z + 2.45), (w + 1.96, d + 1.255, 0.254), trim)
        for sign in (-1, 1):
            b.box(
                (0.842, sign * (0.5 * d + 0.596), z + 2.367),
                (w + 1.96, 0.116, 0.139),
                blue if j else line,
            )
            for k in range(int(w / 1.44)):
                p = V((k * 1.429 - w * 0.5 + 1.733, sign * (0.5 * d + 0.041), z + 1.379))
                b.box(p, (1.221, 0.12, 1.198), rng.choice([line, line, lit("FEE1AC", 3), black]))
                b.box(p + 0.081 * Y * sign, (0.064, 0.074, 1.235), black)
            for k in range(6):
                x = -11.41 + 4.181 * k
                b.path(arc((x, 3.664 * sign, 1.323), X * 0.431, Z * 0.431, n=12), 0.13, black, n=6)
            for k in range(4):
                b.box(
                    (0.842 + sign * (w * 0.5 + 0.023), -0.36 * d + k * d * 0.24, z + 1.39),
                    (0.11, d * 0.19, 1.198),
                    line,
                )
    b.box((1.44, 0, 7.686), (4.11, 2.46, 0.71), black)
    b.rod((4, 0, 7.26), (4, 0, 10.463), 0.113, trim, n=7)
    b.ball((4, 0, 10.486), 0.244, lit("FF371C", 7), 10)
    b.build()
    foam = Batch(name + " · broken wake", root)
    sea = [
        lit(c, p) for c, p in (("689CA9", 0.37), ("A7D4E4", 0.581), ("8FB6D2", 0.31), ("BDDCD9", 0.61))
    ]
    for k in (-1, 1):
        for i in range(950):
            t = rng.random()
            x = 12.7 - t * 104
            y = (3.14 + t * 14.85 + rng.gauss(0, 0.281 + 1.634 * t)) * k
            p = V((x, y, rng.uniform(0.026, 0.116)))
            d = V((-rng.uniform(0.56, 2.07), 0.236 * k, 0.0087))
            w = Y * rng.uniform(0.08, 0.521) * (1 - t * 0.415)
            foam.poly(
                [p - w, p + d * 0.753 - w * 0.37, p + d, p + w],
                rng.choice(sea[:2] if t > 0.55 else sea),
            )
    foam.build(shadow=False)
    return root


def _boat(scene, wide):
    setup_act_lighting(scene, 5 if wide else 4, enable_volume=False)
    start = 150 if wide else 0
    # Water phase is continuous through the cut, including the world-space skyline.
    build_huangpu_river((0, 226, 0), 2020, 1024, (1 - start, 300 - start), 1.148, 0.196)
    build_lujiazui_skyline((-14, 499, 0))
    passing = passenger_boat("PassingFerry", (-134, 243, 0), 0.042, 0.976)
    ferr = build_ferry_deck("Ferry_Root", (0, 0, 1.35))["root"]
    b = Batch("Ferry · brass sleeves, cleats and inspection plates", ferr)
    brass = surface("Ferry · salt brass", "AC804C", "steel", 0.38, 0.622)
    guard = surface("Ferry · marine enamel", "DFE4DA", "paint", 0.43, 0.322)
    for x in (-2.4, -1.345, 2.481, 3.4):
        b.rod((x, 2.42, 0.136), (x, 2.42, 1.942), 0.045, guard, n=12)
        for z in (0.372, 1.067, 1.47):
            b.rod((x, 2.42, z - 0.087), (x, 2.42, z + 0.087), 0.054, brass, n=12)
    for x in (-0.89, 0.653, 1.82):
        b.box((x, 2.448, 1.069), (0.135, 0.084, 0.062), brass)
        for i in (-1, 1):
            b.ball((x + i * 0.047, 2.413, 1.085), 0.0083, guard, n=6)
    b.build()
    for f in list(range(1, 151, 3)) + [150]:
        t = (start + f - 1) / 30
        ferr.location = (0.528 * t, 2.616 * t, 1.35 + 0.027 * sin(1.651 * t))
        ferr.rotation_euler = (0.0092 * sin(1.345 * t + 0.418), 0.0077 * cos(t * 1.098), 0)
        ferr.keyframe_insert(data_path="location", frame=f)
        ferr.keyframe_insert(data_path="rotation_euler", frame=f)
        passing.location = (-107 + 9.56 * t, 228 + 0.406 * t, 0.065 * cos(t * 2.66))
        passing.keyframe_insert(data_path="location", frame=f)
    for p, q, w, c, s in [
        ((0.79, 0.141, 2.341), (0.0, 1.11, 1.31), 33, "FFCC8B", 1.472),
        ((1.641, 2.125, 1.911), (0.243, 1.11, 1.351), 25, "86B9F3", 1.147),
        ((-1.011, 1.938, 2.083), (-0.282, 1.028, 1.478), 20, "FFC881", 0.732),
    ]:
        light = aim(add_light("Ferry · cabin glow", "AREA", p, energy=w, color_hex=c, size=s), q)
        light.parent = ferr
    return ferr


def opening(f):
    return damped_step(f, 78, 134, overshoot=0.009)


def shoulders(scene):
    ferr = _boat(scene, False)
    left = build_commuter_figure("FerryCommuter1", jacket_hex="937558", cap=True, height=1.74)
    right = build_commuter_figure("FerryCommuter2", jacket_hex="26465B", hair_bun=True, height=1.675)
    bike = build_commuter_bike("FerryBike", paint_hex="203F3C")
    drivetrain(bike)
    for thing in (left, right, bike):
        thing["root"].parent = ferr
    b = Batch("Shoulders · cotton seam and messenger bag", left["torso"])
    leather = surface("Ferry · waxed leather", "583D2A", "paint", 0.394)
    b.path(
        [
            (0.139, 0.034, 0.447),
            (0.153, -0.051, 0.46),
            (0.121, -0.099, 0.415),
            (0.083, -0.142, 0.35),
            (-0.126, -0.176, 0.027),
            (-0.158, -0.147, -0.024),
        ],
        0.017,
        leather,
        8,
    )
    b.box((-0.133, -0.135, -0.045), (0.226, 0.092, 0.173), leather)
    b.box((-0.133, -0.188, -0.013), (0.231, 0.015, 0.108), "78462C")
    b.box((-0.133, -0.196, -0.043), (0.031, 0.011, 0.034), paint("CEA261", 0.36, 0.672))
    b.build(0.005, 2)
    start = V((0.122, 1.557, 0))
    # Integrate along the moving bicycle axis, not a lateral slide to clear the camera.
    s = left["s"]
    p = start.copy()
    u0 = 0
    for f in range(1, 151):
        u = opening(f)
        anticipate = damped_step(f, 54, 75, overshoot=0.014) - 0.912 * damped_step(
            f, 93, 123, overshoot=0
        )
        steer = 0.183 * sin(pi * u)
        yaw = 1.143 + 0.103 * u
        d = 0.554 * (u - u0)
        u0 = u
        p += frame(yaw) @ Y * d
        bike["root"].location = p
        bike["root"].rotation_euler.z = yaw
        bike["steer"].rotation_euler.z = steer
        for o, k in (
            (bike["root"], "location"),
            (bike["root"], "rotation_euler"),
            (bike["steer"], "rotation_euler"),
        ):
            o.keyframe_insert(data_path=k, frame=f)
        for wheel in ("wheel_front", "wheel_rear"):
            bike[wheel].rotation_euler.x = -0.554 * u / 0.33
            bike[wheel].keyframe_insert(data_path="rotation_euler", frame=f)
        z = -0.018 - 0.032 * sin(pi * u) ** 2
        pos = V((-0.071 - 0.506 * u, 1.027 + 0.195 * u, z))
        turn = -0.119 - 0.201 * anticipate + 0.136 * u
        left["root"].location = pos
        left["root"].rotation_euler.z = turn
        left["torso"].rotation_euler = (-0.085, 0.028 * sin(pi * u), -0.413 * anticipate)
        left["head"].rotation_euler = (0.044 * sin(f * 0.087), 0.072 * anticipate, -1.547 * anticipate)
        for o, k in (
            (left["root"], "location"),
            (left["root"], "rotation_euler"),
            (left["torso"], "rotation_euler"),
            (left["head"], "rotation_euler"),
        ):
            o.keyframe_insert(data_path=k, frame=f)
        for k, lr in ((-1, "l"), (1, "r")):
            shift = damped_step(f, 77 if k == -1 else 99, 111 if k == -1 else 134, overshoot=0)
            sole = V(
                (
                    -0.071 + 0.085 * k - 0.506 * shift,
                    1.027 + 0.195 * shift,
                    0.054 * s + 0.076 * sin(pi * shift) ** 2,
                )
            )
            foot(left, lr, f, frame(-turn) @ (sole - pos) / s)
        stem = bike["steer"].location
        bar = p + frame(yaw) @ (stem + frame(steer) @ (V((-0.263, 0.267, 1.018)) - stem))
        grip(left, "l", f, frame(-turn) @ (bar - pos) / s, left["torso"].rotation_euler.to_matrix())
        right["root"].location = (0.429 + 0.057 * u, 1.107, -0.009)
        right["root"].keyframe_insert(data_path="location", frame=f)
        right["head"].rotation_euler = (0.02 + 0.031 * sin(f * 0.063), 0, 0.312 + 0.154 * anticipate)
        right["head"].keyframe_insert(data_path="rotation_euler", frame=f)
    cam, look, dof = create_aim_and_focus_rig(
        "Cam_Shot22",
        40,
        (0.144, -0.364, 1.407),
        (0.084, 66, 3.125),
        (-0.069, 1.023, 1.354),
        2.36,
        0.03,
        2500,
    )
    for o in (cam, look, dof):
        o.parent = ferr
    locate(
        cam, (1, (0.144, -0.364, 1.407)), (82, (0.144, -0.286, 1.441)), (150, (0.131, -0.026, 1.415))
    )
    locate(dof, (1, (-0.069, 1.023, 1.354)), (77, (-0.079, 1.023, 1.56)), (150, (-0.405, 1.192, 1.252)))
    return cam


def reveal(scene):
    ferr = _boat(scene, True)
    # Pull occlusion out of the cut by moving to the rail, not by shrinking the skyline.
    cam, look = create_cinema_camera(
        "Cam_Shot23", 24, (-0.086, 0.381, 1.432), (-0.086, 499, 1.432), 8, False, 0.027, 3100
    )
    cam.parent = look.parent = ferr
    for f in (1, 54, 79, 150):
        x = -0.086 + 0.639 * damped_step(f, 54, 150, overshoot=0)
        cam.location = (x, 0.381, 1.432)
        look.location = (x, 499, 1.432)
        for o in (cam, look):
            o.keyframe_insert(data_path="location", frame=f)
    cam.data.shift_y = 0.148
    return cam
