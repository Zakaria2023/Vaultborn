"""Vaultborn - makes Ren's own MetaHuman the hero's visible body.

Tools/Unreal/build_ren_metahuman.py builds the MetaHuman into /Game/MetaHumans/Ren, with a Blueprint that
lists his parts. This script reads that Blueprint (meshes, hair grooms and the materials it puts on them:
hair colour and cloth colours live there, not in the meshes) and writes

  /Game/Vaultborn/Characters/Ren/DA_Ren_Look     body, face, clothes, hair (UVBBodyLook)
  /Game/Vaultborn/Characters/Ren/Materials/      the white head hair's material and instance (see below)

which AVBCharacter shows on top of the hidden, animated mannequin (decisions D-020, D-021).

The outfit built by Tools/Blender/build_ren_outfit.py is imported, given its materials, and worn instead of the
built T-shirt and shorts. There are two revisions of it, side by side: the open coat (the default,
Art/Characters/Ren/OutfitOpen/) and the closed coat (the fallback, Art/Characters/Ren/Outfit/); the environment
variable VB_OUTFIT_REVISION picks one (see REVISION below). The outfit has the body's bones plus chains of loose
bones for the coat's tails, so it gets a skeleton asset of its own (the MetaHuman's stays as Epic made it); the
look asset tells the game how those chains swing (FVBClothSwing; UVBSwingingMeshComponent).

Run with the editor and the game closed. It compiles a material, so it needs a graphics device (no -nullrhi):
  UnrealEditor-Cmd.exe Vaultborn.uproject -ExecutePythonScript="Tools/Unreal/setup_ren_look.py" -unattended -nosplash -RenderOffscreen
"""

import json
import math
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vb_assets  # noqa: E402  (the folder has to be on the path first)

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
# Values on top of the built hair material.
# Why the hair was grey and not silver-white although MetaHuman Creator's "whiteness" stood at its maximum: Epic's
# material builds white strands for ageing hair. They still get pigment (WhiteMelininHigh 0.05 for the lightest
# strand, WhiteMelininLow 0.15 for the darkest; function MF_Hair_SaltAndPeper), which the engine's hair colour
# turns into a mid grey of about 0.3. Close to no pigment gives 0.8 to 0.9: silver-white. "Desat" takes the
# remaining cream tint out of the white strands (1 = none left).
# 2026-12-24: a little pigment again (0.02 for the lightest strand, 0.09 for the darkest; before: 0.0003 and
# 0.0012). With next to none the hair was one chalk-white shape; the concept sheet (02_Kael.png) shows silver
# with darker strands in it.
# 2026-12-25: with next to no pigment (0.02 / 0.09) and full scatter the hair burned out to plain white in any
# strong light and lost its strands. A little more pigment and less scatter: silver that keeps its shading.
# Same day, second try: 0.035 / 0.12 with scatter 0.75 was still plain white in the look room (seen in the game).
# Pigment in this hair model works slowly near zero; silver that shades needs clearly more of it.
HAIR_VALUES = {"Scatter": 0.45, "HairRoughness": 0.85, "RoughnessVariation": 0.0,
               "WhiteMelininHigh": 0.20, "WhiteMelininLow": 0.38, "Desat": 1.0}

# Facial hair left out of the look. The built MetaHuman has stubble (beard and moustache): the design sheet shows
# a clean-shaven man of 25 to 30, and stubble adds years. () brings it back.
GROOMS_LEFT_OUT = ("Beard", "Mustache")

# The face's skin. The built skin came with the older of the two preset faces he was blended from (MetaHuman
# Creator's face texture 85): forehead lines, crow's feet, coarse pores. The real cure is to rebuild him with a
# younger skin (build_ren_metahuman.py, FACE_TEXTURE), which needs about 16 GB of free memory. Until then, and on
# top of it afterwards if wanted, our copies of the built skin materials turn down how deep the skin's relief is
# drawn (1 = as built). Epic's files are not changed. None keeps the built skin.
SKIN_INSTANCES = {"MI_Face_Skin_Baked_LOD1_VT": "MI_VB_Ren_Skin_LOD1", "MI_Face_Skin_Baked_LOD3_VT": "MI_VB_Ren_Skin_LOD3",
                  "MI_Face_Skin_Baked_LOD5to7_VT": "MI_VB_Ren_Skin_LOD5to7"}
SKIN_VALUES = {"Normal Global Strength Post-Bake": 0.45}

