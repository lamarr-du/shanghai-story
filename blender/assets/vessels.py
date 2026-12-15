"""Huangpu workboats: form the hull by stations, build the rooms behind the glass.

The ships are set designs interpreted from passenger/commuter boat photography,
not measured replicas of a named vessel. The story camera uses a reduced set.
"""

from math import sin, pi, tau
from random import Random
from mathutils import Vector as V
from blender.core.craft import Batch, X, Y, Z, pivot, lit, paint, cubic, arc, schedule, aim
from blender.core.materials import _new_mat, hex_to_linear
from blender.core.lighting import add_light
from .streets import lettering
from blender.core.surfacing import Surface, surface


def _station(points, i, k, u):
    a, b = points[i], points[i + 1]
    da = (b[k] - points[max(i - 1, 0)][k]) * (a[0] - b[0]) / (points[max(i - 1, 0)][0] - b[0])
    db = (
        (points[min(i + 2, len(points) - 1)][k] - a[k])
        * (b[0] - a[0])
        / (points[min(i + 2, len(points) - 1)][0] - a[0])
    )
    return (
        (2 * u**3 - 3 * u**2 + 1) * a[k]
        + (u**3 - 2 * u**2 + u) * da
        + (-2 * u**3 + 3 * u**2) * b[k]
        + (u**3 - u**2) * db
    )


def _glaze(name, shade, strength=0.06):
    m, _, _ = _new_mat(name)
    g = Surface(m)
    c = hex_to_linear(shade)
    g.finish(c, 0.195, metal=0.19, coat=0.12)
    g.bs.inputs["Transmission Weight"].default_value = 0.63
    g.bs.inputs["Emission Color"].default_value = c
    g.bs.inputs["Emission Strength"].default_value = strength
    g.bs.inputs["IOR"].default_value = 1.244
    return m


def _bulkhead(
    b,
    x0,
    x1,
    width,
    z,
    top,
    bottom,
    glass,
    post,
    *,
    fore_slope=0.0,
    tall=2.28,
    bays=11,
    roof=1.0,
    open_ends=False,
):
    """Seat backs, raked wheelhouse glass and inset window jambs, not white window cards."""
    high = z + tall
    half = width * 0.5
    panel = (x1 - x0) / bays
    for side in (-1, 1):
        y = side * half
        # Lower plate stops at the sill. The window reveal is empty where glazing is fitted.
        b.box(((x0 + x1) * 0.5, y, z + 0.302), (x1 - x0, 0.097, 0.604), bottom)
        b.box(
            ((x0 + x1) * 0.5 - 0.5 * fore_slope, y, high - 0.133),
            (x1 - x0 - fore_slope, 0.112, 0.29),
            top,
        )
        for i in range(bays):
            a = x0 + i * panel + 0.126
            c = x0 + (i + 1) * panel - 0.127
            slope = fore_slope if i == bays - 1 else 0
            gap = not open_ends or i not in (0, bays - 1)
            if gap:
                b.poly(
                    [
                        (a, y - 0.087 * side, z + 0.627),
                        (c, y - 0.087 * side, z + 0.627),
                        (c - slope, y - 0.087 * side, high - 0.249),
                        (a, y - 0.087 * side, high - 0.249),
                    ],
                    glass,
                )
            b.beam((a, y, z + 0.602), (a, y, high - 0.196), 0.119, post, 0.108)
            b.rod(
                (a - 0.028, y + 0.005 * side, z + 0.63),
                (c + 0.03, y + 0.005 * side, z + 0.63),
                0.036,
                post,
                n=6,
            )
            b.rod(
                (a - 0.028, y + 0.005 * side, high - 0.256),
                (c - slope + 0.03, y + 0.005 * side, high - 0.256),
                0.03,
                post,
                n=6,
            )
            if gap and i % 2 == 0:
                b.beam(
                    (0.5 * (a + c) - 0.2 * slope, y - 0.026 * side, z + 0.626),
                    (0.5 * (a + c) - 0.2 * slope, y - 0.026 * side, high - 0.251),
                    0.043,
                    post,
                    0.048,
                )
        a = V((x1, y, z + 0.602))
        b.beam(a, a + V((-fore_slope, 0, tall - 0.792)), 0.118, post, 0.108)
        if not open_ends:
            b.beam((x0, y, z + 0.48), (x0, y, high), 0.13, post, 0.12)
    # Trapezoidal wheelhouse screens. Each has its own weather seal.
    for x, lean in ((x0, 0), (x1, fore_slope)):
        if open_ends:
            continue
        for j in range(4):
            a = -half + j * width / 4
            c = a + width / 4
            b.prism([(x, a, z), (x, c, z), (x, c, z + 0.602), (x, a, z + 0.602)], X * 0.095, bottom)
            b.poly(
                [
                    (x, a + 0.068, z + 0.63),
                    (x, c - 0.068, z + 0.63),
                    (x - lean, c - 0.068, high - 0.233),
                    (x - lean, a + 0.068, high - 0.233),
                ],
                glass,
            )
            b.beam((x, a, z + 0.458), (x - lean, a, high - 0.15), 0.122, post, 0.12)
            b.beam((x - lean, a, high - 0.126), (x - lean, c, high - 0.126), 0.266, top, 0.139)
    # Rounded eaves with a drip ledge. Camber crosses the entire canopy.
    if roof:
        rows = []
        for x, f in (
            (x0 - 0.43, 0.90),
            (x0 - 0.26, 1),
            (x1 - fore_slope + 0.22, 1),
            (x1 - fore_slope + 0.34, 0.93),
        ):
            rows.append(
                [
                    (x, half * 1.097 * u * f, high + 0.18 - 0.23 * u * u)
                    for u in (-1, -0.83, -0.46, 0, 0.46, 0.83, 1)
                ]
            )
        b.rings(rows, top, loop=False)
        for side in (-1, 1):
            b.path([row[0 if side == -1 else -1] for row in rows], 0.063, bottom, n=7)
            b.rod(
                (x0 - 0.26, side * half * 1.096, high - 0.043),
                (x1 - fore_slope + 0.19, side * half * 1.096, high - 0.043),
                0.043,
                top,
                n=7,
            )
    return panel


