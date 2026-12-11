"""
Vaultborn - Gothic blockout kit + concept scene generator (Blender 5.3+).

Builds a modular GRAY-BOX kit for Aurelith's gothic streets, sized to the parkour metrics in
Docs/GAME_DESIGN_DOCUMENT.md, exports every piece as FBX for Unreal, then (with --render)
assembles a night-time concept street to preview the environment mood.

Art direction: gothic cathedral-city at night, wet stone, warm gaslight, violet Rift sky,
Hollow crystal growths breaking through streets and walls. Original setting (DMC-like mood only).

Run (headless; does not touch an open Blender window):
  blender -b --factory-startup --python build_gothic_blockout_kit.py -- <output_dir> [--render]

Conventions:
  - 1 Blender unit = 1 m (100 Unreal units). Grid module = 4 m. Storey height = 4 m.
  - Walls/ledges: pivot at bottom-left of the FRONT face; front faces -Y; width runs +X; thickness +Y.
  - Pillars, lamps, crystals: pivot at bottom centre.
  - In Unreal, set "Collision Complexity = Use Complex Collision As Simple" on window/door walls.
"""

import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DO_RENDER = "--render" in argv
paths = [a for a in argv if not a.startswith("--")]
OUT_DIR = os.path.abspath(paths[0]) if paths else os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT_DIR, exist_ok=True)

# ------------------------------------------------------------------ metrics (metres)
MODULE = 4.0          # grid module width / storey height
WALL_T = 0.5          # wall thickness
LEDGE_DEPTH = 0.35    # grabbable cornice depth
LEDGE_H = 0.25
BEAM = 0.25           # balance beam cross-section
VAULT_H = 1.0         # low wall: vault
MANTLE_H = 2.0        # block: mantle

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
KIT = bpy.data.collections.new("Kit")
scene.collection.children.link(KIT)


# ------------------------------------------------------------------ materials
def _set(node, names, value):
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return


