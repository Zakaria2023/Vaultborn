"""Vaultborn - builds the hero's own MetaHuman: white hair, light skin (Docs/CHARACTER_DESIGN.md).
"Ren" was his working name when this was written; he is Kael now. The asset names keep "Ren" until a rename
is agreed, because other assets and the C++ code refer to them.

Uses MetaHuman Creator, which ships with the engine (plugin "MetaHumanCharacter", plus the optional
"MetaHuman Creator core data" from the Epic Games Launcher). The calls follow Epic's own examples in
Engine/Plugins/MetaHuman/MetaHumanCharacter/Content/Python.

Three stages, chosen with the environment variable VB_REN_STAGE (one, or several separated by commas):

  design  Makes /Game/Vaultborn/Characters/Ren/MHC_Ren (a MetaHuman Character asset): a face blended from two
          of Epic's preset faces so it is nobody's stock face, pale skin, white hair, brows and stubble.
          Needs no sign-in. Run it again to apply changed values below; VB_REN_FRESH=1 starts over from the presets.
  cloud   Asks Epic's MetaHuman service for the face rig and the full-resolution skin textures.
          The first time, Epic's sign-in page opens in the browser: the user signs in there.
          VB_REN_RIG=0 keeps the rig the character already has and only fetches the textures.
  build   Assembles the game-ready meshes, hair and materials into /Game/MetaHumans/Ren.

Run with the editor and the game closed. It needs a real graphics device (no -nullrhi):

  set VB_REN_STAGE=design
  UnrealEditor-Cmd.exe Vaultborn.uproject -ExecutePythonScript="Tools/Unreal/build_ren_metahuman.py" -unattended -nosplash

Then Tools/Unreal/setup_ren_look.py makes the look asset the game reads.
"""

import os
import time

import unreal

STAGE = os.environ.get("VB_REN_STAGE", "design").strip().lower()
FRESH = os.environ.get("VB_REN_FRESH", "0").strip() == "1"
RIG = os.environ.get("VB_REN_RIG", "1").strip() == "1"      # 0: the cloud stage only fetches the textures
TEXTURE_ATTEMPTS = 3

CHARACTER_DIR = "/Game/Vaultborn/Characters/Ren"
CHARACTER_NAME = "MHC_Ren"
CHARACTER_PATH = f"{CHARACTER_DIR}/{CHARACTER_NAME}"
BUILD_PATH = "/Game/MetaHumans"
BUILD_NAME = "Ren"
COMMON_PATH = "/Game/MetaHumans/RenCommon"      # shared rig/material assets of this engine version's MetaHumans

# The face: preset A, moved FACE_BLEND of the way towards preset B (0 = A, 1 = B).
PRESETS = "/MetaHumanCharacter/Optional/Presets"
FACE_A = f"{PRESETS}/Orlando"
FACE_B = f"{PRESETS}/Victor"
FACE_BLEND = 0.4

# Skin tone on MetaHuman Creator's colour square: U runs light (0) to dark (1), V is the undertone.
SKIN_U = 0.08
SKIN_V = 0.35
# The skin's fine detail (pores, lines, blemishes): MetaHuman Creator's "face texture", one per scanned person.
# None keeps the one the character has. He was built with 85, which came with the preset Orlando: the skin of a man
# in his forties (forehead lines, crow's feet). 28 is the preset Victor's, a younger man's. The design says 25 to 30.
# A changed number means new full-resolution textures: run the cloud stage (VB_REN_RIG=0 is enough, the face's
# shape does not change) and the build stage after the design stage.
FACE_TEXTURE = 28

