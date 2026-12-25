"""Vaultborn - what the walk, jog and sprint loops themselves say about foot sliding.

Runs in the Vaultborn project, headless (it only reads; nothing is saved):

    Tools\\Run\\run_cmdlet_py.ps1 -Script <this file> -Log vb_gait_clips.log

The game moves the hero's capsule at a constant speed and plays the loop "in place" under it (decision D-014:
the clip's own travel is not used). A recorded run does not travel at a constant speed: within every stride the
body is faster just after a foot pushes off and slower as the next one lands. So a foot that is perfectly
planted in the recording slides under a capsule that moves evenly, back and forth by exactly the amount the
recording's travel runs ahead of or behind an even travel. This script measures, per loop:

  * each foot's planted phases in the recording itself (the travel included): how long, how far apart, and how
    far the planted foot moves over the ground in the recording (it should hardly move: this is the floor of
    what any playback can reach);
  * the stride: its length and time, and both again at the rate the blend space plays the loop at;
  * how uneven the recording's travel is, and from that the sliding a constant capsule speed must show during
    the planted phases, as a share of the ground covered (the same figure the game's test reports);
  * the same once the sideways sway and the uneven travel are taken out by a "root ahead" correction.

The result says whether the sliding measured in the game comes from the playback rate (stride length against
speed) or from the even capsule against the uneven recording, which need different cures.
"""

import json
import math
import os

import unreal

GASP = "/Game/Vaultborn/Animations/GASP"
BLEND_SPACE = "/Game/Vaultborn/Animations/Locomotion/BS_VB_Locomotion"
LOOPS = ["AS_Neutral_Walk_Loop_F", "AS_Neutral_Run_Loop_F", "AS_Neutral_Sprint_Loop_F"]
# The same gaits leaning into a turn: only what they are (length, travel, how far they turn) is read, for wiring.
LEANS = ["AS_Neutral_Walk_Loop_F_L_20", "AS_Neutral_Walk_Loop_F_R_20", "AS_Neutral_Run_Loop_F_L_20",
         "AS_Neutral_Run_Loop_F_R_20", "AS_Neutral_Sprint_Loop_F_L_20", "AS_Neutral_Sprint_Loop_F_R_20"]
# One-shot clips to wire: their length and travel.
ONE_SHOTS = ["AS_Neutral_Sprint_Start_F_Lfoot", "AS_Neutral_Sprint_Stop_F_Lfoot", "AS_Neutral_Run_Stop_F_Lfoot",
             "AS_Neutral_Jump_F_Start_Run_Lfoot", "AS_Neutral_Jump_F_Start_Stand_Lfoot", "AS_Neutral_Jump_Loop_Fall",
             "AS_Neutral_Jump_F_Land_Run_Light_Lfoot", "AS_Neutral_Jump_F_Land_Stand_Light_Lfoot",
             "AS_Neutral_Jump_F_Land_Roll_Lfoot"]
GAME_SPEED = {"Walk": "slow_walk_speed", "Run": "max_walk_speed", "Sprint": "sprint_speed"}
RATE = 120.0            # samples a second
DOWN, UP = 1.0, 2.0     # cm above the planted height: a phase begins under DOWN and ends above UP (as in the game)
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "VB",
                   "gait_clips.json")

lib = unreal.AnimationLibrary
compose = unreal.MathLibrary.compose_transforms


def log(msg):
    unreal.log(f"[VBGait] {msg}")


def chain_of(side):
    return ["pelvis", f"thigh_{side}", f"calf_{side}", f"foot_{side}", f"ball_{side}"]


def sample(anim):
    """Per sample: the root's place and the two balls of the feet in the recording's own space (travel included)."""
    length = anim.get_play_length()
    count = int(round(length * RATE))
    rows = []
    for i in range(count + 1):
        t = min(i / RATE, length)
        root = lib.get_bone_pose_for_time(anim, "root", t, False)
        feet = []
        for side in ("l", "r"):
            pose = None
            for bone in chain_of(side):
                local = lib.get_bone_pose_for_time(anim, bone, t, False)
                pose = local if pose is None else compose(local, pose)
            feet.append((compose(pose, root).translation, pose.translation))
        rows.append((t, root.translation, feet))
    return length, rows


