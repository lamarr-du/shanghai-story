"""Act III (Shots 13-18): 新衣裳 — Stage 2 implements Shots 15-17 (M50 red threads, tailor needle, Zhangyuan glass)."""
from __future__ import annotations

import math
import random
import bmesh
import bpy
from mathutils import Matrix, Vector

from blender.assets.bike_rider import build_commuter_figure
from blender.assets.props_culture import build_sewing_machine_head
from blender.core.camera import create_aim_and_focus_rig, create_cinema_camera, keyframe_transform
from blender.core.lighting import add_light, setup_act_lighting
from blender.core.matchcut import ray_point_from_ndc, save_anchor, world_to_ndc
from blender.core.materials import (
    mat_brick,
    mat_cotton,
    mat_emissive,
    mat_glass,
    mat_matte,
    mat_painted_metal,
    mat_silk_vermilion,
    mat_water,
    mat_wood,
)
from blender.core.scene import damped_step, ensure_collection, link_obj


def build_shot_13(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 13 (00:48-00:52, 4s / 120f, 50mm): 水上来了一条街 — Wusongkou International Cruise Terminal."""
    setup_act_lighting(scene, act=3, sun_azimuth_deg=110.0, enable_volume=False)
    col = ensure_collection("WusongkouCruise")
    n_frames = scene.frame_end  # 120

    m_white = mat_matte("#EAECEB", roughness=0.35, name="Mat_CruiseWhiteHull")
    m_hull_navy = mat_painted_metal("#1A2D42", roughness=0.38, metallic=0.45, name="Mat_CruiseNavyLower")
    m_porthole = mat_painted_metal("#111D2B", roughness=0.12, metallic=0.5, name="Mat_CruiseCabinGlass")
    m_rail = mat_painted_metal("#2E4050", roughness=0.45, metallic=0.7, name="Mat_PierGuardrail")
    m_concrete = mat_matte("#5D666E", roughness=0.82, name="Mat_CruisePier")

    # 1. Yangtze estuary water & foreground pier walkway with rapid-parallax safety railings
    bm_w = bmesh.new()
    bmesh.ops.create_grid(bm_w, x_segments=32, y_segments=32, size=800.0, matrix=Matrix.Translation((0, 120, 0)))
    _mesh_from_bm("YangtzeEstuary", bm_w, mat_water("#223847", wave_scale=1.6, bump_strength=0.18, roughness=0.05, animate_frames=(1, n_frames)), col)

    bm_pr = bmesh.new()
    bmesh.ops.create_cube(bm_pr, size=1.0, matrix=Matrix.Translation((0, 2.0, 1.4)) @ Matrix.Diagonal((120, 5.0, 2.8, 1)))
    _mesh_from_bm("CruisePier", bm_pr, m_concrete, col, smooth=False)

    bm_rl = bmesh.new()
    for x in range(-45, 55, 3):
        bmesh.ops.create_cube(bm_rl, size=1.0, matrix=Matrix.Translation((x, 4.2, 3.3)) @ Matrix.Diagonal((0.08, 0.08, 1.15, 1)))
    bmesh.ops.create_cube(bm_rl, size=1.0, matrix=Matrix.Translation((5, 4.2, 3.85)) @ Matrix.Diagonal((110, 0.08, 0.08, 1)))
    _mesh_from_bm("PierGuardrail", bm_rl, m_rail, col, smooth=False)

    # 2. Monumental white cruise ship moored across the basin (Y = 58m): tiered balconies, dark cabin rows & curved bow!
    bm_wh = bmesh.new()
    bm_nv = bmesh.new()
    bm_gl = bmesh.new()
    # Lower dark-navy hull + curved sweeping white bow tapering cleanly toward -X!
    bmesh.ops.create_cube(bm_nv, size=1.0, matrix=Matrix.Translation((22, 58, 3.5)) @ Matrix.Diagonal((108, 22, 7.0, 1)))
    # Tapered prow wedge
    bmesh.ops.create_cone(
        bm_nv, cap_ends=True, segments=4, radius1=16.0, radius2=2.0, depth=26.0,
        matrix=Matrix.Translation((-42, 58, 3.8)) @ Matrix.Rotation(math.radians(-90), 4, "Y") @ Matrix.Rotation(math.radians(45), 4, "Z"),
    )
    # 7 gleaming white terraced cabin decks stepping back toward the right (Match Cut -> Shot 14 Green Hill!)
    for dk in range(7):
        dz = 7.5 + dk * 3.1
        dlen = 104.0 - dk * 6.5
        dx = 22.0 + dk * 3.8
        bmesh.ops.create_cube(bm_wh, size=1.0, matrix=Matrix.Translation((dx, 58, dz)) @ Matrix.Diagonal((dlen, 21.0 - dk * 0.4, 2.7, 1)))
        # Continuous band of recessed dark cabin balcony openings
        for ix in range(int(dlen // 4.2)):
            wx = dx - dlen * 0.5 + 2.5 + ix * 4.2
            bmesh.ops.create_cube(bm_gl, size=1.0, matrix=Matrix.Translation((wx, 47.4 + dk * 0.2, dz + 0.1)) @ Matrix.Diagonal((3.1, 0.35, 1.55, 1)))
    # Iconic cruise funnel atop upper deck
    bmesh.ops.create_cone(bm_nv, cap_ends=True, segments=16, radius1=4.8, radius2=3.6, depth=9.0, matrix=Matrix.Translation((42, 58, 32.5)))
    _mesh_from_bm("Cruise_NavyHull", bm_nv, m_hull_navy, col, smooth=False)
    _mesh_from_bm("Cruise_WhiteDecks", bm_wh, m_white, col, smooth=False)
    _mesh_from_bm("Cruise_Windows", bm_gl, m_porthole, col, smooth=False)

    # Mooring hawsers & tiny strolling pier figures for vast scale contrast
    bm_rp = bmesh.new()
    for sx in (-38, -28):
        _add_tube(bm_rp, Vector((sx, 4.2, 2.9)), Vector((sx - 6, 48.0, 6.0)), 0.12, segs=6)
    _mesh_from_bm("Cruise_MooringLines", bm_rp, mat_matte("#2E3538", roughness=0.8, name="Mat_Hawser"), col)

    # 3. 50mm lateral tracking camera moving LEFT across pier railings: starts filled with white cabin rows,
    #    then unveils the dramatic curved white bow, mooring lines & tiered stern decks pressed to right!
    cam, focus = create_cinema_camera(
        name="Cam_Shot13",
        lens_mm=50.0,
        location=(22.0, 1.0, 4.4),
        target=(20.0, 58.0, 17.5),
        fstop=5.6,
        use_dof=False,
        clip_start=0.2,
        clip_end=1500.0,
    )
    keyframe_transform(cam, 1, location=(24.0, 1.0, 4.4), interpolation="LINEAR")
    keyframe_transform(cam, n_frames, location=(-28.0, 0.5, 4.6), interpolation="LINEAR")
    keyframe_transform(focus, 1, location=(22.0, 58.0, 17.5), interpolation="LINEAR")
    keyframe_transform(focus, n_frames, location=(-14.0, 58.0, 15.0), interpolation="LINEAR")
    return cam


def build_shot_14(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 14 (00:52-00:56, 4s / 120f, 32mm): 仓库长出一座小山 — Yangpu Riverside Green Hill (绿之丘)."""
    setup_act_lighting(scene, act=3, sun_azimuth_deg=85.0, enable_volume=False)
    col = ensure_collection("GreenHill")
    n_frames = scene.frame_end  # 120

    m_conc = mat_matte("#7C8488", roughness=0.82, name="Mat_GreenHillConcrete")
    m_col_dark = mat_matte("#545D63", roughness=0.85, name="Mat_GreenHillPillar")
    m_rail = mat_painted_metal("#24313C", roughness=0.4, metallic=0.7, name="Mat_GreenHillRail")
    m_tree = mat_matte("#486948", roughness=0.78, name="Mat_GreenHillTrees")

    # Distant Huangpu river glimpse on left horizon
    bm_rv = bmesh.new()
    bmesh.ops.create_grid(bm_rv, x_segments=12, y_segments=12, size=500.0, matrix=Matrix.Translation((-160, 160, -1.5)))
    _mesh_from_bm("YangpuRiver", bm_rv, mat_water("#243A4A", wave_scale=1.6, bump_strength=0.16, animate_frames=(1, n_frames)), col)

    # 1. Iconic terraced cantilevered concrete warehouse ("Green Hill" / 绿之丘): 4 stepped planted decks!
    bm_c = bmesh.new()
    bm_p = bmesh.new()
    bm_r = bmesh.new()
    bm_t = bmesh.new()
    rng = random.Random(1414)
    for lvl in range(4):
        z = lvl * 3.6
        w = 30.0 - lvl * 5.2
        cx = 2.0 + lvl * 2.6  # Steps up toward the right continuing Shot 13's cruise deck silhouette!
        bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation((cx, 12.0, z + 0.35)) @ Matrix.Diagonal((w, 12.0, 0.7, 1)))
        # Open raw industrial grid columns supporting each terrace
        for px in range(int(cx - w * 0.45), int(cx + w * 0.46), 5):
            bmesh.ops.create_cube(bm_p, size=1.0, matrix=Matrix.Translation((px, 6.8, z + 1.8)) @ Matrix.Diagonal((0.55, 0.55, 3.6, 1)))
        # Glass/steel terrace balcony handrail
        bmesh.ops.create_cube(bm_r, size=1.0, matrix=Matrix.Translation((cx, 6.1, z + 1.45)) @ Matrix.Diagonal((w, 0.08, 0.9, 1)))
        # Lush rooftop tree crowns growing right out of the concrete warehouse setbacks!
        for tx in range(int(cx - w * 0.4), int(cx + w * 0.4), 4):
            bmesh.ops.create_icosphere(
                bm_t, subdivisions=2, radius=rng.uniform(1.5, 2.3),
                matrix=Matrix.Translation((tx, 9.5 + rng.uniform(-1.5, 2.0), z + 2.4)) @ Matrix.Diagonal((1.15, 1.0, 0.85, 1)),
            )
    _mesh_from_bm("GreenHill_Slabs", bm_c, m_conc, col, smooth=False)
    _mesh_from_bm("GreenHill_Columns", bm_p, m_col_dark, col, smooth=False)
    _mesh_from_bm("GreenHill_Rails", bm_r, m_rail, col, smooth=False)
    _mesh_from_bm("GreenHill_Trees", bm_t, m_tree, col)

    # 2. Jogger emerging from behind concrete column & running right across ground terrace
    runner = build_commuter_figure("YangpuRunner", jacket_hex="#B45143", pants_hex="#1E2833", height=1.74, location=(-5.0, 8.2, 0.7), rotation_z_deg=-90.0)
    for f in range(1, n_frames + 1, 3):
        t = (f - 1) / 30.0
        rx = -5.5 + t * 4.4
        rbob = 0.055 * abs(math.sin(t * 9.5))
        keyframe_transform(runner["root"], f, location=(rx, 8.2, 0.7 + rbob), rotation_euler=(0, 0, math.radians(-90)), interpolation="LINEAR")
        strd = math.radians(32.0 * math.sin(t * 9.5))
        keyframe_transform(runner["leg_l"], f, rotation_euler=(strd, 0, 0), interpolation="LINEAR")
        keyframe_transform(runner["leg_r"], f, rotation_euler=(-strd, 0, 0), interpolation="LINEAR")

    # 3. Reader leaning calmly by the 2nd-floor balcony railing overlooking the river
    reader = build_commuter_figure("YangpuReader", jacket_hex="#334B5E", pants_hex="#1A242E", hair_bun=True, height=1.65, location=(4.2, 6.9, 4.3), rotation_z_deg=165.0)
    keyframe_transform(reader["head"], 1, rotation_euler=(math.radians(18.0), 0.0, 0.0))

    # 4. 32mm oblique ascending camera framing the FULL terraced Green Hill silhouette, runner & river!
    cam, focus = create_cinema_camera(
        name="Cam_Shot14",
        lens_mm=32.0,
        location=(-14.0, -18.0, 4.2),
        target=(2.0, 10.0, 6.2),
        fstop=5.6,
        use_dof=False,
        clip_start=0.1,
        clip_end=800.0,
    )
    keyframe_transform(cam, 1, location=(-14.0, -18.0, 4.2))
    keyframe_transform(cam, 78, location=(-6.5, -15.5, 7.6))
    keyframe_transform(cam, n_frames, location=(-4.5, -14.8, 8.0))
    keyframe_transform(focus, 1, location=(1.5, 10.0, 5.8))
    keyframe_transform(focus, n_frames, location=(4.0, 10.0, 7.2))
    return cam


