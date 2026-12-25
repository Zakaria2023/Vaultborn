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

The garment material (M_VB_Garment) is the surface material plus what a piece of clothing has of its own: a
"detail" map on the mesh's second texture coordinates, where every face has its own place (the tiling scan looks
the same on every square centimetre). Its channels: R shade (creases, under lapels and belts), G wear (edges and
fold crests: lighter, smoother), B silver thread (embroidery), A 1 - stitching (rows of stitches beside seams).
Tools/Blender/ren_outfit_maps.py bakes it. Thread and stitches also stand a little above the leather (a relief
computed from the map's slope across the screen, so it needs no texture coordinates of its own). It also lets the
scan's own light and dark drift over a larger span, so that leather is not evenly rough from collar to hem.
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
    # Four unrelated masks in one picture (a garment's detail map). TC_MASKS would store red, green and blue as one
    # colour per 4 x 4 block with two end points (BC1/BC3): three masks that do not follow each other smear into
    # one another there, and a thin thread line gets blocky edges. BC7 costs the same memory (8 bits a pixel) and
    # keeps the four channels apart far better.
    "packed": (False, unreal.TextureCompressionSettings.TC_BC7),
    "hdr": (False, unreal.TextureCompressionSettings.TC_HDR_COMPRESSED),     # light values above 1 (a sky)
}


def import_texture(file, destination, kind, name=None, newer=False):
    """Imports an image as a texture of the given kind (colour / normal / masks / hdr). An existing asset is reused;
    with `newer`, it is imported again when the image file was written after the asset (a map that is baked anew)."""
    name = name or os.path.splitext(os.path.basename(file))[0]
    path = f"{destination}/{name}"
    texture = asset_lib.load_asset(path) if asset_lib.does_asset_exist(path) else None
    if newer and isinstance(texture, unreal.Texture2D) and os.path.isfile(file):
        asset_file = os.path.join(PROJECT_DIR, "Content", *path.split("/")[2:]) + ".uasset"
        if not os.path.isfile(asset_file) or os.path.getmtime(asset_file) < os.path.getmtime(file):
            log(f"{path}: its image is newer, imported again")
            texture = None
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


def describe_texture(texture):
    """One line of what a texture asset is: size as built, colour space, compression, and what its four channels
    hold in the imported picture (lowest to highest value: a channel that was lost on the way reads 1 to 1)."""
    facts = []
    try:
        size = texture.blueprint_get_built_texture_size()       # does not wait for the build, unlike the size calls
        facts.append(f"{int(size.x)} x {int(size.y)} as built")
    except Exception as error:          # noqa: BLE001  (not every engine version offers the question)
        facts.append(f"size not known ({error})")
    facts.append("sRGB" if texture.get_editor_property("srgb") else "linear (sRGB off)")
    facts.append(str(texture.get_editor_property("compression_settings")).split(".")[-1].split(":")[0])
    try:
        facts.append("alpha " + ("dropped by the compression" if texture.get_editor_property("compression_no_alpha")
                                 else "kept by the compression"))
    except Exception as error:          # noqa: BLE001
        facts.append(f"compression_no_alpha not readable ({error})")
    try:
        answer = texture.compute_texture_source_channel_min_max()
        low, high = (answer[-2], answer[-1]) if isinstance(answer, tuple) else (None, None)
        if low is None or (len(answer) == 3 and not answer[0]):
            facts.append("channel ranges not known")
        else:
            facts.append("in the picture " + ", ".join(
                f"{name} {getattr(low, name):.2f} to {getattr(high, name):.2f}" for name in "rgba"))
    except Exception as error:          # noqa: BLE001
        facts.append(f"channel ranges not known ({error})")
    return f"{texture.get_name()}: " + ", ".join(facts)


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


def _plain_png(name, rgb):
    """An 8 x 8 picture of one colour in Saved/VB (no alpha channel: it reads as 1)."""
    import struct
    import zlib
    folder = os.path.join(PROJECT_DIR, "Saved", "VB")
    os.makedirs(folder, exist_ok=True)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    size = 8
    rows = (b"\x00" + bytes(rgb) * size) * size
    file = os.path.join(folder, name + ".png")
    with open(file, "wb") as handle:
        handle.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
    return file


