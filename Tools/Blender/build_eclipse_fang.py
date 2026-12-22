"""
Vaultborn - Eclipse Fang, the hero's sword (Blender 5.3+). Original design, two forms.

  Sealed form    a long, slightly curved single-edged sword: blackened blade, polished silver edge, an engraved
                 groove, a small crescent guard whose horns rise toward the blade, a silver collar, a black
                 grip bound with a silver wire spiral, a ring pommel with a ribbon.
                 It is worn in a black scabbard with silver fittings.
  Awakened form  the same sword opened up: a broad blade of two dark plates around a glowing core, a hooked
                 "fang" on the back, a wide crescent guard with glowing tongues (langets) up the blade, a long
                 grip and a long ribbon.

The curve, the back edge near the point and the langets come from the kingdom's sabres (Persian-inspired
world, Docs/ART_DIRECTION.md); nothing is taken from an existing game's or anime's sword.

Run (no window, does not touch an open Blender):
  blender -b --factory-startup --python build_eclipse_fang.py -- <output_dir> [--render]

Writes into <output_dir> (default: Art/Weapons/EclipseFang next to the project):
  SM_EclipseFang_Sealed.fbx       sockets BladeBase, BladeTip, Ribbon
  SM_EclipseFang_Awakened.fbx     sockets BladeBase, BladeTip, Ribbon
  SM_EclipseFang_Scabbard.fbx     same pivot as the sealed sword (same transform = sheathed); sockets RingA, RingB
  SM_EclipseFang_RibbonShort.fbx, SM_EclipseFang_RibbonLong.fbx    pivot at the knot (hangs from the Ribbon socket)
  T_EclipseFang_Glyphs.png        engraving mask, along the blade (U) by across the blade (V)
  T_EclipseFang_Detail.png        R brushed streaks, G fine grain, B ornament for the silver fittings
  EclipseFang.blend, EclipseFang_Preview.png (with --render)

Conventions (Docs/TECHNICAL_ARCHITECTURE.md): 1 Blender unit = 1 m, exported so Unreal imports in cm at scale 1.
The blade points up (+Z), the cutting edge faces +X, the flats face +Y and -Y. The pivot is the middle of the
right hand's grip, so both forms sit in the hand the same way. All sizes below are in centimetres.
"""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

# ---------------------------------------------------------------- arguments
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DO_RENDER = "--render" in argv
_paths = [a for a in argv if not a.startswith("--")]
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.abspath(_paths[0]) if _paths else os.path.normpath(os.path.join(HERE, "..", "..", "Art", "Weapons", "EclipseFang"))
os.makedirs(OUT_DIR, exist_ok=True)

CM = 0.01
MAT_NAMES = ["EF_Blade", "EF_Edge", "EF_Silver", "EF_DarkMetal", "EF_Grip", "EF_Lacquer", "EF_Ribbon", "EF_Energy"]
BLADE, EDGE, SILVER, DARK, GRIP, LACQUER, RIBBON, ENERGY = range(8)

# Where the engraving sits in T_EclipseFang_Glyphs: U along the blade, V across it.
GLYPH_U = (0.05, 0.62)
GLYPH_V = (0.10, 0.30)


def lerp(a, b, t):
    return a + (b - a) * t


def clamp01(t):
    return max(0.0, min(1.0, t))


def smooth(t):
    t = clamp01(t)
    return t * t * (3.0 - 2.0 * t)


def ramp(t, t0, t1):
    """0 before t0, 1 after t1, smooth in between."""
    return smooth((t - t0) / (t1 - t0)) if t1 > t0 else float(t >= t1)