def _wake_shader(name, shade, shift=0, short=False):
    m, _, _ = _new_mat(name)
    g = Surface(m)
    coords = g.node("TexCoord", -1550, -100).outputs["UV"]
    sep = g.node("SeparateXYZ", -1320, 330)
    g.wire(coords, sep.inputs[0])
    t, v = sep.outputs[0], sep.outputs[1]
    n = g.node("TexNoise", -880, 150)
    n.noise_dimensions = "4D"
    g.wire(g.stretch((12.8, 3.7, 1), -30, coords), n.inputs["Vector"])
    n.inputs["Scale"].default_value = 1.83
    n.inputs["Detail"].default_value = 2.6
    n.inputs["Roughness"].default_value = 0.58
    n.inputs["Distortion"].default_value = 0.24
    schedule(
        n.inputs["W"],
        "default_value",
        [(1 - shift, 0.23), (180 - shift, 1.87), (320 - shift, 3.151)],
        linear=True,
    )
    wave = g.node("Math", -640, 450)
    wave.operation = "MULTIPLY"
    g.wire(t, wave.inputs[0])
    wave.inputs[1].default_value = 5.4 if short else 9.7
    fract = g.node("Math", -450, 460)
    fract.operation = "FRACT"
    g.wire(wave.outputs[0], fract.inputs[0])
    swell = g.col(
        fract.outputs[0],
        [
            (0.04, (0.16, 0.16, 0.16, 1)),
            (0.31, (1, 1, 1, 1)),
            (0.47, (0.72, 0.72, 0.72, 1)),
            (0.72, (0.16, 0.16, 0.16, 1)),
            (0.96, (0.12, 0.12, 0.12, 1)),
        ],
        x=-270,
        y=580,
    )
    fall = g.col(
        v,
        [
            (0.02, (0, 0, 0, 1)),
            (0.37, (0.91, 0.91, 0.91, 1)),
            (0.66, (0.72, 0.72, 0.72, 1)),
            (0.98, (0, 0, 0, 1)),
        ],
        x=-520,
        y=280,
    )
    tail = g.col(
        t,
        [
            (0, (0.55, 0.55, 0.55, 1)),
            (0.07, (1, 1, 1, 1)),
            (0.48, (0.48, 0.48, 0.48, 1)),
            (1, (0, 0, 0, 1)),
        ],
        x=-460,
        y=-60,
    )
    noise = g.map(n.outputs["Fac"], 0.014, 0.79, 0.31, 0.72, x=-470, y=-290)
    opacity = g.blend(g.blend(swell, fall, y=360), g.blend(tail, noise, y=0), x=65, y=180)
    g.finish(
        g.col(n.outputs["Fac"], [(0.3, "45636B"), (0.79, shade)]),
        0.582,
        g.bump(n.outputs[0], 0.035, 0.45),
    )
    g.bs.inputs["Emission Color"].default_value = hex_to_linear("8299A6")
    g.bs.inputs["Emission Strength"].default_value = 0.201 if short else 0.126
    transparency = g.node("BsdfTransparent", 230, -250)
    mix = g.node("MixShader", 490, 50)
    g.wire(opacity, mix.inputs[0])
    g.wire(transparency.outputs[0], mix.inputs[1])
    g.wire(g.bs.outputs[0], mix.inputs[2])
    g.wire(mix.outputs[0], next(x for x in g.tree.nodes if x.type == "OUTPUT_MATERIAL").inputs[0])
    return m


