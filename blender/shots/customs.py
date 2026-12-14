"""20 · Street level. Corrected verticals and a first light inside the portico."""

from math import pi, cos
from blender.core.craft import Batch, locate, schedule
from blender.core.camera import create_cinema_camera
from blender.core.lighting import add_light, setup_act_lighting
from blender.core.surfacing import masonry, surface
from blender.assets.puxi import build_bund_waterfront
from blender.assets.streets import street_lamp
from blender.assets.garden import tree
from blender.assets.people import stride
from blender.assets.bike_rider import build_commuter_figure


def customs(scene):
    setup_act_lighting(scene, 4, enable_volume=False)
    sun = add_light(
        "Bund · last sun",
        "SUN",
        (0, 0, 120),
        rotation_deg=(74, 0, -48),
        energy=3.09,
        color_hex="FFBB87",
        size=3.1,
    )
    schedule(sun.data, "energy", [(1, 3.09), (120, 1.184)])
    add_light(
        "Bund · blue bounce",
        "SUN",
        (0, 0, 60),
        rotation_deg=(61, 0, 42),
        energy=0.896,
        color_hex="ACC8F3",
        size=24,
    )
    build_bund_waterfront((0, 0, 0), 180, night_boost=0.21)
    # Pedestrian island, curb and an off-axis column filling the first frames.
    b = Batch("Bund · cornice echo")
    stone = surface("Foreground · granite", "9D8E78", "stone")
    wall = masonry(
        "Bund · stone apron",
        "696B6B",
        "858176",
        "3B4243",
        size=(1.1, 0.51),
        joint=0.012,
        vertical=False,
    )
    street = surface("Bund · tar and stone", "45474B", "street")
    b.box((0, -10, -0.18), (410, 20, 0.36), wall)
    b.box((0, -35, -0.348), (412, 31, 0.394), street)
    b.box((0, -94, -0.18), (412, 87, 0.36), wall)
    for y in (-21, -48):
        b.box((0, y, -0.15), (320, 0.125, 0.01), "CEBC97")
        for j in range(-14, 15):
            b.box((j * 7, y + (-1 if y > -30 else 1) * 5, -0.15), (3.26, 0.216, 0.012), "CCC7A9")
    b.lathe(
        (-21, -118, 0),
        [
            (1.427, 0),
            (1.427, 0.654),
            (1.163, 0.887),
            (1.128, 1.04),
            (1.116, 1.108),
            (0.985, 1.387),
            (0.944, 11.128),
        ],
        stone,
        n=48,
        cap=True,
    )
    for x in (-58, -33, 28, 56):
        street_lamp(b, (x, -16, 0.0), 7.747, 1.43, night=True)
    for x in (-26, 24):
        street_lamp(b, (x, -84, 0), 5.45, 1.2, night=True)
    b.build()
    for i, x in enumerate((-49, -37, -21, 32, 44, 55)):
        tree((x, -16.03, 0), 8.92, 4.552, 330 + i)
    tree((-38, -82, 0), 13.708, 6.47, 97, near=True)
    tree((10.22, -91.1, 0), 12.615, 6.07, 178, near=True)
    for k, x in enumerate((-16.5, 6.12)):
        rig = build_commuter_figure(
            "FarCustoms" + str(k), jacket_hex=("B67438", "4C6B70")[k], rotation_z_deg=-90 if k else 90
        )
        for f in range(1, 122, 2):
            d = 1.42 * (f - 1) / 30
            z = -0.035 - 0.011 * cos(4 * pi * d / 1.11)
            rig["root"].location = (x + (1 if k else -1) * d, -10.316 - 1.82 * k, z)
            rig["root"].keyframe_insert(data_path="location", frame=f)
            stride(rig, f, d, bob=z)
    # A level camera + optical shift, not a steep tilt turning the stone walls into a wedge.
    cam, focus = create_cinema_camera(
        "Cam_Shot20", 26.8, (-21, -119.31, 2.1), (-1, 0, 2.1), 8, False, 0.045, 551
    )
    locate(cam, (1, (-21, -119.31, 2.1)), (28, (-15.123, -118.87, 2.14)), (120, (3.71, -116, 2.227)))
    locate(focus, (1, (-1, 0, 2.1)), (28, (-0.13, 0, 2.14)), (120, (1, 0, 2.227)))
    schedule(cam.data, "shift_y", [(1, 0.186), (38, 0.211), (120, 0.235)])
    return cam
