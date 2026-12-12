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

Categories: Locomotion · Traversal · Combat-Attack · Combat-Defense · HitReact · Death · Interaction · Cinematic.

---

## Required animation set (plan, 2026-12-12)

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
| Locomotion | Restless idle variations (fidget after 6 s) | MIX / MOCAP | Needed |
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
| Combat | Sword idle, light combo (4), heavy, launcher, air combo, parry, hit reacts, deaths | FAB (sword pack) / MOCAP | Needed (M3+) |
| Character | Ren facial cutscene animation | MetaHuman Animator / Live Link Face | Later |
