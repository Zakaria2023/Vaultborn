"""Vaultborn - import the Game Animation Sample clips exported by gasp_export_anims.py.

Runs in the Vaultborn project, headless:

    UnrealEditor-Cmd.exe "<Vaultborn.uproject>" -ExecutePythonScript="<this file>" -unattended -nullrhi

Reads Art/Animations/GASP/clips.json and each FBX beside it, imports them as animation-only
assets on our hero's skeleton (UE5 mannequin) into /Game/Vaultborn/Animations/GASP, names them
AS_<clip> and keeps root motion enabled where the source had it. Gameplay ignores root motion
(decision D-014): enabled root motion here only locks the mesh to the capsule while the movement
component moves the capsule along the same path. Safe to re-run: existing assets are replaced.

After each import the clip's IK helper bones are baked (see bake_ik_bones): the Game Animation
Sample export carries no keys for ik_foot_l / ik_foot_r / ik_hand_*, and the mannequin's foot-IK
Control Rig places the feet on exactly those bones, so without the bake the legs stay pinned in
the reference pose under the body while everything else animates.
"""

import json
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "Art", "Animations", "GASP"))
DEST = "/Game/Vaultborn/Animations/GASP"
SKELETON = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"


# (source bone, IK helper bone). Two passes because ik_hand_l / ik_hand_r are children of
# ik_hand_gun: the modifier works out every pair from the pose as it was before the pass, so the
# parent has to be written first and the children in a later pass.
IK_BAKE_PASSES = [
    [("foot_l", "ik_foot_l"), ("foot_r", "ik_foot_r"), ("hand_r", "ik_hand_gun")],
    [("hand_l", "ik_hand_l"), ("hand_r", "ik_hand_r")],
]


def log(msg):
    unreal.log(f"[VBAnimImport] {msg}")


def bone_ref(name):
    ref = unreal.BoneReference()
    ref.set_editor_property("bone_name", name)
    return ref


def bake_ik_bones(anim):
    """Make the IK helper bones follow the real feet and hands on every key of the clip."""
    for pairs in IK_BAKE_PASSES:
        modifier = unreal.new_object(unreal.CopyBonesModifier)
        bone_pairs = []
        for source, target in pairs:
            pair = unreal.BoneReferencePair()
            pair.set_editor_property("source_bone", bone_ref(source))
            pair.set_editor_property("target_bone", bone_ref(target))
            bone_pairs.append(pair)
        modifier.set_editor_property("bone_pairs", bone_pairs)
        modifier.set_editor_property("bone_pose_space", unreal.AnimPoseSpaces.WORLD)
        modifier.on_apply(anim)


