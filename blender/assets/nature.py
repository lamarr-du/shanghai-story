"""Nature & ecological 3D assets: metasequoia forest, articulated egret, Geometry Nodes Dongtan flock, reeds, sycamore trees, rice field."""
from __future__ import annotations

import math
import random
from typing import Sequence
import bmesh
import bpy
from mathutils import Matrix, Vector

from blender.core.materials import (
    hex_to_linear,
    mat_matte,
    mat_wood,
)
from blender.core.scene import ensure_collection, link_obj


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


def _add_tube(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, r0: float, r1: float, segs: int = 12) -> None:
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
        ring0.append(bm.verts.new(p0 + d * r0))
        ring1.append(bm.verts.new(p1 + d * r1))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
    bm.faces.new(list(reversed(ring0)))
    bm.faces.new(ring1)


def mat_feathers_white(name: str = "Mat_EgretFeathers") -> bpy.types.Material:
    """Backlit translucent white egret feathers with soft subsurface glow."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#F6F1E6")
    bsdf.inputs["Roughness"].default_value = 0.62
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.45
        bsdf.inputs["Subsurface Scale"].default_value = 0.04
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.55
    return mat


def mat_flock_bird(name: str = "Mat_DongtanBird") -> bpy.types.Material:
    """Two-tone waterbird shader: dark grey-brown dorsal back, bright warm-white ventral belly.

    Uses Object-space Normal Z (after instance rotation!) so when birds roll/bank in Geometry Nodes,
    their pale undersides catch the low sunlight and flash white across the tidal flat!
    """
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.52
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.35

    # Local Z position on the bird mesh distinguishes upper dorsal back (+Z) from ventral belly (-Z)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Ramp: z < 0 -> luminous warm white wing underside (#FAF4E8); z > 0.01 -> dark brown-grey back (#3A4044)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.46
    ramp.color_ramp.elements[0].color = hex_to_linear("#FAF4E6")
    ramp.color_ramp.elements[1].position = 0.54
    ramp.color_ramp.elements[1].color = hex_to_linear("#3A4146")

    mrange = nt.nodes.new("ShaderNodeMapRange")
    mrange.inputs["From Min"].default_value = -0.04
    mrange.inputs["From Max"].default_value = 0.04
    nt.links.new(sep.outputs["Z"], mrange.inputs["Value"])
    nt.links.new(mrange.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    # Slight ventral sun-bounce lift so banked white bellies gleam like real shorebirds over Dongtan
    em_ramp = nt.nodes.new("ShaderNodeValToRGB")
    em_ramp.color_ramp.elements[0].position = 0.44
    em_ramp.color_ramp.elements[0].color = (0.35, 0.35, 0.35, 1.0)
    em_ramp.color_ramp.elements[1].position = 0.54
    em_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(mrange.outputs["Result"], em_ramp.inputs["Fac"])
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = hex_to_linear("#FFF6E3")
        nt.links.new(em_ramp.outputs["Color"], bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_egret(
    name: str = "Egret",
    location: Sequence[float] = (0.0, 0.0, 0.0),
    rotation_z_deg: float = 0.0,
    col: bpy.types.Collection | None = None,
) -> dict[str, bpy.types.Object]:
    """Build articulated 3D white egret (facing +X, wings along ±Y, Z up).

    Returns dict with 'root', 'body', 'wing_l', 'wing_r', 'wing_l_tip', 'wing_r_tip', 'leg_l', 'leg_r', 'neck'.
    """
    col = col or ensure_collection("Nature")
    root = bpy.data.objects.new(f"{name}_Root", None)
    link_obj(root, col)
    root.location = Vector(location)
    root.rotation_euler = (0.0, 0.0, math.radians(rotation_z_deg))

    m_white = mat_feathers_white()
    m_beak = mat_matte("#D69B3A", roughness=0.35, name="Mat_EgretBeak")
    m_leg = mat_matte("#2B3034", roughness=0.55, name="Mat_EgretLegs")

    # Sleek aerodynamic torso + tail plume
    bm_b = bmesh.new()
    bmesh.ops.create_icosphere(
        bm_b, subdivisions=3, radius=0.14,
        matrix=Matrix.Translation((0.0, 0.0, 0.0)) @ Matrix.Diagonal((2.15, 0.85, 0.90, 1.0)),
    )
    # Tail feather fan
    _add_tube(bm_b, Vector((-0.24, 0, -0.01)), Vector((-0.44, 0, -0.04)), 0.055, 0.018, 12)
    body = _mesh_from_bm(f"{name}_Body", bm_b, m_white, col, parent=root)

    # Graceful continuous S-curved spline neck + head + pointed golden beak (zero segmented kinks!)
    neck_pivot = bpy.data.objects.new(f"{name}_NeckPivot", None)
    link_obj(neck_pivot, col)
    neck_pivot.parent = root
    neck_pivot.location = Vector((0.23, 0.0, 0.03))

    bm_n = bmesh.new()
    # Cubic Bezier S-curve from chest (0,0,0) -> control1 -> control2 -> head base (0.28, 0, 0.24)
    p0 = Vector((0.0, 0.0, 0.0))
    p1 = Vector((0.15, 0.0, 0.03))
    p2 = Vector((0.12, 0.0, 0.22))
    p3 = Vector((0.28, 0.0, 0.245))
    n_neck = 14
    prev_ring = None
    for i in range(n_neck + 1):
        u = i / n_neck
        mu = 1.0 - u
        pt = (mu**3)*p0 + 3*(mu**2)*u*p1 + 3*mu*(u**2)*p2 + (u**3)*p3
        tan = (3*(mu**2)*(p1-p0) + 6*mu*u*(p2-p1) + 3*(u**2)*(p3-p2)).normalized()
        side = Vector((0, 1, 0))
        nrm = side.cross(tan).normalized()
        rad = 0.044 * (1.0 - 0.42 * u) + 0.008 * math.sin(u * math.pi)
        ring = []
        for k in range(14):
            a = 2.0 * math.pi * k / 14
            ring.append(bm_n.verts.new(pt + (side * math.cos(a) + nrm * math.sin(a)) * rad))
        if prev_ring is not None:
            for k in range(14):
                nk = (k + 1) % 14
                bm_n.faces.new((prev_ring[k], prev_ring[nk], ring[nk], ring[k]))
        prev_ring = ring
    bmesh.ops.recalc_face_normals(bm_n, faces=bm_n.faces)
    bmesh.ops.create_icosphere(
        bm_n, subdivisions=3, radius=0.044,
        matrix=Matrix.Translation((0.305, 0.0, 0.252)) @ Matrix.Diagonal((1.42, 0.85, 0.82, 1.0)),
    )
    _mesh_from_bm(f"{name}_NeckHead", bm_n, m_white, col, parent=neck_pivot)

    bm_bk = bmesh.new()
    _add_tube(bm_bk, Vector((0.35, 0.0, 0.252)), Vector((0.52, 0.0, 0.242)), 0.014, 0.002, 10)
    _mesh_from_bm(f"{name}_Beak", bm_bk, m_beak, col, parent=neck_pivot)

    # Articulated inner + outer wings (for natural curved graceful flapping!)
    wings = {}
    for wname, sgn in (("wing_l", 1.0), ("wing_r", -1.0)):
        w_root = bpy.data.objects.new(f"{name}_{wname}", None)
        link_obj(w_root, col)
        w_root.parent = root
        w_root.location = Vector((0.04, sgn * 0.09, 0.04))

        # Inner wing airfoil (length 0.44m)
        bm_wi = bmesh.new()
        n_span = 10
        prev_ring = None
        for i in range(n_span + 1):
            u = i / n_span
            y = sgn * (u * 0.44)
            chord = 0.26 * (1.0 - 0.18 * u)
            thick = 0.022 * (1.0 - 0.45 * u)
            lead_x = 0.12 - 0.04 * u
            trail_x = lead_x - chord
            # 6-point airfoil ring
            r_verts = [
                bm_wi.verts.new((lead_x, y, 0.0)),
                bm_wi.verts.new((lead_x - chord * 0.3, y, thick)),
                bm_wi.verts.new((trail_x, y, -0.004)),
                bm_wi.verts.new((lead_x - chord * 0.3, y, -thick * 0.55)),
            ]
            if prev_ring is not None:
                for k in range(4):
                    nk = (k + 1) % 4
                    bm_wi.faces.new((prev_ring[k], prev_ring[nk], r_verts[nk], r_verts[k]))
            prev_ring = r_verts
        bmesh.ops.recalc_face_normals(bm_wi, faces=bm_wi.faces)
        _mesh_from_bm(f"{name}_{wname}_Inner", bm_wi, m_white, col, parent=w_root)

        # Outer wingtip pivot (length 0.46m, tapers cleanly with primary feather tips)
        w_tip = bpy.data.objects.new(f"{name}_{wname}_Tip", None)
        link_obj(w_tip, col)
        w_tip.parent = w_root
        w_tip.location = Vector((0.0, sgn * 0.43, 0.0))

        bm_wo = bmesh.new()
        prev_ring = None
        for i in range(n_span + 1):
            u = i / n_span
            y = sgn * (u * 0.46)
            chord = 0.21 * ((1.0 - u) ** 0.72) + 0.015
            thick = 0.012 * (1.0 - 0.7 * u)
            lead_x = 0.08 - 0.10 * u
            trail_x = lead_x - chord
            r_verts = [
                bm_wo.verts.new((lead_x, y, 0.008 * math.sin(u * math.pi))),
                bm_wo.verts.new((lead_x - chord * 0.32, y, thick + 0.008 * math.sin(u * math.pi))),
                bm_wo.verts.new((trail_x, y, -0.002)),
                bm_wo.verts.new((lead_x - chord * 0.32, y, -thick * 0.5)),
            ]
            if prev_ring is not None:
                for k in range(4):
                    nk = (k + 1) % 4
                    bm_wo.faces.new((prev_ring[k], prev_ring[nk], r_verts[nk], r_verts[k]))
            prev_ring = r_verts
        bmesh.ops.recalc_face_normals(bm_wo, faces=bm_wo.faces)
        _mesh_from_bm(f"{name}_{wname}_Outer", bm_wo, m_white, col, parent=w_tip)

        wings[wname] = w_root
        wings[f"{wname}_tip"] = w_tip

    # Long slender trailing legs
    legs = {}
    for lname, sgn in (("leg_l", 1.0), ("leg_r", -1.0)):
        lp = bpy.data.objects.new(f"{name}_{lname}", None)
        link_obj(lp, col)
        lp.parent = root
        lp.location = Vector((-0.06, sgn * 0.045, -0.09))
        bm_lg = bmesh.new()
        _add_tube(bm_lg, Vector((0, 0, 0)), Vector((-0.06, 0, -0.24)), 0.011, 0.007, 8)
        _add_tube(bm_lg, Vector((-0.06, 0, -0.24)), Vector((-0.14, 0, -0.52)), 0.007, 0.005, 8)
        # Delicate splayed toes
        for toe_ang in (-0.35, 0.0, 0.35):
            _add_tube(
                bm_lg,
                Vector((-0.14, 0, -0.52)),
                Vector((-0.14 + 0.08 * math.cos(toe_ang), 0.06 * math.sin(toe_ang), -0.56)),
                0.004, 0.002, 6,
            )
        _mesh_from_bm(f"{name}_{lname}_Mesh", bm_lg, m_leg, col, parent=lp)
        legs[lname] = lp

    return {"root": root, "body": body, "neck": neck_pivot, **wings, **legs}


def build_dongtan_bird_flock_gn(
    count: int = 420,
    turn_frame: int = 30,
    n_frames: int = 150,
    col: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Build 420-bird Dongtan tidal-flat murmuration using Blender Geometry Nodes!

    - Each point in the point-cloud emitter carries an individual phase `u_phase in [0, 1]`
      (increasing smoothly from left to right + tiny organic jitter) and a few lagging stragglers.
    - Geometry Nodes drives forward flight, subtle wing-bob, and a phased **bank/roll angle wave**
      around the flight axis triggered right at `turn_frame` (frame 30 = global 1320 / 00:44.0):
      as birds roll ~75°, their dark grey-brown dorsal backs flip to reveal luminous sunlit white
      ventral undersides sweeping organically left-to-right across the mudflats!
    """
    col = col or ensure_collection("DongtanFlock")
    rng = random.Random(1320)

    # 1. Create low-poly prototype waterbird mesh (two-tone dorsal/ventral shader!)
    bm_bird = bmesh.new()
    # Fuselage along +X
    bmesh.ops.create_icosphere(
        bm_bird, subdivisions=1, radius=0.22,
        matrix=Matrix.Diagonal((2.2, 0.45, 0.35, 1.0)),
    )
    # Swept dihedral V-wings (top surface at z > +0.015 -> dark grey-brown; bottom at z < -0.015 -> gleaming white!)
    for sgn in (-1.0, 1.0):
        # Upper & lower triangulated wing wedge
        v0 = bm_bird.verts.new((0.22, 0.0, 0.025))
        v1 = bm_bird.verts.new((-0.18, 0.0, 0.022))
        v2 = bm_bird.verts.new((-0.10, sgn * 1.15, 0.14))
        v3 = bm_bird.verts.new((0.06, sgn * 0.60, 0.10))
        b0 = bm_bird.verts.new((0.22, 0.0, -0.025))
        b1 = bm_bird.verts.new((-0.18, 0.0, -0.022))
        b2 = bm_bird.verts.new((-0.10, sgn * 1.15, 0.10))
        b3 = bm_bird.verts.new((0.06, sgn * 0.60, 0.06))
        if sgn > 0:
            bm_bird.faces.new((v0, v3, v2, v1))
            bm_bird.faces.new((b0, b1, b2, b3))
        else:
            bm_bird.faces.new((v0, v1, v2, v3))
            bm_bird.faces.new((b0, b3, b2, b1))
    bmesh.ops.recalc_face_normals(bm_bird, faces=bm_bird.faces)
    bird_proto = _mesh_from_bm("DongtanBird_Proto", bm_bird, mat_flock_bird(), col, smooth=False)
    # Hide prototype far below mudflats so only Geometry Nodes instances appear
    bird_proto.location = (0.0, 0.0, -200.0)
    bird_proto.hide_render = True

    # 2. Build emitter mesh of `count` vertices storing flock positions & per-bird turn delay attribute
    bm_pts = bmesh.new()
    verts_data = []
    for i in range(count):
        # Ribbon-like organic flock spanning X in [-68, +52], Y in [25, 115], Z in [7, 22]
        u = rng.betavariate(1.7, 1.9)  # 0..1 along flock length (left to right)
        x = -68.0 + u * 118.0 + rng.gauss(0.0, 4.0)
        # Gentle S-curve ribbon depth
        y_ribbon = 56.0 + 18.0 * math.sin(u * math.pi * 1.4) + rng.gauss(0.0, 11.0)
        z = 9.5 + 5.5 * math.sin(u * math.pi) + rng.gauss(0.0, 2.2)
        # 7% trailing stragglers who turn noticeably later (matching Script Shot 12!)
        is_straggler = (i % 15 == 0)
        delay = u * 1.85 + rng.uniform(-0.12, 0.16) + (0.65 if is_straggler else 0.0)
        v = bm_pts.verts.new((x, y_ribbon, max(4.5, z)))
        verts_data.append((delay, rng.uniform(0.78, 1.25), rng.uniform(0.0, 6.28)))

    mesh_pts = bpy.data.meshes.new("DongtanFlock_EmitterMesh")
    bm_pts.to_mesh(mesh_pts)
    bm_pts.free()

    # Store per-vertex custom float attributes read by Geometry Nodes
    attr_delay = mesh_pts.attributes.new("turn_delay", "FLOAT", "POINT")
    attr_scale = mesh_pts.attributes.new("bird_scale", "FLOAT", "POINT")
    attr_phase = mesh_pts.attributes.new("flap_phase", "FLOAT", "POINT")
    attr_delay.data.foreach_set("value", [d[0] for d in verts_data])
    attr_scale.data.foreach_set("value", [d[1] for d in verts_data])
    attr_phase.data.foreach_set("value", [d[2] for d in verts_data])

    emitter = bpy.data.objects.new("DongtanFlock_GN", mesh_pts)
    link_obj(emitter, col)

    # 3. Build Geometry Nodes modifier animating flight + phased bank-angle flash!
    mod = emitter.modifiers.new("FlockSim", "NODES")
    ng = bpy.data.node_groups.new("DongtanFlock_Tree", "GeometryNodeTree")
    mod.node_group = ng

    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    n_in = ng.nodes.new("NodeGroupInput")
    n_out = ng.nodes.new("NodeGroupOutput")

    # Animated time driver value node (seconds since frame 1: 0.0 -> 5.0s)
    n_time = ng.nodes.new("ShaderNodeValue")
    n_time.outputs[0].default_value = 0.0
    n_time.outputs[0].keyframe_insert("default_value", frame=1)
    n_time.outputs[0].default_value = (n_frames - 1) / 30.0
    n_time.outputs[0].keyframe_insert("default_value", frame=n_frames)
    if ng.animation_data and ng.animation_data.action:
        for fc in ng.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"

    # Read custom attributes
    n_delay = ng.nodes.new("GeometryNodeInputNamedAttribute")
    n_delay.data_type = "FLOAT"
    n_delay.inputs["Name"].default_value = "turn_delay"

    n_scale = ng.nodes.new("GeometryNodeInputNamedAttribute")
    n_scale.data_type = "FLOAT"
    n_scale.inputs["Name"].default_value = "bird_scale"

    n_phase = ng.nodes.new("GeometryNodeInputNamedAttribute")
    n_phase.data_type = "FLOAT"
    n_phase.inputs["Name"].default_value = "flap_phase"

    # Compute local wave progress: progress = clamp((time - turn_time - delay) / 0.55, 0, 1)
    turn_sec = (turn_frame - 1) / 30.0  # ~0.97s -> global 44.0s
    n_sub_t0 = ng.nodes.new("ShaderNodeMath")
    n_sub_t0.operation = "SUBTRACT"
    n_sub_t0.inputs[1].default_value = turn_sec
    ng.links.new(n_time.outputs[0], n_sub_t0.inputs[0])

    n_sub_del = ng.nodes.new("ShaderNodeMath")
    n_sub_del.operation = "SUBTRACT"
    ng.links.new(n_sub_t0.outputs["Value"], n_sub_del.inputs[0])
    ng.links.new(n_delay.outputs["Attribute"], n_sub_del.inputs[1])

    # Smoothstep map from [0.0, 0.55] -> [0.0, 1.0]
    n_map = ng.nodes.new("ShaderNodeMapRange")
    n_map.interpolation_type = "SMOOTHSTEP"
    n_map.clamp = True
    n_map.inputs["From Min"].default_value = 0.0
    n_map.inputs["From Max"].default_value = 0.55
    n_map.inputs["To Min"].default_value = 0.0
    n_map.inputs["To Max"].default_value = 1.0
    ng.links.new(n_sub_del.outputs["Value"], n_map.inputs["Value"])

    # Bank roll angle around flight axis X: 0 rad (dark back facing camera) -> -1.48 rad (-85 deg, white belly flashing into camera & low sun!)
    n_roll = ng.nodes.new("ShaderNodeMath")
    n_roll.operation = "MULTIPLY"
    n_roll.inputs[1].default_value = -1.48
    ng.links.new(n_map.outputs["Result"], n_roll.inputs[0])

    # Subtle yaw turn (+0.32 rad) as they wheel gracefully across the estuary
    n_yaw = ng.nodes.new("ShaderNodeMath")
    n_yaw.operation = "MULTIPLY"
    n_yaw.inputs[1].default_value = 0.34
    ng.links.new(n_map.outputs["Result"], n_yaw.inputs[0])

    # Gentle bobbing/flapping pitch oscillation per bird
    n_tmul = ng.nodes.new("ShaderNodeMath")
    n_tmul.operation = "MULTIPLY"
    n_tmul.inputs[1].default_value = 9.5
    ng.links.new(n_time.outputs[0], n_tmul.inputs[0])

    n_ph_add = ng.nodes.new("ShaderNodeMath")
    n_ph_add.operation = "ADD"
    ng.links.new(n_tmul.outputs["Value"], n_ph_add.inputs[0])
    ng.links.new(n_phase.outputs["Attribute"], n_ph_add.inputs[1])

    n_sin = ng.nodes.new("ShaderNodeMath")
    n_sin.operation = "SINE"
    ng.links.new(n_ph_add.outputs["Value"], n_sin.inputs[0])

    n_bob_z = ng.nodes.new("ShaderNodeMath")
    n_bob_z.operation = "MULTIPLY"
    n_bob_z.inputs[1].default_value = 0.25
    ng.links.new(n_sin.outputs["Value"], n_bob_z.inputs[0])

    # Forward flight drift along +X (+11.5 m/s) + gentle upward climb when banking
    n_dx = ng.nodes.new("ShaderNodeMath")
    n_dx.operation = "MULTIPLY"
    n_dx.inputs[1].default_value = 11.5
    ng.links.new(n_time.outputs[0], n_dx.inputs[0])

    n_dz_bank = ng.nodes.new("ShaderNodeMath")
    n_dz_bank.operation = "MULTIPLY"
    n_dz_bank.inputs[1].default_value = 2.4
    ng.links.new(n_map.outputs["Result"], n_dz_bank.inputs[0])

    n_dz = ng.nodes.new("ShaderNodeMath")
    n_dz.operation = "ADD"
    ng.links.new(n_dz_bank.outputs["Value"], n_dz.inputs[0])
    ng.links.new(n_bob_z.outputs["Value"], n_dz.inputs[1])

    n_offset = ng.nodes.new("ShaderNodeCombineXYZ")
    ng.links.new(n_dx.outputs["Value"], n_offset.inputs["X"])
    ng.links.new(n_dz.outputs["Value"], n_offset.inputs["Z"])

    n_setpos = ng.nodes.new("GeometryNodeSetPosition")
    ng.links.new(n_in.outputs["Geometry"], n_setpos.inputs["Geometry"])
    ng.links.new(n_offset.outputs["Vector"], n_setpos.inputs["Offset"])

    # Combine Euler rotation (Roll X, Pitch Y=0, Yaw Z)
    n_rot = ng.nodes.new("ShaderNodeCombineXYZ")
    ng.links.new(n_roll.outputs["Value"], n_rot.inputs["X"])
    ng.links.new(n_yaw.outputs["Value"], n_rot.inputs["Z"])

    # Uniform scale vector from bird_scale attribute
    n_svec = ng.nodes.new("ShaderNodeCombineXYZ")
    ng.links.new(n_scale.outputs["Attribute"], n_svec.inputs["X"])
    ng.links.new(n_scale.outputs["Attribute"], n_svec.inputs["Y"])
    ng.links.new(n_scale.outputs["Attribute"], n_svec.inputs["Z"])

    n_objinfo = ng.nodes.new("GeometryNodeObjectInfo")
    n_objinfo.inputs["Object"].default_value = bird_proto

    n_inst = ng.nodes.new("GeometryNodeInstanceOnPoints")
    ng.links.new(n_setpos.outputs["Geometry"], n_inst.inputs["Points"])
    ng.links.new(n_objinfo.outputs["Geometry"], n_inst.inputs["Instance"])
    ng.links.new(n_rot.outputs["Vector"], n_inst.inputs["Rotation"])
    ng.links.new(n_svec.outputs["Vector"], n_inst.inputs["Scale"])

    ng.links.new(n_inst.outputs["Instances"], n_out.inputs["Geometry"])
    return emitter


