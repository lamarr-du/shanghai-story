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


def sightseeing_cruiser(name, at, heading=0, scale=1, *, phase=0):
    """Two illuminated public saloons on a displacement hull; profile is river-era,
    not a clone of the vehicle that carries the two cyclists in chapter five."""
    from math import cos

    root = pivot(name, at=at, yaw=heading)
    # A two-storey river cruiser plus walk-on deck, not the shorter
    # motorcycle ferry. Use the same metric profile in 01, 29 and 30.
    root.scale = (scale, scale, scale * 1.425)
    b = Batch(name + " · cambered tour hull and saloons", root)
    rng = Random(89318)
    enamel = surface("Sightseer · cream river enamel", "BCB6AA", "paint", 0.42, 0.18, scale=0.53)
    pigment = Surface(enamel)
    pigment.bs.inputs["Emission Color"].default_value = hex_to_linear("D6B38F")
    pigment.bs.inputs["Emission Strength"].default_value = 0.069
    hullshade = surface(
        "Sightseer · stained weathered gunwale", "9C9187", "paint", 0.55, 0.14, scale=0.52, contrast=0.87
    )
    skin = Surface(hullshade).bs.inputs
    skin["Emission Color"].default_value = hex_to_linear("927C67")
    skin["Emission Strength"].default_value = 0.057
    guard = surface("Sightseer · paint over vulcanized bump rail", "302D2B", "paint", 0.69, 0.18)
    scupper = paint("373233", 0.52, 0.46)
    steel = paint("A4A198", 0.26, 0.81)
    boot = surface("Sightseer · red oxide at draft mark", "64392E", "paint", 0.64, 0.12)
    teak = surface("Sightseer · dark cabin sole", "4B3D30", "wood", 0.47, scale=0.69)
    gold = lit("FFD9A5", 4.6)
    white = lit("FFECDB", 3.60)
    bulbs = (gold, white, lit("F2B678", 2.95))
    port = lit("E83322", 2.2)
    starboard = lit("47B585", 2.3)
    glass = _glaze("Sightseer · saloon safety glass", "E1DDCF", 0.021)
    pane = Surface(glass)
    pane.bs.inputs["Transmission Weight"].default_value = 0.86
    pane.bs.inputs["Metallic"].default_value = 0.05
    pane.bs.inputs["IOR"].default_value = 1.172
    panel = surface("Sightseer · satin maple cabin liner", "BC9976", "wood", 0.52, scale=0.62)
    room = Surface(panel)
    room.bs.inputs["Emission Color"].default_value = hex_to_linear("FFC380")
    room.bs.inputs["Emission Strength"].default_value = 0.67
    canopy = surface("Sightseer · dark top rail", "584941", "paint", 0.52, 0.15)
    lounge = surface("Sightseer · upper lounge sienna partition", "B28861", "wood", 0.51)
    sl = Surface(lounge)
    sl.bs.inputs["Emission Color"].default_value = hex_to_linear("EEC18B")
    sl.bs.inputs["Emission Strength"].default_value = 1.31
    shade = surface("Sightseer · aft canvas awning", "75695A", "silk", 0.64)
    hull = [
        (-16.8, 1.28, 2.31, -0.36),
        (-16.0, 3.02, 2.18, -0.69),
        (-13.8, 3.89, 2.10, -0.97),
        (-8, 4.11, 2.07, -1.12),
        (3, 4.11, 2.04, -1.12),
        (9.3, 3.91, 2.14, -0.86),
        (13.7, 2.64, 2.34, -0.53),
        (16.66, 0.21, 2.76, 0.21),
        (16.89, 0.02, 2.73, 1.29),
    ]
    stations = []
    for i in range(len(hull) - 1):
        for j in range(6):
            t = j / 6
            stations.append(
                (
                    hull[i][0] * (1 - t) + hull[i + 1][0] * t,
                    *[_station(hull, i, k, t) for k in (1, 2, 3)],
                )
            )
    stations.append(hull[-1])
    rows = []
    for x, w, z, k in stations:
        row = []
        for j in range(25):
            a = pi * j / 24
            row.append(
                (
                    x,
                    -max(0.011, w) * cos(a) * (1 - 0.24 * sin(a)),
                    z + (k - z) * sin(a) ** 0.90,
                )
            )
        rows.append(row)
    # Contiguous smooth hull with transverse draft material bands. Use actual
    # face slots rather than overlapping ribbons or an image texture.
    first_face = len(b.faces)
    b.rings(rows, hullshade, cap=True, soft=True)
    slot = [b.slots.setdefault(m, len(b.slots)) for m in (guard, boot, hullshade, enamel)]
    for k, (left, right) in enumerate(zip(rows, rows[1:])):
        for j in range(len(left)):
            nxt = (j + 1) % len(left)
            z = (left[j][2] + left[nxt][2] + right[j][2] + right[nxt][2]) * 0.25
            b.colors[first_face + k * len(left) + j] = slot[
                0 if z < 0.46 else 1 if z < 0.81 else 2 if z < 1.44 else 3
            ]
    for s in (-1, 1):
        for dz, thick, m in (
            (-0.067, 0.118, guard),
            (-1.31, 0.077, boot),
            (0.084, 0.046, steel),
        ):
            b.path(
                [(x, s * (w - 0.10 - 0.17 * abs(dz)), z + dz) for x, w, z, k in stations if z + dz > k],
                thick,
                m,
                n=8,
            )
    deck = [(x, -w, z + 0.025) for x, w, z, k in stations] + [
        (x, w, z + 0.025) for x, w, z, k in reversed(stations)
    ]
    b.poly(deck, teak)

    def camber(x, q):
        return 0.083 * sin(pi * (x + 16.8) / 33.7) - 0.021 * (q / 3.4) ** 2

    for f, (xl, xr, width, z, roof) in enumerate(
        ((-13.15, 12.02, 3.32, 2.25, 4.61), (-2.79, 8.61, 2.20, 5.20, 7.48))
    ):
        shell_start = len(b.p)
        b.box((0.5 * (xl + xr), 0, z + 0.05), (xr - xl, 2 * width + 0.20, 0.15), teak)
        vv = []
        for i in range(25):
            x = xl - 0.18 + (xr - xl + 0.36) * i / 24
            u = i / 24
            w = width + 0.18 - (0.98 if f else 0.65) * (abs(2 * u - 1) ** 27)
            ztop = roof + 0.119 + camber(x, 0)
            zz = roof - 0.073 + camber(x, w)
            vv.append(((x, -w, zz), (x, -w, ztop), (x, w, ztop), (x, w, zz)))
        b.rings(vv, enamel, cap=True, soft=False)
        b.box(
            (0.5 * (xl + xr) - 0.21, 0, roof + 0.17),
            (xr - xl - 0.43, 2 * width - 0.16, 0.16),
            enamel,
        )
        # Lit interior finishes have modeled room depth, not glowing panes.
        b.box(
            (0.5 * (xl + xr), 0, roof - 0.083),
            (xr - xl, 2 * width - 0.383, 0.037),
            panel,
        )
        b.box(
            (0.5 * (xl + xr), 0, z * 0.52 + roof * 0.48),
            (xr - xl, 0.162, roof - z - 0.224),
            panel,
        )
        if f:
            b.box((0.5 * (xl + xr), 0, 5.003), (xr - xl + 0.924, 2 * width + 0.69, 0.172), canopy)
        n = 12 if not f else 10
        step = (xr - xl) / n
        for s in (-1, 1):
            y = s * width
            for i in range(n):
                x = xl + (i + 0.5) * step
                b.box((x, y, z + 0.253), (step, 0.208, 0.419), enamel)
                if not f:
                    b.box((x, y + s * 0.121, z + 0.183), (step * 0.97, 0.043, 0.109), guard)
                if f and i in (2, 3, 6, 7):
                    b.box((x, y - s * 0.12, roof - 0.147), (step * 0.89, 0.1, 0.12), guard)
                    for da in (-0.4, 0, 0.4):
                        b.rod(
                            (x + da * step, y, z + 0.51),
                            (x + da * step, y, roof - 0.211),
                            0.041,
                            steel,
                            n=6,
                        )
                    continue
                if f and i in (1, 4, 8):
                    b.box((x, y + s * 0.103, z + 0.29), (step * 0.52, 0.043, 0.247), hullshade)
                b.box((x, y, roof - 0.177), (step, 0.251, 0.28), enamel)
                b.box(
                    (x, y, z * 0.49 + roof * 0.51),
                    (step - 0.43, 0.035, roof - z - 0.793),
                    glass,
                )
                b.box(
                    (x, y - s * (0.44 + 0.43 * (i % 3)), z * 0.47 + roof * 0.53),
                    (step * 0.83, 0.10, roof - z - 0.59),
                    (lounge if i % 5 not in (1, 3) else teak)
                    if f
                    else (panel if i % 4 != 2 else scupper),
                )
                b.box(
                    (x - step * 0.5, y, z * 0.46 + roof * 0.54),
                    (0.268, 0.292, roof - z),
                    enamel,
                )
                b.box(
                    (x, y + s * 0.027, roof - 0.394),
                    (step * 0.72, 0.114, 0.074),
                    bulbs[(i + f + s) % 3],
                )
                b.box((x, y - s * 0.28, z + 0.80), (step * 0.61, 0.15, 0.14), panel)
                b.box(
                    (x, y - s * 0.92, roof - 0.262),
                    (step * 0.64, 0.22, 0.05),
                    bulbs[(i + s) % 3],
                )
                b.box((x, y - s * 0.84, z + 0.53), (1.27, 0.59, 0.845), teak)
                b.box((x, y - s * 0.872, z + 0.95), (1.37, 0.64, 0.048), enamel)
                if i % 4 != 1:
                    person = x + rng.choice((-0.57, -0.29, 0.34, 0.65))
                    b.ball(
                        (person, y - s * 0.59, z + 1.21),
                        (0.20, 0.142, 0.36),
                        scupper,
                        n=12,
                        lat=5,
                    )
                    b.ball(
                        (person, y - s * 0.65, z + 1.612),
                        (0.127, 0.119, 0.147),
                        rng.choice((enamel, scupper, teak)),
                        n=10,
                    )
                if i % 4 == 0:
                    b.path(
                        arc(
                            (x + 0.26, y + s * 0.160, z + 0.58),
                            X * 0.245,
                            Z * 0.245,
                            n=24,
                        ),
                        0.058,
                        boot,
                        n=6,
                    )
            b.path(
                [
                    (xl - 0.44, y + s * 0.319, roof + 0.10),
                    (xr + 0.51, y + s * 0.319, roof + 0.10),
                ],
                0.058,
                steel,
                n=7,
            )
            for i in range(n + 1):
                x = xl + i * step
                b.rod(
                    (x, y + s * 0.387, roof + 0.111),
                    (x, y + s * 0.387, roof + 0.755),
                    0.040,
                    steel,
                    n=7,
                )
            if f:
                for zz in (roof + 0.37, roof + 0.753):
                    b.rod(
                        (xl, y + s * 0.39, zz),
                        (xr, y + s * 0.39, zz),
                        0.042,
                        steel,
                        n=7,
                    )
        for x in (xl, xr):
            for j in range(7):
                y = (j - 3) * width * 0.274
                b.box((x, y, z + 0.319), (0.28, width * 0.274, 0.61), enamel)
                b.box((x, y, z + 1.25), (0.092, width * 0.229, 1.22), glass)
                b.box((x, y + width * 0.149, z + 1.221), (0.249, 0.113, 1.42), enamel)
                b.box((x, y, roof - 0.21), (0.293, width * 0.274, 0.40), enamel)
        # Both end transoms rake as they rise; the top saloon is set
        # substantially behind the curving bow platform.
        for k in range(shell_start, len(b.p)):
            p0 = V(b.p[k])
            u = max(0.0, min(1.0, (p0.z - z) / (roof - z)))
            nose = max(0.0, (p0.x - (xr - 4.8)) / 4.8)
            stern = max(0.0, ((xl + 4.6) - p0.x) / 4.6)
            p0.x += u * ((1.23 if f else 0.78) * stern - (1.67 if f else 0.968) * nose)
            p0.y *= 1 - u * (0.19 if f else 0.16) * max(min(1.0, nose), min(1.0, stern))
            b.p[k] = p0
    # Real top-deck promenade. The aft half can be seen right through from
    # the lower shore viewpoint. Warm edge lights pick out standing travellers.
    gallery_z = 4.681
    walkway = surface("Sightseer · varnished open-grain deck", "755E46", "wood", 0.61, scale=0.71)
    navy = surface("Sightseer · upper deck padded benches", "4B4544", "silk", 0.74)
    wood = surface("Sightseer · brass and ash upper railing", "AE8865", "wood", 0.57, scale=0.61)
    rust = paint("6B473B", 0.53, 0.22)
    visitor = tuple(
        surface("Sightseer coat · " + c, c, "silk", 0.72)
        for c in (
            "383331",
            "4A4251",
            "796654",
            "AC9681",
            "AFACA0",
            "5E5550",
            "674642",
            "303841",
            "BCAB97",
        )
    )
    skins = tuple(paint(c, 0.64) for c in ("947359", "6F5145", "AB886F"))
    b.box((-8.173, 0, gallery_z + 0.069), (9.661, 6.17, 0.214), walkway)
    b.box((-8.19, 0, gallery_z - 0.098), (9.92, 6.25, 0.149), guard)
    for sign in (-1, 1):
        rail = []
        for i in range(15):
            x = -13.414 + i * 0.73
            y = sign * (3.11 - 0.88 * (max(0, (-11.8 - x) / 1.714) ** 1.6))
            q = (x, y, gallery_z + 0.996)
            rail.append(q)
            b.rod((x, y, gallery_z + 0.09), q, 0.052, steel, n=8)
            b.box((x, y, gallery_z + 0.142), (0.15, 0.13, 0.131), rust)
            if i % 3 == 1:
                b.ball((x, y - sign * 0.12, gallery_z + 0.284), 0.093, bulbs[(i + sign) % 3], n=9)
        b.path(rail, 0.078, wood, n=9)
        b.path([(x, y, z - 0.269) for x, y, z in rail], 0.042, steel, n=8)
        b.path([(x, y, z - 0.61) for x, y, z in rail], 0.034, steel, n=8)
        for i in range(3):
            x = -11.01 + i * 2.012
            b.box((x, sign * 0.87, gallery_z + 0.416), (1.65, 0.53, 0.148), navy)
            b.box((x, sign * 0.59, gallery_z + 0.561), (1.63, 0.103, 0.387), wood)
            for shift in (-0.59, 0.59):
                b.rod(
                    (x + shift, sign * 0.74, gallery_z + 0.098),
                    (x + shift, sign * 0.74, gallery_z + 0.398),
                    0.046,
                    steel,
                    n=7,
                )
    for i, (x, y) in enumerate(
        (
            (-12.22, -0.91),
            (-11.52, -2.41),
            (-10.62, -2.39),
            (-9.7, -1.31),
            (-8.88, -1.99),
            (-7.68, -2.29),
            (-6.13, -1.49),
            (-5.24, -2.16),
            (-4.1, -2.27),
            (-11.76, 1.96),
            (-10.31, 1.71),
            (-9.75, 2.16),
            (-7.83, 2.23),
            (-6.29, 1.79),
            (-4.44, 2.12),
        )
    ):
        p0 = V((x + rng.uniform(-0.15, 0.15), y, gallery_z + 0.178))
        h = rng.uniform(1.39, 1.88)
        m = visitor[(i * 7 + i // 5) % len(visitor)]
        sh = p0 + Z * (0.83 * h)
        dz = 0.25 if i % 4 == 0 else 0.0
        for sign in (-1, 1):
            q = p0 + X * (sign * 0.107) + Y * (sign * 0.068)
            b.path(
                [q + Z * 0.06, q + Z * (h * 0.274), p0 + X * (sign * 0.087) + Z * (h * 0.51)],
                h * 0.043,
                navy,
                n=6,
            )
            b.box(q + Z * 0.061, (h * 0.094, h * 0.138, 0.063), guard)
            elbow = sh + X * (sign * h * 0.162) + Z * (-h * 0.154 + dz)
            hand = elbow + Y * (0.155 + dz / 2) - Z * (0.131 - dz)
            b.path([sh + X * (sign * h * 0.138), elbow, hand], h * 0.044, m, n=6)
            b.ball(hand, h * 0.036, skins[i % 3], n=8)
        b.rings(
            [
                [
                    p0 + Z * (h * z) + X * (h * w * cos(j * pi / 5)) + Y * (h * d * sin(j * pi / 5))
                    for j in range(10)
                ]
                for z, w, d in (
                    (0.495, 0.081, 0.051),
                    (0.58, 0.107, 0.068),
                    (0.759, 0.147, 0.056),
                    (0.844, 0.091, 0.054),
                )
            ],
            m,
            cap=True,
        )
        b.ball(p0 + Z * (h * 0.939), (0.086, 0.091, 0.126), skins[i % 3], n=12)
        b.ball(p0 + Z * (h * 0.970), (0.085, 0.081, 0.076), guard, n=12)
    # Long exterior walking galleries. The open walkway stays outside the
    # indoor glass line, with breaks on the companionway, visible under the
    # overhanging wheelhouse and upper terrace rather than a second bus wall.
    canopy_cream = surface("Sightseer · ivory canopy underside", "BEB2A2", "paint", 0.72)
    seats = surface("Sightseer · satin walnut terrace seating", "795E43", "wood", 0.69)
    gravel = surface("Sightseer · non-slip upper wood planks", "786C59", "wood", 0.71)
    harness = paint("BBA98B", 0.446, 0.46)
    people_locations = []
    for sign in (-1, 1):
        z = 5.14
        p0 = (-4.6, sign * 2.77, z)
        p1 = (9.01, sign * 2.77, z)
        b.box((2.20, sign * 2.77, z), (13.72, 1.29, 0.22), gravel)
        b.rod(p0, p1, 0.048, harness, n=8)
        pts = []
        for k in range(16):
            x = -4.66 + 0.89 * k
            y = sign * (3.32 - 0.32 * max(0, (x - 7.1) / 2.0) ** 2)
            pts.append((x, y, z + 1.01))
            b.rod((x, y, z + 0.07), (x, y, z + 1.01), 0.048, harness, n=8)
            b.box((x, sign * 2.8, z - 0.17), (0.103, 0.95, 0.142), guard)
        b.path(pts, 0.059, wood, n=9)
        b.path([(x, y, z0 - 0.31) for x, y, z0 in pts], 0.028, steel, n=7)
        b.path([(x, y, z0 - 0.63) for x, y, z0 in pts], 0.028, steel, n=7)
        b.box((6.36, sign * 2.53, z + 2.557), (3.75, 1.68, 0.161), canopy_cream)
        for k in range(3):
            x = 4.64 + 1.49 * k
            b.rod((x, sign * 3.009, z + 0.07), (x, sign * 3.009, z + 2.57), 0.062, harness, n=8)
        for k, x in enumerate((-2.23, 0.30, 1.9, 3.22, 5.065, 6.62, 8.15)):
            if k in (0, 4, 6):
                b.box((x, sign * 2.37, z + 0.39), (1.16, 0.31, 0.084), seats)
                b.box((x, sign * 2.24, z + 0.59), (1.17, 0.054, 0.345), seats)
                b.box((x, sign * 2.38, z + 0.249), (0.83, 0.16, 0.245), guard)
            people_locations.append((x, sign * (2.747 + 0.16 * (k % 2)), z + 0.12, k % 3))
    for i, (x, y, z, pose) in enumerate(people_locations):
        m = visitor[(i * 3 + 2) % len(visitor)]
        a = V((x, y, z))
        f = 1 if y > 0 else -1
        h = 1.41 + 0.12 * (i % 4)
        tilt = V((0.19 * (pose == 1), 0.15 * f * (pose == 2), 0))
        spine = a + Z * (0.77 * h) + tilt
        hips = a + Z * (0.49 * h) + tilt * 0.24
        for sign in (-1, 1):
            ft = a + X * (sign * 0.108 + 0.07 * pose) + Y * (sign * 0.061)
            kn = ft.lerp(hips, 0.57) + Y * (0.08 * f * (pose == 2))
            b.path([ft + Z * 0.054, kn, hips + X * (sign * 0.105)], 0.078, navy, n=7)
            b.box(ft + Z * 0.026, (0.16, 0.23, 0.061), guard)
            shoulder = spine + X * (sign * 0.219)
            elbow = shoulder + V((sign * 0.089, 0.134 * f, -0.146))
            hand = elbow + V((sign * 0.043, 0.17 * f, 0.09 if pose else -0.16))
            b.path([shoulder, elbow, hand], 0.066, m, n=8)
            b.ball(hand, 0.054, skins[i % 3], n=8)
        b.lathe(
            hips, [(0.138, 0), (0.171, 0.09), (0.211, h * 0.274), (0.107, h * 0.358)], m, n=10, cap=True
        )
        b.ball(spine + Z * (h * 0.178), (0.086, 0.091, 0.121), skins[i % 3], n=12)
        b.ball(spine + Z * (h * 0.212), (0.086, 0.087, 0.074), guard, n=10)
    # Divided roof and mast above the really open gallery. The short canvas
    # awning only shelters the foremost bench, opening its silhouette aft.
    for x in (-7.34, -4.17):
        for sign in (-1, 1):
            b.rod((x, sign * 2.57, gallery_z + 0.12), (x, sign * 2.57, 7.67), 0.086, steel, n=8)
    for j in range(10):
        u = j / 10
        vv = (j + 1) / 10
        w = 2.93
        z = 7.69
        b.poly(
            [
                (-7.51, -w + 2 * w * u, z + 0.43 * sin(pi * u)),
                (-7.51, -w + 2 * w * vv, z + 0.43 * sin(pi * vv)),
                (-3.97, -w + 2 * w * vv, z + 0.38 * sin(pi * vv)),
                (-3.97, -w + 2 * w * u, z + 0.38 * sin(pi * u)),
            ],
            shade,
            soft=True,
        )
    flagtop = (-12.96, 0, 10.89)
    b.rod((-12.96, 0, gallery_z + 0.18), flagtop, 0.086, steel, n=10)
    b.rod((-12.96, 0, 8.31), (-12.96, -1.53, gallery_z + 0.24), 0.031, steel, n=7)
    mast_flag = (15.34, 0, 7.82)
    b.rod((15.34, 0, 2.938), mast_flag, 0.07, steel, n=9)
    b.ball((15.34, 0, 7.79), 0.137, white, n=10)
    b.rod((14.69, 0, 2.82), (15.32, 0, 4.63), 0.084, steel, n=10)
    b.rod((15.16, 0.747, 3.21), (16.44, 0, 3.71), 0.104, steel, n=9)
    b.rod((15.16, -0.747, 3.21), (16.44, 0, 3.71), 0.104, steel, n=9)
    for dy in (-0.97, 0.97):
        b.rod((14.21, dy, 2.88), (14.21, dy, 3.77), 0.053, steel, n=8)
        b.ball((14.21, dy, 3.81), 0.112, bulbs[1 if dy > 0 else 2], n=10)
    # The curved open foredeck, cutback upper room and bollard island each
    # occupy a different floor height and cast their own shadows.
    b.lathe(
        (14.11, 0, 2.54),
        [(0.68, 0), (0.624, 0.09), (0.44, 0.257), (0.54, 0.52), (0.51, 0.61)],
        guard,
        n=14,
        cap=True,
    )
    for sign in (-1, 1):
        points = [
            (12.22, sign * 3.03, 3.114),
            (14.23, sign * 2.28, 3.22),
            (15.63, sign * 0.901, 3.51),
            (16.68, 0, 3.68),
        ]
        b.path(points, 0.068, steel, n=9)
        for i, (x, y, z) in enumerate(points):
            b.rod((x, y, z - 0.66), (x, y, z), 0.049, steel, n=7)
            if i < 3:
                b.rod(
                    (x, y, z - 0.25),
                    (points[i + 1][0], points[i + 1][1], points[i + 1][2] - 0.25),
                    0.039,
                    guard,
                    n=6,
                )
    for k in range(8):
        x = -14.58 + k * 0.376
        z = 2.64 + k * 0.29
        b.box((x, 0, z), (0.43, 1.21, 0.092), teak)
        if k % 2 == 0:
            for d in (-1, 1):
                b.rod((x, d * 0.61, z), (x, d * 0.61, z + 0.76), 0.033, steel, n=7)
    for d in (-1, 1):
        b.rod((-14.67, d * 0.614, 3.41), (-11.82, d * 0.614, 5.52), 0.046, steel, n=7)
    # Segmented guards, rub pads, openings and a white drafting guide under
    # the forward stem give the profile separate physical depths.
    for sign in (-1, 1):
        for j, (xa, xb) in enumerate(
            (
                (-15.4, -12.6),
                (-12.1, -7.6),
                (-7.1, -2.4),
                (-1.9, 3.2),
                (3.72, 8.15),
                (8.66, 12.31),
                (12.83, 15.35),
            )
        ):
            sub = [(x, sign * (w + 0.037), z - 0.263) for x, w, z, _ in stations if xa < x < xb]
            if len(sub) > 1:
                b.path(sub, 0.122, guard, n=10)
                b.path([(x, y - sign * 0.015, z + 0.106) for x, y, z in sub], 0.047, hullshade, n=7)
        for x, y in ((-12.2, 3.98), (-10.17, 4.06), (3.21, 4.07), (7.76, 3.85), (10.89, 3.24)):
            z = 1.73 if x < 9 else 1.93
            p = (x, sign * (y + 0.11), z)
            b.path(arc(p, X * 0.114, Z * 0.34, 0, 2 * pi, n=17), 0.072, guard, n=8)
        # Posts and bronze ropes are on the outside edge of the walkaround.
        for z, y, l1, l2 in ((3.26, 3.73, -14.38, 13.23), (6.04, 3.17, -12.08, 10.38)):
            pts = []
            for j in range(17):
                x = l1 + (l2 - l1) * j / 16
                yf = (y - 0.22 * (abs(j - 8) / 8) ** 3) * sign
                q = (x, yf, z)
                b.rod((x, yf, z - 0.72), q, 0.055, steel, n=7)
                pts.append(q)
            b.path(pts, 0.047, steel, n=8)
            b.path([(x, y, z - 0.259) for x, y, z in pts], 0.031, guard, n=6)
    b.rod((13.02, 0, 2.6), (16.64, 0, 2.92), 0.078, steel, n=8)
    b.path([(14.74, -0.67, 2.61), (16.74, 0, 2.78), (14.74, 0.67, 2.61)], 0.087, steel, n=8)
    # Pilot bridge has an independent forward rake and dark consoles.
    b.box((8.605, 0, 5.535), (3.71, 5.97, 0.31), enamel)
    b.box((8.9, 0, 8.162), (3.74, 5.62, 0.257), hullshade)
    for i in range(6):
        z = 8.15 + i * 0.148
        x = -13.14 + i * 0.52
        b.rod((x, -2.7, 7.96), (x, -2.7, z), 0.056, steel, n=7)
    b.box((-11.71, 0, 8.95), (4.16, 5.87, 0.118), shade)
    for j in range(7):
        y = (j - 3) * 0.739
        b.prism(
            [
                (10.58, y - 0.34, 5.59),
                (10.58, y + 0.34, 5.59),
                (10.31, y + 0.34, 6.663),
                (10.31, y - 0.34, 6.663),
            ],
            V((-0.072, 0, 0)),
            glass,
        )
        b.rod((10.62, y + 0.37, 5.58), (10.35, y + 0.37, 6.65), 0.058, enamel, n=7)
    for x, y in ((13.66, 0.84), (-15.9, -1.46), (-14.38, 2.26), (11.19, 2.42)):
        b.lathe(
            (x, y, 2.36),
            [(0.134, 0), (0.116, 0.077), (0.107, 0.35), (0.163, 0.41), (0.151, 0.49)],
            guard,
            n=12,
            cap=True,
        )
    for p, q, r, m in [
        ((8.63, 0, 6.91), (8.63, 0, 8.36), 0.074, enamel),
        ((8.63, -1.31, 7.56), (8.63, 1.31, 7.56), 0.056, enamel),
        ((8.63, 0, 8.29), (9.27, 0, 8.51), 0.049, steel),
        ((-12.41, 0, 6.61), (-12.41, 0, 8.03), 0.095, steel),
        ((-6.34, 0, 6.67), (-5.88, 0, 7.69), 0.247, guard),
    ]:
        b.rod(p, q, r, m, n=8)
    for p, m in [
        ((8.64, 0, 8.45), white),
        ((8.65, -1.33, 7.55), port),
        ((8.65, 1.33, 7.55), starboard),
        ((-13.03, 0, 4.45), white),
    ]:
        b.ball(p, 0.153, m, n=12)
    from .bund_detail import flag

    flag(
        b,
        flagtop,
        2.19,
        0.69,
        1.72,
        surface("Ship · soft ensign", "9B3430", "silk", 0.58),
        enamel,
    )
    b.build()
    for i, x in enumerate((-9.2, -3.0, 3.18, 8.56)):
        lamp = add_light(
            name + " · saloon practical",
            "AREA",
            (x, 0.67, 3.96),
            energy=461 * scale * scale,
            color_hex="FFE1BA",
            size=2.1,
        )
        aim(lamp, (x, 0, 2.22))
        lamp.parent = root
        lamp.data.shape = "DISK"
        lamp.visible_glossy = False
        lamp.visible_transmission = False
        lamp.visible_camera = False
        lamp.data.specular_factor = 0.18
    for j, xx in enumerate((-11.9, -8.74, -6.39)):
        light = add_light(
            name + " · upper gallery standing passengers",
            "AREA",
            (xx, -0.43, 7.27),
            energy=(395 + 61 * j) * scale * scale,
            color_hex=("FFE3BA", "F9BD83", "FFD5A8")[j],
            size=1.52,
        )
        aim(light, (xx - 0.23, 2.10, 5.62))
        light.parent = root
        light.visible_glossy = False
        light.visible_transmission = False
        light.visible_camera = False
        light.data.specular_factor = 0.26
    for sign in (-1, 1):
        for i, xx in enumerate((-2.02, 2.22, 6.6)):
            lamp = add_light(
                name + " · open promenade roof bounce",
                "AREA",
                (xx, 0.97 * sign, 7.54),
                energy=(255 + 67 * i) * scale * scale,
                color_hex=("FFE6BE", "F1CCA6", "FFD293")[i],
                size=1.73,
            )
            lamp.parent = root
            lamp.visible_glossy = False
            lamp.visible_transmission = False
            lamp.visible_camera = False
            lamp.data.specular_factor = 0.13
            aim(lamp, (xx, 2.76 * sign, 5.71))
    # Hull is illuminated by a handful of small spill fixtures, not a lit
    # exterior texture. Light falls from the passage overhang down the real
    # gunwale curvature. The dark vulcanized guard remains between parts.
    for sign in (-1, 1):
        for k, x in enumerate((-13.17, -6.73, 3.7, 10.93)):
            lamp = add_light(
                name + " · reflected sill on curved hull",
                "AREA",
                (x, sign * 4.13, 2.87 if k < 3 else 2.96),
                energy=(131 + 43 * (k % 2)) * scale * scale,
                color_hex=("FFE0BA", "FADCC2", "FFF0D1", "F4CCA2")[k],
                size=1.86,
            )
            lamp.parent = root
            lamp.data.shape = "RECTANGLE"
            lamp.data.size_y = 0.26
            lamp.data.specular_factor = 0.06
            lamp.visible_camera = False
            lamp.visible_glossy = False
            lamp.visible_transmission = False
            aim(lamp, (x + 0.39, sign * 3.09, 1.53))
    _wake(root, at, heading, scale, phase)
    return root
