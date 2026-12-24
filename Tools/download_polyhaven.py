"""Download the Poly Haven assets used by Vaultborn (the stages' surfaces, props and sky, and the hero's clothes).

Everything on polyhaven.com is CC0 (public domain): free for any use, no account, no attribution
required. The authors are still listed in the manifest as a courtesy.

Run it with the engine's Python (standard library only, nothing to install):

    "D:/work/UE_5.9/Engine/Binaries/ThirdParty/Python3/3.13/Win64/python.exe" -I -X utf8 Tools/download_polyhaven.py
    ... Tools/download_polyhaven.py --dry-run     (only show what would be downloaded)

What it does
  * asks https://api.polyhaven.com for the file list of every asset in ASSETS;
  * downloads the 2K files from https://dl.polyhaven.org into
        Art/Environment/PolyHaven/Textures/<asset id>/      tiling surface textures
        Art/Environment/PolyHaven/Models/<asset id>/        models (FBX) with a textures/ folder
        Art/Environment/PolyHaven/HDRIs/<asset id>/         photographed skies (one 4K .hdr file each)
        Art/Characters/Ren/PolyHaven/<asset id>/            cloth and leather for the hero's outfit
  * skips every file that is already there with the right size, so it can be run again at any time;
  * refuses to start if the whole set would be larger than CAP_MB;
  * writes Art/Environment/PolyHaven/MANIFEST.md (what, where from, licence, files, sizes).

Texture maps taken per surface (JPG, 2K):
    diff     base colour (sRGB)
    nor_dx   normal map in the DirectX convention = what Unreal expects (green channel down)
    arm      packed: R = ambient occlusion, G = roughness, B = metallic (linear, not sRGB)
    disp     height / displacement (linear)
"""

import hashlib
import json
import os
import sys
import urllib.request

API = "https://api.polyhaven.com"
FILE_HOST = "https://dl.polyhaven.org/"
USER_AGENT = "polyhaven-asset-fetcher/1.0"      # generic on purpose: no personal data is sent
CAP_MB = 450
RES = "2k"
SKY_RES = "4k"                                  # a sky is seen all round: 2K would be a blur

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_DIR = os.path.join(PROJECT_DIR, "Art", "Environment", "PolyHaven")
CLOTH_DIR = os.path.join(PROJECT_DIR, "Art", "Characters", "Ren", "PolyHaven")
MANIFEST = os.path.join(ENV_DIR, "MANIFEST.md")

# (API key of the map, file format)
TEXTURE_MAPS = [("Diffuse", "jpg"), ("nor_dx", "jpg"), ("arm", "jpg"), ("Displacement", "jpg")]
# Models: the FBX plus these maps as JPG/PNG (the FBX itself points at EXR files we do not need).
MODEL_MAPS = [("Diffuse", "jpg"), ("nor_dx", "jpg"), ("arm", "jpg"), ("emissive", "jpg"), ("opacity", "png")]