def build_shot_18(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 18 (01:08-01:12, 4s / 120f, 75mm): 给江风留一个音 — Peace Hotel jazz trumpet valves & tapping shoes."""
    setup_act_lighting(scene, act=3, enable_volume=False)
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.03
    col = ensure_collection("JazzLounge")
    n_frames = scene.frame_end  # 120

    m_brass = mat_painted_metal("#E4B65E", roughness=0.12, metallic=1.0, name="Mat_TrumpetBrass")
    m_mahogany = mat_wood("#3B2118", roughness=0.42, name="Mat_LoungeMahogany")
    m_bass_wood = mat_wood("#6E3B23", roughness=0.32, name="Mat_DoubleBassWood")
    m_shoe = mat_matte("#1A181C", roughness=0.35, name="Mat_JazzShoe")
    m_lamp = mat_emissive("#FFCA78", strength=8.0, name="Mat_JazzSconce")

    # Warm intimate Art Deco jazz lounge lighting (golden spotlight on brass trumpet + warm lounge floor & bass glow!)
    add_light("JazzTrumpetKey", "SPOT", location=(-0.35, -0.75, 2.3), rotation_deg=(40, -16, 0), energy=220.0, color_hex="#FFD48A", size=0.22, spot_size_deg=48.0)
    add_light("JazzWarmFill", "AREA", location=(0.8, 0.8, 2.3), rotation_deg=(-25, 15, 0), energy=260.0, color_hex="#F0AA5E", size=2.2)
    add_light("JazzFloorWarm", "POINT", location=(0.1, 1.8, 1.1), energy=95.0, color_hex="#FFC475", size=0.45)

    # Dark mahogany wall paneling & warm floor
    bm_rm = bmesh.new()
    bmesh.ops.create_cube(bm_rm, size=1.0, matrix=Matrix.Translation((0, 3.8, 1.6)) @ Matrix.Diagonal((8.0, 0.2, 3.6, 1)))
    bmesh.ops.create_cube(bm_rm, size=1.0, matrix=Matrix.Translation((-2.2, 1.5, 1.6)) @ Matrix.Diagonal((0.2, 5.5, 3.6, 1)))
    bmesh.ops.create_cube(bm_rm, size=1.0, matrix=Matrix.Translation((0, 1.5, 0.0)) @ Matrix.Diagonal((8.0, 6.0, 0.1, 1)))
    _mesh_from_bm("Lounge_Panelling", bm_rm, m_mahogany, col, smooth=False)

    bm_sc = bmesh.new()
    bmesh.ops.create_icosphere(bm_sc, subdivisions=2, radius=0.14, matrix=Matrix.Translation((-1.6, 3.5, 2.1)))
    bmesh.ops.create_icosphere(bm_sc, subdivisions=2, radius=0.14, matrix=Matrix.Translation((1.8, 3.5, 2.1)))
    _mesh_from_bm("Lounge_Sconces", bm_sc, m_lamp, col)

    # 1. Hero gleaming brass jazz trumpet (horizontally angled across foreground at Z = 1.42m) with 3 animating valves!
    tr_root = bpy.data.objects.new("Trumpet_Root", None)
    link_obj(tr_root, col)
    tr_root.location = Vector((-0.08, 0.35, 1.42))
    tr_root.rotation_euler = (math.radians(-4.0), math.radians(6.0), math.radians(-18.0))

    bm_tr = bmesh.new()
    # Leadpipe, lower loop, and iconic flared golden bell!
    _add_tube(bm_tr, Vector((-0.26, 0, 0.02)), Vector((0.18, 0, 0.02)), 0.008, segs=16)
    _add_tube(bm_tr, Vector((-0.14, 0, -0.025)), Vector((0.16, 0, -0.025)), 0.008, segs=16)
    # Flared trumpet bell cone (r = 0.011 -> 0.064)
    bmesh.ops.create_cone(
        bm_tr, cap_ends=False, segments=32, radius1=0.011, radius2=0.064, depth=0.17,
        matrix=Matrix.Translation((0.25, 0.0, 0.02)) @ Matrix.Rotation(math.radians(90), 4, "Y"),
    )
    # 3 vertical valve casings
    for vx in (-0.04, 0.0, 0.04):
        _add_tube(bm_tr, Vector((vx, 0, -0.045)), Vector((vx, 0, 0.055)), 0.011, segs=14)
    _mesh_from_bm("Trumpet_Body", bm_tr, m_brass, col, parent=tr_root)

    # 3 individual piston buttons animating in sync with the 4-note Shanghai motif (D - D - F# - A)!
    valves = []
    for idx, vx in enumerate((-0.04, 0.0, 0.04)):
        vp = bpy.data.objects.new(f"Valve_{idx}", None)
        link_obj(vp, col)
        vp.parent = tr_root
        vp.location = Vector((vx, 0.0, 0.065))
        bm_v = bmesh.new()
        _add_tube(bm_v, Vector((0, 0, -0.01)), Vector((0, 0, 0.018)), 0.004, segs=10)
        bmesh.ops.create_cone(bm_v, cap_ends=True, segments=16, radius1=0.009, radius2=0.009, depth=0.005, matrix=Matrix.Translation((0, 0, 0.019)))
        _mesh_from_bm(f"ValveCap_{idx}", bm_v, m_brass, col, parent=vp)
        valves.append(vp)

    # Fingerings on D-D-F#-A motif beats (120 BPM = 15 frames/beat)
    fingering = [(1, (1, 0, 1)), (16, (1, 0, 1)), (31, (0, 1, 0)), (46, (1, 1, 0)), (75, (0, 0, 0)), (120, (0, 0, 0))]
    for f, states in fingering:
        for vp, st in zip(valves, states):
            z_off = 0.053 if st else 0.068
            keyframe_transform(vp, f, location=(vp.location.x, 0.0, z_off))

    # 2. Swaying upright double bass in warm midground bokeh
    bass = bpy.data.objects.new("DoubleBass_Root", None)
    link_obj(bass, col)
    bass.location = Vector((0.75, 2.35, 0.0))
    bm_bs = bmesh.new()
    bmesh.ops.create_icosphere(bm_bs, subdivisions=2, radius=0.28, matrix=Matrix.Translation((0, 0, 0.72)) @ Matrix.Diagonal((1.05, 0.55, 1.35, 1)))
    bmesh.ops.create_icosphere(bm_bs, subdivisions=2, radius=0.22, matrix=Matrix.Translation((0, 0, 1.15)) @ Matrix.Diagonal((0.95, 0.50, 1.05, 1)))
    _add_tube(bm_bs, Vector((0, 0, 1.25)), Vector((0, 0, 1.95)), 0.032, segs=10)
    _mesh_from_bm("DoubleBass_Mesh", bm_bs, m_bass_wood, col, parent=bass)
    for f in range(1, n_frames + 1, 10):
        t = (f - 1) / 30.0
        keyframe_transform(bass, f, rotation_euler=(0.0, math.radians(5.5 * math.sin(t * 2.4)), math.radians(-18.0)))

    # 3. Two listeners' shoes tapping in background (second tap lags half a beat per script!)
    shoes = []
    for idx, sx in enumerate((-0.42, -0.05)):
        sp = bpy.data.objects.new(f"ListenerShoe_{idx}", None)
        link_obj(sp, col)
        sp.location = Vector((sx, 2.55, 0.08))
        bm_sh = bmesh.new()
        bmesh.ops.create_icosphere(bm_sh, subdivisions=2, radius=0.065, matrix=Matrix.Translation((0, -0.09, 0.0)) @ Matrix.Diagonal((0.75, 2.1, 0.55, 1)))
        _mesh_from_bm(f"ShoeMesh_{idx}", bm_sh, m_shoe, col, parent=sp)
        shoes.append(sp)
    for f in range(1, n_frames + 1, 2):
        t = (f - 1) / 30.0
        tap1 = max(0.0, math.sin(t * math.pi * 2.0)) ** 3 * 16.0
        tap2 = max(0.0, math.sin((t - 0.14) * math.pi * 2.0)) ** 3 * 15.0  # Slight charming half-beat lag!
        keyframe_transform(shoes[0], f, rotation_euler=(math.radians(tap1), 0.0, 0.0))
        keyframe_transform(shoes[1], f, rotation_euler=(math.radians(tap2), 0.0, 0.0))

    # 4. 75mm camera sliding past glowing golden trumpet bell, keeping brass silhouette while racking to bass & shoes!
    cam, aim, dof = create_aim_and_focus_rig(
        name="Cam_Shot18",
        lens_mm=75.0,
        location=(-0.38, -0.45, 1.48),
        aim_target=(0.05, 1.5, 1.32),
        focus_point=(-0.05, 0.35, 1.42),
        fstop=2.0,
        clip_start=0.02,
        clip_end=50.0,
    )
    keyframe_transform(cam, 1, location=(-0.34, -0.52, 1.46))
    keyframe_transform(cam, n_frames, location=(0.08, -0.45, 1.38))
    keyframe_transform(aim, 1, location=(0.02, 0.45, 1.42))
    keyframe_transform(aim, n_frames, location=(0.25, 2.35, 0.92))
    keyframe_transform(dof, 1, location=(-0.05, 0.35, 1.42))
    keyframe_transform(dof, 48, location=(0.15, 0.38, 1.42))
    keyframe_transform(dof, 95, location=(0.35, 2.35, 0.85))
    keyframe_transform(dof, n_frames, location=(0.35, 2.35, 0.85))
    return cam


def _mesh_from_bm(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material | None,
    col: bpy.types.Collection,
    parent: bpy.types.Object | None = None,
    smooth: bool = True,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    if mat is not None:
        obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def _add_tube(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, r: float, segs: int = 8) -> None:
    vec = p1 - p0
    if vec.length < 1e-6:
        return
    z_axis = vec.normalized()
    up = Vector((0, 0, 1)) if abs(z_axis.z) < 0.95 else Vector((1, 0, 0))
    x_axis = up.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    ring0, ring1 = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        d = x_axis * math.cos(a) + y_axis * math.sin(a)
        ring0.append(bm.verts.new(p0 + d * r))
        ring1.append(bm.verts.new(p1 + d * r))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))


def build_shot_15(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 15 (00:56-01:00, 4s / 120f, 40mm): M50 old textile mill — anamorphic 3D red threads.

    Mathematical parallax design (per spec):
    - First place the pause-point camera (`frame = 90`).
    - Sample 26 points along a clean mandarin-collar U-arc in screen NDC `(u_i, v_i)`.
    - Push each collar segment out along its exact camera ray to a randomized depth `z_i in [2.3m, 6.6m]`
      using `ray_point_from_ndc(scene, cam, u_i, v_i, z_i)`.
    - Hang fine raw cotton threads vertically/diagonally from industrial ceiling trusses to the floor
      through every point, dyeing ONLY the short segments spanning each ray-projected node in vermilion
      (`#B45143`).
    - As the camera and gallery visitor track right along the dark indigo mill wall, scattered red knots
      miraculously snap into a crisp glowing mandarin collar curve right at frame 88–106!
    """
    setup_act_lighting(scene, act=3, sun_azimuth_deg=50.0, enable_volume=False)
    col = ensure_collection("M50Gallery")
    n_frames = scene.frame_end  # 120

    # 1. Historic M50 brick textile mill interior (restrained desaturated indigo-slate!)
    m_wall = mat_brick("#30414E", "#243440", "#17232C", scale=3.2, name="Mat_M50Brick")
    m_floor = mat_matte("#1C2730", roughness=0.52, name="Mat_M50Concrete")
    m_beam = mat_painted_metal("#18222B", roughness=0.55, metallic=0.65, name="Mat_M50Truss")
    m_white_thread = mat_cotton("#B8C0C6", name="Mat_M50CottonThread", sheen=0.45)
    m_red_thread = mat_silk_vermilion("#C4483A", name="Mat_M50VermilionThread")
    m_win_glow = mat_emissive("#E3ECF2", strength=6.5, name="Mat_M50Clerestory")

    bm_room = bmesh.new()
    # Floor, back wall, side wall, ceiling beams
    bmesh.ops.create_cube(bm_room, size=1.0, matrix=Matrix.Translation((0, 4.5, -0.05)) @ Matrix.Diagonal((16, 12, 0.1, 1)))
    _mesh_from_bm("M50_Floor", bm_room, m_floor, col, smooth=False)

    bm_w = bmesh.new()
    bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((0, 9.5, 3.2)) @ Matrix.Diagonal((18, 0.4, 6.8, 1)))
    bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((-6.5, 4.5, 3.2)) @ Matrix.Diagonal((0.4, 12, 6.8, 1)))
    bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((6.5, 4.5, 3.2)) @ Matrix.Diagonal((0.4, 12, 6.8, 1)))
    bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((0, 4.5, 6.4)) @ Matrix.Diagonal((18, 12, 0.3, 1)))
    _mesh_from_bm("M50_Walls", bm_w, m_wall, col, smooth=False)

    bm_tr = bmesh.new()
    for y_beam in (1.5, 3.5, 5.5, 7.5):
        bmesh.ops.create_cube(bm_tr, size=1.0, matrix=Matrix.Translation((0, y_beam, 5.95)) @ Matrix.Diagonal((14, 0.22, 0.32, 1)))
    _mesh_from_bm("M50_Beams", bm_tr, m_beam, col, smooth=False)

    # High industrial sawtooth clerestory window casting a crisp shaft of soft cool daylight
    bm_cl = bmesh.new()
    bmesh.ops.create_cube(bm_cl, size=1.0, matrix=Matrix.Translation((-6.25, 4.5, 4.7)) @ Matrix.Diagonal((0.12, 5.2, 1.8, 1)))
    _mesh_from_bm("M50_ClerestoryWin", bm_cl, m_win_glow, col, smooth=False)

    # Focused gallery daylight from high clerestory + warm accent rim on vermilion threads
    add_light(
        "M50_WindowShaft", "SPOT",
        location=(-5.4, 3.8, 5.2), rotation_deg=(48.0, 0.0, -72.0),
        energy=1400.0, color_hex="#EBF2F7", size=0.8, spot_size_deg=48.0,
    )
    add_light(
        "M50_AmbientFill", "AREA",
        location=(0.0, 2.5, 5.5), rotation_deg=(0.0, 0.0, 0.0),
        energy=90.0, color_hex="#47637A", size=6.0,
    )

    # 2. Set up 40mm camera at the EXACT pause convergence viewpoint first!
    pause_cam_loc = Vector((0.35, -0.45, 1.55))
    pause_aim = Vector((0.15, 4.4, 1.62))
    cam, focus = create_cinema_camera(
        name="Cam_Shot15",
        lens_mm=40.0,
        location=pause_cam_loc,
        target=pause_aim,
        fstop=4.0,
        use_dof=True,
        clip_start=0.05,
        clip_end=100.0,
    )
    bpy.context.view_layer.update()

    # 3. Generate hundreds of vertical/diagonal cotton warp threads + ray-projected VERMILION collar arc!
    rng = random.Random(1515)
    bm_white = bmesh.new()
    bm_red = bmesh.new()

    # Background & surrounding natural cotton warp threads (~180 strands hanging ceiling-to-floor)
    for _ in range(185):
        tx = rng.uniform(-3.6, 3.6)
        ty = rng.uniform(1.8, 7.2)
        slant = rng.uniform(-0.35, 0.35) if rng.random() < 0.25 else 0.0
        _add_tube(bm_white, Vector((tx, ty, 5.95)), Vector((tx + slant, ty, 0.0)), 0.0042, segs=6)

    # Anamorphic vermilion collar arc: 28 ray-projected segments at randomized depths z_i in [2.3m, 6.4m]!
    # Collar U-curve in screen space: sweeps gracefully from (0.28, 0.64) down to (0.52, 0.43) up to (0.76, 0.66)
    n_arc = 28
    arc_ndc: list[tuple[float, float]] = []
    for i in range(n_arc + 1):
        s = i / n_arc
        u = 0.27 + 0.49 * s
        # Asymmetric mandarin-collar sweep exiting upward-right (matching Shot 16 & 17 direction!)
        v = 0.44 + 0.24 * ((2.0 * s - 0.92) ** 2) + 0.035 * s
        arc_ndc.append((u, v))

    # Build individual vertical hanging cotton threads whose vermilion-dyed segment spans each arc piece
    tremble_anchor_pts = None
    for i in range(n_arc):
        u0, v0 = arc_ndc[i]
        u1, v1 = arc_ndc[i + 1]
        z_depth = rng.uniform(2.3, 6.2)
        p0 = ray_point_from_ndc(scene, cam, u0, v0, z_depth)
        p1 = ray_point_from_ndc(scene, cam, u1, v1, z_depth)
        pm = (p0 + p1) * 0.5
        # Scale thickness proportionally to depth so apparent screen stroke stays uniform at pause point!
        r_red = 0.0042 * (z_depth / 3.2)

        if i == n_arc - 1:
            # Rightmost red thread made separate object so it trembles subtly at frames 92..120!
            tremble_anchor_pts = (p0, p1, pm, r_red)
        else:
            # Supporting vertical pale cotton warp above & below the vermilion segment
            _add_tube(bm_white, Vector((pm.x, pm.y, 5.95)), pm + Vector((0, 0, 0.05)), 0.0038, segs=6)
            _add_tube(bm_white, pm - Vector((0, 0, 0.05)), Vector((pm.x, pm.y, 0.0)), 0.0038, segs=6)
            # Bold vermilion dyed thread segment + small knotted bead
            _add_tube(bm_red, p0, p1, r_red, segs=8)
            bmesh.ops.create_icosphere(bm_red, subdivisions=1, radius=r_red * 1.45, matrix=Matrix.Translation(pm))

    _mesh_from_bm("M50_CottonThreads", bm_white, m_white_thread, col, smooth=True)
    _mesh_from_bm("M50_VermilionCollarArc", bm_red, m_red_thread, col, smooth=True)

    # Rightmost trembling red thread
    if tremble_anchor_pts is not None:
        p0, p1, pm, r_red = tremble_anchor_pts
        bm_trm = bmesh.new()
        _add_tube(bm_trm, Vector((0, 0, 5.95 - pm.z)), Vector((0, 0, -pm.z)), 0.004, segs=6)
        _add_tube(bm_trm, p0 - pm, p1 - pm, r_red * 1.15, segs=8)
        trm_obj = _mesh_from_bm("M50_TrembleRedThread", bm_trm, m_red_thread, col, smooth=True)
        trm_obj.location = pm
        for f in range(88, n_frames + 1, 2):
            dt = (f - 88) / 30.0
            vib = 0.014 * math.sin(dt * 34.0) * math.exp(-dt * 2.2)
            keyframe_transform(trm_obj, f, location=pm + Vector((vib, 0.0, 0.0)), interpolation="LINEAR")

    # Save Match Cut red-line angle anchor for Shot 16
    u_a, v_a = arc_ndc[-4]
    u_b, v_b = arc_ndc[-1]
    save_anchor("shot15_redline", {"u0": u_a, "v0": v_a, "u1": u_b, "v1": v_b})

    # 4. Gallery visitor silhouette walking past left foreground shoulder
    visitor = build_commuter_figure(
        name="M50_Visitor",
        jacket_hex="#23313D",
        pants_hex="#151D26",
        hair_bun=True,
        height=1.67,
        location=(-1.45, 1.35, 0.0),
        rotation_z_deg=-25.0,
    )
    keyframe_transform(visitor["root"], 1, location=(-1.65, 1.25, 0.0), rotation_euler=(0, 0, math.radians(-22)))
    keyframe_transform(visitor["root"], 85, location=(-0.55, 1.35, 0.0), rotation_euler=(0, 0, math.radians(-12)))
    keyframe_transform(visitor["root"], 120, location=(-0.50, 1.36, 0.0), rotation_euler=(0, 0, math.radians(-10)))

    # 5. Animate camera lateral pan into the exact anamorphic convergence point, pausing for 0.7s!
    start_cam_loc = pause_cam_loc + Vector((-1.35, -0.35, -0.06))
    end_cam_loc = pause_cam_loc + Vector((0.06, 0.18, 0.01))
    keyframe_transform(cam, 1, location=start_cam_loc)
    keyframe_transform(cam, 82, location=pause_cam_loc)
    keyframe_transform(cam, 104, location=pause_cam_loc)
    keyframe_transform(cam, n_frames, location=end_cam_loc)

    keyframe_transform(focus, 1, location=pause_aim + Vector((-0.35, 0.0, 0.0)))
    keyframe_transform(focus, 82, location=pause_aim)
    keyframe_transform(focus, n_frames, location=pause_aim + Vector((0.05, 0.0, 0.0)))
    return cam


