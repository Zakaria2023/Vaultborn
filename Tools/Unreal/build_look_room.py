"""Vaultborn - build the look room: a neutral place to judge the hero in, inside the Unreal editor.

A matte grey floor under a plain dark-grey sky, one soft key light from his front left, a dim even fill from that
sky, an edge light from behind, fixed exposure, no fog, no grading. A change to the hero's face, hair or clothes
is photographed here before and after, from the same cameras (the test pilot's look test, vb.Debug.AutoRun 6:
front, side, back, upper body, face, eyes, hand), so that what changed is the hero and not the light.
The room is not a place of the game.

What it does (safe to run again; in the level it only replaces actors it created itself):
  creates (or opens) /Game/Vaultborn/Maps/L_LookRoom, removes the actors tagged "VBLookRoom", places floor, sky,
  lights, exposure and the player start, and saves the level.

How to run:
  Command: powershell -File Tools\\Run\\run_cmdlet_py.ps1 -Script Tools\\Unreal\\build_look_room.py -Log VBLookRoom.log
  Pictures: powershell -File Tools\\Run\\run_auto_safe.ps1 -Mode 6 -Marker "screenshot VBAuto_Look_HandBack" -Map /Game/Vaultborn/Maps/L_LookRoom

Units: Unreal centimetres. The hero starts at the origin and faces +X.
"""

import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vb_assets  # noqa: E402  (the folder has to be on the path first)
import build_stage01 as base  # noqa: E402

ROOM_DIR = "/Game/Vaultborn/Environment/LookRoom"
base.TAG = "VBLookRoom"
base.LOG_NAME = "VBLookRoom"
base.OUTLINER = "LookRoom"
base.MAP_PATH = "/Game/Vaultborn/Maps/L_LookRoom"

# One scale for the light. A white card in the key light is 0.95 cd/m2; mid-grey on screen is EXPOSURE: white
# hair lies about a stop and a half above mid-grey and does not burn out, black leather keeps its detail.
EXPOSURE = 0.35
KEY_LUX = 3.0                   # soft, from his front left, above
EDGE_LUX = 2.2                  # from behind his right shoulder: separates dark clothes from the dark sky
SKY_LIGHT = 0.12                # cd/m2 of the plain sky; it is also the fill light (about an eighth of the key)
FLOOR_GREY = "#777777"          # 18 percent grey, matte

log = base.log


def backdrop_material():
    """The plain sky: one grey light value in every direction, marked as sky so that the sky light fills from it."""
    g = vb_assets.Graph(vb_assets.new_material(ROOM_DIR, "M_Look_Sky"))
    material = g.material
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", True)
    vb_assets.set_if_present(material, "is_sky", True)
    g.out(g.mul(g.colour("Colour", unreal.LinearColor(1.0, 1.0, 1.0, 1.0)), g.scalar("Brightness", SKY_LIGHT), -1),
          unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    vb_assets.finish_material(material)
    return material


def shape(path, material, location, scale, label, solid):
    mesh = unreal.load_asset(path)
    if not mesh:
        raise RuntimeError(f"the engine shape {path} was not found")
    actor = base.spawn_mesh(mesh, location, unreal.Rotator(0.0, 0.0, 0.0), scale, label, "Room")
    actor.static_mesh_component.set_material(0, material)
    if not solid:
        actor.set_actor_enable_collision(False)
        actor.static_mesh_component.set_editor_property("cast_shadow", False)
    return actor


def directional(lux, pitch, yaw, source_angle, shadows, label):
    # unreal.Rotator(roll, pitch, yaw)
    light = base.spawn(unreal.DirectionalLight, unreal.Vector(0, 0, 600), unreal.Rotator(0.0, pitch, yaw))
    light.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    comp = light.light_component
    comp.set_intensity(lux)
    comp.set_light_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    comp.set_editor_property("light_source_angle", source_angle)
    comp.set_editor_property("cast_shadows", shadows)
    comp.set_editor_property("atmosphere_sun_light", False)
    base.tag(light, label, "Lighting")


def build():
    floor = vb_assets.surface_instance(ROOM_DIR, "MI_Look_Floor", colours={"Tint": base.colour(FLOOR_GREY)})
    sky = backdrop_material()
    base.open_or_create_level()
    shape("/Engine/BasicShapes/Cube", floor, (0.0, 0.0, -10.0), (80.0, 80.0, 0.2), "Floor", True)      # 80 m, top at Z 0
    shape("/Engine/BasicShapes/Sphere", sky, (0.0, 0.0, 0.0), (900.0, 900.0, 900.0), "Sky", False)     # 450 m away

    directional(KEY_LUX, -40.0, 155.0, 8.0, True, "Key")        # travels toward -X and a little +Y: onto his front left
    directional(EDGE_LUX, -28.0, -35.0, 3.0, False, "Edge")     # from behind his right shoulder
    fill = base.spawn(unreal.SkyLight, unreal.Vector(0, 0, 400))
    fill.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    fill.light_component.set_editor_property("real_time_capture", True)
    fill.light_component.set_intensity(1.0)
    base.tag(fill, "Fill_SkyLight", "Lighting")

    ppv = base.spawn(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    ppv.set_editor_property("unbound", True)
    s = ppv.settings
    for name, value in (("auto_exposure_min_brightness", EXPOSURE), ("auto_exposure_max_brightness", EXPOSURE),
                        ("bloom_intensity", 0.15), ("vignette_intensity", 0.0)):
        s.set_editor_property("override_" + name, True)
        s.set_editor_property(name, value)
    ppv.settings = s
    base.tag(ppv, "PostProcess_Neutral", "Lighting")

    base.tag(base.spawn(unreal.PlayerStart, unreal.Vector(0.0, 0.0, 100.0)), "PlayerStart", "Play")
    if not base.levels.save_current_level():
        raise RuntimeError("saving the level failed")
    log(f"built {base.MAP_PATH}: key {KEY_LUX} lux, edge {EDGE_LUX} lux, sky {SKY_LIGHT} cd/m2, mid-grey at {EXPOSURE} cd/m2")


build()
log("done")
