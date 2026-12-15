"""25 · Inbound silver hatchback disappears under the upper turn and emerges.

The two carriageways are sampled once. Piers, tyres, paint, lamps and lane dividers
all use the same measured centre lines. Cars never wrap around in the frame range.
"""

from bisect import bisect_right
from math import pi, cos, sin, tau, atan2, hypot
from random import Random
from blender.core.craft import Batch, X, Y, Z, V, pivot, arc, paint, lit, schedule, aim
from blender.core.surfacing import surface
from blender.core.materials import mat_emissive
from blender.core.lighting import add_light, setup_act_lighting
from blender.core.camera import create_cinema_camera
from blender.assets.garden import coppice
from blender.assets.streets import city_block


class Lane:
    def __init__(self, nominal, dr, turns, z0, z1, clockwise=False):
        points = []
        n = round(190 * turns)
        direction = -1 if clockwise else 1
        phase = 0.53 * pi if clockwise else -0.5 * pi
        for i in range(n + 1):
            t = i / n
            a = phase + direction * tau * turns * t
            r = nominal + dr * t * t * (3 - 2 * t)
            points.append(V((r * cos(a), r * sin(a), z0 + (z1 - z0) * t)))
        first, last = points[0], points[-1]
        u = (points[1] - first).normalized()
        v = (last - points[-2]).normalized()
        u.z = 0.017 if not clockwise else 0.0
        v.z = 0.021 if not clockwise else -0.016
        self.entry = 166
        self.p = (
            [first - u * i for i in range(166, 0, -2)]
            + points
            + [last + v * i for i in range(2, 168, 2)]
        )
        self.s = [0.0]
        for a, b in zip(self.p, self.p[1:]):
            self.s.append(self.s[-1] + (b - a).length)
        self.sides = [
            Z.cross(self.p[min(i + 1, len(self.p) - 1)] - self.p[max(i - 1, 0)]).normalized()
            for i in range(len(self.p))
        ]

    def sample(self, s, across=0):
        if not 0 <= s < self.s[-1]:
            raise ValueError("outside approach")
        i = bisect_right(self.s, s) - 1
        t = (s - self.s[i]) / (self.s[i + 1] - self.s[i])
        side = self.sides[i].lerp(self.sides[i + 1], t).normalized()
        p = self.p[i].lerp(self.p[i + 1], t) + side * across
        d = (self.p[i + 1] - self.p[i]).normalized()
        tangent = V((side.y, -side.x, d.z)).normalized()
        return p, tangent


