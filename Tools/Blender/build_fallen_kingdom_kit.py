"""Vaultborn - Stage 1 "The Fallen Kingdom", chapter 1 "The Return": kit, textures and layout (Blender).

The place: the road ends at a chasm; a long stone bridge crosses it to the main gates of the dead capital of
Vareth, at midnight in the rain. Gothic masonry with a Persian accent, the kingdom's crimson banners, hooded
statues, fire baskets, a broken span, the last barricade of the defenders, and the city's roofs and its
cathedral on the skyline. (Design: Docs/STAGE_01_DESIGN.md. The forecourt of 2026-12-23 is another script,
build_stage01_kit.py; this one borrows its building blocks and leaves its files alone.)

Run (from the project folder):
    blender -b --factory-startup --python Tools/Blender/build_fallen_kingdom_kit.py -- [options]
        --render            also render plain previews of the layout (shapes only, no real surfaces)
        --skip-textures     keep the textures on disk
        --skip-export       build and check everything, write no FBX files

Writes into Art/Environment/FallenKingdom/:
    SM_FK_*.fbx                     the kit, in metres, origin at the foot of each piece
    T_FK_Banner.png                 the banner's colours: crimson cloth, the royal mark in worn bone paint
    T_FK_Rain.png                   rain streaks (red and green: two layers), T_FK_Puddles.png: where water stands
    T_FK_NightSky.exr               the photographed night sky (Poly Haven, CC0) from just under the horizon up
    fallen_kingdom_layout.json      where every piece stands, lights, sky, player start, picture viewpoints
    Preview_*.png                   with --render

Conventions are those of build_stage01_kit.py: Blender x forward (toward the gates), y left, z up; a piece's
front looks along its own -y; the layout file is written in Unreal terms (centimetres, Y right).
Sizes that matter for play: parapets 145 cm (too high to vault by accident: the hero vaults up to 130 cm),
the barricade 100 cm high and 60 cm thick (a vault), the hole in span 2 3.4 to 4.1 m (a running jump, which
carries him about 5 m), and the three parkour sequences of the chapter (the fallen barricade, the collapsing
bridge, the Guardian Wall): see section 2 and the layout file's "route".
"""

import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_stage01_kit as kit  # noqa: E402  (the folder has to be on the path first)
from build_stage01_kit import FOUR_SIDES, FRONT, Piece, Plane, bezier  # noqa: E402

PROJECT_DIR = kit.PROJECT_DIR
OUT_DIR = os.path.join(PROJECT_DIR, "Art", "Environment", "FallenKingdom")
os.makedirs(OUT_DIR, exist_ok=True)
kit.OUT_DIR = OUT_DIR                 # the borrowed export and texture helpers write here

# Material slots. The numbers index MAT_NAMES; slot 3 stays the strip-mapped band of the borrowed Piece class
# (not used here).
WALL, TRIM, ROUGH, BAND, COBBLE, SLATE, WOOD, METAL, ROOF, FIRE, BANNER, GLOW, DOOR, CLIFF, GLASS, RAIN, SKY = range(17)
MAT_NAMES = ["FK_Wall", "FK_Trim", "FK_Rough", "FK_Band", "FK_Cobble", "FK_Slate", "FK_Wood", "FK_Metal", "FK_Roof",
             "FK_Fire", "FK_Banner", "FK_Glow", "FK_Door", "FK_Cliff", "FK_Glass", "FK_Rain", "FK_Sky"]
assert BAND == kit.BAND and TRIM == kit.TRIM
kit.MAT_NAMES = MAT_NAMES

# Which scanned surface each slot gets (all Poly Haven, CC0). size_m: what one repeat of the scan should cover.
MATERIAL_GUIDE = {
    "FK_Wall": {"set": "PolyHaven/Textures/medieval_blocks_03", "size_m": 2.6, "note": "large grey ashlar: walls, gatehouse, towers"},
    "FK_Trim": {"set": "PolyHaven/Textures/plastered_wall", "size_m": 2.0, "note": "plain dressed stone, dark: mouldings, copings, statues"},
    "FK_Rough": {"set": "PolyHaven/Textures/rock_wall_08", "size_m": 3.0, "note": "dark rough coursed stone: piers, wall feet, the barricade"},
    "FK_Cobble": {"set": "PolyHaven/Textures/cobblestone_floor_08", "size_m": 2.4, "note": "wet grey cobbles: the bridge deck, the road, the streets"},
    "FK_Slate": {"set": "PolyHaven/Textures/patterned_slate_tiles", "size_m": 3.0, "note": "black slate slabs: the court before the gates"},
    "FK_Wood": {"set": "PolyHaven/Textures/weathered_planks", "size_m": 2.0, "note": "old dark timber: poles, beams, stakes"},
    "FK_Metal": {"set": "PolyHaven/Textures/rust_coarse_01", "size_m": 2.2, "note": "black iron: fire baskets, portcullis, door bands"},
    "FK_Roof": {"set": "PolyHaven/Textures/roof_slates_03", "size_m": 3.0, "note": "roof slates: spires and roofs"},
    "FK_Fire": {"set": None, "size_m": None, "note": "glowing coals in the fire baskets"},
    "FK_Banner": {"set": "PolyHaven/Textures/velour_velvet", "size_m": None,
                  "note": "the cloth's weave from the scan; its colours are T_FK_Banner.png (one banner = the whole picture); two-sided"},
    "FK_Glow": {"set": None, "size_m": None, "note": "the cathedral's windows: a restrained cold blue-white light"},
    "FK_Door": {"set": "PolyHaven/Textures/medieval_wood", "size_m": 2.0, "note": "dark studded planks: the gate's leaves, house doors"},
    "FK_Cliff": {"set": "PolyHaven/Textures/rock_face_03", "size_m": 7.0, "note": "the chasm's rock, dark"},
    "FK_Glass": {"set": None, "size_m": None, "note": "dead windows: black, glossy"},
}
for _slot in MATERIAL_GUIDE.values():
    _slot["uv_tiling"] = round(kit.UV_M / _slot["size_m"], 4) if _slot["size_m"] else 1.0

SKY_ASSET = "kloppenheim_07_puresky"   # Poly Haven: night, the moon behind broken cloud
SKY_LOW = -12.0                        # degrees under the horizon that the sky dome still covers
MOON_AZIMUTH = 24.0                    # where the moon stands: degrees to the left of straight ahead
FLAME = "SM_St1_Flame"                 # the fire shape and its moving material belong to the forecourt's kit
FLAME_ASSET = "/Game/Vaultborn/Environment/Stage01/SM_St1_Flame"


def log(text):
    print("[FallenKingdom] " + text)


# ====================================================================== 1. shapes
def gothic_half(hw, rise, n=kit.ARCH_N):
    """Right half of a pointed arch: one arc of a circle whose centre lies on the springing line, from the
    springing (hw, 0) up to the point (0, rise). (The forecourt's arch is the flatter, Persian four-centred one.)"""
    if rise <= hw * 1.001:              # too low for a point: a round arch
        return [(hw * math.cos(math.pi / 2 * k / n), rise * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)]
    c = (rise * rise - hw * hw) / (2.0 * hw)
    r = hw + c
    top = math.atan2(rise, c)
    return [(r * math.cos(top * k / n) - c, r * math.sin(top * k / n)) for k in range(n + 1)]


kit.arch_half = gothic_half            # every arch the borrowed Piece class draws is now a Gothic one


def arch_wall(pc, pl, x0, x1, stack, cx, hw, zs, rise, mat=WALL, d=0.0):
    """A wall face from x0 to x1 with a pointed opening that stands on the floor: the stack [(z0, z1, material)]
    beside the opening, and `mat` over its arch up to the top of the stack."""
    for z0, z1, m in stack:
        pc.rect(pl, x0, cx - hw, z0, z1, m, d)
        pc.rect(pl, cx + hw, x1, z0, z1, m, d)
    pc.arch_top(pl, cx, hw, zs, rise, stack[-1][1], mat, d)


def portal(pc, pl, cx, hw, zs, rise, steps=3, sw=0.5, sd=0.5, mat=TRIM):
    """The stepped frame of a Gothic doorway: `steps` arches, each `sw` narrower and `sd` deeper than the one
    before. The wall around it must leave a hole of half width hw + steps * sw. Returns the depth at which the
    passage of half width hw begins."""
    for k in range(steps):
        a, b = sw * (steps - k), sw * (steps - k - 1)
        d0, d1 = sd * k, sd * (k + 1)
        for side in (-1, 1):
            x = cx + side * (hw + a)
            pc.face([pl(x, 0.0, d0), pl(x, 0.0, d1), pl(x, zs, d1), pl(x, zs, d0)], mat, pl.s * -side)
            lo, hi = sorted((cx + side * (hw + a), cx + side * (hw + b)))
            pc.rect(pl, lo, hi, 0.0, zs, mat, d1)
        pc.soffit(pl, cx, hw + a, zs, rise + a * 1.15, d0, d1, mat)
        pc.arch_ring(pl, cx, hw + b, rise + b * 1.15, hw + a, rise + a * 1.15, zs, mat, d1)
    return sd * steps


