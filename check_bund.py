"""Witness procedural Bund models and preserve the bell crop/return path."""

from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from subprocess import run


def verify(n):
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    from blender.core.scene import init_scene
    from blender.shots import get_shot_builder

    scene = init_scene(n, "scout", "cycles", "cpu")
    get_shot_builder(n)(scene)
    count = scene.frame_end
    root = bpy.data.objects["Bund_Root"]
    house = next(o for o in root.children if o.name.startswith("Bund · ashlar"))
    panes = []
    for x, z in ((0.67, 13.032), (4.08, 17.08), (-4.08, 21.1)):
        ok, p, *_ = house.ray_cast((x, -0.136, z), (0, 1, 0), distance=2.85)
        if not ok or p.y < 0.33:
            raise ValueError(f"Stone shape obstructs window aperture at {x, z}, hit at {p.y:.3f}")
        panes.append(round(p.y, 5))

    # Independent façade witnesses in Bund coordinates. The colonnade
    # camera sees a wall materially deeper than the projecting shafts.
    def forward(x, z):
        ok, p, *_ = house.ray_cast((x, -5.71, z), (0, 1, 0), distance=14)
        if not ok:
            raise ValueError(f"Missing HSBC stone or rear glazing at {x, z}")
        return round(p.y, 5)

    depth_span = {
        "shaft": forward(-63.96, 17.17),
        "recessed_glazing": forward(-67.17, 17.17),
        "wing_casement": forward(-39.835, 19.41),
    }
    assert depth_span["recessed_glazing"] - depth_span["shaft"] > 2.71, depth_span
    assert depth_span["wing_casement"] > 2.09, depth_span
    stock = house.data
    crown = sum(v.co.z > 75 for v in stock.vertices)
    assert crown > 2000
    assert max(v.co.z for v in stock.vertices) > 88.5
    life = next(o for o in root.children if o.name.startswith("Bund · plane groves"))
    assert len(life.data.polygons) > 7000
    assert not any(i.source == "FILE" and i.filepath for i in bpy.data.images)
    d = dict(
        shot=n,
        frames=count,
        crown_vertices=crown,
        shore_faces=len(life.data.polygons),
        reveal_rays_m=panes,
        hsbc_side_portico_reveals_m=depth_span,
    )
    if n in (1, 29, 30):
        name = "FinaleFerry" if n == 30 else "ReflectedFerry"
        boat = bpy.data.objects[name]
        vessel = next(o for o in boat.children if "cambered tour hull" in o.name)
        assert sum(2.3 < v.co.z < 4.3 for v in vessel.data.vertices) > 2000
        assert sum(4.5 < v.co.z < 6.3 for v in vessel.data.vertices) > 1500
        assert sum(o.type == "LIGHT" and "saloon" in o.name for o in boat.children) == 4
        assert sum(o.type == "LIGHT" and "gallery" in o.name for o in boat.children) == 3
        wake = bpy.data.objects[name + "_WaterTrace"]
        river = bpy.data.objects["HuangpuRiver"]
        z = (river.matrix_world @ river.data.vertices[0].co).z
        xy = []
        for f in range(1, count + 1):
            scene.frame_set(f)
            pos = boat.matrix_world.translation
            wp = wake.matrix_world.translation
            assert abs(z - wp.z) < 0.0005
            assert (pos - wp).xy.length < 0.0005
            xy.append([round(el, 6) for el in pos])
        d["cruiser_span_m"] = round((Vector(xy[-1]) - Vector(xy[0])).length, 4)
        d["wake_max_z_error_m"] = round(abs(z - wp.z), 8)
        d["cruiser_positions"] = xy
    if n in (1, 29):
        scratch = next(o for o in scene.objects if "Bell_Scratch" in o.name)
        assert scratch.hide_render == (n == 1)
        assert scene.camera.data.dof.use_dof == (n == 29)
        d["real_convex_bell"] = next(o.name for o in scene.objects if "Bell_Dome" in o.name)
    if n == 30:
        scene.frame_set(47)
        for nm in ("OtherBike_Root", "FinaleHeroBike_Root"):
            p = bpy.data.objects[nm].matrix_world.translation + Vector((0, 0, 1))
            q = world_to_camera_view(scene, scene.camera, p)
            assert 0.04 < q.x < 0.96 and 0.12 < q.y < 0.88, (nm, q)
    return d


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("work/bund.json"))
    parser.add_argument("--shot", type=int, choices=(1, 28, 29, 30))
    args = parser.parse_args()
    if args.shot:
        print(json.dumps(verify(args.shot)))
        return
    out = {}
    for n in (1, 28, 29, 30):
        child = run([sys.executable, __file__, "--shot", str(n)], capture_output=True, text=True)
        if child.returncode:
            raise RuntimeError(f"Shot {n} failed:\n{child.stdout}\n{child.stderr}")
        out[str(n)] = json.loads(child.stdout.splitlines()[-1])
    assert out["1"]["cruiser_positions"] == out["29"]["cruiser_positions"]
    for d in out.values():
        d.pop("cruiser_positions", None)
    args.out.parent.mkdir(exist_ok=True, parents=True)
    args.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print("Bund witness passed: 01 / 28 / 29 / 30")


if __name__ == "__main__":
    main()