# ---------------------------------------------------------------- mesh building
class Part:
    """One mesh under construction. Points are given in centimetres."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def _face(self, corners, mat):
        """corners: [(vert, (u, v)), ...]"""
        verts = [c[0] for c in corners]
        if len(set(verts)) < 3:
            return None
        try:
            face = self.bm.faces.new(verts)
        except ValueError:      # the same face twice
            return None
        face.material_index = mat
        face.smooth = True
        for loop, (_, uv) in zip(face.loops, corners):
            loop[self.uv].uv = uv
        return face

    def loft(self, rings, mat, row_u=None, ring_v=None, cap_start=True, cap_end=True, wrap_rows=False):
        """Skins a row of closed rings (each a list of (x, y, z)) with quads.

        mat: one material index, or a function (row, segment) -> index.
        row_u / ring_v: texture coordinates per row and per ring point (ring_v has one extra entry to close the ring).
        wrap_rows joins the last ring back to the first (a torus)."""
        n = len(rings[0])
        rows = len(rings)
        row_u = row_u or [i / max(rows - 1, 1) for i in range(rows)]
        ring_v = ring_v or [j / n for j in range(n + 1)]
        verts = [[self.bm.verts.new(Vector(p) * CM) for p in ring] for ring in rings]
        new_faces = []
        pairs = list(zip(range(rows - 1), range(1, rows)))
        if wrap_rows:
            pairs.append((rows - 1, 0))
        for i0, i1 in pairs:
            u0 = row_u[i0]
            u1 = row_u[i1] if i1 > i0 else row_u[i0] + (row_u[1] - row_u[0])
            for j in range(n):
                k = (j + 1) % n
                m = mat(i0, j) if callable(mat) else mat
                face = self._face([(verts[i0][j], (u0, ring_v[j])), (verts[i0][k], (u0, ring_v[j + 1])),
                                   (verts[i1][k], (u1, ring_v[j + 1])), (verts[i1][j], (u1, ring_v[j]))], m)
                if face:
                    new_faces.append(face)
        if not wrap_rows:
            for row, on in ((0, cap_start), (rows - 1, cap_end)):
                if on:
                    m = mat(min(row, rows - 2), 0) if callable(mat) else mat
                    face = self._face([(v, (row_u[row], ring_v[j])) for j, v in enumerate(verts[row])], m)
                    if face:
                        new_faces.append(face)
        bmesh.ops.recalc_face_normals(self.bm, faces=new_faces)
        return new_faces

    def tube(self, points, radius, mat, sides=8, closed=False):
        """A round tube along a path. radius: a number or a function of 0..1 along the path."""
        rings = []
        count = len(points)
        up = Vector((0.0, 1.0, 0.0))
        for i, p in enumerate(points):
            a = Vector(points[(i - 1) % count] if (closed or i > 0) else points[i])
            b = Vector(points[(i + 1) % count] if (closed or i < count - 1) else points[i])
            tangent = (b - a).normalized()
            side = tangent.cross(up)
            if side.length < 1e-4:
                side = tangent.cross(Vector((1.0, 0.0, 0.0)))
            side.normalize()
            other = side.cross(tangent).normalized()
            r = radius(i / max(count - 1, 1)) if callable(radius) else radius
            rings.append([tuple(Vector(p) + side * (math.cos(a2) * r) + other * (math.sin(a2) * r))
                          for a2 in (2.0 * math.pi * s / sides for s in range(sides))])
        return self.loft(rings, mat, wrap_rows=closed)

    def finish(self, name, materials):
        bm = self.bm
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=bm.edges)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
        bm.normal_update()
        for edge in bm.edges:       # smooth shading, with a crease wherever two faces meet at a real angle
            edge.smooth = len(edge.link_faces) == 2 and edge.calc_face_angle(0.0) < math.radians(33.0)
        used = sorted({f.material_index for f in bm.faces})
        remap = {old: new for new, old in enumerate(used)}
        for face in bm.faces:
            face.material_index = remap[face.material_index]
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        for index in used:
            mesh.materials.append(materials[index])
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj


def ellipse(cx, cy, z, rx, ry, n=20, phase=0.0):
    return [(cx + rx * math.cos(phase + 2.0 * math.pi * j / n), cy + ry * math.sin(phase + 2.0 * math.pi * j / n), z)
            for j in range(n)]


# ---------------------------------------------------------------- the blades
def blade_rows(detail_tip=0.86, rows=44, tip_rows=22):
    body = [detail_tip * i / rows for i in range(rows + 1)]
    return body + [detail_tip + (1.0 - detail_tip) * i / tip_rows for i in range(1, tip_rows + 1)]


class Sealed:
    """Dimensions of the sealed form (cm, from the pivot)."""
    GRIP = (-17.5, 7.0)
    GUARD_Z = 7.0
    BLADE_Z0 = 7.7
    LENGTH = 82.0
    WIDTH = (3.7, 3.0)          # at the base, where the point begins
    CURVE = 2.5                 # how far the point sits behind the base (toward the spine)
    THICK = 0.36                # half thickness at the ridge
    TIP_START = 0.90
    BACK_EDGE = 0.70            # the last part of the spine is sharpened

    @classmethod
    def centre(cls, t):
        return -cls.CURVE * t * t

    @classmethod
    def z(cls, t):
        return cls.BLADE_Z0 + cls.LENGTH * t

    @classmethod
    def spine_edge(cls, t, step=True):
        """x of the spine and of the cutting edge at t along the blade. step: the small shoulder where the back edge begins."""
        width = lerp(cls.WIDTH[0], cls.WIDTH[1], clamp01(t / cls.TIP_START))
        spine = cls.centre(t) - width / 2.0 - (0.30 * ramp(t, cls.BACK_EDGE - 0.03, cls.BACK_EDGE + 0.03) if step else 0.15)
        edge = cls.centre(t) + width / 2.0
        if t > cls.TIP_START:      # the edge sweeps round to meet the spine at the point
            k = (t - cls.TIP_START) / (1.0 - cls.TIP_START)
            edge = spine + max((edge - spine) * math.cos(k * math.pi / 2.0) ** 0.85, 0.05)
        return spine, edge


def build_sealed_blade(part):
    S = Sealed
    #          across (0 spine .. 1 edge), half thickness
    columns = [(0.045, 0.33), (0.10, 0.345), (0.135, 0.235), (0.265, 0.235), (0.30, 0.355), (0.38, 0.36), (0.74, 0.17)]
    groove = (2, 3)             # columns that form the floor of the engraved groove
    rows = blade_rows(S.TIP_START - 0.04)
    rings, across = [], None
    for t in rows:
        spine, edge = S.spine_edge(t)
        width = edge - spine
        thin = (1.0 - 0.38 * t) * (1.0 - 0.75 * ramp(t, S.TIP_START, 1.0))
        back_edge = ramp(t, S.BACK_EDGE, S.BACK_EDGE + 0.05)
        groove_depth = ramp(t, 0.03, 0.06) * (1.0 - ramp(t, 0.60, 0.64))
        front = []
        for index, (u, half) in enumerate(columns):
            if index in groove:
                half = lerp(columns[1][1], half, groove_depth)
            if index <= 1:      # the spine thins into a second, short edge near the point
                half = lerp(half, 0.05 if index == 0 else 0.20, back_edge)
            front.append((spine + u * width, half * thin))
        z = S.z(t)
        ring = [(spine, 0.0, z)] + [(x, h, z) for x, h in front] + [(edge, 0.0, z)] + [(x, -h, z) for x, h in reversed(front)]
        rings.append(ring)
    us = [0.0] + [c[0] for c in columns] + [1.0]
    ring_v = us + list(reversed(us[:-1]))       # the back face mirrors the front
    segments = len(ring_v) - 1

    def material(row, seg):
        front_seg = seg if seg < segments / 2 else segments - 1 - seg
        t = rows[row]
        if front_seg == len(columns):                       # the bevel down to the cutting edge
            return EDGE
        if front_seg <= 1 and t >= S.BACK_EDGE + 0.02:      # the sharpened back
            return EDGE
        return BLADE

    part.loft(rings, material, row_u=rows, ring_v=ring_v)


class Awakened:
    GRIP = (-26.0, 8.0)
    GUARD_Z = 8.0
    BLADE_Z0 = 8.9
    LENGTH = 112.0
    CURVE = 4.2
    GAP = 0.45                  # half width of the slot between the two plates
    SPLIT_END = 0.60            # the slot closes here
    FANG = (0.62, 0.71)         # the spine plate ends in a hook between these
    FANG_REACH = 5.6
    PLATE = 0.56                # half thickness of the plates

    @classmethod
    def centre(cls, t):
        return -cls.CURVE * t * t

    @classmethod
    def z(cls, t):
        return cls.BLADE_Z0 + cls.LENGTH * t

    @classmethod
    def edge(cls, t):
        """Distance of the cutting edge from the centre line."""
        choil = lerp(3.0, 4.4, ramp(t, 0.035, 0.075))            # a short unsharpened step above the guard
        belly = 0.95 * math.sin(math.pi * clamp01((t - 0.07) / 0.80))
        sweep = math.cos(clamp01((t - 0.72) / 0.28) * math.pi / 2.0) ** 0.8 if t > 0.72 else 1.0
        return (choil + belly) * sweep

    @classmethod
    def back(cls, t):
        """Distance of the back of the main (edge) plate from the centre line: negative = on the spine side."""
        if t <= cls.SPLIT_END:
            return cls.GAP
        if t <= cls.FANG[1]:
            return lerp(cls.GAP, -1.9, smooth((t - cls.SPLIT_END) / (cls.FANG[1] - cls.SPLIT_END)))
        return -1.9 * (1.0 - (t - cls.FANG[1]) / (1.0 - cls.FANG[1])) ** 0.6


def build_awakened_blade(part):
    A = Awakened
    rows = blade_rows(0.74, rows=52, tip_rows=24)

    # --- the main plate: from the slot (later: the back) to the cutting edge
    columns = [(0.0, 0.40), (0.10, A.PLATE), (0.17, A.PLATE), (0.24, A.PLATE), (0.72, 0.24)]
    rings = []
    for t in rows:
        centre, z = A.centre(t), A.z(t)
        x0, x1 = centre + A.back(t), centre + A.edge(t)
        x1 = max(x1, x0 + 0.06)
        thin = (1.0 - 0.30 * t) * (1.0 - 0.7 * ramp(t, 0.86, 1.0))
        sharp_back = ramp(t, A.FANG[1] - 0.02, A.FANG[1] + 0.04)      # above the fang the back is a second edge
        vein = ramp(t, 0.66, 0.70) * (1.0 - ramp(t, 0.90, 0.94))       # a glowing line up the narrow part
        front = []
        for index, (u, half) in enumerate(columns):
            if index == 0:
                half = lerp(half, 0.05, sharp_back)
            if index in (2, 3):
                half -= 0.07 * vein
            front.append((lerp(x0, x1, u), half * thin))
        ring = [(x, h, z) for x, h in front] + [(x1, 0.0, z)] + [(x, -h, z) for x, h in reversed(front)]
        rings.append(ring)
    # V: this plate uses the lower part of the texture, away from the glyph band.
    vs = [lerp(0.42, 0.98, u) for u, _ in columns] + [0.98]
    ring_v = vs + list(reversed(vs[:-1])) + [vs[0]]
    count = len(rings[0])

    def main_material(row, seg):
        t = rows[row]
        front_seg = seg if seg < len(columns) else count - 2 - seg
        if seg == count - 1:                                   # the wall facing the slot / the back
            return EDGE if t >= A.FANG[1] + 0.02 else BLADE
        if front_seg == len(columns) - 1:                      # the bevel to the cutting edge
            return EDGE
        if front_seg == 0 and t >= A.FANG[1] + 0.02:
            return EDGE
        if front_seg == 2 and 0.68 <= t <= 0.92:
            return ENERGY
        return BLADE

    part.loft(rings, main_material, row_u=rows, ring_v=ring_v)

    # --- the spine plate: from the back of the blade to the slot, ending in the fang
    spine_rows = [A.FANG[1] * i / 44 for i in range(45)]
    columns = [(0.0, 0.40), (0.12, A.PLATE), (0.88, A.PLATE), (1.0, 0.40)]
    rings = []
    for t in spine_rows:
        centre, z = A.centre(t), A.z(t)
        outer = centre - lerp(4.2, 4.8, clamp01(t / A.FANG[0]))
        inner = centre - A.GAP
        if t > A.FANG[0]:           # the hook: the inner side sweeps out to the point
            k = (t - A.FANG[0]) / (A.FANG[1] - A.FANG[0])
            outer = centre - lerp(4.8, A.FANG_REACH, k)
            inner = lerp(inner, outer + 0.05, k ** 2.0)
        thin = 1.0 - 0.72 * ramp(t, A.FANG[0], A.FANG[1])
        front = [(lerp(outer, inner, u), half * thin) for u, half in columns]
        rings.append([(x, h, z) for x, h in front] + [(x, -h, z) for x, h in reversed(front)])
    # The flat of this plate carries the engraving.
    vs = [0.04, GLYPH_V[0], GLYPH_V[1], 0.36]
    ring_v = vs + list(reversed(vs)) + [vs[0]]
    row_u = [lerp(0.03, GLYPH_U[1] + 0.03, t / A.FANG[1]) for t in spine_rows]

    def spine_material(row, seg):
        return EDGE if (seg == 7 and spine_rows[row] > A.FANG[0] - 0.02) else BLADE     # the hook's outer edge is sharp

    part.loft(rings, spine_material, row_u=row_u, ring_v=ring_v)

    # --- the core: a glowing blade seen through the slot
    core_rows = [0.655 * i / 30 for i in range(31)]
    rings = []
    for t in core_rows:
        centre, z = A.centre(t), A.z(t)
        half_w = (A.GAP + 0.22) * (1.0 - ramp(t, 0.60, 0.655)) + 0.02
        half_t = 0.20 * (1.0 - 0.5 * ramp(t, 0.55, 0.655))
        rings.append([(centre - half_w, 0.0, z), (centre, half_t, z), (centre + half_w, 0.0, z), (centre, -half_t, z)])
    part.loft(rings, ENERGY)


# ---------------------------------------------------------------- hilt parts
def build_guard(part, guard_z, spans, rises, radius, langet, blade_half, blade_thick, glow=False):
    """A crescent guard, horns rising toward the blade; spans/rises/blade_half are (spine side, edge side)."""
    points = []
    steps = 28
    for i in range(steps + 1):
        s = -1.0 + 2.0 * i / steps
        side = 0 if s < 0 else 1
        points.append((s * spans[side], 0.0, guard_z + radius[1] * 0.4 + rises[side] * abs(s) ** 1.9))

    def profile(k):     # thick in the middle, drawn out to a point at both horns
        s = abs(2.0 * k - 1.0)
        return max((1.0 - s ** 2.4) ** 0.75, 0.07)

    rings = []
    for i, p in enumerate(points):
        k = i / steps
        a = Vector(points[max(i - 1, 0)])
        b = Vector(points[min(i + 1, steps)])
        tangent = (b - a).normalized()
        normal = Vector((-tangent.z, 0.0, tangent.x))          # in the plane of the blade, across the horn
        f = profile(k)
        rings.append([tuple(Vector(p) + normal * (math.cos(a2) * radius[1] * f) + Vector((0.0, math.sin(a2) * radius[0] * f, 0.0)))
                      for a2 in (2.0 * math.pi * j / 14 for j in range(14))])
    part.loft(rings, DARK)

    # Langets: pointed tongues that run up both flats of the blade from the guard.
    if not langet:
        return
    up, down, half_w = langet
    for sign in (1.0, -1.0):
        rings = []
        stations = [(-down, 0.10), (-down * 0.55, 0.62), (0.0, 1.0), (up * 0.30, 0.86), (up * 0.72, 0.42), (up, 0.06)]
        centre_x = (blade_half[1] - blade_half[0]) / 2.0 * 0.35
        for dz, w in stations:
            inner = blade_thick * 0.55
            outer = blade_thick + 0.26 * (0.55 + 0.45 * w)
            x0, x1 = centre_x - half_w * w, centre_x + half_w * w
            z = guard_z + radius[1] * 0.4 + dz
            rings.append([(x0, sign * inner, z), (lerp(x0, x1, 0.25), sign * outer, z),
                          (lerp(x0, x1, 0.75), sign * outer, z), (x1, sign * inner, z)])
        part.loft(rings, ENERGY if glow else SILVER)


def build_grip(part, z0, z1, radii, wire_turns):
    """An oval grip in black leather, bound with a silver wire spiral, between two silver collars."""
    rx, ry = radii
    rows = 28

    def swell(k):       # a little fuller in the middle of the palm, slimmer toward the pommel
        return 0.93 + 0.11 * math.sin(math.pi * k) + 0.035 * k

    rings = [ellipse(0.0, 0.0, lerp(z0, z1, i / rows), rx * swell(i / rows), ry * swell(i / rows), 20) for i in range(rows + 1)]
    part.loft(rings, GRIP, cap_start=False, cap_end=False)
    for a, b in ((z0, z0 + 1.15), (z1 - 1.15, z1)):             # collars
        k = (a - z0) / (z1 - z0)
        scale = swell(k) * 1.07
        ridge = [(a, 1.0), (lerp(a, b, 0.2), 1.05), (lerp(a, b, 0.8), 1.05), (b, 1.0)]
        part.loft([ellipse(0.0, 0.0, z, rx * scale * f, ry * scale * f, 20) for z, f in ridge], SILVER)
    path = []
    steps = int(wire_turns * 22)
    w0, w1 = z0 + 1.25, z1 - 1.25
    for i in range(steps + 1):
        k = i / steps
        angle = 2.0 * math.pi * wire_turns * k
        s = swell((lerp(w0, w1, k) - z0) / (z1 - z0))
        path.append(((rx * s + 0.035) * math.cos(angle), (ry * s + 0.035) * math.sin(angle), lerp(w0, w1, k)))
    part.tube(path, 0.085, SILVER, sides=6)


def build_pommel(part, z_top, radii, length, ring_radius):
    """A dark cap that swells and closes, a silver band, and the ring the ribbon is tied to. Returns the ring's lowest point."""
    rx, ry = radii
    profile = [(0.0, 1.07), (0.10, 1.16), (0.28, 1.24), (0.55, 1.20), (0.80, 0.98), (0.94, 0.62), (1.0, 0.30)]
    part.loft([ellipse(0.0, 0.0, z_top - length * k, rx * f, ry * f, 20) for k, f in profile], DARK)
    band_z = z_top - length * 0.28
    part.loft([ellipse(0.0, 0.0, band_z + dz, rx * 1.27 * f, ry * 1.27 * f, 20)
               for dz, f in ((0.22, 0.985), (0.12, 1.0), (-0.12, 1.0), (-0.22, 0.985))], SILVER)
    centre_z = z_top - length - ring_radius * 0.72
    circle = [(ring_radius * math.cos(a), 0.0, centre_z + ring_radius * math.sin(a))
              for a in (2.0 * math.pi * i / 22 for i in range(22))]
    part.tube(circle, 0.16, SILVER, sides=8, closed=True)
    return centre_z - ring_radius