# Head hair style. None keeps the style the MetaHuman was built with ("Hair_S_Messy", brushed up).
# The concept sheet (Docs/Source/Kael_Visual_Fix/02_Kael.png) shows medium-length layered locks, swept back, with
# loose strands over the forehead and longer hair at the neck. Of the 38 styles in MetaHuman Creator's library
# "Hair_M_SideSweptFringe" is the nearest (tried on 2026-12-24: "Hair_M_Layered" is a centre-parted bob).
# "Hair_S_SlickBack" was the style until then; its copy stays in the project, so naming it here and running
# this script again brings the earlier look back.
# The complete way is to rebuild the
# MetaHuman with that style (build_ren_metahuman.py): the build shapes the hair to his head and makes its
# far-distance versions, but it needs about 16 GB of free memory. Until this PC has that, the style is taken
# straight from MetaHuman Creator's library: a copy of the groom, bound to his face mesh, with the engine
# carrying the hair roots over from the library's head to his.
# Limits of this shortcut: only the full-detail strands are right (the hero's hair is held at full detail
# anyway, decision D-021), and the copy still points at the library's card meshes and textures, which only an
# editor build of the game can find.
HAIR_STYLE = "Hair_M_SideSweptFringe"
HAIR_LIBRARY = "/MetaHumanCharacter/Optional/Grooms"
HAIR_DIR = f"{LOOK_DIR}/Grooms"

# Eye colour. None keeps the eyes the MetaHuman was built with (grey-green).
# The built eye materials show a baked picture of the iris, in which the colour is fixed. Our copies of them
# switch "Use Baked Material" off, so the eye material paints the iris itself from its values, and set the
# values MetaHuman Creator's eye colour picker would write: a point on its colour chart
# (/MetaHumanCharacter/Lookdev_UHM/Eye/Textures/T_iris_color_picker; "Hue" runs across it, "Value" down it) for
# the primary colour and one for the secondary colour near the pupil. Epic's files are not changed.
# The chart runs from blue-grey (Hue 0) through grey-green (0.45, his built colour) to brown (0.7 and up), and
# from dark (Value 0) to light (1). Steel blue is its left edge.
EYE_INSTANCES = {"MI_EyeL_Baked": "MI_VB_Ren_EyeL", "MI_EyeR_Baked": "MI_VB_Ren_EyeR"}
EYE_VALUES = {
    "Iris Primary Color Hue": 0.08, "Iris Primary Color Value": 0.72,
    "Iris Secondary Color Hue": 0.15, "Iris Secondary Color Value": 0.45,
    "Iris Global Saturation": 1.5,
}

# Colours of the built outfit (a T-shirt and shorts: all MetaHuman Creator offers) until the real costume
# exists (Docs/CHARACTER_DESIGN.md, section 4). None keeps the colours it was built with (charcoal, ember
# stitching). By the ending of the built material's name: (our copy's name, its colours). In these materials
# diffuse_color_1 is the cloth and diffuse_color_2 the stitching.
# Tried and dropped on 2026-12-23: the cargo trousers and running shoes of the stand-in MetaHuman Kellan (asset
# registry A-007) over this body. They are cut for Epic's fixed "medium" male body; this hero's legs and feet
# showed through them. Trousers and boots have to come with an outfit that MetaHuman Creator fits to his body.
CLOTH_BLACK = (0.010, 0.010, 0.012, 1.0)        # linear colour; on screen about #1A1A1D
ROYAL_BLUE = (0.017, 0.074, 0.328, 1.0)         # linear colour of the design's #234D9B
OUTFIT_COLOURS = {
    "_Shirt": ("MI_VB_Ren_Shirt", {"diffuse_color_1": CLOTH_BLACK, "diffuse_color_2": ROYAL_BLUE}),
    "_Short": ("MI_VB_Ren_Shorts", {"diffuse_color_1": CLOTH_BLACK, "diffuse_color_2": CLOTH_BLACK}),
}

# The outfit: Kael's coat, trousers, boots, gloves and belts as one skinned mesh, made in Blender around his own
# dressed body (Tools/Blender/build_ren_outfit.py). It replaces the built T-shirt and shorts; False keeps those,
# in the colours of OUTFIT_COLOURS.
OUTFIT = True
# Two revisions of the outfit live side by side in the project (the user's visual correction of 2026-12-24):
#   open    the coat worn open over a complete shirt, lapels, four long tails, no plates (02_Kael.png)
#   closed  the outfit as it was until then (clasps, blue cuffs, arm plates): the fallback
# Each has its own source folder, its own mesh and skeleton assets and its own material instances, so making or
# changing one never touches the other. The game reads one look asset (DA_Ren_Look); this script writes the
# chosen revision into it. To go back to the closed coat (in PowerShell, with the editor and the game closed):
#   $env:VB_OUTFIT_REVISION = "closed"
#   Tools\Run\run_cmdlet_py.ps1 -Script D:\work\prince-of-persia\Tools\Unreal\setup_ren_look.py -Log VBRenLook.log -Render
# and the same with "open" (or without the variable) to return. A mesh asset that is newer than its FBX file is
# not imported again; VB_OUTFIT_REIMPORT=1 imports it anyway.
REVISION = os.environ.get("VB_OUTFIT_REVISION", "open").strip().lower()
REVISIONS = {
    # source folder under Art/Characters/Ren, asset folder, mesh, the numbers' file, ending of its material instances
    "closed": ("Outfit", f"{LOOK_DIR}/Outfit", "SKM_Ren_Outfit", "Ren_Outfit.json", ""),
    "open": ("OutfitOpen", f"{LOOK_DIR}/OutfitOpen", "SKM_Ren_OutfitOpen", "Ren_OutfitOpen.json", "_Open"),
}
if REVISION not in REVISIONS:
    raise RuntimeError(f"VB_OUTFIT_REVISION is '{REVISION}': use one of {sorted(REVISIONS)}")
