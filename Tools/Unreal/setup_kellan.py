"""Vaultborn - makes the MetaHuman "Kellan" the hero's visible body.

Kellan comes from Epic's Game Animation Sample (copied in by Tools/Unreal/gasp_migrate_kellan.py, which also
wrote Art/Characters/Kellan/kellan_manifest.json: the parts of his Blueprint). He is a realistic stand-in
until Ren's own MetaHuman exists (Docs/CHARACTER_DESIGN.md section 11).

Creates:
  /Game/Vaultborn/Characters/Kellan/DA_Kellan_Look   body, face, clothes, hair (UVBBodyLook)
  /Game/Vaultborn/Characters/Ren/DA_Hero_Carried     what he carries: the placeholder sword on the back (UVBAttachmentSet)

Run headless, with the editor and the game closed:
  UnrealEditor-Cmd.exe Vaultborn.uproject -ExecutePythonScript="Tools/Unreal/setup_kellan.py" -unattended -nosplash -nullrhi
"""

import json
import os

import unreal

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
MANIFEST = os.path.join(PROJECT_DIR, "Art", "Characters", "Kellan", "kellan_manifest.json")
LOOK_DST = "/Game/Vaultborn/Characters/Kellan"
CARRIED_DST = "/Game/Vaultborn/Characters/Ren"
SWORD_ON_BACK = "/Game/Vaultborn/Characters/Ren/Blockout/SM_Ren_SwordOnBack"
SWORD_BONE = "spine_05"
MANNEQUIN = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"

asset_lib = unreal.EditorAssetLibrary


def log(msg):
    unreal.log(f"[VBKellan] {msg}")


def load(path, cls):
    """Loads 'path' (object path or package path) and checks its class."""
    if not path:
        return None
    asset = unreal.load_asset(path)
    if not isinstance(asset, cls):
        unreal.log_error(f"[VBKellan] {path} is not a {cls.__name__} (got {type(asset).__name__})")
        return None
    return asset


def data_asset(name, folder, cls):
    path = f"{folder}/{name}"
    if asset_lib.does_asset_exist(path):
        return asset_lib.load_asset(path)
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", cls)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, cls, factory)


def main():
    with open(MANIFEST, encoding="utf-8") as f:
        components = {c["name"].replace("_GEN_VARIABLE", ""): c for c in json.load(f)["components"]}

    def mesh_of(part):
        return load(components.get(part, {}).get("skeletal_mesh_asset"), unreal.SkeletalMesh)

    def materials_of(part):
        """The materials the sample's Blueprint puts on this part, by slot (None keeps the asset's own)."""
        paths = components.get(part, {}).get("override_materials", [])
        return [load(path, unreal.MaterialInterface) if path else None for path in paths]

    def skinned(part):
        entry = unreal.VBSkinnedPart()
        entry.set_editor_property("mesh", mesh_of(part))
        entry.set_editor_property("materials", materials_of(part))
        return entry

    look = data_asset("DA_Kellan_Look", LOOK_DST, unreal.VBBodyLook)
    look.set_editor_property("body", skinned("Body"))
    look.set_editor_property("face", skinned("Face"))
    look.set_editor_property("clothes", [skinned(part) for part in ("Torso", "Legs", "Feet") if mesh_of(part)])
    grooms = []
    for name, comp in components.items():
        if comp["class"] != "GroomComponent" or not comp.get("groom_asset"):
            continue    # BP_Kellan has empty Fuzz and Beard slots
        entry = unreal.VBGroom()
        entry.set_editor_property("groom", load(comp["groom_asset"], unreal.GroomAsset))
        entry.set_editor_property("binding", load(comp.get("binding_asset"), unreal.GroomBindingAsset))
        entry.set_editor_property("materials", materials_of(name))
        grooms.append(entry)
        log(f"groom {name}: {comp['groom_asset'].rsplit('.', 1)[-1]}, {len(materials_of(name))} material(s)")
    look.set_editor_property("grooms", grooms)
    asset_lib.save_loaded_asset(look, False)
    parts = [look.get_editor_property("body"), look.get_editor_property("face")] + list(look.get_editor_property("clothes"))
    log(f"{LOOK_DST}/DA_Kellan_Look: {sum(1 for p in parts if p.get_editor_property('mesh'))} skinned parts with "
        f"{sum(len([m for m in p.get_editor_property('materials') if m]) for p in parts)} material(s), {len(grooms)} grooms")

    # Do the parts share the mannequin's bone names and proportions? (They follow the mannequin bone by bone.)
    def ref_pose(mesh):
        return unreal.AnimPoseExtensions.get_reference_pose(mesh.get_editor_property("skeleton"))

    def bone_names(pose):
        return {str(n) for n in unreal.AnimPoseExtensions.get_bone_names(pose)}

    mannequin = load(MANNEQUIN, unreal.SkeletalMesh)
    if mannequin:
        driver_pose = ref_pose(mannequin)
        driver = bone_names(driver_pose)
        for part in ("Body", "Face", "Torso", "Legs", "Feet"):
            mesh = mesh_of(part)
            if not mesh:
                continue
            pose = ref_pose(mesh)
            names = bone_names(pose)
            log(f"{part}: {len(names)} bones, {len(names & driver)} shared with the mannequin ({len(driver)})")
            if part != "Body":
                continue
            worst = (0.0, "")
            for bone in sorted(names & driver):
                mine = unreal.AnimPoseExtensions.get_ref_bone_pose(pose, bone, unreal.AnimPoseSpaces.WORLD).translation
                theirs = unreal.AnimPoseExtensions.get_ref_bone_pose(driver_pose, bone, unreal.AnimPoseSpaces.WORLD).translation
                worst = max(worst, ((mine - theirs).length(), bone))
            log(f"Body vs mannequin reference pose: largest bone offset {worst[0]:.2f} cm ({worst[1]})")

    carried = data_asset("DA_Hero_Carried", CARRIED_DST, unreal.VBAttachmentSet)
    sword = load(SWORD_ON_BACK, unreal.StaticMesh)
    pieces = []
    if sword:
        piece = unreal.VBAttachment()
        piece.set_editor_property("mesh", sword)
        piece.set_editor_property("bone", SWORD_BONE)
        pieces.append(piece)
    carried.set_editor_property("pieces", pieces)
    asset_lib.save_loaded_asset(carried, False)
    log(f"{CARRIED_DST}/DA_Hero_Carried: {len(pieces)} piece(s)")
    log("done")


main()
