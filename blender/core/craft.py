"""Metric mesh builders for the Shanghai set. No operators, external assets or frame handlers.

The small shapes in a Batch share a single mesh with material slots.  Model in metres,
not unit cubes with object scales: the local PBR coordinates will then remain stable
on moving props.  Root objects are reserved for parts which really do move together.
"""

from __future__ import annotations
from math import sin, cos, pi, tau
from mathutils import Matrix, Vector as V, Euler
import bpy
from .scene import ensure_collection, link_obj
from .materials import mat_emissive, hex_to_linear, _new_mat

Z = V((0, 0, 1))
Y = V((0, 1, 0))
X = V((1, 0, 0))


def paint(color, rough=0.64, metal=0):
    if not isinstance(color, str):
        return color
    name = f"Pigment_{color.strip('#')}_{rough:g}_{metal:g}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, _, bs = _new_mat(name)
    bs.inputs["Base Color"].default_value = hex_to_linear(color)
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Roughness"].default_value = rough
    m.diffuse_color = hex_to_linear(color)
    return m


def lit(color, strength=1):
    return mat_emissive(color, strength, name="Lumen_%s_%g" % (color.lstrip("#"), strength))


def pivot(name, parent=None, at=(0, 0, 0), col=None, yaw=0):
    o = link_obj(bpy.data.objects.new(name, None), col or ensure_collection("Set_Dressing"))
    o.parent = parent
    o.location = at
    o.rotation_euler.z = yaw
    o.empty_display_size = 0.045
    return o


def frame(a=0):
    return Matrix.Rotation(a, 3, "Z")


def aim(light, target):
    light.rotation_euler = (V(target) - light.location).to_track_quat("-Z", "Y").to_euler()
    return light


def cubic(a, b, c, d, n=16):
    a, b, c, d = map(V, (a, b, c, d))
    return [
        a * (1 - t) ** 3 + b * (3 * t * (1 - t) ** 2) + c * (3 * (1 - t) * t * t) + d * t**3
        for t in (i / n for i in range(n + 1))
    ]


def arc(center, u, v, a=0, b=tau, n=24):
    p, u, v = map(V, (center, u, v))
    return [p + u * cos(t) + v * sin(t) for t in (a + (b - a) * i / n for i in range(n + 1))]


def mix(a, b, t):
    return a + (b - a) * t


def schedule(obj, field, keys, *, linear=False):
    """Write keys in one pass. Use linear for wheel rotation and other closed-form curves."""
    for f, value in keys:
        setattr(obj, field, value)
        obj.keyframe_insert(data_path=field, frame=f)
    if linear:
        target = obj.id_data
        path = obj.path_from_id(field)
        for fc in target.animation_data.action.fcurves:
            if fc.data_path == path:
                for p in fc.keyframe_points:
                    p.interpolation = "LINEAR"


def locate(obj, *keys):
    schedule(obj, "location", keys)


def rotate(obj, *keys):
    schedule(obj, "rotation_euler", keys)


def _sizes(r):
    return (r, r, r) if isinstance(r, (int, float)) else r


