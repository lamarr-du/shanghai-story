"""Plane trees, potted shrubs, and wind-blown leaves. Botanical shapes are geometry."""

from __future__ import annotations
from math import cos, sin, pi, tau, sqrt
from random import Random
from mathutils import Vector as V
from blender.core.craft import Batch, Z, X, pivot, schedule, frame
from blender.core.surfacing import surface
from blender.core.materials import _new_mat, hex_to_linear
import bpy


def leaf_material(color):
    name = "Leaf_" + color
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, nt, bs = _new_mat(name)
    bs.inputs["Base Color"].default_value = hex_to_linear(color)
    bs.inputs["Roughness"].default_value = 0.52
    # Scattered light under the canopy. The leaf is a single curved surface, not a sphere.
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    tr.inputs["Color"].default_value = hex_to_linear(color)
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = 0.34
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    nt.links.new(bs.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m


def blade(b, p, d, w, m, twist=0, maple=False):
    p, d = V(p), V(d)
    a = d.cross(Z)
    if a.length < 1e-7:
        a = X.copy()
    a.normalize()
    c = a.cross(d).normalized()
    side = (a * cos(twist) + c * sin(twist)) * w
    keel = (c * cos(twist) - a * sin(twist)) * w * 0.30
    mid = p + d * 0.48 + keel
    if maple:
        shape = [
            (0.11, 0.26),
            (0.22, 0.82),
            (0.31, 0.48),
            (0.63, 1),
            (0.57, 0.35),
            (1, 0),
            (0.57, -0.35),
            (0.63, -1),
            (0.31, -0.48),
            (0.22, -0.82),
            (0.11, -0.26),
            (0, 0),
        ]
        ring = [p + d * u + side * v for u, v in shape]
    else:
        ring = [p, p + d * 0.42 + side, p + d, p + d * 0.46 - side]
    n = len(ring)
    b._add([mid] + ring, [(0, i + 1, (i + 1) % n + 1) for i in range(n)], m, True)


def foliage(b, rng, at, radius, count, palette, scale=0.19, maple=False):
    """Folded leaves mixed with smaller silhouettes on offset branch tips."""
    center = V(at)
    rx, ry, rz = radius
    for _ in range(count):
        z = rng.uniform(-1, 1)
        t = rng.uniform(0, tau)
        d = rng.random() ** 0.44
        q = (1 - z * z) ** 0.5
        p = center + V((rx * d * q * cos(t), ry * d * q * sin(t), rz * d * z))
        a = t + rng.uniform(-2.4, 2.4)
        sz = scale * rng.uniform(0.65, 1.35)
        v = V((cos(a), sin(a), rng.uniform(-0.85, 0.63))) * sz
        m = palette[rng.randrange(len(palette))]
        blade(b, p, v, sz * rng.uniform(0.22, 0.56), m, rng.uniform(-1.15, 1.15), maple)


def tree(
    at,
    height=7.0,
    crown=2.7,
    seed=0,
    *,
    near=False,
    parent=None,
    wind=True,
    colors=("183B30", "335634", "647432", "8A9546", "91A348"),
    slender=False,
):
    """Forking street plane with small clumps, light leaks, and gently delayed tips."""
    rng = Random(seed)
    root = pivot(f"Plane_{seed}", parent, at)
    trunk = Batch(f"Twisted bark {seed}", root)
    leaves = Batch(f"Leaf masses {seed}", root)
    bark = surface("Platanus_Bark", "968967", "bark")
    palette = [leaf_material(c) for c in colors]
    r = height * (0.017 if slender else 0.028)
    nearly = rng.uniform(-0.1, 0.1) * height
    joint = V((nearly, 0, height * 0.52))
    trunk.path(
        [V((0, 0, -0.08)), V((0.0, -0.02, 0.26)), V((nearly * 0.32, 0.04, height * 0.29)), joint],
        [r * 1.53, r * 1.07, r * 0.95, r * 0.74],
        bark,
        11,
    )
    for i in range(6 if near else 5):
        a = tau * (i / 5.55) + rng.uniform(-0.2, 0.3)
        side = V((cos(a), sin(a), 0))
        start = joint - Z * (i % 3) * 0.1
        p1 = start + side * crown * rng.uniform(0.25, 0.54) + Z * height * rng.uniform(0.12, 0.24)
        p2 = p1 + side * crown * rng.uniform(0.22, 0.42) + Z * height * rng.uniform(0.065, 0.205)
        trunk.path([start, p1, p2], [r * 0.60, r * 0.29, r * 0.13], bark, 8)
        for j in range(5 if near else 3):
            d = frame(rng.uniform(-2.0, 2.0)) @ side
            q = p1.lerp(p2, (j + 1) / (5 if near else 3))
            tip = q + d * crown * rng.uniform(0.16, 0.48) + Z * height * rng.uniform(-0.005, 0.19)
            bend = q.lerp(tip, 0.5) + Z * 0.13
            trunk.path([q, bend, tip], [r * 0.20, r * 0.095, r * 0.029], bark, 5)
            for k in range(3 if near else 2):
                end = (
                    tip
                    + frame(rng.uniform(-pi, pi)) @ side * (crown * rng.uniform(0.04, 0.33))
                    + Z * height * rng.uniform(-0.055, 0.08)
                )
                trunk.rod(bend, end, r * 0.077, bark, r * 0.009, 4)
                sz = crown * (0.26 if near else 0.34)
                foliage(
                    leaves,
                    rng,
                    end,
                    (sz, sz, sz * 0.66),
                    62 if near else 30,
                    palette,
                    crown * (0.064 if near else 0.107),
                    maple=near and k != 1,
                )
    trunk.build()
    o = leaves.build()
    if wind:
        schedule(
            o,
            "rotation_euler",
            [
                (
                    f,
                    (
                        0.0034 * sin(0.054 * f + seed),
                        0.004 * sin(0.078 * f + seed),
                        0.006 * cos(0.063 * f + seed),
                    ),
                )
                for f in range(1, 192, 12)
            ],
        )
    return root


def plant(b, at, s=1, seed=37, flowers=False):
    """Rimmed terracotta pot, dark soil and separate curling leaf stems."""
    p = V(at)
    rng = Random(seed)
    clay = surface("Terracotta", "A55635", "clay")
    b.lathe(
        p,
        [
            (u * s, v * s)
            for u, v in [
                (0.12, 0),
                (0.177, 0.25),
                (0.19, 0.26),
                (0.19, 0.293),
                (0.17, 0.301),
                (0.16, 0.26),
            ]
        ],
        clay,
        16,
        cap=True,
    )
    b.rod(p + Z * 0.254 * s, p + Z * 0.29 * s, 0.157 * s, "30291E", n=16)
    for i in range(27):
        a = i * 2.39996
        d = V((cos(a), sin(a), 0))
        tip = p + (d * (0.07 + 0.17 * i / 27) + Z * rng.uniform(0.35, 0.70)) * s
        q = p + Z * 0.278 * s + d * 0.042 * s
        b.rod(q, tip, 0.0055 * s, "4D592F", 0.0021 * s, 4)
        blade(
            b,
            tip,
            (d * 0.17 + Z * rng.uniform(0.025, 0.185)) * s,
            0.065 * s,
            rng.choice(("365530", "51742D", "7A923F", "97A158")),
            rng.uniform(-0.66, 0.7),
        )
        if flowers and i % 3 == 0:
            for k in range(4):
                b.ball(
                    tip + V((cos(k * pi / 2), sin(k * pi / 2), 1)) * 0.026 * s,
                    (0.025 * s, 0.021 * s, 0.016 * s),
                    rng.choice(("EF6648", "CE4227", "FEB55D", "E69775")),
                    6,
                    4,
                )


def coppice(
    b,
    at,
    height,
    radius,
    seed=31,
    palette=("243D2F", "435C35", "68743E", "7A824C"),
    count=9,
    leaves=False,
):
    """Distant tree crown: branched, ragged clusters instead of faceted balls."""
    rng = Random(seed)
    p = V(at)
    base = p + Z * height * 0.33
    b.rod(p, base, radius * 0.105, "4E3C31", radius * 0.055, n=6)
    for j in range(count):
        f = (j + 0.3) / count
        a = j * 2.4
        d = V((cos(a), sin(a), 0))
        tip = p + Z * height * (0.51 + 0.46 * f) + d * radius * sqrt(1 - f) * 0.96
        b.rod(base, tip, radius * 0.054, "503C30", 0.022, 4)
        sz = radius * (0.51 - 0.08 * f)
        rings = []
        for h in (-0.89, -0.51, -0.13, 0.33, 0.68, 0.91):
            ring = []
            for i in range(11):
                t = tau * i / 11 + h * 0.37
                g = (1 - h * h) ** 0.5 * rng.uniform(0.79, 1.24)
                ring.append(tip + V((cos(t) * g, sin(t) * g, h + rng.uniform(-0.13, 0.13))) * sz)
            rings.append(ring)
        if leaves:
            for k in range(9):
                a = 2.41 * k
                r = V((cos(a), sin(a), rng.uniform(-0.57, 1.22))).normalized()
                shoot = tip + r * sz * rng.uniform(0.76, 1.21)
                b.rod(tip, shoot, 0.022, "584232", 0.008, n=4)
                foliage(
                    b, rng, shoot, (sz * 0.43, sz * 0.46, sz * 0.39), 31, palette, min(sz * 0.35, 0.248)
                )
            foliage(b, rng, tip, (sz, sz, sz), 112, palette, min(sz * 0.41, 0.29))
            continue
        b.rings(rings, rng.choice(palette[:3]), soft=False, cap=True)
        for i in range(43):
            t = rng.random() * tau
            v = V((cos(t), sin(t), rng.uniform(-0.71, 1.23))).normalized()
            q = tip + v * (sz * rng.uniform(0.93, 1.36))
            c = v.cross(Z).normalized() * (sz * rng.uniform(0.09, 0.28))
            w = Z * (sz * rng.uniform(0.12, 0.33))
            b.poly(
                [q - c - w, q + c - w * 0.45, q + c * 0.8 + w, q - c * 0.67 + w * 0.64],
                rng.choice(palette),
            )
