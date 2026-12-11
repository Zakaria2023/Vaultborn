# Development Roadmap

> Status: **Draft v0.1**. Last updated: 2026-12-11.
> A milestone is complete only when every acceptance criterion has been **tested in the editor**.

| # | Milestone | Goal | Status |
|---|---|---|---|
| M0 | Environment & project setup | A C++ UE 5.9 project that compiles, opens and is under version control | **Done** (except optional DDC move to D:) |
| M1 | Movement foundation | A responsive third-person character in a measured gray-box gym | **In progress**: C++ character compiles, gym level built; feel not yet play-tested |
| M2 | Traversal I | Vault, mantle, ledge hang, shimmy, climb up | **Mechanics working** (autopilot-tested); animations missing |
| M3 | Combat I | Sword, light combo, dodge with i-frames, training dummy | Planned |
| M4 | Enemy AI I | One grunt enemy, lock-on, attack tokens | Planned |
| M5 | Traversal II | Wall-run, wall-jump, beams, poles, slide | Wall run, run up wall and wall jump **started early** (user request) |
| M6 | Combat II | Launcher, aerial combos, parry, style rank | Planned |
| M7 | Vertical slice | One polished section: traversal + puzzle + combat arena + UI + audio | Planned |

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

## M2–M7 — outline

Detailed scope and acceptance criteria will be written when each milestone starts, based on what we learn from the previous one.

- **M2 Traversal I:** `UTraversalComponent` ledge/obstacle detection, Motion Warping, `LedgeHang` custom movement mode, shimmy, climb-up, drop. Gym extended with traversal metrics.
- **M3 Combat I:** weapon attach, `UCombatComponent`, combo Data Assets, AnimNotifyStates (hit/combo/cancel/i-frame windows), swept hit detection, `UHealthComponent`, hit-stop, training dummy.
- **M4 Enemy AI I:** AI controller, Behavior Tree, perception, attack-token subsystem, hit reactions, death, lock-on camera.
- **M5 Traversal II:** wall-run, wall-jump, beam balance, pole swing, slide (custom movement modes).
- **M6 Combat II:** launcher, aerial combo, air dodge, parry, finishers, style meter UI.
- **M7 Vertical slice:** original character model, environment art pass, one puzzle, one arena, HUD, menus, audio, save/checkpoint, performance pass.
