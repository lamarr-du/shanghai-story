"""Portrait soft tissue and moisture surfaces; millimetre-scale local modelling."""

from dataclasses import dataclass
from math import exp, pi, sin

from mathutils import Vector as V
from blender.core.craft import Batch, Y, paint, pivot, schedule, cubic
from blender.core.materials import _new_mat
from blender.core.surfacing import Surface

# z, face half-width, anterior and posterior extents. The midsurface joins
# the skull's own continuous shape at the lateral tangents.
HEAD_LEVELS = (
    (0.032, 0.012, 0.075, 0.049),
    (0.039, 0.025, 0.090, 0.036),
    (0.049, 0.038, 0.103, 0.006),
    (0.064, 0.052, 0.105, -0.028),
    (0.083, 0.063, 0.1055, -0.062),
    (0.103, 0.070, 0.103, -0.077),
    (0.123, 0.075, 0.102, -0.086),
    (0.143, 0.074, 0.100, -0.092),
    (0.162, 0.076, 0.103, -0.096),
    (0.181, 0.079, 0.103, -0.093),
    (0.202, 0.074, 0.095, -0.087),
    (0.223, 0.062, 0.081, -0.076),
    (0.241, 0.040, 0.058, -0.059),
    (0.252, 0.016, 0.033, -0.032),
    (0.253, 0.003, 0.008, -0.008),
)


def _interpolate(z, k):
    tab = HEAD_LEVELS
    i = next((i for i in range(len(tab) - 1) if z <= tab[i + 1][0]), len(tab) - 2)
    u, v = tab[i], tab[i + 1]
    t = max(0.0, min(1.0, (z - u[0]) / (v[0] - u[0])))
    left = tab[max(0, i - 1)]
    right = tab[min(len(tab) - 1, i + 2)]
    a = (v[k] - left[k]) / (v[0] - left[0]) * (v[0] - u[0])
    b = (right[k] - u[k]) / (right[0] - u[0]) * (v[0] - u[0])
    return (
        u[k] * (2 * t**3 - 3 * t * t + 1)
        + a * (t**3 - 2 * t * t + t)
        + v[k] * (-2 * t**3 + 3 * t * t)
        + b * (t**3 - t * t)
    )


@dataclass(frozen=True)
class Skull:
    wide: float
    jaw: float
    nose: float
    features: float
    asym: float

    @classmethod
    def from_name(cls, name):
        if name == "Zhangyuan_Hero":
            return cls(1.018, 0.002, 0.001, 0.997, 0.71)
        if name == "Zhangyuan_Companion":
            return cls(0.977, -0.002, 0.002, 1.027, -0.52)
        if name == "FerryCommuter1":
            return cls(1.042, 0.0035, 0.0024, 1.011, 0.78)
        if name == "FerryCommuter2":
            return cls(1.004, -0.0029, -0.0007, 1.015, -0.77)
        return cls(1.0, 0, 0, 1.0, 0.0)

    def profile(self, z):
        w, f, b = (_interpolate(z, k) for k in (1, 2, 3))
        w = w * self.wide + self.jaw * exp(-(((z - 0.072) / 0.023) ** 2))
        return max(0.002, w), f, b

    def face(self, x, z):
        w, f, b = self.profile(z)
        u = min(0.999735, abs(x) / w)
        base = (f + b) * 0.5 + (f - b) * 0.5 * (1 - u**2.29) ** 0.5

        def bell(a, b, w, h):
            return exp(-(((abs(x) - a) / w) ** 2) - ((z - b) / h) ** 2)

        side = self.asym * sin(37 * x) * bell(0.034, 0.118, 0.045, 0.045)
        return (
            base
            + (0.0107 + self.nose) * bell(0.0012, 0.121, 0.0098, 0.031)
            + (0.0148 + self.nose) * bell(0.0, 0.103, 0.0116, 0.0092)
            + 0.0070 * bell(0.0094, 0.100, 0.0068, 0.0055)
            - 0.0019 * bell(0.0077, 0.0975, 0.0029, 0.00185)
            - 0.00836 * bell(0.032, 0.140, 0.018, 0.0103)
            + 0.0035 * bell(0.034, 0.155, 0.0201, 0.0084)
            + 0.0011 * bell(0.050, 0.146, 0.013, 0.009)
            + 0.0059 * bell(0.037, 0.121, 0.0185, 0.013)
            - 0.00194 * bell(0.021, 0.110, 0.0073, 0.0096)
            - 0.00406 * bell(0.054, 0.092, 0.0153, 0.023)
            + 0.0026 * bell(0.029, 0.077, 0.026, 0.0126)
            + 0.0027 * bell(0, 0.077, 0.018, 0.015)
            - 0.0016 * bell(0, 0.088, 0.0041, 0.0075)
            - 0.00183 * bell(0, 0.062, 0.021, 0.0041)
            + 0.0036 * bell(0, 0.050, 0.019, 0.0108)
            + 0.0014 * side
        )


