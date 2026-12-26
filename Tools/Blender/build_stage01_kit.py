"""Stage 1 "Forecourt of the Eclipse Gate" (kingdom Vareth): tile textures, modular kit, layout, previews.

An original Persian-inspired palace forecourt at eclipse dusk. Nothing is copied from any game: the
architecture uses the general vocabulary of the real building tradition (pointed arches, a tall gate
portal, arcades, tiled domes, a long pool) and the tile patterns are generated here from plain geometry.

Run (headless):
    blender -b --factory-startup --python Tools/Blender/build_stage01_kit.py -- [options]

Options
    --render            also assemble the stage from the layout file and render the preview images (EEVEE)
    --views A,B         which previews to render (FirstView, Overview, Detail); default all
    --samples N         render samples for the previews (default 64)
    --exposure E        exposure of the previews in stops (default 0.45)
    --sun S, --haze H   strength of the eclipse light and density of the haze in the previews
    --no-bloom          previews without the glow pass
    --skip-textures     keep the textures that are already on disk (one that is missing is still made)
    --skip-export       do not write the FBX files (only layout / previews)
    --extra-view V      one more render to check an angle: Name,px,py,pz,tx,ty,tz,lens (Blender metres);
                        may be given several times; --extra-dir FOLDER says where these go

Output, all in Art/Environment/Stage01/
    T_St1_TileField_{BC,N,R}.png   our own star-and-cross tile field (N = DirectX normal map, R = roughness)
    T_St1_TileBand_{BC,N,R}.png    our own border band, 4:1 (covers 4 m x 1 m)
    T_St1_Eclipse.png              the eclipsed sun (RGB = corona light, alpha = cover) for a sky card
    SM_St1_*.fbx                   the kit, one FBX per piece
    stage01_layout.json            the assembled stage as data, in Unreal coordinates
    Preview_*.png                  Blender renders of the stage built from that file

Conventions (the same as Tools/Blender/build_eclipse_fang.py and the gothic kit)
    * modelled in metres; exported with FBX unit scale, so Unreal gets centimetres at scale 1.0;
    * exported with -Z forward / Y up, so Blender (x, y, z) m arrives as Unreal (100 x, -100 y, 100 z) cm:
      a piece whose front faces Blender -Y faces Unreal +Y. The layout file is written in Unreal terms;
    * pivots: wall-like pieces = bottom centre of the FRONT face (front = Blender -Y, width along X,
      thickness toward +Y); free-standing pieces = bottom centre; floor slabs = centre of the top face;
    * UVs: one UV unit = UV_M metres (2 m) everywhere, box-projected in the piece's own axes, so tiling
      materials line up across pieces placed on the 2 m grid. Faces of the slot St1_TileBand are mapped as a
      strip instead: V runs 0..1 across the band, U repeats every 4 x band height (the band texture is 4:1);
    * material slots (fixed names, a piece carries only the ones it uses): see MAT_NAMES.
"""

import hashlib
import json
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg_value(name, default):
    if name in argv and argv.index(name) + 1 < len(argv):
        return argv[argv.index(name) + 1]
    return default


RENDER = "--render" in argv
SKIP_TEXTURES = "--skip-textures" in argv
SKIP_EXPORT = "--skip-export" in argv
VIEWS = arg_value("--views", "FirstView,Overview,Detail").split(",")
SAMPLES = int(arg_value("--samples", "64"))
EXPOSURE = float(arg_value("--exposure", "0.45"))
SUN = float(arg_value("--sun", "1.2"))
HAZE = float(arg_value("--haze", "0.0012"))
BLOOM = "--no-bloom" not in argv

PROJECT_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT_DIR = os.path.join(PROJECT_DIR, "Art", "Environment", "Stage01")
PH_DIR = os.path.join(PROJECT_DIR, "Art", "Environment", "PolyHaven")
os.makedirs(OUT_DIR, exist_ok=True)

UV_M = 2.0            # metres per UV unit
BAND_ASPECT = 4.0     # the border band texture is 4 wide : 1 high
ARCH_N = 10           # segments per half arch

WALL, TRIM, TILE, BAND, FLOOR, PAVING, WOOD, METAL, WATER, FIRE, SAND, ECLIPSE = range(12)
MAT_NAMES = ["St1_Wall", "St1_Trim", "St1_Tile", "St1_TileBand", "St1_Floor", "St1_Paving",
             "St1_Wood", "St1_Metal", "St1_Water", "St1_Fire", "St1_Sand", "St1_Eclipse"]

# Which texture set each slot is meant to get. size_m = the size one repeat of the texture should cover;
# uv_tiling = factor to put on the UVs in the material to get that size (UV_M / size_m).
MATERIAL_GUIDE = {
    "St1_Wall": {"set": "PolyHaven/Textures/sandstone_blocks_08", "size_m": 3.0, "note": "clean sandstone ashlar"},
    "St1_Trim": {"set": "PolyHaven/Textures/plastered_wall", "size_m": 2.0, "note": "plain pale stone/plaster, slightly warm tint"},
    "St1_Tile": {"set": "Stage01/T_St1_TileField", "size_m": 2.0, "note": "own tile field, 4 x 4 stars per texture (0.5 m each)"},
    "St1_TileBand": {"set": "Stage01/T_St1_TileBand", "size_m": 4.0, "note": "own border band; strip-mapped, use the UVs as they are"},
    "St1_Floor": {"set": "PolyHaven/Textures/marble_01", "size_m": 3.0, "note": "polished beige stone slabs (the scan is 1.5 m; shown at double size for large slabs)"},
    "St1_Paving": {"set": "PolyHaven/Textures/stone_tiles_02", "size_m": 4.0, "note": "grey flagstones (the scan is 2 m; shown at double size)"},
    "St1_Wood": {"set": "PolyHaven/Textures/weathered_planks", "size_m": 2.0, "note": "dark aged planks, darkened"},
    "St1_Metal": {"set": "PolyHaven/Textures/rust_coarse_01", "size_m": 2.2, "note": "old bronze: metallic 1, tinted warm"},
    "St1_Water": {"set": None, "size_m": None, "note": "dark still water: base colour near black-teal, roughness 0.03, small ripple normal"},
    "St1_Fire": {"set": None, "size_m": None, "note": "glowing coals: emissive orange (add a Niagara flame at SOCKET_Fire)"},
    "St1_Sand": {"set": "PolyHaven/Textures/sand_01", "size_m": 1.5, "note": "sand drifts"},
    "St1_Eclipse": {"set": "Stage01/T_St1_Eclipse", "size_m": None, "note": "unlit translucent: emissive = RGB x strength, opacity = alpha"},
}
for _slot in MATERIAL_GUIDE.values():
    _slot["uv_tiling"] = 1.0 if not _slot["size_m"] or _slot["set"] == "Stage01/T_St1_TileBand" else round(UV_M / _slot["size_m"], 4)


def log(text):
    print("[Stage01] " + text)


# ====================================================================== 1. tile textures (numpy)
SQ2 = math.sqrt(2.0)
COBALT = np.array((35, 77, 155), np.float32) / 255.0       # 234D9B, the design's royal blue
NAVY = np.array((16, 29, 66), np.float32) / 255.0          # 101D42
TURQUOISE = np.array((36, 150, 152), np.float32) / 255.0
GLAZE_WHITE = np.array((224, 219, 204), np.float32) / 255.0
GOLD = np.array((193, 150, 62), np.float32) / 255.0
GROUT = np.array((148, 136, 116), np.float32) / 255.0
BISCUIT = np.array((176, 146, 112), np.float32) / 255.0    # fired clay under chipped glaze
DUST = np.array((178, 160, 130), np.float32) / 255.0


def tile_noise(shape, seed, beta):
    """Tileable noise 0..1 (random phases, 1/f^beta spectrum)."""
    rng = np.random.default_rng(seed)
    spectrum = np.fft.fft2(rng.standard_normal(shape))
    fy = np.fft.fftfreq(shape[0])[:, None]
    fx = np.fft.fftfreq(shape[1])[None, :]
    k = np.sqrt(fx * fx + fy * fy)
    k[0, 0] = 1.0
    spectrum *= 1.0 / np.power(k, beta / 2.0)
    spectrum[0, 0] = 0.0
    out = np.real(np.fft.ifft2(spectrum)).astype(np.float32)
    lo, hi = np.percentile(out, 1), np.percentile(out, 99)
    return np.clip((out - lo) / (hi - lo), 0.0, 1.0)


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def star_sdf(au, av, a):
    """Signed distance (negative inside) of an 8-point star = two squares of half-side a, one turned 45 deg."""
    return np.minimum(np.maximum(au, av) - a, (au + av) / SQ2 - a)


