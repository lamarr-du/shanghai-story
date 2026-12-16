"""Plane trees, potted shrubs, and wind-blown leaves. Botanical shapes are geometry."""

from __future__ import annotations
from math import cos, sin, pi, tau, sqrt
from random import Random
from mathutils import Vector as V
from blender.core.craft import Batch, Z, X, pivot, schedule, frame, cubic
from blender.core.surfacing import Surface, surface
from blender.core.scene import ensure_collection, link_obj
from blender.core.materials import _new_mat, hex_to_linear
import bpy


def leaf_material(color):
    """Chlorophyll, wax and transmitting mesophyll have independent variation."""
    if not isinstance(color, str):
        return color
    name = "Leaf_" + color
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, _, _ = _new_mat(name)
    rgba = hex_to_linear(color)
    m.diffuse_color = rgba
    g = Surface(m)
    freckles = g.noise(74, detail=2, distort=0.27)
    pigment = g.col(
        freckles,
        [
            (0.18, (*[0.63 * x for x in rgba[:3]], 1)),
            (0.56, rgba),
            (0.81, (*[1.19 * x for x in rgba[:3]], 1)),
        ],
    )
    g.finish(pigment, g.map(freckles, 0.38, 0.64), g.bump(freckles, 0.00028, 0.31))
    g.bs.inputs["Specular IOR Level"].default_value = 0.27
    g.bs.inputs["Coat Weight"].default_value = 0.055
    g.bs.inputs["Coat Roughness"].default_value = 0.4
    tr = g.node("BsdfTranslucent", 180, -170)
    # Light through a leaf scatters green; use a single weighted lobe, not emission.
    tr.inputs["Color"].default_value = (rgba[0] * 0.92, rgba[1] * 1.18, rgba[2] * 0.47, 1)
    mix = g.node("MixShader", 420, 80)
    back = g.node("NewGeometry", 160, -330).outputs["Backfacing"]
    g.wire(g.map(back, 0.19, 0.39, 0.0, 1.0, x=160, y=-450), mix.inputs[0])
    g.wire(g.bs.outputs[0], mix.inputs[1])
    g.wire(tr.outputs[0], mix.inputs[2])
    out = next(n for n in g.tree.nodes if n.type == "OUTPUT_MATERIAL")
    g.wire(mix.outputs[0], out.inputs["Surface"])
    return m


def blade(b, p, d, w, m, twist=0, maple=False, *, lod=1, vein=False):
    """Cambered blade with a nonplanar attachment, curved elliptical profile and curled margin.

    The same root-to-tip tangent is used for the midrib. No alpha textures, billboards or
    triangle fan around one artificially raised centre.
    """
    p, d = V(p), V(d)
    a = d.cross(Z)
    if a.length < 1e-7:
        a = X.copy()
    a.normalize()
    c = a.cross(d).normalized()
    side = a * cos(twist) + c * sin(twist)
    normal = c * cos(twist) - a * sin(twist)
    phase = sin(13.79 * p.x + 11.28 * p.y + 19.12 * p.z + 3.6 * twist)
    if maple:
        uwidth = [
            (0, 0.02),
            (0.115, 0.44),
            (0.208, 0.73),
            (0.29, 0.61),
            (0.36, 0.98),
            (0.43, 0.78),
            (0.52, 0.55),
            (0.66, 0.59),
            (0.76, 0.50),
            (0.90, 0.22),
            (1, 0.025),
        ]
    elif lod:
        uwidth = [
            (0, 0.02),
            (0.14, 0.51),
            (0.30, 0.87),
            (0.48, 1),
            (0.66, 0.84),
            (0.84, 0.44),
            (1, 0.02),
        ]
    else:
        uwidth = [(0, 0.024), (0.24, 0.76), (0.49, 1), (0.76, 0.68), (1, 0.024)]

    def vertex(u, width, v):
        setback = abs(v) * w / max(d.length, 0.001)
        # Pinnae of the plane leaf lean outward and slightly towards the tip.
        tip_sweep = 0.21 * setbacks(u, setback) if maple else 0.083 * setbacks(u, setback)
        cu = (cos(pi * u) * 0.14 + 0.08 * phase) * v * v * width
        cu += 0.31 * sin(pi * u) - 0.21 * u**2 + 0.13 * v * u * (phase + 0.34)
        pu = u + tip_sweep
        return (
            p
            + d * pu
            + side * (w * (width * v * (1 + 0.08 * phase * v) + 0.086 * sin(pi * u) * phase))
            + normal * (w * cu)
        )

    lanes = (-1, -0.53, 0, 0.53, 1) if lod > 1 else (-1, 0, 1)
    b.rings([[vertex(u, ww, v) for v in lanes] for u, ww in uwidth], leaf_material(m), loop=False)
    if vein:
        mm = leaf_material("667346")
        b.path(
            [vertex(u, ww, 0) + normal * 0.0003 for u, ww in uwidth],
            [min(0.0010, w * 0.023) * (1.013 - u * 0.94) for u, _ in uwidth],
            mm,
            n=4,
        )
        for k in (2, 4, 6):
            if k + 1 >= len(uwidth):
                break
            u, ww = uwidth[k]
            v, vw = uwidth[k + 1]
            for side_k in (-1, 1):
                b.rod(
                    vertex(u, ww, 0) + normal * 0.00022,
                    vertex(v, vw, side_k * 0.78) + normal * 0.00018,
                    min(0.00040, w * 0.008),
                    mm,
                    0.00010,
                    n=3,
                    cap=False,
                )


