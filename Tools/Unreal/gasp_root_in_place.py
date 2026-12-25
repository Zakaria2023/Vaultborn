"""Vaultborn - every converted Game Animation Sample clip plays in place.

The game moves the hero itself (decision D-014): a clip only shows his body, its root's travel is taken out. The
engine does that for a clip only when the clip's own "Enable Root Motion" switch is on. The import copies that
switch from the sample's recording, and one recording has it off there (the landing roll, found 2026-12-25 in a
picture strip: he shot seven metres ahead of his own capsule and snapped back when the roll ended).

This script switches it on for every clip in Content/Vaultborn/Animations/GASP that has it off, and says which.
import_gasp_anims.py now does the same at import, so this is only needed for clips imported before that.

    Tools\\Run\\run_cmdlet_py.ps1 -Script <this file> -Log vb_gasp_root.log
"""

import unreal

DEST = "/Game/Vaultborn/Animations/GASP"


def log(msg):
    unreal.log(f"[VBRoot] {msg}")


def main():
    changed = 0
    paths = unreal.EditorAssetLibrary.list_assets(DEST, recursive=False, include_folder=False)
    for path in sorted(paths):
        anim = unreal.load_asset(path.split(".")[0])
        if not isinstance(anim, unreal.AnimSequence):
            continue
        if anim.get_editor_property("enable_root_motion"):
            continue
        anim.set_editor_property("enable_root_motion", True)
        unreal.EditorAssetLibrary.save_loaded_asset(anim, False)
        changed += 1
        log(f"{anim.get_name()}: root motion was off, now on (plays in place)")
    log(f"done: {changed} clip(s) changed of {len(paths)} assets")


main()
