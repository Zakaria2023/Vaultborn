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
| Current milestone | **1** done. **Section 13** (turns and stops) done. **Milestone 2 in progress** (see "Milestone 2, as it stands" below) |
| Blocked right now | Nothing |
| Memory | Full-quality pictures of the stage need about 7 GB for the game plus a reserve: with 11 to 12 GB free (the evening of 2026-12-26) they run. With 6 to 7 GB free they do not; then only the low-memory picture mode runs |

## Milestones

| # | Milestone | State |
|---|---|---|
| 1 | Inspect the map, baseline pictures, movement checked in the real map | **Done.** Baseline pictures: 12 views in the low-memory mode (`Before/Lean/`) and the same 12 at full quality (`Before/Full/`, 1920x1080 at 67 % internal resolution, 30 fps held). Movement: route and wall run **tested**, both passed. Report: `Reports/M1_baseline_and_audit.md` |
| 13 | The brief's section 13: turns and stops answer faster | **Done: implemented, compiled, tested, seen in stills.** Sprint quarter turn 184 to 195 cm (target 150 to 220), sprint turn back 0.67 to 0.73 s (target 0.6 to 0.8), sprint braking 100 to 101 cm (target 80 to 120). 20 of 20 cases within their limits at 60 and at 30 steps a second; seven regression tests passed. Not judged: how it feels at full speed (that needs you at the keyboard). Report: `Reports/S13_turns_and_stops.md`, pictures: `After/S13_Responsiveness/` |
| 2 | Playable route: collisions, traversal, checkpoints | **In progress.** Implemented and compiled: the three sequences, five checkpoints, fall recovery with a fade, the save file, the test pilot's three routes. Tested without pictures at 60 steps a second: all three routes reach the goal. Not yet: 30 steps a second, pictures, video, the resume test, the older tests on the new level, the report |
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

Section 13 of the brief (turns and stops answer too slowly) was treated as its own step before milestone 2, because
the route's gaps and heights are to be sized from the measured movement. It is done (see the table).

## Milestone 2, as it stands (2026-12-26, late evening)

The route (Unreal centimetres along the bridge, X): barricade 3320 and the hole of span 2 at 3830 to 4170
(sequence 1); break A 6770 to 7630 with a bed 2.2 m under its far edge, break B 8220 to 9240 with a wall still
standing on each side (sequence 2); the Guardian Wall 9600 to 9840, climbed by the pier's block (1.75 m), the
wall's broken end (3.85 m) and the walk (6 m), with a breach over the gate and the drop or the stair into the court
(sequence 3). Checkpoints at X 150, 6200, 7900, 10360, 11020. A fall below Z -700 fades the picture and puts him
back at the last checkpoint; the checkpoint is saved (`-VBNewGame` on the command line starts from the beginning).

The test pilot (`vb.Debug.AutoRun 17`, `vb.Debug.RouteVariant 0|1|2`) runs three ways through it:

| Route | What it does | Result at 60 steps a second, no pictures |
|---|---|---|
| A, the main way | vault, jump, sprint jump at break A with the hands catching the far edge, hang, climb up, wall run on the right, wall jump, three climbs, jump over the breach, the 6 m drop with a roll | reached the goal in 24.3 s, no fall |
| B, the advanced way | wall run on the LEFT across break A (1.10 s, 9.2 m), wall run on the right to its end | reached the goal in 23.6 s, no fall |
| C, the forgiving way | falls at both breaks and is put back, a jump that falls short onto the bed and the climb back, the breach on foot, the stair | reached the goal in 30.9 s with its two planned falls |

Measured on the way: a sprint jump carries him 7.0 to 7.1 m, a jump at a jog 5.0 m.

Faults found and fixed while testing (all in this commit):
- The running vault did not begin at the barricade: he ran into it and stopped (this was already so in milestone 1).
  Cause: the search for the top of an obstacle used one thin line, which fell into the joint between two stones.
  It now tries again a hand's width to each side.
- The hang was refused at a ragged broken edge. He now hangs up to 16 cm further out where the wall is uneven.
- A wall run that began at the outer limit of its reach ended in the same frame. It is now kept a little further
  out than it may begin.

**Known and open:**
- (Fixed in the next commit.) The level build did not import a mesh again when its file had changed, so three
  changed meshes were in the Art files but not in the game. Now the kit script writes a mark of each mesh's content
  into the layout file, the level script imports a mesh again when its mark differs from the one it was imported
  with (`fallen_kingdom_imported.json`), and the kit script leaves the file of an unchanged mesh alone. With the
  real meshes in the game all three routes passed again (24.3 s, 23.6 s, 31.2 s). The stair down from the wall
  (three steps of 1.5 m, 2 m deep) is taken as two drops of 3 m with ordinary landings: he gains speed in the air
  and skips every other step.
- In the hang the wrists measure 23 to 27 cm below the edge. Not yet looked at in a picture.
- Nothing of milestone 2 has been seen in pictures yet.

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
