"""
Vaultborn - Ren costume blockout + Oathsplitter (curved sabres) generator (Blender 5.3+).

What it makes (all original shapes, built from the specification in Docs/CHARACTER_DESIGN.md):
  1. Oathsplitter v0.3, both modes of the weapon (GDD section 7.2), weapon space, for the hands:
       Twin mode: TWO deeply curved sabres (the user's choice of 2026-12-12). Dark blade, pale
       cutting edge, glowing ember groove, brass guard and pommel, cord-wrapped grip, ember tassel.
         Art/Weapons/Oathsplitter/SM_OathsplitterSabre_Spine.fbx, SM_OathsplitterSabre_Edge.fbx
       Sword mode: the halves locked into ONE broad, straight, double-edged two-handed blade with
       a glowing ember seam down the middle (the user asked for a big sword on 2026-12-19).
         Art/Weapons/Oathsplitter/SM_Oathsplitter_Greatsword.fbx
  2. Ren's costume as a PROXY BLOCKOUT: rigid pieces that attach to the bones of the UE5 mannequin
     (hair with the ash streak, cuirass with the glowing seam and six iron Seals, short split coat
     with ember lining and long coat tails, sash, belt, vambrace, arm wraps, climbing boots) and the
     big sword worn on the back.
       Art/Characters/Ren/SM_Ren_<Piece>.fbx + ren_blockout.json  (which piece goes on which bone)
  3. With --render: Ren_Blockout_Front.png / Ren_Blockout_Back.png (pieces on a grey stand-in body).

This is a blockout for silhouette, proportions and colour. It is NOT the final character: that is a
MetaHuman body with a modelled, skinned costume (CHARACTER_DESIGN.md section 11).

Run (no UI, does not touch an open Blender window):
  blender -b --factory-startup --python build_ren_blockout.py -- [--render]

Needs Art/Characters/Ren/mannequin_ref_pose.json (Tools/Unreal/export_mannequin_ref_pose.py).

Conventions:
  - Costume pieces are modelled in the mannequin's own space in centimetres, the way Unreal sees
    it: +X = the character's left, +Y = front, +Z = up, origin between the feet. Each piece is
    exported in that space, so in the game it is attached to its bone with the inverse of the
    bone's reference transform (AVBCharacter::ApplyCostume).
  - Unreal's Y axis is Blender's -Y (FBX export with -Z forward, Y up), handled in finish().
  - 1 Blender unit = 1 m; FBX_SCALE_UNITS makes Unreal import at scale 1.
"""

import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DO_RENDER = "--render" in argv
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT_CHAR = os.path.join(ROOT, "Art", "Characters", "Ren")
OUT_SWORD = os.path.join(ROOT, "Art", "Weapons", "Oathsplitter")
os.makedirs(OUT_CHAR, exist_ok=True)
os.makedirs(OUT_SWORD, exist_ok=True)

with open(os.path.join(OUT_CHAR, "mannequin_ref_pose.json"), encoding="utf-8") as f:
    REF = json.load(f)

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def P(bone):
    return Vector(REF[bone]["pos"])


# ---------------------------------------------------------------- materials
def _set_input(node, names, value):
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return


def make_material(name, color, metallic=0.0, rough=0.5, emission=None, strength=0.0):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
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


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0

# Colours from CHARACTER_DESIGN.md section 8 (linear values).
MAT_DEFS = [
    ("M_Ren_Cloth", dict(color=(0.020, 0.020, 0.025), rough=0.85)),                      # charcoal coat, trousers
    ("M_Ren_Leather", dict(color=(0.030, 0.017, 0.011), rough=0.6)),                     # black-brown leather
    ("M_Ren_Ember", dict(color=(1.0, 0.38, 0.06), emission=(1.0, 0.36, 0.05), strength=3.0)),   # lining, chest seam
    ("M_Ren_Sash", dict(color=(0.156, 0.012, 0.012), rough=0.9)),                        # deep red wool
    ("M_Ren_Brass", dict(color=(0.332, 0.195, 0.045), metallic=1.0, rough=0.35)),
    ("M_Ren_Iron", dict(color=(0.042, 0.042, 0.050), metallic=0.9, rough=0.55)),          # Seals, toe caps
    ("M_Ren_Hair", dict(color=(0.010, 0.008, 0.007), rough=0.7)),
    ("M_Ren_Ash", dict(color=(0.323, 0.323, 0.323), rough=0.7)),                         # the ash-grey streak
    ("M_Ren_Wrap", dict(color=(0.140, 0.120, 0.100), rough=0.9)),                        # cloth bindings
    ("M_Ren_Stitch", dict(color=(0.900, 0.300, 0.050), rough=0.7)),                      # orange boot stitching
    ("M_Oathsplitter_Steel", dict(color=(0.10, 0.105, 0.12), metallic=0.6, rough=0.3)),  # dark blade
    ("M_Oathsplitter_Edge", dict(color=(0.78, 0.80, 0.84), metallic=0.3, rough=0.25)),   # pale cutting edge
    ("M_Oathsplitter_Ember", dict(color=(1.0, 0.38, 0.06), emission=(1.0, 0.36, 0.05), strength=6.0)),
    ("M_Oathsplitter_Guard", dict(color=(0.332, 0.195, 0.045), metallic=1.0, rough=0.35)),
    ("M_Oathsplitter_Wrap", dict(color=(0.035, 0.030, 0.030), rough=0.85)),
    ("M_Oathsplitter_Cord", dict(color=(0.95, 0.35, 0.06), rough=0.6)),
    ("M_Proxy_Body", dict(color=(0.35, 0.35, 0.36), rough=0.8)),                         # preview stand-in only
]
MATS = [make_material(n, **d) for n, d in MAT_DEFS]
CLOTH, LEATHER, EMBER, SASH, BRASS, IRON, HAIR, ASH, WRAP, STITCH, STEEL, EDGE, S_EMBER, GUARD, S_WRAP, CORD, BODY = range(len(MATS))


