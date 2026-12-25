"""Maps of its own for the hero's outfit (used by build_ren_outfit.py; runs inside Blender).

The outfit's first texture coordinates tile a scanned surface (leather grain, cloth weave) at real size: every
square centimetre looks the same. This file gives the outfit a second set of texture coordinates, an atlas in
which every face has a place of its own, and bakes one "detail" map onto it:

    R  shade      how much of the open sky a place sees (creases, under the lapels and belts): Cycles
    G  wear       where leather wears: edges that stick out, the crests of folds
    B  thread     silver thread: the embroidery, drawn as lines on the leather. A thread is a cord, not a
                  stripe: the value says where the thread is AND how high it stands there. From 0 beside the
                  thread it rises to THREAD_EDGE (0.35) at the thread's edge (within one texel: that is the
                  thread's outline, kept sharp) and on to 1 along its crown (round, like a cord seen from the
                  end). The game reads "is thread" as B / 0.35 and "how high" as what lies above 0.35.
    A  stitching  rows of stitches beside the seams, stored upside down: 1 = no stitch, 0 = a stitch. (A picture
                  whose alpha is 0 nearly everywhere counts as see-through to a program that imports it, and
                  Unreal then paints over the colours of its see-through places.)

Two maps: the coat's leather alone (it carries the embroidery and needs the resolution), and everything else.
The game's material lays these over the tiling scan (Tools/Unreal/setup_ren_look.py).

Nothing here is a scan or a painted texture. It is computed from the outfit's own shape, so it is made again
whenever the outfit is.
"""
import math
import os
import time

import bmesh
import bpy
import numpy as np
from mathutils import Vector, kdtree

ATLAS = "Atlas"
THREAD_EDGE = 0.35      # the thread channel's value at a thread's edge; above it, the cord's round back


def log(msg):
    print(f"[RenOutfit] maps: {msg}", flush=True)


# ---------------------------------------------------------------- guide lines along a garment's open edges
def edge_guides(bm, order_chains, cm, where=None, corner=50.0, window=2.5, trim=2.0, shortest=9.0):
    """A garment's open edges as guide lines to embroider along. Each guide: {"points", "inward", "normal": lists
    of vectors, "s": centimetres along it, "closed"}. A run is cut at every corner and `trim` cm are left free on
    both sides of the cut. A corner is where the direction "in from the edge" swings round by more than `corner`
    degrees within `window` cm either side (a hem meeting a slit): anything drawn there would fold over itself.
    Where only the edge bends and the way in stays the same (a hem across a fold, the oval end of a sleeve) there
    is no corner."""
    bm.normal_update()
    edges = [e for e in bm.edges if e.is_boundary and (where is None or where((e.verts[0].co + e.verts[1].co) / 2.0))]
    guides = []
    for chain, closed in order_chains(edges):
        n = len(chain)
        if n < 8:
            continue
        points, inward, normal = [], [], []
        for i, v in enumerate(chain):
            before = chain[i - 1] if (i > 0 or closed) else v
            after = chain[(i + 1) % n] if (i < n - 1 or closed) else v
            run = (after.co - before.co).normalized()
            inw = v.normal.cross(run).normalized()
            centre = sum((f.calc_center_median() for f in v.link_faces), Vector()) / len(v.link_faces)
            if (centre - v.co).dot(inw) < 0.0:
                inw = -inw
            points.append(v.co.copy())
            inward.append(inw)
            normal.append(v.normal.copy())
        def lengths(pts):
            out = [0.0]
            for i in range(1, len(pts)):
                out.append(out[-1] + (pts[i] - pts[i - 1]).length / cm)
            return out
        s = lengths(points)

        def at(i, way):
            """The point `window` cm before (way -1) or after (+1) point i, along the run (round a closed one)."""
            j, gone = i, 0.0
            while gone < window:
                k = j + way
                if closed:
                    k %= n
                elif not 0 <= k < n:
                    break
                gone += (points[k] - points[j]).length / cm
                j = k
                if j == i:
                    break
            return j
        turns = []
        for i in range(n):
            a, b = inward[at(i, -1)], inward[at(i, 1)]
            turns.append(math.degrees(a.angle(b)) if a.length > 1e-9 and b.length > 1e-9 else 0.0)
        # The corners: the sharpest point of every stretch that turns too much.
        cuts, i = [], 0
        while i < n:
            if turns[i] > corner:
                j = i
                while j + 1 < n and turns[j + 1] > corner:
                    j += 1
                cuts.append(max(range(i, j + 1), key=lambda k: turns[k]))
                i = j + 1
            else:
                i += 1
        if closed:
            if not cuts:
                points, inward, normal = points + points[:1], inward + inward[:1], normal + normal[:1]
                guides.append({"points": points, "inward": inward, "normal": normal, "s": lengths(points), "closed": True})
                continue
            # Start at the first corner and come back to it: an open run with a corner at both ends.
            turn_by = cuts[0]
            points = points[turn_by:] + points[:turn_by + 1]
            inward = inward[turn_by:] + inward[:turn_by + 1]
            normal = normal[turn_by:] + normal[:turn_by + 1]
            cuts = sorted({c - turn_by for c in cuts} | {0, n})
            s = lengths(points)
        corners = set(cuts)
        bounds = sorted(corners | {0, len(points) - 1})
        for a, b in zip(bounds, bounds[1:]):
            first = next((k for k in range(a, b + 1) if s[k] - s[a] >= (trim if a in corners else 0.0)), b)
            last = next((k for k in range(b, a - 1, -1) if s[b] - s[k] >= (trim if b in corners else 0.0)), a)
            if last - first < 4 or s[last] - s[first] < shortest:
                continue
            guides.append({"points": points[first:last + 1], "inward": inward[first:last + 1],
                           "normal": normal[first:last + 1], "s": [x - s[first] for x in s[first:last + 1]],
                           "closed": False})
    return guides