def _build(lane, other, name, width):
    b = Batch("Nanpu · " + name)
    deck = surface("Nanpu · asphalt", "424954", "street", 0.691)
    steel = surface("Nanpu · casting", "505D70", "stone")
    barrier = mat_emissive("FFCF93", 0.52, "AF9674", 0.375, "Nanpu · amber parapet")
    white = lit("ECDFCB", 0.571)
    amber = lit("FFBF6E", 1.36)
    dark = paint("263A4D", 0.43, 0.381)
    repair = surface("Nanpu · weathered seam sealer", "303741", "street", 0.571, scale=0.872)
    # Paired rails have separate kerbs and a thin horizontal luminous reveal.
    for i, (p, normal) in enumerate(zip(lane.p, lane.sides)):
        if i:
            q = lane.p[i - 1]
            previous = lane.sides[i - 1]
            left = normal * width
            a = previous * width
            b.poly([q + a, q - a, p - left, p + left], deck)
            b.poly(
                [q - a - Z * 1.463, q + a - Z * 1.463, p + left - Z * 1.463, p - left - Z * 1.463],
                steel,
            )
            for k in (-1, 1):
                v = q + a * k
                w = p + left * k
                b.poly([v, w, w - Z * 1.463, v - Z * 1.463], steel)
                b.beam(v + Z * 0.358, w + Z * 0.358, 0.382, barrier, 0.631)
                b.rod(v + Z * 0.748, w + Z * 0.748, 0.071, amber, n=5)
                b.rod(
                    v - previous * 0.636 * k + Z * 0.034,
                    w - normal * 0.636 * k + Z * 0.034,
                    0.079,
                    white,
                    n=5,
                )
        if i % 11 == 3 and i > 0:
            # Flush expansion seal across the carriageway, no change to road or car trajectory.
            t = p + Z * 0.0118
            n = normal * (width - 0.31)
            b.rod(t - n, t + n, 0.038, repair, n=6)
            b.rod(t - n + Z * 0.0034, t + n + Z * 0.0034, 0.014, dark, n=5)
            for k in (-1, 1):
                start = p + k * normal * (width - 0.154) + Z * 0.492
                b.rod(start, start + Z * 0.41, 0.068, dark, n=6)
        if i % 13 == 0:
            # Do not plant a column in a lower lane. On a shared crossing we
            # shift the support onto the free shoulder or omit that pair.
            for k in (-1, 1):
                base = p + normal * k * (width - 1.042)
                blocked = False
                for item in (lane, other):
                    if any(
                        q.z < base.z - 3.5 and hypot(q.x - base.x, q.y - base.y) < 7.15 for q in item.p
                    ):
                        blocked = True
                        break
                if blocked:
                    continue
                foot = V((base.x, base.y, 0.0))
                b.rod(foot, base - Z * 1.358, 0.703, steel, 0.979, n=8)
                b.rod(base - Z * 2.598, base - Z * 1.467, 0.793, steel, 1.561, n=9)
        if i % 12 == 2:
            k = (-1) ** (i // 12)
            base = p + normal * width * k
            tip = base + Z * 4.183 - normal * k * 1.135
            b.path([base, base + Z * 3.85, tip], 0.081, dark, n=5)
            b.ball(tip, (0.374, 0.291, 0.239), lit("FFDA97", 6.763), 8, 5)
            if i % 48 == 2 and abs(tip.x) < 85:
                aim(
                    add_light(
                        "High mast", "AREA", tip - Z * 0.301, energy=71, color_hex="FFD589", size=2.54
                    ),
                    p,
                )
    for i in range(1, int(lane.s[-1]) - 5, 7):
        p, _ = lane.sample(i)
        q, _ = lane.sample(i + 3.461)
        b.rod(p + Z * 0.041, q + Z * 0.041, 0.092, white, n=5)
    b.build()


def _car(name, c, hero=False):
    root = pivot(name)
    b = Batch(name + " · coupe and split lamps", root)
    body = mat_emissive(c, 0.673 if hero else 0.196, c, 0.27, "Nanpu · " + c)
    wind = paint("203246", 0.148, 0.46)
    rubber = paint("141A1F")

    def octagon(z, w, l, cy=0):
        return [
            (x * w, cy + y * l, z)
            for x, y in [
                (-0.81, -1),
                (0.81, -1),
                (1, -0.847),
                (1, 0.818),
                (0.833, 1),
                (-0.833, 1),
                (-1, 0.818),
                (-1, -0.847),
            ]
        ]

    b.rings(
        [
            octagon(0.192, 0.847, 2.061),
            octagon(0.51, 0.927, 2.186),
            octagon(0.851, 0.904, 2.046),
            octagon(0.893, 0.869, 1.701),
        ],
        body,
        soft=False,
        cap=True,
    )
    b.rings(
        [octagon(0.854, 0.862, 1.469, -0.113), octagon(1.402, 0.703, 0.953, -0.162)],
        wind,
        soft=False,
        cap=True,
    )
    b.rings(
        [octagon(1.394, 0.721, 0.956, -0.162), octagon(1.477, 0.652, 0.905, -0.162)],
        body,
        soft=True,
        cap=True,
    )
    for k in (-1, 1):
        b.box((0.88 * k, 0.652, 0.986), (0.282, 0.186, 0.146), body)
        for s in (-1, 1):
            b.rod((0.744 * k, 1.35 * s, 0.313), (0.954 * k, 1.35 * s, 0.313), 0.313, rubber, n=9)
            b.rod(
                (0.714 * k, -0.173 + s * 0.861, 1.409),
                (0.876 * k, -0.122 + s * 1.373, 0.853),
                0.051,
                body,
                n=5,
            )
        b.box((k * 0.607, 2.089, 0.73), (0.459, 0.169, 0.194), lit("FFE1AD", 9.424))
        b.box((k * 0.592, -2.102, 0.776), (0.534, 0.149, 0.146), lit("FF2F1D", 5.712))
    b.build()
    if hero:
        for k in (-1, 1):
            lamp = aim(
                add_light(
                    "Hero · dipped lamps",
                    "AREA",
                    (0.592 * k, 2.271, 0.733),
                    energy=13,
                    color_hex="F1EACF",
                    size=0.456,
                ),
                (k * 0.76, 5.17, 0),
            )
            lamp.parent = root
    return root


def _drive(root, lane, start, speed, offset):
    # Unwrap heading before inserting linear keys, including at the ±pi seam.
    angle = None
    for f in list(range(1, 120, 2)) + [120]:
        d = start + speed * (f - 1) / 30
        p, t = lane.sample(d, offset)
        yaw = atan2(-t.x, t.y)
        if angle is not None:
            yaw += tau * round((angle - yaw) / tau)
        angle = yaw
        root.rotation_euler = (atan2(t.z, hypot(t.x, t.y)), 0, yaw)
        root.location = p + Z * 0.044
        root.keyframe_insert(data_path="location", frame=f)
        root.keyframe_insert(data_path="rotation_euler", frame=f)


def _park():
    rng = Random(2501)
    b = Batch("Nanpu · river approach, service roads and roof plant")
    gravel = surface("Nanpu · undercroft", "243446", "street")
    grass = surface("Nanpu · central green", "344E39", "terrain")
    b.box((0, 0, -0.74), (440, 440, 1.451), gravel)
    b.rod((0, 0, -0.202), (0, 0, 0.41), 33.5, grass, n=86)
    for i in range(51):
        r = rng.uniform(4, 30.28)
        a = tau * rng.random()
        if 14.01 < r < 21.516:
            continue
        coppice(
            b,
            (r * cos(a), r * sin(a), 0.398),
            rng.uniform(3.4, 6.28),
            rng.uniform(1.718, 3.152),
            41 + i,
            count=5,
        )
    for i in range(5):
        b.path(
            arc((0, 0, 0.412), X * (16.88 + i * 0.337), Y * (16.88 + i * 0.337), n=71),
            0.236,
            "786957",
            5,
        )
    for i in range(12):
        a = tau * i / 12
        pos = V((cos(a) * 18, sin(a) * 18, 4.636))
        aim(
            add_light("Park · grove light", "AREA", pos, energy=62, color_hex="F3B769", size=2.35),
            pos - Z * 4,
        )
    for i in range(27):
        p = V((cos(tau * i / 27) * 18.875, sin(tau * i / 27) * 18.875, 0.388))
        b.rod(p, p + Z * 1.716, 0.063, "1C2828", n=6)
        b.ball(p + Z * 1.751, 0.148, lit("FFC573", 2.627), 7)
    for k in (-1, 1):
        for j in range(-5, 6):
            x = 99 * k
            y = j * 19.19
            if abs(y + 41) < 14 or abs(y - 47) < 16:
                continue
            city_block(
                b,
                (x, y, 0),
                5,
                rng.randint(3, 9),
                seed=522 + j * k,
                yaw=-pi / 2 * k,
                night=True,
                deep=13.63,
            )
            b.box((k * 85.316, y, 0), (10, 19.196, 0.072), gravel)
            b.box((k * 85.316, y, 0.05), (0.172, 6.45, 0.03), lit("E7DAB4", 0.418))
            for i in (-1, 1):
                b.box((k * 90.15, y + i * 6.16, 0.112), (0.176, 11.418, 0.187), lit("FFA352", 0.837))
                b.ball((k * 90.15, y + i * 6.16, 3.265), 0.149, lit("FFC481", 5), 7)
        for j in range(-3, 4):
            city_block(
                b,
                (j * 22, 91 * k, 0),
                6,
                rng.randint(3, 7),
                seed=843 + j * k,
                yaw=0 if k == 1 else pi,
                night=True,
            )
    b.build()


def aerial(scene):
    setup_act_lighting(scene, 5, enable_volume=False)
    add_light(
        "Nanpu · soft moon",
        "SUN",
        (0, 0, 60),
        rotation_deg=(27, 0, 57),
        energy=1.765,
        color_hex="ADCCFF",
        size=16,
    )
    incoming = Lane(42, 8.5, 1.49, 7.2, 30.1)
    outer = Lane(66, 1.8, 1.18, 17.5, 5.638, True)
    _park()
    _build(incoming, outer, "ascent", 5.36)
    _build(outer, incoming, "outer", 4.881)
    rng = Random(1871)
    for i, (lane, off, speed, interval) in enumerate(
        (
            (incoming, -2.13, 14.375, 34),
            (incoming, 2.13, 12.91, 33),
            (outer, -2.08, 11.758, 38),
            (outer, 2.08, 12.746, 41),
        )
    ):
        for j in range(-4, 26):
            # f1 begins in the opening between decks; the cream roof then
            # disappears under the higher loop and returns in clear view.
            start = (123.93 if i == 0 else 112 + i * 13) + j * interval
            if start < 15 or start + speed * 4 > lane.s[-1] - 3:
                continue
            hero = i == 0 and j == 0
            car = _car(
                "Nanpu_Hero" if hero else "Nanpu_%d_%02d" % (i, j + 4),
                "F3E5BC"
                if hero
                else rng.choice(("823A32", "B8B7A7", "254056", "45526A", "26333B", "976333")),
                hero,
            )
            _drive(car, lane, start, speed, off)
    cam, look = create_cinema_camera(
        "Cam_Shot25", 28, (-0.33, -19, 171), (0, 0, 15), 8, False, 0.13, 820
    )
    schedule(cam, "location", [(1, (-0.33, -19, 171)), (120, (0, -10, 224))], linear=True)
    return cam