def normal_dx(height, strength):
    """Tangent-space normal map from a height field (row 0 = top of the image), DirectX convention (green down)."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5
    dy_down = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5
    nx = -dx * strength
    ny_up = dy_down * strength
    inv = 1.0 / np.sqrt(nx * nx + ny_up * ny_up + 1.0)
    return np.stack([nx * inv * 0.5 + 0.5, -ny_up * inv * 0.5 + 0.5, inv * 0.5 + 0.5], axis=2)


def save_png(name, arr):
    """arr: H x W (grey), H x W x 3 or H x W x 4, values 0..1 as they should be stored, row 0 = top."""
    arr = np.clip(arr, 0.0, 1.0).astype(np.float32)
    if arr.ndim == 2:
        arr = np.repeat(arr[:, :, None], 3, axis=2)
    h, w = arr.shape[:2]
    alpha = arr.shape[2] == 4
    if not alpha:
        arr = np.concatenate([arr, np.ones((h, w, 1), np.float32)], axis=2)
    image = bpy.data.images.new(name, w, h, alpha=alpha)
    image.pixels.foreach_set(arr[::-1].ravel())
    image.filepath_raw = os.path.join(OUT_DIR, name + ".png")
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)


def weather(col, height, rough, tile_mask, edge, seed):
    """Shared ageing: mottled glaze, chipped edges, dust. edge = distance from the tile edge in tile units."""
    shape = height.shape
    n_low = tile_noise(shape, seed + 1, 2.6)
    n_mid = tile_noise(shape, seed + 2, 1.7)
    n_chip = tile_noise(shape, seed + 3, 1.2)
    col *= (0.90 + 0.18 * n_low)[:, :, None]
    chips = tile_mask & (((edge < 0.035) & (n_mid > 0.60 + edge * 9.0)) | ((n_chip > 0.90) & (n_mid > 0.55)))
    col[chips] = BISCUIT * (0.8 + 0.3 * n_low[chips])[:, None]
    height[chips] *= 0.45
    rough[chips] = 0.86
    dust = (0.05 + 0.16 * n_low * n_low)[:, :, None]
    col[:] = col * (1.0 - dust) + DUST * dust
    rough += 0.14 * n_low + 0.06 * (n_mid - 0.5)
    height += 0.05 * (n_low - 0.5) * tile_mask
    return n_mid


def make_tile_field(n=2048, cells=4):
    """Star-and-cross field: 8-point stars on a square grid, the gaps between them are 4-armed crosses."""
    p = n // cells
    j, i = np.mgrid[0:n, 0:n].astype(np.float32)
    x, y = (i + 0.5) / p, (j + 0.5) / p
    cx, cy = np.floor(x + 0.5), np.floor(y + 0.5)
    au, av = np.abs(x - cx), np.abs(y - cy)
    ds = star_sdf(au, av, 0.5 / SQ2)                 # the tips of neighbouring stars touch
    g = 0.030                                        # joint width, in tile cells (15 mm)
    star, cross = ds <= -g / 2, ds >= g / 2
    tile_mask = star | cross
    rng = np.random.default_rng(7)
    vary_star = rng.uniform(0.86, 1.08, (cells, cells)).astype(np.float32)
    vary_cross = rng.uniform(0.86, 1.08, (cells, cells)).astype(np.float32)
    v_star = vary_star[cy.astype(int) % cells, cx.astype(int) % cells]
    v_cross = vary_cross[np.floor(y).astype(int) % cells, np.floor(x).astype(int) % cells]

    col = np.empty((n, n, 3), np.float32)
    col[:] = GROUT
    rough = np.full((n, n), 0.9, np.float32)
    height = sstep(g / 2 - 0.004, g / 2 + 0.014, np.abs(ds))

    # stars: cobalt, a white line inside the edge, a gold little star in the middle with a white ring
    col[star] = COBALT * v_star[star][:, None]
    rough[star] = 0.17
    small = star_sdf(au, av, 0.115)
    line = star & (ds > -0.066) & (ds < -0.042)
    ring = star & (small > 0.020) & (small < 0.040)
    heart = star & (small <= 0.0)
    col[line | ring] = GLAZE_WHITE
    col[heart] = GOLD * v_star[heart][:, None]
    rough[heart] = 0.30
    height[line | ring] += 0.05
    height[star & (np.abs(small) < 0.006)] -= 0.35           # the inlay joint around the gold star

    # crosses: turquoise with a navy line and a white diamond at the centre
    col[cross] = TURQUOISE * v_cross[cross][:, None]
    rough[cross] = 0.19
    dd = np.abs(x - np.floor(x) - 0.5) + np.abs(y - np.floor(y) - 0.5)
    col[cross & (dd > 0.100) & (dd < 0.122)] = NAVY
    col[cross & (dd < 0.078)] = GLAZE_WHITE
    height[cross & (np.abs(dd - 0.089) < 0.006)] -= 0.25

    n_mid = weather(col, height, rough, tile_mask, np.abs(ds) - g / 2, 100)
    grout = ~tile_mask
    col[grout] *= (0.70 + 0.45 * n_mid[grout])[:, None]
    save_png("T_St1_TileField_BC", col)
    save_png("T_St1_TileField_N", normal_dx(height, 2.6))
    save_png("T_St1_TileField_R", np.clip(rough, 0.05, 1.0))


def make_tile_band(w=2048, h=512):
    """Border band, 4 m x 1 m: stars and diamonds on white glaze between navy and gold edge stripes."""
    ppm = float(h)                                       # pixels per metre
    j, i = np.mgrid[0:h, 0:w].astype(np.float32)
    xm, ym = (i + 0.5) / ppm, 1.0 - (j + 0.5) / ppm
    yb = np.minimum(ym, 1.0 - ym)                        # distance to the nearer long edge
    gm = 0.012                                           # joint width in metres

    col = np.empty((h, w, 3), np.float32)
    col[:] = GROUT
    rough = np.full((h, w), 0.9, np.float32)
    edge = np.full((h, w), 1.0, np.float32)              # distance to the nearest joint, metres

    def joint_x(period, offset=0.0):
        f = (xm - offset) / period
        return np.abs(f - np.round(f)) * period

    # edge stripes: navy tiles 25 cm long, then a thin gold strip of 12.5 cm tiles
    navy_d = np.minimum(np.minimum(yb - 0.004, 0.088 - yb), joint_x(0.25) - gm / 2)
    gold_d = np.minimum(np.minimum(yb - 0.100, 0.142 - yb), joint_x(0.125, 0.0625) - gm / 2)
    field_d = yb - 0.154
    navy, gold = navy_d > 0, gold_d > 0
    col[navy] = NAVY * 1.25
    col[gold] = GOLD
    rough[navy], rough[gold] = 0.18, 0.28
    edge = np.where(navy, navy_d, edge)
    edge = np.where(gold, gold_d, edge)

    # centre field
    u = xm - (np.floor(xm / 0.5) * 0.5 + 0.25)
    v = ym - 0.5
    au, av = np.abs(u), np.abs(v)
    ds = star_sdf(au, av, 0.25 / SQ2)
    star = (ds <= -gm / 2) & (field_d > 0)
    ud = np.abs(xm - np.round(xm / 0.5) * 0.5)
    dia_d = 0.12 - (ud + np.abs(av - 0.20))              # diamonds above and below where two stars touch
    diamond = (dia_d * (1 / SQ2) > gm / 2) & (field_d > 0)
    ground_d = np.minimum(np.minimum(ds, -dia_d / SQ2) - gm / 2, np.minimum(field_d, joint_x(0.5) - gm / 2))
    ground = (ground_d > 0) & ~star & ~diamond
    col[ground] = GLAZE_WHITE
    col[star] = COBALT
    col[diamond] = TURQUOISE
    rough[ground], rough[star], rough[diamond] = 0.20, 0.17, 0.19
    small = star_sdf(au, av, 0.058)
    col[star & (ds > -0.034) & (ds < -0.022)] = GLAZE_WHITE
    col[star & (small > 0.010) & (small < 0.020)] = GLAZE_WHITE
    col[star & (small <= 0.0)] = GOLD
    col[diamond & (ud + np.abs(av - 0.20) < 0.035)] = GOLD
    edge = np.where(star, -ds - gm / 2, edge)
    edge = np.where(diamond, dia_d / SQ2 - gm / 2, edge)
    edge = np.where(ground, ground_d, edge)

    tile_mask = navy | gold | star | diamond | ground
    height = sstep(-0.002, 0.007, edge) * tile_mask
    rng = np.random.default_rng(11)
    # one brightness per real tile (the ids wrap with the texture, so it still tiles)
    upper = (ym > 0.5).astype(int)
    tile_id = np.floor(xm / 0.5).astype(int) % 8 + 16 * upper                                  # white ground pieces
    tile_id = np.where(star, 40 + np.floor(xm / 0.5).astype(int) % 8, tile_id)
    tile_id = np.where(diamond, 60 + np.round(xm / 0.5).astype(int) % 8 + 16 * upper, tile_id)
    tile_id = np.where(navy, 100 + np.floor(xm / 0.25).astype(int) % 16 + 16 * upper, tile_id)
    tile_id = np.where(gold, 140 + np.floor((xm - 0.0625) / 0.125).astype(int) % 32 + 32 * upper, tile_id)
    per_tile = rng.uniform(0.89, 1.07, 256).astype(np.float32)
    col *= per_tile[tile_id][:, :, None]
    n_mid = weather(col, height, rough, tile_mask, edge * 2.0, 200)
    grout = ~tile_mask
    col[grout] *= (0.70 + 0.45 * n_mid[grout])[:, None]
    save_png("T_St1_TileBand_BC", col)
    save_png("T_St1_TileBand_N", normal_dx(height, 2.6))
    save_png("T_St1_TileBand_R", np.clip(rough, 0.05, 1.0))


def make_eclipse(n=1024):
    """The eclipsed sun for a sky card: black disc, thin bright inner ring, soft streaming corona.
    The disc radius is 1/8 of the image, so the card is four disc diameters wide."""
    j, i = np.mgrid[0:n, 0:n].astype(np.float32)
    x, y = (i + 0.5) / n - 0.5, (j + 0.5) / n - 0.5
    r = np.sqrt(x * x + y * y)
    theta = np.arctan2(y, x)
    r0 = 0.125
    rng = np.random.default_rng(3)
    streams = np.zeros_like(r)
    for k in range(1, 28):
        streams += rng.uniform(0.3, 1.0) / k ** 0.8 * np.cos(k * theta + rng.uniform(0, 6.283))
    streams = (streams - streams.min()) / (streams.max() - streams.min())
    out = np.clip((r - r0) / r0, 0.0, None)
    corona = np.exp(-out * (2.2 - 1.3 * streams)) * (0.35 + 0.65 * streams) * 0.75
    ring = 1.0 / (1.0 + ((r - r0 * 1.02) / 0.0035) ** 2)
    light = np.clip(corona + 1.4 * ring, 0.0, 1.0) * (r > r0) * sstep(0.5, 0.36, r)
    disc = sstep(r0 * 1.01, r0 * 0.99, r)
    tint = np.array((0.73, 0.875, 1.0), np.float32)                    # B9DFFF, the design's energy colour
    rgb = light[:, :, None] * (tint * (1.0 - ring[:, :, None] * 0.6) + ring[:, :, None] * 0.6)
    save_png("T_St1_Eclipse", np.concatenate([rgb, np.maximum(disc, light)[:, :, None]], axis=2))


def make_flame_noise(n=512):
    """Three tileable cloud patterns in one image (red: soft shapes, green: finer, blue: large and slow).
    The fire material in Unreal lets two of them drift up the flame at different speeds and eats the flame away
    where they are dark."""
    save_png("T_St1_FlameNoise", np.stack([tile_noise((n, n), 71, 2.7), tile_noise((n, n), 72, 2.1),
                                           tile_noise((n, n), 73, 3.3)], axis=2))


# ====================================================================== 2. mesh building
def newell(pts):
    n = Vector((0.0, 0.0, 0.0))
    for k, a in enumerate(pts):
        b = pts[(k + 1) % len(pts)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n


def box_uv(pts, n):
    axis = max(range(3), key=lambda k: abs(n[k]))
    if axis == 0:
        return [(p.y / UV_M, p.z / UV_M) for p in pts]
    if axis == 1:
        return [(p.x / UV_M, p.z / UV_M) for p in pts]
    return [(p.x / UV_M, p.y / UV_M) for p in pts]


def bezier(p0, p1, p2, p3, n):
    out = []
    for k in range(n + 1):
        t = k / n
        m = 1.0 - t
        out.append(tuple(m ** 3 * a + 3 * m * m * t * b + 3 * m * t * t * c + t ** 3 * d
                         for a, b, c, d in zip(p0, p1, p2, p3)))
    return out


def arch_half(hw, rise, n=ARCH_N):
    """Right half of a pointed (four-centred style) arch: from the springing (hw, 0) up to the apex (0, rise)."""
    return bezier((hw, 0.0), (hw, 0.62 * rise), (0.42 * hw, 0.86 * rise), (0.0, rise), n)


def arch_full(hw, rise, n=ARCH_N):
    half = arch_half(hw, rise, n)
    return [(-x, z) for x, z in half] + [(x, z) for x, z in reversed(half[:-1])]


class Plane:
    """A vertical plane of a piece. P(s, z, d): s along the wall, z up, d = depth into the wall."""

    def __init__(self, origin, s_axis, depth_axis):
        self.o, self.s, self.d = Vector(origin), Vector(s_axis), Vector(depth_axis)
        self.out = -self.d

    def __call__(self, s, z, d=0.0):
        return self.o + self.s * s + Vector((0.0, 0.0, z)) + self.d * d

    def back(self, depth):
        return Plane(self.o + self.d * depth, self.s, self.d)


class Piece:
    def __init__(self, name, collision="complex_as_simple"):
        self.name = name
        self.verts = []
        self.faces = []            # (vertex indices, material, smooth, uvs or None)
        self.sockets = {}
        self.ucx = []              # convex hulls [(verts, faces)] exported as UCX_ collision
        self.collision = collision

    # ---- single faces
    def face(self, pts, mat, out, uvs=None):
        pts = [Vector(p) for p in pts]
        if newell(pts).dot(Vector(out)) < 0.0:
            pts.reverse()
            if uvs:
                uvs = list(reversed(uvs))
        base = len(self.verts)
        self.verts.extend(pts)
        self.faces.append((list(range(base, base + len(pts))), mat, False, uvs))

    def rect(self, pl, s0, s1, z0, z1, mat, d=0.0):
        if abs(s1 - s0) < 1e-6 or abs(z1 - z0) < 1e-6:
            return
        uvs = None
        if mat == BAND:            # horizontal strip
            k = BAND_ASPECT * abs(z1 - z0)
            uvs = [(s0 / k, 0.0), (s1 / k, 0.0), (s1 / k, 1.0), (s0 / k, 1.0)]
        self.face([pl(s0, z0, d), pl(s1, z0, d), pl(s1, z1, d), pl(s0, z1, d)], mat, pl.out, uvs)

    def vband(self, pl, s0, s1, z0, z1, d=0.0):
        """A vertical strip of the border band (the pattern runs upward)."""
        k = BAND_ASPECT * abs(s1 - s0)
        uvs = [(z0 / k, 0.0), (z0 / k, 1.0), (z1 / k, 1.0), (z1 / k, 0.0)]
        self.face([pl(s0, z0, d), pl(s1, z0, d), pl(s1, z1, d), pl(s0, z1, d)], BAND, pl.out, uvs)

    def layers(self, pl, s0, s1, stack, d=0.0):
        for z0, z1, mat in stack:
            self.rect(pl, s0, s1, z0, z1, mat, d)

    def box(self, lo, hi, mat, mats=None, skip=""):
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        sides = {
            "-x": ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0)),
            "+x": ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)),
            "-y": ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
            "+y": ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)),
            "-z": ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1)),
            "+z": ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)),
        }
        for key, (pts, out) in sides.items():
            if key not in skip.split():
                self.face(pts, (mats or {}).get(key, mat), out)

    def hull(self, corners, mat, jitter=0.0, rng=None):
        """A box given by its 8 corners (bottom 4 then top 4, both in the same turning order), optionally jittered."""
        c = [Vector(p) for p in corners]
        if jitter and rng:
            c = [p + Vector((rng.uniform(-jitter, jitter), rng.uniform(-jitter, jitter),
                             rng.uniform(-jitter, jitter) if k >= 4 else 0.0)) for k, p in enumerate(c)]
        centre = sum(c, Vector()) / 8.0
        for ids in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            pts = [c[k] for k in ids]
            # two triangles per side: a jittered side is not flat
            for tri in ((pts[0], pts[1], pts[2]), (pts[0], pts[2], pts[3])):
                self.face(tri, mat, sum(pts, Vector()) / 4.0 - centre)

    # ---- arches
    def arch_top(self, pl, cx, hw, zs, rise, z_top, mat, d=0.0, n=ARCH_N):
        """The wall above an arch, up to z_top."""
        curve = arch_full(hw, rise, n)
        for (xa, za), (xb, zb) in zip(curve, curve[1:]):
            self.face([pl(cx + xa, zs + za, d), pl(cx + xb, zs + zb, d), pl(cx + xb, z_top, d), pl(cx + xa, z_top, d)],
                      mat, pl.out)

    def arch_fill(self, pl, cx, hw, zs, rise, mat, d=0.0, n=ARCH_N):
        """The area under an arch, above its springing line."""
        curve = arch_full(hw, rise, n)
        for (xa, za), (xb, zb) in zip(curve, curve[1:]):
            pts = [pl(cx + xa, zs, d), pl(cx + xb, zs, d)]
            if zb > 1e-6:
                pts.append(pl(cx + xb, zs + zb, d))
            if za > 1e-6:
                pts.append(pl(cx + xa, zs + za, d))
            if len(pts) >= 3:
                self.face(pts, mat, pl.out)

    def arch_ring(self, pl, cx, hw, rise, hw2, rise2, zs, mat, d=0.0, n=ARCH_N):
        """The band between an arch and a larger arch around it (the stone surround)."""
        inner, outer = arch_full(hw, rise, n), arch_full(hw2, rise2, n)
        for k in range(len(inner) - 1):
            self.face([pl(cx + inner[k][0], zs + inner[k][1], d), pl(cx + inner[k + 1][0], zs + inner[k + 1][1], d),
                       pl(cx + outer[k + 1][0], zs + outer[k + 1][1], d), pl(cx + outer[k][0], zs + outer[k][1], d)],
                      mat, pl.out)

    def soffit(self, pl, cx, hw, zs, rise, d0, d1, mat, n=ARCH_N):
        """The curved underside of an arch between two depths (smooth, each half separately so the apex stays sharp)."""
        curve = arch_full(hw, rise, n)
        arc = [0.0]
        for (xa, za), (xb, zb) in zip(curve, curve[1:]):
            arc.append(arc[-1] + math.hypot(xb - xa, zb - za))
        for lo, hi in ((0, n), (n, 2 * n)):
            part = range(lo, hi + 1)
            rows = [[pl(cx + curve[k][0], zs + curve[k][1], dd) for k in part] for dd in (d0, d1)]
            uvs = [[(arc[k] / UV_M, dd / UV_M) for k in part] for dd in (d0, d1)]
            self.surf(rows, mat, toward=pl(cx, zs, (d0 + d1) / 2.0), uvs=uvs)

    def opening(self, pl, x0, x1, z0, z1, cx, hw, sill, zs, rise, depth, wall, back=TILE, surround=0.15,
                frame=None, through=False, reveal=TRIM, n=ARCH_N):
        """The rectangle x0..x1, z0..z1 of a wall face with a pointed-arch niche in it (or a hole right through).
        frame = (half width, top, material): a rectangular panel around the arch, e.g. tiled spandrels."""
        hw2, rise2 = hw + surround, rise + surround * 1.15
        fw, ft, fm = frame if frame else (hw2, z1, wall)
        self.rect(pl, x0, cx - fw, z0, z1, wall)
        self.rect(pl, cx + fw, x1, z0, z1, wall)
        self.rect(pl, cx - fw, cx + fw, ft, z1, wall)
        self.rect(pl, cx - fw, cx + fw, z0, sill, wall)
        self.rect(pl, cx - fw, cx - hw2, sill, ft, fm)
        self.rect(pl, cx + hw2, cx + fw, sill, ft, fm)
        self.arch_top(pl, cx, hw2, zs, rise2, ft, fm, n=n)
        if surround:
            self.rect(pl, cx - hw2, cx - hw, sill, zs, TRIM)
            self.rect(pl, cx + hw, cx + hw2, sill, zs, TRIM)
            self.arch_ring(pl, cx, hw, rise, hw2, rise2, zs, TRIM, n=n)
        for side in (-1, 1):
            x = cx + side * hw
            self.face([pl(x, sill, 0), pl(x, sill, depth), pl(x, zs, depth), pl(x, zs, 0)], reveal, pl.s * -side)
        if sill > 1e-6:
            self.face([pl(cx - hw, sill, 0), pl(cx + hw, sill, 0), pl(cx + hw, sill, depth), pl(cx - hw, sill, depth)],
                      reveal, (0, 0, 1))
        self.soffit(pl, cx, hw, zs, rise, 0.0, depth, reveal, n=n)
        if not through:
            self.rect(pl, cx - hw, cx + hw, sill, zs, back, d=depth)
            self.arch_fill(pl, cx, hw, zs, rise, back, d=depth, n=n)

    # ---- smooth surfaces
    def surf(self, rows, mat, toward=None, away=None, uvs=None, smooth=True):
        """A grid of points skinned with quads that share vertices (so it shades smoothly)."""
        rows = [[Vector(p) for p in row] for row in rows]
        nr, nc = len(rows), len(rows[0])
        base = len(self.verts)
        for row in rows:
            self.verts.extend(row)
        flip = False
        found = False
        for r in range(nr - 1):
            for c in range(nc - 1):
                quad = [rows[r][c], rows[r][c + 1], rows[r + 1][c + 1], rows[r + 1][c]]
                normal = newell(quad)
                if normal.length > 1e-9:
                    centre = sum(quad, Vector()) / 4.0
                    ref = (Vector(toward) - centre) if toward is not None else (centre - Vector(away))
                    flip = normal.dot(ref) < 0.0
                    found = True
                    break
            if found:
                break
        for r in range(nr - 1):
            for c in range(nc - 1):
                keep = []
                for cell in ((r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c)):
                    if not any((rows[cell[0]][cell[1]] - rows[o[0]][o[1]]).length < 1e-7 for o in keep):
                        keep.append(cell)
                if len(keep) < 3:
                    continue
                if flip:
                    keep.reverse()
                ids = [base + rr * nc + cc for rr, cc in keep]
                self.faces.append((ids, mat, smooth, [uvs[rr][cc] for rr, cc in keep] if uvs else None))

    def lathe(self, profile, mat, segs=24, cx=0.0, cy=0.0, crease=False, smooth=True):
        """Turns a profile [(radius, z), ...] around the vertical axis at (cx, cy).
        The surface faces the right-hand side of the walking direction along the profile, so trace the
        outline of a solid counter-clockwise (outward at the bottom, up the outside, inward at the top).
        crease=True keeps a hard edge at every profile point."""
        if crease:
            for a, b in zip(profile, profile[1:]):
                self.lathe([a, b], mat, segs, cx, cy, False, smooth)
            return
        cum = [0.0]
        for (ra, za), (rb, zb) in zip(profile, profile[1:]):
            cum.append(cum[-1] + math.hypot(rb - ra, zb - za))
        r_max = max(r for r, _ in profile)
        if mat == BAND:
            turns = max(1, round(2 * math.pi * r_max / (BAND_ASPECT * cum[-1])))
            vs = [c / cum[-1] for c in cum]
        else:
            turns = max(1, round(2 * math.pi * r_max / UV_M))
            vs = [(profile[0][1] + c) / UV_M for c in cum]
        base = len(self.verts)
        for r, z in profile:
            for k in range(segs):
                a = 2 * math.pi * k / segs
                self.verts.append(Vector((cx + r * math.cos(a), cy + r * math.sin(a), z)))
        for jdx in range(len(profile) - 1):
            for k in range(segs):
                k2 = (k + 1) % segs
                ids, uv = [], []
                for ring, seg, useg in ((jdx, k, k), (jdx, k2, k + 1), (jdx + 1, k2, k + 1), (jdx + 1, k, k)):
                    if profile[ring][0] < 1e-6:
                        seg = 0
                    index = base + ring * segs + seg
                    if index not in ids:
                        ids.append(index)
                        uv.append((useg / segs * turns, vs[ring]))
                if len(ids) >= 3:
                    self.faces.append((ids, mat, smooth, uv))

    def socket(self, name, location):
        self.sockets[name] = Vector(location)


FRONT = Plane((0, 0, 0), (1, 0, 0), (0, 1, 0))
FOUR_SIDES = lambda h: (((0, -h, 0), (1, 0, 0), (0, 1, 0)), ((0, h, 0), (1, 0, 0), (0, -1, 0)),      # noqa: E731
                        ((-h, 0, 0), (0, 1, 0), (1, 0, 0)), ((h, 0, 0), (0, 1, 0), (-1, 0, 0)))


# ====================================================================== 3. the kit pieces
BAY, WALL_T, WALL_H = 4.0, 1.0, 8.0
HB = BAY / 2.0
WALL_STACK = [(0.0, 0.4, TRIM), (0.4, 6.4, WALL), (6.4, 7.4, BAND), (7.4, 7.6, TRIM)]


def wall_shell(pc):
    """Ends and cornice shared by all 4 m x 8 m wall bays; returns the plane of the back face."""
    pc.rect(Plane((-HB, 0, 0), (0, 1, 0), (1, 0, 0)), 0, WALL_T, 0, 7.6, WALL)
    pc.rect(Plane((HB, 0, 0), (0, 1, 0), (-1, 0, 0)), 0, WALL_T, 0, 7.6, WALL)
    pc.box((-HB, -0.15, 7.6), (HB, WALL_T + 0.05, WALL_H), TRIM)
    return Plane((0, WALL_T, 0), (1, 0, 0), (0, -1, 0))


def wall_plain():
    pc = Piece("SM_St1_Wall_400x800")
    back = wall_shell(pc)
    pc.layers(FRONT, -HB, HB, WALL_STACK)
    pc.rect(back, -HB, HB, 0, 7.6, WALL)
    return pc


def wall_niche():
    """Blind pointed niche with a tiled back and tiled spandrels in a rectangular frame."""
    pc = Piece("SM_St1_Wall_Niche_400x800")
    back = wall_shell(pc)
    pc.rect(FRONT, -HB, HB, 0, 0.4, TRIM)
    pc.opening(FRONT, -HB, HB, 0.4, 6.4, cx=0, hw=1.25, sill=0.4, zs=3.2, rise=1.6, depth=0.4, wall=WALL,
               back=TILE, surround=0.2, frame=(1.75, 5.5, TILE))
    pc.layers(FRONT, -HB, HB, WALL_STACK[2:])
    pc.rect(back, -HB, HB, 0, 7.6, WALL)
    return pc


def wall_window():
    """Flat up to 4.2 m (safe for wall running), a pointed window right through the wall above."""
    pc = Piece("SM_St1_Wall_Window_400x800")
    back = wall_shell(pc)
    pc.layers(FRONT, -HB, HB, [(0.0, 0.4, TRIM), (0.4, 4.2, WALL)])
    pc.opening(FRONT, -HB, HB, 4.2, 6.4, cx=0, hw=0.8, sill=4.4, zs=5.3, rise=0.9, depth=WALL_T, wall=WALL,
               surround=0.15, through=True)
    pc.layers(FRONT, -HB, HB, WALL_STACK[2:])
    pc.rect(back, -HB, -0.8, 0, 7.6, WALL)
    pc.rect(back, 0.8, HB, 0, 7.6, WALL)
    pc.rect(back, -0.8, 0.8, 0, 4.4, WALL)
    pc.arch_top(back, 0, 0.8, 5.3, 0.9, 7.6, WALL)
    return pc


def wall_broken():
    """A ruined bay: the top has fallen away in steps (lowest point 4.9 m, still too high to climb out)."""
    pc = Piece("SM_St1_Wall_Broken_400x800")
    heights = [7.4, 6.6, 6.9, 5.8, 6.1, 5.2, 5.5, 4.9]
    rear = [0.3, -0.35, 0.0, 0.4, -0.3, 0.35, -0.25, 0.3]
    for k, (h, dh) in enumerate(zip(heights, rear)):
        x0, x1 = -HB + k * 0.5, -HB + (k + 1) * 0.5
        pc.layers(FRONT, x0, x1, [(0.0, 0.4, TRIM), (0.4, h, WALL)])
        pc.box((x0, 0.0, 0.0), (x1, 0.55, h), WALL, skip="-y -z")
        pc.box((x0, 0.55, 0.0), (x1, WALL_T, h + dh), WALL, skip="-z")
    return pc


def column_parts(pc, cx, cy):
    """Round column, 3.4 m to the top of its square abacus."""
    pc.box((cx - 0.4, cy - 0.4, 0.0), (cx + 0.4, cy + 0.4, 0.25), TRIM, skip="-z")
    pc.lathe([(0.36, 0.25), (0.41, 0.31), (0.41, 0.37), (0.33, 0.44)], TRIM, 20, cx, cy)
    pc.lathe([(0.30, 0.44), (0.295, 0.70)], TRIM, 20, cx, cy)
    pc.lathe([(0.295, 0.70), (0.29, 1.20)], BAND, 20, cx, cy)
    pc.lathe([(0.29, 1.20), (0.265, 2.76)], TRIM, 20, cx, cy)
    pc.lathe([(0.265, 2.76), (0.30, 2.81), (0.30, 2.87), (0.265, 2.92)], TRIM, 20, cx, cy)
    pc.lathe([(0.265, 2.92), (0.29, 3.02), (0.40, 3.15)], TRIM, 20, cx, cy)
    pc.box((cx - 0.4, cy - 0.4, 3.15), (cx + 0.4, cy + 0.4, 3.4), TRIM)


def arcade():
    """One arcade bay: a pointed arch with tiled spandrels; its column stands under the LEFT end (x = -2)."""
    pc = Piece("SM_St1_Arcade_400x640")
    t = 0.8
    back = Plane((0, t, 0), (1, 0, 0), (0, -1, 0))
    column_parts(pc, -HB, t / 2)
    hw, zs, rise = 1.6, 3.4, 1.9
    pc.rect(FRONT, -HB, -1.8, zs, 5.7, TILE)
    pc.rect(FRONT, 1.8, HB, zs, 5.7, TILE)
    pc.arch_top(FRONT, 0, 1.8, zs, 2.1, 5.7, TILE)
    pc.arch_ring(FRONT, 0, hw, rise, 1.8, 2.1, zs, TRIM)
    pc.rect(FRONT, -HB, HB, 5.7, 6.2, BAND)
    pc.soffit(FRONT, 0, hw, zs, rise, 0.0, t, TRIM)
    for x0, x1 in ((-HB, -hw), (hw, HB)):
        pc.face([(x0, 0, zs), (x1, 0, zs), (x1, t, zs), (x0, t, zs)], TRIM, (0, 0, -1))
        pc.rect(back, x0, x1, zs, 6.2, TRIM)
    pc.arch_top(back, 0, hw, zs, rise, 6.2, TRIM)
    pc.rect(Plane((-HB, 0, 0), (0, 1, 0), (1, 0, 0)), 0, t, zs, 6.2, TRIM)
    pc.rect(Plane((HB, 0, 0), (0, 1, 0), (-1, 0, 0)), 0, t, zs, 6.2, TRIM)
    pc.box((-HB, -0.12, 6.2), (HB, t + 0.12, 6.4), TRIM)
    return pc


def column():
    pc = Piece("SM_St1_Column_340")
    column_parts(pc, 0.0, 0.0)
    return pc


def column_broken():
    pc = Piece("SM_St1_Column_Broken")
    rng = random.Random(5)
    pc.box((-0.4, -0.4, 0.0), (0.4, 0.4, 0.25), TRIM, skip="-z")
    pc.lathe([(0.36, 0.25), (0.41, 0.31), (0.41, 0.37), (0.33, 0.44)], TRIM, 20)
    pc.lathe([(0.30, 0.44), (0.295, 0.70)], TRIM, 20)
    pc.lathe([(0.295, 0.70), (0.29, 1.20)], BAND, 20)
    segs = 20
    tops = [1.55 + 0.30 * math.sin(k * 0.9) + rng.uniform(-0.12, 0.12) for k in range(segs)]
    angle = [2 * math.pi * k / segs for k in range(segs + 1)]
    ring0 = [(0.29 * math.cos(a), 0.29 * math.sin(a), 1.20) for a in angle]
    ring1 = [(0.285 * math.cos(a), 0.285 * math.sin(a), tops[k % segs]) for k, a in enumerate(angle)]
    uvs = [[(k / segs, z / UV_M) for k in range(segs + 1)] for z in (1.2, 1.6)]
    pc.surf([ring0, ring1], TRIM, away=(0, 0, 1.4), uvs=uvs)
    for k in range(segs):
        pc.face([ring1[k], ring1[k + 1], (0.0, 0.0, 1.42)], TRIM, (0, 0, 1))
    return pc


def column_fallen():
    """A fallen length of column shaft lying along X, 2.6 m long."""
    pc = Piece("SM_St1_Column_Fallen")
    rng = random.Random(9)
    segs, r = 20, 0.28
    rows = []
    for x in (-1.3, 1.3):
        row = [(x + rng.uniform(-0.12, 0.12), r * math.cos(2 * math.pi * k / segs), r + r * math.sin(2 * math.pi * k / segs))
               for k in range(segs)]
        rows.append(row + [row[0]])
    uvs = [[(k / segs, x / UV_M) for k in range(segs + 1)] for x in (-1.3, 1.3)]
    pc.surf(rows, TRIM, away=(0, 0, r), uvs=uvs)
    for row, x_out in ((rows[0], -1), (rows[1], 1)):
        centre = (row[0][0] - 0.08 * x_out, 0.0, r)
        for k in range(segs):
            pc.face([row[k], row[k + 1], centre], TRIM, (x_out, 0, 0))
    return pc


def gate_portal():
    """The great gate: a tall block with a deep pointed recess (iwan), framed by tile bands, niches on the piers."""
    pc = Piece("SM_St1_GatePortal")
    w, depth, top = 9.0, 6.0, 16.2
    hw, zs, rise, yi = 4.5, 7.5, 4.5, 4.0
    hw2, rise2 = 5.2, 5.3
    f = FRONT
    for side in (-1, 1):
        lo, hi = sorted((side * hw, side * hw2))
        pc.rect(f, lo, hi, 0, zs, TRIM)
        lo, hi = sorted((side * 5.2, side * 6.2))
        pc.rect(f, lo, hi, 0, 0.6, TRIM)
        pc.vband(f, lo, hi, 0.6, 13.2)
        x0, x1 = (6.2, w) if side > 0 else (-w, -6.2)
        pc.rect(f, x0, x1, 0, 0.6, TRIM)
        pc.opening(f, x0, x1, 0.6, 6.6, cx=side * 7.6, hw=0.8, sill=1.6, zs=4.2, rise=1.1, depth=0.35, wall=WALL)
        pc.opening(f, x0, x1, 6.6, 14.2, cx=side * 7.6, hw=0.8, sill=7.6, zs=10.2, rise=1.1, depth=0.35, wall=WALL)
        # outer side of the block
        side_pl = Plane((side * w, 0, 0), (0, 1, 0), (-side, 0, 0))
        pc.layers(side_pl, 0, depth, [(0, 0.6, TRIM), (0.6, 14.2, WALL), (14.2, 14.8, TRIM), (14.8, 15.8, BAND), (15.8, top, TRIM)])
        # side wall of the recess
        inner = Plane((side * hw, 0, 0), (0, 1, 0), (side, 0, 0))
        pc.layers(inner, 0, yi, [(0, 0.6, TRIM), (0.6, 1.6, BAND), (1.6, 6.5, WALL), (6.5, zs, BAND)])
    pc.arch_ring(f, 0, hw, rise, hw2, rise2, zs, TRIM)
    pc.arch_top(f, 0, hw2, zs, rise2, 13.2, TILE)
    pc.rect(f, -6.2, 6.2, 13.2, 14.2, BAND)
    pc.layers(f, -w, w, [(14.2, 14.8, TRIM), (14.8, 15.8, BAND), (15.8, top, TRIM)])
    pc.soffit(f, 0, hw, zs, rise, 0.0, yi, TILE)                 # the tiled vault of the recess
    bw = f.back(yi)                                               # back wall of the recess, with the door
    pc.opening(bw, -hw, hw, 0, zs, cx=0, hw=2.2, sill=0.0, zs=4.0, rise=2.4, depth=depth - yi, wall=TILE,
               surround=0.3, through=True)
    pc.arch_fill(bw, 0, hw, zs, rise, TILE)
    rear = Plane((0, depth, 0), (1, 0, 0), (0, -1, 0))
    pc.rect(rear, -w, -2.2, 0, top, WALL)
    pc.rect(rear, 2.2, w, 0, top, WALL)
    pc.arch_top(rear, 0, 2.2, 4.0, 2.4, top, WALL)
    pc.box((-w - 0.25, -0.25, top), (w + 0.25, depth + 0.25, 16.6), TRIM)
    for k in range(10):
        x = -8.1 + 1.8 * k
        pc.box((x - 0.45, -0.2, 16.6), (x + 0.45, 0.3, 17.4), TRIM, skip="-z")
    return pc


def door_leaf():
    """One leaf of the gate door, 2.2 m x 6.4 m; the hinge edge is at x = 0."""
    pc = Piece("SM_St1_Door_Leaf_220x640")
    pc.box((0.0, -0.08, 0.0), (2.2, 0.08, 6.4), WOOD)
    for z in (0.45, 1.85, 3.25, 4.65, 5.85):
        pc.box((0.0, -0.095, z), (2.2, 0.095, z + 0.22), METAL, skip="-x")
        for k in range(6):
            x = 0.2 + k * 0.36
            for y0, y1, key in ((-0.135, -0.095, "+y"), (0.095, 0.135, "-y")):
                pc.box((x - 0.04, y0, z + 0.07), (x + 0.04, y1, z + 0.15), METAL, skip=key)
    pc.box((2.1, -0.1, 0.0), (2.2, 0.1, 6.4), METAL, skip="-x")
    return pc


def tower():
    """Round flanking tower with tile rings, a balcony and a small tiled cap dome."""
    pc = Piece("SM_St1_Tower_2200")
    s = 24
    pc.lathe([(1.8, 0.0), (1.8, 0.8), (1.6, 0.8)], TRIM, s, crease=True)
    pc.lathe([(1.6, 0.8), (1.56, 5.0)], WALL, s)
    pc.lathe([(1.56, 5.0), (1.55, 6.0)], BAND, s)
    pc.lathe([(1.55, 6.0), (1.48, 11.0)], WALL, s)
    pc.lathe([(1.48, 11.0), (1.47, 12.0)], BAND, s)
    pc.lathe([(1.47, 12.0), (1.4, 14.0)], WALL, s)
    pc.lathe([(1.4, 14.0), (1.6, 14.3), (1.6, 14.4), (1.85, 14.7), (1.85, 14.8), (2.1, 15.0),
              (2.1, 16.0), (1.95, 16.0), (1.95, 15.1), (1.0, 15.1)], TRIM, s, crease=True)
    pc.lathe([(1.0, 15.1), (1.0, 17.0)], TRIM, s)
    pc.lathe([(1.0, 17.0), (1.0, 18.0)], BAND, s)
    pc.lathe([(1.0, 18.0), (1.25, 18.15), (1.25, 18.3), (1.05, 18.3)], TRIM, s, crease=True)
    pc.lathe(bezier((1.05, 18.3), (1.5, 19.2), (0.8, 20.4), (0.0, 21.0), 8), TILE, s)
    pc.lathe([(0.05, 20.9), (0.05, 21.3), (0.15, 21.45), (0.05, 21.6), (0.03, 22.2), (0.0, 22.3)], METAL, 10)
    return pc


def dome_hall():
    """A square hall (14 m) with a round drum and a tall tiled dome; stands behind the walls as skyline."""
    pc = Piece("SM_St1_DomeHall_1400")
    h = 7.0
    stack = [(0, 0.6, TRIM), (0.6, 7.0, WALL), (7.0, 8.0, BAND), (8.0, 8.4, TRIM)]
    sides = [Plane(*spec) for spec in FOUR_SIDES(h)]
    pc.rect(sides[0], -h, h, 0, 0.6, TRIM)
    pc.opening(sides[0], -h, h, 0.6, 7.0, cx=0, hw=2.2, sill=0.6, zs=4.0, rise=2.0, depth=0.4, wall=WALL,
               surround=0.25, frame=(3.0, 6.7, TILE))
    pc.layers(sides[0], -h, h, stack[2:])
    for pl in sides[1:]:
        pc.layers(pl, -h, h, stack)
    pc.box((-h - 0.2, -h - 0.2, 8.4), (h + 0.2, h + 0.2, 8.8), TRIM)
    s = 32
    pc.lathe([(5.3, 8.8), (5.3, 10.4)], WALL, s)
    pc.lathe([(5.3, 10.4), (5.3, 11.4)], BAND, s)
    pc.lathe([(5.3, 11.4), (5.3, 11.7), (5.6, 11.9), (5.6, 12.1), (5.25, 12.1)], TRIM, s, crease=True)
    pc.lathe(bezier((5.25, 12.1), (6.1, 14.6), (3.4, 18.4), (0.0, 20.2), 12), TILE, s)
    pc.lathe([(0.12, 20.0), (0.12, 20.7), (0.4, 21.0), (0.12, 21.3), (0.1, 21.8), (0.25, 22.0), (0.06, 22.2), (0.0, 23.0)], METAL, 12)
    return pc


def stairs():
    """16 steps, 2.0 m up over 4.8 m; climbs toward +Y. Carries a ramp as simple collision (UCX)."""
    pc = Piece("SM_St1_Stairs_400x200", collision="simple_ucx_ramp")
    n, rise, tread = 16, 0.125, 0.30
    for k in range(n):
        y0, y1, z0, z1 = k * tread, (k + 1) * tread, k * rise, (k + 1) * rise
        pc.face([(-HB, y0, z0), (HB, y0, z0), (HB, y0, z1), (-HB, y0, z1)], TRIM, (0, -1, 0))
        pc.face([(-HB, y0, z1), (HB, y0, z1), (HB, y1, z1), (-HB, y1, z1)], FLOOR, (0, 0, 1))
        for x, out in ((-HB, -1), (HB, 1)):
            pc.face([(x, y0, 0), (x, y1, 0), (x, y1, z1), (x, y0, z1)], WALL, (out, 0, 0))
    run, height = n * tread, n * rise
    pc.face([(-HB, run, 0), (HB, run, 0), (HB, run, height), (-HB, run, height)], WALL, (0, 1, 0))
    ramp = [(-HB, -tread, 0), (HB, -tread, 0), (HB, run, 0), (-HB, run, 0),
            (-HB, run - tread, height), (HB, run - tread, height), (HB, run, height), (-HB, run, height)]
    pc.ucx.append((ramp, [(0, 3, 2, 1), (0, 1, 5, 4), (4, 5, 6, 7), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)]))
    return pc


def floor_slab(name, half, thick, top_mat, side_mat):
    pc = Piece(name)
    pc.box((-half, -half, -thick), (half, half, 0.0), side_mat, mats={"+z": top_mat})
    return pc


def terrace():
    """A block of the raised gate terrace: 8 m x 8 m, 2 m high (a height the hero can climb onto)."""
    pc = Piece("SM_St1_Terrace_800x200")
    for spec in FOUR_SIDES(4.0):
        pc.layers(Plane(*spec), -4, 4, [(0, 0.3, TRIM), (0.3, 1.7, WALL), (1.7, 2.0, TRIM)])
    pc.face([(-4, -4, 2), (4, -4, 2), (4, 4, 2), (-4, 4, 2)], FLOOR, (0, 0, 1))
    return pc


def pool(name, end):
    """A 4 m length of the raised reflecting pool (8 m wide with its marble apron). end=True closes the -X end."""
    pc = Piece(name)
    x0 = -3.0 if end else -HB          # where the apron starts
    xi = -1.5 if end else -HB          # where the water starts
    for side in (-1, 1):
        y_in, y_out, y_ap = side * 2.5, side * 3.0, side * 4.0
        lo, hi = min(y_in, y_out), max(y_in, y_out)
        pc.rect(Plane((0, y_out, 0), (1, 0, 0), (0, -side, 0)), -HB, HB, 0.0, 0.5, BAND)
        pc.rect(Plane((0, y_in, 0), (1, 0, 0), (0, side, 0)), xi, HB, 0.02, 0.5, TILE)
        pc.face([(-HB, lo, 0.5), (HB, lo, 0.5), (HB, hi, 0.5), (-HB, hi, 0.5)], TRIM, (0, 0, 1))
        pc.box((x0, min(y_out, y_ap), 0.0), (HB, max(y_out, y_ap), 0.03), FLOOR, skip="-z")
    if end:
        pc.rect(Plane((-HB, 0, 0), (0, 1, 0), (1, 0, 0)), -3.0, 3.0, 0.0, 0.5, BAND)
        pc.rect(Plane((-1.5, 0, 0), (0, 1, 0), (-1, 0, 0)), -2.5, 2.5, 0.02, 0.5, TILE)
        pc.face([(-HB, -2.5, 0.5), (-1.5, -2.5, 0.5), (-1.5, 2.5, 0.5), (-HB, 2.5, 0.5)], TRIM, (0, 0, 1))
        pc.box((-3.0, -3.0, 0.0), (-HB, 3.0, 0.03), FLOOR, skip="-z")
    pc.face([(xi, -2.5, 0.02), (HB, -2.5, 0.02), (HB, 2.5, 0.02), (xi, 2.5, 0.02)], TILE, (0, 0, 1))
    pc.face([(xi, -2.5, 0.38), (HB, -2.5, 0.38), (HB, 2.5, 0.38), (xi, 2.5, 0.38)], WATER, (0, 0, 1))
    return pc


def parapet():
    """Low wall, 1.0 m high and 0.6 m thick: the height the hero vaults (same as the gym's low wall)."""
    pc = Piece("SM_St1_Parapet_400x100")
    for y, into in ((-0.3, 1), (0.3, -1)):
        pc.layers(Plane((0, y, 0), (1, 0, 0), (0, into, 0)), -HB, HB, [(0, 0.2, TRIM), (0.2, 0.7, BAND), (0.7, 0.9, TRIM)])
    pc.rect(Plane((-HB, 0, 0), (0, 1, 0), (1, 0, 0)), -0.3, 0.3, 0, 0.9, TRIM)
    pc.rect(Plane((HB, 0, 0), (0, 1, 0), (-1, 0, 0)), -0.3, 0.3, 0, 0.9, TRIM)
    pc.box((-HB, -0.35, 0.9), (HB, 0.35, 1.0), TRIM)
    return pc


def plinth():
    """2 m cube with tile panels: the height the hero climbs onto (same as the gym's block)."""
    pc = Piece("SM_St1_Plinth_200")
    for spec in FOUR_SIDES(1.0):
        pl = Plane(*spec)
        pc.layers(pl, -1, 1, [(0, 0.25, TRIM), (0.25, 0.5, WALL), (1.5, 1.75, WALL), (1.75, 2.0, TRIM)])
        pc.rect(pl, -1, -0.6, 0.5, 1.5, WALL)
        pc.rect(pl, 0.6, 1, 0.5, 1.5, WALL)
        pc.rect(pl, -0.6, 0.6, 0.5, 1.5, TILE)
    pc.face([(-1, -1, 2), (1, -1, 2), (1, 1, 2), (-1, 1, 2)], TRIM, (0, 0, 1))
    return pc


def brazier():
    """Bronze fire bowl on a stem and a stone foot, 1.5 m tall. SOCKET_Fire marks where the flame and light go."""
    pc = Piece("SM_St1_Brazier")
    pc.box((-0.35, -0.35, 0.0), (0.35, 0.35, 0.22), TRIM, skip="-z")
    s = 16
    pc.lathe([(0.20, 0.22), (0.10, 0.34), (0.07, 0.60), (0.11, 0.66), (0.07, 0.72), (0.06, 1.02), (0.14, 1.10)], METAL, s)
    pc.lathe(bezier((0.14, 1.10), (0.42, 1.14), (0.56, 1.30), (0.58, 1.50), 5), METAL, s)
    pc.lathe([(0.58, 1.50), (0.60, 1.53), (0.54, 1.53), (0.50, 1.45)], METAL, s, crease=True)
    pc.lathe([(0.50, 1.45), (0.30, 1.49), (0.0, 1.52)], FIRE, s)
    pc.socket("SOCKET_Fire", (0.0, 0.0, 1.75))
    return pc


# The flame's outline: radius and height in metres. Its UVs: U goes once round, V runs up the outline (Piece.lathe).
FLAME_PROFILE = [(0.0, 0.0), (0.17, 0.10), (0.21, 0.28), (0.13, 0.60), (0.04, 0.88), (0.0, 1.0)]


def flame():
    """The shape the fire is drawn on, 1 m tall, for the fire bowls. In Unreal it gets a moving fire material
    (build_stage01.py, M_St1_Flame); in the Blender previews it is a still glowing shape."""
    pc = Piece("SM_St1_Flame", collision="none")
    pc.lathe(FLAME_PROFILE, FIRE, 12)
    return pc


def lattice():
    """Wooden lattice screen, 1.8 m x 2.0 m: fills the window of SM_St1_Wall_Window (its corners hide in the wall)."""
    pc = Piece("SM_St1_Lattice_180x200", collision="simple_ucx_box")   # one solid box: nobody leaves through a window
    w, h, fr = 0.9, 2.0, 0.07
    pc.box((-w, -0.03, 0.0), (-w + fr, 0.03, h), WOOD)
    pc.box((w - fr, -0.03, 0.0), (w, 0.03, h), WOOD)
    pc.box((-w + fr, -0.03, 0.0), (w - fr, 0.03, fr), WOOD, skip="-x +x")
    pc.box((-w + fr, -0.03, h - fr), (w - fr, 0.03, h), WOOD, skip="-x +x")
    x0, x1, z0, z1 = -w + fr, w - fr, fr, h - fr
    bw = 0.018
    for sign in (1, -1):                              # bars along (1, 1) and along (1, -1)
        c = -3.0
        while c < 3.0:
            pts = []                                  # the line z = sign * x + c, clipped to the inner rectangle
            for x in (x0, x1):
                z = sign * x + c
                if z0 <= z <= z1:
                    pts.append((x, z))
            for z in (z0, z1):
                x = (z - c) / sign
                if x0 < x < x1:
                    pts.append((x, z))
            if len(pts) == 2:
                a, b = Vector((pts[0][0], 0, pts[0][1])), Vector((pts[1][0], 0, pts[1][1]))
                along = (b - a).normalized()
                across = Vector((-along.z, 0, along.x)) * bw
                a, b = a - along * 0.03, b + along * 0.03
                y = Vector((0, 0.015, 0))
                pc.face([a - across - y, b - across - y, b + across - y, a + across - y], WOOD, (0, -1, 0))
                pc.face([a - across + y, b - across + y, b + across + y, a + across + y], WOOD, (0, 1, 0))
                pc.face([a - across - y, b - across - y, b - across + y, a - across + y], WOOD, -across)
                pc.face([a + across - y, b + across - y, b + across + y, a + across + y], WOOD, across)
            c += 0.3
    slab = [(-w, -0.03, 0), (w, -0.03, 0), (w, 0.03, 0), (-w, 0.03, 0),
            (-w, -0.03, h), (w, -0.03, h), (w, 0.03, h), (-w, 0.03, h)]
    pc.ucx.append((slab, [(0, 3, 2, 1), (0, 1, 5, 4), (4, 5, 6, 7), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)]))
    return pc


