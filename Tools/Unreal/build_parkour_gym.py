"""Vaultborn - build the Milestone 1 parkour gym inside the Unreal editor.

What it does (safe to run again; it only replaces actors it created itself):
  1. Imports the gothic blockout kit FBX files from Art/Environment/GothicBlockout
     into /Game/Vaultborn/Environment/GothicBlockout and sets their collision to
     "complex as simple" (the capsule collides with the real shape, holes included).
  2. Creates (or opens) /Game/Vaultborn/Maps/L_ParkourGym.
  3. Removes actors tagged "VBGym" and rebuilds the course, a night lighting rig and labels.
  4. Saves the level and, with --screenshot, writes Saved/Screenshots/VBGym_*.png.
     --shots-only skips steps 1-3 and only opens the level and takes the screenshots.

How to run:
  Editor:  Tools > Execute Python Script... > pick this file
  Command: UnrealEditor.exe Vaultborn.uproject -ExecCmds="py <path>/build_parkour_gym.py --screenshot"
           (-ExecutePythonScript also works but quits the editor when the script ends)

Units: Unreal centimetres. The course runs along +X; the lane is centred on Y = 0.
"""

import math
import os
import sys
import time

import unreal

TAG = "VBGym"
KIT_DIR = "/Game/Vaultborn/Environment/GothicBlockout"
MAP_PATH = "/Game/Vaultborn/Maps/L_ParkourGym"
PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
FBX_DIR = os.path.join(PROJECT_DIR, "Art", "Environment", "GothicBlockout")
SHOTS_ONLY = "--shots-only" in sys.argv          # just open the level and take screenshots
SCREENSHOT = "--screenshot" in sys.argv or SHOTS_ONLY

KIT = [
    "SM_GB_Wall_400", "SM_GB_Wall_Window_400", "SM_GB_Wall_Door_400", "SM_GB_Ledge_400",
    "SM_GB_Buttress_1200", "SM_GB_Beam_400", "SM_GB_Floor_400", "SM_GB_Stairs_200x400",
    "SM_GB_LowWall_Vault_100", "SM_GB_Block_Mantle_200", "SM_GB_Roof_Gable_400",
    "SM_GB_GasLamp_300", "SM_GB_RiftCrystal_Cluster",
]

asset_lib = unreal.EditorAssetLibrary
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
mesh_tools = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)


def log(msg):
    unreal.log(f"[VBGym] {msg}")


def enum_value(enum_type, *names):
    """Unreal's Python enum names sometimes keep the C++ prefix (CTF_...) and sometimes drop it."""
    for n in names:
        if hasattr(enum_type, n):
            return getattr(enum_type, n)
    raise AttributeError(f"{enum_type} has none of {names}")


COMPLEX_AS_SIMPLE = enum_value(unreal.CollisionTraceFlag, "CTF_USE_COMPLEX_AS_SIMPLE", "USE_COMPLEX_AS_SIMPLE")
TEXT_CENTER = enum_value(unreal.HorizTextAligment, "EHTA_CENTER", "CENTER")


# ----------------------------------------------------------------------------- 1. import
def import_kit():
    tasks = []
    for name in KIT:
        fbx = os.path.join(FBX_DIR, name + ".fbx")
        if not os.path.isfile(fbx):
            unreal.log_error(f"[VBGym] missing {fbx} - run Tools/Blender/build_gothic_blockout_kit.py first")
            continue
        if asset_lib.does_asset_exist(f"{KIT_DIR}/{name}"):
            continue
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", fbx)
        task.set_editor_property("destination_path", KIT_DIR)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", True)
        tasks.append(task)
    if tasks:
        log(f"importing {len(tasks)} kit meshes...")
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)

    meshes = {}
    for name in KIT:
        path = f"{KIT_DIR}/{name}"
        mesh = asset_lib.load_asset(path) if asset_lib.does_asset_exist(path) else None
        if not isinstance(mesh, unreal.StaticMesh):
            # Some importers add a suffix; fall back to searching the folder.
            for p in asset_lib.list_assets(KIT_DIR, recursive=True, include_folder=False):
                if p.split(".")[-1].startswith(name):
                    candidate = asset_lib.load_asset(p)
                    if isinstance(candidate, unreal.StaticMesh):
                        mesh = candidate
                        break
        if not isinstance(mesh, unreal.StaticMesh):
            unreal.log_error(f"[VBGym] could not find static mesh {name} after import")
            continue
        if mesh_tools.get_collision_complexity(mesh) != COMPLEX_AS_SIMPLE:
            mesh_tools.set_collision_complexity(mesh, COMPLEX_AS_SIMPLE)
            asset_lib.save_loaded_asset(mesh, only_if_is_dirty=False)
        meshes[name] = mesh
        box = mesh.get_bounding_box()
        log(f"{name}: min {box.min.x:.0f},{box.min.y:.0f},{box.min.z:.0f}  max {box.max.x:.0f},{box.max.y:.0f},{box.max.z:.0f}")
    return meshes