def setbacks(u, setback):
    return setback * sin(pi * u)


def foliage(b, rng, at, radius, count, palette, scale=0.19, maple=False):
    """Small botanical fragments distributed around a close cluster or planter."""
    center = V(at)
    rx, ry, rz = radius
    for i in range(count):
        z = rng.uniform(-1, 1)
        t = rng.uniform(0, tau)
        d = rng.random() ** 0.44
        q = (1 - z * z) ** 0.5
        p = center + V((rx * d * q * cos(t), ry * d * q * sin(t), rz * d * z))
        a = t + rng.uniform(-2.4, 2.4)
        sz = scale * rng.uniform(0.65, 1.35)
        v = V((cos(a), sin(a), rng.uniform(-0.85, 0.63))) * sz
        m = palette[rng.randrange(len(palette))]
        blade(b, p, v, sz * rng.uniform(0.22, 0.56), m, rng.uniform(-1.15, 1.15), maple, lod=0)


def _spray(leaves, woody, rng, a, b, radius, size, palette, bark, n, near=False, plane=False):
    """Alternating deciduous leaves along shoots whose origin really meets the twig."""
    a, b = V(a), V(b)
    stalk = b - a
    cross = stalk.cross(Z).normalized()
    if cross.length < 0.8:
        cross = X
    bow = cross * radius * rng.uniform(-0.47, 0.47) + Z * radius * 0.21
    mid = a + stalk * 0.46 + bow
    woody.path([a, mid, b], (radius * 0.030, radius * 0.014, radius * 0.0045), bark, n=4)
    for i in range(n):
        u = (i + rng.uniform(0.26, 0.83)) / n
        attach = a.lerp(mid, u / 0.46) if u < 0.46 else mid.lerp(b, (u - 0.46) / 0.54)
        outward = cross * (1 if i % 2 else -1)
        side = outward.lerp(stalk.normalized(), rng.uniform(0.24, 0.75))
        side = (side + Z * rng.uniform(-0.47, 0.22)).normalized()
        length = size * rng.uniform(0.60, 1.23) * (1.03 - 0.33 * u**2)
        base = attach + side * (length * rng.uniform(0.14, 0.36))
        if near or (plane and i % 3 == 0):
            woody.rod(attach, base, size * 0.009, bark, size * 0.005, n=3, cap=False)
        v = side * length + Z * (length * rng.uniform(-0.36, 0.13))
        material = (
            rng.choices(palette, weights=[1, 5, 5, 2, 1][: len(palette)])[0]
            if len(palette) <= 5
            else rng.choice(palette)
        )
        blade(
            leaves,
            base,
            v,
            length * rng.uniform(0.30, 0.50),
            material,
            rng.uniform(-0.92, 0.92),
            plane and (near or i % 4 == 0),
            lod=1 if near else 0,
            vein=near and i % 4 == 0,
        )