_SRC, OUTFIT_DIR, OUTFIT_MESH, OUTFIT_FACTS, MATERIAL_ENDING = REVISIONS[REVISION]
OUTFIT_SRC = os.path.join(vb_assets.PROJECT_DIR, "Art", "Characters", "Ren", _SRC)
SURFACE_DIR = f"{LOOK_DIR}/Outfit/Surfaces"      # the scanned surfaces' textures: one set, used by both revisions
# How the coat's tails swing (FVBClothSwing in Source/Vaultborn/Character/VBBodyLook.h). Which bones are loose, how
# thick his legs are and how far the tails stay off them come from the outfit's own file (Ren_Outfit.json).
#   trail_speed    the running speed (cm/s) at which the air holds a tail back as hard as its weight pulls it
#                  down, so it trails at 45 degrees. The air holds by the square of the speed: with 700 the tails
#                  hardly lift at a walk (230), trail about 35 degrees at his run (600) and 55 at a sprint (850)
#   swing_damping  part of its swinging against his body a tail loses each second: leather settles quickly
#   max_swing      how far (cm) a tail's free end may be from where it hangs at rest
#   max_inward     how far (cm) of that toward his body
#   max_bend       how far (degrees) a tail may bend from one link to the next: leather bends, it does not fold.
#                  Without it his legs tucked the hems up to his hips in a run and the coat looked like a jacket
#   bounce         how much of a leg's push stays in a tail as speed: at 1 his legs kicked the tails up to his hips
#                  at a walk; leather lies on the leg and slides off
TAIL_SWING = {"trail_speed": 700.0, "swing_damping": 3.0, "gravity_scale": 1.0, "max_swing": 60.0, "max_inward": 4.0,
              "max_bend": 35.0, "bounce": 0.15}
# Scanned surfaces from Poly Haven (CC0; Art/Environment/PolyHaven/MANIFEST.md). Only their light and dark is used:
# the colour comes from the design sheet. "span": centimetres of clothing one repeat of the map covers.
# "brightness": 1 / the map's average brightness, so a tint comes out as the tint.
SURFACE_SRC = os.path.join(vb_assets.PROJECT_DIR, "Art", "Characters", "Ren", "PolyHaven")
SURFACE_SETS = {
    "brown_leather": {"span": 22.0, "brightness": 25.0},
    "denim_fabric_06": {"span": 14.0, "brightness": 65.0},
}
LEATHER, CLOTH = "brown_leather", "denim_fabric_06"
OUTFIT_SURFACES = {
    # material slot of the mesh: (surface set or None, colour on the design sheet, values of M_VB_Surface)
    "Ren_Coat": (LEATHER, "#101114", {"RoughnessScale": 0.62}),
    "Ren_Lining": (CLOTH, "#234D9B", {"RoughnessScale": 0.72, "NormalStrength": 0.6}),
    "Ren_Accent": (LEATHER, "#101D42", {"RoughnessScale": 0.70}),
    "Ren_Trim": (CLOTH, "#B8BEC8", {"Metallic": 1.0, "RoughnessScale": 0.45}),
    "Ren_Trousers": (CLOTH, "#0E0E11", {"RoughnessScale": 0.98}),
    "Ren_Boots": (LEATHER, "#141316", {"RoughnessScale": 0.60}),
    "Ren_Sole": (LEATHER, "#060607", {"RoughnessScale": 1.30, "NormalStrength": 0.3}),
    "Ren_Gloves": (LEATHER, "#121114", {"RoughnessScale": 0.68}),
    "Ren_Belt": (LEATHER, "#252328", {"RoughnessScale": 0.75}),
    "Ren_Silver": (None, "#B8BEC8", {"Metallic": 1.0, "RoughnessScale": 0.30}),
}
if REVISION == "open":
    # The open revision's own surfaces (the correction: matte, grainy leather instead of the gloss the closed coat
    # had; navy only inside the coat, darker than before; a shirt of its own cloth). Slots not named stay as above.
    OUTFIT_SURFACES.update({
        # RoughnessAdd (2026-12-25): the leather's highlights were too strong and too wide for a matte hide.
        "Ren_Coat": (LEATHER, "#0F1013", {"RoughnessScale": 0.92, "RoughnessAdd": 0.14}),
        "Ren_Lining": (CLOTH, "#15275F", {"RoughnessScale": 0.80, "NormalStrength": 0.6}),
        "Ren_Shirt": (CLOTH, "#0C0C0F", {"RoughnessScale": 1.05}),
        "Ren_Boots": (LEATHER, "#121114", {"RoughnessScale": 0.82, "RoughnessAdd": 0.10}),
        "Ren_Gloves": (LEATHER, "#111013", {"RoughnessScale": 0.86, "RoughnessAdd": 0.12}),
        # Silver that is worn, not white: the bound edges and the buckles read as bright painted lines otherwise.
        "Ren_Trim": (CLOTH, "#8E949E", {"Metallic": 0.9, "RoughnessScale": 0.6}),
        "Ren_Silver": (None, "#9A9FA8", {"Metallic": 1.0, "RoughnessScale": 0.38}),
    })

