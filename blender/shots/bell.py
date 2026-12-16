"""01 and 29 · The opening is an optical crop from the same camera, not a decal."""

from math import sin, cos, tau, radians
from random import Random
import bpy
from blender.core.craft import (
    Batch,
    pivot,
    V,
    X,
    Y,
    Z,
    arc,
    cubic,
    aim,
    paint,
    lit,
    schedule,
    locate,
)
from blender.core.surfacing import surface
from blender.core.materials import mat_skin_stylized, mat_cotton
from blender.core.lighting import add_light, setup_act_lighting
from blender.core.camera import create_aim_and_focus_rig
from blender.assets.bike_rider import build_commuter_bike
from blender.assets.hands import digit, palm
from blender.assets.landmarks import build_bund_waterfront, build_huangpu_river
from blender.assets.vessels import sightseeing_cruiser
from blender.core.night import bund_at_night, bund_ripples, metric_reach_wave_mesh, quay_bounced_radiance


def _hand(origin):
    """A thumb reaches the real lever; four fingers curl around the right grip.

    All coordinates below are relative to the bell, in metres. The wrist is never
    animated independently of the hand. The sleeve is lofted along the forearm.
    """
    root = pivot("GreySleeve", at=origin)
    skin = mat_skin_stylized("CF936F", "Bell · palm")
    wool = mat_cotton("9FA7A5", "Bell · grey wool", sheen=0.251)
    seam = mat_cotton("677372", "Bell · edge", sheen=0.073)
    p = V((0.077, -0.132, 0.016))
    forearm = pivot("GreySleeve_Roll", root, p)
    schedule(
        forearm,
        "rotation_euler",
        [
            (f, (0, 0, a))
            for f, a in [(1, 0.75), (62, 0.98), (69, 1.24), (72, 1.23), (76, 0.91), (85, 0.0)]
        ],
    )
    b = Batch("GreySleeve · ribbed cuff and gauntlet", forearm)
    wrist = V((0.088, -0.101, -0.014))
    axis = V((0.161, -1, 0.078)).normalized()
    across = axis.cross(Z).normalized()

    def ring(d, r):
        row = []
        for i in range(52):
            a = i * tau / 52
            wave = 0.001 * (sin(11 * a + 5.3 * d) + 0.35 * sin(8 * a))
            row.append(axis * d + (r + wave) * (across * cos(a) + Z * sin(a)))
        return row

    b.rings(
        [
            ring(d, r)
            for d, r in (
                (0, 0.033),
                (0.004, 0.039),
                (0.008, 0.043),
                (0.013, 0.043),
                (0.029, 0.042),
                (0.036, 0.047),
                (0.049, 0.05),
                (0.056, 0.048),
                (0.084, 0.055),
                (0.133, 0.056),
                (0.227, 0.059),
                (0.312, 0.067),
            )
        ],
        wool,
        soft=True,
        cap=True,
    )
    for d, r in ((0.006, 0.042), (0.009, 0.043), (0.032, 0.045)):
        row = ring(d, r)
        b.path(row + [row[0]], 0.00072, seam, n=6)
    for i in range(25):
        row = ring(0.019, 0.043)
        a = row[i * 2]
        b.rod(a, a + axis * 0.011, 0.00049, seam, n=5)
    b.build()
    b = Batch("GreySleeve · palm", root)
    # The grip runs diagonally from (45,-33,-28) to (130,-115,-36) mm.
    grip = V((0.085, -0.074, -0.032))
    tangent = V((0.085, -0.082, -0.008)).normalized()
    cross = Z.cross(tangent).normalized()
    palm(
        b,
        [
            (p + axis * 0.023, 0.026, 0.022),
            (p - axis * 0.006, 0.028, 0.020),
            (wrist - Z * 0.004, 0.029, 0.018),
            (grip - cross * 0.023 + Z * 0.031, 0.038, 0.016),
            (grip - cross * 0.007 + Z * 0.031, 0.038, 0.014),
            (grip + cross * 0.007 + Z * 0.0264, 0.0347, 0.0115),
        ],
        Z,
        skin,
    )
    b.build()
    # Open, slip past the grip, then curl underneath. Translating a closed fist
    # down onto a fixed cylinder would pass all four fingertips through it.
    for k in range(4):
        knuckle = pivot("GreySleeve_Knuckle%d" % k, root, grip + tangent * (k - 1.5) * 0.018 + Z * 0.024)
        b = Batch("GreySleeve · curved finger %d" % k, knuckle)
        u = -Z * 0.024
        radius = 0.0248 - 0.00039 * abs(k - 1)
        v = 0.0087 - 0.00048 * abs(k - 1)
        pts = [u - cross * 0.026 + Z * 0.023, u - cross * 0.006 + Z * 0.025]
        pts += arc(u, cross * radius, Z * radius, 1.602, -1.978, 17)
        digit(
            b,
            [pts[k] for k in (0, 1, 4, 7, 10, 13, 16, 19)],
            [v * 1.09, v * 1.07, v * 0.92, v * 0.81, v * 0.327],
            [v * 1.04, v * 1.00, v * 0.91, v * 0.87, v * 0.21],
            skin,
            cross,
            quality=2,
            nail_color="CC9682",
        )
        b.build()
        schedule(
            knuckle,
            "rotation_euler",
            [
                (f, tuple(tangent * a))
                for f, a in [(1, 0.89), (73, 0.89), (79 + k, 0.53), (85 + k, 0), (90, 0)]
            ],
        )
    joint = pivot("GreySleeve_Thumb", root, (0.058, -0.082, -0.011))
    t = Batch("GreySleeve · taper and nail", joint)
    points = cubic((0, 0, 0), (-0.021, 0.014, 0.005), (-0.021, 0.041, 0.004), (-0.014, 0.057, 0.008), 18)
    digit(
        t,
        [points[k] for k in (0, 4, 8, 12, 15, 18)],
        (0.0164, 0.0152, 0.0128, 0.0115, 0.0034),
        (0.0147, 0.0134, 0.0118, 0.0101, 0.0029),
        skin,
        Z,
        quality=2,
        nail_color="D19F89",
    )
    t.build()
    locate(
        root,
        (1, origin + V((0.266, -0.054, 0.127))),
        (53, origin + V((0.234, -0.033, 0.111))),
        (62, origin + V((0.102, -0.026, 0.083))),
        (70, origin + V((-0.094, -0.023, 0.012))),
        (72, origin + V((-0.093, -0.021, 0.014))),
        (76, origin + V((-0.031, -0.007, 0.081))),
        (81, origin + V((-0.001, 0, 0.009))),
        (85, origin),
        (90, origin),
    )
    schedule(
        joint,
        "rotation_euler",
        [(1, (0.42, 0, -0.64)), (74, (0.42, 0, -0.64)), (83, (0.21, 0, -0.186)), (89, (0, 0, 0))],
    )
    return root