def tree(
    at,
    height=7.0,
    crown=2.7,
    seed=0,
    *,
    near=False,
    parent=None,
    wind=True,
    colors=("294635", "4A6838", "5F7641", "81904A", "979D58"),
    slender=False,
    bark_override=None,
):
    """Plane tree with buttressed roots, spotted, flaking bark and independent branch tips."""
    rng = Random(seed)
    root = pivot(f"Plane_{seed}", parent, at)
    trunk = Batch(f"Plane {seed} · divided trunk and root flare", root)
    bark = bark_override or surface("Platanus_Bark", "968967", "bark", contrast=0.83)
    palette = [leaf_material(c) for c in colors]
    r = height * (0.017 if slender else 0.027)
    joint = V((rng.uniform(-0.09, 0.09), rng.uniform(-0.062, 0.062), 0.489)) * height
    for i in range(4 if near else 3):
        a = tau * i / 4 + rng.uniform(-0.31, 0.31)
        d = V((cos(a), sin(a), 0))
        trunk.path(
            [(0, 0, r * 1.8), d * r * 1.33 + Z * r * 0.39, d * r * 2.8 - Z * 0.022],
            (r * 0.38, r * 0.42, r * 0.07),
            bark,
            9 if near else 7,
        )
    if bark_override is None:
        trunk.path(
            [(0, 0, -0.08), (0, 0, 0.044), joint * 0.17, joint * 0.52, joint * 0.81, joint],
            (r * 1.54, r * 1.39, r * 1.036, r * 0.94, r * 0.858, r * 0.74),
            bark,
            18 if near else 13,
        )
    else:
        from math import exp
        from mathutils.noise import noise as noise3

        rings = []
        groove_faces = []
        fissure = surface(
            "Plane bark · cold shaded split interior", "383735", "bark", 0.94, contrast=0.71
        )
        edge = surface("Plane bark · cold flaking inner bark", "59564F", "bark", 0.89, contrast=0.81)
        count = 104 if near else 48
        nz = 88 if near else 36
        for iz in range(nz + 1):
            u = iz / nz
            z = -0.055 + (joint.z + 0.061) * u
            xy = joint.copy()
            xy.z = 0
            xy *= u**1.35
            taper = r * (1.04 - 0.30 * u + 0.51 * exp(-u * 19))
            row = []
            sinks = []
            for j in range(count):
                a = tau * j / count
                split = 11 * a - 2.61 * sin(z * 1.23 + a * 0.57) + 1.85 * sin(z * 2.97 + a * 2.29)
                groove = (0.5 + 0.5 * cos(split)) ** 8
                fine = (0.5 + 0.5 * cos(29 * a + 2.76 * sin(a * 3.1 + z * 1.21) - z * 0.53)) ** 12
                dry = (0.5 + 0.5 * cos(43 * a - z * 1.69 + 0.69 * sin(6.3 * a - z * 7.72))) ** 8
                cracks = noise3(V((7.62 * cos(a), 7.62 * sin(a), z * 5.41 + seed * 0.2)))
                breaks = 0.39 + 0.61 * sin(z * 3.57 + a * 5.29) ** 2
                thick = taper * (
                    1
                    - 0.139 * groove * breaks
                    - 0.047 * fine
                    - 0.037 * dry
                    + 0.11 * cracks
                    + 0.061 * sin(3 * a + z * 0.99)
                    + 0.056 * sin(a * 7 - 0.93 * z)
                    + 0.024 * sin(18 * a + z * 3.52)
                )
                row.append(xy + V((thick * cos(a), thick * sin(a), z)))
                chips = noise3(V((10.92 * cos(a), 8.34 * sin(a), z * 9.17 + seed * 0.24)))
                # Bark exposes random short seam segments, not a fixed stripe
                # climbing from root to branch. The underlying mesh still dips.
                worn = 0.63 + 0.37 * sin(z * 5.41 + a * 4.58 + 1.83 * chips) ** 2
                sinks.append(max(groove * breaks, fine * 0.52, dry * 0.42) * worn)
            rings.append(row)
            groove_faces.append(sinks)
        start = len(trunk.faces)
        trunk.rings(rings, bark, cap=True)
        cavity = trunk.slots.setdefault(fissure, len(trunk.slots))
        flank = trunk.slots.setdefault(edge, len(trunk.slots))
        for z in range(nz):
            for a in range(count):
                z2, a2 = z + 1, (a + 1) % count
                v0, v1 = groove_faces[z], groove_faces[z2]
                dark = (v0[a] + v0[a2] + v1[a] + v1[a2]) * 0.25
                if dark > 0.49:
                    trunk.colors[start + z * count + a] = cavity
                elif dark > 0.422:
                    trunk.colors[start + z * count + a] = flank
    branch_count = 7 if near else 6
    for i in range(branch_count):
        a = tau * (i / branch_count) + rng.uniform(-0.29, 0.27)
        side = V((cos(a), sin(a), 0))
        start = joint * rng.uniform(0.82, 1.04)
        p1 = start + side * crown * rng.uniform(0.22, 0.48) + Z * height * rng.uniform(0.08, 0.19)
        top = p1 + side * crown * rng.uniform(0.37, 0.51) + Z * height * rng.uniform(0.15, 0.246)
        chain = cubic(start, start.lerp(p1, 0.57) + Z * 0.14, p1, top, 12)
        trunk.path(
            chain,
            [r * (0.55 * (1 - t / 13) ** 1.28 + 0.027) for t in range(13)],
            bark,
            9,
        )
        anchor = chain[7]
        branch = pivot("Fine twigs · %s.%s" % (seed, i), root, anchor)
        wood = Batch("Tapered branches · %s.%s" % (seed, i), branch)
        leaves = Batch("Cambered plane foliage · %s.%s" % (seed, i), branch)
        twigs = 15 if near else 10
        for j in range(twigs):
            u = 0.17 + 0.82 * (j / max(1, twigs - 1))
            s = 4 + 7.966 * u
            k = min(int(s), 11)
            start2 = chain[k].lerp(chain[k + 1], s - k) - anchor
            v = frame((1 if j % 2 else -1) * rng.uniform(0.63, 1.68)) @ side
            end = (
                start2
                + v * crown * rng.uniform(0.22, 0.47) * (1 - 0.30 * u)
                + Z * height * rng.uniform(-0.035, 0.155)
            )
            bow = start2.lerp(end, 0.45) + Z * height * 0.021
            wood.path([start2, bow, end], (r * 0.18, r * 0.095, r * 0.019), bark, 6)
            for k in range(7 if near else 6):
                attach = bow.lerp(end, 0.12 + 0.88 * k / (6 if near else 5))
                sprig = frame((1 if k % 2 else -1) * rng.uniform(0.68, 1.73)) @ v
                for l in range(3 if near else 2):
                    sdir = frame((l - 0.71) * rng.uniform(0.37, 0.81)) @ sprig
                    shoot = (
                        attach
                        + sdir * crown * rng.uniform(0.12, 0.31)
                        + Z * crown * rng.uniform(-0.16, 0.23)
                    )
                    _spray(
                        leaves,
                        wood,
                        rng,
                        attach,
                        shoot,
                        crown * 0.17,
                        min(0.286, crown * (0.081 if near else 0.095)),
                        palette,
                        bark,
                        9 if near else 7,
                        near,
                        plane=True,
                    )
        wood.build()
        crown_mesh = leaves.build()
        if wind and crown_mesh:
            schedule(
                branch,
                "rotation_euler",
                [
                    (
                        f,
                        (
                            0.0072 * sin(0.046 * f + 0.21 * seed + i * 0.68),
                            0.0094 * sin(0.058 * f + 0.19 * seed - i * 0.64),
                            0.0084 * cos(0.071 * f + seed * 0.08 + i * 0.39),
                        ),
                    )
                    for f in [-7, *range(1, 180, 10), 191]
                ],
            )
    trunk.build()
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