# ---------------------------------------------------------------- geometry helpers (centimetres)
def perp_basis(axis, hint=None):
    axis = axis.normalized()
    hint = hint or (Y if abs(axis.dot(Z)) > 0.9 else Z)
    u = axis.cross(hint).normalized()
    return u, axis.cross(u).normalized()


def skin(bm, rings, mat, caps=True, smooth=True, col_mats=None):
    """Quads between consecutive closed rings. mat: one index, or one per ring gap. col_mats: one per column."""
    for k, (r0, r1) in enumerate(zip(rings, rings[1:])):
        n = len(r0)
        for i in range(n):
            f = bm.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]))
            f.material_index = col_mats[i] if col_mats else (mat[k] if isinstance(mat, (list, tuple)) else mat)
            f.smooth = smooth
    if caps:
        cap_mat = col_mats[0] if col_mats else (mat[0] if isinstance(mat, (list, tuple)) else mat)
        for ring in (list(reversed(rings[0])), rings[-1]):
            bm.faces.new(ring).material_index = cap_mat


def tube(bm, a, b, ra, rb, mat, seg=14, squash=1.0, hint=None):
    """Tapered round (or oval) bar from a to b."""
    u, v = perp_basis(b - a, hint)
    rings = []
    for c, r in ((a, ra), (b, rb)):
        rings.append([bm.verts.new(c + u * (r * math.cos(t)) + v * (r * squash * math.sin(t)))
                      for t in (2 * math.pi * i / seg for i in range(seg))])
    skin(bm, rings, mat)


def ellipse_ring(bm, c, rx, ry, seg=24):
    return [bm.verts.new((c.x + rx * math.sin(t), c.y + ry * math.cos(t), c.z))
            for t in (2 * math.pi * i / seg for i in range(seg))]


def frustum(bm, c0, rx0, ry0, c1, rx1, ry1, mat, seg=24):
    """Solid body with elliptical cross-sections (around the torso)."""
    skin(bm, [ellipse_ring(bm, c0, rx0, ry0, seg), ellipse_ring(bm, c1, rx1, ry1, seg)], mat)


def box(bm, c, hx, hy, hz, mat, axes=(X, Y, Z)):
    ax, ay, az = axes
    v = [bm.verts.new(c + ax * (sx * hx) + ay * (sy * hy) + az * (sz * hz))
         for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    for idx in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        f = bm.faces.new([v[i] for i in idx])
        f.material_index = mat
    return v


def ellipsoid(bm, c, rx, ry, rz, mat, seg=16):
    before = set(bm.faces)
    verts = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1.0)["verts"]
    for vert in verts:
        vert.co = Vector((c.x + vert.co.x * rx, c.y + vert.co.y * ry, c.z + vert.co.z * rz))
    for f in bm.faces:
        if f not in before:
            f.material_index = mat
            f.smooth = True
    return verts


