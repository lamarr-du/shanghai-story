"""19 · A tracking shot through riveted girders, matching a stone column on the cut."""

from math import sin, pi
from random import Random
from blender.core.craft import X, Y, Z, V, Batch, paint, lit, aim, schedule, locate
from blender.core.surfacing import surface
from blender.core.camera import create_cinema_camera
from blender.core.lighting import add_light, setup_act_lighting
from blender.assets.streets import street_lamp, city_block
from blender.assets.landmarks import build_huangpu_river
from blender.assets.rolling import push


def bridge(scene):
    setup_act_lighting(scene, 4, enable_volume=False)
    add_light(
        "Last light over Suzhou Creek",
        "SUN",
        location=(0, 0, 20),
        rotation_deg=(77, 0, 132),
        energy=3.1,
        color_hex="FFC088",
        size=2,
    )
    build_huangpu_river((0, 123, -6.1), 840, 405, (1, 120), 1.34, 0.287)
    iron = surface("Bridge · chalked steel", "526370", "paint", 0.43, 0.45)
    flange = surface("Bridge · edge wear", "728594", "steel", 0.49, 0.57)
    rivet = paint("A4AAA7", 0.34, 0.58)
    dark = surface("Bridge · cables", "26353D", "paint", 0.39, 0.61)
    amber = lit("FFC778", 5)
    ox = surface(
        "Bridge · red primer exposed at edges",
        "735B4D",
        "steel",
        0.699,
        0.287,
        scale=1.87,
        contrast=0.74,
    )
    rng = Random(1907)
    # 3.60 m timber footway on the far side of the two principal trusses.
    b = Batch("Waibaidu · sun-bleached timber, heel guard and face rail")
    wood = [
        surface("Bridge · hardwood " + str(i), c, "wood", 0.62, scale=0.72)
        for i, c in enumerate(("756047", "99704F", "71563C", "7F6048"))
    ]
    for j in range(144):
        x = -6 + j * 0.157
        b.box((x, -0.49, -0.046), (0.154, 3.60, 0.092), rng.choice(wood))
        for y in (-2.14, -1.14, 0.19, 1.12):
            b.rod((x, y, -0.004), (x, y, 0.0023), 0.009, iron, n=6)
    b.box((4, -0.48, -0.23), (23, 3.62, 0.28), iron)
    b.box((4, -9.21, -0.23), (23, 14.0, 0.41), dark)
    for j in range(11):
        x = -6.11 + j * 2.211
        b.box((x, 1.181, 0.563), (0.093, 0.091, 1.126), iron)
        b.box((x, 1.181, 0.124), (0.146, 0.133, 0.248), flange)
        b.box((x, 1.181, 1.096), (0.142, 0.133, 0.096), flange)
        if j % 3 == 1:
            street_lamp(b, (x, 1.172, 0), 3.65, night=True)
            aim(
                add_light(
                    "Bridge · warm pools",
                    "AREA",
                    (x, 1, 3.16),
                    energy=62,
                    color_hex="FFD593",
                    size=0.67,
                ),
                (x, 0.1, 0),
            )
        for k in range(1, 16):
            xx = x + k * 2.211 / 16
            b.rod((xx, 1.178, 0.175), (xx, 1.178, 0.914), 0.012, iron, n=6)
            if k % 2:
                b.rod((xx - 0.045, 1.178, 0.642), (xx + 0.045, 1.178, 0.775), 0.009, flange, n=5)
    for z in (0.146, 0.891, 1.114):
        b.box((5, 1.171, z), (23, 0.078, 0.049), iron)
    b.rod((-7, 1.164, 1.144), (16, 1.164, 1.144), 0.035, flange, n=10)
    b.build(0.0028, 1)
    b = Batch("Waibaidu · riveted built-up girders")
    # Closed portals are placed at the first, middle and end occlusions. The last
    # upright passes unusually close to the lens to fill the screen for the cut.
    for j in range(-2, 6):
        x = 0.801 + j * 3.04
        a = V((x, -2.295, -0.194))
        c = a + X * 3.04
        h = 5.48 + 0.44 * sin(j * 0.475)
        top = a + Z * h
        b.beam(a, top, 0.249, iron, 0.281)
        for side in (-1, 1):
            b.box((x, -2.295 + 0.141 * side, h * 0.5 - 0.194), (0.347, 0.041, h), flange)
        for jz in range(40):
            for k in (-1, 1):
                z = jz * 0.139
                p = V((x + 0.106 * k, -2.459, z))
                b.rod(p + Y * 0.009, p - Y * 0.002, 0.026, ox if (jz + j) % 7 == 0 else flange, n=9)
                b.ball(p - Y * 0.007, (0.018, 0.011, 0.018), rivet, 9, 5)
                if jz % 4 == 0:
                    b.path(
                        [
                            p + V((0.026, -0.026, -0.017)),
                            p + V((0.024, -0.026, -0.039)),
                            p + V((0.018, -0.025, -0.059)),
                        ],
                        0.00156,
                        ox,
                        n=5,
                    )
        # Web member flanked by two angles; cross plates are independent of it.
        p = a + X * 0.056 + Z * 0.228
        q = c - X * 0.056 + Z * (h - 0.021)
        n = (q - p).normalized().cross(Y)
        b.beam(p, q, 0.114, iron, 0.089)
        for sign in (-1, 1):
            b.beam(p + sign * 0.079 * n, q + sign * 0.079 * n, 0.041, flange, 0.148)
        for i in range(2, 37):
            pt = p.lerp(q, i / 37)
            b.ball(pt - Y * 0.069, (0.015, 0.013, 0.015), rivet, 7, 4)
        b.prism(
            [
                (x - 0.203, -2.486, -0.071),
                (x + 0.571, -2.486, -0.071),
                (x + 0.449, -2.486, 0.46),
                (x + 0.146, -2.486, 0.922),
                (x - 0.203, -2.486, 0.86),
            ],
            Y * 0.028,
            iron,
        )
        b.box((x + 1.52, -2.295, 0.012), (3.04, 0.248, 0.194), flange)
        b.box((x + 1.52, -2.475, 0.133), (3.04, 0.037, 0.017), amber)
    b.build()
    banks = Batch("Suzhou Creek · old city at dusk")
    for i in range(19):
        city_block(
            banks,
            (-206 + 22 * i, 162 + rng.random() * 6, -6),
            6,
            rng.randrange(3, 9),
            1920 + i,
            night=True,
        )
        for k in range(6):
            banks.ball((-206 + i * 22 + k * 3.65, 157, -2.8), 0.24, lit("FFBD6E", 6))
    banks.box((0, 157, -4.85), (428, 5, 3.6), dark)
    banks.rod((-214, 153, -3.33), (214, 153, -3.33), 0.122, amber, n=6)
    banks.build()
    disc = Batch("Sunset · last disc above Suzhou Creek")
    disc.ball((56, 203, 14.6), 4.9, lit("FFAA63", 4.1), 36)
    disc.build(shadow=False)
    travel = 6.91
    seq = [travel * j / 119 for j in range(120)]
    push("Bridge", seq, x=-0.141, y=-0.159, yaw=-pi / 2)
    # The soft source tracks beside the subject as bounced light from the water.
    key = aim(
        add_light(
            "Bridge · mobile bounce",
            "AREA",
            (1.466, -1.576, 2.72),
            energy=83,
            color_hex="FFE8C2",
            size=2.14,
        ),
        (0, 0, 0.94),
    )
    schedule(key, "location", [(1, key.location.copy()), (120, key.location + X * travel)], linear=True)
    rim = aim(
        add_light(
            "Bridge · rim", "AREA", (-1.527, 1.251, 2.1), energy=94, color_hex="FF9D5C", size=1.72
        ),
        (0, 0, 1.14),
    )
    schedule(rim, "location", [(1, rim.location.copy()), (120, rim.location + X * travel)], linear=True)
    cam, look = create_cinema_camera(
        "Cam_Shot19", 32, (-0.216, -3.617, 1.178), (0.106, 0.17, 0.963), 5.6, True, 0.029, 500
    )
    locate(
        cam,
        (1, (-0.216, -3.617, 1.178)),
        (56, (3.229, -3.781, 1.021)),
        (91, (5.477, -3.59, 1.116)),
        (113, (6.623, -2.89, 1.111)),
        (120, (6.881, -2.625, 1.097)),
    )
    schedule(look, "location", [(1, (0.107, 0.172, 0.884)), (120, (6.996, 0.142, 0.92))], linear=True)
    return cam