# (asset id, group, what it is used for)
ASSETS = [
    # ---- Stage 1 surfaces
    ("sandstone_blocks_08", "texture", "Clean sandstone ashlar: main palace wall (St1_Wall)"),
    ("large_sandstone_blocks_01", "texture", "Large weathered sandstone blocks: old or ruined wall parts (St1_Wall alternative)"),
    ("sandstone_blocks_05", "texture", "Rough coursed sandstone: parapets, ruins (St1_Wall alternative)"),
    ("plastered_wall", "texture", "Plain light plaster: columns, arch surrounds, cornices (St1_Trim)"),
    ("beige_wall_001", "texture", "Smooth beige stucco: alternative for trim and niches"),
    ("marble_01", "texture", "Polished beige stone slabs: court floor around the pool (St1_Floor)"),
    ("floor_tiles_06", "texture", "Grey and white chequered marble: accent floor (gate threshold)"),
    ("stone_tiles_02", "texture", "Grey flagstones: outer paving, stairs (St1_Paving)"),
    ("sand_01", "texture", "Sand: ground outside the walls, drifts in the corners"),
    ("rock_face_03", "texture", "Brown rock face: cliffs behind the palace"),
    ("weathered_planks", "texture", "Dark aged planks: gate door leaves, beams (St1_Wood)"),
    ("rust_coarse_01", "texture", "Dark rusted metal that reads as old bronze: braziers, studs, lattice (St1_Metal)"),
    # ---- Stage 1 models
    ("boulder_01", "model", "Boulder (about 1.3 x 1.8 x 1.0 m): rubble, cliff foot"),
    ("namaqualand_boulder_02", "model", "Flat desert boulder (about 2.5 x 1.2 x 0.9 m)"),
    ("antique_ceramic_vase_01", "model", "Antique ceramic vase (44 cm tall)"),
    ("ceramic_vase_02", "model", "Ceramic vase (31 cm tall)"),
    ("brass_vase_03", "model", "Brass vase (20 cm tall; scale up for a floor urn)"),
    ("planter_pot_clay", "model", "Clay planter pot (27 cm wide)"),
    ("brass_diya_lantern", "model", "Brass oil lantern (38 cm tall)"),
    # ---- Stage 1 "The Fallen Kingdom": a Gothic city at midnight in the rain
    ("medieval_blocks_03", "texture", "Large grey ashlar blocks: the city's walls, gatehouse, towers (FK_Wall)"),
    ("rock_wall_08", "texture", "Dark rough coursed stone: bridge piers, wall foot, buttresses (FK_Rough)"),
    ("cobblestone_floor_08", "texture", "Grey cobbles: the bridge deck and the streets (FK_Cobble)"),
    ("patterned_slate_tiles", "texture", "Black slate slabs: the court before the gates (FK_Slate)"),
    ("roof_slates_03", "texture", "Grey roof slates: spires and roofs (FK_Roof)"),
    ("velour_velvet", "texture", "Red velvet: the kingdom's banners and market cloth (FK_Banner)"),
    ("medieval_wood", "texture", "Dark studded planks: the gate's doors (FK_Door)"),
    ("kloppenheim_07_puresky", "hdri", "Night sky, the moon behind broken cloud: the sky and the sky's light"),
    # ---- hero outfit
    ("brown_leather", "cloth", "Fine-grained dark leather; tint it to black in the material (coat, boots, gloves)"),
    ("denim_fabric_06", "cloth", "Dark navy woven cloth (coat lining, trousers)"),
]

GROUP_DIR = {
    "texture": lambda aid: os.path.join(ENV_DIR, "Textures", aid),
    "model": lambda aid: os.path.join(ENV_DIR, "Models", aid),
    "hdri": lambda aid: os.path.join(ENV_DIR, "HDRIs", aid),
    "cloth": lambda aid: os.path.join(CLOTH_DIR, aid),
}


def http_get(url, timeout=120):
    if not (url.startswith(API + "/") or url.startswith(FILE_HOST)):
        raise RuntimeError("refusing to fetch from an unexpected host: " + url)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def api(path):
    return json.loads(http_get(API + path).decode("utf-8"))


def md5_of(path):
    digest = hashlib.md5()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def plan_asset(asset_id, group):
    """Returns (info, [ {url, dest, size, md5} ]) for one asset."""
    files = api("/files/" + asset_id)
    info = api("/info/" + asset_id)
    out_dir = GROUP_DIR[group](asset_id)
    wanted = []

    def add(entry, dest_dir):
        name = entry["url"].rsplit("/", 1)[-1]
        wanted.append({"url": entry["url"], "dest": os.path.join(dest_dir, name),
                       "size": int(entry["size"]), "md5": entry.get("md5")})

    if group == "hdri":
        add(files["hdri"][SKY_RES]["hdr"], out_dir)
    elif group == "model":
        add(files["fbx"][RES]["fbx"], out_dir)
        for key, fmt in MODEL_MAPS:
            entry = files.get(key, {}).get(RES, {}).get(fmt)
            if entry:
                add(entry, os.path.join(out_dir, "textures"))
    else:
        for key, fmt in TEXTURE_MAPS:
            entry = files.get(key, {}).get(RES, {}).get(fmt)
            if entry:
                add(entry, out_dir)
            else:
                print(f"  note: {asset_id} has no {key} map as {fmt}")
    return info, wanted


