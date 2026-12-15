"""15 / 16 · Optical registration in the mill, then mechanical registration under the foot."""

import bpy
from math import sin, cos, tau, pi, radians, exp
from mathutils import Vector as V
from random import Random
from blender.core.craft import (
    Batch,
    X,
    Y,
    Z,
    arc,
    cubic,
    pivot,
    lit,
    paint,
    schedule,
    locate,
    aim,
    frame,
)
from blender.core.surfacing import surface, masonry
from blender.core.camera import create_cinema_camera
from blender.core.matchcut import ray_point_from_ndc, save_anchor
from blender.core.scene import damped_step
from blender.core.lighting import add_light, setup_act_lighting
from blender.assets.people import stride
from blender.assets.bike_rider import build_commuter_figure
from blender.assets.streets import sash, lettering


def room():
    brick = masonry("M50 · old mill", "795044", "4B352E", "907463", size=(0.238, 0.086), joint=0.006)
    pine = surface("M50 · dark floor", "665448", "wood", 0.6)
    iron = surface("M50 · I beam", "31414B", "steel", 0.44, 0.45)
    tile = surface("M50 · worked plaster", "A39B87", "lime")
    metal = paint("AE8B5D", 0.35, 0.59)
    b = Batch("M50 · sawtooth bays, winches, gridded tall windows")
    b.box((0, 5, -0.092), (16, 17, 0.161), pine)
    floor = [
        surface("M50 · reused boards " + c, c, "wood", 0.668, scale=0.749)
        for c in ("736350", "645647", "675649", "76604B", "7C6A53")
    ]
    for k in range(70):
        x = -7.96 + 0.2298 * k
        shift = 0.544 * (k % 5)
        for j in range(7):
            y = -2.8 + 2.658 * j + shift
            b.box((x, y, -0.0072), (0.226, 2.652, 0.0142), floor[(j + k * 3) % 5])
            if -0.7 < y < 7.0 and k % 3 != 1:
                for side in (-1, 1):
                    b.rod(
                        (x + side * 0.062, y - 1.28, -0.001),
                        (x + side * 0.062, y - 1.28, 0.00011),
                        0.0031,
                        iron,
                        n=7,
                    )
    b.box((0, 9.13, 3), (15, 0.363, 6.7), brick)
    b.box((0, 4.64, 6.48), (16, 10.5, 0.28), iron)
    for x in (-7, 7):
        b.box((x, 4.551, 3), (0.22, 11, 6.26), brick)
    for x in (-4.1, -2.81, 2.99, 4.39):
        sash(b, (x, 8.896, 2.473), 0, 1.12, 3.989, lit("C7E3F8", 2.63), tile, iron, 3, 9, blind=0.076)
    for j in range(5):
        z = 0.451 + 0.12 * j
        b.box((0, 8.86, z), (9, 0.24, 0.049), iron)
    for x in (-5.03, -1.92, 1.93, 5.17):
        b.box((x, 8.813, 3.143), (0.261, 0.27, 6.32), iron)
        for y in (8.65, 8.95):
            b.box((x, y, 3.14), (0.429, 0.048, 6.33), iron)
    for y in (1.67, 3.76, 5.82, 7.8):
        b.box((0, y, 5.893), (14, 0.116, 0.261), iron)
        b.box((0, y, 5.78), (14, 0.28, 0.055), iron)
        for x in (-4.3, -1.9, 2.37, 4.96):
            b.rod((x, y, 5.82), (x, y, 4.67), 0.012, "302B23", n=6)
            b.lathe(
                (x, y, 4.621),
                [(0.214, 0), (0.207, 0.056), (0.093, 0.159), (0.047, 0.199)],
                iron,
                20,
                cap=True,
            )
            b.ball((x, y, 4.603), 0.044, lit("FFCD85", 6))
    # A discarded belt wheel and the mill's original spindle cabinet.
    for i in range(2):
        p = V((1.193, 8.132 - 0.16 * i, 1.261))
        b.path(arc(p, X * 0.642, Z * 0.642, n=47), 0.044, iron, 8)
        for j in range(8):
            a = j * pi / 4
            b.rod(p, p + V((0.636 * cos(a), 0, 0.636 * sin(a))), 0.026, iron, n=6)
    b.rod((1.193, 7.7, 1.261), (1.193, 8.62, 1.261), 0.078, metal, n=13)
    b.box((-2.6, 7.373, 0.56), (1.62, 0.583, 1.12), pine)
    for i in range(11):
        x = -3.27 + 0.134 * i
        b.rod((x, 7.31, 1.091), (x, 7.31, 1.562), 0.031, metal, n=7)
        b.rod((x, 7.31, 1.151), (x, 7.31, 1.34 + 0.116 * cos(i)), 0.055, "D2BE95", n=14)
    b.build()
    lettering("M 5 0", (-1.095, 8.746, 2.839), 0.441, "BEB6A6")
    lettering("S P I N N I N G    M I L L", (-1.095, 8.738, 2.586), 0.079, "C7BBA4")
    for x in (-3.1, 2.85):
        a = aim(
            add_light(
                "M50 · cold windows",
                "AREA",
                (x, 8.122, 3.018),
                energy=128,
                color_hex="D7EFFF",
                size=2.48,
            ),
            (0, 2.7, 1.56),
        )
        a.visible_glossy = False
    aim(
        add_light(
            "M50 · southlight", "AREA", (-2.75, 1.19, 4.32), energy=261, color_hex="FFF0DB", size=3
        ),
        (0, 3.7, 1.62),
    )
    aim(
        add_light(
            "M50 · textile highlight",
            "AREA",
            (0.91, -0.139, 2.733),
            energy=117,
            color_hex="FFCC94",
            size=1.901,
        ),
        (0, 3, 1.4),
    )