def fallen_block():
    pc = Piece("SM_St1_Block_Fallen")
    rng = random.Random(21)
    x, y, z = 0.6, 0.38, 0.62
    pc.hull([(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], TRIM, 0.05, rng)
    return pc


def rubble_pile():
    """A heap of broken masonry, about 3.4 m across and 1.3 m high."""
    pc = Piece("SM_St1_Rubble_Pile")
    rng = random.Random(33)
    for k in range(11):
        sx, sy, sz = rng.uniform(0.3, 0.75), rng.uniform(0.22, 0.5), rng.uniform(0.18, 0.4)
        radius = rng.uniform(0.0, 1.3) * (1.0 if k < 7 else 0.5)
        ang = rng.uniform(0, 6.283)
        cx, cy = radius * math.cos(ang), radius * math.sin(ang) * 0.75
        cz = 0.0 if k < 7 else rng.uniform(0.35, 0.7)
        yaw, tilt = rng.uniform(0, 3.1416), rng.uniform(-0.35, 0.35)
        corners = []
        for top in (False, True):
            for dx, dy in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)):
                px, py = dx * math.cos(yaw) - dy * math.sin(yaw), dx * math.sin(yaw) + dy * math.cos(yaw)
                pz = cz + (2 * sz + tilt * px if top else -0.05)
                corners.append((cx + px, cy + py, pz))
        pc.hull(corners, WALL if k % 3 else TRIM, 0.04, rng)
    return pc


