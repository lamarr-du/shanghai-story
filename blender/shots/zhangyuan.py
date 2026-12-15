"""17 · The window sees her friend first; a half-smile answers the footsteps."""

from math import radians, pi, sin, cos
from random import Random
from blender.core.craft import Batch, Z, X, pivot, paint, lit, aim, arc, locate
from blender.core.lighting import setup_act_lighting, add_light
from blender.core.materials import mat_glass, mat_cotton
from blender.core.surfacing import surface, masonry
from blender.core.camera import create_cinema_camera
from blender.assets.streets import rowhouses, lettering
from blender.assets.garden import plant
from blender.assets.bike_rider import build_commuter_figure
from blender.assets.people import stride


def shopfront():
    b = Batch("Zhangyuan · original lane and opposite shops")
    pave = masonry(
        "Zhangyuan · granite",
        "7F7768",
        "777569",
        "403F3E",
        size=(0.55, 0.25),
        joint=0.008,
        vertical=False,
        rough=0.5,
    )
    b.box((0, 0, -0.11), (50, 29, 0.218), pave)
    rowhouses(b, (14.5, -4.1, 0), pi, 6, 4.64, 7.9, 98, colonial=True)
    b.build()
    shop = pivot("Zhangyuan · window", at=(0.95, 1.79, 0), yaw=radians(-8))
    shell = Batch("Zhangyuan · boutique", shop)
    bronze = paint("90663B", 0.31, 0.58)
    molding = surface("Oak beading", "5B301D", "wood")
    brick = masonry("Lane · blue brick", "6F7474", "4E5455", "8C9086", size=(0.23, 0.078), joint=0.005)
    curtain = mat_cotton("725131", "Fitting room curtain")
    surround = surface("Door jamb", "C6BDA9", "lime")
    shell.box((0, 1.28, 1.66), (12, 0.1, 3.4), curtain)
    shell.box((0, 0, 0.303), (13, 0.52, 0.60), brick)
    shell.box((0, 0, 0.61), (13, 0.58, 0.084), surround)
    shell.box((0, 0.45, 0.61), (13, 1.02, 0.075), molding)
    for x in (-4.13, -2.43, 1.68, 4.13):
        shell.box((x, 0.18, 1.73), (0.39, 0.86, 3.46), brick)
        for z in (0.29, 0.41, 2.73, 2.87):
            shell.box((x, 0.11, z), (0.50, 0.86, 0.103), surround)
    for x in (-3.89, -2.72, -2.14, -1.22, 0.48, 1.43, 1.92, 3.36):
        shell.box((x, -0.075, 1.78), (0.044, 0.082, 2.78), molding)
        for k in (-1, 1):
            shell.box((x + k * 0.022, -0.119, 1.78), (0.007, 0.013, 2.78), bronze)
    for z in (0.784, 2.14, 2.21):
        shell.box((0, -0.081, z), (11, 0.065, 0.047), molding)
        shell.box((0, -0.113, z + 0.019), (11, 0.007, 0.005), bronze)
    for i in range(33):
        shell.box((-4 + i * 0.27, -0.076, 2.43), (0.022, 0.032, 0.43), molding)
    for x in (-3.4, -1.83, -0.94, 0.16, 1.0, 2.1, 3.6):
        z = 2.046 + 0.25 * sin(7 * x)
        shell.rod((x, 0.58, z), (x, 0.58, 3.2), 0.006, molding, n=6)
        shell.lathe(
            (x, 0.58, z),
            [
                (0.142, -0.054),
                (0.146, -0.041),
                (0.125, 0.008),
                (0.063, 0.045),
                (0.036, 0.087),
                (0.023, 0.124),
            ],
            bronze,
            n=24,
            cap=True,
        )
        shell.ball((x, 0.58, z - 0.041), (0.064, 0.064, 0.093), lit("FFD49A", 8), 20)
    # Tailor's textile rolls, spools, brass hanging rail, a few hanging swatches.
    shell.box((0, 0.79, 1.23), (10, 0.66, 0.045), molding)
    shell.rod((-3.1, 0.63, 1.95), (2.8, 0.63, 1.95), 0.014, bronze, n=12)
    rng = Random(1941)
    for i in range(42):
        x = -3.13 + i * 0.143
        tint = rng.choice(["776A56", "253D48", "6C4531", "355144", "A46B49", "D4BC93", "4C3541"])
        h = 0.19 + rng.uniform(0, 0.28)
        shell.rod((x, 0.59, 0.677), (x, 0.59, 0.68 + h), 0.061, tint, n=13)
        shell.rod((x, 0.59, 0.671), (x, 0.59, 0.729 + h), 0.026, "C7A376", n=9)
        for z in (0.695, 0.75, 0.754, 0.758, 0.77, 0.676 + h):
            shell.rod((x, 0.59, z), (x, 0.59, z + 0.002), 0.062, "C5A675", n=13)
        if i % 5 == 0:
            shell.path(arc((x, 0.636, 1.936), X * 0.043, Z * 0.044, 0, pi * 1.48, n=15), 0.004, bronze)
            shell.path(
                [(x, 0.63, 1.90), (x - 0.157, 0.63, 1.82), (x + 0.157, 0.63, 1.82), (x, 0.63, 1.90)],
                0.004,
                bronze,
            )
            shell.rings(
                [
                    [
                        (x - 0.145 + j * 0.018, 0.613 + 0.015 * cos(2 * j + u * 0.5), 1.823 - 0.44 * u)
                        for j in range(17)
                    ]
                    for u in (0, 0.5, 1)
                ],
                tint,
                loop=False,
            )
    shell.build()
    # A real second surface provides the reflection. No replicated/reversed cast.
    glass = mat_glass("C6D5DE", 0.021, "Zhangyuan · smoked shop window")
    bsdf = next(n for n in glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Metallic"].default_value = 0.29
    # Dust and breath soften the strong reflected window streak without
    # erasing the companion. Reflections still come from the real scene.
    from blender.core.surfacing import Surface

    g = Surface(glass)
    wear = g.noise(5.37, 500, detail=4.1, vector=g.stretch((1.01, 0.41, 0.77)), distort=0.32)
    g.wire(g.map(wear, 0.016, 0.036, 0.26, 0.79), bsdf.inputs["Roughness"])
    b = Batch("Zhangyuan · real glass", shop)
    b.box((0, -0.007, 1.82), (9, 0.021, 2.43), glass)
    b.build()
    for x in (-1.74, 0.957):
        lettering("A T E L I E R", (x, -0.033, 1.52), 0.126, bronze, shop)
        lettering("S H A N G H A I", (x, -0.034, 1.403), 0.044, bronze, shop)
        b = Batch("Zhangyuan · shop marks", shop)
        for r in (0.061, 0.069):
            b.path(arc((x, -0.032, 1.704), X * r, Z * r, n=36), 0.0024, bronze)
        for dy in (-0.215, 0.215):
            b.rod((x + dy - 0.058, -0.032, 1.407), (x + dy + 0.058, -0.032, 1.407), 0.0015, bronze, n=5)
        b.build()
    p = Batch("Zhangyuan · flowers", shop)
    for i, x in enumerate((-1.41, -1.98, 1.534, 1.178, 2.1, 2.77)):
        plant(p, (x, -0.372, 0.012), 1.17 + 0.39 * sin(6 * x), 56 + i, i % 2 == 0)
    p.build()


def smooth(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def build(scene):
    setup_act_lighting(scene, 3, sun_azimuth_deg=65, enable_volume=False)
    for node in scene.world.node_tree.nodes:
        if node.type == "BACKGROUND":
            node.inputs["Strength"].default_value = 0.28
        elif node.type == "TEX_SKY":
            node.sun_intensity = 0.64
    shopfront()
    hero = build_commuter_figure(
        "Zhangyuan_Hero",
        jacket_hex="264158",
        pants_hex="202837",
        hair_bun=True,
        hair_hex="221A21",
        height=1.68,
    )
    friend = build_commuter_figure(
        "Zhangyuan_Companion", jacket_hex="C4AD89", pants_hex="2E3543", hair_hex="362425", height=1.71
    )
    # One footstep is heard in the window. Turn the eyes first, then the shoulders;
    # a small nod as her friend draws level, and both accelerate out of the shot.
    for f in range(1, 151):
        t = (f - 1) / 30
        start = min(t, 1.46) / 1.46
        pause = 1 - (1 - start) ** 1.31
        hx = 0.963 * pause + 1.165 * max(0, t - 3.39) ** 1.15
        cx = -1.72 + min(t, 2.81) * 0.794 + 1.07 * max(0, t - 3.36) ** 1.13

        def glance(delay):
            return smooth((t - 1.31 - delay) / 0.89) - smooth((t - 3.15 - delay) / 0.98)

        nod = sin(pi * smooth((t - 2.54) / 0.60))
        for h, rig, x, y, dist in ((True, hero, hx, 0.889, hx), (False, friend, cx, 0.351, cx + 1.72)):
            bob = -0.027 + 0.018 * cos(4 * pi * dist / (1.11 * rig["s"]))
            stride(rig, f, dist, bob=bob)
            yaw = -99 - 39 * glance(0.31) if h else -84 + 10 * glance(0.44)
            shoulders = (-26 * glance(0.15) if h else 5 * glance(0.22)) + 0.82 * sin(dist * 6.0)
            head = -16 - 36 * glance(0) if h else -8 + 27 * glance(0.22)
            rig["root"].location = (x, y, bob)
            rig["root"].keyframe_insert(data_path="location", frame=f)
            for node, rot in (
                (rig["root"], (0, 0, radians(yaw))),
                (rig["torso"], (-0.035, 0.008 * sin(dist * 6.0), radians(shoulders))),
                (rig["head"], (0.025 - 0.10 * nod if h else 0.02, 0.046 * glance(0.12), radians(head))),
            ):
                node.rotation_euler = rot
                node.keyframe_insert(data_path="rotation_euler", frame=f)
    aim(
        add_light(
            "Zhangyuan · warm book light",
            "AREA",
            (-0.72, -0.28, 2.09),
            energy=51,
            color_hex="FFEBDA",
            size=1.25,
        ),
        (0.91, 0.66, 1.45),
    )
    aim(
        add_light(
            "Zhangyuan · silk rim", "AREA", (1.90, 1.65, 2.10), energy=57, color_hex="F2D2AB", size=1.12
        ),
        (0.93, 0.85, 1.53),
    )
    aim(
        add_light(
            "Zhangyuan · skylight",
            "AREA",
            (1.41, -1.27, 1.81),
            energy=11,
            color_hex="C5D9ED",
            size=1.92,
        ),
        (0.86, 0.65, 1.46),
    )
    aim(
        add_light(
            "Zhangyuan · window light",
            "AREA",
            (0.8, 2.15, 1.86),
            energy=10,
            color_hex="FFBB72",
            size=0.88,
        ),
        (0.8, 2.61, 1.48),
    )
    # Two small sources approximating distinct reflected shop apertures.
    # Unlike dots on iris geometry these move over the curved cornea as the
    # head turns, and disappear behind the real closing eyelid.
    import bpy

    iris_only = bpy.data.collections.new("Zhangyuan · small eye-light receivers")
    for o in scene.objects:
        if o.name.startswith("Zhangyuan") and "visible curved sclera" in o.name:
            iris_only.objects.link(o)
    for j, (pos, energy, color) in enumerate(
        (
            ((0.848, 0.254, 1.887), 0.74, "FFF0DC"),
            ((0.286, 1.054, 1.623), 0.56, "DCE5F5"),
        )
    ):
        glint = add_light(
            f"Zhangyuan · small corneal reflection {j}",
            "POINT",
            pos,
            energy=energy,
            color_hex=color,
            size=0.028,
        )
        glint.light_linking.receiver_collection = iris_only
        glint.data.diffuse_factor = 0.03
        glint.data.specular_factor = 0.93
        glint.visible_camera = False
        glint.visible_transmission = False
    # Keep the large virtual softboxes out of the actual boutique reflection.
    for light in scene.objects:
        if light.type == "LIGHT" and light.data.type == "AREA":
            light.visible_glossy = False
            light.visible_camera = False
            light.visible_transmission = False
            light.data.specular_factor = 0.0
            light.data.transmission_factor = 0.0
    cam, focus = create_cinema_camera(
        "Cam_Shot17", 60, (0.1, -0.21, 1.49), (0, 0.92, 1.42), 4.3, True, 0.03, 240
    )
    locate(
        cam,
        (1, (0.31, -0.18, 1.44)),
        (32, (0.79, -0.64, 1.49)),
        (71, (0.62, -0.83, 1.49)),
        (106, (0.814, -1.43, 1.43)),
        (150, (3.26, -1.98, 1.40)),
    )
    locate(
        focus,
        (1, (-0.011, 0.85, 1.448)),
        (32, (0.64, 0.842, 1.474)),
        (71, (0.746, 0.765, 1.474)),
        (106, (0.881, 0.678, 1.427)),
        (150, (2.526, 0.614, 1.302)),
    )
    return cam