def arc_shell(bm, c0, rx0, ry0, c1, rx1, ry1, a0, a1, thick, mat_out, mat_in, seg=12):
    """A wall that follows part of an ellipse (angle 0 = front, 90 = the character's left), tapering from
    the bottom ellipse (c0) to the top one (c1). Outside and inside can have different materials."""
    def pt(c, rx, ry, a):
        t = math.radians(a)
        return bm.verts.new((c.x + rx * math.sin(t), c.y + ry * math.cos(t), c.z))
    angles = [a0 + (a1 - a0) * i / seg for i in range(seg + 1)]
    ob = [pt(c0, rx0, ry0, a) for a in angles]
    ib = [pt(c0, rx0 - thick, ry0 - thick, a) for a in angles]
    ot = [pt(c1, rx1, ry1, a) for a in angles]
    it = [pt(c1, rx1 - thick, ry1 - thick, a) for a in angles]
    for i in range(seg):
        for quad, mat in (((ob[i], ob[i + 1], ot[i + 1], ot[i]), mat_out), ((ib[i], it[i], it[i + 1], ib[i + 1]), mat_in),
                          ((ot[i], ot[i + 1], it[i + 1], it[i]), mat_out), ((ob[i], ib[i], ib[i + 1], ob[i + 1]), mat_out)):
            f = bm.faces.new(quad)
            f.material_index = mat
            f.smooth = True
    for i in (0, seg):
        bm.faces.new((ob[i], ot[i], it[i], ib[i])).material_index = mat_out


def radial_axes(angle_deg):
    """(tangent, outward, up) at an angle around the body."""
    t = math.radians(angle_deg)
    out = Vector((math.sin(t), math.cos(t), 0.0))
    return Vector((math.cos(t), -math.sin(t), 0.0)), out, Z


def finish(name, bm, link=True):
    """cm in Unreal's axes -> Blender metres, consistent outward normals, a mesh object with only the materials it uses."""
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.01, -v.co.y * 0.01, v.co.z * 0.01))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    used = sorted({f.material_index for f in bm.faces})
    remap = {old: new for new, old in enumerate(used)}
    for f in bm.faces:
        f.material_index = remap[f.material_index]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for old in used:
        me.materials.append(MATS[old])
    obj = bpy.data.objects.new(name, me)
    if link:
        scene.collection.objects.link(obj)
    return obj


