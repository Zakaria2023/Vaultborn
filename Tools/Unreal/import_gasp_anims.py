"""Vaultborn - import the Game Animation Sample clips exported by gasp_export_anims.py.

Runs in the Vaultborn project, headless:

    UnrealEditor-Cmd.exe "<Vaultborn.uproject>" -ExecutePythonScript="<this file>" -unattended -nullrhi

Reads Art/Animations/GASP/clips.json and each FBX beside it, imports them as animation-only
assets on our hero's skeleton (UE5 mannequin) into /Game/Vaultborn/Animations/GASP, names them
AS_<clip> and keeps root motion enabled where the source had it. Gameplay ignores root motion
(decision D-014): enabled root motion here only locks the mesh to the capsule while the movement
component moves the capsule along the same path. Safe to re-run: existing assets are replaced.
"""

import json
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "Art", "Animations", "GASP"))
DEST = "/Game/Vaultborn/Animations/GASP"
SKELETON = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"


def log(msg):
    unreal.log(f"[VBAnimImport] {msg}")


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

    done = 0
    for clip, info in clips.items():
        if not info.get("exported"):
            continue
        anim = import_clip(clip, skeleton)
        if not anim:
            unreal.log_error(f"[VBAnimImport] import failed: {clip}")
            continue
        wanted = asset_name(clip)
        if anim.get_name() != wanted:
            unreal.EditorAssetLibrary.rename_asset(anim.get_path_name(), f"{DEST}/{wanted}")
            anim = unreal.load_asset(f"{DEST}/{wanted}")
        anim.set_editor_property("enable_root_motion", bool(info.get("root_motion")))
        unreal.EditorAssetLibrary.save_loaded_asset(anim, False)
        done += 1
        log(f"{wanted}: {anim.get_play_length():.3f} s, root motion {info.get('root_motion')}")
    log(f"done: {done}/{len(clips)} clips in {DEST}")


main()