class Batch:
    """Accumulate flat/smooth geometry; optional local axes allow arbitrary façades."""

    def __init__(self, name, parent=None, col=None):
        self.name, self.parent, self.col = name, parent, col
        self.p = []
        self.faces = []
        self.slots = {}
        self.colors = []
        self.smooth = []

    def _add(self, points, faces, color, soft=False):
        base = len(self.p)
        self.p.extend(points)
        slot = self.slots.setdefault(color, len(self.slots))
        for face in faces:
            self.faces.append(tuple(base + i for i in face))
            self.colors.append(slot)
            self.smooth.append(soft)

    def poly(self, pts, m, soft=False):
        self._add(pts, (range(len(pts)),), m, soft)

    def prism(self, ring, delta, m, soft=False):
        delta = V(delta)
        lower = [V(p) for p in ring]
        if (lower[1] - lower[0]).cross(lower[2] - lower[0]).dot(delta) < 0:
            lower.reverse()
        n = len(lower)
        faces = [tuple(reversed(range(n))), tuple(range(n, n * 2))]
        faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
        self._add(lower + [p + delta for p in lower], faces, m, soft)

    def box(self, at, dims, m, rot=None):
        """Oriented box; rot is a yaw in radians, 3x3 matrix or Euler."""
        a, b, c = (s * 0.5 for s in dims)
        x, y, z = at
        corners = [
            (-a, -b, -c),
            (a, -b, -c),
            (a, b, -c),
            (-a, b, -c),
            (-a, -b, c),
            (a, -b, c),
            (a, b, c),
            (-a, b, c),
        ]
        if rot is not None:
            if isinstance(rot, (int, float)):
                rot = frame(rot)
            if isinstance(rot, (tuple, list)):
                rot = Euler(rot).to_matrix()
            ctr = V(at)
            pts = [ctr + rot @ V(p) for p in corners]
        else:
            pts = [(x + i, y + j, z + k) for i, j, k in corners]
        self._add(
            pts, ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)), m
        )

    def beam(self, a, b, width, m, depth=None):
        a, b = V(a), V(b)
        d = b - a
        if d.length < 1e-7:
            return
        self.box(
            (a + b) * 0.5, (width, depth or width, d.length), m, d.to_track_quat("Z", "Y").to_matrix()
        )

    def rings(self, rings, m, soft=True, cap=False, loop=True):
        n = len(rings[0])
        nf = n if loop else n - 1
        faces = []
        for j in range(len(rings) - 1):
            off = n * j
            for i in range(nf):
                a = off + i
                b = off + (i + 1) % n
                faces.append((a, b, b + n, a + n))
        if cap:
            faces += [tuple(reversed(range(n))), tuple(range((len(rings) - 1) * n, len(rings) * n))]
        self._add([p for row in rings for p in row], faces, m, soft)

    def rod(self, a, b, r, m, end=None, n=8, soft=True, cap=True):
        a, b = V(a), V(b)
        d = b - a
        if d.length < 1e-8:
            return
        d.normalize()
        u = (Z if abs(d.z) < 0.95 else X).cross(d).normalized()
        v = d.cross(u)
        circle = [u * cos(tau * i / n) + v * sin(tau * i / n) for i in range(n)]
        end = r if end is None else end
        self.rings([[a + j * r for j in circle], [b + j * end for j in circle]], m, soft, cap)

    def path(self, points, r, m, n=6, soft=True, cap=True):
        """Parallel-transported tubular sweep. A sequence of radii gives tapered ends."""
        points = list(map(V, points))
        if len(points) < 2:
            return
        radii = r if isinstance(r, (tuple, list)) else [r] * len(points)
        u = None
        rows = []
        for i, p in enumerate(points):
            d = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
            if d.length_squared < 0.1:
                continue
            if u is None or abs(u.dot(d)) > 0.99:
                u = (Z if abs(d.z) < 0.95 else X).cross(d).normalized()
            v = d.cross(u).normalized()
            u = v.cross(d)
            rows.append([p + (u * cos(tau * j / n) + v * sin(tau * j / n)) * radii[i] for j in range(n)])
        if len(rows) >= 2:
            self.rings(rows, m, soft, cap)

    def ball(self, at, radius, m, n=12, lat=None, rot=None):
        a, b, c = _sizes(radius)
        if isinstance(rot, (tuple, list)):
            rot = Euler(rot).to_matrix()
        p = V(at)
        lat = lat or max(4, n // 2)
        rows = []
        for k in range(lat + 1):
            el = pi * ((0.002 + 0.996 * k / lat) - 0.5)
            ce = cos(el)
            ring = [
                V((a * ce * cos(tau * i / n), b * ce * sin(tau * i / n), c * sin(el))) for i in range(n)
            ]
            rows.append([p + (rot @ q if rot else q) for q in ring])
        self.rings(rows, m, cap=True)

    def lathe(self, at, profile, m, n=32, rot=None, cap=False):
        p = V(at)
        rows = []
        for r, z in profile:
            ring = [
                V((max(1e-7, r) * cos(tau * i / n), max(1e-7, r) * sin(tau * i / n), z))
                for i in range(n)
            ]
            rows.append([p + (rot @ q if rot else q) for q in ring])
        self.rings(rows, m, cap=cap)

    def build(self, bevel=0, steps=2, *, shadow=True, loc=None):
        if not self.faces:
            return None
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.p, [], self.faces, shade_flat=False)
        for mat in self.slots:
            mesh.materials.append(paint(mat))
        if len(self.slots) > 1:
            mesh.polygons.foreach_set("material_index", self.colors)
        mesh.polygons.foreach_set("use_smooth", self.smooth)
        mesh.update()
        o = link_obj(
            bpy.data.objects.new(self.name, mesh), self.col or ensure_collection("Set_Dressing")
        )
        o.parent = self.parent
        if loc is not None:
            o.location = loc
        if bevel:
            mod = o.modifiers.new("Edge glints", "BEVEL")
            mod.width = bevel
            mod.segments = steps
            mod.limit_method = "ANGLE"
            mod.angle_limit = 0.6
            mod.harden_normals = True
        if not shadow:
            o.visible_shadow = False
        return o


def discard(*names):
    for name in names:
        o = bpy.data.objects.get(name)
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)


def obj(name):
    return bpy.data.objects[name]