def material(name, color, rough=0.7, metallic=0.0, emission=None, strength=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    _set(b, ["Base Color"], (*color, 1.0))
    _set(b, ["Roughness"], rough)
    _set(b, ["Metallic"], metallic)
    if emission:
        _set(b, ["Emission Color", "Emission"], (*emission, 1.0))
        _set(b, ["Emission Strength"], strength)
    m.diffuse_color = (*color, 1.0)
    return m


M_STONE = material("M_GB_Stone", (0.16, 0.17, 0.20), rough=0.75)
M_TRIM = material("M_GB_StoneTrim", (0.22, 0.22, 0.25), rough=0.6)
M_WOOD = material("M_GB_Wood", (0.13, 0.085, 0.055), rough=0.8)
M_IRON = material("M_GB_Iron", (0.04, 0.04, 0.05), rough=0.4, metallic=0.9)
M_GLOW = material("M_GB_LampGlow", (1.0, 0.6, 0.3), emission=(1.0, 0.58, 0.25), strength=25.0)
M_CRYSTAL = material("M_GB_RiftCrystal", (0.08, 0.02, 0.15), rough=0.1, emission=(0.55, 0.12, 1.0), strength=2.2)
M_ROOF = material("M_GB_Roof", (0.07, 0.08, 0.10), rough=0.5, metallic=0.3)


# ------------------------------------------------------------------ mesh helpers
def mesh_object(name, bm, mats):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    KIT.objects.link(ob)
    return ob


def add_box(bm, mn, mx, mat_index=0):
    size = Vector(mx) - Vector(mn)
    centre = (Vector(mn) + Vector(mx)) / 2
    m = Matrix.Translation(centre) @ Matrix.Diagonal((size.x, size.y, size.z, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    for f in {f for v in ret["verts"] for f in v.link_faces}:
        f.material_index = mat_index
    return ret


def add_prism_xz(bm, outline_xz, y0, y1, mat_index=0):
    """Extrude a convex XZ outline along Y (y0 -> y1)."""
    front = [bm.verts.new((x, y0, z)) for x, z in outline_xz]
    back = [bm.verts.new((x, y1, z)) for x, z in outline_xz]
    faces = [bm.faces.new(front), bm.faces.new(list(reversed(back)))]
    n = len(outline_xz)
    for i in range(n):
        j = (i + 1) % n
        faces.append(bm.faces.new((front[i], front[j], back[j], back[i])))
    for f in faces:
        f.material_index = mat_index
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def add_prism_yz(bm, outline_yz, x0, x1, mat_index=0):
    """Extrude a convex YZ outline along X (x0 -> x1)."""
    a = [bm.verts.new((x0, y, z)) for y, z in outline_yz]
    b = [bm.verts.new((x1, y, z)) for y, z in outline_yz]
    faces = [bm.faces.new(a), bm.faces.new(list(reversed(b)))]
    n = len(outline_yz)
    for i in range(n):
        j = (i + 1) % n
        faces.append(bm.faces.new((a[i], a[j], b[j], b[i])))
    for f in faces:
        f.material_index = mat_index
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def pointed_arch(cx, width, spring, radius_factor=1.0, z_bottom=0.0, steps=10):
    """Convex outline (XZ) of a gothic pointed arch opening."""
    r = width * radius_factor
    half = width / 2
    pts = [(cx - half, z_bottom), (cx + half, z_bottom), (cx + half, spring)]
    # right arc: centre on the LEFT spring side
    c_r = cx - half + r
    c_l = cx + half - r
    apex_dz = math.sqrt(max(r * r - (cx - c_l) ** 2, 0.0))
    a0 = 0.0
    a1 = math.acos((cx - c_l) / r)
    for i in range(1, steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((c_l + r * math.cos(a), spring + r * math.sin(a)))
    a0 = math.acos((cx - c_r) / r)
    a1 = math.pi
    for i in range(1, steps):
        a = a0 + (a1 - a0) * i / steps
        pts.append((c_r + r * math.cos(a), spring + r * math.sin(a)))
    pts.append((cx - half, spring))
    return pts, spring + apex_dz


def boolean_cut(target, cutters):
    for c in cutters:
        mod = target.modifiers.new("cut", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.solver = "EXACT"
        mod.object = c
    dg = bpy.context.evaluated_depsgraph_get()
    new_me = bpy.data.meshes.new_from_object(target.evaluated_get(dg))
    old = target.data
    target.modifiers.clear()
    target.data = new_me
    bpy.data.meshes.remove(old)
    for c in cutters:
        bpy.data.objects.remove(c)


def cutter_from_outline(outline):
    bm = bmesh.new()
    add_prism_xz(bm, outline, -0.5, WALL_T + 0.5)
    ob = mesh_object("_cutter", bm, [])
    return ob


# ------------------------------------------------------------------ kit pieces
def wall(name, opening=None):
    bm = bmesh.new()
    add_box(bm, (0, 0, 0), (MODULE, WALL_T, MODULE), 0)
    ob = mesh_object(name, bm, [M_STONE, M_TRIM])
    if opening == "window":
        outline, apex = pointed_arch(2.0, 1.4, 2.4, 1.0, z_bottom=1.0)
        boolean_cut(ob, [cutter_from_outline(outline)])
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        add_box(bm, (1.15, -0.18, 0.88), (2.85, WALL_T, 1.0), 1)   # sill: grabbable ledge
        bm.to_mesh(ob.data)
        bm.free()
    elif opening == "door":
        outline, apex = pointed_arch(2.0, 2.0, 2.4, 0.75, z_bottom=-0.1)
        boolean_cut(ob, [cutter_from_outline(outline)])
    return ob


def ledge(name, length=MODULE):
    bm = bmesh.new()
    profile = [(0.0, 0.0), (0.0, LEDGE_H), (-LEDGE_DEPTH, LEDGE_H), (-LEDGE_DEPTH, 0.15), (-0.15, 0.0)]
    add_prism_yz(bm, profile, 0.0, length, 0)
    return mesh_object(name, bm, [M_TRIM])


def buttress(name, height=3 * MODULE):
    bm = bmesh.new()
    add_box(bm, (-0.3, -0.3, 0), (0.3, 0.3, height), 0)
    m = Matrix.Translation((0, 0, height + 0.75)) @ Matrix.Rotation(math.radians(45), 4, "Z")
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=4, radius1=0.42, radius2=0.0, depth=1.5, matrix=m)
    return mesh_object(name, bm, [M_TRIM])


def beam(name):
    bm = bmesh.new()
    add_box(bm, (0, -BEAM / 2, -BEAM), (MODULE, BEAM / 2, 0), 0)   # top surface at z=0 (walkable)
    return mesh_object(name, bm, [M_WOOD])


def floor(name):
    bm = bmesh.new()
    add_box(bm, (0, 0, -0.2), (MODULE, MODULE, 0), 0)
    return mesh_object(name, bm, [M_STONE])


def stairs(name, steps=8, rise=0.25, run=0.5, width=2.0):
    bm = bmesh.new()
    for i in range(steps):
        add_box(bm, (0, i * run, 0), (width, (i + 1) * run, (i + 1) * rise), 0)
    return mesh_object(name, bm, [M_STONE])


def low_wall(name):
    bm = bmesh.new()
    add_box(bm, (0, 0, 0), (2.0, 0.6, VAULT_H - 0.1), 0)
    add_box(bm, (-0.05, -0.05, VAULT_H - 0.1), (2.05, 0.65, VAULT_H), 1)
    return mesh_object(name, bm, [M_STONE, M_TRIM])


def block(name):
    bm = bmesh.new()
    add_box(bm, (0, 0, 0), (2.0, 2.0, MANTLE_H), 0)
    return mesh_object(name, bm, [M_STONE])


def roof(name):
    bm = bmesh.new()
    ridge = 2.0 * math.tan(math.radians(60))
    add_prism_yz(bm, [(0, 0), (MODULE, 0), (MODULE / 2, ridge)], 0.0, MODULE, 0)
    ob = mesh_object(name, bm, [M_ROOF])
    return ob


def lamp(name):
    bm = bmesh.new()
    add_box(bm, (-0.06, -0.06, 0), (0.06, 0.06, 3.0), 0)
    add_box(bm, (-0.06, -0.06, 2.9), (0.06, 0.6, 3.0), 0)
    add_box(bm, (-0.15, 0.45, 2.45), (0.15, 0.75, 2.85), 1)
    return mesh_object(name, bm, [M_IRON, M_GLOW])


def crystal_cluster(name, seed=7, count=9):
    rnd = random.Random(seed)
    bm = bmesh.new()
    for i in range(count):
        h = rnd.uniform(0.6, 2.4) * (1.6 if i == 0 else 1.0)
        r = h * rnd.uniform(0.10, 0.16)
        tilt = rnd.uniform(0, 0.55) if i else 0.05
        yaw = rnd.uniform(0, math.tau)
        m = (Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(tilt, 4, "X")
             @ Matrix.Translation((0, 0, h / 2 - 0.1)))
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=6, radius1=r, radius2=r * 0.15,
                              depth=h, matrix=m)
    return mesh_object(name, bm, [M_CRYSTAL])


KIT_PIECES = [
    wall("SM_GB_Wall_400"),
    wall("SM_GB_Wall_Window_400", "window"),
    wall("SM_GB_Wall_Door_400", "door"),
    ledge("SM_GB_Ledge_400"),
    buttress("SM_GB_Buttress_1200"),
    beam("SM_GB_Beam_400"),
    floor("SM_GB_Floor_400"),
    stairs("SM_GB_Stairs_200x400"),
    low_wall("SM_GB_LowWall_Vault_100"),
    block("SM_GB_Block_Mantle_200"),
    roof("SM_GB_Roof_Gable_400"),
    lamp("SM_GB_GasLamp_300"),
    crystal_cluster("SM_GB_RiftCrystal_Cluster"),
]

for ob in KIT_PIECES:
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT_DIR, ob.name + ".fbx"), use_selection=True, object_types={"MESH"},
        apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False)
    d = ob.dimensions
    print(f"[GothicKit] {ob.name}: {d.x*100:.0f} x {d.y*100:.0f} x {d.z*100:.0f} cm, {len(ob.data.polygons)} faces")

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "GothicBlockoutKit.blend"))
print("[GothicKit] exported", len(KIT_PIECES), "pieces to", OUT_DIR)