def sand_drift():
    """A low drift of sand, 6 m x 4 m, 0.55 m high; push it against a wall or into a corner."""
    pc = Piece("SM_St1_SandDrift")
    segs, rings = 20, 7
    rows = []
    for r in range(rings + 1):
        t = r / rings
        row = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            wob = 1.0 + 0.12 * math.sin(3 * a + 0.7) + 0.07 * math.sin(5 * a)
            x, y = 3.0 * t * wob * math.cos(a), 2.0 * t * wob * math.sin(a)
            z = 0.55 * (1 - t * t) ** 2 * (1.0 + 0.15 * math.sin(2 * a + 1.0) * t) - 0.03 * t ** 6
            row.append((x, y, z))
        rows.append(row + [row[0]])
    uvs = [[(p[0] / UV_M, p[1] / UV_M) for p in row] for row in rows]
    pc.surf(rows, SAND, away=(0, 0, -5), uvs=uvs)
    return pc


def ledge():
    """Cornice ledge, 0.35 m deep and 0.25 m high (the gym's ledge): hang from it and shimmy."""
    pc = Piece("SM_St1_Ledge_400")
    prof = [(0.0, 0.0), (0.0, 0.25), (-0.35, 0.25), (-0.35, 0.15), (-0.15, 0.0)]      # (y, z)
    pc.face([(-HB, 0, 0.25), (HB, 0, 0.25), (HB, -0.35, 0.25), (-HB, -0.35, 0.25)], TRIM, (0, 0, 1))
    pc.face([(-HB, -0.35, 0.15), (HB, -0.35, 0.15), (HB, -0.35, 0.25), (-HB, -0.35, 0.25)], TRIM, (0, -1, 0))
    pc.face([(-HB, -0.35, 0.15), (HB, -0.35, 0.15), (HB, -0.15, 0.0), (-HB, -0.15, 0.0)], TRIM, (0, -1, -1))
    pc.face([(-HB, -0.15, 0), (HB, -0.15, 0), (HB, 0, 0), (-HB, 0, 0)], TRIM, (0, 0, -1))
    for x, out in ((-HB, -1), (HB, 1)):
        pc.face([(x, y, z) for y, z in prof], TRIM, (out, 0, 0))
    return pc