# The garment material's values (M_VB_Garment in vb_assets.py), for a revision that has detail maps.
# By the kind of surface: (how far worn places change, how much lighter they are than the material, (how strongly
# roughness and colour drift over the garment)). Metal without a scan does not wear or drift here.
GARMENT_WEAR = {
    LEATHER: (0.6, 3.2, (0.16, 0.22)),
    CLOTH: (0.3, 1.8, (0.10, 0.12)),
    None: (0.0, 1.0, (0.0, 0.0)),
}
# By slot: what differs from the material's own defaults.
GARMENT_VALUES = {
    # WearRoughness: handled leather is smoother, but 0.8 polished the coat's every edge and fold.
    "Ren_Coat": {"DetailShade": 0.9, "ThreadRoughness": 0.38, "WearRoughness": 0.92},
    "Ren_Boots": {"WearRoughness": 0.9},
    "Ren_Gloves": {"WearRoughness": 0.9},
    "Ren_Trim": {"Wear": 0.0},
    "Ren_Sole": {"Wear": 0.25},
}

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


def own_instance(built, name, switches=None, scalars=None, vectors=None):
    """Our copy of a built material instance, with some of its values changed. The built file is not touched.
    A value taken out of the lists later stays as it was last set: delete our copy in the editor to start over."""
    path = f"{MATERIAL_DIR}/{name}"
    if asset_lib.does_asset_exist(path):
        instance = asset_lib.load_asset(path)
    else:
        instance = asset_lib.duplicate_asset(built.get_path_name().rsplit(".", 1)[0], path)
    if not isinstance(instance, unreal.MaterialInstanceConstant):
        raise RuntimeError(f"could not make {path}")
    for key, value in (switches or {}).items():
        if not mel.set_material_instance_static_switch_parameter_value(instance, key, value):
            raise RuntimeError(f"{built.get_name()} has no switch named '{key}'")
    for key, value in (scalars or {}).items():
        if not mel.set_material_instance_scalar_parameter_value(instance, key, value):
            raise RuntimeError(f"{built.get_name()} has no value named '{key}'")
    for key, value in (vectors or {}).items():
        if not mel.set_material_instance_vector_parameter_value(instance, key, unreal.LinearColor(*value)):
            raise RuntimeError(f"{built.get_name()} has no colour named '{key}'")
    mel.update_material_instance(instance)
    asset_lib.save_loaded_asset(instance, False)
    return instance


def replace_materials(part, replacement):
    """Puts replacement(material) on every slot of the part for which it returns a material. Returns the count.
    Looks at what each slot shows today: the look's override if it has one, else the mesh's own material."""
    mesh = part.get_editor_property("mesh")
    overrides = list(part.get_editor_property("materials"))
    count = 0
    for index, slot in enumerate(mesh.get_editor_property("materials")):
        shown = overrides[index] if index < len(overrides) and overrides[index] else slot.get_editor_property("material_interface")
        new = replacement(shown) if shown else None
        if new:
            overrides += [None] * (index + 1 - len(overrides))
            overrides[index] = new
            count += 1
    part.set_editor_property("materials", overrides)
    return count