def build_collar(part, z0, z1, half, thick, mat=SILVER, slant_by=0.45):
    """The sleeve where the blade leaves the guard. half = (toward the spine, toward the edge).
    slant_by cuts it on a slant: tall at the spine, lower at the edge."""
    x0, x1 = -half[0], half[1]
    rings = []
    for k, f in ((0.0, 1.0), (0.82, 1.0), (1.0, 0.82)):
        t = thick * f
        row = []
        for x, y in ((x0, 0.0), (x0 + 0.12, t), (lerp(x0, x1, 0.4), t * 1.04), (x1 - 0.5, t * 0.6), (x1, 0.0),
                     (x1 - 0.5, -t * 0.6), (lerp(x0, x1, 0.4), -t * 1.04), (x0 + 0.12, -t)):
            slant = 1.0 - slant_by * (x - x0) / (x1 - x0)
            row.append((x, y, lerp(z0, z1, k * slant)))
        rings.append(row)
    part.loft(rings, mat)


def ribbon_path(length, sway, seed):
    """A strip of cloth hanging from the origin with a soft S-curve."""
    points, widths = [], []
    steps = max(int(length / 1.6), 8)
    for i in range(steps + 1):
        k = i / steps
        x = sway * math.sin(k * math.pi * 1.35 + seed) * k
        y = sway * 0.55 * math.sin(k * math.pi * 2.1 + seed * 1.7) * k
        points.append((x, y, -length * k * (0.93 + 0.07 * math.cos(k * 3.0))))
        widths.append(1.0 - 0.45 * k ** 2.5)
    return points, widths


