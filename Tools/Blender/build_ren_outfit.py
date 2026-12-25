"""Vaultborn - builds the hero's outfit around his own body (Docs/CHARACTER_DESIGN.md, section 4).

Kael's design: a long black leather combat coat with a royal-blue lining and a high standing collar, a fitted
black shirt, black trousers, combat boots, leather gloves, belts, silver trim and a little silver armour on one
shoulder and one forearm. Original cut; the reference games give the mood only.
In the game this outfit replaces the T-shirt and shorts his MetaHuman was built with (they are only used here,
as part of the shape the clothes are fitted to).

How it works:
  1. Unreal exports his body and his built T-shirt and shorts (Tools/Unreal/export_ren_body.py). The body has no
     skin under those clothes (MetaHuman Creator removes it), so body + clothes together are his "dressed shape".
  2. A smooth one-piece figure is shrunk onto that dressed shape (the "envelope"). Every point of it takes the
     bone weights of the surface under it, so it bends where he bends.
  3. The coat and the trousers are cut out of the envelope, pushed outward and smoothed; the coat's body is then
     "draped" (it spans from one high point of his body to the next and falls straight to the belt, as leather
     does, instead of clinging). Gloves and boots are cut from his own skin (hands, shins and feet are there).
     Coat tails, collar, cuffs, belts and buckles are generated and given weights by rule. The shirt's neck band
     comes from the envelope and is fitted to his real neck; the armour plates are patches of the coat's own
     surface, lifted off it.

    blender -b --factory-startup --python Tools/Blender/build_ren_outfit.py
    options after "--":  --revision open|closed   --body <fbx>   --clothes <fbx or "none">   --out <folder>   --no-render
                         --tint   (for finding faults only: every part in its own loud colour; never for the game)

Two revisions (the user's visual correction of 2026-12-24; Docs/Source/Kael_Visual_Fix/02_Kael.png leads):
  open    (default) the coat worn OPEN over a complete fitted shirt that is open at the throat; lapels; plain
          sleeve ends; four long separate tails; belts on the trousers and a half belt across the coat's back; no
          armour plates, no clasps, no turned-back cuffs. His dressed shape is first taken in where the T-shirt
          and shorts he was built with hang loose (waist, hips, thighs, upper arms), so every garment sits closer.
          The sleeves are set in by rule (set_in_sleeves): with his arms down nothing stands out at the armpits.
          The shirt lies inside the coat and moves with it (wear_under). The boots follow his instep.
          Written to Art/Characters/Ren/OutfitOpen/ as SKM_Ren_OutfitOpen.fbx, Ren_OutfitOpen.json, ...
  closed  the outfit as it was until then (a coat that closes with clasps, blue cuffs, arm plates), kept as the
          fallback. Written to Art/Characters/Ren/Outfit/ as SKM_Ren_Outfit.fbx, Ren_Outfit.json, ...
What follows describes both; where they differ it says so.

     Silver embroidery is laid on the coat as raised cord: our own mark of the eclipse on the back, a small one
     on the chest, and a band of pointed arches round the hem. It takes the weights of the leather under it.
  4. The coat tails hang on chains of bones of their own (tail_*), added to the body's skeleton below the hips.
     The game moves those chains (UVBSwingingMeshComponent): they hang, swing, trail behind him and stay off his
     legs. Here they only rest in the shape the tails were built in.

Output (Art/Characters/Ren/Outfit/): SKM_Ren_Outfit.fbx (skinned to the body's skeleton plus the tail chains;
material slots Ren_*), Ren_Outfit.json (numbers the Unreal script needs: texture scale, the tail chains, how thick
his legs are), Ren_Outfit.blend, Ren_Outfit_*.png (previews).

Honest limits: the previews do not simulate the tails; in the posed pictures they are only swung outward by hand
to show how they bend (a thigh may show through a tail there: the game keeps them apart). Surfaces are plain
materials here; Unreal has its own (setup_ren_look.py). Two runs of this script do not give byte-identical files
(Blender orders some cuts by memory address): the same shape, a few points more or less.
"""

import json
import math
import os
import sys
from collections import defaultdict

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d
from mathutils.interpolate import poly_3d_calc

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import ren_outfit_maps as maps          # noqa: E402  (the atlas, the baked detail maps and the drawn embroidery)
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def option(name, default):
    return ARGV[ARGV.index(name) + 1] if name in ARGV else default


REVISION = option("--revision", "open")
if REVISION not in ("open", "closed"):
    raise SystemExit(f"[RenOutfit] unknown revision '{REVISION}': open or closed")
OPEN = REVISION == "open"
STEM = "Ren_OutfitOpen" if OPEN else "Ren_Outfit"      # the files are SKM_<stem>.fbx, <stem>.json, <stem>.blend, <stem>_<view>.png

BODY_DIR = os.path.join(ROOT, "Art", "Characters", "Ren", "Body")
BODY_FBX = option("--body", os.path.join(BODY_DIR, "SKM_Ren_Body.fbx"))
CLOTHES_FBX = option("--clothes", os.path.join(BODY_DIR, "SKM_Ren_BuiltClothes.fbx"))
HEAD_FBX = option("--head", os.path.join(BODY_DIR, "SKM_Ren_Head.fbx"))
OUT_DIR = option("--out", os.path.join(ROOT, "Art", "Characters", "Ren", "OutfitOpen" if OPEN else "Outfit"))
DO_RENDER = "--no-render" not in ARGV


def log(msg):
    print(f"[RenOutfit] {msg}")


# ---------------------------------------------------------------- the design, in centimetres
ENVELOPE_OFF = 0.3          # the envelope sits this far off his dressed shape
TROUSERS_OFF, TROUSERS_MIN = 1.5, 0.9       # how far each garment sits off what is under it
BOOT_FOOT_OFF, BOOT_SHAFT_OFF, BOOT_MIN = 1.6, 2.2, 1.3
GLOVE_OFF = 0.35
COAT_OFF, COAT_MIN = 2.0, 1.5
SLEEVE_OFF, CUFF_OFF = 1.9, 2.8
COAT_THICK = 0.35           # leather outside, lining inside
SKIRT_FLARE = 0.15          # cm outward per cm down
SKIRT_FOLDS, SKIRT_FOLD_DEPTH = 9, 1.5
FRONT_SPLIT = 4.0           # the coat closes on a line this far to his left of centre; the tails part there
FRONT_OPEN_HEM = 10.0       # how far each front edge has swept aside at the hem
VENT_FROM = 12.0            # the back vent starts this far below the belt
TAIL_CHAINS = 6             # chains of loose bones down each half of the tails (from a front edge round to the vent)
TAIL_LINKS = 5              # links in a chain; the game swings them
TAIL_PREFIX = "tail"        # bones tail_<half: a or b><chain>_<link>; a chain's last bone is its free end, with no cloth on it
COLLAR_HEIGHT = 8.0
COLLAR_RADIUS, COLLAR_TAPER = 8.2, 0.08   # the collar's oval at its foot; cm narrower per cm up
COLLAR_GAP = 1.3            # at least this far off his neck and jaw
COLLAR_DIP = 0.55           # how much lower the collar is under his chin (his jaw starts 4.5 cm above its foot)
COLLAR_NOTCH = 1.4          # the collar starts this far either side of the closing line
COLLAR_OPEN = 2.4           # the collar is open where the coat closes: each front point leans this far aside at the top
SHIRT_NECK = 4.0            # the shirt's neck band ends this far above the foot of the collar
SHIRT_OFF = 0.45            # how far the shirt sits off his skin
NECK_KEEP, NECK_KEEP_BACK = 4.5, 8.0    # his neck counts as part of his dressed shape up to this far above the neck bone
DRAPE_FADE = 8.0            # the drape of the coat's body fades out over this height above the armpits
PLATE_OFF, PLATE_THICK = 0.8, 0.3      # armour: how far a plate stands off the coat, and how thick it is
CUFF_LENGTH = 6.5
BELT_WIDTH, SWORD_BELT_WIDTH = 4.6, 2.6
BINDING = 0.9              # width of the silver binding along the coat's edges
EMBROIDERY = True           # silver cord laid on the coat: the eclipse mark on the back, a small one on the chest, arches round the hem
CORD = 0.7                  # width of an embroidered cord; much thinner and it vanishes at the distance the game's camera keeps
CORD_LIFT = 0.16            # how far a cord stands off the leather
BAND_BASE = 2.0             # the hem's row of arches starts this far above the hem,
BAND_ARCH = 2.8             # each arch is this high
BAND_PERIOD = 4.4           # and about this wide;
BAND_TOP = 6.0              # the straight cord above them
BAND_INSET = 1.8            # the band stops this far short of the tails' front edges and of the back vent
SOLE_TOP = 1.8             # the boot's sole is this thick
UV_SPAN = 100.0             # centimetres of cloth one texture square covers (Unreal tiles it from there)
TAIL_HALVES = 2             # separate sheets of tail: the two halves either side of the back vent
COLLAR_TIP = (0.3, 7.0)     # an open collar's front points: how much lower they are, and over how many cm from each end

if OPEN:
    # ---- the open revision: closer to the body, a coat that hangs open, four long tails
    TROUSERS_OFF, TROUSERS_MIN = 0.9, 0.5
    BOOT_FOOT_OFF, BOOT_SHAFT_OFF, BOOT_MIN = 1.0, 1.4, 0.8
    COAT_OFF, COAT_MIN = 1.5, 1.05
    SLEEVE_OFF, CUFF_OFF = 1.0, 1.6         # CUFF_OFF: how far the sleeve's plain end stands off his wrist
                                            # (SLEEVE_OFF 1.3 read as a padded upper sleeve in the game)
    SKIRT_FLARE = 0.13
    FRONT_OPEN_HEM = 6.0
    TAIL_HALVES, TAIL_CHAINS, TAIL_LINKS = 4, 4, 6      # four tails (front left, back left, back right, front right)
    COLLAR_HEIGHT = 8.5
    COLLAR_RADIUS, COLLAR_TAPER = 8.8, -0.05            # it stands off his neck and widens a little upward
    COLLAR_DIP, COLLAR_OPEN = 0.15, 2.0
    COLLAR_TIP = (0.7, 13.0)                            # its two front points are lower, over a longer stretch
    SKIRT_FOLD_DEPTH = 2.4
    BINDING = 0.8
# His dressed shape taken in (open revision): the T-shirt and shorts he was built with hang loose, and there is no
# skin under them to measure, so these are a tailor's estimates. Centimetres toward the middle of the trunk or limb.
TAILOR_WAIST = (2.4, 1.8, 1.5)      # at the waist: at his sides, in front, behind
TAILOR_HIPS = 1.2                   # round the hips
TAILOR_THIGH = 2.0                  # round the thigh, under the shorts
TAILOR_SLEEVE = 1.2                 # round the upper arm, under the T-shirt's sleeve: at least this much (see tailor)
TAILOR_SLEEVE_MOST = 0.4            # of the upper arm's thickness at most (the sleeve hangs looser than the rest)
SLEEVE_CLOTH = 0.35                 # what a sleeve that fits keeps between itself and the arm
TAILOR_MOST = 0.22                  # never more than this part of a limb's own thickness
FRONT_GAP_NECK, FRONT_GAP_HIP = 4.2, 7.5    # half the width the coat stands open: at the foot of the collar, at the hips
FRONT_LINED = 9.0           # the coat's body keeps its lining this far back from its two front edges (it can be seen there)
SLEEVE_LINED = 7.0          # and the sleeves their inside this far up from their ends
HEM_HEIGHT = 21.0           # the open coat's tails end this far above the ground
SIDE_SLIT_FROM = 16.0       # the slits at his sides start this far below the hips' seam (the back vent at VENT_FROM)
SHIRT_V = 153.5             # the shirt's open neck comes to a point at this height (his skin ends at 150)
SHIRT_V_SPREAD, SHIRT_V_RISE = 6.0, 7.5     # the slope of the two edges of that opening: this far aside for this far up
SHIRT_TUCK = 7.0            # the shirt goes on this far below the belt, inside the trousers
SLEEVE_FOLDS = 0.5          # depth of the folds where the sleeve gathers at the elbow (0.28 could not be seen)
TRUNK_FOLDS = 0.38          # depth of the folds where the coat is pushed together at the waist
ANKLE_CREASES = 0.24        # depth of the creases across the front of a boot's ankle
LAPEL_WIDTH, LAPEL_LENGTH, LAPEL_THICK = 5.2, 27.0, 0.22       # the lapels: widest at the top, down the front edge this far
BACK_BELT = 3.4             # width of the half belt across the coat's back

# Materials: slot name -> (colour as on the design sheet, metallic, roughness). Slot names are what Unreal sees.
MATERIALS = {
    "Ren_Shirt": ("#0C0C0F", 0.0, 0.85),
    "Ren_Coat": ("#101114", 0.0, 0.42),
    "Ren_Lining": ("#234D9B", 0.0, 0.55),
    "Ren_Trim": ("#B8BEC8", 1.0, 0.38),
    "Ren_Accent": ("#101D42", 0.0, 0.50),
    "Ren_Trousers": ("#0E0E11", 0.0, 0.78),
    "Ren_Boots": ("#141316", 0.0, 0.40),
    "Ren_Sole": ("#060607", 0.0, 0.90),
    "Ren_Gloves": ("#121114", 0.0, 0.46),
    "Ren_Belt": ("#252328", 0.0, 0.50),
    "Ren_Silver": ("#B8BEC8", 1.0, 0.30),
}
if OPEN:        # matte, grainy leather and a midnight lining (the sheet: navy only inside, no bright blue bands)
    MATERIALS.update({"Ren_Coat": ("#0F1013", 0.0, 0.62), "Ren_Lining": ("#15275F", 0.0, 0.50),
                      "Ren_Boots": ("#121114", 0.0, 0.55), "Ren_Gloves": ("#111013", 0.0, 0.58)})
TINT = "--tint" in ARGV     # for finding faults only: every part in its own loud colour, to see which one comes through which
# The open revision's maps of its own (Tools/Blender/ren_outfit_maps.py): a second set of texture coordinates and two
# baked detail maps; the embroidery along the coat's edges is drawn into them as thread, not built as cord.
DO_MAPS = OPEN and not TINT and "--no-maps" not in ARGV
if TINT:
    MATERIALS.update({"Ren_Shirt": ("#FF2020", 0.0, 0.8), "Ren_Yoke": ("#FF20FF", 0.0, 0.8), "Ren_Trim": ("#FFE020", 0.0, 0.6),
                      "Ren_Welt": ("#101010", 0.0, 0.8),
                      "Ren_Belt": ("#20C040", 0.0, 0.6), "Ren_Trousers": ("#2060FF", 0.0, 0.8), "Ren_Silver": ("#FF9020", 0.0, 0.6),
                      "Ren_Coat": ("#8A8D94", 0.0, 0.7), "Ren_Lining": ("#20D0D0", 0.0, 0.7)})

MAIN_BONES = {"pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head"}
for _s in "lr":
    MAIN_BONES |= {f"{b}_{_s}" for b in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")}


# ---------------------------------------------------------------- small helpers
def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))) if b != a else float(x >= b)
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def mix_weights(a, b, t):
    out = defaultdict(float)
    for g, w in a.items():
        out[g] += w * (1.0 - t)
    for g, w in b.items():
        out[g] += w * t
    return {g: w for g, w in out.items() if w > 1e-4}


def srgb(hex_colour):
    def channel(c):
        c = int(c, 16) / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    h = hex_colour.lstrip("#")
    return (channel(h[0:2]), channel(h[2:4]), channel(h[4:6]))


def order_chains(edges):
    """Edges that form open runs or closed rings -> [(verts in order, closed)]."""
    near = defaultdict(list)
    for e in edges:
        a, b = e.verts
        near[a].append(b)
        near[b].append(a)
    left = set(near)

    def walk(start):
        chain, cur = [start], start
        left.discard(start)
        while True:
            nxt = next((n for n in near[cur] if n in left), None)
            if nxt is None:
                return chain
            chain.append(nxt)
            left.discard(nxt)
            cur = nxt

    chains = []
    for v in [v for v in near if len(near[v]) == 1]:
        if v in left:
            chains.append((walk(v), False))
    while left:
        chain = walk(next(iter(left)))
        chains.append((chain, len(chain) > 2 and chain[0] in near[chain[-1]]))
    return chains


# ---------------------------------------------------------------- load his body and what he wears
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def load(path):
    """Imports a skinned mesh as Unreal wrote it. Returns (armature, mesh)."""
    if not os.path.isfile(path):
        raise SystemExit(f"[RenOutfit] missing {path}: run Tools/Unreal/export_ren_body.py first")
    before = set(scene.objects)
    bpy.ops.import_scene.fbx(filepath=path, use_anim=False, ignore_leaf_bones=False, use_custom_normals=True)
    new = [o for o in scene.objects if o not in before]
    meshes = sorted((o for o in new if o.type == "MESH"), key=lambda o: -len(o.data.vertices))
    for extra in meshes[1:]:
        bpy.data.objects.remove(extra)          # lower detail levels, if the file had any
    return next(o for o in new if o.type == "ARMATURE"), meshes[0]


arm, body = load(BODY_FBX)
built = None
if CLOTHES_FBX.lower() != "none":
    built_arm, built = load(CLOTHES_FBX)
head = None             # his head and neck: for the collar's clearance and for the previews
HEAD_SKIN, HEAD_SKIN_BVH = None, None
if HEAD_FBX.lower() != "none" and os.path.isfile(HEAD_FBX):
    head_arm, head = load(HEAD_FBX)
bpy.context.view_layer.update()

BONE_TO_MESH = body.matrix_world.inverted() @ arm.matrix_world
CM = 0.01 / body.matrix_world.to_scale().z          # mesh units per centimetre


def bone(name):
    return BONE_TO_MESH @ arm.data.bones[name].head_local