def _canopy_cluster(at, size, phase, parent, colors, variant):
    """Linked leaf populations for long lenses, sharing geometry not screen-space sprites.

    At the canopy scale the overlap of leaves matters more than veins. Instance the
    full batch rather than materialising millions of world-space leaves.
    """
    key = "Deciduous leaf-population %s %d" % ("_".join(m.name[5:] for m in colors), variant)
    col = ensure_collection("Far canopy · linked meshes")
    mesh = bpy.data.meshes.get(key)
    if mesh:
        obj = link_obj(bpy.data.objects.new("Canopy tuft", mesh), col)
        obj.parent = parent
    else:
        rng = Random(18569 + 257 * variant)
        b = Batch(key, parent, col)
        for i in range(9):
            th = 2.39996 * i + rng.uniform(-0.4, 0.31)
            at0 = V((0.449 * cos(th), 0.444 * sin(th), (0.074 * i - 0.31) + rng.uniform(-0.19, 0.17)))
            for j in range(48):
                az = rng.uniform(0, tau)
                h = rng.uniform(-1, 1)
                u = sqrt(1 - h * h)
                r = (rng.random() ** 0.67) * rng.uniform(0.51, 0.768)
                base = at0 + V((u * cos(az), u * sin(az), h * 0.754)) * r
                d = V((cos(az + 0.88 * i), sin(az + 0.88 * i), rng.uniform(-0.55, 0.52))).normalized()
                dd = rng.uniform(0.093, 0.256)
                blade(
                    b,
                    base,
                    d * dd,
                    dd * rng.uniform(0.26, 0.54),
                    rng.choice(colors),
                    rng.uniform(-1.1, 1.1),
                    lod=0,
                )
        obj = b.build()
        obj.data.name = key
    obj.location = at
    obj.scale = size
    obj.rotation_euler.z = phase
    return obj