def export_fbx(objects, filepath):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.fbx(
        filepath=filepath, use_selection=True, object_types={"MESH", "EMPTY"},
        apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", use_mesh_modifiers=True, add_leaf_bones=False, bake_anim=False)


# ---------------------------------------------------------------- Oathsplitter: two curved sabres
BLADE_L = 100.0          # blade length
BLADE_Z0 = 18.0          # blade starts here (above the guard and collar); the pivot is the middle of the grip
BLADE_W = 3.6            # width of ONE sabre's blade
SEAM = 0.15              # half the gap between the two sabres when locked together
CURVE = 20.0             # how far the tip sweeps back toward the spine side (-X): a deep sabre curve
GRIP_Z = (-14.0, 14.0)
ROWS = 36


def sabre_curve(t):
    return -CURVE * t ** 1.9


def sabre_width(t, side):
    """Blade width factor along the length: full, a slight flare before the tip (outer sabre only), then a clipped point."""
    flare = 1.0 + (0.16 * math.sin(math.pi * (t - 0.55) / 0.5) if side > 0 and 0.55 < t < 0.8 else 0.0)
    if t > 0.8:
        peak = 1.16 if side > 0 else 1.0
        return max(0.03, peak * (1.0 - ((t - 0.8) / 0.2) ** 1.7))
    return flare


def build_sabre(bm, side, tassel=True):
    """side -1 = the "Spine" sabre (its back is the big sword's back), +1 = the "Edge" sabre.
    Built in weapon space: blade up +Z, cutting edge toward +X, flat along Y, pivot at the middle of the grip."""
    spine_x = (-SEAM - BLADE_W) if side < 0 else SEAM

    # Blade: cross-section from the spine (thick) to the edge (thin), with an ember groove near the spine
    # and a pale band along the edge, on both faces.
    rings = []
    for i in range(ROWS + 1):
        t = i / ROWS * 0.995
        w = BLADE_W * sabre_width(t, side)
        xs = spine_x + sabre_curve(t)
        z = BLADE_Z0 + BLADE_L * t
        th = 0.42 * (0.35 + 0.65 * min(1.0, sabre_width(t, side)))
        prof = [(0.0, th), (0.2, th * 0.95), (0.34, th * 0.9), (0.7, th * 0.55), (1.0, 0.0)]
        pts = [(xs + w * u, y) for u, y in prof] + [(xs + w * u, -y) for u, y in reversed(prof[:-1])]
        rings.append([bm.verts.new((px, py, z)) for px, py in pts])
    col = [STEEL, S_EMBER, STEEL, EDGE, EDGE, STEEL, S_EMBER, STEEL, STEEL]
    skin(bm, rings, STEEL, smooth=False, col_mats=col)

    cx = side * (SEAM + BLADE_W / 2)
    # Collar and langets at the blade base, cross-guard with a turned-down tip, grip, pommel.
    box(bm, Vector((cx, 0, 16.8)), BLADE_W / 2 + 0.1, 0.75, 1.25, GUARD)
    box(bm, Vector((cx, 0, 20.5)), 0.9, 0.55, 2.6, GUARD)
    box(bm, Vector((side * (SEAM + 3.9), 0, 14.8)), 3.9, 1.5, 0.8, GUARD)
    box(bm, Vector((side * (SEAM + 7.4), 0, 13.3)), 0.75, 1.1, 2.0, GUARD)
    tube(bm, Vector((cx, 0, GRIP_Z[0])), Vector((cx, 0, GRIP_Z[1])), 1.6, 1.6, S_WRAP, seg=12, squash=0.85, hint=Y)
    for z in (-9.5, -4.5, 0.5, 5.5, 10.5):      # cord wrap bands
        tube(bm, Vector((cx, 0, z)), Vector((cx, 0, z + 1.2)), 1.75, 1.75, CORD, seg=12, squash=0.85, hint=Y)
    box(bm, Vector((cx, 0, -15.6)), 1.9, 1.45, 1.7, GUARD)
    if side > 0:
        # The hooked pommel of a sabre, toward the edge side, and the ember tassel.
        box(bm, Vector((cx + 2.2, 0, -16.6)), 1.5, 1.2, 1.0, GUARD)
        if tassel:
            tube(bm, Vector((cx + 3.2, 0, -17.2)), Vector((cx + 5.0, 0, -29.0)), 0.35, 0.35, CORD, seg=8)
            tube(bm, Vector((cx + 5.0, 0, -29.0)), Vector((cx + 5.6, 0, -37.0)), 1.1, 0.5, CORD, seg=8)


# Sword mode: the two halves locked into one broad, straight, double-edged two-handed blade. The seam
# between the halves glows ember (this is the sword on Ren's back). Our own profile and fittings.
GS_BLADE_L = 122.0
GS_BLADE_Z0 = 21.0
GS_HALF_W = 5.6
GS_GRIP_Z = (-17.0, 17.0)


def gs_width(t):
    """Half-blade width factor: a slight waist, then a long point."""
    if t > 0.78:
        return max(0.03, 0.94 * (1.0 - ((t - 0.78) / 0.22) ** 1.5))
    return 1.0 - 0.06 * math.sin(math.pi * min(t / 0.78, 1.0))


def build_greatsword(bm, tassel=True):
    for side in (-1, 1):
        rings = []
        for i in range(ROWS + 1):
            t = i / ROWS * 0.995
            w = GS_HALF_W * gs_width(t)
            z = GS_BLADE_Z0 + GS_BLADE_L * t
            th = 0.75 * (0.35 + 0.65 * gs_width(t))
            prof = [(0.0, th), (0.10, th), (0.26, th * 0.92), (0.72, th * 0.5), (1.0, 0.0)]
            pts = [(side * (SEAM + w * u), y) for u, y in prof] + [(side * (SEAM + w * u), -y) for u, y in reversed(prof[:-1])]
            rings.append([bm.verts.new((px, py, z)) for px, py in pts])
        skin(bm, rings, STEEL, smooth=False, col_mats=[S_EMBER, STEEL, STEEL, EDGE, EDGE, STEEL, STEEL, S_EMBER, STEEL])
        # Cross-guard arm with a turned-down tip and a pierced block (our geometric motif), collar.
        box(bm, Vector((side * 6.5, 0, 18.6)), 6.5, 1.7, 1.0, GUARD)
        box(bm, Vector((side * 12.4, 0, 16.6)), 0.9, 1.3, 2.6, GUARD)
        box(bm, Vector((side * 5.2, 0, 18.6)), 1.3, 1.95, 1.3, STEEL)
        box(bm, Vector((side * 3.0, 0, 20.6)), 2.9, 1.1, 1.0, GUARD)
    box(bm, Vector((0, 0, 60.0)), SEAM, 0.3, 40.0, S_EMBER)                      # the glowing seam between the halves
    tube(bm, Vector((0, 0, GS_GRIP_Z[0])), Vector((0, 0, GS_GRIP_Z[1])), 2.0, 2.0, S_WRAP, seg=12, squash=0.8, hint=Y)
    for k in range(7):                                                            # cord wrap bands
        z = GS_GRIP_Z[0] + 2.5 + k * 4.5
        tube(bm, Vector((0, 0, z)), Vector((0, 0, z + 1.3)), 2.15, 2.15, CORD, seg=12, squash=0.8, hint=Y)
    box(bm, Vector((0, 0, -19.2)), 2.6, 1.7, 2.2, GUARD)                          # pommel
    box(bm, Vector((0, 0, -22.0)), 1.4, 1.2, 0.8, STEEL)
    if tassel:
        tube(bm, Vector((0, 0, -22.6)), Vector((2.0, 0, -34.0)), 0.35, 0.35, CORD, seg=8)
        tube(bm, Vector((2.0, 0, -34.0)), Vector((2.6, 0, -43.0)), 1.2, 0.5, CORD, seg=8)


def add_socket(name, location_cm, parent):
    empty = bpy.data.objects.new(name, None)
    empty.empty_display_type = "ARROWS"
    empty.empty_display_size = 0.04
    empty.location = Vector(location_cm) * 0.01
    scene.collection.objects.link(empty)
    empty.parent = parent
    return empty


def export_sabres():
    for side, name in ((-1, "SM_OathsplitterSabre_Spine"), (1, "SM_OathsplitterSabre_Edge")):
        bm = bmesh.new()
        build_sabre(bm, side)
        obj = finish(name, bm)
        cx = side * (SEAM + BLADE_W / 2)
        base = add_socket("SOCKET_BladeBase", (cx, 0, BLADE_Z0), obj)
        tip = add_socket("SOCKET_BladeTip", (cx + sabre_curve(0.99), 0, BLADE_Z0 + BLADE_L * 0.99), obj)
        export_fbx([obj, base, tip], os.path.join(OUT_SWORD, name + ".fbx"))
        d = obj.dimensions
        print(f"[Ren] {name}: {d.x * 100:.1f} x {d.y * 100:.1f} x {d.z * 100:.1f} cm, {len(obj.data.polygons)} faces")
        base.name, tip.name = f"SOCKET_BladeBase.{name}", f"SOCKET_BladeTip.{name}"   # free the names for the next sabre
        obj.hide_render = True          # the hand weapons are not part of the character preview

    bm = bmesh.new()
    build_greatsword(bm)
    obj = finish("SM_Oathsplitter_Greatsword", bm)
    base = add_socket("SOCKET_BladeBase", (0, 0, GS_BLADE_Z0), obj)
    tip = add_socket("SOCKET_BladeTip", (0, 0, GS_BLADE_Z0 + GS_BLADE_L * 0.99), obj)
    export_fbx([obj, base, tip], os.path.join(OUT_SWORD, obj.name + ".fbx"))
    d = obj.dimensions
    print(f"[Ren] {obj.name}: {d.x * 100:.1f} x {d.y * 100:.1f} x {d.z * 100:.1f} cm, {len(obj.data.polygons)} faces")
    base.name, tip.name = "SOCKET_BladeBase.Great", "SOCKET_BladeTip.Great"
    obj.hide_render = True


# ---------------------------------------------------------------- Ren's costume pieces (mannequin space, cm)
PIECES = []     # (object, bone)


def piece(name, bone, build):
    bm = bmesh.new()
    build(bm)
    obj = finish("SM_Ren_" + name, bm)
    PIECES.append((obj, bone))
    return obj


def lerp(a, b, t):
    return a + (b - a) * t


def build_hair(bm):
    c = Vector((0.0, 0.3, 171.4))
    ellipsoid(bm, c, 11.4, 12.7, 11.3, HAIR)
    # Keep the hair above a hairline that is high on the forehead and low at the nape.
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=Vector((0, 0, 170.0)), plane_no=Vector((0, -0.52, 1.0)).normalized(), clear_inner=True)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    for f in bm.faces:
        f.material_index = HAIR
    # Messy fringe over the forehead; the left lock is the ash-grey streak. Tufts at the nape.
    tilt = Matrix.Rotation(math.radians(-24), 3, "X")
    for x, length, mat in ((-6.2, 3.6, HAIR), (-2.2, 4.4, HAIR), (1.6, 3.8, HAIR), (5.6, 5.0, ASH)):
        axes = (X, tilt @ Y, tilt @ Z)
        box(bm, Vector((x, 12.3, 177.0 - length * 0.5)), 1.9, 1.1, length, mat, axes)
    back = Matrix.Rotation(math.radians(28), 3, "X")
    for x in (-5.0, 0.0, 5.0):
        box(bm, Vector((x, -11.6, 163.5)), 2.3, 1.2, 4.0, HAIR, (X, back @ Y, back @ Z))


