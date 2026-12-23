# Animation Registry

> Every animation used by gameplay is recorded here: where it came from, which skeleton it uses, whether it has root motion, and which system plays it.

## Conventions
- Prefixes: `AS_` Anim Sequence · `AM_` Montage · `BS_` Blend Space · `ABP_` Anim Blueprint · `PSD_` Pose Search Database · `CHT_` Chooser Table.
- **Root motion:** ON for actions whose movement is authored in the animation (vault, mantle, attacks, dodges). OFF for locomotion driven by the movement component (unless Motion Matching setup requires otherwise).
- Gameplay timing (hit windows, combo windows, cancel windows, invulnerability) is authored with AnimNotifyStates on the montage and listed in the *Notifies* column.
- Mixamo clips are imported as references/placeholders and retargeted to the project skeleton with IK Retargeter.

## Skeletons in project

| Skeleton | Source | Notes |
|---|---|---|
| `SK_Mannequin` (UE5 Manny/Quinn) | Epic template content (asset A-001) | Placeholder skeleton until our own character (M7). Our animations target this skeleton or are retargeted to it. |

The template animations (unarmed/pistol/rifle walk, jog, jump, death, hit react) came with A-001. They are **not registered yet** because nothing uses them; each gets a row when gameplay starts using it (M1).

## Registry

| ID | Asset | Category | Source | Skeleton | Root motion | Loop | Used by | Notifies | Status |
|---|---|---|---|---|---|---|---|---|---|
| AN-001 | `MM_Dash` (`/Game/Characters/Mannequins/Anims/Unarmed/Jump/`) | Combat-Defense | Epic template (A-001) | SK_Mannequin | Yes in asset; **ignored** (D-014) | No | `AVBCharacter::TryDodge` (forward dodges only), played at ~1.9x to last 0.5 s | — | Placeholder |
| AN-002 | `MM_WallJump` (same folder) | Traversal | Epic template (A-001) | SK_Mannequin | No | No | `AVBCharacter::Input_JumpStarted` after `TryWallJump` | — | Placeholder |
| AN-003 | `AS_Neutral_Traversal_Vault_1_0_run_F_Lfoot` / `_stand_` (`/Game/Vaultborn/Animations/GASP/`) | Traversal | Game Animation Sample (A-005), retargeted | SK_Mannequin | Yes in asset; **ignored** (D-014), the path is built from it (D-015) | No | Movement component `VaultRunAnim` / `VaultStandAnim` | — | In use (autopilot-tested) |
| AN-004 | `AS_Neutral_Traversal_Mantle_1_0_run_F_Lfoot` / `_stand_` | Traversal | A-005 | SK_Mannequin | as AN-003 | No | `MantleRunAnim` / `MantleStandAnim` (climb onto, up to 150 cm) | — | In use (autopilot-tested) |
| AN-005 | `AS_Neutral_Traversal_Climb_Start_2_5_run_F_Lfoot` / `_stand_` | Traversal | A-005 | SK_Mannequin | as AN-003 | No | `HighMantleRunAnim` / `HighMantleStandAnim` (climb onto, above 150 cm) | — | In use (autopilot-tested) |
| AN-006 | `AS_Neutral_Traversal_Catch_Cliff_high_stand` | Traversal | A-005 | SK_Mannequin | as AN-003 | No | `LedgeGrabAnim` (0.98 to 1.10 s, then held as the hang pose) and `ClimbUpAnim` (1.10 to 2.5 s) | — | In use; hang idle / shimmy clips still missing |
| AN-007 | `AS_Neutral_Stand_Idle_Loop`, `AS_Neutral_Walk_Loop_F`, `AS_Neutral_Run_Loop_F`, `AS_Neutral_Sprint_Loop_F` | Locomotion | A-005 | SK_Mannequin | Yes in asset; ignored | Yes | `BS_VB_Locomotion` (speed 0 / 230 / 600 / 850, rates 1.12 / 1.18 / 1.20) in `ABP_VB_Hero`. The sprint loop also plays during the wall run and the run up a wall (`WallRunAnim`, `WallClimbAnim`) | — | In use (autopilot-tested); about 10 % foot slide left to tune |
| AN-008 | `AS_Neutral_Walk/Run/Sprint_Loop_F_L_20` / `_R_20`, `AS_Neutral_Sprint_Start_F_Lfoot`, `AS_Neutral_Sprint_Stop_F_Lfoot`, `AS_Neutral_Run_Stop_F_Lfoot` | Locomotion | A-005 | SK_Mannequin | Yes in asset | Mixed | **Not used yet** (lean into turns, sprint start / stop) | — | Imported |
| AN-009 | `AS_Neutral_Jump_*` (start run / stand, fall loop, land light / roll), `AS_Neutral_Traversal_Hurdle_1_0_run_F_Lfoot` | Locomotion / Traversal | A-005 | SK_Mannequin | Yes in asset | Mixed | **Not used yet** (milestone P7c) | — | Imported |

