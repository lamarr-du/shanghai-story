"""26–28 · Through the oculus, along the glass, then down to the ferry again."""

from math import tau, pi, sin, cos, radians
from random import Random
from blender.core.craft import Batch, X, Y, Z, V, arc, frame, paint, lit, locate, aim, schedule
from blender.core.surfacing import surface
from blender.core.lighting import add_light, setup_act_lighting
from blender.core.night import river_night, moving_water, humid_basin
from blender.core.camera import create_cinema_camera
from blender.assets.landmarks import (
    build_astronomy_museum,
    build_lujiazui_skyline,
    build_bund_waterfront,
    build_huangpu_river,
)
from .crossing import passenger_boat
from blender.assets.puxi import west_bank
from blender.assets.riverfront import terrace, bend_background, harbour_landings


def museum(scene):
    setup_act_lighting(scene, 5, enable_volume=False)
    root = build_astronomy_museum()
    b = Batch("Museum · individually panelled soffit and recessed reveal", root)
    graphite = paint("16283A", 0.424, 0.568)
    satin = [
        surface("Museum · brushed " + c, c, "steel", 0.315, 0.526, scale=0.52, contrast=0.414)
        for c in ("B4BFCD", "BAC7D2", "B8C5CF", "AEBFCC")
    ]
    steel = paint("5B7184", 0.316, 0.722)
    point = lit("FFE3AD", 2.46)
    strip = lit("D5EFFF", 1.743)
    rng = Random(2626)

    def ring(a, t):
        r = 9.246 + (15.8 * (1 + 0.85 * (0.5 + 0.5 * cos(a - radians(215))) ** 2) - 9.246) * t
        return V((r * cos(a), r * sin(a), 13.264 + 1.8 * t * sin(a - 0.6)))

    for i in range(96):
        a = i * tau / 96
        c = (i + 1) * tau / 96
        p = ring(a, 0)
        q = ring(c, 0)
        for k in range(6):
            t0 = (k + 0.013) / 6
            t1 = (k + 0.987) / 6
            b.poly(
                [
                    ring(a + 0.00051, t0),
                    ring(a + 0.00051, t1),
                    ring(c - 0.00051, t1),
                    ring(c - 0.00051, t0),
                ],
                rng.choice(satin),
            )
            if k == 1 or k == 4:
                b.rod(ring(a, t1) - Z * 0.007, ring(c, t1) - Z * 0.007, 0.018, graphite, n=5)
        b.rod(p, ring(a, 1), 0.013, graphite, n=5)
        b.rod(p - Z * 0.052, q - Z * 0.052, 0.128, steel, n=7)
        b.rod(p + Z * 0.901, q + Z * 0.901, 0.081, strip, n=7)
        for z in (0.428, 1.724, 2.276):
            b.rod(p + Z * z, q + Z * z, 0.119, steel, n=7)
        if i % 3 == 0:
            d = V((cos(a), sin(a), 0))
            b.rod(p - d * 0.132, p - d * 0.132 + Z * 2.291, 0.033, graphite, n=6)
            b.ball(ring(a + 0.032, 0.223) - Z * 0.084, (0.089, 0.089, 0.028), point, n=9)
        if i % 4 == 2:
            q0 = ring(a + 0.006, 0.337) - Z * 0.025
            q1 = ring(c - 0.006, 0.337) - Z * 0.031
            b.rod(q0, q1, 0.027, graphite, n=6)
            for f in (0.13, 0.81):
                base = q0.lerp(q1, f)
                b.rod(base, base - Z * 0.034, 0.019, steel, n=8)
        if i % 7 == 0:
            for k in range(4):
                p0 = ring(a + k * 0.008 + 0.012, 0.566) - Z * 0.031
                p1 = ring(a + k * 0.008 + 0.012, 0.601) - Z * 0.031
                b.rod(p0, p1, 0.016, graphite, n=6)
        if i % 4 == 1:
            b.rod(ring(a, 0.812), ring(c, 0.812), 0.035, strip, n=5)
    for z in (3.34, 6.77, 10.46, 12.913):
        b.path(arc((0, 0, z), X * 14.056, Y * 14.056, radians(105), radians(300), 44), 0.089, steel, n=6)
    for i in range(27):
        a = radians(106.81 + i * 7.136)
        d = V((cos(a), sin(a), 0))
        b.rod(d * 14.043, d * 14.043 + Z * 13.171, 0.066, satin[0], n=6)
        if i % 3 == 0:
            b.rod(d * 13.938 + Z * 9.3, d * 11.41 + Z * 13.221, 0.113, steel, n=8)
    b.build()
    sky = Batch("Museum · sky beyond the cantilever")
    for i in range(157):
        q = V((rng.uniform(-328, 335), rng.uniform(-230, 230), rng.uniform(301, 376)))
        sky.ball(q, rng.uniform(0.129, 0.58), lit("E2F0FF", rng.choice((2.4, 4.6, 7.2))), 7, 4)
    sky.build(shadow=False)
    star = Batch("GuidingStar")
    star.ball((0, 0, 0), 1.223, lit("FFF7DA", 14), 14, 7)
    for d in (X, Y):
        star.rod(-d * 3.487, d * 3.487, 0.149, lit("FFDDA0", 7.52), n=6)
    star.build(loc=(88, -22, 319), shadow=False)
    for p, q, w, c, s in [
        ((-8, -6, 1.5), (-8, -5, 13), 926, "C9DBF1", 5.3),
        ((8.71, 4.199, 1.5), (8.71, 6, 14), 721, "FFE6BC", 4.772),
        ((-3.77, 6.249, 2.31), (-2.9, 9.51, 13), 487, "8DACDF", 4.105),
    ]:
        aim(add_light("Museum · uplight", "AREA", p, energy=w, color_hex=c, size=s), q)
    # TRACK_TO becomes singular at the zenith. A fixed roll is essential on this slider.
    cam, look = create_cinema_camera(
        "Cam_Shot26", 12.5, (0, 0, 1.651), (0, 0, 14.6), 8, False, 0.075, 1050, False
    )
    cam.rotation_euler = (pi, 0, 0)
    locate(cam, (1, (0, 0, 1.651)), (76, (3.519, -0.227, 1.763)), (120, (5.412, -0.452, 1.784)))
    schedule(cam.data, "lens", [(1, 12.5), (120, 15.1)])
    return cam


