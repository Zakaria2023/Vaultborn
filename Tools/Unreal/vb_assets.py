"""Vaultborn - helpers shared by the editor scripts in this folder: textures, the surface material, instances.

Not run on its own. A script uses it with:
    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import vb_assets

The surface material (M_VB_Surface) is the one material for scanned surfaces: a base colour map, a normal map and
a packed map (R ambient occlusion, G roughness, B metallic: the layout Poly Haven's "arm" maps use). Its instances
choose the maps and tune them: tiling, tint, how much of the map's own colour is kept, roughness, metal, normal
strength, a glow. Stone walls and the hero's leather coat are instances of it.

The world surface material (M_VB_WorldSurface) is the same material plus weather, for the stones of a stage that
stands in the rain: wetness (darker, shinier), standing water on ground that faces up (pools gather in the low
places of a mask laid over the world and in the joints of the paving), and a slow change of brightness over
metres, so that a tiling map does not show its repeats. The plain material is left as it is: a surface that
needs no weather does not pay for it.
"""

import os

import unreal

asset_lib = unreal.EditorAssetLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
mat_lib = unreal.MaterialEditingLibrary

MATERIAL_DIR = "/Game/Vaultborn/Materials"
SURFACE = "M_VB_Surface"
PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())


def log(msg):
    unreal.log(f"[VBAssets] {msg}")


def fail(msg):
    unreal.log_error(f"[VBAssets] {msg}")
    raise RuntimeError(msg)


def set_if_present(target, name, value):
    try:
        target.set_editor_property(name, value)
        return True
    except Exception as error:       # the option is named differently in this engine version
        unreal.log_warning(f"[VBAssets] option {name} not set: {error}")
        return False


# ---------------------------------------------------------------- textures
TEXTURE_KINDS = {
    # kind: (sRGB, compression)
    "colour": (True, unreal.TextureCompressionSettings.TC_DEFAULT),
    "normal": (False, unreal.TextureCompressionSettings.TC_NORMALMAP),
    "masks": (False, unreal.TextureCompressionSettings.TC_MASKS),
    "hdr": (False, unreal.TextureCompressionSettings.TC_HDR_COMPRESSED),     # light values above 1 (a sky)
}


def import_texture(file, destination, kind, name=None):
    """Imports an image as a texture of the given kind (colour / normal / masks / hdr). An existing asset is reused."""
    name = name or os.path.splitext(os.path.basename(file))[0]
    path = f"{destination}/{name}"
    texture = asset_lib.load_asset(path) if asset_lib.does_asset_exist(path) else None
    if not isinstance(texture, unreal.Texture2D):
        if not os.path.isfile(file):
            fail(f"missing texture file {file}")
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", file)
        task.set_editor_property("destination_path", destination)
        task.set_editor_property("destination_name", name)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", False)
        asset_tools.import_asset_tasks([task])
        texture = asset_lib.load_asset(path) if asset_lib.does_asset_exist(path) else None
        if not isinstance(texture, unreal.Texture2D):
            fail(f"no texture {path} after importing {file}")
    srgb, compression = TEXTURE_KINDS[kind]
    if texture.get_editor_property("srgb") != srgb or texture.get_editor_property("compression_settings") != compression:
        texture.set_editor_property("srgb", srgb)
        texture.set_editor_property("compression_settings", compression)
    asset_lib.save_loaded_asset(texture, True)
    return texture


def import_surface_set(folder, asset_id, destination, colour_suffix="diff"):
    """A Poly Haven texture set (<id>_diff_2k.jpg, _nor_dx_2k.jpg, _arm_2k.jpg) -> {BaseColorMap, NormalMap, PackedMap}."""
    def file(suffix):
        for ext in ("jpg", "png"):
            candidate = os.path.join(folder, f"{asset_id}_{suffix}_2k.{ext}")
            if os.path.isfile(candidate):
                return candidate
        fail(f"{folder} has no {asset_id}_{suffix}_2k image")
    colour = colour_suffix if os.path.isfile(os.path.join(folder, f"{asset_id}_{colour_suffix}_2k.jpg")) else "albedo"
    return {
        "BaseColorMap": import_texture(file(colour), destination, "colour", f"T_{asset_id}_D"),
        "NormalMap": import_texture(file("nor_dx"), destination, "normal", f"T_{asset_id}_N"),
        "PackedMap": import_texture(file("arm"), destination, "masks", f"T_{asset_id}_ARM"),
    }


