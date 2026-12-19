# Development Roadmap

> Status: **Draft v0.2** (re-planned around the user's master directive). Last updated: 2026-12-19.
> A milestone is complete only when every acceptance criterion has been **tested in the editor or the standalone game**. After each milestone: build, check for errors, test, update the docs, and report what is done and what remains.

## Phases (user directive §10) and where we stand

| Phase | Goal | Status |
|---|---|---|
| P1 | Art direction and world design | **Draft written**: `ART_DIRECTION.md`. Waiting for user confirmation. |
| P2 | Protagonist character specification | **Draft written**: `CHARACTER_DESIGN.md`. Sword style to be chosen by the user. |
| P3 | Environment asset requirements and modular architecture | **Draft written**: `ART_DIRECTION.md` §4–6. |
| P4 | Basic character movement | **Mostly done** (M1 below): run, hold-to-sprint, walk, jump, coyote time, dodge, speed-matched GASP locomotion. Remaining: double jump, GASP landings, sprint start/stop clips, tune the last ~10 % foot slide, feel play-test. |
| P5 | Wall running and wall jumping | **Mechanics done**; body lean and run cycle done for the wall run and the run up a wall (autopilot-tested 2026-12-19). Remaining: wall-to-wall, per-foot wall IK, camera mode. |
| P6 | Climbing and ledges | **Mechanics done**: grab, hang, shimmy, climb up, drop, run up a wall. Remaining: free climb, corners, ledge jumps, slide, balance. |
| P7 | Parkour animations and camera | **P7a done** (autopilot-tested, waiting for the user's play-test): 27 GASP clips, clip-driven vault / climb onto / grab / climb up. Next: P7c jumps and landings, camera modes. |
| P8 | Traversal test environment | Gothic gray-box gym exists. To rebuild as a Persian-kit gray-box gym with multiple routes. |
| P9 | Final visual assets | Megascans + Fab kits + MetaHuman Ren (user choices and logins needed). |
| P10 | Polish, optimise, test | 60 FPS at 1080p High on the dev laptop; scalability menu. |
| C1–C3 | Combat track (old M3/M4/M6): sword combo, enemy AI, advanced combat | After P7, interleaved with P8–P9. |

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
| P2a | Ren proxy blockout + silhouette renders (Blender) | Five silhouette checks rendered | Approve the shapes |
| P9a | MetaHuman Ren (face and body): white hair, light skin | Ren body replaces the stand-in in game. **Stand-in done 2026-12-19:** the MetaHuman Kellan is the visible hero (D-020). | Install MetaHuman Creator Core Data; sign in to Epic in the editor when asked (TODO.md) |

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