def eye_material(name, gaze):
    mat, _, bs = _new_mat(name)
    g = Surface(mat)
    coord = g.node("TexCoord", -1400, 540)
    coord.object = gaze
    vec = g.stretch((1, 0, 1.05), 170, coord.outputs["Object"])
    radial = g.node("VectorMath", -900, 544)
    radial.operation = "LENGTH"
    g.wire(vec, radial.inputs[0])
    radius = g.map(radial.outputs["Value"], 0, 1, 0, 0.0068)
    iris = g.col(
        radius,
        [
            (0, "110D10"),
            (0.351, "150F10"),
            (0.405, "483324"),
            (0.601, "6A4B31"),
            (0.734, "5B402E"),
            (0.829, "462F23"),
            (0.887, "2F2223"),
            (0.906, "302726"),
            (0.919, "B7A89C"),
            (0.951, "BDB1A5"),
            (1, "BFB2A5"),
        ],
    )
    # Fine brown stromal spokes modulate diffuse colour, not the specular spot.
    mul = g.noise(1190, 650, detail=2.4, vector=vec, distort=0.31)
    fade = g.col(
        radius,
        [
            (0, (0.02, 0.02, 0.02, 1)),
            (0.48, (0.05, 0.05, 0.05, 1)),
            (0.5, (1, 1, 1, 1)),
            (0.87, (0.8, 0.8, 0.8, 1)),
            (0.91, (0.1, 0.1, 0.1, 1)),
            (1, (0.07, 0.07, 0.07, 1)),
        ],
    )
    bs.inputs["IOR"].default_value = 1.36
    bs.inputs["Coat IOR"].default_value = 1.343
    bs.inputs["Coat Weight"].default_value = 0.61
    bs.inputs["Coat Roughness"].default_value = 0.077
    bs.inputs["Specular IOR Level"].default_value = 0.46
    ocular = g.node("VertexColor", -550, 790)
    ocular.layer_name = "Wet globe shade"
    shade = ocular.outputs["Color"]
    g.finish(g.blend(g.blend(iris, g.map(mul, 0.60, 1.31, 0.23, 0.73), fade), shade), 0.206, coat=0.61)
    return mat


