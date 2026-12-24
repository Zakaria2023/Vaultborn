# Campaign and combat — the user's two large documents

> Status: **received 2026-12-24, recorded, nothing in them is built.**
> This file is an index: what each document contains and where its full text is. The full wording is in the text copies in `Docs/Source/` (in git); the PDFs with their pictures are in the same folder (not in git, 73 MB together).
> Both documents call their names, lore and numbers proposals and their pictures art direction, not assets.

## 1. "The Eclipse Saga — Campaign design bible, Stages 03–20"

Source: `The_Eclipse_Saga_Stages_03-20.pdf` (41 pages). Text: `Docs/Source/The_Eclipse_Saga_Stages_03-20.txt`.

Eighteen more stages of about 20 minutes each (360 minutes), continuing *The Fallen Kingdom* (Stage 01, `STAGE_01_DESIGN.md`) and *Beneath the Eclipse* (Stage 02, `STAGE_02_DESIGN.md`). Each stage ends with a boss and one permanent reward, which is taught safely at the start of the next stage. Stage 03's pages show the pattern (Claude has read these and the campaign list so far, not all eighteen stages): arrival and a story beat, a first fight, a traversal section, a local mechanism, a mixed section, a three-phase boss with a way to win from the ground, the reward.

| Stage | Name | Reward after its boss | Kind |
|---|---|---|---|
| 03 | Ashen Citadel | Ember Step | Traversal |
| 04 | Glasswood | Prism Guard | Combat |
| 05 | Drowned Harbor | Spectral Tether | Traversal |
| 06 | Stormspire | Thunder Fang | Combat |
| 07 | Bone Desert | Sand Veil | Traversal |
| 08 | Mirror Sanctum | Echo Blade | Combat |
| 09 | Iron Crucible | Gravemark | Traversal |
| 10 | Frozen Necropolis | Frostbind | Combat |
| 11 | Crimson Gardens | Bloodroot Leap | Traversal |
| 12 | Skybreak Ruins | Wind Mantle | Traversal |
| 13 | Clockwork Archive | Stillpoint | Utility |
| 14 | Sunken Dominion | Tidewalk | Traversal |
| 15 | The Masked Court | Phantom Counter | Combat |
| 16 | Obsidian Bastion | Rift Anchor | Traversal |
| 17 | Eclipse Battlefield | Solar Rend | Combat |
| 18 | Inverted City | Gravity Shift | Traversal |
| 19 | Throne of Dawn | Dawn Aegis | Combat |
| 20 | Heart of the Eclipse | Eclipse Sovereign | Hybrid (postgame mastery) |

For each stage the document gives its story and place, a minute-by-minute sequence, its enemies and boss, and how its reward works. Read the stage's pages in the text copy before starting it.

## 2. "The Eclipse Saga — Combat, powers and the twenty-stage campaign" (Game design, Vol. 02)

Source: `Eclipse_Saga_Combat_and_Campaign.pdf` (34 pages). Text: `Docs/Source/Eclipse_Saga_Combat_and_Campaign.txt`.

It calls itself **the combat and progression revision** for the whole game, and asks to keep the existing stage names, saves, story flags and working controller.

| Pages | Content |
|---|---|
| 2 | Player controls (table below) |
| 3 | Melee kit A, **Open Hand**: fighting without a weapon, available from the first fight |
| 4 | Melee kit B, **Eclipse Fang, reforged**: the sealed form and the awakened form (after the Hollow Guardian), a signature combo |
| 5 | Arsenal: throwing stars, a chain and a hammer |
| 6 | Transformation: a "devil form" called **Cinder Crown**, after Stage 06 |
| 7 | Movement: parkour and powered flight |
| 8 | Sanctuary: **The Lantern Exchange**, Sera's workshop, after Stage 02 |
| 9–11 | Price lists in **Crowns** (the in-game currency) and an economy plan: 29 purchases, 7 styles |
| 12 | Campaign index |
| 13–32 | The twenty stages, one page each (Stage 01's page: first encounter, route and mechanism, the boss, the reward, an optional challenge) |
| 33–34 | Its build instructions in twelve steps |

### Controls it proposes

| Action | Keys | Note |
|---|---|---|
| Move / sprint | WASD / Shift | Space jumps or pulls up |
| Attack | Left / right mouse | Light strings; hold Heavy to launch |
| Defence | Q / Ctrl | Guard or dodge; time either just before contact |
| Kit / form | 1 / 2 / X | Kit A or B; X folds or unfolds Eclipse Fang |
| Throw / recall | R / F | One star, or call all stars home |
| Style | Alt + Light | The equipped discipline |
| Traverse | E | Rings, panels, veils, gravity disks |
| Power | C | Context: clock, anchor, recall |
| Devil / shield | V / Q+C | Cinder Crown, or Dawn Aegis |
| Flight | G / Space / Ctrl | Take off or land; rise; descend |
| Target | Middle mouse | Lock on; wheel changes target |

### Its build order (shortened)

1. Work inside the existing project; record what can really be inspected.
2. Build a small test court (a guard, a ranged enemy, a target that can be launched, one wall, an altar receiver) and implement **Open Hand first**. Prove the court can be cleared without the sword. Then add the sword.
3. Keep melee kits, the active style, ranged charges, devil form and traversal as separate state; abilities are data.
4. Extend the parkour controller from measured numbers.
5. Add powers one at a time, in reward order.
6. First delivery: compiled, with a repeatable court test and a list of missing animations.
7–9. The shop as data, its room and menus, safe migration of saves.
10–11. Assemble each chapter; test the whole campaign.
12. Ask before purchases, downloads or destructive changes; list what is missing; "implement the smallest playable milestone now and report measured results."

## 3. Where the documents differ from each other and from the project today

| Topic | Stage documents (01, 02, 03–20) | Combat Vol. 02 | Project today |
|---|---|---|---|
| First fights | With the sword (light and heavy sword attacks) | With empty hands first; the sword is one of two kits | No combat |
| Sword form key | Not fixed | **X** | **F** changes form, **R** draws |
| R and F | Not fixed | Throw and recall stars | Draw sword, change form |
| Dodge | Not fixed | Q or Ctrl (guard or dodge) | Ctrl dodges |
| Rewards of stages 04, 06, 08, 12 | Prism Guard, Thunder Fang, Echo Blade, Wind Mantle | Renamed and changed: Prism Stars, Cinder Crown arcs, Echo Strike, Nightwing (glide) | — |
| Slow walk | — | Alt is "Style" | Left Alt is slow walk |

**Not decided.** Vol. 02 says it is the revision, so Claude's reading is that it leads on combat, controls and rewards, and the stage documents lead on places, story and enemies. The user confirms or corrects this (`STAGE_01_DESIGN.md` §6).

## 4. What this means for the order of work

- Nothing here changes the next step: Stage 01's places come first (`STAGE_01_DESIGN.md` §5).
- Combat starts with a small test court, as Vol. 02 asks. It needs attack animations the project does not have (unarmed and sword).
- Stages 02 to 20 each need Stage 01's systems (combat, enemies, saving). They are far away; their documents are kept so nothing is lost.