def default_detail_texture():
    """The detail map a garment has before it is given one: no shade, no wear, no thread, no stitches
    (R 1, G 0, B 0, alpha 1)."""
    name = "T_VB_DefaultDetail"
    if not asset_lib.does_asset_exist(f"{MATERIAL_DIR}/{name}"):
        _plain_png(name, (255, 0, 0))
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
        # A material the hero wears is loaded while the engine starts (his class loads his look), and what is
        # loaded that early may not be deleted: Unreal stops with "Assertion failed: !IsRooted()". The project's
        # own helper (Source/Vaultborn/Core/VBDevLibrary) releases this one material's nodes first.
        helper = getattr(unreal, "VBDevLibrary", None)
        if helper is None:
            fail(f"{path} has to be built again, and that needs the project's VBDevLibrary: compile the project first")
        released = helper.release_material_graph(material)
        if released:
            log(f"{name}: {released} nodes had been loaded with the engine and were released to be replaced")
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
        # With a renderer this waits for the shaders and gives back what the compiler said, the mistakes in a
        # Custom node's own code included (those are not found before the shader compiler runs).
        errors = mat_lib.recompile_material(material)
        if errors:
            fail(f"{material.get_path_name()} does not compile:\n  " + "\n  ".join(str(e) for e in errors))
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


def check_material(material):
    """Compiles a material (or reads its finished compile) and says what it costs. Fails when it does not compile.
    Without a renderer nothing can be compiled: says so and goes on."""
    try:
        stats = mat_lib.get_statistics(material)
    except RuntimeError as error:
        if "no renderer" in str(error):
            log(f"{material.get_name()}: not compiled here (this run has no renderer)")
            return None
        fail(f"{material.get_path_name()} does not compile: {error}")
    cost = {name: stats.get_editor_property(name) for name in (
        "num_pixel_shader_instructions", "num_vertex_shader_instructions", "num_samplers",
        "num_pixel_texture_samples", "num_uv_scalars")}
    if cost["num_pixel_shader_instructions"] <= 0:
        fail(f"{material.get_path_name()}: compiled to nothing ({cost}); its graph has a mistake")
    log(f"{material.get_name()} compiles: {cost['num_pixel_shader_instructions']} pixel shader instructions, "
        f"{cost['num_vertex_shader_instructions']} vertex, {cost['num_samplers']} samplers, "
        f"{cost['num_pixel_texture_samples']} texture samples, {cost['num_uv_scalars']} texture coordinate scalars")
    return cost


SURFACE_VALUES = {"Tiling", "OwnColour", "Brightness", "RoughnessScale", "RoughnessAdd", "Metallic", "MapMetallic",
                  "NormalStrength", "Occlusion", "Glow"}
WORLD_SURFACE = "M_VB_WorldSurface"
WEATHER_VALUES = {"Wet", "WetDarken", "WetRoughness", "Puddles", "PuddleSize", "Variation", "VariationSize"}
GARMENT = "M_VB_Garment"
GARMENT_VALUES = {"DetailShade", "Wear", "WearRoughness", "Stitch", "StitchRelief", "ThreadMetallic", "ThreadRoughness",
                  "ThreadRelief", "ThreadGrain", "ThreadEdge", "ThreadCrown", "GrainSpan", "RoughnessVariation",
                  "ColourVariation"}


def surface_material(rebuild=False):
    """M_VB_Surface: see the top of this file. Built once; built again if `rebuild` is set or a value is missing
    from the one on disk (it was made by an older version of this file)."""
    return _surface(SURFACE, SURFACE_VALUES, None, rebuild)


def world_surface_material(rebuild=False):
    """M_VB_WorldSurface: the surface material plus weather (see the top of this file). Its extra values:
    Wet 0..1; WetDarken, WetRoughness: what is left of colour and roughness when fully wet; Puddles 0..1: how
    high the water stands; PuddleSize, VariationSize: centimetres per repeat of the WeatherMap for the pools and
    for the slow change of brightness; Variation: how strong that change is. WeatherMap: three cloud patterns
    (R broad pools, G how evenly wet / brightness change, B unused)."""
    return _surface(WORLD_SURFACE, SURFACE_VALUES | WEATHER_VALUES, "weather", rebuild)