def _wake(vessel, origin, heading, scale, phase):
    # Wake follows X/Y but not the tide-induced heave or pitch of the boat.
    stage = pivot(vessel.name + "_WaterTrace", at=origin, yaw=heading)
    stage.scale = (scale,) * 3
    hold = stage.constraints.new("COPY_LOCATION")
    hold.target = vessel
    hold.use_z = False
    h = Batch(vessel.name + " · projected wave field", stage)
    uv = []
    for s in (-1, 1):
        for branch in range(3):
            short = branch == 2
            mat = _wake_shader(
                vessel.name + f" · turbulent arm {s}/{branch}",
                "B3CBD3" if branch == 0 else "8FABB5",
                phase,
                short,
            )
            for j in range(42):
                row = []
                for k in range(2):
                    t = (j + k) / 42
                    x = (12.8 - 94 * t) if not short else (-12.4 - 54 * t)
                    y = (
                        (3.15 + 31 * t**1.16 + 0.6 * branch + 0.33 * sin(17 * t + s))
                        if not short
                        else (1.1 + 1.1 * sin(5.3 * t))
                    )
                    wd = (
                        (0.126 + 0.69 * t + 0.76 * t**2) * (1 + 0.18 * branch)
                        if not short
                        else (0.32 + 1.88 * t)
                    )
                    a = V((x, (y - wd) * s, (0.018 + 0.004 * branch) / scale))
                    c = V((x, (y + wd) * s, (0.018 + 0.004 * branch) / scale))
                    row.extend([(a, (t, 0)), (c, (t, 1))])
                row = [row[i] for i in (0, 1, 3, 2)]
                if s == 1:
                    row.reverse()
                h.poly([p for p, _ in row], mat)
                uv.extend(p for _, p in row)
    obj = h.build(shadow=False)
    layer = obj.data.uv_layers.new(name="WakeAgeAndSpan")
    layer.data.foreach_set("uv", [x for pair in uv for x in pair])


