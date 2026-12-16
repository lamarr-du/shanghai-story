"""Act VI · A curb, a ring, a foot leaving the ground."""

from math import sin, cos, exp, pi
from random import Random
import bpy
from blender.assets.bike_rider import WHEEL_RADIUS, build_commuter_bike, build_commuter_figure
from blender.assets.landmarks import build_bund_waterfront, build_huangpu_river
from blender.assets.people import mount
from blender.assets.vessels import sightseeing_cruiser
from blender.assets.garden import tree, blade, coppice, leaf_material
from blender.core.craft import Batch, V, Z, frame, schedule, paint, lit, aim
from blender.core.surfacing import Surface, surface, masonry
from blender.core.night import bund_at_night, bund_ripples, metric_reach_wave_mesh, quay_bounced_radiance
from blender.core.lighting import setup_act_lighting, add_light
from blender.core.camera import create_cinema_camera
from .bell import build_bell_bund_scene, build_shot_29

__all__ = ["build_bell_bund_scene", "build_shot_29", "build_shot_30"]
from blender.assets.puxi import west_bank

RADIUS = 49.0
BEARING = 0.516


def azimuth(s):
    return BEARING + s / RADIUS


def riverside(s, w=0, z=0):
    """Arclength along the path, offset perpendicular to the lane. Right is +w."""
    t = azimuth(s)
    return V(
        (
            RADIUS * cos(BEARING) - (RADIUS - w) * cos(t),
            (RADIUS - w) * sin(t) - RADIUS * sin(BEARING),
            z,
        )
    )


def _quay_lantern(b, p, h, iron, bronze, radiant):
    ledge = h - 0.59
    b.lathe(
        p,
        [
            (0.251, 0),
            (0.242, 0.043),
            (0.177, 0.103),
            (0.144, 0.321),
            (0.109, 0.527),
            (0.084, 0.739),
            (0.049, 1.103),
            (0.036, ledge - 0.173),
            (0.118, ledge - 0.061),
            (0.12, ledge),
        ],
        iron,
        n=12,
        cap=True,
    )
    b.box(p + V((0, 0, ledge)), (0.274, 0.271, 0.084), bronze)
    w0, w1 = 0.117, 0.192
    bars = []
    for i in range(4):
        a = pi * 0.5 * i + pi * 0.25
        n = V((cos(a), sin(a), 0))
        q = p + V((0, 0, ledge + 0.099)) + n * w0 * 1.414
        t = p + V((0, 0, h - 0.119)) + n * w1 * 1.414
        b.rod(q, t, 0.023, iron, n=8)
        bars.append((q, t))
    for i, ((l, r), (q, t)) in enumerate(zip(bars, bars[1:] + bars[:1])):
        # Oiled-frosted glass is brighter beside the mantles and darker
        # against the cap. Panel seams remain geometry, not image-space bloom.
        cuts = (0.0, 0.193, 0.514, 0.795, 1.0)
        for j, (low, high) in enumerate(zip(cuts, cuts[1:])):
            b.poly([l.lerp(r, low), q.lerp(t, low), q.lerp(t, high), l.lerp(r, high)], radiant[i][j])
        a = l.lerp(q, 0.5)
        z = r.lerp(t, 0.5)
        b.rod(a, z, 0.0071, iron, n=5)
        b.rod(l.lerp(r, 0.18), q.lerp(t, 0.18), 0.0081, bronze, n=5)
    b.lathe(
        p,
        [
            (0.274, h - 0.124),
            (0.296, h - 0.086),
            (0.243, h - 0.049),
            (0.101, h + 0.175),
            (0.066, h + 0.219),
            (0.028, h + 0.379),
        ],
        iron,
        n=4,
        rot=frame(pi / 4),
        cap=True,
    )
    b.ball(p + V((0, 0, h + 0.291)), 0.043, bronze, n=10)


def _wax_leaf(b, p, heading, length, width, pitch, twist, m, vein=None):
    d = V((cos(heading), sin(heading), pitch)).normalized()
    a = V((-sin(heading), cos(heading), 0))
    n = d.cross(a).normalized()
    a = (a * cos(twist) + n * sin(twist)).normalized()
    n = d.cross(a).normalized()
    petal_phase = sin(14.61 * p.x + 17.08 * p.y + 4.91 * heading)
    rows = []
    for u, scale in (
        (0, 0.021),
        (0.10, 0.52),
        (0.26, 0.90),
        (0.47, 1.0),
        (0.67, 0.92),
        (0.83, 0.68),
        (0.94, 0.262),
        (1, 0.023),
    ):
        row = []
        for v in (-1, -0.57, 0, 0.57, 1):
            flex = ((1 - v * v) * 0.092 + 0.07 * u * v) * sin(pi * u) - 0.22 * u * u
            bend = 0.14 * petal_phase * sin(pi * u)
            serr = 1 + 0.065 * sin(42.7 * u + 2.97 * petal_phase) * abs(v) ** 2
            curl = 0.14 * sin(3 * pi * u + petal_phase) * v * v * scale + 0.083 * petal_phase * v * scale
            row.append(
                p
                + d * (length * u)
                + a * (width * (scale * v * serr + bend))
                + n * (width * (flex + curl))
            )
        rows.append(row)
    b.rings(rows, m, loop=False, soft=True)
    if vein is not None:
        b.path(
            [x[2] + n * 0.00043 for x in rows[1:-1]],
            (0.001, 0.001, 0.001, 0.0007, 0.00055, 0.0003),
            vein,
            n=4,
        )