def garment_material(rebuild=False):
    """M_VB_Garment: the surface material plus a garment's own detail map (see the top of this file). Its extra
    values: DetailMap (on the second texture coordinates); DetailShade 0..1: how far the baked shade darkens;
    Wear 0..1: how far worn places go toward WearColor, and WearRoughness: the roughness left there (handled
    leather is smoother); Stitch 0..1, StitchColor and StitchRelief (cm): the seams' stitches; ThreadColor,
    ThreadMetallic, ThreadRoughness, ThreadRelief (cm it stands above the leather) and ThreadGrain (how much the
    scan's fine pattern breaks it up): the embroidery's thread; GrainSpan: over how many repeats of the scan its
    light and dark drifts, RoughnessVariation and ColourVariation: how strongly."""
    return _surface(GARMENT, SURFACE_VALUES | GARMENT_VALUES, "garment", rebuild)


def _surface(name, values, extra, rebuild):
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
    # Ambient occlusion: from 1 (off) towards the map's value.
    one = g.node(unreal.MaterialExpressionConstant, -3, r=1.0)
    shade = g.lerp(one, packed_map, occlusion, -2, b_out="R")

    # Normal: from flat towards the map.
    up = g.node(unreal.MaterialExpressionConstant3Vector, -3, constant=unreal.LinearColor(0.0, 0.0, 1.0, 0.0))
    normal = g.lerp(up, normal_map, normal_strength, -2, b_out="RGB")

    roughness = saturate
    if extra == "weather":
        base, roughness, shade, normal = _weather(g, packed, packed_map, base, saturate, shade, normal, one, up)
    elif extra == "garment":
        base, roughness, metal, shade, normal = _garment(g, packed, packed_map, uv, base, saturate, metal, shade, normal, one)
    g.out(metal, unreal.MaterialProperty.MP_METALLIC)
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


RELIEF_CODE = """// A height's slope on any surface, from differences across the screen (Mikkelsen 2010): no texture
// coordinates are needed, so the detail map's own layout does not matter.
// P: place in the world (cm). N: the surface's direction in the world. S0, Sx, Sy: the detail map here, one pixel
// to the right and one pixel down. Thread, Stitch: how high thread and stitches stand (cm). Edge: the thread
// channel's value at a thread's edge; from there to 1 it is the round back of the cord. A third of the height
// is the step at the edge (the cord lies ON the leather), the rest its rounded back.
#define VB_HEIGHT(S) (saturate(S.b / Edge) * (0.3 + 0.7 * saturate((S.b - Edge) / (1.0 - Edge))) * Thread + (1.0 - S.a) * Stitch)
float h0 = VB_HEIGHT(S0);
float hx = VB_HEIGHT(Sx);
float hy = VB_HEIGHT(Sy);
#undef VB_HEIGHT
float3 dpdx = ddx(P);
float3 dpdy = ddy(P);
float3 r1 = cross(dpdy, N);
float3 r2 = cross(N, dpdx);
float det = dot(dpdx, r1);
float3 grad = sign(det) * ((hx - h0) * r1 + (hy - h0) * r2);
return normalize(abs(det) * N - grad);"""


def _enum(owner, *names):
    """The first of these names the engine's enum has (they differ between engine versions)."""
    for name in names:
        if hasattr(owner, name):
            return getattr(owner, name)
    fail(f"{owner.__name__} has none of {names}; it has {[n for n in dir(owner) if n.isupper()]}")


