"""Vaultborn - build Stage 01 "The Fallen Kingdom", chapter 1 "The Return", inside the Unreal editor:
the road, the broken bridge, the court and the main gates of Vareth, at midnight, in the rain.

This place is also the project's picture benchmark (Docs/GRAPHICS_OVERHAUL.md): what is decided here about
light, materials, weather and exposure is what the other stages follow.

Everything about the stage is data: Art/Environment/FallenKingdom/fallen_kingdom_layout.json, written by
Tools/Blender/build_fallen_kingdom_kit.py together with the kit meshes, the sky picture and the rain, puddle and
banner textures. This script turns that file into a level. It uses the forecourt's script (build_stage01.py) as
its library: importing meshes, placing pieces, fires and picture viewpoints is the same work for every stage.

What it does (safe to run again; in the level it only replaces actors it created itself):
  1. Makes the stage's materials: instances of M_VB_WorldSurface (wet stone, pools, see vb_assets.py) from scanned
     Poly Haven surfaces (CC0, Art/Environment/PolyHaven/MANIFEST.md), and three of its own: sky, rain, banner.
  2. Imports the kit (SM_FK_*.fbx) and the scanned boulders into /Game/Vaultborn/Environment/FallenKingdom.
  3. Creates (or opens) /Game/Vaultborn/Maps/L_FallenKingdom, removes the actors tagged "VBFallenKingdom" and
     places the pieces, the fires, the moon, the sky, fog, the weather (rain and lightning), the picture
     viewpoints, the test pilot's marks, the chapter (its checkpoints, the pilot's route) and the player start.
     Sets the height below which a fall counts as lost.
  4. Saves the level.

Options:  --reimport   import the meshes again even if they exist

How to run:
  Command: powershell -File Tools\\Run\\run_cmdlet_py.ps1 -Script Tools\\Unreal\\build_fallen_kingdom.py -Log VBFallenKingdom.log
  Editor:  Tools > Execute Python Script... > pick this file

Units: Unreal centimetres, X forward (toward the gates), Y right, Z up.
"""

import json
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vb_assets  # noqa: E402  (the folder has to be on the path first)
import build_stage01 as base  # noqa: E402

FK_DIR = "/Game/Vaultborn/Environment/FallenKingdom"
FORECOURT_SURFACES = "/Game/Vaultborn/Environment/Stage01/Surfaces"     # scans the forecourt already imported
ART = os.path.join(vb_assets.PROJECT_DIR, "Art", "Environment", "FallenKingdom")

base.TAG = "VBFallenKingdom"
base.LOG_NAME = "VBFallenKingdom"
base.OUTLINER = "FallenKingdom"
base.PROP_PREFIX = "FK_Prop_"
base.STAGE_DIR = FK_DIR
base.MATERIAL_DIR = f"{FK_DIR}/Materials"
base.SURFACE_DIR = f"{FK_DIR}/Surfaces"
base.PROP_DIR = f"{FK_DIR}/Props"
base.MAP_PATH = "/Game/Vaultborn/Maps/L_FallenKingdom"
base.LAYOUT_FILE = os.path.join(ART, "fallen_kingdom_layout.json")
with open(base.LAYOUT_FILE, encoding="utf-8") as _handle:
    base.LAYOUT = json.load(_handle)
LAYOUT = base.LAYOUT

