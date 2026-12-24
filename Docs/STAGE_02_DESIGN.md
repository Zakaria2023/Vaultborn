# Stage 02 — "Beneath the Eclipse"

> Status: **received, not started.** Recorded 2026-12-23 from the user's document `Stage_02_Beneath_the_Eclipse.pdf` (17 pages, given 2026-12-22).
> This file keeps the requirements so nothing is lost. Nothing in it is built.
> The document's own note applies: *the new lore, enemy names, boss and next-stage title are proposals*; the user decides.

## Why it cannot start yet

Stage 02 is written as an extension of a finished Stage 01. It reuses "the Stage 01 damage, lock-on, combo, stagger and enemy systems", its saves and its underground gate. Today the project has:

| Stage 02 needs | State on 2026-12-23 |
|---|---|
| Traversal (wall run, wall jump, ledge grab, climb, vault) | **Exists**, tested in the parkour gym. Slide and moving platforms do not exist. |
| The sword with two forms and form switching | **Exists** (`CHARACTER_DESIGN.md` §7). No attacks. |
| Combat: damage, lock-on, combos, stagger | Nothing |
| Enemies and their AI | Nothing |
| HUD (form, energy, objective, boss health), subtitles | Nothing |
| Checkpoints, saving | Nothing |
| A Stage 01 level | Nothing (only the grey test gym) |
| The "Stage 01 document" it refers to | Received 2026-12-24: `STAGE_01_DESIGN.md` |

Order of work is in `DEVELOPMENT_ROADMAP.md`.

## Story

- The hero is **Kael**; the kingdom is **Vareth**. He carries the awakened Eclipse Fang.
- Vareth was built above a prison. Kael's father used the Eclipse to save his dying son; the ritual bound part of the imprisoned power to Kael and destroyed Vareth.
- An unknown voice speaks to Kael and may be manipulating him.
- Lines: Voice: "You call it a curse. Your father called it mercy." Kael: "Then I will finish what he could not."

## Shape of the stage

Target length **18 to 22 minutes**. Look: subterranean Gothic and Persian-inspired, modular; cold teal light, amber torches, restrained crimson. Readability rules: **pale worn stone marks walls that can be run on; teal lamps mark safe landings.**

| Minutes | Chapter | What happens |
|---|---|---|
| 00–02 | **The Descent** | Gate, a damaged stairway, a short ledge route. Introduces form switching. Warm torches. The player has control within 20 seconds. |
| 02–05 | **The Drowned Crypt** | Shallow flooded tombs. Two Forsaken and a Drowned Revenant. Teaches awakened heavy attacks and energy management. A mural. |
| 05–09 | **The Abyss Crossing** | Sprint jump, left wall run, wall jump, right wall run, ledge grab, climb, vault, slide, a moving bridge. Recovery platforms after a fall. |
| 09–12 | **The Eclipse Engine** | Puzzle: rotate two rings to align a beam, then a sword pulse on a receiver. Fight: Chain Warden and Veil Oracle. A memory of Kael as a child. |
| 12–15 | **The Prison Approach** | A vertical shaft: alternating wall runs, ledges, a timed lift. A Crystal Stalker. The last checkpoint. |
| 15–19 | **The Bound Colossus** | Boss fight (below). |
| 19–20 | **The Fractured Truth** | A short, skippable cinematic. The passage to the Ashen Citadel. Saves "Stage 02 complete" and unlocks Stage 03. |

## Enemies

| Name | Look | How it fights |
|---|---|---|
| Forsaken | (from Stage 01; not described in this document) | |
| Drowned Revenant | Waterlogged humanoid with a cracked bronze mask | |
| Crystal Stalker | Low, four-legged, covered in mineral plates | |
| Chain Warden | Tall armoured jailer | Its guard is broken by heavy attacks |
| Veil Oracle | Floating masked caster with a broken halo | Its casting must be interrupted |

## Boss — the Bound Colossus

About 5 m tall. Black stone armour, rusted chains, a crimson core.

| Phase | Health | Behaviour |
|---|---|---|
| 1 | 100–70 % | Chain sweeps, an overhead slam |
| 2 | 70–35 % | One chain breaks; shockwaves; delayed strikes |
| 3 | 35–0 % | The core opens. A wall-run jump is an **optional** way to reach it; a ground-only route must stay possible |

## Build instructions given in the document (for when it starts)

- Extend the existing project; keep Stage 01 saves and systems working. Start from the Stage 01 underground gate.
- First a grey blockout of all seven chapters with encounter gates, checkpoints, recovery volumes, the puzzle state and the boss arena.
- Measure what the hero can actually do (jump length, wall-run length, grab height) and build the routes to those numbers.
- Reuse the traversal component and the Stage 01 combat systems; do not duplicate them.
- Sequencer for the cinematic, audio, HUD (form state, energy, objective, boss health), subtitles.
- Keep `STAGE_02_DESIGN.md` (this file), `STAGE_02_ASSETS.md`, `STAGE_02_TEST_PLAN.md` and the development log up to date. The last two files are created when the stage starts.
- Ask before purchases, external downloads, destructive changes or operations outside the project. Never invent APIs; never claim unverified assets are complete.
- The document ends with an acceptance checklist; it is copied into `STAGE_02_TEST_PLAN.md` when the stage starts.

## Open questions for the user

1. The Stage 01 document was never received. Please send it.
2. On 2026-12-23 a message "This is the rest of the stages" arrived without any file attached. Please send those documents again.
3. The older story in `GAME_DESIGN_DOCUMENT.md` (Ren, the city of Aurelith, the six Seals) no longer matches. It is rewritten once all stage documents are in, so it is done once.