# Hair: which style goes in which slot, and its colour. Colour values are 0 to 1. In the built hair
# materials they become hairMelanin, hairRedness, WhiteAmount (share of white strands), LightAmount
# (how light the white strands are) and HairRoughness.
GROOMS = "/MetaHumanCharacter/Optional/Grooms/Bindings"
# This white once read as shiny foil in close-up. That was not the colour: it was the hair's environment
# lighting, fixed in Config/DefaultEngine.ini (r.HairStrands.SkyLighting.IntegrationType, decision D-023).
# Planned for the next design + build run (Docs/CHARACTER_DESIGN.md v2.0, not applied yet): hair style
# WI_Hair_S_SlickBack, steel-blue eyes, outfit colours black and royal blue.
WHITE ={"Melanin": 0.0, "Redness": 0.0, "Whiteness": 1.0, "Lightness": 1.0, "Roughness": 0.3}
# Dark ash. Pale brows and stubble (Melanin 0.06 to 0.3) glittered like frost in game: unpigmented
# strands pass the lamp light straight through. Seen in game 2026-12-19: 0.8 looks natural.
ASH = {"Melanin": 0.8, "Redness": 0.0, "Whiteness": 0.0, "Roughness": 0.65}
SLOTS = {
    "Hair": (f"{GROOMS}/Hair/WI_Hair_S_Messy", WHITE),
    "Eyebrows": (f"{GROOMS}/Eyebrows/WI_Eyebrows_M_Thick", ASH),
    "Beard": (f"{GROOMS}/Beards/WI_Beard_S_Stubble", ASH),
    "Mustache": (f"{GROOMS}/Mustaches/WI_Mustache_S_Stubble", ASH),
}
OUTFIT = "/MetaHumanCharacter/Optional/Clothing/WI_DefaultGarment"   # a plain shirt and shorts: stand-in clothes
CHARCOAL = unreal.LinearColor(0.035, 0.036, 0.04, 1.0)
EMBER = unreal.LinearColor(0.45, 0.12, 0.03, 1.0)
OUTFIT_COLOURS = {"PrimaryColorShirt": CHARCOAL, "SecondaryColorShirt": EMBER,
                  "PrimaryColorShort": CHARCOAL, "SecondaryColorShort": CHARCOAL}

asset_lib = unreal.EditorAssetLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
subsystem = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)


def log(msg):
    unreal.log(f"[VBRen] {msg}")


def fail(msg):
    unreal.log_error(f"[VBRen] {msg}")
    raise RuntimeError(msg)


class Editing:
    """Opens a MetaHuman Character for editing and closes it again."""

    def __init__(self, character):
        self.character = character

    def __enter__(self):
        if not subsystem.try_add_object_to_edit(self.character):
            fail(f"cannot open {self.character.get_name()} for editing")
        return self.character

    def __exit__(self, *_):
        if subsystem.is_object_added_for_editing(self.character):
            subsystem.remove_object_to_edit(self.character)
        return False


def load_character(path):
    character = unreal.load_asset(path)
    if not isinstance(character, unreal.MetaHumanCharacter):
        fail(f"{path} is not a MetaHuman Character (got {type(character).__name__})")
    return character


def describe(value):
    """Short text for a parameter value."""
    if isinstance(value, unreal.LinearColor):
        return f"({value.r:.2f}, {value.g:.2f}, {value.b:.2f})"
    return f"{value:.3f}" if isinstance(value, float) else str(value)


def parameter_value(param):
    kinds = unreal.MetaHumanCharacterInstanceParameterType
    if param.type == kinds.BOOL:
        return param.get_bool()
    if param.type == kinds.FLOAT:
        return param.get_float()
    if param.type == kinds.COLOR:
        return param.get_color()
    return None


def set_parameters(instance, item_key, slot, wanted):
    """Sets the named parameters of one wardrobe item and logs every parameter it has."""
    params = instance.get_instance_parameters(item_path=unreal.MetaHumanPaletteItemPath(item_key=item_key))
    by_name = {str(p.name): p for p in params}
    for name, value in wanted.items():
        param = by_name.get(name)
        if param is None:
            unreal.log_warning(f"[VBRen] {slot}: no parameter named {name}")
        elif isinstance(value, bool):
            param.set_bool(value=value)
        elif isinstance(value, unreal.LinearColor):
            param.set_color(value=value)
        else:
            param.set_float(value=float(value))
    log(f"{slot} parameters: " + ", ".join(f"{n}={describe(parameter_value(p))}" for n, p in sorted(by_name.items())))


def blend_face(character):
    """Moves the character's face from preset A towards preset B."""
    other = asset_tools.duplicate_asset("MHC_RenFaceB_Temp", CHARACTER_DIR, load_character(FACE_B))  # in memory, never saved
    with Editing(other):
        target = list(subsystem.get_face_model_coefficients(other))
    mine = list(subsystem.get_face_model_coefficients(character))
    if len(mine) != len(target) or not mine:
        fail(f"face models differ: {len(mine)} and {len(target)} coefficients")
    blended = [a + (b - a) * FACE_BLEND for a, b in zip(mine, target)]
    subsystem.set_face_model_coefficients(character, blended)
    subsystem.commit_face_state(character)
    moved = sum(abs(a - b) for a, b in zip(mine, blended)) / len(mine)
    log(f"face: {len(mine)} coefficients, blended {FACE_BLEND:.0%} from {FACE_A.rsplit('/', 1)[-1]} towards "
        f"{FACE_B.rsplit('/', 1)[-1]} (mean change {moved:.4f})")