def phases(heights):
    """Index ranges (first, last) of the planted phases of one foot, by its height over the loop."""
    low = min(heights)
    out, start, down = [], None, False
    for i, h in enumerate(heights):
        now = h < low + (UP if down else DOWN)
        if now and not down:
            start = i
        if down and not now:
            out.append((start, i - 1))
        down = now
    if down and start is not None:
        out.append((start, len(heights) - 1))
    # A phase cut by the loop's end is the same phase as the one cut by its start: neither is whole.
    return [p for p in out if p[0] > 0 and p[1] < len(heights) - 1 and p[1] - p[0] >= 3]


def dist2(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


def study(name):
    anim = unreal.load_asset(f"{GASP}/{name}")
    if not anim:
        log(f"{name}: not in the project")
        return None
    length, rows = sample(anim)
    start, end = rows[0][1], rows[-1][1]
    travel = dist2(start, end)
    speed = travel / length
    along = ((end.x - start.x) / travel, (end.y - start.y) / travel) if travel > 1.0 else (0.0, 1.0)
    side = (-along[1], along[0])

    # How far the recording's travel runs ahead of an even travel (cm along the way), and beside it.
    ahead, beside = [], []
    for t, root, _feet in rows:
        dx, dy = root.x - start.x, root.y - start.y
        ahead.append(dx * along[0] + dy * along[1] - speed * t)
        beside.append(dx * side[0] + dy * side[1])
    span = (max(ahead) - min(ahead), max(beside) - min(beside))
    speeds = [((ahead[i + 1] - ahead[i]) * RATE + speed) for i in range(len(ahead) - 1)]

    result = {"clip": name, "seconds": round(length, 3), "travel_cm": round(travel, 1), "speed": round(speed, 1),
              "travel_ahead_of_even_cm": [round(min(ahead), 2), round(max(ahead), 2)],
              "travel_sideways_cm": round(span[1], 2),
              "speed_range": [round(min(speeds), 1), round(max(speeds), 1)], "feet": {}}
    strides, text = [], []
    for index, label in enumerate(("left", "right")):
        world = [feet[index][0] for _t, _root, feet in rows]
        found = phases([p.z for p in world])
        if not found:
            text.append(f"{label} foot: no whole planted phase found")
            continue
        own, even, even_core, seconds, ground = 0.0, 0.0, 0.0, 0.0, 0.0
        for first, last in found:
            # In the recording itself.
            own += sum(dist2(world[i], world[i - 1]) for i in range(first + 1, last + 1))
            # Under a capsule that moves evenly, the foot is where the recording has it, less what the
            # recording's travel is ahead of the even travel at that moment.
            # (and less its sideways sway: the capsule does not sway).
            def under_even(i):
                return (world[i].x - ahead[i] * along[0] - beside[i] * side[0],
                        world[i].y - ahead[i] * along[1] - beside[i] * side[1])

            def path(a, b):
                return sum(math.hypot(under_even(i)[0] - under_even(i - 1)[0],
                                      under_even(i)[1] - under_even(i - 1)[1]) for i in range(a + 1, b + 1))
            even += path(first, last)
            quarter = (last - first) // 4
            even_core += path(first + quarter, last - quarter)
            seconds += (last - first) / RATE
            ground += speed * (last - first) / RATE
        starts = [first for first, _last in found]
        for a, b in zip(starts, starts[1:]):
            strides.append((b - a) / RATE)
        n = len(found)
        result["feet"][label] = {"phases": n, "planted_s": round(seconds / n, 3),
                                 "slide_in_recording_pct": round(100.0 * own / ground, 2),
                                 "slide_under_even_capsule_pct": round(100.0 * even / ground, 2),
                                 "slide_under_even_capsule_middle_pct": round(100.0 * even_core / (ground * 0.5), 2)}
        text.append(f"{label} foot: {n} planted phases of {seconds / n:.2f} s; in the recording it moves "
                    f"{100.0 * own / ground:.1f} % of the ground covered meanwhile; under an evenly moving capsule "
                    f"{100.0 * even / ground:.1f} % ({100.0 * even_core / (ground * 0.5):.1f} % in the middle half)")
    stride_s = sum(strides) / len(strides) if strides else 0.0
    result["stride_s"] = round(stride_s, 3)
    result["stride_cm"] = round(stride_s * speed, 1)
    log(f"{name}: {length:.2f} s, travels {travel:.0f} cm = {speed:.0f} cm/s (between {min(speeds):.0f} and "
        f"{max(speeds):.0f} within a stride; up to {max(abs(min(ahead)), abs(max(ahead))):.1f} cm ahead of or behind "
        f"an even travel, {span[1]:.1f} cm of sideways sway); a stride is {stride_s * speed:.0f} cm in {stride_s:.2f} s")
    for line in text:
        log(f"    {line}")
    result["ahead_curve"] = [round(v, 3) for v in ahead[::2]]       # 60 a second, for a later correction curve
    return result


def describe(name):
    """A clip's length, where its travel ends, how far it turns and how its speed runs (start, middle, end)."""
    anim = unreal.load_asset(f"{GASP}/{name}")
    if not anim:
        log(f"{name}: not in the project")
        return None
    length = anim.get_play_length()
    steps = max(int(round(length * 30.0)), 2)
    roots = [lib.get_bone_pose_for_time(anim, "root", length * i / steps, False) for i in range(steps + 1)]
    places = [r.translation for r in roots]
    way = sum(dist2(places[i], places[i - 1]) for i in range(1, len(places)))
    turn = roots[-1].rotation.rotator().yaw - roots[0].rotation.rotator().yaw
    turn = (turn + 180.0) % 360.0 - 180.0
    dt = length / steps
    third = max(steps // 3, 1)
    speeds = [dist2(places[i], places[i - 1]) / dt for i in range(1, len(places))]
    parts = [sum(speeds[:third]) / third, sum(speeds[third:2 * third]) / third,
             sum(speeds[2 * third:]) / max(len(speeds) - 2 * third, 1)]
    lowest = min(p.z for p in places)
    highest = max(p.z for p in places)
    log(f"{name}: {length:.2f} s, the root travels {way:.0f} cm (ends {places[-1].x - places[0].x:+.0f} / "
        f"{places[-1].y - places[0].y:+.0f} / {places[-1].z - places[0].z:+.0f} cm from its start, height between "
        f"{lowest:+.0f} and {highest:+.0f}), turns {turn:+.0f} degrees; speed in its three thirds "
        f"{parts[0]:.0f}, {parts[1]:.0f}, {parts[2]:.0f} cm/s")
    return {"clip": name, "seconds": round(length, 3), "way_cm": round(way, 1), "turn_deg": round(turn, 1),
            "speed_thirds": [round(v, 1) for v in parts]}


def timeline(name, step=0.1):
    """A one-shot clip ten times a second: how far its root has travelled, the root's height, the hips' height
    over the root, and how far the left foot is ahead of the right one (+) along the way it faces. This is what
    the game needs to enter such a clip at the right moment (see Animation/VBLocomotionClips)."""
    anim = unreal.load_asset(f"{GASP}/{name}")
    if not anim:
        return None
    length = anim.get_play_length()
    rows, travelled, last = [], 0.0, None
    count = int(math.floor(length / step + 1e-6))
    for i in range(count + 1):
        t = min(i * step, length)
        root = lib.get_bone_pose_for_time(anim, "root", t, False)
        if last is not None:
            travelled += dist2(root.translation, last)
        last = root.translation
        hips = lib.get_bone_pose_for_time(anim, "pelvis", t, False)
        feet = []
        for side in ("l", "r"):
            pose = None
            for bone in chain_of(side)[:-1]:
                local = lib.get_bone_pose_for_time(anim, bone, t, False)
                pose = local if pose is None else compose(local, pose)
            feet.append(pose.translation)
        rows.append((t, travelled, root.translation.z, hips.translation.z, feet[0].y - feet[1].y,
                     feet[0].z, feet[1].z))
    log(f"{name}, every {step} s: time / cm travelled / root height / hips over the root / left foot ahead of the "
        f"right / height of the left and the right ankle")
    for t, way, z, hips, ahead, lz, rz in rows:
        log(f"    {t:4.1f}  {way:6.0f}  {z:+7.0f}  {hips:5.0f}  {ahead:+5.0f}  {lz:4.0f} {rz:4.0f}")
    return {"clip": name, "step": step, "rows": [[round(v, 2) for v in row] for row in rows]}


def loop_seam(name):
    """The last tenth of a second of a loop and its first twentieth, sixty times a second: does the recording
    stand still for a frame where it wraps round (an export can add a held frame at the end)?"""
    anim = unreal.load_asset(f"{GASP}/{name}")
    if not anim:
        return
    length = anim.get_play_length()
    frames = lib.get_num_frames(anim)
    log(f"{name}: {length:.4f} s, {frames} frames = {frames / length:.2f} a second if spread evenly; the seam, "
        f"time / root along its way / left ankle ahead of the hips / its height:")
    times = [length - k / 60.0 for k in range(7, -1, -1)] + [k / 60.0 for k in range(0, 4)]
    start = lib.get_bone_pose_for_time(anim, "root", 0.0, False).translation
    for t in times:
        root = lib.get_bone_pose_for_time(anim, "root", t, False).translation
        pose = None
        for bone in chain_of("l")[:-1]:
            local = lib.get_bone_pose_for_time(anim, bone, t, False)
            pose = local if pose is None else compose(local, pose)
        log(f"    {t:7.4f}  {dist2(root, start):8.2f}  {pose.translation.y:+7.2f}  {pose.translation.z:6.2f}")


def blend_space_rates():
    space = unreal.load_asset(BLEND_SPACE)
    rates = {}
    if space:
        for s in space.get_editor_property("sample_data"):
            anim = s.get_editor_property("animation")
            if anim:
                rates[anim.get_name()] = (s.get_editor_property("rate_scale"), s.get_editor_property("sample_value").y)
    return rates


def main():
    rates = blend_space_rates()
    mover = unreal.get_default_object(unreal.VBCharacterMovementComponent)
    results = []
    for name in LOOPS:
        r = study(name)
        if not r:
            continue
        if name in rates:
            rate, at_speed = rates[name]
            r["played_at"] = round(rate, 3)
            r["game_speed"] = at_speed
            log(f"    the blend space plays it {rate:.2f} times as fast at {at_speed:.0f} cm/s: a stride of "
                f"{r['stride_cm']:.0f} cm in {r['stride_s'] / rate:.2f} s covers {r['stride_cm'] / (r['stride_s'] / rate):.0f} cm/s "
                f"({'matches' if abs(r['stride_cm'] / (r['stride_s'] / rate) - at_speed) < 0.02 * at_speed else 'does NOT match'})")
        results.append(r)
    for name in LOOPS:
        loop_seam(name)
    others = [d for d in (describe(name) for name in LEANS + ONE_SHOTS) if d]
    results.append({"others": others})
    if os.environ.get("VB_GAIT_TIMELINES"):
        results.append({"timelines": [t for t in (timeline(name) for name in ONE_SHOTS) if t]})
    log("game speeds: " + ", ".join(f"{k} {float(mover.get_editor_property(v)):.0f}" for k, v in GAME_SPEED.items()))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=1)
    log(f"written {OUT}")
    log("done")


main()