def library_hair(style, face_mesh):
    """A head hair style from MetaHuman Creator's library as (groom, binding) for face_mesh. See HAIR_STYLE."""
    source_groom = f"{HAIR_LIBRARY}/GroomAssets/Hair/{style}/{style}"
    source_binding = unreal.load_asset(f"{HAIR_LIBRARY}/Bindings/Hair/{style}_Binding")
    if not asset_lib.does_asset_exist(source_groom) or not isinstance(source_binding, unreal.GroomBindingAsset):
        raise RuntimeError(f"MetaHuman Creator's library has no hair style {style} (is its core data installed?)")

    groom_path = f"{HAIR_DIR}/{style}"
    if asset_lib.does_asset_exist(groom_path):
        groom = asset_lib.load_asset(groom_path)
    else:
        groom = asset_lib.duplicate_asset(source_groom, groom_path)
        log(f"copied {source_groom} -> {groom_path}")
    if not isinstance(groom, unreal.GroomAsset):
        raise RuntimeError(f"could not copy the groom to {groom_path}")

    binding_path = f"{HAIR_DIR}/{style}_Binding"
    binding = asset_lib.load_asset(binding_path) if asset_lib.does_asset_exist(binding_path) else None
    if binding and binding.get_editor_property("target_skeletal_mesh") != face_mesh:
        raise RuntimeError(f"{binding_path} is bound to another face mesh; delete it in the editor and run again")
    if not binding:
        # The head the style was made on: the library binding's source mesh, or its target if it has no source.
        authored_on = source_binding.get_editor_property("source_skeletal_mesh") or source_binding.get_editor_property("target_skeletal_mesh")
        points = source_binding.get_editor_property("num_interpolation_points")
        section = source_binding.get_editor_property("matching_section")
        log(f"library binding: made on {authored_on.get_name() if authored_on else 'no mesh'}, "
            f"{points} interpolation points, matching section {section}")
        if not authored_on:
            raise RuntimeError(f"the library's binding for {style} names no head mesh to carry the hair over from")
        binding = unreal.GroomLibrary.create_new_groom_binding_asset_with_path(     # UGroomBlueprintLibrary's script name
            binding_path, groom, face_mesh, points, authored_on, section)
        if not isinstance(binding, unreal.GroomBindingAsset):
            raise RuntimeError(f"could not make {binding_path}")
        asset_lib.save_loaded_asset(groom, False)
        asset_lib.save_loaded_asset(binding, False)
        log(f"made {binding_path}: {style} bound to {face_mesh.get_name()}")
    return groom, binding


def bind_pose(mesh):
    """{bone: where it sits in the mesh's own bind pose, in the mesh's space}. Read from the asset: needs no level."""
    component = unreal.new_object(unreal.SkeletalMeshComponent)
    component.set_skeletal_mesh_asset(mesh)
    pose = {}
    for index in range(component.get_num_bones()):       # a parent always comes before its children
        name = str(component.get_bone_name(index))
        parent = str(component.get_parent_bone(name))
        local = component.get_ref_pose_transform(index)
        pose[name] = unreal.MathLibrary.compose_transforms(local, pose[parent]) if parent in pose else local
    return pose


def bind_pose_gap(body_mesh, other_mesh):
    """Largest difference between two meshes' own bind poses, over the bones they share: (cm, bone, degrees, bone).
    The clothes follow the same animated bones as the body, so their bind poses must agree bone for bone."""
    poses = [bind_pose(body_mesh), bind_pose(other_mesh)]
    shared = sorted(set(poses[0]) & set(poses[1]))
    far, turned = (0.0, ""), (0.0, "")
    for name in shared:
        a, b = poses[0][name], poses[1][name]
        far = max(far, ((a.translation - b.translation).length(), name))
        angle = math.degrees(unreal.MathLibrary.quat_angular_distance(a.rotation, b.rotation))
        turned = max(turned, (angle, name))
    return len(shared), len(poses[1]), far, turned


def setup_outfit(body_mesh):
    """Imports the outfit, makes its materials and returns it as a clothing part.
    No skeleton is named for the import: the importer then makes one for the outfit (the body's bones plus the
    tails' chains). Named the body's skeleton, it would add the tails' bones to the MetaHuman's own asset."""
    fbx = os.path.join(OUTFIT_SRC, OUTFIT_MESH + ".fbx")
    if not os.path.isfile(fbx):
        raise RuntimeError(f"missing {fbx}: run Tools/Blender/build_ren_outfit.py first (or set OUTFIT = False)")
    body_skeleton = body_mesh.get_editor_property("skeleton")
    body_bones = len(bind_pose(body_mesh))
    # An outfit asset from before the tails sits on the body's skeleton, and the importer keeps the skeleton an
    # existing mesh has. Taken off it first (in memory; saved only with the finished import), the mesh gets its own.
    existing = f"{OUTFIT_DIR}/{OUTFIT_MESH}"
    if asset_lib.does_asset_exist(existing):
        old = asset_lib.load_asset(existing)
        if isinstance(old, unreal.SkeletalMesh) and old.get_editor_property("skeleton") == body_skeleton:
            # The property is read-only to set_editor_property; the engine's own setter function is reachable.
            how = []
            for name, attempt in (("its setter function", lambda: old.call_method("SetSkeleton", (None,))),
                                  ("the attribute", lambda: setattr(old, "skeleton", None))):
                try:
                    attempt()
                except Exception as error:      # noqa: BLE001  (which way works differs between engine versions)
                    how.append(f"{name}: {error}")
                if old.get_editor_property("skeleton") is None:
                    how = [name]
                    break
            if old.get_editor_property("skeleton") is not None:
                raise RuntimeError(f"could not take the earlier outfit asset off the body's skeleton ({'; '.join(how)})")
            log(f"outfit: the earlier asset sat on the body's skeleton; taken off it before the import (by {how[0]})")

    # An asset that was imported after its FBX file was written is the same outfit: it is used as it is (going
    # back to the other revision then changes nothing but the look asset).
    asset_file = os.path.join(vb_assets.PROJECT_DIR, "Content", *existing.split("/")[2:]) + ".uasset"
    fresh = (os.path.isfile(asset_file) and os.path.getmtime(asset_file) >= os.path.getmtime(fbx)
             and os.environ.get("VB_OUTFIT_REIMPORT", "0") != "1")
    if fresh:
        log(f"outfit ({REVISION}): {existing} is newer than its FBX file; not imported again")
    else:
        import_outfit(fbx)

    found = [asset_lib.load_asset(p) for p in asset_lib.list_assets(OUTFIT_DIR, recursive=False, include_folder=False)]
    meshes = [a for a in found if isinstance(a, unreal.SkeletalMesh)]
    if len(meshes) != 1:
        raise RuntimeError(f"expected one skeletal mesh in {OUTFIT_DIR} after the import, found {[a.get_name() for a in found]}")
    outfit = meshes[0]
    return finish_outfit(outfit, body_mesh, body_skeleton, body_bones)


