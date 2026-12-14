"""Evaluate the production bpy builders at integer frames without tracing camera rays.

Use "python check_story.py" for the whole edit, or e.g. "python check_story.py 4 7 16 30".
This is a kinematic/registration check, NOT an image or photorealism metric.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
from pathlib import Path

import bpy
from mathutils import Vector as V

from blender.assets.bike_rider import WHEEL_RADIUS as R, WHEELBASE as L
from blender.assets.rolling import support
from blender.core.matchcut import MATCHCUT_DIR, world_to_ndc
from blender.core.scene import FPS, LENGTHS, TOTAL_FRAMES, init_scene, shot_frame_count
from blender.shots import get_shot_builder
from blender.shots.stitch import seam, needle_pose


def obj(name):
    return bpy.data.objects[name]


def point(name, xyz=(0, 0, 0)):
    return obj(name).matrix_world @ V(xyz)


def matrix(o):
    return tuple(c for row in o.matrix_world for c in row)


def bike_test(name, f, m, *, riding=False, ramp=False, launch=False):
    root = obj(name + "Bike_Root")
    axles = [obj(name + "Bike_Wheel" + end) for end in ("Front", "Rear")]
    front, rear = [o.matrix_world.translation for o in axles]
    m.max("wheelbase_error_m", abs((front - rear).length - L))
    for axle in (front, rear):
        height = R + (support(axle.y) if ramp else 0)
        m.max("axle_support_residual_m", abs(axle.z - height))
    if ramp:
        m.max("front_rise_m", front.z - R)
        m.max("rear_rise_m", rear.z - R)
        m.sample("front_y_m", front.y)
        m.sample("rear_y_m", rear.y)
    travel = -R * (axles[0].rotation_euler.x + (root.rotation_euler.x if ramp else 0))
    m.max("axle_phase_difference_rad", abs(axles[1].rotation_euler.x - axles[0].rotation_euler.x))
    m.sample(name + "_travel_m", travel)
    centre = (front + rear) * 0.5
    m.roll(name, centre, travel)
    if riding:
        s = obj(name + "Rider_Root").scale.z
        for k, side in ((-1, "l"), (1, "r")):
            a = name + "Rider_" + side + "_Ankle"
            # Project the loaded point at the ball of the foot onto the deck,
            # independently from the IK solver. Sole and deck are real mesh offsets.
            sole = point(a, (0, 0.063 / s, -0.054))
            if launch and k == -1 and f < 31:
                if f <= 16:
                    m.max("planted_heel_error_m", abs(sole.z))
                continue
            pedal = point(root.name + " · pedal " + str(k), (0, 0, 0.0085))
            m.max("shoe_deck_residual_m", (sole - pedal).length)
            wrist = point(name + "Rider_" + side + "_Wrist")
            handle = root.matrix_world @ V((0.26 * k, 0.263, 1.024))
            m.max("wrist_to_grip_m", (wrist - handle).length)


def intervals(track):
    first = None
    for i, flag in enumerate(track + [0.0]):
        if flag and first is None:
            first = i
        elif not flag and first is not None:
            yield first, i - 1
            first = None


class Meter:
    def __init__(self):
        self.metrics = {}
        self.series = {}
        self.last = {}
        self.running = {}
        self.failures = []

    def max(self, tag, value):
        self.metrics[tag] = max(self.metrics.get(tag, -math.inf), float(value))

    def sample(self, tag, value):
        self.series.setdefault(tag, []).append(float(value))

    def roll(self, name, centre, travel):
        previous = self.last.get(name)
        if previous is not None:
            d = centre - previous
            self.running[name] = self.running.get(name, 0.0) + math.hypot(d.x, d.y)
        self.last[name] = centre.copy()
        self.max("horizontal_roll_error_m", abs(self.running.get(name, 0) - travel))

    def expect(self, ok, message):
        if not ok:
            self.failures.append(message)

    def finish(self, n):
        for tag, s in self.series.items():
            self.metrics[tag + "_range"] = max(s) - min(s)
        for tag, limit in [
            ("axle_support_residual_m", 0.0001),
            ("wheelbase_error_m", 0.0001),
            ("axle_phase_difference_rad", 0.00001),
            ("shoe_deck_residual_m", 0.004),
            ("planted_heel_error_m", 0.001),
            ("wrist_to_grip_m", 0.061),
            ("horizontal_roll_error_m", 0.00025),
            ("pivot_registration_m", 0.00001),
            ("wingtarget_ndc", 0.00001),
            ("redjoin_max_px_UHD", 0.035),
        ]:
            if tag in self.metrics:
                self.expect(self.metrics[tag] < limit, f"{tag} >= {limit}")
        if n in (1, 29):
            self.expect(self.metrics["thumb_pad_to_lever_m"] < 0.0145, "Thumb misses lever")
        elif n == 7:
            self.expect(self.metrics["minimum_arch_clearance_m"] > 1, "Sampan violates central arch")
        elif n == 16:
            self.expect(self.metrics["turn_deg_range"] > 33.99, "Fabric did not turn")
            self.expect(self.metrics["presser_lift_m_range"] > 0.009, "Presser foot stuck")
        elif n == 17:
            self.expect(self.metrics["head_yaw_deg_range"] > 35, "Hero did not turn")
        elif n in (21, 24):
            for axle in ("front", "rear"):
                s = self.series[axle + "_y_m"]
                self.expect(min(s) < 0 < max(s), f"{axle} did not cross plate")
                j = next(j for j in range(1, len(s)) if s[j - 1] <= 0 < s[j])
                t = (j - s[j] / (s[j] - s[j - 1])) / FPS
                self.metrics[axle + "_crossing_sec"] = t + sum(LENGTHS[: n - 1])
                self.expect(abs(t - (1 if axle == "front" else 1.75)) < 0.005, "Ramp cue out of sync")
        elif n == 22:
            self.expect(self.metrics["gap_m_range"] > 0.38, "Ferry sightline did not open")
        elif n == 25:
            hits = self.series["visible"]
            self.metrics["frames_hidden"] = hits.count(0.0)
            self.metrics["visible_intervals"] = [[f + 1, g + 1] for f, g in intervals(hits)]
            self.expect(hits[0] == hits[-1] == 1.0 and 0.0 in hits, "Expected reveal/occlusion/reveal")
        elif n == 26:
            self.expect(self.metrics["star_u_range"] > 0.01, "Static guiding star")
        elif n == 30:
            self.expect(max(self.series["FinaleHero_travel_m"][:17]) < 0.00001, "Early push-off")
        return self.metrics


def evaluate(n):
    scene = init_scene(n, "scout", "cycles", "cpu")
    get_shot_builder(n)(scene)
    cam = scene.camera
    m = Meter()
    count = shot_frame_count(n)
    m.expect(scene.frame_end == count and scene.frame_start == 1, "Shot timing changed")
    m.expect(scene.render.fps == FPS and cam is not None, "Camera or frame rate")
    nodes = list(scene.objects)
    movers = [o for o in nodes if o.animation_data or o.constraints or o == cam]
    meshes = [o for o in nodes if o.type == "MESH" and not o.hide_render]
    m.expect(bool(meshes), "No mesh to render")
    m.expect(not any(im.source == "FILE" and im.filepath for im in bpy.data.images), "External image")
    fingerprint = hashlib.sha256()
    animated = set()
    if n == 7:
        boat = obj("SampanBoat_Root")
        # A conservative swept bound, including sculler, hat, oar and roof.
        parts = [o for o in boat.children_recursive if o.type == "MESH" and "wake" not in o.name]
        clearance = math.inf
    for f in range(1, count + 1):
        scene.frame_set(f)
        # Only transforms are measured here. Neither film grain nor OIDN can
        # trigger this motion check. Check geometry parents as well as camera.
        xforms = [matrix(o) for o in movers]
        if not all(math.isfinite(v) for mat in xforms for v in mat):
            raise ArithmeticError(f"Nonfinite transform: {n:02d}/{f:04d}")
        if f == 1:
            initial = xforms
        for o, reference, current in zip(movers, initial, xforms):
            if reference != current:
                animated.add(o.name)
        if n in (1, 29):
            for name in (cam.name, "GreySleeve", "GreySleeve_Thumb", "ReflectedFerry"):
                fingerprint.update(struct.pack("<16f", *matrix(obj(name))))
            if f == 90:
                tip = point("GreySleeve_Thumb", (-0.014, 0.057, 0.008))
                pad = point("HeroBike_Bell_LeverPivot", (0.0474, -0.0204, -0.0024))
                m.max("thumb_pad_to_lever_m", (tip - pad).length)
        if n == 4:
            for name in ("Wukang", "WukangFriend"):
                bike_test(name, f, m, riding=True)
        if n == 7:
            for part in parts:
                box = [part.matrix_world @ V(corner) for corner in part.bound_box]
                if max(v.y for v in box) < 25.08 or min(v.y for v in box) > 30.91:
                    continue
                edge = max(abs(v.x) for v in box)
                z = 0.313 + 5.92 * math.sqrt(max(0.0, 1 - (edge / 6.5) ** 2))
                clearance = min(clearance, z - max(v.z for v in box))
        if (n, f) in ((9, 120), (10, 1)):
            tip = "Qibao · raised wing tip" if n == 9 else "Egret · matched feather"
            u, v, z = world_to_ndc(scene, cam, point(tip))
            m.max("wingtarget_ndc", math.hypot(u - 0.556, v - 0.875))
            m.expect(z > 0, "Wing behind camera")
        if (n, f) == (15, 90):
            data = json.loads((MATCHCUT_DIR / "shot15_redline.json").read_text(encoding="utf-8"))
            pairs = data["ends"]
            m.metrics["red_joins"] = len(pairs) - 1
            for (_, a), (b, _) in zip(pairs, pairs[1:]):
                x, y, _ = world_to_ndc(scene, cam, a)
                u, v, _ = world_to_ndc(scene, cam, b)
                m.max("redjoin_max_px_UHD", math.hypot(3840 * (u - x), 2160 * (v - y)))
        if n == 16:
            s, z, lift, angle = needle_pose(f)
            q = point("Fabric_Pivot", seam(s))
            m.max("pivot_registration_m", math.hypot(q.x, q.y))
            m.sample("turn_deg", math.degrees(obj("Fabric_Pivot").rotation_euler.z))
            m.sample("presser_lift_m", point("PresserFoot_Pivot").z)
            if 33 <= f <= 58:
                m.expect(
                    point("Needle_Pivot").z < 0 and point("PresserFoot_Pivot").z > 0.009,
                    f"Pivot without needle/foot clearance: {f}",
                )
        if n == 17:
            m.sample("head_yaw_deg", math.degrees(obj("Zhangyuan_Hero_Head").rotation_euler.z))
        if n == 19:
            bike_test("Bridge", f, m)
        if n in (21, 24):
            bike_test("Board" if n == 21 else "Landing", f, m, ramp=True)
        if n == 22:
            m.sample("gap_m", (point("FerryCommuter1_Root") - point("FerryCommuter2_Root")).length)
        if n == 25:
            target = point("Nanpu_Hero", (0, -0.162, 1.48))
            origin = cam.matrix_world.translation
            ray = target - origin
            hit, _, _, _, ob, _ = scene.ray_cast(
                bpy.context.evaluated_depsgraph_get(),
                origin,
                ray.normalized(),
                distance=ray.length - 0.07,
            )
            m.sample("visible", int(not hit or ob.name.startswith("Nanpu_Hero")))
        if n == 26:
            m.sample("star_u", world_to_ndc(scene, cam, point("GuidingStar"))[0])
        if n == 30:
            bike_test("FinaleHero", f, m, riding=True, launch=True)
            bike_test("Other", f, m, riding=True)
    if n == 7:
        m.metrics["minimum_arch_clearance_m"] = clearance
        m.expect(math.isfinite(clearance), "Sampan never passed the arch")
    m.expect(bool(animated), "No changing transforms")
    result = dict(
        shot=n,
        frames=count,
        visible_meshes=len(meshes),
        moving_transforms=len(animated),
        metrics=m.finish(n),
        failures=m.failures,
    )
    if n in (1, 29):
        result["matched_camera_hand_and_boat"] = fingerprint.hexdigest()
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("shots", type=int, nargs="*", metavar="N")
    p.add_argument("--out", type=Path, default=Path("work/kinematics.json"))
    args = p.parse_args()
    if any(not 1 <= n <= 30 for n in args.shots):
        p.error("Each shot must be in 1..30")
    shots = list(dict.fromkeys(args.shots or range(1, 31)))
    rows = {}
    for n in shots:
        r = rows[n] = evaluate(n)
        print(
            f"{n:02d} {r['frames']:3d} frames • {r['moving_transforms']:3d} changing nodes • "
            f"{r['metrics']} {r['failures']}",
            flush=True,
        )
    if 1 in rows and 29 in rows:
        key = "matched_camera_hand_and_boat"
        if rows[1][key] != rows[29][key]:
            rows[29]["failures"].append("01 and 29 have different motion")
    frames = sum(r["frames"] for r in rows.values())
    ok = not any(r["failures"] for r in rows.values()) and (len(rows) != 30 or frames == TOTAL_FRAMES)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(
            dict(
                blender=bpy.app.version_string,
                evaluated_frames=frames,
                ok=ok,
                shots=list(rows.values()),
            ),
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"{len(rows)} shots • {frames} evaluated frames: {'PASS' if ok else 'FAIL'}")
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