def eyelids(name, head, side, face, skull, skin, paint_skin):
    """The scleral mesh stays put; the lids carry skin volume and the lash line."""
    f = 34 + (sum(map(ord, name)) % 13)
    xc = side * 0.0317 * skull.features
    zc = 0.139 + side * 0.00058 * skull.asym
    half = 0.01565 if name != "FerryCommuter1" else 0.01529

    def rim(u, v):
        x = xc + side * half * u
        a = max(0.0, 1 - u * u)
        tilt = 0.00147 * u + 0.00041 * sin(pi * u) * side * skull.asym
        # Variable canthal height and visibility around the lower meniscus.
        z = zc + tilt + (0.00577 if v > 0 else 0.00365) * v * a**0.84
        bulge = 0.00376 * a**0.74 * (1 - 0.77 * min(1.0, abs(v)) ** 2)
        y = face(x, z) + 0.00056 + bulge
        return V((x, y, z))

    def warm_rim(r, rim_width=0):
        return r + Y * rim_width

    gaze = pivot(f"{name} · internal gaze {side}", head, (xc, 0, zc))
    advance = (
        0.0011
        if name == "Zhangyuan_Hero"
        else -0.00073
        if name == "Zhangyuan_Companion"
        else 0.00115 * side
    )
    if name.startswith("Zhangyuan"):
        schedule(
            gaze,
            "location",
            [
                (f0, (xc + advance + d, 0, zc + z))
                for f0, d, z in (
                    (1, -0.00150, -0.00053),
                    (33, -0.00148, -0.00053),
                    (40, 0.00157, 0.00023),
                    (67, 0.00104, 0.00026),
                    (91, 0.00055, 0.00011),
                    (119, -0.00019, 0.00014),
                    (140, -0.00127, -0.0004),
                )
            ],
        )
    else:
        gaze.location.x += advance

    mat = eye_material(f"{name} · eye optical layers {side}", gaze)
    globe = Batch(f"{name} · visible curved sclera {side}", head)
    orient = 1 if side < 0 else -1
    us = [-1 + 2 * k / 56 for k in range(57)][::orient]
    globe.rings([[rim(u, -1 + 2 * i / 16) for u in us] for i in range(17)], mat, loop=False)
    tear = paint("946957", 0.33)
    lower_line = paint("865E53", 0.44)
    upper_line = paint("453128", 0.55)
    lash = paint("362623", 0.42)
    p = rim(-0.925, -0.10)
    globe.ball(p + Y * 0.00046, (0.00103, 0.00060, 0.00072), tear, 15, 8)
    globe = globe.build()
    col = globe.data.color_attributes.new(name="Wet globe shade", type="FLOAT_COLOR", domain="POINT")
    for vert in globe.data.vertices:
        x, y, z = vert.co
        u = (x - xc) / half
        d = (z - zc - 0.00147 * u * side - 0.00041 * sin(pi * u * side) * side * skull.asym) / 0.0060
        top = max(0, min(1, (d - 0.08) / 0.89)) ** 1.43
        bottom = max(0, min(1, (-d - 0.21) / 0.65))
        edge = max(0, min(1, (abs(u) - 0.36) / 0.62)) ** 1.55
        value = 1 - 0.31 * top - 0.15 * edge - 0.14 * bottom
        col.data[vert.index].color = (value * (1 + 0.077 * edge), value, value * (1 - 0.095 * edge), 1)

    def patch(top, closed, obj=None):
        lid = Batch(f"{name} · sliding {'upper' if top else 'lower'} lid {side}", head)
        rows = []
        border = -0.88 if closed and top else -0.90 if closed else 1.007 if top else -0.994
        for j in range(14):
            g = j / 13
            row = []
            for u in us:
                r = rim(u, border)
                a = max(0.0, 1 - u * u)
                x = r.x + side * u * 0.00641 * g
                delta = (0.0110 if top else -0.0084) * a**0.32 * g
                z = r.z + delta
                y = face(x, z)
                lift = max(0, r.y - face(r.x, r.z)) * (1 - g) ** 1.24
                if closed and top:
                    # The sweeping upper lid moves over the bulging optical patch.
                    lift = max(lift, (0.0048 + 0.0008 * sin(pi * g)) * a**0.66 * (1 - g) ** 0.61)
                if top:
                    fold = (
                        0.00074 * sin(pi * g) * a**0.72
                        - 0.00052 * exp(-(((g - 0.421) / 0.128) ** 2)) * a
                    )
                    roll = 0.00056 * exp(-(((g - 0.102) / 0.097) ** 2)) * a * (1 - g)
                else:
                    fold = (
                        0.00089 * sin(pi * g) * a**0.68 - 0.00028 * exp(-(((g - 0.66) / 0.148) ** 2)) * a
                    )
                    roll = 0.00035 * exp(-(((g - 0.118) / 0.109) ** 2)) * a * (1 - g)
                row.append(V((x, y + lift + roll + fold + 0.00030 * (1 - g) + 0.000034, z)))
            rows.append(row)
        ordered = rows if top else rows[::-1]
        lid.rings(ordered, skin, loop=False)
        base = rows[0] if orient == 1 else rows[0][::-1]
        material = upper_line if top else lower_line
        lid.path(
            [warm_rim(p, 0.00018 if top else 0.00013) for p in base],
            [0.00010 + (0.00031 if top else 0.000115) * sin(pi * i / 56) ** 0.73 for i in range(57)],
            material,
            n=6,
        )
        if top:
            for i in range(28):
                u = (i + 2) * 2 / 32 - 1
                p = base[round((u + 1) * 28)]
                f = max(0.0, 1 - u * u)
                le = 0.00072 + 0.00177 * f * (0.60 + 0.40 * i / 27)
                pts = cubic(
                    p + Y * 0.00022,
                    p + V((0, 0.00073, le * 0.30)),
                    p + V((side * le * 0.255, 0.00125, le * 0.84)),
                    p + V((side * le * 0.48, 0.00142, le)),
                    5,
                )
                lid.path(pts, [0.00012, 0.000104, 0.000077, 0.000059, 0.000035, 0.000013], lash, n=5)
        if obj is None:
            return lid.build()
        return lid.p

    for top in (True, False):
        o = patch(top, False)
        paint_skin(o)
        o.shape_key_add(name="Open")
        blink = o.shape_key_add(name="Blink")
        for v, q in zip(blink.data, patch(top, True, o)):
            v.co = q
        schedule(
            blink, "value", [(f - 4, 0), (f, 0.998), (f + 4, 0), (f + 65, 0), (f + 70, 1), (f + 74, 0)]
        )