def build_shot_16(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 16 (01:00-01:03, 3s / 90f, 100mm macro, Cycles Hero): 海派裁缝铺 — Needle pivot & vermilion piping.

    - 100mm macro oblique view locked steadily on the needle tip at world origin (0, 0, 0).
    - Dark indigo wool-cotton fabric with curved luminous vermilion silk piping (`#B45143`, Anisotropic).
    - Choreography (exact tailor physics):
      0.0-0.65s (f 1..20): rapid stitching straight along piping -> needle stops DOWN inside cloth
      0.65-1.10s (f 20..33): steel presser foot LIFTS cleanly (+9mm)
      1.10-1.95s (f 33..59): fabric PIVOTS smoothly around the embedded needle tip (-34 deg Z)!
      1.95-2.20s (f 59..66): presser foot DROPS firmly back onto fabric
      2.20-3.00s (f 66..90): final rapid stitches round the collar curve & lock!
    """
    setup_act_lighting(scene, act=3, enable_volume=False)
    # Intimate indoor atelier lighting: dim exterior sky so dark indigo wool & vermilion silk glow richly!
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.05
    col = ensure_collection("TailorShop")
    n_frames = scene.frame_end  # 90

    # Moody warm atelier work-lamp + cool slate ambient fill (physically calibrated for macro distance!)
    add_light(
        "TailorTaskLamp", "SPOT",
        location=(-0.14, -0.18, 0.28), rotation_deg=(38.0, -24.0, 0.0),
        energy=3.2, color_hex="#FFE2B8", size=0.06, spot_size_deg=42.0,
    )
    add_light(
        "TailorRimCool", "AREA",
        location=(0.22, 0.14, 0.18), rotation_deg=(-45.0, 42.0, 0.0),
        energy=1.0, color_hex="#7BA0BD", size=0.25,
    )

    # 1. Sewing machine head (needle right at origin X=0, Y=0)
    mach = build_sewing_machine_head(col=col)
    foot_pivot = mach["foot_pivot"]
    needle_pivot = mach["needle_pivot"]

    # Tailor wooden workbench surrounding the throat plate
    bm_tb = bmesh.new()
    bmesh.ops.create_cube(bm_tb, size=1.0, matrix=Matrix.Translation((0, 0, -0.022)) @ Matrix.Diagonal((1.4, 1.0, 0.02, 1)))
    _mesh_from_bm("TailorTable", bm_tb, mat_wood("#35271F", roughness=0.58, name="Mat_TailorTable"), col, smooth=False)

    # 2. Fabric + curved vermilion silk piping parented to `Fabric_Pivot` right at the needle (0, 0, 0)!
    fab_pivot = bpy.data.objects.new("Fabric_Pivot", None)
    link_obj(fab_pivot, col)
    fab_pivot.location = Vector((0.0, 0.0, 0.001))

    m_indigo = mat_cotton("#22364A", name="Mat_TailorIndigoCloth", sheen=0.72)
    m_piping = mat_silk_vermilion("#C24A3C", name="Mat_TailorVermilionPiping")
    m_stitch = mat_silk_vermilion("#E36D5C", name="Mat_TailorSilkStitch")

    # Fabric sheet extending cleanly around needle with curved collar edge
    bm_cl = bmesh.new()
    bmesh.ops.create_grid(
        bm_cl, x_segments=24, y_segments=24, size=0.14,
        matrix=Matrix.Translation((-0.055, -0.02, 0.0015)),
    )
    # Give cloth subtle physical thickness & gentle drape ripple
    for v in bm_cl.verts:
        v.co.z += 0.0006 * math.sin(v.co.x * 55.0) * math.cos(v.co.y * 45.0)
    bmesh.ops.solidify(bm_cl, geom=bm_cl.faces[:], thickness=0.0022)
    _mesh_from_bm("TailorCloth", bm_cl, m_indigo, col, parent=fab_pivot)

    # Luminous curved vermilion silk piping hugging the collar seam passing right through (0, 0, 0.003)!
    bm_pp = bmesh.new()
    bm_st = bmesh.new()
    pipe_pts = []
    for i in range(44):
        s = (i - 22) / 22.0  # -1..+1 around needle pivot
        # Gently curving collar piping running obliquely bottom-left to top-right
        x = s * 0.085 - 0.018 * (s * s)
        y = s * 0.055 + 0.022 * (s * s)
        pipe_pts.append(Vector((x, y, 0.0032)))
    for p0, p1 in zip(pipe_pts, pipe_pts[1:]):
        _add_tube(bm_pp, p0, p1, 0.0024, segs=12)
    # Fine silk top-stitches along piping
    for i in range(0, len(pipe_pts) - 1, 2):
        p0 = pipe_pts[i] + Vector((0.0, 0.0, 0.0022))
        p1 = pipe_pts[i].lerp(pipe_pts[i + 1], 0.65) + Vector((0.0, 0.0, 0.0022))
        _add_tube(bm_st, p0, p1, 0.00045, segs=6)
    _mesh_from_bm("VermilionPiping", bm_pp, m_piping, col, parent=fab_pivot)
    _mesh_from_bm("VermilionStitches", bm_st, m_stitch, col, parent=fab_pivot)

    # 3. Animate realistic needle plunging, presser foot lift/drop & cloth rotation around embedded needle!
    for f in range(1, n_frames + 1):
        t = (f - 1) / 30.0
        # Needle plunges rapidly during f=1..20 and f=66..86, stays EMBEDDED DOWN during f=20..66 pivot!
        if f <= 20:
            nz = 0.011 * (0.5 - 0.5 * math.cos(f * 1.25))
            feed = (f - 20) * 0.00055
            rot_z = 0.0
            foot_z = 0.0035
        elif f <= 32:
            # Presser foot lifts cleanly while needle holds cloth pinned!
            nz = -0.002
            feed = 0.0
            rot_z = 0.0
            u = damped_step(t, 0.65, 1.05, overshoot=0.02)
            foot_z = 0.0035 + 0.0095 * u
        elif f <= 58:
            # Cloth pivots smoothly around the lowered needle tip (-34 deg)!
            nz = -0.002
            feed = 0.0
            u = damped_step(t, 1.05, 1.92, overshoot=0.025)
            rot_z = math.radians(-34.0 * u)
            foot_z = 0.0130
        elif f <= 66:
            # Presser foot drops firmly onto the realigned piping
            nz = -0.002
            feed = 0.0
            rot_z = math.radians(-34.0)
            u = damped_step(t, 1.92, 2.18, overshoot=0.0)
            foot_z = 0.0130 - 0.0095 * u
        else:
            # Final rapid stitches tracing the curved collar turn & settling cleanly!
            u_end = min(1.0, (f - 66) / 20.0)
            nz = 0.011 * (0.5 - 0.5 * math.cos((f - 66) * 1.45)) if f <= 85 else 0.002
            feed = (f - 66) * 0.00065
            rot_z = math.radians(-34.0)
            foot_z = 0.0035

        keyframe_transform(needle_pivot, f, location=(0.0, 0.0, nz), interpolation="LINEAR")
        keyframe_transform(foot_pivot, f, location=(0.0, 0.0, foot_z), interpolation="LINEAR")
        # Cloth advances along its local seam axis while pivoting strictly around (0, 0, 0)
        dx = -feed * math.cos(rot_z)
        dy = -feed * math.sin(rot_z)
        keyframe_transform(fab_pivot, f, location=(dx, dy, 0.001), rotation_euler=(0.0, 0.0, rot_z), interpolation="LINEAR")

    # 4. Locked-off 100mm macro cinema camera looking obliquely down at needle & vermilion piping
    cam, focus = create_cinema_camera(
        name="Cam_Shot16",
        lens_mm=100.0,
        location=(-0.095, -0.155, 0.115),
        target=(0.0, 0.0, 0.006),
        fstop=2.8,
        use_dof=True,
        clip_start=0.005,
        clip_end=20.0,
    )
    return cam


def build_shot_17(scene: bpy.types.Scene) -> bpy.types.Object:
    """Shot 17 (01:03-01:08, 5s / 150f, 50mm, Cycles Hero): 张园街巷 — Vermilion collar & angled glass reflection.

    - Young protagonist in modern dark-indigo short jacket with glowing vermilion silk mandarin collar
      walks past a classic Zhangyuan shikumen stone-arch storefront with a REAL angled glass window (`IOR 1.52`).
    - Hearing footsteps, she pauses & turns back slightly; her offscreen companion (`Companion3D`) approaches
      along the sidewalk — appearing FIRST inside the physically raytraced glass window reflection before
      entering the real camera frame edge, then both walk away together!
    """
    setup_act_lighting(scene, act=3, sun_azimuth_deg=65.0, enable_volume=False)
    col = ensure_collection("Zhangyuan")
    n_frames = scene.frame_end  # 150

    m_brick = mat_brick("#48545B", "#39444B", "#232B30", scale=4.0, name="Mat_ZhangyuanBrick")
    m_stone = mat_matte("#8E877E", roughness=0.72, name="Mat_ShikumenStoneArch")
    m_pave = mat_matte("#2E3840", roughness=0.68, name="Mat_ZhangyuanPaving")
    m_frame = mat_painted_metal("#1C242C", roughness=0.32, metallic=0.75, name="Mat_ShopWindowFrame")
    # Semi-reflective dark-backed storefront glass so raytraced reflection of shikumen & companion reads crisply!
    m_glass = mat_glass("#CFE0EA", roughness=0.015, name="Mat_ZhangyuanStoreGlass")
    m_warm_int = mat_emissive("#FFD290", strength=3.2, name="Mat_ShopWarmInterior")
    m_collar = mat_silk_vermilion("#C64638", name="Mat_JacketVermilionCollar")

    # 1. Cobblestone lane + angled boutique storefront wall (right/back at Y = +2.4m, angled 14 deg so it reflects
    #    the opposite shikumen lane & approaching offscreen companion cleanly toward the camera!)
    bm_fl = bmesh.new()
    bmesh.ops.create_grid(bm_fl, x_segments=8, y_segments=8, size=18.0, matrix=Matrix.Translation((2.0, 0.0, 0.0)))
    _mesh_from_bm("Zhangyuan_Lane", bm_fl, m_pave, col, smooth=False)

    shop_root = bpy.data.objects.new("Zhangyuan_Storefront", None)
    link_obj(shop_root, col)
    shop_root.location = Vector((1.6, 2.25, 0.0))
    shop_root.rotation_euler = (0.0, 0.0, math.radians(-14.0))

    # Brick piers flanking a large recessed boutique glass display window + warm interior boutique depth
    bm_sp = bmesh.new()
    bmesh.ops.create_cube(bm_sp, size=1.0, matrix=Matrix.Translation((-4.2, 0.0, 2.4)) @ Matrix.Diagonal((2.8, 0.5, 4.8, 1)))
    bmesh.ops.create_cube(bm_sp, size=1.0, matrix=Matrix.Translation((4.4, 0.0, 2.4)) @ Matrix.Diagonal((3.2, 0.5, 4.8, 1)))
    bmesh.ops.create_cube(bm_sp, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 4.0)) @ Matrix.Diagonal((6.2, 0.5, 1.6, 1)))
    bmesh.ops.create_cube(bm_sp, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.25)) @ Matrix.Diagonal((6.2, 0.5, 0.5, 1)))
    _mesh_from_bm("Storefront_Brick", bm_sp, m_brick, col, parent=shop_root, smooth=False)

    # Dark boutique interior backdrop behind glass (crucial for high-contrast mirror reflections in glass!)
    bm_int = bmesh.new()
    bmesh.ops.create_cube(bm_int, size=1.0, matrix=Matrix.Translation((0.0, 1.6, 2.0)) @ Matrix.Diagonal((6.2, 0.2, 3.8, 1)))
    _mesh_from_bm("Storefront_DarkInterior", bm_int, mat_matte("#131C26", roughness=0.85, name="Mat_ShopDarkBack"), col, parent=shop_root, smooth=False)

    bm_lp = bmesh.new()
    bmesh.ops.create_icosphere(bm_lp, subdivisions=2, radius=0.18, matrix=Matrix.Translation((-1.2, 1.1, 2.6)))
    bmesh.ops.create_icosphere(bm_lp, subdivisions=2, radius=0.18, matrix=Matrix.Translation((1.4, 1.1, 2.6)))
    _mesh_from_bm("Storefront_PendantLamps", bm_lp, m_warm_int, col, parent=shop_root)

    # Large angled physical storefront glass pane + slim dark steel mullions
    bm_gl = bmesh.new()
    bmesh.ops.create_cube(bm_gl, size=1.0, matrix=Matrix.Translation((0.0, -0.05, 1.85)) @ Matrix.Diagonal((5.6, 0.025, 2.75, 1)))
    _mesh_from_bm("Storefront_Glass", bm_gl, m_glass, col, parent=shop_root, smooth=False)

    bm_fr = bmesh.new()
    for mx in (-2.8, -0.9, 0.95, 2.8):
        bmesh.ops.create_cube(bm_fr, size=1.0, matrix=Matrix.Translation((mx, -0.08, 1.85)) @ Matrix.Diagonal((0.07, 0.12, 2.8, 1)))
    _mesh_from_bm("Storefront_Mullions", bm_fr, m_frame, col, parent=shop_root, smooth=False)

    # Opposite Shikumen stone lintel gateway (behind camera at Y = -3.8m so it reflects into the angled glass!)
    bm_sk = bmesh.new()
    bmesh.ops.create_cube(bm_sk, size=1.0, matrix=Matrix.Translation((1.0, -4.2, 2.6)) @ Matrix.Diagonal((12.0, 0.6, 5.2, 1)))
    _mesh_from_bm("Opposite_ShikumenWall", bm_sk, m_brick, col, smooth=False)
    bm_ar = bmesh.new()
    bmesh.ops.create_cube(bm_ar, size=1.0, matrix=Matrix.Translation((0.8, -3.82, 2.95)) @ Matrix.Diagonal((2.2, 0.25, 0.45, 1)))
    bmesh.ops.create_cube(bm_ar, size=1.0, matrix=Matrix.Translation((-0.25, -3.82, 1.5)) @ Matrix.Diagonal((0.35, 0.25, 3.0, 1)))
    bmesh.ops.create_cube(bm_ar, size=1.0, matrix=Matrix.Translation((1.85, -3.82, 1.5)) @ Matrix.Diagonal((0.35, 0.25, 3.0, 1)))
    _mesh_from_bm("Opposite_ShikumenArch", bm_ar, m_stone, col, parent=None, smooth=False)

    # 2. Protagonist wearing modern dark-indigo jacket + luminous VERMILION SILK MANDARIN COLLAR
    hero = build_commuter_figure(
        name="Zhangyuan_Hero",
        jacket_hex="#23374B",
        pants_hex="#182230",
        hair_bun=True,
        height=1.66,
        location=(0.0, 0.95, 0.0),
        rotation_z_deg=-85.0,  # Walking along +X
    )
    # Add prominent crisp vermilion silk piping ring hugging the collar!
    bm_vc = bmesh.new()
    for i in range(28):
        a0 = 2.0 * math.pi * i / 28
        a1 = 2.0 * math.pi * ((i + 1) % 28) / 28
        p0 = Vector((0.095 * math.cos(a0), 0.088 * math.sin(a0), 0.535))
        p1 = Vector((0.095 * math.cos(a1), 0.088 * math.sin(a1), 0.535))
        _add_tube(bm_vc, p0, p1, 0.014, segs=8)
    _mesh_from_bm("Hero_VermilionCollar", bm_vc, m_collar, col, parent=hero["torso"])

    # 3. Companion approaching from offscreen-left (-X) — visible FIRST in the angled storefront glass reflection!
    comp = build_commuter_figure(
        name="Zhangyuan_Companion",
        jacket_hex="#C4B69F",
        pants_hex="#283545",
        cap=False,
        height=1.68,
        location=(-2.2, 0.45, 0.0),
        rotation_z_deg=-86.0,
    )

    # Choreograph walking, pause-and-turn, companion entering reflection then frame, walking away together
    for f in range(1, n_frames + 1, 3):
        t = (f - 1) / 30.0
        # Hero walks 0..1.7s, pauses & turns back 1.7..3.3s, walks forward together 3.3..5.0s
        w1 = damped_step(t, 0.0, 1.75, overshoot=0.0)
        w2 = damped_step(t, 3.25, 5.0, overshoot=0.0)
        hx = 0.0 + 1.15 * w1 + 1.45 * w2
        turn = damped_step(t, 1.55, 2.35, overshoot=0.03) - damped_step(t, 3.15, 3.85, overshoot=0.0)
        turn = max(0.0, turn)
        bob = 0.018 * abs(math.sin(t * 6.2)) * (1.0 - 0.85 * turn)
        keyframe_transform(hero["root"], f, location=(hx, 0.95, bob), rotation_euler=(0, 0, math.radians(-85.0 + 58.0 * turn)))
        keyframe_transform(hero["head"], f, rotation_euler=(0, 0, math.radians(32.0 * turn)))
        stride = math.radians(18.0 * math.sin(t * 6.2)) * (1.0 - 0.85 * turn)
        keyframe_transform(hero["leg_l"], f, rotation_euler=(stride, 0, 0))
        keyframe_transform(hero["leg_r"], f, rotation_euler=(-stride, 0, 0))

        # Companion walks continuously from offscreen left (-1.75 -> +2.15), joining hero at t=3.2s!
        cx = -1.75 + 3.90 * (t / 5.0)
        cbob = 0.018 * abs(math.sin(t * 6.6 + 1.0))
        keyframe_transform(comp["root"], f, location=(cx, 0.55, cbob), rotation_euler=(0, 0, math.radians(-86.0)))
        cstr = math.radians(20.0 * math.sin(t * 6.6 + 1.0))
        keyframe_transform(comp["leg_l"], f, rotation_euler=(cstr, 0, 0))
        keyframe_transform(comp["leg_r"], f, rotation_euler=(-cstr, 0, 0))

    # Late afternoon golden sun grazing the vermilion collar once around t=2.2s
    add_light(
        "ZhangyuanSunGraze", "SUN",
        location=(0, 0, 10), rotation_deg=(72.0, 12.0, -35.0),
        energy=3.2, color_hex="#FFD59E", size=1.5,
    )

    # 4. 50mm cinema camera tracking alongside protagonist, pulling back smoothly from collar to two-shot!
    cam, focus = create_cinema_camera(
        name="Cam_Shot17",
        lens_mm=50.0,
        location=(0.15, -1.05, 1.48),
        target=(0.35, 1.15, 1.38),
        fstop=2.8,
        use_dof=True,
        clip_start=0.05,
        clip_end=150.0,
    )
    keyframe_transform(cam, 1, location=(-0.10, -0.85, 1.48))
    keyframe_transform(cam, 55, location=(0.85, -1.65, 1.46))
    keyframe_transform(cam, 105, location=(1.15, -2.05, 1.45))
    keyframe_transform(cam, n_frames, location=(1.65, -2.25, 1.46))

    keyframe_transform(focus, 1, location=(0.10, 1.00, 1.42))
    keyframe_transform(focus, 75, location=(1.15, 1.35, 1.36))
    keyframe_transform(focus, n_frames, location=(2.20, 1.25, 1.35))
    return cam