# ---------------------------------------------------------------- the vine, drawn in a strip along an edge
def _stroke(points, half, taper=None):
    """A drawn line: [(s, d)] points in cm and its half width in cm at each point."""
    n = len(points)
    if taper is None:
        return points, [half] * n
    return points, [half * taper(i / max(n - 1, 1)) for i in range(n)]


def vine(length, closed=False, scale=1.0, centre=4.1, sway=0.85, period=7.5, border=1.4, medallion=None,
         inset=(0.0, 0.0)):
    """A vine along an edge, as strokes in strip coordinates (s cm along the edge, d cm in from it).

    A stem that sways about `centre`; on every crest a leaf pointing out and forward; in every hollow a tendril
    that curls in on itself; a plain line `border` cm from the edge. Our own drawing: nothing is traced.
    `medallion`: s of a small eclipse (a ring with a crescent in it and eight short rays); the stem stops for it.
    `inset`: the vine itself keeps this far from the start and from the end (where another edge's vine has the
    corner, or a lapel lies over the cloth); the plain line runs the whole length.
    centre, sway, period and border are for scale 1 and shrink with it. Returns [(points, half widths)]."""
    whole, first = length, inset[0]
    length = whole - inset[0] - inset[1]
    step = 0.05
    edge_line = []
    if border is not None:
        count = max(2, int(whole / step))
        edge_line = [_stroke([(whole * i / count, border * scale) for i in range(count + 1)], 0.1 * scale)]
    if length < 1.5 * period * scale:
        return edge_line                        # no room for a vine: the plain line alone
    if medallion is not None:
        medallion -= first
        if not 3.0 * scale < medallion < length - 3.0 * scale:
            medallion = None
    centre, sway, period = centre * scale, sway * scale, period * scale
    waves = max(2, int(round(length / period)))
    period = length / waves                     # a whole number of waves: a closed edge joins up
    k = 2.0 * math.pi / period
    stem_half = 0.16 * scale
    strokes = []
    gap = (medallion - 2.1 * scale, medallion + 2.1 * scale) if medallion is not None else None

    def stem(s):
        return centre + sway * math.sin(k * s)

    def free(s):
        return gap is None or not (gap[0] < s < gap[1])
    # The stem, in pieces if the medallion interrupts it. Open edges: it thins out to nothing at both ends.
    piece = []
    n = int(length / step)
    for i in range(n + 1):
        s = length * i / n
        if free(s):
            piece.append((s, stem(s)))
        elif piece:
            strokes.append(_stroke(piece, stem_half))
            piece = []
    if piece:
        strokes.append(_stroke(piece, stem_half))
    if not closed:
        ends = []
        for points, halves in strokes:
            ends.append((points, [h * min(1.0, 0.25 + points[i][0] / 2.0, 0.25 + (length - points[i][0]) / 2.0)
                                  for i, h in enumerate(halves)]))
        strokes = ends

    for w in range(waves * 2):
        crest = (w + 0.5) * period / 2.0            # s of a crest (even w: toward the cloth; odd: toward the edge)
        side = 1.0 if w % 2 == 0 else -1.0
        if not closed and (crest < 1.2 or crest > length - 1.2):
            continue
        if not free(crest):
            continue
        # A leaf on the crest: an almond, leaning forward, pointing away from the stem's middle line.
        root = (crest, stem(crest))
        lean = math.radians(38.0)
        tip = (root[0] + 1.9 * scale * math.sin(lean), root[1] + side * 1.9 * scale * math.cos(lean))
        m = 16
        leaf = [(root[0] + (tip[0] - root[0]) * j / m, root[1] + (tip[1] - root[1]) * j / m) for j in range(m + 1)]
        strokes.append(_stroke(leaf, 0.33 * scale, lambda t: 0.25 + 0.75 * math.sin(math.pi * min(1.0, t * 1.08)) ** 0.8))
        # A small leaf opposite it, leaning back.
        tip2 = (root[0] - 1.0 * scale * math.sin(lean), root[1] + side * 1.05 * scale * math.cos(lean))
        small = [(root[0] + (tip2[0] - root[0]) * j / 10, root[1] + (tip2[1] - root[1]) * j / 10) for j in range(11)]
        strokes.append(_stroke(small, 0.2 * scale, lambda t: 0.3 + 0.7 * math.sin(math.pi * min(1.0, t * 1.08)) ** 0.8))
        # A tendril in the hollow on the other side of the stem, a quarter wave on: leaves the stem and curls in.
        start_s = crest + period / 4.0
        if (closed or start_s < length - 2.0) and free(start_s):
            x, y = start_s, stem(start_s)
            heading = math.atan2(sway * k * math.cos(k * start_s), 1.0)        # along the stem here
            curl, reach = [], 0.085 * scale
            for j in range(64):         # it turns back toward the side it came from, tighter and tighter
                curl.append((x, y))
                heading += side * math.radians(3.0 + 0.094 * (2 * j + 1))
                x += reach * math.cos(heading)
                y += reach * math.sin(heading)
            strokes.append(_stroke(curl, 0.115 * scale, lambda t: 1.0 - 0.6 * t))
            strokes.append(_stroke([curl[-1], curl[-1]], 0.17 * scale))      # a bud at the tendril's end
    if medallion is not None:
        cx, cy, r = medallion, centre, 1.25 * scale
        ring = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(0.0, 2.0 * math.pi, 73)]
        strokes.append(_stroke(ring, 0.1 * scale))
        # The crescent: the part of a second, shifted ring that lies inside the first.
        moon = [(cx + 0.42 * r + 0.92 * r * math.cos(a), cy + 0.92 * r * math.sin(a)) for a in np.linspace(0.0, 2.0 * math.pi, 73)]
        moon = [p for p in moon if math.hypot(p[0] - cx, p[1] - cy) < r * 0.97]
        moon.sort(key=lambda p: math.atan2(p[1] - cy, p[0] - (cx + 0.42 * r)) % (2.0 * math.pi))
        if len(moon) > 3:
            strokes.append(_stroke(moon, 0.09 * scale))
        for a in np.linspace(0.0, 2.0 * math.pi, 9)[:-1]:
            a += math.pi / 8.0
            ray = [(cx + r * f * math.cos(a), cy + r * f * math.sin(a)) for f in (1.28, 1.42, 1.56, 1.7)]
            strokes.append(_stroke(ray, 0.1 * scale, lambda t: 1.0 - 0.75 * t))
    return edge_line + [([(s + first, d) for s, d in points], halves) for points, halves in strokes]