def coppice(
    b,
    at,
    height,
    radius,
    seed=31,
    palette=("2A4833", "3E5A36", "587040", "74834A"),
    count=9,
    leaves=False,
    dense=False,
):
    """Medium/long-lens LOD: loose shoots and layered small curved silhouettes.

    Individual lobes never stand in for whole branches. Fewer quads and a coarser
    branch hierarchy trade geometric detail for stable silhouettes at distance.
    """
    rng = Random(seed)
    p = V(at)
    bark = surface("Coppice · grey cervices", "75664C", "bark", contrast=0.62)
    palette = [leaf_material(c) for c in palette]
    a = rng.random() * tau
    bias = V((cos(a), sin(a), 0.06)) * radius * 0.115
    crown_base = p + Z * height * 0.34 + bias
    centre = p + Z * height * 0.69 + bias
    b.path(
        [p - Z * 0.024, p.lerp(crown_base, 0.40), crown_base, centre],
        (radius * 0.083, radius * 0.061, radius * 0.049, radius * 0.021),
        bark,
        6,
    )
    for j in range(count):
        a = j * 2.399963 + rng.uniform(-0.39, 0.39)
        t = (j + 0.5) / count
        direction = V((cos(a), sin(a), 0))
        reach = radius * (0.27 + 0.70 * sqrt(1 - t))
        q = p + direction * reach + Z * height * (0.46 + 0.47 * t) + bias
        w = crown_base.lerp(centre, t * 0.72) + direction * reach * 0.16
        inner = w.lerp(q, 0.49) + Z * radius * 0.14
        b.path([w, inner, q], (radius * 0.036, radius * 0.022, radius * 0.0036), bark, 5)
        # Four depths inside each branch envelope, not a shell of opaque wedges.
        if (count >= 5 or dense) and not leaves:
            for k in range(4 if dense and count < 5 else 7):
                angle = a + 2.4 * k + rng.uniform(-0.21, 0.21)
                v = V((cos(angle), sin(angle), rng.uniform(-0.40, 0.62)))
                mid = inner.lerp(q, rng.uniform(0.43, 1.191)) + v * radius * rng.uniform(0.135, 0.332)
                sz = radius * rng.uniform(0.334, 0.519)
                b.rod(inner, mid, radius * 0.0109, bark, radius * 0.0017, n=4, cap=False)
                _canopy_cluster(
                    mid,
                    (sz, sz * rng.uniform(0.87, 1.18), sz * rng.uniform(0.83, 1.24)),
                    angle,
                    b.parent,
                    palette,
                    (seed + j + k) % 7,
                )
        for k in range(15 if leaves else (9 if count >= 5 else 11)):
            angle = a + (k - 1.2) * 2.3999 + rng.uniform(-0.36, 0.36)
            spray = V((cos(angle), sin(angle), rng.uniform(-0.37, 0.51)))
            turn = q.lerp(inner, rng.uniform(0.006, 0.60))
            dest = turn + spray * radius * rng.uniform(0.23, 0.58)
            _spray(
                b,
                b,
                rng,
                turn,
                dest,
                radius * 0.11,
                min(0.53, radius * (0.21 if not leaves else 0.17)),
                palette,
                bark,
                7 if leaves else (8 if count >= 6 else 7),
            )