def _garden_hedge(b, wood, p, span, height, radius, seed, tones, twig):
    r = Random(seed)
    for j in range(14):
        angle = j * 2.39996 + r.uniform(-0.27, 0.27)
        v = V((cos(angle), sin(angle), 0))
        h = height * r.uniform(0.47, 0.98)
        q = p + v * radius * r.uniform(0.24, 0.82) + V((0, 0, h))
        mid = p.lerp(q, 0.46) + v * 0.133
        wood.path(
            [p, mid, mid.lerp(q, 0.66) + v * 0.037, q], (0.0104, 0.00557, 0.00284, 0.0012), twig, n=5
        )
        for k in range(9):
            side = -1 if k % 2 else 1
            # Leaf-bearing shoots cluster at a few branch nodes while bare
            # sections are kept under the neighbouring spray shadow.
            u = (k + 0.24) / 9
            u = 0.075 + 0.90 * (u + 0.084 * sin(14.5 * u + j * 0.78))
            branch = mid.lerp(q, u)
            a = angle + side * (0.77 + r.uniform(0.12, 1.04))
            shoot = branch + V((cos(a), sin(a), r.uniform(-0.045, 0.275))) * r.uniform(0.029, 0.063)
            wood.rod(branch, shoot, 0.0024, twig, 0.001, n=4, cap=False)
            for ii in range(5):
                plane = a + side * r.uniform(-1.16, 1.18)
                base = branch.lerp(shoot, ii * 0.149 + 0.244)
                base += V((0.011 * cos(plane), 0.011 * sin(plane), 0.004 * sin(ii)))
                base.z += 0.004 * ii
                length = span * r.uniform(0.45, 1.24)
                width = length * r.uniform(0.218, 0.369)
                sh = r.choice(tones[2:] if k > 3 else tones)
                _wax_leaf(
                    b,
                    base,
                    plane,
                    length,
                    width,
                    r.uniform(-0.36, 0.66),
                    r.uniform(-1.09, 1.09),
                    sh,
                    tones[-2] if k % 3 == 0 and ii == 1 else None,
                )


def _leaflet(b, p, a, length, width, slope, twist, m):
    """Small mid-canopy leaf: arched central rib and turning thin margins."""
    t = V((cos(a), sin(a), slope)).normalized()
    side = V((-sin(a), cos(a), twist)).normalized()
    up = t.cross(side).normalized()
    rows = []
    for u, w, dz in (
        (0, 0.035, 0),
        (0.25, 0.74, 0.11),
        (0.51, 1, 0.16),
        (0.76, 0.70, 0.065),
        (1, 0.018, -0.18),
    ):
        c = p + t * (length * u) + up * (length * dz)
        rows.append(
            tuple(
                c + side * (w * width * k) - up * (0.18 * abs(k) * w * width)
                for k in (-1, 0, 1)
            )
        )
    b.rings(rows, m, loop=False, soft=True)


def _underplant(b, turf, p, tones):
    """Continuous small-leaf mounds over a contrasting turf verge.

    Each staggered, off-edge growing axis forks into several short sprays.
    Top density follows low relief rather than a flat hedge plane, while
    shaded lower foliage provides coverage without an opaque proxy blob.
    """
    r = Random(784291)
    for row in range(4):
        for j in range(106):
            s = -9.6 + j * 0.207 + r.uniform(-0.11, 0.085) + row * 0.093
            w = (
                2.914
                + row * 0.283
                + 0.093 * sin(s * 1.76 + row * 1.21)
                + r.uniform(-0.095, 0.09)
            )
            # The foliage tapers to the lane, with no sharp foliage wall.
            height = (0.37, 0.64, 0.73, 0.82)[row] + 0.105 * sin(s * 1.39 + row * 0.73)
            height += 0.089 * cos(s * 4.17 - row) + r.uniform(-0.037, 0.039)
            for k in range(17):
                a = k * 2.39996 + r.uniform(-0.46, 0.46)
                radial = r.uniform(0.02, 0.192) * (1 + 0.21 * sin(k * 1.77))
                dz = (
                    0.066 * sin(k * 0.75 + s) - 0.49 * radial + r.uniform(-0.061, 0.041)
                )
                base = p(s + radial * cos(a), w + radial * sin(a), height + dz)
                for n in range(3):
                    an = a + (n - 1) * r.uniform(0.43, 0.97) + r.uniform(-0.39, 0.32)
                    length = r.uniform(0.034, 0.076)
                    _leaflet(
                        b,
                        base + V((0.013 * cos(an), 0.013 * sin(an), 0.012 * n)),
                        an,
                        length,
                        length * r.uniform(0.22, 0.37),
                        r.uniform(-0.59, 0.67),
                        r.uniform(-0.72, 0.71),
                        r.choice(tones[2:]) if n == 1 else r.choice(tones[:5]),
                    )
    for i in range(3380):
        s = r.uniform(-10.8, 14.2)
        w0 = 2.163 + 0.029 * sin(s * 2.748)
        w = w0 + r.betavariate(1.07, 1.24) * 0.927
        start = p(s, w, 0.083)
        h = r.uniform(0.019, 0.077) * (0.80 + 0.22 * sin(s * 8.79 + w * 4.06))
        for j in range(3):
            a = r.random() * 6.283
            blade(
                turf,
                start,
                V((0.026 * cos(a), 0.026 * sin(a), h)),
                r.uniform(0.0031, 0.0092),
                r.choice(("364C27", "3F4C2D", "354829", "566041")),
                twist=0.35 * sin(a),
                lod=1,
            )


