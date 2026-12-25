"""Vaultborn - export chosen animations from Epic's Game Animation Sample (GASP) as FBX.

Runs INSIDE the Game Animation Sample project (not Vaultborn), headless:

    UnrealEditor-Cmd.exe "<GameAnimationSample.uproject>" -ExecutePythonScript="<this file>" -unattended -nullrhi

What it does:
  1. Retargets each clip in CLIPS from the sample's UEFN mannequin to the UE5 mannequin (our hero's
     skeleton) with the sample's own retargeter, RTG_UEFN_to_UE5_Mannequin.
  2. Exports the retargeted copies as FBX into Vaultborn's Art/Animations/GASP/ folder.
  3. Writes Art/Animations/GASP/clips.json: length and root-motion travel of each clip, so gameplay
     paths can be matched to the animation.

Nothing is saved into the sample project: the retargeted copies live in memory only and are
discarded when the editor quits. Vaultborn then imports the FBX files (Tools/Unreal/import_gasp_anims.py).

Run it through the memory guard:

    Tools\\Run\\run_cmdlet_py.ps1 -Project "<GameAnimationSample.uproject>" -Script <this file> -Log vb_gasp_export.log

The feet follow the scaled legs (2026-12-25). The sample's retargeter scales the hips' and the root's travel to
the size of our mannequin (1.033 times as far) and then, in its step "Blend To Source", puts the feet back where
the recording has them. For the sample's own use (the two mannequins move as one) that is right; in an exported
clip it leaves the feet behind the body, a little more with every centimetre travelled: the jog loop's feet
ended 41.3 cm behind where they began, and snapped forward when the loop wrapped round (measured with
gasp_retarget_probe.py; with the step off, hips and both ankles close to 0.00 cm). So the clips in
FEET_FOLLOW_LEGS are converted with that step switched off, in memory only.

The climbing and vaulting clips are left as they were exported the first time (their start times and hand
positions were tuned by eye on those files): they are only converted again when VB_GASP_TRAVERSAL=1 is set.
"""

import json
import os

import unreal

import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
RUN_STAMP = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
OUT_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "Art", "Animations", "GASP"))

ANIM_ROOT = "/Game/Characters/UEFN_Mannequin/Animations"
SOURCE_MESH = "/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin"
TARGET_MESH = "/Game/Characters/UE5_Mannequins/Meshes/SKM_Manny_Simple"
RETARGETER = "/Game/Characters/UE5_Mannequins/Rigs/RTG_UEFN_to_UE5_Mannequin"
TEMP_PATH = "/Game/VaultbornExport_Temp"