def gallery(scene):
    setup_act_lighting(scene, 3, enable_volume=False)
    for n in scene.world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs["Strength"].default_value = 0.053
    room()
    warp = Batch("M50 · warp and suspended crimps")
    silk = Batch("M50 · anamorphic silk")
    cotton = surface("M50 · cotton cord", "D3C2AE", "silk", 0.63)
    thread = surface("M50 · lacquered silk", "E24727", "silk", 0.33, contrast=0.58)
    bsdf = next(n for n in thread.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (1, 0.029, 0.013, 1)
    bsdf.inputs["Emission Strength"].default_value = 0.19
    gold = paint("D79A50", 0.28, 0.76)
    cam_pt = V((0.35, -0.45, 1.55))
    look = V((0.15, 4.4, 1.62))
    cam, focus = create_cinema_camera("Cam_Shot15", 40, cam_pt, look, 7.1, True, 0.038, 118)
    bpy.context.view_layer.update()
    rng = Random(1515)
    for i in range(219):
        x = rng.uniform(-3.93, 4.07)
        y = rng.uniform(1.83, 7.37)
        dx = rng.uniform(-0.67, 0.36) if i % 4 == 0 else 0.0
        warp.rod((x, y, 5.91), (x + dx, y, 0.0), rng.uniform(0.0011, 0.0033), cotton, n=5)
        if i % 4 == 0:
            z = rng.uniform(0.25, 2.6)
            q = V((x + dx * (1 - z / 5.91), y, z))
            warp.rod(q - Z * 0.024, q + Z * 0.024, 0.0061, gold, n=8)
    n = 38

    def coord(i):
        s = i / n
        return (0.256 + 0.495 * s, 0.396 + 0.267 * (2 * s - 0.91) ** 2 + 0.035 * s)

    # Each short red segment is at a different depth. Its endpoint, NOT its
    # midpoint, must register with the next one. Keep an audit of both endpoints.
    endpoints = []
    for i in range(n):
        z = rng.uniform(2.37, 6.13)
        p = ray_point_from_ndc(scene, cam, *coord(i), z)
        q = ray_point_from_ndc(scene, cam, *coord(i + 1), z)
        endpoints.append([list(p), list(q)])
        r = 0.00334 * z
        for pos in (p, q):
            warp.rod((pos.x, pos.y, 5.82), pos, 0.00169, cotton, n=5)
            warp.rod(pos, (pos.x, pos.y, 0), 0.00169, cotton, n=5)
        last = i == n - 1
        bm = silk if not last else Batch("M50_TrembleRedThread")
        offset = (p + q) * 0.5 if last else V((0, 0, 0))
        a = p - offset
        d = q - offset
        bm.rod(a, d, r, thread, n=11)
        bm.ball(a, r * 1.121, thread, 10)
        v = (d - a).normalized()
        normal = v.cross(Y).normalized()
        for k in range(3):
            t = 0.352 + 0.112 * k
            bm.path(
                arc(a.lerp(d, t), normal * r * 1.027, Y * r * 1.027, n=12),
                r * 0.084,
                gold if k == 1 else thread,
            )
        if last:
            o = bm.build(loc=offset)
            schedule(
                o,
                "location",
                [
                    (f, offset + X * (0.009 * sin((f - 98) * 0.778) * exp(-(f - 98) * 0.086)))
                    for f in range(98, 121)
                ],
            )
    warp.build()
    silk.build()
    a, b = coord(n - 3)
    c, d = coord(n)
    save_anchor("shot15_redline", dict(u0=a, v0=b, u1=c, v1=d, ends=endpoints))
    guest = build_commuter_figure("M50_Visitor", jacket_hex="344657", height=1.739, hair_bun=True)
    for f in range(1, 121):
        u = damped_step(f, 1, 86, overshoot=0)
        dist = 1.123 * u
        bob = -0.027 - 0.019 * cos(4 * pi * dist / (1.11 * guest["s"]))
        guest["root"].location = (-1.517 + dist, 1.323 + 0.06 * u, bob)
        guest["root"].rotation_euler.z = -0.637 + 0.451 * u
        guest["head"].rotation_euler = (-0.095 + 0.093 * u, 0.132 * u, -0.21 * u)
        for ob, field in (
            (guest["root"], "location"),
            (guest["root"], "rotation_euler"),
            (guest["head"], "rotation_euler"),
        ):
            ob.keyframe_insert(data_path=field, frame=f)
        stride(guest, f, dist, bob=bob)
    locate(
        cam,
        (1, cam_pt + V((-1.35, -0.35, -0.06))),
        (82, cam_pt),
        (104, cam_pt),
        (120, cam_pt + V((0.06, 0.18, 0.01))),
    )
    locate(focus, (1, look - X * 0.35), (82, look), (104, look), (120, look + X * 0.05))
    return cam


ANGLE = radians(34)


def seam(s):
    """The two rays meet exactly at the pivot. s is arc length, not x."""
    return V((s, 0, 0)) if s <= 0 else V((s * cos(ANGLE), s * sin(ANGLE), 0))


def needle_pose(f):
    # Advance only during the portion of a cycle where the eye clears the silk.
    if f <= 21:
        k = f - 1
        period = 5
        stroke = -4
    elif f < 66:
        k = 0
        period = 5
        stroke = 0
    else:
        k = min(f - 66, 20)
        period = 4
        stroke = 0
    p = (k % period) / period
    high = 0.5 - 0.5 * cos(tau * p)
    travel = 0.00267 * (stroke + k // period + max(0, min(1, (p - 0.26) / 0.48)))
    z = -0.00223 + 0.0157 * high
    lift = 0.010 * (damped_step(f, 21, 33, overshoot=0) - damped_step(f, 58, 66, overshoot=0))
    rotation = -ANGLE * damped_step(f, 33, 58, overshoot=0)
    return travel, z, lift, rotation


def tailor(scene):
    setup_act_lighting(scene, 3, enable_volume=False)
    for n in scene.world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs["Strength"].default_value = 0.037
    editor = surface("Steel · brushed sole", "BEC4C2", "steel", 0.241, 0.88, scale=5.46, contrast=1.36)
    steel = paint("DFDEDB", 0.125, 0.94)
    brass = paint("D4A656", 0.27, 0.73)
    denim = surface("Silk · indigo twill", "193248", "silk", 0.63, scale=1.86)
    cord = surface("Silk · rolled piping", "CF3021", "silk", 0.332, scale=2.14)
    thread = paint("F38B67", 0.382, 0.024)
    plate = Batch("Needle · throat plate with clearance")
    for k in (-1, 1):
        plate.box((k * 0.1211, 0, -0.00562), (0.238, 0.227, 0.0082), editor)
        plate.box((0, k * 0.059, -0.00562), (0.0041, 0.111, 0.0082), editor)
    engraved = surface("Throat plate · darkened gauge marks", "7A8583", "steel", 0.54, 0.36, scale=7.61)
    for j in range(10):
        z = -0.00151 + 0.000033
        x = -0.0257 - j * 0.00521
        w = 0.0092 if j % 3 == 0 else 0.00649
        plate.rod((x, 0.01984, z), (x, 0.01984 + w, z), 0.000158, engraved, n=6)
        if j in (1, 4, 7):
            plate.rod((x - w * 0.119, 0.0161, z), (x + w * 0.119, 0.0161, z), 0.000149, engraved, n=5)
    plate.build(0.00032)
    cloth = pivot("Fabric_Pivot")
    b = Batch("Tailor · cloth and double welt", cloth)
    # A flat sewing zone and an eased drape farther from the feed dogs.
    rows = []
    for j in range(91):
        y = j * 0.003 - 0.135
        rows.append(
            [
                (
                    i * 0.003 - 0.144,
                    y,
                    0.0023 * sin(i * 0.28 + j * 0.068) * max(0, min(1, (abs(y) - 0.023) / 0.024)),
                )
                for i in range(97)
            ]
        )
    b.rings(rows, denim, loop=False)
    # Small irregular bundles, not an infinitely periodic comb: a 0.38 mm
    # pitch made the rotating twill strobe at scout resolution. The satin
    # glint is broken up in both axes and stays in the cloth's local frame.
    loom = Random(1918)
    ribs = [paint(c, 0.57) for c in ("24425B", "213C52", "203B54", "1C3347")]
    for j in range(-47, 48):
        row = j * 0.000537 + loom.uniform(-0.000091, 0.000091)
        phase = loom.uniform(0, tau)
        thread_path = []
        for k in range(31):
            x = (k - 15) * 0.0062
            y = row + 0.000052 * sin(phase + k * 0.88)
            z = -0.000065 + 0.000026 * cos(k * 0.52 + phase)
            thread_path.append((x, y, z))
        b.path(thread_path, loom.uniform(0.000085, 0.000132), loom.choice(ribs), 6)
    locs = [seam(i * 0.0005) for i in range(-219, 221)]
    b.path([p + Z * 0.001122 for p in locs], 0.00128, cord, 16)
    for j in range(15):
        t = j * tau / 15
        b.path(
            [
                p
                + Z * (0.001122 + 0.00124 * cos(t))
                + ((Y if p.x <= 0 else frame(ANGLE) @ Y) * (0.00124 * sin(t)))
                for p in locs[::2]
            ],
            0.00005,
            "C6412A" if j % 4 else "F17C54",
            4,
        )
    for k in (-1, 1):
        b.path([p + Y * (0.00335 * k) + Z * 0.000153 for p in locs[::4]], 0.000129, "152838", 5)
    b.build()
    for i in range(-35, 5):
        a = seam(0.00267 * i)
        q = seam(0.00267 * (i + 1))
        st = Batch("Welt · stitch " + str(i), cloth)
        st.path(
            cubic(Z * 0.00088, Z * 0.00314, (q - a) + Z * 0.00314, (q - a) + Z * 0.00088, 12),
            0.000133,
            thread,
            6,
        )
        stitch = st.build(loc=a)
        if i >= -4:
            f = 1 + 5 * (5 + i) if i < 0 else 66 + 4 * (i + 1)
            schedule(stitch, "scale", [(f - 2, (0, 0, 0)), (f, (1, 1, 1))], linear=True)
    foot = pivot("PresserFoot_Pivot")
    b = Batch("Tailor · split guide shoes", foot)
    # The underside of each ski has a planar contact patch at Z=0, rounded toe,
    # a raised heel and a glint down each edge. No bridge crosses the eye.
    for k in (-1, 1):
        y = 0.0117 * k
        outline = [
            (-0.0136, 0.0029),
            (-0.0127, 0.0023),
            (-0.0093, 0.00027),
            (-0.0074, 0.00008),
            (0.0098, 0.00008),
            (0.0117, 0.0006),
            (0.011, 0.0038),
            (-0.006, 0.0038),
            (-0.0097, 0.0044),
            (-0.0124, 0.00562),
            (-0.014, 0.00508),
        ]
        b.prism([(x, y - 0.00273, z) for x, z in outline], Y * 0.00546, editor)
        b.beam((0.008, y, 0.00297), (0.0127, y, 0.00797), 0.00495, editor)
        b.rod((0.0071, y, 0.0034), (0.0071, y, 0.00457), 0.00155, steel, n=18)
        b.box((0.0071, y, 0.00454), (0.00231, 0.00041, 0.00014), "26272A", 0.46 * k)
        for j in range(6):
            x = -0.005 + j * 0.00186
            b.rod(
                (x, y - 0.00274 * k, 0.0022),
                (x + 0.00074, y - 0.00274 * k, 0.00282),
                0.000067,
                "68726D",
                n=4,
            )
    b.box((0.0126, 0, 0.00777), (0.0063, 0.0288, 0.0054), editor)
    b.rod((0.01283, 0, 0.0071), (0.01283, 0, 0.111), 0.00354, steel, n=32)
    b.rod((0.01283, 0, 0.01045), (0.01283, 0, 0.01431), 0.00445, brass, n=24)
    b.build(0.00044)
    needle = pivot("Needle_Pivot")
    b = Batch("Tailor · polished needle with eye", needle)
    b.lathe(
        (0, 0, 0),
        [(0.000011, 0.000028), (0.000383, 0.00165), (0.00044, 0.00307), (0.00061, 0.0037)],
        steel,
        20,
        cap=True,
    )
    # Twin ribs of the eye and a taut thread through the slot.
    for k in (-1, 1):
        b.path(
            [(0, 0, 0.00338), (k * 0.00039, 0, 0.00377), (k * 0.00039, 0, 0.00516), (0, 0, 0.00561)],
            0.000193,
            steel,
            8,
        )
    b.rod((0, 0, 0.00538), (0, 0, 0.039), 0.000612, steel, 0.00088, 20)
    b.rod((0, 0, 0.031), (0, 0, 0.116), 0.00248, editor, n=24)
    b.rod((0, 0, 0.0265), (0, 0, 0.032), 0.00351, steel, n=26)
    b.path(
        [
            (-0.003, -0.0024, 0.061),
            (-0.0019, -0.00061, 0.019),
            (-0.00047, -0.00073, 0.00561),
            (0, 0, 0.00453),
            (0, 0.00071, 0.00442),
        ],
        0.000166,
        cord,
        n=7,
    )
    b.build()
    for f in range(1, 91):
        s, z, lift, theta = needle_pose(f)
        needle.location.z = z
        foot.location.z = lift
        cloth.rotation_euler.z = theta
        cloth.location = -(frame(theta) @ seam(s))
        for part in (cloth, foot, needle):
            part.keyframe_insert(data_path="location", frame=f)
        cloth.keyframe_insert(data_path="rotation_euler", frame=f)
    for obj in (cloth, foot, needle):
        for fc in obj.animation_data.action.fcurves:
            for key in fc.keyframe_points:
                key.interpolation = "LINEAR"
    for p, c, e, s in [
        ((-0.069, -0.098, 0.149), "FFF0D5", 0.831, 0.11),
        ((0.042, 0.073, 0.087), "99CDFF", 0.608, 0.082),
        ((0.118, 0.017, 0.064), "FFAF69", 0.39, 0.057),
    ]:
        aim(add_light("Needle · strip light", "AREA", p, energy=e, color_hex=c, size=s), (0, 0, 0.004))
    cam, focus = create_cinema_camera(
        "Cam_Shot16", 100, (-0.081, -0.162, 0.121), (0, 0, 0.0041), 13, True, 0.001, 20
    )
    return cam
