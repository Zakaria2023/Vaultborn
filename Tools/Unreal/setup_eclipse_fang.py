"""Vaultborn - brings Eclipse Fang, the hero's sword, into the project and writes the weapon asset the game reads.

Run in the Vaultborn project after Tools/Blender/build_eclipse_fang.py, with the editor and the game closed.
It compiles materials, so it needs a real graphics device (no -nullrhi):

    UnrealEditor-Cmd.exe "<Vaultborn.uproject>" -ExecutePythonScript="<this file>" -unattended -nosplash -RenderOffscreen

What it does (safe to re-run; it only writes Vaultborn's own assets):
  1. Imports Art/Weapons/EclipseFang/T_EclipseFang_*.png as mask textures.
  2. Makes the shared materials /Game/Vaultborn/Weapons/Shared/M_VB_WeaponSurface (metal, leather, lacquer and
     cloth with engraving and a glow the game can drive) and M_VB_EnergyPulse (the shell of light of a
     transformation). Their node graphs are rebuilt from this file on every run: change them here, not in the editor.
  3. Makes one material instance per surface of the sword (MI_EclipseFang_*) and sets its values (every run).
  4. Imports the five meshes without letting the importer invent materials, assigns the instances by slot
     name, checks the sockets, and gives the swords and the scabbard two reduced detail levels.
  5. Writes /Game/Vaultborn/Weapons/EclipseFang/DA_EclipseFang (UVBWeaponDefinition): both forms, where they are
     held and carried, the sword hand's grip and the left hand's rest on the scabbard (all worked out from the
     mannequin's reference pose), combat numbers, transformation values.
"""

import json
import math
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.normpath(os.path.join(HERE, "..", "..", "Art"))
SRC = os.path.join(ART, "Weapons", "EclipseFang")
REF_POSE = os.path.join(ART, "Characters", "Ren", "mannequin_ref_pose.json")
DST = "/Game/Vaultborn/Weapons/EclipseFang"
SHARED = "/Game/Vaultborn/Weapons/Shared"
MESHES = ["SM_EclipseFang_Sealed", "SM_EclipseFang_Awakened", "SM_EclipseFang_Scabbard",
          "SM_EclipseFang_RibbonShort", "SM_EclipseFang_RibbonLong"]
WITH_LODS = MESHES[:3]
SOCKETS = {"SM_EclipseFang_Sealed": ["BladeBase", "BladeTip", "Ribbon"],
           "SM_EclipseFang_Awakened": ["BladeBase", "BladeTip", "Ribbon"],
           "SM_EclipseFang_Scabbard": ["RingA", "RingB"]}

ENERGY = unreal.LinearColor(0.47, 0.74, 1.0, 1.0)        # "energy white-blue" #B9DFFF, a little more saturated so it survives bloom

# One instance per surface. Colours are linear. Tiling: how often the detail texture repeats along the part.
SURFACES = {
    # Blackened steel, engraved. GlyphGlow 0.4: at the awakened form's full glow the signs ran together into a white strip.
    "EF_Blade": dict(BaseColor=(0.020, 0.021, 0.026), Metallic=1.0, Roughness=0.33, RoughnessVariation=0.22,
                     DetailTiling=3.0, GlyphAmount=1.0, GlyphGlow=0.4),
    "EF_Edge": dict(BaseColor=(0.80, 0.82, 0.86), Metallic=1.0, Roughness=0.14, RoughnessVariation=0.10, DetailTiling=6.0),
    "EF_Silver": dict(BaseColor=(0.58, 0.61, 0.66), Metallic=1.0, Roughness=0.30, RoughnessVariation=0.25,
                      DetailTiling=2.0, OrnamentAmount=0.8, OrnamentTiling=3.0),          # worn, chased silver fittings
    "EF_DarkMetal": dict(BaseColor=(0.030, 0.031, 0.037), Metallic=1.0, Roughness=0.40, RoughnessVariation=0.25, DetailTiling=2.0),
    "EF_Grip": dict(BaseColor=(0.013, 0.012, 0.013), Metallic=0.0, Roughness=0.58, RoughnessVariation=0.35,
                    DetailTiling=5.0, GrainAmount=1.0),                                    # black leather
    "EF_Lacquer": dict(BaseColor=(0.005, 0.005, 0.007), Metallic=0.0, Roughness=0.12, RoughnessVariation=0.10,
                       DetailTiling=2.0, GrainAmount=1.0),
    "EF_Ribbon": dict(BaseColor=(0.010, 0.030, 0.130), Metallic=0.0, Roughness=0.78, RoughnessVariation=0.30,
                      DetailTiling=8.0, GrainAmount=1.0),                                  # midnight-blue cloth
    "EF_Energy": dict(BaseColor=(0.10, 0.20, 0.45), Metallic=0.0, Roughness=0.30, SelfGlow=1.0),
}

asset_lib = unreal.EditorAssetLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
mat_lib = unreal.MaterialEditingLibrary