**All GASP clips:** after import, `Tools/Unreal/import_gasp_anims.py` bakes the IK helper bones (`ik_foot_l/r`, `ik_hand_gun/l/r`) from the real feet and hands (D-017). Any new retargeted clip must go through that script, or the foot-IK Control Rig pins the feet.

Categories: Locomotion · Traversal · Combat-Attack · Combat-Defense · HitReact · Death · Interaction · Cinematic.

---

## Required animation set (plan, 2026-12-12; sword rows added 2026-12-23)

What the game needs, where each animation comes from, and where we stand. Sources:
- **GASP**: Epic's Game Animation Sample. Downloaded 2026-12-12; 14 clips imported to `/Game/Vaultborn/Animations/GASP`.
- **TPL**: the UE template mannequin animations, already in the project.
- **MIX**: Mixamo (free, needs the user's Adobe login).
- **FAB**: a paid Fab animation pack, if needed.
- **MOCAP**: the user films themselves and converts the video to animation with an AI motion-capture app (fully original).

Animations from existing games (Prince of Persia, Devil May Cry, …) are **never** used, not even as a "temporary" stand-in.

| Group | Animation | Source | Status |
|---|---|---|---|
| Locomotion | Idle, walk, jog/run, sprint, starts/stops/pivots | TPL now; GASP motion matching (P7) | TPL in use |
| Locomotion | Still, composed idle with small variations (the hero is cold and calm since `CHARACTER_DESIGN.md` v2.0; no fidgeting) | MIX / MOCAP | Needed |
| Air | Jump start (stand/run), fall loop, land (light, heavy, roll) | GASP (imported) | Imported, not wired |
| Air | Double jump (Ember Step) | MIX ("flip"/"double jump") / FAB | Needed |
| Dodge | Forward dash | TPL `MM_Dash` (AN-001) | **In use** |
| Dodge | Back hop, side dodges | MIX / FAB | Needed |
| Vault | Vault running / standing | GASP (imported) | Imported, wiring paused (D-015) |
| Vault | Hurdle (low wall, running) | GASP (imported) | Imported |
| Climb onto | ~1 m running / standing | GASP Mantle (imported) | Imported, wiring paused |
| Climb onto | ~2.5 m running / standing (also used for run-up-wall) | GASP Climb (imported) | Imported, wiring paused |
| Ledge | Catch a high edge → hang pose → climb up | GASP Catch Cliff (imported) | Imported, wiring paused |
| Ledge | Hang idle loop, shimmy left/right, corner in/out | MIX (Hanging Idle, Braced Hang Shimmy) / FAB | **Needed** (user download) |
| Ledge | Jump up / sideways / back from hang, drop | MIX / FAB | Needed |
| Wall run | Wall run left / right loop, entry, exit | FAB / MOCAP (Mixamo has no good wall run) | **Needed**; interim: run cycle + procedural lean |
| Wall jump | Kick off the wall | TPL `MM_WallJump` (AN-002) | **In use** |
| Free climb | Climb up/down/left/right loops, climb-to-ledge | MIX (Freehang Climb, climbing set) / FAB | Needed |
| Slide | Slide start / loop / end | MIX / FAB | Needed |
| Balance | Beam walk, wobble | MIX / FAB | Needed |
| Swing | Pole swing, hook swing | FAB / MOCAP | Needed |
| Sword handling | **Grip pose** for the right hand (fingers closed around the grip) | Computed by `Tools/Unreal/setup_eclipse_fang.py`, stored in `DA_EclipseFang`, applied by `UVBAnimInstance` (D-024). Not a clip | **In use** (2026-12-23, autopilot-tested) |
| Sword handling | **Left hand resting on the scabbard** while he stands or walks with the sword at the hip | Computed by `Tools/Unreal/setup_eclipse_fang.py` (where the hand sits, its fingers), stored in `DA_EclipseFang`, applied by `UVBAnimInstance` with the engine's two-bone arm solver (D-024). Not a clip | **In use** (2026-12-23, autopilot-tested). The hand lets go for any run, jump, climb, dodge and when the sword is drawn |
| Sword handling | Draw from the hip scabbard, sheathe; quick-draw cut | FAB (katana / sabre pack) / MIX / MOCAP | **Needed**: today the sword changes place at once (`UVBWeaponComponent`) |
| Sword handling | Awaken and seal (the 1.2 s change of form: raise the blade, brace, settle); draw from the back and return for the awakened form | FAB (greatsword pack) / MOCAP | **Needed**: today the hero stands still while the sword changes |
| Combat | Sealed form: sword idle, light combo (4), heavy, launcher, air combo, parry and counter | FAB (one-handed sword / katana pack) / MOCAP | Needed (combat track) |
| Combat | Awakened form: heavy two-handed set (idle, combo, charged cut, slam) | FAB (greatsword pack) / MOCAP | Needed (combat track) |
| Combat | The four abilities: Crescent Rift, Phantom Step, Eclipse Cut, Abyss Awakening | Designed with the user first; then FAB / MOCAP | Needed (combat track) |
| Combat | Hit reacts, deaths (hero and enemies) | FAB / MIX | Needed (combat track) |
| Character | Kael facial cutscene animation | MetaHuman Animator / Live Link Face | Later |