def build_ribbon(part, length, width, sway, seed=0.6):
    points, widths = ribbon_path(length, sway, seed)
    rings = []
    count = len(points)
    for i, (p, w) in enumerate(zip(points, widths)):
        twist = 0.9 * math.sin(i / count * math.pi * 1.6 + seed)
        across = Vector((math.cos(twist), math.sin(twist), 0.0)) * (width * w / 2.0)
        normal = Vector((-math.sin(twist), math.cos(twist), 0.0)) * 0.03
        c = Vector(p)
        rings.append([tuple(c - across + normal), tuple(c + across + normal), tuple(c + across - normal), tuple(c - across - normal)])
    part.loft(rings, RIBBON, ring_v=[0.0, 1.0, 1.0, 0.0, 0.0])
    part.loft([ellipse(0.0, 0.0, z, r, r, 10) for z, r in ((0.35, 0.18), (0.2, 0.42), (-0.25, 0.46), (-0.5, 0.2))], RIBBON)   # the knot


# ---------------------------------------------------------------- the scabbard
def build_scabbard(part):
    """Black lacquer over the sealed blade, with a silver mouth, two hanging bands with rings and a pointed tip cap.
    Returns the two ring positions."""
    S = Sealed
    mouth_t = 0.012
    end_t = 1.035

    def section(t, grow=0.0, n=22):
        tt = min(t, 1.0)
        spine, edge = S.spine_edge(min(tt, S.TIP_START), step=False)
        centre = (spine + edge) / 2.0 + (S.centre(tt) - S.centre(min(tt, S.TIP_START)))
        rx = (edge - spine) / 2.0 + 0.5
        taper = 1.0 - 0.80 * ramp(t, 0.93, end_t) ** 1.6
        lift = -0.9 * ramp(t, 0.95, end_t)          # the tip cap turns up a little, toward the spine
        return ellipse(centre + lift, 0.0, S.z(t), (rx + grow) * taper, (1.02 + grow) * taper, n)

    rows = [lerp(mouth_t, 0.925, i / 46) for i in range(47)]
    part.loft([section(t) for t in rows], LACQUER, cap_start=False, cap_end=False,
              row_u=[t * 6.0 for t in rows])
    # The mouth: a silver band, hollow inside.
    lip = [(mouth_t - 0.004, 0.10), (mouth_t, 0.17), (0.045, 0.17), (0.05, 0.06)]
    part.loft([section(t, g) for t, g in lip], SILVER, row_u=[t * 14.0 for t, _ in lip], cap_start=False, cap_end=False)
    hollow = [(mouth_t - 0.004, 0.10), (mouth_t - 0.004, -0.16), (mouth_t + 0.02, -0.22)]
    part.loft([section(t, g) for t, g in hollow], DARK, cap_start=False)
    # Two hanging bands with rings on the spine side (the sword hangs edge-down from the belt).
    rings_at = []
    for band_t in (0.115, 0.30):
        band = [(band_t - 0.016, 0.04), (band_t - 0.013, 0.13), (band_t + 0.013, 0.13), (band_t + 0.016, 0.04)]
        part.loft([section(t, g) for t, g in band], SILVER, row_u=[t * 14.0 for t, _ in band], cap_start=False, cap_end=False)
        spine, _ = S.spine_edge(band_t, step=False)
        lug_x = spine - 0.5 - 0.13
        z = S.z(band_t)
        part.loft([ellipse(lug_x - dx, 0.0, z, 0.01, r, 10, phase=0.0) for dx, r in ((0.0, 0.42), (0.25, 0.36), (0.5, 0.2))], SILVER)
        centre = Vector((lug_x - 0.95, 0.0, z))
        circle = [tuple(centre + Vector((0.62 * math.cos(a), 0.0, 0.62 * math.sin(a)))) for a in (2.0 * math.pi * i / 20 for i in range(20))]
        part.tube(circle, 0.13, SILVER, sides=8, closed=True)
        rings_at.append(tuple(centre + Vector((-0.62, 0.0, 0.0))))
    # The tip cap.
    cap = [lerp(0.905, end_t, i / 16) for i in range(17)]
    part.loft([section(t, 0.11 * (1.0 - ramp(t, 0.98, end_t))) for t in cap], SILVER,
              row_u=[t * 14.0 for t in cap], cap_start=False)
    return rings_at


