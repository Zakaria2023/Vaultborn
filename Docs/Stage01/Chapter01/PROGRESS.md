# Stage 01, Chapter 01 "The Return": progress

The working file of the brief of 2026-12-26 (word for word: `Docs/Source/Brief_Stage01_Chapter01.txt`) and of its
update of the same day, `Docs/Source/Brief_Stage01_Parkour_Direction.txt`.
**A new session reads this file first.**

Words used here, as the brief asks:
**implemented** (written) · **compiled** · **tested** (a test ran and measured it) · **seen** (looked at in pictures
from the running game) · **failed** · **blocked** · **not started**.

Last updated: 2026-12-26.

---

## Where it stands

| | |
|---|---|
| Current milestone | **1** done except the full-quality pictures (memory). Next: the movement correction of the brief's section 13, then milestone 2 |
| Blocked right now | Full-quality pictures of the stage: the game needs about 9 GB of free memory, 6 to 7 GB are free |
| What you can do | Close programs you do not need (browser tabs, extra editor windows) until about 9 GB are free. Everything else goes on without it |

## Milestones

| # | Milestone | State |
|---|---|---|
| 1 | Inspect the map, baseline pictures, movement checked in the real map | Inspected. Baseline pictures: low-memory mode only (`Before/Lean/`, 12 views); full quality **blocked** (memory). Movement: route and wall run **tested**, both passed. Report: `Reports/M1_baseline_and_audit.md` |
| 2 | Playable route: collisions, traversal, checkpoints | not started |
| 3 | Gothic architecture, bridge, skyline | not started |
| 4 | Materials, wetness, light, rain, fog, fire | not started |
| 5 | Opening scene, story events, tutorials, gate | not started |
| 6 | Sound | not started |
| 7 | Optimise, test, evidence, fixes | not started |

**The update on parkour (2026-12-26)** changes milestone 2: parkour is to carry the chapter from its first minutes.
The route of today (one vault, one jump, an optional wall run, 22.4 s) is called insufficient. Milestone 2 builds
three connected sequences instead: 1 "The Fallen Barricade" (sprint, vault, jump, run on), 2 "The Collapsing Bridge"
(sprint jump, a ledge to catch, climb up, wall run along standing masonry, wall jump, landing), 3 "The Guardian Wall"
(climb broken architecture, a raised route, a jump across a damaged part, a controlled landing, the gates). A
forgiving main route with ways to recover, harder shortcuts as an option, nothing that looks like an obstacle
course, still about two minutes. Left and right wall runs are both to be tested, the real duration recorded, and
consecutive frames of each sequence saved. This replaces the first brief's line that advanced parkour belongs to
Chapter 03 only.

Section 13 of the brief (turns and stops answer too slowly) is treated as its own step before milestone 2, because
the route's gaps and heights are to be sized from the measured movement.

## Standing facts

- Map: `L_FallenKingdom`, built by script from `Art/Environment/FallenKingdom/fallen_kingdom_layout.json`
  (`Tools/Blender/build_fallen_kingdom_kit.py` writes it and the meshes, `Tools/Unreal/build_fallen_kingdom.py`
  builds the level). The level is rebuilt from data, so the "recoverable checkpoint before major map changes" is
  git itself: the state before this brief is commit `2708c3e`.
- Tests: `Tools\Run\run_auto_safe.ps1` (see its header). Without drawing: `-NoPictures`. Low-memory pictures: `-Lean`.
- Every commit is pushed to GitHub right after it is made (your instruction of 2026-12-25).
- The repository is public. It already holds Epic's MetaHuman, mannequin and Game Animation Sample files, by your
  choice of 2026-12-25. This brief says restricted source assets must not be redistributed through it: from now on
  nothing further of that kind is added; what is already there is your decision to keep or remove.

## Open questions for you

None that stop the work.