# ----------------------------------------------------------------------------- the night, in numbers
# One scale for all light in the level: EXPOSURE is the brightness (cd/m2) that comes out mid-grey on screen.
# Moonlit stone lies about a stop and a half under it, stone in the moon's shadow three, a fire's pool at it or
# above. Nothing is brightened afterwards to make it readable.
EXPOSURE = 0.5
MOON_LUX = 1.6                      # the moon behind thin cloud, as strong as this picture needs it
MOON_COLOUR = (0.70, 0.80, 1.0)
SKY_BRIGHTNESS = 0.35               # the photographed sky's light is multiplied by this
# The sky fills the shadows with its own colour. Photographed, it is nearly grey; the night of the stage's
# reference picture is blue-grey.
SKY_TINT = (0.80, 0.92, 1.12)
# The moon stands ahead of the player, so nearly everything he faces lies in its shadow and is lit by the sky
# alone. At the sky's true share those walls were black cut-outs; this lifts the shadows to dark blue-grey stone.
SKY_FILL = 3.0                      # the sky light's strength (1 = what the dimmed sky picture really gives)
base.LIGHT_SCALE = 0.10             # multiplies the layout file's fires (see build_stage01.py for the reasoning)
base.SHADOW_MIN_CD = 900            # the four great fires of the court cast shadows; the small ones do not
# Mist: thick in the chasm, thin at the height of the road, thinner still at the top of the walls.
FOG_Z = -1500.0                     # the height the density below is measured at
FOG_DENSITY = 0.13
FOG_FALLOFF = 1.25                  # the mist halves about every 8 m of height
FOG_CUTOFF = 250000.0               # no fog on the sky dome (3 km away): its picture has its own haze
# A second, thin haze that hardly changes with height: it greys the far city by distance (a tenth at 100 m, a
# third at 400 m), so that its rows of roofs stand behind each other instead of merging into one outline.
HAZE_DENSITY = 0.012
HAZE_FALLOFF = 0.02
# Lightning: at the peak of a flash the moon light and the sky are this many times their own strength. At the
# class's defaults (14 and 5) a flash washed the whole picture out to white.
LIGHTNING_MOON = 7.0
LIGHTNING_SKY = 2.6
BLOOM = 0.35
VIGNETTE = 0.35
START_LOOK_UP = 4.0                 # the first view is tilted up a little, toward the gates

# How each material slot of the kit looks, on top of what the layout file says (texture set and tiling). Values
# of M_VB_WorldSurface; "Tint" and "GlowColor" are colours as they look on screen. Stone is taken back toward
# grey (OwnColour) and darkened: the scans were photographed dry and by day.
LOOKS = {
    "FK_Wall": {"OwnColour": 0.7, "Brightness": 0.8, "Wet": 0.7, "Variation": 0.2, "VariationSize": 2300.0},
    "FK_Trim": {"Tint": "#A9A8A6", "OwnColour": 0.4, "Brightness": 0.7, "Wet": 0.7, "Variation": 0.15},
    "FK_Rough": {"OwnColour": 0.65, "Brightness": 0.75, "Wet": 0.75, "Variation": 0.22},
    "FK_Cobble": {"OwnColour": 0.65, "Brightness": 0.8, "Wet": 1.0, "Puddles": 0.5, "PuddleSize": 800.0, "Variation": 0.18},
    "FK_Slate": {"OwnColour": 0.6, "Brightness": 0.8, "Wet": 1.0, "Puddles": 0.55, "PuddleSize": 1100.0, "Variation": 0.15},
    "FK_Wood": {"Tint": "#7E6A58", "OwnColour": 0.6, "Wet": 0.8},
    "FK_Metal": {"Tint": "#4A4744", "Metallic": 1.0, "MapMetallic": 0.0, "OwnColour": 0.2, "RoughnessScale": 0.6, "Wet": 0.5},
    "FK_Roof": {"OwnColour": 0.6, "Brightness": 0.7, "Wet": 1.0, "WetRoughness": 0.35},
    "FK_Fire": {"Tint": "#200C04", "GlowColor": "#FF8A2E", "Glow": 12.0},
    "FK_Glow": {"Tint": "#05070A", "GlowColor": "#AFC8FF", "Glow": 1.2},
    "FK_Door": {"Tint": "#6B5A4C", "OwnColour": 0.6, "Wet": 0.8},
    "FK_Cliff": {"OwnColour": 0.6, "Brightness": 0.7, "Wet": 0.7, "Variation": 0.25, "VariationSize": 5200.0},
    "FK_Glass": {"Tint": "#030405", "RoughnessScale": 0.06},
}
PROP_LOOK = {"OwnColour": 0.6, "Brightness": 0.75, "Wet": 0.8}       # the scanned boulders of the rockfall

asset_lib = unreal.EditorAssetLibrary
log = base.log


def art(relative):
    return os.path.join(vb_assets.PROJECT_DIR, *relative.split("/"))


