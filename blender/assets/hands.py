"""Anatomical ring sweeps for small-scale hands and articulated grips.

Widths, dorsal/ventral profile and nail beds share one centreline; knuckles are
thickened sections of the same finger, not separate intersecting spheres.
"""

from math import cos, sin, pi, tau, exp
import bpy
from mathutils import Vector as V

from blender.core.craft import X, Y, Z, paint
from blender.core.materials import _new_mat, hex_to_linear, mat_cotton, mat_skin_stylized
from blender.core.surfacing import Surface


def _interp(rows, u):
    u = max(0, min(1, u)) * (len(rows) - 1)
    i = min(int(u), len(rows) - 2)
    t = u - i
    a, b = rows[i], rows[i + 1]
    p = rows[max(0, i - 1)]
    q = rows[min(i + 2, len(rows) - 1)]
    return (
        (2 * t**3 - 3 * t**2 + 1) * a
        + (t**3 - 2 * t**2 + t) * (b - p) * 0.5
        + (-2 * t**3 + 3 * t**2) * b
        + (t**3 - t**2) * (q - a) * 0.5
    )


def _ringpoint(pts, width, depth, out, u, t, *, phalange=False, asym=0.06):
    p = _interp(pts, u)
    a, b = _interp(pts, u - 0.011), _interp(pts, u + 0.011)
    track = (b - a).normalized()
    z = (out - track * out.dot(track)).normalized()
    if z.length < 0.1:
        z = (Y - track * Y.dot(track)).normalized()
    if z.length < 0.1:
        z = (X - track * X.dot(track)).normalized()
    # Local coordinates maintain smooth dorsal sides over bends.
    y = z.cross(track).normalized()
    ww = _interp(width, u)
    hh = _interp(depth, u)
    c = cos(t)
    s = sin(t)
    shape = 1.0 + asym * sin(2 * t) * (1 - u) + 0.037 * cos(3 * t) * sin(pi * u)
    if phalange:
        ridge = exp(-(((u - 0.43) / 0.053) ** 2)) * 0.077 + exp(-(((u - 0.68) / 0.06) ** 2)) * 0.058
        groove = exp(-(((u - 0.392) / 0.016) ** 2)) * 0.037 + exp(-(((u - 0.641) / 0.022) ** 2)) * 0.033
        shape += ridge - (groove if s > 0 else groove * 0.41)
    return p + ww * y * c * shape + hh * z * s * shape


