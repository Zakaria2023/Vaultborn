"""Vaultborn - build Stage 1, "Forecourt of the Eclipse Gate" (kingdom Vareth), inside the Unreal editor.

Everything about the stage is data: Art/Environment/Stage01/stage01_layout.json, written by
Tools/Blender/build_stage01_kit.py together with the kit meshes. This script turns that file into a level.

What it does (safe to run again; in the level it only replaces actors it created itself):
  1. Makes the stage's materials: instances of M_VB_Surface (Tools/Unreal/vb_assets.py) from the scanned
     Poly Haven surfaces (CC0, Art/Environment/PolyHaven/MANIFEST.md) and from our own tile textures.
  2. Imports the kit (SM_St1_*.fbx) and the Poly Haven props into /Game/Vaultborn/Environment/Stage01, gives each
     piece its materials and the collision the layout file asks for.
  3. Creates (or opens) /Game/Vaultborn/Maps/L_Stage01, removes the actors tagged "VBStage01" and places the
     pieces, the props, the brazier lights, the eclipse (light + sky card), sky, fog and the player start.
  4. Saves the level. With --screenshot (full editor only) it writes Saved/Screenshots/VBStage01_*.png.

Options:  --reimport   import the meshes again even if they exist      --shots-only   only open the level, take pictures

How to run:
  Editor:  Tools > Execute Python Script... > pick this file
  Command: UnrealEditor.exe Vaultborn.uproject -ExecutePythonScript="<path>/build_stage01.py"

Units: Unreal centimetres, X forward (toward the gate), Y right, Z up.
"""

import json
import math
import os
import re
import sys
import time

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vb_assets  # noqa: E402  (the folder has to be on the path first)

# Another stage's script uses this one as its library: it imports this file, replaces the names below (and LAYOUT,
# LOOKS, ...) with its own and calls the functions (see Tools/Unreal/build_fallen_kingdom.py).
TAG = "VBStage01"               # the tag on every actor this script places; a rebuild removes exactly those
LOG_NAME = "VBStage01"          # the name in front of this script's lines in the log
OUTLINER = "Stage01"            # the folder the actors are filed under in the editor's outliner
PROP_PREFIX = "St1_Prop_"       # SM_<prefix><asset> / MI_<prefix><asset> for the scanned props
STAGE_DIR = "/Game/Vaultborn/Environment/Stage01"
MATERIAL_DIR = f"{STAGE_DIR}/Materials"
SURFACE_DIR = f"{STAGE_DIR}/Surfaces"
PROP_DIR = f"{STAGE_DIR}/Props"
MAP_PATH = "/Game/Vaultborn/Maps/L_Stage01"
ART_DIR = os.path.join(vb_assets.PROJECT_DIR, "Art", "Environment")
LAYOUT_FILE = os.path.join(ART_DIR, "Stage01", "stage01_layout.json")
REIMPORT = "--reimport" in sys.argv
# --reimport=SM_A,SM_B: import only these meshes again
REIMPORT_NAMES = {name for arg in sys.argv if arg.startswith("--reimport=") for name in arg.split("=", 1)[1].split(",") if name}
SHOTS_ONLY = "--shots-only" in sys.argv
SCREENSHOT = "--screenshot" in sys.argv or SHOTS_ONLY

# How each material slot of the kit looks, on top of what the layout file says (texture set and tiling).
# "Tint" and "GlowColor" are colours as they look on screen; the other names are values of M_VB_Surface.
LOOKS = {
    "St1_Wall": {"RoughnessScale": 1.0},
    "St1_Trim": {"Tint": "#FFF1DC"},
    # Our own maps: the packed map is only roughness. Their colours are drawn, not photographed: taken back a
    # little (OwnColour, Brightness) so the tiles sit beside the scanned stone instead of shouting over it.
    "St1_Tile": {"Occlusion": 0.0, "MapMetallic": 0.0, "OwnColour": 0.7, "Brightness": 0.8},
    "St1_TileBand": {"Occlusion": 0.0, "MapMetallic": 0.0, "OwnColour": 0.7, "Brightness": 0.8},
    "St1_Floor": {"RoughnessScale": 0.75},
    "St1_Paving": {"Tint": "#C9C4BC"},
    "St1_Wood": {"Tint": "#8C6F55"},
    "St1_Metal": {"Tint": "#E0A85C", "Metallic": 1.0, "MapMetallic": 0.0, "RoughnessScale": 0.55, "OwnColour": 0.35,
                  "Brightness": 2.2},                             # old bronze from a rust scan
    "St1_Sand": {},
    "St1_Water": {"Tint": "#04161A", "RoughnessScale": 0.03},
    "St1_Fire": {"Tint": "#200C04", "GlowColor": "#FF8A2E", "Glow": 12.0},
}
SKY_CARD_STRENGTH = 14.0        # how bright the eclipse's corona is on screen
EXPOSURE = 0.55                 # fixed exposure: the brightness (cd/m2) that comes out mid-grey
# The eclipse light. At the layout's full strength the wall that faces the eclipse (behind the player start) came
# out as bright as by day; a little weaker and bluer keeps the dusk and sets the cold light against the warm fires.
SUN_LUX_SCALE = 0.7             # multiplies the layout file's eclipse light
SUN_COLOUR = (0.56, 0.74, 1.0)  # instead of the layout file's paler blue
# The layout file's fire strengths were tuned for the Blender previews. In the game the eclipse gives only
# 2.5 lux, so at full strength a brazier (350 cd) lit the floor 35 times brighter than that and burned out
# to white. At this scale a fire is a warm pool about five times brighter than the eclipse light around it.
LIGHT_SCALE = 0.18              # multiplies the layout file's brazier lights
# Fires of at least this strength in the layout file (candela) cast shadows even where the file does not ask for
# it. None: only the file decides. Every shadowed fire costs the graphics card, so a stage picks its few big ones.
SHADOW_MIN_CD = None
BLOOM = 0.5                     # glow around bright things (fires, the corona)
FLAME_GLOW = 2.0                # how bright a fire is on screen; from about 3 it burns out to plain pale yellow
# The eclipse hangs 24 degrees up, just above the gate. Looking straight ahead the camera would cut it off,
# so the game starts with the view tilted up by this much (the player start's pitch becomes the first view
# direction; the hero himself always stands upright).
START_LOOK_UP = 7.0
# Nanite (Unreal's system for very dense meshes) stays off: the kit is light, the importer would switch it on
# for every mesh by default, a see-through material (the eclipse card) cannot be drawn by it, and its extra
# shaders cost memory this PC does not have. Dense scanned props can get it later, one mesh at a time.
NANITE = False