def _distant(b, at, heading, seed=325, taper=1.0):
    """Three rows of roof families; plate and glass are separated by street gaps."""
    from blender.assets.urban import palette, building

    rng = Random(seed)
    r = frame(heading)
    muted = palette("puxi", 2)
    sidx = 0
    for row in range(3):
        x = -925 + rng.uniform(-32, 21)
        while x < 955:
            span = rng.uniform(28, 59)
            px, py, _ = V(at) + r @ V((x, row * 61 + rng.uniform(-13, 17), 0))
            height = rng.choice((15, 24, 28, 36, 45, 54, 73, 84, 112)) * rng.uniform(0.69, 1.23)
            height *= taper
            if (sidx + row) % 7 in (3, 6):
                height *= 0.63
            if (sidx + row) % 11 != 5:
                spec = (px, py, span * rng.uniform(0.72, 0.91), rng.uniform(20, 41), height)
                building(
                    b,
                    rng.randrange(1000000),
                    spec,
                    muted,
                    yaw=heading + rng.uniform(-0.16, 0.15),
                    typ=rng.choice((0, 1, 1, 2, 3, 4, 4, 5, 6, 7)),
                    depth=2,
                )
            x += span
            sidx += 1
    b.box(V(at) + r @ V((0, 75, -0.41)), (1896, 214, 1.42), muted[1][0], r)


def climb(scene):
    setup_act_lighting(scene, 5, enable_volume=False, elevated=True)
    river_night(scene, aerial=True)
    moving_water(build_huangpu_river((0, -182, 0), 2260, 590, (1, 120), 0.461, 0.197), aerial=True)
    build_lujiazui_skyline((0, 0, 0))
    west_bank(build_bund_waterfront((-40, -389, 0), 0, night_boost=1.04))
    humid_basin(
        "Tower · dry upper and humid lower city air",
        (0, -247, 154),
        (2680, 1600, 323),
        density=0.00028,
        spread=247,
    )
    b = Batch("Tower · the far bank")
    _distant(b, (0, -587, 0), pi)
    b.build()
    cam, look = create_cinema_camera(
        "Cam_Shot27", 32, (83, 61, 163), (84, 26, 169), 8, False, 0.05, 2500
    )
    locate(cam, (1, (83, 61, 163)), (38, (70, 85, 192)), (77, (73, 137, 226)), (120, (87, 202, 265)))
    locate(look, (1, (84, 26, 169)), (38, (80, 24, 197)), (77, (85, 21, 204)), (120, (78, 11, 169)))
    return cam


def bend(scene):
    setup_act_lighting(scene, 5, enable_volume=False, elevated=True)
    river_night(scene, aerial=True)
    moving_water(
        build_huangpu_river((0, 243, 0), 2280, 1616, (1, 120), 0.474, 0.418),
        aerial=True,
    )
    west = build_bund_waterfront((-223, 258, 0), -111, 1.264, 1.097, embankment=True)
    west_bank(west)
    terrace(west, "puxi")
    harbour_landings(west, "puxi")
    humid_basin(
        "Huangpu · falloff through river-air volume",
        (3, 440, 165),
        (2570, 1980, 354),
        density=0.00042,
        spread=284,
    )
    east = build_lujiazui_skyline((214, 342, 0), -69, 0.968)
    terrace(east, "pudong")
    harbour_landings(east, "pudong")
    bend_background()
    b = Batch("Huangpu · last bend")
    _distant(b, (0, 861, 0), 0.196)
    _distant(b, (-147, 1164, 0), 0.13, 851, taper=0.69)
    _distant(b, (-698, 246, 0), pi / 2, 716)
    _distant(b, (727, 197, 0), -pi / 2, 235)
    b.build()
    boat = passenger_boat("GrandBendFerry", (-41, 156, 0), 0.40, 1.327)
    schedule(
        boat, "location", [(1, (-41, 156, 0)), (120, (29, 185.59, 0))], linear=True
    )
    for i, (x, y, angle) in enumerate(
        ((-71, 353, 2.03), (27, 512, -0.84), (-105, 73, 1.32))
    ):
        q = V((x, y, 0))
        other = passenger_boat(
            "Huangpu · service launch " + str(i),
            q,
            angle,
            0.42 + i * 0.105,
            role="launch",
        )
        dest = q + V((cos(angle), sin(angle), 0)) * (28 + 2.12 * i)
        schedule(other, "location", [(1, q), (120, dest)], linear=True)
    cam, look = create_cinema_camera(
        "Cam_Shot28", 24, (-7, -392, 212), (10, 289, 91), 8, False, 0.132, 3820
    )
    schedule(
        cam, "location", [(1, (-7, -392, 212)), (120, (-14, -513, 248))], linear=True
    )
    schedule(look, "location", [(1, (10, 289, 91)), (120, (23, 307, 79))], linear=True)
    return cam
