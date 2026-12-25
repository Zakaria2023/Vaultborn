"""Vaultborn - build the hero's ground locomotion (idle / walk / jog / sprint) from the GASP loops.

Runs in the Vaultborn project, headless, AFTER import_gasp_anims.py and after the C++ is built:

    UnrealEditor-Cmd.exe "<Vaultborn.uproject>" -ExecutePythonScript="<this file>" -unattended -nullrhi

What it does (safe to re-run; it only writes Vaultborn's own assets):
  1. Foot sync markers (optional, off by default: see USE_SYNC_MARKERS). On each loop it finds when the
     left and right foot reach their furthest-forward point (the moment the heel strikes) and adds sync
     markers "L" / "R" on a notify track "VBSync", for marker-based sync between walk, jog and sprint.
  2. Blend space /Game/Vaultborn/Animations/Locomotion/BS_VB_Locomotion with the same two axes as the
     template one (X = Direction, Y = Speed), so the animation blueprint's existing inputs drive it.
     Each gait sits at the speed the GAME moves at (read from the C++ movement component defaults:
     SlowWalkSpeed, MaxWalkSpeed, SprintSpeed), and its RateScale = game speed / the clip's own
     root speed. So at those speeds the feet travel exactly as fast as the capsule: no foot sliding.
  3. Animation blueprint /Game/Vaultborn/Animations/ABP_VB_Hero: a copy of the template ABP_Unarmed
     (the template itself is left untouched) whose parent class is our C++ UVBAnimInstance and whose
     blend space player uses BS_VB_Locomotion.
"""

import math

import unreal

GASP = "/Game/Vaultborn/Animations/GASP"
OUT_DIR = "/Game/Vaultborn/Animations/Locomotion"
BS_NAME = "BS_VB_Locomotion"
ABP_SRC = "/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed"
ABP_DST = "/Game/Vaultborn/Animations/ABP_VB_Hero"
OLD_BS = "/Game/Characters/Mannequins/Anims/Unarmed/BS_Idle_Walk_Run"
SKELETON = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"
SYNC_TRACK = "VBSync"

IDLE = "AS_Neutral_Stand_Idle_Loop"
# Loop clip -> name of the movement component property holding the game speed for that gait.
GAITS = [
    ("AS_Neutral_Walk_Loop_F", "slow_walk_speed"),
    ("AS_Neutral_Run_Loop_F", "max_walk_speed"),
    ("AS_Neutral_Sprint_Loop_F", "sprint_speed"),
]
# Rate scales outside this range look wrong (legs too fast or in slow motion): warn.
RATE_WARN = (0.8, 1.25)
# Foot sync markers (step 1). Off because they are not needed: the three GASP loops each hold four stride
# cycles that start on the same foot phase (right heel strike near 0.11 of the clip, left near 0.24), so
# the blend space's default normalized-time sync already keeps the feet in step. With the flag off the
# script removes its own marker track. Turn it on only if clips with a different phase are added.
USE_SYNC_MARKERS = False


def log(msg):
    unreal.log(f"[VBLoco] {msg}")


def bone_cs(anim, chain, t):
    """Component-space transform of the last bone of chain (root first) at time t."""
    lib = unreal.AnimationLibrary
    result = None
    for bone in chain:
        local = lib.get_bone_pose_for_time(anim, bone, t, False)
        result = local if result is None else unreal.MathLibrary.compose_transforms(local, result)
    return result


def root_speed(anim):
    length = anim.get_play_length()
    a = unreal.AnimationLibrary.get_bone_pose_for_time(anim, "root", 0.0, False).translation
    b = unreal.AnimationLibrary.get_bone_pose_for_time(anim, "root", length, False).translation
    return math.hypot(b.x - a.x, b.y - a.y) / length


def stance_speed(anim):
    """How fast a planted foot is carried back under the body in this clip (cm a second, as seen from the root):
    the speed the ground must pass at for that foot to stay in place. Very nearly the root's own speed, but not
    exactly: in the recording a planted foot still creeps a little, and it is the feet, not the root marker,
    that must match the ground.

    A planted phase: from the ball of the foot coming within 1 cm of the lowest it gets until it rises 2 cm above
    that. Only the middle half of each phase counts: at its two ends the foot is still rolling on or off."""
    lib = unreal.AnimationLibrary
    length = anim.get_play_length()
    dt = 1.0 / 120.0
    count = int(round(length / dt))
    total = seconds = 0.0
    for side in ("l", "r"):
        chain = ["pelvis", f"thigh_{side}", f"calf_{side}", f"foot_{side}", f"ball_{side}"]
        places = []
        for i in range(count + 1):
            pose = None
            for bone in chain:
                local = lib.get_bone_pose_for_time(anim, bone, min(i * dt, length), False)
                pose = local if pose is None else unreal.MathLibrary.compose_transforms(local, pose)
            places.append(pose.translation)
        low = min(p.z for p in places)
        phases, start, down = [], None, False
        for i, p in enumerate(places):
            now = p.z < low + (2.0 if down else 1.0)
            if now and not down:
                start = i
            if down and not now:
                phases.append((start, i - 1))
            down = now
        for first, last in phases:
            if first == 0 or last - first < 4:      # cut by the clip's start, or too short to have a middle
                continue
            quarter = (last - first) // 4
            a, b = first + quarter, last - quarter
            total += places[a].y - places[b].y      # the mannequin faces +Y: a planted foot moves toward -Y
            seconds += (b - a) * dt
    return total / seconds if seconds > 0.0 else 0.0