if not DO_RENDER:
    sys.exit(0)

# ------------------------------------------------------------------ concept street (preview only)
K = {o.name: o for o in KIT_PIECES}
SCN = bpy.data.collections.new("ConceptStreet")
scene.collection.children.link(SCN)
KIT.hide_render = True
for o in KIT.objects:
    o.hide_render = True
    o.hide_viewport = True


def place(name, loc, rot_deg=0.0, scale=(1, 1, 1)):
    src = K[name]
    o = src.copy()
    o.location = loc
    o.rotation_euler = (0, 0, math.radians(rot_deg))
    o.scale = scale
    o.hide_render = False
    o.hide_viewport = False
    SCN.objects.link(o)
    return o


rnd = random.Random(3)
HALF_STREET = 4.0
for side in (-1, 1):
    for m in range(5):
        y0 = m * MODULE
        for storey in range(3):
            z = storey * MODULE
            kind = "SM_GB_Wall_Door_400" if storey == 0 and m in (1, 3) else (
                "SM_GB_Wall_Window_400" if (storey > 0 or m % 2 == 0) and rnd.random() > 0.2 else "SM_GB_Wall_400")
            if side < 0:   # left facade faces +X
                place(kind, (-HALF_STREET, y0, z), 90)
                if storey > 0:
                    place("SM_GB_Ledge_400", (-HALF_STREET, y0, z - LEDGE_H), 90)
            else:          # right facade faces -X
                place(kind, (HALF_STREET, y0 + MODULE, z), -90)
                if storey > 0:
                    place("SM_GB_Ledge_400", (HALF_STREET, y0 + MODULE, z - LEDGE_H), -90)
        place("SM_GB_Roof_Gable_400", (side * (HALF_STREET + 2.25) - 2.0, y0, 3 * MODULE), 0, (1.12, 1, 1))
        place("SM_GB_Buttress_1200", (side * (HALF_STREET - 0.3), y0, 0))

