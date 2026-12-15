"""22–23 · The same boat, light and river clock on both sides of the 88 s cut."""

from math import sin, cos, pi
from blender.core.craft import Batch, Y, V, frame, aim, paint, locate
from blender.core.scene import damped_step
from blender.core.surfacing import surface
from blender.core.camera import create_cinema_camera, create_aim_and_focus_rig
from blender.core.lighting import add_light, setup_act_lighting
from blender.core.night import river_night, moving_water
from blender.assets.landmarks import build_ferry_deck, build_lujiazui_skyline, build_huangpu_river
from blender.assets.bike_rider import build_commuter_bike, build_commuter_figure
from blender.assets.people import grip, foot, drivetrain
from blender.assets.riverfront import base_podiums, terrace
from blender.assets.vessels import passenger_boat as passenger_boat


def _boat(scene, wide):
    setup_act_lighting(scene, 5 if wide else 4, enable_volume=False)
    river_night(scene, dusk=not wide)
    start = 150 if wide else 0
    # Water phase is continuous through the cut, including the world-space skyline.
    moving_water(build_huangpu_river((0, 226, 0), 2020, 1024, (1 - start, 300 - start), 1.148, 0.196))
    downtown = build_lujiazui_skyline((-14, 499, 0))
    base_podiums(downtown)
    terrace(downtown, "pudong")
    passing = passenger_boat("PassingFerry", (-134, 243, 0), 0.042, 0.976, phase=start)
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
        ((0.79, 0.141, 2.341), (0.0, 1.11, 1.31), 29, "F9E1BE", 1.486),
        ((1.641, 2.125, 1.911), (0.243, 1.11, 1.351), 24, "9DBCEE", 1.147),
        ((-1.011, 1.938, 2.083), (-0.282, 1.028, 1.478), 17, "FFE0B1", 0.914),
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
    locate(cam, (1, (0.144, -0.364, 1.407)), (82, (0.144, -0.286, 1.441)), (150, (0.131, -0.026, 1.415)))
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
