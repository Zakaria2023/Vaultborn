"""Vaultborn - makes Ren's own MetaHuman the hero's visible body.

Tools/Unreal/build_ren_metahuman.py builds the MetaHuman into /Game/MetaHumans/Ren, with a Blueprint that
lists his parts. This script reads that Blueprint (meshes, hair grooms and the materials it puts on them:
hair colour and cloth colours live there, not in the meshes) and writes

  /Game/Vaultborn/Characters/Ren/DA_Ren_Look     body, face, clothes, hair (UVBBodyLook)
  /Game/Vaultborn/Characters/Ren/Materials/      the white head hair's material and instance (see below)

which AVBCharacter shows on top of the hidden, animated mannequin (decisions D-020, D-021).

Run with the editor and the game closed. It compiles a material, so it needs a graphics device (no -nullrhi):
  UnrealEditor-Cmd.exe Vaultborn.uproject -ExecutePythonScript="Tools/Unreal/setup_ren_look.py" -unattended -nosplash -RenderOffscreen
"""

import unreal

BUILD_DIR = "/Game/MetaHumans/Ren"
LOOK_DIR = "/Game/Vaultborn/Characters/Ren"
LOOK_NAME = "DA_Ren_Look"
MANNEQUIN = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"

# White head hair. Epic's hair material (M_hair_v4) leaves its Scatter input unconnected, so it is 0 and the
# shader's soft scatter term (HairBsdf.ush, KajiyaKayDiffuseAttenuation) is off: fine for dark hair, but white
# hair is then lit by highlights only. The head hair therefore gets our own copy of that material with
# Scatter wired to a parameter, and its own instance. Epic's files are not changed.
# This alone did NOT cure the "foil" look: that came from the hair's environment lighting and was fixed in
# Config/DefaultEngine.ini (decision D-023). Whether Scatter is still needed with that fix was not tested apart.
MATERIAL_DIR = f"{LOOK_DIR}/Materials"
HAIR_MATERIAL_SOURCE = "/Game/MetaHumans/RenCommon/Materials/M_hair_v4"
HAIR_MATERIAL = "M_VB_HairScatter"
HAIR_INSTANCE = "MI_VB_Ren_Hair"
METALLIC_ATTRIBUTE = "57C3A161"      # first part of the engine's id for the Metallic attribute (Scatter on hair)
# Values on top of the built hair material. Seen in game 2026-12-23 together with the lighting fix:
# soft silver-white hair, no glitter (look test, close-up of the face).
HAIR_VALUES = {"Scatter": 0.8, "HairRoughness": 0.85, "RoughnessVariation": 0.0}

asset_lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary


def log(msg):
    unreal.log(f"[VBRen] {msg}")


def find_blueprint():
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    found = [a for a in registry.get_assets_by_path(BUILD_DIR, recursive=True)
             if str(a.asset_class_path.asset_name) == "Blueprint"]
    if len(found) != 1:
        raise RuntimeError(f"expected one Blueprint under {BUILD_DIR}, found {[str(a.package_name) for a in found]}")
    return found[0].get_asset()


def components_of(blueprint):
    """The Blueprint's mesh and groom components, in order."""
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    library = unreal.SubobjectDataBlueprintFunctionLibrary
    out, seen = [], set()
    for handle in subsystem.k2_gather_subobject_data_for_blueprint(blueprint):
        obj = library.get_object(subsystem.k2_find_subobject_data_from_handle(handle))
        if isinstance(obj, (unreal.SkeletalMeshComponent, unreal.GroomComponent)) and obj.get_name() not in seen:
            seen.add(obj.get_name())
            out.append(obj)
    return out


def materials_of(component):
    """Materials the Blueprint puts on the component, by slot (None keeps the asset's own)."""
    return list(component.get_editor_property("override_materials"))