def default_packed_texture():
    """The packed map a surface has before it is given one: no occlusion, full roughness, no metal. (The engine's
    white texture would not do: it is a colour texture, and its blue channel would read as 'all metal'.)"""
    name = "T_VB_DefaultARM"
    if not asset_lib.does_asset_exist(f"{MATERIAL_DIR}/{name}"):
        import struct
        import zlib
        folder = os.path.join(PROJECT_DIR, "Saved", "VB")
        os.makedirs(folder, exist_ok=True)

        def chunk(tag, data):
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        size = 8
        rows = (b"\x00" + bytes((255, 255, 0)) * size) * size
        with open(os.path.join(folder, name + ".png"), "wb") as handle:
            handle.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
                         + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
    return import_texture(os.path.join(PROJECT_DIR, "Saved", "VB", name + ".png"), MATERIAL_DIR, "masks", name)


# ---------------------------------------------------------------- material graphs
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
        """Connects source's output to target's input `pin` ("" = its first input)."""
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

    def lerp(self, a, b, alpha, column=-2, a_out="", b_out="", alpha_out=""):
        node = self.node(unreal.MaterialExpressionLinearInterpolate, column)
        self.wire(a, node, "A", a_out)
        self.wire(b, node, "B", b_out)
        self.wire(alpha, node, "Alpha", alpha_out)
        return node

    def out(self, source, prop, output=""):
        if not mat_lib.connect_material_property(source, output, prop):
            fail(f"could not connect to {prop}")


def new_material(directory, name):
    """The material asset with an empty graph: the existing one emptied, or a new one."""
    path = f"{directory}/{name}"
    if asset_lib.does_asset_exist(path):
        material = asset_lib.load_asset(path)
        if not isinstance(material, unreal.Material):
            fail(f"{path} is not a material")
        mat_lib.delete_all_material_expressions(material)
        return material
    material = asset_tools.create_asset(name, directory, unreal.Material, unreal.MaterialFactoryNew())
    if not isinstance(material, unreal.Material):
        fail(f"could not create {path}")
    return material


def finish_material(material):
    mat_lib.layout_material_expressions(material)
    note = ""
    try:
        mat_lib.recompile_material(material)
    except RuntimeError as error:
        if "no renderer" not in str(error):
            raise
        # The low-memory run without a graphics device (-nullrhi): Unreal cannot compile here. The graph is saved
        # as it is and gets compiled the first time a run with a renderer loads it; graph mistakes show up then.
        # Switching one option forth and back only makes the material take stock of its graph (its list of
        # values), which the instances made later in this same run need.
        option = "dithered_lod_transition"
        value = material.get_editor_property(option)
        material.set_editor_property(option, not value)
        material.set_editor_property(option, value)
        note = " (not compiled: this run has no renderer)"
    if not asset_lib.save_loaded_asset(material, False):
        fail(f"could not save {material.get_path_name()}")
    log(f"built {material.get_path_name()}{note}")


SURFACE_VALUES = {"Tiling", "OwnColour", "Brightness", "RoughnessScale", "RoughnessAdd", "Metallic", "MapMetallic",
                  "NormalStrength", "Occlusion", "Glow"}
WORLD_SURFACE = "M_VB_WorldSurface"
WEATHER_VALUES = {"Wet", "WetDarken", "WetRoughness", "Puddles", "PuddleSize", "Variation", "VariationSize"}


def surface_material(rebuild=False):
    """M_VB_Surface: see the top of this file. Built once; built again if `rebuild` is set or a value is missing
    from the one on disk (it was made by an older version of this file)."""
    return _surface(SURFACE, SURFACE_VALUES, False, rebuild)


