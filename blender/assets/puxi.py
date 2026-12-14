"""The same Customs House in the street, from the air and in the bell.

All elevations are in metres above the quay. Model the facade toward -Y, rotate
the assembly at the root to honour the old +Y asset convention.
"""

from math import cos, sin, pi, tau, radians
from random import Random
from blender.core.craft import Batch, pivot, V, X, Y, Z, lit, paint, frame, arc
from blender.core.materials import mat_emissive, mat_skyscraper_facade
from blender.core.surfacing import masonry, surface
from .streets import sash, lancet, city_block
from .garden import coppice


def _clock(b, yaw, stone, bronze, pane, light):
    r = frame(yaw)
    p = V((0, 8, 69.56)) + r @ V((0, -6.14, 0))

    def q(x, y, z):
        return p + r @ V((x, y, z))

    b.rod(q(0, 0.012, 0), q(0, -0.073, 0), 2.83, pane, n=72)
    for radius, w, m in (
        (2.846, 0.163, stone),
        (2.756, 0.092, bronze),
        (2.408, 0.032, bronze),
        (2.009, 0.034, bronze),
        (1.965, 0.018, light),
    ):
        b.path(arc(q(0, -0.107, 0), r @ X * radius, Z * radius, n=60), w, m, n=7)
    for j in range(60):
        a = tau * j / 60
        u = r @ V((sin(a), 0, cos(a)))
        t = r @ V((cos(a), 0, -sin(a)))
        o = q(0, -0.115, 0)
        b.rod(
            o + 2.707 * u,
            o + (2.43 if j % 5 == 0 else 2.57) * u,
            0.044 if j % 5 == 0 else 0.022,
            bronze,
            n=5,
        )
        if j % 5:
            continue
        b.rod(o + u * 1.97, o + u * 0.182, 0.018, bronze, n=5)
        # Roman hour marks are geometry, not a font in a texture.
        code = ("XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI")[j // 5]
        for k, ch in enumerate(code):
            v = o + t * (k - 0.5 * (len(code) - 1)) * 0.152
            for sign in (0,) if ch == "I" else (-1, 1):
                b.rod(
                    v + u * 2.066 - t * 0.058 * sign * (ch == "X"),
                    v + u * 2.349 + t * 0.058 * sign,
                    0.035,
                    bronze,
                    n=5,
                )
    for a, d, w in ((tau * 39 / 60, 2.15, 0.109), (tau * 6.65 / 12, 1.61, 0.167)):
        u = r @ V((sin(a), 0, cos(a)))
        o = q(0, -0.197, 0)
        b.rod(o - u * 0.406, o + u * d, w, bronze, 0.051, 8)
    b.ball(q(0, -0.268, 0), 0.196, bronze, n=14)


def _orders(b, x, y, z, h, r, stone, trim, detail=False):
    p = V((x, y, z))
    b.box(p + Z * 0.31, (r * 2.65, r * 2.65, 0.62), trim)
    b.lathe(
        p,
        [
            (r * 1.266, 0.616),
            (r * 1.26, 0.779),
            (r * 1.126, 0.852),
            (r * 1.03, 0.91),
            (r, h * 0.31),
            (0.893 * r, h - 0.996),
            (r, h - 0.937),
            (r, h - 0.779),
            (r * 1.176, h - 0.552),
            (r * 1.186, h - 0.387),
        ],
        stone,
        n=26,
        cap=True,
    )
    if detail:
        for i in range(18):
            v = V((cos(tau * i / 18), sin(tau * i / 18), 0))
            b.rod(p + v * r + Z * 0.917, p + v * r * 0.883 + Z * (h - 0.97), 0.061, trim, 0.047, n=6)
    b.box(p + Z * (h - 0.192), (r * 2.6, r * 2.6, 0.389), trim)


def _first_pane():
    m = mat_emissive("FFCB74", 0, base_hex="1D3143", roughness=0.224, name="FirstIlluminatedWindow")
    socket = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[
        "Emission Strength"
    ]
    for f, v in ((1, 0.01), (22, 0.01), (27, 6.83), (33, 4.41), (120, 4.41)):
        socket.default_value = v
        socket.keyframe_insert(data_path="default_value", frame=f)
    return m


def build_bund_waterfront(location=(0, 0, 0), rotation_z_deg=0, scale=1, night_boost=1, col=None):
    close = night_boost < 0.5
    root = pivot("Bund_Root", at=location, col=col, yaw=pi + radians(rotation_z_deg))
    root.scale = (scale,) * 3
    b = Batch("Bund · cut stone and bronze windows", root)
    rng = Random(1927)
    wall = masonry(
        "Customs · bush hammered ashlar",
        "BCAB94",
        "9E9283",
        "736B60",
        size=(1.53, 0.786),
        joint=0.027,
        relief=0.024,
        offset=0.5,
        distress=0.27,
    )
    trim = surface("Bund · horizontal cut stone", "D9C9B2", "stone", 0.68, scale=0.45)
    bronze = paint("302F31", 0.342, 0.609)
    granite = surface("Bund · plinth", "7F7169", "stone", 0.737, scale=0.568)
    glints = [paint(c, 0.217, 0.63) for c in ("354556", "2D3442", "1D3447", "536075")]
    light = lit("FFB15E", 0.27 if close else 1.65 * night_boost)
    clock = lit("FFE8B9", 1.435 if close else 2.6 * night_boost)
    warm = [
        lit(c, n * night_boost)
        for c, n in (("FFB968", 1.344), ("FFD498", 2.373), ("F6DBA7", 0.71), ("B3BDD1", 0.846))
    ]
    if not close:
        # Gentle facade self-light emulates distributed grazing floods at long lens distances.
        # The lower stone of the street shot instead receives a real key and sky bounce.
        for m, v in ((wall, 0.39), (trim, 0.74), (granite, 0.175)):
            bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            bs.inputs["Emission Color"].default_value = (1, 0.454, 0.137, 1)
            bs.inputs["Emission Strength"].default_value = v * night_boost

    def pane(lit_ratio=0.478):
        return rng.choice(glints) if close or rng.random() > lit_ratio else rng.choice(warm)

    first = _first_pane() if close else warm[1]

    def sill(x, y, z, w, cornice=False):
        tiers = [(0.0, 0.538, 0.299, trim), (0.272, 0.37, 0.179, granite), (0.416, 0.418, 0.135, trim)]
        if cornice:
            tiers.extend([(0.615, 0.764, 0.339, trim), (0.873, 0.813, 0.208, wall)])
        for dz, deep, h, m in tiers:
            b.box((x, y - deep / 2, z + dz), (w + deep, deep + 0.116, h), m)
        if cornice:
            b.box((x, y - 0.763, z + 0.451), (w, 0.107, 0.093), light)
            for i in range(int(w / 0.92)):
                b.box(
                    (x - w * 0.5 + 0.42 + i * 0.92, y - 0.429, z - 0.227), (0.291, 0.641, 0.312), trim
                )

    # Portico with four individual Doric orders. A lit sash can be seen through the left bay.
    b.box((0, 14, 18.805), (54, 28, 37.61), wall)
    b.box((0, 0.053, 4.862), (54.27, 0.623, 9.724), granite)
    for i in range(9):
        b.box((0, -2.196, 0.095 + i * 0.17), (24.1 - i * 0.124, 7.061 - i * 0.513, 0.17), trim)
    for x in (-8.64, -2.88, 2.88, 8.64):
        _orders(b, x, -3.211, 1.52, 8.965, 0.907, wall, trim, True)
    b.box((0, -2.01, 10.915), (22.625, 4.643, 0.899), trim)
    b.box((0, -2.01, 11.495), (23.518, 5, 0.31), granite)
    for x in (-21, -16.49, -12.76, -5.759, 0, 5.759, 12.76, 16.49, 21):
        sash(
            b,
            (x, -0.313, 5.128),
            0,
            3.021,
            5.926,
            first if x == -5.759 else pane(),
            trim,
            bronze,
            3,
            4,
            0.462,
        )
    for k in range(-6, 7):
        x = k * 3.851
        for j in range(6):
            z = 13.333 + j * 4.086
            sash(
                b,
                (x, -0.079, z),
                0,
                2.507,
                2.894,
                pane(),
                trim,
                bronze,
                3,
                3,
                0.294,
                rng.choice((0, 0, 0.38, 0.814)) if close else 0,
                False,
            )
        b.box((x + 1.927, -0.186, 22.624), (0.525, 0.651, 22.291), trim)
        b.box((x + 1.927, -0.434, 33.642), (0.984, 0.656, 0.487), trim)
        b.box((x, -0.176, 35.55), (2.571, 0.314, 1.496), granite)
        for i in range(6):
            b.box((x - 0.991 + i * 0.398, -0.399, 35.55), (0.109, 0.21, 1.521), trim)
    for z in (9.642, 11.014, 33.673, 36.84):
        sill(0, 0, z, 54.7, z > 30)
    # Receding square stages, belfry, four functional clock faces and a patinated crown.
    for z0, z1, w in (
        (37.61, 42.4, 20.88),
        (42.4, 53.2, 17.3),
        (53.2, 64.71, 14.55),
        (64.71, 74.25, 12.217),
    ):
        b.box((0, 8, 0.5 * (z0 + z1)), (w, w, z1 - z0), wall)
        for yaw in (0, pi / 2, pi, 3 * pi / 2):
            r = frame(yaw)
            for sign in (-1, 1):
                b.box(
                    V((0, 8, (z0 + z1) * 0.5)) + r @ V((sign * (w / 2 - 0.493), -w / 2, 0)),
                    (0.851, 0.518, z1 - z0),
                    trim,
                    r,
                )
            if z1 < 70:
                for x in (-0.232 * w, 0, 0.232 * w):
                    p = V((0, 8, (z0 + z1) * 0.5)) + r @ V((x, -w / 2 - 0.052, 0))
                    if z1 > 53:
                        b.box(p, (2.245, 0.166, 7.216), bronze, r)
                        for t in range(11):
                            b.box(
                                p + r @ V((0, -0.095, t * 0.593 - 2.966)),
                                (2.111, 0.171, 0.171),
                                granite,
                                r,
                            )
                        lancet(b, p + Z * 3.248 - r @ Y * 0.122, yaw, 2.361, 1.22, 0.365, trim, wall)
                    else:
                        sash(b, p, yaw, 1.931, (z1 - z0) * 0.642, pane(), trim, bronze, 2, 2, 0.214)
        for dz, ext in ((-0.771, 0.86), (-0.304, 1.326), (0.0, 0.75)):
            b.box((0, 8, z1 + dz), (w + ext, w + ext, 0.281), light if dz == -0.771 else trim)
    for angle in (0, pi / 2, pi, 3 * pi / 2):
        _clock(b, angle, trim, bronze, clock, light)
    patina = surface("Bund · weathered copper", "39635E", "steel", 0.53, 0.428)
    for z, w, h, m in (
        (74.818, 11.82, 1.163, wall),
        (75.882, 10.913, 1.08, trim),
        (76.676, 9.66, 0.521, patina),
        (77.31, 8.738, 0.782, trim),
        (77.895, 7.927, 0.416, patina),
    ):
        b.box((0, 8, z), (w, w, h), m)
    b.box((0, 8, 78.658), (7.23, 7.23, 1.084), patina)
    b.rod((0, 8, 79.2), (0, 8, 84.31), 0.113, bronze, 0.062, 8)
    # HSBC: ribbed copper drum above a stone colonnade. Adjacent street walls
    # vary in depth, bay width and crown; not free-standing towers in the river.
    for i, (cx, width, h, y) in enumerate(
        [
            (-67, 73, 32, 1.54),
            (54.8, 49, 31.6, 0.66),
            (105, 47, 44, 3.44),
            (-134, 57, 30, 3.222),
            (163, 65, 34, 0.81),
            (-193, 54, 36, 1.252),
            (-251, 53, 28, 1),
            (226, 56, 31, 2),
            (284, 54, 36, 1),
            (-307, 52, 31, 1.14),
        ]
    ):
        if close and abs(cx) > 133:
            continue
        b.box((cx, y + 14, h * 0.5), (width, 28, h), wall if i % 3 != 2 else granite)
        for z in (7.524, h - 4.027, h - 0.937):
            sill(cx, y, z, width, z > h - 2)
        bays = int(width / 4.28)
        for j in range(bays):
            x = cx - width / 2 + (j + 0.5) * width / bays
            for k in range(int((h - 2) / 4.37)):
                z = 4.45 + 4.31 * k
                if close:
                    sash(b, (x, y - 0.061, z), 0, 2.466, 2.91, pane(), trim, bronze, 2, 2, 0.23)
                else:
                    b.box((x, y - 0.094, z), (2.39, 0.161, 2.995), pane())
                    b.box((x, y - 0.172, z), (0.144, 0.185, 2.982), bronze)
            if j % 2 == 0 and i != 0:
                b.box((x + 1.985, y - 0.296, h * 0.51), (0.556, 0.914, h * 0.978), trim)
        if i == 0:
            for j in range(12):
                _orders(b, cx + (j - 5.5) * 5.36, y - 2.344, 7.962, h - 12.78, 1.097, wall, trim)
            b.box((cx, y - 0.611, h - 4.673), (65.663, 7.178, 0.836), trim)
        if i == 2:
            for k in range(5):
                w = 29.7 - k * 2.916
                b.box((cx, y + 14, h + 1.906 + k * 3.2), (w, w * 0.89, 3.622), wall)
                for j in range(6):
                    b.box(
                        (cx + (j - 2.5) * w / 6.87, y + 14 - w * 0.45, h + 1.966 + k * 3.2),
                        (1.325, 0.291, 1.861),
                        pane(0.62),
                    )
            b.prism(
                [
                    (cx - 10, y + 4, h + 16.14),
                    (cx + 10, y + 4, h + 16.14),
                    (cx + 10, y + 24, h + 16.14),
                    (cx - 10, y + 24, h + 16.14),
                ],
                Z * 0.72,
                trim,
            )
            b.lathe(
                (cx, y + 14, h + 16.58),
                [(13.873, 0), (1.091, 18)],
                patina,
                n=4,
                rot=frame(pi / 4),
                cap=True,
            )
    p = V((-67, 12, 32))
    b.lathe(
        p,
        [(15, 0), (15, 1), (12, 1.5), (11, 5.68), (12.12, 6.23), (11.728, 7.61)],
        trim,
        n=32,
        cap=True,
    )
    for i in range(24):
        a = i * tau / 24
        b.box(
            p + V((cos(a) * 11.633, sin(a) * 11.633, 3.987)), (0.32, 1.47, 3.593), pane(0.66), frame(a)
        )
    dome = [(11 * cos(j * pi / 34), 7.51 + 11 * sin(j * pi / 34)) for j in range(16)]
    b.lathe(p, dome, patina, n=42, cap=True)
    for i in range(21):
        a = i * tau / 21
        b.path([p + V((r * cos(a), r * sin(a), z)) for r, z in dome], 0.153, light, n=5)
    b.lathe(
        p,
        [(3.2, 18.12), (3.2, 19), (2.46, 19), (2.46, 21.33), (2.99, 21.51), (0.523, 24)],
        trim,
        n=16,
        cap=True,
    )
    b.build()
    if not close:
        edge = Batch("Bund · river retaining wall and plane trees", root)
        edge.box((0, 26, -1.743), (673, 99, 3.517), granite)
        edge.box((0, -22, -0.751), (673, 1.79, 2.08), granite)
        edge.box((0, -22.96, -0.105), (672, 0.167, 0.238), lit("FFC06A", 3.14))
        for i in range(-29, 30):
            x = i * 11.3
            coppice(edge, (x, -11, 0), 5.719, 2.82, 470 + i, count=4)
            edge.rod((x, -19, 0), (x, -19, 4.11), 0.083, bronze, n=5)
            edge.ball((x, -19, 4.11), 0.381, lit("FFE2A4", 6), n=9)
        for i in range(27):
            city_block(
                edge,
                (-333 + i * 26, 44 + rng.random() * 9, 0),
                7,
                rng.randrange(3, 10),
                2876 + i,
                night=True,
            )
        edge.build()
    return root


def west_bank(root, wide=True):
    """Behind the Customs House, streets/roofs rather than a second river.

    Parent in local Bund coordinates so the retaining wall and camera can be
    reversed together between the aerial and the promenade.
    """
    b = Batch("Puxi · four rows to Suzhou Creek", root)
    rng = Random(1560)
    slate = mat_emissive("1B334E", 0.234, "172639", 0.68, "Puxi · asphalt")
    shadow = mat_emissive("314355", 0.19, "17263B", 0.71, "Puxi · roof coping")
    sodium = lit("FFB166", 0.96)
    cold = lit("81A5C1", 0.426)
    offices = [
        mat_skyscraper_facade("223047", g, "84A1BE", v, 0.263, 0.083, "Puxi · " + g)
        for g, v in [("C1CBD3", 0.483), ("E9BA7B", 0.623), ("829ECD", 0.314)]
    ]
    # Shift the top below the existing projecting quay and above the level of the river.
    b.box((-64, 332, -1.84), (1270, 680, 3.708), slate)
    b.box((-64, -7.11, 0.057), (1270, 3.866, 0.128), shadow)
    for side in (-1, 1):
        b.box((side * 452, -8.22, 0.41), (232, 0.814, 0.524), sodium)
    for row in range(4 if wide else 2):
        y0 = 5 if row == 0 else 50 + row * 55
        for j in range(-17, 15):
            if row == 0 and -9 <= j <= 9:
                continue
            h = rng.uniform(12, 31) + row * rng.uniform(3, 14)
            w = rng.uniform(24, 32)
            d = rng.uniform(17, 27)
            x = j * 37 + rng.uniform(-1.62, 1.62)
            y = y0 + rng.uniform(-2, 5) + d / 2
            b.box((x, y, h / 2), (w, d, h), rng.choice(offices))
            b.box((x, y, h + 0.52), (w + 0.571, d + 0.611, 1.05), shadow)
            b.box((x - 0.13 * w, y, h + 2.31), (w * 0.527, d * 0.566, 3.52), slate)
            if j % 4 == 0:
                b.box((x, y - d / 2 - 0.071, h - 1.58), (w, 0.491, 0.461), sodium if j % 3 else cold)
            if not row or not j % 3:
                for k in range(5):
                    b.ball((x - 13 + k * 6.23, y - d / 2 - 3.66, 3.5), 0.392, sodium, 6)
        if row:
            b.box((-24, y0 - 11, 0.19), (1177, 11, 0.21), shadow)
            for k in range(108):
                x = rng.uniform(-609, 544)
                b.box(
                    (x, y0 - 11 + rng.choice((-2.2, 2.2)), 0.68),
                    (rng.uniform(0.69, 2.176), 0.386, 0.518),
                    rng.choice((sodium, cold)),
                )
    b.build()