# ----------------------------------------------------------------------------- 1. materials
def surface_maps(source):
    """A Poly Haven set's three maps. A set the forecourt already imported is used from there, not imported twice."""
    name = source.rsplit("/", 1)[1]
    home = FORECOURT_SURFACES if asset_lib.does_asset_exist(f"{FORECOURT_SURFACES}/T_{name}_D") else base.SURFACE_DIR
    return vb_assets.import_surface_set(os.path.join(base.ART_DIR, *source.split("/")), name, home)


def stage_materials():
    """{slot: material} for every material slot of the kit."""
    weather_map = vb_assets.import_texture(art(LAYOUT["puddles"]), base.SURFACE_DIR, "masks")
    world = vb_assets.world_surface_material()
    materials = {}
    for slot, entry in LAYOUT["materials"].items():
        if slot == LAYOUT["banner"]["slot"]:
            continue
        look = dict(LOOKS.get(slot, {}))
        colours = {key: base.colour(look.pop(key)) for key in ("Tint", "GlowColor") if key in look}
        scalars = {"Tiling": float(entry.get("uv_tiling") or 1.0)}
        scalars.update(look)
        maps = surface_maps(entry["set"]) if entry.get("set") else {}
        maps["WeatherMap"] = weather_map
        materials[slot] = vb_assets.surface_instance(base.MATERIAL_DIR, "MI_" + slot, maps=maps, scalars=scalars,
                                                     colours=colours, parent=world)

    def prop_material(asset, maps):
        return vb_assets.surface_instance(base.MATERIAL_DIR, f"MI_{base.PROP_PREFIX}{asset}", scalars=PROP_LOOK,
                                          maps=dict(maps, WeatherMap=weather_map), parent=world)
    base.prop_material = prop_material

    materials[LAYOUT["banner"]["slot"]] = banner_material()
    materials["FK_Rain"] = rain_material()
    materials["FK_Sky"] = sky_material()
    log(f"materials: {', '.join(sorted(materials))}")
    return materials