def scatter_material():
    """Our copy of Epic's hair material, with the Scatter input wired to a parameter (default 0 = as Epic's)."""
    path = f"{MATERIAL_DIR}/{HAIR_MATERIAL}"
    if asset_lib.does_asset_exist(path):
        return asset_lib.load_asset(path)
    material = asset_lib.duplicate_asset(HAIR_MATERIAL_SOURCE, path)
    if not isinstance(material, unreal.Material):
        raise RuntimeError(f"could not copy {HAIR_MATERIAL_SOURCE} to {path}")
    # The material's output is a switch by feature level; its first input is the desktop path.
    root = mel.get_material_property_input_node(material, unreal.MaterialProperty.MP_MATERIAL_ATTRIBUTES)
    inputs = mel.get_inputs_for_material_expression(material, root) if root else []
    desktop = inputs[0] if inputs else None
    if not isinstance(desktop, unreal.MaterialExpressionSetMaterialAttributes):
        raise RuntimeError("the hair material is not built as expected (no attribute node on the desktop path)")
    param = mel.create_material_expression(material, unreal.MaterialExpressionScalarParameter,
                                           desktop.get_editor_property("material_expression_editor_x") - 320,
                                           desktop.get_editor_property("material_expression_editor_y") - 120)
    param.set_editor_property("parameter_name", "Scatter")
    param.set_editor_property("default_value", 0.0)
    param.set_editor_property("group", "Vaultborn")
    # Scatter is the Metallic attribute; its pin name depends on the material's shading models, so the pin
    # is found by the attribute's id (MaterialAttributeDefinitionMap.cpp). Pin 0 is the incoming attribute set.
    ids = [g.to_string().replace("-", "").upper() for g in desktop.get_editor_property("attribute_set_types")]
    metallic = [i for i, g in enumerate(ids) if g.startswith(METALLIC_ATTRIBUTE)]
    pins = list(mel.get_material_expression_input_names(desktop))
    if len(metallic) != 1 or metallic[0] + 1 >= len(pins):
        raise RuntimeError(f"the attribute node has no Scatter (Metallic) pin: {pins}")
    pin = str(pins[metallic[0] + 1])
    if not mel.connect_material_expressions(param, "", desktop, pin):
        raise RuntimeError(f"could not connect the Scatter parameter to the pin '{pin}' of {pins}")
    if mel.get_inputs_for_material_expression(material, desktop)[metallic[0] + 1] != param:
        raise RuntimeError("the Scatter parameter did not end up on the Scatter pin")
    mel.recompile_material(material)
    asset_lib.save_loaded_asset(material, False)
    log(f"made {path}: {HAIR_MATERIAL_SOURCE.rsplit('/', 1)[-1]} + Scatter parameter")
    return material


def scatter_instance(built):
    """Our instance for the head hair: every value of the built instance, on our material, plus HAIR_VALUES."""
    parent = scatter_material()
    path = f"{MATERIAL_DIR}/{HAIR_INSTANCE}"
    if asset_lib.does_asset_exist(path):
        instance = asset_lib.load_asset(path)
    else:
        instance = asset_lib.duplicate_asset(built.get_path_name().rsplit(".", 1)[0], path)
    if not isinstance(instance, unreal.MaterialInstanceConstant):
        raise RuntimeError(f"could not make {path}")
    mel.set_material_instance_parent(instance, parent)
    base = built.get_base_material()
    for name in mel.get_scalar_parameter_names(base):
        mel.set_material_instance_scalar_parameter_value(instance, name, mel.get_material_instance_scalar_parameter_value(built, name))
    for name in mel.get_vector_parameter_names(base):
        mel.set_material_instance_vector_parameter_value(instance, name, mel.get_material_instance_vector_parameter_value(built, name))
    for name in mel.get_texture_parameter_names(base):
        mel.set_material_instance_texture_parameter_value(instance, name, mel.get_material_instance_texture_parameter_value(built, name))
    for name in mel.get_static_switch_parameter_names(base):
        mel.set_material_instance_static_switch_parameter_value(
            instance, name, mel.get_material_instance_static_switch_parameter_value(built, name))
    for name, value in HAIR_VALUES.items():
        if not mel.set_material_instance_scalar_parameter_value(instance, name, value):
            raise RuntimeError(f"the hair material has no parameter named {name}")
    mel.update_material_instance(instance)
    asset_lib.save_loaded_asset(instance, False)
    log(f"{path}: copy of {built.get_name()} on {HAIR_MATERIAL}, " + ", ".join(f"{n}={v}" for n, v in HAIR_VALUES.items()))
    return instance