def build_bell_bund_scene(scene, is_opening_shot01):
    setup_act_lighting(scene, 6, enable_volume=False)
    close = is_opening_shot01
    build_bund_waterfront((1.04, -75.2, 1.362), 0, 1.026, 1.11, embankment="near")
    river = build_huangpu_river((0, -41, -0.719), 817, 117, (1, 90), 0.744, 0.24)
    bund_at_night(scene)
    bund_ripples(river)
    # World locations of existing quayside luminaires, not screen positions.
    quay_bounced_radiance(
        river,
        [
            (
                1.04 - 1.026 * x,
                -75.2 - 1.026 * (-25.117 + 0.000039 * x * x + 0.293 * sin(x * 0.028) + 0.56),
                1.362 + 1.026 * (2.87 + 0.22 * cos(j)),
                (0.25, 0.69, 0.29, 0.64, 0.32, 0.53, 0.28, 0.72, 0.35)[j],
            )
            for j, x in enumerate((-113, -83, -56, -24, 4, 39, 63, 109, 135))
        ],
    )
    metric_reach_wave_mesh(river, keep_wake_y=-42.3)
    boat = sightseeing_cruiser("ReflectedFerry", (-24.2, -42.3, -0.719), 0.1324, 0.49)
    schedule(
        boat,
        "location",
        [(1, (-24.2, -42.3, -0.719)), (90, (-6.20, -39.9013, -0.719))],
        linear=True,
    )
    rng = Random(619)
    b = Batch("Quay · reflected lamps")
    shades = [lit(c, s) for c, s in (("FFE0A8", 5.711), ("FF9457", 3.976), ("90CCEE", 3.271))]
    for row in (0, 1, 2):
        for j in range(-10, 11):
            x = (j + 0.33 * row) * 1.984
            y = 8.83 + row * 7.342
            p = V((x, y, rng.uniform(0.621, 2.758)))
            b.ball(p, rng.uniform(0.047, 0.151), rng.choice(shades), n=12)
            b.rod(p, p - Z * 3, 0.027, "112E39", n=5)
    b.box((0, 3.16, 0.144), (26, 0.22, 1.57), surface("Quay · slate", "152839", "stone"))
    b.build()
    bike = build_commuter_bike("HeroBike", paint_hex="203F3C")
    bpy.context.view_layer.update()
    bell = bike["bell"]["root"]
    if close:
        # The artificial raised scratch in the older hero crop is several
        # hundred pixels long here; preserve it only in the wider reveal.
        bike["bell"]["scratch"].hide_render = True
        material = bike["bell"]["dome"].data.materials[0]
        for node in material.node_tree.nodes:
            if node.type == "BUMP":
                node.inputs["Strength"].default_value = 0.00085
            elif node.type == "MAP_RANGE":
                node.inputs["To Min"].default_value = 0.0015
                node.inputs["To Max"].default_value = 0.0042
    origin = V((0, 0, 1.05))
    bike["root"].location = origin - bell.matrix_world.translation
    bell.rotation_euler.x = radians(16)
    # Chrome clamp, turnings, screw slot and thumb pivot. Keep them off the mirror.
    b = Batch("Silver bell · stepped collar and screws", bell)
    silver = paint("DFDACB", 0.174, 0.91)
    dark = paint("263B41", 0.34, 0.75)
    b.lathe(
        (0, 0, 0),
        [
            (0.009, -0.038),
            (0.009, -0.015),
            (0.015, -0.014),
            (0.017, -0.01),
            (0.024, -0.009),
            (0.024, -0.008),
        ],
        dark,
        n=32,
    )
    for z, r in (
        (-0.0067, 0.0246),
        (-0.0018, 0.03031),
        (0.002, 0.02981),
        (0.0311, 0.0037),
    ):
        b.path(arc((0, 0, z), X * r, Y * r, n=60), 0.000418, silver, n=7)
    b.rod((-0.003, 0, 0.0321), (0.003, 0, 0.0321), 0.00039, silver, n=6)
    b.build()
    wrist = _hand(origin)
    # A tiny off-axis bounce card would normally flag the far grip out of this
    # mirror. Limit it to its primary/shadow rays so it cannot bisect the face.
    for part in bike["root"].children_recursive:
        if part.name.endswith(("Handlebars", "Grips", "Saddle")):
            part.visible_glossy = False
    for part in wrist.children_recursive:
        part.visible_glossy = False
    for p, q, w, col, size in [
        ((0.31, -0.265, 1.421), (0, -0.017, 1.047), 6.514, "FFE2B4", 0.27),
        ((-0.276, 0.271, 1.301), (0, 0, 1.05), 2.74, "94C4F2", 0.261),
        ((-0.151, -0.21, 1.21), (0, -0.081, 1.055), 2.14, "F7EBDF", 0.088),
    ]:
        lamp = aim(
            add_light("Quay · station lamp", "AREA", p, energy=w, color_hex=col, size=size),
            q,
        )
        lamp.visible_glossy = False
        lamp.visible_transmission = False
        # The nearby prop-fill panels should expose sleeves and metal edges,
        # not form a tiny white softbox in the centre of the distant view.
        if close:
            lamp.data.specular_factor = 0.0
            lamp.data.transmission_factor = 0.0
    close = is_opening_shot01
    sight = origin + V((0.001, 0, 0.0051))
    cam, look, focus = create_aim_and_focus_rig(
        "Cam_Shot01" if close else "Cam_Shot29",
        269 if close else 34,
        origin + V((-0.004, -0.226, 0.026)),
        sight,
        origin + V((0.001, -0.018, 0.011)),
        46 if close else 12.8,
        0.002,
        1570,
    )
    if close:
        cam.data.dof.use_dof = False
    else:
        cam.data.shift_x = 0.184
        cam.data.shift_y = -0.024
    locate(
        cam,
        (1, origin + V((-0.004, -0.226, 0.026))),
        (56, origin + V((0.004, -0.221, 0.024))),
        (90, origin + V((0.007, -0.216, 0.023))),
    )
    return cam


def build_shot_29(scene):
    return build_bell_bund_scene(scene, False)