def log(msg):
    unreal.log(f"[VBSword] {msg}")


def fail(msg):
    unreal.log_error(f"[VBSword] {msg}")
    raise RuntimeError(msg)


# ---------------------------------------------------------------- textures
def import_texture(name):
    path = f"{DST}/{name}"
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", os.path.join(SRC, name + ".png"))
    task.set_editor_property("destination_path", DST)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    asset_tools.import_asset_tasks([task])
    texture = asset_lib.load_asset(path) if asset_lib.does_asset_exist(path) else None
    if not isinstance(texture, unreal.Texture2D):
        fail(f"no texture {path} after import")
    texture.set_editor_property("srgb", False)                                       # masks, not colours
    texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    asset_lib.save_loaded_asset(texture, False)
    log(f"texture {name}: {texture.blueprint_get_size_x()} x {texture.blueprint_get_size_y()}")
    return texture


# ---------------------------------------------------------------- materials
class Graph:
    """Small helper around MaterialEditingLibrary: nodes by class, wires by pin name."""

    def __init__(self, material):
        self.material = material
        self.row = 0

    def node(self, cls, column=-1, **properties):
        self.row += 1
        expression = mat_lib.create_material_expression(self.material, cls, column * 260, self.row * 110 - 900)
        for key, value in properties.items():
            expression.set_editor_property(key, value)
        return expression

    def scalar(self, name, default, column=-6):
        return self.node(unreal.MaterialExpressionScalarParameter, column, parameter_name=name, default_value=default,
                         group="Vaultborn")

    def colour(self, name, default, column=-6):
        return self.node(unreal.MaterialExpressionVectorParameter, column, parameter_name=name, default_value=default,
                         group="Vaultborn")

    def wire(self, source, target, pin, output=""):
        """Connects source's output to target's input `pin` ("" = its only input)."""
        names = [str(n) for n in mat_lib.get_material_expression_input_names(target)]
        match = names[0] if (pin == "" and names) else next((n for n in names if n.lower() == pin.lower()), None)
        if match is None:
            fail(f"{target.get_class().get_name()} has no input '{pin}' (it has {names})")
        if not mat_lib.connect_material_expressions(source, output, target, match):
            fail(f"could not connect {source.get_class().get_name()}.{output or 'out'} to {target.get_class().get_name()}.{match}")

    def combine(self, cls, a, b, column, a_out="", b_out=""):
        """A two-input maths node. a / b: a node, or a number for the node's own constant."""
        node = self.node(cls, column)
        for value, pin, out, constant in ((a, "A", a_out, "const_a"), (b, "B", b_out, "const_b")):
            if isinstance(value, (int, float)):
                node.set_editor_property(constant, float(value))
            else:
                self.wire(value, node, pin, out)
        return node

    def mul(self, a, b, column=-3, a_out="", b_out=""):
        return self.combine(unreal.MaterialExpressionMultiply, a, b, column, a_out, b_out)

    def add(self, a, b, column=-3, a_out="", b_out=""):
        return self.combine(unreal.MaterialExpressionAdd, a, b, column, a_out, b_out)

    def one_minus(self, a, column=-3):
        node = self.node(unreal.MaterialExpressionOneMinus, column)
        self.wire(a, node, "")
        return node

    def out(self, source, prop, output=""):
        if not mat_lib.connect_material_property(source, output, prop):
            fail(f"could not connect to {prop}")


def new_material(name):
    """The material asset with an empty graph: the existing one emptied, or a new one."""
    path = f"{SHARED}/{name}"
    if asset_lib.does_asset_exist(path):
        material = asset_lib.load_asset(path)
        if not isinstance(material, unreal.Material):
            fail(f"{path} is not a material")
        mat_lib.delete_all_material_expressions(material)
        return material
    material = asset_tools.create_asset(name, SHARED, unreal.Material, unreal.MaterialFactoryNew())
    if not isinstance(material, unreal.Material):
        fail(f"could not create {path}")
    return material


def finish_material(material):
    mat_lib.layout_material_expressions(material)
    mat_lib.recompile_material(material)        # raises without a renderer: run with -RenderOffscreen
    if not asset_lib.save_loaded_asset(material, False):
        fail(f"could not save {material.get_path_name()}")
    log(f"built {material.get_path_name()}")