def banner_material():
    """Cloth. Its colours are one picture over the whole banner; the weave (relief, roughness) is a scanned velvet
    laid over it many times. Seen from both sides. It moves in the wind: every point swings along the cloth's
    own facing, more the further it hangs below the rod (the banner's V is 0 at the rod, 1 at its lower edge)."""
    picture = vb_assets.import_texture(art(LAYOUT["banner"]["colour"]), base.SURFACE_DIR, "colour")
    weave = surface_maps(LAYOUT["materials"][LAYOUT["banner"]["slot"]]["set"])
    g = vb_assets.Graph(vb_assets.new_material(base.MATERIAL_DIR, "M_FK_Banner"))
    material = g.material
    material.set_editor_property("two_sided", True)
    # Thin cloth lets light through: a banner with the moon behind it shows its colour instead of a black shape.
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    types = unreal.MaterialSamplerType
    wet = g.scalar("Wet", 0.7)                      # rain-soaked cloth is darker and a little smoother
    sway = g.scalar("Sway", 13.0)                   # how far the lower edge swings, cm

    colour = g.node(unreal.MaterialExpressionTextureSampleParameter2D, -4, parameter_name="Picture", texture=picture,
                    sampler_type=types.SAMPLERTYPE_COLOR, group="Vaultborn")
    darker = g.combine(unreal.MaterialExpressionSubtract, 1.0, g.mul(wet, 0.4, -4), -3)
    cloth = g.mul(colour, darker, -2, a_out="RGB")
    g.out(cloth, unreal.MaterialProperty.MP_BASE_COLOR)
    g.out(g.mul(cloth, 0.7, -1), unreal.MaterialProperty.MP_SUBSURFACE_COLOR)

    fine = g.node(unreal.MaterialExpressionTextureCoordinate, -6, u_tiling=5.0, v_tiling=12.0)      # 1.2 m x 3 m of cloth
    relief = g.node(unreal.MaterialExpressionTextureSample, -4, texture=weave["NormalMap"], sampler_type=types.SAMPLERTYPE_NORMAL)
    packed = g.node(unreal.MaterialExpressionTextureSample, -4, texture=weave["PackedMap"], sampler_type=types.SAMPLERTYPE_MASKS)
    g.wire(fine, relief, "UVs")
    g.wire(fine, packed, "UVs")
    g.out(relief, unreal.MaterialProperty.MP_NORMAL)
    smoother = g.combine(unreal.MaterialExpressionSubtract, 1.0, g.mul(wet, 0.25, -4), -3)
    g.out(g.mul(packed, smoother, -2, a_out="G"), unreal.MaterialProperty.MP_ROUGHNESS)
    g.out(packed, unreal.MaterialProperty.MP_AMBIENT_OCCLUSION, "R")

    # Wind: two slow waves that differ from banner to banner (their place in the world shifts them).
    place = g.node(unreal.MaterialExpressionDotProduct, -8)
    g.wire(g.node(unreal.MaterialExpressionWorldPosition, -9), place, "A")
    g.wire(g.node(unreal.MaterialExpressionConstant3Vector, -9, constant=unreal.LinearColor(0.0040, 0.0045, 0.0030, 0.0)), place, "B")
    time = g.node(unreal.MaterialExpressionTime, -9)

    def wave(per_second, shift, share):
        sine = g.node(unreal.MaterialExpressionSine, -6, period=1.0)
        g.wire(g.add(g.mul(time, per_second, -8), g.mul(place, shift, -8), -7), sine, "")
        return g.mul(sine, share, -5)
    swing = g.add(wave(0.31, 1.0, 0.65), wave(0.83, 1.9, 0.35), -4)
    v = g.node(unreal.MaterialExpressionComponentMask, -8, r=False, g=True, b=False, a=False)
    g.wire(g.node(unreal.MaterialExpressionTextureCoordinate, -9), v, "")
    hang = g.mul(v, v, -7)                                                       # nothing at the rod, most at the rags
    offset = g.mul(g.node(unreal.MaterialExpressionVertexNormalWS, -6), g.mul(g.mul(swing, hang, -4), sway, -3), -2)
    g.out(offset, unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    vb_assets.finish_material(material)
    return material


def rain_material():
    """Rain on the shell that the weather actor keeps at the camera (Source/Vaultborn/World/VBWeather.h): two
    layers of streaks that run down at different speeds, thinned and thickened by a slow cloud (gusts), faded out
    at the shell's upper and lower edge and where a sheet cuts into a wall or the ground.
    Lit, not glowing: rain shows where light falls on it - near a fire, against the moon - and hardly anywhere
    else, as real rain does at night. And it only adds that light to the picture: a streak in the dark is not
    there, it is not a dark line. "Amount" (0..1) is set by the game (0 under a roof)."""
    streaks = vb_assets.import_texture(art(LAYOUT["rain"]["streaks"]), base.SURFACE_DIR, "masks")
    g = vb_assets.Graph(vb_assets.new_material(base.MATERIAL_DIR, "M_FK_Rain"))
    material = g.material
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    material.set_editor_property("two_sided", True)
    material.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    vb_assets.set_if_present(material, "enable_responsive_aa", True)      # thin, fast, see-through: do not smear it
    masks = unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
    amount = g.scalar("Amount", 1.0)
    strength = g.scalar("Strength", 0.6)

    def layer(u_tiles, v_tiles, speed_x, speed_y, channel, share):
        """The picture laid u x v times over one sheet and moving. The shell's V is 0 at its upper edge in Unreal,
        so a negative speed_y lets the streaks run down. U must stay a whole number: it closes round the tube."""
        uv = g.node(unreal.MaterialExpressionTextureCoordinate, -9, u_tiling=u_tiles, v_tiling=v_tiles)
        pan = g.node(unreal.MaterialExpressionPanner, -8, speed_x=speed_x, speed_y=speed_y)
        g.wire(uv, pan, "Coordinate")
        sample = g.node(unreal.MaterialExpressionTextureSample, -7, texture=streaks, sampler_type=masks)
        g.wire(pan, sample, "UVs")
        return g.mul(sample, share, -6, a_out=channel)
    # One picture is laid 2.7 m high and about 3 m wide: its streaks are then 10 to 25 cm long and a centimetre
    # wide, which is what a drop draws in the fiftieth of a second the eye holds. They fall about 8 m a second.
    rain = g.add(layer(2.0, 6.0, 0.03, -3.0, "R", 0.9), layer(3.0, 9.0, 0.05, -4.3, "G", 0.6), -5)
    gust = g.add(layer(1.0, 0.5, 0.04, -0.12, "B", 0.9), 0.55, -5)

    v = g.node(unreal.MaterialExpressionComponentMask, -8, r=False, g=True, b=False, a=False)
    g.wire(g.node(unreal.MaterialExpressionTextureCoordinate, -9), v, "")
    upper = g.node(unreal.MaterialExpressionSaturate, -6)
    g.wire(g.mul(v, 6.0, -7), upper, "")
    lower = g.node(unreal.MaterialExpressionSaturate, -6)
    g.wire(g.mul(g.combine(unreal.MaterialExpressionSubtract, 1.0, v, -7), 6.0, -7), lower, "")
    soft = g.node(unreal.MaterialExpressionDepthFade, -6, fade_distance_default=70.0)

    there = g.mul(g.mul(g.mul(rain, gust, -4), g.mul(upper, lower, -4), -3), g.mul(g.mul(amount, strength, -4), soft, -3), -2)
    opacity = g.node(unreal.MaterialExpressionSaturate, -1)
    g.wire(there, opacity, "")
    g.out(opacity, unreal.MaterialProperty.MP_OPACITY)
    g.out(g.colour("Colour", unreal.LinearColor(0.78, 0.83, 0.90, 1.0)), unreal.MaterialProperty.MP_BASE_COLOR)
    g.out(g.node(unreal.MaterialExpressionConstant, -2, r=0.25), unreal.MaterialProperty.MP_ROUGHNESS)
    vb_assets.finish_material(material)
    return material


def sky_material():
    """The photographed night sky on its dome: only light, no shading. Marked as sky, so the sky light takes the
    level's fill light from it. "Brightness" is the value the weather actor raises in a lightning flash."""
    texture = vb_assets.import_texture(art(LAYOUT["sky"]["texture"]), base.SURFACE_DIR, "hdr")
    g = vb_assets.Graph(vb_assets.new_material(base.MATERIAL_DIR, "M_FK_Sky"))
    material = g.material
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", True)
    if not vb_assets.set_if_present(material, "is_sky", True):
        raise RuntimeError("this engine version names the material's sky switch differently: the sky would get fogged")
    sample = g.node(unreal.MaterialExpressionTextureSampleParameter2D, -4, parameter_name="Sky", texture=texture,
                    sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR, group="Vaultborn")
    brightness = g.scalar("Brightness", SKY_BRIGHTNESS)
    tint = g.colour("Tint", unreal.LinearColor(*SKY_TINT, 1.0))
    g.out(g.mul(g.mul(sample, tint, -2, a_out="RGB"), brightness, -1), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    vb_assets.finish_material(material)
    return material


# ----------------------------------------------------------------------------- 2. the night
def movable(actor):
    actor.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    return actor


def place_night(meshes):
    sky = LAYOUT["sky"]
    # The moon: the light comes from where the sky picture's moon stands.
    to_moon = unreal.Vector(*sky["moon_direction"])
    light = movable(base.spawn(unreal.DirectionalLight, unreal.Vector(0, 0, 3000),
                               unreal.MathLibrary.make_rot_from_x(to_moon * -1.0)))
    comp = light.light_component
    comp.set_intensity(MOON_LUX)
    comp.set_light_color(unreal.LinearColor(*MOON_COLOUR, 1.0))
    comp.set_editor_property("light_source_angle", 1.5)                 # behind thin cloud: soft-edged shadows
    comp.set_editor_property("atmosphere_sun_light", False)
    comp.set_editor_property("contact_shadow_length", 0.03)             # small things stand on the ground
    comp.set_editor_property("volumetric_scattering_intensity", 1.5)    # the mist catches the moonlight
    base.tag(light, "Moon_DirectionalLight", "Lighting")

    fill = movable(base.spawn(unreal.SkyLight, unreal.Vector(0, 0, 1500)))
    fill.light_component.set_editor_property("real_time_capture", True)     # takes its light from the sky dome
    fill.light_component.set_intensity(SKY_FILL)
    base.tag(fill, "SkyLight", "Lighting")

    fog = base.spawn(unreal.ExponentialHeightFog, unreal.Vector(0, 0, FOG_Z))
    fc = fog.component
    haze = [c * t * SKY_BRIGHTNESS for c, t in zip(sky["horizon_colour"], SKY_TINT)]    # the sky's own colour low down
    fc.set_editor_property("fog_density", FOG_DENSITY)
    fc.set_editor_property("fog_height_falloff", FOG_FALLOFF)
    fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(*haze, 1.0))
    fc.set_editor_property("fog_cutoff_distance", FOG_CUTOFF)
    haze_layer = fc.get_editor_property("second_fog_data")
    haze_layer.set_editor_property("fog_density", HAZE_DENSITY)
    haze_layer.set_editor_property("fog_height_falloff", HAZE_FALLOFF)
    haze_layer.set_editor_property("fog_height_offset", 0.0)
    fc.set_editor_property("second_fog_data", haze_layer)
    fc.set_editor_property("enable_volumetric_fog", True)
    fc.set_editor_property("volumetric_fog_scattering_distribution", 0.6)
    fc.set_editor_property("volumetric_fog_distance", 8000.0)
    base.tag(fog, "Fog", "Lighting")

    ppv = base.spawn(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    ppv.set_editor_property("unbound", True)
    s = ppv.settings
    # Fixed exposure: night stays night instead of being brightened to grey.
    for name, value in (("auto_exposure_min_brightness", EXPOSURE), ("auto_exposure_max_brightness", EXPOSURE),
                        ("bloom_intensity", BLOOM), ("vignette_intensity", VIGNETTE),
                        # Grading, kept small: a little less colour, a little more contrast, cold shadows.
                        ("color_saturation", unreal.Vector4(0.92, 0.92, 0.92, 1.0)),
                        ("color_contrast", unreal.Vector4(1.05, 1.05, 1.05, 1.0)),
                        ("color_gain_shadows", unreal.Vector4(0.95, 1.0, 1.08, 1.0))):
        s.set_editor_property("override_" + name, True)
        s.set_editor_property(name, value)
    ppv.settings = s
    base.tag(ppv, "PostProcess_Night", "Lighting")

    dome = next((a for a in base.actors.get_all_level_actors() if a.get_actor_label() == "SkyDome"), None)
    if dome is None:
        raise RuntimeError("the layout places no sky dome")
    start = LAYOUT["player_start"]["location"]
    weather = base.spawn(unreal.VBWeather, unreal.Vector(start[0], start[1], start[2] + 80.0))
    weather.get_editor_property("rain_shell").set_static_mesh(meshes[LAYOUT["rain"]["mesh"]])
    weather.set_editor_property("moon_light", light)
    weather.set_editor_property("sky_dome", dome)
    weather.set_editor_property("lightning_moon_scale", LIGHTNING_MOON)
    weather.set_editor_property("lightning_sky_scale", LIGHTNING_SKY)
    base.tag(weather, "Weather", "Lighting")
    log(f"night: moon {MOON_LUX} lux from {sky['moon_elevation_deg']} degrees up, sky x {SKY_BRIGHTNESS}, "
        f"mid-grey at {EXPOSURE} cd/m2, mist {[round(c, 3) for c in haze]}")


def place_marks():
    """What the test pilot looks for (vb.Debug.AutoRun 11 and 12): the level's goal, and a spot to wall-run from
    with the wall on its left."""
    goal = next(step for step in LAYOUT["route"] if step["move"] == "goal")["at"]
    mark = base.spawn(unreal.TargetPoint, unreal.Vector(goal[0], goal[1], 100.0))
    base.tag(mark, "Goal", "Play")
    mark.set_editor_property("tags", [unreal.Name(base.TAG), unreal.Name("VBGoal")])
    run = next(step for step in LAYOUT["route"] if step["move"].startswith("wall run"))
    wall_y = run["from"][1]
    spot = base.spawn(unreal.TargetPoint, unreal.Vector(run["to"][0] - 50.0, wall_y - 340.0, 100.0), unreal.Rotator(0.0, 0.0, 180.0))
    base.tag(spot, "WallRunTestSpot", "Play")
    spot.set_editor_property("tags", [unreal.Name(base.TAG), unreal.Name("VBTestWallRun")])


def place_chapter():
    """What makes the level a chapter of the campaign (Source/Vaultborn/World/VBChapter.h): which chapter it is and
    below which height a fall counts, its checkpoints, and the test pilot's route (vb.Debug.AutoRun 17)."""
    chapter = LAYOUT["chapter"]
    info = base.spawn(unreal.VBChapterInfo, unreal.Vector(0.0, 0.0, 400.0))
    info.set_editor_property("stage", unreal.Name(chapter["stage"]))
    info.set_editor_property("chapter", unreal.Name(chapter["chapter"]))
    info.set_editor_property("title", chapter["title"])
    info.set_editor_property("objective", chapter["objective"])
    info.set_editor_property("fall_limit_z", float(chapter["fall_z_cm"]))
    base.tag(info, "ChapterInfo", "Play")
    for point in LAYOUT["checkpoints"]:
        # unreal.Rotator(roll, pitch, yaw)
        actor = base.spawn(unreal.VBCheckpoint, unreal.Vector(*point["location"]), unreal.Rotator(0.0, 0.0, point["yaw"]))
        actor.set_editor_property("checkpoint_id", unreal.Name(point["id"]))
        actor.set_editor_property("order", int(point["order"]))
        actor.set_editor_property("title", point["title"])
        actor.get_editor_property("box").set_editor_property("box_extent", unreal.Vector(*point["box"]))
        base.tag(actor, f"Checkpoint_{point['order']}_{point['id']}", "Play/Checkpoints")
    for point in LAYOUT["pilot"]:
        actor = base.spawn(unreal.VBRoutePoint, unreal.Vector(*point["location"]))
        actor.set_editor_property("order", int(point["order"]))
        actor.set_editor_property("variants", point["variants"])
        actor.set_editor_property("action", unreal.Name(point["action"]) if point["action"] else unreal.Name())
        actor.set_editor_property("gait", unreal.Name(point["gait"]))
        actor.set_editor_property("radius", float(point["radius_cm"]))
        actor.set_editor_property("wait", float(point["wait_s"]))
        actor.set_editor_property("strip", point["strip"])
        actor.set_editor_property("strip_every", int(point["strip_every"]))
        actor.set_editor_property("strip_count", int(point["strip_count"]))
        actor.set_editor_property("note", point["note"])
        base.tag(actor, f"Route_{point['order']:02d}_{point['variants']}", "Play/Route")
    log(f"chapter {chapter['stage']} {chapter['chapter']}: {len(LAYOUT['checkpoints'])} checkpoints, "
        f"{len(LAYOUT['pilot'])} route points, a fall counts below Z {chapter['fall_z_cm']}")


def build():
    materials = stage_materials()
    meshes = base.import_kit(materials, None, None)
    props = base.import_props()
    base.open_or_create_level()
    base.place_pieces(meshes, props)
    base.place_lights()
    place_night(meshes)
    base.place_views()
    place_marks()
    place_chapter()
    start = LAYOUT["player_start"]
    # unreal.Rotator(roll, pitch, yaw)
    base.tag(base.spawn(unreal.PlayerStart, unreal.Vector(*start["location"]), unreal.Rotator(0.0, START_LOOK_UP, start["yaw"])),
             "PlayerStart", "Play")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property("kill_z", float(LAYOUT["kill_z_cm"]))
    if not base.levels.save_current_level():
        raise RuntimeError("saving the level failed")
    log(f"built {base.MAP_PATH}: a fall below Z {LAYOUT['kill_z_cm']} puts the hero back on the ground")


log(f"run as {__name__}")
build()
log("done")