def pier():
    """Square corner pier, 1.4 m x 1.4 m, 8.6 m tall; closes the corners where two walls meet."""
    pc = Piece("SM_St1_Pier_860")
    h = 0.7
    for spec in FOUR_SIDES(h):
        pc.layers(Plane(*spec), -h, h, [(0, 0.4, TRIM), (0.4, 6.4, WALL), (6.4, 7.4, BAND), (7.4, 8.2, TRIM)])
    pc.box((-h - 0.12, -h - 0.12, 8.2), (h + 0.12, h + 0.12, 8.6), TRIM)
    return pc


def eclipse_card():
    """A 1 m square card for the eclipsed sun; scale it up and stand it far away in the sky, facing the court."""
    pc = Piece("SM_St1_EclipseCard", collision="none")
    pc.face([(-0.5, 0, -0.5), (0.5, 0, -0.5), (0.5, 0, 0.5), (-0.5, 0, 0.5)], ECLIPSE, (0, -1, 0),
            uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    return pc


def build_kit():
    return [
        wall_plain(), wall_niche(), wall_window(), wall_broken(), pier(),
        arcade(), column(), column_broken(), column_fallen(),
        gate_portal(), door_leaf(), tower(), dome_hall(),
        stairs(), terrace(),
        floor_slab("SM_St1_Paving_1600", 8.0, 0.5, PAVING, PAVING), floor_slab("SM_St1_Floor_400", 2.0, 0.4, FLOOR, TRIM),
        pool("SM_St1_Pool_Mid_400", False), pool("SM_St1_Pool_End_400", True),
        parapet(), plinth(), ledge(), lattice(), brazier(), flame(),
        fallen_block(), rubble_pile(), sand_drift(), eclipse_card(),
    ]


# ====================================================================== 4. Blender objects and FBX
def kit_material(index):
    name = MAT_NAMES[index]
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
    return mat


def to_object(pc, collection):
    used = sorted({f[1] for f in pc.faces})
    remap = {m: k for k, m in enumerate(used)}
    mesh = bpy.data.meshes.new(pc.name)
    mesh.from_pydata([tuple(v) for v in pc.verts], [], [f[0] for f in pc.faces])
    if mesh.validate(verbose=False):
        raise RuntimeError(f"{pc.name}: the mesh had invalid faces")
    for index in used:
        mesh.materials.append(kit_material(index))
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly, (ids, mat, smooth, uvs) in zip(mesh.polygons, pc.faces):
        poly.material_index = remap[mat]
        poly.use_smooth = smooth
        if uvs is None:
            pts = [pc.verts[k] for k in ids]
            uvs = box_uv(pts, newell(pts))
        for loop_index, uv in zip(poly.loop_indices, uvs):
            uv_layer.data[loop_index].uv = uv
    mesh.update()
    obj = bpy.data.objects.new(pc.name, mesh)
    collection.objects.link(obj)
    extras = []
    for name, location in pc.sockets.items():
        empty = bpy.data.objects.new(name, None)
        empty.empty_display_size = 0.1
        empty.parent = obj
        empty.location = location
        collection.objects.link(empty)
        extras.append(empty)
    for k, (verts, faces) in enumerate(pc.ucx):
        hull_mesh = bpy.data.meshes.new(f"UCX_{pc.name}_{k:02d}")
        hull_mesh.from_pydata(verts, [], faces)
        hull = bpy.data.objects.new(f"UCX_{pc.name}_{k:02d}", hull_mesh)
        collection.objects.link(hull)
        extras.append(hull)
    return obj, extras


def export_fbx(obj, extras):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    for extra in extras:
        extra.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT_DIR, obj.name + ".fbx"), use_selection=True, object_types={"MESH", "EMPTY"},
        apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", use_mesh_modifiers=True, add_leaf_bones=False, bake_anim=False)


def fingerprint(pc, obj, extras):
    """A short mark of everything that goes into a piece's FBX file: its points (to a tenth of a millimetre), faces,
    material slots, UVs, sockets and collision hulls. The level scripts import a mesh again when its mark has changed,
    and the kit scripts leave a file alone whose mark has not (an FBX file carries its writing time, so the files
    themselves cannot be compared)."""
    mark = hashlib.sha1()

    def feed(mesh):
        for items, key, kind, width in ((mesh.vertices, "co", np.float32, 3), (mesh.loops, "vertex_index", np.int32, 1),
                                        (mesh.polygons, "loop_total", np.int32, 1), (mesh.polygons, "material_index", np.int32, 1),
                                        (mesh.polygons, "use_smooth", np.bool_, 1)):
            values = np.empty(len(items) * width, kind)
            items.foreach_get(key, values)
            mark.update(np.round(values, 4).tobytes() if kind is np.float32 else values.tobytes())
        for layer in mesh.uv_layers:
            values = np.empty(len(layer.data) * 2, np.float32)
            layer.data.foreach_get("uv", values)
            mark.update(layer.name.encode() + np.round(values, 4).tobytes())

    feed(obj.data)
    mark.update(repr([m.name for m in obj.data.materials]).encode())
    for extra in sorted(extras, key=lambda o: o.name):
        mark.update(extra.name.encode())
        mark.update(repr([round(v, 4) for v in extra.location]).encode())
        if extra.type == "MESH":
            feed(extra.data)
    mark.update(pc.collision.encode())
    return mark.hexdigest()[:16]


