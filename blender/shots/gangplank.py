"""21 / 24 · Two landings of the same ferry; one contact model, opposite surroundings."""

from math import pi
from blender.core.craft import Batch, aim, paint, lit, schedule, locate, V, X, Y, Z, arc
from blender.core.surfacing import surface, masonry
from blender.core.lighting import setup_act_lighting, add_light
from blender.core.camera import create_cinema_camera
from blender.core.scene import damped_step
from blender.assets.rolling import push, HALF, EDGE, RISE, L
from blender.assets.streets import city_block, street_lamp
from blender.assets.landmarks import build_huangpu_river


def track(t):
    """The score plays its two steel contacts at 1.000 and 1.750 seconds.
    Integrating a linear rolloff in speed after 2.02s brings the bike to rest."""
    v = L / 0.75
    brake = max(0.0, min(0.86, t - 2.02))
    return -0.5 * L + v * (min(2.02, t) - 1 + brake * (1 - brake / 1.72))


def _deck(land):
    direction = -1 if land else 1
    b = Batch("Gangplank · zinc footplate and bevelled hinge")
    iron = surface("Ferry · folded steel", "6C7477", "steel", 0.381, 0.661)
    deck = surface("Ferry · marine grey", "334553", "paint", 0.421, 0.34)
    white = surface("Ferry · white enamel", "BFCBCC", "paint", 0.326, 0.327)
    stripe = surface("Ferry · abraded ochre", "EAB142", "paint", 0.465, 0.281)
    steel = paint("A5ADB3", 0.296, 0.796)
    guard = surface("Ferry · rubbed rail", "2D5454", "paint", 0.378, 0.482)
    stone = masonry(
        "Ferry · wet andesite",
        "666766",
        "424F59",
        "343B43",
        size=(0.641, 0.382),
        joint=0.008,
        vertical=False,
        relief=0.004,
        rough=0.39,
    )
    b.box((0, direction * 4, -0.161), (7.21, 8, 0.322), deck)
    b.box((0, -direction * 4, -0.19), (7.24, 8, 0.38), stone)
    # The same section is used by the rolling-circle solver in assets/rolling.py.
    b.prism(
        [
            (-3.5, -EDGE, 0),
            (-3.5, -HALF, RISE),
            (-3.5, HALF, RISE),
            (-3.5, EDGE, 0),
            (-3.5, EDGE, -0.006),
            (-3.5, -EDGE, -0.006),
        ],
        X * 7,
        stripe,
    )
    for j in range(-30, 31):
        x = j * 0.112
        if j % 3 == 0:
            b.rod((x, -0.054, RISE), (x, -0.054, RISE + 0.0034), 0.014, steel, n=8)
            b.rod((x, 0.054, RISE), (x, 0.054, RISE + 0.0034), 0.014, steel, n=8)
            b.box((x, 0.054, RISE + 0.0036), (0.021, 0.0024, 0.0007), deck)
        for k in (-1, 1):
            b.box((x, k * 0.113, 0.0212), (0.088, 0.019, 0.001), deck, (k * -0.226, 0, 0.314))
    for k in (-1, 1):
        b.box((k * 1.798, 0, 0.001), (0.091, 13, 0.002), stripe)
        for x in (0.39, 1.021, 1.632):
            for i in range(36):
                y = direction * (0.303 + i * 0.125)
                b.box((k * x, y, 0.002), (0.062, 0.034, 0.003), iron, (0, 0, k * (-1) ** i * 0.65))
        for j in range(-6, 7):
            p = V((k * 3.082, j * 1.32, 0))
            b.rod(p, p + Z * 1.17, 0.041, white, n=12)
            b.rod(p, p + Z * 0.179, 0.077, guard, n=10)
            if j % 3 == 0:
                b.rod(p + Z * 0.66, p + Z * 0.838, 0.045, stripe, n=10)
        for z in (0.459, 0.825, 1.134):
            b.rod((3.082 * k, -8, z), (3.082 * k, 8, z), 0.036 if z < 1 else 0.049, guard, n=11)
        p = V((3.09 * k, direction * 1.741, 0.551))
        for j in range(8):
            b.path(
                arc(p, Y * 0.32, Z * 0.32, j * pi * 0.25, (j + 1) * pi * 0.25, 9),
                0.054,
                "F3EAD2" if j % 2 else "CE5229",
                9,
            )
        b.path(arc(p, Y * 0.391, Z * 0.391, n=46), 0.009, "C7A480", 6)
    b.build()
    shore = Batch("Dongchang / Fuxing piers · row of lamps")
    for i in range(-7, 8):
        x = -63 - 5 * (i % 2)
        city_block(shore, (x, i * 17, -1), 5, 3 + (i * 17) % 6, seed=318 + i, yaw=pi / 2, night=True)
        street_lamp(shore, (-5.19, i * 3 + 1.41, -0.09), 3.696, 0.75, night=True)
        for j in range(4):
            p = V((-14.9, 11.31 * i + 2.6 * j, 1.077))
            shore.rod(p - Z * 1.12, p, 0.034, guard, n=7)
            shore.ball(p, 0.093, lit("F4AC69", 6), 12)
    # A low sodium guide light stands directly behind the rotating spokes in 24.
    p = V((-3.02, 0.704, 0.541))
    shore.rod(p - Z * 0.57, p, 0.048, guard, n=10)
    shore.ball(p, 0.144, lit("FFDD81", 17), 22)
    shore.box((-11.9, 0, -0.621), (15.4, 54, 1), stone)
    shore.build()
    build_huangpu_river((-14, 0, -0.839), 194, 245, (1, 90))
    for p, q, w, c, size in [
        ((0.913, -1.48, 2.892), (0, 0, 0), 161, "F4C581", 1.83),
        ((-2.13, 0.89, 1.93), (0, 0.4, 0.28), 139, "87B2E1", 1.263),
        ((1.943, 2.672, 2.381), (-1, 2, 1.378), 173, "FFD09C", 1.97),
    ]:
        aim(add_light("Landing · reflected light", "AREA", p, energy=w, color_hex=c, size=size), q)