def surface_material(glyphs, detail):
    """Metal, leather, lacquer, cloth: one material, told apart by its instance values.

    Base colour, metallic and roughness are plain values; the detail texture breaks up the roughness
    (R brushed streaks or G fine grain) and chases an ornament into it (B); the glyph texture engraves the
    surface along the part's own UVs. Glow lights the engraving (and SelfGlow whole surfaces); Overdrive
    turns everything to light for a transformation.
    """
    g = Graph(new_material("M_VB_WeaponSurface"))
    g.material.set_editor_property("used_with_spline_meshes", True)     # the ribbon is drawn as a bent (spline) mesh
    masks = unreal.MaterialSamplerType.SAMPLERTYPE_MASKS

    base = g.colour("BaseColor", unreal.LinearColor(0.05, 0.05, 0.06, 1.0))
    metallic = g.scalar("Metallic", 1.0)
    roughness = g.scalar("Roughness", 0.35)
    variation = g.scalar("RoughnessVariation", 0.2)
    grain_amount = g.scalar("GrainAmount", 0.0)
    detail_tiling = g.scalar("DetailTiling", 3.0)
    ornament_amount = g.scalar("OrnamentAmount", 0.0)
    ornament_tiling = g.scalar("OrnamentTiling", 3.0)
    glyph_amount = g.scalar("GlyphAmount", 0.0)
    glyph_glow = g.scalar("GlyphGlow", 1.0)                 # how much of Glow the engraving takes (thin lines bloom together fast)
    glow_colour = g.colour("GlowColor", ENERGY)
    glow = g.scalar("Glow", 0.0)
    self_glow = g.scalar("SelfGlow", 0.0)
    overdrive = g.scalar("Overdrive", 0.0)
    overdrive_boost = g.scalar("OverdriveBoost", 10.0)      # a blade of light whose shape still reads through the bloom

    uv = g.node(unreal.MaterialExpressionTextureCoordinate, -6)
    detail_object = g.node(unreal.MaterialExpressionTextureObjectParameter, -6, parameter_name="DetailTexture",
                           texture=detail, sampler_type=masks, group="Vaultborn")
    detail_sample = g.node(unreal.MaterialExpressionTextureSample, -4, sampler_type=masks)
    g.wire(detail_object, detail_sample, "Tex")
    g.wire(g.mul(uv, detail_tiling, -5), detail_sample, "UVs")
    ornament_sample = g.node(unreal.MaterialExpressionTextureSample, -4, sampler_type=masks)
    g.wire(detail_object, ornament_sample, "Tex")
    g.wire(g.mul(uv, ornament_tiling, -5), ornament_sample, "UVs")
    glyph_sample = g.node(unreal.MaterialExpressionTextureSampleParameter2D, -4, parameter_name="GlyphTexture",
                          texture=glyphs, sampler_type=masks, group="Vaultborn")

    engraved = g.mul(glyph_sample, glyph_amount, -3, a_out="R")            # 0..1 where a sign is cut
    chased = g.mul(ornament_sample, ornament_amount, -3, a_out="B")        # 0..1 where the ornament is cut

    # Base colour: cuts are darker.
    colour = g.mul(base, g.one_minus(g.mul(engraved, 0.7, -3), -2), -1)
    colour = g.mul(colour, g.one_minus(g.mul(chased, 0.55, -3), -2), -1)
    g.out(colour, unreal.MaterialProperty.MP_BASE_COLOR)
    g.out(metallic, unreal.MaterialProperty.MP_METALLIC)

    # Roughness: the value, pushed up and down by the streaks or the grain, rougher inside the ornament's cuts.
    pattern = g.node(unreal.MaterialExpressionLinearInterpolate, -3)
    g.wire(detail_sample, pattern, "A", "R")
    g.wire(detail_sample, pattern, "B", "G")
    g.wire(grain_amount, pattern, "Alpha")
    rough = g.add(roughness, g.mul(g.add(pattern, -0.5, -2), variation, -2), -1)
    rough = g.add(rough, g.mul(chased, 0.3, -2), -1)
    saturate = g.node(unreal.MaterialExpressionSaturate, -1)
    g.wire(rough, saturate, "")
    g.out(saturate, unreal.MaterialProperty.MP_ROUGHNESS)

    # Light: GlowColor * (Glow * (engraving * GlyphGlow + SelfGlow) + Overdrive * OverdriveBoost)
    lit = g.mul(g.add(g.mul(engraved, glyph_glow, -3), self_glow, -2), glow, -2)
    lit = g.add(lit, g.mul(overdrive, overdrive_boost, -2), -1)
    g.out(g.mul(glow_colour, lit, 0), unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    finish_material(g.material)
    return g.material


def pulse_material():
    """The shell of light that bursts from the weapon: mostly its rim shows, so it reads as an expanding ring.

    Additive: what reaches the screen is emissive x opacity. Opacity stays at its default of 1 (the first
    version also wired the rim into it, which squared the rim and left the ring too faint to see).
    """
    g = Graph(new_material("M_VB_EnergyPulse"))
    g.material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    g.material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    g.material.set_editor_property("two_sided", True)
    colour = g.colour("GlowColor", ENERGY)
    fade = g.scalar("Fade", 1.0)
    # A thin rim and nothing inside: with a softer rim (exponent 3) and a little light inside it was a white dome
    # over the hero that hid the whole scene.
    intensity = g.scalar("Intensity", 5.0)
    rim = g.node(unreal.MaterialExpressionFresnel, -4, exponent=5.0, base_reflect_fraction=0.0)
    strength = g.mul(g.mul(rim, fade, -3), intensity, -2)
    g.out(g.mul(colour, strength, -1), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    finish_material(g.material)
    return g.material


def surface_instances(parent):
    instances = {}
    for slot, values in SURFACES.items():
        name = "MI_EclipseFang_" + slot[3:]
        path = f"{DST}/{name}"
        if asset_lib.does_asset_exist(path):
            instance = asset_lib.load_asset(path)
        else:
            instance = asset_tools.create_asset(name, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        if not isinstance(instance, unreal.MaterialInstanceConstant):
            fail(f"could not create {path}")
        mat_lib.set_material_instance_parent(instance, parent)
        for key, value in values.items():
            if isinstance(value, tuple):
                ok = mat_lib.set_material_instance_vector_parameter_value(instance, key, unreal.LinearColor(*value, 1.0))
            else:
                ok = mat_lib.set_material_instance_scalar_parameter_value(instance, key, float(value))
            if not ok:
                fail(f"{name}: the material has no parameter {key}")
        mat_lib.update_material_instance(instance)
        asset_lib.save_loaded_asset(instance, False)
        instances[slot] = instance
    log(f"{len(instances)} material instances")
    return instances


# ---------------------------------------------------------------- meshes
def set_if_present(target, name, value):
    try:
        target.set_editor_property(name, value)
        return True
    except Exception as error:       # the option is named differently in this engine version
        unreal.log_warning(f"[VBSword] import option {name} not set: {error}")
        return False


def import_meshes(instances):
    # The importer must not make materials of its own: ours are assigned below by slot name.
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    set_if_present(pipeline.get_editor_property("material_pipeline"), "import_materials", False)
    mesh_options = pipeline.get_editor_property("mesh_pipeline")
    set_if_present(mesh_options, "collision", False)           # carried on the body; hits use the blade sockets
    set_if_present(mesh_options, "build_nanite", False)
    override = unreal.InterchangePipelineStackOverride()
    override.add_pipeline(pipeline)

    tasks = []
    for name in MESHES:
        fbx = os.path.join(SRC, name + ".fbx")
        if not os.path.isfile(fbx):
            fail(f"missing {fbx}: run Tools/Blender/build_eclipse_fang.py first")
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", fbx)
        task.set_editor_property("destination_path", DST)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", False)
        task.set_editor_property("options", override)
        tasks.append(task)
    asset_tools.import_asset_tasks(tasks)

    mesh_tools = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    if mesh_tools is None:      # the low-memory command run does not load this editor module by itself
        unreal.load_module("StaticMeshEditor")
        mesh_tools = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    meshes = {}
    for name in MESHES:
        path = f"{DST}/{name}"
        mesh = asset_lib.load_asset(path) if asset_lib.does_asset_exist(path) else None
        if not isinstance(mesh, unreal.StaticMesh):
            fail(f"no static mesh {path} after import")
        slots = [str(m.material_slot_name) for m in mesh.static_materials]
        for index, slot in enumerate(slots):
            if slot not in instances:
                fail(f"{name}: unknown material slot {slot}")
            mesh.set_material(index, instances[slot])
        for socket in SOCKETS.get(name, []):
            found = mesh.find_socket(socket)
            if found is None:
                fail(f"{name}: socket {socket} did not arrive")
            at = found.relative_location
            log(f"{name} socket {socket}: {at.x:.1f}, {at.y:.1f}, {at.z:.1f}")
        if name in WITH_LODS:
            options = unreal.StaticMeshReductionOptions()
            options.auto_compute_lod_screen_size = False
            options.reduction_settings = [
                unreal.StaticMeshReductionSettings(percent_triangles=1.0, screen_size=1.0),
                unreal.StaticMeshReductionSettings(percent_triangles=0.45, screen_size=0.22),
                unreal.StaticMeshReductionSettings(percent_triangles=0.18, screen_size=0.07),
            ]
            mesh_tools.set_lods(mesh, options)
        box = mesh.get_bounding_box()
        triangles = [mesh.get_num_triangles(lod) for lod in range(mesh.get_num_lods())]
        log(f"{name}: {box.min.x:.1f},{box.min.y:.1f},{box.min.z:.1f} to {box.max.x:.1f},{box.max.y:.1f},{box.max.z:.1f} cm; "
            f"triangles per detail level {triangles}; slots {slots}")
        asset_lib.save_loaded_asset(mesh, False)
        meshes[name] = mesh

    strays = [p for p in asset_lib.list_assets(DST, recursive=False, include_folder=False)
              if p.rsplit("/", 1)[-1].split(".")[0].startswith("EF_")]
    if strays:
        unreal.log_warning(f"[VBSword] the importer made materials of its own (unused): {strays}")
    return meshes


# ---------------------------------------------------------------- where the sword sits on the body
def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def unit(a):
    length = math.sqrt(dot(a, a))
    return (a[0] / length, a[1] / length, a[2] / length)


def sword_axes(x_axis, z_axis):
    """The sword's X, Y and Z from two directions: where the blade points (+Z, kept) and where the cutting edge faces (+X, squared up)."""
    z = unit(z_axis)
    y = unit(cross(z, x_axis))
    return (cross(y, z), y, z)


def to_transform(location, x_axis, z_axis):
    """A transform from a place and two directions: where the cutting edge faces (+X) and where the blade points (+Z)."""
    x, y, z = sword_axes(x_axis, z_axis)
    m =((x[0], y[0], z[0]), (x[1], y[1], z[1]), (x[2], y[2], z[2]))      # columns: where the sword's X, Y, Z go
    return unreal.Transform(location=unreal.Vector(*location), rotation=rotator_from_matrix(m), scale=unreal.Vector(1.0, 1.0, 1.0))


def rotator_from_matrix(m):
    """The rotation whose matrix is m (rows of three; the columns are where X, Y and Z go)."""
    trace = m[0][0] + m[1][1] + m[2][2]
    if trace > 0.0:
        s = math.sqrt(trace + 1.0) * 2.0
        q = ((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, 0.25 * s)
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2.0
        q = (0.25 * s, (m[0][1] + m[1][0]) / s, (m[0][2] + m[2][0]) / s, (m[2][1] - m[1][2]) / s)
    elif m[1][1] > m[2][2]:
        s = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2.0
        q = ((m[0][1] + m[1][0]) / s, 0.25 * s, (m[1][2] + m[2][1]) / s, (m[0][2] - m[2][0]) / s)
    else:
        s = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2.0
        q = ((m[0][2] + m[2][0]) / s, (m[1][2] + m[2][1]) / s, 0.25 * s, (m[1][0] - m[0][1]) / s)
    return unreal.Quat(q[0], q[1], q[2], q[3]).rotator()


def mount(bone, transform):
    result = unreal.VBWeaponMount()
    result.set_editor_property("bone", bone)
    result.set_editor_property("offset", transform)
    return result


def on_body(pose, bone, location, edge_faces, blade_points):
    """A mount given in body space (cm from between the feet: +X the hero's left, +Y forward, +Z up, reference pose)."""
    b = pose[bone]
    axes = (b["x"], b["y"], b["z"])
    offset = (location[0] - b["pos"][0], location[1] - b["pos"][1], location[2] - b["pos"][2])
    local = lambda v: tuple(dot(v, axis) for axis in axes)
    return mount(bone, to_transform(local(offset), local(unit(edge_faces)), local(unit(blade_points))))


# ---------------------------------------------------------------- the hand closed around the grip
# No clip we have closes the fingers, so the pose is worked out here from the hand's skeleton and the grip's
# size and stored in the weapon asset; the game lays it over the animation (FVBAnimInstanceProxy).
def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def rotate(v, axis, degrees):
    """v turned about a unit axis."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return add(add(mul(v, c), mul(cross(axis, v), s)), mul(axis, dot(axis, v) * (1.0 - c)))


def distance_to_segment(p, a, b):
    ab = sub(b, a)
    t = max(0.0, min(1.0, dot(sub(p, a), ab) / max(dot(ab, ab), 1e-9)))
    d = sub(p, add(a, mul(ab, t)))
    return math.sqrt(dot(d, d))


class Finger:
    """Three bones and a fingertip in body space. Bending a joint carries everything beyond it along."""

    def __init__(self, pose, names, tip_factor):
        self.names = names
        self.pos = [tuple(pose[n]["pos"]) for n in names]
        self.axes = [[tuple(pose[n][a]) for a in "xyz"] for n in names]
        self.ref_axes = [list(a) for a in self.axes]
        self.tip = add(self.pos[2], mul(sub(self.pos[2], self.pos[1]), tip_factor))     # the skeleton has no tip bone

    def copy(self):
        other = Finger.__new__(Finger)
        other.names, other.pos, other.tip = self.names, list(self.pos), self.tip
        other.axes, other.ref_axes = [list(a) for a in self.axes], self.ref_axes
        return other

    def points(self):
        return self.pos + [self.tip]

    def bend(self, joint, own_axis, degrees):
        """Turns bone `joint` about one of its own axes (0, 1, 2 = X, Y, Z)."""
        axis, pivot = self.axes[joint][own_axis], self.pos[joint]
        for k in range(joint, 3):
            if k > joint:
                self.pos[k] = add(pivot, rotate(sub(self.pos[k], pivot), axis, degrees))
            self.axes[k] = [rotate(a, axis, degrees) for a in self.axes[k]]
        self.tip = add(pivot, rotate(sub(self.tip, pivot), axis, degrees))

    def bent(self, joint, own_axis, degrees):
        other = self.copy()
        other.bend(joint, own_axis, degrees)
        return other


def grip_pose(pose, place, edge_faces, blade_points, radii, guard_at, skin=0.8, side="r"):
    """The finger bones' turns for a hand closed around an oval grip.

    place, edge_faces, blade_points: the grip's centre and directions in the hand bone's space (the hand mount).
    radii: half the grip's width toward the edge and toward the flat. guard_at: cm from the centre along the
    blade to the guard. skin: cm from a finger bone's line to the finger's surface. side: "r" or "l" hand.
    """
    hand = pose["hand_" + side]
    hand_axes = [tuple(hand[a]) for a in "xyz"]
    to_body = lambda v: add(add(mul(hand_axes[0], v[0]), mul(hand_axes[1], v[1])), mul(hand_axes[2], v[2]))
    in_hand_space = lambda p: tuple(round(dot(sub(p, tuple(hand["pos"])), a), 1) for a in hand_axes)
    centre = add(tuple(hand["pos"]), to_body(place))
    blade = unit(to_body(blade_points))
    flat = unit(cross(blade, to_body(edge_faces)))
    edge = cross(flat, blade)
    palm_faces = hand_axes[1] if side == "r" else mul(hand_axes[1], -1.0)      # the left hand's bones mirror the right's

    def gap(point):
        """0: the finger's skin touches the grip. Below 0: inside it. (About 1 per grip radius.)"""
        d = sub(point, centre)
        return math.sqrt((dot(d, edge) / (radii[0] + skin)) ** 2 + (dot(d, flat) / (radii[1] + skin)) ** 2) - 1.0

    def along(finger, first):
        pts = finger.points()
        return [add(pts[j], mul(sub(pts[j + 1], pts[j]), t / 4.0)) for j in range(first, 3) for t in range(1, 5)]

    # The four fingers: joint after joint bends until some part of the finger beyond it touches the grip.
    limits = (95, 110, 80)
    solved = []
    for name in ("index", "middle", "ring", "pinky"):
        finger = Finger(pose, [f"{name}_0{i}_{side}" for i in (1, 2, 3)], 0.85)
        pts = finger.points()
        bends = []
        for j in range(3):      # each joint's bending axis, found on the open hand: across the finger, in the palm's plane
            ideal = unit(cross(unit(sub(pts[j + 1], pts[j])), palm_faces))
            own = max(range(3), key=lambda k: abs(dot(finger.axes[j][k], ideal)))
            bends.append((own, 1.0 if dot(finger.axes[j][own], ideal) > 0 else -1.0))
        angles = []
        for j, (own, sign) in enumerate(bends):
            angle = next((a for a in range(limits[j] + 1) if min(gap(p) for p in along(finger.bent(j, own, sign * a), j)) <= 0.0), limits[j])
            finger.bend(j, own, sign * angle)
            angles.append(angle)
        log(f"grip {side}: {name} bends {angles[0]} / {angles[1]} / {angles[2]} degrees; tip at {in_hand_space(finger.tip)} "
            f"in hand space, {gap(finger.tip):+.2f} from the grip")
        solved.append(finger)

    # The thumb closes around the grip between the index finger and the guard. Its four movements are tried over
    # a grid; the best one lies closest to the grip without entering it, the fingers or the guard.
    thumb = Finger(pose, [f"thumb_0{i}_{side}" for i in (1, 2, 3)], 0.9)

    def moves_tip(joint, own, toward):
        return dot(sub(thumb.bent(joint, own, 10.0).tip, thumb.tip), toward)

    out_axis = max((1, 2), key=lambda own: abs(moves_tip(0, own, palm_faces)))         # lifts the thumb in front of the palm
    out_sign = 1.0 if moves_tip(0, out_axis, palm_faces) > 0 else -1.0
    curl_axis = 3 - out_axis                                                            # the other of Y and Z
    across = unit(sub(solved[3].pos[0], solved[0].pos[0]))                              # index knuckle -> little finger's
    curl_sign = [1.0 if moves_tip(j, curl_axis, across) > 0 else -1.0 for j in range(3)]
    fingers = [(f.points()[j], f.points()[j + 1]) for f in solved for j in range(3)]

    best = None
    for out in range(-10, 71, 5):
        for c1 in range(-15, 46, 5):
            for c2 in range(0, 61, 5):
                for c3 in range(0, 81, 5):
                    trial = thumb.bent(0, out_axis, out_sign * out)
                    trial.bend(0, curl_axis, curl_sign[0] * c1)
                    trial.bend(1, curl_axis, curl_sign[1] * c2)
                    trial.bend(2, curl_axis, curl_sign[2] * c3)
                    pts = along(trial, 1)
                    gaps = [gap(p) for p in pts]
                    if min(gaps) < -0.03:
                        continue                                        # inside the grip
                    if max(dot(sub(p, centre), blade) for p in pts) > guard_at - skin:
                        continue                                        # through the guard
                    if min(distance_to_segment(p, a, b) for p in pts for a, b in fingers) < 2.0 * skin - 0.15:
                        continue                                        # inside a finger
                    cost = sum(g * g for g in gaps) / len(gaps) + 2e-5 * (out * out + c1 * c1 + c2 * c2 + c3 * c3)
                    if best is None or cost < best[0]:
                        best = (cost, (out, c1, c2, c3), trial, max(gaps))
    if best is None:
        fail(f"grip {side}: no thumb pose fits around the grip")
    thumb = best[2]
    log(f"grip {side}: thumb lifts {best[1][0]}, bends {best[1][1]} / {best[1][2]} / {best[1][3]} degrees; tip at "
        f"{in_hand_space(thumb.tip)}, its furthest point {best[3]:+.2f} from the grip")
    solved.append(thumb)

    # Each bone's turn in its own space: from its reference rotation to the gripping one.
    turns = []
    for finger in solved:
        name = finger.names[0].split("_")[0]
        parent = pose["hand_" + side if name == "thumb" else f"{name}_metacarpal_{side}"]   # these do not move
        fixed = [tuple(parent[a]) for a in "xyz"]
        for j, bone in enumerate(finger.names):
            old_parent = fixed if j == 0 else finger.ref_axes[j - 1]
            new_parent = fixed if j == 0 else finger.axes[j - 1]
            old = [[dot(old_parent[r], finger.ref_axes[j][c]) for c in range(3)] for r in range(3)]
            new = [[dot(new_parent[r], finger.axes[j][c]) for c in range(3)] for r in range(3)]
            turn = unreal.VBBoneTurn()
            turn.set_editor_property("bone", bone)
            turn.set_editor_property("turn", rotator_from_matrix(
                [[sum(old[k][r] * new[k][c] for k in range(3)) for c in range(3)] for r in range(3)]))
            turns.append(turn)
    return turns


def hand_on_body(sword_at, axes_on_body, place, axes_in_hand):
    """Where a hand bone ends up in body space (its place, its three axes) while it holds a sword that sits at
    sword_at / axes_on_body in body space and at place / axes_in_hand in the hand bone's own space."""
    hand_axes = [tuple(sum(axes_on_body[j][i] * axes_in_hand[j][k] for j in range(3)) for i in range(3)) for k in range(3)]
    offset = add(add(mul(hand_axes[0], place[0]), mul(hand_axes[1], place[1])), mul(hand_axes[2], place[2]))
    return sub(sword_at, offset), hand_axes


def weapon_definition(meshes, pulse):
    with open(REF_POSE, encoding="utf-8") as f:
        pose = json.load(f)

    # In the right fist. In the hand bone's own space the fingers point along -X, the palm faces +Y and the
    # thumb side is +Z (measured from the finger bones of the reference pose). The grip lies across the palm,
    # the blade leaves on the thumb side, the cutting edge faces where the knuckles face. The blade leans 30
    # degrees toward the fingers: with the arm hanging, the point sinks toward the ground like a sword carried
    # at ease (at 15 degrees it stuck out level, stiff as a rail).
    hand_place, hand_edge, hand_blade = (-6.5, 2.8, -0.5), (-0.866, 0.0, -0.5), (-0.5, -0.05, 0.866)
    in_hand = mount("hand_r", to_transform(hand_place, hand_edge, hand_blade))
    # The fingers around it. The grip is an oval 3.1 by 2.3 cm and the guard sits 7 cm up from the pivot
    # (S.GRIP and build_grip in Tools/Blender/build_eclipse_fang.py; the awakened grip is 2 mm wider).
    grip = grip_pose(pose, hand_place, hand_edge, hand_blade, radii=(1.55, 1.15), guard_at=7.0)

    # Sealed, put away: hung edge-down at the left hip by the scabbard's two rings, hilt forward and up,
    # point back and down. The first ring sits beside the hip; the pivot (the grip) lies 17.1 cm up the sword from it.
    hip_points, hip_edge = unit((0.07, -0.64, -0.765)), (0.0, 0.3, -1.0)
    ring = (21.0, -1.0, 96.0)
    hip_pivot = tuple(ring[i] - 17.1 * hip_points[i] for i in range(3))
    at_hip = on_body(pose, "pelvis", hip_pivot, hip_edge, hip_points)

    # The left hand rests on that scabbard just below its mouth: palm on the outer flat, fingers straight across
    # it and closed under the edge, thumb over the top next to the guard. The left hand's bones mirror the
    # right's: fingers along +X, palm facing -Y, thumb side -Z. Given like the sword hand's hold, in the hand
    # bone's own space: where the scabbard's middle lies (6.5 cm along the fingers, the palm 1.65 cm off its
    # flat), where the edge faces and where the blade points. The fingers lean 8 degrees off square, toward the
    # point: with the elbow bent back that leaves the wrist straight (3 degrees). Mirroring the sword hand's 30
    # degree lean bent the wrist 43 degrees toward the thumb, which no wrist does.
    rest_at = 12.5      # cm down the sword from the pivot: between the scabbard's mouth (8.7) and its first band (15.8)
    rest_place, rest_edge, rest_blade = (6.5, -2.67, 0.5), (0.990, 0.0, -0.139), (0.139, 0.0, 0.990)
    rest_pivot = sub(rest_place, mul(unit(rest_blade), rest_at))
    resting = mount("hand_l", to_transform(rest_pivot, rest_edge, rest_blade))
    # The scabbard there is an oval 4.9 by 2.0 cm; the guard's face is 7.7 cm from the pivot (the thumb stays below it).
    rest_fingers = grip_pose(pose, rest_place, rest_edge, mul(rest_blade, -1.0), radii=(2.43, 1.02),
                             guard_at=rest_at - 7.7, side="l")
    # Can the arm get there? The game bends it with a two-bone solver (FVBAnimInstanceProxy), which cannot stretch it.
    wrist, _ = hand_on_body(add(hip_pivot, mul(hip_points, rest_at)), sword_axes(hip_edge, hip_points),
                            rest_place, sword_axes(rest_edge, rest_blade))
    shoulder, elbow, hand = (tuple(pose[bone]["pos"]) for bone in ("upperarm_l", "lowerarm_l", "hand_l"))
    arm, reach = math.dist(shoulder, elbow) + math.dist(elbow, hand), math.dist(shoulder, wrist)
    log(f"rest: left wrist at {wrist[0]:.1f}, {wrist[1]:.1f}, {wrist[2]:.1f} in body space, {reach:.1f} cm from the "
        f"shoulder (the arm is {arm:.1f} cm long)")
    if reach > 0.97 * arm:
        fail("rest: the left hand cannot reach the scabbard")

    # Awakened, put away: across the back, grip over the right shoulder, point past the left hip, flat to the body.
    # (10 cm further down the sword's own line than the first try, whose pommel stood above the head.)
    back_points = unit((0.45, -0.06, -0.89))
    on_back = on_body(pose, "spine_05", (-10.5, -18.1, 148.1), (1.0, 0.0, 0.5), back_points)

    def form(mesh, ribbon, scabbard, carried, **values):
        data = unreal.VBWeaponFormData()
        data.set_editor_property("mesh", meshes[mesh])
        data.set_editor_property("ribbon", meshes[ribbon])
        data.set_editor_property("scabbard", meshes[scabbard] if scabbard else None)
        data.set_editor_property("hand", in_hand)
        data.set_editor_property("carried", carried)
        for key, value in values.items():
            data.set_editor_property(key, value)
        return data

    path = f"{DST}/DA_EclipseFang"
    if asset_lib.does_asset_exist(path):
        data = asset_lib.load_asset(path)
    else:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.VBWeaponDefinition)
        data = asset_tools.create_asset("DA_EclipseFang", DST, unreal.VBWeaponDefinition, factory)
    if not isinstance(data, unreal.VBWeaponDefinition):
        fail(f"could not create {path} (build the C++ project first)")
    data.set_editor_property("display_name", "Eclipse Fang")
    data.set_editor_property("grip_pose", grip)
    # First numbers for the combat system to start from; nothing reads them yet.
    data.set_editor_property("sealed", form("SM_EclipseFang_Sealed", "SM_EclipseFang_RibbonShort", "SM_EclipseFang_Scabbard", at_hip,
                                            rest_hand=resting, rest_hand_pose=rest_fingers,
                                            rest_glow=1.2, rest_light=0.0,
                                            damage_multiplier=1.0, range_multiplier=1.0, attack_speed_multiplier=1.0,
                                            energy_attacks=False))
    data.set_editor_property("awakened", form("SM_EclipseFang_Awakened", "SM_EclipseFang_RibbonLong", None, on_back,
                                              rest_glow=4.5, rest_light=2.0,
                                              damage_multiplier=1.6, range_multiplier=1.4, attack_speed_multiplier=0.8,
                                              energy_attacks=True))
    # Brightness, judged in the game at night: glow 7 burned the energy channel to plain white, a 6 cd light lit
    # the hero like a lamp, and the first transformation flash (250 cd) turned him and the ground white.
    data.set_editor_property("carried_glow", 0.5)
    data.set_editor_property("transform_glow", 40.0)
    data.set_editor_property("transform_light", 20.0)
    data.set_editor_property("energy_color", ENERGY)
    data.set_editor_property("pulse_mesh", unreal.load_asset("/Engine/BasicShapes/Sphere"))
    data.set_editor_property("pulse_material", pulse)
    if not asset_lib.save_loaded_asset(data, False):
        fail(f"could not save {path}")
    for label, m in (("hand", in_hand), ("hip", at_hip), ("back", on_back), ("resting hand", resting)):
        t = m.offset
        log(f"mount {label}: bone {m.bone}, at {t.translation.x:.1f}, {t.translation.y:.1f}, {t.translation.z:.1f}, "
            f"rotation pitch {t.rotation.rotator().pitch:.1f} yaw {t.rotation.rotator().yaw:.1f} roll {t.rotation.rotator().roll:.1f}")
    log(f"saved {path}")


def main():
    glyphs = import_texture("T_EclipseFang_Glyphs")
    detail = import_texture("T_EclipseFang_Detail")
    surface = surface_material(glyphs, detail)
    pulse = pulse_material()
    instances = surface_instances(surface)
    meshes = import_meshes(instances)
    weapon_definition(meshes, pulse)
    log("done")


main()