def foot_strikes(anim, side):
    """Times when the foot is furthest forward of the pelvis (heel strike). Mannequin forward is +Y."""
    pelvis = ["root", "pelvis"]
    foot = ["root", "pelvis", f"thigh_{side}", f"calf_{side}", f"foot_{side}"]
    length = anim.get_play_length()
    dt = 1.0 / 60.0
    times = [i * dt for i in range(int(length / dt) + 1)]
    vals = [bone_cs(anim, foot, t).translation.y - bone_cs(anim, pelvis, t).translation.y for t in times]
    hi, lo = max(vals), min(vals)
    strikes = []
    for i in range(1, len(vals) - 1):
        if vals[i] >= vals[i - 1] and vals[i] > vals[i + 1] and vals[i] > lo + 0.7 * (hi - lo):
            strikes.append(times[i])
    return strikes


def add_sync_markers(anim):
    lib = unreal.AnimationLibrary
    existing = lib.get_animation_sync_markers(anim)
    if existing and not lib.is_valid_anim_notify_track_name(anim, SYNC_TRACK):
        log(f"{anim.get_name()} already has {len(existing)} sync markers of its own: left as they are")
        return
    if lib.is_valid_anim_notify_track_name(anim, SYNC_TRACK):
        lib.remove_animation_sync_markers_by_track(anim, SYNC_TRACK)
    else:
        lib.add_animation_notify_track(anim, SYNC_TRACK)
    for side, name in (("l", "L"), ("r", "R")):
        strikes = foot_strikes(anim, side)
        for t in strikes:
            lib.add_animation_sync_marker(anim, name, t, SYNC_TRACK)
        log(f"{anim.get_name()}: {name} at {', '.join(f'{t:.2f}' for t in strikes)} s")
    unreal.EditorAssetLibrary.save_loaded_asset(anim, False)


def make_sample(anim, x, speed, rate):
    s = unreal.BlendSample()
    s.set_editor_property("animation", anim)
    s.set_editor_property("sample_value", unreal.Vector(x, speed, 0.0))
    s.set_editor_property("rate_scale", rate)
    return s


def build_blend_space(speeds):
    path = f"{OUT_DIR}/{BS_NAME}"
    bs = unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else None
    if not bs:
        factory = unreal.BlendSpaceFactoryNew()
        factory.set_editor_property("target_skeleton", unreal.load_asset(SKELETON))
        bs = unreal.AssetToolsHelpers.get_asset_tools().create_asset(BS_NAME, OUT_DIR, unreal.BlendSpace, factory)
    top = max(speeds.values())

    def axis(name, lo, hi, grid):
        p = unreal.BlendParameter()
        p.set_editor_property("display_name", name)
        p.set_editor_property("min", lo)
        p.set_editor_property("max", hi)
        p.set_editor_property("grid_num", grid)
        p.set_editor_property("snap_to_grid", False)
        p.set_editor_property("wrap_input", False)
        return p

    # Same axes as the template blend space, so the ABP's Direction / Speed inputs still fit.
    axes = [axis("Direction", -180.0, 180.0, 8), axis("Speed", 0.0, math.ceil(top / 50.0) * 50.0, 4)]

    # The hero turns to face where he runs, so Direction stays near 0; every gait is the same at all
    # directions (three columns keep the 2D triangulation valid). Leaning into turns: later milestone.
    samples = []
    idle = unreal.load_asset(f"{GASP}/{IDLE}")
    for x in (-180.0, 0.0, 180.0):
        samples.append(make_sample(idle, x, 0.0, 1.0))
    for clip, _prop in GAITS:
        anim = unreal.load_asset(f"{GASP}/{clip}")
        game_speed = speeds[clip]
        # The rate comes from how fast the clip carries a planted foot back, not from the root's travel: the
        # two differ by about one in a hundred, and it is the feet that have to match the ground.
        feet = stance_speed(anim)
        if not (0.9 * root_speed(anim) <= feet <= 1.1 * root_speed(anim)):
            unreal.log_warning(f"[VBLoco] {clip}: planted feet move at {feet:.0f} cm/s but the root at {root_speed(anim):.0f}; the root's speed is used")
            feet = root_speed(anim)
        rate = game_speed / feet
        if not (RATE_WARN[0] <= rate <= RATE_WARN[1]):
            unreal.log_warning(f"[VBLoco] {clip}: rate {rate:.2f} is outside {RATE_WARN}; change the game speed")
        log(f"{clip}: root {root_speed(anim):.1f} cm/s, planted feet carried back at {feet:.1f} cm/s, game {game_speed:.0f} cm/s, rate {rate:.4f}")
        for x in (-180.0, 0.0, 180.0):
            samples.append(make_sample(anim, x, game_speed, rate))

    added = unreal.BlendSpaceScriptingLibrary.setup(bs, axes, samples)
    if added == -1:
        raise RuntimeError("blend space setup refused")
    unreal.EditorAssetLibrary.save_loaded_asset(bs, False)
    log(f"{path}: {added} samples, speed axis 0-{axes[1].get_editor_property('max'):.0f}")
    return bs


