"""Vaultborn - write the hero skeleton's reference pose to JSON for the Blender blockout scripts.

Runs in the Vaultborn project, headless:

    UnrealEditor-Cmd.exe "<Vaultborn.uproject>" -ExecutePythonScript="<this file>" -unattended -nullrhi

Output: Art/Characters/Ren/mannequin_ref_pose.json
    { "<bone>": {"pos": [x, y, z], "x": [..], "y": [..], "z": [..]}, ... }
positions in centimetres and bone axes as unit vectors, both in the mesh's own space
(the mannequin faces +Y, Z is up, the origin is between the feet).
Tools/Blender/build_ren_costume_blockout.py reads it so costume pieces fit the real body.
"""

import json
import os

import unreal

SKELETON = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "Art", "Characters", "Ren", "mannequin_ref_pose.json"))


def vec(v):
    return [round(v.x, 3), round(v.y, 3), round(v.z, 3)]


def main():
    skeleton = unreal.load_asset(SKELETON)
    pose = unreal.AnimPoseExtensions.get_reference_pose(skeleton)
    bones = unreal.AnimPoseExtensions.get_bone_names(pose)
    data = {}
    for bone in bones:
        t = unreal.AnimPoseExtensions.get_ref_bone_pose(pose, bone, unreal.AnimPoseSpaces.WORLD)
        rot = t.rotation
        data[str(bone)] = {
            "pos": vec(t.translation),
            "x": vec(rot.get_axis_x()),
            "y": vec(rot.get_axis_y()),
            "z": vec(rot.get_axis_z()),
        }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    unreal.log(f"[VBRefPose] {len(data)} bones -> {OUT}")


main()
