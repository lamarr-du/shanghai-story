"""People with tailored silhouettes and analytic two-link walking/riding motion.

Characters face +Y. The root is on the floor, not at the waist. Every person uses
the same rest pose in metres; height is a *single* root scale. Poses are baked to
ordinary Blender keys. No runtime drivers, scene callbacks, or external rigs.
"""

from __future__ import annotations
from math import sin, cos, pi, tau, sqrt, radians, exp
from mathutils import Vector as V, Euler, Quaternion
from blender.core.craft import Batch, pivot, X, Y, Z, arc, cubic, paint, lit, schedule
from blender.core.scene import ensure_collection, damped_step
from blender.core.materials import mat_cotton, mat_leather, mat_skin_stylized, mat_silk_vermilion
from .portrait import portrait
from .hands import hand as hand
from .tailor import boot as boot_mesh, lapels, stitch


def _loft(b, profile, mat, fold=0.0, n=32):
    """Rows are height, half-width, half-depth, optional centre offsets in Y and X."""
    paths = []
    for row in profile:
        paths.append((*row, *(0.0 for _ in range(5 - len(row)))))
    rows = []
    for k in range((len(paths) - 1) * 3 + 1):
        i = min(len(paths) - 2, k // 3)
        u = k / 3 - i
        a, c = paths[i], paths[i + 1]
        z = a[0] * (1 - u) + c[0] * u
        prev = paths[max(0, i - 1)]
        nxt = paths[min(len(paths) - 1, i + 2)]
        v = [
            (2 * u**3 - 3 * u**2 + 1) * a[j]
            + (-2 * u**3 + 3 * u**2) * c[j]
            + 0.5 * (u**3 - 2 * u**2 + u) * (c[j] - prev[j])
            + 0.5 * (u**3 - u**2) * (nxt[j] - a[j])
            for j in (1, 2, 3, 4)
        ]
        x, y, off, off_x = v
        section = []
        for j in range(n):
            t = tau * j / n
            ripple = fold * (
                sin(7 * t + z * 15.95) + 0.52 * cos(13 * t - z * 7.15) + 0.349 * sin(5 * t + z * 32.6)
            )
            # Structural folds collect at the hem, curved elbow and tailored waist.
            if fold and (paths[-1][0] - paths[0][0]) > 0.14:
                t0 = (z - paths[0][0]) / (paths[-1][0] - paths[0][0])
                ripple += (
                    fold
                    * 1.733
                    * sin(27 * t0 + 1.497 * sin(2 * t) + 0.454 * cos(t))
                    * exp(-(((t0 - 0.219) / 0.169) ** 2))
                )
                ripple += (
                    fold * 0.739 * cos(32 * t0 - 1.52 * cos(4 * t)) * exp(-(((t0 - 0.85) / 0.231) ** 2))
                )
            section.append(((x + ripple) * cos(t) + off_x, (y + ripple) * sin(t) + off, z))
        rows.append(section)
    b.rings(rows, mat, cap=True)


def build_person(
    name, jacket_hex, pants_hex, hair_hex, cap, cap_hex, hair_bun, height, location, rotation_z_deg, col
):
    col = col or ensure_collection("Characters")
    hero = name == "Zhangyuan_Hero"
    friend = name == "Zhangyuan_Companion"
    riding = name.endswith("Rider") or "Wukang" in name
    tailored = hero or friend or hair_bun
    s = height / 1.72
    root = pivot(name + "_Root", None, location, col, radians(rotation_z_deg))
    root.scale = (s,) * 3
    torso = pivot(name + "_Torso", root, (0, 0, 0.895), col)
    head = pivot(name + "_Head", torso, (0, 0.011, 0.528 if tailored else 0.54), col)
    jacket = mat_cotton(jacket_hex, name="Jacket_" + name, sheen=0.31)
    lining = mat_cotton("273644" if not friend else "77563B", name="Binding_" + name, sheen=0.19)
    trouser = mat_cotton(pants_hex, name="Trousers_" + name, sheen=0.22)
    shoe = mat_leather("583933" if tailored else "372F2B", name="Brogues_" + name)
    shade = "EAB48F" if tailored else "CD9271"
    skin = mat_skin_stylized(shade, name="Skin_" + name)
    radius = 0.19 if tailored else 0.211
    b = Batch(name + " · fitted coat", torso, col)
    profile = [
        (-0.087, 0.169, 0.116),
        (-0.074, 0.172, 0.116),
        (-0.017, 0.158, 0.102),
        (0.028, 0.148, 0.097),
        (0.115, 0.137 if tailored else 0.16, 0.094),
        (0.19, 0.14 if tailored else 0.16, 0.096),
        (0.28, 0.163, 0.113, 0.009),
        (0.335, 0.175, 0.119, 0.011),
        (0.391, radius, 0.106, 0.003),
        (0.413, radius * 1.026, 0.108),
        (0.432, radius * 0.99, 0.105),
        (0.448, radius * 0.907, 0.099),
        (0.463, radius * 0.761, 0.091),
        (0.476, 0.113, 0.083),
        (0.487, 0.090, 0.079),
        (0.493, 0.069, 0.07),
    ]
    _loft(b, profile, jacket, 0.003591 if tailored else 0.00349, 48)
    piping = mat_silk_vermilion("C6372E", name="Vermilion_bound_edge") if hero else lining
    brass = paint("C69958", 0.24, 0.72)
    thread = mat_cotton(
        "B16A57" if hero else ("A89575" if friend else "647075"), name="Thread_" + name, sheen=0.231
    )
    lapels(b, piping, thread, jacket, lining, hero)
    # Crisp center placket, five loop fasteners, stitched pockets, a centre-back seam.
    for sign in (-1, 1):
        seam = [(sign * 0.009, ry + (off[0] if off else 0) + 0.003, z) for z, _, ry, *off in profile]
        b.path(seam, 0.0017, piping if hero and sign == 1 else lining, 6)
        if hero or tailored or name.startswith("FerryCommuter"):
            stitch(
                b,
                [V(x) + V((sign * 0.0027, 0.00144, 0.0022)) for x in seam],
                thread,
                0.0069,
                0.694,
                0.00054,
            )
        b.path(
            [(sign * 0.055, 0.093, 0.073), (sign * 0.085, 0.081, 0.061), (sign * 0.127, 0.069, 0.043)],
            0.004,
            lining,
            6,
        )
        b.path(
            [
                (sign * 0.137, -0.078, 0.437),
                (sign * 0.103, -0.104, 0.37),
                (sign * 0.087, -0.101, 0.277),
                (sign * 0.08, -0.08, 0.12),
                (sign * 0.099, -0.096, -0.072),
            ],
            0.0017,
            lining,
            5,
        )
    for i in (1, 4, 6, 8, 11):
        z, _, ry, *off = profile[i]
        y = ry + (off[0] if off else 0) + 0.007
        if hero:
            b.path(arc((0, y, z), X * 0.025, Z * 0.005, n=20), 0.00185, piping, 5)
        b.ball((0, y + 0.002, z), (0.006, 0.003, 0.006), brass, 10)
    if not hero:
        # Strap lies on the back and crosses over the shoulder, not through the neck.
        b.path(
            cubic(
                (-0.122, -0.054, 0.462),
                (-0.123, -0.148, 0.41),
                (0.13, -0.113, 0.026),
                (0.166, 0, -0.05),
            ),
            0.0115,
            shoe,
            7,
        )
        b.box((0.169, -0.014, -0.013), (0.08, 0.196, 0.161), shoe, (0, 0.12, -0.09))
        b.box((0.211, -0.014, -0.003), (0.008, 0.193, 0.061), lining)
        b.ball((0.216, -0.014, -0.03), 0.009, brass, 9)
    b.build()
    portrait(
        name,
        head,
        bun=hair_bun,
        cap=cap,
        companion=friend,
        hair=hair_hex,
        shade=shade,
        hat_color=cap_hex,
        detail=not name.startswith(("Far", "Wukang")),
    )
    rig = dict(root=root, torso=torso, head=head, s=s)
    for lr, k in (("l", -1), ("r", 1)):
        shoulder = pivot(f"{name}_{lr}_Shoulder", torso, (k * (radius - 0.012), 0, 0.411), col)
        elbow = pivot(f"{name}_{lr}_Elbow", shoulder, (0, 0, -0.281), col)
        wrist = pivot(f"{name}_{lr}_Wrist", elbow, (0, 0, -0.282), col)
        for obj, upper in ((shoulder, True), (elbow, False)):
            sleeve = Batch(obj.name + " · wool", obj, col)
            if upper:
                # Raglan sleeve heads slope in toward the neck in the two close-ups.
                if hero or friend or name.startswith("FerryCommuter"):
                    cap_rows = [
                        (-0.011, 0.062, 0.069, 0, -k * 0.003),
                        (0.007, 0.06, 0.067, 0, -k * 0.008),
                        (0.021, 0.057, 0.061, 0, -k * 0.015),
                        (0.031, 0.05, 0.057, 0, -k * 0.023),
                        (0.039, 0.044, 0.05, 0, -k * 0.034),
                        (0.046, 0.039, 0.045, 0, -k * 0.046),
                        (0.053, 0.032, 0.034, 0, -k * 0.060),
                        (0.057, 0.018, 0.024, 0, -k * 0.075),
                    ]
                else:
                    cap_rows = [
                        (-0.011, 0.063, 0.069),
                        (0.007, 0.061, 0.065),
                        (0.021, 0.052, 0.06),
                        (0.031, 0.043, 0.053),
                        (0.037, 0.028, 0.039),
                        (0.039, 0.012, 0.022),
                    ]
                _loft(
                    sleeve,
                    [
                        (-0.302, 0.041, 0.044),
                        (-0.281, 0.056, 0.056),
                        (-0.253, 0.056, 0.058),
                        (-0.213, 0.054, 0.061),
                        (-0.1, 0.063, 0.066),
                    ]
                    + cap_rows,
                    jacket,
                    0.0018,
                    22,
                )
            else:
                _loft(
                    sleeve,
                    [
                        (-0.276, 0.042, 0.041),
                        (-0.263, 0.042, 0.04),
                        (-0.193, 0.043, 0.048),
                        (-0.11, 0.051, 0.055),
                        (-0.034, 0.056, 0.058),
                        (-0.022, 0.054, 0.056),
                        (0.016, 0.048, 0.048),
                    ],
                    jacket,
                    0.0016,
                    20,
                )
                sleeve.path(arc((0, 0, -0.255), X * 0.043, Y * 0.042, n=25), 0.003, piping)
                sleeve.ball((k * 0.043, 0.003, -0.238), 0.0057, brass, 8)
            if not upper:
                for hh, rad in ((-0.254, 0.045), (-0.267, 0.044)):
                    rs = arc((0, 0, hh), X * rad, Y * (rad - 0.002), n=34)
                    stitch(sleeve, rs, thread, 0.0053, 0.65, 0.00058)
                stitch(
                    sleeve,
                    [(0, -0.041, -0.254), (0, -0.044, -0.189), (0, -0.055, -0.101), (0, -0.056, -0.033)],
                    thread,
                    0.0059,
                    0.626,
                    0.00048,
                )
            else:
                for x0 in (k * 0.045, k * 0.0475):
                    stitch(
                        sleeve,
                        [
                            (x0, 0.015, -0.279),
                            (x0 + 0.005 * k, -0.009, -0.199),
                            (x0 + 0.013 * k, -0.017, -0.108),
                            (x0, -0.012, -0.013),
                            (x0 * 0.657, -0.008, 0.022),
                        ],
                        thread,
                        0.0058,
                        0.576,
                        0.00059,
                    )
            sleeve.build()
        handmesh = Batch(wrist.name + " · thumb and four fingers", wrist, col)
        hand(handmesh, (0, 0, -0.022), k, skin, grip=riding or cap)
        handmesh.build()
        shoulder.rotation_euler = (0.016, k * -0.079, 0)
        elbow.rotation_euler = (0.163 if not cap else 0.34, 0, 0)
        rig["arm_" + lr] = (shoulder, elbow)
        rig["wrist_" + lr] = wrist
        hip = pivot(f"{name}_{lr}_Hip", root, (k * 0.085, 0, 0.887), col)
        knee = pivot(f"{name}_{lr}_Knee", hip, (0, 0, -0.428), col)
        ankle = pivot(f"{name}_{lr}_Ankle", knee, (0, 0, -0.406), col)
        thigh = Batch(name + " · thigh " + lr, hip, col)
        _loft(
            thigh,
            [
                (-0.45, 0.058, 0.056),
                (-0.427, 0.063, 0.062),
                (-0.388, 0.064, 0.069),
                (-0.23, 0.073, 0.076),
                (-0.117, 0.084, 0.096),
                (-0.018, 0.087, 0.102),
                (0.04, 0.073, 0.089),
            ],
            trouser,
            0.0021,
            20,
        )
        thigh.build()
        shin = Batch(name + " · pressed hem " + lr, knee, col)
        _loft(
            shin,
            [
                (-0.398, 0.052, 0.052),
                (-0.383, 0.056, 0.054),
                (-0.365, 0.053, 0.05),
                (-0.26, 0.048, 0.052),
                (-0.11, 0.06, 0.067),
                (-0.021, 0.062, 0.063),
                (0.025, 0.057, 0.059),
            ],
            trouser,
            0.0019,
            18,
        )
        shin.build()
        boot = Batch(name + " · sole and laces " + lr, ankle, col)
        boot_mesh(boot, shoe, k, name)
        boot.build()
        rig["leg_" + lr] = hip
        rig["knee_" + lr] = knee
        rig["ankle_" + lr] = ankle
    if hero:
        bag = Batch("Zhangyuan · oxblood handbag", rig["wrist_r"], col)
        leather = mat_leather("8F302A", name="Oxblood")
        bag.path(arc((0, 0.0, -0.152), Y * 0.091, Z * 0.104, 0, pi, 26), 0.0083, leather)
        bag.box((0, 0, -0.241), (0.094, 0.255, 0.178), leather)
        bag.box((0.049, 0, -0.198), (0.009, 0.245, 0.084), paint("A33A2A", 0.39))
        bag.box((0.058, 0, -0.237), (0.009, 0.038, 0.022), brass)
        bag.build(0.005)
    return rig


def _orient(obj, q, f):
    obj.rotation_mode = "QUATERNION"
    if obj.rotation_quaternion.dot(q) < 0:
        q.negate()
    obj.rotation_quaternion = q
    obj.keyframe_insert(data_path="rotation_quaternion", frame=f)


def _reach(base, hinge, end, target, pole, a, b, f, rot):
    """Closed-form two-link solver, vectors expressed in the base parent's space."""
    d = V(target) - base.location
    s = max(abs(a - b) + 1e-5, min(d.length, a + b - 1e-5))
    d.normalize()
    x = (s * s + a * a - b * b) / (2 * s)
    p = (V(pole) - d * V(pole).dot(d)).normalized()
    mid = x * d + sqrt(max(0, a * a - x * x)) * p
    q = (-Z).rotation_difference(mid.normalized())
    q2 = (-Z).rotation_difference((d * s - mid).normalized())
    _orient(base, q, f)
    _orient(hinge, q.inverted() @ q2, f)
    _orient(end, q2.inverted() @ rot, f)


def foot(rig, side, f, target, pitch=0):
    _reach(
        rig["leg_" + side],
        rig["knee_" + side],
        rig["ankle_" + side],
        target,
        (0, 1, 0),
        0.428,
        0.406,
        f,
        Quaternion(X, pitch),
    )


def grip(rig, side, f, p, body_rotation=None):
    body_rotation = body_rotation or Euler((0, 0, 0)).to_matrix()
    t = body_rotation.inverted() @ (V(p) - rig["torso"].location)
    shoulder, elbow = rig["arm_" + side]
    # The target is the handlebar. Offset the wrist so the finger joints curl around it.
    _reach(
        shoulder,
        elbow,
        rig["wrist_" + side],
        t + V((0, -0.021, 0.043)),
        (0.34 if side == "r" else -0.34, -1, -0.4),
        0.281,
        0.282,
        f,
        Quaternion(X, 0.54),
    )


def stride(rig, f, distance, *, speed=1, ignore_arm=None, bob=0, cycle=1.11):
    """Alternate zero-slip stance and a C¹ swing. Pause motion by holding travelled distance."""
    dist = distance / rig["s"]
    for k, lr in enumerate(("l", "r")):
        u = (dist / cycle + k * 0.5) % 1
        if u < 0.5:
            y = cycle * (0.25 - u)
            z = 0
            pitch = 0
        else:
            t = 2 * u - 1
            y = cycle * (-0.25 + 0.5 * (t * t * (3 - 2 * t)))
            z = (0.09 if speed < 2 else 0.159) * sin(pi * t) ** 2
            pitch = -0.43 * sin(t * pi) * (1.1 - 1.6 * t)
        foot(rig, lr, f, ((2 * k - 1) * 0.085, y, 0.054 + z - bob / rig["s"]), pitch)
        if lr != ignore_arm:
            sh, el = rig["arm_" + lr]
            sh.rotation_euler = (0.07 - 0.25 * cos(u * tau), (0.085 if not k else -0.085), 0)
            sh.keyframe_insert(data_path="rotation_euler", frame=f)
            el.rotation_euler = (
                0.18 + 0.08 * sin(u * tau) if speed < 2 else 1.12 + 0.18 * sin(u * tau),
                0,
                0,
            )
            el.keyframe_insert(data_path="rotation_euler", frame=f)
            rig["wrist_" + lr].rotation_euler.x = -sh.rotation_euler.x - el.rotation_euler.x
            rig["wrist_" + lr].keyframe_insert(data_path="rotation_euler", frame=f)


def drivetrain(bike):
    """The crank, pedals, shoes and rear wheel use one rolling distance."""
    root = bike["root"]
    old = next((obj for obj in root.children if obj.name.endswith("_Crank")), None)
    if old is not None:
        old.hide_render = True
    b = Batch(root.name + " · rear drive and chain", root)
    steel = paint("B9C0BD", 0.22, 0.78)
    black = paint("30383B", 0.36, 0.67)
    for y, z, r in ((-0.06, 0.30, 0.083), (-0.53, 0.33, 0.038)):
        b.path(arc((0.054, y, z), Y * r, Z * r, n=40), 0.0053, steel, 6)
    for sign in (-1, 1):
        b.rod(
            (0.054, -0.06, 0.30 + 0.083 * sign), (0.054, -0.53, 0.33 + 0.038 * sign), 0.004, black, n=6
        )
    # Brake cables and the red rear reflector
    for k in (-1, 1):
        b.path(
            cubic(
                (0.21 * k, 0.286, 1.025),
                (0.27 * k, 0.43, 1.019),
                (0.053 * k, 0.49, 0.805),
                (0.018 * k, 0.34, 0.62),
                15,
            ),
            0.0035,
            black,
            5,
        )
        b.rod((0.18 * k, 0.301, 1.026), (0.26 * k, 0.303, 0.996), 0.006, steel, n=6)
    b.ball((0, -0.801, 0.575), (0.023, 0.014, 0.035), lit("FF3726", 1.8), 10)
    b.build()
    crank = pivot(root.name + " · crank hub", root, (0, -0.06, 0.30))
    b = Batch(root.name + " · crank arms", crank)
    b.rod((-0.08, 0, 0), (0.08, 0, 0), 0.013, steel, n=12)
    pedals = []
    for k in (-1, 1):
        b.rod((0.075 * k, 0, 0), (0.075 * k, 0.147 * k, 0), 0.013, steel, 0.009, 9)
        b.rod((0.075 * k, 0.147 * k, 0), (0.131 * k, 0.147 * k, 0), 0.009, steel, n=8)
        ped = pivot(root.name + f" · pedal {k}", crank, (0.104 * k, 0.147 * k, 0))
        deck = Batch(ped.name + " · deck", ped)
        deck.box((0, 0, 0), (0.102, 0.075, 0.017), black)
        deck.box((0.052 * k, 0, 0), (0.004, 0.056, 0.012), lit("F9BA59", 0.5))
        deck.build()
        pedals.append(ped)
    b.build()
    return crank, pedals


def mount(bike, rider, distances, *, push_off=False):
    """Bake pedalling and two fixed handlebar contacts. Bike travel is in metres."""
    crank, pedals = drivetrain(bike)
    root = rider["root"]
    s = rider["s"]
    root.parent = bike["root"]
    root.rotation_euler = (0, 0, 0)
    torso = rider["torso"]
    for f, d in distances:
        crank_angle = -d / (0.33 * 2.42) + 1.24
        crank.rotation_euler.x = crank_angle
        crank.keyframe_insert(data_path="rotation_euler", frame=f)
        for ped in pedals:
            ped.rotation_euler.x = -crank_angle
            ped.keyframe_insert(data_path="rotation_euler", frame=f)
        launch = damped_step(f, 16, 31, overshoot=0) if push_off else 1
        root.location = (
            0,
            -0.244,
            0.978 - 0.887 * s + 0.006 * sin(2 * crank_angle) - 0.105 * (1 - launch),
        )
        root.keyframe_insert(data_path="location", frame=f)
        torso.rotation_euler = (-0.446 + 0.016 * sin(2 * crank_angle), 0.023 * sin(crank_angle), 0)
        torso.keyframe_insert(data_path="rotation_euler", frame=f)
        rider["head"].rotation_euler = (0.343 + 0.018 * cos(2 * crank_angle), 0, 0.05 * sin(0.04 * f))
        rider["head"].keyframe_insert(data_path="rotation_euler", frame=f)
        for k, lr in ((-1, "l"), (1, "r")):
            ankle = V(
                (
                    0.106 * k,
                    -0.06 + 0.147 * k * cos(crank_angle) - 0.063,
                    0.30 + 0.147 * k * sin(crank_angle) + 0.063,
                )
            )
            if push_off and k == -1:
                ankle = V((-0.179, -0.31, 0.054)).lerp(ankle, launch)
            foot(rider, lr, f, (ankle - root.location) / s)
            grip(
                rider,
                lr,
                f,
                (V((0.26 * k, 0.263, 1.024)) - root.location) / s,
                torso.rotation_euler.to_matrix(),
            )
    return rider


def cycle_by(name, at, speed, duration, hero=True):
    from .bike_rider import WHEEL_RADIUS, build_commuter_bike, build_commuter_figure

    bike = build_commuter_bike(
        name + "Bike", paint_hex="203F3C" if hero else "823F37", location=at, rotation_z_deg=-90
    )
    rider = build_commuter_figure(
        name + "Rider",
        jacket_hex="A2AAA6" if hero else "B8492E",
        height=1.73 if hero else 1.70,
        cap=not hero,
    )
    travel = (duration - 1) * speed / 30
    schedule(bike["root"], "location", [(1, V(at)), (duration, V(at) + X * travel)], linear=True)
    for wheel in ("wheel_front", "wheel_rear"):
        schedule(
            bike[wheel],
            "rotation_euler",
            [(1, (0, 0, 0)), (duration, (-travel / WHEEL_RADIUS, 0, 0))],
            linear=True,
        )
    mount(bike, rider, [(f, (f - 1) * speed / 30) for f in range(1, duration + 1)])
    return bike, rider