def main():
    blueprint = find_blueprint()
    log(f"blueprint: {blueprint.get_path_name()}")

    body = face = None
    clothes, grooms = [], []
    for component in components_of(blueprint):
        name = component.get_name().replace("_GEN_VARIABLE", "")
        materials = materials_of(component)
        if isinstance(component, unreal.GroomComponent):
            groom = component.get_editor_property("groom_asset")
            if not groom:
                continue    # an empty slot
            if name == "Hair" and materials and isinstance(materials[0], unreal.MaterialInstanceConstant):
                materials[0] = scatter_instance(materials[0])       # slot 0 = the strands material
            entry = unreal.VBGroom()
            entry.set_editor_property("groom", groom)
            entry.set_editor_property("binding", component.get_editor_property("binding_asset"))
            entry.set_editor_property("materials", materials)
            grooms.append(entry)
            log(f"groom {name}: {groom.get_name()}, binding "
                f"{'yes' if component.get_editor_property('binding_asset') else 'NO'}, {len([m for m in materials if m])} material(s)")
            continue
        mesh = component.get_editor_property("skeletal_mesh_asset")
        if not mesh:
            continue
        entry = unreal.VBSkinnedPart()
        entry.set_editor_property("mesh", mesh)
        entry.set_editor_property("materials", materials)
        log(f"part {name}: {mesh.get_name()}, {len([m for m in materials if m])} material(s)")
        if name == "Body":
            body = entry
        elif name == "Face":
            face = entry
        else:
            clothes.append(entry)
    if body is None or face is None:
        raise RuntimeError("the Blueprint has no Body or no Face component with a mesh")

    path = f"{LOOK_DIR}/{LOOK_NAME}"
    if asset_lib.does_asset_exist(path):
        look = asset_lib.load_asset(path)
    else:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.VBBodyLook)
        look = unreal.AssetToolsHelpers.get_asset_tools().create_asset(LOOK_NAME, LOOK_DIR, unreal.VBBodyLook, factory)
    look.set_editor_property("body", body)
    look.set_editor_property("face", face)
    look.set_editor_property("clothes", clothes)
    look.set_editor_property("grooms", grooms)
    asset_lib.save_loaded_asset(look, False)
    log(f"{path}: body, face, {len(clothes)} clothing part(s), {len(grooms)} groom(s)")

    # Do the parts share the mannequin's bone names and proportions? (They follow the mannequin bone by bone.)
    def ref_pose(mesh):
        return unreal.AnimPoseExtensions.get_reference_pose(mesh.get_editor_property("skeleton"))

    def bone_names(pose):
        return {str(n) for n in unreal.AnimPoseExtensions.get_bone_names(pose)}

    mannequin = unreal.load_asset(MANNEQUIN)
    driver_pose = ref_pose(mannequin)
    driver = bone_names(driver_pose)
    pose = ref_pose(body.get_editor_property("mesh"))
    names = bone_names(pose)
    worst = (0.0, "")
    for bone in sorted(names & driver):
        mine = unreal.AnimPoseExtensions.get_ref_bone_pose(pose, bone, unreal.AnimPoseSpaces.WORLD).translation
        theirs = unreal.AnimPoseExtensions.get_ref_bone_pose(driver_pose, bone, unreal.AnimPoseSpaces.WORLD).translation
        worst = max(worst, ((mine - theirs).length(), bone))
    log(f"body: {len(names)} bones, {len(names & driver)} shared with the mannequin ({len(driver)}); "
        f"largest reference-pose offset {worst[0]:.2f} cm ({worst[1]})")
    log("done")


main()
