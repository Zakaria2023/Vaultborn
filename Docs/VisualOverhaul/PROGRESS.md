# Visual Overhaul: progress

The working file of the brief of 2026-12-25, "Complete visual, animation and gameplay overhaul"
(word for word: `Docs/Source/Brief_Complete_Overhaul.txt`). **A new session reads this file first.**

Rules the brief sets, in short: no purchases, no pushes to GitHub, no change of the repository's visibility, no
deleting; the closed coat stays as the fallback; one Unreal at a time; never go round the memory guard; never call
something finished or professional that was not seen working in the running game.

Last updated: 2026-12-25, about 01:50.

---

## Where it stands

| | |
|---|---|
| Current milestone | **1** (the open coat in movement), with milestone 0's baselines still partly owed |
| Blocked right now | **Game tests cannot start: too little free memory.** A game test needs about 8.8 GB of free memory (it takes about 7 GB, and the guard keeps 1.5 GB for your other programs). Between 01:35 and 01:50 only 7.7 to 8.3 GB were free. Nothing is broken; the tests are waiting. |
| What you can do | Close what you do not need (Chrome, ChatGPT, Steam, Snipping Tool: together about 4 GB), then tell Claude "run the tests". |
| Next step | See "Next" at the bottom. |

---

## Milestone 0: inspect, verify, baselines

**Checked against the project as it is on disk (not only against the documents):**

