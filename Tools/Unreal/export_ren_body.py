"""Vaultborn - writes the hero's body (and the mannequin that animates it) out of Unreal for the clothing build.

The hero's clothes are modelled on his own body (Tools/Blender/build_ren_outfit.py), so Blender needs that
body: its surface, its bones and how each bit of skin follows them. This script exports it as FBX. It changes
nothing in the project. Run with the editor and the game closed; it needs no graphics device:

    UnrealEditor-Cmd.exe "<Vaultborn.uproject>" -run=pythonscript -script="<this file>" -unattended -nullrhi

Output (Art/Characters/Ren/Body/, detail level 0, no morph targets):
  SKM_Ren_Body.fbx          his body. It has NO skin under the built T-shirt and shorts: MetaHuman Creator removes
                            it there so skin cannot poke through the clothes.
  SKM_Ren_BuiltClothes.fbx  that T-shirt and those shorts, fitted to him. Body + these = his dressed shape, which
                            the new clothes are shaped around.
  SKM_Ren_Head.fbx          his head and neck: shows where the collar has to clear his jaw, and completes the previews.
  SKM_Manny.fbx             the mannequin: what the animation moves (Docs/TECHNICAL_ARCHITECTURE.md D-020); kept
                            for comparing bone names and proportions.
"""

import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "Art", "Characters", "Ren", "Body"))
MESHES = {
    "SKM_Ren_Body": "/Game/MetaHumans/Ren/Body/SKM_MHC_Ren_BodyMesh",
    "SKM_Ren_BuiltClothes": "/Game/MetaHumans/Ren/Clothing/MHC_Ren_Outfits",
    "SKM_Ren_Head": "/Game/MetaHumans/Ren/Face/SKM_MHC_Ren_FaceMesh",
    "SKM_Manny": "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple",
}
# The body first: if memory runs out half-way, the mesh the clothes are built from is already written.


def log(msg):
    unreal.log(f"[VBBody] {msg}")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for name, path in MESHES.items():
        mesh = unreal.load_asset(path)
        if not isinstance(mesh, unreal.SkeletalMesh):
            raise RuntimeError(f"{path} is not a skeletal mesh")
        options = unreal.FbxExportOption()
        options.level_of_detail = False          # the most detailed level only
        options.export_morph_targets = False
        options.collision = False
        options.vertex_color = False
        options.ascii = False
        task = unreal.AssetExportTask()
        task.object = mesh
        task.filename = os.path.join(OUT_DIR, name + ".fbx")
        task.exporter = unreal.SkeletalMeshExporterFBX()
        task.options = options
        task.automated = True
        task.prompt = False
        task.replace_identical = True
        if not unreal.Exporter.run_asset_export_task(task):
            raise RuntimeError(f"could not export {path}")
        size = os.path.getsize(task.filename) / (1024.0 * 1024.0)
        log(f"{name}: {task.filename} ({size:.1f} MB), {len(mesh.materials)} material slot(s)")
    log("done")


main()
