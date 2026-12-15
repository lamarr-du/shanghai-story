"""Stitched panels and footwear last geometry analysed in the rig's rest frame."""

from math import cos, sin, tau, pi
from mathutils import Vector as V

from blender.core.craft import X, Y, Z, arc, paint
from blender.core.materials import mat_cotton
from blender.core.surfacing import surface


def stitch(b, pts, color, step=0.006, span=0.62, radius=0.00052):
    """Running thread along the sewn surface rather than an oversized solid stripe."""
    pts = list(map(V, pts))
    runs = [0.0]
    for a, c in zip(pts, pts[1:]):
        runs.append(runs[-1] + (c - a).length)
    total = runs[-1]
    i = 0
    for j in range(int(total / step)):
        s = 0.25 * step + j * step
        while runs[i + 1] < s:
            i += 1
        a = pts[i].lerp(pts[i + 1], (s - runs[i]) / max(1e-9, runs[i + 1] - runs[i]))
        d = (pts[i + 1] - pts[i]).normalized()
        b.rod(a, a + d * (step * span), radius, color, radius * 0.79, n=4, cap=False)


def lapels(b, binding, thread, collar, lining, hero):
    """Tapered collar cover with an actual seam allowance and interrupted front collar gap."""
    nc = 57
    sections = [
        (0.459, 0.110, 0.091),
        (0.47, 0.099, 0.087),
        (0.481, 0.088, 0.081),
        (0.494, 0.080, 0.076),
        (0.509, 0.074, 0.071),
        (0.523, 0.0715, 0.069),
        (0.536, 0.071, 0.067),
    ]
    rings = []
    for j, (z, x, y) in enumerate(sections):
        rows = []
        for i in range(nc):
            a = (pi / 2 + 0.121) + (tau - 0.242) * (i / (nc - 1))
            h = (
                z
                + 0.0036 * cos(a - 0.361) * (0.45 + 0.55 * j / 6)
                + 0.0066 * max(0, -sin(a))
                - 0.0068 * max(0, sin(a))
            )
            r = 0.00177 * sin(12 * a - j * 0.615) * sin(pi * j / 7)
            rows.append(V(((x + r) * cos(a), (y + r) * sin(a) + 0.0038, h)))
        rings.append(rows)
    b.rings(rings, collar, loop=False)
    b.rings(
        [[p - V((p.x, p.y, 0)).normalized() * 0.0036 - Z * 0.0006 for p in row[::-1]] for row in rings],
        lining,
        loop=False,
    )
    for row in (rings[0], rings[-1]):
        b.path(row, 0.00215 if hero else 0.00119, binding, n=8)
        stitch(b, row, thread, 0.00449, 0.696, 0.00038 if hero else 0.00044)
    for i in (0, -1):
        b.path([r[i] for r in rings], 0.00203 if hero else 0.00118, binding, n=8)


def boot(b, leather, sign, name):
    """Laced ankle boots. Lowest outsole plane remains exactly 54 mm below the ankle."""
    outsole = surface("Boot · carbon rubber sole", "25282A", "paint", 0.78, 0.037, scale=1.22)
    welt = surface("Boot · scored welt leather", "695044", "wood", 0.63, scale=0.954)
    welt_line = paint("9D8272", 0.53)
    toe = surface(
        "Boot · waxed toe cap",
        "593F39" if "Zhangyuan" in name else "423A32",
        "paint",
        0.479,
        0.18,
        scale=0.81,
    )
    lace = mat_cotton("97836E", "Boot · hemp laces", 0.25)
    eye = paint("756555", 0.351, 0.784)

    # Toe tucks one side in, the sole gets a squared heel and a wider ball.
    def last(z, rx, ry, front, step=None):
        row = []
        for i in range(66):
            a = tau * i / 66
            s, c = sin(a), cos(a)
            w = rx * (1 + 0.129 * s) * (1 - 0.067 * sign * c * (0.5 + 0.5 * s))
            var = max(-0.092, min(0.116, s * 0.135))
            yy = front + ry * s
            hh = z
            if step is not None:
                hh += step * max(0, s) ** 5
            row.append(V((w * c * (1 + var), yy, hh)))
        return row

    bottom = last(-0.054, 0.0479, 0.122, 0.051)
    low = last(-0.052, 0.053, 0.125, 0.052)
    high = last(-0.039, 0.055, 0.127, 0.052, 0.004)
    b.rings([bottom, low, high], outsole, cap=True)
    outer = last(-0.033, 0.053, 0.125, 0.052, 0.0034)
    b.rings([high, outer], welt)
    stitch(b, outer + [outer[0]], welt_line, 0.0046, 0.61, 0.00059)
    for z, rx, ry, front in [
        (-0.029, 0.0514, 0.12, 0.049),
        (-0.018, 0.050, 0.113, 0.051),
        (-0.006, 0.048, 0.102, 0.046),
        (0.008, 0.047, 0.089, 0.033),
        (0.029, 0.045, 0.068, 0.014),
        (0.045, 0.041, 0.052, 0),
        (0.055, 0.04, 0.051, -0.003),
    ]:
        rim = last(z, rx, ry, front, 0.0005)
        b.rings([outer, rim], leather, cap=False)
        outer = rim
        if z == -0.006:
            toe_lo = rim
        if z == 0.008:
            b.path([pt * 1.0038 for pt in rim[2:30]], 0.000593, welt, n=6)
            stitch(b, [pt * 1.005 for pt in rim[3:29]], welt_line, 0.00449, 0.53, 0.00042)
    b.poly(outer, leather)
    # A toe seam slopes toward the lip. Thin edge geometry catches light independently.
    b.path([(x * 0.9995, y + 0.00048, z + 0.00024) for x, y, z in toe_lo[4:30]], 0.000693, toe, n=6)
    for k in range(5):
        y = 0.029 + k * 0.013
        z = 0.036 - k * 0.0076
        for s in (-1, 1):
            q = V((s * 0.0198, y, z - 0.0013))
            b.path(arc(q, X * 0.00274, Y * 0.0021, n=13), 0.00089, eye, n=5)
        b.path(
            [
                (-0.0206, y - 0.003, z),
                (-0.0088, y + 0.001, z + 0.0027),
                (0.0044, y + 0.004, z + 0.0037),
                (0.0212, y + 0.011, z - 0.0009),
            ],
            0.00175,
            lace,
            n=7,
        )
    for s in (-1, 1):
        b.path(
            arc((s * 0.004, 0.027, 0.044), X * (s * 0.016), Y * 0.008, 0, pi, n=11), 0.00134, lace, n=5
        )
        b.rod((0, 0.024, 0.044), (s * 0.0234, 0.006, 0.036), 0.00135, lace, 0.00058, n=6)
    # The tread is inset so it cannot change the sole contact used by motion checks.
    for i in range(13):
        y = -0.054 + i * 0.0162
        for j in (-1, 1):
            b.box((j * 0.019, y, -0.0515), (0.025, 0.0089, 0.0048), outsole, (0, 0, j * 0.49))