def build_torso(bm, z0, z1, r0, r1, seal_z, coat_z0, coat_z1, collar=False):
    """One segment of the cuirass (leather), its glowing chest seam with iron Seals across it, and the coat over it.
    r0 / r1 = (centre y, half width, half depth) at the bottom / top."""
    c0, c1 = Vector((0, r0[0], z0)), Vector((0, r1[0], z1))
    frustum(bm, c0, r0[1], r0[2], c1, r1[1], r1[2], LEATHER)
    zm = (z0 + z1) / 2
    front = lerp(r0[0] + r0[2], r1[0] + r1[2], 0.5)
    box(bm, Vector((0, front - 0.1, zm)), 1.5, 0.5, (z1 - z0) / 2 - 0.4, EMBER)            # the seam
    for z in seal_z:                                                                         # iron Seals riveted across it
        box(bm, Vector((0, front + 0.5, z)), 5.6, 0.6, 1.0, IRON)
        for x in (-4.6, 4.6):
            box(bm, Vector((x, front + 1.1, z)), 0.5, 0.25, 0.5, BRASS)
    # Coat: open at the front, charcoal outside, ember lining inside.
    k0, k1 = (coat_z0 - z0) / (z1 - z0), (coat_z1 - z0) / (z1 - z0)
    def at(k):
        return Vector((0, lerp(r0[0], r1[0], k), lerp(z0, z1, k))), lerp(r0[1], r1[1], k) + 1.7, lerp(r0[2], r1[2], k) + 1.7
    (ca, rxa, rya), (cb, rxb, ryb) = at(k0), at(k1)
    arc_shell(bm, ca, rxa, rya, cb, rxb, ryb, 36, 324, 1.0, CLOTH, EMBER, seg=18)
    if collar:
        arc_shell(bm, Vector((0, -1.0, z1 - 1.0)), 11.5, 10.5, Vector((0, -1.5, z1 + 6.5)), 9.6, 9.2, 80, 280, 0.9, CLOTH, EMBER, seg=12)