def build_metasequoia_grove(
    positions: Sequence[tuple[float, float, float, float]],
    col: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Build vertical dawn-redwood (metasequoia) trunks & feathered foliage canopy for Shot 10.

    positions: list of (x, y, radius, height).
    """
    col = col or ensure_collection("Nature")
    root = bpy.data.objects.new("MetasequoiaGrove", None)
    link_obj(root, col)

    m_bark = mat_wood("#4D392E", roughness=0.84, name="Mat_MetasequoiaBark")
    m_leaf = mat_matte("#8E6E42", roughness=0.78, name="Mat_MetasequoiaAutumnFoliage")

    bm_t = bmesh.new()
    bm_l = bmesh.new()
    rng = random.Random(1010)
    for x, y, r, h in positions:
        # Fluted buttress base rising straight & tall
        _add_tube(bm_t, Vector((x, y, -0.3)), Vector((x, y, 1.5)), r * 1.45, r, 12)
        _add_tube(bm_t, Vector((x, y, 1.5)), Vector((x, y, h)), r, r * 0.35, 12)
        # Slender high autumn-gold feathered needle cones starting above Z=8.5m
        for k in range(5):
            cz = 8.5 + k * ((h - 8.5) / 5.0)
            rad = (1.85 - 0.28 * k) * (r / 0.28)
            bmesh.ops.create_cone(
                bm_l, cap_ends=True, segments=10, radius1=max(0.45, rad), radius2=0.12, depth=2.6,
                matrix=Matrix.Translation((x + rng.uniform(-0.18, 0.18), y + rng.uniform(-0.18, 0.18), cz)),
            )

    _mesh_from_bm("Metasequoia_Trunks", bm_t, m_bark, col, parent=root)
    _mesh_from_bm("Metasequoia_Foliage", bm_l, m_leaf, col, parent=root)
    return root