def import_outfit(fbx):
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    vb_assets.set_if_present(pipeline.get_editor_property("material_pipeline"), "import_materials", False)
    vb_assets.set_if_present(pipeline.get_editor_property("animation_pipeline"), "import_animations", False)
    common = pipeline.get_editor_property("common_meshes_properties")
    vb_assets.set_if_present(common, "force_all_mesh_as_type", unreal.InterchangeForceMeshType.IFMT_SKELETAL_MESH)
    vb_assets.set_if_present(common, "recompute_normals", False)        # the normals Blender wrote
    options = pipeline.get_editor_property("mesh_pipeline")
    vb_assets.set_if_present(options, "import_morph_targets", False)
    vb_assets.set_if_present(options, "create_physics_asset", False)
    vb_assets.set_if_present(options, "update_skeleton_reference_pose", False)
    override = unreal.InterchangePipelineStackOverride()
    override.add_pipeline(pipeline)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", fbx)
    task.set_editor_property("destination_path", OUTFIT_DIR)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    task.set_editor_property("options", override)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])


def finish_outfit(outfit, body_mesh, body_skeleton, body_bones):
    """Checks the imported outfit against the body, gives it its materials and returns it as a clothing part."""
    skeleton = outfit.get_editor_property("skeleton")
    if skeleton is None or skeleton == body_skeleton:
        raise RuntimeError(f"the outfit should have a skeleton of its own in {OUTFIT_DIR}; it has "
                           f"{skeleton.get_path_name() if skeleton else 'none'}")
    if len(bind_pose(body_mesh)) != body_bones:
        raise RuntimeError("the import changed the body's own skeleton; nothing was saved")
    log(f"outfit skeleton: {skeleton.get_path_name()}")

    shared, bones, far, turned = bind_pose_gap(body_mesh, outfit)
    log(f"outfit bind pose: {bones} bones, {shared} shared with the body; largest gap {far[0]:.3f} cm ({far[1]}), "
        f"largest turn {turned[0]:.2f} degrees ({turned[1]})")
    if shared < body_bones:
        raise RuntimeError(f"the outfit lacks {body_bones - shared} of the body's {body_bones} bones")
    if far[0] > 0.1 or turned[0] > 1.0:
        raise RuntimeError("the outfit's bones do not sit where the body's do: it would tear in motion. "
                           "Check the FBX round trip through Blender (axes, scale, the Armature root)")

    with open(os.path.join(OUTFIT_SRC, OUTFIT_FACTS), encoding="utf-8") as handle:
        facts = json.load(handle)
    if facts.get("revision", "closed") != REVISION:
        raise RuntimeError(f"{OUTFIT_FACTS} describes the '{facts.get('revision')}' revision, not '{REVISION}'")
    uv_per_cm = facts["uv_per_cm"]
    # The tails: every chain bone and every leg rod's end the file names must have arrived.
    tails = facts.get("tails")
    swing = unreal.VBClothSwing()
    if tails:
        names = set(bind_pose(outfit))
        loose = sorted(n for n in names if n.startswith(tails["prefix"] + "_"))
        wanted = tails["chains"] * (tails["links"] + 1)
        ends = [rod[key] for rod in tails["legs"] for key in ("from", "to")]
        if len(loose) != wanted or any(end not in names for end in ends):
            raise RuntimeError(f"the outfit should have {wanted} tail bones and the leg rods' ends {ends}; "
                               f"it has {len(loose)} tail bones and lacks {[e for e in ends if e not in names]}")
        swing.set_editor_property("bone_prefix", tails["prefix"])
        swing.set_editor_property("blocker_gap", tails["gap"])
        for name, value in TAIL_SWING.items():
            swing.set_editor_property(name, value)
        blockers = []
        for rod in tails["legs"]:
            blocker = unreal.VBSwingBlocker()
            blocker.set_editor_property("from_bone", rod["from"])
            blocker.set_editor_property("to_bone", rod["to"])
            blocker.set_editor_property("from_radius", rod["radius_from"])
            blocker.set_editor_property("to_radius", rod["radius_to"])
            blockers.append(blocker)
        swing.set_editor_property("blockers", blockers)
        log(f"tails: {tails['chains']} chains of {tails['links']} links ({tails['length']} cm), {len(blockers)} leg rods, "
            f"kept {tails['gap']} cm off them; " + ", ".join(f"{n}={v}" for n, v in TAIL_SWING.items()))
    else:
        log("tails: the outfit's file names none; the coat only follows the body")
    maps = {name: vb_assets.import_surface_set(os.path.join(SURFACE_SRC, name), name, SURFACE_DIR)
            for name in SURFACE_SETS}
    # The outfit's own detail maps (shade, wear, silver thread, stitching), on its second texture coordinates.
    # A revision built with them gets the garment material; one without keeps the plain surface material.
    detail = facts.get("detail")
    detail_maps, parent = {}, None
    if detail:
        if detail.get("channels", {}).get("a") != "1 - stitching":
            raise RuntimeError(f"{OUTFIT_FACTS}: the detail maps were baked by an older build (their alpha is "
                               f"'{detail.get('channels', {}).get('a')}'); run Tools/Blender/build_ren_outfit.py again")
        if "thread_edge" not in detail:
            raise RuntimeError(f"{OUTFIT_FACTS}: the detail maps were baked by an older build (their thread is a flat "
                               f"stripe, not a cord's profile); run Tools/Blender/build_ren_outfit.py again")
        parent = vb_assets.garment_material()
        for part in ("coat", "rest"):
            detail_maps[part] = vb_assets.import_texture(os.path.join(OUTFIT_SRC, detail[part]), f"{OUTFIT_DIR}/Maps",
                                                         "packed", newer=True)
        log(f"outfit detail maps: {detail['coat']} (a texel is {detail['coat_texel_mm']} mm) on {detail['coat_slots']}, "
            f"{detail['rest']} ({detail['rest_texel_mm']} mm) on the rest")
        for texture in detail_maps.values():
            log("outfit detail map as imported: " + vb_assets.describe_texture(texture))
        vb_assets.check_material(parent)
    instances = {}
    for slot, (surface, colour, values) in OUTFIT_SURFACES.items():
        scalars = dict(values)
        slot_maps = dict(maps[surface]) if surface else {}
        colours = {"Tint": vb_assets.srgb_to_linear(colour)}
        if surface:
            scalars.update({"Tiling": 1.0 / (uv_per_cm * SURFACE_SETS[surface]["span"]), "OwnColour": 0.0,
                            "Brightness": SURFACE_SETS[surface]["brightness"]})
        if detail:
            slot_maps["DetailMap"] = detail_maps["coat" if slot in detail["coat_slots"] else "rest"]
            wear, wear_light, variation = GARMENT_WEAR[surface]
            tint = colours["Tint"]
            # Worn places show the material's own colour, lighter and a little greyer.
            grey = sum(tint) / 3.0
            colours["WearColor"] = tuple(min(1.0, (0.7 * c + 0.3 * grey) * wear_light + 0.012) for c in tint)
            colours["StitchColor"] = tuple(min(1.0, c * 3.0 + 0.02) for c in tint)
            scalars.update({"Wear": wear, "RoughnessVariation": variation[0], "ColourVariation": variation[1],
                            "ThreadEdge": float(detail["thread_edge"])})
            scalars.update(GARMENT_VALUES.get(slot, {}))
        instances[slot] = vb_assets.surface_instance(
            MATERIAL_DIR, "MI_VB_" + slot + MATERIAL_ENDING, maps=slot_maps or None, scalars=scalars,
            colours=colours, parent=parent)
    slots = list(outfit.get_editor_property("materials"))
    missing = []
    for entry in slots:
        slot = str(entry.get_editor_property("material_slot_name"))
        if slot in instances:
            entry.set_editor_property("material_interface", instances[slot])
        else:
            missing.append(slot)
    if missing:
        raise RuntimeError(f"the outfit has material slots this script does not know: {missing}")
    outfit.set_editor_property("materials", slots)
    asset_lib.save_loaded_asset(skeleton, False)
    asset_lib.save_loaded_asset(outfit, False)
    log(f"outfit: {outfit.get_path_name()}, {len(slots)} material slots "
        f"({', '.join(str(e.get_editor_property('material_slot_name')) for e in slots)})")

    part = unreal.VBSkinnedPart()
    part.set_editor_property("mesh", outfit)
    part.set_editor_property("swing", swing)
    part.set_editor_property("materials", [])
    return part