# ----------------------------------------------------------------------------- placement helpers
def rotate_xy(x, y, yaw_deg):
    a = math.radians(yaw_deg)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def rotated_min(box, yaw, scale=(1, 1, 1)):
    xs, ys = [], []
    for x in (box.min.x * scale[0], box.max.x * scale[0]):
        for y in (box.min.y * scale[1], box.max.y * scale[1]):
            rx, ry = rotate_xy(x, y, yaw)
            xs.append(rx)
            ys.append(ry)
    return min(xs), min(ys), min(box.min.z * scale[2], box.max.z * scale[2])


def tag(actor, label, folder):
    actor.set_editor_property("tags", [unreal.Name(TAG)])
    actor.set_actor_label(label)
    actor.set_folder_path(f"VBGym/{folder}")
    return actor


def spawn_mesh(mesh, location, yaw=0.0, scale=(1, 1, 1), label=None, folder="Course"):
    actor = actors.spawn_actor_from_object(mesh, unreal.Vector(*location), unreal.Rotator(0, 0, yaw))
    actor.set_actor_scale3d(unreal.Vector(*scale))
    return tag(actor, label or mesh.get_name(), folder)


def place_min(mesh, corner, yaw=0.0, ref=None, **kw):
    """Place a mesh so its rotated bounding box starts at `corner` (x, y, z).
    `ref` = use another mesh's bounds (e.g. all wall variants share the plain wall's footprint)."""
    mx, my, mz = rotated_min((ref or mesh).get_bounding_box(), yaw, kw.get("scale", (1, 1, 1)))
    return spawn_mesh(mesh, (corner[0] - mx, corner[1] - my, corner[2] - mz), yaw, **kw)


def facing_yaw(local_front, want):
    """Yaw that turns the mesh's local front direction (x, y) toward `want` (x, y)."""
    return math.degrees(math.atan2(want[1], want[0]) - math.atan2(local_front[1], local_front[0]))


def label_text(text, location, yaw=180.0, size=38.0, color=unreal.Color(255, 190, 120, 255)):
    actor = actors.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(*location), unreal.Rotator(0, 0, yaw))
    comp = actor.text_render
    comp.set_text(text)
    comp.set_world_size(size)
    comp.set_text_render_color(color)
    comp.set_editor_property("horizontal_alignment", TEXT_CENTER)
    return tag(actor, "Label", "Labels")


def point_light(location, color, intensity_cd, radius, label, folder="Lighting"):
    actor = actors.spawn_actor_from_class(unreal.PointLight, unreal.Vector(*location))
    comp = actor.point_light_component
    comp.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    comp.set_intensity(intensity_cd)
    comp.set_light_color(color)
    comp.set_attenuation_radius(radius)
    comp.set_editor_property("source_radius", 6.0)
    # Many small shadowed lights are expensive on a laptop GPU; the moon casts the shadows.
    comp.set_editor_property("cast_shadows", False)
    return tag(actor, label, folder)


# ----------------------------------------------------------------------------- 2/3. level
def open_or_create_level():
    if asset_lib.does_asset_exist(MAP_PATH):
        levels.load_level(MAP_PATH)
        removed = 0
        for a in actors.get_all_level_actors():
            if TAG in [str(t) for t in a.tags]:
                actors.destroy_actor(a)
                removed += 1
        log(f"opened existing {MAP_PATH}, removed {removed} old gym actors")
    else:
        if not levels.new_level(MAP_PATH, False):
            raise RuntimeError(f"could not create {MAP_PATH}")
        log(f"created {MAP_PATH}")