# ---------------------------------------------------------------- textures
def write_png(name, pixels):
    """pixels: float array (height, width, 3). Row 0 is V = 0, the bottom row of the picture."""
    height, width, _ = pixels.shape
    image = bpy.data.images.new(name, width=width, height=height, alpha=False)
    rgba = np.ones((height, width, 4), dtype=np.float32)
    rgba[..., :3] = pixels                  # Blender stores the bottom row first, like the UVs
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(rgba.ravel())
    image.filepath_raw = os.path.join(OUT_DIR, name + ".png")
    image.file_format = "PNG"
    image.save()
    return image


def stroke_mask(width, height, strokes, thickness):
    """Soft-edged lines. strokes: [(x0, y0, x1, y1)] in pixels."""
    mask = np.zeros((height, width), dtype=np.float32)
    for x0, y0, x1, y1 in strokes:
        pad = int(thickness * 2 + 3)
        xa, xb = int(max(min(x0, x1) - pad, 0)), int(min(max(x0, x1) + pad, width))
        ya, yb = int(max(min(y0, y1) - pad, 0)), int(min(max(y0, y1) + pad, height))
        if xb <= xa or yb <= ya:
            continue
        ys, xs = np.mgrid[ya:yb, xa:xb].astype(np.float32)
        dx, dy = x1 - x0, y1 - y0
        length2 = max(dx * dx + dy * dy, 1e-6)
        k = np.clip(((xs - x0) * dx + (ys - y0) * dy) / length2, 0.0, 1.0)
        dist = np.hypot(xs - (x0 + k * dx), ys - (y0 + k * dy))
        mask[ya:yb, xa:xb] = np.maximum(mask[ya:yb, xa:xb], np.clip(thickness / 2.0 + 0.75 - dist, 0.0, 1.0))
    return mask