def main():
    blueprint = find_blueprint()
    log(f"blueprint: {blueprint.get_path_name()}")

    body = face = head_hair = None
    clothes, grooms = [], []
    for component in components_of(blueprint):
        name = component.get_name().replace("_GEN_VARIABLE", "")
        materials = materials_of(component)
        if isinstance(component, unreal.GroomComponent):
            groom = component.get_editor_property("groom_asset")
            if not groom:
                continue    # an empty slot
            if name in GROOMS_LEFT_OUT:
                log(f"groom {name}: {groom.get_name()} left out (GROOMS_LEFT_OUT)")
                continue
            if name == "Hair" and materials and isinstance(materials[0], unreal.MaterialInstanceConstant):
                materials[0] = scatter_instance(materials[0])       # slot 0 = the strands material
            entry = unreal.VBGroom()
            entry.set_editor_property("groom", groom)
            entry.set_editor_property("binding", component.get_editor_property("binding_asset"))
            entry.set_editor_property("materials", materials)
            grooms.append(entry)
            if name == "Hair":
                head_hair = entry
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

    if HAIR_STYLE and head_hair is not None and head_hair.get_editor_property("groom").get_name() != HAIR_STYLE:
        built = head_hair.get_editor_property("groom").get_name()
        groom, binding = library_hair(HAIR_STYLE, face.get_editor_property("mesh"))
        head_hair.set_editor_property("groom", groom)
        head_hair.set_editor_property("binding", binding)
        # Only the strands material (slot 0, our white instance) carries over: the built style's card and
        # helmet materials use that style's own textures. The other slots keep the groom's own materials.
        head_hair.set_editor_property("materials", list(head_hair.get_editor_property("materials"))[:1])
        slots = [str(m.get_editor_property("slot_name")) for m in groom.get_editor_property("hair_groups_materials")]
        log(f"head hair: {HAIR_STYLE} from the library instead of the built {built}; material slots {slots}")

    if EYE_VALUES:
        def eye(material):
            name = EYE_INSTANCES.get(material.get_name())
            return own_instance(material, name, switches={"Use Baked Material": False}, scalars=EYE_VALUES) if name else None
        count = replace_materials(face, eye)
        if count < 2:
            raise RuntimeError(f"expected the face mesh to show the two built eye materials, found {count}")
        log(f"eyes: our copies of the eye materials on {count} slot(s) of the face, "
            + ", ".join(f"{n.replace('Iris ', '')}={v}" for n, v in EYE_VALUES.items()))

    if SKIN_VALUES:
        def skin(material):
            name = SKIN_INSTANCES.get(material.get_name())
            return own_instance(material, name, switches={"Use Global Adjustments Post-Bake": True}, scalars=SKIN_VALUES) if name else None
        count = replace_materials(face, skin)
        if count < len(SKIN_INSTANCES):
            raise RuntimeError(f"expected the face mesh to show {len(SKIN_INSTANCES)} built skin materials, found {count}")
        log(f"skin: our copies of the skin materials on {count} slot(s) of the face, "
            + ", ".join(f"{n}={v}" for n, v in SKIN_VALUES.items()))

    if OUTFIT:
        # Instead of the built T-shirt and shorts: loose cloth under the coat would show through it in motion.
        built = [part.get_editor_property("mesh").get_name() for part in clothes]
        clothes = [setup_outfit(body.get_editor_property("mesh"))]
        log(f"clothes: the outfit ({REVISION} revision, {OUTFIT_MESH}) instead of the built {built}")
    elif OUTFIT_COLOURS:
        copies = {}     # built material's name -> our recoloured copy (the outfit uses each on several slots)

        def recolour(material):
            name = material.get_name()
            for ending, (copy_name, colours) in OUTFIT_COLOURS.items():
                if name.endswith(ending):
                    if name not in copies:
                        copies[name] = own_instance(material, copy_name, vectors=colours)
                    return copies[name]
            return None
        changed = sum(replace_materials(part, recolour) for part in clothes)
        if len(copies) != len(OUTFIT_COLOURS):
            raise RuntimeError(f"expected the built outfit to have materials ending in {list(OUTFIT_COLOURS)}, found {list(copies)}")
        log(f"built clothes' colours: {', '.join(c.get_name() for c in copies.values())} on {changed} slot(s)")


    path = f"{LOOK_DIR}/{LOOK_NAME}"
    if asset_lib.does_asset_exist(path):
        look = asset_lib.load_asset(path)
    else:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.VBBodyLook)
        look = unreal.AssetToolsHelpers.get_asset_tools().create_asset(LOOK_NAME, LOOK_DIR, unreal.VBBodyLook, factory)
    look.set_editor_property("body", body)
    # The outfit covers all of the body mesh (his head and neck are the face mesh): the game leaves the body out.
    look.set_editor_property("body_covered", bool(OUTFIT))
    look.set_editor_property("face", face)
    look.set_editor_property("clothes", clothes)
    look.set_editor_property("grooms", grooms)
    asset_lib.save_loaded_asset(look, False)
    log(f"{path}: body{' (covered by the clothes: not drawn)' if OUTFIT else ''}, face, "
        f"{len(clothes)} clothing part(s), {len(grooms)} groom(s)")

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