def _promenade():
    rng = Random(814)
    b = Batch("Lujiazui · wet paths, curb joints and cable rail")
    path = surface("Bike lane · bonded gravel", "484748", "street", rough=0.631, contrast=0.61)
    lane = Surface(path)
    sample = lane.noise(42.0, -930, detail=3.4, distort=0.74)
    patches = lane.noise(0.91, -1080, detail=3.4, distort=0.96)
    c = lane.col(
        sample, [(0.21, "403B38"), (0.49, "685D52"), (0.69, "776C5D"), (0.84, "7C7162")], y=-989
    )
    variability = lane.map(patches, 0.67, 1.05, 0.22, 0.73, y=-1040)
    c = lane.blend(c, variability, y=-1070)
    r = lane.map(patches, 0.50, 0.84, 0.30, 0.69, y=-1100)
    original = lane.bs.inputs["Normal"].links[0].from_socket
    n = lane.bump(sample, 0.0045, 0.42, original, x=329, y=-1220)
    lane.finish(c, r, n)
    curb = surface("Promenade · salt staining", "99938B", "stone", rough=0.597)
    promenade = masonry(
        "Promenade · staggered granite",
        "7D7773",
        "635E5B",
        "3D4043",
        size=(0.81, 0.47),
        joint=0.007,
        vertical=False,
        rough=0.475,
    )
    soil = surface("Embankment · loam", "403631", "mud")
    white = surface("Paint · worn ivory", "DBCDB2", "paint", rough=0.49)
    iron = paint("485D66", 0.273, 0.73)
    steel = paint("B3B4AF", 0.262, 0.83)
    gold = paint("90775A", 0.32, 0.64)
    palette = ("DCC497", "F0D3A3", "F6DDB3", "D5B68A")
    radiant_power = (1.23, 2.31, 2.68, 1.06)
    radiator = tuple(
        tuple(lit(palette[j], q * side) for j, q in enumerate(radiant_power))
        for side in (1.13, 0.97, 1.02, 0.85)
    )
    mortar = paint("433F42", 0.72)
    treewalk = masonry(
        "Behind bicycle lane · lapped old granite",
        "8C7F70",
        "71675B",
        "515049",
        size=(0.86, 0.52),
        joint=0.014,
        vertical=False,
        rough=0.69,
    )
    # Delamination at three frequencies. Separate pale inner bark, olive
    # patches, dry exterior flakes, and the tiny shadows under their edges.
    bark = surface("Quay · peeling London plane bark", "6A655D", "bark", rough=0.92)
    node = Surface(bark)
    macro = node.noise(0.93, 180, detail=3.1, vector=node.stretch((1, 1, 0.42)), distort=0.53)
    leaf = node.noise(4.9, -105, detail=4.3, vector=node.stretch((0.91, 1.03, 0.51)), distort=0.65)
    crumb = node.map(leaf, 0.46, 1.12, 0.21, 0.74)
    # Multi-scale peeling plane bark: independent strand texture and irregular
    # patches instead of a Voronoi edge web crawling over the whole trunk.
    patch = node.noise(
        5.13, -493, detail=4.15, vector=node.stretch((1.82, 1.22, 0.73), y=-520), distort=1.8
    )
    grain = node.noise(
        14.2, -619, detail=3.8, vector=node.stretch((2.4, 1.9, 0.51), y=-598), distort=0.91
    )
    worn = node.col(
        patch,
        [
            (0.24, "352D28"),
            (0.38, "4B4038"),
            (0.46, "4B4944"),
            (0.49, "615A52"),
            (0.557, "6A655D"),
            (0.63, "686059"),
            (0.72, "898780"),
        ],
        y=-470,
    )
    broadshade = node.map(macro, 0.52, 0.99, 0.24, 0.72)
    portrait = node.blend(node.blend(worn, crumb), broadshade, y=-191)
    rough = node.map(patch, 0.69, 0.91, 0.38, 0.68)
    normal = node.bs.inputs["Normal"].links[0].from_socket
    normal = node.bump(patch, 0.014, 0.56, normal, x=120, y=-630)
    grooves = node.noise(
        9.74, -858, detail=4.45, vector=node.stretch((3.2, 2.4, 0.54), y=-828), distort=0.77
    )
    fissure = node.map(grooves, 0.15, 0.77, 0.26, 0.69, x=-455, y=-868)
    normal = node.bump(grain, 0.011, 0.68, normal, x=250, y=-780)
    normal = node.bump(fissure, 0.017, 0.67, normal, x=424, y=-882)
    node.finish(portrait, rough, normal)
    plinth = surface("Tree bed · kerb limestone", "5E574D", "stone", rough=0.913, scale=0.83)
    rec = Surface(plinth).bs.inputs
    rec["Specular IOR Level"].default_value = 0.10
    fold = surface("Tree bed · fallen leaves and damp root soil", "392E26", "mud", rough=0.823)
    tar = surface("Bicycle lane · late patch", "4A4745", "street", rough=0.57, contrast=0.51)
    cement = surface("Quay · mineral casting shoulders", "7F7B76", "stone", rough=0.588)
    turf = surface(
        "Embankment · grass under shaded small-leaf hedge",
        "414E2E",
        "terrain",
        rough=0.91,
    )
    mat = Surface(turf)
    groundtone = mat.noise(9.32, -770, detail=4.0, distort=0.69)
    tuft = mat.noise(
        97, -950, detail=3.6, vector=mat.stretch((1.13, 0.74, 1.01)), distort=0.93
    )
    turf_base = mat.col(
        groundtone,
        [(0.19, "343529"), (0.38, "4F5533"), (0.56, "626647"), (0.80, "7F7452")],
        y=-900,
    )
    nm = mat.bs.inputs["Normal"].links[0].from_socket
    mat.finish(turf_base, 0.89, mat.bump(tuft, 0.013, 0.72, nm))
    p = riverside

    def band(s, e, l, r, z1, z2, m):
        b.poly([p(s, l, z1), p(s, r, z2), p(e, r, z2), p(e, l, z1)], m)

    for s in range(-18, 61):
        end = s + 1
        for lo, hi, z, mat in [
            (-3.48, -1.86, 0.0, promenade),
            (-1.86, 1.83, 0, path),
            (1.83, 2.13, 0.12, curb),
            (2.13, 3.023, 0.069, turf),
            (3.023, 4.04, 0.064, soil),
            (4.04, 4.22, 0.076, plinth if s % 4 else fold),
            (4.22, 5.40, 0.067, fold),
            (5.40, 5.56, 0.079, plinth),
            (5.56, 11.96, 0.062, treewalk),
            (11.96, 13.0, 0.063, soil),
            (-3.6, -3.48, 0.079, curb),
            (-1.86, -1.794, 0.003, white),
            (1.745, 1.812, 0.003, white),
        ]:
            band(s, end, lo, hi, z, z, mat)
        for w, z, h, m in [
            (-3.6, -3, 0.079, curb),
            (-3.48, 0, 0.079, curb),
            (1.83, 0, 0.12, curb),
        ]:
            band(s, end, w, w, z, h, m)
        for w in (1.83, -3.48):
            b.beam(p(s, w, 0.014), p(s, w + 0.3, 0.014), 0.009, "25232E")
        if s % 2 == 0:
            for w in (-3.44, 1.84):
                b.rod(
                    p(s + 0.012, w, 0.02),
                    p(s + 0.012, w + (0.29 if w > 0 else 0.14), 0.02),
                    0.008,
                    mortar,
                    n=4,
                )
        if s % 7 == 2 and -16 < s < 26:
            x = rng.uniform(-0.81, 1.4)
            verts = [p(s + 0.25 * cos(pi * j / 4), x + 0.13 * sin(pi * j / 4), 0.002) for j in range(8)]
            b.poly(verts, tar)
        if not s % 3:
            band(s, s + 0.96, -0.939, -0.873, 0.004, 0.004, white)
        if s % 2 == 0:
            b.rod(p(s, -3.37, 0), p(s, -3.37, 1.116), 0.048, iron, 0.037)
            b.box(p(s, -3.37, 0.037), (0.245, 0.223, 0.081), cement, frame(-azimuth(s)))
            b.rod(p(s, -3.37, 0.052), p(s, -3.37, 0.144), 0.073, iron, 0.049)
            for q in (-0.062, 0.062):
                for w in (-0.061, 0.061):
                    bolt = p(s + q, -3.37 + w, 0.11)
                    b.rod(bolt - V((0, 0, 0.046)), bolt, 0.012, steel, n=6)
            for t in (0.43, 0.67, 0.876):
                b.rod(p(s, -3.439, t), p(s, -3.422, t), 0.021, steel, n=6)
            b.rod(p(s, -3.37, 0.933), p(s, -3.37, 0.987), 0.046, gold)
            b.rod(p(s, -3.37, 0.074), p(s, -3.37, 0.098), 0.08, steel)
        if s % 5 == 0:
            b.box(p(s, 1.83, 0.07), (0.023, 0.183, 0.042), gold, frame(-azimuth(s)))
    for z, r, m in [
        (1.102, 0.038, steel),
        (1.03, 0.012, gold),
        (0.166, 0.019, iron),
        (0.426, 0.008, steel),
        (0.665, 0.008, steel),
        (0.876, 0.008, steel),
    ]:
        b.path([p(s, -3.37, z) for s in range(-18, 62)], r, m, n=8)
    # Near west edge: long thin partial rail highlight and warm bounce
    # physically originate with separated brass pedestrian fixtures.
    # Each key rakes a particular span of paving and does not wash the river
    # or the entire right hand garden. One key falls off over the leading bike.
    bronze_prac = surface("Promenade · bronze shielded path light", "554A3F", "steel", 0.57, 0.36)
    emit = ((lit("F5DEB7", 9.4), lit("DBBA94", 3.1)), (lit("FFDFB7", 7.9), lit("F1CEA8", 3.4)))
    for j, (sd, aim_s, aim_w, power, tone, rail_s, eyelvl) in enumerate(
        (
            (-1.5, 0.42, -1.39, 228, "F2DCB9", -4.48, 3.31),
            (7.8, 5.61, -1.22, 257, "EED3AA", 4.37, 3.0),
            (17.4, 12.8, -1.35, 194, "EACFA8", 13.81, 3.44),
            (27.0, 24.1, -1.40, 141, "EDCE9E", 24.48, 3.41),
        )
    ):
        # The warm source sits inside the existing dimmed lantern housing.
        # Do not add a pole to the water-side skyline. A recessed lamp on
        # the rail's outer base supplies the fine highlight.
        u = p(sd, 2.52, eyelvl)
        at = p(rail_s - 1.82, -3.46, 0.081)
        b.box(at, (0.179, 0.141, 0.089), bronze_prac, frame(-azimuth(rail_s)))
        b.box(at + Z * 0.052, (0.128, 0.077, 0.018), emit[j % 2][1], frame(-azimuth(rail_s)))
        l = aim(
            add_light(
                "Riverside · walnut lamp warm interior road wash %d" % j,
                "SPOT",
                u - Z * 0.074,
                energy=power,
                color_hex=tone,
                spot_size_deg=74 if j < 2 else 61,
                size=0.44,
            ),
            p(aim_s, aim_w, 0.084),
        )
        l.data.spot_blend = 0.92
        l.data.specular_factor = 0.29
        r = aim(
            add_light(
                "Riverside · thin brass rail highlight %d" % j,
                "AREA",
                p(rail_s - 1.82, -3.45, 1.49),
                energy=(30, 39, 32, 26)[j],
                color_hex=tone,
                size=1.92 if j < 2 else 1.42,
            ),
            p(rail_s, -3.36, 1.028),
        )
        r.data.shape = "RECTANGLE"
        r.data.size_y = 0.19
        r.data.specular_factor = 0.79
        r.visible_camera = False
    # Near rider chest and shoulder rim stays directionally warm as they pass
    # the shaded side, never moving as a camera headlamp.
    rim = aim(
        add_light(
            "Riverside · far practical returns warm shoulder rim",
            "AREA",
            p(4.13, -3.57, 2.93),
            energy=122,
            color_hex="FFE0B5",
            size=1.82,
        ),
        p(2.84, 0.13, 1.483),
    )
    rim.data.shape = "RECTANGLE"
    rim.data.size_y = 0.44
    rim.data.specular_factor = 0.15
    # Warm pools with a distinct return to blue between lamp standards.
    for i, s in enumerate((-1.5, 7.8, 17.4, 27, 37, 47, 57)):
        h = 3.05 if i == 1 else 3.57
        if i:
            _quay_lantern(b, p(s, 2.62, 0.069), h, iron, steel, radiator)
        if i < 6:
            aim(
                add_light(
                    "Embankment · sodium %02d" % i,
                    "AREA",
                    p(s, 2.043, h - 0.15),
                    energy=(59, 122, 179, 186, 187, 174, 168)[i],
                    color_hex="FFD7A5",
                    size=2.61 if i == 0 else 1.38,
                ),
                p(s + 1.06, 0.22),
            )
    aim(
        add_light(
            "Passing ferry · bounce",
            "AREA",
            p(-1.9, -4.65, 3.732),
            energy=46,
            color_hex="9DD4FF",
            size=4.44,
        ),
        p(1, 0, 0.7),
    )
    aim(
        add_light(
            "First motorbike · rim",
            "AREA",
            p(4.43, -1.211, 2.414),
            energy=32,
            color_hex="FFD894",
            size=1.23,
        ),
        p(0.38, 0.0, 1.27),
    )
    for j, (at, to, power, color) in enumerate(
        (
            (p(0.82, 3.28, 2.11), p(5.3, 4.72, 2.28), 54, "C7C8C0"),
            (p(2.86, 2.61, 0.266), p(7.37, 3.51, 0.36), 54, "E4CD9B"),
            (p(11.0, 2.51, 2.84), p(12.7, 4.71, 2.20), 63, "D8D0C1"),
            (p(-10, -4.42, 6.7), p(3.12, 3.61, 4.33), 186, "8DAACA"),
        )
    ):
        l = aim(
            add_light(
                "Quay · reflected stone and bough %d" % j,
                "AREA",
                at,
                energy=power,
                color_hex=color,
                size=1.18 if j != 3 else 4.66,
            ),
            to,
        )
        l.data.specular_factor = 0.24
    # Practical lights remain motivated by the promenade poles, not the camera.
    for i, s in enumerate((8.1, 17.5, 27.1)):
        q = p(s, 2.70, 3.39)
        g = aim(
            add_light(
                "Quay · lantern side cone %d" % i,
                "SPOT",
                q,
                energy=(86, 125, 140)[i],
                color_hex="FFE2BA",
                spot_size_deg=78,
                size=0.13,
            ),
            p(s + 2.3, -0.23, 0.012),
        )
        g.data.spot_blend = 0.73
        if i < 2:
            g = aim(
                add_light(
                    "Quay · lantern rake behind tree",
                    "SPOT",
                    p(s, 2.62, 3.34),
                    energy=119,
                    color_hex="FFE2B6",
                    spot_size_deg=85,
                    size=0.41,
                ),
                p(s + 3.43, 6.84, 0.074),
            )
            g.data.spot_blend = 0.83
            g.data.specular_factor = 0.291
    # Shielded side path pools. Their beam starts past the bright inside
    # kerb and is broken by the three planted island trunks; it is not a
    # camera-parallel hard strip.
    for j, (s1, ss, ww, zz, power, col) in enumerate(
        (
            (7.8, 5.03, 6.89, 0.083, 224, "EAC9A6"),
            (17.4, 16.3, 7.23, 0.062, 161, "F5D6AF"),
            (5.93, 2.68, 2.47, 0.28, 49, "CBBB9C"),
        )
    ):
        g = aim(
            add_light(
                "Riverside · shielded path and leaf spill %d" % j,
                "SPOT" if j < 2 else "AREA",
                p(s1, 4.38 if j < 2 else 3.51, 3.05 if j < 2 else 0.63),
                energy=power,
                color_hex=col,
                spot_size_deg=61 if j == 0 else 47,
                size=0.74,
            ),
            p(ss, ww, zz),
        )
        if j < 2:
            g.data.spot_blend = 0.883
        else:
            g.data.shape = "RECTANGLE"
            g.data.size_y = 0.243
        g.data.specular_factor = 0.069
    # The promenade is backed by a separate low-lit stone terrace, rather
    # than a black plane beyond the dominant tree trunk. Softer radiance
    # arrives at stone from extended warm public lighting outside this view.
    for j, (s, w, z, target, watts, tint) in enumerate(
        (
            (0.06, -4.28, 5.96, (2.81, -0.28, 0.024), 78, "D0D9F0"),
            (6.61, 9.07, 1.81, (5.81, 6.84, 0.064), 126, "C6B7A4"),
            (12.1, 8.27, 3.12, (11.75, 5.80, 0.063), 88, "E5C4A7"),
            (21.2, 9.33, 2.99, (19.18, 6.06, 0.064), 132, "D4BFA7"),
        )
    ):
        fill = aim(
            add_light(
                "Promenade · elongated stone bounce %d" % j,
                "AREA",
                p(s, w, z),
                energy=watts,
                color_hex=tint,
                size=3.18,
            ),
            p(*target),
        )
        fill.data.shape = "RECTANGLE"
        fill.data.size_y = 1.09
        fill.data.specular_factor = 0.032
        fill.visible_glossy = False
    # Bed curb is not straight boned concrete: small individual settling
    # differences, edge chipping and shallow shadow gaps follow its curvature.
    curbs_rng = Random(901615)
    for i in range(-19, 68):
        ss = i * 0.82
        k = curbs_rng.uniform(-0.026, 0.029)
        z = 0.092 + 0.016 * sin(i * 1.75)
        left = p(ss, 5.4 + k, z)
        right = p(ss + 0.77, 5.4 + 0.6 * k, z + 0.003)
        b.box(left.lerp(right, 0.5), (0.188, 0.766, 0.085), plinth, frame(-azimuth(ss + 0.40)))
        if i % 4 == 1:
            for d in (0.07, 0.53):
                b.rod(
                    p(ss + d, 5.51 + k, z + 0.042),
                    p(ss + d + 0.185, 5.49 + k, z + 0.038),
                    0.011,
                    fold,
                    n=5,
                )
    # Separate dark leaf litter and grass at ground from a top layer
    # of oval waxy evergreen leaves. Two controlled practical returns skim
    # the crowns from opposite sides; lower blades stay in the bark shadow.
    shades = []
    hedge_batches = [Batch(f"Promenade · physically layered wax shrub {j}") for j in range(2)]
    for j, c in enumerate(("263628", "314332", "3C4D33", "495438", "53654A", "6D774D")):
        leaf = leaf_material(c).copy()
        leaf.name = "Night promenade · wax evergreen " + c
        shader = Surface(leaf)
        wax = shader.noise(77, -540, detail=2.6, distort=0.55)
        shader.bs.inputs["Coat Weight"].default_value = 0.41
        shader.bs.inputs["Specular IOR Level"].default_value = 0.36
        shader.wire(shader.map(wax, 0.18, 0.43, 0.216, 0.791), shader.bs.inputs["Coat Roughness"])
        shades.append(leaf)
    twigs = surface("Night promenade · brown evergreen twigs", "342B24", "bark", 0.91)
    for j, (s0, w0, z0, ss, ww, z1, energy, tint) in enumerate(
        (
            (3.22, 6.61, 2.17, 4.31, 3.1, 0.83, 129, "EDF1DF"),
            (8.2, 1.92, 1.13, 6.73, 3.17, 0.76, 43, "BBDBE4"),
            (-1.65, 5.57, 1.62, -0.86, 3.48, 0.73, 126, "E6E5D7"),
            (12.34, 3.99, 2.72, 10.32, 3.08, 0.57, 112, "EFE4CF"),
        )
    ):
        g = aim(
            add_light(
                "Night promenade · leaf tip return %d" % j,
                "SPOT",
                p(s0, w0, z0),
                energy=energy,
                color_hex=tint,
                spot_size_deg=55,
                size=0.52,
            ),
            p(ss, ww, z1),
        )
        g.data.spot_blend = 0.912
        g.data.specular_factor = 0.57
    # A modest optics return from low, shielded path hardware rakes
    # the nearest crown horizontally. It stops on leaves and cannot wash
    # the shade side of the large tree above, roughly three metres away.
    for s0, w0, ss, ww, power in ((-6.63, 2.438, -5.61, 3.52, 28), (-4.26, 4.624, -5.35, 3.48, 22)):
        l = aim(
            add_light(
                "Promenade · low grazing return at hedge lip",
                "SPOT",
                p(s0, w0, 0.504),
                energy=power,
                color_hex="DEDFC7",
                spot_size_deg=63,
                size=0.41,
            ),
            p(ss, ww, 0.602),
        )
        l.data.spot_blend = 0.92
        l.data.specular_factor = 0.51
    # Camera-side rail and off-screen walkway return across nearest leaves.
    # Two area patches approximate the sheltered lamp's bounced component,
    # pointed above grass and below the plane tree's first major branch.
    for j, (ss, ww, h, ee, sw, tw, watt, tint) in enumerate(
        (
            (-8.65, 1.87, 1.664, -6.26, 3.77, 0.594, 118, "E8E6CF"),
            (-7.27, 5.55, 1.091, -5.77, 3.93, 0.689, 52, "D5E5C7"),
        )
    ):
        m = aim(
            add_light(
                "Promenade · broad near leaf return %d" % j,
                "AREA",
                p(ss, ww, h),
                energy=watt,
                size=1.47,
                color_hex=tint,
            ),
            p(ee, sw, tw),
        )
        m.data.shape = "RECTANGLE"
        m.data.size_y = 0.862
        m.data.specular_factor = 0.43
        m.visible_glossy = False
    # A sparse second rhythm: leaning plane trees, shrubs, bronze leaf litter.
    for j in range(12):
        d = 3.33 + j * 4.87 + (0.61 * sin(j * 1.91) if j else 0)
        tree(
            p(d, 4.681 + 0.17 * sin(j * 0.79), 0.063),
            height=rng.uniform(5.66, 7.83),
            crown=rng.uniform(1.85, 2.63),
            seed=480 + j,
            near=j < 4,
            wind=j < 6,
            bark_override=bark,
        )
    for i in range(4, 47):
        if i < 12:
            rng.uniform(0.36, 0.87)  # preserve deterministic litter placement
            continue
        coppice(
            b,
            p(i * 1.026, 2.777, 0.062),
            rng.uniform(0.36, 0.87),
            0.73,
            seed=639 + i,
            count=7,
            leaves=i < 10,
        )
    for i in range(-10, 10):
        hh = rng.uniform(0.37, 0.72)  # preserve following deterministic sample schedule
        _garden_hedge(
            hedge_batches[0 if i < 2 else 1],
            b,
            p(i * 0.72 + sin(i * 0.61) * 0.17, 3.57 + 0.11 * sin(i * 1.63), 0.068),
            0.059 + 0.010 * sin(i * 0.73),
            hh * (0.64 if i < 3 else 0.81),
            0.575,
            33419 + i,
            shades,
            twigs,
        )
    # Back rank densifies the higher wax layer (behind the lower grass),
    # avoiding front leafless strands and retaining a loose uneven profile.
    for n in range(-9, 11, 2):
        r0 = Random(79109 + n)
        _garden_hedge(
            hedge_batches[0 if n < 2 else 1],
            b,
            p(n * 0.72 + 0.41 * sin(n * 0.665), 3.64 + 0.068 * cos(n * 1.08), 0.062),
            0.062 + 0.009 * sin(n * 0.93),
            0.51 + 0.10 * sin(n * 1.29) ** 2,
            0.456,
            17176 + n,
            shades,
            twigs,
        )
    _underplant(hedge_batches[0], b, p, shades)
    # Controlled warm/cool reflection of the railing and adjacent stone.
    # Restrict this weak bounce layer to the corresponding hedgerow, so
    # the flare cannot simultaneously white-out the trunks or footpath.
    for j, h in enumerate(hedge_batches):
        receiver = bpy.data.collections.new("Evergreen tip light receivers %d" % j)
        bpy.context.scene.collection.children.link(receiver)
        receiver.objects.link(h.build())
        for k, (ss, ww, z0, ts, tw, tz, energy, tint) in enumerate(
            (
                (-8.1, 2.38, 1.92, -6.13, 3.53, 0.81, 318, "F6E7BF"),
                (-6.84, 5.99, 1.36, -5.38, 3.82, 0.69, 184, "CCDAB5"),
                (2.064, 1.84, 1.536, 3.2, 3.63, 0.745, 144, "F0E6CE"),
                (6.91, 4.72, 1.145, 7.6, 3.22, 0.687, 102, "CCD5C4"),
            )[j * 2 : j * 2 + 2]
        ):
            w = aim(
                add_light(
                    "Riverside · short soft crown bounce %s.%s" % (j, k),
                    "AREA",
                    p(ss, ww, z0),
                    energy=energy,
                    color_hex=tint,
                    size=1.198 + 0.267 * k,
                ),
                p(ts, tw, tz),
            )
            w.data.shape = "RECTANGLE"
            w.data.size_y = 0.464 + 0.184 * k
            w.data.specular_factor = 0.62
            w.light_linking.receiver_collection = receiver
    for _ in range(327):
        base = p(rng.uniform(-6, 5), rng.uniform(2.285, 3.04), 0.068)
        for j in range(5):
            a = rng.random() * 6.283
            z = rng.uniform(0.095, 0.336)
            grass_clr = rng.choice(("405631", "63744D", "23413B"))
            w = rng.uniform(0.019, 0.046)
            blade(
                b,
                base,
                V((0.057 * cos(a), 0.054 * sin(a), z * 0.323)),
                w * 0.35,
                grass_clr,
                twist=0.32 * sin(a),
                lod=1,
            )
    for _ in range(115):
        ss = rng.uniform(-8.0, 33.0)
        ww = rng.uniform(4.09, 9.5)
        z = 0.073 if ww < 5.4 else 0.066
        blade(
            b,
            p(ss, ww, z),
            V((rng.uniform(-0.08, 0.08), rng.uniform(0.04, 0.121), 0.004)),
            rng.uniform(0.018, 0.047),
            rng.choice(("84653E", "645035", "8C6B42", "483D31")),
            maple=True,
        )
    for _ in range(155):
        s = rng.uniform(-6.73, 15)
        w = rng.choice(
            (
                rng.uniform(-3.41, -2.18),
                rng.uniform(1.36, 1.811),
                rng.uniform(-1.725, 1.611),
            )
        )
        blade(
            b,
            p(s, w, 0.012),
            V((rng.uniform(-0.064, 0.077), rng.uniform(0.055, 0.11), 0.001)),
            rng.uniform(0.025, 0.048),
            rng.choice(("B67A40", "876344", "A48054", "6A5338")),
            maple=True,
        )
    b.build()