def build_hips(bm):
    py = P("pelvis").y
    # Sash (deep red, brass trim), belt with buckle, three pouches, the hook-chain coil on the left hip.
    frustum(bm, Vector((0, py, 95.5)), 17.8, 12.8, Vector((0, py, 108.5)), 16.4, 12.6, SASH)
    frustum(bm, Vector((0, py, 95.5)), 18.0, 13.0, Vector((0, py, 96.3)), 18.0, 13.0, BRASS)
    frustum(bm, Vector((0, py, 107.7)), 16.7, 12.85, Vector((0, py, 108.5)), 16.7, 12.85, BRASS)
    frustum(bm, Vector((0, py, 99.6)), 18.5, 13.5, Vector((0, py, 102.6)), 18.3, 13.4, LEATHER)
    box(bm, Vector((0, py + 13.6, 101.1)), 2.4, 0.5, 2.0, BRASS)
    for angle in (300, 248, 118):
        t, out, up = radial_axes(angle)
        rx, ry = 18.4, 13.4
        c = Vector((rx * math.sin(math.radians(angle)), py + ry * math.cos(math.radians(angle)), 98.5)) + out * 2.0
        box(bm, c, 3.2, 2.2, 3.6, LEATHER, (t, out, up))
        box(bm, c + out * 2.3 + up * 1.2, 0.6, 0.2, 0.6, BRASS, (t, out, up))
    t, out, up = radial_axes(78)
    c = Vector((18.4 * math.sin(math.radians(78)), py + 13.4 * math.cos(math.radians(78)), 97.5)) + out * 1.6
    tube(bm, c - out * 1.4, c + out * 1.4, 5.6, 5.6, IRON, seg=16)
    tube(bm, c + out * 1.4, c + out * 2.0, 2.4, 2.4, BRASS, seg=12)
    # The sash's loose ends hang at the left front.
    t, out, up = radial_axes(32)
    c = Vector((17.6 * math.sin(math.radians(32)), py + 12.8 * math.cos(math.radians(32)), 86.0)) + out * 1.0
    box(bm, c, 3.4, 0.5, 12.5, SASH, (t, out, up))
    box(bm, c - up * 12.9, 3.5, 0.6, 0.6, BRASS, (t, out, up))
    # Long coat: two panels split at the centre back, wrapping the sides and flaring back and out, ember lining
    # inside. They end at mid-calf (the user asked for a long, dramatic coat on 2026-12-19). Open at the front
    # so the legs can run and climb.
    top = Vector((0, py, 106.0))
    bottom = Vector((0, py - 21.0, 36.0))
    arc_shell(bm, bottom, 29.0, 21.0, top, 18.9, 13.9, 70, 177, 0.9, CLOTH, EMBER, seg=14)
    arc_shell(bm, bottom, 29.0, 21.0, top, 18.9, 13.9, 183, 290, 0.9, CLOTH, EMBER, seg=14)


def build_sleeve(bm, side):
    s, e = P("upperarm_" + side), P("lowerarm_" + side)
    a, b = lerp(s, e, 0.04), lerp(s, e, 0.76)
    ellipsoid(bm, s + Vector((0, 0, 0.5)), 8.3, 8.0, 7.0, CLOTH)                # shoulder of the coat
    tube(bm, a, b, 7.1, 6.3, CLOTH)
    tube(bm, b, lerp(s, e, 0.80), 6.6, 6.6, LEATHER)                          # turned-back leather cuff