def build_course(m):
    # Blender +Y may arrive as Unreal -Y. Detect it from the window wall: its sill sticks out of the FRONT face.
    win = m["SM_GB_Wall_Window_400"].get_bounding_box()
    plain = m["SM_GB_Wall_400"].get_bounding_box()
    front_sign = 1.0 if win.max.y > plain.max.y + 1.0 else -1.0     # local front direction along Y
    wall_front = (0.0, front_sign)
    log(f"wall front faces local {'+' if front_sign > 0 else '-'}Y")

    # Stairs climb toward the wall-front's opposite side in Blender (+Y there = back). Climb dir = -front.
    stairs_climb = (0.0, -front_sign)

    # ---- ground: 400 cm tiles covering X -800..6800, Y -1200..1200
    for ix in range(-2, 17):
        for iy in range(-3, 3):
            place_min(m["SM_GB_Floor_400"], (ix * 400, iy * 400, -20), folder="Ground", label=f"Floor_{ix}_{iy}")

    # ---- side facades (two storeys) facing the lane, with grabbable cornices for later ledge work
    for side, want, y_face in ((+1, (0, -1), 800), (-1, (0, 1), -800)):
        yaw = facing_yaw(wall_front, want)
        for ix in range(-2, 17):
            x0 = ix * 400
            for storey in range(2):
                # Ground floor stays plain from X -800 to 4800: that stretch is for wall running
                # (window holes would end a run) and running up to the 4 m cornice.
                ground_window = ix % 3 == 1 and not (-2 <= ix <= 11)
                kind = "SM_GB_Wall_Window_400" if (storey == 1 or ground_window) else "SM_GB_Wall_400"
                y0 = y_face if side > 0 else y_face - 50
                place_min(m[kind], (x0, y0, storey * 400), yaw, ref=m["SM_GB_Wall_400"], folder="Facades")
                ledge_y = y_face - 35 if side > 0 else y_face
                place_min(m["SM_GB_Ledge_400"], (x0, ledge_y, storey * 400 + 375), yaw, folder="Facades")
            # Buttresses stick out 60 cm and would stop a wall run: none on the left-hand
            # wall-run stretch (X -800..4800).
            wall_run_zone = side < 0 and -2 <= ix <= 11
            if ix % 2 == 0 and not wall_run_zone:
                bx = x0 + 200
                by = y_face - 30 if side > 0 else y_face + 30
                spawn_mesh(m["SM_GB_Buttress_1200"], (bx, by, 0), 0, (1, 1, 0.75), folder="Facades")
            place_min(m["SM_GB_Roof_Gable_400"], (x0, y_face if side > 0 else y_face - 400, 800),
                      facing_yaw(wall_front, want), folder="Facades")

    # ---- cathedral front closing the far end (faces -X), door in the middle
    yaw_end = facing_yaw(wall_front, (-1, 0))
    for iy in range(-3, 3):
        for storey in range(3):
            kind = "SM_GB_Wall_Door_400" if (storey == 0 and iy == -1) else (
                "SM_GB_Wall_Window_400" if storey >= 1 else "SM_GB_Wall_400")
            place_min(m[kind], (6800, iy * 400, storey * 400), yaw_end, ref=m["SM_GB_Wall_400"], folder="Cathedral")
    for y in (-1200, -400, 400, 1150):
        spawn_mesh(m["SM_GB_Buttress_1200"], (6770, y, 0), 0, (1.3, 1.3, 1.4), folder="Cathedral")

    # ---- the course (lane Y -100..100)
    # 1) two low walls to jump over (1 m)
    yaw_wide = 90.0
    for x in (500, 850):
        place_min(m["SM_GB_LowWall_Vault_100"], (x, -100, 0), yaw_wide, label="LowWall_Jump", folder="Course")
    # 2) stairs up to 2 m
    stairs_yaw = facing_yaw(stairs_climb, (1, 0))
    place_min(m["SM_GB_Stairs_200x400"], (1300, -100, 0), stairs_yaw, label="Stairs_Up", folder="Course")
    # 3) rooftop blocks (2 m tall) with growing gaps: 150, 250, 350, 550 (sprint!)
    x = 1700
    blocks = [(2, 0), (1, 150), (1, 250), (1, 350), (2, 550)]
    for count, gap in blocks:
        x += gap
        for _ in range(count):
            place_min(m["SM_GB_Block_Mantle_200"], (x, -100, 0), label=f"Block_gap{gap}", folder="Course")
            x += 200
    beam_start = x
    # 4) balance beam (25 cm wide, 4 m long) to a last block, then a drop (test coyote time)
    place_min(m["SM_GB_Beam_400"], (beam_start, -12.5, 175), label="Beam_Balance", folder="Course")
    place_min(m["SM_GB_Block_Mantle_200"], (beam_start + 400, -100, 0), label="Block_End", folder="Course")
    # 5) a 3 m wall on the lane: too tall to climb straight onto, so jump and grab the edge
    block = m["SM_GB_Block_Mantle_200"]
    place_min(block, (beam_start + 750, -100, 0), scale=(1, 1, 1.5), label="Block_Hang_300", folder="Course")
    # side practice (+Y): vault wall and climb-onto block
    place_min(block, (1300, 300, 0), label="Block_ClimbOnto_200", folder="Practice")
    place_min(m["SM_GB_LowWall_Vault_100"], (1000, 300, 0), yaw_wide, label="LowWall_Vault_100", folder="Practice")
    # side practice (-Y): hang heights 2.6 / 3.0 / 3.4 m and a 6 m ledge to shimmy along
    for i, z_scale in enumerate((1.3, 1.5, 1.7)):
        place_min(block, (1800 + i * 600, -560, 0), scale=(1, 1, z_scale), label=f"Block_Hang_{int(z_scale * 200)}", folder="Practice")
    place_min(block, (3700, -560, 0), scale=(3, 1, 1.6), label="Block_Shimmy_320", folder="Practice")

    # ---- dodge arena: crystals to weave between
    for i, (cx, cy) in enumerate([(5600, -350), (5900, 250), (6200, -150), (6400, 450), (5500, 380), (6300, -600)]):
        s = 0.8 + 0.15 * (i % 3)
        spawn_mesh(m["SM_GB_RiftCrystal_Cluster"], (cx, cy, 0), i * 47.0, (s, s, s), label="RiftCrystal", folder="Arena")
        point_light((cx, cy, 120), unreal.LinearColor(0.55, 0.25, 1.0, 1.0), 25.0, 700, "CrystalGlow", "Arena")

    # ---- gas lamps along both sides of the lane, each with a warm light at its head
    lamp_box = m["SM_GB_GasLamp_300"].get_bounding_box()
    arm_y = lamp_box.max.y if abs(lamp_box.max.y) > abs(lamp_box.min.y) else lamp_box.min.y
    for lx in range(200, 6400, 800):
        for side in (+1, -1):
            # the lamp arm should reach toward the lane centre
            want = (0, -side)
            yaw = facing_yaw((0, 1 if arm_y > 0 else -1), want)
            ly = side * 560
            spawn_mesh(m["SM_GB_GasLamp_300"], (lx, ly, 0), yaw, label="GasLamp", folder="Lamps")
            hx, hy = rotate_xy(0, arm_y, yaw)
            point_light((lx + hx, ly + hy, 255), unreal.LinearColor(1.0, 0.62, 0.3, 1.0), 45.0, 1400, "LampLight", "Lamps")

    # ---- labels (face the player, who looks toward +X)
    label_text("VAULTBORN  -  PARKOUR GYM", (150, 0, 330), size=46)
    label_text("1  Run into the low walls to vault them", (420, 0, 200))
    label_text("2  Stairs up", (1250, 0, 280))
    label_text("3  Gaps: 1.5 m  2.5 m  3.5 m  (fall short? you grab the edge)", (2050, 0, 360), size=30)
    label_text("4  5.5 m gap: SPRINT first (hold Shift / L3)", (3700, 0, 380))
    label_text("5  Balance beam, then run off the edge and jump late (coyote time)", (beam_start, 0, 380), size=30)
    label_text("6  3 m wall: jump, grab the edge, Space to climb up", (beam_start + 700, 0, 420), size=30)
    label_text("7  Dodge between the crystals (Ctrl / B)", (5600, 0, 260))
    label_text("Practice: vault the low wall, Space at the block to climb on", (1150, 400, 300), size=24,
               color=unreal.Color(170, 170, 190, 255))
    label_text("Practice: jump and grab 2.6 / 3.0 / 3.4 m ledges. Hanging: A/D shimmy, Space climb, Ctrl drop",
               (2700, -460, 420), size=24, color=unreal.Color(170, 170, 190, 255))
    label_text("WALL RUN: run along a wall, jump toward it at an angle. Space again = wall jump",
               (900, -620, 330), size=24, color=unreal.Color(255, 150, 90, 255))
    label_text("RUN UP: run straight at the wall + Space, grab the 4 m cornice",
               (900, 620, 330), size=24, color=unreal.Color(255, 150, 90, 255))
    return beam_start