UP = (body.matrix_world.inverted().to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
LEFT = bone("thigh_l") - bone("thigh_r")
LEFT = (LEFT - UP * LEFT.dot(UP)).normalized()
FWD = LEFT.cross(UP).normalized()
if (bone("ball_l") - bone("foot_l")).dot(FWD) < 0.0:
    raise SystemExit("[RenOutfit] the body does not face the way its feet point: check the FBX axes")
GROUND = min(v.co.dot(UP) for v in body.data.vertices)


def X(p):
    return p.dot(LEFT) / CM


def Y(p):
    return p.dot(FWD) / CM


def Z(p):
    return (p.dot(UP) - GROUND) / CM


def at(x, y, z):
    """A point from centimetres: x to his left, y forward, z above the ground."""
    return LEFT * (x * CM) + FWD * (y * CM) + UP * (z * CM + GROUND)


def along(x, y, z):
    return (LEFT * x + FWD * y + UP * z) * CM


# One list of bones for everything made here: every bone of the skeleton, in the skeleton's order.
BONES = [b.name for b in arm.data.bones]
GROUP = {name: index for index, name in enumerate(BONES)}
GROUP_MAIN = []
for _name in BONES:
    _b = arm.data.bones[_name]
    while _b is not None and _b.name not in MAIN_BONES:
        _b = _b.parent
    GROUP_MAIN.append(_b.name if _b else None)


def tail_name(half, chain, link):
    return f"{TAIL_PREFIX}_{'abcdefgh'[half]}{chain:02d}_{link}"


# The tails' own chains join the list now (the cloth is weighted to them by name) and the skeleton once the tails
# are built and it is known where they hang (add_tail_bones). For every rule that sorts cloth by body part they
# count as the hips.
TAILS = []                  # per chain: {"names": bones from the belt down, "points": where each starts, "out": outward}
TAIL_PANELS = []            # per sheet of tail: a point in its middle near the hem (the hem's embroidery looks for it)
for _half in range(TAIL_HALVES):
    for _chain in range(TAIL_CHAINS):
        for _link in range(TAIL_LINKS + 1):
            GROUP[tail_name(_half, _chain, _link)] = len(BONES)
            BONES.append(tail_name(_half, _chain, _link))
            GROUP_MAIN.append("pelvis")


def skinned_bmesh(obj, into=None, matrix=None, other_bones=None):
    """The mesh as a bmesh whose weights use the shared bone list (added to `into` if given).
    matrix: moves the points into the body's space. other_bones: the bone that stands in for bones the body's
    skeleton does not have (the head's mesh is skinned to face bones as well)."""
    bm = into or bmesh.new()
    first = len(bm.verts)
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    dl = bm.verts.layers.deform.verify()
    to_shared = [GROUP[g.name] if g.name in GROUP or other_bones is None else GROUP[other_bones] for g in obj.vertex_groups]
    for index in range(first, len(bm.verts)):
        v = bm.verts[index]
        if matrix is not None:
            v.co = matrix @ v.co
        weights = defaultdict(float)
        for g, w in v[dl].items():
            weights[to_shared[g]] += w
        v[dl].clear()
        for g, w in weights.items():
            v[dl][g] = w
    return bm


def prepare(bm):
    """Layers every garment source carries: which cut an edge vertex lies on, and the outward normal."""
    bm.normal_update()
    bm.verts.layers.deform.verify()
    bm.verts.layers.int.new("planes")
    n0 = bm.verts.layers.float_vector.new("n0")
    for v in bm.verts:
        v[n0] = v.normal
    return bm


def mains(v, dl):
    """A vertex's weights added up by main bone (twist and helper bones count for the limb they sit on)."""
    out = defaultdict(float)
    for gi, w in v[dl].items():
        m = GROUP_MAIN[gi]
        if m:
            out[m] += w
    return out


def total(m, names):
    return sum(m.get(n, 0.0) for n in names)


def arm_weight(m, s):
    return total(m, (f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}"))


def arms_weight(m):
    return arm_weight(m, "l") + arm_weight(m, "r")


def leg_weight(m, s=None):
    sides = (s,) if s else ("l", "r")
    return sum(total(m, (f"thigh_{k}", f"calf_{k}", f"foot_{k}", f"ball_{k}")) for k in sides)


WAIST = Z(bone("spine_01")) + 3.0
KNEE = Z(bone("calf_l"))


def tailor(bm, first, last):
    """Takes in the clothes he was built with (points first..last of the dressed shape) where they hang loose:
    the T-shirt at the waist and round the upper arms, the shorts round the hips and thighs. Everything made
    afterwards is fitted to this shape, so the shirt, the trousers and the coat sit as close as tailored ones.
    Nothing above the chest is touched: there his real skin (the head's mesh) is what the clothes lie on."""
    dl = bm.verts.layers.deform.verify()
    bm.verts.ensure_lookup_table()
    cloth = [bm.verts[i] for i in range(first, last)]
    weights = {v: mains(v, dl) for v in cloth}
    hem = min((Z(v.co) for v in cloth if leg_weight(weights[v]) > 0.5), default=KNEE + 12.0)   # where the shorts end
    limbs = {}
    for s in "lr":
        limbs["leg", s] = (bone(f"thigh_{s}"), (bone(f"calf_{s}") - bone(f"thigh_{s}")).normalized())
        limbs["arm", s] = (bone(f"upperarm_{s}"), (bone(f"lowerarm_{s}") - bone(f"upperarm_{s}")).normalized())

    def toward(v, part, s, amount):
        """A move of `amount` cm toward the middle line of a limb, never more than TAILOR_MOST of its thickness."""
        start, axis = limbs[part, s]
        off = (v.co - start) - axis * (v.co - start).dot(axis)
        reach = off.length / CM
        return -off.normalized() * (min(amount, TAILOR_MOST * reach) * CM) if reach > 1e-4 else Vector((0.0, 0.0, 0.0))

    # The T-shirt's sleeves. Below a sleeve's hem the arm is bare, so there its real thickness is known; the
    # sleeve's own thickness just above the hem then says how far the sleeve stands off the arm. That much, less
    # what a fitting sleeve keeps, is taken in round the upper arm (the fixed estimate was too little: every
    # garment made over it, the coat's sleeve above all, came out too full between shoulder and elbow). Toward
    # the shoulder it runs out to the fixed estimate: a T-shirt lies on the shoulders it hangs from.
    bm.verts.ensure_lookup_table()
    sleeve_in = {}
    for s in "lr":
        start, axis = limbs["arm", s]

        def place(co, start=start, axis=axis):
            """(cm along the upper arm from the shoulder, cm out from its middle line)."""
            rel = co - start
            t = rel.dot(axis)
            return t / CM, (rel - axis * t).length / CM

        sleeve = [place(v.co) for v in cloth if arm_weight(weights[v], s) > 0.5]
        if not sleeve:
            continue
        hem_t = max(t for t, _r in sleeve)
        cloth_r = [r for t, r in sleeve if hem_t - 3.0 <= t <= hem_t - 0.3]
        skin_r = [r for t, r in (place(bm.verts[i].co) for i in range(first)
                                 if arm_weight(mains(bm.verts[i], dl), s) > 0.5)
                  if hem_t + 0.3 <= t <= hem_t + 3.0]
        if not cloth_r or not skin_r:
            log(f"T-shirt sleeve {s}: no bare arm found below its hem ({hem_t:.1f} cm down the arm); the fixed estimate stays")
            continue
        loose = sum(cloth_r) / len(cloth_r) - sum(skin_r) / len(skin_r)
        sleeve_in[s] = (hem_t, max(TAILOR_SLEEVE, loose - SLEEVE_CLOTH), place)
        log(f"T-shirt sleeve {s}: it ends {hem_t:.1f} cm down the upper arm; the bare arm below is "
            f"{sum(skin_r) / len(skin_r):.1f} cm thick from its middle line, the sleeve above {sum(cloth_r) / len(cloth_r):.1f}: "
            f"it stands {loose:.1f} cm off him and is taken in by {sleeve_in[s][1]:.1f} cm (the fixed estimate was {TAILOR_SLEEVE})")

    axis_y = (Y(bone("pelvis")) + Y(bone("spine_03"))) / 2.0
    moved, most = 0, 0.0
    for v in cloth:
        m = weights[v]
        z = Z(v.co)
        move = Vector((0.0, 0.0, 0.0))
        legs, arms = leg_weight(m), arms_weight(m)
        # The trunk: toward its own middle line. Most at the waist, less round the hips, nothing from the chest up
        # and nothing at the crotch.
        x, y = X(v.co), Y(v.co) - axis_y
        reach = math.hypot(x, y)
        if reach > 1.0 and legs < 1.0 and arms < 1.0:
            side = abs(x) / reach
            waist = lerp(TAILOR_WAIST[1] if y > 0.0 else TAILOR_WAIST[2], TAILOR_WAIST[0], side * side)
            amount = lerp(TAILOR_HIPS, waist, smoothstep(WAIST - 11.5, WAIST - 1.5, z))
            amount *= smoothstep(WAIST - 24.0, WAIST - 15.0, z) * (1.0 - smoothstep(WAIST + 10.0, WAIST + 30.0, z))
            amount = min(amount, TAILOR_MOST * reach) * (1.0 - legs) * (1.0 - arms)
            move -= (LEFT * (x / reach) + FWD * (y / reach)) * (amount * CM)
        for s in "lr":
            w = leg_weight(m, s)
            if w > 0.0 and z > hem:                 # the shorts: closer round the thigh, running out at their hem
                move += toward(v, "leg", s, TAILOR_THIGH * smoothstep(hem, hem + 8.0, z)) * w
            w = arm_weight(m, s)
            if w > 0.0:                             # the T-shirt's sleeve: closer round the upper arm
                if s in sleeve_in:
                    _hem, take, place = sleeve_in[s]
                    t, reach = place(v.co)
                    amount = lerp(TAILOR_SLEEVE, take, smoothstep(-3.0, 5.0, t))
                    start, axis = limbs["arm", s]
                    off = (v.co - start) - axis * (v.co - start).dot(axis)
                    if reach > 1e-4:
                        move -= off.normalized() * (min(amount, TAILOR_SLEEVE_MOST * reach) * CM) * smoothstep(0.15, 0.7, w)
                else:
                    move += toward(v, "arm", s, TAILOR_SLEEVE) * smoothstep(0.15, 0.7, w)
        if move.length > 1e-5 * CM:
            v.co += move
            moved += 1
            most = max(most, move.length / CM)
    # Over his collarbones and shoulders his real skin is known (the head's mesh reaches down over them), and the
    # T-shirt stands about a centimetre off it. There the built clothes are laid onto that skin, so that the shirt
    # meets his throat instead of floating in front of it. Not near the skin's lower rim: below it there is none.
    laid = 0
    if HEAD_SKIN_BVH is not None:
        rim = [v.co.copy() for v in HEAD_SKIN.verts if v.is_boundary and Z(v.co) < Z(bone("neck_01")) - 2.0]
        for v in cloth:
            loc, normal, _, gap = HEAD_SKIN_BVH.find_nearest(v.co)
            if loc is None or gap > 4.0 * CM or not rim:
                continue
            from_rim = min((loc - p).length for p in rim) / CM
            share = smoothstep(0.5, 4.0, from_rim) * (1.0 - smoothstep(2.5, 4.0, gap / CM))
            if share > 0.0:
                v.co = v.co.lerp(loc + normal * (0.25 * CM), share)
                laid += 1
    log(f"dressed shape taken in: {moved} of {len(cloth)} points of the built clothes moved, the most by {most:.1f} cm; "
        f"the shorts end at {hem:.1f} cm; {laid} points laid onto his skin at the collarbones")


body_bm = prepare(skinned_bmesh(body))
# His dressed shape: the skin plus the built clothes, as one set of triangles.
dressed_bm = skinned_bmesh(body)
_built_points = None
if built is not None:
    _first = len(dressed_bm.verts)
    skinned_bmesh(built, dressed_bm)
    _built_points = (_first, len(dressed_bm.verts))
if head is not None:
    # His neck belongs to the head's mesh, not the body's. Without it the envelope has nothing to hold on to above
    # the shirt's neckline and its neck shrinks into a ragged lump. Only the neck: at the front his jaw starts
    # just above (NECK_KEEP), at the back the neck goes on up to the skull.
    _faces = len(dressed_bm.faces)
    skinned_bmesh(head, dressed_bm, body.matrix_world.inverted() @ head.matrix_world, "head")
    dressed_bm.faces.ensure_lookup_table()
    _neck = bone("neck_01")
    _too_high = lambda p: Z(p) > Z(_neck) + (NECK_KEEP if Y(p) > Y(_neck) + 4.0 else
                                             NECK_KEEP + (NECK_KEEP_BACK - NECK_KEEP) * min(1.0, (Y(_neck) + 4.0 - Y(p)) / 6.0))
    _dead = [f for f in dressed_bm.faces[_faces:] if any(_too_high(v.co) for v in f.verts)]
    bmesh.ops.delete(dressed_bm, geom=_dead, context="FACES")
    dressed_bm.faces.ensure_lookup_table()
    # The same faces once more on their own: the head's mesh reaches down over his collarbones, and in the game it
    # is drawn (the body is not). Clothes lying over it take ITS weights, so that it cannot push through them
    # when he lifts his arms.
    HEAD_SKIN = bmesh.new()
    _copy = {}
    _dl_from, _dl_to = dressed_bm.verts.layers.deform.verify(), HEAD_SKIN.verts.layers.deform.verify()
    for _f in dressed_bm.faces[_faces:]:
        for _v in _f.verts:
            if _v not in _copy:
                _copy[_v] = HEAD_SKIN.verts.new(_v.co)
                for _g, _w in _v[_dl_from].items():
                    _copy[_v][_dl_to][_g] = _w
        HEAD_SKIN.faces.new([_copy[_v] for _v in _f.verts])
    bmesh.ops.triangulate(HEAD_SKIN, faces=HEAD_SKIN.faces)
    HEAD_SKIN.faces.ensure_lookup_table()
    HEAD_SKIN_BVH = BVHTree.FromBMesh(HEAD_SKIN)
    log(f"neck: {len(dressed_bm.faces) - _faces} faces of the head's mesh count as his dressed shape "
        f"(up to {NECK_KEEP:.1f} cm above the neck bone at the front, {NECK_KEEP_BACK:.1f} cm at the back)")
if OPEN and _built_points is not None:
    tailor(dressed_bm, *_built_points)
bmesh.ops.triangulate(dressed_bm, faces=dressed_bm.faces)
dressed_bm.normal_update()
dressed_bm.faces.ensure_lookup_table()
DRESSED_DL = dressed_bm.verts.layers.deform.verify()
DRESSED_BVH = BVHTree.FromBMesh(dressed_bm)

log(f"body: {len(body_bm.verts)} verts, {len(body_bm.faces)} faces, top of the skin {max(Z(v.co) for v in body_bm.verts):.1f} cm; "
    f"dressed shape: {len(dressed_bm.faces)} triangles, top {max(Z(v.co) for v in dressed_bm.verts):.1f} cm; "
    f"{len(BONES)} bones; {CM:.3f} mesh units per cm")


# Where things sit on him.
BOOT_TOP = KNEE - 19.0
HEM = HEM_HEIGHT if OPEN else KNEE - 16.0
NECK_AT = bone("neck_01")
NECK_DIR = (bone("head") - bone("neck_01")).normalized()
SPINE_Y = Y(bone("spine_03"))
HIP_Y = Y(bone("pelvis"))
# The middle and size of his neck: from the neckline of the shirt he was built with (his head is not in the file).
# The neckline is that shirt's highest open edge; its middle is the middle of its extent, not of its points.
NECK_CENTRE, NECK_RADIUS = NECK_AT + FWD * (1.5 * CM), 7.2
if built is not None:
    _shirt = skinned_bmesh(built)
    _loops = [chain for chain, closed in order_chains([e for e in _shirt.edges if e.is_boundary]) if closed and len(chain) > 12]
    _loops = [c for c in _loops if min(Z(v.co) for v in c) > Z(NECK_AT) - 12.0]
    if _loops:
        _loop = max(_loops, key=lambda c: sum(Z(v.co) for v in c))
        _x, _y, _z = [X(v.co) for v in _loop], [Y(v.co) for v in _loop], [Z(v.co) for v in _loop]
        NECK_CENTRE = at((min(_x) + max(_x)) / 2.0, (min(_y) + max(_y)) / 2.0, sum(_z) / len(_z))
        _reach = sorted(((v.co - NECK_CENTRE) - NECK_DIR * (v.co - NECK_CENTRE).dot(NECK_DIR)).length / CM for v in _loop)
        NECK_RADIUS = _reach[len(_reach) // 2]
        log(f"neckline: {len(_loop)} points from {min(_z):.1f} to {max(_z):.1f} cm, {max(_x) - min(_x):.1f} cm wide, "
            f"{max(_y) - min(_y):.1f} cm deep")
    _shirt.free()
HEAD_BVH = None
if head is not None:
    _head_bm = bmesh.new()
    _head_bm.from_mesh(head.data)
    _head_bm.transform(body.matrix_world.inverted() @ head.matrix_world)
    bmesh.ops.triangulate(_head_bm, faces=_head_bm.faces)
    _head_bm.normal_update()
    HEAD_BVH = BVHTree.FromBMesh(_head_bm)
    log(f"head: {len(_head_bm.verts)} verts, from {min(Z(v.co) for v in _head_bm.verts):.1f} "
        f"to {max(Z(v.co) for v in _head_bm.verts):.1f} cm")


def head_reach(point, out):
    """How far his neck or jaw reaches from `point` in the direction `out`, in cm (0 if nothing is there)."""
    if HEAD_BVH is None:
        return 0.0
    hit, _, _, dist = HEAD_BVH.ray_cast(point + out * (30.0 * CM), -out, 30.0 * CM)
    return 0.0 if hit is None else 30.0 - dist / CM


ARM = {}
for _s in "lr":
    _hand, _elbow = bone(f"hand_{_s}"), bone(f"lowerarm_{_s}")
    ARM[_s] = {"hand": _hand, "elbow": _elbow, "dir": (_hand - _elbow).normalized()}
log(f"waist {WAIST:.1f}, knee {KNEE:.1f}, boot top {BOOT_TOP:.1f}, hem {HEM:.1f}, neck {Z(NECK_AT):.1f} cm above the ground; "
    f"neckline radius {NECK_RADIUS:.1f} cm, its middle {Y(NECK_CENTRE) - Y(NECK_AT):+.1f} cm in front of the neck bone")


def skin_points(where):
    """His skin's points that where(point, weights) accepts: what a garment has to keep covered."""
    dl = body_bm.verts.layers.deform.verify()
    return [v.co.copy() for v in body_bm.verts if where(v.co, mains(v, dl))]


def without_arms(bm):
    """A search tree over a shape without its arms: what the coat tails must stay clear of."""
    copy = bm.copy()
    dl = copy.verts.layers.deform.verify()
    dead = [f for f in copy.faces if sum(arms_weight(mains(v, dl)) for v in f.verts) / len(f.verts) > 0.5]
    bmesh.ops.delete(copy, geom=dead, context="FACES")
    return BVHTree.FromBMesh(copy)


LEGS_BVH = without_arms(dressed_bm)


# ---------------------------------------------------------------- the envelope: one smooth skin over the dressed shape
def weights_at(point):
    """The bone weights of the dressed shape at the place nearest to `point`: {bone number: weight}. Near the skin
    that belongs to his head's mesh (neck, collarbones), that skin's weights: see HEAD_SKIN."""
    loc, _, index, _ = DRESSED_BVH.find_nearest(point)
    face = dressed_bm.faces[index]
    shares = poly_3d_calc([fv.co for fv in face.verts], loc)
    weights = defaultdict(float)
    for fv, share in zip(face.verts, shares):
        for g, w in fv[DRESSED_DL].items():
            weights[g] += w * share
    if HEAD_SKIN_BVH is not None:
        loc, _, index, dist = HEAD_SKIN_BVH.find_nearest(point)
        lead = 1.0 - smoothstep(2.0, 6.0, dist / CM) if loc is not None else 0.0
        if lead > 0.0:
            face = HEAD_SKIN.faces[index]
            dl = HEAD_SKIN.verts.layers.deform.verify()
            for g in weights:
                weights[g] *= 1.0 - lead
            for fv, share in zip(face.verts, poly_3d_calc([fv.co for fv in face.verts], loc)):
                for g, w in fv[dl].items():
                    weights[g] += w * share * lead
    best = sorted(weights.items(), key=lambda kv: -kv[1])[:8]
    whole = sum(w for _, w in best) or 1.0
    return {g: w / whole for g, w in best if w / whole > 0.004}


def build_envelope():
    """A one-piece figure (trunk, arms to the wrists, legs to the ankles, a neck stub) shrunk onto the dressed shape."""
    up = UP * CM
    points, edges = [], []

    def chain(items, start=None):
        prev = start
        for pos, radius in items:
            points.append((pos, radius))
            if prev is not None:
                edges.append((prev, len(points) - 1))
            prev = len(points) - 1
        return prev

    shoulders = (bone("upperarm_l") + bone("upperarm_r")) / 2.0
    hips = chain([(bone("pelvis") - up * 5.0, (19.0, 13.5))])
    hub = chain([(bone("spine_01") + up * 2.0, (18.5, 13.5)), (bone("spine_03"), (19.5, 14.0)),
                 (bone("spine_04") + up * 8.0, (21.5, 15.5)), (shoulders, (16.0, 12.0))], hips)
    chain([(NECK_AT, (6.8, 6.8)), (NECK_AT + NECK_DIR * (7.0 * CM), (6.3, 6.3))], hub)
    for s in "lr":
        a = ARM[s]
        shoulder = bone(f"upperarm_{s}")
        chain([(shoulder, (8.5, 8.5)), ((shoulder + a["elbow"]) / 2.0, (8.0, 8.0)), (a["elbow"], (7.0, 7.0)),
               ((a["elbow"] + a["hand"]) / 2.0, (6.2, 6.2)), (a["hand"], (5.2, 5.2)), (a["hand"] + a["dir"] * (4.0 * CM), (4.6, 4.6))], hub)
        hip, knee, ankle = bone(f"thigh_{s}"), bone(f"calf_{s}"), bone(f"foot_{s}")
        chain([(hip - up * 3.0, (13.0, 13.0)), ((hip + knee) / 2.0, (12.0, 12.0)), (knee, (9.5, 9.5)),
               ((knee + ankle) / 2.0, (8.5, 8.5)), (ankle + up * 2.0, (6.5, 6.5)), (ankle - up * 4.0, (6.0, 6.0))], hips)

    mesh = bpy.data.meshes.new("Envelope")
    mesh.from_pydata([p for p, _ in points], edges, [])
    obj = bpy.data.objects.new("Envelope", mesh)
    scene.collection.objects.link(obj)
    obj.matrix_world = body.matrix_world.copy()
    bpy.context.view_layer.objects.active = obj
    obj.modifiers.new("Skin", "SKIN")
    for i, (_, radius) in enumerate(points):
        mesh.skin_vertices[0].data[i].radius = (radius[0] * CM, radius[1] * CM)
        mesh.skin_vertices[0].data[i].use_root = (i == 0)
    sub = obj.modifiers.new("Sub", "SUBSURF")
    sub.levels = 3
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Skin")
    bpy.ops.object.modifier_apply(modifier="Sub")

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bpy.data.objects.remove(obj)
    bm.normal_update()

    # Shrink: every point moves towards the dressed shape under it, then the whole is smoothed a little.
    # A point with nothing under it (the neck stub above the shirt's neckline) stays where the figure put it.
    for step in range(36):
        for v in bm.verts:
            loc, nrm, _, dist = DRESSED_BVH.find_nearest(v.co)
            if loc is None:
                continue
            away = v.co - loc
            inside = away.dot(nrm) < 0.0
            if not inside and dist > 1e-6 and away.normalized().dot(v.normal) < 0.4:
                continue
            v.co = v.co.lerp(loc + nrm * (ENVELOPE_OFF * CM), 0.5)
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.35 if step < 30 else 0.15,
                              use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bm.normal_update()

    # Weights: from the triangle of the dressed shape nearest to each point.
    dl = bm.verts.layers.deform.verify()
    for v in bm.verts:
        for g, w in weights_at(v.co).items():
            v[dl][g] = w
    gap = sorted(DRESSED_BVH.find_nearest(v.co)[3] / CM for v in bm.verts)
    log(f"envelope: {len(bm.verts)} verts, {len(bm.faces)} faces; distance to the dressed shape: "
        f"median {gap[len(gap) // 2]:.2f} cm, largest {gap[-1]:.1f} cm")
    return prepare(bm)


envelope_bm = build_envelope()


# ---------------------------------------------------------------- a garment cut from a skin
class Garment:
    def __init__(self, name, source):
        self.name = name
        self.bm = source.copy()
        self.dl = self.bm.verts.layers.deform.verify()
        self.pl = self.bm.verts.layers.int["planes"]
        self.n0 = self.bm.verts.layers.float_vector["n0"]
        self.lined = self.bm.faces.layers.int.get("lined") or self.bm.faces.layers.int.new("lined")
        self.planes = []
        self.form = None        # form(v) -> the search tree this point must stay clear of (default: the dressed shape)

    # -- cutting
    def info(self, face):
        m = defaultdict(float)
        for v in face.verts:
            for k, w in mains(v, self.dl).items():
                m[k] += w / len(face.verts)
        return face.calc_center_median(), m

    def cut(self, point, normal, where=None):
        """Cuts the skin along a plane (only the faces `where` accepts). Returns the plane's number."""
        faces = [f for f in self.bm.faces if where is None or where(*self.info(f))]
        geom = set(faces)
        for f in faces:
            geom.update(f.verts)
            geom.update(f.edges)
        bmesh.ops.bisect_plane(self.bm, geom=list(geom), dist=1e-5 * CM, plane_co=point, plane_no=normal)
        self.planes.append((point.copy(), normal.normalized()))
        return len(self.planes) - 1

    def side(self, plane, p):
        co, no = self.planes[plane]
        return (p - co).dot(no) / CM

    def keep(self, wanted):
        """Deletes every face `wanted(centre, weights)` rejects, then notes which cut each edge vertex lies on."""
        dead = [f for f in self.bm.faces if not wanted(*self.info(f))]
        bmesh.ops.delete(self.bm, geom=dead, context="FACES")
        for v in self.bm.verts:
            bits = 0
            if v.is_boundary:
                for k, (co, no) in enumerate(self.planes):
                    if abs((v.co - co).dot(no)) < 2e-3 * CM:
                        bits |= 1 << k
                if bits == 0:
                    bits = 1 << 30          # an edge the source already had, or a ragged edge
            v[self.pl] = bits

    # -- shaping
    def hems_to_planes(self):
        for v in self.bm.verts:
            bits = v[self.pl] & 0x3FFFFFFF
            k = 0
            while bits:
                if bits & 1:
                    co, no = self.planes[k]
                    v.co -= no * (v.co - co).dot(no)
                bits >>= 1
                k += 1

    def clear_of_body(self, least):
        for v in self.bm.verts:
            tree = self.form(v) if self.form else DRESSED_BVH
            need = least(v) * CM
            loc, nrm, _, _ = tree.find_nearest(v.co)
            # Only a surface facing the way this point faces may push it (in an armpit the nearest surface can
            # be the other side of the fold), and only from close by.
            facing = tree is not DRESSED_BVH or nrm.dot(v.normal) > 0.3        # a form of its own is convex: no doubt
            if loc is not None and (v.co - loc).dot(nrm) < need and (v.co - loc).length < 6.0 * CM and facing:
                v.co = loc + nrm * need
            # What he wears underneath may still stand out past this point (a loose fold of his shirt): look outward.
            hit, nrm, _, _ = tree.ray_cast(v.co, v.normal, 6.0 * CM)
            if hit is not None and nrm.dot(v.normal) > 0.3:
                v.co = hit + v.normal * need

    def shell(self, offset, least=None, smooth=0, finish=False):
        """Pushes the cut skin outward by offset(v) cm, smooths it, keeps it at least least(v) cm off the dressed shape."""
        for v in self.bm.verts:
            v.co += Vector(v[self.n0]).normalized() * (offset(v) * CM)
        self.hems_to_planes()
        for _ in range(smooth):
            bmesh.ops.smooth_vert(self.bm, verts=self.bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
            if least:
                self.bm.normal_update()
                self.clear_of_body(least)
            self.hems_to_planes()
        if finish:                  # the last push leaves small steps: two light passes even them out
            for _ in range(2):
                bmesh.ops.smooth_vert(self.bm, verts=self.bm.verts, factor=0.25, use_axis_x=True, use_axis_y=True, use_axis_z=True)
                self.hems_to_planes()

    def refine(self):
        """Every face split in four, so that folds and clean edges have points to sit on. A new point takes the
        weights of the points either side of it; the cuts' edges are found again."""
        before = len(self.bm.verts)
        bmesh.ops.subdivide_edges(self.bm, edges=self.bm.edges[:], cuts=1, use_grid_fill=True)
        self.bm.normal_update()
        bare = 0
        for v in self.bm.verts:
            weights = dict(v[self.dl].items())
            whole = sum(weights.values())
            if whole < 1e-6:                    # a point that came without weights: those of the body under it
                weights, whole, bare = weights_at(v.co), 1.0, bare + 1
            v[self.dl].clear()
            for k, w in weights.items():
                v[self.dl][k] = w / whole
            v[self.n0] = v.normal
        self.keep(lambda c, m: True)
        log(f"{self.name} refined: {before} -> {len(self.bm.verts)} points ({bare} took their weights from the body)")

    def cover(self, points, margin, rounds=5):
        """Pushes the surface out wherever one of `points` (his skin under it) is not `margin` cm inside it.
        Returns how many points were still not covered when it stopped. Only for simple shapes (a boot): next to
        a fold (an armpit) the nearest surface is the wrong one, and the push makes lumps."""
        left = 0
        for _ in range(rounds):
            self.bm.normal_update()
            self.bm.faces.ensure_lookup_table()
            tree = BVHTree.FromBMesh(self.bm)
            push = defaultdict(float)
            left = 0
            for point in points:
                loc, nrm, index, dist = tree.find_nearest(point)
                if loc is None or dist > 4.0 * CM:
                    continue
                depth = (loc - point).dot(nrm)
                if depth < margin * CM:
                    left += 1
                    for v in self.bm.faces[index].verts:
                        push[v] = max(push[v], margin * CM - depth + 0.2 * CM)
            if not left:
                break
            for v, distance in push.items():
                v.co += v.normal * distance
        return left

    # -- edges
    def edge_runs(self, mask):
        edges = [e for e in self.bm.edges if e.is_boundary and all(v[self.pl] & mask for v in e.verts)]
        return sorted(order_chains(edges), key=lambda c: -len(c[0]))

    @staticmethod
    def runs_with(a, b):
        """True if the face on the edge a-b goes round from a to b (a new face beside it must go from b to a)."""
        edge = next(e for e in a.link_edges if e.other_vert(a) is b)
        loop = next(l for l in edge.link_faces[0].loops if l.vert is a)
        return loop.link_loop_next.vert is b

    def new_vert(self, co, weights):
        v = self.bm.verts.new(co)
        for g, w in weights.items():
            v[self.dl][g] = w
        v[self.pl] = 0
        return v

    def loft(self, rings, closed, flip, material, skip=None):
        n = len(rings[0])
        for j in range(len(rings) - 1):
            for i in range(n if closed else n - 1):
                if skip and skip(j, i):
                    continue
                k = (i + 1) % n
                a, b, c, d = rings[j][i], rings[j][k], rings[j + 1][k], rings[j + 1][i]
                quad = (b, a, d, c) if flip else (a, b, c, d)
                if len(set(quad)) < 4:
                    continue
                face = self.bm.faces.new(quad)
                face.material_index = material(j, i) if callable(material) else material
                face[self.lined] = 1            # tails, collar and cuffs show their inside: they get the lining

    def weights_of(self, v):
        return dict(v[self.dl].items())

    # -- finishing
    def paint(self, index, where=None):
        for f in self.bm.faces:
            if where is None or where(*self.info(f)):
                f.material_index = index

    def to_object(self, slots):
        return make_object(self.name, self.bm, slots)


def soften_weights(g, rounds, factor=0.5, where=None):
    """Evens out the bone weights between neighbouring points of a garment. Leather does not crease as sharply as
    skin does; and under the arm, where neighbouring points took their weights from opposite sides of the fold,
    it takes away the torn look when he lifts the arm. where(v): only these points change."""
    some = [v for v in g.bm.verts if where is None or where(v)]
    for _ in range(rounds):
        mixed = {}
        for v in some:
            around = [e.other_vert(v) for e in v.link_edges]
            weights = defaultdict(float)
            for k, w in v[g.dl].items():
                weights[k] += w * (1.0 - factor if around else 1.0)
            for o in around:
                for k, w in o[g.dl].items():
                    weights[k] += w * factor / len(around)
            mixed[v] = weights
        for v, weights in mixed.items():
            best = sorted(weights.items(), key=lambda kv: -kv[1])[:8]
            whole = sum(w for _, w in best) or 1.0
            v[g.dl].clear()
            for k, w in best:
                v[g.dl][k] = w / whole


def upper_hull(values):
    """values[i] at i = 0, 1, 2...: the same list pulled taut from above (a string laid over the points)."""
    hull = []
    for i, value in enumerate(values):
        while len(hull) >= 2:
            (i0, v0), (i1, v1) = hull[-2], hull[-1]
            if (v1 - v0) * (i - i0) <= (value - v0) * (i1 - i0):       # the middle point lies under the string
                hull.pop()
            else:
                break
        hull.append((i, value))
    out = list(values)
    for (i0, v0), (i1, v1) in zip(hull, hull[1:]):
        for i in range(i0, i1 + 1):
            out[i] = v0 + (v1 - v0) * (i - i0) / (i1 - i0)
    return out


def taut(places, values):
    """values[i] at places[i] (rising, not evenly spaced): the same list pulled taut from above."""
    hull = []
    for place, value in zip(places, values):
        while len(hull) >= 2:
            (p0, v0), (p1, v1) = hull[-2], hull[-1]
            if (v1 - v0) * (place - p0) <= (value - v0) * (p1 - p0):       # the middle point lies under the string
                hull.pop()
            else:
                break
        hull.append((place, value))
    out, k = [], 0
    for place in places:
        while k + 2 < len(hull) and hull[k + 1][0] < place:
            k += 1
        (p0, v0), (p1, v1) = hull[k], hull[min(k + 1, len(hull) - 1)]
        out.append(v0 if p1 <= p0 else v0 + (v1 - v0) * (place - p0) / (p1 - p0))
    return out


def drape_trunk(g, least):
    """Leather does not cling. Across his body the coat spans from one high point to the next (no hollow between
    the chest muscles or down the spine), and from the chest and the shoulder blades it falls in a straight line
    to the belt. Points only ever move outward, and only on the trunk between the hips and the armpits."""
    lo = WAIST - 5.0
    hi = Z(bone("upperarm_l")) - 8.0
    step, sectors = 1.5, 72
    rows = int((hi + DRAPE_FADE - lo) / step) + 2
    trunk = []
    for v in g.bm.verts:
        z = Z(v.co)
        if lo - 0.5 <= z <= hi + DRAPE_FADE:
            arms = arms_weight(mains(v, g.dl))
            if arms < 0.35:
                trunk.append((v, z, arms))
    axis_y = sum(Y(v.co) for v, _, _ in trunk) / len(trunk)

    # 1. Every slice's outline pulled taut round the body: its convex hull, as a radius for each direction.
    slices = [[] for _ in range(rows)]
    for v, z, arms in trunk:
        if arms < 0.2:
            slices[min(rows - 1, max(0, int(round((z - lo) / step))))].append((X(v.co), Y(v.co) - axis_y))
    grid = [None] * rows
    for j, points in enumerate(slices):
        if len(points) < 10:
            continue
        order = convex_hull_2d(points)
        hull = [points[i] for i in order]
        radii = []
        for k in range(sectors):
            angle = 2.0 * math.pi * k / sectors
            dx, dy = math.sin(angle), math.cos(angle)
            best = 0.0
            for (ax, ay), (bx, by) in zip(hull, hull[1:] + hull[:1]):
                ex, ey = bx - ax, by - ay
                den = dx * ey - dy * ex
                if abs(den) < 1e-9:
                    continue
                t = (ax * ey - ay * ex) / den
                u = (ax * dy - ay * dx) / den
                if t > 0.0 and -1e-6 <= u <= 1.0 + 1e-6:
                    best = max(best, t)
            radii.append(best)
        grid[j] = radii
    known = [j for j in range(rows) if grid[j] is not None]
    if len(known) < 4:
        raise SystemExit("[RenOutfit] the coat's body has too few points to drape")
    for j in range(rows):               # a slice with too few points borrows from the nearest one that has them
        if grid[j] is None:
            grid[j] = list(grid[min(known, key=lambda k: abs(k - j))])

    # 2. Down the body: taut from the armpits to the belt and from the belt to the hips. The belt itself may pull in.
    belt, top = int(round((WAIST - lo) / step)), int(round((hi - lo) / step))
    for k in range(sectors):
        column = [grid[j][k] for j in range(rows)]
        if OPEN and math.cos(2.0 * math.pi * k / sectors) > 0.2:
            # The open coat's two fronts hang free from the chest: no belt pulls them in, so they are taut all
            # the way from the armpits to the hips (and stand clear of the belts he wears underneath).
            column[:top + 1] = upper_hull(column[:top + 1])
        else:
            column[belt:top + 1] = upper_hull(column[belt:top + 1])
            column[:belt + 1] = upper_hull(column[:belt + 1])
        for j in range(rows):
            grid[j][k] = column[j]

    moved, most = 0, 0.0
    for v, z, arms in trunk:
        x, y = X(v.co), Y(v.co) - axis_y
        r = math.hypot(x, y)
        if r < 1.0:
            continue
        f = (math.atan2(x, y) % (2.0 * math.pi)) / (2.0 * math.pi) * sectors
        k0, tk = int(f) % sectors, f - int(f)
        k1 = (k0 + 1) % sectors
        fj = min(rows - 1.001, max(0.0, (z - lo) / step))
        j0, tj = int(fj), fj - int(fj)
        target = lerp(lerp(grid[j0][k0], grid[j0][k1], tk), lerp(grid[j0 + 1][k0], grid[j0 + 1][k1], tk), tj)
        grow = (target - r) * (1.0 - smoothstep(hi, hi + DRAPE_FADE, z)) * (1.0 - smoothstep(0.08, 0.35, arms))
        if grow > 0.02:
            v.co += (LEFT * (x / r) + FWD * (y / r)) * (grow * CM)
            moved += 1
            most = max(most, grow)
    for _ in range(3):
        bmesh.ops.smooth_vert(g.bm, verts=[v for v, _, _ in trunk], factor=0.4, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        g.bm.normal_update()
        g.clear_of_body(least)
        g.hems_to_planes()
    log(f"coat body draped: {moved} of {len(trunk)} points moved outward, the most by {most:.1f} cm "
        f"(belt row {belt}, armpit row {top} of {rows})")


def make_object(name, bm, slots):
    bm.normal_update()
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.matrix_world = body.matrix_world.copy()
    for bone_name in BONES:
        obj.vertex_groups.new(name=bone_name)
    for slot in slots:
        mesh.materials.append(MATS[slot])
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    log(f"{name}: {len(mesh.vertices)} verts, {len(mesh.polygons)} faces")
    return obj


# ---------------------------------------------------------------- materials (for the preview; Unreal has its own)
def make_material(name, colour, metallic, rough):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
        out = next((n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL"), None) or mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
        mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (*colour, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    mat.diffuse_color = (*colour, 1.0)
    return mat


MATS = {name: make_material(name, srgb(c), m, r) for name, (c, m, r) in MATERIALS.items()}
for _obj, _colour in ((body, (0.62, 0.50, 0.44)), (head, (0.62, 0.50, 0.44)), (built, srgb("#17171B"))):
    if _obj is not None:
        _obj.data.materials.clear()
        _obj.data.materials.append(make_material("Preview_" + _obj.name, _colour, 0.0, 0.7))


# ---------------------------------------------------------------- trousers
def build_trousers():
    g = Garment("Trousers", envelope_bm)
    not_arms = lambda c, m: arms_weight(m) < 0.3
    top = g.cut(at(0, 0, WAIST + 1.5), UP, not_arms)
    low = g.cut(at(0, 0, BOOT_TOP - 6.0), UP, lambda c, m: leg_weight(m) > 0.5)
    g.keep(lambda c, m: arms_weight(m) < 0.3 and g.side(top, c) < 0.0 and g.side(low, c) > 0.0)
    if not OPEN:
        g.shell(lambda v: TROUSERS_OFF, smooth=6, least=lambda v: TROUSERS_MIN, finish=True)
        return g
    # Fitted trousers tucked into the boots: thin inside the boot's shaft (the shaft lies over them), and gathered
    # a little just above the boot's top, where tucked cloth bunches.
    tucked = lambda v: smoothstep(BOOT_TOP - 2.0, BOOT_TOP + 1.5, Z(v.co))
    gathered = lambda v: math.exp(-((Z(v.co) - (BOOT_TOP + 4.0)) / 3.0) ** 2)
    g.shell(lambda v: lerp(0.3, TROUSERS_OFF, tucked(v)) + 0.5 * gathered(v), smooth=6,
            least=lambda v: lerp(0.2, TROUSERS_MIN, tucked(v)), finish=True)
    return g


# ---------------------------------------------------------------- boots
def even_mesh(bm, size):
    """The same closed shape in faces of one size, `size` cm (a voxel remesh). Returns a new bmesh; frees the old."""
    mesh = bpy.data.meshes.new("even")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("even", mesh)
    bpy.context.scene.collection.objects.link(obj)
    remesh = obj.modifiers.new("even", "REMESH")
    remesh.mode = "VOXEL"
    remesh.voxel_size = size * CM
    bpy.context.view_layer.update()
    done = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    out = bmesh.new()
    out.from_mesh(done.to_mesh())
    done.to_mesh_clear()
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    if not out.faces:
        raise SystemExit("[RenOutfit] the remesh of a boot's foot gave no faces")
    bmesh.ops.recalc_face_normals(out, faces=out.faces)
    return out


def boot_lasts(shafts):
    """The open revision's boot feet, each made the way a boot is: over a last.

    A fitted leather combat boot: a sole whose outline is his foot's own (measured from above) with a rounded toe
    cap ahead of his toes and a round heel; a low toe box; an instep that runs in one line from the front of the
    ankle to the toe box; an upright heel counter; a welted sole with a low heel and a little toe spring. The upper
    goes on up inside the shaft, so the shaft's lower edge lies on it like the seam of a boot's leg.

    (Before, the foot was the hull of his bare foot pushed outward: a rounded lump, high over the toes.)

    Each foot is a grid: lines from the ankle down to the sole, all round, so the leather has no fans or pleats."""
    feet = Garment("BootFeet", prepare(bmesh.new()))
    body_dl = body_bm.verts.layers.deform.verify()
    shafts.bm.normal_update()
    shaft_tree = BVHTree.FromBMesh(shafts.bm)
    foot_tree = BVHTree.FromBMesh(body_bm)                      # his bare feet (the dressed shape wears the built shoes)
    around, down = 80, 12               # lines round the foot; points down each from the shaft's edge to the sole
    margin = 0.35                       # the sole's edge outside his foot: leather and a sock, no more
    fit = 0.55                          # the leather over his foot: this far off his skin
    toe_room, toe_box, toe_spring = 2.4, 3.0, 0.9
    for s in "lr":
        joint, ball = bone(f"foot_{s}"), bone(f"ball_{s}")
        sign = 1.0 if X(joint) > 0.0 else -1.0
        ahead = ball - joint
        ahead = (ahead - UP * ahead.dot(UP)).normalized()
        outer = LEFT * sign
        outer = (outer - ahead * outer.dot(ahead)).normalized()
        origin = joint - UP * (Z(joint) * CM)                  # on the ground under his ankle joint
        z_joint = Z(joint)

        def place(x, y, z):
            """From cm: x toward his toes, y to the foot's outer side, z above the ground."""
            return origin + ahead * (x * CM) + outer * (y * CM) + UP * (z * CM)

        def flat(p):
            d = p - origin
            return d.dot(ahead) / CM, d.dot(outer) / CM

        # His foot from above, in stations of one centimetre from heel to toes: how far it reaches to each side.
        # Only its lower part, where it stands on the sole: higher up his ankle bones are wider than his heel.
        lo, hi = {}, {}
        for v in body_bm.verts:
            if Z(v.co) < 4.5 and X(v.co) * sign > 0.0 and leg_weight(mains(v, body_dl)) > 0.5:
                x, y = flat(v.co)
                k = int(round(x))
                lo[k], hi[k] = min(lo.get(k, y), y), max(hi.get(k, y), y)
        if len(lo) < 12:
            raise SystemExit(f"[RenOutfit] too little of his {s} foot to build a boot on ({len(lo)} stations)")
        x_heel, x_toe = min(lo), max(lo)
        x_ball = flat(ball)[0]
        keys = list(range(x_heel, x_toe + 1))
        for table in (lo, hi):
            for k in keys:                                      # a station no point fell in: its neighbours'
                if k not in table:
                    table[k] = table[min(table, key=lambda j: abs(j - k))]
            for _ in range(3):
                even = {k: (table[max(k - 1, x_heel)] + 2.0 * table[k] + table[min(k + 1, x_toe)]) / 4.0 for k in keys}
                table.update(even)

        def measured(x):
            x = min(max(x, x_heel + 0.0), x_toe + 0.0)
            k = min(int(math.floor(x)), x_toe - 1)
            t = x - k
            return lerp(lo[k], lo[k + 1], t) - margin, lerp(hi[k], hi[k + 1], t) + margin

        back, tip = x_heel - margin, x_toe + toe_room           # the boot's own length
        heel_cap, toe_cap = back + 3.4, x_ball + 0.8            # where the round heel ends and the toe cap begins
        lo_h, hi_h = measured(heel_cap)
        lo_t, hi_t = measured(toe_cap)

        def edge(x):
            """The sole's outline at x: (inner side, outer side)."""
            if x < heel_cap:
                f = math.sqrt(max(0.0, 1.0 - ((heel_cap - x) / (heel_cap - back)) ** 2))
                c, w = (lo_h + hi_h) / 2.0, (hi_h - lo_h) / 2.0
                return c - w * f, c + w * f
            if x > toe_cap:
                u = min(1.0, (x - toe_cap) / (tip - toe_cap))
                f = max(0.0, 1.0 - u ** 1.6) ** (1.0 / 1.6)     # an almond toe: it narrows from the ball on
                c, w = (lo_t + hi_t) / 2.0 - 1.0 * u * u, (hi_t - lo_t) / 2.0      # the tip lies toward the big toe
                return c - w * f, c + w * f
            return measured(x)

        # The outline as one closed line, then `around` points evenly along it.
        steps = int((tip - back) / 0.2)
        xs = [back + (tip - back) * i / steps for i in range(steps + 1)]
        line = [(x, edge(x)[1]) for x in xs] + [(x, edge(x)[0]) for x in reversed(xs[1:-1])]
        lengths = [0.0]
        for i in range(len(line)):
            a, b = line[i], line[(i + 1) % len(line)]
            lengths.append(lengths[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        outline, k = [], 0
        for i in range(around):
            want = lengths[-1] * i / around
            while lengths[k + 1] < want:
                k += 1
            t = (want - lengths[k]) / max(lengths[k + 1] - lengths[k], 1e-9)
            a, b = line[k], line[(k + 1) % len(line)]
            outline.append((lerp(a[0], b[0], t), lerp(a[1], b[1], t)))
        for _ in range(4):              # a sole is cut in one sweep: no corner where his toe joints stand out
            outline = [((outline[i - 1][0] + 2.0 * q[0] + outline[(i + 1) % around][0]) / 4.0,
                        (outline[i - 1][1] + 2.0 * q[1] + outline[(i + 1) % around][1]) / 4.0) for i, q in enumerate(outline)]
        middle = (sum(p[0] for p in outline) / around, sum(p[1] for p in outline) / around)

        # The shaft's middle line at its lower edge: the lines of the grid fan out from it.
        rim = [flat(v.co) for v in shafts.bm.verts if v.is_boundary and Z(v.co) < z_joint + 1.5 and X(v.co) * sign > 0.0]
        if len(rim) < 8:
            raise SystemExit(f"[RenOutfit] the {s} boot's shaft has no lower edge to set the foot under")
        axis = (sum(p[0] for p in rim) / len(rim), sum(p[1] for p in rim) / len(rim))
        z_edge, z_top = z_joint + 0.15, z_joint + 4.0           # the shaft's lower edge; how far up inside it the foot goes

        def shaft_radius(direction, z):
            hit, _, _, dist = shaft_tree.ray_cast(place(axis[0], axis[1], z), ahead * direction[0] + outer * direction[1], 30.0 * CM)
            return None if hit is None else dist / CM

        def spring(x):                  # the sole turns up a little under the toes
            return toe_spring * smoothstep(toe_cap - 1.5, tip, x) ** 2

        arch = (heel_cap + 3.2, x_ball - 2.0)                   # between the heel and the ball the sole is cut away underneath

        def underside(x):
            notch = smoothstep(arch[0], arch[0] + 0.8, x) * (1.0 - smoothstep(arch[1] - 3.5, arch[1], x))
            return -1.0 + spring(x) + 2.0 * notch               # (the sole sits a centimetre into the floor: under his feet)

        def box(x):                     # how high the leather stands upright on the sole: lower round the toe
            return toe_box * (1.0 - 0.3 * smoothstep(toe_cap, tip - 1.0, x))

        rings = [[] for _ in range(2 + down + 6)]
        misses = 0
        for i, (x, y) in enumerate(outline):
            away = (x - axis[0], y - axis[1])
            reach = math.hypot(*away)
            away = (away[0] / reach, away[1] / reach)
            before, after = outline[i - 1], outline[(i + 1) % around]
            run = (after[0] - before[0], after[1] - before[1])
            out = (run[1], -run[0])                             # square to the outline, away from the foot's middle
            size = math.hypot(*out)
            out = (out[0] / size, out[1] / size)
            if out[0] * (x - middle[0]) + out[1] * (y - middle[1]) < 0.0:
                out = (-out[0], -out[1])
            r_top, r_edge = shaft_radius(away, z_top), shaft_radius(away, z_edge)
            if r_top is None or r_edge is None:
                misses += 1
                r_top, r_edge = r_top or 5.5, r_edge or 5.5
            welt = SOLE_TOP + spring(x)

            def on_line(r, z):
                return place(axis[0] + away[0] * r, axis[1] + away[1] * r, z)
            # Inside the shaft: up, just inside its leather.
            profile = [on_line(r_top - 0.4, z_top), on_line(r_edge - 0.25, z_edge)]
            # From the shaft's edge to the sole: one curve. It leaves along the instep and comes down upright onto
            # the sole, a toe box's height above it: over the toes that is a low rounded cap, at the heel a wall.
            p0 = (r_edge - 0.25, z_edge)
            p3 = (reach, welt)
            # (A long line, over the toes, keeps the toe box's height further out: the toe is full, not a wedge.)
            far = 0.375 + 0.3 * smoothstep(8.0, 16.0, p3[0] - p0[0])
            p1 = (p0[0] + far * (p3[0] - p0[0]), p0[1] - 0.85 * max(p0[1] - welt - box(x), 0.0))
            p2 = (reach - 0.25, welt + box(x))                  # (leaning in a little: a boot's side is not a wall)
            for j in range(1, down + 1):
                t = j / down
                t = t * t * (3.0 - 2.0 * t) * 0.35 + t * 0.65   # a little closer together at both ends
                a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
                profile.append(on_line(a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
            # The sole: a narrow ledge (the welt), a wall with rounded edges, the underside.
            under = underside(x)
            for lip, z in ((0.3, welt - 0.03), (0.4, welt - 0.2), (0.4, (welt + under) / 2.0), (0.34, under + 0.18), (0.16, under), (-1.2, under)):
                profile.append(place(x + out[0] * lip, y + out[1] * lip, z))
            for j, point in enumerate(profile):
                rings[j].append(feet.new_vert(point, weights_at(point)))
        first_sole = 2 + down                                   # the ring the welt's ledge starts on
        for j in range(len(rings) - 1):
            for i in range(around):
                k = (i + 1) % around
                quad = [rings[j][i], rings[j][k], rings[j + 1][k], rings[j + 1][i]]
                centre = sum((v.co for v in quad), Vector((0.0, 0.0, 0.0))) / 4.0
                inside = place(*flat(centre), 2.4)
                x_c = flat(centre)[0]
                inside = place(min(max(x_c, back + 3.0), tip - 3.0), sum(edge(min(max(x_c, back + 3.0), tip - 3.0))) / 2.0, 2.4)
                if (quad[1].co - quad[0].co).cross(quad[2].co - quad[0].co).dot(centre - inside) < 0.0:
                    quad.reverse()
                face = feet.bm.faces.new(quad)
                face.material_index = 1 if j >= first_sole - 1 else 0
        cap = list(rings[-1])
        centre = sum((v.co for v in cap), Vector((0.0, 0.0, 0.0))) / around
        if (cap[1].co - cap[0].co).cross(cap[2].co - cap[0].co).dot(-UP) < 0.0:
            cap.reverse()
        feet.bm.faces.new(cap).material_index = 1               # the underside, in the floor
        # The leather lies on his foot. Each point of the upper looks out from the foot's middle line (from above
        # the heel to the ball): where that look leaves his skin, the leather is, `fit` further out. So the ankle
        # bones, the heel and the instep are his own. Not ahead of the ball (a boot's toe is the last's, not his
        # toes'), and less and less toward the sole, whose outline stands.
        mid_h, mid_b = sum(measured(x_heel + 3.5)) / 2.0, sum(measured(x_ball)) / 2.0
        line_a, line_b = place(x_heel + 3.5, mid_h, 3.0), place(x_ball, mid_b, 2.6)
        along = line_b - line_a
        rows = range(2, first_sole - 1)
        seen = {}                       # (ring, line): where it looks from, which way, how far out it is, how far it should be
        for j in rows:
            for i, v in enumerate(rings[j]):
                t = min(max((v.co - line_a).dot(along) / along.length_squared, 0.0), 1.0)
                centre = line_a + along * t
                look = v.co - centre
                now = look.length
                if now < 1e-6:
                    continue
                look /= now
                hit, _, _, dist = foot_tree.ray_cast(centre, look, 30.0 * CM)
                if hit is None:
                    continue
                # The last time the look leaves his skin within reach (it may pass a fold of the ankle first).
                while True:
                    more, _, _, further = foot_tree.ray_cast(hit + look * (0.05 * CM), look, 30.0 * CM)
                    if more is None or dist + further > now + 3.0 * CM:
                        break
                    hit, dist = more, dist + 0.05 * CM + further
                seen[(j, i)] = (centre, look, now, (dist - now) / CM + fit)
        # Leather does not go into the hollows of a foot (between tendons, behind the ankle bones, between the
        # roots of the toes): each point takes the highest of what the points round it ask for, then all are evened.
        ask = {key: value[3] for key, value in seen.items()}
        for step in ("bridge", "even", "even"):
            new_ask = {}
            for (j, i), own in ask.items():
                if step == "bridge":
                    new_ask[(j, i)] = max(ask.get((j + dj, (i + di) % around), own) for dj in (-1, 0, 1) for di in (-2, -1, 0, 1, 2))
                else:
                    new_ask[(j, i)] = sum(ask.get((j + dj, (i + di) % around), own) * w for dj, di, w in
                                         ((0, 0, 4.0), (0, -1, 2.0), (0, 1, 2.0), (-1, 0, 2.0), (1, 0, 2.0),
                                          (-1, -1, 1.0), (-1, 1, 1.0), (1, -1, 1.0), (1, 1, 1.0))) / 16.0
            ask = new_ask
        changes = []
        for (j, i), (centre, look, now, _) in seen.items():
            v = rings[j][i]
            share = (min(1.0, (j - 1) / 2.0) * min(1.0, (first_sole - 1 - j) / 3.0)
                     * (1.0 - smoothstep(x_ball - 3.0, x_ball + 3.0, flat(v.co)[0])))
            if share > 0.0:
                v.co = centre + look * (now + share * ask[(j, i)] * CM)
                changes.append(share * ask[(j, i)])
        upper = [v for j in rows for v in rings[j]]
        for _ in range(2):
            bmesh.ops.smooth_vert(feet.bm, verts=upper, factor=0.3, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        log(f"boot {s}: {len(changes)} of {len(upper)} points of the upper laid on his foot, {fit} cm off his skin "
            f"(they moved {min(changes, default=0.0):+.1f} to {max(changes, default=0.0):+.1f} cm, on average {sum(changes) / max(len(changes), 1):+.1f})")
        # What still lies in his foot after the evening (his toes need not fit: his body is not drawn).
        feet.bm.normal_update()
        pushed, most = 0, 0.0
        for v in upper:
            if flat(v.co)[0] > x_ball + 1.0:
                continue
            loc, nrm, _, dist = foot_tree.find_nearest(v.co)
            if loc is not None and dist < 4.0 * CM and nrm.dot(v.normal) > 0.2 and (v.co - loc).dot(nrm) < 0.3 * CM:
                most = max(most, 0.3 - (v.co - loc).dot(nrm) / CM)
                v.co = loc + nrm * (0.3 * CM)
                pushed += 1
        log(f"boot {s}: {tip - back:.1f} cm long (his foot {x_toe - x_heel:.0f}), {max(edge(x)[1] - edge(x)[0] for x in xs):.1f} cm wide at the ball; "
            f"toe box {toe_box} cm, toe spring {toe_spring} cm; ankle joint {z_joint:.1f} cm up; "
            f"{pushed} of {len(upper)} points moved out to clear his foot (by up to {most:.1f} cm)"
            + (f"; {misses} lines found no shaft above them" if misses else ""))
    return feet


def build_boots():
    """Returns (the shafts, the feet): two garments, so a strap round the ankle finds only the shaft."""
    ankle = Z(bone("foot_l")) + 4.0
    g = Garment("BootShafts", envelope_bm)
    top = g.cut(at(0, 0, BOOT_TOP), UP, lambda c, m: leg_weight(m) > 0.5)
    low = g.cut(at(0, 0, ankle - 4.0), UP, lambda c, m: leg_weight(m) > 0.5)     # well down over the foot: no gap when the ankle bends
    g.keep(lambda c, m: leg_weight(m) > 0.5 and g.side(top, c) < 0.0 and g.side(low, c) > 0.0)
    shaft = lambda v: smoothstep(10.0, 18.0, Z(v.co))
    if OPEN:
        # Fitted: close at the ankle, a little easier up the calf (the trousers are thin inside the shaft).
        calf = lambda v: smoothstep(12.0, BOOT_TOP, Z(v.co))
        g.shell(lambda v: lerp(1.05, 1.6, calf(v)), smooth=6, least=lambda v: lerp(0.85, 1.2, calf(v)))
    else:
        g.shell(lambda v: lerp(BOOT_FOOT_OFF + 0.5, BOOT_SHAFT_OFF, shaft(v)), smooth=6,
                least=lambda v: lerp(BOOT_FOOT_OFF + 0.3, BOOT_SHAFT_OFF * 0.8, shaft(v)))
    left = g.cover(skin_points(lambda c, m: leg_weight(m) > 0.5 and ankle < Z(c) < BOOT_TOP - 1.5), 0.5)
    if OPEN:
        log(f"boots: {left} skin points left uncovered by the shafts")
        feet = boot_lasts(g)
        # Worn boots crease across the front of the ankle, where the shaft bends with every step. Finer first, so
        # the creases have points to sit on; the two boots do not mirror each other.
        g.refine()
        creased = 0
        for s, sign, phase in (("l", 1.0, 0.0), ("r", -1.0, 1.7)):
            creased += bend_creases(g, bone(f"foot_{s}") + UP * (2.5 * CM), UP, FWD, ANKLE_CREASES, 2.3, 3.2,
                                    wanted=lambda v, sign=sign: X(v.co) * sign > 0.0, phase=phase)
        log(f"boots: creases across the ankles, {creased} points, up to {ANKLE_CREASES:.2f} cm deep")
        return g, feet

    # The closed revision's foot: the hull of his foot pushed outward, open at the top (the shaft comes down over it).
    feet = Garment("BootFeet", prepare(bmesh.new()))
    body_dl = body_bm.verts.layers.deform.verify()
    tapers = []
    for sign in (1.0, -1.0):
        hull = bmesh.new()
        for v in body_bm.verts:
            if Z(v.co) < ankle + 1.0 and X(v.co) * sign > 0.0 and leg_weight(mains(v, body_dl)) > 0.5:
                hull.verts.new(v.co)
        bmesh.ops.convex_hull(hull, input=hull.verts)
        bmesh.ops.delete(hull, geom=[v for v in hull.verts if not v.link_faces], context="VERTS")
        bmesh.ops.recalc_face_normals(hull, faces=hull.faces)
        if OPEN:
            # A hull is made of long thin triangles that fan out from his ankle. Shaped and smoothed, they showed as
            # pleats over the instep, like gathered cloth. In faces of one size the leather comes out even.
            hull = even_mesh(hull, 0.7)
        lid = [f for f in hull.faces if f.normal.dot(UP) > 0.7 and Z(f.calc_center_median()) > ankle + 0.3]
        bmesh.ops.delete(hull, geom=lid, context="FACES")
        if not OPEN:
            bmesh.ops.subdivide_edges(hull, edges=hull.edges[:], cuts=2, use_grid_fill=True)
        hull.normal_update()
        for v in hull.verts:
            v.co += v.normal * ((BOOT_FOOT_OFF + 0.3) * CM)
        for _ in range(2):          # rounds the hull's flat faces
            bmesh.ops.smooth_vert(hull, verts=hull.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        if OPEN:
            s = "l" if X(bone("foot_l")) * sign > 0.0 else "r"
            ball = bone(f"ball_{s}")
            ahead = ball - bone(f"foot_{s}")
            ahead = (ahead - UP * ahead.dot(UP)).normalized()
            across = ahead.cross(UP)
            tip = max((v.co - ball).dot(ahead) / CM for v in hull.verts)
            wide = [(v.co - ball).dot(across) / CM for v in hull.verts if abs((v.co - ball).dot(ahead)) < 2.0 * CM]
            tapers.append((sign, s, ball, ahead, across, tip, (min(wide) + max(wide)) / 2.0))
        copies = {v: feet.new_vert(v.co, weights_at(v.co)) for v in hull.verts}
        for f in hull.faces:
            feet.bm.faces.new([copies[v] for v in f.verts])
        hull.free()
    left += feet.cover(skin_points(lambda c, m: leg_weight(m) > 0.5 and Z(c) < ankle - 1.5), 0.5)
    log(f"boots: {left} skin points left uncovered")
    # Open revision: a boot, not a slipper. The leather follows his instep instead of bridging it in one slope from
    # the ankle to the toes, and the toe narrows (his bare toes spread wider than a boot's toe is; his body is not
    # drawn, so they need not fit inside it). Both after cover(): that is for simple rounded shapes only.
    room = (BOOT_FOOT_OFF + 0.3) * CM
    for sign, s, ball, ahead, across, tip, middle in tapers:
        mine = [v for v in feet.bm.verts if X(v.co) * sign > 0.0]
        run = lambda p: (p - ball).dot(ahead) / CM              # cm in front of the ball of his foot
        # In by no more than the room there is to his foot, a few times over: a point that moves less than its
        # distance to him cannot reach him, and neighbours have near enough the same distance, so nothing folds.
        # (Only a point that is outside him and faces away from him.)
        most = 0.0
        for _ in range(5):
            feet.bm.normal_update()
            for v in mine:
                pull = (1.0 - smoothstep(-4.0, 0.0, run(v.co))) * smoothstep(SOLE_TOP + 0.5, SOLE_TOP + 3.0, Z(v.co))
                if pull > 0.0:
                    loc, nrm, _, dist = DRESSED_BVH.find_nearest(v.co)
                    if loc is None or dist <= room:
                        continue
                    away = v.co - loc
                    if away.dot(nrm) > 0.0 and away.dot(v.normal) > 0.5 * dist:
                        v.co -= v.normal * ((dist - room) * 0.8 * pull)
                        most = max(most, (dist - room) / CM)
        # The hull's long thin triangles do not all come in alike: evened out, then held off his foot once more.
        upper = [v for v in mine if not v.is_boundary and Z(v.co) > SOLE_TOP + 0.5]
        for _ in range(3):
            for _ in range(3):
                bmesh.ops.smooth_vert(feet.bm, verts=upper, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
            for v in upper:
                loc, nrm, _, dist = DRESSED_BVH.find_nearest(v.co)
                if loc is not None and (v.co - loc).dot(nrm) < 0.8 * room:
                    v.co = loc + nrm * (0.8 * room)
        for v in mine:
            taper = smoothstep(-3.0, tip, run(v.co))
            if taper > 0.0:
                off = (v.co - ball).dot(across) / CM - middle
                v.co -= across * (off * 0.24 * taper ** 1.5 * CM)
        log(f"boot {s}: the leather over his instep taken in by up to {most:.1f} cm; the toe narrowed by 24 % at its tip")
    for v in feet.bm.verts:                 # a flat sole (it sits a centimetre into the floor: under his feet)
        if Z(v.co) < -1.0:
            v.co += UP * ((-1.0 - Z(v.co)) * CM)
    feet.cut(at(0, 0, SOLE_TOP), UP)        # a clean line where the sole meets the leather
    if OPEN:
        # A welt: the sole stands out round the boot under a narrow step, as a stitched-on sole does.
        feet.cut(at(0, 0, SOLE_TOP - 0.3), UP)
        feet.bm.normal_update()
        for v in feet.bm.verts:
            # A point between the two lines goes part of the way, so the step is a clean bevel all round. (All or
            # nothing there left small notches along the sole wherever a point happened to lie between the lines.)
            step = 1.0 - smoothstep(SOLE_TOP - 0.3, SOLE_TOP - 0.02, Z(v.co))
            if step > 0.0:
                out = v.normal - UP * v.normal.dot(UP)
                if out.length > 0.3:
                    v.co += out.normalized() * (0.45 * step * CM)
    feet.paint(1, lambda c, m: Z(c) < SOLE_TOP)
    return g, feet


# ---------------------------------------------------------------- gloves
def build_gloves():
    g = Garment("Gloves", body_bm)
    planes = {s: g.cut(ARM[s]["hand"] - ARM[s]["dir"] * (9.0 * CM), ARM[s]["dir"],
                       lambda c, m, s=s: arm_weight(m, s) > 0.3) for s in "lr"}

    def wanted(c, m):
        for s in "lr":
            if arm_weight(m, s) > 0.5:
                return g.side(planes[s], c) > 0.0
        return False
    g.keep(wanted)
    g.shell(lambda v: GLOVE_OFF, smooth=1, least=lambda v: GLOVE_OFF * 0.7)
    return g, g.to_object(["Ren_Gloves"])


# ---------------------------------------------------------------- coat
COAT_SLOTS = ["Ren_Coat", "Ren_Lining", "Ren_Accent", "Ren_Lining"]
C_COAT, C_ACCENT = 0, 2       # the slot after each is what the inside of that face gets (the lining)
C_SLEEVE = 4                  # open revision: a sleeve's end; its inside is leather, not lining (no blue ring at the wrist)
if OPEN:
    COAT_SLOTS += ["Ren_Coat", "Ren_Coat"]
BELT_ROOM = 0.6               # open revision: the coat's fronts stand this much further off him where they cross the belts
SHOULDER_ROOM = 0.15          # open revision: and this much further over his shoulders (0.4 read as padding)
SHOULDER_Z = Z(bone("upperarm_l"))
# Open revision: how the sleeves are set in (see set_in_sleeves). Along the arm from the shoulder joint, in cm: the
# sleeve takes over from the trunk between ARMHOLE[0] and ARMHOLE[1], and the rule ends between SLEEVE_RULE[0] and
# [1]. Out from the arm's middle line: all sleeve within SLEEVE_TUBE[0], all trunk beyond SLEEVE_TUBE[1].
ARMHOLE, SLEEVE_RULE, SLEEVE_TUBE = (-1.0, 7.0), (14.0, 20.0), (7.5, 12.5)


def set_in_sleeves(g):
    """Open revision: the coat's sleeves are set in like a tailor's, by a plain rule instead of by his skin's
    weights. His skin changes from his trunk's bones to his arm's over two fingers' width at the armpit, and the
    leather between the sleeve's underside and the coat's side was tied half to each. With his arms down (as he
    mostly stands) the sleeve swings in against his side and that half-tied leather stays behind: it stood out of
    the sleeve as flaps in front of and behind the arm (the closed coat has the same fault, half hidden by its arm
    plates). Now the whole tube of the sleeve moves with the arm, down to where it meets the coat's side; over the
    top of the shoulder it takes over from the trunk across the armhole; and the coat's side under the arm follows
    the arm less and less with its distance from it. Each point keeps its own bones on either side; only how much
    of it is arm and how much is trunk changes."""
    changed = 0
    for s in "lr":
        shoulder = bone(f"upperarm_{s}")
        down = (ARM[s]["elbow"] - shoulder).normalized()
        family = {gi for gi, main in enumerate(GROUP_MAIN) if main in (f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}")}
        spare_arm, spare_trunk = GROUP[f"upperarm_{s}"], GROUP[f"clavicle_{s}"]
        for v in g.bm.verts:
            rel = v.co - shoulder
            t = rel.dot(down) / CM
            rule = 1.0 - smoothstep(SLEEVE_RULE[0], SLEEVE_RULE[1], t)
            if rule <= 0.0 or t < -12.0:
                continue
            own = dict(v[g.dl].items())
            arm_part = {k: w for k, w in own.items() if k in family}
            trunk_part = {k: w for k, w in own.items() if k not in family}
            arm_now, trunk_now = sum(arm_part.values()), sum(trunk_part.values())
            whole = arm_now + trunk_now
            if whole < 1e-6:
                continue
            reach = (rel - down * rel.dot(down)).length / CM
            target = smoothstep(ARMHOLE[0], ARMHOLE[1], t) * (1.0 - smoothstep(SLEEVE_TUBE[0], SLEEVE_TUBE[1], reach))
            share = lerp(arm_now / whole, target, rule)
            if abs(share - arm_now / whole) < 0.005:
                continue
            if arm_now < 0.05 * whole:
                arm_part, arm_now = {spare_arm: 1.0}, 1.0
            if trunk_now < 0.05 * whole:
                trunk_part, trunk_now = {spare_trunk: 1.0}, 1.0
            v[g.dl].clear()
            for k, w in arm_part.items():
                if share > 0.0:
                    v[g.dl][k] = w / arm_now * share
            for k, w in trunk_part.items():
                if share < 1.0:
                    v[g.dl][k] = w / trunk_now * (1.0 - share)
            changed += 1
    log(f"sleeves set in: {changed} of {len(g.bm.verts)} points of the coat re-tied between trunk and arm")


def build_coat():
    g = Garment("Coat", envelope_bm)
    upper = lambda c, m: Z(c) > WAIST + 25.0 and arms_weight(m) < 0.5
    trunk = lambda c, m: arms_weight(m) < 0.3
    neck = g.cut(NECK_AT, NECK_DIR, upper)
    hip = g.cut(at(0, 0, WAIST - 5.0), UP, trunk)
    wrist = {s: g.cut(ARM[s]["hand"] - ARM[s]["dir"] * (3.0 * CM), ARM[s]["dir"],
                      lambda c, m, s=s: arm_weight(m, s) > 0.3) for s in "lr"}
    def wanted(c, m):
        for s in "lr":
            if arm_weight(m, s) > 0.5:
                return g.side(wrist[s], c) < 0.0
        return g.side(hip, c) >= 0.0 and g.side(neck, c) <= 0.0
    g.keep(wanted)

    def sleeve(v):
        """(how much of an arm this point is, how far along the forearm towards the cuff)."""
        m = mains(v, g.dl)
        for s in "lr":
            w = arm_weight(m, s)
            if w > 0.0:
                reach = (v.co - ARM[s]["elbow"]).dot(ARM[s]["dir"]) / max((ARM[s]["hand"] - ARM[s]["elbow"]).length, 1e-6)
                return w, max(0.0, min(1.0, reach))
        return 0.0, 0.0

    def offset(v):
        w, reach = sleeve(v)
        return lerp(COAT_OFF, lerp(SLEEVE_OFF, CUFF_OFF, reach), w)

    def least(v):
        w, reach = sleeve(v)
        room = COAT_MIN
        if OPEN and w < 0.3:        # the belts on his trousers run a little way in under the coat's two fronts
            room += (BELT_ROOM * math.exp(-((Z(v.co) - (WAIST - 2.5)) / 4.5) ** 2)
                     * smoothstep(HIP_Y, HIP_Y + 4.0, Y(v.co)))
        if OPEN:                    # a little structure in the shoulders: the leather does not copy his collarbones
            room += SHOULDER_ROOM * smoothstep(SHOULDER_Z - 9.0, SHOULDER_Z - 3.0, Z(v.co)) * (1.0 - w)
        return lerp(room, lerp(SLEEVE_OFF, CUFF_OFF, reach) * 0.8, w)
    g.shell(offset, least, smooth=26, finish=True)
    drape_trunk(g, least)
    soften_weights(g, 3)
    if OPEN:
        set_in_sleeves(g)

    if not OPEN:
        add_skirt(g, 1 << hip)
        add_collar(g, 1 << neck)
        for s in "lr":
            add_cuff(g, 1 << wrist[s], s)
        return g

    # The open coat. Finer first, so that folds and clean edges have points to sit on.
    g.refine()
    # Evened out at the finer size. A new point lies a hair inside the old curve; only one that comes clearly too
    # close is pushed back out (each push copies the small steps of what he wears underneath onto the leather).
    for _ in range(2):
        bmesh.ops.smooth_vert(g.bm, verts=g.bm.verts, factor=0.4, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        g.bm.normal_update()
        g.clear_of_body(lambda v: least(v) * 0.85)
        g.hems_to_planes()
    for _ in range(2):
        bmesh.ops.smooth_vert(g.bm, verts=g.bm.verts, factor=0.25, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        g.hems_to_planes()
    sleeve_folds(g)
    trunk_folds(g)
    # Open down the front: the strip between two planes is taken out. The opening is narrow at the foot of the
    # collar and wider at the hips; the two edges it leaves are the coat's front edges.
    front = lambda c, m: arms_weight(m) < 0.3 and Y(c) > HIP_Y
    g.front = {}
    for s, sign in (("l", 1.0), ("r", -1.0)):
        high, low = at(sign * FRONT_GAP_NECK, 0.0, Z(NECK_AT) + 2.0), at(sign * FRONT_GAP_HIP, 0.0, WAIST - 5.0)
        normal = FWD.cross(low - high).normalized()
        g.front[s] = g.cut(high, normal if normal.dot(LEFT) * sign > 0.0 else -normal, front)
    g.keep(lambda c, m: not (front(c, m) and g.side(g.front["l"], c) < 0.0 and g.side(g.front["r"], c) < 0.0))
    # What of the inside can be seen keeps its inside: the two fronts near their edges (lining), the sleeves' ends.
    lined = ends = 0
    for f in g.bm.faces:
        c, m = g.info(f)
        if front(c, m) and min(abs(g.side(g.front["l"], c)), abs(g.side(g.front["r"], c))) < FRONT_LINED:
            f[g.lined] = 2          # 1 marks what is made after the cut (tails, collar); see wear_under
            lined += 1
        for s in "lr":
            if arm_weight(m, s) > 0.5 and -g.side(wrist[s], c) < SLEEVE_LINED:
                f.material_index = C_SLEEVE
                ends += 1
    log(f"coat opened: {2.0 * FRONT_GAP_NECK:.1f} cm at the foot of the collar, {2.0 * FRONT_GAP_HIP:.1f} cm at the hips; "
        f"{lined} faces of the fronts keep their lining, {ends} faces of the sleeves' ends their inside")
    add_skirt(g, 1 << hip)
    add_collar(g, 1 << neck)
    return g


def sleeve_folds(g):
    """Leather gathers where an arm bends: a few folds round the elbow, deepest in its crook, and faint slanting
    ones down the forearm and the upper arm. Points move along the sleeve's own outward direction; the two arms
    do not mirror each other."""
    g.bm.normal_update()
    moved = 0
    for s, shift in (("l", 0.9), ("r", 0.0)):
        a = ARM[s]
        shoulder = bone(f"upperarm_{s}")
        upper = (a["elbow"] - shoulder).normalized()
        fore = a["dir"]
        upper_len, fore_len = (a["elbow"] - shoulder).length / CM, (a["hand"] - a["elbow"]).length / CM
        crook = fore - upper                        # the side the forearm folds toward
        for v in g.bm.verts:
            w = arm_weight(mains(v, g.dl), s)
            if w < 0.3:
                continue
            rel = v.co - a["elbow"]
            q, axis = rel.dot(fore) / CM, fore      # centimetres from the elbow: down the forearm,
            if q < 0.0:
                q, axis = rel.dot(upper) / CM, upper        # or (negative) up the upper arm
            off = rel - axis * rel.dot(axis)
            side = crook - axis * crook.dot(axis)
            if off.length < 1e-6 or side.length < 1e-6:
                continue
            side.normalize()
            turn = math.atan2(off.dot(axis.cross(side)), off.dot(side))        # 0 in the crook of the elbow
            rings = (math.exp(-(q / 5.0) ** 2) * (0.5 + 0.5 * math.cos(turn)) ** 1.5
                     * math.sin(2.0 * math.pi * q / 4.2 + 1.1 * math.sin(2.0 * turn) + shift))
            run = (smoothstep(5.0, 10.0, q) * (1.0 - smoothstep(fore_len - 10.0, fore_len - 4.0, q))
                   + smoothstep(5.0, 10.0, -q) * (1.0 - smoothstep(upper_len - 12.0, upper_len - 6.0, -q)))
            slant = 0.3 * run * math.sin(2.0 * math.pi * q / 9.0 + 2.0 * turn + 2.3 * shift)
            v.co += v.normal * (SLEEVE_FOLDS * (rings + slant) * smoothstep(0.3, 0.7, w) * CM)
            moved += 1
    log(f"sleeve folds: {moved} points, up to {SLEEVE_FOLDS * 1.3:.2f} cm deep")


def trunk_folds(g):
    """Leather pushed together where his trunk bends: flat folds round the waist, deepest at his sides and across
    the small of his back, running out a hand above and below, each a little slanted and none quite like the
    next. Hardly any at the two front edges (they hang free and must stay straight), none under the half belt
    across the back (it lies flat on the coat). Points move along the coat's own outward direction."""
    g.bm.normal_update()
    axis_y = (Y(bone("pelvis")) + Y(bone("spine_03"))) / 2.0
    moved = 0
    for v in g.bm.verts:
        q = Z(v.co) - WAIST
        if abs(q) > 15.0:
            continue
        m = mains(v, g.dl)
        if arms_weight(m) > 0.3:
            continue
        x, y = X(v.co), Y(v.co) - axis_y
        turn = math.atan2(x, y)                     # 0 in front, a half turn behind
        side, back = abs(math.sin(turn)), max(0.0, -math.cos(turn))
        where = 0.1 + 0.9 * max(side ** 1.5, 0.8 * back * back)
        if Y(v.co) < HIP_Y - 2.0:
            where *= smoothstep(BACK_BELT * 0.5 + 0.3, BACK_BELT * 0.5 + 1.6, abs(q))
        rings = (math.exp(-(q / 6.5) ** 2)
                 * math.sin(2.0 * math.pi * q / 3.4 + 1.4 * math.sin(2.0 * turn) + 0.7 * math.sin(5.0 * turn + 0.6)))
        where *= smoothstep(-5.0, -1.5, q)        # none at the cut at his hips: the tails hang from that edge
        if abs(where * rings) < 0.02:
            continue
        v.co += v.normal * (TRUNK_FOLDS * where * rings * (1.0 - arms_weight(m) / 0.3) * CM)
        moved += 1
    log(f"waist folds: {moved} points of the coat, up to {TRUNK_FOLDS:.2f} cm deep")


def bend_creases(g, joint, axis, toward, depth, period, spread, wanted=None, phase=0.0):
    """Creases across the inside of a bend (the front of an ankle): rings round `axis` at `joint`, deepest on the
    side `toward`, fading round to the other side and over `spread` cm along the axis. Returns how many points moved."""
    g.bm.normal_update()
    side = toward - axis * toward.dot(axis)
    side.normalize()
    moved = 0
    for v in g.bm.verts:
        if wanted is not None and not wanted(v):
            continue
        rel = v.co - joint
        q = rel.dot(axis) / CM
        if abs(q) > 2.5 * spread:
            continue
        off = rel - axis * rel.dot(axis)
        if off.length < 1e-6:
            continue
        turn = math.atan2(off.dot(axis.cross(side)), off.dot(side))
        rings = (math.exp(-(q / spread) ** 2) * (0.5 + 0.5 * math.cos(turn)) ** 1.5
                 * math.sin(2.0 * math.pi * q / period + 0.9 * math.sin(2.0 * turn) + phase))
        if abs(rings) < 0.02:
            continue
        v.co += v.normal * (depth * rings * CM)
        moved += 1
    return moved


def add_skirt(g, mask):
    """The coat below the belt: lofted down from the cut at the hips, flaring, open at the front, split at the back."""
    runs = g.edge_runs(mask)
    if not runs:
        raise SystemExit("[RenOutfit] the coat has no edge at the hips to hang the tails from")
    chain, closed = runs[0]
    if closed:      # start on the closing line at the front: the two front edges of the tails are the ends
        start = max(range(len(chain)), key=lambda i: Y(chain[i].co) - abs(X(chain[i].co) - FRONT_SPLIT) * 2.0)
        chain = chain[start:] + chain[:start]
    flip = g.runs_with(chain[0], chain[1])
    n = len(chain)
    first_way = 1.0 if X(chain[min(4, n - 1)].co) > X(chain[0].co) else -1.0      # which way the chain sets off
    top_z = Z(chain[0].co)
    length = top_z - HEM

    arc = [0.0]
    for i in range(1, n):
        arc.append(arc[-1] + (chain[i].co - chain[i - 1].co).length / CM)
    from_end = [min(a, arc[-1] - a) for a in arc]
    cols = []
    for i, v in enumerate(chain):
        rx, ry = X(v.co), Y(v.co) - HIP_Y
        radius = math.hypot(rx, ry)
        cols.append({"x": rx / radius, "y": ry / radius, "r": radius, "side": "l" if rx >= 0.0 else "r",
                     "angle": math.atan2(rx, ry), "weights": g.weights_of(v), "front": smoothstep(-0.2, 0.5, ry / radius)})
    # The back vent: between the two columns either side of the middle of his back.
    back = [i for i in range(n - 1) if cols[i]["y"] < 0.0 and cols[i]["side"] != cols[i + 1]["side"]]
    vent = back[0] if back else None
    vent_arc = (arc[vent] + arc[vent + 1]) / 2.0 if vent is not None else None
    # Every slit that parts the tails: (the column it opens after, how far below the seam it starts). The closed coat
    # has the back vent only; the open coat is slit at both sides as well, which makes four separate tails.
    slits = [(vent, VENT_FROM)] if vent is not None else []
    if OPEN and vent is not None:
        sides = [i for i in range(n - 1) if (cols[i]["y"] < 0.0) != (cols[i + 1]["y"] < 0.0)]
        if len(sides) != 2 or vent in sides:
            raise SystemExit(f"[RenOutfit] expected one seam at each of his sides to slit the tails at, found columns {sides}")
        slits = sorted(slits + [(i, SIDE_SLIT_FROM) for i in sides])
    slit_arc = [(arc[i] + arc[i + 1]) / 2.0 for i, _ in slits]
    # Which way the cloth runs along the seam at each column (in centimetres left and forward): slits open along it.
    runs_x, runs_y = [], []
    for i in range(n):
        run = chain[min(i + 1, n - 1)].co - chain[max(i - 1, 0)].co
        size = math.hypot(X(run), Y(run)) or 1.0
        runs_x.append(X(run) / size)
        runs_y.append(Y(run) / size)

    depths = [0.0]
    while depths[-1] + 4.0 < length - 3.0:
        depths.append(depths[-1] + (2.5 if depths[-1] < 7.0 else 4.0))
    depths += [length - 1.6, length]

    # The loose chains the tails hang on: TAIL_CHAINS down each half, the first and the last on the half's two edges
    # (the front edge and the vent), the others evenly between. A column of cloth is carried by the chains either
    # side of it, and along them by the two links whose middles it lies between: it bends smoothly both ways.
    if vent is None:
        raise SystemExit("[RenOutfit] the tails have no back vent: the loose chains need the two halves it parts")
    link = length / TAIL_LINKS
    chain_cols, carried = [], {}
    bounds = [0] + [i + 1 for i, _ in slits] + [n]
    sheets = [list(range(bounds[k], bounds[k + 1])) for k in range(len(bounds) - 1)]
    if len(sheets) != TAIL_HALVES:
        raise SystemExit(f"[RenOutfit] the tails have {len(sheets)} sheets, the skeleton was given chains for {TAIL_HALVES}")
    for half, columns in enumerate(sheets):
        picked = []
        for k in range(TAIL_CHAINS):
            want = lerp(arc[columns[0]], arc[columns[-1]], k / (TAIL_CHAINS - 1.0))
            picked.append(min((i for i in columns if i not in picked), key=lambda i: abs(arc[i] - want)))
        if picked != sorted(picked):
            raise SystemExit(f"[RenOutfit] too few columns ({len(columns)}) in one half of the tails for {TAIL_CHAINS} chains")
        chain_cols.append(picked)
        for i in columns:
            after = next((k for k in range(1, TAIL_CHAINS) if arc[picked[k]] >= arc[i]), TAIL_CHAINS - 1)
            a, b = picked[after - 1], picked[after]
            part = max(0.0, min(1.0, (arc[i] - arc[a]) / max(arc[b] - arc[a], 1e-6)))
            carried[i] = ((half, after - 1, 1.0 - part), (half, after, part))

    def loose(i, depth):
        """The weights of column i at this depth on the tails' own chains."""
        f = min(max(depth / link - 0.5, 0.0), TAIL_LINKS - 1.0)
        low = min(int(f), TAIL_LINKS - 2)
        rule = defaultdict(float)
        for half, k, part in carried[i]:
            for l, share in ((low, 1.0 - (f - low)), (low + 1, f - low)):
                if part * share > 0.0:
                    rule[GROUP[tail_name(half, k, l)]] += part * share
        return dict(rule)

    def needed(c, depth):
        """How far out column c must be at this depth: the flare, and clear of the hips and legs."""
        radius = c["r"] + SKIRT_FLARE * depth
        # Clear of the hips and legs: the dressed shape's outermost surface on this spoke, plus the coat's gap.
        origin = at(c["x"] * 120.0, HIP_Y + c["y"] * 120.0, top_z - depth)
        hit, _, _, dist = LEGS_BVH.ray_cast(origin, -(LEFT * c["x"] + FWD * c["y"]).normalized(), 120.0 * CM)
        if hit is not None:
            radius = max(radius, 120.0 - dist / CM + COAT_MIN + TROUSERS_OFF)
        return radius
    profile = [[c["r"]] + [needed(c, depth) for depth in depths[1:]] for c in cols]
    if OPEN:
        # The open coat falls like a string pulled taut from the seam over his seat (or thigh) to the hem. Following
        # him instead, it went into the hollow of his lower back and round his seat: leather that clings.
        raw_profile = profile
        profile = [taut(depths, row) for row in profile]
        log(f"coat tails: pulled taut, at most {max(b - a for old, new in zip(raw_profile, profile) for a, b in zip(old, new)):.1f} cm "
            f"further out than his shape asks")

    rings = [list(chain)]
    radius_above = [c["r"] for c in cols]
    for j, depth in enumerate(depths):
        if j == 0:
            continue
        t = depth / length
        ring = []
        for i, c in enumerate(cols):
            radius = profile[i][j]
            radius = max(radius, radius_above[i])           # cloth hangs from its widest point; it does not tuck in
            radius_above[i] = radius
            fold = 0.5 + 0.5 * math.sin(SKIRT_FOLDS * c["angle"] + 0.6) + 0.25 * math.sin(SKIRT_FOLDS * 1.9 * c["angle"])
            radius += SKIRT_FOLD_DEPTH * (t ** 1.2) * max(0.0, fold)
            x, y = c["x"] * radius, HIP_Y + c["y"] * radius
            near_front = max(0.0, 1.0 - from_end[i] / 16.0) ** 2
            sign = 1.0 if c["side"] == "l" else -1.0
            x += (first_way if arc[i] < arc[-1] / 2.0 else -first_way) * FRONT_OPEN_HEM * t * near_front
            y -= 3.0 * t * near_front
            if OPEN:            # every slit opens a little toward the hem: its two edges part along the seam's run
                for (_, start), where in zip(slits, slit_arc):
                    near_slit = max(0.0, 1.0 - abs(arc[i] - where) / 7.0)
                    if depth > start and near_slit > 0.0:
                        part = (1.0 if arc[i] > where else -1.0) * 1.2 * near_slit * (depth - start) / (length - start)
                        x += runs_x[i] * part
                        y += runs_y[i] * part
            elif vent is not None and depth > VENT_FROM:
                near_vent = max(0.0, 1.0 - abs(arc[i] - vent_arc) / 7.0)
                x += sign * 1.2 * near_vent * (depth - VENT_FROM) / (length - VENT_FROM)
            # Weights: at the belt what the coat's body has there, then more and more the loose chains.
            ring.append(g.new_vert(at(x, y, top_z - depth), mix_weights(c["weights"], loose(i, depth), smoothstep(0.0, 0.18, t))))
        rings.append(ring)

    def skip(j, i):
        return any(i == slit and depths[j] >= start for slit, start in slits)
    g.loft(rings, False, flip, C_COAT, skip)

    def on_column(i, depth):
        j = max(k for k in range(len(depths)) if depths[k] <= depth + 1e-6)
        if j == len(depths) - 1:
            return rings[j][i].co.copy()
        return rings[j][i].co.lerp(rings[j + 1][i].co, (depth - depths[j]) / (depths[j + 1] - depths[j]))
    for half, picked in enumerate(chain_cols):
        for k, i in enumerate(picked):
            TAILS.append({"names": [tail_name(half, k, l) for l in range(TAIL_LINKS + 1)],
                          "points": [on_column(i, link * l) for l in range(TAIL_LINKS + 1)],
                          "out": (LEFT * cols[i]["x"] + FWD * cols[i]["y"]).normalized()})
    for columns in sheets:
        TAIL_PANELS.append(on_column(columns[len(columns) // 2], length - BAND_TOP))
    log(f"coat tails: {length:.0f} cm long, {n} columns x {len(depths)} rings, slits after columns "
        f"{[f'{i} (from {start:.0f} cm)' for i, start in slits]}; "
        f"{len(TAILS)} loose chains of {TAIL_LINKS} links of {link:.1f} cm, down columns {chain_cols}")


def add_collar(g, mask):
    runs = [r for r in g.edge_runs(mask) if Z(r[0][0].co) > WAIST + 30.0]
    if not runs:
        raise SystemExit("[RenOutfit] the coat has no edge at the neck to raise the collar from")
    chain, closed = runs[0]
    if closed:      # the collar is open where the coat closes: it starts and ends on the closing line
        start = max(range(len(chain)), key=lambda i: Y(chain[i].co) - abs(X(chain[i].co) - FRONT_SPLIT) * 2.0)
        chain = chain[start:] + chain[:start]
        closed = False
        gone = 0.0          # a notch: the collar leaves out the neckline's first and last COLLAR_NOTCH centimetres
        while len(chain) > 12 and gone + (chain[1].co - chain[0].co).length / CM <= COLLAR_NOTCH:
            gone += (chain[1].co - chain[0].co).length / CM
            chain = chain[1:]
        gone = 0.0
        while len(chain) > 12 and gone + (chain[-1].co - chain[-2].co).length / CM <= COLLAR_NOTCH:
            gone += (chain[-1].co - chain[-2].co).length / CM
            chain = chain[:-1]
    flip = g.runs_with(chain[0], chain[1])
    n = len(chain)
    arc = [0.0]
    for i in range(1, n):
        arc.append(arc[-1] + (chain[i].co - chain[i - 1].co).length / CM)
    from_end = [min(a, arc[-1] - a) for a in arc]
    # Which way each column leans to open the notch: along the neckline, away from the nearer end.
    aside = []
    for i in range(n):
        run = (chain[min(i + 1, n - 1)].co - chain[max(i - 1, 0)].co).normalized()
        aside.append(run if arc[i] < arc[-1] / 2.0 else -run)
    centre = NECK_CENTRE
    level = sum((v.co - centre).dot(NECK_DIR) for v in chain) / n
    heights = [0.0, 2.2, 4.6, COLLAR_HEIGHT - 1.0, COLLAR_HEIGHT]
    rings = [list(chain)]
    outs = []
    for v in chain:
        rel = v.co - centre
        outs.append((rel - NECK_DIR * rel.dot(NECK_DIR)).normalized())
    for h in heights[1:]:
        settle = smoothstep(0.0, 4.6, h)        # from the coat's own neck edge to a clean oval round his neck
        rises, axes, radii = [], [], []
        for i, out in enumerate(outs):
            throat = (0.5 + 0.5 * out.dot(FWD)) ** 2                           # lower under the chin, smoothly
            # An open collar's front points. Open revision: its top edge runs down to them in one straight slope,
            # under his jaw instead of into it.
            tip = 0.0 if closed else max(0.0, 1.0 - from_end[i] / COLLAR_TIP[1]) ** (1.0 if OPEN else 2.0)
            rises.append(h * (1.0 - COLLAR_TIP[0] * tip) * (1.0 - COLLAR_DIP * throat))
            axes.append(centre + NECK_DIR * (level + rises[i] * CM))
            radii.append(max(COLLAR_RADIUS - COLLAR_TAPER * rises[i], head_reach(axes[i], out) + COLLAR_GAP))
        # His jaw and ears make that radius jump from point to point: widen it to its neighbours, then even it out.
        # (Over the same stretch of collar however many columns it has: 3 either side and 3 rounds for 49 columns.)
        reach = max(3, int(round(n / 16.0)))
        wide = [max(radii[(i + k) % n] for k in range(-reach, reach + 1)) for i in range(n)]
        for _ in range(int(round(3.0 * (reach / 3.0) ** 2))):
            wide = [(wide[i - 1] + 2.0 * wide[i] + wide[(i + 1) % n]) / 4.0 for i in range(n)]
        ring = []
        for i, v in enumerate(chain):
            own = v.co + NECK_DIR * (rises[i] * CM) + outs[i] * (0.12 * rises[i] * CM)
            spot = own.lerp(axes[i] + outs[i] * (wide[i] * CM), settle)
            reach = head_reach(axes[i], outs[i])        # the settling ring must not cut through his neck either
            if reach > 0.0 and (spot - axes[i]).dot(outs[i]) / CM < reach + COLLAR_GAP:
                spot += outs[i] * ((reach + COLLAR_GAP) * CM - (spot - axes[i]).dot(outs[i]))
            spot += aside[i] * (COLLAR_OPEN * (h / COLLAR_HEIGHT) * max(0.0, 1.0 - from_end[i] / 5.0) ** 2 * CM)
            ring.append(g.new_vert(spot, g.weights_of(v)))
        rings.append(ring)
    g.loft(rings, closed, flip, C_COAT)
    table = []
    for h in (1.0, 3.0, 5.0, 7.0):
        axis = centre + NECK_DIR * (level + h * CM)
        table.append(f"+{h:.0f} cm: front {head_reach(axis, FWD):.1f}, side {head_reach(axis, LEFT):.1f}, back {head_reach(axis, -FWD):.1f}")
    log(f"collar: {n} columns, {COLLAR_HEIGHT:.1f} cm high; his neck reaches (from the collar's middle) {'; '.join(table)}")


def add_cuff(g, mask, s):
    """A turned-back cuff: the sleeve's end folded outward and back up the arm, showing the lining."""
    runs = [r for r in g.edge_runs(mask) if r[1]]
    if not runs:
        raise SystemExit(f"[RenOutfit] the coat's {s} sleeve has no end to fold the cuff from")
    chain, _ = runs[0]
    flip = g.runs_with(chain[0], chain[1])
    axis, hand = ARM[s]["dir"], ARM[s]["hand"]
    rings = [list(chain)]
    for back, lift in ((-0.5, 0.8), (CUFF_LENGTH - 1.2, 1.5), (CUFF_LENGTH, 1.6)):
        ring = []
        for v in chain:
            out = v.co - hand
            out = (out - axis * out.dot(axis)).normalized()
            ring.append(g.new_vert(v.co - axis * (back * CM) + out * (lift * CM), g.weights_of(v)))
        rings.append(ring)
    g.loft(rings, True, flip, lambda j, i: C_COAT if j == 0 else C_ACCENT)


# ---------------------------------------------------------------- the shirt's neck band
def build_shirt():
    """The fitted black shirt, as much of it as can ever be seen: a high neck band and the piece under the coat's
    neckline. It closes the gap between his neck and the coat (his body has no skin under the clothes it was built
    with, so without it one looks into him there)."""
    g = Garment("Shirt", envelope_bm)
    upper = lambda c, m: Z(c) > WAIST + 25.0 and arms_weight(m) < 0.5
    low = g.cut(NECK_AT - NECK_DIR * (3.5 * CM), NECK_DIR, upper)
    top = g.cut(NECK_AT + NECK_DIR * (SHIRT_NECK * CM), NECK_DIR, upper)
    g.keep(lambda c, m: upper(c, m) and g.side(low, c) > 0.0 and g.side(top, c) < 0.0)
    g.shell(lambda v: SHIRT_OFF, lambda v: SHIRT_OFF, smooth=2)
    fitted = 0
    for v in g.bm.verts:            # above the coat's neckline the band follows his real neck (the head's mesh)
        rel = v.co - NECK_CENTRE
        out = rel - NECK_DIR * rel.dot(NECK_DIR)
        if out.length < 1e-6:
            continue
        out.normalize()
        axis = NECK_CENTRE + NECK_DIR * rel.dot(NECK_DIR)
        reach = head_reach(axis, out)
        if reach > 0.0:
            above = (v.co - NECK_AT).dot(NECK_DIR) / CM
            v.co = v.co.lerp(axis + out * ((reach + SHIRT_OFF) * CM), smoothstep(-1.5, 1.0, above))
            fitted += 1
    bmesh.ops.smooth_vert(g.bm, verts=g.bm.verts, factor=0.3, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    g.hems_to_planes()
    log(f"shirt neck band: {len(g.bm.verts)} points, {fitted} fitted to his neck, {SHIRT_NECK:.1f} cm high")
    return g


def build_shirt_open():
    """The fitted black shirt of the open revision, complete: the whole trunk from the neck to well inside the
    trousers, with the starts of its sleeves (they end unseen inside the coat's). His body has no skin under the
    clothes it was built with and is not drawn at all, so wherever the open coat shows him, this is what is there.
    It is open at the throat: the neckline runs from the nape down to the pit of his throat, and below that a V is
    cut out, down to a point above where his real skin (the head's mesh) ends.
    Returns the garment; g.hidden(point, margin) says whether a point lies under the shirt, `margin` cm in from the
    neckline's edges (the yoke under it asks)."""
    g = Garment("Shirt", envelope_bm)
    upper = lambda c, m: Z(c) > WAIST + 25.0 and arms_weight(m) < 0.5
    chest = lambda c, m: upper(c, m) and Y(c) > Y(NECK_AT) + 3.0
    nape, pit = at(0.0, Y(NECK_AT) - 7.5, Z(NECK_AT) + 1.5), at(0.0, Y(NECK_AT) + 7.5, Z(NECK_AT) - 3.5)
    normal = LEFT.cross(pit - nape).normalized()
    top = g.cut(nape, normal if normal.dot(UP) > 0.0 else -normal, upper)
    low = g.cut(at(0.0, 0.0, WAIST - SHIRT_TUCK), UP, lambda c, m: arms_weight(m) < 0.3)
    point = at(0.0, 0.0, SHIRT_V)
    wedge = {}
    for s, sign in (("l", 1.0), ("r", -1.0)):
        normal = FWD.cross(LEFT * (sign * SHIRT_V_SPREAD) + UP * SHIRT_V_RISE).normalized()
        wedge[s] = g.cut(point, normal if normal.dot(LEFT) * sign > 0.0 else -normal, chest)

    def in_v(p, margin=0.0):
        return g.side(wedge["l"], p) < margin and g.side(wedge["r"], p) < margin

    def hidden(p, margin):
        front = Y(p) > Y(NECK_AT) + 3.0
        return g.side(top, p) < -margin and not (front and in_v(p, margin))
    g.hidden = hidden
    # Under each arm it is left open (a deep armhole, never seen: the coat's side and sleeve lie over it). There the
    # nearest leather is now the coat's side and now its sleeve, and a shirt tied to both tears when an arm moves.
    underarm = lambda c: abs(X(c)) > 14.5 and SHOULDER_Z - 28.0 < Z(c) < SHOULDER_Z - 5.0
    g.keep(lambda c, m: arms_weight(m) < 0.3 and leg_weight(m) < 0.5 and g.side(top, c) < 0.0 and g.side(low, c) > 0.0
           and not (chest(c, m) and in_v(c)) and not underarm(c))
    # Thin where it is tucked in (the trousers' waistband lies over it there) and close to his skin round the
    # open neck, where one sees the gap between the two.
    off = lambda v: (lerp(0.15, SHIRT_OFF, smoothstep(WAIST - 3.0, WAIST + 2.5, Z(v.co)))
                     * lerp(1.0, 0.45, smoothstep(SHIRT_V - 6.0, SHIRT_V - 1.0, Z(v.co))))
    g.shell(off, lambda v: off(v) * 0.9, smooth=3, finish=True)
    log(f"shirt: {len(g.bm.verts)} points; open at the throat down to {SHIRT_V:.1f} cm, tucked in to {WAIST - SHIRT_TUCK:.1f} cm")
    return g


def build_yoke(hidden=None):
    """The shirt over his collarbones and the tops of his shoulders. The head's mesh reaches down over them (in the
    game it is drawn, the body is not), and at its outer edge it follows the shoulder's helper bones: with an arm
    lifted high that edge comes out of the fold between the sleeve and the coat. So here the shirt is that skin's
    own triangles, lifted a little, with the very same weights: whatever the skin does, the shirt does with it, and
    what shows in the fold is black cloth, not skin. Its top edge is hidden under the neck band."""
    g = Garment("ShirtYoke", prepare(bmesh.new()))
    if HEAD_SKIN is None:
        return g
    HEAD_SKIN.normal_update()
    dl = HEAD_SKIN.verts.layers.deform.verify()
    limit, lift = (SHIRT_NECK - 2.0) * CM, SHIRT_OFF * 0.6 * CM
    made, source = {}, {}

    def lifted(v):
        if v not in made:
            made[v] = g.new_vert(v.co + v.normal * lift, dict(v[dl].items()))
            source[made[v]] = v
        return made[v]
    # Closed revision: all of that skin below the neck band. Open revision: only what lies under the shirt, a
    # centimetre in from its neckline, so that the open throat shows his skin and the shirt's edge hides this one's.
    under = (lambda p: hidden(p, 1.0)) if hidden else (lambda p: (p - NECK_AT).dot(NECK_DIR) < limit)
    for f in HEAD_SKIN.faces:
        if all(under(v.co) for v in f.verts):
            g.bm.faces.new([lifted(v) for v in f.verts])
    # The open edges turn in under the skin, so that no skin shows at the rim either.
    tucked = {}

    def tuck(v):
        if v not in tucked:
            tucked[v] = g.new_vert(source[v].co - source[v].normal * (2.0 * lift), g.weights_of(v))
        return tucked[v]
    for e in [e for e in g.bm.edges if e.is_boundary]:
        a, b = e.verts
        if g.runs_with(a, b):
            a, b = b, a
        g.bm.faces.new([a, b, tuck(b), tuck(a)])
    log(f"shirt yoke: {len(made)} points of the head's skin, lifted {lift / CM:.2f} cm, {len(tucked)} along its rim")
    return g


# ---------------------------------------------------------------- armour: plates laid over the coat
def coat_tree(coat):
    """A search tree over the coat's body and sleeves (not its collar, cuffs and tails): what a plate lies on."""
    tmp = coat.bm.copy()
    lined = tmp.faces.layers.int.get("lined")
    bmesh.ops.delete(tmp, geom=[f for f in tmp.faces if f[lined]], context="FACES")
    tmp.faces.ensure_lookup_table()
    return BVHTree.FromBMesh(tmp)


def wear_under(inner, coat, gap):
    """A garment worn under the coat's body and sleeves (the shirt). Wherever the coat covers it, it is kept `gap`
    cm inside the coat's leather and takes the coat's own bone weights there, so that the two move as one and the
    shirt cannot come through the coat when he lifts or lowers an arm. Where the coat stands open, nothing changes."""
    tmp = coat.bm.copy()
    lined = tmp.faces.layers.int.get("lined")
    # The coat's body and sleeves only: the tails and the collar hang or stand free of what is under them (they
    # carry the lining mark 1; a face of the body that keeps its lining carries 2).
    bmesh.ops.delete(tmp, geom=[f for f in tmp.faces if f[lined] == 1], context="FACES")
    bmesh.ops.triangulate(tmp, faces=tmp.faces)
    tmp.faces.ensure_lookup_table()
    tmp.normal_update()
    tree = BVHTree.FromBMesh(tmp)
    dl = tmp.verts.layers.deform.verify()
    pressed, covered, most = 0, 0, 0.0
    for v in inner.bm.verts:
        loc, normal, index, dist = tree.find_nearest(v.co)
        if loc is None or dist > 5.0 * CM:
            continue
        off = v.co - loc
        depth = -off.dot(normal)                        # how far inside the leather's outer side
        if (off + normal * depth).length > 0.6 * CM:    # the nearest leather is an edge of the coat: not under it
            continue
        covered += 1
        if depth < gap * CM:
            v.co -= normal * (gap * CM - depth)
            pressed += 1
            most = max(most, gap - depth / CM)
        face = tmp.faces[index]
        weights = defaultdict(float)
        for fv, share in zip(face.verts, poly_3d_calc([fv.co for fv in face.verts], loc)):
            for k, w in fv[dl].items():
                weights[k] += w * share
        v[inner.dl].clear()
        for k, w in weights.items():
            v[inner.dl][k] = w
    tmp.free()
    log(f"{inner.name} under the coat: {covered} of {len(inner.bm.verts)} points are covered and move with the coat; "
        f"{pressed} pressed in, the most by {most:.1f} cm, to lie {gap:.1f} cm inside the leather")


def plate(name, tree, centres, directions, offset, weights, closed=False, cap=False, stray=8.0):
    """A plate of armour on a regular grid. centres[j][i] and directions[j][i]: for every grid point, a place inside
    his arm and the way out from there. The plate lies `offset` cm outside the coat in that direction, evened out
    over the grid so that it does not copy the coat's folds, and never closer to the coat than `offset`.
    weights: one set for the whole plate (it moves as one stiff piece), or a function of the point."""
    rows, cols = len(directions), len(directions[0])
    raw = []
    for j in range(rows):
        line = []
        for i in range(cols):
            hit, _, _, dist = tree.ray_cast(centres[j][i] + directions[j][i] * (30.0 * CM), -directions[j][i], 30.0 * CM)
            line.append(None if hit is None else 30.0 - dist / CM)
        raw.append(line)
    found = [r for line in raw for r in line if r is not None]
    if len(found) < rows * cols * 0.6:
        raise SystemExit(f"[RenOutfit] the armour plate {name} found too little coat to lie on")
    middle = sorted(found)[len(found) // 2]
    raw = [[middle if r is None or abs(r - middle) > stray else r for r in line] for line in raw]

    def near(j, i):
        out = [raw[j][i]]
        for dj, di in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            jj, ii = j + dj, i + di
            if closed:
                ii %= cols
            if 0 <= jj < rows and 0 <= ii < cols:
                out.append(smooth[jj][ii])
        return sum(out) / len(out)
    smooth = [list(line) for line in raw]
    for _ in range(6):
        smooth = [[max(raw[j][i], near(j, i)) for i in range(cols)] for j in range(rows)]

    g = Garment(name, prepare(bmesh.new()))
    rings = []
    for j in range(rows):
        ring = []
        for i in range(cols):
            point = centres[j][i] + directions[j][i] * ((smooth[j][i] + offset) * CM)
            ring.append(g.new_vert(point, weights(point) if callable(weights) else weights))
        rings.append(ring)
    g.loft(rings, closed, False, 0)
    if cap:                                     # the dome's top: the first ring is closed by one face
        g.bm.faces.new(rings[0])
    bmesh.ops.recalc_face_normals(g.bm, faces=g.bm.faces)
    g.bm.normal_update()
    inside = sum((c for line in centres for c in line), Vector()) / (rows * cols)
    if sum(f.normal.dot(f.calc_center_median() - inside) for f in g.bm.faces) < 0.0:
        bmesh.ops.reverse_faces(g.bm, faces=g.bm.faces)
    gap = [smooth[j][i] - raw[j][i] for j in range(rows) for i in range(cols)]
    log(f"{name}: {rows} x {cols} points, {offset:.1f} to {offset + max(gap):.1f} cm off the coat")
    return g


def build_armour(coat):
    """Asymmetric, as the design asks: on the right, the sword arm, two plates down the upper arm; on the left, the arm he
    wards with, a guard round the forearm. Each arm plate moves as one stiff piece with the upper arm."""
    tree = coat_tree(coat)
    shoulder, elbow = bone("upperarm_r"), ARM["r"]["elbow"]
    down = (elbow - shoulder).normalized()              # down the upper arm
    over = (UP - down * UP.dot(down)).normalized()      # off the arm, upward and outward
    fore = down.cross(over).normalized()                # across the shoulder
    stiff = lambda name: {GROUP[name]: 1.0}

    def band(start, end, offset, name, weights, origin, axis, up, side, sweep, count):
        centres, directions = [], []
        steps = max(2, int(round((end - start) / 1.4)))
        for j in range(steps + 1):
            centre = origin + axis * (lerp(start, end, j / steps) * CM)
            line = []
            for i in range(count):
                turn = math.radians(lerp(-sweep, sweep, i / (count - 1))) if sweep < 180.0 else 2.0 * math.pi * i / count
                line.append((up * math.cos(turn) + side * math.sin(turn)).normalized())
            directions.append(line)
            centres.append([centre] * count)
        return plate(name, tree, centres, directions, offset, weights, closed=sweep >= 180.0, stray=2.5)

    # Two plates down the upper arm, the upper one over the lower one's top edge, open toward the body. They start
    # 10 cm below the shoulder joint: from there down the sleeve moves with the upper arm alone, so a stiff plate
    # stays on it however he lifts the arm. (A cap over the joint itself was tried: it cut into the coat as soon
    # as the arm went up, which it does in every climb.)
    plates = [band(14.5, 21.0, 0.4, "ArmPlateLower", stiff("upperarm_r"), shoulder, down, over, fore, 74.0, 15),
              band(10.0, 16.0, 0.4 + PLATE_THICK + 0.25, "ArmPlateUpper", stiff("upperarm_r"), shoulder, down, over, fore, 78.0, 15)]

    # The guard round the left forearm, between the elbow and the cuff. It follows the sleeve (the forearm twists).
    a = ARM["l"]
    length = (a["hand"] - a["elbow"]).length / CM
    up = (UP - a["dir"] * UP.dot(a["dir"])).normalized()
    plates.append(band(4.0, length - 11.5, PLATE_OFF * 0.75, "ForearmGuard", weights_at, a["elbow"], a["dir"], up,
                       a["dir"].cross(up).normalized(), 180.0, 26))
    return plates


def thicken(obj, thickness):
    """Gives a plate its thickness, outward, with a closed rim."""
    solid = obj.modifiers.new("Solid", "SOLIDIFY")
    solid.thickness = thickness * CM
    solid.offset = 1.0
    solid.use_rim = True
    solid.use_even_offset = False
    obj.modifiers.move(len(obj.modifiers) - 1, 0)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="Solid")
    return obj


# ---------------------------------------------------------------- belts, straps and buckles
class Extras:
    """Parts that lie on a garment: belts and buckles. Each takes the weights of the cloth it lies on."""

    def __init__(self):
        self.bm = bmesh.new()
        self.dl = self.bm.verts.layers.deform.verify()

    def vert(self, co, weights):
        v = self.bm.verts.new(co)
        for g, w in weights.items():
            v[self.dl][g] = w
        return v

    def section(self, garment, point, normal, where=None, near=None):
        """Where a plane cuts a garment: [(position, outward direction, weights)] in order, and whether it closes."""
        tmp = garment.bm.copy()
        dl = tmp.verts.layers.deform.verify()
        tmp.normal_update()

        def face_info(f):
            m = defaultdict(float)
            for v in f.verts:
                for k, w in mains(v, dl).items():
                    m[k] += w / len(f.verts)
            return f.calc_center_median(), m
        faces = [f for f in tmp.faces if where is None or where(*face_info(f))]
        geom = set(faces)
        for f in faces:
            geom.update(f.verts)
            geom.update(f.edges)
        cut = bmesh.ops.bisect_plane(tmp, geom=list(geom), dist=1e-5 * CM, plane_co=point, plane_no=normal)["geom_cut"]
        tmp.normal_update()
        runs = order_chains([e for e in cut if isinstance(e, bmesh.types.BMEdge)])
        if not runs:
            tmp.free()
            return [], False
        if near is not None:
            runs.sort(key=lambda r: (sum((v.co for v in r[0]), Vector()) / len(r[0]) - near).length)
        else:
            runs.sort(key=lambda r: -len(r[0]))
        chain, closed = runs[0]
        normal = normal.normalized()
        out = []
        for v in chain:
            away = v.normal - normal * v.normal.dot(normal)
            if away.length < 1e-6:
                continue
            if out and (v.co - out[-1][0]).length < 0.35 * CM:
                continue
            out.append((v.co.copy(), away.normalized(), dict(v[dl].items())))
        tmp.free()
        return out, closed

    def face(self, verts, facing, material):
        """A face wound so that it looks along `facing`."""
        a, b, c = verts[0].co, verts[1].co, verts[2].co
        if (b - a).cross(c - a).dot(facing) < 0.0:
            verts = list(reversed(verts))
        if len(set(verts)) == len(verts):
            self.bm.faces.new(verts).material_index = material

    def strap(self, points, closed, normal, width, lift, material):
        """A flat band over the points, standing `lift` cm off the cloth."""
        half = normal.normalized() * (width * 0.5 * CM)
        rows = []
        for co, away, weights in points:
            rows.append([self.vert(co + away * (0.05 * CM) + half, weights), self.vert(co + away * (lift * CM) + half, weights),
                         self.vert(co + away * (lift * CM) - half, weights), self.vert(co + away * (0.05 * CM) - half, weights)])
        n = len(rows)
        for i in range(n if closed else n - 1):
            a, b = rows[i], rows[(i + 1) % n]
            away = points[i][1]
            for k, facing in enumerate((half, away, -half)):
                self.face([a[k], a[k + 1], b[k + 1], b[k]], facing, material)

    def cord(self, points, closed, width, lift, material):
        """A narrow raised cord over the points, each (place, the cloth's outward direction, weights): embroidery.
        Unlike a strap it may turn any way on the cloth; its width lies across its own run. It is widest where it
        lies on the cloth and narrower on top."""
        n = len(points)
        rows = []
        for i, (co, away, weights) in enumerate(points):
            before = points[i - 1][0] if (i > 0 or closed) else co
            after = points[(i + 1) % n][0] if (i < n - 1 or closed) else co
            side = away.cross(after - before)
            if side.length < 1e-9:
                continue
            side = side.normalized() * (width * 0.5 * CM)
            top = co + away * (lift * CM)
            rows.append(([self.vert(co + side, weights), self.vert(top + side * 0.6, weights),
                          self.vert(top - side * 0.6, weights), self.vert(co - side, weights)], side, away))
        m = len(rows)
        for i in range(m if closed else m - 1):
            (a, side, away), (b, _, _) = rows[i], rows[(i + 1) % m]
            for k, facing in enumerate((side, away, -side)):
                self.face([a[k], a[k + 1], b[k + 1], b[k]], facing, material)

    def binding(self, garment, width, lift, material, thickness=0.0, where=None):
        """A band of even width bound over a garment's open edges: on the outside, round the edge and, if the
        cloth has a thickness (the coat's lining), back on the inside. where(point) picks which edges."""
        bm = garment.bm
        bm.normal_update()
        edges = [e for e in bm.edges if e.is_boundary and (where is None or where((e.verts[0].co + e.verts[1].co) / 2.0))]
        tree = BVHTree.FromBMesh(bm)

        def on_cloth(point):
            """The band's inner edge lies on the cloth, not on the flat through the edge point: where the cloth
            curves or twists (the collar's front points) a flat band would dip into it."""
            loc, _, _, dist = tree.find_nearest(point)
            return loc if loc is not None and dist < width * CM else point
        count = 0
        for chain, closed in order_chains(edges):
            n = len(chain)
            if n < 3:
                continue
            rows = []
            for i, v in enumerate(chain):
                before = chain[i - 1] if (i > 0 or closed) else v
                after = chain[(i + 1) % n] if (i < n - 1 or closed) else v
                run = (after.co - before.co).normalized()
                inward = v.normal.cross(run).normalized()
                centre = sum((f.calc_center_median() for f in v.link_faces), Vector()) / len(v.link_faces)
                if (centre - v.co).dot(inward) < 0.0:
                    inward = -inward
                weights = dict(v[garment.dl].items())
                out, under = v.normal * (lift * CM), -v.normal * ((thickness + lift) * CM)
                lip = -inward * (0.12 * CM)
                # In a sharp corner (the collar's notch) a full-width band would fold over itself: it narrows there.
                turn = (v.co - before.co).normalized().dot((after.co - v.co).normalized()) if before is not v and after is not v else 1.0
                wide = width * lerp(0.3, 1.0, smoothstep(0.2, 0.8, turn))
                row = [self.vert(on_cloth(v.co + inward * (wide * CM)) + out, weights), self.vert(v.co + lip + out, weights),
                       self.vert(v.co + lip + under, weights)]
                if thickness > 0.0:
                    row.append(self.vert(v.co + inward * (wide * CM) + under, weights))
                rows.append((row, v.normal.copy(), inward))
            for i in range(n if closed else n - 1):
                (a, nrm, inward), (b, _, _) = rows[i], rows[(i + 1) % n]
                for k, facing in enumerate((nrm, -inward, -nrm)[:len(a) - 1]):
                    self.face([a[k], a[k + 1], b[k + 1], b[k]], facing, material)
            count += 1
        return count

    def buckle(self, centre, across, up, away, width, height, bar, depth, weights, material):
        """A rectangular frame with a centre bar, lying on a strap."""
        across, up, away = across.normalized(), up.normalized(), away.normalized()

        def box(cx, cy, w, h):
            corners = []
            for z in (0.0, depth):
                for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    corners.append(self.vert(centre + across * ((cx + sx * w / 2) * CM) + up * ((cy + sy * h / 2) * CM)
                                             + away * (z * CM), weights))
            middle = sum((c.co for c in corners), Vector()) / 8.0
            for quad in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
                verts = [corners[i] for i in quad]
                self.face(verts, sum((c.co for c in verts), Vector()) / 4.0 - middle, material)
        box(0.0, (height - bar) / 2, width, bar)
        box(0.0, -(height - bar) / 2, width, bar)
        box((width - bar) / 2, 0.0, bar, height - 2 * bar)
        box(-(width - bar) / 2, 0.0, bar, height - 2 * bar)
        box(0.0, 0.0, bar * 0.7, height - 2 * bar)

    def button(self, centre, away, radius, height, weights, material, sides=10):
        """A small round button lying on the cloth: a low drum, a little narrower on top."""
        away = away.normalized()
        across = away.orthogonal().normalized()
        along_ = away.cross(across)
        rings = []
        for lift, size in ((0.0, 1.0), (height, 0.8)):
            rings.append([self.vert(centre + away * (lift * CM) + (across * math.cos(2.0 * math.pi * k / sides)
                                                                + along_ * math.sin(2.0 * math.pi * k / sides)) * (radius * size * CM),
                                    weights) for k in range(sides)])
        for k in range(sides):
            j = (k + 1) % sides
            middle = (rings[0][k].co + rings[0][j].co) / 2.0
            self.face([rings[0][k], rings[0][j], rings[1][j], rings[1][k]], middle - centre, material)
        self.face(list(rings[1]), away, material)

    def belt(self, garment, point, normal, width, lift, material, where=None, near=None, close=False,
             buckle=None, buckle_at=None):
        points, closed = self.section(garment, point, normal, where, near)
        if len(points) < 4:
            raise SystemExit(f"[RenOutfit] a belt on {garment.name} found nothing to lie on")
        self.strap(points, closed or close, normal, width, lift, material)
        if buckle:
            i = max(range(len(points)), key=lambda k: buckle_at(points[k][0]))
            co, away, weights = points[i]
            nxt = points[(i + 1) % len(points)][0] if (closed or close or i + 1 < len(points)) else points[i - 1][0]
            across = (nxt - co) - away * (nxt - co).dot(away)
            w, h, bar = buckle
            self.buckle(co + away * (lift * CM), across, normal, away, w, h, bar, 0.45, weights, 1)

    def to_object(self, slots):
        return make_object("Extras", self.bm, slots)


# ---------------------------------------------------------------- the preview's studio (not saved in the .blend)
def studio():
    """Lights, a grey room and the renderer for the previews. His body and the clothes he was built with are not
    drawn, as in the game (the outfit covers all of him; only his head shows)."""
    if built is not None:
        built.hide_render = True
    body.hide_render = True
    to_world = body.matrix_world
    upright = to_world.to_3x3().normalized()
    for lname, energy, size, colour, where in (
        ("Key", 230.0, 3.0, (1.0, 0.97, 0.92), (-2.2, 3.0, 2.6)),
        ("Fill", 90.0, 4.0, (0.75, 0.85, 1.0), (2.8, 2.4, 1.0)),
        ("RimL", 280.0, 2.0, (0.6, 0.75, 1.0), (2.0, -2.6, 2.2)),
        ("RimR", 200.0, 2.0, (0.8, 0.85, 1.0), (-2.4, -2.4, 1.6)),
    ):
        light = bpy.data.lights.new(lname, type="AREA")
        light.energy, light.size, light.color = energy, size, colour
        lo = bpy.data.objects.new(lname, light)
        lo.location = upright @ (LEFT * where[0] + FWD * where[1] + UP * where[2]) + to_world @ at(0, 0, 0)
        lo.rotation_euler = (to_world @ at(0, 0, 100.0) - lo.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)
    world = bpy.data.worlds.new("PreviewWorld")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.30, 0.31, 0.34, 1.0)
        bg.inputs["Strength"].default_value = 1.0
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 96
    scene.render.resolution_x, scene.render.resolution_y = 900, 1500


def render(name, turn, look_z=96.0, distance=4.4, lens=70.0, look=None, rise=0.0):
    """One preview picture. turn: where the camera stands, round him (0 in front of him); look_z: the height it
    looks at, on his middle line, or look: a point of the mesh; rise: how far above that the camera stands (m)."""
    to_world = body.matrix_world
    upright = to_world.to_3x3().normalized()
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam = bpy.data.objects.new(name, cam_data)
    target = to_world @ at(0.0, 0.0, look_z) if look is None else to_world @ look
    cam.location = (target + (upright @ (LEFT * math.sin(turn) + FWD * math.cos(turn))).normalized() * distance
                    + (upright @ UP).normalized() * rise)
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.filepath = os.path.join(OUT_DIR, f"{STEM}_{name}.png")
    bpy.ops.render.render(write_still=True)
    log(f"rendered {name}")


# ---------------------------------------------------------------- build
trousers_g = build_trousers()
if not OPEN:
    trousers = trousers_g.to_object(["Ren_Trousers"])
boots_g, feet_g = build_boots()
if "--boots-only" in ARGV:      # for shaping the boots: as far as the boots, four pictures of them, nothing saved
    for _made in (boots_g.to_object(["Ren_Boots"]), feet_g.to_object(["Ren_Boots", "Ren_Sole"]), trousers_g.to_object(["Ren_Trousers"])):
        for _face in _made.data.polygons:       # as the finished outfit is shaded
            _face.use_smooth = True
    os.makedirs(OUT_DIR, exist_ok=True)
    studio()
    _foot = bone("ball_l") - UP * (Z(bone("ball_l")) * CM)
    render("Boots", -0.6, look_z=22.0, distance=1.7)
    render("BootSide", math.pi / 2.0, distance=1.35, look=_foot + UP * (11.0 * CM) - FWD * (7.0 * CM))
    render("BootFront", 0.35, distance=1.2, look=_foot + UP * (9.0 * CM), rise=0.3)
    render("BootInside", -math.pi / 2.0 + 0.5, distance=1.35, look=_foot + UP * (11.0 * CM) - FWD * (7.0 * CM), rise=0.15)
    render("BootTop", 0.02, distance=1.2, look=_foot + UP * (4.0 * CM) - FWD * (6.0 * CM), rise=1.15)
    raise SystemExit(0)
gloves_g, gloves = build_gloves()
coat_g = build_coat()
shirt_g = build_shirt_open() if OPEN else build_shirt()
if OPEN:
    wear_under(shirt_g, coat_g, COAT_THICK + 0.3)
yoke_g = build_yoke(shirt_g.hidden if OPEN else None)

plates_g = [] if OPEN else build_armour(coat_g)

# What the extras are made of, by number: 0 belt leather, 1 silver, 2 silver trim, 3 the shirt's cloth, 4 the coat's leather.
EXTRA_SLOTS = ["Ren_Belt", "Ren_Silver", "Ren_Trim"] + (["Ren_Shirt", "Ren_Welt" if TINT else "Ren_Coat"] if OPEN else [])
extras = Extras()
trunk_only = lambda c, m: arms_weight(m) < 0.3
if OPEN:
    # Two belts on his trousers, seen in the coat's opening: the waist belt with the large buckle in the middle,
    # and under it the sword belt, slanting down to his left hip. Both end a little way in under the coat's
    # fronts (BELT_ROOM); round his sides and back there is no belt for the coat to lie on.
    front_arc = lambda c, m: arms_weight(m) < 0.3 and Y(c) > HIP_Y and abs(X(c)) < 15.0
    extras.belt(trousers_g, at(0, 0, WAIST - 0.8), UP, 4.0, 0.4, 0, front_arc,
                buckle=(5.6, 4.8, 0.8), buckle_at=lambda p: Y(p) - abs(X(p)) * 2.0)
    extras.belt(trousers_g, at(0, 0, WAIST - 7.0), along(0.18, 0.0, 1.0), 2.4, 0.35, 0, front_arc,
                buckle=(3.2, 3.0, 0.5), buckle_at=lambda p: Y(p) - abs(X(p) + 5.0) * 2.0)
else:
    # The belt that closes the coat, with the large buckle off-centre; the sword belt slants down to his left hip.
    extras.belt(coat_g, at(0, 0, WAIST), UP, BELT_WIDTH, 0.55, 0, trunk_only, close=True,
                buckle=(6.4, 5.6, 0.9), buckle_at=lambda p: Y(p) - abs(X(p) - 3.5) * 2.0)
    extras.belt(coat_g, at(0, 0, WAIST - 4.5), along(0.26, 0.0, 1.0), SWORD_BELT_WIDTH, 0.5, 0, trunk_only, close=True,
                buckle=(3.6, 3.4, 0.6), buckle_at=lambda p: Y(p) - abs(X(p) + 9.0) * 2.0)
GLOVE_STRAP = 1.8 if OPEN else 5.5      # how far up the arm from the wrist bone: below the open coat's plain sleeve end
for s, sign in (("l", 1.0), ("r", -1.0)):
    one_leg = lambda c, m, s=s: leg_weight(m, s) > 0.5
    for z in (12.5, BOOT_TOP - 5.0):
        extras.belt(boots_g, at(0, 0, z), UP, 1.9, 0.4, 0, one_leg, near=at(sign * 13.0, 0, z),
                    buckle=(2.6, 2.6, 0.45), buckle_at=lambda p, sign=sign: sign * X(p))
    one_arm = lambda c, m, s=s: arm_weight(m, s) > 0.5
    extras.belt(gloves_g, ARM[s]["hand"] - ARM[s]["dir"] * (GLOVE_STRAP * CM), ARM[s]["dir"], 1.7, 0.3, 0, one_arm,
                buckle=(2.2, 2.2, 0.4), buckle_at=lambda p, sign=sign: sign * X(p) - Y(p))
if OPEN:
    # The shirt: a button band down its front with small buttons, and a flat band round its open neck.
    shirt_front = lambda c, m: arms_weight(m) < 0.3 and Y(c) > SPINE_Y and WAIST + 1.0 < Z(c) < SHIRT_V + 0.5
    placket, _ = extras.section(shirt_g, at(0.05, 0, 0), LEFT, shirt_front)
    if len(placket) < 4:
        raise SystemExit("[RenOutfit] found no shirt front to lay the button band on")
    extras.strap(placket, False, LEFT, 2.4, 0.09, 3)
    _z, _buttons = SHIRT_V - 3.0, 0
    while _z > WAIST + 4.0:
        co, away, weights = min(placket, key=lambda point: abs(Z(point[0]) - _z))
        extras.button(co + away * (0.09 * CM), away, 0.55, 0.16, weights, 1)
        _z, _buttons = _z - 6.5, _buttons + 1
    extras.binding(shirt_g, 1.2, 0.12, 3,
                   where=lambda p: Z(p) > SHIRT_V - 1.0 and math.hypot(X(p), Y(p) - Y(NECK_CENTRE)) < 12.0)
    # A half belt across the coat's back, from side to side, held by a silver button at each end.
    back_only = lambda c, m: arms_weight(m) < 0.3 and Y(c) < HIP_Y - 3.0
    half_belt, _ = extras.section(coat_g, at(0, 0, WAIST), UP, back_only)
    if len(half_belt) < 8:
        raise SystemExit("[RenOutfit] found no back of the coat to lay the half belt on")
    extras.strap(half_belt, False, UP, BACK_BELT, 0.45, 0)
    for co, away, weights in (half_belt[2], half_belt[-3]):
        extras.button(co + away * (0.45 * CM), away, 1.0, 0.3, weights, 1)

    # Seams, as a tailor's raised welts in the coat's own leather: down each side, and where each sleeve is set in.
    WELTS = []          # where each lies: (points, closed); a row of stitches is drawn either side of it
    def welt(name, garment, point, normal, where, near=None):
        points, closed = extras.section(garment, point, normal, where, near)
        if len(points) < 6:
            log(f"seam {name}: found too little coat to lie on; left out")
            return 0
        extras.cord(points, closed, 0.34, 0.07, 4)
        WELTS.append((points, closed))
        return 1
    _armpit = Z(bone("upperarm_l")) - 14.0
    _seams = 0
    for s, sign in (("l", 1.0), ("r", -1.0)):
        _seams += welt(f"side {s}", coat_g, at(0, HIP_Y, 0), FWD,
                       lambda c, m, sign=sign: arms_weight(m) < 0.2 and X(c) * sign > 6.0 and WAIST - 5.0 < Z(c) < _armpit)
        _shoulder = bone(f"upperarm_{s}")
        # A set-in sleeve's seam lies in the tailor's armhole plane: upright, over the tip of the shoulder and down
        # through the armpit, leaning in toward the body as it goes down. Its top moves with the body and its foot
        # with the arm. (It was a ring square to the arm: that turns into a ridge across the upper arm as soon as
        # the arm hangs, like the hem of a short sleeve.)
        _armhole = (LEFT * (sign * 12.0) - UP * 5.0).normalized()
        _seams += welt(f"armhole {s}", coat_g, _shoulder + LEFT * (sign * 1.5 * CM), _armhole,
                       lambda c, m, p=_shoulder: (c - p).length < 17.0 * CM)       # the longest cut: the armhole itself
    log(f"shirt: button band with {_buttons} buttons; half belt across the back over {len(half_belt)} points; {_seams} seams")
    # Bindings: silver along every edge of the coat; a leather welt on the boot tops and the glove cuffs.
    bound = extras.binding(coat_g, BINDING, 0.2, 2, thickness=COAT_THICK)
else:
    # The closing line down the chest, off-centre, with four silver clasps across it.
    chest_front = lambda c, m: arms_weight(m) < 0.3 and Y(c) > SPINE_Y and WAIST - 3.0 < Z(c) < Z(NECK_AT) - 0.4
    seam, _ = extras.section(coat_g, at(FRONT_SPLIT, 0, 0), LEFT, chest_front)
    if len(seam) < 4:
        raise SystemExit("[RenOutfit] found no chest to lay the closing line on")
    extras.strap(seam, False, LEFT, 1.0, 0.14, 2)
    for z in (WAIST + 9.0, WAIST + 18.0, WAIST + 27.0, WAIST + 36.0):
        co, away, weights = min(seam, key=lambda point: abs(Z(point[0]) - z))
        extras.buckle(co + away * (0.3 * CM), LEFT, UP, away, 6.4, 2.0, 0.55, 0.4, weights, 1)
    # Bindings: silver along every edge of the coat; a leather welt on the boot tops and the glove cuffs.
    # (Not along the bottom of the collar's notch: a band cannot turn that corner, from the upright collar onto the
    # chest, without twisting. The collar's binding ends at its two front corners instead.)
    bound = extras.binding(coat_g, BINDING, 0.22, 2, thickness=COAT_THICK,
                           where=lambda p: Z(p) < WAIST + 30.0 or abs((p - NECK_AT).dot(NECK_DIR)) > 0.3 * CM)
extras.binding(boots_g, 1.6, 0.25, 0, where=lambda p: Z(p) > BOOT_TOP - 3.0)
if OPEN:        # where the shaft meets the foot: a stitched-down edge, not a cut one
    extras.binding(boots_g, 0.9, 0.18, 0, where=lambda p: Z(p) < Z(bone("foot_l")) + 2.5)
extras.binding(gloves_g, 1.0, 0.15, 0)
if not OPEN:
    extras.binding(shirt_g, 0.45, 0.06, 2, where=lambda p: (p - NECK_AT).dot(NECK_DIR) > (SHIRT_NECK - 0.8) * CM)   # a silver thread
for _plate in plates_g:                                  # a raised rim round every plate
    extras.binding(_plate, 0.5, PLATE_THICK + 0.12, 1)
log(f"bindings on {bound} coat edges")
# ---------------------------------------------------------------- embroidery
class Cloth:
    """A garment's outside as something embroidery can be laid on."""

    def __init__(self, garment):
        self.bm = garment.bm.copy()
        self.bm.faces.ensure_lookup_table()
        self.bm.normal_update()
        self.dl = self.bm.verts.layers.deform.verify()
        self.tree = BVHTree.FromBMesh(self.bm)

    def under(self, point, away, reach=4.0):
        """The cloth under a point, looked for from `reach` cm outside it (outside is `away`): the place, the
        cloth's outward direction there and its bone weights (those of the face's corners, by nearness), or None."""
        hit, normal, index, _ = self.tree.ray_cast(point + away * (reach * CM), -away, 2.0 * reach * CM)
        if hit is None:
            return None
        face = self.bm.faces[index]
        weights = defaultdict(float)
        for v, share in zip(face.verts, poly_3d_calc([v.co for v in face.verts], hit)):
            for g, w in v[self.dl].items():
                weights[g] += w * share
        return hit, (normal if normal.dot(away) > 0.0 else -normal).normalized(), dict(weights)

    def lay(self, points, away, reach=4.0):
        """A line of points laid on the cloth. A point that finds no cloth breaks the line: returns the whole pieces."""
        runs, run = [], []
        for point in points:
            found = self.under(point, away, reach)
            if found is None:
                if len(run) > 1:
                    runs.append(run)
                run = []
            else:
                run.append(found)
        if len(run) > 1:
            runs.append(run)
        return runs


def polyline(points, step=0.45, closed=False):
    """Points every `step` cm along the straight pieces through the given (u, v) points. A closed line does not
    repeat its first point."""
    pts = list(points) + ([points[0]] if closed else [])
    out = []
    for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(u1 - u0, v1 - v0) / step + 0.5))
        out.extend((lerp(u0, u1, i / n), lerp(v0, v1, i / n)) for i in range(n))
    if not closed:
        out.append(pts[-1])
    return out


def arc(cu, cv, radius, start, end, step=0.45):
    """Points along a circle's arc; angles in degrees, counted from +u toward +v."""
    n = max(2, int(abs(math.radians(end - start)) * radius / step + 0.5))
    return [(cu + radius * math.cos(math.radians(lerp(start, end, i / n))),
             cv + radius * math.sin(math.radians(lerp(start, end, i / n)))) for i in range(n + 1)]


def lune(ca, ra, cb, rb, step=0.45):
    """The crescent that is inside circle a and outside circle b, as a closed line."""
    def part(c, r, keep):
        n = max(24, int(2.0 * math.pi * r / step))
        pts = [(c[0] + r * math.cos(2.0 * math.pi * i / n), c[1] + r * math.sin(2.0 * math.pi * i / n)) for i in range(n)]
        kept = [keep(p) for p in pts]
        if all(kept) or not any(kept):
            raise SystemExit("[RenOutfit] the two circles of a crescent do not cross")
        i = next(i for i in range(n) if kept[i] and not kept[i - 1])
        run = []
        while kept[i % n]:
            run.append(pts[i % n])
            i += 1
        return run
    outer = part(ca, ra, lambda p: math.hypot(p[0] - cb[0], p[1] - cb[1]) >= rb)
    inner = part(cb, rb, lambda p: math.hypot(p[0] - ca[0], p[1] - ca[1]) <= ra)
    return outer + inner[::-1]


def eclipse_mark(whole=True):
    """The mark of the eclipse, our own design: the sun's rim with the moon across it, so that a crescent of sun is
    left; a crown of sixteen rays, long and short in turn; below it a fang, the blade he carries, pointing down;
    and two horns that cradle the sun from below. whole=False: rim and crescent only (the small mark on the chest).
    Returns [(points, closed)] in cm about the sun's centre, v upward."""
    lines = [(arc(0.0, 0.0, 4.6, 0.0, 360.0)[:-1], True),
             (lune((0.0, 0.0), 3.5, (1.15, 0.55), 3.1), True)]
    if not whole:
        return lines
    for k in range(16):
        if k == 8:                              # straight down: the fang's place
            continue
        angle = math.radians(90.0 + k * 22.5)
        c, s = math.cos(angle), math.sin(angle)
        if k % 2 == 0:                          # a long ray: a narrow leaf
            r0, r1, half = 5.7, 9.3, 0.6
            rm = lerp(r0, r1, 0.3)
            leaf = [(c * r0, s * r0), (c * rm - s * half, s * rm + c * half), (c * r1, s * r1), (c * rm + s * half, s * rm - c * half)]
            lines.append((polyline(leaf, closed=True), True))
        else:                                   # a short ray: one stitch
            lines.append((polyline([(c * 5.7, s * 5.7), (c * 7.2, s * 7.2)]), False))
    blade = [(0.0, -5.7), (1.7, -7.6), (1.0, -14.5), (0.0, -21.5), (-1.0, -14.5), (-1.7, -7.6)]
    lines.append((polyline(blade, closed=True), True))
    lines.append((polyline([(0.0, -9.2), (0.0, -17.5)]), False))
    for start, end in ((196.0, 257.0), (344.0, 283.0)):
        lower = arc(0.0, 0.0, 12.0, start, end)             # thin at its outer tip, 1.4 cm thick beside the fang
        upper = arc(0.0, 1.4, 12.0, end, start)
        lines.append((lower + upper, True))
    return lines


def embroider(cloth, lines, centre, right, up, away, scale, width, reach=40.0):
    """Lays a drawing on the cloth as silver cord: (u, v) is u cm along `right` and v cm along `up` from `centre`,
    and the cloth is looked for along -away. Returns the length laid, in cm."""
    laid = 0.0
    for pts, closed in lines:
        runs = cloth.lay([centre + right * (u * scale * CM) + up * (v * scale * CM) for u, v in pts], away, reach)
        for run in runs:
            extras.cord(run, closed and len(runs) == 1 and len(run) == len(pts), width, CORD_LIFT, 2)
            laid += sum((b[0] - a[0]).length for a, b in zip(run, run[1:])) / CM
    return laid


def hem_band(cloth, near):
    """Round one half of the tails, above the binding: a row of pointed arches under one straight cord. The arches
    are fitted so that a whole number of them fills the half, from front edge to back vent."""
    def line_at(height):
        points, _ = extras.section(coat_g, at(0, 0, HEM + height), UP, None, near)
        if len(points) < 4:
            raise SystemExit("[RenOutfit] found no tails to lay the hem's embroidery on")
        lengths = [0.0]
        for a, b in zip(points, points[1:]):
            lengths.append(lengths[-1] + (b[0] - a[0]).length / CM)
        return points, lengths
    laid = 0.0
    # The straight cord, kept off the bindings of the two edges.
    points, lengths = line_at(BAND_TOP)
    run = [p for p, s in zip(points, lengths) if BAND_INSET <= s <= lengths[-1] - BAND_INSET]
    extras.cord(run, False, CORD * 0.85, CORD_LIFT, 2)
    laid += lengths[-1] - 2.0 * BAND_INSET
    # The arches: measured along the cloth at their middle height, each point then moved up or down on the cloth.
    middle = BAND_BASE + BAND_ARCH * 0.5
    points, lengths = line_at(middle)
    span = lengths[-1] - 2.0 * BAND_INSET
    arches = max(1, int(round(span / BAND_PERIOD)))
    samples = arches * 18
    run, k = [], 0
    for i in range(samples + 1):
        s = BAND_INSET + span * i / samples
        while k < len(lengths) - 2 and lengths[k + 1] < s:
            k += 1
        t = (s - lengths[k]) / max(lengths[k + 1] - lengths[k], 1e-9)
        co = points[k][0].lerp(points[k + 1][0], t)
        away = points[k][1].lerp(points[k + 1][1], t).normalized()
        from_tip = abs(2.0 * ((i / 18.0) % 1.0) - 1.0)          # 1 where two arches meet, 0 at an arch's point
        height = BAND_BASE + BAND_ARCH * (1.0 - from_tip) ** 0.55
        found = cloth.under(co + UP * ((height - middle) * CM), away)
        if found is not None:
            run.append(found)
    extras.cord(run, False, CORD * 0.7, CORD_LIFT, 2)
    laid += sum((b[0] - a[0]).length for a, b in zip(run, run[1:])) / CM
    return laid, arches


def build_lapels(coat):
    """The lapels of the open coat: the top of each front edge turned back onto the chest, widest just under the
    collar and running out LAPEL_LENGTH further down the edge. Each is a second layer of leather that lies on the
    coat and takes the weights of the leather under it."""
    g = Garment("Lapels", prepare(bmesh.new()))
    cloth = Cloth(coat)
    across, made = 5, 0
    for s, sign in (("l", 1.0), ("r", -1.0)):
        runs = coat.edge_runs(1 << coat.front[s])
        if not runs:
            raise SystemExit(f"[RenOutfit] the coat's {s} front has no edge to turn a lapel back from")
        chain = list(runs[0][0])
        if Z(chain[0].co) < Z(chain[-1].co):
            chain.reverse()                         # from the collar down
        rows, gone = [], 0.0
        for i, v in enumerate(chain):
            if i:
                gone += (v.co - chain[i - 1].co).length / CM
            if gone < 1.5:                          # a notch between the collar and the lapel
                continue
            if gone > LAPEL_LENGTH:
                break
            width = max(0.25, LAPEL_WIDTH * (1.0 - (gone - 1.5) / (LAPEL_LENGTH - 1.5)) ** 0.75)
            # Outward here: the coat's own, taken a little way in from the edge (an edge point's is skewed).
            first = cloth.under(v.co + LEFT * (sign * 0.8 * CM), FWD, 6.0)
            if first is None:
                continue
            away = first[1]
            aside = (LEFT * sign - away * away.dot(LEFT * sign)).normalized()
            row = []
            for k in range(across + 1):
                found = cloth.under(v.co + aside * (width * k / across * CM), away, 4.0) if k else (v.co, away, coat.weights_of(v))
                if found is None:
                    break
                row.append(g.new_vert(found[0] + found[1] * ((0.02 if k == 0 else 0.08) * CM), found[2]))
            if len(row) == across + 1:
                rows.append((row, away))
        for (a, away), (b, _) in zip(rows, rows[1:]):
            for k in range(across):
                quad = [a[k], a[k + 1], b[k + 1], b[k]]
                if (quad[1].co - quad[0].co).cross(quad[2].co - quad[0].co).dot(away) < 0.0:
                    quad.reverse()
                g.bm.faces.new(quad)
        made += len(rows)
    log(f"lapels: {made} rows of {across + 1} points, {LAPEL_WIDTH:.1f} cm wide under the collar, {LAPEL_LENGTH:.0f} cm down the edge")
    return g


lapels_g = None
if OPEN:
    lapels_g = build_lapels(coat_g)
    # Silver along the lapel's free edges (not along the fold, which is the coat's own front edge).
    _fold = lambda p: min(abs(coat_g.side(coat_g.front[s], p)) for s in "lr")
    extras.binding(lapels_g, 0.35, LAPEL_THICK + 0.08, 2, where=lambda p: _fold(p) > 0.4)

if EMBROIDERY:
    _cloth = Cloth(coat_g)
    # The mark on the back, between the belt and the collar, as large as fits there (at most its drawn size).
    _low, _high = WAIST + BELT_WIDTH * 0.5 + 3.0, Z(NECK_AT) - 3.0
    _scale = min(1.0, (_high - _low) / (9.3 + 21.5))
    _laid = embroider(_cloth, eclipse_mark(), at(0, SPINE_Y, _high - 9.3 * _scale), LEFT, UP, -FWD, _scale, CORD)
    if not OPEN:
        # A small one on his right chest (the coat closes to his left of centre; the armour is on his right arm).
        _laid += embroider(_cloth, eclipse_mark(False), at(-9.5, SPINE_Y, Z(NECK_AT) - 15.0), LEFT, UP, FWD, 0.5, CORD * 0.6)
    _arches = 0
    # The band of arches: round each sheet of the tails (the closed coat's two halves, the open coat's four tails).
    # Not where the open coat's edges are embroidered with drawn thread instead (DO_MAPS, below).
    for _near in ([] if DO_MAPS else TAIL_PANELS if OPEN else [at(_side * 18.0, HIP_Y, HEM + BAND_TOP) for _side in (-1.0, 1.0)]):
        _length, _count = hem_band(_cloth, _near)
        _laid += _length
        _arches += _count
    log(f"embroidery: {_laid:.0f} cm of silver cord; the mark on the back at {_scale:.2f} of its drawn size "
        f"({23.2 * _scale:.0f} x {30.8 * _scale:.0f} cm); {_arches} arches round the hem")

# ---------------------------------------------------------------- embroidery drawn as thread (the open coat's maps)
THREADS, SEAM_STITCHES = [], []         # lines on the coat's leather: [(places, half widths in cm)], for the detail map
if DO_MAPS:
    _tree = BVHTree.FromBMesh(coat_g.bm)
    _lapel_foot = min(Z(v.co) for v in lapels_g.bm.verts) - 1.0        # the front edges' vine stays below the lapels
    _told = defaultdict(list)
    for _guide in maps.edge_guides(coat_g.bm, order_chains, CM, trim=1.4):
        _points = _guide["points"]
        _length = _guide["s"][-1]
        _zs = [Z(p) for p in _points]
        _mid = sum(_points, Vector((0.0, 0.0, 0.0))) / len(_points)
        if min((_mid - ARM[_s]["hand"]).length for _s in "lr") < 16.0 * CM:
            # A sleeve's end: a smaller vine all the way round the forearm.
            _kind, _lines = "sleeve end", maps.vine(_length, closed=_guide["closed"], scale=0.8)
        elif Z(_mid) > Z(NECK_AT) + 3.0:
            # The collar's top edge: a small vine round the back and sides of the neck, an eclipse at the back. It
            # keeps off the two front points, where the collar is too low to hold it.
            _back = min(range(len(_points)), key=lambda i: abs(X(_points[i])) + (0.0 if Y(_points[i]) < Y(NECK_CENTRE) else 100.0))
            _kind, _lines = "collar", maps.vine(_length, scale=0.7, medallion=_guide["s"][_back], inset=(9.0, 9.0))
        elif max(_zs) < HEM + 6.0:
            # A tail's hem: the vine from its front corner to its back one, an eclipse in the middle.
            if Y(_points[0]) < Y(_points[-1]):
                _guide = maps.turned(_guide)
            _kind, _lines = "hem", maps.vine(_length, medallion=_length / 2.0)
        elif Y(_mid) > HIP_Y + 5.0:
            # A front edge: the vine grows up it, from above the hem's own band to the foot of the lapel.
            if _zs[0] > _zs[-1]:
                _guide, _zs = maps.turned(_guide), _zs[::-1]
            _top = next((_guide["s"][i] for i, z in enumerate(_zs) if z > _lapel_foot), _length)
            _kind, _lines = "front edge", maps.vine(_length, inset=(5.6 if _zs[0] < HEM + 6.0 else 0.0, _length - _top))
        else:
            _kind, _lines = "slit", maps.plain_line(_length)            # the side slits and the back vent: one line
        _lines = _lines + maps.stitches(_length, 1.05)                  # a row of stitches just inside the binding
        THREADS += maps.lay_strokes(_guide, _lines, _tree, CM)
        _told[_kind].append(_length)
    for _points, _closed in WELTS:
        SEAM_STITCHES += maps.stitch_rows([p[0] for p in _points], [p[1] for p in _points], _closed, (-0.42, 0.42), CM, _tree)
    log("drawn thread: " + "; ".join(f"{len(v)} x {kind} ({', '.join(f'{x:.0f}' for x in sorted(v))} cm)" for kind, v in sorted(_told.items()))
        + f"; {len(THREADS)} lines of silver thread; {len(SEAM_STITCHES)} stitches beside {len(WELTS)} seams")
    if not {"hem", "front edge", "sleeve end", "collar"} <= set(_told):
        raise SystemExit("[RenOutfit] the embroidery did not find all of the coat's edges: " + ", ".join(sorted(_told)))

extras_obj = extras.to_object(EXTRA_SLOTS)
boots = boots_g.to_object(["Ren_Boots"])
feet = feet_g.to_object(["Ren_Boots", "Ren_Sole"])

_shirt_cloth = "Ren_Shirt" if OPEN else "Ren_Trousers"     # closed revision: the same black cloth as the trousers
shirt = shirt_g.to_object([_shirt_cloth])
yoke = yoke_g.to_object(["Ren_Yoke" if TINT else _shirt_cloth])
plates = [thicken(g.to_object(["Ren_Silver"]), PLATE_THICK) for g in plates_g]
if OPEN:
    trousers = trousers_g.to_object(["Ren_Trousers"])
    plates.append(thicken(lapels_g.to_object(["Ren_Coat"]), LAPEL_THICK))

coat = coat_g.to_object(COAT_SLOTS)
solid = coat.modifiers.new("Solid", "SOLIDIFY")
solid.thickness = COAT_THICK * CM
solid.offset = -1.0
solid.use_rim = True
solid.use_even_offset = False       # the even offset shoots spikes out of sharp folds
solid.material_offset = 1
solid.material_offset_rim = 0
coat.modifiers.move(len(coat.modifiers) - 1, 0)
bpy.context.view_layer.objects.active = coat
bpy.ops.object.modifier_apply(modifier="Solid")
# The lining stays only where the inside can be seen (tails, collar, cuffs): inside the closed body and the sleeves
# it would only poke through the leather when he moves.
_bm = bmesh.new()
_bm.from_mesh(coat.data)
_lined = _bm.faces.layers.int.get("lined")
_dead = [f for f in _bm.faces if COAT_SLOTS[f.material_index] == "Ren_Lining" and not f[_lined]]
bmesh.ops.delete(_bm, geom=_dead, context="FACES")
_bm.to_mesh(coat.data)
_bm.free()
log(f"coat with its lining: {len(coat.data.vertices)} verts, {len(coat.data.polygons)} faces")

bpy.ops.object.select_all(action="DESELECT")
for part in (coat, shirt, yoke, trousers, boots, feet, gloves, extras_obj, *plates):
    part.select_set(True)
bpy.context.view_layer.objects.active = coat
bpy.ops.object.join()
outfit = coat
outfit.name = "SKM_" + STEM
outfit.data.name = "SKM_" + STEM


def tidy(obj):
    """One slot per material; at most 8 bones per vertex adding up to 1; sharp edges where the surface turns;
    texture coordinates laid on like a box (each face looks along its nearest axis; UV_SPAN cm per texture square)."""
    mesh = obj.data
    first, remap = {}, {}
    for index, mat in enumerate(mesh.materials):
        remap[index] = first.setdefault(mat.name, index)
    used = sorted(set(remap.values()))
    final = {old: used.index(new) for old, new in remap.items()}
    indices = [final[poly.material_index] for poly in mesh.polygons]
    keep = [mesh.materials[i] for i in used]
    mesh.materials.clear()                  # this also sets every face back to slot 0, so the faces come after
    for mat in keep:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index", indices)

    bm = bmesh.new()
    bm.from_mesh(mesh)
    dl = bm.verts.layers.deform.verify()
    most = 0
    for v in bm.verts:
        weights = sorted(v[dl].items(), key=lambda kv: -kv[1])
        most = max(most, len(weights))
        weights = [(g, w) for g, w in weights[:8] if w > 0.002] or [(GROUP["pelvis"], 1.0)]
        whole = sum(w for _, w in weights)
        v[dl].clear()
        for g, w in weights:
            v[dl][g] = w / whole
    for e in bm.edges:
        e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(55.0))
    while len(bm.loops.layers.uv) > 1:
        bm.loops.layers.uv.remove(bm.loops.layers.uv[len(bm.loops.layers.uv) - 1])
    uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    axes = (LEFT, FWD, UP)
    for f in bm.faces:
        f.smooth = True
        facing = max(range(3), key=lambda k: abs(f.normal.dot(axes[k])))
        a, b = [axes[k] for k in range(3) if k != facing]
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co.dot(a) / (UV_SPAN * CM), loop.vert.co.dot(b) / (UV_SPAN * CM))
    bm.to_mesh(mesh)
    bm.free()
    return most


# ---------------------------------------------------------------- the tails' chains and what they must stay off
def leg_rods():
    """His legs as the game's tails see them: a rod down the middle of each thigh and each shin, as thick at each
    end as his dressed leg is there (nine tenths of its points lie inside) plus what he wears over it.
    Each rod: {"bone": the leg bone it moves with, "ends": its two ends, "radii": cm at each end}."""
    rods = []
    for s in "lr":
        points = [v.co for v in dressed_bm.verts if leg_weight(mains(v, DRESSED_DL), s) > 0.5]
        for a, b, reach in ((f"thigh_{s}", f"calf_{s}", (0.10, 1.0)), (f"calf_{s}", f"foot_{s}", (0.0, 1.0))):
            start, axis = bone(a), bone(b) - bone(a)
            span = axis.length
            axis = axis / span
            measured = []
            for low, high in ((0.15, 0.40), (0.65, 0.90)):
                band = [(p - start) - axis * (p - start).dot(axis) for p in points if low <= (p - start).dot(axis) / span <= high]
                if len(band) < 8:
                    raise SystemExit(f"[RenOutfit] too little of his leg along {a} to measure it ({len(band)} points)")
                middle = sum(band, Vector((0.0, 0.0, 0.0))) / len(band)
                widths = sorted((p - middle).length / CM for p in band)
                measured.append(((low + high) / 2.0, middle, widths[int(len(widths) * 0.9)]))
            (u0, m0, r0), (u1, m1, r1) = measured
            ends, radii = [], []
            for u in reach:         # the middle line runs on past the two measured places; the thickness does not
                k = (u - u0) / (u1 - u0)
                ends.append(start + axis * (u * span) + m0.lerp(m1, k))
                radii.append(round(lerp(r0, r1, max(0.0, min(1.0, k))) + TROUSERS_OFF, 2))
            rods.append({"bone": a, "ends": ends, "radii": radii,
                         "names": [f"{TAIL_PREFIX}rod_{a}_{i}" for i in range(2)]})
    return rods


def rod_gap(point, rod):
    """How far a point is outside a rod's surface, in cm (negative: inside)."""
    a, b = rod["ends"]
    u = max(0.0, min(1.0, (point - a).dot(b - a) / (b - a).length_squared))
    return (point - a.lerp(b, u)).length / CM - lerp(rod["radii"][0], rod["radii"][1], u)


def add_tail_bones(rods):
    """Adds to the skeleton: the tails' loose chains (each hangs from the hips, link after link, down the cloth),
    and two bones per leg rod that mark its ends and move with that leg bone."""
    to_skeleton = BONE_TO_MESH.inverted()
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    bones = arm.data.edit_bones
    for tail in TAILS:
        points = tail["points"]
        parent = bones["pelvis"]
        for l, name in enumerate(tail["names"]):
            new = bones.new(name)
            new.head = to_skeleton @ points[l]
            # The free end is a bone as well (the game reads where the last link stops from it): a short stub.
            new.tail = to_skeleton @ (points[l + 1] if l + 1 < len(points) else points[l] + (points[l] - points[l - 1]) * 0.25)
            new.parent = parent
            new.use_connect = False
            parent = new
    for rod in rods:
        for name, end in zip(rod["names"], rod["ends"]):
            new = bones.new(name)
            new.head = to_skeleton @ end
            new.tail = to_skeleton @ (end + UP * (2.0 * CM))
            new.parent = bones[rod["bone"]]
            new.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    added = [name for tail in TAILS for name in tail["names"]] + [name for rod in rods for name in rod["names"]]
    missing = [name for name in added if name not in arm.data.bones]
    if missing:
        raise SystemExit(f"[RenOutfit] the skeleton did not take the bones {missing[:4]} ...")
    log(f"skeleton: {len(arm.data.bones)} bones, {len(added)} of them new (the tails' chains and the ends of the leg rods)")


LEG_RODS = leg_rods()
add_tail_bones(LEG_RODS)
log("legs for the tails: " + "; ".join(f"{r['bone']} {r['radii'][0]:.1f} to {r['radii'][1]:.1f} cm" for r in LEG_RODS))
# As built, the tails hang clear of his legs. The rods are rounder than his legs, so this says how close they come.
_gaps = sorted((min(rod_gap(p, rod) for rod in LEG_RODS), tail["names"][l])
               for tail in TAILS for l, p in enumerate(tail["points"]) if l > 0)
# The game keeps the chains this far off the rods: the coat's own gap, or less where the tails were built closer
# (the game must not push the tails out of the shape they were given).
TAIL_GAP = round(max(0.3, min(COAT_MIN, _gaps[0][0])), 2)
log(f"tails as built: nearest to a leg rod {_gaps[0][0]:+.1f} cm ({_gaps[0][1]}); "
    f"{sum(1 for gap, _ in _gaps if gap < COAT_MIN)} of {len(_gaps)} chain points nearer than {COAT_MIN} cm: "
    + ", ".join(f"{name} {gap:+.1f}" for gap, name in _gaps[:8]) + f"; the game keeps {TAIL_GAP} cm")

most = tidy(outfit)
faces_of = defaultdict(int)
for poly in outfit.data.polygons:
    faces_of[outfit.data.materials[poly.material_index].name] += 1
log(f"outfit: {len(outfit.data.vertices)} verts, {len(outfit.data.polygons)} faces, "
    f"most bones on one vertex before trimming: {most}; faces by material: {dict(faces_of)}")

# ---------------------------------------------------------------- the outfit's own maps
os.makedirs(OUT_DIR, exist_ok=True)
DETAIL = None
if DO_MAPS:
    maps.make_atlas(outfit, {"Ren_Coat"})
    DETAIL = maps.bake(outfit, {"Ren_Coat"}, THREADS, SEAM_STITCHES, CM, OUT_DIR, STEM,
                       hidden=[o for o in (body, built) if o is not None])       # in the game neither is drawn

# ---------------------------------------------------------------- export
# Unreal wrote the skeleton's top bone ("root") as the armature object; it goes back out as the top bone.
bpy.ops.object.select_all(action="DESELECT")
outfit.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.fbx(
    filepath=os.path.join(OUT_DIR, f"SKM_{STEM}.fbx"), use_selection=True, object_types={"ARMATURE", "MESH"},
    apply_scale_options="FBX_SCALE_NONE", add_leaf_bones=False, bake_anim=False, mesh_smooth_type="FACE",
    use_armature_deform_only=False, primary_bone_axis="Y", secondary_bone_axis="X", armature_nodetype="ROOT")
with open(os.path.join(OUT_DIR, STEM + ".json"), "w", encoding="utf-8") as handle:
    json.dump({"revision": REVISION, "uv_per_cm": 1.0 / UV_SPAN, "slots": [m.name for m in outfit.data.materials],
               "armature": arm.name, "bones": len(BONES),
               # The second set of texture coordinates (index 1) and the two maps laid out on it; which map a
               # material reads: the coat's for the slots named, the other for all the rest.
               "detail": None if DETAIL is None else {
                   "uv": 1, "channels": {"r": "shade", "g": "wear", "b": "silver thread", "a": "1 - stitching"},
                   # The thread channel is a cord's profile: this value at a thread's edge, 1 along its crown.
                   "thread_edge": maps.THREAD_EDGE,
                   "coat": os.path.basename(DETAIL["coat"].filepath_raw), "coat_slots": ["Ren_Coat"],
                   "rest": os.path.basename(DETAIL["rest"].filepath_raw),
                   "coat_texel_mm": DETAIL["coat_texel_mm"], "rest_texel_mm": DETAIL["rest_texel_mm"]},
               "tails": {"prefix": TAIL_PREFIX, "chains": len(TAILS), "links": TAIL_LINKS,
                         "length": round(sum((t["points"][-1] - t["points"][0]).length for t in TAILS) / len(TAILS) / CM, 1),
                         "gap": TAIL_GAP,
                         "legs": [{"from": r["names"][0], "to": r["names"][1], "radius_from": r["radii"][0],
                                   "radius_to": r["radii"][1]} for r in LEG_RODS]}}, handle, indent=1)
if DETAIL is not None:      # after the export: the FBX carries no materials of ours, only their names
    maps.show(outfit, DETAIL, {"Ren_Coat"})
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, STEM + ".blend"))
log(f"exported to {OUT_DIR}")


# ---------------------------------------------------------------- preview renders (not saved in the .blend)
def turn_bone(name, axis, degrees):
    """Turns a bone about an axis given in the body's own directions (left, forward, up), for a pose test.
    Every skeleton in the file turns: his head came in with a skeleton of its own, and the part of it that lies
    over his collarbones has to follow the arms as it does in the game, where all parts share one skeleton."""
    direction = (body.matrix_world.to_3x3() @ (LEFT * axis[0] + FWD * axis[1] + UP * axis[2])).normalized()
    for skeleton in [o for o in scene.objects if o.type == "ARMATURE" and name in o.pose.bones]:
        pb = skeleton.pose.bones[name]
        world = skeleton.matrix_world @ pb.matrix
        pivot = world.translation.copy()
        turned = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(degrees), 4, direction) @ Matrix.Translation(-pivot) @ world
        pb.matrix = skeleton.matrix_world.inverted() @ turned
        bpy.context.view_layer.update()


if DO_RENDER:
    studio()
    render("Front", 0.0)
    render("Back", math.pi)
    render("Side", math.pi / 2.0)
    render("Quarter", -0.7)
    render("Collar", -0.5, look_z=148.0, distance=1.7)
    render("Neck", 0.35, look_z=160.0, distance=0.95)
    render("Shoulder", -1.2, look_z=150.0, distance=1.4)
    render("Boots", -0.6, look_z=22.0, distance=1.7)
    if DO_MAPS:         # the drawn embroidery, from close by
        render("Thread_Hem", 0.55, look_z=38.0, distance=1.25)
        render("Thread_Front", 0.3, look_z=88.0, distance=1.25)
        render("Thread_Collar", math.pi - 0.45, look_z=152.0, distance=0.95)
        render("Thread_Sleeve", 0.9, distance=0.8, look=ARM["l"]["hand"] - ARM["l"]["dir"] * (6.0 * CM))
    if OPEN:
        render("Chest", 0.25, look_z=132.0, distance=1.9)
        # As he stands in the game, arms down (he was built with them held out): how the shoulders and sleeves sit.
        turn_bone("upperarm_r", (0.0, 1.0, 0.0), 32.0)
        turn_bone("upperarm_l", (0.0, 1.0, 0.0), -32.0)
        render("Stand_Front", 0.0)
        render("Stand_Quarter", -0.7)
        render("Stand_Back", math.pi)
        render("Stand_Shoulder", -1.2, look_z=146.0, distance=1.4)
        render("Stand_Armpit", math.pi - 0.7, look_z=140.0, distance=1.4)
        render("Stand_Seat", math.pi - 0.75, look_z=100.0, distance=1.9)
        turn_bone("upperarm_r", (0.0, 1.0, 0.0), -32.0)
        turn_bone("upperarm_l", (0.0, 1.0, 0.0), 32.0)
    # The tails, swung outward by hand at every link (the game moves them; nothing is simulated here): this shows
    # how the cloth bends on its chains, and it clears the legs for the stride below.
    def end_of(tail):
        return (arm.matrix_world @ arm.pose.bones[tail["names"][-1]].matrix).translation.copy()

    def swing_tails(degrees):
        for tail in TAILS:
            across = tail["out"].cross(UP).normalized()
            axis = (across.dot(LEFT), across.dot(FWD), across.dot(UP))
            out_world = (body.matrix_world.to_3x3() @ tail["out"]).normalized()
            before = end_of(tail)
            turn_bone(tail["names"][1], axis, degrees)
            way = 1.0 if (end_of(tail) - before).dot(out_world) > 0.0 else -1.0
            if way < 0.0:
                turn_bone(tail["names"][1], axis, -2.0 * degrees)
            for name in tail["names"][2:-1]:
                turn_bone(name, axis, way * degrees)
    swing_tails(7.0)
    render("Tails_Quarter", -0.8)
    render("Tails_Back", math.pi - 0.3)
    # A pose test: a stride and a raised arm, to see how the clothes follow.
    turn_bone("thigh_l", (1.0, 0.0, 0.0), -45.0)
    turn_bone("calf_l", (1.0, 0.0, 0.0), 50.0)
    turn_bone("thigh_r", (1.0, 0.0, 0.0), 20.0)
    turn_bone("calf_r", (1.0, 0.0, 0.0), 70.0)
    turn_bone("upperarm_r", (0.0, 1.0, 0.0), -70.0)
    render("Pose_Quarter", -0.8)
    render("Pose_Back", math.pi - 0.6)
    # A second pose test: both arms up, as when he hangs from a ledge.
    turn_bone("upperarm_r", (0.0, 1.0, 0.0), -50.0)
    turn_bone("upperarm_l", (0.0, 1.0, 0.0), 120.0)
    render("Reach_Front", 0.3, look_z=140.0, distance=3.0)
    render("Reach_Back", math.pi + 0.5, look_z=140.0, distance=3.0)