def world_surface_material(rebuild=False):
    """M_VB_WorldSurface: the surface material plus weather (see the top of this file). Its extra values:
    Wet 0..1; WetDarken, WetRoughness: what is left of colour and roughness when fully wet; Puddles 0..1: how
    high the water stands; PuddleSize, VariationSize: centimetres per repeat of the WeatherMap for the pools and
    for the slow change of brightness; Variation: how strong that change is. WeatherMap: three cloud patterns
    (R broad pools, G how evenly wet / brightness change, B unused)."""
    return _surface(WORLD_SURFACE, SURFACE_VALUES | WEATHER_VALUES, True, rebuild)


def _surface(name, values, weather, rebuild):
    path = f"{MATERIAL_DIR}/{name}"
    if asset_lib.does_asset_exist(path) and not rebuild:
        material = asset_lib.load_asset(path)
        have = {str(n) for n in mat_lib.get_scalar_parameter_names(material)}
        if values <= have:
            return material
        log(f"{name} lacks {sorted(values - have)}: building it again")
    g = Graph(new_material(MATERIAL_DIR, name))
    for usage in ("used_with_skeletal_mesh", "used_with_nanite", "used_with_spline_meshes", "used_with_instanced_static_meshes"):
        set_if_present(g.material, usage, True)

    white = unreal.load_asset("/Engine/EngineResources/WhiteSquareTexture")
    flat = unreal.load_asset("/Engine/EngineMaterials/DefaultNormal")
    if not white or not flat:
        fail("the engine's default white and normal textures were not found")
    packed = default_packed_texture()
    tiling = g.scalar("Tiling", 1.0)
    tint = g.colour("Tint", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    own_colour = g.scalar("OwnColour", 1.0)             # 1 = the map's colours; 0 = only its light and dark (grey)
    brightness = g.scalar("Brightness", 1.0)
    rough_scale = g.scalar("RoughnessScale", 1.0)
    rough_add = g.scalar("RoughnessAdd", 0.0)
    metallic = g.scalar("Metallic", 0.0)                # added to the map's metallic channel
    map_metallic = g.scalar("MapMetallic", 1.0)         # how much the map's metallic channel counts (0: ignore it)
    normal_strength = g.scalar("NormalStrength", 1.0)
    occlusion = g.scalar("Occlusion", 1.0)
    glow_colour = g.colour("GlowColor", unreal.LinearColor(0.0, 0.0, 0.0, 1.0))
    glow = g.scalar("Glow", 0.0)

    uv = g.mul(g.node(unreal.MaterialExpressionTextureCoordinate, -6), tiling, -5)
    colour_map = g.node(unreal.MaterialExpressionTextureSampleParameter2D, -4, parameter_name="BaseColorMap", texture=white,
                        sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, group="Vaultborn")
    normal_map = g.node(unreal.MaterialExpressionTextureSampleParameter2D, -4, parameter_name="NormalMap", texture=flat,
                        sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, group="Vaultborn")
    packed_map = g.node(unreal.MaterialExpressionTextureSampleParameter2D, -4, parameter_name="PackedMap", texture=packed,
                        sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, group="Vaultborn")
    for sample in (colour_map, normal_map, packed_map):
        g.wire(uv, sample, "UVs")

    # Base colour: the map (or only its light and dark), brightened, tinted.
    grey = g.node(unreal.MaterialExpressionDesaturation, -3)
    g.wire(colour_map, grey, "", "RGB")
    grey.set_editor_property("luminance_factors", unreal.LinearColor(0.3, 0.59, 0.11, 0.0))
    g.wire(g.combine(unreal.MaterialExpressionSubtract, 1.0, own_colour, -4), grey, "Fraction")
    base = g.mul(g.mul(grey, brightness, -2), tint, -1)

    # Roughness and metallic from the packed map.
    rough = g.add(g.mul(packed_map, rough_scale, -3, a_out="G"), rough_add, -2)
    saturate = g.node(unreal.MaterialExpressionSaturate, -1)
    g.wire(rough, saturate, "")
    metal = g.node(unreal.MaterialExpressionSaturate, -1)
    g.wire(g.add(g.mul(packed_map, map_metallic, -3, a_out="B"), metallic, -2), metal, "")
    g.out(metal, unreal.MaterialProperty.MP_METALLIC)
    # Ambient occlusion: from 1 (off) towards the map's value.
    one = g.node(unreal.MaterialExpressionConstant, -3, r=1.0)
    shade = g.lerp(one, packed_map, occlusion, -2, b_out="R")

    # Normal: from flat towards the map.
    up = g.node(unreal.MaterialExpressionConstant3Vector, -3, constant=unreal.LinearColor(0.0, 0.0, 1.0, 0.0))
    normal = g.lerp(up, normal_map, normal_strength, -2, b_out="RGB")

    roughness = saturate
    if weather:
        base, roughness, shade, normal = _weather(g, packed, packed_map, base, saturate, shade, normal, one, up)
    g.out(base, unreal.MaterialProperty.MP_BASE_COLOR)
    g.out(roughness, unreal.MaterialProperty.MP_ROUGHNESS)
    g.out(shade, unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    g.out(normal, unreal.MaterialProperty.MP_NORMAL)
    g.out(g.mul(glow_colour, glow, -2), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    finish_material(g.material)
    return g.material


def _weather(g, default_map, packed_map, base, roughness, shade, normal, one, up):
    """The weather part of M_VB_WorldSurface: takes the dry surface, hands back the wet one."""
    wet = g.scalar("Wet", 0.0)
    wet_darken = g.scalar("WetDarken", 0.6)
    wet_roughness = g.scalar("WetRoughness", 0.45)
    puddles = g.scalar("Puddles", 0.0)
    puddle_size = g.scalar("PuddleSize", 900.0)
    variation = g.scalar("Variation", 0.0)
    variation_size = g.scalar("VariationSize", 1700.0)
    masks = unreal.MaterialSamplerType.SAMPLERTYPE_MASKS

    # The weather map lies over the world, not over the pieces: pools and stains run across the joints of the kit.
    # For the pools it is laid flat on the ground. For the change of brightness it is tilted, so that it also
    # changes along a wall's height.
    world = g.node(unreal.MaterialExpressionWorldPosition, -9)
    flat = g.node(unreal.MaterialExpressionComponentMask, -8, r=True, g=True, b=False, a=False)
    g.wire(world, flat, "")
    height = g.node(unreal.MaterialExpressionComponentMask, -8, r=False, g=False, b=True, a=False)
    g.wire(world, height, "")
    lean = g.node(unreal.MaterialExpressionConstant2Vector, -8, r=0.37, g=0.61)
    pool_uv = g.combine(unreal.MaterialExpressionDivide, flat, puddle_size, -7)
    wide_uv = g.combine(unreal.MaterialExpressionDivide, g.add(flat, g.mul(height, lean, -7), -7), variation_size, -6)
    pool_map = g.node(unreal.MaterialExpressionTextureSampleParameter2D, -5, parameter_name="WeatherMap", texture=default_map,
                      sampler_type=masks, group="Vaultborn")
    g.wire(pool_uv, pool_map, "UVs")
    wide_map = g.node(unreal.MaterialExpressionTextureSampleParameter2D, -5, parameter_name="WeatherMap", texture=default_map,
                      sampler_type=masks, group="Vaultborn")
    g.wire(wide_uv, wide_map, "UVs")

    # Brightness that drifts over metres: 1 - Variation .. 1 + Variation.
    swing = g.combine(unreal.MaterialExpressionSubtract, g.mul(wide_map, 2.0, -4, a_out="G"), 1.0, -4)
    base = g.mul(base, g.add(g.mul(swing, variation, -3), 1.0, -3), -2)

    # Standing water. The ground's height is taken from the weather map (broad hollows) and from the packed map's
    # occlusion (the joints between stones are dark there, so they lie low); the water stands as high as Puddles
    # says. Only on faces that look up.
    facing = g.node(unreal.MaterialExpressionComponentMask, -8, r=False, g=False, b=True, a=False)
    g.wire(g.node(unreal.MaterialExpressionVertexNormalWS, -9), facing, "")
    upward = g.node(unreal.MaterialExpressionSaturate, -6)
    g.wire(g.mul(g.combine(unreal.MaterialExpressionSubtract, facing, 0.75, -7), 6.0, -7), upward, "")
    hollow = g.node(unreal.MaterialExpressionOneMinus, -4)
    g.wire(pool_map, hollow, "", "R")
    ground = g.add(hollow, g.mul(packed_map, 0.35, -4, a_out="R"), -3)
    depth = g.combine(unreal.MaterialExpressionSubtract, g.mul(puddles, 1.35, -4), ground, -3)
    standing = g.node(unreal.MaterialExpressionSaturate, -2)
    g.wire(g.mul(depth, 10.0, -2), standing, "")
    pool = g.mul(standing, upward, -2)

    # Damp stone: unevenly wet (70 to 100 percent of Wet), darker and smoother. Under standing water: darker
    # still, nearly a mirror, no relief, no shade.
    damp = g.mul(wet, g.add(g.mul(pool_map, 0.3, -4, a_out="G"), 0.7, -4), -3)
    soaked = g.node(unreal.MaterialExpressionSaturate, -2)
    g.wire(g.add(damp, pool, -2), soaked, "")
    base = g.mul(base, g.lerp(one, wet_darken, soaked, -2), -1)
    roughness = g.mul(roughness, g.lerp(one, wet_roughness, damp, -2), -1)
    mirror = g.node(unreal.MaterialExpressionConstant, -3, r=0.04)
    roughness = g.lerp(roughness, mirror, pool, -1)
    shade = g.lerp(shade, one, pool, -1)
    normal = g.lerp(normal, up, g.mul(pool, 0.92, -2), -1)
    return base, roughness, shade, normal


def surface_instance(directory, name, maps=None, scalars=None, colours=None, two_sided=None, parent=None):
    """An instance of M_VB_Surface (or of `parent`, e.g. world_surface_material()).
    maps: {parameter: texture}; scalars: {parameter: number}; colours: {parameter: (r, g, b)}."""
    parent = parent or surface_material()
    path = f"{directory}/{name}"
    if asset_lib.does_asset_exist(path):
        instance = asset_lib.load_asset(path)
    else:
        instance = asset_tools.create_asset(name, directory, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    if not isinstance(instance, unreal.MaterialInstanceConstant):
        fail(f"could not create {path}")
    mat_lib.set_material_instance_parent(instance, parent)
    for key, texture in (maps or {}).items():
        if not mat_lib.set_material_instance_texture_parameter_value(instance, key, texture):
            fail(f"{name}: the surface material has no map named {key}")
    for key, value in (scalars or {}).items():
        if not mat_lib.set_material_instance_scalar_parameter_value(instance, key, float(value)):
            fail(f"{name}: the surface material has no value named {key}")
    for key, value in (colours or {}).items():
        if not mat_lib.set_material_instance_vector_parameter_value(instance, key, unreal.LinearColor(value[0], value[1], value[2], 1.0)):
            fail(f"{name}: the surface material has no colour named {key}")
    if two_sided is not None:
        overrides = instance.get_editor_property("base_property_overrides")
        overrides.set_editor_property("override_two_sided", True)
        overrides.set_editor_property("two_sided", bool(two_sided))
        instance.set_editor_property("base_property_overrides", overrides)
    mat_lib.update_material_instance(instance)
    asset_lib.save_loaded_asset(instance, False)
    return instance


def srgb_to_linear(hex_colour):
    """'#234D9B' as it looks on screen -> the linear colour Unreal's materials use."""
    def channel(c):
        c = int(c, 16) / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    h = hex_colour.lstrip("#")
    return (channel(h[0:2]), channel(h[2:4]), channel(h[4:6]))