def stage_design():
    created = FRESH or not asset_lib.does_asset_exist(CHARACTER_PATH)
    if created:
        if asset_lib.does_asset_exist(CHARACTER_PATH):
            fail(f"{CHARACTER_PATH} exists; VB_REN_FRESH=1 does not overwrite it. Remove it by hand first.")
        character = asset_tools.duplicate_asset(CHARACTER_NAME, CHARACTER_DIR, load_character(FACE_A))
        if not isinstance(character, unreal.MetaHumanCharacter):
            fail(f"could not create {CHARACTER_PATH}")
        log(f"created {CHARACTER_PATH} from the preset {FACE_A.rsplit('/', 1)[-1]}")
    else:
        character = load_character(CHARACTER_PATH)
        log(f"loaded {CHARACTER_PATH}")

    with Editing(character):
        if created:
            blend_face(character)

        # Skin
        settings = character.get_editor_property("skin_settings")
        skin = settings.skin
        log(f"skin before: U={skin.u:.3f} V={skin.v:.3f} face texture {skin.face_texture_index} "
            f"body texture {skin.body_texture_index} roughness {skin.roughness:.2f}")
        skin.u = SKIN_U
        skin.v = SKIN_V
        if FACE_TEXTURE is not None:
            skin.face_texture_index = FACE_TEXTURE
        settings.skin = skin
        subsystem.commit_skin_settings(character, settings)
        skin = character.get_editor_property("skin_settings").skin
        log(f"skin after: U={skin.u:.3f} V={skin.v:.3f} face texture {skin.face_texture_index}")

        iris = character.get_editor_property("eyes_settings").eye_left.iris
        log(f"eyes (unchanged): pattern {iris.pattern}, primary U={iris.primary_color_u:.3f} V={iris.primary_color_v:.3f}, "
            f"secondary U={iris.secondary_color_u:.3f} V={iris.secondary_color_v:.3f}")

        # Hair and clothes go through the preview collection, then back to the asset (as in Epic's tests).
        collection = subsystem.get_preview_collection(character)
        if collection is None:
            fail("no preview collection")
        instance = collection.default_instance
        for entry in instance.get_slot_selection_data():
            log(f"slot before: {entry.selection.slot_name} = {entry.selection.selected_item.to_asset_name_string()}")

        selected = {str(entry.selection.slot_name): entry.selection.selected_item
                    for entry in instance.get_slot_selection_data()}
        keys = {}
        for slot, (item_path, _) in list(SLOTS.items()) + [("Outfits", (OUTFIT, None))]:
            wanted_name = item_path.rsplit("/", 1)[-1]
            current = selected.get(slot)
            if current is not None and current.to_asset_name_string().startswith(wanted_name):
                keys[slot] = current    # already wearing it: adding it again would make a second copy
                continue
            item = unreal.load_asset(item_path)
            if item is None:
                fail(f"wardrobe item not found: {item_path}")
            key = collection.try_add_item_from_wardrobe_item(slot_name=slot, wardrobe_item=item)
            if key is None:
                fail(f"could not add {item_path} to slot {slot}")
            instance.set_single_slot_selection(slot_name=slot, item_key=key)
            keys[slot] = key
        subsystem.on_edit_preview_collection(character)
        subsystem.assemble_for_preview(character=character)

        for slot, (_, colour) in SLOTS.items():
            set_parameters(instance, keys[slot], slot, colour)
        set_parameters(instance, keys["Outfits"], "Outfits", OUTFIT_COLOURS)
        subsystem.on_edit_preview_collection(character)
        for entry in instance.get_slot_selection_data():
            log(f"slot after: {entry.selection.slot_name} = {entry.selection.selected_item.to_asset_name_string()}")

    if not asset_lib.save_loaded_asset(character, False):
        fail(f"could not save {CHARACTER_PATH}")
    log(f"saved {CHARACTER_PATH}")