def plain_line(length, offset=1.4, half=0.1):
    """One straight line `offset` cm in from an edge, the whole length of it (an edge with no vine of its own)."""
    count = max(2, int(length / 0.05))
    return [_stroke([(length * i / count, offset) for i in range(count + 1)], half)]


def turned(guide):
    """The same guide, run the other way."""
    points = guide["points"][::-1]
    s = [0.0]
    for a, b in zip(guide["s"][::-1], guide["s"][::-1][1:]):
        s.append(s[-1] + (a - b))
    return {"points": points, "inward": guide["inward"][::-1], "normal": guide["normal"][::-1], "s": s,
            "closed": guide["closed"]}


def stitch_rows(points, outward, closed, offsets, cm, tree=None, dash=0.36, space=0.3, half=0.045):
    """Rows of stitches beside a line that lies on the cloth (a seam's welt): `offsets` cm to either side of it.
    points / outward: the line's places and the cloth's outward direction at each. With a `tree` every stitch is
    dropped on the cloth nearest to it. Returns [(positions array (3, 3), half widths array (3,))]."""
    points, outward = [Vector(p) for p in points], [Vector(o) for o in outward]
    if closed:
        points, outward = points + points[:1], outward + outward[:1]
    n = len(points)
    if n < 2:
        return []
    s = [0.0]
    for a, b in zip(points, points[1:]):
        s.append(s[-1] + (b - a).length / cm)
    sides = []
    for i in range(n):
        run = points[min(i + 1, n - 1)] - points[max(i - 1, 0)]
        side = outward[i].cross(run)
        sides.append(side.normalized() if side.length > 1e-12 else Vector((0.0, 0.0, 0.0)))
    strokes = []
    for offset in offsets:
        at, i = 0.2, 0
        while at + dash < s[-1] - 0.2:
            places = []
            for along in (at, at + dash * 0.5, at + dash):
                while i < n - 2 and s[i + 1] < along:
                    i += 1
                t = min(1.0, max(0.0, (along - s[i]) / max(s[i + 1] - s[i], 1e-9)))
                place = points[i].lerp(points[i + 1], t) + sides[i].lerp(sides[i + 1], t) * (offset * cm)
                if tree is not None:
                    loc, _, _, dist = tree.find_nearest(place)
                    if loc is not None and dist < 1.0 * cm:
                        place = loc
                places.append(tuple(place))
            strokes.append((np.array(places, np.float64), np.full(3, half, np.float64)))
            at += dash + space
    return strokes