def departure(frame):
    t = max(0, (frame - 17) / 30)
    return 4.49 * (t - 0.732 * (1 - exp(-t / 0.732)))


def _ride(first, n):
    name = "Other" if first else "FinaleHero"
    bike = build_commuter_bike(
        name + "Bike",
        paint_hex="933D34" if first else "203F3C",
        include_hero_bell=not first,
    )
    rider = build_commuter_figure(
        name + "Rider",
        jacket_hex="AB4D3C" if first else "A4ACA9",
        pants_hex="242F3C",
        height=1.71 if first else 1.73,
        hair_bun=first,
    )
    pose = []
    travel = []
    yaw = []
    lateral = 0.55 if first else 0
    for f in range(1, n + 1):
        d = (f - 1) * 3.828 / 30 if first else departure(f)
        s0 = 4.23 if first else 0
        # Radius decreases on the inner track; d/R must remain true on both.
        s = s0 + d * RADIUS / (RADIUS - lateral)
        pose.append((f, riverside(s, lateral)))
        yaw.append((f, (0, 0, -azimuth(s))))
        travel.append((f, d))
    schedule(bike["root"], "location", pose, linear=True)
    schedule(bike["root"], "rotation_euler", yaw, linear=True)
    for wheel in ("wheel_front", "wheel_rear"):
        schedule(
            bike[wheel],
            "rotation_euler",
            [(f, (-d / WHEEL_RADIUS, 0, 0)) for f, d in travel],
            linear=True,
        )
    mount(bike, rider, travel, push_off=not first)
    # A real hybrid bulb/projector mounted to the red bicycle. Aim
    # down onto the lane, with the beam following the actual ridden path.
    lens = bpy.data.objects[name + "Bike_HeadlightLens"]
    centre = sum((v.co for v in lens.data.vertices), V((0, 0, 0))) / len(lens.data.vertices)
    # The source must stand slightly in front of the actual glass. If it
    # sits behind the fork, its own metal frame shadows the lane.
    origin = centre + V((0, 0.048, 0.005))
    head = add_light(
        "Rider · small cold bicycle projector",
        "SPOT",
        origin,
        energy=28.5 if first else 1880.0,
        color_hex="59BEFF",
        spot_size_deg=25 if first else 14.6,
        size=0.055,
    )
    head.parent = bike["steer"]
    height = origin.z + bike["steer"].location.z
    aim(head, origin + V((-0.14 if first else -0.59, 5.9 if first else 4.28, -height + 0.009)))
    head.data.spot_blend = 0.83
    head.data.specular_factor = 0.43
    # The two-answer bell ends exactly as the heel comes up.
    if not first:
        schedule(
            bike["bell"]["lever_pivot"],
            "rotation_euler",
            [
                (f, (0, 0, a))
                for f, a in [
                    (1, 0.17),
                    (2, -0.26),
                    (7, 0),
                    (15, 0.17),
                    (17, -0.26),
                    (21, 0),
                ]
            ],
        )
    return bike


