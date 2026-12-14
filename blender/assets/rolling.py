"""Push bikes, do not pedal on the bridge or gangplank. Distances in metres."""

from math import pi, tau, sin, cos, sqrt, asin
from mathutils import Vector as V, Matrix
from blender.core.craft import Batch, X, Y, Z, arc, paint, lit, frame
from blender.core.surfacing import surface
from blender.assets.garden import blade
from blender.assets.people import grip, stride, drivetrain
from blender.assets.bike_rider import (
    build_commuter_bike,
    build_commuter_figure,
    WHEEL_RADIUS as R,
    WHEELBASE as L,
)

HALF = 0.092
EDGE = 0.204
RISE = 0.026


def support(y):
    """Exact rolling-circle envelope of the folded steel plate in a vertical section."""
    ay = abs(y)
    m = RISE / (EDGE - HALF)
    contact = ay - R * m / sqrt(1 + m * m)
    if ay <= HALF:
        return RISE
    if contact <= HALF:
        return RISE + sqrt(R * R - (ay - HALF) ** 2) - R
    return max(0.0, (EDGE - ay) * m + R * (sqrt(1 + m * m) - 1))


def pose(centre):
    """Axle midpoint travels on Y. Keep the two axle centres one wheelbase apart."""
    pitch = 0
    for _ in range(3):
        dy = 0.5 * L * cos(pitch)
        a, b = support(centre + dy), support(centre - dy)
        pitch = asin((a - b) / L)
    return V((0, centre + R * sin(pitch), (a + b) * 0.5 + R * (1 - cos(pitch)))), pitch


def trim(bike, bag=False):
    br = bike["root"]
    drivetrain(bike)
    metal = paint("B6C1BB", 0.29, 0.84)
    rubber = surface("Dock · black rubber", "252630", "paint", 0.61)
    for end in ("wheel_front", "wheel_rear"):
        wheel = bike[end]
        b = Batch(wheel.name + " · valves and reflector", wheel)
        b.rod((0, 0.265, 0), (0, 0.306, 0), 0.0045, metal, n=9)
        b.rod((0, 0.261, 0), (0, 0.273, 0), 0.0068, rubber, n=9)
        for k in (-1, 1):
            b.ball((0, 0.198 * k, 0.018 * k), (0.005, 0.022, 0.037), lit("FDA441", 1.03), 10)
            for j in range(84):
                a = j * tau / 84
                u = V((0, cos(a), sin(a)))
                v = u.cross(X)
                p = u * 0.323 + X * k * 0.014
                b.rod(p - v * 0.007, p + v * 0.007 - X * k * 0.003, 0.0021, rubber, n=5)
            b.path(arc(X * 0.017 * k, Y * 0.304, Z * 0.304, n=72), 0.0017, paint("ABA79C"), n=5)
        b.build()
    if not bag:
        return
    b = Batch(br.name + " · grocery basket", br)
    wire = paint("705A41", 0.36, 0.34)
    wicker = surface("Dock · willow", "BE9364", "wood", 0.46)
    p = V((0, 0.629, 0.754))
    for j in range(14):
        r = 0.165 + j * 0.0032
        b.path(arc(p + Z * j * 0.013, X * r, Y * r * 0.81, n=40), 0.00591, wicker, n=6)
    for j in range(19):
        a = tau * j / 19
        u = V((cos(a), sin(a) * 0.81, 0))
        b.rod(p + 0.163 * u, p + 0.213 * u + Z * 0.19, 0.006, wire, n=5)
    for k in (-1, 1):
        b.rod((k * 0.05, 0.53, 0.33), p + X * 0.135 * k, 0.006, metal, n=6)
        b.rod((k * 0.11, 0.36, 1.01), p + X * 0.116 * k + V((0, -0.108, 0.152)), 0.007, metal, n=6)
        b.ball(p + V((k * 0.068, 0, 0.133)), (0.106, 0.082, 0.11), "A4AD59" if k == 1 else "D9893E")
    for j in range(28):
        a = j * 2.4
        d = V((cos(a), sin(a), 0))
        blade(
            b,
            p + Z * 0.151 + d * 0.11,
            d * 0.089 + Z * (0.081 + 0.053 * sin(a * 8)),
            0.04,
            ("3B652F", "749038", "849E4C")[j % 3],
            sin(a),
        )
    canvas = surface("Dock · khaki linen", "C1AA83", "silk")
    b.box((0.116, -0.541, 0.535), (0.121, 0.317, 0.344), canvas)
    b.box((0.174, -0.541, 0.644), (0.018, 0.318, 0.147), "9C7F54")
    for y in (-0.616, -0.464):
        b.path([(0.03, y, 0.681), (0.145, y, 0.707), (0.189, y, 0.698), (0.19, y, 0.499)], 0.009, wire)
        b.ball((0.201, y, 0.559), 0.012, metal)
    b.build(0.0035)


def push(name, centres, x=0, y=0, yaw=0, *, seam=False, bag=False, parent=None):
    """The curb-side wrist is solved in the rider's space every frame, including pitch."""
    rot = frame(yaw)
    bike = build_commuter_bike(name + "Bike", paint_hex="203F3C" if not bag else "945E4A")
    rider = build_commuter_figure(
        name + "Rider", jacket_hex="A3A9A5" if not bag else "8F694F", height=1.73, cap=bag
    )
    br = bike["root"]
    rr = rider["root"]
    br.parent = rr.parent = parent
    rr.rotation_euler.z = yaw
    trim(bike, bag)
    s = rider["s"]
    for f, c in enumerate(centres, 1):
        p, a = pose(c) if seam else (Y * c, 0.0)
        br.location = V((x, y, 0)) + rot @ p
        br.rotation_euler = (a, 0, yaw)
        br.keyframe_insert(data_path="location", frame=f)
        br.keyframe_insert(data_path="rotation_euler", frame=f)
        d = c - centres[0]
        for end in ("wheel_front", "wheel_rear"):
            wheel = bike[end]
            wheel.rotation_euler.x = -d / R - a
            wheel.keyframe_insert(data_path="rotation_euler", frame=f)
        cycle = 1.116
        bob = -0.035 - 0.011 * cos(4 * pi * d / (s * cycle))
        walker = V((-0.467, c - 0.032, bob))
        rr.location = V((x, y, 0)) + rot @ walker
        rr.keyframe_insert(data_path="location", frame=f)
        torso = rider["torso"]
        torso.rotation_euler = (
            -0.079 + 0.015 * sin(d * tau / cycle),
            0.029,
            0.023 * sin(d * tau / cycle),
        )
        torso.keyframe_insert(data_path="rotation_euler", frame=f)
        rider["head"].rotation_euler = (
            0.017 - 0.149 * seam * max(0, 1 - abs(c + 0.35)),
            0,
            -0.139 * sin(d * 0.58) - 0.067,
        )
        rider["head"].keyframe_insert(data_path="rotation_euler", frame=f)
        stride(rider, f, d, ignore_arm="r", bob=bob, cycle=cycle)
        hold = p + Matrix.Rotation(a, 3, "X") @ V((-0.263, 0.267, 1.018))
        grip(rider, "r", f, (hold - walker) / s, torso.rotation_euler.to_matrix())
    return bike, rider
