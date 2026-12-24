# Development Roadmap

> Status: **Draft v0.3** (re-planned around the user's master directive; character and sword brief and Stage 2 added 2026-12-23). Last updated: 2026-12-23.
> A milestone is complete only when every acceptance criterion has been **tested in the editor or the standalone game**. After each milestone: build, check for errors, test, update the docs, and report what is done and what remains.

## Phases (user directive §10) and where we stand

| Phase | Goal | Status |
|---|---|---|
| P1 | Art direction and world design | **Draft written**: `ART_DIRECTION.md`. Waiting for user confirmation. |
| P2 | Protagonist character specification | **Rewritten 2026-12-23** from the user's brief: `CHARACTER_DESIGN.md` v2.0 (Kael, the Exiled Heir; sword Eclipse Fang). A few proposals in it wait for the user's yes or no (scars, coat cut, armour placement). |
| P3 | Environment asset requirements and modular architecture | **Draft written**: `ART_DIRECTION.md` §4–6. |
| P4 | Basic character movement | **Mostly done** (M1 below): run, hold-to-sprint, walk, jump, coyote time, dodge, speed-matched GASP locomotion. Remaining: double jump, GASP landings, sprint start/stop clips, tune the last ~10 % foot slide, feel play-test. |
| P5 | Wall running and wall jumping | **Mechanics done**; body lean and run cycle done for the wall run and the run up a wall (autopilot-tested 2026-12-19). Remaining: wall-to-wall, per-foot wall IK, camera mode. |
| P6 | Climbing and ledges | **Mechanics done**: grab, hang, shimmy, climb up, drop, run up a wall. Remaining: free climb, corners, ledge jumps, slide, balance. |
| P7 | Parkour animations and camera | **P7a done** (autopilot-tested, waiting for the user's play-test): 27 GASP clips, clip-driven vault / climb onto / grab / climb up. Next: P7c jumps and landings, camera modes. |
| P8 | Traversal test environment | Gothic gray-box gym exists. To rebuild as a Persian-kit gray-box gym with multiple routes. |
| P9 | Final visual assets | Hero's body and face in game (our own MetaHuman); **sword Eclipse Fang in game** (2026-12-23); **costume, second version, in game** (2026-12-23, modelled by script on his body, tested in movement); **Stage 1 level, first version** (2026-12-23, Poly Haven scans on our own kit). Both need polish; Fab assets stay possible as an upgrade. |
| P10 | Polish, optimise, test | 60 FPS at 1080p High on the dev laptop; scalability menu. |
| C1–C3 | Combat track (old M3/M4/M6): sword combo, enemy AI, advanced combat | **Not started.** Now the main blocker for everything story-related: the sword's two forms, the four abilities and all of Stage 2 need it. |
| S1, S2… | Story stages (levels with enemies, bosses, cutscenes) | **The user's Stage 1 document arrived on 2026-12-24** (`STAGE_01_DESIGN.md`): "The Fallen Kingdom", a rainy Gothic city at midnight in seven chapters. It is not built; the plan is in that file, §5, and starts with chapter 1 as a real place. The stages after it: `STAGE_02_DESIGN.md`, `CAMPAIGN_AND_COMBAT_DESIGN.md`. Built before the document arrived, and not what it describes: a level `L_Stage01` ("Forecourt of the Eclipse Gate", 2026-12-23): the place and a parkour route, no enemies or story yet; built before its design document arrived. Stage 2 design received (`STAGE_02_DESIGN.md`), not started. Stage 1 and the later stages: documents not received yet. |

## Next milestones (small and verifiable)

| # | Milestone | Done when | You (user) |
|---|---|---|---|
| P7a — **done 2026-12-19, play-test pending** | Traversal animations: vault, climb onto (1 m and 2.5 m), grab ledge with hang pose, climb up, using the imported GASP clips (D-015) | Each move plays its animation with hands on the ledge, no visible teleport or wall clipping; autopilot screenshots + your play-test | Play-test with `PlayVaultborn.bat` and say what looks wrong |
| P7b — **lean + run cycle done 2026-12-19** | Wall-run presentation: body lean, run cycle (wall run and run up a wall). Still open: per-foot wall IK, wall-run camera mode | Wall run reads clearly from the camera; the wall never blocks the view | Play-test |
| P7c | Jump and landing animations from GASP (start, fall, light/heavy/roll landing) | No floaty jumps; a hard landing after high falls | Play-test |
| P6a | Hang animations from Mixamo (hang idle, shimmy, climb) | Hanging and shimmying are animated | Download the Mixamo clips (TODO.md) |
| P5a | Wall-to-wall jumps and wall-run exits | Chain wall run → jump → wall run in a corridor | Play-test |
| P4a | Double jump (Ember Step), as a toggle until Seals exist | Second jump in the air with its own animation | Play-test |
| P6b | Slide under obstacles, beam balance | Both work in the gym | Play-test |
| P8a | Persian-kit gray-box: Blender blockout kit (A, G, T kits) + new traversal gym with multiple routes and a hidden area | Every move has a test spot; routes measured to GDD §13 | Play-test |
| P2a — **dropped 2026-12-19** | Costume proxy blockout (Blender) | Built once; the user judged generated clothing ugly. The look now comes from real assets (P9a, P9b) | — |
| P9a — **first version in game 2026-12-19, not finished** | The hero's MetaHuman (face and body): white hair, light skin | Body replaces the stand-in in game: **done** (D-021, look test passed). Foil look of the white hair: **fixed 2026-12-23** (D-023). Swept-back hair `S_SlickBack` and steel-blue eyes: **in game 2026-12-23** (set by the look script, look test passed). Sprint and course tests with the new hero: passed 2026-12-23. Still to do before this counts as complete: rebuild for the new brief (hair and eye colour as part of the MetaHuman, height), scars. | Run the rebuild's last stage once with VS Code closed (it needs about 24 GB of memory: `TODO.md`, "Now" item 3) |
| P9b — **second version in game 2026-12-23, not finished** | The hero's costume (long black coat with blue lining, shirt, trousers, gloves, boots, silver armour: `CHARACTER_DESIGN.md` §4–§5), then Chaos Cloth for the coat | He wears the designed costume instead of the shirt and shorts: **done** for coat with standing collar, shirt band, arm plates and forearm guard, trousers, boots, gloves and belts (`SKM_Ren_Outfit`, D-025; look, weapon, sprint and course tests passed 2026-12-23). The tails swing since 2026-12-24 (strips of bones, D-030; sprint, course, look and weapon tests passed). Silver embroidery since 2026-12-24 (eclipse mark on the back, chest mark, hem band). Still to do: a close look at it in climb and wall run; looser coat body; real cloth; ornament on the armour | Say what looks wrong |
| W1 — **done 2026-12-23** | Sword **Eclipse Fang**: sealed and awakened models, scabbard, ribbons, materials, carried at hip / back, drawn to the hand, timed change of form with glow, light and a shell of light (D-022) | Weapon test `vb.Debug.AutoRun 7` passes and its pictures look right: **done** (four rounds). Not played by hand | Play-test: **R** draws, **F** changes form. Say what looks wrong |
| W2 — **partly done** (grip pose and left hand on the scabbard, 2026-12-23) | Sword handling: right-hand grip pose, left hand on the scabbard, draw / sheathe / awaken / seal animations wired to the weapon component; ribbon as cloth (it flows as a bending chain since 2026-12-23); Niagara particles for the change of form | The hero visibly draws, sheathes and transforms the sword; the hand closes around the grip | Animations need a source (`ANIMATION_REGISTRY.md`): a Fab sword pack, or record yourself |
| C1 | First combat: light combo in the sealed form, hit detection, a training dummy with health, dodge invulnerability | Hit the dummy with a 3 to 4 hit combo; damage numbers match the weapon's form | Play-test; sword animation pack |
| C2 | Awakened form move set and the four abilities (Crescent Rift, Phantom Step, Eclipse Cut, Abyss Awakening), an energy resource | Each ability designed with you first, then built and tested one by one | Decide what each ability does |
| C3 | First enemy with AI, hero health and death, a minimal HUD (health, energy, form) | A fight that can be won and lost | Play-test |
| S2 | Stage 2 "Beneath the Eclipse" (`STAGE_02_DESIGN.md`): seven chapters, new enemies, a three-phase boss | Starts only after C1–C3, a save system and a Stage 1 level exist; built chapter by chapter | Send the Stage 1 document and the rest of the stage documents; world assets from Fab |

---

## M0 — Environment & project setup

**Done (2026-12-11)**
- [x] Codename decided (Vaultborn).
- [x] Project skeleton written by hand from the UE 5.9 Third Person C++ template's own files: `Vaultborn.uproject`, module + targets, `Config/`. Plugins enabled: EnhancedInput, PoseSearch, Chooser, AnimationWarping, MotionWarping, ControlRig, FullBodyIK, ModelingToolsEditorMode.
- [x] Placeholder content copied exactly as the new-project wizard does (mannequins, level prototyping kit).
- [x] Build rules validated by Unreal Build Tool.
- [x] Git + Git LFS initialised, first commit.

**Remaining (optional)**
- Set `UE-LocalDataCachePath` to D: (needs approval).

**Acceptance criteria**
- [x] Project builds from the command line (Development Editor, Win64) with no errors (2026-12-11, MSVC 14.44.35230, SDK 10.0.26100).
- [x] Editor opens the project (2026-12-11: engine initialised in 203 s, first-launch shaders compiled, no errors in log).
- [x] Git repository initialised; LFS tracks binary assets; `Binaries/Intermediate/Saved/DDC` ignored.
- [ ] DDC confirmed to be writing to D:.

---

## M1 — Movement foundation (first gameplay milestone)

**Goal:** the character feels good to control *before* any parkour or combat exists. Everything later builds on this.

**Scope**
- C++ classes: player character, player controller, custom movement component (no custom modes yet, just the class in place), anim instance base, game mode.
- Enhanced Input: move, look, jump, sprint, walk toggle, dodge (movement only); keyboard/mouse **and** gamepad.
- Camera: spring arm with tuned lag, collision, field of view; sprint camera feedback.
- Locomotion animation: evaluate Epic's Game Animation Sample (Motion Matching). Fallback: state machine + Blend Space.
- **Movement gym map** (gray-box): measured blocks and markings for jump heights, gaps, stairs, slopes, so level design metrics can be recorded.
- Debug: on-screen speed/state display behind a console variable.

**Progress (2026-12-11)**
- [x] `AVBCharacter`, `AVBPlayerController`, `UVBCharacterMovementComponent`, `UVBInputConfig`, `AVBGameMode` written and compiled (0 errors, 0 warnings in our code).
- [x] Default input built in C++ (keyboard/mouse + gamepad), no editor setup needed.
- [x] Sprint (toggle, auto-off), slow walk, jump with coyote time + jump buffer, ground dodge (eased dash, cooldown, buffered), sprint FOV, `vb.Debug.Movement 1` overlay.
- [x] Gothic kit imported (collision: complex-as-simple); `L_ParkourGym` built by `Tools/Unreal/build_parkour_gym.py` (course, night lighting, labels) and set as the startup map.
- [ ] Play-test and tune. The dodge has **no animation yet** (the character glides): placeholder until M3.
- [ ] Anim instance base class and Motion Matching evaluation: still to do.

**Acceptance criteria**
- [ ] Character starts/stops/turns responsively with both keyboard and gamepad.
- [ ] Sprint, walk, jump and dodge work and can be chained.
- [ ] No foot sliding visible at walk/run/sprint speeds in normal play.
- [ ] Camera never clips through gym walls during normal play.
- [ ] Movement metrics measured and recorded in the GDD §8.
- [ ] Holds 60 FPS in the gym on the development laptop.
- [ ] Docs updated (architecture, animation registry, asset registry, log).

---

## Older outline (kept for history)

The old milestones map to the phases as M1 → P4, M2 → P6, M5 → P5/P6, M3/M4/M6 → combat track C1–C3, M7 → P9/P10.