def build_lighting():
    # Moon: cold, low, soft shadows.
    moon = actors.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1000), unreal.Rotator(0, -32, 35))
    mc = moon.light_component
    mc.set_intensity(1.5)                          # lux; night is faked brighter than reality
    mc.set_light_color(unreal.LinearColor(0.62, 0.72, 1.0, 1.0))
    mc.set_editor_property("atmosphere_sun_light", True)
    mc.set_editor_property("light_source_angle", 1.5)
    tag(moon, "Moon_DirectionalLight", "Lighting")

    tag(actors.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0)), "SkyAtmosphere", "Lighting")

    sky = actors.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 600))
    sc = sky.light_component
    sc.set_editor_property("real_time_capture", True)
    sc.set_intensity(1.0)
    tag(sky, "SkyLight", "Lighting")

    fog = actors.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, -100))
    fc = fog.component
    fc.set_editor_property("fog_density", 0.035)
    fc.set_editor_property("fog_height_falloff", 0.25)
    fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.025, 0.03, 0.06, 1.0))
    fc.set_editor_property("enable_volumetric_fog", True)
    fc.set_editor_property("volumetric_fog_scattering_distribution", 0.6)
    tag(fog, "VolumetricFog", "Lighting")

    ppv = actors.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    ppv.set_editor_property("unbound", True)
    s = ppv.settings
    # Fixed exposure: keeps the night dark instead of auto-brightening to grey.
    s.set_editor_property("override_auto_exposure_min_brightness", True)
    s.set_editor_property("auto_exposure_min_brightness", 0.3)
    s.set_editor_property("override_auto_exposure_max_brightness", True)
    s.set_editor_property("auto_exposure_max_brightness", 0.3)
    s.set_editor_property("override_bloom_intensity", True)
    s.set_editor_property("bloom_intensity", 0.8)
    s.set_editor_property("override_vignette_intensity", True)
    s.set_editor_property("vignette_intensity", 0.45)
    s.set_editor_property("override_film_grain_intensity", True)
    s.set_editor_property("film_grain_intensity", 0.12)
    ppv.settings = s
    tag(ppv, "PostProcess_Night", "Lighting")