# Clip (relative to ANIM_ROOT) -> what Vaultborn uses it for.
CLIPS = {
    "Traversal/Vault/M_Neutral_Traversal_Vault_1_0_run_F_Lfoot": "vault (running)",
    "Traversal/Vault/M_Neutral_Traversal_Vault_1_0_stand_F_Lfoot": "vault (standing)",
    "Traversal/Hurdle/M_Neutral_Traversal_Hurdle_1_0_run_F_Lfoot": "hurdle a low wall (running)",
    "Traversal/Mantle/M_Neutral_Traversal_Mantle_1_0_run_F_Lfoot": "climb onto ~1 m (running)",
    "Traversal/Mantle/M_Neutral_Traversal_Mantle_1_0_stand_F_Lfoot": "climb onto ~1 m (standing)",
    "Traversal/Climb/M_Neutral_Traversal_Climb_Start_2_5_run_F_Lfoot": "climb onto ~2.5 m (running)",
    "Traversal/Climb/M_Neutral_Traversal_Climb_Start_2_5_stand_F_Lfoot": "climb onto ~2.5 m (standing)",
    "Traversal/Catch/Cliff/M_Neutral_Traversal_Catch_Cliff_high_stand": "catch a high edge",
    "Jump/M_Neutral_Jump_F_Start_Run_Lfoot": "jump take-off (running)",
    "Jump/M_Neutral_Jump_F_Start_Stand_Lfoot": "jump take-off (standing)",
    "Jump/M_Neutral_Jump_Loop_Fall": "falling loop",
    "Jump/M_Neutral_Jump_F_Land_Run_Light_Lfoot": "land (running)",
    "Jump/M_Neutral_Jump_F_Land_Stand_Light_Lfoot": "land (standing)",
    "Jump/M_Neutral_Jump_F_Land_Roll_Lfoot": "land with a roll (high fall)",
    # Ground locomotion (P3b): the blend space BS_VB_Locomotion is built from these loops.
    "Idle/M_Neutral_Stand_Idle_Loop": "idle",
    "Walk/M_Neutral_Walk_Loop_F": "walk loop",
    "Walk/M_Neutral_Walk_Loop_F_L_20": "walk loop curving left (lean)",
    "Walk/M_Neutral_Walk_Loop_F_R_20": "walk loop curving right (lean)",
    "Run/M_Neutral_Run_Loop_F": "jog loop",
    "Run/M_Neutral_Run_Loop_F_L_20": "jog loop curving left (lean)",
    "Run/M_Neutral_Run_Loop_F_R_20": "jog loop curving right (lean)",
    "Sprint/M_Neutral_Sprint_Loop_F": "sprint loop",
    "Sprint/M_Neutral_Sprint_Loop_F_L_20": "sprint loop curving left (lean)",
    "Sprint/M_Neutral_Sprint_Loop_F_R_20": "sprint loop curving right (lean)",
    "Sprint/M_Neutral_Sprint_Start_F_Lfoot": "sprint start (later milestone)",
    "Sprint/M_Neutral_Sprint_Stop_F_Lfoot": "sprint stop (later milestone)",
    "Run/M_Neutral_Run_Stop_F_Lfoot": "jog stop (later milestone)",
    # Second batch (2026-12-25, brief "Locomotion completion"): the jog's own start, the right-foot variants,
    # turns on the run by 90 and 180 degrees, starts that turn first, heavy landings.
    "Run/M_Neutral_Run_Start_F_Lfoot": "jog start, left foot",
    "Run/M_Neutral_Run_Start_F_Rfoot": "jog start, right foot",
    "Run/M_Neutral_Run_Stop_F_Rfoot": "jog stop, right foot",
    "Sprint/M_Neutral_Sprint_Start_F_Rfoot": "sprint start, right foot",
    "Sprint/M_Neutral_Sprint_Stop_F_Rfoot": "sprint stop, right foot",
    "Run/M_Neutral_Run_Turn_L_090_Lfoot": "jog, turn 90 left",
    "Run/M_Neutral_Run_Turn_L_090_Rfoot": "jog, turn 90 left",
    "Run/M_Neutral_Run_Turn_R_090_Lfoot": "jog, turn 90 right",
    "Run/M_Neutral_Run_Turn_R_090_Rfoot": "jog, turn 90 right",
    "Run/M_Neutral_Run_Turn_L_180_Lfoot": "jog, turn back over the left",
    "Run/M_Neutral_Run_Turn_L_180_Rfoot": "jog, turn back over the left",
    "Run/M_Neutral_Run_Turn_R_180_Lfoot": "jog, turn back over the right",
    "Run/M_Neutral_Run_Turn_R_180_Rfoot": "jog, turn back over the right",
    "Sprint/M_Neutral_Sprint_Turn_L_090_Lfoot": "sprint, turn 90 left",
    "Sprint/M_Neutral_Sprint_Turn_L_090_Rfoot": "sprint, turn 90 left",
    "Sprint/M_Neutral_Sprint_Turn_R_090_Lfoot": "sprint, turn 90 right",
    "Sprint/M_Neutral_Sprint_Turn_R_090_Rfoot": "sprint, turn 90 right",
    "Sprint/M_Neutral_Sprint_Turn_L_180_Lfoot": "sprint, turn back over the left",
    "Sprint/M_Neutral_Sprint_Turn_L_180_Rfoot": "sprint, turn back over the left",
    "Sprint/M_Neutral_Sprint_Turn_R_180_Lfoot": "sprint, turn back over the right",
    "Sprint/M_Neutral_Sprint_Turn_R_180_Rfoot": "sprint, turn back over the right",
    "Run/M_Neutral_Run_Reface_Start_F_L_090": "jog start that turns 90 left first",
    "Run/M_Neutral_Run_Reface_Start_F_R_090": "jog start that turns 90 right first",
    "Run/M_Neutral_Run_Reface_Start_F_L_180": "jog start that turns back over the left first",
    "Run/M_Neutral_Run_Reface_Start_F_R_180": "jog start that turns back over the right first",
    "Sprint/M_Neutral_Sprint_Reface_Start_F_L_090": "sprint start that turns 90 left first",
    "Sprint/M_Neutral_Sprint_Reface_Start_F_R_090": "sprint start that turns 90 right first",
    "Sprint/M_Neutral_Sprint_Reface_Start_F_L_180": "sprint start that turns back over the left first",
    "Sprint/M_Neutral_Sprint_Reface_Start_F_R_180": "sprint start that turns back over the right first",
    "Jump/M_Neutral_Jump_F_Start_Run_Rfoot": "jump take-off (running), right foot",
    "Jump/M_Neutral_Jump_F_Land_Stand_Heavy_Lfoot": "hard landing on the spot",
    "Jump/M_Neutral_Jump_F_Land_Run_Heavy_Lfoot": "hard landing at a run",
}