# Beams spanning the street (balance route) and a broken one
place("SM_GB_Beam_400", (-HALF_STREET, 6.0, 8.0), 0, (2.0, 1, 1))
place("SM_GB_Beam_400", (-HALF_STREET, 13.0, 8.0), 0, (1.15, 1, 1))

# Street props: vault walls, mantle block, stairs
place("SM_GB_LowWall_Vault_100", (0.6, 3.5, 0), 8)
place("SM_GB_LowWall_Vault_100", (-2.8, 9.0, 0), -12)
place("SM_GB_Block_Mantle_200", (1.4, 12.5, 0), 4)
place("SM_GB_Stairs_200x400", (-3.95, 14.0, 0))

# Cathedral facade closing the street
CY = 21.0
for i, x0 in enumerate((-6.0, -2.0, 2.0)):
    for storey in range(5):
        kind = "SM_GB_Wall_Door_400" if (storey == 0 and i == 1) else (
            "SM_GB_Wall_Window_400" if storey in (1, 2, 4) else "SM_GB_Wall_400")
        place(kind, (x0, CY, storey * MODULE))
        if storey > 0:
            place("SM_GB_Ledge_400", (x0, CY, storey * MODULE - LEDGE_H))
for x in (-6.3, 6.3, -2.0, 2.0):
    place("SM_GB_Buttress_1200", (x, CY - 0.3, 0), 0, (1.3, 1.3, 1.75 if abs(x) > 3 else 1.55))
place("SM_GB_Roof_Gable_400", (-6.0, CY, 20.0), 0, (3.0, 1.0, 1.1))
bpy.ops.mesh.primitive_circle_add(vertices=48, radius=1.6, fill_type="NGON", location=(0, CY - 0.02, 14.3),
                                  rotation=(math.pi / 2, 0, 0))
rose = bpy.context.active_object
rose.data.materials.append(material("M_GB_RoseWindow", (1.0, 0.45, 0.15), emission=(1.0, 0.42, 0.12), strength=10.0))
bpy.context.scene.collection.objects.unlink(rose)
SCN.objects.link(rose)

# Hollow crystal growths breaking through
for loc, s, rot in (((2.6, 5.5, 0), 1.3, 20), ((-1.4, 10.0, -0.2), 2.4, 70), ((3.2, 15.5, 0), 1.6, 140),
                    ((-3.6, 4.0, 8.0), 0.9, 200), ((0.0, CY - 1.2, 0), 2.0, 10), ((3.5, 10.5, 4.0), 0.8, 300)):
    place("SM_GB_RiftCrystal_Cluster", loc, rot, (s, s, s))

for loc, rot in (((3.3, 2.0, 0), 90), ((-3.3, 8.0, 0), -90), ((3.3, 14.0, 0), 90)):
    place("SM_GB_GasLamp_300", loc, rot)

# Ground: wet cobblestone stand-in
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 10, 0))
ground = bpy.context.active_object
ground.data.materials.append(material("M_GB_WetStone", (0.035, 0.037, 0.045), rough=0.12))
bpy.context.scene.collection.objects.unlink(ground)
SCN.objects.link(ground)

