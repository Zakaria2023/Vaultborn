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
"""

import json
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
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
}


def log(msg):
    unreal.log(f"[VBExport] {msg}")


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


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    assets = []
    for rel in CLIPS:
        data = unreal.EditorAssetLibrary.find_asset_data(f"{ANIM_ROOT}/{rel}")
        if not data.is_valid():
            unreal.log_error(f"[VBExport] missing clip {rel}")
            continue
        assets.append(data)
    log(f"retargeting {len(assets)} clips")

    inputs = unreal.IKRetargetBatchOperationInputs()
    inputs.assets_to_retarget = assets
    inputs.source_mesh = unreal.load_asset(SOURCE_MESH)
    inputs.target_mesh = unreal.load_asset(TARGET_MESH)
    inputs.ik_retarget_asset = unreal.load_asset(RETARGETER)
    inputs.target_path = TEMP_PATH
    inputs.include_referenced_assets = False
    inputs.overwrite_existing_files = True
    results = unreal.IKRetargetBatchOperation.run_batch_retarget(inputs)
    log(f"retargeted {len(results)} clips")

    info = {}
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
            "exported": bool(ok),
        }
        log(f"{'exported' if ok else 'FAILED'} {name} ({info[name]['length_s']} s)")

    with open(os.path.join(OUT_DIR, "clips.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=2)
    log(f"done: {sum(1 for v in info.values() if v['exported'])} FBX files in {OUT_DIR}")


main()
