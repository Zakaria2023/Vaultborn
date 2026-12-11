"""
Vaultborn - Oathsplitter blockout generator (Blender 5.3+).  Blockout v0.2 - anime-katana style.

Oathsplitter is TWO katanas that lock together side by side:
  - Sword mode: both blades joined -> one wide, curved, oversized blade (two-handed).
  - Twin mode:  split -> dual katanas, one per hand.
Style: anime katana (dark blade, pale cutting-edge band, glowing ember groove, long wrapped grip,
oval guard, ember cord tassel). Original design - not a copy of any existing anime sword.

This is a BLOCKOUT: correct size, silhouette and pivots, simple shapes. Final art comes later.

Run (no UI, does not touch an open Blender window):
  blender -b --factory-startup --python build_oathsplitter_blockout.py -- <output_dir> [--render]

Outputs in <output_dir>:
  SM_Oathsplitter_Spine.fbx   upper katana (its spine is the big sword's spine) + sockets
  SM_Oathsplitter_Edge.fbx    lower katana (its edge is the big sword's edge)   + sockets
  Oathsplitter_Blockout.blend source scene
  Oathsplitter_Blockout_Preview.png  (with --render)

Conventions (see Docs/TECHNICAL_ARCHITECTURE.md):
  - 1 Blender unit = 1 m; FBX exported with FBX_SCALE_UNITS so Unreal imports at scale 1.0 (cm).
  - Blade points up (+Z). Both halves share one pivot at the centre of the combined grip, so in
    Sword mode both attach to the same hand socket and line up exactly.
  - Sockets: SOCKET_BladeBase / SOCKET_BladeTip -> Unreal sockets "BladeBase" / "BladeTip"
    (used by the combat system's swept hit traces).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix

# ---------------------------------------------------------------- arguments
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DO_RENDER = "--render" in argv
paths = [a for a in argv if not a.startswith("--")]
OUT_DIR = os.path.abspath(paths[0]) if paths else os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT_DIR, exist_ok=True)

# ---------------------------------------------------------------- dimensions (metres)
GAP = 0.0015                 # half-width of the seam between the two katanas
BLADE_W = 0.042              # width of ONE katana blade (spine to edge)
HALF_CX = GAP + BLADE_W / 2  # |x| of each katana's centre line
SORI = 0.030                 # blade curvature: tip bends this far toward the spine side (-X)
KISSAKI = 0.07               # fraction of blade length used by the curved tip
HILT_Z = (-0.15, 0.15)       # 30 cm two-handed grip, centred on the pivot
HILT_R = (0.0125, 0.0165)    # oval grip radii (x, y) per katana
KASHIRA_Z = (-0.165, -0.15)  # pommel cap
TSUBA_Z = (0.15, 0.162)      # guard
TSUBA_R = (0.060, 0.046)     # guard half-oval radii (x outward from seam, y)
HABAKI_Z = (0.162, 0.19)    # blade collar
Z0, ZT = 0.162, 1.162        # blade base / tip -> 1.0 m blades (anime-oversized)
BLADE_L = ZT - Z0
ROWS = 40                    # blade lengthwise resolution
TH_SPINE, TH_EDGE = 0.0075, 0.0009

MAT_STEEL, MAT_EDGE, MAT_EMBER, MAT_GUARD, MAT_WRAP, MAT_CORD = range(6)

# Columns across each blade, from spine (0) to cutting edge (1), and the material of each strip.
COLUMNS = [0.0, 0.20, 0.30, 0.74, 1.0]
STRIP_MATS = [MAT_STEEL, MAT_EMBER, MAT_STEEL, MAT_EDGE]


# ---------------------------------------------------------------- materials
def _set_input(node, names, value):
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return


def make_material(name, color, metallic=0.0, rough=0.5, emission=None, strength=0.0):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:  # older Blender: node tree must be enabled explicitly
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None) or nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _set_input(bsdf, ["Base Color"], (*color, 1.0))
    _set_input(bsdf, ["Metallic"], metallic)
    _set_input(bsdf, ["Roughness"], rough)
    if emission:
        _set_input(bsdf, ["Emission Color", "Emission"], (*emission, 1.0))
        _set_input(bsdf, ["Emission Strength"], strength)
    mat.diffuse_color = (*color, 1.0)
    return mat


# ---------------------------------------------------------------- geometry helpers
def new_faces_since(bm, before):
    return [f for f in bm.faces if f not in before]


def tag_faces(faces, mat_index, smooth):
    for f in faces:
        f.material_index = mat_index
        f.smooth = smooth


def blade_width(t):
    """Full width until the kissaki, then the edge sweeps up to meet the spine at the tip."""
    k0 = 1.0 - KISSAKI
    if t <= k0:
        return BLADE_W
    k = (t - k0) / KISSAKI
    return max(BLADE_W * math.cos(k * math.pi / 2), 0.0008)


def build_blade(bm, side):
    """side = -1: upper katana (spine on the outside), +1: lower katana (edge on the outside)."""
    before = set(bm.faces)
    rows = []
    for i in range(ROWS + 1):
        t = i / ROWS
        z = Z0 + t * BLADE_L
        bend = -SORI * t * t                     # whole blade curves toward -X
        w = blade_width(t)
        taper = 1.0 - 0.45 * t
        if side < 0:   # spine at the outer (-X) side, edge faces the seam
            x_spine = -(GAP + BLADE_W) + bend
            direction = +1.0
        else:          # spine at the seam, edge at the outer (+X) side
            x_spine = GAP + bend
            direction = +1.0
        row = []
        for u in COLUMNS:
            x = x_spine + direction * u * w
            th = max((TH_SPINE * (1 - u) + TH_EDGE * u) * taper, 0.0005)
            row.append((bm.verts.new((x, th / 2, z)), bm.verts.new((x, -th / 2, z))))
        rows.append(row)

    n = len(COLUMNS)
    for r0, r1 in zip(rows, rows[1:]):
        for c in range(n - 1):
            m = STRIP_MATS[c]
            f = bm.faces.new((r0[c][0], r0[c + 1][0], r1[c + 1][0], r1[c][0]))   # front strip
            f.material_index = m
            b = bm.faces.new((r0[c][1], r1[c][1], r1[c + 1][1], r0[c + 1][1]))   # back strip
            b.material_index = m
        sp = bm.faces.new((r0[0][0], r1[0][0], r1[0][1], r0[0][1]))              # spine side
        sp.material_index = MAT_STEEL
        ed = bm.faces.new((r0[-1][0], r0[-1][1], r1[-1][1], r1[-1][0]))          # cutting edge side
        ed.material_index = MAT_EDGE
    for row, flip in ((rows[0], False), (rows[-1], True)):                       # base / tip caps
        loop = [v[0] for v in row] + [v[1] for v in reversed(row)]
        cap = bm.faces.new(list(reversed(loop)) if flip else loop)
        cap.material_index = MAT_STEEL
    for f in new_faces_since(bm, before):
        f.smooth = False


def build_box(bm, x_range, y_range, z_range, mat_index, bevel=0.0):
    before = set(bm.faces)
    sx, sy, sz = (x_range[1] - x_range[0]), (y_range[1] - y_range[0]), (z_range[1] - z_range[0])
    m = Matrix.Translation((sum(x_range) / 2, sum(y_range) / 2, sum(z_range) / 2)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if bevel > 0.0:
        verts = ret["verts"]
        edges = list({e for v in verts for e in v.link_edges})
        try:
            bmesh.ops.bevel(bm, geom=edges + verts, offset=bevel, segments=2, profile=0.5, affect="EDGES")
        except TypeError:
            pass  # bevel signature differs; blockout still valid without it
    tag_faces(new_faces_since(bm, before), mat_index, smooth=False)


def build_oval_cylinder(bm, cx, radii, z_range, mat_index, cut_side=0, segments=24, smooth=True):
    """Oval cylinder centred at x=cx. cut_side=-1/+1 keeps only the x<-GAP / x>GAP half (capped)."""
    before = set(bm.faces)
    depth = z_range[1] - z_range[0]
    m = Matrix.Translation((cx, 0.0, sum(z_range) / 2)) @ Matrix.Diagonal((radii[0], radii[1], 1.0, 1.0))
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                                radius1=1.0, radius2=1.0, depth=depth, matrix=m)
    if cut_side != 0:
        verts = ret["verts"]
        geom = list(set(verts) | {e for v in verts for e in v.link_edges} | {f for v in verts for f in v.link_faces})
        res = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-7, plane_co=(cut_side * GAP, 0.0, 0.0),
                                     plane_no=(1.0, 0.0, 0.0), clear_inner=(cut_side > 0), clear_outer=(cut_side < 0))
        cut_edges = [g for g in res["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
        bmesh.ops.contextual_create(bm, geom=cut_edges)
    faces = new_faces_since(bm, before)
    tag_faces(faces, mat_index, smooth=smooth)
    for f in faces:  # flat caps and cut faces stay flat-shaded
        if abs(f.normal.x) > 0.99 or abs(f.normal.z) > 0.99:
            f.smooth = False


def build_tassel(bm, cx, side):
    """Ember cord tassel hanging from the pommel, swinging outward."""
    before = set(bm.faces)
    seg, width, th = 10, 0.013, 0.003
    rows = []
    for i in range(seg + 1):
        t = i / seg
        x = cx + side * 0.05 * t * t
        z = KASHIRA_Z[0] - 0.005 - 0.17 * t
        w = width * (1.0 - 0.35 * t)
        rows.append([bm.verts.new((x + dx, dy, z)) for dx, dy in ((-w / 2, th / 2), (w / 2, th / 2), (w / 2, -th / 2), (-w / 2, -th / 2))])
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(4):
            bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    tag_faces(new_faces_since(bm, before), MAT_CORD, smooth=False)


def build_katana(name, side, materials):
    cx = side * HALF_CX
    bm = bmesh.new()
    build_blade(bm, side)
    # Habaki (blade collar)
    build_box(bm, (cx - BLADE_W / 2 - 0.001, cx + BLADE_W / 2 + 0.001), (-0.0055, 0.0055), HABAKI_Z, MAT_GUARD)
    # Tsuba: half-oval guard; both halves together form one oval guard
    build_oval_cylinder(bm, 0.0, TSUBA_R, TSUBA_Z, MAT_GUARD, cut_side=side, segments=32)
    # Tsuka (wrapped grip) and kashira (pommel cap)
    build_oval_cylinder(bm, cx, HILT_R, HILT_Z, MAT_WRAP)
    build_oval_cylinder(bm, cx, (HILT_R[0] * 1.05, HILT_R[1] * 1.05), KASHIRA_Z, MAT_GUARD)
    build_tassel(bm, cx, side)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for mat in materials:
        mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def add_socket(name, location, parent):
    empty = bpy.data.objects.new(name, None)
    empty.empty_display_type = "ARROWS"
    empty.empty_display_size = 0.04
    empty.location = location
    bpy.context.scene.collection.objects.link(empty)
    empty.parent = parent
    return empty


def export_fbx(obj, sockets, filepath, all_sockets):
    # Socket names must be unique in Blender; give this half's sockets the clean names for export.
    for s in all_sockets:
        s.name = s.name + "_tmp"
    for s, base in sockets:
        s.name = base
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    for s, _ in sockets:
        s.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=filepath, use_selection=True, object_types={"MESH", "EMPTY"},
        apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", use_mesh_modifiers=True, add_leaf_bones=False, bake_anim=False)


# ---------------------------------------------------------------- build
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0

mats = [
    make_material("M_Oathsplitter_Steel", (0.10, 0.105, 0.12), metallic=0.6, rough=0.3),   # dark blade body
    make_material("M_Oathsplitter_Edge", (0.78, 0.80, 0.84), metallic=0.3, rough=0.25),       # pale cutting edge
    make_material("M_Oathsplitter_Ember", (1.0, 0.38, 0.06), emission=(1.0, 0.36, 0.05), strength=14.0),
    make_material("M_Oathsplitter_Guard", (0.30, 0.22, 0.10), metallic=0.9, rough=0.35),      # dark gold
    make_material("M_Oathsplitter_Wrap", (0.035, 0.03, 0.03), rough=0.85),                    # black cord wrap
    make_material("M_Oathsplitter_Cord", (0.95, 0.35, 0.06), rough=0.6),                      # ember tassel
]

upper = build_katana("SM_Oathsplitter_Spine", -1, mats)
lower = build_katana("SM_Oathsplitter_Edge", +1, mats)

u_base = add_socket("SOCKET_BladeBase", (-HALF_CX, 0.0, HABAKI_Z[1]), upper)
u_tip = add_socket("SOCKET_BladeTip", (-(GAP + BLADE_W) - SORI + 0.004, 0.0, ZT - 0.01), upper)
l_base = add_socket("SOCKET_BladeBase.E", (HALF_CX, 0.0, HABAKI_Z[1]), lower)
l_tip = add_socket("SOCKET_BladeTip.E", (GAP - SORI + 0.004, 0.0, ZT - 0.01), lower)
all_sockets = [u_base, u_tip, l_base, l_tip]

export_fbx(upper, [(u_base, "SOCKET_BladeBase"), (u_tip, "SOCKET_BladeTip")],
           os.path.join(OUT_DIR, "SM_Oathsplitter_Spine.fbx"), all_sockets)
export_fbx(lower, [(l_base, "SOCKET_BladeBase"), (l_tip, "SOCKET_BladeTip")],
           os.path.join(OUT_DIR, "SM_Oathsplitter_Edge.fbx"), all_sockets)

# Readable names inside the .blend
u_base.name, u_tip.name = "SOCKET_BladeBase", "SOCKET_BladeTip"
l_base.name, l_tip.name = "SOCKET_BladeBase.Edge", "SOCKET_BladeTip.Edge"

bpy.context.view_layer.update()
for o in (upper, lower):
    d = o.dimensions
    print(f"[Oathsplitter] {o.name}: {d.x*100:.1f} x {d.y*100:.1f} x {d.z*100:.1f} cm, "
          f"{len(o.data.vertices)} verts, {len(o.data.polygons)} faces")

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "Oathsplitter_Blockout.blend"))
print("[Oathsplitter] exported to", OUT_DIR)


# ---------------------------------------------------------------- preview render (not saved in .blend)
def add_label(text, x, z, size=0.05):
    curve = bpy.data.curves.new(text, type="FONT")
    curve.body = text
    curve.size = size
    curve.align_x = "CENTER"
    obj = bpy.data.objects.new("LBL_" + text, curve)
    obj.location = (x, -0.05, z)
    obj.rotation_euler = (math.pi / 2, 0.0, 0.0)
    obj.data.materials.append(make_material("M_Label", (0.85, 0.85, 0.85), emission=(0.9, 0.9, 0.9), strength=1.5))
    scene.collection.objects.link(obj)


if DO_RENDER:
    upper.location.x = -0.32   # Sword mode (both katanas locked together) on the left
    lower.location.x = -0.32
    for o, dx, rot in ((upper, 0.22, 0.12), (lower, 0.48, -0.06)):  # Twin mode on the right
        c = o.copy()
        c.location = (dx, 0.0, 0.0)
        c.rotation_euler = (0.0, rot, 0.0)
        scene.collection.objects.link(c)
    for s in all_sockets:
        s.hide_render = True
    add_label("SWORD MODE", -0.34, -0.50)
    add_label("TWIN MODE", 0.36, -0.50)
    add_label("OATHSPLITTER  -  blockout v0.2  -  anime katana style", 0.02, 1.28, size=0.042)

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 2.0
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    cam.location = (0.02, -3.0, 0.40)
    cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
    scene.collection.objects.link(cam)
    scene.camera = cam

    for lname, energy, size, color, loc, rot in (
        ("Key", 220.0, 2.0, (1.0, 1.0, 1.0), (-1.2, -2.0, 2.0), (55, 0, -30)),
        ("Rim", 120.0, 1.5, (1.0, 0.6, 0.35), (1.5, 1.5, 1.2), (-60, 0, 140)),
    ):
        light = bpy.data.lights.new(lname, type="AREA")
        light.energy, light.size, light.color = energy, size, color
        lo = bpy.data.objects.new(lname, light)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot)
        scene.collection.objects.link(lo)

    world = bpy.data.worlds.new("PreviewWorld")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.05, 0.05, 0.07, 1.0)
        bg.inputs["Strength"].default_value = 1.0

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1400
    scene.render.filepath = os.path.join(OUT_DIR, "Oathsplitter_Blockout_Preview.png")
    bpy.ops.render.render(write_still=True)
    print("[Oathsplitter] preview rendered")