def build_vambrace(bm):
    e, w = P("lowerarm_l"), P("hand_l")
    tube(bm, lerp(e, w, 0.16), lerp(e, w, 0.86), 5.9, 4.8, LEATHER)
    for k0, k1, r in ((0.14, 0.19, 6.2), (0.84, 0.89, 5.1)):
        tube(bm, lerp(e, w, k0), lerp(e, w, k1), r, r, BRASS)


def build_arm_wrap(bm):
    e, w = P("lowerarm_r"), P("hand_r")
    for i in range(6):
        k = 0.18 + i * 0.12
        r = lerp(5.4, 4.5, i / 5) + (0.15 if i % 2 else 0.0)
        tube(bm, lerp(e, w, k), lerp(e, w, k + 0.115), r, r - 0.15, WRAP)


def build_boot_shaft(bm, side):
    k, a = P("calf_" + side), P("foot_" + side)
    for i in range(3):                                                         # trousers wrapped at the calf
        t0 = 0.20 + i * 0.075
        tube(bm, lerp(k, a, t0), lerp(k, a, t0 + 0.07), 7.5 - i * 0.1, 7.4 - i * 0.1, WRAP)
    tube(bm, lerp(k, a, 0.44), lerp(k, a, 0.99), 7.4, 6.0, LEATHER)
    tube(bm, lerp(k, a, 0.425), lerp(k, a, 0.445), 7.7, 7.7, STITCH)         # the orange stitch line
    box(bm, k + Vector((0, 6.8, -1.5)), 4.6, 1.2, 5.6, LEATHER)                # reinforced knee


def foot_axes(side):
    # From the ankle to the ball of the foot (bone axes are mirrored on the right side, positions are not).
    fwd = P("ball_" + side) - P("foot_" + side)
    fwd.z = 0.0
    fwd.normalize()
    return fwd.cross(Z).normalized() * -1.0, fwd, Z


def build_boot_foot(bm, side):
    a, b = P("foot_" + side), P("ball_" + side)
    ax = foot_axes(side)
    heel = Vector((a.x, a.y, 0.0)) - ax[1] * 7.5
    length = (Vector((b.x, b.y, 0.0)) - heel).dot(ax[1]) + 0.5
    box(bm, heel + ax[1] * (length / 2) + Z * 5.4, 5.5, length / 2, 5.4, LEATHER, ax)
    box(bm, heel + ax[1] * (length / 2) + Z * 0.6, 5.8, length / 2 + 0.3, 0.6, CLOTH, ax)   # soft sole


def build_toe(bm, side):
    b = P("ball_" + side)
    ax = foot_axes(side)
    c = Vector((b.x, b.y, 0.0)) + ax[1] * 5.2
    box(bm, c + Z * 3.9, 5.3, 5.4, 3.5, IRON, ax)                              # hard toe cap
    box(bm, c + Z * 0.6, 5.6, 5.7, 0.6, CLOTH, ax)


# Oathsplitter (sword mode) on the back: handle over the right shoulder, blade running down toward the left hip.
BACK_PIVOT = Vector((-19.0, -18.0, 166.0))
BACK_DOWN = Vector((0.342, 0.0, -0.940))            # blade direction: 20 degrees off vertical
BACK_EDGE = Vector((-0.940, 0.0, -0.342))           # the cutting edge faces down and to the right


def to_back(v):
    return BACK_PIVOT + BACK_EDGE * v.x + Y * v.y + BACK_DOWN * v.z


def build_sabres_on_back(bm):
    build_greatsword(bm, tassel=False)
    for v in bm.verts:
        v.co = to_back(v.co)
    # Harness: a leather strap across the upper back with a brass buckle, and the iron mount under the guards.
    strap_dir = Vector((0.55, 0.0, -0.835))
    box(bm, Vector((-3.0, -14.6, 136.0)), 2.1, 0.5, 19.0, LEATHER, (strap_dir.cross(Y).normalized(), Y, strap_dir))
    box(bm, Vector((-6.5, -15.0, 141.0)), 2.6, 0.6, 2.0, BRASS, (strap_dir.cross(Y).normalized(), Y, strap_dir))
    box(bm, to_back(Vector((0, -1.8, 27.0))), 5.0, 1.0, 5.5, IRON, (BACK_EDGE, Y, BACK_DOWN))