def boarding(scene):
    setup_act_lighting(scene, 4, enable_volume=False)
    _deck(False)
    centres = [track(f / 30) for f in range(90)]
    push("Board", centres, seam=True)
    # Stagger centres to leave a bicycle's length throughout the approach.
    _, friend = push("Market", [d + 2.334 for d in centres], x=-0.608, seam=True, bag=True)
    head = friend["head"]
    for f in range(1, 91):
        turn = damped_step(f, 43, 67, overshoot=0.031)
        head.rotation_euler = (-0.032 - 0.077 * turn, 0, -1.46 * turn)
        head.keyframe_insert(data_path="rotation_euler", frame=f)
    cam, focus = create_cinema_camera(
        "Cam_Shot21", 45, (1.745, -2.316, 0.548), (0, -1.402, 0.494), 4.86, True, 0.05, 390
    )
    locate(
        cam,
        (1, (1.745, -2.316, 0.548)),
        (31, (1.724, -0.657, 0.547)),
        (54, (1.839, 0.02, 0.498)),
        (68, (2.036, 0.473, 0.643)),
        (90, (2.347, 0.601, 0.93)),
    )
    locate(
        focus,
        (1, (0, -1.402, 0.494)),
        (31, (0, -0.074, 0.391)),
        (54, (0, 0.129, 0.361)),
        (66, (0, 1.43, 0.712)),
        (83, (-0.641, 3.123, 1.206)),
        (90, (-0.704, 3.268, 1.269)),
    )
    return cam


def landing(scene):
    setup_act_lighting(scene, 5, enable_volume=False)
    _deck(True)
    centres = [track(f / 30) for f in range(90)]
    push("Landing", centres, seam=True)
    cam, focus = create_cinema_camera(
        "Cam_Shot24", 64, (2.44, -1.413, 0.454), (0, -1.413, 0.351), 4.01, True, 0.03, 371
    )
    d = centres[0] + 0.53
    schedule(
        cam,
        "location",
        [
            (1, (2.44, d - 0.154, 0.452)),
            (60, (2.257, centres[59] + 0.53 - 0.155, 0.323)),
            (90, (2.13, 1.381, 0.321)),
        ],
        linear=True,
    )
    schedule(
        focus,
        "location",
        [(1, (0, d, 0.366)), (60, (0, centres[59] + 0.53, 0.359)), (90, (0, 1.609, 0.344))],
        linear=True,
    )
    return cam