def arc(cx, cy, r, a0, a1, steps=14):
    pts = [(cx + r * math.cos(lerp(a0, a1, i / steps)), cy + r * math.sin(lerp(a0, a1, i / steps))) for i in range(steps + 1)]
    return [(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]) for i in range(steps)]


def glyph(index, cx, cy, size):
    """One sign of the sword's own script: a moon in some phase, crossed or flanked by short cuts. All of it is ours."""
    rng = np.random.default_rng(1000 + index * 7919)
    strokes = []
    turn = rng.uniform(0.0, 2.0 * math.pi)
    opening = rng.uniform(0.5, 1.5)
    r = size * 0.36
    strokes += arc(cx, cy, r, turn + opening, turn + 2.0 * math.pi - opening)
    kind = index % 5
    if kind == 0:       # a cut through the moon
        strokes.append((cx - size * 0.1, cy - size * 0.46, cx + size * 0.1, cy + size * 0.46))
    elif kind == 1:     # a smaller moon inside, turned the other way
        strokes += arc(cx + r * 0.2 * math.cos(turn), cy + r * 0.2 * math.sin(turn), r * 0.5, turn + math.pi + 0.8, turn + 3.0 * math.pi - 0.8)
    elif kind == 2:     # two fangs below
        for dx in (-0.2, 0.2):
            strokes.append((cx + size * dx, cy + size * 0.12, cx + size * dx * 0.4, cy + size * 0.48))
    elif kind == 3:     # a bar above and a dot
        strokes.append((cx - size * 0.3, cy - size * 0.47, cx + size * 0.3, cy - size * 0.47))
        strokes.append((cx, cy, cx + 0.5, cy + 0.5))
    else:               # a hook leaving the moon
        strokes += arc(cx + r, cy + r * 0.2, r * 0.7, math.pi * 0.9, math.pi * 1.9, steps=8)
    return strokes


def make_textures():
    # --- the engraving, along the blade
    width, height = 2048, 256
    y0, y1 = GLYPH_V[0] * height, GLYPH_V[1] * height
    x0, x1 = GLYPH_U[0] * width, GLYPH_U[1] * width
    band = y1 - y0
    strokes = []
    size = band * 0.74
    x, index = x0 + size, 0
    while x < x1 - size:
        strokes += glyph(index, x, (y0 + y1) / 2.0, size)
        x += size * (1.0 if index % 4 != 3 else 1.65)       # a wider gap after every fourth sign
        index += 1
    # A fine rule above and below, and a tapering line that runs on toward the point.
    for y in (y0 + band * 0.07, y1 - band * 0.07):
        strokes.append((x0, y, x1, y))
    strokes.append((x1 + 6, (y0 + y1) / 2.0, x1 + width * 0.16, (y0 + y1) / 2.0))
    mask = stroke_mask(width, height, strokes, 2.6)
    glyphs = write_png("T_EclipseFang_Glyphs", np.repeat(mask[..., None], 3, axis=2))

    # --- tiling detail: R brushed streaks, G fine grain, B ornament
    n = 512
    rng = np.random.default_rng(20261222)

    def tiling_blur(values, radius, axis):
        out = np.zeros_like(values)
        for shift in range(-radius, radius + 1):
            out += np.roll(values, shift, axis=axis) * (1.0 - abs(shift) / (radius + 1.0))
        return out / (radius + 1.0)

    def normalise(values):
        return (values - values.min()) / max(values.max() - values.min(), 1e-6)

    streaks = normalise(tiling_blur(tiling_blur(rng.random((n, n), dtype=np.float32), 48, 1), 1, 0))
    grain = rng.random((n, n), dtype=np.float32)
    grain = normalise(tiling_blur(tiling_blur(grain, 2, 0), 2, 1) * 0.7 + tiling_blur(tiling_blur(rng.random((n, n), dtype=np.float32), 9, 0), 9, 1) * 0.3)
    # Ornament: interlaced arcs on a diamond grid, our own repeat (four tiles across the texture).
    cell = n / 4.0
    strokes = []
    for gy in range(-1, 5):
        for gx in range(-1, 5):
            cx, cy = (gx + 0.5) * cell, (gy + 0.5) * cell
            strokes += arc(cx, cy, cell * 0.33, 0.25 * math.pi, 0.75 * math.pi, 8)
            strokes += arc(cx, cy, cell * 0.33, 1.25 * math.pi, 1.75 * math.pi, 8)
            strokes += arc(cx + cell / 2.0, cy + cell / 2.0, cell * 0.33, -0.25 * math.pi, 0.25 * math.pi, 8)
            strokes += arc(cx + cell / 2.0, cy + cell / 2.0, cell * 0.33, 0.75 * math.pi, 1.25 * math.pi, 8)
            d = cell * 0.13
            strokes += [(cx - d, cy, cx, cy - d), (cx, cy - d, cx + d, cy), (cx + d, cy, cx, cy + d), (cx, cy + d, cx - d, cy)]
    ornament = stroke_mask(n, n, strokes, 3.0)
    write_png("T_EclipseFang_Detail", np.stack([streaks, grain, ornament], axis=2))
    return glyphs