def ik_bake_error(anim):
    """Largest distance (cm) between ik_foot_l and foot_l over the clip; 0 when the bake worked."""
    tracks = [str(t) for t in unreal.AnimationLibrary.get_animation_track_names(anim)]
    if "ik_foot_l" not in tracks or "ik_foot_r" not in tracks:
        return None
    options = unreal.AnimPoseEvaluationOptions()
    worst = 0.0
    keys = unreal.AnimationLibrary.get_num_keys(anim)
    for key in range(0, keys, max(1, keys // 8)):
        pose = unreal.AnimPoseExtensions.get_anim_pose_at_frame(anim, key, options)
        for source, target in (("foot_l", "ik_foot_l"), ("foot_r", "ik_foot_r")):
            a = unreal.AnimPoseExtensions.get_bone_pose(pose, source, unreal.AnimPoseSpaces.WORLD)
            b = unreal.AnimPoseExtensions.get_bone_pose(pose, target, unreal.AnimPoseSpaces.WORLD)
            worst = max(worst, (a.translation - b.translation).length())
    return worst


def trim_held_frame(anim):
    """A loop exported as FBX comes back one frame longer, its last frame held (2.5333 s for a loop of 2.5 s):
    the pose would stand still for a thirtieth of a second every time the loop wraps round. Takes that frame
    off again when the last two keys of root, hips and both feet are the same. Returns True if it did."""
    lib = unreal.AnimationLibrary
    keys = lib.get_num_keys(anim)
    if keys < 4:
        return False
    for bone in ("root", "pelvis", "foot_l", "foot_r", "hand_r"):
        a = lib.get_bone_pose_for_frame(anim, bone, keys - 1, False)
        b = lib.get_bone_pose_for_frame(anim, bone, keys - 2, False)
        turned = abs(a.rotation.x * b.rotation.x + a.rotation.y * b.rotation.y + a.rotation.z * b.rotation.z
                     + a.rotation.w * b.rotation.w)
        if (a.translation - b.translation).length() > 1e-3 or abs(turned - 1.0) > 1e-6:
            return False
    controller = anim.get_editor_property("controller")
    if controller is None:
        unreal.log_warning(f"[VBAnimImport] {anim.get_name()}: held last frame found but the clip cannot be edited (no controller)")
        return False
    frames = keys - 1
    controller.resize_number_of_frames(unreal.FrameNumber(frames - 1), unreal.FrameNumber(frames - 1),
                                       unreal.FrameNumber(frames), False)
    return lib.get_num_keys(anim) == keys - 1


def asset_name(clip):
    # M_Neutral_Traversal_Vault_... -> AS_Neutral_Traversal_Vault_...
    return "AS_" + (clip[2:] if clip.startswith("M_") else clip)


def import_clip(clip, skeleton):
    options = unreal.FbxImportUI()
    options.import_mesh = False
    options.import_as_skeletal = True
    options.import_animations = True
    options.import_materials = False
    options.import_textures = False
    options.mesh_type_to_import = unreal.FBXImportType.FBXIT_ANIMATION
    options.skeleton = skeleton
    # Animation length defaults to the exported time range, which is what we want.
    anim_data = options.anim_sequence_import_data
    anim_data.set_editor_property("import_custom_attribute", True)
    anim_data.set_editor_property("remove_redundant_keys", False)

    task = unreal.AssetImportTask()
    task.filename = os.path.join(SRC_DIR, f"{clip}.fbx")
    task.destination_path = DEST
    task.destination_name = asset_name(clip)
    task.options = options
    task.automated = True
    task.replace_existing = True
    task.save = False
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    # Find what was created (importers may change the name); keep only AnimSequences.
    for path in task.imported_object_paths:
        obj = unreal.load_asset(path)
        if isinstance(obj, unreal.AnimSequence):
            return obj
    return None


def main():
    with open(os.path.join(SRC_DIR, "clips.json"), encoding="utf-8") as f:
        clips = json.load(f)
    skeleton = unreal.load_asset(SKELETON)
    if not skeleton:
        unreal.log_error(f"[VBAnimImport] skeleton not found: {SKELETON}")
        return

    # VB_GASP_SINCE=2026-12-25: only the clips converted on or after that day are imported (the others stay as
    # they are in the project). Without it every listed clip is imported again.
    since = os.environ.get("VB_GASP_SINCE", "")
    done = skipped = 0
    for clip, info in clips.items():
        if not info.get("exported"):
            continue
        if since and str(info.get("converted", "")) < since:
            skipped += 1
            continue
        anim = import_clip(clip, skeleton)
        if not anim:
            unreal.log_error(f"[VBAnimImport] import failed: {clip}")
            continue
        wanted = asset_name(clip)
        if anim.get_name() != wanted:
            unreal.EditorAssetLibrary.rename_asset(anim.get_path_name(), f"{DEST}/{wanted}")
            anim = unreal.load_asset(f"{DEST}/{wanted}")
        # Always on, whatever the sample's recording says: the game moves him, a clip only shows his body
        # (D-014). With it off the root's travel stays in the pose and he leaves his own capsule (the landing
        # roll did, by seven metres).
        anim.set_editor_property("enable_root_motion", True)
        trimmed = "_Loop" in clip and trim_held_frame(anim)
        bake_ik_bones(anim)
        error = ik_bake_error(anim)
        if error is None or error > 0.5:
            unreal.log_error(f"[VBAnimImport] IK bone bake failed on {wanted}: error {error}")
        unreal.EditorAssetLibrary.save_loaded_asset(anim, False)
        done += 1
        log(f"{wanted}: {anim.get_play_length():.4f} s{' (held last frame taken off)' if trimmed else ''}, "
            f"plays in place (in the sample: root motion {info.get('root_motion')}), IK bones baked (error {error if error is None else round(error, 3)} cm)")
    log(f"done: {done}/{len(clips)} clips in {DEST}" + (f"; {skipped} older ones left as they are" if skipped else ""))


main()