# Scale reference: Ren (192 cm capsule) with ember accent
bpy.ops.mesh.primitive_cylinder_add(radius=0.3, depth=1.92, location=(0.3, 1.2, 0.96), vertices=16)
ren = bpy.context.active_object
ren.data.materials.append(material("M_Ren_Coat", (0.025, 0.025, 0.03), rough=0.6, emission=(1.0, 0.35, 0.05), strength=0.08))
bpy.context.scene.collection.objects.unlink(ren)
SCN.objects.link(ren)

# The Rift: a jagged violet tear across the sky
bm = bmesh.new()
pts = []
x = -60.0
r2 = random.Random(11)
while x < 60.0:
    pts.append((x, 60.0 + r2.uniform(-4, 4), 30.0 + 0.18 * x + r2.uniform(-3, 3)))
    x += r2.uniform(3, 7)
prev = None
for px, py, pz in pts:
    w = r2.uniform(0.8, 3.0)
    a = bm.verts.new((px, py, pz - w))
    b = bm.verts.new((px, py, pz + w))
    if prev:
        bm.faces.new((prev[0], a, b, prev[1]))
    prev = (a, b)
me = bpy.data.meshes.new("Rift")
bm.to_mesh(me)
bm.free()
rift = bpy.data.objects.new("Rift", me)
rift.data.materials.append(material("M_Rift", (0.6, 0.2, 1.0), emission=(0.75, 0.25, 1.0), strength=30.0))
SCN.objects.link(rift)

# Lighting
def light(name, kind, energy, color, loc, rot=(0, 0, 0), size=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = color
    if size is not None and hasattr(ld, "size"):
        ld.size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot)
    SCN.objects.link(lo)


light("Moon", "SUN", 0.6, (0.55, 0.65, 1.0), (0, 0, 30), (50, 0, 160))
light("RiftGlow", "AREA", 6000.0, (0.7, 0.3, 1.0), (0, 40, 40), (-60, 0, 180), size=40)
for i, (lx, ly) in enumerate(((3.3, 2.0), (-3.3, 8.0), (3.3, 14.0))):
    light(f"Gaslight{i}", "POINT", 350.0, (1.0, 0.6, 0.3), (lx + (-0.6 if lx > 0 else 0.6), ly, 2.6))
light("RoseLight", "POINT", 2500.0, (1.0, 0.45, 0.15), (0, CY - 2.0, 14.0))
light("CrystalLight", "POINT", 900.0, (0.6, 0.2, 1.0), (-1.4, 9.0, 2.5))

world = bpy.data.worlds.new("Night")
scene.world = world
if world.node_tree is None:
    world.use_nodes = True
bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
if bg:
    bg.inputs["Color"].default_value = (0.010, 0.012, 0.030, 1.0)
    bg.inputs["Strength"].default_value = 1.0
try:
    vol = world.node_tree.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = 0.012
    vol.inputs["Color"].default_value = (0.55, 0.55, 0.75, 1.0)
    out = next(n for n in world.node_tree.nodes if n.type == "OUTPUT_WORLD")
    world.node_tree.links.new(vol.outputs["Volume"], out.inputs["Volume"])
except Exception as exc:  # fog is optional
    print("[GothicKit] fog skipped:", exc)

cam_d = bpy.data.cameras.new("ConceptCam")
cam_d.lens = 22
cam = bpy.data.objects.new("ConceptCam", cam_d)
cam.location = (-1.2, -4.5, 1.7)
cam.rotation_euler = (math.radians(97), 0, math.radians(-4))
SCN.objects.link(cam)
scene.camera = cam

scene.render.engine = "BLENDER_EEVEE"
ee = scene.eevee
for attr, val in (("use_raytracing", True), ("use_shadows", True), ("taa_render_samples", 64),
                  ("volumetric_tile_size", "8"), ("use_volumetric_shadows", True)):
    if hasattr(ee, attr):
        try:
            setattr(ee, attr, val)
        except Exception:
            pass
try:
    scene.view_settings.view_transform = "AgX"
except TypeError:
    pass
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.filepath = os.path.join(OUT_DIR, "Concept_GothicStreet_Night.png")
bpy.ops.render.render(write_still=True)
print("[GothicKit] concept rendered")