# ---------------------------------------------------------------- materials (for the preview; Unreal has its own)
def make_material(name, color, metallic=0.0, rough=0.5, emission=None, strength=0.0):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        out = next((n for n in nodes if n.type == "OUTPUT_MATERIAL"), None) or nodes.new("ShaderNodeOutputMaterial")
        mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def put(names, value):
        for n in names:
            if n in bsdf.inputs:
                bsdf.inputs[n].default_value = value
                return

    put(["Base Color"], (*color, 1.0))
    put(["Metallic"], metallic)
    put(["Roughness"], rough)
    if emission:
        put(["Emission Color", "Emission"], (*emission, 1.0))
        put(["Emission Strength"], strength)
    mat.diffuse_color = (*color, 1.0)
    return mat


# ---------------------------------------------------------------- export
def export_fbx(obj, sockets, filename):
    """sockets: {name: (x, y, z) in cm}. They become Unreal sockets (the SOCKET_ prefix)."""
    empties = []
    for name, location in sockets.items():
        empty = bpy.data.objects.new("SOCKET_" + name, None)
        empty.empty_display_type = "ARROWS"
        empty.empty_display_size = 0.03
        empty.location = Vector(location) * CM
        bpy.context.scene.collection.objects.link(empty)
        empty.parent = obj
        empties.append(empty)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    for empty in empties:
        empty.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT_DIR, filename), use_selection=True, object_types={"MESH", "EMPTY"},
        apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", use_mesh_modifiers=True, add_leaf_bones=False, bake_anim=False)
    for empty in empties:
        bpy.data.objects.remove(empty)


def describe(obj):
    d = obj.dimensions
    print(f"[EclipseFang] {obj.name}: {d.x * 100:.1f} x {d.y * 100:.1f} x {d.z * 100:.1f} cm, "
          f"{len(obj.data.vertices)} verts, {len(obj.data.polygons)} triangles, "
          f"materials {[m.name for m in obj.data.materials]}")


# ---------------------------------------------------------------- build
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0

materials = [
    make_material("EF_Blade", (0.022, 0.024, 0.030), metallic=1.0, rough=0.34),          # blackened steel
    make_material("EF_Edge", (0.78, 0.80, 0.84), metallic=1.0, rough=0.16),              # polished edge
    make_material("EF_Silver", (0.62, 0.65, 0.70), metallic=1.0, rough=0.30),            # fittings
    make_material("EF_DarkMetal", (0.045, 0.047, 0.055), metallic=1.0, rough=0.42),      # guard, pommel
    make_material("EF_Grip", (0.012, 0.012, 0.014), rough=0.62),                         # black leather
    make_material("EF_Lacquer", (0.006, 0.006, 0.008), rough=0.14),                      # scabbard
    make_material("EF_Ribbon", (0.012, 0.035, 0.16), rough=0.75),                        # midnight-blue cloth
    make_material("EF_Energy", (0.30, 0.55, 1.0), emission=(0.45, 0.72, 1.0), strength=9.0),
]
glyph_image = make_textures()

# --- sealed form
S = Sealed
part = Part()
build_sealed_blade(part)
base_spine, base_edge = S.spine_edge(0.0)
build_collar(part, S.GUARD_Z + 0.25, S.BLADE_Z0 + 2.2, (-base_spine + 0.08, base_edge + 0.06), S.THICK + 0.07, slant_by=0.18)
build_guard(part, S.GUARD_Z, spans=(3.0, 4.1), rises=(0.7, 1.7), radius=(0.95, 0.60),
            langet=None, blade_half=(-base_spine, base_edge), blade_thick=S.THICK + 0.07)
build_grip(part, S.GRIP[0], S.GRIP[1], (1.55, 1.15), wire_turns=20)
ring_bottom = build_pommel(part, S.GRIP[0], (1.55, 1.15), 3.2, 0.9)
sealed = part.finish("SM_EclipseFang_Sealed", materials)
tip_spine, _ = S.spine_edge(1.0)
sealed_sockets = {"BladeBase": (0.0, 0.0, S.BLADE_Z0 + 2.2), "BladeTip": (tip_spine, 0.0, S.z(1.0)),
                  "Ribbon": (0.0, 0.0, ring_bottom)}

# --- scabbard (same pivot as the sealed sword)
part = Part()
ring_a, ring_b = build_scabbard(part)
scabbard = part.finish("SM_EclipseFang_Scabbard", materials)

# --- awakened form
A = Awakened
part = Part()
build_awakened_blade(part)
build_collar(part, A.GUARD_Z + 0.3, A.BLADE_Z0 + 3.4, (4.35, 3.15), A.PLATE + 0.10, mat=DARK)
build_guard(part, A.GUARD_Z, spans=(5.6, 7.6), rises=(1.9, 4.6), radius=(1.30, 0.92),
            langet=(8.5, 2.2, 1.7), blade_half=(4.2, 3.0), blade_thick=A.PLATE + 0.10, glow=True)
