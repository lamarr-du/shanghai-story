"""Act VI · A curb, a ring, a foot leaving the ground."""

from math import sin, cos, exp
from random import Random
from blender.assets.bike_rider import WHEEL_RADIUS, build_commuter_bike, build_commuter_figure
from blender.assets.landmarks import build_bund_waterfront, build_huangpu_river
from blender.assets.people import mount
from blender.assets.streets import street_lamp
from blender.assets.garden import tree, blade, coppice
from blender.core.craft import Batch, V, frame, schedule, paint, lit, aim
from blender.core.surfacing import surface, masonry
from blender.core.lighting import setup_act_lighting, add_light
from blender.core.camera import create_cinema_camera
from .crossing import passenger_boat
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


def _promenade():
    rng = Random(814)
    b = Batch("Lujiazui · wet paths, curb joints and cable rail")
    path = surface("Bike lane · bonded gravel", "565C63", "street", rough=0.378, contrast=1.22)
    curb = surface("Promenade · salt staining", "8D959D", "stone", rough=0.481)
    promenade = masonry(
        "Promenade · staggered granite",
        "747D85",
        "455B63",
        "344855",
        size=(0.81, 0.47),
        joint=0.007,
        vertical=False,
        rough=0.382,
    )
    soil = surface("Embankment · loam", "373831", "mud")
    white = surface("Paint · worn ivory", "DBCDB2", "paint", rough=0.49)
    iron = paint("485D66", 0.273, 0.73)
    steel = paint("B3B4AF", 0.262, 0.83)
    gold = lit("FFCB81", 2.2)
    p = riverside

    def band(s, e, l, r, z1, z2, m):
        b.poly([p(s, l, z1), p(s, r, z2), p(e, r, z2), p(e, l, z1)], m)

    for s in range(-18, 61):
        end = s + 1
        for lo, hi, z, mat in [
            (-3.48, -1.86, 0.0, promenade),
            (-1.86, 1.83, 0, path),
            (1.83, 2.13, 0.12, curb),
            (2.13, 13, 0.064, soil),
            (-3.6, -3.48, 0.079, curb),
            (-1.86, -1.794, 0.003, white),
            (1.745, 1.812, 0.003, white),
        ]:
            band(s, end, lo, hi, z, z, mat)
        for w, z, h, m in [(-3.6, -3, 0.079, curb), (-3.48, 0, 0.079, curb), (1.83, 0, 0.12, curb)]:
            band(s, end, w, w, z, h, m)
        for w in (1.83, -3.48):
            b.beam(p(s, w, 0.014), p(s, w + 0.3, 0.014), 0.009, "25232E")
        if not s % 3:
            band(s, s + 0.96, -0.939, -0.873, 0.004, 0.004, white)
        if s % 2 == 0:
            b.rod(p(s, -3.37, 0), p(s, -3.37, 1.116), 0.048, iron, 0.037)
            b.rod(p(s, -3.37, 0.03), p(s, -3.37, 0.144), 0.089, iron, 0.069)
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
    # Warm pools with a distinct return to blue between lamp standards.
    for i, s in enumerate((-1.5, 7.8, 17.4, 27, 37, 47, 57)):
        h = 3.05 if i == 1 else 3.57
        if i:
            street_lamp(b, p(s, 2.62, 0.069), h, 0.81, True)
        if i < 6:
            aim(
                add_light(
                    "Embankment · sodium %02d" % i,
                    "AREA",
                    p(s, 2.043, h - 0.15),
                    energy=383 if i < 4 else 241,
                    color_hex="FFC581",
                    size=1.28,
                ),
                p(s + 0.6, 0),
            )
    aim(
        add_light(
            "Passing ferry · bounce",
            "AREA",
            p(-1.9, -4.65, 3.732),
            energy=314,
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
            energy=133,
            color_hex="FFD894",
            size=1.23,
        ),
        p(0.38, 0.0, 1.27),
    )
    # A sparse second rhythm: leaning plane trees, shrubs, bronze leaf litter.
    for j in range(12):
        d = 3.33 + j * 4.87
        tree(
            p(d, 4.681, 0.063),
            height=rng.uniform(5.66, 7.83),
            crown=rng.uniform(1.85, 2.63),
            seed=480 + j,
            near=j < 4,
            wind=j < 6,
        )
    for i in range(4, 47):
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
        coppice(
            b,
            p(i * 0.74, 3.35, 0.064),
            rng.uniform(0.37, 0.72),
            0.518,
            seed=819 + i,
            count=6,
            palette=("142D2A", "213E30", "2E5140", "526934"),
            leaves=True,
        )
    for _ in range(327):
        base = p(rng.uniform(-6, 5), rng.uniform(2.285, 3.04), 0.068)
        for j in range(5):
            a = rng.random() * 6.283
            blade(
                b,
                base,
                V((0.125 * cos(a), 0.125 * sin(a), rng.uniform(0.095, 0.336))),
                rng.uniform(0.019, 0.046),
                rng.choice(("405631", "63744D", "23413B")),
            )
    for _ in range(155):
        s = rng.uniform(-6.73, 15)
        w = rng.choice(
            (rng.uniform(-3.41, -2.18), rng.uniform(1.36, 1.811), rng.uniform(-1.725, 1.611))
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
        name + "Bike", paint_hex="933D34" if first else "203F3C", include_hero_bell=not first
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
    # The two-answer bell ends exactly as the heel comes up.
    if not first:
        schedule(
            bike["bell"]["lever_pivot"],
            "rotation_euler",
            [
                (f, (0, 0, a))
                for f, a in [(1, 0.17), (2, -0.26), (7, 0), (15, 0.17), (17, -0.26), (21, 0)]
            ],
        )
    return bike


def build_shot_30(scene):
    setup_act_lighting(scene, 6, enable_volume=False)
    n = scene.frame_end
    build_huangpu_river((-88, 196, -1.245), 1240, 843, (1, n), 0.942, 0.27)
    west_bank(build_bund_waterfront((-12, 532, -0.991), -179, 0.924, 1.027), wide=False)
    boat = passenger_boat("FinaleFerry", (-24, 102, -1.245), -0.18, 0.646)
    schedule(boat, "location", [(1, (-24, 102, -1.245)), (n, (16, 94.72, -1.245))], linear=True)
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
