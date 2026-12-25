"""Vaultborn - how does the Game Animation Sample's retargeter place hips, root and feet? (read-only study)

Runs INSIDE the Game Animation Sample project, headless; nothing is saved there:

    Tools\\Run\\run_cmdlet_py.ps1 -Project "<GameAnimationSample.uproject>" -Script <this file> -Log vb_retarget_probe.log

Why: the loops exported on 2026-12 do not close. In the converted jog loop the hips are back where they started
after 2.5 s (as seen from the root) but the feet are 41 cm further back, and the root travels 1291 cm where the
recording travels 1250. The retargeter scales the hips' travel by the size of our mannequin and the root follows
the hips, while the feet are put where the recording has them. This script prints the retargeter's steps and
their settings, converts the jog loop once as it is and once with the hips kept at the recording's place over the
ground, and prints for each how far apart the two ends of the loop are. The better setting then goes into
gasp_export_anims.py.
"""

import unreal

ANIM_ROOT = "/Game/Characters/UEFN_Mannequin/Animations"
SOURCE_MESH = "/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin"
TARGET_MESH = "/Game/Characters/UE5_Mannequins/Meshes/SKM_Manny_Simple"
RETARGETER = "/Game/Characters/UE5_Mannequins/Rigs/RTG_UEFN_to_UE5_Mannequin"
CLIP = "Run/M_Neutral_Run_Loop_F"

lib = unreal.AnimationLibrary
compose = unreal.MathLibrary.compose_transforms


def log(msg):
    unreal.log(f"[VBProbe] {msg}")


def at(anim, chain, t):
    pose = None
    for bone in chain:
        local = lib.get_bone_pose_for_time(anim, bone, t, False)
        pose = local if pose is None else compose(local, pose)
    return pose.translation


def seam(anim, label):
    length = anim.get_play_length()
    keys = lib.get_num_keys(anim)
    root0 = lib.get_bone_pose_for_time(anim, "root", 0.0, False).translation
    root1 = lib.get_bone_pose_for_time(anim, "root", length, False).translation
    text = f"{label}: {length:.4f} s, {keys} keys, the root travels {root1.y - root0.y:+.2f} / {root1.x - root0.x:+.2f} cm"
    for name, chain in (("hips", ["pelvis"]), ("left ankle", ["pelvis", "thigh_l", "calf_l", "foot_l"]),
                        ("right ankle", ["pelvis", "thigh_r", "calf_r", "foot_r"])):
        a, b = at(anim, chain, 0.0), at(anim, chain, length)
        text += f"; {name} end - start {b.x - a.x:+.2f} {b.y - a.y:+.2f} {b.z - a.z:+.2f}"
    log(text)


def stance(anim, label):
    """How far each ankle moves over the ground while it is down (within 1.5 cm of its lowest), as a share of the
    way the root travels meanwhile: the sliding the converted clip has in itself."""
    keys = lib.get_num_keys(anim)
    text = f"{label}: while an ankle is down it moves"
    for name, chain in (("left", ["pelvis", "thigh_l", "calf_l", "foot_l"]), ("right", ["pelvis", "thigh_r", "calf_r", "foot_r"])):
        rows = []
        for k in range(keys):
            root = lib.get_bone_pose_for_frame(anim, "root", k, False).translation
            pose = None
            for bone in chain:
                local = lib.get_bone_pose_for_frame(anim, bone, k, False)
                pose = local if pose is None else compose(local, pose)
            rows.append((root.x + pose.translation.x, root.y + pose.translation.y, pose.translation.z, root.x, root.y))
        low = min(r[2] for r in rows)
        moved = covered = 0.0
        net = 0.0
        for a, b in zip(rows, rows[1:]):
            if a[2] < low + 1.5 and b[2] < low + 1.5:
                moved += ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
                net += b[1] - a[1]
                covered += ((b[3] - a[3]) ** 2 + (b[4] - a[4]) ** 2) ** 0.5
        text += f" {name}: {moved:.1f} cm ({net:+.1f} along the way) while the root covers {covered:.0f} cm = {100.0 * moved / max(covered, 1.0):.1f} %;"
    log(text)


def describe(settings, depth=0):
    """Every plain value of a settings struct, one line each (nested structs and lists shortened)."""
    out = []
    for key in dir(settings):
        if key.startswith("_"):
            continue
        try:
            value = settings.get_editor_property(key)
        except Exception:
            continue
        if callable(value):
            continue
        out.append(f"{key}={value}")
    return out