def willow(at, height=8.7, crown=3.9, seed=0):
    """Riparian willow: bowed branch architecture with pendant, scale-sized leaflets."""
    rng = Random(seed)
    root = pivot(f"Willow_{seed}", at=at)
    b = Batch("Willow · knotty and divided trunk", root)
    bark = surface("Willow · furrowed willow bark", "7D6A51", "bark", 0.86, scale=1.2)
    mats = [leaf_material(c) for c in ("304943", "546741", "75844C", "89985C")]
    o = V((0.19, 0.26, height * 0.56))
    b.path(
        [
            (0, 0, -0.2),
            (0.045, 0.064, 0.51),
            (0.094, 0.15, height * 0.22),
            (-0.057, 0.188, height * 0.40),
            o,
        ],
        (0.433, 0.384, 0.329, 0.231, 0.173),
        bark,
        n=13,
    )
    for i in range(8):
        a = rng.uniform(-0.22, 0.22) + tau * i / 8
        d = V((cos(a), sin(a), 0))
        start = o * rng.uniform(0.78, 0.99)
        rise = o + Z * (0.27 * height) + d * crown * rng.uniform(0.34, 0.54)
        end = rise + d * crown * rng.uniform(0.37, 0.79) - Z * height * 0.129
        line = cubic(start, start + Z * 0.685 + d * crown * 0.11, rise, end, 14)
        b.path(line, [0.162 * (1 - 0.945 * i / 14) ** 1.112 for i in range(15)], bark, n=9)
        pivoted = pivot(f"Willow branch · {seed}.{i}", parent=root, at=rise)
        sprays = Batch("Willow · cascading leaflets", pivoted)
        for j in range(9):
            v = 0.286 + 0.714 * j / 8
            k = round(14 * v)
            air = line[k] - rise
            fan = frame((1 if j % 2 else -1) * rng.uniform(0.339, 0.86)) @ d
            pr = air + fan * crown * rng.uniform(0.28, 0.549) + Z * rng.uniform(0.291, 0.73)
            e = pr + fan * crown * 0.409 - Z * height * rng.uniform(0.12, 0.23)
            mid = air.lerp(pr, 0.47) + Z * 0.317
            sweep = cubic(air, mid, pr, e, 8)
            sprays.path(sweep, [0.032 * (1 - 0.91 * k / 9) for k in range(9)], bark, n=5)
            for k in range(1, 9):
                a = sweep[k]
                jv = fan * (1 - 0.52 * k / 9)
                for ll in range(3):
                    h = height * rng.uniform(0.085, 0.205) * (0.68 + 0.48 * k / 8)
                    vec = frame((ll - 1) * rng.uniform(0.405, 0.907)) @ jv
                    q = a + vec * crown * rng.uniform(0.066, 0.283) - Z * h
                    drops = cubic(
                        a,
                        a + vec * crown * 0.06 + Z * h * 0.131,
                        q - vec * crown * 0.052 + Z * h * 0.34,
                        q,
                        11,
                    )
                    sprays.path(drops, [0.007 * (1 - i / 12) for i in range(12)], bark, n=4, cap=False)
                    for leaf_i in range(1, 12):
                        s = 1 if (leaf_i + ll) % 2 else -1
                        t = drops[leaf_i]
                        direction = V(
                            (s * vec.x - 0.31 * vec.y, s * vec.y + 0.31 * vec.x, -rng.uniform(0.62, 1.7))
                        )
                        size = rng.uniform(0.091, 0.184)
                        blade(
                            sprays,
                            t,
                            direction * size,
                            size * rng.uniform(0.082, 0.143),
                            rng.choice(mats),
                            rng.uniform(-1, 1),
                            lod=0,
                        )
        sprays.build()
        schedule(
            pivoted,
            "rotation_euler",
            [
                (
                    f,
                    (
                        0.0061 * sin(0.047 * f + 0.87 * i),
                        0.0104 * cos(0.044 * f + i),
                        0.0091 * sin(0.04 * f + i * 0.61),
                    ),
                )
                for f in range(1, 182, 12)
            ],
        )
    b.build()
    return root