def stage_cloud():
    character = load_character(CHARACTER_PATH)
    with Editing(character):
        if RIG:
            rig = unreal.MetaHumanCharacterAutoRiggingRequestParams()
            rig.blocking = True
            rig.report_progress = False
            rig.rig_type = unreal.MetaHumanRigType.JOINTS_ONLY
            log("asking for the face rig (the browser may open for the Epic sign-in) ...")
            subsystem.request_auto_rigging(character, rig)
        else:
            log("keeping the face rig the character already has (VB_REN_RIG=0)")

        textures = unreal.MetaHumanCharacterTextureRequestParams()
        textures.blocking = True
        textures.report_progress = False
        high_res = False
        for attempt in range(1, TEXTURE_ATTEMPTS + 1):      # Epic's service sometimes answers "Server Error"
            log(f"asking for the full-resolution skin textures (attempt {attempt} of {TEXTURE_ATTEMPTS}) ...")
            subsystem.request_texture_sources(character, textures)
            high_res = character.get_editor_property("has_high_resolution_textures")
            if high_res:
                break
            time.sleep(20)

        can_build = subsystem.can_build_meta_human(character, True)
        log(f"high-resolution textures: {high_res}; ready to build: {can_build}")
    if not asset_lib.save_loaded_asset(character, False):
        fail(f"could not save {CHARACTER_PATH}")
    log(f"saved {CHARACTER_PATH}")
    if not can_build:
        fail("the character is not ready to build (rig or textures missing; see the log above)")


def stage_build():
    character = load_character(CHARACTER_PATH)
    with Editing(character):
        if not subsystem.can_build_meta_human(character, True):
            fail("the character is not ready to build: run the cloud stage first")
        params = unreal.MetaHumanCharacterEditorBuildParameters()
        params.pipeline_type = unreal.MetaHumanDefaultPipelineType.OPTIMIZED
        params.pipeline_quality = unreal.MetaHumanQualityLevel.HIGH
        params.absolute_build_path = BUILD_PATH
        params.name_override = BUILD_NAME
        # Not /Game/MetaHumans/Common: that folder holds Kellan's older shared assets, and the build
        # replaces older files it finds there (DuplicateDepedenciesToNewRoot in MetaHumanCharacterBuild.cpp).
        params.common_folder_path = COMMON_PATH
        params.enable_wardrobe_item_validation = False
        log(f"building into {BUILD_PATH}/{BUILD_NAME} (shared assets in {COMMON_PATH}) ...")
        try:
            subsystem.build_meta_human(character=character, params=params)
        except RuntimeError as error:
            # The copy of Epic's face control rig has one dangling wire; the rig code reports it as an
            # error, which Python turns into an exception after the build has already finished (the log
            # says "assembly succeeded" first). In the editor window it is only a log line. Anything
            # else is a real failure.
            if "Cannot break link" not in str(error):
                raise
            unreal.log_warning(f"[VBRen] ignored a report from the face control rig: {error}")
    asset_lib.save_loaded_asset(character, False)
    # Save what the build made: only packages in Ren's two folders, never Kellan's.
    folders = (f"{BUILD_PATH}/{BUILD_NAME}/", f"{COMMON_PATH}/")
    dirty = [p for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()
             if p.get_name().startswith(folders)]
    log(f"saving {len(dirty)} new packages ...")
    if dirty and not unreal.EditorLoadingAndSavingUtils.save_packages(dirty, True):
        fail("could not save the built assets")
    built = asset_lib.list_assets(f"{BUILD_PATH}/{BUILD_NAME}", recursive=True)
    shared = asset_lib.list_assets(COMMON_PATH, recursive=True)
    log(f"built {len(built)} assets under {BUILD_PATH}/{BUILD_NAME}, {len(shared)} shared under {COMMON_PATH}")
    blueprints = [p for p in built if p.rsplit("/", 1)[-1].startswith("BP_")]
    for path in blueprints:
        log(f"blueprint: {path}")
    if not blueprints:
        fail(f"the build left no Blueprint under {BUILD_PATH}/{BUILD_NAME}")


for stage in STAGE.split(","):       # several stages in one editor session: VB_REN_STAGE=design,cloud
    log(f"stage: {stage}")
    {"design": stage_design, "cloud": stage_cloud, "build": stage_build}[stage.strip()]()
    log(f"stage {stage} done")
