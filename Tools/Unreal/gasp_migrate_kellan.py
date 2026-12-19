"""Vaultborn - copy the MetaHuman "Kellan" from Epic's Game Animation Sample (GASP) into Vaultborn.

Runs INSIDE the Game Animation Sample project (not Vaultborn), headless:

    UnrealEditor-Cmd.exe "<GameAnimationSample.uproject>" -ExecutePythonScript="<this file>" -unattended -nullrhi

What it does:
  1. Finds every MetaHuman asset the sample's BP_Kellan uses (body, face, clothes, hair grooms and
     their bindings) through the asset registry.
  2. Writes Art/Characters/Kellan/kellan_manifest.json: which asset plays which role, and how the
     sample's Blueprint arranges its components, including the materials it puts on them (Kellan's
     hair colour and cloth colours live there, not in the meshes). Tools/Unreal/setup_kellan.py reads it.
  3. Migrates those assets and materials and what they depend on (textures, skeletons, physics, face
     rig) into Vaultborn's Content folder, keeping their /Game/MetaHumans/... paths. Files Vaultborn
     already has are left alone. The sample's own gameplay Blueprint (BP_Kellan) is NOT copied:
     Vaultborn has its own character class.

Nothing in the sample project is changed. Kellan is Epic sample content, usable in Unreal Engine
projects; in Vaultborn he is a realistic stand-in for Ren until Ren's own MetaHuman exists.
"""

import json
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
VAULTBORN = os.path.normpath(os.path.join(HERE, "..", ".."))
DEST_CONTENT = os.path.join(VAULTBORN, "Content").replace("\\", "/")
OUT = os.path.join(VAULTBORN, "Art", "Characters", "Kellan", "kellan_manifest.json")
BP_PACKAGE = "/Game/MetaHumans/Kellan/BP_Kellan"
ROLE_CLASSES = ("SkeletalMesh", "GroomAsset", "GroomBindingAsset")


def log(msg):
    unreal.log(f"[VBKellan] {msg}")


def describe_components(blueprint):
    """The component tree of the sample's Blueprint: name, class, parent and the assets each component shows."""
    out = []
    try:
        subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
        library = unreal.SubobjectDataBlueprintFunctionLibrary
        for handle in subsystem.k2_gather_subobject_data_for_blueprint(blueprint):
            data = subsystem.k2_find_subobject_data_from_handle(handle)
            obj = library.get_object(data)
            if not isinstance(obj, unreal.SceneComponent):
                continue
            entry = {"name": obj.get_name(), "class": type(obj).__name__}
            for prop in ("skeletal_mesh_asset", "groom_asset", "binding_asset", "anim_class", "attach_parent_name"):
                try:
                    value = obj.get_editor_property(prop)
                    if value:
                        entry[prop] = value.get_path_name() if hasattr(value, "get_path_name") else str(value)
                except Exception:
                    pass
            try:    # materials the Blueprint puts on the component, by slot (None = the mesh's own)
                overrides = list(obj.get_editor_property("override_materials"))
                if any(overrides):
                    entry["override_materials"] = [m.get_path_name() if m else None for m in overrides]
            except Exception:
                pass
            parent = library.get_object(subsystem.k2_find_subobject_data_from_handle(library.get_parent_handle(data))) \
                if hasattr(library, "get_parent_handle") else None
            if parent:
                entry["parent"] = parent.get_name()
            out.append(entry)
    except Exception as error:      # the manifest is still useful without the tree
        log(f"could not read the component tree: {error}")
    return out


def main():
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    options = unreal.AssetRegistryDependencyOptions(include_soft_package_references=True, include_hard_package_references=True)
    wanted = {}
    for package in registry.get_dependencies(BP_PACKAGE, options) or []:
        package = str(package)
        if not package.startswith("/Game/MetaHumans/"):
            continue
        for asset in registry.get_assets_by_package_name(package):
            cls = str(asset.asset_class_path.asset_name)
            if cls in ROLE_CLASSES:
                wanted[package] = cls
    if not wanted:
        unreal.log_error(f"[VBKellan] found no MetaHuman assets behind {BP_PACKAGE}")
        return
    for package, cls in sorted(wanted.items()):
        log(f"{cls}: {package}")

    manifest = {"assets": [{"package": p, "class": c} for p, c in sorted(wanted.items())],
                "components": describe_components(unreal.load_asset(BP_PACKAGE))}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1)
    log(f"manifest -> {OUT} ({len(manifest['components'])} components)")

    packages = set(wanted.keys())
    for component in manifest["components"]:
        for material in component.get("override_materials", []):
            if material:
                packages.add(material.rsplit(".", 1)[0])
                log(f"material on {component['name']}: {material.rsplit('.', 1)[-1]}")

    migration = unreal.MigrationOptions()
    migration.set_editor_property("prompt", False)
    migration.set_editor_property("ignore_dependencies", False)
    migration.set_editor_property("asset_conflict", unreal.AssetMigrationConflict.SKIP)
    unreal.AssetToolsHelpers.get_asset_tools().migrate_packages(sorted(packages), DEST_CONTENT, migration)
    log(f"migrated {len(packages)} assets (with dependencies) -> {DEST_CONTENT}")


main()