def _garment(g, default_map, packed_map, uv, base, roughness, metal, shade, normal, one):
    """The garment part of M_VB_Garment: takes the tiled surface, hands back the piece of clothing."""
    detail_shade = g.scalar("DetailShade", 0.85)
    wear = g.scalar("Wear", 0.6)
    wear_colour = g.colour("WearColor", unreal.LinearColor(0.10, 0.095, 0.09, 1.0))
    wear_roughness = g.scalar("WearRoughness", 0.8)
    stitch = g.scalar("Stitch", 1.0)
    stitch_colour = g.colour("StitchColor", unreal.LinearColor(0.045, 0.045, 0.05, 1.0))
    stitch_relief = g.scalar("StitchRelief", 0.012)         # cm
    # Aged silver, not white: a thread is many fine wires, it scatters light more than polished metal does.
    thread_colour = g.colour("ThreadColor", unreal.LinearColor(0.30, 0.32, 0.36, 1.0))
    thread_metallic = g.scalar("ThreadMetallic", 0.85)
    thread_roughness = g.scalar("ThreadRoughness", 0.5)
    thread_relief = g.scalar("ThreadRelief", 0.07)          # cm the thread stands above the leather
    thread_grain = g.scalar("ThreadGrain", 0.3)             # how much the scan's fine pattern breaks the thread up
    thread_edge = g.scalar("ThreadEdge", 0.35)              # the map's value at a thread's edge (its bake says which)
    thread_crown = g.scalar("ThreadCrown", 0.45)            # how much darker a cord's flanks are than its crown
    grain_span = g.scalar("GrainSpan", 5.0)
    rough_variation = g.scalar("RoughnessVariation", 0.15)
    colour_variation = g.scalar("ColourVariation", 0.2)
    masks = unreal.MaterialSamplerType.SAMPLERTYPE_MASKS

    # The scan once more, over a larger span: its light and dark drifts across the garment (-1 .. 1).
    wide = g.node(unreal.MaterialExpressionTextureSampleParameter2D, -5, parameter_name="PackedMap", texture=default_map,
                  sampler_type=masks, group="Vaultborn")
    g.wire(g.combine(unreal.MaterialExpressionDivide, uv, grain_span, -6), wide, "UVs")
    swing = g.combine(unreal.MaterialExpressionSubtract, g.mul(wide, 2.0, -4, a_out="G"), 1.0, -4)
    base = g.mul(base, g.add(g.mul(swing, colour_variation, -3), 1.0, -3), -2)
    varied = g.node(unreal.MaterialExpressionSaturate, -2)
    g.wire(g.mul(roughness, g.add(g.mul(swing, rough_variation, -3), 1.0, -3), -2), varied, "")

    # The detail map, on the second texture coordinates: here, and one pixel to the right and down (for the relief).
    place = g.node(unreal.MaterialExpressionTextureCoordinate, -8, coordinate_index=1)
    detail_object = g.node(unreal.MaterialExpressionTextureObjectParameter, -8, parameter_name="DetailMap",
                           texture=default_detail_texture(), sampler_type=masks, group="Vaultborn")
    across = g.node(unreal.MaterialExpressionDDX, -7)
    g.wire(place, across, "")
    down = g.node(unreal.MaterialExpressionDDY, -7)
    g.wire(place, down, "")
    samples = []
    for where in (place, g.add(place, across, -6), g.add(place, down, -6)):
        sample = g.node(unreal.MaterialExpressionTextureSample, -5, sampler_type=masks)
        g.wire(detail_object, sample, "Tex")
        g.wire(where, sample, "UVs")
        samples.append(sample)
    detail = samples[0]

    # Wear: lighter and smoother.
    worn = g.mul(wear, detail, -4, b_out="G")
    base = g.lerp(base, wear_colour, worn, -3)
    roughness = g.mul(varied, g.lerp(one, wear_roughness, worn, -3), -2)
    # Stitches beside the seams (the map holds 1 - stitching).
    stitched = g.node(unreal.MaterialExpressionOneMinus, -4)
    g.wire(detail, stitched, "", "A")
    base = g.lerp(base, stitch_colour, g.mul(stitch, stitched, -3), -2)
    # Thread: a cord laid on the leather. The map's channel is the cord's profile: up to ThreadEdge it is the
    # cord's outline (is thread: 0..1), above it the round back of the cord (crown: 0 at its flank, 1 on top).
    is_thread = g.node(unreal.MaterialExpressionSaturate, -4)
    g.wire(g.combine(unreal.MaterialExpressionDivide, detail, thread_edge, -5, a_out="B"), is_thread, "")
    crown = g.node(unreal.MaterialExpressionSaturate, -4)
    g.wire(g.combine(unreal.MaterialExpressionDivide,
                     g.combine(unreal.MaterialExpressionSubtract, detail, thread_edge, -6, a_out="B"),
                     g.combine(unreal.MaterialExpressionSubtract, 1.0, thread_edge, -6), -5), crown, "")
    # Along its two edges it presses into the leather (a dark rim: 4 x (1 - x) is 1 half way up the edge and 0
    # on the thread and beside it).
    rim = g.mul(g.mul(is_thread, 4.0, -4), g.combine(unreal.MaterialExpressionSubtract, 1.0, is_thread, -4), -3)
    base = g.mul(base, g.combine(unreal.MaterialExpressionSubtract, 1.0, g.mul(rim, 0.55, -3), -2), -2)
    # On top the scan's fine pattern breaks it up like twisted wire; its flanks, turned away, are darker than
    # its crown (seen from afar that is what tells a cord from a painted line).
    fine = g.add(g.mul(g.combine(unreal.MaterialExpressionSubtract, packed_map, 0.5, -4, a_out="G"), thread_grain, -3), 1.0, -3)
    flank = g.combine(unreal.MaterialExpressionSubtract, 1.0,
                      g.mul(thread_crown, g.combine(unreal.MaterialExpressionSubtract, 1.0, crown, -4), -3), -3)
    base = g.lerp(base, g.mul(g.mul(thread_colour, fine, -3), flank, -3), is_thread, -2)
    rough_thread = g.node(unreal.MaterialExpressionSaturate, -3)
    g.wire(g.mul(thread_roughness, fine, -4), rough_thread, "")
    roughness = g.lerp(roughness, rough_thread, is_thread, -2)
    metal = g.lerp(metal, thread_metallic, is_thread, -2)
    # Shade: over everything, the thread too.
    dark = g.lerp(one, detail, detail_shade, -3, b_out="R")
    base = g.mul(base, dark, -1)
    shade = g.mul(shade, dark, -1)

    # Relief: thread and stitches stand above the leather. The surface's direction is taken into the world, tilted
    # by the slope of that height, and brought back.
    source, target = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
    to_world = g.node(unreal.MaterialExpressionTransform, -3,
                      transform_source_type=_enum(source, "TRANSFORMSOURCE_TANGENT"), transform_type=_enum(target, "TRANSFORM_WORLD"))
    g.wire(normal, to_world, "")
    offsets = unreal.WorldPositionIncludedOffsets
    world = g.node(unreal.MaterialExpressionWorldPosition, -4,
                   world_position_shader_offset=_enum(offsets, "WPT_CAMERA_RELATIVE", "WPT_CAMERA_RELATIVE_NO_OFFSETS"))
    relief = g.node(unreal.MaterialExpressionCustom, -2, code=RELIEF_CODE, description="Thread relief",
                    output_type=_enum(unreal.CustomMaterialOutputType, "CMOT_FLOAT3"))
    inputs = []
    for name in ("P", "N", "S0", "Sx", "Sy", "Thread", "Stitch", "Edge"):
        entry = unreal.CustomInput()
        entry.set_editor_property("input_name", name)
        inputs.append(entry)
    relief.set_editor_property("inputs", inputs)
    g.wire(world, relief, "P")
    g.wire(to_world, relief, "N")
    for name, sample in zip(("S0", "Sx", "Sy"), samples):
        g.wire(sample, relief, name, "RGBA")
    g.wire(thread_relief, relief, "Thread")
    g.wire(thread_edge, relief, "Edge")
    g.wire(g.mul(stitch_relief, stitch, -3), relief, "Stitch")
    to_tangent = g.node(unreal.MaterialExpressionTransform, -1,
                        transform_source_type=_enum(source, "TRANSFORMSOURCE_WORLD"), transform_type=_enum(target, "TRANSFORM_TANGENT"))
    g.wire(relief, to_tangent, "")
    return base, roughness, metal, shade, to_tangent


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