asset_lib = unreal.EditorAssetLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()


def editor_tool(tool_class, module):
    """One of the editor's script helpers. The editor window loads their modules by itself; the low-memory
    command run does not, so a missing one is loaded here."""
    tool = unreal.get_editor_subsystem(tool_class)
    if tool is None:
        unreal.load_module(module)
        tool = unreal.get_editor_subsystem(tool_class)
    if tool is None:
        raise RuntimeError(f"the editor tool {tool_class.__name__} (module {module}) is not available in this run")
    return tool


actors = editor_tool(unreal.EditorActorSubsystem, "UnrealEd")
levels = editor_tool(unreal.LevelEditorSubsystem, "LevelEditor")
mesh_tools = editor_tool(unreal.StaticMeshEditorSubsystem, "StaticMeshEditor")


def log(msg):
    unreal.log(f"[{LOG_NAME}] {msg}")


def enum_value(enum_type, *names):
    """Unreal's Python enum names sometimes keep the C++ prefix (CTF_...) and sometimes drop it."""
    for n in names:
        if hasattr(enum_type, n):
            return getattr(enum_type, n)
    raise AttributeError(f"{enum_type} has none of {names}")


COMPLEX_AS_SIMPLE = enum_value(unreal.CollisionTraceFlag, "CTF_USE_COMPLEX_AS_SIMPLE", "USE_COMPLEX_AS_SIMPLE")

with open(LAYOUT_FILE, encoding="utf-8") as _handle:
    LAYOUT = json.load(_handle)


# ----------------------------------------------------------------------------- 1. materials
def colour(hex_colour):
    return vb_assets.srgb_to_linear(hex_colour)


def stage_materials():
    """One instance of M_VB_Surface per material slot of the kit: {slot: material}."""
    materials = {}
    for slot, entry in LAYOUT["materials"].items():
        if slot == "St1_Eclipse":
            continue
        look = dict(LOOKS.get(slot, {}))
        colours = {key: colour(look.pop(key)) for key in ("Tint", "GlowColor") if key in look}
        scalars = {"Tiling": float(entry.get("uv_tiling") or 1.0)}
        scalars.update(look)
        maps = None
        source = entry.get("set")
        if source and source.startswith("PolyHaven/"):
            name = source.rsplit("/", 1)[1]
            maps = vb_assets.import_surface_set(os.path.join(ART_DIR, *source.split("/")), name, SURFACE_DIR)
        elif source:                # our own: <stem>_BC.png (colour), _N.png (normal), _R.png (roughness)
            stem = os.path.join(ART_DIR, *source.split("/"))
            name = os.path.basename(stem)
            maps = {
                "BaseColorMap": vb_assets.import_texture(stem + "_BC.png", SURFACE_DIR, "colour"),
                "NormalMap": vb_assets.import_texture(stem + "_N.png", SURFACE_DIR, "normal"),
                "PackedMap": vb_assets.import_texture(stem + "_R.png", SURFACE_DIR, "masks"),
            }
        materials[slot] = vb_assets.surface_instance(MATERIAL_DIR, "MI_" + slot, maps=maps, scalars=scalars, colours=colours)
    log(f"materials: {', '.join(sorted(materials))}")
    return materials