def nail_material(color="C99783", name="Fingernails · low-gloss keratin"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, _, bs = _new_mat(name)
    bs.inputs["Base Color"].default_value = hex_to_linear(color)
    bs.inputs["Roughness"].default_value = 0.389
    g = Surface(m)
    fine = g.noise(428, detail=2, vector=g.stretch((1, 1, 0.23)), distort=0.12)
    g.wire(g.bump(fine, 0.000081, 0.34), g.bs.inputs["Normal"])
    g.bs.inputs["Subsurface Weight"].default_value = 0.16
    g.bs.inputs["Subsurface Scale"].default_value = 0.00119
    g.bs.inputs["Coat Weight"].default_value = 0.19
    g.bs.inputs["Coat Roughness"].default_value = 0.397
    return m


def digit(b, points, widths, depths, skin, normal, *, nail=True, quality=2, nail_color="C79A87"):
    """Phalange ring mesh and a fitted keratin plate, sharing radii and orientation."""
    p = list(map(V, points))
    degrees = 22 if quality > 1 else 16
    sections = 28 if quality > 1 else 17
    normal = V(normal)
    rows = [
        [
            _ringpoint(p, widths, depths, normal, i / sections, j * tau / degrees, phalange=True)
            for j in range(degrees)
        ]
        for i in range(sections + 1)
    ]
    b.rings(rows, skin, cap=True)
    if nail:
        m = nail_material(nail_color, "Hand · nail plate " + nail_color)
        rows = []
        for i in range(9):
            theta = i / 8
            u = 0.763 + theta * 0.201
            t0 = 0.446 + 0.214 * sin(pi * theta) ** 0.61
            a = _interp(p, u)
            row = []
            for j in range(11):
                v = j / 5 - 1
                q = _ringpoint(p, widths, depths, normal, u, pi / 2 + t0 * v, phalange=True)
                row.append(a + (q - a) * (1.023 + 0.024 * (1 - v * v) * sin(pi * theta)))
            rows.append(row)
        b.rings(rows, m, loop=False)
        edge = paint("CFAF9C", 0.419)
        b.path(rows[-1], 0.00031, edge, n=4, cap=False)
    return p[-1]


def palm(b, rows, normal, skin, *, crease=False):
    p = [V(r[0]) for r in rows]
    width = [r[1] for r in rows]
    depth = [r[2] for r in rows]
    out = V(normal)
    b.rings(
        [
            [_ringpoint(p, width, depth, out, j / 13, tau * i / 30, asym=0.122) for i in range(30)]
            for j in range(14)
        ],
        skin,
        cap=True,
    )
    if crease:
        # Subtle shallow folds and radial tendons; plain cut joints would look like a toy.
        m = paint("A97563", 0.661)
        for t, u in ((3.74, 0.38), (4.43, 0.59)):
            pts = []
            for j in range(15):
                uu = u + 0.131 * sin(pi * j / 14) + 0.089 * j / 14
                q = _ringpoint(p, width, depth, out, uu, t + 0.60 * j / 14, asym=0.122)
                origin = _interp(p, uu)
                pts.append(origin + (q - origin) * 1.0024)
            b.path(pts, [0.0001 + 0.00029 * sin(pi * j / 14) for j in range(15)], m, n=4, cap=False)


def hand(b, at, sign, skin, *, grip=False, size=1):
    """Resting or gripping hand, made in a stable rig-local coordinate frame."""
    p = V(at)
    out = sign * X

    def q(x, y, z):
        return p + V((x * sign, y, z)) * size

    palm(
        b,
        [
            (q(0.0, -0.002, 0.033), 0.024 * size, 0.0145 * size),
            (q(0.0, -0.004, 0.023), 0.031 * size, 0.0165 * size),
            (q(0.001, -0.001, 0.008), 0.0355 * size, 0.019 * size),
            (q(0.002, 0.002, -0.011), 0.0369 * size, 0.0174 * size),
            (q(0.0, 0.003, -0.030), 0.0354 * size, 0.0146 * size),
            (q(-0.004, 0.003, -0.041), 0.0283 * size, 0.0094 * size),
        ],
        out,
        skin,
        crease=grip,
    )
    for i, (l, w) in enumerate(((0.042, 0.0073), (0.0534, 0.0081), (0.061, 0.0089), (0.057, 0.0090))):
        y = (i - 1.5) * 0.0168
        w *= size
        pts = [
            q(0.002, y, -0.015),
            q(0.003, y * 1.025, -0.034),
            q(-0.001 - 0.0165 * grip, y * 1.032, -0.023 - l * 0.57),
            q(-0.008 - 0.032 * grip, y * 1.06, -0.025 - l * (0.79 if grip else 0.978)),
            q(-0.012 - 0.030 * grip, y * 1.078, -0.028 - l * (0.84 if grip else 1)),
        ]
        digit(
            b,
            pts,
            [w * 1.118, w, w * 0.887, w * 0.785, w * 0.243],
            [w * 1.09, w * 0.981, w * 0.92, w * 0.817, w * 0.253],
            skin,
            out,
            quality=1,
            nail_color="C28F7B",
        )
    digit(
        b,
        [
            q(-0.003, 0.017, 0.023),
            q(-0.008, 0.033, 0.012),
            q(-0.013, 0.047, -0.001),
            q(-0.018 - 0.008 * grip, 0.052, -0.023),
            q(-0.022 - 0.008 * grip, 0.043, -0.033),
        ],
        [size * w for w in (0.015, 0.013, 0.0102, 0.0085, 0.0024)],
        [size * w for w in (0.014, 0.013, 0.0101, 0.0092, 0.0024)],
        skin,
        out,
        quality=1,
        nail_color="C28F7B",
    )


def cuff(b, wrist, shoulder, fuzzy, border, *, wide=0.056, ring=0.0305, phase=0, tilt=0):
    """A tailored open hem, broken elbow folds and a double seam along the grain."""
    p, q = V(wrist), V(shoulder)
    d = q - p
    axis = d.normalized()
    v = axis.cross(Z).normalized()
    u = v.cross(axis).normalized()
    n = 50
    params = [
        (0, ring * 0.94),
        (0.017, ring * 1.013),
        (0.035, ring * 1.067),
        (0.058, ring * 1.04),
        (0.073, ring * 1.058),
        (0.107, ring * 1.19),
        (0.123, ring * 1.31),
        (0.16, ring * 1.38),
        (0.21, wide * 0.9),
        (0.32, wide * 0.829),
        (0.41, wide * 0.777),
        (0.45, wide * 0.835),
        (0.52, wide * 0.948),
        (0.7, wide),
        (0.9, wide * 1.087),
        (1, wide * 1.115),
    ]

    def surface(t, r, a, extra=0):
        # Spiral under stress at the wrist, shallow accordion pleats at the elbow.
        wrinkle = 0.00243 * sin(7 * a + t * 7 + phase) + 0.00133 * cos(14 * a - t * 43 + phase)
        wrinkle += 0.00345 * sin(19 * pi * t + 0.92 * cos(a + phase)) * exp(-(((t - 0.18) / 0.12) ** 2))
        wrinkle += 0.0046 * sin(13 * pi * t + 2.1 * cos(a + 0.5)) * exp(-(((t - 0.49) / 0.22) ** 2))
        bend = Z * 0.011 * sin(pi * t) + v * tilt * sin(pi * t)
        return p + d * t + bend + (v * cos(a) + u * sin(a)) * (r + wrinkle + extra)

    rs = [[surface(t, r, i * tau / n) for i in range(n)] for t, r in params]
    b.rings(rs, fuzzy, cap=True)
    for j in (1, 3, 5):
        b.path(rs[j] + [rs[j][0]], 0.00091, border, n=6)
        for i in range(n):
            a = i * tau / n
            t, r = params[j]
            b.rod(surface(t, r, a, 0.0013), surface(t, r, a + 0.053, 0.00125), 0.00049, border, n=4)
    for side in (1.771, 1.854):
        b.path(
            [surface(t, r, side + sin(pi * t) * 0.043, 0.0014) for t, r in params[4:]],
            0.00083,
            border,
            n=5,
        )


def gripped_handlebar(b, grip_center, axis, sleeve_rear, sign, shade="CB967D"):
    """The posed hand wraps the actual swept grip (16.5 mm tube), not a guessed box."""
    g = V(grip_center)
    ax = V(axis).normalized()
    f = (Y - ax * ax.dot(Y)).normalized()
    skin = mat_skin_stylized(shade, "Lane rider · tanned skin")
    wool = mat_cotton("74807E", "Cyclist · grey cuff", 0.267)
    hem = mat_cotton("616E6D", "Cyclist · binding", 0.18)
    wrist = g - f * 0.056 + Z * 0.036
    cuff(
        b,
        wrist - f * 0.013,
        V(sleeve_rear),
        wool,
        hem,
        wide=0.058,
        ring=0.031,
        phase=1.5 * sign,
        tilt=sign * 0.011,
    )
    palm(
        b,
        [
            (wrist - f * 0.017, 0.0265, 0.018),
            (wrist, 0.031, 0.019),
            (g - f * 0.033 + Z * 0.035, 0.0356, 0.016),
            (g - f * 0.011 + Z * 0.0295, 0.0379, 0.0164),
            (g + f * 0.004 + Z * 0.0225, 0.0342, 0.0115),
        ],
        Z,
        skin,
    )
    for j in range(4):
        a = g + ax * (j - 1.5) * 0.0163
        r = 0.0254 + j * 0.00022
        pp = [a - f * 0.019 + Z * 0.0295] + [
            a + (Z * sin(t) + f * cos(t)) * r for t in (1.747, 1.035, 0.254, -0.49, -1.12, -1.824)
        ]
        wr = 0.0092 - 0.00047 * abs(j - 1)
        digit(
            b,
            pp,
            [wr * 1.12, wr, wr * 0.93, wr * 0.74, wr * 0.24],
            [wr * 1.10, wr * 0.938, wr * 0.874, wr * 0.83, wr * 0.24],
            skin,
            f,
            quality=2,
        )
    a = g - ax * 0.043
    digit(
        b,
        [
            wrist - ax * 0.023 - Z * 0.004,
            a - f * 0.031 + Z * 0.018,
            a - f * 0.034 - Z * 0.006,
            a - f * 0.022 - Z * 0.019,
            a - ax * 0.003 - f * 0.013 - Z * 0.025,
        ],
        [0.0139, 0.0119, 0.0101, 0.0082, 0.0026],
        [0.0147, 0.012, 0.0108, 0.0081, 0.0026],
        skin,
        -f,
        quality=2,
    )
    return wrist
