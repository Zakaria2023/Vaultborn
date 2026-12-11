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
| — | *(none yet)* | | | | | | | | |

Categories: Locomotion · Traversal · Combat-Attack · Combat-Defense · HitReact · Death · Interaction · Cinematic.