def mesh_info(pc, obj):
    xs = [v.x for v in pc.verts]
    ys = [v.y for v in pc.verts]
    zs = [v.z for v in pc.verts]
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    return {
        "file": os.path.relpath(os.path.join(OUT_DIR, pc.name + ".fbx"), PROJECT_DIR).replace("\\", "/"),
        # expected bounds after import, in Unreal axes (Y mirrored against Blender)
        "bounds_cm": {"min": [round(min(xs) * 100, 1), round(-max(ys) * 100, 1), round(min(zs) * 100, 1)],
                      "max": [round(max(xs) * 100, 1), round(-min(ys) * 100, 1), round(max(zs) * 100, 1)]},
        "triangles": tris,
        "slots": [m.name for m in obj.data.materials],
        "collision": pc.collision,
        "sockets": {name: [round(v.x * 100, 1), round(-v.y * 100, 1), round(v.z * 100, 1)] for name, v in pc.sockets.items()},
    }


# ====================================================================== 5. the layout
ECLIPSE_ELEVATION = 24.0      # degrees above the horizon, straight ahead of the player (toward +X)
ECLIPSE_DIAMETER = 7.0        # degrees across the black disc (much larger than the real sun, on purpose)
FIRE_COLOR = [1.0, 0.56, 0.22]

# Blender coordinates (x forward, y left, z up): position, target, lens
CAMERAS = {
    "FirstView": ((1.6, 0.0, 2.25), (56.0, 0.0, 11.5), 20.0),
    "Overview": ((-21.0, 13.0, 30.0), (38.0, -2.0, 3.0), 26.0),
    "Detail": ((7.0, -18.0, 1.8), (40.0, -17.6, 2.6), 20.0),
}


class Layout:
    """Collected in Blender terms (x forward, y to the LEFT, turn counter-clockwise), written in Unreal terms."""

    def __init__(self):
        self.pieces, self.props, self.lights = [], [], []

    @staticmethod
    def _where(x, y, z):
        return [round(x * 100, 2), round(-y * 100 + 0.0, 2), round(z * 100, 2)]

    def put(self, mesh, x, y, z=0.0, turn=0.0, scale=1.0, group="Stage"):
        s = list(scale) if isinstance(scale, (tuple, list)) else [scale] * 3
        self.pieces.append({"mesh": mesh, "location": self._where(x, y, z), "yaw": round(-turn, 3) % 360.0,
                            "scale": s, "group": group})

    def prop(self, asset, x, y, z=0.0, turn=0.0, scale=1.0, note=""):
        self.props.append({"asset": asset, "fbx": f"Art/Environment/PolyHaven/Models/{asset}/{asset}_2k.fbx",
                           "location": self._where(x, y, z), "yaw": round(-turn, 3) % 360.0,
                           "scale": [scale] * 3, "note": note})

    def light(self, name, x, y, z, candela, radius_cm, watts, color=None):
        self.lights.append({"name": name, "type": "point", "location": self._where(x, y, z),
                            "color": color or FIRE_COLOR, "intensity_cd": candela, "attenuation_radius_cm": radius_cm,
                            "cast_shadows": False, "blender_watts": watts})

    def brazier(self, x, y, z=0.0, scale=1.0, big=False):
        self.put("SM_St1_Brazier", x, y, z, 0.0, scale, "Braziers")
        # Wider and taller than the bare shape: the fire material eats most of it away, what stays is the fire.
        # Its narrow foot is sunk into the bowl, so the fire leaves the coals at its widest (the rim is at 1.53 m).
        self.put("SM_St1_Flame", x, y, z + 1.15 * scale, 0.0, (2.1 * scale, 2.1 * scale, 1.9 * scale), "Flames")
        self.light("Brazier", x, y, z + 1.75 * scale, 900 if big else 350, 3200 if big else 2000, 2600 if big else 800)


def wall_name(kind):
    return "SM_St1_Wall_400x800" if kind is None else f"SM_St1_Wall_{kind}_400x800"


def build_layout():
    lay = Layout()
    put = lay.put

    # ---- ground: flagstones under everything (16 m slabs), x -8..72, y -24..24
    for x in (0, 16, 32, 48, 64):
        for y in (-16, 0, 16):
            put("SM_St1_Paving_1600", x, y, 0, group="Ground")

    # ---- west wall (the player's left, Unreal -Y): flat below 4.2 m along its whole length = the wall-run wall
    west = {2: "Niche", 10: "Window", 18: "Window", 26: "Window", 34: "Window", 42: "Window", 50: "Window", 54: "Window"}
    for x in range(2, 58, 4):
        put(wall_name(west.get(x)), x, 20, 0, 0, group="WallWest")
        if west.get(x) == "Window":
            put("SM_St1_Lattice_180x200", x, 20.45, 4.4, 0, group="WallWest")
    # ---- east wall, behind the arcade
    east = {6: "Niche", 14: "Niche", 22: "Niche", 30: "Niche", 38: "Niche", 46: "Niche", 50: "Window", 54: "Window"}
    for x in range(2, 58, 4):
        put(wall_name(east.get(x)), x, -20, 0, 180, group="WallEast")
        if east.get(x) == "Window":
            put("SM_St1_Lattice_180x200", x, -20.45, 4.4, 180, group="WallEast")
    # ---- south wall, behind the player; one bay has collapsed
    south = {-14: "Niche", -6: "Niche", 6: "Niche", 14: "Broken"}
    for y in range(-18, 22, 4):
        put(wall_name(south.get(y)), 0, y, 0, 90, group="WallSouth")
    for x, y, z in ((-0.5, 20.5, 0), (-0.5, -20.5, 0), (56.5, 20.5, 2), (56.5, -20.5, 2)):
        put("SM_St1_Pier_860", x, y, z, group="Piers")

    # ---- the raised terrace (2 m) with the stairs in front of it
    for y in (-16, -8, 0, 8, 16):
        put("SM_St1_Terrace_800x200", 52, y, 0, group="Terrace")
    for y in (-4, 0, 4):
        put("SM_St1_Stairs_400x200", 43.2, y, 0, -90, group="Terrace")

    # ---- the gate on the terrace: portal, doors, towers, side walls with windows, ledges under the windows
    put("SM_St1_GatePortal", 56, 0, 2, -90, group="Gate")
    put("SM_St1_Door_Leaf_220x640", 60.7, 2.2, 2, -90, group="Gate")
    put("SM_St1_Door_Leaf_220x640", 60.7, -2.2, 2, 90, group="Gate")
    for side in (1, -1):
        put("SM_St1_Tower_2200", 57.6, side * 10.6, 2, group="Gate")
        for y in (14, 18):
            put("SM_St1_Wall_Window_400x800", 56, side * y, 2, -90, group="Gate")
            put("SM_St1_Lattice_180x200", 56.45, side * y, 6.4, -90, group="Gate")
            put("SM_St1_Ledge_400", 56, side * y, 5.75, -90, group="Gate")
        put("SM_St1_DomeHall_1400", 69, side * 15, 0, -90, group="Skyline")

    # ---- arcade along the east side: 10 bays, flat roof, one extra column to close the row
    for x in range(6, 46, 4):
        if x == 26:                                   # this bay has collapsed: rubble, and a column left standing
            put("SM_St1_Column_340", 28, -16.4, 0, group="Arcade")
            put("SM_St1_Rubble_Pile", 26.2, -15.4, 0, 70, 1.25, "Ruin")
            put("SM_St1_Rubble_Pile", 25.0, -18.0, 0, 200, 1.0, "Ruin")
            put("SM_St1_Column_Fallen", 26.6, -13.2, 0, 15, 1.0, "Ruin")
            put("SM_St1_Block_Fallen", 23.6, -13.6, 0, 35, 1.1, "Ruin")
            put("SM_St1_Block_Fallen", 28.3, -12.6, 0, -25, 0.9, "Ruin")
            continue
        put("SM_St1_Arcade_400x640", x, -16, 0, 180, group="Arcade")
        put("SM_St1_Floor_400", x, -18, 6.2, group="Arcade")
    put("SM_St1_Column_340", 4, -16.4, 0, group="Arcade")

    # ---- the reflecting pool, x 14..42
    put("SM_St1_Pool_End_400", 16, 0, 0, 0, group="Pool")
    for x in (20, 24, 28, 32, 36):
        put("SM_St1_Pool_Mid_400", x, 0, 0, 0, group="Pool")
    put("SM_St1_Pool_End_400", 40, 0, 0, 180, group="Pool")

    # ---- fire
    for x in (14.5, 23.5, 32.5, 41.5):
        for side in (1, -1):
            lay.brazier(x, side * 5.3)
    for side in (1, -1):
        lay.brazier(49.6, side * 7.6, 2.0, 1.5, big=True)
        lay.brazier(53.0, side * 6.7, 2.0, 1.5, big=True)

    # ---- remains of an older colonnade: stumps and fallen shafts
    for x, y, turn in ((16.5, 9.6, 20), (33.5, -9.6, 130), (8.3, -8.4, 250), (30.5, 10.2, 75)):
        put("SM_St1_Column_Broken", x, y, 0, turn, 1.3, "Ruin")
    for x, y, turn in ((18.6, 10.9, 28), (35.3, -11.0, -40), (10.1, -10.0, 62)):
        put("SM_St1_Column_Fallen", x, y, 0, turn, 1.3, "Ruin")

    # ---- parkour: two low balustrades to vault (1.0 m), the plinth row along the wall-run wall (2 m), see "route"
    for y in (6, 10, 14, 18):
        put("SM_St1_Parapet_400x100", 10, y, 0, 90, group="Parkour")
    for y in (10, 14, 18):
        put("SM_St1_Parapet_400x100", 13.5, y, 0, 90, group="Parkour")
    for x in (27, 31.5, 37, 41.5):
        put("SM_St1_Plinth_200", x, 19, 0, group="Parkour")

    # ---- ruin dressing
    put("SM_St1_Rubble_Pile", 2.6, 14.2, 0, 20, 1.0, "Ruin")
    put("SM_St1_Rubble_Pile", 12.0, 5.2, 0, 115, 0.7, "Ruin")
    for x, y, turn, s in ((4.6, 11.6, 25, 1.0), (5.4, 15.4, -50, 1.3), (13.9, 7.0, 10, 1.0),
                          (11.2, -9.0, 40, 0.9), (44.6, -12.6, -20, 1.0), (3.4, -9.5, 15, 1.2)):
        put("SM_St1_Block_Fallen", x, y, 0, turn, s, "Ruin")
    for x, y, turn, s in ((2.6, 17.6, 35, 1.2), (2.4, -17.4, -30, 1.3), (1.9, 1.0, 90, 1.0), (46.4, -18.2, 10, 0.9),
                          (5.0, 6.5, 60, 0.7)):
        put("SM_St1_SandDrift", x, y, 0, turn, s, "Ruin")
    lay.prop("boulder_01", 4.2, 17.4, -0.15, 30, 1.0, "rockfall under the broken wall bay")
    lay.prop("namaqualand_boulder_02", 3.0, -16.6, -0.2, 70, 1.0, "half buried in the sand drift")
    for side in (1, -1):
        lay.prop("antique_ceramic_vase_01", 42.6, side * 6.9, 0, side * 40, 2.4, "tall jar at the foot of the stairs")
        lay.prop("planter_pot_clay", 50.6, side * 12.5, 2.0, 0, 3.0, "big clay pot on the terrace")
    for x in (8.0, 24.0, 40.0):
        lay.prop("ceramic_vase_02", x - 0.9, -15.2, 0, x * 20, 2.6, "jar by an arcade column")
    for x in (12.0, 28.0, 44.0):
        lay.prop("brass_diya_lantern", x, -18.6, 0, 0, 2.2, "standing lantern inside the arcade")
        lay.light("ArcadeLantern", x, -18.6, 0.75, 120, 1200, 260)
    return lay