def download(item):
    os.makedirs(os.path.dirname(item["dest"]), exist_ok=True)
    data = http_get(item["url"], timeout=300)
    if len(data) != item["size"]:
        raise RuntimeError(f"size mismatch for {item['url']}: got {len(data)}, expected {item['size']}")
    if item["md5"] and hashlib.md5(data).hexdigest() != item["md5"]:
        raise RuntimeError(f"checksum mismatch for {item['url']}")
    part = item["dest"] + ".part"
    with open(part, "wb") as handle:
        handle.write(data)
    os.replace(part, item["dest"])


def rel(path):
    return os.path.relpath(path, PROJECT_DIR).replace("\\", "/")


def write_manifest(planned):
    total = 0
    lines = [
        "# Poly Haven assets in this project",
        "",
        "Source: https://polyhaven.com (files from dl.polyhaven.org). Licence of every asset: **CC0 1.0**",
        "(public domain: free for any use, also commercial, no attribution required).",
        "Downloaded by `Tools/download_polyhaven.py`; run it again to restore missing files.",
        "",
        "Texture maps (2K JPG): `diff` base colour (sRGB) | `nor_dx` normal map, DirectX convention, as Unreal",
        "expects | `arm` packed AO (R), roughness (G), metallic (B), linear | `disp` height, linear.",
        "Skies (`HDRIs/`): one 4K Radiance `.hdr` file, the whole sky in one picture.",
        "",
        "| Asset id | What it is / use | Page | Licence | Author | Folder | Files | Size |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for asset_id, group, use, info, items in planned:
        size = sum(os.path.getsize(i["dest"]) for i in items if os.path.exists(i["dest"]))
        total += size
        authors = ", ".join(sorted((info.get("authors") or {}).keys())) or "Poly Haven"
        names = ", ".join(os.path.basename(i["dest"]) for i in items)
        lines.append(f"| `{asset_id}` | {use} | https://polyhaven.com/a/{asset_id} | CC0 | {authors} | "
                     f"`{rel(GROUP_DIR[group](asset_id))}/` | {names} | {size / 1e6:.1f} MB |")
    lines += ["", f"**Total: {total / 1e6:.1f} MB in {sum(len(p[4]) for p in planned)} files "
                  f"({len(planned)} assets).**", ""]
    os.makedirs(ENV_DIR, exist_ok=True)
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))
    return total


def main():
    dry_run = "--dry-run" in sys.argv
    planned = []
    for asset_id, group, use in ASSETS:
        info, items = plan_asset(asset_id, group)
        planned.append((asset_id, group, use, info, items))
        print(f"{asset_id}: {len(items)} files, {sum(i['size'] for i in items) / 1e6:.1f} MB")

    total = sum(i["size"] for p in planned for i in p[4])
    print(f"whole set: {total / 1e6:.1f} MB (limit {CAP_MB} MB)")
    if total > CAP_MB * 1024 * 1024:
        raise SystemExit("the set is larger than the limit; remove assets from ASSETS")
    if dry_run:
        return

    fetched = skipped = 0
    for asset_id, _group, _use, _info, items in planned:
        for item in items:
            dest = item["dest"]
            if os.path.exists(dest) and os.path.getsize(dest) == item["size"] and (
                    not item["md5"] or md5_of(dest) == item["md5"]):
                skipped += 1
                continue
            print(f"  downloading {rel(dest)} ({item['size'] / 1e6:.1f} MB)")
            download(item)
            fetched += 1
    on_disk = write_manifest(planned)
    print(f"done: {fetched} downloaded, {skipped} already present, {on_disk / 1e6:.1f} MB on disk")
    print(f"manifest: {rel(MANIFEST)}")


if __name__ == "__main__":
    main()