def build_costume():
    piece("Hair", "head", build_hair)
    piece("TorsoUpper", "spine_05", lambda bm: build_torso(
        bm, 129.0, 147.5, (2.2, 17.9, 13.4), (0.6, 18.6, 12.6), (132.5, 138.5, 144.5), 129.0, 149.5, collar=True))
    piece("TorsoLower", "spine_03", lambda bm: build_torso(
        bm, 108.0, 130.5, (2.6, 15.9, 12.3), (2.2, 17.6, 13.3), (111.5, 118.5, 125.5), 106.0, 131.0))
    piece("Hips", "pelvis", build_hips)
    piece("SleeveL", "upperarm_l", lambda bm: build_sleeve(bm, "l"))
    piece("SleeveR", "upperarm_r", lambda bm: build_sleeve(bm, "r"))
    piece("VambraceL", "lowerarm_l", build_vambrace)
    piece("WrapR", "lowerarm_r", build_arm_wrap)
    for side, tag in (("l", "L"), ("r", "R")):
        piece("Boot" + tag, "calf_" + side, lambda bm, s=side: build_boot_shaft(bm, s))
        piece("Foot" + tag, "foot_" + side, lambda bm, s=side: build_boot_foot(bm, s))
        piece("Toe" + tag, "ball_" + side, lambda bm, s=side: build_toe(bm, s))
    piece("SwordOnBack", "spine_05", build_sabres_on_back)

    manifest = {"pieces": [{"mesh": o.name, "bone": bone} for o, bone in PIECES]}
    with open(os.path.join(OUT_CHAR, "ren_blockout.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1)
    for obj, bone in PIECES:
        export_fbx([obj], os.path.join(OUT_CHAR, obj.name + ".fbx"))
        d = obj.dimensions
        print(f"[Ren] {obj.name} -> {bone}: {d.x * 100:.0f} x {d.y * 100:.0f} x {d.z * 100:.0f} cm, {len(obj.data.polygons)} faces")


# ---------------------------------------------------------------- preview: pieces on a grey stand-in body
def build_body_proxy():
    bm = bmesh.new()
    for side in ("l", "r"):
        for a, b, ra, rb in (("upperarm_", "lowerarm_", 5.2, 4.6), ("lowerarm_", "hand_", 4.5, 3.4),
                             ("thigh_", "calf_", 9.0, 6.6), ("calf_", "foot_", 6.4, 4.6)):
            tube(bm, P(a + side), P(b + side), ra, rb, BODY)
        ellipsoid(bm, P("hand_" + side) + (P("hand_" + side) - P("lowerarm_" + side)).normalized() * 6.0, 4.2, 4.2, 5.5, BODY, seg=10)
        ax = foot_axes(side)
        box(bm, Vector((P("foot_" + side).x, P("foot_" + side).y, 4.0)) + ax[1] * 6.0, 4.6, 12.0, 4.0, BODY, ax)
    frustum(bm, Vector((0, 2.3, 88.0)), 15.5, 10.5, Vector((0, 2.5, 110.0)), 14.2, 10.2, BODY)
    frustum(bm, Vector((0, 2.5, 110.0)), 14.2, 10.2, Vector((0, 0.8, 147.0)), 17.0, 11.2, BODY)
    tube(bm, P("neck_01"), P("head"), 5.6, 5.4, BODY)
    ellipsoid(bm, Vector((0, 1.2, 170.0)), 9.4, 10.6, 11.6, BODY)
    return finish("PreviewBody", bm)


def render_previews():
    build_body_proxy()
    world = bpy.data.worlds.new("PreviewWorld")
    if world.node_tree is None:
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.045, 0.047, 0.055, 1.0)
        bg.inputs[1].default_value = 1.0
    scene.world = world
    ground = bpy.data.meshes.new("Ground")
    gbm = bmesh.new()
    bmesh.ops.create_grid(gbm, x_segments=1, y_segments=1, size=6.0)
    gbm.to_mesh(ground)
    gbm.free()
    ground.materials.append(MATS[BODY])
    scene.collection.objects.link(bpy.data.objects.new("Ground", ground))
    for name, loc, energy, size, color in (("Key", (2.5, -3.0, 3.2), 900.0, 2.5, (1.0, 0.93, 0.85)),
                                           ("Back", (-2.5, 3.0, 3.0), 900.0, 2.5, (0.85, 0.9, 1.0)),
                                           ("Fill", (-3.0, -2.0, 1.5), 250.0, 3.0, (0.8, 0.85, 1.0))):
        light = bpy.data.lights.new(name, type="AREA")
        light.energy, light.size, light.color = energy, size, color
        lo = bpy.data.objects.new(name, light)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 1.0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 60
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 900, 1200
    target = Vector((0.1, 0.0, 0.98))
    for name, loc in (("Front", (1.7, -3.9, 1.35)), ("Back", (-1.9, 3.8, 1.6))):   # the character faces Blender's -Y
        cam.location = loc
        cam.rotation_euler = (target - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(OUT_CHAR, f"Ren_Blockout_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("[Ren] rendered", scene.render.filepath)


export_sabres()
build_costume()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_CHAR, "Ren_Blockout.blend"))
if DO_RENDER:
    render_previews()
print("[Ren] done:", OUT_CHAR, "and", OUT_SWORD)