def build_shot_30(scene):
    setup_act_lighting(scene, 6, enable_volume=False)
    n = scene.frame_end
    bund_at_night(scene, finale=True)
    river = build_huangpu_river((-88, 196, -1.245), 1240, 843, (1, n), 0.942, 0.27)
    bund_ripples(river, finale=True)
    # Further practical shoreline picks out the wide low-angle water; keep
    # the chief glow independent of the separate bicycle lighting.
    quay_bounced_radiance(
        river,
        [
            (
                -12 + x * 0.924,
                532 - 24 * 0.924 + x * 0.016,
                -0.991 + 3.8 * 0.924,
                0.29 if j % 3 == 1 else 0.16,
            )
            for j, x in enumerate((-105, -68, -23, 0, 44, 87, 136, 173))
        ],
        distance_scale=5.0,
        emission="C5A482",
        amplitude=0.41,
    )
    metric_reach_wave_mesh(river, limits=(-96, 66, -14, 143), last=n, keep_wake_y=125)
    west_bank(
        build_bund_waterfront((-12, 532, -0.991), -179, 0.924, 0.957, embankment=True),
        wide=False,
    )
    boat = sightseeing_cruiser("FinaleFerry", (-35, 128, -1.245), -0.18, 0.64)
    schedule(boat, "location", [(1, (-35, 128, -1.245)), (n, (3, 122, -1.245))], linear=True)
    _promenade()
    _ride(True, n)
    _ride(False, n)
    cam, _ = create_cinema_camera(
        "Cam_Shot30",
        35,
        (-1.15, -8.81, 1.61),
        (2.993, 2.99, 1.99),
        use_dof=False,
        clip_start=0.097,
        clip_end=2370,
    )
    cam.data.shift_y = -0.012
    return cam