def rbox(pc, cx, cy, z0, z1, half_out, half_side, angle, mat):
    """A box turned about the vertical: `angle` (radians) is the way its `half_out` axis points."""
    ca, sa = math.cos(angle), math.sin(angle)
    ring = [(cx + u * ca - v * sa, cy + u * sa + v * ca) for u, v in
            ((-half_out, -half_side), (half_out, -half_side), (half_out, half_side), (-half_out, half_side))]
    pc.hull([(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring], mat)


def strut(pc, a, b, half, mat, half_b=None):
    """A square bar from point a to point b (it may lean), `half` thick at a and half_b at b."""
    half_b = half if half_b is None else half_b
    pc.hull([(a[0] + sx * half, a[1] + sy * half, a[2]) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            + [(b[0] + sx * half_b, b[1] + sy * half_b, b[2]) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], mat)


def loft(pc, sections, mat, segs=14, tilt=0.0):
    """A tube through oval sections [(z, half width, half depth, centre y)], from the bottom up."""
    rows = []
    for z, rx, ry, cy in sections:
        rows.append([(rx * math.cos(2 * math.pi * k / segs), cy + ry * math.sin(2 * math.pi * k / segs),
                      z + tilt * rx * math.cos(2 * math.pi * k / segs)) for k in range(segs + 1)])
    mid = sections[len(sections) // 2]
    pc.surf(rows, mat, away=(0.0, mid[3], mid[0]))


def relief(pc, pl, outline, proud, mat):
    """A flat raised shape on a wall: its face `proud` in front of the wall and its rim. outline: [(s, z)], convex."""
    n = len(outline)
    cs, cz = sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n
    pc.face([pl(s, z, -proud) for s, z in outline], mat, pl.out)
    for (s0, z0), (s1, z1) in zip(outline, outline[1:] + outline[:1]):
        out = pl.s * ((s0 + s1) / 2 - cs) + Vector((0.0, 0.0, (z0 + z1) / 2 - cz))
        pc.face([pl(s0, z0, -proud), pl(s1, z1, -proud), pl(s1, z1, 0.0), pl(s0, z0, 0.0)], mat, out)


def relief_band(pc, pl, inner, outer, proud, mat):
    """A raised band between two lines of points of the same number (a ring, a crescent whose ends meet)."""
    def same(a, b):
        return abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6
    for k in range(len(inner) - 1):
        quad = []
        for p in (inner[k], inner[k + 1], outer[k + 1], outer[k]):
            if not any(same(p, q) for q in quad):
                quad.append(p)
        if len(quad) >= 3:
            pc.face([pl(s, z, -proud) for s, z in quad], mat, pl.out)
        for a, b, other in ((outer[k], outer[k + 1], inner), (inner[k], inner[k + 1], outer)):
            ds = (a[0] + b[0]) / 2 - (other[k][0] + other[k + 1][0]) / 2
            dz = (a[1] + b[1]) / 2 - (other[k][1] + other[k + 1][1]) / 2
            if same(a, b) or math.hypot(ds, dz) < 1e-6:
                continue
            pc.face([pl(a[0], a[1], -proud), pl(b[0], b[1], -proud), pl(b[0], b[1], 0.0), pl(a[0], a[1], 0.0)], mat,
                    pl.s * ds + Vector((0.0, 0.0, dz)))


def royal_mark(pc, pl, cx, cz, r, proud=0.14, mat=TRIM, segs=28):
    """The mark of Vareth's kings as a stone relief: the ring of the darkened sun, a crescent inside it, and a
    blade that hangs from it. The same mark is on the hero's coat and on the banners."""
    def circle(radius):
        return [(cx + radius * math.cos(2 * math.pi * k / segs), cz + radius * math.sin(2 * math.pi * k / segs))
                for k in range(segs + 1)]
    relief_band(pc, pl, circle(r * 0.84), circle(r), proud, mat)
    r1, r2, off, th = r * 0.60, r * 0.50, r * 0.24, math.radians(35.0)
    a = (r1 * r1 - r2 * r2 + off * off) / (2 * off)
    hh = math.sqrt(r1 * r1 - a * a)
    al, ga, m = math.atan2(hh, a), math.atan2(hh, a - off), 14
    outer = [(cx + r1 * math.cos(th + al + (2 * math.pi - 2 * al) * k / m),
              cz + r1 * math.sin(th + al + (2 * math.pi - 2 * al) * k / m)) for k in range(m + 1)]
    ox, oz = cx + off * math.cos(th), cz + off * math.sin(th)
    inner = [(ox + r2 * math.cos(th + ga + (2 * math.pi - 2 * ga) * k / m),
              oz + r2 * math.sin(th + ga + (2 * math.pi - 2 * ga) * k / m)) for k in range(m + 1)]
    relief_band(pc, pl, inner, outer, proud * 0.8, mat)
    relief(pc, pl, [(cx, cz - r * 0.84), (cx + 0.16 * r, cz - r * 1.25), (cx, cz - r * 2.75), (cx - 0.16 * r, cz - r * 1.25)],
           proud * 1.5, mat)


def lancet(s, z0, hw, h):
    """Outline of a pointed window: [(s, z)]."""
    return [(s - hw, z0), (s + hw, z0), (s + hw, z0 + h - hw * 1.7), (s, z0 + h), (s - hw, z0 + h - hw * 1.7)]


def pyramid(pc, cx, cy, half, z0, height, mat=ROOF):
    corners = [(cx - half, cy - half), (cx + half, cy - half), (cx + half, cy + half), (cx - half, cy + half)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        pc.face([(a[0], a[1], z0), (b[0], b[1], z0), (cx, cy, z0 + height)], mat,
                ((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy, half * 0.3))


def gabled(pc, x0, x1, y0, y1, h, pitch, along_x, wall=WALL, roof=ROOF):
    """A plain building: four walls and a pitched roof (pitch = rise over half the span). Returns the ridge height."""
    pc.box((x0, y0, 0.0), (x1, y1, h), wall, skip="-z +z")
    if along_x:
        m, top = (y0 + y1) / 2, h + (y1 - y0) / 2 * pitch
        pc.face([(x0, y0, h), (x1, y0, h), (x1, m, top), (x0, m, top)], roof, (0, -1, 1))
        pc.face([(x0, y1, h), (x1, y1, h), (x1, m, top), (x0, m, top)], roof, (0, 1, 1))
        for x, out in ((x0, -1), (x1, 1)):
            pc.face([(x, y0, h), (x, y1, h), (x, m, top)], wall, (out, 0, 0))
    else:
        m, top = (x0 + x1) / 2, h + (x1 - x0) / 2 * pitch
        pc.face([(x0, y0, h), (x0, y1, h), (m, y1, top), (m, y0, top)], roof, (-1, 0, 1))
        pc.face([(x1, y0, h), (x1, y1, h), (m, y1, top), (m, y0, top)], roof, (1, 0, 1))
        for y, out in ((y0, -1), (y1, 1)):
            pc.face([(x0, y, h), (x1, y, h), (m, y, top)], wall, (0, out, 0))
    return top


def turned(pc, fn):
    """Moves every point of a piece through fn((x, y, z)) -> (x, y, z). Use turns only: a mirror would flip the faces."""
    pc.verts = [Vector(fn(v)) for v in pc.verts]
    return pc


# ====================================================================== 2. the bridge
DECK_HW = 5.0                                   # half the deck's width
SPAN = 16.0                                     # one arch, pier to pier
ARCH_HW, ARCH_SPRING, ARCH_RISE = 6.4, -10.0, 8.0   # the arch under the deck: its point is 2 m under the road
PIER_FOOT = -46.0                               # the piers go down into the fog
PARAPET_H = 1.45
PLINTH_TOP = 1.75                               # top of the blocks on the piers that carry statues and fires
GAP = 3.4                                       # the break in the bridge at its narrowest


def deck_span(name, gap=0.0, seed=11):
    """One 16 m span: the road, the pointed arch under it and half a pier at each end. gap: the crown of the
    arch has fallen, leaving a break at least this wide across the whole road (edges ragged)."""
    pc = Piece(name)
    h, w = SPAN / 2.0, DECK_HW
    pts = [(x, ARCH_SPRING + z) for x, z in kit.arch_full(ARCH_HW, ARCH_RISE)]
    limit = gap / 2.0 + 0.4
    halves = [[p for p in pts if p[0] <= (-limit if gap else 0.0)], [p for p in pts if p[0] >= (limit if gap else 0.0)]]
    cut = [halves[0][-1], halves[1][0]]          # where each half of the vault ends (the point of the arch, or the break)
    for y, depth in ((-w, 1), (w, -1)):
        pl = Plane((0, y, 0), (1, 0, 0), (0, depth, 0))
        for x0, x1 in ((-h, -ARCH_HW), (ARCH_HW, h)):
            pc.layers(pl, x0, x1, [(PIER_FOOT, ARCH_SPRING, ROUGH), (ARCH_SPRING, -0.9, WALL), (-0.9, 0.0, TRIM)])
        for part in halves:
            for (xa, za), (xb, zb) in zip(part, part[1:]):
                pc.face([pl(xa, za), pl(xb, zb), pl(xb, -0.9), pl(xa, -0.9)], WALL, pl.out)
                pc.rect(pl, xa, xb, -0.9, 0.0, TRIM)
        y0, y1 = (y - 0.2, y) if y < 0 else (y, y + 0.2)          # a string course under the parapet
        for x0, x1 in (((-h, cut[0][0]), (cut[1][0], h)) if gap else ((-h, h),)):
            pc.box((x0, y0, -0.75), (x1, y1, -0.45), TRIM, skip="+y" if y < 0 else "-y")
    for side in (-1, 1):                         # the piers' faces under the arch
        x = side * ARCH_HW
        pc.face([(x, -w, PIER_FOOT), (x, w, PIER_FOOT), (x, w, ARCH_SPRING), (x, -w, ARCH_SPRING)], ROUGH, (-side, 0, 0))
    for part in halves:                          # the vault
        if len(part) > 1:
            pc.surf([[(x, -w, z) for x, z in part], [(x, w, z) for x, z in part]], WALL, toward=(0.0, 0.0, ARCH_SPRING))
    if not gap:
        pc.face([(-h, -w, 0), (h, -w, 0), (h, w, 0), (-h, w, 0)], COBBLE, (0, 0, 1))
        return pc
    rng = random.Random(seed)
    ys = [-w + k * (2 * w / 10) for k in range(11)]
    for side, (xc, zc) in zip((-1, 1), cut):
        edge = [side * (gap / 2.0 + rng.uniform(0.0, 0.35)) for _ in ys]
        for k in range(10):
            pc.face([(side * h, ys[k], 0), (edge[k], ys[k], 0), (edge[k + 1], ys[k + 1], 0), (side * h, ys[k + 1], 0)],
                    COBBLE, (0, 0, 1))
            pc.face([(edge[k], ys[k], 0), (edge[k + 1], ys[k + 1], 0), (xc, ys[k + 1], zc), (xc, ys[k], zc)],
                    ROUGH, (-side, 0, -0.2))     # the broken masonry
        for y, e in ((-w, edge[0]), (w, edge[-1])):
            pc.face([(xc, y, zc), (e, y, 0), (xc, y, 0)], WALL, (0, y, 0))
    return pc


# ---- the collapsed spans before the gates (chapter 1's second parkour sequence). Their sizes come from what the
# hero does in the game (Docs/Stage01/Chapter01/Reports/M2_route_and_parkour.md): a sprint jump carries his feet
# 7.0 to 7.1 m at their own level (measured), his hands catch an edge that is 1.0 to 2.45 m above his feet, from the ground he
# climbs 2.3 m, and a wall run lasts 1.1 s (7.7 to 9.4 m).
BREAK_A = 4.3                    # break A: the road is gone 4.3 m to both sides of the span's middle (8.6 m)
SHELF_DEPTH, SHELF_Z = 3.5, -2.2  # under its far edge the fill broke off along a course: a bed he can land on
#                                   (3.5 m deep: a jump at a jog from the last metre of road still reaches it; no
#                                   deeper, or its top would lie above the vault's point, which is 2 m under the road)
B_NEAR, B_FAR = 5.8, 4.4         # break B: the road ends 5.8 m before the middle, begins again 4.4 m after it
B_RIBBON, RIBBON_W = 2.4, 1.8    # along the wall that still stands, a ribbon of road reaches 2 m further back
SIDE_WALL = 1.0                  # the footing of a side wall that still stands: the outer metre of the deck


def arch_z(pts, x):
    """Height of the bridge arch's underside at x (between the piers)."""
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        if xa - 1e-9 <= x <= xb + 1e-9:
            return za if xb - xa < 1e-9 else za + (zb - za) * (x - xa) / (xb - xa)
    raise ValueError(f"no arch at x {x}")


def span_part(pc, x0, x1, y0, y1, z_top=0.0, top=COBBLE, cut=None, open_y=None, rag=0.0, rng=None):
    """A part of a 16 m span that still stands: its top at z_top between x0..x1 and y0..y1, under it the arch
    (beyond 6.4 m from the middle: the pier, down into the fog). A side that is the bridge's own edge is dressed
    like the whole span's; any other side is broken masonry.
    cut: the ends that are breaks, {"-x" or "+x": the height their broken face goes down to (None: to the arch)}.
    Such an end is drawn over open_y = (from, to) only, and its edge is ragged by up to `rag` metres: the stone
    only ever gives way, so the break is never narrower than x0 / x1 say."""
    pts = [(x, ARCH_SPRING + z) for x, z in kit.arch_full(ARCH_HW, ARCH_RISE)]
    cut = cut or {}
    xs = sorted({x0, x1} | {x for x, _ in pts if x0 + 1e-6 < x < x1 - 1e-6})

    def under(x, toward):                        # the underside at x, for the stretch that lies toward +-1 of it
        if abs(x) < ARCH_HW - 1e-6 or (abs(abs(x) - ARCH_HW) < 1e-6 and toward * x < 0):
            return arch_z(pts, max(-ARCH_HW, min(ARCH_HW, x)))
        return PIER_FOOT

    for y, out in ((y0, -1), (y1, 1)):
        dressed = abs(abs(y) - DECK_HW) < 1e-6
        for xa, xb in zip(xs, xs[1:]):
            za, zb = under(xa, 1), under(xb, -1)
            if not dressed:
                pc.face([(xa, y, za), (xb, y, zb), (xb, y, z_top), (xa, y, z_top)], ROUGH, (0, out, 0))
                continue
            band = min(-0.9, z_top)
            if za == PIER_FOOT:
                pc.face([(xa, y, PIER_FOOT), (xb, y, PIER_FOOT), (xb, y, ARCH_SPRING), (xa, y, ARCH_SPRING)], ROUGH, (0, out, 0))
                za = zb = ARCH_SPRING
            pc.face([(xa, y, za), (xb, y, zb), (xb, y, band), (xa, y, band)], WALL, (0, out, 0))
            if z_top > band:
                pc.face([(xa, y, band), (xb, y, band), (xb, y, z_top), (xa, y, z_top)], TRIM, (0, out, 0))
        if dressed and z_top > -0.4:             # the string course under the parapet
            ya, yb = (y - 0.2, y) if out < 0 else (y, y + 0.2)
            pc.box((x0, ya, -0.75), (x1, yb, -0.45), TRIM, skip="+y" if out < 0 else "-y")
    arc = [x for x in xs if abs(x) <= ARCH_HW + 1e-6]
    for part in ([x for x in arc if x <= 1e-9], [x for x in arc if x >= -1e-9]):      # the vault, its point kept sharp
        if len(part) > 1:
            pc.surf([[(x, y0, arch_z(pts, x)) for x in part], [(x, y1, arch_z(pts, x)) for x in part]], WALL,
                    toward=(0.0, (y0 + y1) / 2.0, ARCH_SPRING))
    for side in (-1, 1):                         # the pier's face under the arch
        x = side * ARCH_HW
        if x0 < x < x1:
            pc.face([(x, y0, PIER_FOOT), (x, y1, PIER_FOOT), (x, y1, ARCH_SPRING), (x, y0, ARCH_SPRING)], ROUGH, (-side, 0, 0))

    oy0, oy1 = open_y if open_y else (y0, y1)
    n = max(1, round((oy1 - oy0) / 1.0))
    ys = [oy0 + (oy1 - oy0) * k / n for k in range(n + 1)]
    lines = {}
    for end, x, sign in (("-x", x0, 1.0), ("+x", x1, -1.0)):
        ragged = end in cut and rag and rng
        lines[end] = [x + sign * (rng.uniform(0.0, rag) if ragged and 0 < k < n else 0.0) for k in range(n + 1)]
    for k in range(n):
        pc.face([(lines["-x"][k], ys[k], z_top), (lines["+x"][k], ys[k], z_top),
                 (lines["+x"][k + 1], ys[k + 1], z_top), (lines["-x"][k + 1], ys[k + 1], z_top)], top, (0, 0, 1))
    for ya, yb in ((y0, oy0), (oy1, y1)):
        if yb - ya > 1e-6:
            pc.face([(x0, ya, z_top), (x1, ya, z_top), (x1, yb, z_top), (x0, yb, z_top)], top, (0, 0, 1))
    for end, x, sign in (("-x", x0, 1.0), ("+x", x1, -1.0)):
        if end not in cut:
            continue
        foot = cut[end] if cut[end] is not None else under(x, sign)
        for k in range(n):
            pc.face([(lines[end][k], ys[k], z_top), (lines[end][k + 1], ys[k + 1], z_top), (x, ys[k + 1], foot), (x, ys[k], foot)],
                    ROUGH, (-sign, 0, -0.2))


def deck_break_a():
    """The span with the first great break (sequence 2: the sprint jump and the caught edge). 8.6 m of road are
    gone. The far edge is whole and square enough for his hands; 2.2 m under it the masonry broke off along a
    course and left a bed 3.1 m deep: whoever falls short lands there and climbs back up. On the left the
    bridge's side wall and its arch still stand (the barbican's wall is built on them: a wall to run along)."""
    pc = Piece("SM_FK_Deck_BreakA_1600")
    rng = random.Random(29)
    w = DECK_HW
    wall = w - SIDE_WALL
    span_part(pc, -8.0, -BREAK_A, -w, w, cut={"+x": None}, open_y=(-w, wall), rag=0.15, rng=rng)
    span_part(pc, BREAK_A, 8.0, -w, w, cut={"-x": SHELF_Z}, open_y=(-w, wall), rag=0.15, rng=rng)
    span_part(pc, BREAK_A - SHELF_DEPTH, BREAK_A, -w, wall, z_top=SHELF_Z, top=ROUGH, cut={"-x": None}, rag=0.2, rng=rng)
    span_part(pc, -BREAK_A, BREAK_A, wall, w, top=TRIM)
    return pc


def deck_break_b():
    """The span with the second break (sequence 2: the wall run). The road is gone for 10.2 m: too far to jump.
    On the right the side wall and its arch still stand, with a ribbon of road along them at the far end."""
    pc = Piece("SM_FK_Deck_BreakB_1600")
    rng = random.Random(31)
    w = DECK_HW
    wall = -w + SIDE_WALL
    span_part(pc, -8.0, -B_NEAR, -w, w, cut={"+x": None}, open_y=(wall, w), rag=0.15, rng=rng)
    span_part(pc, B_FAR, 8.0, -w, w, cut={"-x": None}, open_y=(wall + RIBBON_W, w), rag=0.15, rng=rng)
    span_part(pc, B_RIBBON, B_FAR, wall, wall + RIBBON_W, cut={"-x": None}, rag=0.1, rng=rng)
    span_part(pc, -B_NEAR, B_FAR, -w, wall, top=TRIM)
    return pc


def pier_buttress():
    """Stands against a pier on the side of the bridge (the bridge's side is this piece's y = 0, it reaches out
    to -y): a stepped buttress from the fog up, and on it the block that interrupts the parapet and carries a
    statue or a fire."""
    pc = Piece("SM_FK_PierButtress")
    for z0, z1, out in ((PIER_FOOT, -26.0, 2.8), (-26.0, -11.0, 2.2), (-11.0, -0.6, 1.6)):
        pc.box((-1.6, -out, z0), (1.6, 0.0, z1), ROUGH, skip="+y -z")
    pc.box((-1.3, -1.6, -0.6), (1.3, 0.75, PLINTH_TOP - 0.2), WALL, skip="-z")
    pc.box((-1.42, -1.72, PLINTH_TOP - 0.2), (1.42, 0.87, PLINTH_TOP), TRIM)
    return pc


def parapet():
    """A 3.35 m run of the bridge's parapet, 145 cm high: blind pointed panels on both faces, a coping."""
    pc = Piece("SM_FK_Parapet_335")
    length, t, n = 3.35, 0.25, 4
    h, bay, top = length / 2.0, length / n, PARAPET_H - 0.2
    for y, depth in ((-t, 1), (t, -1)):
        pl = Plane((0, y, 0), (1, 0, 0), (0, depth, 0))
        pc.rect(pl, -h, h, 0.0, 0.2, TRIM)
        for k in range(n):
            x0 = -h + k * bay
            pc.opening(pl, x0, x0 + bay, 0.2, top, cx=x0 + bay / 2, hw=0.24, sill=0.34, zs=0.76, rise=0.36,
                       depth=0.07, wall=WALL, back=WALL, surround=0.0, n=3)
    pc.box((-h, -t - 0.07, top), (h, t + 0.07, PARAPET_H), TRIM, skip="-z")
    for x, out in ((-h, -1), (h, 1)):
        pc.face([(x, -t, 0), (x, t, 0), (x, t, top), (x, -t, top)], WALL, (out, 0, 0))
    return pc


def parapet_broken():
    """A run smashed where the bridge broke: whole at its -x end, then a ragged slope of blocks, nothing beyond
    the middle (so it never hangs over the break). Same length as the whole run."""
    pc = Piece("SM_FK_Parapet_Broken")
    rng = random.Random(5)
    t, x = 0.25, -1.675
    for width, height in ((0.4, PARAPET_H), (0.28, 1.12), (0.23, 0.8), (0.18, 0.48), (0.135, 0.2)):
        pc.hull([(x, -t, 0), (x + width, -t, 0), (x + width, t, 0), (x, t, 0),
                 (x, -t, height), (x + width, -t, height - rng.uniform(0.04, 0.18)),
                 (x + width, t, height - rng.uniform(0.04, 0.18)), (x, t, height)], WALL)
        x += width
    for bx, by, s in ((-1.2, 0.62, 0.17), (-0.8, -0.6, 0.14), (-1.45, -0.7, 0.11)):      # stones it left on the road
        pc.hull([(bx - s, by - s * 0.8, 0), (bx + s, by - s * 0.8, 0), (bx + s, by + s * 0.8, 0), (bx - s, by + s * 0.8, 0),
                 (bx - s, by - s * 0.8, s * 1.3), (bx + s, by - s * 0.8, s * 1.3), (bx + s, by + s * 0.8, s * 1.3),
                 (bx - s, by + s * 0.8, s * 1.3)], TRIM, 0.03, rng)
    return pc


# ====================================================================== 3. statues, fires, banners
# The hooded figure: (height, half width, half depth, how far the middle leans forward). 3.41 m tall, facing -y.
STATUE = [(0.25, 0.60, 0.48, 0.0), (0.40, 0.57, 0.46, 0.0), (1.20, 0.47, 0.37, 0.0), (1.90, 0.41, 0.31, 0.0),
          (2.30, 0.47, 0.31, -0.01), (2.58, 0.55, 0.30, -0.02), (2.72, 0.50, 0.29, -0.03), (2.82, 0.33, 0.27, -0.05),
          (2.94, 0.27, 0.29, -0.08), (3.12, 0.26, 0.30, -0.10), (3.28, 0.19, 0.24, -0.08), (3.38, 0.08, 0.10, -0.05),
          (3.41, 0.0, 0.0, -0.05)]
STATUE_BREAK = 1.9


def statue_body(pc, low, high):
    """The figure between two heights: the robe, and the sword he holds before him with both hands, point down."""
    loft(pc, [s for s in STATUE if low <= s[0] <= high], TRIM)
    if low <= 0.25:
        pc.box((-0.75, -0.62, 0.0), (0.75, 0.62, 0.25), TRIM, skip="-z")
    blade = (max(low, 0.25), min(high, 2.2))
    pc.box((-0.05, -0.56, blade[0]), (0.05, -0.50, blade[1]), TRIM)
    if high > 2.6:
        pc.box((-0.28, -0.57, 2.2), (0.28, -0.49, 2.28), TRIM)                # the guard
        pc.box((-0.035, -0.565, 2.28), (0.035, -0.495, 2.62), TRIM)           # the grip
        for s in (-1, 1):                                                     # the sleeves, down to the hands
            pc.hull([(s * 0.50, -0.10, 1.98), (s * 0.36, -0.30, 1.98), (s * 0.02, -0.54, 2.20), (s * 0.07, -0.40, 2.20),
                     (s * 0.50, -0.10, 2.26), (s * 0.36, -0.30, 2.26), (s * 0.02, -0.54, 2.46), (s * 0.07, -0.40, 2.46)], TRIM)


def statue():
    pc = Piece("SM_FK_Statue")
    statue_body(pc, 0.0, 9.0)
    return pc


def statue_stump():
    """What is left on the plinth of a statue that broke at the waist."""
    pc = Piece("SM_FK_Statue_Stump")
    statue_body(pc, 0.0, STATUE_BREAK)
    loft(pc, [(STATUE_BREAK, 0.41, 0.31, 0.0), (STATUE_BREAK + 0.2, 0.24, 0.17, 0.05), (STATUE_BREAK + 0.06, 0.0, 0.0, 0.05)],
         TRIM, tilt=0.35)
    return pc


def statue_fallen():
    """The upper half of that statue where it fell: on its back on the road, the hood toward +y."""
    pc = Piece("SM_FK_Statue_Fallen")
    loft(pc, [(STATUE_BREAK + 0.12, 0.0, 0.0, 0.0)] + [s for s in STATUE if s[0] >= STATUE_BREAK], TRIM)
    statue_body(pc, 2.0, 9.0)
    return turned(pc, lambda v: (v.x, v.z - 2.6, 0.33 - v.y))


def pedestal():
    """The block a great statue stands on: 2.4 m square, 2.6 m high, a blind pointed panel on each face."""
    pc = Piece("SM_FK_Pedestal_240")
    pc.box((-1.4, -1.4, 0.0), (1.4, 1.4, 0.45), TRIM, skip="-z")
    for spec in FOUR_SIDES(1.2):
        pc.opening(Plane(*spec), -1.2, 1.2, 0.45, 2.25, cx=0, hw=0.6, sill=0.7, zs=1.3, rise=0.75, depth=0.1,
                   wall=WALL, back=ROUGH, surround=0.1)
    pc.box((-1.35, -1.35, 2.25), (1.35, 1.35, 2.6), TRIM)
    return pc


def cresset():
    """An iron fire basket on a pole with three feet, 2.33 m to the rim. SOCKET_Fire: where the flame stands."""
    pc = Piece("SM_FK_Cresset")
    pc.box((-0.3, -0.3, 0.0), (0.3, 0.3, 0.2), TRIM, skip="-z")
    pc.lathe([(0.05, 0.2), (0.05, 1.0), (0.085, 1.04), (0.085, 1.1), (0.05, 1.14), (0.045, 1.95)], METAL, 8)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        strut(pc, (0.26 * math.cos(a), 0.26 * math.sin(a), 0.2), (0.04 * math.cos(a), 0.04 * math.sin(a), 0.85), 0.025, METAL)
    pc.lathe(bezier((0.06, 1.95), (0.22, 1.97), (0.33, 2.1), (0.35, 2.3), 5), METAL, 12)
    pc.lathe([(0.35, 2.3), (0.37, 2.33), (0.32, 2.33), (0.3, 2.26)], METAL, 12, crease=True)
    pc.lathe([(0.3, 2.26), (0.18, 2.3), (0.0, 2.32)], FIRE, 12)
    pc.socket("SOCKET_Fire", (0.0, 0.0, 2.45))
    return pc


def wall_torch():
    """A fire bowl on an iron arm from a wall (the wall is this piece's y = 0; the bowl hangs 45 cm out)."""
    pc = Piece("SM_FK_WallTorch")
    pc.box((-0.09, -0.02, -0.25), (0.09, 0.0, 0.25), METAL, skip="+y")
    strut(pc, (0.0, -0.02, -0.14), (0.0, -0.43, 0.02), 0.03, METAL)
    pc.lathe(bezier((0.04, 0.02), (0.14, 0.04), (0.2, 0.12), (0.21, 0.25), 4), METAL, 10, 0.0, -0.45)
    pc.lathe([(0.21, 0.25), (0.225, 0.27), (0.19, 0.27), (0.18, 0.22)], METAL, 10, 0.0, -0.45, crease=True)
    pc.lathe([(0.18, 0.22), (0.1, 0.25), (0.0, 0.26)], FIRE, 10, 0.0, -0.45)
    pc.socket("SOCKET_Fire", (0.0, -0.45, 0.36))
    return pc


def banner_pole():
    """A tall pole with a yard at 6.5 m that reaches 1.7 m toward +y: a banner hangs from the yard."""
    pc = Piece("SM_FK_BannerPole")
    pc.box((-0.22, -0.22, 0.0), (0.22, 0.22, 0.35), TRIM, skip="-z")
    pc.lathe([(0.075, 0.35), (0.06, 7.0)], WOOD, 8)
    pc.lathe([(0.06, 7.0), (0.11, 7.06), (0.11, 7.14), (0.05, 7.2), (0.09, 7.5), (0.0, 8.0)], METAL, 8)
    pc.box((-0.045, -0.2, 6.5), (0.045, 1.7, 6.6), WOOD)
    strut(pc, (0.0, 0.06, 5.7), (0.0, 1.0, 6.48), 0.025, METAL)
    return pc


def banner(name, torn, seed, width=1.2, length=3.0):
    """A banner 1.2 m x 3 m hanging from its rod (the origin is the middle of the rod), caught by the wind, its
    lower edge in rags. torn: half of it has been ripped away. Its picture is T_FK_Banner.png, the whole
    banner = the whole picture."""
    pc = Piece(name, collision="none")
    rng = random.Random(seed)
    nx, nz = 8, 22
    lost = [rng.uniform(0.02, 0.16) for _ in range(nx + 1)]
    if torn:
        start = rng.randint(2, 5)
        lost = [rng.uniform(0.45, 0.7) if k >= start else rng.uniform(0.05, 0.3) for k in range(nx + 1)]
    phase = rng.uniform(0.0, 6.28)
    rows, uvs = [], []
    for j in range(nz + 1):
        row, uv = [], []
        for k in range(nx + 1):
            s = k / nx
            down = j / nz * length * (1.0 - lost[k])
            sway = 0.16 * (down / length) * math.sin(2.4 * down + phase) + 0.05 * math.sin(7.0 * s + 3.0 * down + phase)
            row.append(((s - 0.5) * width, sway * min(1.0, down * 3.0), -down))
            uv.append((s, 1.0 - down / length))
        rows.append(row)
        uvs.append(uv)
    pc.surf(rows, BANNER, away=(0.0, 5.0, -length / 2), uvs=uvs)
    pc.box((-width / 2 - 0.06, -0.025, -0.02), (width / 2 + 0.06, 0.025, 0.04), WOOD)
    return pc


# ====================================================================== 4. the gates
def gatehouse():
    """The main gate: a block 20 m wide, 12 m deep and 23 m high between its two towers. A stepped Gothic
    doorway 7.2 m wide and 11.6 m to its point leads into a vaulted passage; over it the royal mark, four blind
    windows, battlements. Its front is y = 0."""
    pc = Piece("SM_FK_Gatehouse")
    f = FRONT
    W, D, H = 10.0, 12.0, 23.0
    hw, zs, rise, steps, sw = 3.6, 6.0, 5.6, 3, 0.5
    C1, C2, K = 14.2, 14.7, 22.2
    arch_wall(pc, f, -W, W, [(0.0, 1.2, ROUGH), (1.2, C1, WALL)], 0.0, hw + sw * steps, zs, rise + sw * steps * 1.15)
    d_in = portal(pc, f, 0.0, hw, zs, rise, steps, sw)
    for side in (-1, 1):                                             # the passage
        x = side * hw
        pc.face([f(x, 0.0, d_in), f(x, 0.0, D), f(x, zs, D), f(x, zs, d_in)], WALL, f.s * -side)
    pc.soffit(f, 0.0, hw, zs, rise, d_in, D, WALL)
    arch_wall(pc, Plane((0, D, 0), (1, 0, 0), (0, -1, 0)), -W, W, [(0.0, H, WALL)], 0.0, hw, zs, rise)
    pc.box((-W, -0.25, C1), (W, 0.0, C2), TRIM, skip="+y")
    for x0, x1, cx in ((-9.0, -6.0, -7.5), (-6.0, -3.2, -4.6), (3.2, 6.0, 4.6), (6.0, 9.0, 7.5)):
        pc.opening(f, x0, x1, C2, K, cx=cx, hw=0.55, sill=15.8, zs=19.4, rise=1.3, depth=0.4, wall=WALL, back=GLASS,
                   surround=0.18)
    for x0, x1 in ((-W, -9.0), (9.0, W), (-3.2, 3.2)):
        pc.rect(f, x0, x1, C2, K, WALL)
    royal_mark(pc, f, 0.0, 19.6, 1.6)
    pc.box((-W, -0.3, K), (W, 0.0, H), TRIM, skip="+y")
    for k in range(10):                                              # battlements, front and back
        x = -9.0 + 2.0 * k
        pc.box((x - 0.6, -0.3, H), (x + 0.6, 0.5, H + 1.5), TRIM, skip="-z")
        pc.box((x - 0.6, D - 0.5, H), (x + 0.6, D, H + 1.5), TRIM, skip="-z")
    pc.face([(-W, 0, H), (W, 0, H), (W, D, H), (-W, D, H)], SLATE, (0, 0, 1))
    for side in (-1, 1):
        pc.rect(Plane((side * W, 0, 0), (0, 1, 0), (-side, 0, 0)), 0.0, D, 0.0, H, WALL)
    return pc


def gate_tower():
    """A round tower, 11 m thick, 36 m to its battlements and 59 m to the tip of its slate spire: a battered
    foot, string courses, arrow slits, a gallery on corbels."""
    pc = Piece("SM_FK_GateTower")
    s = 24
    pc.lathe([(6.3, 0.0), (5.6, 6.0)], ROUGH, s)
    pc.lathe([(5.6, 6.0), (5.75, 6.15), (5.75, 6.5), (5.5, 6.6)], TRIM, s, crease=True)
    pc.lathe([(5.5, 6.6), (5.4, 14.2)], WALL, s)
    pc.lathe([(5.4, 14.2), (5.6, 14.3), (5.6, 14.7), (5.4, 14.8)], TRIM, s, crease=True)
    pc.lathe([(5.4, 14.8), (5.3, 23.0)], WALL, s)
    pc.lathe([(5.3, 23.0), (5.5, 23.1), (5.5, 23.5), (5.3, 23.6)], TRIM, s, crease=True)
    pc.lathe([(5.3, 23.6), (5.2, 31.0)], WALL, s)
    pc.lathe([(5.2, 31.0), (5.5, 31.4), (5.5, 31.7), (5.9, 32.2), (5.9, 32.5), (6.2, 33.0), (6.2, 34.2), (5.9, 34.2),
              (5.9, 33.2), (4.9, 33.2)], TRIM, s, crease=True)
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        rbox(pc, 6.05 * math.cos(a), 6.05 * math.sin(a), 34.2, 35.7, 0.15, 0.95, a, TRIM)
    pc.lathe([(4.9, 33.2), (4.9, 36.0)], WALL, s)
    pc.lathe([(4.9, 36.0), (5.35, 36.0), (5.35, 36.25)], TRIM, s, crease=True)
    pc.lathe(bezier((5.35, 36.25), (4.3, 39.5), (1.3, 49.0), (0.25, 56.0), 8), ROOF, s)
    pc.lathe([(0.25, 56.0), (0.4, 56.3), (0.25, 56.7), (0.12, 57.0), (0.1, 58.6), (0.0, 59.2)], METAL, 10)
    for z, radius, first in ((9.0, 5.47, 0), (17.6, 5.37, 1), (26.0, 5.27, 0)):          # arrow slits
        for k in range(first, 8, 2):
            a = 2 * math.pi * k / 8
            rbox(pc, (radius + 0.02) * math.cos(a), (radius + 0.02) * math.sin(a), z, z + 2.8, 0.12, 0.42, a, TRIM)
            rbox(pc, (radius + 0.135) * math.cos(a), (radius + 0.135) * math.sin(a), z + 0.3, z + 2.5, 0.01, 0.17, a, GLASS)
    return pc


def portcullis():
    """The iron grille of the gate, 7 m wide and 6.6 m high, spikes down. It hangs stuck half raised."""
    pc = Piece("SM_FK_Portcullis")
    w, h = 3.5, 6.6
    for k in range(9):
        x = -w + 0.2 + k * (2 * w - 0.4) / 8
        pc.box((x - 0.05, -0.05, 0.25), (x + 0.05, 0.05, h), METAL, skip="-z")
        strut(pc, (x, 0.0, 0.0), (x, 0.0, 0.25), 0.008, METAL, 0.05)
    for k in range(7):
        z = 0.5 + k * 1.0
        pc.box((-w, -0.035, z), (w, 0.035, z + 0.12), METAL)
    return pc


def gate_leaf():
    """One leaf of the great door: 3.55 m wide, its top follows the doorway's arch (6 m at the hinge, 11.6 m
    where the leaves meet). The hinge edge is x = 0."""
    pc = Piece("SM_FK_GateLeaf")
    w, zs, rise, t = 3.55, 6.0, 5.55, 0.1
    top = [(w - x, zs + z) for x, z in gothic_half(w, rise)]
    for y, out in ((-t, -1), (t, 1)):
        for (xa, za), (xb, zb) in zip(top, top[1:]):
            pc.face([(xa, y, 0), (xb, y, 0), (xb, y, zb), (xa, y, za)], DOOR, (0, out, 0))
    for (xa, za), (xb, zb) in zip(top, top[1:]):
        pc.face([(xa, -t, za), (xb, -t, zb), (xb, t, zb), (xa, t, za)], METAL, (-1, 0, 1))
    pc.face([(w, -t, 0), (w, t, 0), (w, t, top[-1][1]), (w, -t, top[-1][1])], METAL, (1, 0, 0))
    pc.face([(0, -t, 0), (0, t, 0), (0, t, top[0][1]), (0, -t, top[0][1])], METAL, (-1, 0, 0))
    for z in (0.5, 2.3, 4.1, 5.6):
        pc.box((0.0, -t - 0.035, z), (w - 0.05, t + 0.035, z + 0.26), METAL, skip="-x")
    pc.box((w - 0.16, -t - 0.03, 0.0), (w, t + 0.03, 6.0), METAL, skip="-x")
    return pc


def city_wall():
    """16 m of the city's wall: 6 m thick, 21 m to the wall walk, battlements to 23.5 m; a battered foot, two
    buttresses, a row of blind arches under the parapet. Its front is y = 0."""
    pc = Piece("SM_FK_CityWall_1600")
    f = FRONT
    pc.face([(-8, -1.2, 0), (8, -1.2, 0), (8, 0, 5), (-8, 0, 5)], ROUGH, (0, -1, 0.2))
    pc.rect(f, -8, 8, 5.0, 19.0, WALL)
    pc.box((-8, -0.2, 19.0), (8, 0.0, 19.5), TRIM, skip="+y")
    for k in range(8):
        x0 = -8 + 2.0 * k
        pc.opening(f, x0, x0 + 2.0, 19.5, 21.2, cx=x0 + 1.0, hw=0.7, sill=19.5, zs=20.2, rise=0.75, depth=0.3,
                   wall=WALL, back=GLASS, surround=0.0, n=4)
    pc.box((-8, -0.25, 21.2), (8, 0.6, 22.2), TRIM, skip="-z")
    for k in range(8):
        x = -7.0 + 2.0 * k
        pc.box((x - 0.6, -0.25, 22.2), (x + 0.6, 0.6, 23.6), TRIM, skip="-z")
    for x in (-4.0, 4.0):
        pc.box((x - 0.8, -1.9, 0.0), (x + 0.8, 0.0, 11.0), ROUGH, skip="+y -z")
        pc.hull([(x - 0.8, -1.0, 11.0), (x + 0.8, -1.0, 11.0), (x + 0.8, 0.0, 11.0), (x - 0.8, 0.0, 11.0),
                 (x - 0.8, -0.2, 17.0), (x + 0.8, -0.2, 17.0), (x + 0.8, 0.0, 17.0), (x - 0.8, 0.0, 17.0)], WALL)
    pc.face([(-8, 0.6, 21.2), (8, 0.6, 21.2), (8, 6, 21.2), (-8, 6, 21.2)], SLATE, (0, 0, 1))
    pc.rect(Plane((0, 6, 0), (1, 0, 0), (0, -1, 0)), -8, 8, 0.0, 21.2, WALL)
    return pc


def cliff(name, seed, crag=0.0, width=32.0, height=60.0):
    """32 m of rock face, 60 m high. Its top edge is the line y = 0, z = 0; the rock leans out toward -y as it
    goes down. crag: the top edge is broken by up to this many metres (for rock that stands free)."""
    pc = Piece(name)
    rng = random.Random(seed)
    nx, nz = 10, 12
    rows = []
    for j in range(nz + 1):
        z = -height * j / nz
        row = []
        for k in range(nx + 1):
            inner = 0 < k < nx                    # the edge columns stay put, so two pieces side by side meet
            rough = rng.uniform(-1.6, 1.6) if inner and (j > 0 or crag) else 0.0
            lift = (rng.uniform(-crag, 0.0) if inner else -crag / 2) if j == 0 else 0.0
            row.append((-width / 2 + width * k / nx + (rng.uniform(-0.8, 0.8) if inner else 0.0), 0.22 * z + rough, z + lift))
        rows.append(row)
    pc.surf(rows, CLIFF, away=(0.0, 30.0, -height / 2))
    return pc


def bastion():
    """The platform before the gates: 16 m x 44.8 m of slate on a wall of rough stone that goes down into the fog."""
    pc = Piece("SM_FK_Bastion")
    pc.box((-8.0, -22.4, PIER_FOOT - 4.0), (8.0, 22.4, 0.0), ROUGH, mats={"+z": SLATE}, skip="-z")
    pc.box((-8.2, -22.6, -0.9), (8.2, 22.6, -0.5), TRIM)
    return pc


def guard_wall(name="SM_FK_GuardWall_1340", h=6.7, n=8):
    """A run of guard wall (13.4 m in the court, 16 m on the bridge's last spans), 1 m thick; its front is y = 0.
    The lower 6 m are flat dressed stone with nothing on them: a wall to run along (a ledge within reach of a wall
    run would be grabbed, so the string course sits above it). Over that a row of blind arches, a coping and
    battlements, 9 m in all."""
    pc = Piece(name)
    f = FRONT
    bay = 2 * h / n
    pc.rect(f, -h, h, 0.0, 6.0, WALL)
    pc.box((-h, -0.14, 6.0), (h, 0.0, 6.3), TRIM, skip="+y")
    for k in range(n):
        x0 = -h + k * bay
        pc.opening(f, x0, x0 + bay, 6.3, 7.7, cx=x0 + bay / 2, hw=0.5, sill=6.3, zs=6.85, rise=0.6, depth=0.22,
                   wall=WALL, back=WALL, surround=0.0, n=4)
    pc.box((-h, -0.14, 7.7), (h, 1.14, 8.0), TRIM)
    for k in range(n):
        x = -h + (k + 0.5) * bay
        pc.box((x - 0.5, -0.14, 8.0), (x + 0.5, 0.45, 9.0), TRIM, skip="-z")
    pc.rect(Plane((0, 1.0, 0), (1, 0, 0), (0, -1, 0)), -h, h, 0.0, 7.7, ROUGH)
    for x, out in ((-h, -1), (h, 1)):
        pc.face([(x, 0, 0), (x, 1.0, 0), (x, 1.0, 7.7), (x, 0, 7.7)], WALL, (out, 0, 0))
    return pc


# The Guardian Wall (chapter 1's third parkour sequence): the cross wall of the barbican at the bridge's end. Its
# gate is shut (the portcullis is down), so the way on is over it. Heights are the hero's: from the ground he
# climbs up to 2.3 m at a time.
GW_HALF, GW_THICK = 6.7, 2.4
GW_WALK = 6.0                    # the wall walk
GW_TIER = 3.85                   # its left end is broken down to here (2.1 m above the pier's block before it)
GW_STEP = -4.0                   # ... left of this line
GW_ARCH = (3.0, 2.8, 2.2)        # the gate: half width, springing, rise (its point at 5 m)
GW_BREACH = (-1.3, 1.9, 0.15, 5.3)   # the walk is broken over the gate: from, to (at the walk), how much narrower its floor is on each side, the floor
GW_STAIR = (5.0, 6.7, 2.0, 1.5)  # behind the right end, what is left of the stair: from, to, and the depth and height
#                                  of one of its three steps (4.5, 3.0, 1.5 m: no drop he has to roll off). 2 m deep:
#                                  walking off an edge he lands 1.5 m from it (measured: steps of 1.4 m he overshot)


def guardian_wall():
    """13.4 m of wall, 2.4 m thick, its front y = 0 (toward the bridge), its back toward the court. Left of the
    gate the end has fallen to 3.85 m and is the second step of the climb (the first is the pier's block in front
    of it); a step of 2.15 m leads on up to the walk at 6 m. Over the gate the walk is breached 3.2 m wide and
    0.7 m deep (its sides steep enough to count as walls): a jump, and whoever falls in climbs out. The right half has no parapet toward the court: from
    there he drops 6 m into it, or steps down by what is left of the stair (4.5, 3.0 and 1.5 m)."""
    pc = Piece("SM_FK_GuardianWall")
    rng = random.Random(37)
    h, t = GW_HALF, GW_THICK
    hw, zs, rise = GW_ARCH
    b0, b1, inset, bz = GW_BREACH
    breach = ((-1, b0, b0 + inset), (1, b1, b1 - inset))          # side, its edge at the walk, at the floor
    for pl in (FRONT, Plane((0, t, 0), (1, 0, 0), (0, -1, 0))):
        for x0, x1, top in ((-h, GW_STEP, GW_TIER), (GW_STEP, -hw, GW_WALK), (hw, h, GW_WALK)):
            pc.layers(pl, x0, x1, [(0.0, 1.0, ROUGH), (1.0, top, WALL)])
        pc.arch_top(pl, 0.0, hw, zs, rise, bz, WALL)
        for side, edge, floor in breach:
            a, b = sorted((side * hw, edge))
            pc.rect(pl, a, b, bz, GW_WALK, WALL)
            pc.face([pl(edge, bz), pl(floor, bz), pl(edge, GW_WALK)], WALL, pl.out)
    pc.soffit(FRONT, 0.0, hw, zs, rise, 0.0, t, TRIM)
    for side in (-1, 1):
        x = side * hw
        pc.face([(x, 0, 0), (x, t, 0), (x, t, zs), (x, 0, zs)], TRIM, (-side, 0, 0))
        top = GW_TIER if side < 0 else GW_WALK
        pc.face([(side * h, 0, 0), (side * h, t, 0), (side * h, t, top), (side * h, 0, top)], WALL, (side, 0, 0))
    pc.face([(-h, 0, GW_TIER), (GW_STEP, 0, GW_TIER), (GW_STEP, t, GW_TIER), (-h, t, GW_TIER)], ROUGH, (0, 0, 1))
    pc.face([(GW_STEP, 0, GW_TIER), (GW_STEP, t, GW_TIER), (GW_STEP, t, GW_WALK), (GW_STEP, 0, GW_WALK)], ROUGH, (-1, 0, 0))
    for x0, x1 in ((GW_STEP, b0), (b1, h)):
        pc.face([(x0, 0, GW_WALK), (x1, 0, GW_WALK), (x1, t, GW_WALK), (x0, t, GW_WALK)], SLATE, (0, 0, 1))
    pc.face([(b0 + inset, 0, bz), (b1 - inset, 0, bz), (b1 - inset, t, bz), (b0 + inset, t, bz)], ROUGH, (0, 0, 1))
    for side, edge, floor in breach:
        pc.face([(floor, 0, bz), (edge, 0, GW_WALK), (edge, t, GW_WALK), (floor, t, bz)], ROUGH, (-side, 0, 0.2))

    def battlement(x0, x1, y0, y1):              # a low wall with merlons on it
        pc.box((x0, y0, GW_WALK), (x1, y1, GW_WALK + 0.45), TRIM, skip="-z")
        x = x0 + 0.25
        while x + 1.0 <= x1 - 0.2:
            pc.box((x, y0, GW_WALK + 0.45), (x + 1.0, y1, GW_WALK + 1.0), TRIM, skip="-z")
            x += 1.6
    battlement(GW_STEP + 0.8, b0, 0.0, 0.4)      # toward the bridge; the first 80 cm stay open: where he climbs on
    battlement(b1, h, 0.0, 0.4)
    pc.box((GW_STEP, t - 0.3, GW_WALK), (b0, t, GW_WALK + 1.0), TRIM, skip="-z")       # toward the court, left half only
    for bx, by, s in ((-6.3, 1.9, 0.28), (-6.2, 1.1, 0.2), (-5.9, 2.1, 0.16)):          # stones left on the broken end
        pc.hull([(bx - s, by - s * 0.8, GW_TIER), (bx + s, by - s * 0.8, GW_TIER), (bx + s, by + s * 0.8, GW_TIER),
                 (bx - s, by + s * 0.8, GW_TIER), (bx - s, by - s * 0.8, GW_TIER + s * 1.2), (bx + s, by - s * 0.8, GW_TIER + s * 1.2),
                 (bx + s, by + s * 0.8, GW_TIER + s * 1.2), (bx - s, by + s * 0.8, GW_TIER + s * 1.2)], TRIM, 0.03, rng)
    sx0, sx1, sd, sh = GW_STAIR
    for k in range(3):
        pc.box((sx0, t + sd * k, 0.0), (sx1, t + sd * (k + 1), sh * (3 - k)), ROUGH, mats={"+z": SLATE}, skip="-z -y")
    # the right end of the walk: what is left of the turret's wall, too high to vault (1.5 m), so a run along the
    # walk ends against it and not in the gorge
    pc.box((h - 0.5, 0.4, GW_WALK), (h, t, GW_WALK + 1.5), TRIM, skip="-z")
    return pc


def pylon(name, broken, seed=3):
    """One of the two square towers at the head of the bridge, 3 m x 3 m. Whole: 8.6 m and a slate cap. Broken: 6.2 m, ragged."""
    pc = Piece(name)
    rng = random.Random(seed)
    top = 6.2 if broken else 8.6
    for spec in FOUR_SIDES(1.5):
        pl = Plane(*spec)
        pc.rect(pl, -1.5, 1.5, 0.0, 1.0, ROUGH)
        pc.opening(pl, -1.5, 1.5, 1.0, top, cx=0, hw=0.5, sill=2.2, zs=4.0, rise=1.0, depth=0.3, wall=WALL, back=ROUGH,
                   surround=0.14)
    if broken:
        pc.face([(-1.5, -1.5, top), (1.5, -1.5, top), (1.5, 1.5, top), (-1.5, 1.5, top)], ROUGH, (0, 0, 1))
        for bx, by in ((-1.1, -1.2), (0.0, -1.2), (1.1, -1.15), (1.2, 0.0), (1.15, 1.1), (-0.2, 1.2), (-1.2, 0.9)):
            hgt, s = rng.uniform(0.25, 1.5), rng.uniform(0.28, 0.4)
            pc.hull([(bx - s, by - s * 0.7, top), (bx + s, by - s * 0.7, top), (bx + s, by + s * 0.7, top), (bx - s, by + s * 0.7, top),
                     (bx - s, by - s * 0.7, top + hgt), (bx + s, by - s * 0.7, top + hgt * rng.uniform(0.6, 1.0)),
                     (bx + s, by + s * 0.7, top + hgt * rng.uniform(0.6, 1.0)), (bx - s, by + s * 0.7, top + hgt)], WALL)
        return pc
    pc.box((-1.7, -1.7, top), (1.7, 1.7, top + 0.5), TRIM)
    pyramid(pc, 0.0, 0.0, 1.6, top + 0.5, 3.4)
    pc.lathe([(0.12, top + 3.7), (0.2, top + 3.95), (0.08, top + 4.2), (0.0, top + 4.9)], METAL, 8)
    return pc


def barricade():
    """The defenders' last barricade: big stones in two courses, 4 m long, 60 cm thick, its top level at 100 cm
    (the height and depth the hero vaults)."""
    pc = Piece("SM_FK_Barricade_400")
    rng = random.Random(17)
    t = 0.3

    def j():
        return rng.uniform(-0.03, 0.03)
    # the stones touch (they overlap by 4 mm): an open joint would let the game's search for the top of the wall
    # fall through it, and the hero would run into the wall instead of vaulting it. The joints show by the stones'
    # faces standing a little in or out; the tops of the upper course differ by millimetres so none flickers.
    for z0, z1, joints in ((0.0, 0.5, (-2.0, -0.7, 0.75, 2.0)), (0.5, 1.0, (-2.0, -1.3, 0.1, 1.25, 2.0))):
        for x0, x1 in zip(joints, joints[1:]):
            a, b = x0 - 0.002, x1 + 0.002
            top = z1 - (rng.uniform(0.0, 0.006) if z1 > 0.9 else 0.0)
            pc.hull([(a, -t + j(), z0), (b, -t + j(), z0), (b, t + j(), z0), (a, t + j(), z0),
                     (a, -t + j(), top), (b, -t + j(), top), (b, t + j(), top), (a, t + j(), top)], ROUGH)
    return pc


def stakes():
    """Five sharpened stakes set in a beam, leaning toward -y: the barricade's teeth."""
    pc = Piece("SM_FK_Stakes")
    rng = random.Random(23)
    pc.box((-1.0, -0.12, 0.0), (1.0, 0.12, 0.22), WOOD, skip="-z")
    for k in range(5):
        x = -0.8 + 0.4 * k
        strut(pc, (x, 0.0, 0.1), (x + rng.uniform(-0.06, 0.06), -rng.uniform(0.75, 1.0), 1.25 + rng.uniform(-0.1, 0.15)),
              0.06, WOOD, 0.012)
    return pc


# ====================================================================== 5. the city
def house(name, w, floors, seed, ground=4.0, storey=3.3, depth=10.0):
    """A town house: a stone ground floor with a pointed door and one window, upper floors that lean out over
    the street on a beam, a steep gable to the street, a slate roof. Its front is y = 0, `w` metres wide."""
    pc = Piece(name)
    rng = random.Random(seed)
    hw_, f, jut = w / 2.0, FRONT, 0.35
    door = rng.choice((-1, 1)) * (hw_ - 1.7)
    lo, hi = sorted((door, -door))
    for x0, x1, cx in ((-hw_, 0.0, lo), (0.0, hw_, hi)):
        if cx == door:
            pc.opening(f, x0, x1, 0.0, ground, cx=cx, hw=0.75, sill=0.0, zs=2.0, rise=1.0, depth=0.35, wall=ROUGH,
                       back=DOOR, surround=0.14)
        else:
            pc.opening(f, x0, x1, 0.0, ground, cx=cx, hw=0.65, sill=1.2, zs=2.2, rise=0.85, depth=0.3, wall=ROUGH,
                       back=GLASS, surround=0.12)
    up = Plane((0, -jut, 0), (1, 0, 0), (0, 1, 0))
    pc.face([(-hw_, -jut, ground), (hw_, -jut, ground), (hw_, 0, ground), (-hw_, 0, ground)], WOOD, (0, 0, -1))
    z = ground
    bays = max(2, int(w / 2.7))
    for _ in range(floors):
        pc.box((-hw_ - 0.05, -jut - 0.12, z - 0.15), (hw_ + 0.05, 0.0, z + 0.15), WOOD, skip="+y")
        for b in range(bays):
            x0 = -hw_ + b * w / bays
            pc.opening(up, x0, x0 + w / bays, z + 0.15, z + storey, cx=x0 + w / bays / 2, hw=0.42, sill=z + 1.0,
                       zs=z + 1.9, rise=0.62, depth=0.2, wall=WALL, back=GLASS, surround=0.1, n=4)
        z += storey
    eaves, ridge = z, z + w * 0.72
    pc.face([(-hw_, -jut, eaves), (hw_, -jut, eaves), (0, -jut, ridge)], WALL, (0, -1, 0))
    relief(pc, up, lancet(0.0, eaves + 1.0, 0.32, 2.2), 0.04, GLASS)
    for side in (-1, 1):
        pc.face([(side * (hw_ + 0.35), -jut - 0.45, eaves - 0.25), (0, -jut - 0.45, ridge + 0.08), (0, depth, ridge + 0.08),
                 (side * (hw_ + 0.35), depth, eaves - 0.25)], ROOF, (side, 0, 1))
        spl = Plane((side * hw_, 0, 0), (0, 1, 0), (-side, 0, 0))
        pc.rect(spl, 0.0, depth, 0.0, ground, ROUGH)
        pc.rect(spl, -jut, depth, ground, eaves, WALL)
    back = Plane((0, depth, 0), (1, 0, 0), (0, -1, 0))
    pc.rect(back, -hw_, hw_, 0.0, eaves, WALL)
    pc.face([(-hw_, depth, eaves), (hw_, depth, eaves), (0, depth, ridge)], WALL, (0, 1, 0))
    cx = rng.choice((-1, 1)) * hw_ * 0.45
    pc.box((cx - 0.45, depth * 0.5, eaves), (cx + 0.45, depth * 0.5 + 0.9, ridge + 1.1), ROUGH, skip="-z")
    return pc


def skyline(name, seed, count=16, width=140.0, depth=50.0):
    """A stretch of the city seen from far off: roofs, gables and a few towers in one piece, 140 m wide. No collision."""
    pc = Piece(name, collision="none")
    rng = random.Random(seed)
    for _ in range(count):
        x, y = rng.uniform(-width / 2, width / 2), rng.uniform(0.0, depth)
        if rng.random() < 0.25:
            half, h = rng.uniform(3.0, 5.0), rng.uniform(30.0, 55.0)
            pc.box((x - half, y - half, 0.0), (x + half, y + half, h), WALL, skip="-z +z")
            pyramid(pc, x, y, half * 1.12, h, rng.uniform(14.0, 26.0))
        else:
            w, d, h = rng.uniform(9.0, 18.0), rng.uniform(10.0, 20.0), rng.uniform(11.0, 26.0)
            gabled(pc, x - w / 2, x + w / 2, y - d / 2, y + d / 2, h, rng.uniform(0.9, 1.5), rng.random() < 0.5)
    return pc


def cathedral():
    """The cathedral on the city's hill, seen from the bridge: a nave 96 m long and 64 m to its ridge, twin west
    towers with spires to 132 m, a spire over the crossing. Its rose window and the tall windows of the nave
    still hold a cold light. Its west front is y = 0. No collision: nobody gets near it in this chapter."""
    pc = Piece("SM_FK_Cathedral", collision="none")
    gabled(pc, -14.0, 14.0, 2.0, 96.0, 46.0, 1.3, False)
    gabled(pc, -30.0, 30.0, 58.0, 72.0, 46.0, 2.6, True)                        # the transept
    west = Plane((0, 2, 0), (1, 0, 0), (0, 1, 0))
    rose = [(7.0 * math.cos(2 * math.pi * k / 20), 38.0 + 7.0 * math.sin(2 * math.pi * k / 20)) for k in range(20)]
    relief(pc, west, [(s * 1.14, 38.0 + (z - 38.0) * 1.14) for s, z in rose], 0.3, TRIM)
    relief(pc, west, rose, 0.45, GLOW)
    for x, hw, h in ((-7.5, 2.2, 11.0), (0.0, 3.0, 15.0), (7.5, 2.2, 11.0)):     # the three doors
        relief(pc, west, lancet(x, 0.0, hw, h), 0.2, GLASS)
    for side in (-1, 1):
        x0, x1 = sorted((side * 14.0, side * 24.0))
        pc.box((x0, 14.0, 0.0), (x1, 92.0, 22.0), WALL, skip="-z")              # the aisle
        nave = Plane((side * 14.0, 0, 0), (0, 1, 0), (-side, 0, 0))
        aisle = Plane((side * 24.0, 0, 0), (0, 1, 0), (-side, 0, 0))
        for k in range(9):
            y = 18.0 + 8.6 * k
            if not 56.0 < y < 74.0:
                relief(pc, nave, lancet(y, 25.0, 1.5, 16.0), 0.15, GLOW)
            relief(pc, aisle, lancet(y, 5.0, 1.3, 12.0), 0.15, GLASS)
        tx = side * 19.0                                                          # a west tower
        pc.box((tx - 7.0, 0.0, 0.0), (tx + 7.0, 14.0, 80.0), WALL, skip="-z")
        front = Plane((tx, 0, 0), (1, 0, 0), (0, 1, 0))
        relief(pc, front, lancet(0.0, 54.0, 2.0, 20.0), 0.2, GLASS)
        relief(pc, front, lancet(0.0, 12.0, 1.6, 26.0), 0.2, GLASS)
        pc.lathe([(8.0, 80.0), (0.0, 132.0)], ROOF, 8, tx, 7.0, smooth=False)
        for cx, cy in ((tx - 6.2, 0.8), (tx + 6.2, 0.8), (tx - 6.2, 13.2), (tx + 6.2, 13.2)):
            pc.box((cx - 0.9, cy - 0.9, 80.0), (cx + 0.9, cy + 0.9, 84.0), TRIM, skip="-z +z")
            pyramid(pc, cx, cy, 1.0, 84.0, 9.0)
    pc.lathe([(5.0, 62.0), (4.2, 70.0), (0.0, 118.0)], ROOF, 8, 0.0, 65.0, smooth=False)
    return pc


# ====================================================================== 6. rain and sky
def rain_shell():
    """Four upright tubes around the camera that the rain is drawn on, 16 m tall. Unreal keeps the shell where the
    camera is and lets streaks run down it. U: several times round each tube; V: 0 at the bottom, 1 at the top."""
    pc = Piece("SM_FK_RainShell", collision="none")
    segs = 24
    for radius, around in ((2.4, 3), (5.0, 5), (9.0, 8), (15.0, 12)):
        rows, uvs = [], []
        for z, v in ((-7.0, 0.0), (9.0, 1.0)):
            rows.append([(radius * math.cos(2 * math.pi * k / segs), radius * math.sin(2 * math.pi * k / segs), z)
                         for k in range(segs + 1)])
            uvs.append([(around * k / segs, v) for k in range(segs + 1)])
        pc.surf(rows, RAIN, toward=(0.0, 0.0, 1.0), uvs=uvs)
    return pc


def sky_dome():
    """The sky: the inside of a ball of 1 m radius from SKY_LOW degrees under the horizon up to the zenith (Unreal
    scales it to kilometres). U runs once round, clockwise seen from above; V from 0 at the lower edge to 1 at
    the zenith: the same way T_FK_NightSky.exr is laid out."""
    pc = Piece("SM_FK_SkyDome", collision="none")
    cols, step = 48, 6.0
    rows, uvs = [], []
    for j in range(int((90.0 - SKY_LOW) / step) + 1):
        el = SKY_LOW + step * j
        e = math.radians(el)
        rows.append([(math.cos(e) * math.cos(-2 * math.pi * k / cols), math.cos(e) * math.sin(-2 * math.pi * k / cols),
                      math.sin(e)) for k in range(cols + 1)])
        uvs.append([(k / cols, (el - SKY_LOW) / (90.0 - SKY_LOW)) for k in range(cols + 1)])
    pc.surf(rows, SKY, toward=(0.0, 0.0, 0.3), uvs=uvs)
    return pc


def build_kit():
    def renamed(pc, name):
        pc.name = name
        return pc
    return [
        deck_span("SM_FK_Deck_1600"), deck_span("SM_FK_Deck_Broken_1600", GAP), deck_break_a(), deck_break_b(),
        pier_buttress(), parapet(), parapet_broken(),
        statue(), statue_stump(), statue_fallen(), pedestal(), cresset(), wall_torch(), banner_pole(),
        banner("SM_FK_Banner", False, 41), banner("SM_FK_Banner_Torn", True, 42),
        gatehouse(), gate_tower(), portcullis(), gate_leaf(), city_wall(), bastion(), guard_wall(),
        guard_wall("SM_FK_GuardWall_1600", 8.0, 10), guardian_wall(),
        cliff("SM_FK_Cliff_3200", 61), cliff("SM_FK_Crag_3200", 62, crag=4.0),
        pylon("SM_FK_Pylon", False), pylon("SM_FK_Pylon_Broken", True), barricade(), stakes(),
        kit.floor_slab("SM_FK_Ground_1600", 8.0, 1.0, COBBLE, ROUGH),
        renamed(kit.rubble_pile(), "SM_FK_Rubble_Pile"), renamed(kit.fallen_block(), "SM_FK_Block_Fallen"),
        house("SM_FK_House_A", 8.0, 2, 71), house("SM_FK_House_B", 10.0, 3, 72), house("SM_FK_House_C", 9.0, 2, 73),
        skyline("SM_FK_Skyline_A", 81), skyline("SM_FK_Skyline_B", 82), skyline("SM_FK_Skyline_C", 83, count=20),
        cathedral(), rain_shell(), sky_dome(),
    ]


# ====================================================================== 7. textures
def make_banner(w=1024, h=2048):
    """The banner's colours, 1.2 m x 3 m: crimson cloth; the royal mark (ring, crescent, blade, rays) and a border
    line in bone-white paint that has flaked; soot and rain stains toward the ragged end."""
    width_m, length_m = 1.2, 3.0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    X = (xx + 0.5) / w * width_m - width_m / 2            # metres from the banner's middle line
    Y = (yy + 0.5) / h * length_m                          # metres down from the rod

    def fill(sdf, soft=0.004):                             # 1 inside a shape, 0 outside, a soft edge
        return 1.0 - kit.sstep(-soft, soft, sdf)
    cx, cy, r = 0.0, 1.0, 0.30
    d = np.hypot(X - cx, Y - cy)
    ring = fill(np.abs(d - r * 0.92) - r * 0.08)
    th = math.radians(35.0)
    ox, oy = 0.24 * r * math.cos(th), -0.24 * r * math.sin(th)       # the picture's Y runs down
    lune = fill(np.maximum(d - 0.60 * r, 0.50 * r - np.hypot(X - cx - ox, Y - cy - oy)))
    top, wide_at, tip, half = cy + r * 0.84, cy + r * 1.25, cy + r * 2.75, 0.16 * r
    taper = np.clip(np.minimum((Y - top) / (wide_at - top), (tip - Y) / (tip - wide_at)), 0.0, 1.0)
    blade = fill(np.abs(X - cx) - half * taper, 0.003) * ((Y > top) & (Y < tip))
    ang = np.arctan2(-(Y - cy), X - cx)
    rays = np.zeros_like(X)
    for k in range(12):
        if k == 9:                                          # straight down: the blade hangs there
            continue
        r0, r1 = r * 1.14, r * (1.62 if k % 2 == 0 else 1.38)
        da = np.abs((ang - math.radians(30.0 * k) + math.pi) % (2 * math.pi) - math.pi)
        across, along = d * np.sin(np.minimum(da, math.pi / 2)), d * np.cos(da)
        t = np.clip((along - r0) / (r1 - r0), 0.0, 1.0)
        rays = np.maximum(rays, fill(across - 0.022 * (1.0 - t) - 0.002) * ((along > r0) & (along < r1)))
    edge = np.minimum(width_m / 2 - np.abs(X), Y)
    border = fill(np.abs(edge - 0.07) - 0.012)
    paint = np.clip(ring + lune + blade + rays + 0.8 * border, 0.0, 1.0)

    n_low, n_mid, n_fine = kit.tile_noise((h, w), 91, 2.8), kit.tile_noise((h, w), 92, 1.9), kit.tile_noise((h, w), 93, 0.9)
    runs = np.repeat(kit.tile_noise((h // 32, w), 94, 2.2), 32, axis=0)          # stains that ran down the cloth
    crimson = np.array((0.36, 0.045, 0.055), np.float32)
    bone = np.array((0.74, 0.70, 0.62), np.float32)
    col = crimson[None, None, :] * (0.72 + 0.4 * n_low[..., None]) * (0.9 + 0.2 * n_fine[..., None])
    paint *= np.clip((n_mid - 0.26) * 3.0, 0.0, 1.0) * (0.55 + 0.45 * n_low)      # flaked and faded
    col = col * (1.0 - paint[..., None]) + bone[None, None, :] * (0.8 + 0.25 * n_fine[..., None]) * paint[..., None]
    grime = 1.0 - 0.5 * kit.sstep(0.45, 1.0, Y / length_m) * (0.5 + 0.5 * runs) - 0.22 * kit.sstep(0.62, 0.8, runs)
    kit.save_png("T_FK_Banner", col * np.clip(grime, 0.25, 1.0)[..., None])


def make_rain(w=512, h=1024):
    """Rain streaks, tileable: red = one layer of longer streaks, green = a second layer of shorter ones, blue =
    soft cloud to thin the rain in gusts. One picture is laid 5 to 8 m round the camera and 8 m high."""
    out = np.zeros((h, w, 3), np.float32)
    rng = np.random.default_rng(7)
    for channel, count, (short, long) in ((0, 520, (40, 95)), (1, 760, (22, 60))):
        layer = np.zeros((h, w), np.float32)
        for _ in range(count):
            x, y, length = int(rng.integers(0, w)), int(rng.integers(0, h)), int(rng.integers(short, long))
            rows = (y + np.arange(length)) % h
            shape = np.sin(np.linspace(0.0, math.pi, length)) ** 0.6 * float(rng.uniform(0.35, 1.0))
            layer[rows, x] = np.maximum(layer[rows, x], shape)
            layer[rows, (x + 1) % w] = np.maximum(layer[rows, (x + 1) % w], shape * 0.45)
        out[..., channel] = layer
    out[..., 2] = kit.tile_noise((h, w), 55, 2.4)
    kit.save_png("T_FK_Rain", out)


def make_puddles(n=512):
    """Where rain water stands on the ground, tileable: red = broad pools, green = finer, blue = finest."""
    kit.save_png("T_FK_Puddles", np.stack([kit.tile_noise((n, n), 31, 3.0), kit.tile_noise((n, n), 32, 2.0),
                                           kit.tile_noise((n, n), 33, 1.2)], axis=2))


def read_sky():
    """The photographed night sky, from SKY_LOW degrees up: (pixels, row 0 = lowest), and what the level needs to
    know about it: where its moon stands and how bright and what colour it is."""
    source = os.path.join(kit.PH_DIR, "HDRIs", SKY_ASSET, SKY_ASSET + "_4k.hdr")
    if not os.path.isfile(source):
        raise RuntimeError(f"missing {source}: run Tools/download_polyhaven.py")
    image = bpy.data.images.load(source)
    w, h = image.size
    px = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(px)
    bpy.data.images.remove(image)
    sky = px.reshape(h, w, 4)[int(round((SKY_LOW + 90.0) / 180.0 * h)):, :, :3]
    rows = sky.shape[0]
    lum = sky @ np.array((0.2126, 0.7152, 0.0722), np.float32)
    el = SKY_LOW + (np.arange(rows) + 0.5) / rows * (90.0 - SKY_LOW)
    b = 16                                           # the moon = the brightest patch, not one hot pixel
    blocks = lum[:rows // b * b, :w // b * b].reshape(rows // b, b, w // b, b).mean(axis=(1, 3))
    blocks[el[b // 2::b][:rows // b] < 8.0] = 0.0    # not the glow along the horizon
    j, k = np.unravel_index(int(np.argmax(blocks)), blocks.shape)
    moon_el, moon_u = float(el[j * b + b // 2]), (k * b + b / 2.0) / w
    az = math.radians(MOON_AZIMUTH)
    e = math.radians(moon_el)
    info = {
        "source": f"Art/Environment/PolyHaven/HDRIs/{SKY_ASSET}/{SKY_ASSET}_4k.hdr",
        "texture": "Art/Environment/FallenKingdom/T_FK_NightSky.exr",
        "dome": "SM_FK_SkyDome",
        "lowest_deg": SKY_LOW,
        "moon_elevation_deg": round(moon_el, 2),
        "moon_azimuth_deg": MOON_AZIMUTH,
        # Unreal axes: from the stage toward the moon
        "moon_direction": [round(math.cos(e) * math.cos(az), 5), round(-math.cos(e) * math.sin(az), 5), round(math.sin(e), 5)],
        # the dome's U runs clockwise from its own +x: turn it (counter-clockwise, Blender) by this to put the moon there
        "dome_turn_deg": round((MOON_AZIMUTH + 360.0 * moon_u) % 360.0, 3),
        "moon_patch": [round(float(v), 4) for v in sky[j * b:(j + 1) * b, k * b:(k + 1) * b].mean(axis=(0, 1))],
        "mean_colour": [round(float(v), 5) for v in sky[el > 10.0].mean(axis=(0, 1))],
        "horizon_colour": [round(float(v), 5) for v in sky[(el > 0.0) & (el < 6.0)].mean(axis=(0, 1))],
        "note": "radiance as photographed (linear); the level script scales it to the night it wants",
    }
    return sky, info


def write_sky(sky):
    """Saves the sky as a 16-bit EXR and checks that the file holds the same light as the photograph."""
    rows, w = sky.shape[:2]
    image = bpy.data.images.new("T_FK_NightSky", w, rows, alpha=False, float_buffer=True)
    image.pixels.foreach_set(np.concatenate([sky, np.ones((rows, w, 1), np.float32)], axis=2).ravel())
    scene = bpy.context.scene
    settings = scene.render.image_settings
    if hasattr(settings, "media_type"):
        settings.media_type = "IMAGE"
    settings.file_format = "OPEN_EXR"
    settings.color_mode = "RGB"
    settings.color_depth = "16"
    settings.exr_codec = "ZIP"
    path = os.path.join(OUT_DIR, "T_FK_NightSky.exr")
    image.save_render(path, scene=scene)
    bpy.data.images.remove(image)
    check = bpy.data.images.load(path)
    back = np.empty(w * rows * 4, np.float32)
    check.pixels.foreach_get(back)
    bpy.data.images.remove(check)
    was, now = float(sky.mean()), float(back.reshape(rows, w, 4)[..., :3].mean())
    if abs(now - was) > 0.02 * was:
        raise RuntimeError(f"the saved sky is not the photograph: mean {now:.5f} instead of {was:.5f}")
    log(f"sky: {w} x {rows}, {os.path.getsize(path) / 1e6:.1f} MB, mean light {was:.4f} (file {now:.4f})")


# ====================================================================== 8. the layout
BROKEN_SPAN = 2            # which of the six spans has lost its crown (0 = the first): the hole is at x 38.3..41.7
BREAK_A_SPAN, BREAK_B_SPAN = 4, 5      # the two great breaks: x 67.7..76.3 and x 82.2..92.4
BARRICADE_X = 33.2
GUARDIAN_X = 96.0          # the front of the Guardian Wall


class Stage(kit.Layout):
    def fire(self, name, x, y, z, size, candela, radius_cm):
        """A flame (the forecourt's fire shape) with its foot at z, and its light."""
        self.put(FLAME, x, y, z, 0.0, (1.27 * size, 1.27 * size, 1.2 * size), "Flames")
        self.light(name, x, y, z + 0.5 * size, candela, radius_cm, candela * 2.4)

    def cresset(self, x, y, z=0.0, lit=True, scale=1.0):
        self.put("SM_FK_Cresset", x, y, z, 0.0, scale, "Fires")
        if lit:
            big = scale > 1.2
            self.fire("Cresset", x, y, z + 2.1 * scale, scale, 900 if big else 420, 3600 if big else 2400)

    def torch(self, x, y, z, turn):
        """A wall torch; turn 0: the wall is on its +y side."""
        self.put("SM_FK_WallTorch", x, y, z, turn, 1.0, "Fires")
        a = math.radians(turn)
        fx, fy = x + 0.45 * math.sin(a), y - 0.45 * math.cos(a)
        self.fire("Torch", fx, fy, z + 0.1, 0.62, 240, 1600)


def build_layout(sky):
    lay = Stage()
    put = lay.put

    # ---- the road on this side of the chasm: cobbles, rock to both sides and behind (a rockfall closes it)
    for x in (-8, -24, -40):
        for y in (-16, 0, 16):
            put("SM_FK_Ground_1600", x, y, 0, group="Road")
    put("SM_FK_Cliff_3200", 0.4, 0, 0, 90, group="Chasm")                    # the rock the bridge lands on
    for y in (27, 59, 91, 123):                                              # the chasm's near wall, rising over the road
        put("SM_FK_Crag_3200", 0.2, y, 14, 90, group="Chasm")
        put("SM_FK_Crag_3200", 0.2, -y, 14, 90, group="Chasm")
    for x in (-16, -48):
        put("SM_FK_Crag_3200", x, 13, 14, 0, group="Road")
        put("SM_FK_Crag_3200", x, -13, 16, 180, group="Road")
    put("SM_FK_Crag_3200", -46, 0, 17, 90, group="Road")
    for x, y, z, turn, s in ((-38.0, 2.5, -0.4, 30, 4.2), (-36.5, -4.5, -0.5, 140, 3.4), (-39.5, 7.5, -0.3, 250, 3.0),
                             (-34.0, -0.5, -0.3, 80, 1.8)):
        lay.prop("boulder_01", x, y, z, turn, s, "the rockfall that closed the road behind him")
    lay.prop("namaqualand_boulder_02", -31.5, 5.5, -0.2, 20, 2.0, "the rockfall that closed the road behind him")
    put("SM_FK_Pylon", -2.2, 6.6, 0, group="Road")                           # the towers at the bridge's head
    put("SM_FK_Pylon_Broken", -2.2, -6.6, 0, group="Road")
    lay.cresset(-5.2, 4.4)
    lay.cresset(-5.4, -4.6, lit=False)
    put("SM_FK_Rubble_Pile", -4.0, -8.8, 0, 40, 0.8, "Ruin")
    for x, y, turn, s in ((-1.2, -4.2, 20, 1.0), (-6.5, -6.4, 70, 1.3), (-9.5, 7.6, -30, 1.1)):
        put("SM_FK_Block_Fallen", x, y, 0, turn, s, "Ruin")

    # ---- the bridge: six spans, x 0..96. Span 2 has lost its crown (sequence 1), spans 4 and 5 most of their road
    # (sequence 2); y is to the LEFT here (the layout file is written with Y to the right).
    decks = {BROKEN_SPAN: "SM_FK_Deck_Broken_1600", BREAK_A_SPAN: "SM_FK_Deck_BreakA_1600", BREAK_B_SPAN: "SM_FK_Deck_BreakB_1600"}
    for k in range(6):
        put(decks.get(k, "SM_FK_Deck_1600"), 8 + 16 * k, 0, 0, group="Bridge")
    for k in range(7):
        put("SM_FK_PierButtress", 16 * k, -5.0, 0, 0, group="Bridge")
        put("SM_FK_PierButtress", 16 * k, 5.0, 0, 180, group="Bridge")
    # Parapets: (span, run, side) -> the turn of a broken run, or None where nothing stands (side 1 = left).
    # A broken run is whole at one end and gone beyond its middle, so nothing hangs over a break.
    broken = {(BROKEN_SPAN, 1, 1): 0, (BROKEN_SPAN, 1, -1): 0, (BROKEN_SPAN, 2, 1): 180, (BROKEN_SPAN, 2, -1): 180,
              (BREAK_A_SPAN, 0, -1): 0, (BREAK_A_SPAN, 1, -1): None, (BREAK_A_SPAN, 2, -1): None, (BREAK_A_SPAN, 3, -1): 180,
              (BREAK_B_SPAN, 0, 1): None, (BREAK_B_SPAN, 1, 1): None, (BREAK_B_SPAN, 2, 1): None, (BREAK_B_SPAN, 3, 1): 180}
    for j in range(4):                                # where a side wall of the barbican stands there is no parapet
        broken[(BREAK_A_SPAN, j, 1)] = None
        broken[(BREAK_B_SPAN, j, -1)] = None
    for k in range(6):
        for j in range(4):
            x = 16 * k + 1.3 + 3.35 * (j + 0.5)
            for side in (-1, 1):
                if (k, j, side) not in broken:
                    put("SM_FK_Parapet_335", x, side * 4.7, 0, group="Bridge")
                elif broken[(k, j, side)] is not None:
                    put("SM_FK_Parapet_Broken", x, side * 4.7, 0, broken[(k, j, side)], group="Bridge")
    on_piers = {0: ("fire", "fire"), 16: ("statue", "statue"), 32: ("fire", "dead"), 48: ("stump", "statue"),
                64: (None, "fire"), 80: (None, None), 96: (None, None)}
    for x, kinds in on_piers.items():                 # left and right; the statues half face whoever comes
        for kind, y, turn in zip(kinds, (5.425, -5.425), (-30.0, -150.0)):
            if kind in ("fire", "dead"):
                lay.cresset(x, y, PLINTH_TOP, lit=kind == "fire")
            elif kind:
                put("SM_FK_Statue" if kind == "statue" else "SM_FK_Statue_Stump", x, y, PLINTH_TOP, turn, 1.0, "Statues")
    put("SM_FK_Statue_Fallen", 45.6, 2.9, 0, 65, 1.0, "Statues")             # the top of the statue at x 48
    put("SM_FK_Rubble_Pile", 46.8, 3.6, 0, 10, 0.45, "Ruin")
    for x, y, turn, s in ((43.6, 3.7, 15, 0.8), (47.8, 2.4, 60, 0.6), (65.2, -3.5, 30, 0.7), (78.9, 3.2, 75, 0.8),
                          (63.4, 3.4, 5, 0.5), (94.3, -1.2, 20, 0.6)):
        put("SM_FK_Block_Fallen", x, y, 0, turn, s, "Ruin")
    banners = ((8, "whole", "whole"), (24, "whole", "torn"), (45.6, None, "torn"), (56, "whole", "whole"))
    for x, left, right in banners:                    # poles at the middle of the spans, the yards over the road
        for kind, side in ((left, 1), (right, -1)):
            put("SM_FK_BannerPole", x, side * 4.2, 0, 180 if side > 0 else 0, group="Banners")
            if kind:
                put("SM_FK_Banner" if kind == "whole" else "SM_FK_Banner_Torn", x, side * 3.25, 6.5, -90, 1.0, "Banners")

    # ---- sequence 1, the fallen barricade: across the road at x 33.2, 100 cm high, 60 cm thick (a vault), and
    # 5 m beyond it the hole where span 2 lost its crown (3.4 to 4.1 m: a running jump)
    # one whole piece across the middle of the road (no joint where he runs), a shorter one to each side
    put("SM_FK_Barricade_400", BARRICADE_X, 0.0, 0, 90, group="Barricade")
    for side in (-1, 1):
        put("SM_FK_Barricade_400", BARRICADE_X + 0.04 * side, side * 3.19, 0, 90 + 180 * (side > 0), (0.6, 1.0, 1.0), group="Barricade")
    for side in (-1, 1):
        put("SM_FK_Rubble_Pile", BARRICADE_X + 0.1, side * 4.25, 0, 30 * side, 0.42, "Barricade")
        put("SM_FK_Stakes", BARRICADE_X - 0.9, side * 3.3, 0, -90, 1.0, "Barricade")

    # ---- sequence 2, the collapsing bridge: the barbican's side walls still stand on what is left of spans 4
    # (left) and 5 (right): flat dressed stone to run along. Their torches hang above his reach.
    put("SM_FK_GuardWall_1600", 16 * BREAK_A_SPAN + 8, DECK_HW - SIDE_WALL, 0, 0, group="Barbican")
    put("SM_FK_GuardWall_1600", 16 * BREAK_B_SPAN + 8, -(DECK_HW - SIDE_WALL), 0, 180, group="Barbican")
    for x in (66.0, 78.0):
        lay.torch(x, DECK_HW - SIDE_WALL, 4.9, 0)
    for x in (82.0, 93.5):
        lay.torch(x, -(DECK_HW - SIDE_WALL), 4.9, 180)

    # ---- sequence 3, the Guardian Wall: the barbican's cross wall at the bridge's end, its gate shut. The way on is
    # over it: the pier's block on the left (1.75 m), the wall's broken end (3.85 m), the walk (6 m), the breach
    # over the gate, and down into the court on the far side.
    put("SM_FK_GuardianWall", GUARDIAN_X, 0, 0, -90, group="Barbican")
    put("SM_FK_Portcullis", GUARDIAN_X + GW_THICK / 2.0, 0, 0, -90, (1.0, 1.0, 0.78), "Barbican")
    for y in (3.5, -3.5):
        lay.torch(GUARDIAN_X, y, 3.4, -90)
    for y in (3.3, -2.9):
        lay.torch(GUARDIAN_X + GW_THICK, y, 3.6, 90)

    # ---- the court before the gates: x 96..112, 44.8 m wide
    put("SM_FK_Bastion", 104, 0, 0, group="Court")
    for side in (-1, 1):
        for j in range(4):
            put("SM_FK_Parapet_335", 96.3, side * (6.6 + 3.35 * (j + 0.5)), 0, 90, group="Court")
            if side > 0:
                put("SM_FK_Parapet_335", 98.6 + 3.35 * (j + 0.5), side * 22.1, 0, group="Court")
        if side < 0:                                  # the right side kept its guard wall: flat stone to run along
            put("SM_FK_GuardWall_1340", 105.3, -21.4, 0, 180, group="Court")
        put("SM_FK_Pedestal_240", 97.4, side * 21.0, 0, group="Court")
        lay.cresset(97.4, side * 21.0, 2.6, scale=1.5)
        put("SM_FK_Pedestal_240", 100.5, side * 9.5, 0, group="Court")       # the two great guardians
        put("SM_FK_Statue", 100.5, side * 9.5, 2.6, -30.0 if side > 0 else -150.0, 1.7, "Statues")
        lay.cresset(110.0, side * 6.4, 0, scale=1.5)
    put("SM_FK_Rubble_Pile", 107.5, -14.5, 0, 80, 1.0, "Ruin")
    for x, y, turn, s in ((105.8, -12.0, 25, 1.2), (109.2, -16.8, -40, 1.0), (102.5, 15.5, 10, 0.9), (108.0, 3.2, 55, 0.6)):
        put("SM_FK_Block_Fallen", x, y, 0, turn, s, "Ruin")

    # ---- the gates
    put("SM_FK_Gatehouse", 112, 0, 0, -90, group="Gate")
    for side in (-1, 1):
        put("SM_FK_GateTower", 116, side * 13.5, 0, group="Gate")
        lay.torch(115.5, side * 3.6, 3.4, 0 if side > 0 else 180)
        lay.torch(121.5, side * 3.6, 3.4, 0 if side > 0 else 180)
    put("SM_FK_Banner", 111.55, 7.3, 13.6, -90, 2.6, "Banners")              # great banners beside the doorway
    put("SM_FK_Banner_Torn", 111.55, -7.3, 13.6, -90, 2.6, "Banners")
    put("SM_FK_Portcullis", 113.9, 0, 5.4, -90, group="Gate")                # stuck half raised
    put("SM_FK_GateLeaf", 117.0, 3.6, 0, -10, group="Gate")                  # one leaf thrown open
    put("SM_FK_GateLeaf", 117.0, -3.6, 0, 65, group="Gate")                  # the other ajar

    # ---- the city wall on its cliff, to both sides of the gates
    for k in range(10):
        y = 27 + 16 * k
        for side in (-1, 1):
            put("SM_FK_CityWall_1600", 113, side * y, 0, -90, group="Wall")
    for y in (67, 131):
        for side in (-1, 1):
            put("SM_FK_GateTower", 116, side * y, 0, 0, 0.8, "Wall")
    for y in (38, 70, 102, 134, 166):
        for side in (-1, 1):
            put("SM_FK_Cliff_3200", 111.8, side * y, 0, -90, group="Chasm")

    # ---- inside: the first street, closed for now where chapter 2 will begin
    for x in (120, 136, 152, 168, 184):
        for y in (-32, -16, 0, 16, 32):
            put("SM_FK_Ground_1600", x, y, 0, group="City")
    for name, x in (("A", 128.2), ("B", 137.2), ("C", 146.7), ("A", 155.2), ("B", 164.2)):
        put("SM_FK_House_" + name, x, 6, 0, 0, group="City")
    for name, x in (("C", 128.7), ("A", 137.2), ("B", 146.2), ("C", 155.7), ("A", 164.2)):
        put("SM_FK_House_" + name, x, -6, 0, 180, group="City")
    for y in (-4.6, 4.6):
        put("SM_FK_House_C", 170.5, y, 0, -90, group="City")
    put("SM_FK_Rubble_Pile", 167.5, 0.5, 0, 0, 1.9, "Ruin")
    put("SM_FK_Rubble_Pile", 165.0, -3.2, 0, 120, 1.2, "Ruin")
    lay.cresset(131.5, 4.9)
    lay.cresset(149.0, -4.9)
    lay.cresset(160.5, 4.9, lit=False)
    for x, y in ((143.5, 5.0), (157.0, -5.0)):
        put("SM_FK_BannerPole", x, y, 0, 180 if y > 0 else 0, group="Banners")
    put("SM_FK_Banner_Torn", 143.5, 4.05, 6.5, -90, 1.0, "Banners")

    # ---- the city beyond, rising to the cathedral's hill
    for name, x, y, z, s in (("A", 196, 78, 3, 1.0), ("B", 196, -74, 3, 1.0), ("C", 205, 0, 5, 1.1),
                             ("C", 262, 150, 10, 1.3), ("A", 268, -10, 12, 1.3), ("B", 262, -170, 10, 1.3),
                             ("B", 345, 95, 20, 1.6), ("C", 350, -90, 22, 1.6), ("A", 356, 250, 18, 1.6)):
        put("SM_FK_Skyline_" + name, x, y, z, -90, s, "Skyline")
    put("SM_FK_Cathedral", 430, -120, 26, -107, 1.0, "Skyline")

    # ---- sky: the dome is turned so that its moon stands MOON_AZIMUTH degrees to the left of the gates
    put("SM_FK_SkyDome", 60, 0, 0, sky["dome_turn_deg"], 3000.0, "Sky")
    return lay


def checkpoints():
    """Where the chapter remembers him (Unreal centimetres). A fall puts him back at the last one he passed; the
    game saves it. box: the half size of the space that counts as passing it."""
    def cp(name, title, x, y, box, yaw=0.0):
        return {"id": name, "title": title, "order": len(out) + 1, "location": [x * 100.0, -y * 100.0, 100.0], "yaw": yaw,
                "box": [box[0] * 100.0, box[1] * 100.0, 300.0]}
    out = []
    out.append(cp("BridgeStart", "The bridge of Vareth", 1.5, 0.0, (0.6, 4.4)))
    out.append(cp("BeforeBreak", "Before the collapsed spans", 62.0, 0.0, (0.6, 4.4)))
    out.append(cp("Barbican", "Between the breaks", 79.0, 0.0, (0.6, 4.4)))
    out.append(cp("Court", "The court of the guardians", 103.6, 0.0, (0.6, 22.0)))
    out.append(cp("Gate", "The gates of Vareth", 110.2, 0.0, (0.6, 6.0)))
    return out


def pilot_route():
    """The test pilot's way through the chapter (vb.Debug.AutoRun 17): points he runs to, one after the other,
    and what he does on arriving ("Jump": the jump key one frame later, with the stick already toward the next
    point). variants: which runs use a point: A the main way (sprint jump and caught edge, wall run on the right,
    wall jump, the drop into the court), B the advanced way (wall run on the left over the first break, the right
    wall run to its end), C the forgiving way (a fall at each break, the jump that falls short onto the bed and
    the climb back, through the breach on foot, the stair down into the court).
    He presses jump by himself where something he can climb has stopped him, and pulls himself up when he hangs.
    Written in Blender's terms here (y to the left), stored in Unreal's."""
    out = []

    def pt(variants, x, y, z=0.0, action="", gait="Sprint", radius=0.6, wait=0.0, strip="", every=2, count=16, note=""):
        out.append({"order": len(out) + 1, "variants": variants, "location": [round(x * 100.0, 1), round(-y * 100.0, 1), round(z * 100.0 + 100.0, 1)],
                    "action": action, "gait": gait, "radius_cm": radius * 100.0, "wait_s": wait, "strip": strip,
                    "strip_every": every, "strip_count": count, "note": note})
    near_a = 16 * BREAK_A_SPAN + 8 - BREAK_A          # 67.7: where the road ends at break A
    far_a = 16 * BREAK_A_SPAN + 8 + BREAK_A           # 76.3: where it begins again
    near_b = 16 * BREAK_B_SPAN + 8 - B_NEAR           # 82.2
    wall = DECK_HW - SIDE_WALL                        # 4.0: the face of a side wall
    gx = GUARDIAN_X + 1.2                             # the middle of the Guardian Wall's thickness
    pt("ABC", 1.5, 0.0, gait="Jog", note="onto the bridge: checkpoint 1")
    pt("ABC", BARRICADE_X - 2.2, 0.0, strip="Seq1", every=3, count=28, note="sequence 1 begins: the barricade is 2 m ahead (he vaults it by running into it)")
    pt("ABC", 37.6, 0.0, action="Jump", note="the hole: a running jump")
    pt("ABC", 47.0, 0.0, note="sequence 1 is behind him")
    pt("ABC", 62.0, 0.0, note="checkpoint 2, before the collapsed spans")

    def wall_run_b(v, tag):
        pt(v, near_b - 0.4, -(wall - 0.8), action="Jump", strip=tag, every=2, count=30, note="break B: jump at the wall on the right, run along it")
        pt(v, near_b + 5.9, -(wall - 0.45), action="Jump", radius=0.3, note="the wall jump")
        pt(v, 94.0, 2.6, note="landed before the Guardian Wall")
    # A: the main way
    pt("A", near_a - 3.2, 0.0, strip="Seq2Jump", every=3, count=30, note="sequence 2 begins")
    # from the last 40 cm of road his hands reach the far edge so high that he swings straight up onto it (measured:
    # 0.98 s in the air, up in 0.38 s); from a metre before the edge he catches it hanging, the case run here
    pt("A", near_a - 1.05, 0.0, action="Jump", radius=0.2, note="break A: the sprint jump, a metre before the edge; his hands catch the far edge and he hangs")
    pt("A", far_a + 1.0, 0.0, note="pulled up onto the far side")
    pt("A", far_a + 3.0, -2.2, note="toward the wall on the right")
    wall_run_b("A", "Seq2WallRight")
    # B: the advanced way
    pt("B", near_a - 3.2, 2.6, strip="Seq2WallLeft", every=2, count=30, note="sequence 2, advanced: toward the wall on the left")
    pt("B", near_a - 0.45, wall - 0.8, action="Jump", note="break A: jump at the left wall, run along it across the break")
    pt("B", far_a + 0.6, wall - 0.45, note="along the left wall to the far side (the stick stays toward the wall)")
    pt("B", far_a + 2.7, -1.6, note="on the far side, across to the right")
    pt("B", near_b - 0.4, -(wall - 0.8), action="Jump", strip="Seq2WallRightB", every=2, count=30, note="break B: the wall run to its end, no wall jump")
    pt("B", 93.6, -3.1, note="the ribbon of road along the wall")
    pt("B", 94.4, 1.0, note="across to the left, before the Guardian Wall")
    # C: the forgiving way: two falls, the bed under break A, the stair down
    pt("C", near_a + 2.0, 0.0, z=-6.0, action="Fall", gait="Jog", note="he runs over the edge of break A: the fall, the fade, the checkpoint")
    pt("C", near_a - 0.35, 0.0, action="Jump", gait="Jog", radius=0.2, strip="Seq2Short", every=4, count=30,
       note="a jump at a jog: it falls short, onto the bed 2.2 m under the far edge")
    pt("C", far_a - 0.7, 0.0, z=SHELF_Z, action="Jump", gait="Jog", radius=0.3, note="on the bed; the jump key at the broken face: he climbs back onto the road (2.2 m)")
    pt("C", far_a + 1.0, 0.0, gait="Jog", note="back on the road")
    pt("C", near_b + 2.5, -1.0, z=-6.0, action="Fall", gait="Jog", note="he runs into break B without the wall: the fall, the fade, checkpoint 3")
    pt("C", near_b - 2.4, -2.6, note="break B, the second try")
    wall_run_b("C", "Seq2WallRightC")
    # sequence 3, all three ways: the jump key each time he reaches the next step
    pt("ABC", 95.3, 2.6, strip="Seq3Climb", every=4, count=36, note="sequence 3 begins: toward the pier's block")
    pt("ABC", 95.3, 3.45, action="Jump", gait="Jog", radius=0.3, note="the jump key before the block: he climbs onto it (1.75 m)")
    pt("ABC", 95.3, 4.9, z=1.75, action="Jump", gait="Jog", note="on the block; the jump key toward the wall's broken end (3.85 m)")
    pt("ABC", gx, 4.85, z=GW_TIER, action="Jump", gait="Jog", radius=0.3, note="on the broken end; the jump key toward the step up to the wall walk (6 m)")
    pt("ABC", gx, 3.3, z=GW_WALK, gait="Jog", strip="Seq3Walk", every=3, count=30, note="on the wall walk")
    pt("AB", gx, -GW_BREACH[0] + 0.35, z=GW_WALK, action="Jump", gait="Jog", note="the breach over the gate: a jump")
    pt("C", gx, 0.6, z=GW_BREACH[3], gait="Jog", note="no jump: he steps down into the breach (70 cm)")
    pt("C", gx, -(GW_BREACH[1] - 0.75), z=GW_BREACH[3], action="Jump", gait="Jog", radius=0.3, note="the jump key at its far side: he climbs out")
    pt("ABC", gx + 0.05, -3.3, z=GW_WALK, gait="Jog", strip="Seq3Descent", every=4, count=30, note="across the breach")
    pt("AB", GUARDIAN_X + 5.6, -3.4, gait="Jog", note="the drop into the court (6 m): he rolls it off")
    sd = GW_STAIR[2]
    pt("C", gx, -5.6, z=GW_WALK, gait="Jog", radius=0.3, note="the stair at the right end of the walk")
    for k in range(3):
        pt("C", GUARDIAN_X + GW_THICK + sd * (k + 0.5), -5.6, z=GW_STAIR[3] * (2 - k) + GW_STAIR[3], gait="Walk", radius=0.3,
           note="down the stair: the step at %.1f m" % (GW_STAIR[3] * (3 - k)))
    pt("C", GUARDIAN_X + GW_THICK + sd * 3 + 0.9, -5.6, gait="Walk", radius=0.3, note="off the last step into the court")
    pt("ABC", 108.0, 0.0, note="across the court")
    pt("ABC", 110.3, 0.0, note="the gate: the last checkpoint")
    pt("ABC", 124.0, 0.0, gait="Jog", action="End", note="through the gate passage: the goal")
    return out


def write_layout(lay, meshes, sky):
    data = {
        "stage": "Stage 01 - The Fallen Kingdom, chapter 1 \"The Return\": the bridge and the main gates of Vareth",
        "coordinates": "Unreal: centimetres, X forward (toward the gates), Y right, Z up, yaw in degrees; pitch and roll are 0",
        "footprint": "road X -4800..0; bridge X 0..9600, 10 m wide, the road is Z 0 (hole X 3830..4170, break A X 6770..7630, "
                     "break B X 8220..9240); the Guardian Wall X 9600..9840; court to X 11200; gate passage X 11200..12400; "
                     "first street to X 17000",
        "uv": {"metres_per_uv_unit": kit.UV_M, "note": "box-projected in piece axes; banner, rain and sky have their own UVs"},
        "materials": MATERIAL_GUIDE,
        "special_slots": {"FK_Rain": "the rain material", "FK_Sky": "the sky material"},
        "meshes": meshes,
        "pieces": lay.pieces,
        "props": lay.props,
        "player_start": {"location": [-800.0, 0.0, 100.0], "yaw": 0.0,
                         "note": "on the road, between the rock walls; faces +X: the bridge, the gates, the city"},
        "lights": lay.lights,
        "flame": {"mesh": "", "note": "the fires use the forecourt's flame shape and material (shared, see meshes)"},
        "banner": {"slot": "FK_Banner", "colour": "Art/Environment/FallenKingdom/T_FK_Banner.png"},
        "rain": {"mesh": "SM_FK_RainShell", "streaks": "Art/Environment/FallenKingdom/T_FK_Rain.png",
                 "note": "a shell the game keeps at the camera; V 0..1 over 16 m of height"},
        "puddles": "Art/Environment/FallenKingdom/T_FK_Puddles.png",
        "sky": sky,
        "kill_z_cm": -3000.0,
        "chapter": {"stage": "Stage01", "chapter": "Chapter01", "title": "The Return", "objective": "Reach the Gates of Vareth",
                    "fall_z_cm": -700.0,
                    "note": "below fall_z_cm he has fallen from the bridge: the picture fades and he is back at the last checkpoint"},
        "checkpoints": checkpoints(),
        "pilot": pilot_route(),
        "route": [
            {"step": 1, "move": "start", "at": [-800, 0, 0], "note": "walk to the bridge between its two head towers"},
            {"step": 2, "move": "run, sprint", "from": [0, 0, 0], "to": [3200, 0, 0], "note": "the open bridge: camera, sprint"},
            {"step": 3, "move": "sequence 1, the fallen barricade: vault", "at": [BARRICADE_X * 100, 0, 0],
             "size": "barricade 100 cm high, 60 cm thick, across the road from Y -400 to 400; stakes left and right of the middle lane"},
            {"step": 3.5, "move": "sequence 1: jump", "from": [3830, 0, 0], "to": [4170, 0, 0],
             "size": "the hole where span 2 lost its crown: 340 to 410 cm across the whole road"},
            {"step": 4, "move": "sequence 2, the collapsing bridge: sprint jump, caught edge, climb up", "from": [6770, 0, 0], "to": [7630, 0, 0],
             "size": "break A: 860 to 890 cm; the far edge is caught by the hands; 220 cm under it a bed 310 cm deep for "
                     "whoever falls short; on the left the side wall still stands (the advanced way: a wall run across)"},
            {"step": 4.5, "move": "sequence 2: wall run on the right, wall jump", "from": [8220, 400, 0], "to": [9240, 400, 0],
             "size": "break B: 1020 cm, too far to jump; the right side wall stands, a ribbon of road 180 cm wide along it "
                     "from X 9040; the wall jump lands on the far side's road from X 9240"},
            {"step": 5, "move": "sequence 3, the Guardian Wall: climb, wall walk, jump the breach, drop into the court",
             "from": [9530, -490, 0], "to": [10300, 320, 0],
             "size": "steps of 175, 210 and 215 cm up to the walk at 600 cm; the breach 320 cm wide and 70 cm deep; "
                     "the drop into the court 600 cm (a rolled landing), or by the stair turret's stump 280 and 140 cm"},
            {"step": 5.5, "move": "wall run (not needed to go on)", "from": [9900, 2140, 0], "to": [11200, 2140, 0],
             "size": "the guard wall on the court's right side: 13.4 m long, flat for its lower 6 m"},
            {"step": 6, "move": "goal", "at": [12400, 0, 0], "note": "through the gate passage, under the stuck portcullis"},
        ],
        "views": [
            {"name": "1_Arrival", "location": [-1250, 60, 250], "look_at": [9000, 0, 1500], "fov": 80,
             "note": "where the game starts: the road, the bridge, the gates"},
            {"name": "2_Bridge", "location": [1900, -160, 185], "look_at": [11200, 0, 1500], "fov": 75,
             "note": "on the bridge: banners, statues, the gatehouse"},
            {"name": "3_Statue", "location": [1250, -120, 190], "look_at": [1600, 540, 330], "fov": 70,
             "note": "a hooded statue on its pier"},
            {"name": "4_Barricade", "location": [2700, 230, 210], "look_at": [3650, 0, 20], "fov": 75,
             "note": "sequence 1: the last barricade and the hole behind it"},
            {"name": "5_BreakA", "location": [6350, 250, 260], "look_at": [7700, -60, -80], "fov": 80,
             "note": "sequence 2: the first break, the left side wall, the bed under the far edge"},
            {"name": "5b_BreakB", "location": [7950, -330, 250], "look_at": [9300, 300, 120], "fov": 80,
             "note": "sequence 2: the second break and the wall to run along"},
            {"name": "5c_GuardianWall", "location": [9330, 60, 190], "look_at": [9700, -330, 420], "fov": 85,
             "note": "sequence 3: the Guardian Wall from the bridge: the shut gate, the climb on the left"},
            {"name": "5d_WallWalk", "location": [9720, -560, 800], "look_at": [9720, 400, 560], "fov": 80,
             "note": "sequence 3: the wall walk and the breach over the gate"},
            {"name": "6_Court", "location": [10420, -330, 190], "look_at": [11300, 0, 1150], "fov": 85,
             "note": "the court, the guardians, the doorway"},
            {"name": "6b_Descent", "location": [10650, 620, 210], "look_at": [9840, 330, 330], "fov": 75,
             "note": "sequence 3 from the court: the wall's back, the drop, the stair turret's stump"},
            {"name": "7_Doorway", "location": [10700, 120, 180], "look_at": [11700, 0, 520], "fov": 80,
             "note": "the doorway: portcullis, leaves, torches"},
            {"name": "8_Street", "location": [12550, -60, 180], "look_at": [17000, 0, 700], "fov": 80,
             "note": "inside the gates: the first street"},
            {"name": "9_Back", "location": [10900, 250, 420], "look_at": [0, 0, -200], "fov": 75,
             "note": "from the court back along the bridge"},
            {"name": "9b_GuardWall", "location": [10050, 1150, 190], "look_at": [10900, 2140, 330], "fov": 80,
             "note": "the guard wall on the court's right side, a wall to run along"},
            {"name": "A_Side", "location": [1500, 7500, 2600], "look_at": [9500, 0, 300], "fov": 60,
             "note": "from the air beside the bridge: the arches, the wall, the city (not a place the player reaches)"},
            {"name": "B_Breaks", "location": [7900, -2600, 1500], "look_at": [8300, 0, -100], "fov": 60,
             "note": "from the air on the left: both breaks, the two side walls, the Guardian Wall (not a place the player reaches)"},
        ],
        "preview_cameras": {name: {"location": [round(c[0][0] * 100), round(-c[0][1] * 100), round(c[0][2] * 100)],
                                   "look_at": [round(c[1][0] * 100), round(-c[1][1] * 100), round(c[1][2] * 100)],
                                   "lens_mm": c[2]} for name, c in CAMERAS.items()},
    }
    path = os.path.join(OUT_DIR, "fallen_kingdom_layout.json")
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=1)
    return path


# ====================================================================== 9. plain previews
# Blender coordinates: position, target, lens. Shapes only: grey stone, red cloth, lamps where the fires are.
CAMERAS = {
    "Arrival": ((-12.5, -0.6, 2.5), (90.0, 0.0, 15.0), 20.0),
    "Bridge": ((19.0, 1.6, 1.85), (112.0, 0.0, 15.0), 22.0),
    "Gate": ((97.5, 3.3, 1.9), (113.0, 0.0, 11.5), 16.0),
    "Side": ((15.0, -75.0, 26.0), (95.0, 0.0, 3.0), 28.0),
    "Street": ((125.5, 0.6, 1.8), (170.0, 0.0, 7.0), 20.0),
}
PREVIEW_COLOURS = {
    "FK_Wall": (0.20, 0.21, 0.23), "FK_Trim": (0.27, 0.28, 0.30), "FK_Rough": (0.12, 0.125, 0.13),
    "FK_Cobble": (0.16, 0.165, 0.17), "FK_Slate": (0.07, 0.08, 0.10), "FK_Wood": (0.12, 0.09, 0.07),
    "FK_Metal": (0.04, 0.04, 0.045), "FK_Roof": (0.09, 0.10, 0.13), "FK_Fire": (1.0, 0.45, 0.12),
    "FK_Banner": (0.36, 0.03, 0.04), "FK_Glow": (0.6, 0.8, 1.0), "FK_Door": (0.10, 0.07, 0.05),
    "FK_Cliff": (0.10, 0.10, 0.105), "FK_Glass": (0.01, 0.012, 0.02),
}


def build_preview(layout_path):
    with open(layout_path, encoding="utf-8") as handle:
        data = json.load(handle)
    scene = bpy.context.scene
    stage = bpy.data.collections.new("Stage")
    scene.collection.children.link(stage)
    for name, colour in PREVIEW_COLOURS.items():
        mat = bpy.data.materials.get(name)
        if mat is None:
            continue
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*colour, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.55
        if name in ("FK_Fire", "FK_Glow"):
            bsdf.inputs["Emission Color"].default_value = (*colour, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 8.0
    for entry in data["pieces"]:
        source = bpy.data.objects.get(entry["mesh"])
        if source is None or entry["mesh"] in ("SM_FK_SkyDome", "SM_FK_RainShell"):
            continue
        obj = bpy.data.objects.new(entry["mesh"] + "_i", source.data)
        x, y, z = entry["location"]
        obj.location = (x / 100.0, -y / 100.0, z / 100.0)
        obj.rotation_euler = (0.0, 0.0, -math.radians(entry["yaw"]))
        obj.scale = entry["scale"]
        stage.objects.link(obj)
    for entry in data["lights"]:
        lamp = bpy.data.lights.new("Fire", "POINT")
        lamp.energy = entry["blender_watts"] * 2.0
        lamp.color = entry["color"]
        lamp.shadow_soft_size = 0.3
        obj = bpy.data.objects.new("Fire", lamp)
        x, y, z = entry["location"]
        obj.location = (x / 100.0, -y / 100.0, z / 100.0)
        stage.objects.link(obj)
    mx, my, mz = data["sky"]["moon_direction"]
    moon = bpy.data.lights.new("Moon", "SUN")
    moon.energy = 2.5
    moon.color = (0.62, 0.76, 1.0)
    moon_obj = bpy.data.objects.new("Moon", moon)
    moon_obj.rotation_euler = Vector((mx, -my, mz)).to_track_quat("Z", "Y").to_euler()
    stage.objects.link(moon_obj)
    world = bpy.data.worlds.new("Night")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.03, 0.045, 0.085, 1.0)
    scene.world = world
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    try:
        scene.view_settings.view_transform = "Standard"
    except TypeError:
        pass
    scene.view_settings.exposure = 0.6
    for name, (position, target, lens) in CAMERAS.items():
        cam = bpy.data.cameras.new(name)
        cam.lens = lens
        cam.clip_end = 3000.0
        cam_obj = bpy.data.objects.new("Cam_" + name, cam)
        cam_obj.location = position
        stage.objects.link(cam_obj)
        kit.look_at(cam_obj, Vector(target))
        scene.camera = cam_obj
        scene.render.filepath = os.path.join(OUT_DIR, f"Preview_{name}.png")
        bpy.ops.render.render(write_still=True)
        log(f"rendered {scene.render.filepath}")


# ====================================================================== 10. the run
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sky_pixels, sky = read_sky()
    log(f"sky: the moon stands {sky['moon_elevation_deg']} degrees up; dome turned {sky['dome_turn_deg']} degrees")
    if not kit.SKIP_TEXTURES:
        make_banner()
        make_rain()
        make_puddles()
        write_sky(sky_pixels)
        log("textures written")
    del sky_pixels

    collection = bpy.data.collections.new("Kit")
    bpy.context.scene.collection.children.link(collection)
    meshes = {}
    triangles = 0
    before = {}                 # the marks of the files on disk, from the layout file of the last run
    try:
        with open(os.path.join(kit.OUT_DIR, "fallen_kingdom_layout.json"), encoding="utf-8") as handle:
            before = {name: entry.get("fingerprint") for name, entry in json.load(handle)["meshes"].items()}
    except (OSError, ValueError, KeyError):
        pass
    written = []
    for piece in build_kit():
        obj, extras = kit.to_object(piece, collection)
        info = kit.mesh_info(piece, obj)
        info["fingerprint"] = kit.fingerprint(piece, obj, extras)
        meshes[piece.name] = info
        triangles += info["triangles"]
        size = [round((b - a) / 100.0, 2) for a, b in zip(info["bounds_cm"]["min"], info["bounds_cm"]["max"])]
        log(f"{piece.name}: {size[0]} x {size[1]} x {size[2]} m, {info['triangles']} tris, slots {', '.join(info['slots'])}")
        # a piece that has not changed keeps its file as it is (and Unreal keeps its mesh)
        same = before.get(piece.name) == info["fingerprint"] and os.path.isfile(os.path.join(kit.OUT_DIR, piece.name + ".fbx"))
        if not kit.SKIP_EXPORT and not same:
            kit.export_fbx(obj, extras)
            written.append(piece.name)
        obj.hide_render = True
        for extra in extras:
            extra.hide_render = True
    # the fire shape belongs to the forecourt's kit: the level script takes it from there
    meshes[FLAME] = {"shared": FLAME_ASSET, "collision": "none"}

    layout = build_layout(sky)
    unknown = sorted({p["mesh"] for p in layout.pieces} - set(meshes))
    if unknown:
        raise RuntimeError("the layout uses meshes that are not in the kit: " + ", ".join(unknown))
    unused = sorted(set(meshes) - {p["mesh"] for p in layout.pieces} - {"SM_FK_RainShell"})
    if unused:
        log("in the kit but not placed: " + ", ".join(unused))
    placed = sum(meshes[p["mesh"]].get("triangles", 0) for p in layout.pieces)
    path = write_layout(layout, meshes, sky)
    log(f"kit: {len(meshes) - 1} meshes, {triangles} triangles; layout: {len(layout.pieces)} pieces "
        f"({placed} triangles placed), {len(layout.props)} props, {len(layout.lights)} lights -> {path}")
    if kit.SKIP_EXPORT:
        log("no mesh files written (--skip-export)")
    else:
        log(f"mesh files written: {len(written)} of {len(meshes) - 1}" + (f" ({', '.join(written)})" if 0 < len(written) <= 12 else "")
            + "; the others have not changed")
    if kit.RENDER:
        build_preview(path)


if __name__ == "__main__":
    main()