TRAVERSAL = [rel for rel in CLIPS if rel.startswith("Traversal/")]
# Everything that walks, runs, jumps or lands: converted with the retargeter's "Blend To Source" step off.
FEET_FOLLOW_LEGS = [rel for rel in CLIPS if rel not in TRAVERSAL]


def log(msg):
    unreal.log(f"[VBExport] {msg}")


def blend_to_source_steps(controller):
    """Indices of the retargeter's enabled 'Blend To Source' steps."""
    out = []
    for index in range(controller.get_num_retarget_ops()):
        op = controller.get_op_controller(index)
        if isinstance(op, unreal.IKRetargetBlendToSourceController) and controller.get_retarget_op_enabled(index):
            out.append(index)
    return out


def loop_ends(anim):
    """How far apart (cm) the hips and the two ankles are at a clip's two ends, as seen from its root."""
    compose = unreal.MathLibrary.compose_transforms
    length = anim.get_play_length()
    worst = 0.0
    for chain in (["pelvis"], ["pelvis", "thigh_l", "calf_l", "foot_l"], ["pelvis", "thigh_r", "calf_r", "foot_r"]):
        ends = []
        for t in (0.0, length):
            pose = None
            for bone in chain:
                local = unreal.AnimationLibrary.get_bone_pose_for_time(anim, bone, t, False)
                pose = local if pose is None else compose(local, pose)
            ends.append(pose.translation)
        worst = max(worst, (ends[1] - ends[0]).length())
    return worst


def root_travel(anim):
    """Root bone translation from the first to the last frame (cm), i.e. how far the clip moves."""
    try:
        length = anim.get_play_length()
        start = unreal.AnimationLibrary.get_bone_pose_for_time(anim, "root", 0.0, False)
        end = unreal.AnimationLibrary.get_bone_pose_for_time(anim, "root", length, False)
        d = end.translation - start.translation
        return [round(d.x, 1), round(d.y, 1), round(d.z, 1)]
    except Exception as exc:  # the API name differs between versions; the number is a convenience only
        log(f"root travel unavailable for {anim.get_name()}: {exc}")
        return None


def root_turn(anim):
    """How far the root turns about the vertical from the first to the last frame (degrees, + = to his right)."""
    try:
        length = anim.get_play_length()
        start = unreal.AnimationLibrary.get_bone_pose_for_time(anim, "root", 0.0, False)
        end = unreal.AnimationLibrary.get_bone_pose_for_time(anim, "root", length, False)
        turn = end.rotation.rotator().yaw - start.rotation.rotator().yaw
        return round((turn + 180.0) % 360.0 - 180.0, 1)
    except Exception as exc:
        log(f"root turn unavailable for {anim.get_name()}: {exc}")
        return None