- Git: branch `main`; the last pushed commit is `b52186b`. Everything after it is local only.
- The hero wears `SKM_Ren_OutfitOpen` through `DA_Ren_Look`; the closed coat `SKM_Ren_Outfit` is untouched beside it (D-037).
- The test pilot's modes in `Source/Vaultborn/Character/VBCharacter.cpp` are the twelve the brief lists (1 course, 2 wall run, 3 run up a wall, 4 dodge, 5 sprint with foot slide, 6 look, 7 weapon, 8 hair, 9 level views, 10 preset sweep, 11 run to the goal, 12 wall run in the stage).
- Maps: `L_FallenKingdom` (the launcher's), `L_LookRoom`, `L_ParkourGym`, `L_Stage01`.
- Animations in the project: 27 clips from Epic's Game Animation Sample, one blend space, the template's mannequin clips. No sword, combat or wall-run clip exists (`ANIMATION_REGISTRY.md`).
- Launcher `PlayVaultborn.bat`: 1920x1080, 67 % render scale, 30 frames a second, map `L_FallenKingdom`.

**This PC, read today:**

| | |
|---|---|
| Processor | Intel Core i7-12650HX, 14 cores, 20 threads |
| Graphics card | NVIDIA GeForce RTX 4050 Laptop, 6 GB; 65 degrees with nothing running |
| Memory | 15.7 GB installed; with your other programs open 3.6 to 4.5 GB of it free |
| Screen | 1920x1080 at 144 Hz |
| Disks | C: 18 GB free, D: 21 GB free |

**Baselines:**

| Baseline | State | Where |
|---|---|---|
| Hero in the look room, eight views, open coat as first built | **have it** (1280x720) | `Before/LookRoom/` |
| What the hero is made of (read from the game) | **have it**: outfit 115,297 triangles, 462 bones, 0 cloth assets, ten materials | development log, 2026-12-25 |
| Sprint, with foot slide and how far the tails swing | **owed** (memory) | |
| Course (vault, climb, hang), wall run, weapon | **owed** (memory) | |
| Stage 1: twelve views with frames per second | have yesterday's (`GRAPHICS_AUDIT.md` §2: 30 held evenly, 45 did not); a fresh run is **owed** (memory) | |
| Graphics card heat and throttling | have yesterday's (`GRAPHICS_AUDIT.md` §2.4) | |

Commands for the owed tests, each run by itself and guarded:
`powershell -ExecutionPolicy Bypass -File Tools\Run\run_auto_safe.ps1 -Mode <n> -Marker "<text>" -WaitFreeGB 8.8 -WaitMinutes 30 -Tries 1`
with mode 5 and marker `sprint test phase done`; mode 1 and `screenshot VBAuto_ClimbUp`; mode 7 and `weapon test done`;
mode 2 and `screenshot VBAuto_WallRun`; mode 6, `screenshot VBAuto_Look_HandBack` and `-Map /Game/Vaultborn/Maps/L_LookRoom`.

---

## Milestone 1: the open coat in movement, and its deformation problems

The brief's list (section 2.2), one by one:

| Problem | State | What was done / what is owed |
|---|---|---|
| Rear of the coat clings below the belt | **fixed in Blender; in the game: owed** | The tails followed the hollow of his lower back and then his seat. They now fall like a string pulled taut from the seam over the seat to the hem. Pictures: `Before/Blender_Stand_Seat.png`, `After/M1_Coat/Blender_Stand_Seat.png` |
| Seam ridges across the upper arms | **fixed in Blender; in the game: owed** | The armhole seam was a ring square to the arm, which becomes a line across the upper arm when the arm hangs. It now lies in a tailor's armhole plane: over the tip of the shoulder and down into the armpit. `Before/` and `After/M1_Coat/Blender_Stand_Shoulder.png` |
| Unnatural folds on the boots' insteps | **fixed in Blender; in the game: owed** | The boot's foot was a hull of long thin triangles fanning from the ankle; shaped, they showed as pleats. It is now remeshed in faces of one size (0.7 cm) first. The step of the sole is a clean bevel. `Before/` and `After/M1_Coat/Blender_Boots.png` |
| Uniform leather texture | open | milestone 3 |
| No silver embroidery along the edges | open | milestone 3 |
| Shoulder and armpit deformation | checked in Blender (arms down, arms up); **in the game in movement: owed** | |
| Clipping in sprint and climb | **owed** (memory) | sprint and course tests |
| Scabbard against the coat tails | **owed** (memory); known gap: the tails are only kept off the legs and the floor, not off the scabbard (D-030) | weapon test, then a blocker for the scabbard |

Files changed so far: `Tools/Blender/build_ren_outfit.py` (`taut`, the tails' profile, `even_mesh`, the boots, the armhole seam, the picture `Stand_Seat`), `Art/Characters/Ren/OutfitOpen/` (rebuilt), and after the import `Content/Vaultborn/Characters/Ren/OutfitOpen/`.

---

## Milestones 2 to 11: not started

| # | Milestone | What it needs first |
|---|---|---|
| 2 | Face, skin, eyes, hair, idle life | The younger face needs the rebuild run with about 24 GB free (`TODO.md`, "Now" item 3: only possible with VS Code closed, so it is your run). Blinking and eye movement: face control curves, no new asset. |
| 3 | Garment UVs, baked maps, embroidery, cloth | Nothing: can start. Plan: a second UV set (one atlas for the outfit), maps baked in Blender (occlusion, edge wear, seams and stitching, silver-thread embroidery), a garment material on top of the tiling leather. |
| 4 | Locomotion: sprint start and stop, turns, jump, fall, landing | The clips are imported and unused (`ANIMATION_REGISTRY.md` AN-008, AN-009). |
| 5 | Full-body wall run, parkour | **No wall-run clip exists in the project.** Foot and hand placement by IK can be built; the body pose needs a clip or a hand-made pose. |
| 6 | Sword draw, sheathe, change of form | **No sword clip exists.** A source is needed (to be listed with licences before anything is fetched). |
| 7 | Combat C1, parry, counter | Logic can be built and tested with labelled stand-in animation; real attack clips need a source. |
| 8 | Chapter 1 visuals | A decision on professional architecture (`GRAPHICS_AUDIT.md` §4): the 39 generated pieces cannot reach the look by themselves. |
| 9 | Rain, water, collision | Niagara rain can be built here. |
| 10 | Profiling, optimization | Runs through every milestone; needs game tests, so memory. |
| 11 | Architecture for later combat styles | After C1. |

---

## Known limits, said plainly

- The outfit is generated by a script. It follows the sheet's design; it is not a garment made by a clothing artist.
- No picture of the hero **in movement** with the open coat exists yet.
- Every game test depends on free memory on this PC; with VS Code, Chrome and the other programs open it is a coin toss.
- Animations for the sword, combat and wall run do not exist in the project. Nothing has been downloaded or bought for them.

---

## Next

1. The corrected coat (seat, armhole seams, boots) is **imported** (01:46: bind pose 462 bones, largest gap 0.000 cm; 16 chains; ten slots; "done"). Its look test in the game: needs 8.8 GB free.
2. The owed movement tests (sprint, course, weapon, wall run) as the baseline, before any change to the tails' physics.
3. From their pictures: clipping, the scabbard against the tails. Then milestone 3 (garment UVs and baked maps), which needs no game test to start.