def write_layout(lay, meshes):
    el = math.radians(ECLIPSE_ELEVATION)
    start = [700.0, 0.0, 100.0]                       # 7 m in from the back wall: clear of the sand drift there,
                                                      # and the follow camera (4 m behind him) is not pushed in
    dist = 60000.0                                    # the sky card stands 600 m away
    disc = 2 * dist * math.tan(math.radians(ECLIPSE_DIAMETER / 2))
    data = {
        "stage": "Stage 01 - Forecourt of the Eclipse Gate (Vareth)",
        "coordinates": "Unreal: centimetres, X forward, Y right, Z up, yaw in degrees (as in an Unreal Rotator); pitch and roll are 0",
        "footprint": "court 56 m x 40 m inside the walls (X 0..5600, Y -2000..2000); gate terrace X 4800..5600 at Z 200; "
                     "ground slabs X -800..7200, Y -2400..2400",
        "uv": {"metres_per_uv_unit": UV_M,
               "note": "box-projected in piece axes; St1_TileBand faces are strip-mapped (V across the band, "
                       "U repeats every 4 x band height)"},
        "materials": MATERIAL_GUIDE,
        "meshes": meshes,
        "pieces": lay.pieces,
        "props": lay.props,
        "player_start": {"location": start, "yaw": 0.0,
                         "note": "the floor is Z 0; faces +X: the pool leads to the stairs and the gate, the eclipse hangs above the gate"},
        "lights": lay.lights,
        "flame": {"mesh": "SM_St1_Flame", "noise": "Art/Environment/Stage01/T_St1_FlameNoise.png",
                  "v_at_tip": round(sum(math.hypot(b[0] - a[0], b[1] - a[1])
                                        for a, b in zip(FLAME_PROFILE, FLAME_PROFILE[1:])) / UV_M, 4),
                  "note": "the flame mesh's UVs: U once round, V from 0 at its foot to v_at_tip at its tip. Unreal draws "
                          "it with a moving fire material that uses the noise image; the St1_Fire slot's own look "
                          "(glowing coals) stays on the bowls"},
        "eclipse": {
            "direction_to_eclipse": [round(math.cos(el), 5), 0.0, round(math.sin(el), 5)],
            "elevation_deg": ECLIPSE_ELEVATION, "azimuth_deg": 0.0, "disc_diameter_deg": ECLIPSE_DIAMETER,
            "directional_light": {"rotation_pitch_yaw_roll": [-ECLIPSE_ELEVATION, 180.0, 0.0], "color": [0.73, 0.875, 1.0],
                                  "intensity_lux": 2.5, "note": "cold corona light from behind the gate; long shadows toward the player"},
            "sky_card": {"mesh": "SM_St1_EclipseCard", "texture": "Art/Environment/Stage01/T_St1_Eclipse.png",
                         "location": [round(start[0] + dist * math.cos(el), 0), 0.0, round(200 + dist * math.sin(el), 0)],
                         "scale": [round(disc * 4 / 100, 1)] * 3,
                         "note": "turn the card so that its front (local +Y in Unreal) looks at the player start. "
                                 "Card width = 4 x the black disc. Unlit, translucent, no shadow, no collision."},
        },
        "sky": {"zenith": [0.010, 0.016, 0.050], "mid": [0.035, 0.045, 0.110], "horizon": [0.30, 0.15, 0.09],
                "note": "deep indigo above, a low ember band at the horizon; fog thin and blue-grey"},
        "route": [
            {"step": 1, "move": "start", "at": [700, 0, 0], "note": "run along the left of the pool toward the gate"},
            {"step": 2, "move": "vault", "at": [1000, -1200, 0], "then": [1350, -1400, 0],
             "size": "two low walls 100 cm high, 60 cm thick, 350 cm apart (the gym's low wall)"},
            {"step": 3, "move": "wall run", "from": [1500, -1900, 0], "to": [2600, -1900, 0],
             "size": "west wall face at Y -2000 is flat from the floor to 420 cm for 12 m here (X 1400..2600) and stays "
                     "flat above the plinths as far as X 5600; nothing sticks out below 420 cm"},
            {"step": 4, "move": "climb onto", "at": [2700, -1900, 200], "size": "plinth 200 cm high, top 200 x 200 cm (the gym's block)"},
            {"step": 5, "move": "gap jumps", "tops_at": [[2700, -1900, 200], [3150, -1900, 200], [3700, -1900, 200], [4150, -1900, 200]],
             "size": "gaps 250, 350, 250 cm between 200 cm tops, all 200 cm above the floor"},
            {"step": 6, "move": "sprint jump or wall run", "from": [4150, -1900, 200], "to": [4850, -1900, 200],
             "size": "550 cm gap from the last plinth to the terrace edge (X 4800, Z 200); the wall beside it is flat"},
            {"step": 7, "move": "run up and ledge", "at": [5600, -1600, 600],
             "size": "ledge 35 cm deep, top 400 cm above the terrace (Z 600), 8 m long (Y -2000..-1200) under the windows; same on the right"},
            {"step": 8, "move": "goal", "at": [5550, 0, 200], "note": "the gate; the easy way is the stairs (X 4320..4800, Y -600..600)"},
        ],
        # Fixed viewpoints for pictures of the stage taken in the game: the test pilot (vb.Debug.AutoRun 9) looks
        # through each in the order of their names. Eye heights are a standing person's unless the note says otherwise.
        "views": [
            {"name": "1_Court", "location": [350, -1000, 520], "look_at": [4200, 500, 250], "fov": 80,
             "note": "the whole court from above the back wall's foot"},
            {"name": "2_Gate", "location": [3900, -360, 190], "look_at": [5600, 0, 900], "fov": 75,
             "note": "up the stairs to the gate, its towers and the eclipse"},
            {"name": "3_Arcade", "location": [500, 1100, 190], "look_at": [4000, 1750, 300], "fov": 70,
             "note": "along the arcade and its lanterns"},
            {"name": "4_Route", "location": [500, -700, 330], "look_at": [3300, -1900, 120], "fov": 75,
             "note": "the parkour route: low walls, the wall-run wall, the plinths"},
            {"name": "5_Pool", "location": [1350, 130, 150], "look_at": [5600, 0, 600], "fov": 60,
             "note": "low along the pool between the braziers"},
            {"name": "6_FromGate", "location": [5350, -350, 420], "look_at": [1500, 200, 80], "fov": 80,
             "note": "from the gate terrace back over the court"},
            {"name": "7_Hero", "location": [1150, -330, 170], "look_at": [700, 0, 110], "fov": 45,
             "note": "the hero where the game starts, lit by the eclipse"},
        ],
        "preview_cameras": {name: {"location": [round(c[0][0] * 100), round(-c[0][1] * 100), round(c[0][2] * 100)],
                                   "look_at": [round(c[1][0] * 100), round(-c[1][1] * 100), round(c[1][2] * 100)],
                                   "lens_mm": c[2]} for name, c in CAMERAS.items()},
    }
    path = os.path.join(OUT_DIR, "stage01_layout.json")
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=1)
    return path


# ====================================================================== 6. preview (Blender only)
def image_node(nodes, path, srgb):
    node = nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(path, check_existing=True)
    node.image.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    return node


def surface_material(mat, diff, normal, arm=None, rough=None, tiling=1.0, tint=(1, 1, 1), metallic=None,
                     rough_scale=1.0, normal_strength=1.0, ao=0.8):
    """Fills a material from a texture set. The normal map is DirectX style, so its green channel is flipped here."""
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (tiling, tiling, 1.0)
    nt.links.new(coord.outputs["UV"], mapping.inputs["Vector"])

    def tex(path, srgb):
        node = image_node(nt.nodes, path, srgb)
        nt.links.new(mapping.outputs[0], node.inputs["Vector"])
        return node

    base = tex(diff, True).outputs["Color"]
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    mix.inputs[7].default_value = (*tint, 1.0)
    nt.links.new(base, mix.inputs[6])
    base = mix.outputs[2]
    if arm:
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(tex(arm, False).outputs["Color"], sep.inputs[0])
        occ = nt.nodes.new("ShaderNodeMix")
        occ.data_type, occ.blend_type = "RGBA", "MULTIPLY"
        occ.inputs[0].default_value = ao
        nt.links.new(base, occ.inputs[6])
        nt.links.new(sep.outputs[0], occ.inputs[7])
        base = occ.outputs[2]
        rough_out = sep.outputs[1]
        if metallic is None:
            nt.links.new(sep.outputs[2], bsdf.inputs["Metallic"])
    else:
        rough_out = tex(rough, False).outputs["Color"]
    scale = nt.nodes.new("ShaderNodeMath")
    scale.operation = "MULTIPLY"
    scale.use_clamp = True
    scale.inputs[1].default_value = rough_scale
    nt.links.new(rough_out, scale.inputs[0])
    nt.links.new(scale.outputs[0], bsdf.inputs["Roughness"])
    if metallic is not None:
        bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(base, bsdf.inputs["Base Color"])
    nsep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex(normal, False).outputs["Color"], nsep.inputs[0])
    flip = nt.nodes.new("ShaderNodeMath")
    flip.operation = "SUBTRACT"
    flip.inputs[0].default_value = 1.0
    nt.links.new(nsep.outputs[1], flip.inputs[1])
    ncomb = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(nsep.outputs[0], ncomb.inputs[0])
    nt.links.new(flip.outputs[0], ncomb.inputs[1])
    nt.links.new(nsep.outputs[2], ncomb.inputs[2])
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = normal_strength
    nt.links.new(ncomb.outputs[0], nmap.inputs["Color"])
    nt.links.new(nmap.outputs[0], bsdf.inputs["Normal"])
    return bsdf


def ph_set(asset, kind="Textures"):
    folder = os.path.join(PH_DIR, kind, asset) if kind == "Textures" else os.path.join(PH_DIR, kind, asset, "textures")
    return {key: os.path.join(folder, f"{asset}_{key}_2k.jpg") for key in ("diff", "nor_dx", "arm")}


def preview_materials():
    def scan(slot, asset, **kw):
        s = ph_set(asset)
        return surface_material(kit_material(MAT_NAMES.index(slot)), s["diff"], s["nor_dx"], arm=s["arm"],
                                tiling=MATERIAL_GUIDE[slot]["uv_tiling"], **kw)

    scan("St1_Wall", "sandstone_blocks_08", tint=(1.0, 0.93, 0.82))
    scan("St1_Trim", "plastered_wall", tint=(1.0, 0.93, 0.80))
    scan("St1_Floor", "marble_01", rough_scale=0.75)
    scan("St1_Paving", "stone_tiles_02", tint=(0.92, 0.88, 0.82))
    scan("St1_Wood", "weathered_planks", tint=(0.34, 0.27, 0.22))
    scan("St1_Metal", "rust_coarse_01", tint=(1.0, 0.78, 0.50), metallic=1.0, rough_scale=0.75)
    scan("St1_Sand", "sand_01")
    for slot, stem in (("St1_Tile", "T_St1_TileField"), ("St1_TileBand", "T_St1_TileBand")):
        surface_material(kit_material(MAT_NAMES.index(slot)), os.path.join(OUT_DIR, stem + "_BC.png"),
                         os.path.join(OUT_DIR, stem + "_N.png"), rough=os.path.join(OUT_DIR, stem + "_R.png"))

    water = kit_material(WATER).node_tree
    water.nodes.clear()
    out = water.nodes.new("ShaderNodeOutputMaterial")
    bsdf = water.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.006, 0.016, 0.020, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["IOR"].default_value = 1.33
    noise = water.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.0
    noise.inputs["Detail"].default_value = 3.0
    bump = water.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.035
    water.links.new(noise.outputs[0], bump.inputs["Height"])
    water.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    water.links.new(bsdf.outputs[0], out.inputs[0])

    fire = kit_material(FIRE).node_tree
    fire.nodes.clear()
    out = fire.nodes.new("ShaderNodeOutputMaterial")
    emit = fire.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 10.0
    coord = fire.nodes.new("ShaderNodeTexCoord")
    sep = fire.nodes.new("ShaderNodeSeparateXYZ")
    ramp = fire.nodes.new("ShaderNodeValToRGB")          # V runs up the flame (0..0.53); the coals sit at about 0.73
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (1.0, 0.80, 0.38, 1)
    el[1].position, el[1].color = 0.80, (1.0, 0.30, 0.05, 1)
    for pos, col in ((0.20, (1.0, 0.50, 0.10, 1)), (0.46, (0.60, 0.11, 0.01, 1)), (0.66, (0.30, 0.04, 0.0, 1))):
        el.new(pos).color = col
    fade = fire.nodes.new("ShaderNodeValToRGB")          # the flame thins out toward its tip; the coals stay solid
    fe = fade.color_ramp.elements
    fe[0].position, fe[0].color = 0.0, (1, 1, 1, 1)
    fe[1].position, fe[1].color = 0.70, (1, 1, 1, 1)
    for pos, value in ((0.26, 0.85), (0.55, 0.0), (0.64, 0.0)):
        fe.new(pos).color = (value, value, value, 1)
    clear = fire.nodes.new("ShaderNodeBsdfTransparent")
    blend = fire.nodes.new("ShaderNodeMixShader")
    fire.links.new(coord.outputs["UV"], sep.inputs[0])
    fire.links.new(sep.outputs["Y"], ramp.inputs[0])
    fire.links.new(sep.outputs["Y"], fade.inputs[0])
    fire.links.new(ramp.outputs[0], emit.inputs["Color"])
    fire.links.new(fade.outputs[0], blend.inputs[0])
    fire.links.new(clear.outputs[0], blend.inputs[1])
    fire.links.new(emit.outputs[0], blend.inputs[2])
    fire.links.new(blend.outputs[0], out.inputs[0])


def import_prop(asset):
    """Loads a Poly Haven model for the preview and gives it a material from its JPG maps."""
    path = os.path.join(PH_DIR, "Models", asset, f"{asset}_2k.fbx")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, use_anim=False)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    s = ph_set(asset, "Models")
    mat = bpy.data.materials.new("PH_" + asset)
    mat.use_nodes = True
    surface_material(mat, s["diff"], s["nor_dx"], arm=s["arm"])
    merged = bpy.data.meshes.new("PH_" + asset)
    bm = bmesh.new()
    for obj in new:
        if obj.type != "MESH":
            continue
        temp = obj.data.copy()
        temp.transform(obj.matrix_world)
        bm.from_mesh(temp)
        bpy.data.meshes.remove(temp)
    bm.to_mesh(merged)
    bm.free()
    merged.materials.clear()
    merged.materials.append(mat)
    for poly in merged.polygons:
        poly.material_index = 0
        poly.use_smooth = True
    for obj in new:
        bpy.data.objects.remove(obj, do_unlink=True)
    return merged