build_grip(part, A.GRIP[0], A.GRIP[1], (1.65, 1.22), wire_turns=27)
ring_bottom_a = build_pommel(part, A.GRIP[0], (1.65, 1.22), 3.8, 1.05)
awakened = part.finish("SM_EclipseFang_Awakened", materials)
awakened_sockets = {"BladeBase": (0.0, 0.0, A.BLADE_Z0 + 3.0), "BladeTip": (A.centre(1.0), 0.0, A.z(1.0)),
                    "Ribbon": (0.0, 0.0, ring_bottom_a)}

# --- ribbons (pivot at the knot)
part = Part()
build_ribbon(part, 24.0, 2.3, 2.4)
ribbon_short = part.finish("SM_EclipseFang_RibbonShort", materials)
part = Part()
build_ribbon(part, 78.0, 3.0, 7.5, seed=1.9)
ribbon_long = part.finish("SM_EclipseFang_RibbonLong", materials)

bpy.context.view_layer.update()
for obj in (sealed, scabbard, awakened, ribbon_short, ribbon_long):
    describe(obj)

export_fbx(sealed, sealed_sockets, "SM_EclipseFang_Sealed.fbx")
export_fbx(scabbard, {"RingA": ring_a, "RingB": ring_b}, "SM_EclipseFang_Scabbard.fbx")
export_fbx(awakened, awakened_sockets, "SM_EclipseFang_Awakened.fbx")
export_fbx(ribbon_short, {}, "SM_EclipseFang_RibbonShort.fbx")
export_fbx(ribbon_long, {}, "SM_EclipseFang_RibbonLong.fbx")

# Put the ribbons where they hang, for the .blend and the preview.
ribbon_short.parent = sealed
ribbon_short.location = Vector(sealed_sockets["Ribbon"]) * CM
ribbon_long.parent = awakened
ribbon_long.location = Vector(awakened_sockets["Ribbon"]) * CM
scabbard.location.x = 0.16
awakened.location.x = 0.42
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "EclipseFang.blend"))
print("[EclipseFang] exported to", OUT_DIR)


# ---------------------------------------------------------------- preview render (not saved in the .blend)
def add_label(text, x, z, size=0.028):
    curve = bpy.data.curves.new(text, type="FONT")
    curve.body = text
    curve.size = size
    curve.align_x = "CENTER"
    obj = bpy.data.objects.new("LBL_" + text, curve)
    obj.location = (x, -0.05, z)
    obj.rotation_euler = (math.pi / 2, 0.0, 0.0)
    obj.data.materials.append(make_material("M_Label_" + text, (0.8, 0.8, 0.8), emission=(0.8, 0.82, 0.9), strength=1.2))
    scene.collection.objects.link(obj)


def glyphs_on(material, strength):
    """Shows the engraving on a preview material, lit by `strength`."""
    tree = material.node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = glyph_image
    mix = tree.nodes.new("ShaderNodeMath")
    mix.operation = "MULTIPLY"
    mix.inputs[1].default_value = strength
    tree.links.new(tex.outputs["Color"], mix.inputs[0])
    for name in ("Emission Color", "Emission"):
        if name in bsdf.inputs:
            bsdf.inputs[name].default_value = (0.45, 0.72, 1.0, 1.0)
            break
    tree.links.new(mix.outputs["Value"], bsdf.inputs["Emission Strength"])


if DO_RENDER:
    def render(name, look_at, distance, scale, objects_visible=None, turn=0.0):
        cam_data = bpy.data.cameras.new(name)
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = scale
        cam = bpy.data.objects.new(name, cam_data)
        direction = Vector((math.sin(turn), -math.cos(turn), 0.0))
        cam.location = Vector(look_at) + direction * distance
        cam.rotation_euler = (math.pi / 2, 0.0, turn)
        scene.collection.objects.link(cam)
        scene.camera = cam
        scene.render.filepath = os.path.join(OUT_DIR, name + ".png")
        bpy.ops.render.render(write_still=True)
        print("[EclipseFang] rendered", name)

    # Layout, left to right: sealed, scabbard, sheathed (copies), awakened.
    sealed.location.x = -0.42
    scabbard.location.x = -0.26
    for obj in (sealed, scabbard):
        copy = obj.copy()
        copy.location.x = -0.08
        scene.collection.objects.link(copy)
    ribbon_copy = ribbon_short.copy()
    ribbon_copy.parent = None
    ribbon_copy.location = Vector(sealed_sockets["Ribbon"]) * CM + Vector((-0.08, 0.0, 0.0))
    scene.collection.objects.link(ribbon_copy)
    awakened.location.x = 0.24
    glyphs_on(materials[BLADE], 2.5)
    add_label("SEALED", -0.42, -0.33)
    add_label("SCABBARD", -0.26, -0.33)
    add_label("SHEATHED", -0.08, -0.33)
    add_label("AWAKENED", 0.24, -0.36)
    add_label("ECLIPSE FANG", -0.05, 1.30, size=0.045)

    for lname, energy, size, color, loc, rot in (
        ("Key", 260.0, 2.5, (1.0, 0.98, 0.95), (-1.4, -2.2, 1.9), (58, 0, -32)),
        ("Fill", 120.0, 3.0, (0.75, 0.85, 1.0), (1.8, -2.0, 0.2), (88, 0, 42)),
        ("Rim", 160.0, 1.5, (0.6, 0.75, 1.0), (1.2, 1.6, 1.4), (-62, 0, 142)),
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
        bg.inputs["Color"].default_value = (0.09, 0.10, 0.13, 1.0)
        bg.inputs["Strength"].default_value = 1.0
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1500
    scene.render.resolution_y = 1900
    render("EclipseFang_Preview", (-0.06, 0.0, 0.47), 3.0, 1.85)
    scene.render.resolution_x = 1500
    scene.render.resolution_y = 1000
    render("EclipseFang_Preview_Hilts", (-0.02, 0.0, 0.10), 3.0, 0.82, turn=0.35)