def retarget(tag):
    data = unreal.EditorAssetLibrary.find_asset_data(f"{ANIM_ROOT}/{CLIP}")
    inputs = unreal.IKRetargetBatchOperationInputs()
    inputs.assets_to_retarget = [data]
    inputs.source_mesh = unreal.load_asset(SOURCE_MESH)
    inputs.target_mesh = unreal.load_asset(TARGET_MESH)
    inputs.ik_retarget_asset = unreal.load_asset(RETARGETER)
    inputs.target_path = f"/Game/VaultbornProbe_{tag}"
    inputs.include_referenced_assets = False
    inputs.overwrite_existing_files = True
    results = unreal.IKRetargetBatchOperation.run_batch_retarget(inputs)
    for item in results:
        anim = item.get_asset()
        if isinstance(anim, unreal.AnimSequence):
            return anim
    return None


def main():
    source = unreal.load_asset(f"{ANIM_ROOT}/{CLIP}")
    seam(source, "the recording itself (their mannequin)")

    retargeter = unreal.load_asset(RETARGETER)
    controller = unreal.IKRetargeterController.get_controller(retargeter)
    count = controller.get_num_retarget_ops()
    log(f"{RETARGETER}: {count} steps")
    pelvis_ops = []
    for index in range(count):
        op = controller.get_op_controller(index)
        kind = type(op).__name__ if op else "None"
        enabled = controller.get_retarget_op_enabled(index)
        log(f"  step {index}: {kind}, {'on' if enabled else 'OFF'}")
        if op is None or not hasattr(op, "get_settings"):
            continue
        settings = op.get_settings()
        for line in describe(settings):
            if len(line) < 300:
                log(f"      {line}")
        if isinstance(op, unreal.IKRetargetPelvisMotionController):
            pelvis_ops.append(op)
        if hasattr(settings, "chains_to_retarget") or "chain" in kind.lower():
            try:
                for chain in settings.get_editor_property("chain_settings") or []:
                    log("      chain: " + ", ".join(describe(chain))[:600])
            except Exception as error:
                log(f"      (chains not readable: {error})")

    as_is = retarget("AsIs")
    if as_is:
        seam(as_is, "converted as the sample's retargeter is")
        stance(as_is, "converted as the sample's retargeter is")
    stance(source, "the recording itself")
    # Without the step that puts the feet where the recording has them (the hips and the root are scaled to our
    # mannequin's size, the feet were not): the feet then follow the scaled legs.
    blend = [i for i in range(count) if isinstance(controller.get_op_controller(i), unreal.IKRetargetBlendToSourceController)]
    for i in blend:
        controller.set_retarget_op_enabled(i, False)
    scaled = retarget("FeetScaled")
    if scaled:
        seam(scaled, "converted without 'blend to source' (feet follow the scaled legs)")
        stance(scaled, "converted without 'blend to source'")
    plant = [i for i in range(count) if isinstance(controller.get_op_controller(i), unreal.IKRetargetSpeedPlantingController)]
    for i in plant:
        controller.set_retarget_op_enabled(i, False)
    bare = retarget("FeetScaledNoPlant")
    if bare:
        seam(bare, "the same, and without 'speed planting'")
        stance(bare, "the same, and without 'speed planting'")
    for i in blend + plant:
        controller.set_retarget_op_enabled(i, True)
    log("done")
    return
    # The hips kept over the ground where the recording has them (their height still scaled to our legs).
    op = pelvis_ops[0]
    settings = op.get_settings()
    before = (settings.get_editor_property("blend_to_source_translation"),
              settings.get_editor_property("blend_to_source_translation_weights"))
    settings.set_editor_property("blend_to_source_translation", 1.0)
    settings.set_editor_property("blend_to_source_translation_weights", unreal.Vector(1.0, 1.0, 0.0))
    op.set_settings(settings)
    kept = retarget("HipsKept")
    if kept:
        seam(kept, "converted with the hips kept at the recording's place over the ground")
    # Back as it was (the asset is not saved either way).
    settings.set_editor_property("blend_to_source_translation", before[0])
    settings.set_editor_property("blend_to_source_translation_weights", before[1])
    op.set_settings(settings)
    log("done")


main()