def retarget(rels, feet_follow_legs):
    assets = []
    for rel in rels:
        data = unreal.EditorAssetLibrary.find_asset_data(f"{ANIM_ROOT}/{rel}")
        if not data.is_valid():
            unreal.log_error(f"[VBExport] missing clip {rel}")
            continue
        assets.append(data)
    if not assets:
        return []
    retargeter = unreal.load_asset(RETARGETER)
    controller = unreal.IKRetargeterController.get_controller(retargeter)
    off = blend_to_source_steps(controller) if feet_follow_legs else []
    if feet_follow_legs and not off:
        raise RuntimeError("the retargeter has no enabled 'Blend To Source' step: check it before exporting")
    for index in off:
        controller.set_retarget_op_enabled(index, False)
    try:
        inputs = unreal.IKRetargetBatchOperationInputs()
        inputs.assets_to_retarget = assets
        inputs.source_mesh = unreal.load_asset(SOURCE_MESH)
        inputs.target_mesh = unreal.load_asset(TARGET_MESH)
        inputs.ik_retarget_asset = retargeter
        inputs.target_path = TEMP_PATH
        inputs.include_referenced_assets = False
        inputs.overwrite_existing_files = True
        results = unreal.IKRetargetBatchOperation.run_batch_retarget(inputs)
    finally:
        for index in off:       # as it was; the asset is not saved either way
            controller.set_retarget_op_enabled(index, True)
    log(f"retargeted {len(results)} of {len(assets)} clips"
        + (f" with 'Blend To Source' (step {off}) switched off: the feet follow the scaled legs" if off else " as the retargeter is"))
    return list(results)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    json_path = os.path.join(OUT_DIR, "clips.json")
    info = {}
    if os.path.exists(json_path):       # clips not converted in this run keep their entries
        with open(json_path, encoding="utf-8") as f:
            info = json.load(f)
    wanted = FEET_FOLLOW_LEGS
    if os.environ.get("VB_GASP_ONLY_NEW") == "1":
        # Only the clips that have no exported file yet: the others are not converted (and not imported) again.
        wanted = [rel for rel in FEET_FOLLOW_LEGS
                  if not (info.get(rel.rsplit("/", 1)[-1], {}).get("exported")
                          and os.path.exists(os.path.join(OUT_DIR, rel.rsplit("/", 1)[-1] + ".fbx")))]
        log(f"VB_GASP_ONLY_NEW=1: {len(wanted)} of {len(FEET_FOLLOW_LEGS)} clips have no exported file yet")
    results = retarget(wanted, True)
    refit = {data.get_asset().get_name() for data in results if data.get_asset()}
    if os.environ.get("VB_GASP_TRAVERSAL") == "1":
        results += retarget(TRAVERSAL, False)
    else:
        log(f"{len(TRAVERSAL)} climbing and vaulting clips left as exported before (VB_GASP_TRAVERSAL=1 converts them again)")

    exported = 0
    for data in results:
        anim = data.get_asset()
        if not isinstance(anim, unreal.AnimSequence):
            continue
        name = anim.get_name()
        task = unreal.AssetExportTask()
        task.object = anim
        task.filename = os.path.join(OUT_DIR, f"{name}.fbx")
        task.exporter = unreal.AnimSequenceExporterFBX()
        options = unreal.FbxExportOption()
        options.export_preview_mesh = False
        options.export_morph_targets = False
        task.options = options
        task.automated = True
        task.prompt = False
        task.replace_identical = True
        ok = unreal.Exporter.run_asset_export_task(task)
        source_rel = next((r for r in CLIPS if r.endswith(name)), name)
        info[name] = {
            "use": CLIPS.get(source_rel, ""),
            "source": f"{ANIM_ROOT}/{source_rel}",
            "length_s": round(anim.get_play_length(), 3),
            "root_motion": bool(anim.get_editor_property("enable_root_motion")),
            "root_travel_cm": root_travel(anim),
            "root_turn_deg": root_turn(anim),
            "exported": bool(ok),
            "feet_follow_legs": name in refit,
            "converted": RUN_STAMP,
        }
        exported += 1 if ok else 0
        ends = ""
        if "_Loop" in name:
            apart = loop_ends(anim)
            info[name]["loop_ends_apart_cm"] = round(apart, 2)
            ends = f", its two ends {apart:.2f} cm apart"
            if apart > 1.0:
                unreal.log_error(f"[VBExport] {name} does not close: hips or ankles are {apart:.1f} cm apart at its two ends")
        log(f"{'exported' if ok else 'FAILED'} {name} ({info[name]['length_s']} s, root travels {info[name]['root_travel_cm']}, turns {info[name]['root_turn_deg']} deg{ends})")

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(info, f, indent=2)
    log(f"done: {exported} FBX files written in this run, {sum(1 for v in info.values() if v['exported'])} listed in {json_path}")


main()