def look_at(obj, target):
    direction = Vector(target) - Vector(obj.location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def build_world(scene):
    """Dusk sky with the eclipse painted into it (preview only; in Unreal the sky card does this)."""
    world = bpy.data.worlds.new("St1_EclipseDusk")
    world.use_nodes = True
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs[0], out.inputs[0])
    coord = nt.nodes.new("ShaderNodeTexCoord")
    norm = nt.nodes.new("ShaderNodeVectorMath")
    norm.operation = "NORMALIZE"
    nt.links.new(coord.outputs["Generated"], norm.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(norm.outputs[0], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (0.30, 0.15, 0.09, 1)
    el[1].position, el[1].color = 1.0, (0.008, 0.012, 0.040, 1)
    for pos, col in ((0.04, (0.14, 0.09, 0.11, 1)), (0.12, (0.05, 0.06, 0.13, 1)), (0.40, (0.022, 0.032, 0.090, 1))):
        el.new(pos).color = col
    nt.links.new(sep.outputs["Z"], ramp.inputs[0])

    def math_node(op, a=None, b=None):
        node = nt.nodes.new("ShaderNodeMath")
        node.operation = op
        for k, value in enumerate((a, b)):
            if value is None:
                continue
            if isinstance(value, (int, float)):
                node.inputs[k].default_value = value
            else:
                nt.links.new(value, node.inputs[k])
        return node.outputs[0]

    def falloff(strength, beyond, width):
        return math_node("DIVIDE", strength, math_node("ADD", 1.0, math_node("POWER", math_node("DIVIDE", beyond, width), 2.0)))

    e_dir = (math.cos(math.radians(ECLIPSE_ELEVATION)), 0.0, math.sin(math.radians(ECLIPSE_ELEVATION)))
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = e_dir
    nt.links.new(norm.outputs[0], dot.inputs[0])
    theta = math_node("ARCCOSINE", math_node("MINIMUM", dot.outputs["Value"], 1.0))
    r0 = math.radians(ECLIPSE_DIAMETER / 2)
    beyond = math_node("MAXIMUM", math_node("SUBTRACT", theta, r0), 0.0)
    total = math_node("ADD", math_node("ADD", falloff(9.0, beyond, r0 * 0.07), falloff(1.1, beyond, r0 * 0.55)),
                      falloff(0.05, beyond, r0 * 4.0))                       # thin ring + corona + wide glow
    outside = math_node("GREATER_THAN", theta, r0)
    corona = nt.nodes.new("ShaderNodeVectorMath")
    corona.operation = "SCALE"
    corona.inputs[0].default_value = (0.73, 0.875, 1.0)
    nt.links.new(math_node("MULTIPLY", total, outside), corona.inputs[3])
    sky = nt.nodes.new("ShaderNodeVectorMath")                              # the black disc covers the sky
    sky.operation = "SCALE"
    nt.links.new(ramp.outputs[0], sky.inputs[0])
    nt.links.new(outside, sky.inputs[3])
    add = nt.nodes.new("ShaderNodeVectorMath")
    add.operation = "ADD"
    nt.links.new(sky.outputs[0], add.inputs[0])
    nt.links.new(corona.outputs[0], add.inputs[1])
    stars = nt.nodes.new("ShaderNodeTexVoronoi")
    stars.inputs["Scale"].default_value = 260.0
    nt.links.new(norm.outputs[0], stars.inputs["Vector"])
    star_on = math_node("MULTIPLY", math_node("LESS_THAN", stars.outputs["Distance"], 0.045),
                        math_node("MULTIPLY", outside, math_node("GREATER_THAN", sep.outputs["Z"], 0.12)))
    star_light = nt.nodes.new("ShaderNodeVectorMath")
    star_light.operation = "SCALE"
    nt.links.new(stars.outputs["Color"], star_light.inputs[0])
    nt.links.new(math_node("MULTIPLY", star_on, 0.9), star_light.inputs[3])
    add2 = nt.nodes.new("ShaderNodeVectorMath")
    add2.operation = "ADD"
    nt.links.new(add.outputs[0], add2.inputs[0])
    nt.links.new(star_light.outputs[0], add2.inputs[1])
    nt.links.new(add2.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0



def build_preview(layout_path):
    with open(layout_path, encoding="utf-8") as handle:
        data = json.load(handle)
    scene = bpy.context.scene
    stage = bpy.data.collections.new("Stage")
    scene.collection.children.link(stage)
    preview_materials()

    def place(mesh_data, entry, name):
        obj = bpy.data.objects.new(name, mesh_data)
        x, y, z = entry["location"]
        obj.location = (x / 100.0, -y / 100.0, z / 100.0)
        obj.rotation_euler = (0.0, 0.0, -math.radians(entry["yaw"]))
        obj.scale = entry["scale"]
        obj.visible_shadow = name != "SM_St1_Flame_i"
        stage.objects.link(obj)
        return obj

    for entry in data["pieces"]:
        place(bpy.data.objects[entry["mesh"]].data, entry, entry["mesh"] + "_i")
    prop_meshes = {}
    for entry in data["props"]:
        try:
            if entry["asset"] not in prop_meshes:
                prop_meshes[entry["asset"]] = import_prop(entry["asset"])
            place(prop_meshes[entry["asset"]], entry, "PH_" + entry["asset"])
        except Exception as error:        # the preview is still useful without a prop
            log(f"prop {entry['asset']} skipped: {error}")
    for entry in data["lights"]:
        lamp = bpy.data.lights.new(entry["name"], "POINT")
        lamp.energy = entry["blender_watts"]
        lamp.color = entry["color"]
        lamp.shadow_soft_size = 0.22
        lamp.use_shadow = entry["name"] == "Brazier"
        for attr, value in (("use_shadow_jitter", True), ("shadow_maximum_resolution", 0.03)):
            if hasattr(lamp, attr):
                setattr(lamp, attr, value)
        obj = bpy.data.objects.new(entry["name"], lamp)
        x, y, z = entry["location"]
        obj.location = (x / 100.0, -y / 100.0, z / 100.0)
        stage.objects.link(obj)

    for mat_name in MAT_NAMES:
        if mat_name in bpy.data.materials and mat_name not in ("St1_Fire",):
            bpy.data.materials[mat_name].use_backface_culling = True

    build_world(scene)
    el = math.radians(data["eclipse"]["elevation_deg"])
    sun = bpy.data.lights.new("EclipseLight", "SUN")
    sun.energy = SUN
    if hasattr(sun, "volume_factor"):
        sun.volume_factor = 0.1                       # keeps the haze from greying the black disc
    if hasattr(sun, "shadow_maximum_resolution"):
        sun.shadow_maximum_resolution = 0.03
    sun.color = (0.73, 0.875, 1.0)
    sun.angle = math.radians(2.0)
    sun_obj = bpy.data.objects.new("EclipseLight", sun)
    stage.objects.link(sun_obj)
    sun_obj.location = (20, 0, 40)
    look_at(sun_obj, Vector(sun_obj.location) - Vector((math.cos(el), 0.0, math.sin(el))))

    # EEVEE only: memory is tight on this PC and the GPU is shared with the Unreal Editor.
    scene.render.engine = "BLENDER_EEVEE"
    for attr, value in (("use_raytracing", True), ("ray_tracing_method", "SCREEN"), ("use_shadows", True),
                        ("taa_render_samples", SAMPLES), ("fast_gi_method", "GLOBAL_ILLUMINATION"),
                        ("use_fast_gi", True), ("fast_gi_distance", 12.0), ("shadow_ray_count", 2),
                        ("shadow_step_count", 6), ("light_threshold", 0.003), ("shadow_pool_size", "1024"),
                        ("volumetric_tile_size", "4"), ("volumetric_samples", 96), ("volumetric_end", 140.0),
                        ("use_volumetric_shadows", True), ("volumetric_shadow_samples", 16)):
        if hasattr(scene.eevee, attr):
            try:
                setattr(scene.eevee, attr, value)
            except Exception:
                pass
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.image_settings.file_format = "PNG"
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = EXPOSURE

    # a wide dark plain around the palace, so that no view looks into empty space (preview only)
    plain = bpy.data.meshes.new("PreviewPlain")
    plain.from_pydata([(-600, -600, -0.42), (600, -600, -0.42), (600, 600, -0.42), (-600, 600, -0.42)], [], [(0, 1, 2, 3)])
    plain_uv = plain.uv_layers.new(name="UVMap")
    for loop, uv in zip(plain_uv.data, ((-300, -300), (300, -300), (300, 300), (-300, 300))):
        loop.uv = uv
    plain_mat = bpy.data.materials.new("PreviewPlain")
    plain_mat.use_nodes = True
    plain_bsdf = plain_mat.node_tree.nodes.get("Principled BSDF")
    plain_bsdf.inputs["Base Color"].default_value = (0.115, 0.085, 0.060, 1.0)
    plain_bsdf.inputs["Roughness"].default_value = 0.95
    plain.materials.append(plain_mat)
    stage.objects.link(bpy.data.objects.new("PreviewPlain", plain))

    if HAZE > 0:
        # thin dusk haze in a box around the court (a world volume would hide the sky in EEVEE)
        haze_mat = bpy.data.materials.new("PreviewHaze")
        haze_mat.use_nodes = True
        hn = haze_mat.node_tree
        hn.nodes.clear()
        scatter = hn.nodes.new("ShaderNodeVolumeScatter")
        scatter.inputs["Color"].default_value = (0.62, 0.70, 0.90, 1.0)
        height = hn.nodes.new("ShaderNodeSeparateXYZ")            # densest at the ground, gone above the roofs
        hn.links.new(hn.nodes.new("ShaderNodeTexCoord").outputs["Object"], height.inputs[0])
        fall = hn.nodes.new("ShaderNodeMath")
        fall.operation = "MULTIPLY"
        fall.inputs[1].default_value = -1.0 / 7.0
        hn.links.new(height.outputs["Z"], fall.inputs[0])
        thin = hn.nodes.new("ShaderNodeMath")
        thin.operation = "EXPONENT"
        hn.links.new(fall.outputs[0], thin.inputs[0])
        dens = hn.nodes.new("ShaderNodeMath")
        dens.operation = "MULTIPLY"
        dens.inputs[1].default_value = HAZE * 1.6
        hn.links.new(thin.outputs[0], dens.inputs[0])
        hn.links.new(dens.outputs[0], scatter.inputs["Density"])
        scatter.inputs["Anisotropy"].default_value = 0.35
        hn.links.new(scatter.outputs[0], hn.nodes.new("ShaderNodeOutputMaterial").inputs["Volume"])
        box = Piece("PreviewHaze")
        box.box((-30, -45, -0.4), (110, 45, 45), WALL)
        haze_mesh = bpy.data.meshes.new("PreviewHaze")
        haze_mesh.from_pydata([tuple(v) for v in box.verts], [], [f[0] for f in box.faces])
        haze_mesh.materials.append(haze_mat)
        stage.objects.link(bpy.data.objects.new("PreviewHaze", haze_mesh))

    if BLOOM:
        try:                                          # glow around the fires and the corona
            tree = bpy.data.node_groups.new("St1_PreviewComp", "CompositorNodeTree")
            tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
            layers = tree.nodes.new("CompositorNodeRLayers")
            glare = tree.nodes.new("CompositorNodeGlare")
            group_out = tree.nodes.new("NodeGroupOutput")
            glare.inputs["Type"].default_value = "Bloom"
            glare.inputs["Threshold"].default_value = 2.5
            glare.inputs["Strength"].default_value = 0.3
            glare.inputs["Size"].default_value = 0.4
            tree.links.new(layers.outputs["Image"], glare.inputs["Image"])
            tree.links.new(glare.outputs["Image"], group_out.inputs[0])
            scene.compositing_node_group = tree
            log("bloom on")
        except Exception as error:
            log(f"no bloom: {error}")

    shots = [(name, CAMERAS[name], OUT_DIR) for name in VIEWS if name in CAMERAS]
    for k, word in enumerate(argv):                   # checks from other angles; these are not part of the stage
        if word == "--extra-view":
            parts = argv[k + 1].split(",")
            nums = [float(p) for p in parts[1:]]
            shots.append((parts[0], (nums[0:3], nums[3:6], nums[6]), arg_value("--extra-dir", OUT_DIR)))
    for name, (position, target, lens), folder in shots:
        cam_data = bpy.data.cameras.new(name)
        cam_data.lens = lens
        cam_data.clip_end = 2000.0
        cam = bpy.data.objects.new("Cam_" + name, cam_data)
        cam.location = position
        stage.objects.link(cam)
        look_at(cam, target)
        scene.camera = cam
        scene.render.filepath = os.path.join(folder, f"Preview_{name}.png")
        bpy.ops.render.render(write_still=True)
        log(f"rendered {scene.render.filepath}")


# ====================================================================== 7. the run
# Only when Blender runs this file itself. Another stage's kit script imports this file for its building
# blocks (Piece, Plane, the export, the texture helpers) and must not rebuild this stage by doing so.
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if not SKIP_TEXTURES:
        make_tile_field()
        make_tile_band()
        make_eclipse()
        make_flame_noise()
        log("tile textures written")
    elif not os.path.isfile(os.path.join(OUT_DIR, "T_St1_FlameNoise.png")):
        make_flame_noise()
        log("flame noise written (it was missing)")

    kit_collection = bpy.data.collections.new("Kit")
    bpy.context.scene.collection.children.link(kit_collection)
    mesh_table = {}
    for piece in build_kit():
        kit_obj, kit_extras = to_object(piece, kit_collection)
        info = mesh_info(piece, kit_obj)
        mesh_table[piece.name] = info
        size = [round((b - a) / 100.0, 2) for a, b in zip(info["bounds_cm"]["min"], info["bounds_cm"]["max"])]
        log(f"{piece.name}: {size[0]} x {size[1]} x {size[2]} m, {info['triangles']} tris, slots {', '.join(info['slots'])}")
        if not SKIP_EXPORT:
            export_fbx(kit_obj, kit_extras)
        kit_obj.hide_render = True
        for extra in kit_extras:
            extra.hide_render = True

    stage_layout = build_layout()
    unknown = sorted({p["mesh"] for p in stage_layout.pieces} - set(mesh_table))
    if unknown:
        raise RuntimeError("the layout uses meshes that are not in the kit: " + ", ".join(unknown))
    layout_file = write_layout(stage_layout, mesh_table)
    log(f"layout: {len(stage_layout.pieces)} pieces, {len(stage_layout.props)} props, {len(stage_layout.lights)} lights -> {layout_file}")

    if RENDER:
        build_preview(layout_file)


if __name__ == "__main__":
    main()