def stitches(length, offset, dash=0.36, space=0.3, half=0.045):
    """A row of stitches `offset` cm from a line: short dashes. Strokes in strip coordinates."""
    strokes, s = [], 0.2
    while s + dash < length - 0.2:
        strokes.append(_stroke([(s, offset), (s + dash * 0.5, offset), (s + dash, offset)], half))
        s += dash + space
    return strokes


def walk_in(guide, tree, cm, depth, step=0.4):
    """For every point of a guide: the places on the cloth 0, step, 2 x step ... cm in from it, walked along the
    cloth (over its folds and round its curves, not straight through the air). A walk ends early where the cloth
    does. Returns one list of places per guide point."""
    rows = []
    for start, inward in zip(guide["points"], guide["inward"]):
        row, here = [Vector(start)], Vector(start)
        heading = inward.normalized() if inward.length > 1e-9 else None
        while heading is not None and len(row) <= int(depth / step) + 1:
            loc, normal, _, dist = tree.find_nearest(here + heading * (step * cm))
            if loc is None or dist > 2.0 * step * cm:
                break                               # no cloth there at all
            go = loc - here
            heading = go - normal * go.dot(normal)  # the same way on, laid flat on the cloth where it is now
            if go.length < 0.3 * step * cm or heading.length < 1e-9:
                break                               # the edge of the cloth: the nearest cloth is where it stands
            heading.normalize()
            row.append(loc)
            here = loc
        rows.append(row)
    return rows


def lay_strokes(guide, strokes, tree, cm, step=0.4):
    """Strip strokes onto the cloth: each (s, d) is the place d cm in from the guide's edge point at s, measured
    along the cloth. Returns [(positions array (n, 3), half widths array (n,))]; a point the cloth does not reach
    breaks its stroke."""
    s = np.asarray(guide["s"])
    whole = s[-1]
    deepest = max((d for places, _ in strokes for _, d in places), default=0.0)
    rows = walk_in(guide, tree, cm, deepest + step, step)
    short = [i for i, row in enumerate(rows) if len(row) < int(deepest / step) + 2]
    if short:
        log(f"a guide of {whole:.0f} cm: at {len(short)} of its {len(rows)} points the cloth ends before "
            f"{deepest:.1f} cm in (between {s[short[0]]:.0f} and {s[short[-1]]:.0f} cm along it)")
    out = []
    for places, halves in strokes:
        run_p, run_h = [], []
        for (along, across), half in zip(places, halves):
            if guide["closed"]:
                along %= whole
            along = min(max(along, 0.0), whole)
            i = int(min(max(np.searchsorted(s, along, side="right") - 1, 0), len(s) - 2))
            t = (along - s[i]) / max(s[i + 1] - s[i], 1e-9)
            j = int(max(across, 0.0) / step)
            u = max(across, 0.0) / step - j
            found = None
            if len(rows[i]) > j + 1 and len(rows[i + 1]) > j + 1:
                near = rows[i][j].lerp(rows[i][j + 1], u)
                far = rows[i + 1][j].lerp(rows[i + 1][j + 1], u)
                loc, _, _, dist = tree.find_nearest(near.lerp(far, t))
                if loc is not None and dist < 1.0 * cm:
                    found = loc
            if found is None:
                if len(run_p) > 0:
                    out.append((np.array(run_p, np.float64), np.array(run_h, np.float64)))
                run_p, run_h = [], []
            else:
                run_p.append(tuple(found))
                run_h.append(half)
        if run_p:
            out.append((np.array(run_p, np.float64), np.array(run_h, np.float64)))
    return out