def passenger_boat(name, at, heading=0, scale=1, *, phase=0, role="ferry", col=None):
    """Boat travels in +X. 'launch' fits pilot boats, 'ferry' bicycle-capable commuter vessels."""
    root = pivot(name, at=at, yaw=heading, col=col)
    root.scale = (scale,) * 3
    rng = Random(8047)
    hull = surface("Launch · blue steel over primer", "244B67", "paint", 0.47, 0.29, scale=0.42)
    antifoul = surface("Launch · waterline antifouling", "624039", "paint", 0.59, 0.21)
    ivory = surface("Launch · salt ivory enamel", "C6D3D3", "paint", 0.46, 0.19, scale=0.6)
    lower = surface("Launch · blue-grey painted steel", "486677", "paint", 0.47, 0.25)
    rubber = surface("Launch · opaque rubber guard", "263336", "paint", 0.72, 0.04)
    grain = surface("Launch · scored deck", "5E6B6F", "street", 0.72, scale=0.46)
    bronze = surface("Launch · dark trim", "374A51", "steel", 0.523, 0.56, contrast=0.48)
    metal = surface("Launch · weathered tube", "A7B3B7", "steel", 0.33, 0.72, scale=0.41)
    safety = surface("Launch · lifebuoy orange", "C46137", "paint", 0.57, 0.07)
    waterline = surface(
        "Launch · fouling water mark", "33352E", "stone", 0.82, 0.06, scale=1.5, contrast=0.42
    )
    window = _glaze("Launch · tinted glazing", "809CA8", 0.077)
    # Bronze and enamel still respond to ambient reflection on the night set.
    for m, h, v in (
        (ivory, "D8E1E4", 0.712),
        (lower, "86A6BD", 0.324),
        (metal, "B0BCC7", 0.48),
        (safety, "D88854", 0.12),
        (hull, "7194A3", 0.074),
        (rubber, "657C82", 0.041),
    ):
        s = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        s.inputs["Emission Color"].default_value = hex_to_linear(h)
        s.inputs["Emission Strength"].default_value = v

    b = Batch(name + " · waterline stations and welded deck", root)
    # x, maximum beam, gunwale, keel. Smoother at the shoulders than a prism.
    station = [
        (-13.92, 2.22, 2.121, -0.54),
        (-13.18, 2.91, 2.054, -0.67),
        (-10.8, 3.54, 2.007, -0.97),
        (-6.8, 3.70, 1.986, -1.17),
        (1.4, 3.69, 1.99, -1.27),
        (7.4, 3.40, 2.07, -1.20),
        (10.8, 2.65, 2.133, -1.02),
        (13.4, 1.62, 2.366, -0.77),
        (14.68, 0.536, 2.543, -0.11),
        (15.04, 0.058, 2.491, 0.39),
    ]
    rows = []
    sections = [
        (0, 0.014),
        (0.1, 0.51),
        (0.24, 0.805),
        (0.37, 0.948),
        (0.497, 0.982),
        (0.51, 0.988),
        (0.56, 0.994),
        (0.68, 1),
        (0.86, 0.984),
        (0.94, 0.978),
        (1, 0.981),
    ]
    for i, (a, c) in enumerate(zip(station, station[1:])):
        for j in range(5 + (i == len(station) - 2)):
            u = j / 5
            x = a[0] + u * (c[0] - a[0])
            w, gun, keel = (_station(station, i, k, u) for k in (1, 2, 3))
            rows.append(
                [
                    (x, side * w * width, keel + t * (gun - keel))
                    for side, ss in ((-1, sections[::-1]), (1, sections[1:]))
                    for t, width in ss
                ]
            )
    for i in range(len(rows[0]) - 1):
        m = (
            rubber
            if i in (0, len(rows[0]) - 2)
            else ivory
            if i in (1, len(rows[0]) - 3)
            else waterline
            if i in (5, len(rows[0]) - 7)
            else antifoul
            if 6 <= i < len(rows[0]) - 7
            else hull
        )
        b.rings([row[i : i + 2] for row in rows], m, loop=False)
    b.poly(rows[0], hull)
    b.poly(rows[-1][::-1], ivory)
    lu = [V(row[0]) for row in rows]
    ru = [V(row[-1]) for row in rows]
    b.rings([[a, c] for a, c in zip(lu, ru)], grain, loop=False)
    gold = surface("Launch · oxidised mustard sheer stripe", "AB8C42", "paint", 0.492, 0.25, scale=0.611)
    gb = next(n for n in gold.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    gb.inputs["Emission Color"].default_value = hex_to_linear("DFC690")
    gb.inputs["Emission Strength"].default_value = 0.171
    for side, row in ((-1, lu), (1, ru)):
        # The continuous skirt narrows as the sheer turns towards the stem.
        if role != "launch":
            b.rings(
                [
                    [p - Z * 0.273 + Y * side * 0.073, p - Z * 0.455 + Y * side * 0.082]
                    for p in row[1:-2]
                ],
                gold,
                loop=False,
            )
            lettering(
                "SHANGHAI FERRY",
                (-4.035, side * 3.685, 1.616),
                0.286,
                "D6D7D1",
                root,
                pi if side == 1 else 0,
                "Enamel stencil on ferry",
                0.0041,
            )
        b.path([p + Y * 0.038 * side - Z * 0.199 for p in row], 0.096, rubber, 8)
        b.path([p - Z * 0.004 for p in row], 0.065, metal, 7)
        b.path([p * 0.999 + Z * 0.292 for p in row[4:-4]], 0.041, metal, 6)
        for j in range(1, len(row) - 2, 2):
            if 12 < j < 27:
                continue
            p = row[j]
            d = (row[j + 1] - p) * 0.83
            b.rod(p, p + Z * 0.293, 0.028, ivory, n=6)
            b.rod(p + Z * 0.067, p + d + Z * 0.067, 0.022, metal, n=6)
    # Black chafing pads and deck fasteners at known docking zones.
    for side in (-1, 1):
        for i, x in enumerate((-10.9, -8.42, -3.96, -1.6, 3.54, 6.32, 9.3)):
            y = side * (3.63 if 0 < i < 6 else 3.27)
            b.lathe(
                (x, y, 1.655),
                [(0.166, -0.62), (0.184, -0.55), (0.184, 0.59), (0.155, 0.625)],
                rubber,
                n=12,
                cap=True,
            )
            b.path(
                cubic((x, y * 0.944, 2.02), (x + 0.29, y, 2.11), (x + 0.17, y, 1.92), (x, y, 1.748), 8),
                0.035,
                bronze,
                n=6,
            )
            if i % 2:
                for s in (-1, 1):
                    b.rod(
                        (x + s * 0.36, y * 0.82, 2.02),
                        (x + s * 0.36, y * 0.82, 2.278),
                        0.078,
                        metal,
                        0.064,
                        n=8,
                    )
                    b.rod(
                        (x + s * 0.36, y * 0.82, 2.293),
                        (x + s * 0.36, y * 0.82, 2.327),
                        0.114,
                        bronze,
                        n=8,
                    )
            b.box((x + 0.53, y * 0.982, 1.729), (0.16, 0.107, 0.085), bronze)
    b.build()

    c = Batch(name + " · occupied cabin and open wheel deck", root)
    low = 2.03
    pwidth = _bulkhead(
        c,
        -10.73,
        8.18,
        5.84,
        low,
        ivory,
        lower,
        window,
        bronze,
        bays=11,
        tall=2.258,
        fore_slope=0.339,
        open_ends=role != "launch",
    )
    ceiling = paint("C0B8A1", 0.689)
    panel_light = lit("FFE4AB", 2.79 if role != "launch" else 1.82)
    diffuse_windows = [
        lit(hex, level)
        for hex, level in (
            ("EFDBBB", 1.28),
            ("C4CDD1", 0.851),
            ("97ADBD", 0.59),
            ("BDA688", 0.815),
            ("C1BCAC", 1.117),
        )
    ]
    aisle = paint("72634D", 0.77)
    for k in range(11):
        x = -10.73 + (k + 0.58) * pwidth
        c.box((x, 0, 4.096), (pwidth * 0.81, 4.88, 0.101), ceiling)
        for y in (-1.848, 1.848):
            c.box((x, y, 4.034), (pwidth * 0.57, 0.315, 0.087), panel_light)
            if k not in (0, 10):
                # Soft interior light reflected by blinds and glazing, behind a genuine aperture.
                c.box(
                    (x, y * 1.421, 3.155),
                    (pwidth * 0.918, 0.035, 1.164),
                    diffuse_windows[(k // 3 + (y > 0)) % 5],
                )
                if k in (3, 6, 9):
                    c.box((x + 0.32, y * 1.463, 3.192), (0.311, 0.059, 1.086), bronze)
            if k % 4 != 0:
                # Seats stand behind the glass. Riders/hand rails are silhouettes, not stickers.
                seat = surface("Launch · saloon grey vinyl", "6F7C74", "paint", 0.651)
                c.box((x, y, 2.474), (pwidth * 0.77, 0.68, 0.143), seat)
                c.box((x + 0.36 * pwidth, y, 2.821), (0.2, 0.68, 0.732), aisle)
            if k in (1, 3, 6, 7, 8):
                z = rng.uniform(2.97, 3.54)
                c.ball((x + 0.26, y * 0.94, z), (0.176, 0.173, 0.226), "403A37", 10, 6)
                c.ball((x + 0.27, y * 0.94, z - 0.381), (0.327, 0.268, 0.303), "514B44", 8, 5)
    for side in (-1, 1):
        y = side * 3.03
        for i in range(17):
            x = -9.89 + i * 1.15
            c.rod((x, y, 4.271), (x, y, 5.342), 0.036, metal, n=6)
        for z in (4.585, 4.91, 5.354):
            c.rod((-10.77, y, z), (8.72, y, z), 0.039, metal, n=7)
        for x in (-9.66, 0.64, 6.98):
            c.path(arc((x, y * 1.011, 4.858), X * 0.344, Z * 0.342, n=33), 0.089, safety, n=9)
            for angle in (0, pi * 0.5, pi, 1.5 * pi):
                c.path(
                    arc((x, y * 1.013, 4.858), X * 0.344, Z * 0.342, angle - 0.123, angle + 0.123, 4),
                    0.093,
                    ivory,
                    n=8,
                )
        # Wide through gate and safety limits for wheels.
        for x in (-12.682, 10.943):
            c.rod((x, y * 0.87, 2.19), (x, y * 0.87, 3.36), 0.083, lower, n=8)
            c.beam((x - 0.043, -2.51, 2.261), (x - 0.043, 2.51, 2.261), 0.076, safety, 0.109)
    wheel = _glaze("Launch · wheelhouse smoked panes", "7C9AAE", 0.185)
    _bulkhead(
        c, 3.25, 8.334, 4.36, 4.437, ivory, lower, wheel, bronze, bays=4, tall=2.054, fore_slope=0.672
    )
    c.box((5.79, 0, 5.094), (2.65, 2.9, 0.414), bronze)
    c.box((6.14, 0, 6.33), (3.69, 3.376, 0.078), lit("F5CC8A", 0.585))
    for j in range(2):
        x = -4.36 - j * 2.18
        c.box((x, 0.02, 5.024), (1.67, 2.51, 1.47), lower)
        for k in range(10):
            c.rod(
                (x - 0.78 + k * 0.173, -1.293, 5.062),
                (x - 0.78 + k * 0.173, -1.293, 5.645),
                0.024,
                bronze,
                n=4,
            )
    for x, y, z in ((5.276, 0, 6.558), (-8.103, 0, 4.386)):
        c.rod((x, y, z), (x, y, z + 2.991), 0.071, metal, 0.043, n=10)
        c.rod((x, y - 0.667, z + 1.734), (x, y + 0.667, z + 1.734), 0.045, metal, n=8)
        c.ball((x, y, z + 2.995), 0.127, lit("FFECE0", 4.7), 12, 7)
        c.rod((x, y, z + 2.143), (x, y, z + 3.634), 0.022, bronze, 0.011, n=6)
        for s, navigation in ((-1, "D64133"), (1, "57B574")):
            c.ball((x, y + s * 0.668, z + 1.791), 0.101, lit(navigation, 4.21), 10, 6)
    radar = pivot(name + "_Scanner", root, (4.981, 0.0, 8.458))
    box = Batch(name + " · running radar", radar)
    box.box((0, 0, 0), (1.171, 0.124, 0.132), ivory)
    box.build(0.021, 2)
    schedule(
        radar, "rotation_euler", [(1 - phase, (0, 0, 0)), (310 - phase, (0, 0, -12 * tau))], linear=True
    )
    for k in range(17):
        x = 9.31 + 0.119 * k
        for y in (-0.228, 0.228):
            c.box((x, y, 2.053), (0.052, 0.408, 0.036), bronze)
    c.build(0.012, 2)
    if role != "launch":
        for side in (-1, 1):
            for x in (-7.12, 0.76, 6.83):
                lamp = add_light(
                    "Ferry · shaded side lights",
                    "AREA",
                    (x, side * 3.213, 4.322),
                    energy=(4.83 + 8.7 * scale * scale),
                    color_hex="FFDFB9",
                    size=1.32,
                )
                lamp.data.shape = "RECTANGLE"
                lamp.data.size_y = 0.16
                aim(lamp, (x - 0.48, side * 3.766, 2.281))
                lamp.parent = root
    _wake(root, at, heading, scale, phase)
    return root