def sky_card_material():
    """Unlit and translucent: what shows is the texture's colour x Strength, covered by the texture's alpha."""
    texture = vb_assets.import_texture(os.path.join(ART_DIR, "Stage01", "T_St1_Eclipse.png"), SURFACE_DIR, "colour")
    path = f"{MATERIAL_DIR}/M_St1_SkyCard"
    if asset_lib.does_asset_exist(path) and not REIMPORT:
        material = asset_lib.load_asset(path)
    else:
        g = vb_assets.Graph(vb_assets.new_material(MATERIAL_DIR, "M_St1_SkyCard"))
        material = g.material
        material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        material.set_editor_property("two_sided", True)
        vb_assets.set_if_present(material, "use_translucency_vertex_fog", False)     # the fog must not grey it out
        sample = g.node(unreal.MaterialExpressionTextureSampleParameter2D, -3, parameter_name="Map", texture=texture,
                        sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, group="Vaultborn")
        strength = g.scalar("Strength", 1.0, -3)
        g.out(g.mul(sample, strength, -1, a_out="RGB"), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        g.out(sample, unreal.MaterialProperty.MP_OPACITY, "A")
        vb_assets.finish_material(material)
    instance_path = f"{MATERIAL_DIR}/MI_St1_Eclipse"
    if asset_lib.does_asset_exist(instance_path):
        instance = asset_lib.load_asset(instance_path)
    else:
        instance = asset_tools.create_asset("MI_St1_Eclipse", MATERIAL_DIR, unreal.MaterialInstanceConstant,
                                            unreal.MaterialInstanceConstantFactoryNew())
    unreal.MaterialEditingLibrary.set_material_instance_parent(instance, material)
    unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(instance, "Strength", SKY_CARD_STRENGTH)
    unreal.MaterialEditingLibrary.update_material_instance(instance)
    asset_lib.save_loaded_asset(instance, False)
    return instance


def flame_material():
    """The fire in the bowls. Not a particle effect: a shell of light, eaten away by two cloud patterns that drift
    upward at different speeds. It is densest at its foot and thins to wisps at its tip, hottest (pale yellow) where
    it is dense and red where it is thin, and it fades toward its outline so that no hard edge shows.
    It is a solid, cut-out surface with a dithered edge and not a see-through one: only solid things show in
    reflections, and the fires mirrored in the pool are half of this stage's look. Rebuilt on every run."""
    info = LAYOUT["flame"]
    noise = vb_assets.import_texture(os.path.join(vb_assets.PROJECT_DIR, *info["noise"].split("/")), SURFACE_DIR, "masks")
    g = vb_assets.Graph(vb_assets.new_material(MATERIAL_DIR, "M_St1_Flame"))
    material = g.material
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", True)
    material.set_editor_property("dither_opacity_mask", True)       # a soft edge out of single dots, evened out over time
    material.set_editor_property("opacity_mask_clip_value", 0.5)
    masks = unreal.MaterialSamplerType.SAMPLERTYPE_MASKS

    def drifting(u_tiles, v_tiles, speed_x, speed_y, channel, share):
        """One cloud pattern laid round the flame and moving. A positive speed_y moves it up the flame: the
        import turns the picture's V upside down, so in Unreal V is 1 at the flame's foot and falls toward its tip."""
        uv = g.node(unreal.MaterialExpressionTextureCoordinate, -9, u_tiling=u_tiles, v_tiling=v_tiles)
        pan = g.node(unreal.MaterialExpressionPanner, -8, speed_x=speed_x, speed_y=speed_y)
        g.wire(uv, pan, "Coordinate")
        sample = g.node(unreal.MaterialExpressionTextureSample, -7, texture=noise, sampler_type=masks)
        g.wire(pan, sample, "UVs")
        return g.mul(sample, share, -6, a_out=channel)
    # U goes once round the flame, so only whole numbers of repeats close without a seam.
    # Few repeats along the flame's height: the pattern is stretched upward, which gives tongues and not blobs.
    clouds = g.add(drifting(3.0, 1.2, 0.06, 0.8, "R", 0.6), drifting(5.0, 2.4, -0.09, 1.8, "G", 0.4), -5)

    v = g.node(unreal.MaterialExpressionComponentMask, -8, r=False, g=True, b=False, a=False)
    g.wire(g.node(unreal.MaterialExpressionTextureCoordinate, -9), v, "")
    up = g.node(unreal.MaterialExpressionOneMinus, -8)                     # the mesh's own V: 0 at the foot
    g.wire(v, up, "")
    height = g.node(unreal.MaterialExpressionSaturate, -6)                 # 0 at the foot, 1 at the tip
    g.wire(g.mul(up, 1.0 / float(info["v_at_tip"]), -7), height, "")
    body = g.node(unreal.MaterialExpressionOneMinus, -5)
    g.wire(height, body, "")

    solid = g.scalar("Body", 1.7)           # how solid the foot of the fire is
    erode = g.scalar("Erode", 1.0)          # how much the clouds eat away (higher: a thinner fire)
    sharp = g.scalar("Sharp", 2.6)          # how hard the eaten edges are
    lump = g.combine(unreal.MaterialExpressionSubtract, g.add(clouds, g.mul(body, solid, -4), -3), erode, -3)
    dense = g.node(unreal.MaterialExpressionSaturate, -2)
    g.wire(g.mul(lump, sharp, -2), dense, "")
    foot = g.node(unreal.MaterialExpressionSaturate, -4)                   # no hard ring where it leaves the coals
    g.wire(g.mul(height, 12.0, -5), foot, "")
    rim = g.node(unreal.MaterialExpressionFresnel, -4, exponent=1.5, base_reflect_fraction=0.0)
    facing = g.node(unreal.MaterialExpressionOneMinus, -3)                 # 1 seen face on, 0 at the outline
    g.wire(rim, facing, "")
    there = g.mul(g.mul(dense, foot, -1), facing, -1)                      # how much fire there is at this point

    cool = g.combine(unreal.MaterialExpressionSubtract, 1.0, g.mul(height, 0.75, -4), -3)
    heat = g.mul(there, cool, -2)                                          # hot in the middle and low down
    colour = g.lerp(g.colour("Outer", unreal.LinearColor(1.0, 0.10, 0.0, 1.0)),
                    g.colour("Core", unreal.LinearColor(1.0, 0.52, 0.11, 1.0)), g.mul(heat, heat, -1), -1)
    glow = g.scalar("Glow", FLAME_GLOW)
    lit = g.node(unreal.MaterialExpressionSaturate, 0)                     # thin fire is dimmer, but not black
    g.wire(g.add(g.mul(there, 1.4, 0), 0.45, 0), lit, "")
    g.out(g.mul(g.mul(colour, lit, 0), glow, 0), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    # The dotted edge covers only a narrow band (fire from 0.1 to 0.5): a wide band shows as grain.
    cut = g.node(unreal.MaterialExpressionSaturate, 0)
    g.wire(g.combine(unreal.MaterialExpressionSubtract, g.mul(there, 2.5, 0), 0.25, 0), cut, "")
    g.out(cut, unreal.MaterialProperty.MP_OPACITY_MASK)
    vb_assets.finish_material(material)
    return material


# ----------------------------------------------------------------------------- 2. meshes
def static_meshes_in(folder):
    found = {}
    for path in asset_lib.list_assets(folder, recursive=False, include_folder=False):
        asset = asset_lib.load_asset(path)
        if isinstance(asset, unreal.StaticMesh):
            found[asset.get_name()] = asset
    return found


def run_import(fbx, folder, name, combine):
    """Imports an FBX file's meshes into `folder` without materials or textures of their own and without saving
    them. combine: all objects of the file as one mesh. name: the asset's name when the file gives one mesh."""
    if not os.path.isfile(fbx):
        raise RuntimeError(f"missing {fbx}")
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    material_options = pipeline.get_editor_property("material_pipeline")
    vb_assets.set_if_present(material_options, "import_materials", False)
    try:
        vb_assets.set_if_present(material_options.get_editor_property("texture_pipeline"), "import_textures", False)
    except Exception as error:      # named differently in this engine version: the textures are then only extra assets
        unreal.log_warning(f"[{LOG_NAME}] texture import not switched off: {error}")
    vb_assets.set_if_present(pipeline.get_editor_property("animation_pipeline"), "import_animations", False)
    common = pipeline.get_editor_property("common_meshes_properties")
    vb_assets.set_if_present(common, "force_all_mesh_as_type", unreal.InterchangeForceMeshType.IFMT_STATIC_MESH)
    behaviour = unreal.InterchangeCombineStaticMeshesBehavior
    mesh_options = pipeline.get_editor_property("mesh_pipeline")
    vb_assets.set_if_present(mesh_options, "combine_static_meshes_behavior", behaviour.ALL if combine else behaviour.DO_NOT_COMBINE)
    vb_assets.set_if_present(mesh_options, "build_nanite", NANITE)
    override = unreal.InterchangePipelineStackOverride()
    override.add_pipeline(pipeline)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", fbx)
    task.set_editor_property("destination_path", folder)
    if name:
        task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    task.set_editor_property("options", override)
    asset_tools.import_asset_tasks([task])


def import_static(fbx, folder, name, combine, again=False):
    """One FBX file as one static mesh named `name`. A mesh that exists is kept unless `again` (or --reimport)."""
    existing = static_meshes_in(folder) if asset_lib.does_directory_exist(folder) else {}
    if name in existing and not REIMPORT and not again:
        return existing[name]
    run_import(fbx, folder, name, combine)
    after = static_meshes_in(folder)
    if name in after:
        return after[name]
    new = [mesh for key, mesh in after.items() if key not in existing]
    if len(new) == 1:               # the importer chose its own name: keep the mesh, say so
        log(f"{name}: imported as {new[0].get_name()}")
        return new[0]
    raise RuntimeError(f"importing {fbx} gave {[m.get_name() for m in new]} instead of one static mesh")


def set_materials(mesh, pick):
    """pick(slot name, slot number) -> material, for every material slot of the mesh."""
    entries = list(mesh.get_editor_property("static_materials"))
    for index, entry in enumerate(entries):
        slot = str(entry.get_editor_property("material_slot_name"))
        material = pick(slot, index)
        if material is None:
            raise RuntimeError(f"{mesh.get_name()}: no material for slot {index} '{slot}'")
        entry.set_editor_property("material_interface", material)
    mesh.set_editor_property("static_materials", entries)
    return [str(e.get_editor_property("material_slot_name")) for e in entries]


def set_nanite(mesh, enabled=NANITE):
    """Also for meshes imported earlier, whatever the importer chose then."""
    settings = mesh_tools.get_nanite_settings(mesh)
    if bool(settings.get_editor_property("enabled")) != enabled:
        settings.set_editor_property("enabled", enabled)
        mesh_tools.set_nanite_settings(mesh, settings, True)


def size_text(mesh):
    box = mesh.get_bounding_box()
    return (f"min {box.min.x:.0f},{box.min.y:.0f},{box.min.z:.0f} max {box.max.x:.0f},{box.max.y:.0f},{box.max.z:.0f}")


def same_shape(mesh, entry):
    """Does a mesh in Unreal have the size and the triangle count the layout file expects?"""
    want = entry["bounds_cm"]
    box = mesh.get_bounding_box()
    off = max(abs(a - b) for a, b in zip((box.min.x, box.min.y, box.min.z, box.max.x, box.max.y, box.max.z),
                                         want["min"] + want["max"]))
    return off <= 2.0 and mesh.get_num_triangles(0) == entry.get("triangles", mesh.get_num_triangles(0))


def import_kit(materials, card, flame):
    """Imports the kit. A mesh that Unreal already has is imported again when the layout file's mark of it
    ("fingerprint", written by the kit script) differs from the mark it was imported with. Those marks are kept
    beside the layout file (<stage>_imported.json), which belongs in git together with the meshes."""
    meshes = {}
    state_file = LAYOUT_FILE.replace("_layout.json", "_imported.json")
    imported = {}
    if os.path.isfile(state_file):
        with open(state_file, encoding="utf-8") as handle:
            imported = json.load(handle)
    existing = static_meshes_in(STAGE_DIR) if asset_lib.does_directory_exist(STAGE_DIR) else {}
    again_names = []
    for name, entry in LAYOUT["meshes"].items():
        if "shared" in entry:           # a mesh another stage owns (its shape and its materials stay that stage's)
            meshes[name] = asset_lib.load_asset(entry["shared"])
            if not isinstance(meshes[name], unreal.StaticMesh):
                raise RuntimeError(f"{name}: the shared mesh {entry['shared']} does not exist; build its stage first")
            continue
        mark = entry.get("fingerprint")
        again = name in REIMPORT_NAMES
        if mark and name in existing and not again and not REIMPORT:
            if name not in imported:
                # no record yet (a mesh from before the marks existed): it counts as current if it has the
                # expected size and triangle count
                if same_shape(existing[name], entry):
                    imported[name] = mark
                else:
                    again = True
            elif imported[name] != mark:
                again = True
        if name in existing and (again or REIMPORT):
            again_names.append(name)
        mesh = import_static(os.path.join(vb_assets.PROJECT_DIR, *entry["file"].split("/")), STAGE_DIR, name, combine=False, again=again)
        if mark and (again or REIMPORT or name not in existing):
            imported[name] = mark
        order = entry["slots"]

        def pick(slot, index, order=order, name=name):
            if name == LAYOUT["flame"]["mesh"]:         # the flame shape: its slot is the coals' slot, its look is the fire
                return flame
            known = slot if slot in materials or slot == "St1_Eclipse" else (order[index] if index < len(order) else None)
            return card if known == "St1_Eclipse" else materials.get(known)
        slots = set_materials(mesh, pick)
        if slots != order:
            log(f"{name}: slots arrived as {slots}, the layout file lists {order}")

        kind = entry["collision"]
        if kind == "none":
            mesh_tools.remove_collisions(mesh)
        elif kind == "complex_as_simple" or mesh_tools.get_simple_collision_count(mesh) == 0:
            if kind != "complex_as_simple":
                unreal.log_warning(f"[{LOG_NAME}] {name}: its collision hull did not arrive; using the mesh itself")
            if mesh_tools.get_collision_complexity(mesh) != COMPLEX_AS_SIMPLE:
                mesh_tools.set_collision_complexity(mesh, COMPLEX_AS_SIMPLE)
        set_nanite(mesh)
        asset_lib.save_loaded_asset(mesh, False)

        want = entry["bounds_cm"]
        box = mesh.get_bounding_box()
        off = max(abs(a - b) for a, b in zip((box.min.x, box.min.y, box.min.z, box.max.x, box.max.y, box.max.z),
                                             want["min"] + want["max"]))
        if off > 2.0:
            unreal.log_warning(f"[{LOG_NAME}] {name}: size differs from the layout file by {off:.0f} cm ({size_text(mesh)}; "
                               f"expected min {want['min']} max {want['max']})")
        meshes[name] = mesh
    if imported:
        with open(state_file, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(imported, handle, indent=1, sort_keys=True)
            handle.write("\n")
    log(f"kit: {len(meshes)} meshes; imported again because their files changed: {', '.join(again_names) if again_names else 'none'}")
    return meshes


def detail_levels_in(fbx):
    """Names of the objects in a binary FBX file that end in _LOD0, _LOD1, ...: some Poly Haven models hold their
    detail levels side by side. Imported as one mesh they would all lie over each other."""
    with open(fbx, "rb") as handle:
        data = handle.read()
    return sorted({m.group(1).decode("ascii") for m in re.finditer(rb"([\x20-\x7e]{1,80}_LOD\d)\x00\x01Model", data)})


def import_prop(fbx, name):
    """A prop as one static mesh. A file with several detail levels becomes one mesh with real detail levels."""
    levels_in_file = detail_levels_in(fbx)
    if len(levels_in_file) < 2:
        return import_static(fbx, PROP_DIR, name, combine=True)
    mesh = static_meshes_in(PROP_DIR).get(name) if asset_lib.does_directory_exist(PROP_DIR) else None
    if mesh and mesh_tools.get_lod_count(mesh) == len(levels_in_file) and not REIMPORT:
        return mesh
    # The levels arrive as separate meshes in a folder of their own, are copied into the prop and are never saved.
    parts_dir = f"{PROP_DIR}/Parts_{name}"
    run_import(fbx, parts_dir, "", combine=False)
    parts = static_meshes_in(parts_dir)
    missing = [level for level in levels_in_file if level not in parts]
    if missing:
        raise RuntimeError(f"{name}: the detail levels {missing} did not arrive (got {sorted(parts)})")
    if mesh is None:
        mesh = asset_lib.duplicate_asset(parts[levels_in_file[0]].get_path_name(), f"{PROP_DIR}/{name}")
        if mesh is None:
            raise RuntimeError(f"could not create {PROP_DIR}/{name}")
        first = 1
    else:
        first = 0
    for index in range(first, len(levels_in_file)):
        if mesh_tools.set_lod_from_static_mesh(mesh, index, parts[levels_in_file[index]], 0, True) < 0:
            raise RuntimeError(f"{name}: could not set detail level {index}")
    log(f"{name}: {mesh_tools.get_lod_count(mesh)} detail levels from the file")
    asset_lib.delete_directory(parts_dir)       # only in memory: nothing of it was saved
    return mesh


def prop_material(asset, maps):
    """The material of a scanned prop. A stage that wants its props to look different replaces this function."""
    return vb_assets.surface_instance(MATERIAL_DIR, f"MI_{PROP_PREFIX}{asset}", maps=maps)


def import_props():
    props = {}
    for entry in LAYOUT["props"]:
        asset = entry["asset"]
        if asset in props:
            continue
        fbx = os.path.join(vb_assets.PROJECT_DIR, *entry["fbx"].split("/"))
        mesh = import_prop(fbx, f"SM_{PROP_PREFIX}{asset}")
        maps = vb_assets.import_surface_set(os.path.join(os.path.dirname(fbx), "textures"), asset, PROP_DIR)
        material = prop_material(asset, maps)
        set_materials(mesh, lambda slot, index, material=material: material)
        if mesh_tools.get_collision_complexity(mesh) != COMPLEX_AS_SIMPLE:
            mesh_tools.set_collision_complexity(mesh, COMPLEX_AS_SIMPLE)
        set_nanite(mesh)
        asset_lib.save_loaded_asset(mesh, False)
        counts = [mesh_tools.get_number_verts(mesh, index) for index in range(mesh_tools.get_lod_count(mesh))]
        log(f"prop {asset}: {size_text(mesh)}; points per detail level {counts}")
        props[asset] = mesh
    return props


# ----------------------------------------------------------------------------- 3. level
def tag(actor, label, folder):
    actor.set_editor_property("tags", [unreal.Name(TAG)])
    actor.set_actor_label(label)
    actor.set_folder_path(f"{OUTLINER}/{folder}")
    return actor


def spawn(actor_class, location, rotation=None, transient=False):
    """An actor of this class in the open level. Stops with a clear message instead of handing back nothing."""
    actor = actors.spawn_actor_from_class(actor_class, location, rotation or unreal.Rotator(0.0, 0.0, 0.0), transient)
    if actor is None:
        raise RuntimeError(f"could not place a {actor_class.__name__} in the level (see LogUtils just above in the log)")
    return actor


def spawn_mesh(mesh, location, rotation, scale, label, folder):
    # By class and not from the mesh asset: placing "from an object" needs the editor's placement tools,
    # which hand back nothing when this script runs without the editor window (the low-memory command run).
    actor = spawn(unreal.StaticMeshActor, unreal.Vector(*location), rotation)
    actor.static_mesh_component.set_static_mesh(mesh)
    actor.set_actor_scale3d(unreal.Vector(*scale))
    return tag(actor, label, folder)


def place_views():
    """Cameras for pictures of the stage in the game: the test pilot (vb.Debug.AutoRun 9) looks through every camera
    actor tagged VBView, in the order of the tag that follows it (the view's name)."""
    views = LAYOUT.get("views", [])
    for view in views:
        at = unreal.Vector(*view["location"])
        camera = spawn(unreal.CameraActor, at, unreal.MathLibrary.find_look_at_rotation(at, unreal.Vector(*view["look_at"])))
        camera.camera_component.set_editor_property("field_of_view", float(view["fov"]))
        tag(camera, f"View_{view['name']}", "Views")
        camera.set_editor_property("tags", [unreal.Name(TAG), unreal.Name("VBView"), unreal.Name(view["name"])])
    log(f"placed {len(views)} picture viewpoints: {', '.join(v['name'] for v in views)}")


def open_or_create_level():
    if asset_lib.does_asset_exist(MAP_PATH):
        levels.load_level(MAP_PATH)
        removed = 0
        for actor in actors.get_all_level_actors():
            if TAG in [str(t) for t in actor.tags]:
                actors.destroy_actor(actor)
                removed += 1
        log(f"opened existing {MAP_PATH}, removed {removed} old stage actors")
    else:
        if not levels.new_level(MAP_PATH, False):
            raise RuntimeError(f"could not create {MAP_PATH}")
        log(f"created {MAP_PATH}")


def place_pieces(meshes, props):
    for piece in LAYOUT["pieces"]:
        mesh = meshes[piece["mesh"]]
        actor = spawn_mesh(mesh, piece["location"], unreal.Rotator(0.0, 0.0, piece["yaw"]), piece["scale"],
                           re.sub(r"^SM_[A-Za-z0-9]+_", "", piece["mesh"]), piece["group"])
        if LAYOUT["meshes"][piece["mesh"]]["collision"] == "none":
            actor.set_actor_enable_collision(False)
            actor.static_mesh_component.set_editor_property("cast_shadow", False)
    for prop in LAYOUT["props"]:
        spawn_mesh(props[prop["asset"]], prop["location"], unreal.Rotator(0.0, 0.0, prop["yaw"]), prop["scale"],
                   "Prop_" + prop["asset"], "Props")
    log(f"placed {len(LAYOUT['pieces'])} pieces and {len(LAYOUT['props'])} props")


def place_lights():
    for index, entry in enumerate(LAYOUT["lights"]):
        actor = spawn(unreal.PointLight, unreal.Vector(*entry["location"]))
        comp = actor.point_light_component
        comp.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
        comp.set_intensity(entry["intensity_cd"] * LIGHT_SCALE)
        comp.set_light_color(unreal.LinearColor(*entry["color"], 1.0))
        comp.set_attenuation_radius(entry["attenuation_radius_cm"])
        comp.set_editor_property("source_radius", 18.0)
        # Fifteen shadowed fires are too much for a laptop GPU; the eclipse casts the shadows.
        big = SHADOW_MIN_CD is not None and entry["intensity_cd"] >= SHADOW_MIN_CD
        comp.set_editor_property("cast_shadows", bool(entry["cast_shadows"]) or big)
        tag(actor, f"{entry['name']}_{index:02d}", "Lighting/Fires")


def place_sky(meshes):
    eclipse = LAYOUT["eclipse"]
    sun = eclipse["directional_light"]
    pitch, yaw, roll = sun["rotation_pitch_yaw_roll"]
    light = spawn(unreal.DirectionalLight, unreal.Vector(0, 0, 2500), unreal.Rotator(roll, pitch, yaw))
    comp = light.light_component
    comp.set_intensity(sun["intensity_lux"] * SUN_LUX_SCALE)
    comp.set_light_color(unreal.LinearColor(*(SUN_COLOUR or sun["color"]), 1.0))
    comp.set_editor_property("atmosphere_sun_light", True)
    comp.set_editor_property("light_source_angle", 2.0)
    tag(light, "Eclipse_DirectionalLight", "Lighting")

    # The eclipse itself: a card far behind the gate, turned to face the player start.
    card = eclipse["sky_card"]
    start = unreal.Vector(*LAYOUT["player_start"]["location"])
    at = unreal.Vector(*card["location"])
    to_player = (start - at).normal()
    side = unreal.Vector(0.0, 0.0, 1.0).cross(to_player).normal()
    rotation = unreal.MathLibrary.make_rot_from_yz(to_player, to_player.cross(side))
    actor = spawn_mesh(meshes[card["mesh"]], card["location"], rotation, card["scale"], "Eclipse_SkyCard", "Lighting")
    actor.set_actor_enable_collision(False)
    actor.static_mesh_component.set_editor_property("cast_shadow", False)

    tag(spawn(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0)), "SkyAtmosphere", "Lighting")

    sky = spawn(unreal.SkyLight, unreal.Vector(0, 0, 1200))
    sky.light_component.set_editor_property("real_time_capture", True)
    sky.light_component.set_intensity(1.0)
    tag(sky, "SkyLight", "Lighting")

    fog = spawn(unreal.ExponentialHeightFog, unreal.Vector(0, 0, -100))
    fc = fog.component
    fc.set_editor_property("fog_density", 0.012)
    fc.set_editor_property("fog_height_falloff", 0.12)
    fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.03, 0.04, 0.07, 1.0))
    fc.set_editor_property("enable_volumetric_fog", True)
    fc.set_editor_property("volumetric_fog_scattering_distribution", 0.6)
    tag(fog, "Fog", "Lighting")

    ppv = spawn(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    ppv.set_editor_property("unbound", True)
    s = ppv.settings
    # Fixed exposure: dusk stays dusk instead of being brightened to grey.
    s.set_editor_property("override_auto_exposure_min_brightness", True)
    s.set_editor_property("auto_exposure_min_brightness", EXPOSURE)
    s.set_editor_property("override_auto_exposure_max_brightness", True)
    s.set_editor_property("auto_exposure_max_brightness", EXPOSURE)
    s.set_editor_property("override_bloom_intensity", True)
    s.set_editor_property("bloom_intensity", BLOOM)
    s.set_editor_property("override_vignette_intensity", True)
    s.set_editor_property("vignette_intensity", 0.4)
    ppv.settings = s
    tag(ppv, "PostProcess_Dusk", "Lighting")


def build():
    materials = stage_materials()
    card = sky_card_material()
    meshes = import_kit(materials, card, flame_material())
    props = import_props()
    open_or_create_level()
    place_pieces(meshes, props)
    place_lights()
    place_sky(meshes)
    place_views()
    start = LAYOUT["player_start"]
    # unreal.Rotator(roll, pitch, yaw)
    tag(spawn(unreal.PlayerStart, unreal.Vector(*start["location"]), unreal.Rotator(0.0, START_LOOK_UP, start["yaw"])),
        "PlayerStart", "Play")
    if not levels.save_current_level():
        raise RuntimeError("saving the level failed")
    log(f"built {MAP_PATH}")


# ----------------------------------------------------------------------------- 4. screenshots
# Rendered with SceneCapture2D actors into render targets, so they work even when the editor
# window is in the background (the level viewport stops drawing then).
SHOT_START_S = 150.0     # wall-clock seconds after launch: let shaders compile first
SHOT_SETTLE_S = 20.0     # captures render every frame for this long (Lumen converges), then export
_state = {"t0": time.time(), "captures": [], "handle": None, "phase": 0}


def _start_captures():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for name, camera in LAYOUT["preview_cameras"].items():
        at, to = unreal.Vector(*camera["location"]), unreal.Vector(*camera["look_at"])
        rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900, enum_value(unreal.TextureRenderTargetFormat, "RTF_RGBA8", "RGBA8"))
        cap = spawn(unreal.SceneCapture2D, at, unreal.MathLibrary.find_look_at_rotation(at, to), True)
        comp = cap.capture_component2d
        comp.set_editor_property("texture_target", rt)
        comp.set_editor_property("capture_source", enum_value(unreal.SceneCaptureSource, "SCS_FINAL_COLOR_LDR", "FINAL_COLOR_LDR"))
        comp.set_editor_property("capture_every_frame", True)
        comp.set_editor_property("fov_angle", math.degrees(2.0 * math.atan(18.0 / camera["lens_mm"])))
        _state["captures"].append(("VBStage01_" + name, cap, rt))
    log("scene captures started")


def _export_captures():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    out_dir = os.path.join(vb_assets.PROJECT_DIR, "Saved", "Screenshots")
    os.makedirs(out_dir, exist_ok=True)
    for name, cap, rt in _state["captures"]:
        unreal.RenderingLibrary.export_render_target(world, rt, out_dir, name + ".png")
        actors.destroy_actor(cap)
        log(f"screenshot written: {os.path.join(out_dir, name + '.png')}")
    _state["captures"] = []


def _tick(dt):
    elapsed = time.time() - _state["t0"]
    if _state["phase"] == 0 and elapsed > SHOT_START_S:
        _start_captures()
        _state["phase"] = 1
    elif _state["phase"] == 1 and elapsed > SHOT_START_S + SHOT_SETTLE_S:
        _export_captures()
        _state["phase"] = 2
        unreal.unregister_slate_post_tick_callback(_state["handle"])
        log("screenshots done")


def main():
    if SHOTS_ONLY:
        levels.load_level(MAP_PATH)
    else:
        build()
    log("done")
    if SCREENSHOT:
        _state["handle"] = unreal.register_slate_post_tick_callback(_tick)


if __name__ == "__main__":      # not when another stage's script imports this file as its library
    main()