# ---------------------------------------------------------------- the atlas
def make_atlas(obj, coat_materials, margins=(0.0016, 0.0022)):
    """A second UV layer, "Atlas": the faces of the coat's leather laid out by themselves over the whole square,
    and all other faces by themselves over the whole square (they use two different maps). Returns the layer's
    name. The first layer (the tiling one) stays the active one for everything else."""
    mesh = obj.data
    first = mesh.uv_layers[0].name
    if ATLAS in mesh.uv_layers:
        mesh.uv_layers.remove(mesh.uv_layers[ATLAS])
    mesh.uv_layers.new(name=ATLAS)
    mesh.uv_layers.active = mesh.uv_layers[ATLAS]
    coat_slots = {i for i, m in enumerate(mesh.materials) if m.name in coat_materials}
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.context.scene.tool_settings.use_uv_select_sync = True      # a face's coordinates are picked with the face
    started = time.time()
    for group, margin in ((True, margins[0]), (False, margins[1])):
        bpy.ops.object.mode_set(mode="OBJECT")
        for poly in mesh.polygons:
            poly.select = (poly.material_index in coat_slots) == group
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_mode(type="FACE")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=margin, area_weight=0.0,
                                 correct_aspect=True, scale_to_bounds=False)
        # Smart project lays its islands out loosely (two fifths of the square used). The coat's are packed again
        # by their true outlines, turned any way: the same map then holds finer detail.
        if not group:
            continue            # the rest's thousands of small parts: smart project's own layout is the better one
        try:                    # (the faces picked above are still the picked ones)
            bpy.ops.uv.pack_islands(rotate=True, rotate_method="ANY", scale=True, merge_overlap=False,
                                    margin_method="FRACTION", margin=margin, shape_method="CONCAVE")
        except (TypeError, RuntimeError) as problem:
            log(f"atlas: could not pack the islands again ({problem}); smart project's own layout stays")
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.uv_layers.active = mesh.uv_layers[first]
    mesh.uv_layers[first].active_render = True
    log(f"atlas laid out in {time.time() - started:.0f} s (the coat's leather: {sum(1 for p in mesh.polygons if p.material_index in coat_slots)} faces; "
        f"the rest: {sum(1 for p in mesh.polygons if p.material_index not in coat_slots)})")
    return ATLAS


# ---------------------------------------------------------------- baking
def _corner_arrays(mesh, slots):
    """The triangles of the faces in the given material slots: atlas coordinates (T, 3, 2), positions (T, 3, 3)
    and vertex indices (T, 3)."""
    mesh.calc_loop_triangles()
    layer = mesh.uv_layers[ATLAS]
    n = len(mesh.loop_triangles)
    loops = np.empty(n * 3, np.int32)
    mesh.loop_triangles.foreach_get("loops", loops)
    verts = np.empty(n * 3, np.int32)
    mesh.loop_triangles.foreach_get("vertices", verts)
    slot = np.empty(n, np.int32)
    mesh.loop_triangles.foreach_get("material_index", slot)
    all_uv = np.empty(len(mesh.loops) * 2, np.float32)
    try:
        layer.uv.foreach_get("vector", all_uv)
    except (AttributeError, TypeError):
        layer.data.foreach_get("uv", all_uv)        # how older Blenders gave them
    all_co = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", all_co)
    keep = np.isin(slot, list(slots))
    loops, verts = loops.reshape(n, 3)[keep], verts.reshape(n, 3)[keep]
    return all_uv.reshape(-1, 2)[loops].astype(np.float64), all_co.reshape(-1, 3)[verts].astype(np.float64), verts


def raster(size, uvs, values):
    """Triangles drawn into a size x size map. uvs (T, 3, 2) in 0..1; values (T, 3, C) at the corners.
    Returns the map (size, size, C) and which texels were covered. Row 0 is v = 0 (the bottom, as Blender has it)."""
    channels = values.shape[2]
    out = np.zeros((size, size, channels), np.float32)
    hit = np.zeros((size, size), bool)
    px = uvs * size
    lo = np.floor(px.min(axis=1) - 0.5).astype(np.int64)
    hi = np.ceil(px.max(axis=1) - 0.5).astype(np.int64)
    for t in range(len(px)):
        x_lo, y_lo = max(lo[t, 0], 0), max(lo[t, 1], 0)
        x_hi, y_hi = min(hi[t, 0], size - 1), min(hi[t, 1], size - 1)
        if x_hi < x_lo or y_hi < y_lo:
            continue
        (x0, y0), (x1, y1), (x2, y2) = px[t]
        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(d) < 1e-9:
            continue
        gx = np.arange(x_lo, x_hi + 1) + 0.5
        gy = (np.arange(y_lo, y_hi + 1) + 0.5)[:, None]
        a = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / d
        b = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / d
        c = 1.0 - a - b
        inside = (a >= -0.02) & (b >= -0.02) & (c >= -0.02)
        if not inside.any():
            continue
        v = a[..., None] * values[t, 0] + b[..., None] * values[t, 1] + c[..., None] * values[t, 2]
        out[y_lo:y_hi + 1, x_lo:x_hi + 1][inside] = v[inside]
        hit[y_lo:y_hi + 1, x_lo:x_hi + 1] |= inside
    return out, hit