def build():
    meshes = import_kit()
    missing = [n for n in KIT if n not in meshes]
    if missing:
        raise RuntimeError(f"kit meshes missing: {missing}")
    open_or_create_level()
    build_course(meshes)
    build_lighting()
    start = actors.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(0, 0, 110), unreal.Rotator(0, 0, 0))
    tag(start, "PlayerStart", "Course")
    if not levels.save_current_level():
        unreal.log_error("[VBGym] saving the level failed")
    log(f"built {MAP_PATH}")


# ----------------------------------------------------------------------------- 4. screenshots
# Rendered with SceneCapture2D actors into render targets, so they work even when the editor
# window is in the background (the level viewport stops drawing then).
SHOTS = [
    ("VBGym_Start", unreal.Vector(-450, -260, 260), unreal.Rotator(0, -8, 12)),
    ("VBGym_Rooftops", unreal.Vector(1300, -600, 700), unreal.Rotator(0, -28, 25)),   # inside the street, above the course
    ("VBGym_Arena", unreal.Vector(4600, 0, 300), unreal.Rotator(0, -6, 0)),
]
SHOT_START_S = 150.0     # wall-clock seconds after launch: let shaders compile first
SHOT_SETTLE_S = 20.0     # captures render every frame for this long (Lumen converges), then export
_state = {"t0": time.time(), "captures": [], "handle": None, "phase": 0}


def _start_captures():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for name, loc, rot in SHOTS:
        rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900, enum_value(unreal.TextureRenderTargetFormat, "RTF_RGBA8", "RGBA8"))
        cap = actors.spawn_actor_from_class(unreal.SceneCapture2D, loc, rot, True)
        comp = cap.capture_component2d
        comp.set_editor_property("texture_target", rt)
        comp.set_editor_property("capture_source", enum_value(unreal.SceneCaptureSource, "SCS_FINAL_COLOR_LDR", "FINAL_COLOR_LDR"))
        comp.set_editor_property("capture_every_frame", True)
        comp.set_editor_property("fov_angle", 90.0)
        _state["captures"].append((name, cap, rt))
    log("scene captures started")


def _export_captures():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    out_dir = os.path.join(PROJECT_DIR, "Saved", "Screenshots")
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


if SHOTS_ONLY:
    levels.load_level(MAP_PATH)
else:
    build()
if SCREENSHOT:
    _state["handle"] = unreal.register_slate_post_tick_callback(_tick)
