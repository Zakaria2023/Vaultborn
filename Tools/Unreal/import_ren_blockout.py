"""Vaultborn - import Ren's costume blockout and the Oathsplitter sabres, and write the attachment set.

Runs in the Vaultborn project, headless (after Tools/Blender/build_ren_blockout.py):

    UnrealEditor-Cmd.exe "<Vaultborn.uproject>" -ExecutePythonScript="<this file>" -unattended -nullrhi

What it does (safe to re-run; it only writes Vaultborn's own assets):
  1. Imports Art/Weapons/Oathsplitter/SM_OathsplitterSabre_*.fbx to /Game/Vaultborn/Weapons/Oathsplitter
     (weapon-space meshes with BladeBase / BladeTip sockets, for the hands later).
  2. Imports Art/Characters/Ren/SM_Ren_*.fbx to /Game/Vaultborn/Characters/Ren/Blockout.
  3. Creates M_Ren_Proxy_Body (charcoal cloth, usable on skeletal meshes) for the body under the pieces.
  4. Writes /Game/Vaultborn/Characters/Ren/DA_Ren_Blockout (UVBAttachmentSet): each piece and its bone,
     from Art/Characters/Ren/ren_blockout.json. AVBCharacter loads that asset and wears it.
"""

import json
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.normpath(os.path.join(HERE, "..", "..", "Art"))
SWORD_SRC = os.path.join(ART, "Weapons", "Oathsplitter")
REN_SRC = os.path.join(ART, "Characters", "Ren")
SWORD_DST = "/Game/Vaultborn/Weapons/Oathsplitter"
REN_DST = "/Game/Vaultborn/Characters/Ren"
PIECE_DST = REN_DST + "/Blockout"
SABRES = ["SM_OathsplitterSabre_Spine", "SM_OathsplitterSabre_Edge", "SM_Oathsplitter_Greatsword"]

asset_lib = unreal.EditorAssetLibrary
mat_lib = unreal.MaterialEditingLibrary


def log(msg):
    unreal.log(f"[VBRen] {msg}")


def import_meshes(names, src_dir, dst):
    tasks = []
    for name in names:
        fbx = os.path.join(src_dir, name + ".fbx")
        if not os.path.isfile(fbx):
            unreal.log_error(f"[VBRen] missing {fbx} - run Tools/Blender/build_ren_blockout.py first")
            continue
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", fbx)
        task.set_editor_property("destination_path", dst)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", True)
        tasks.append(task)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    meshes = {}
    for name in names:
        mesh = asset_lib.load_asset(f"{dst}/{name}") if asset_lib.does_asset_exist(f"{dst}/{name}") else None
        if not isinstance(mesh, unreal.StaticMesh):
            unreal.log_error(f"[VBRen] no static mesh {dst}/{name} after import")
            continue
        meshes[name] = mesh
        box = mesh.get_bounding_box()
        log(f"{name}: min {box.min.x:.0f},{box.min.y:.0f},{box.min.z:.0f}  max {box.max.x:.0f},{box.max.y:.0f},{box.max.z:.0f}")
    return meshes


def make_body_material():
    path = f"{REN_DST}/M_Ren_Proxy_Body"
    if asset_lib.does_asset_exist(path):
        return asset_lib.load_asset(path)
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "M_Ren_Proxy_Body", REN_DST, unreal.Material, unreal.MaterialFactoryNew())
    color = mat_lib.create_material_expression(material, unreal.MaterialExpressionConstant3Vector, -350, 0)
    color.set_editor_property("constant", unreal.LinearColor(0.020, 0.020, 0.025, 1.0))    # charcoal (CHARACTER_DESIGN section 8)
    mat_lib.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = mat_lib.create_material_expression(material, unreal.MaterialExpressionConstant, -350, 200)
    rough.set_editor_property("r", 0.85)
    mat_lib.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mat_lib.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, True)    # the body is a skeletal mesh
    try:
        mat_lib.recompile_material(material)
    except RuntimeError:
        pass    # headless (-nullrhi) editors cannot compile; the material compiles when the game loads it
    asset_lib.save_loaded_asset(material, False)
    log(f"created {path}")
    return material


def main():
    import_meshes(SABRES, SWORD_SRC, SWORD_DST)
    with open(os.path.join(REN_SRC, "ren_blockout.json"), encoding="utf-8") as f:
        manifest = json.load(f)["pieces"]
    meshes = import_meshes([p["mesh"] for p in manifest], REN_SRC, PIECE_DST)

    # What the importer made of the Blender materials (a glowing one must stay glowing).
    for path in asset_lib.list_assets(PIECE_DST, recursive=False, include_folder=False):
        asset = asset_lib.load_asset(path)
        if isinstance(asset, unreal.MaterialInterface):
            log(f"material {asset.get_name()}: {type(asset).__name__}")

    body_material = make_body_material()
    path = f"{REN_DST}/DA_Ren_Blockout"
    if asset_lib.does_asset_exist(path):
        data = asset_lib.load_asset(path)
    else:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.VBAttachmentSet)
        data = unreal.AssetToolsHelpers.get_asset_tools().create_asset("DA_Ren_Blockout", REN_DST, unreal.VBAttachmentSet, factory)
    pieces = []
    for entry in manifest:
        mesh = meshes.get(entry["mesh"])
        if not mesh:
            continue
        piece = unreal.VBAttachment()
        piece.set_editor_property("mesh", mesh)
        piece.set_editor_property("bone", entry["bone"])
        pieces.append(piece)
    data.set_editor_property("pieces", pieces)
    data.set_editor_property("body_material", body_material)
    asset_lib.save_loaded_asset(data, False)
    log(f"{path}: {len(pieces)} pieces")
    log("done")


main()