def spread(values, hit, rounds=6):
    """Fills texels nothing was drawn into from their drawn neighbours, a few texels deep (so a texture filter at
    the edge of an island finds the island's own values and not black)."""
    values, hit = values.copy(), hit.copy()
    for _ in range(rounds):
        total = np.zeros_like(values)
        count = np.zeros(hit.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            moved_hit = np.roll(hit, (dy, dx), (0, 1))
            total += np.roll(values, (dy, dx), (0, 1)) * moved_hit[..., None]
            count += moved_hit
        fill = (~hit) & (count > 0)
        values[fill] = total[fill] / count[fill][..., None]
        hit |= fill
    return values


def line_mask(position, hit, strokes, cm, texel, edge=None):
    """How much of each texel a set of drawn lines covers (0..1). position: (H, W, 3) places on the cloth;
    strokes: [(positions (n, 3), half widths in cm (n,))]; texel: the size of a texel on the cloth in cm.
    With `edge` the lines are cords: the value is `edge` at a line's edge and rises to 1 along its middle
    (the round back of a cord), see THREAD_EDGE."""
    mask = np.zeros(hit.shape, np.float32)
    if not strokes:
        return mask
    # Points every 0.02 cm along every stroke, each with its half width.
    places, halves = [], []
    for points, half in strokes:
        if len(points) == 1 or np.allclose(points[0], points[-1]) and len(points) == 2:
            places.append(points[:1])
            halves.append(half[:1])
            continue
        seg = np.linalg.norm(np.diff(points, axis=0), axis=1) / cm
        along = np.concatenate([[0.0], np.cumsum(seg)])
        if along[-1] <= 0.0:
            continue
        want = np.linspace(0.0, along[-1], max(2, int(along[-1] / 0.02) + 1))
        places.append(np.stack([np.interp(want, along, points[:, k]) for k in range(3)], axis=1))
        halves.append(np.interp(want, along, half))
    places, halves = np.concatenate(places), np.concatenate(halves)
    widest = float(halves.max()) + texel
    tree = kdtree.KDTree(len(places))
    for i, p in enumerate(places):
        tree.insert(p, i)
    tree.balance()
    # Only texels in a cell that a line passes through or beside are looked at one by one.
    cell = max(widest, 0.2) * cm
    def keys(p):
        q = np.floor(p / cell).astype(np.int64) + (1 << 20)
        return q[..., 0] | (q[..., 1] << 21) | (q[..., 2] << 42)
    near = set()
    base = np.floor(places / cell).astype(np.int64) + (1 << 20)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                near.update(np.unique((base[:, 0] + dx) | ((base[:, 1] + dy) << 21) | ((base[:, 2] + dz) << 42)).tolist())
    near = np.fromiter(near, np.int64, len(near))
    rows, cols = np.nonzero(hit)
    for start in range(0, len(rows), 2_000_000):
        r, c = rows[start:start + 2_000_000], cols[start:start + 2_000_000]
        p = position[r, c].astype(np.float64)
        pick = np.isin(keys(p), near)
        r, c, p = r[pick], c[pick], p[pick]
        values = np.zeros(len(r), np.float32)
        find = tree.find
        for i in range(len(r)):
            _, index, dist = find(p[i])
            cover = 0.5 + (halves[index] - dist / cm) / texel
            if cover > 0.0:
                cover = cover if cover < 1.0 else 1.0
                if edge is not None:
                    across = dist / cm / halves[index]
                    cover *= edge + (1.0 - edge) * (math.sqrt(1.0 - across * across) if across < 1.0 else 0.0)
                values[i] = cover
        mask[r, c] = np.maximum(mask[r, c], values)
    return mask


def wear_of(mesh, cm):
    """Per vertex, 0..1: how much a place sticks out. Edges where the surface turns sharply outward (rims, welts,
    the lips of belts and bindings) wear first; then the crests of folds."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    wear = np.zeros(len(bm.verts), np.float32)
    for e in bm.edges:
        if len(e.link_faces) != 2:
            continue
        angle = e.calc_face_angle_signed(0.0)
        if angle > 0.0:
            sharp = min(1.0, max(0.0, (math.degrees(angle) - 22.0) / 40.0))
            if sharp > 0.0:
                for v in e.verts:
                    wear[v.index] = max(wear[v.index], sharp)
    # How far a point stands above the middle of its neighbours (a crest), against the length of its edges.
    for v in bm.verts:
        if not v.link_edges or wear[v.index] >= 1.0:
            continue
        middle = sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges)
        size = sum(e.calc_length() for e in v.link_edges) / len(v.link_edges)
        crest = (v.co - middle).dot(v.normal) / max(size, 1e-9)
        wear[v.index] = max(wear[v.index], min(0.4, 0.6 * max(0.0, crest * 3.2 - 0.12)))
    # Wear spreads a little way from an edge.
    for _ in range(2):
        soft = wear.copy()
        for v in bm.verts:
            if v.link_edges:
                around = sum(wear[e.other_vert(v).index] for e in v.link_edges) / len(v.link_edges)
                soft[v.index] = max(wear[v.index], 0.6 * around)
        wear = soft
    bm.free()
    return wear


def bake_shade(obj, images, hidden, distance, samples):
    """Cycles: how open each place lies, baked onto the atlas into the image each material is given.
    images: {material name: image}. hidden: objects that must not shade it (his body: it is not drawn)."""
    scene = bpy.context.scene
    mesh = obj.data
    keep = {"engine": scene.render.engine, "active": mesh.uv_layers.active.name,
            "render": next(l.name for l in mesh.uv_layers if l.active_render)}
    hid = [(o, o.hide_render) for o in hidden]
    for o, _ in hid:
        o.hide_render = True
    mesh.uv_layers.active = mesh.uv_layers[ATLAS]
    mesh.uv_layers[ATLAS].active_render = True
    added = []
    for material in mesh.materials:
        material.use_nodes = True
        node = material.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = images[material.name]
        for other in material.node_tree.nodes:
            other.select = False
        node.select = True
        material.node_tree.nodes.active = node
        added.append((material, node))
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.light_settings.distance = distance
    scene.render.bake.margin = 6
    scene.render.bake.use_clear = True
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    started = time.time()
    bpy.ops.object.bake(type="AO")
    for material, node in added:
        material.node_tree.nodes.remove(node)
    mesh.uv_layers.active = mesh.uv_layers[keep["active"]]
    mesh.uv_layers[keep["render"]].active_render = True
    scene.render.engine = keep["engine"]
    for o, was in hid:
        o.hide_render = was
    log(f"shade baked in {time.time() - started:.0f} s ({samples} samples, reach {distance * 100.0:.0f} cm)")


def _pixels(image):
    size = image.size[0]
    data = np.empty(size * size * 4, np.float32)
    image.pixels.foreach_get(data)
    return data.reshape(size, size, 4)


def _save(name, rgba, folder):
    size = rgba.shape[0]
    image = bpy.data.images.new(name, size, size, alpha=True, float_buffer=False)
    image.colorspace_settings.name = "Non-Color"
    image.alpha_mode = "CHANNEL_PACKED"
    image.pixels.foreach_set(np.clip(rgba, 0.0, 1.0).astype(np.float32).ravel())
    image.filepath_raw = os.path.join(folder, name + ".png")
    image.file_format = "PNG"
    image.save()
    return image


def bake(obj, coat_materials, threads, seams, cm, folder, stem, hidden=(), coat_size=4096, rest_size=2048,
         shade_size=2048, samples=24):
    """Bakes the two detail maps (see the top of this file) and saves them as T_<stem>_CoatDetail.png and
    T_<stem>_RestDetail.png in `folder`. threads / seams: [(positions (n, 3), half widths cm (n,))] on the coat's
    leather. Returns {"coat": image, "rest": image, facts...}."""
    mesh = obj.data
    coat_slots = {i for i, m in enumerate(mesh.materials) if m.name in coat_materials}
    rest_slots = set(range(len(mesh.materials))) - coat_slots
    wear = wear_of(mesh, cm)

    shade = {"coat": bpy.data.images.new("shade_coat", shade_size, shade_size, alpha=False, float_buffer=True),
             "rest": bpy.data.images.new("shade_rest", shade_size, shade_size, alpha=False, float_buffer=True)}
    for image in shade.values():
        image.colorspace_settings.name = "Non-Color"
    bake_shade(obj, {m.name: shade["coat" if i in coat_slots else "rest"] for i, m in enumerate(mesh.materials)},
               hidden, 0.07, samples)

    result = {}
    for part, slots, size, lines in (("coat", coat_slots, coat_size, True), ("rest", rest_slots, rest_size, False)):
        started = time.time()
        uvs, places, verts = _corner_arrays(mesh, slots)
        values = np.concatenate([places, wear[verts][..., None]], axis=2)
        drawn, hit = raster(size, uvs, values)
        # A texel's size on the cloth: from the triangles' areas on the cloth and on the map.
        area_3d = 0.5 * np.linalg.norm(np.cross(places[:, 1] - places[:, 0], places[:, 2] - places[:, 0]), axis=1).sum() / (cm * cm)
        e1, e2 = uvs[:, 1] - uvs[:, 0], uvs[:, 2] - uvs[:, 0]
        area_uv = 0.5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum()
        texel = math.sqrt(area_3d / max(area_uv, 1e-9)) / size
        rgba = np.zeros((size, size, 4), np.float32)
        ao = _pixels(shade[part])[..., 0]
        if ao.shape[0] != size:
            ao = np.kron(ao, np.ones((size // ao.shape[0],) * 2, np.float32))
        rgba[..., 0] = ao
        rgba[..., 1] = spread(drawn[..., 3:4], hit)[..., 0]
        if lines:
            position = drawn[..., :3]
            rgba[..., 2] = spread(line_mask(position, hit, threads, cm, texel, THREAD_EDGE)[..., None], hit, 3)[..., 0]
            rgba[..., 3] = spread(line_mask(position, hit, seams, cm, texel)[..., None], hit, 3)[..., 0]
        stitched = (rgba[..., 3] > 0.5).mean()
        rgba[..., 3] = 1.0 - rgba[..., 3]                   # stored upside down: see the top of this file
        name = f"T_{stem}_{'Coat' if part == 'coat' else 'Rest'}Detail"
        result[part] = _save(name, rgba, folder)
        covered = hit.mean()
        log(f"{name}: {size} x {size}, {covered * 100.0:.0f} % of it used, {area_3d / 10000.0:.2f} m2 of surface, "
            f"a texel is {texel * 10.0:.2f} mm" + (f", thread on {(rgba[..., 2] > 0.5 * THREAD_EDGE).mean() * 100.0:.1f} % of it, stitches on {stitched * 100.0:.1f} %" if lines else "")
            + f" ({time.time() - started:.0f} s)")
        result[part + "_texel_mm"] = round(texel * 10.0, 3)
    for image in shade.values():
        bpy.data.images.remove(image)
    return result


# ---------------------------------------------------------------- the preview in Blender
def _mix(tree, blend="MIX"):
    """A colour mix node: returns (the factor, colour A and colour B inputs, the result output)."""
    node = tree.nodes.new("ShaderNodeMix")
    node.data_type = "RGBA"
    node.blend_type = blend
    ins = {i.identifier: i for i in node.inputs}
    outs = {o.identifier: o for o in node.outputs}
    return ins["Factor_Float"], ins["A_Color"], ins["B_Color"], outs["Result_Color"]


def show(obj, images, coat_materials, silver=(0.72, 0.745, 0.785, 1.0)):
    """Lays the detail maps over the preview materials in Blender, roughly as the game's material does: shade
    darkens, wear lightens and roughens, thread turns the leather to silver."""
    for material in obj.data.materials:
        tree = material.node_tree
        shader = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if shader is None:
            continue
        is_coat = material.name in coat_materials
        uv = tree.nodes.new("ShaderNodeUVMap")
        uv.uv_map = ATLAS
        tex = tree.nodes.new("ShaderNodeTexImage")
        tex.image = images["coat" if is_coat else "rest"]
        tree.links.new(uv.outputs["UV"], tex.inputs["Vector"])
        split = tree.nodes.new("ShaderNodeSeparateColor")
        tree.links.new(tex.outputs["Color"], split.inputs["Color"])
        base = tuple(shader.inputs["Base Color"].default_value)
        rough = shader.inputs["Roughness"].default_value
        metal = shader.inputs["Metallic"].default_value
        fac, a, b, worn = _mix(tree)                          # wear: toward a lighter, greyer leather
        a.default_value = base
        b.default_value = tuple(min(1.0, c * 2.2 + 0.05) for c in base[:3]) + (1.0,)
        tree.links.new(split.outputs["Green"], fac)
        fac, a, b, colour = _mix(tree, "MULTIPLY")            # shade
        fac.default_value = 0.85
        tree.links.new(worn, a)
        tree.links.new(split.outputs["Red"], b)
        if is_coat:
            fac, a, b, stitched = _mix(tree)                  # stitches: a lighter thread in the leather
            b.default_value = (0.16, 0.16, 0.17, 1.0)
            tree.links.new(colour, a)
            flip = tree.nodes.new("ShaderNodeMath")           # the map holds 1 - stitching
            flip.operation = "SUBTRACT"
            flip.inputs[0].default_value = 1.0
            tree.links.new(tex.outputs["Alpha"], flip.inputs[1])
            tree.links.new(flip.outputs["Value"], fac)
            fac, a, b, colour = _mix(tree)                    # silver thread
            b.default_value = silver
            tree.links.new(stitched, a)
            thread = tree.nodes.new("ShaderNodeMath")         # is thread: the channel over its value at an edge
            thread.operation = "DIVIDE"
            thread.use_clamp = True
            thread.inputs[1].default_value = THREAD_EDGE
            tree.links.new(split.outputs["Blue"], thread.inputs[0])
            tree.links.new(thread.outputs["Value"], fac)
            for socket, low, high in (("Metallic", metal, 1.0), ("Roughness", rough, 0.42)):
                ramp = tree.nodes.new("ShaderNodeMapRange")
                ramp.inputs["To Min"].default_value = low
                ramp.inputs["To Max"].default_value = high
                tree.links.new(thread.outputs["Value"], ramp.inputs["Value"])
                tree.links.new(ramp.outputs["Result"], shader.inputs[socket])
        tree.links.new(colour, shader.inputs["Base Color"])