def build_anim_blueprint(bs):
    if not unreal.EditorAssetLibrary.does_asset_exist(ABP_DST):
        unreal.EditorAssetLibrary.duplicate_asset(ABP_SRC, ABP_DST)
        log(f"copied {ABP_SRC} -> {ABP_DST}")
    abp = unreal.load_asset(ABP_DST)

    # Our C++ animation class becomes the blueprint's parent (the template's is the engine's plain one). The
    # graph and the template's own variables stay as they are; the parent adds the state the game publishes and
    # lays the weapon hand's grip over the pose (Source/Vaultborn/Animation/VBAnimInstance.h).
    parent = unreal.VBAnimInstance.static_class()
    current = unreal.BlueprintEditorLibrary.generated_class(abp)
    if current and unreal.MathLibrary.class_is_child_of(current, parent):
        log(f"{ABP_DST}: parent class is already {parent.get_name()}")
    else:
        if not unreal.BlueprintEditorLibrary.can_reparent_blueprint(abp, parent):
            raise RuntimeError(f"{ABP_DST} cannot take {parent.get_name()} as its parent class")
        unreal.BlueprintEditorLibrary.reparent_blueprint(abp, parent)
        current = unreal.BlueprintEditorLibrary.generated_class(abp)
        if not (current and unreal.MathLibrary.class_is_child_of(current, parent)):
            raise RuntimeError(f"{ABP_DST}: the parent class did not change to {parent.get_name()}")
        log(f"{ABP_DST}: parent class is now {parent.get_name()}")

    package = abp.get_outermost()
    swapped = 0
    for node in unreal.ObjectIterator(unreal.AnimGraphNode_BlendSpacePlayer):
        if node.get_outermost() != package:
            continue
        data = node.get_editor_property("node")
        current = data.get_editor_property("blend_space")
        current_path = current.get_path_name() if current else "None"
        if current_path.split(".")[0] in (OLD_BS, f"{OUT_DIR}/{BS_NAME}"):
            data.set_editor_property("blend_space", bs)
            node.set_editor_property("node", data)
            swapped += 1
        log(f"blend space player {node.get_name()}: {current_path} -> {data.get_editor_property('blend_space').get_path_name()}")
    if swapped == 0:
        raise RuntimeError("no blend space player using the template blend space found in " + ABP_DST)
    unreal.BlueprintEditorLibrary.compile_blueprint(abp)
    unreal.EditorAssetLibrary.save_loaded_asset(abp, False)
    log(f"{ABP_DST}: {swapped} blend space player(s) now use {BS_NAME}, compiled and saved")


def main():
    cmc = unreal.get_default_object(unreal.VBCharacterMovementComponent)
    speeds = {clip: float(cmc.get_editor_property(prop)) for clip, prop in GAITS}
    log(f"game speeds from C++: {speeds}")
    for clip, _prop in GAITS:
        anim = unreal.load_asset(f"{GASP}/{clip}")
        if USE_SYNC_MARKERS:
            add_sync_markers(anim)
        elif unreal.AnimationLibrary.is_valid_anim_notify_track_name(anim, SYNC_TRACK):
            unreal.AnimationLibrary.remove_animation_sync_markers_by_track(anim, SYNC_TRACK)
            unreal.AnimationLibrary.remove_animation_notify_track(anim, SYNC_TRACK)
            unreal.EditorAssetLibrary.save_loaded_asset(anim, False)
            log(f"{clip}: sync markers removed")
    bs = build_blend_space(speeds)
    build_anim_blueprint(bs)
    log("done")


main()
