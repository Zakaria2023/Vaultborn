# Technical Architecture

> Status: **Draft v0.1** — proposed, not yet implemented. Last updated: 2026-12-11.
> Nothing in this document has been built or tested yet. Each section says whether it is a *decision* or a *proposal*.

---

## 1. Environment findings (inspected 2026-12-11)

| Item | Found | Status |
|---|---|---|
| Project folder `d:\work\prince-of-persia` | Empty, not a git repository | OK — clean start |
| Unreal Engine | **5.9.0** installed (binary/launcher) build at `D:\work\UE_5.9` (CL 61469031, `++UE5+Release-5.9`) | OK |
| UE C++ templates | `TP_ThirdPerson` (C++) and `TP_ThirdPersonBP` present | OK |
| C++ compiler | Only **Visual Studio Build Tools 2019** (MSVC 14.29.30133) | **BLOCKER** — UE 5.9 requires MSVC ≥ 14.38.33130, VS 2022 ≥ 17.14 or VS 2026 ≥ 18.0 |
| Windows SDK | Not installed (`Windows Kits\10\Include` missing) | **BLOCKER** — UE 5.9 wants 10.0.26100 (min 10.0.22621) |
| .NET for Unreal Build Tool | Bundled with engine (`Engine\Binaries\ThirdParty\DotNet\10.0`) | OK |
| Git / Git LFS | git 2.49.0, git-lfs 3.6.1, user identity configured | OK |
| GitHub CLI (`gh`) | Not installed | Optional |
| VS Code | 1.150.0, but no **C/C++ extension** (`ms-vscode.cpptools`) | Recommended |
| Blender | **5.3.1** at `D:\Program Files\Blender Foundation\Blender 5.3` (found on a later check) | OK |
| Python | 3.13.3 | OK (useful for tooling) |
| CPU | Intel i7-12650HX, 14 cores | Good |
| RAM | **16 GB** | Below Epic's recommended 32 GB — workable with care |
| GPU | NVIDIA RTX 4050 Laptop (6 GB VRAM) + Intel UHD | OK — ensure UE runs on the NVIDIA GPU |
| Free disk | **C: 22 GB, D: 19 GB** | **BLOCKER-level risk** — see §1.1 |

Toolchain requirements were read from the engine itself: `D:\work\UE_5.9\Engine\Config\Windows\Windows_SDK.json`.
Notable: MSVC **14.51** (VS 2026 18.10) is *banned* by UE 5.9 (optimizer miscompile), as are 14.40–14.43, 14.39, 14.44.0–14.44.35210 and 14.50.0–14.50.35722.

### 1.1 Disk space

Rough needs: Visual Studio + Windows SDK ≈ 15–25 GB (mostly on C:), a UE C++ project's `Intermediate/`, `Binaries/`, `Saved/` ≈ 5–15 GB, the Derived Data Cache (compiled shaders/assets) ≈ 10–40 GB over time, Epic's Game Animation Sample and Fab environment packs ≈ several GB each.

- Target: **≥ 40 GB free on C:** before installing Visual Studio, **≥ 100 GB free on D:** for the project.
- Verified in `BaseEngine.ini`: for installed engine builds the local DDC defaults to `%ENGINEVERSIONAGNOSTICUSERDIR%DerivedDataCache` (on C:). It can be redirected with the environment variable **`UE-LocalDataCachePath`** (e.g. `D:\UE_DDC`). We will do this in Milestone 0.

### 1.2 16 GB RAM mitigations
- Close browsers/other heavy apps while compiling.
- Limit parallel C++ compile jobs if builds run out of memory (UBT `BuildConfiguration.xml` → `MaxParallelActions`; to be set only if needed).
- Keep test maps small; use World Partition only when levels actually get large.
- Shader compiling is limited to 4 workers (`Config/DefaultEngine.ini`, `[DevOptions.Shaders]`): the default of 10 ran the PC out of memory on the MetaHuman skin shaders (2026-12-19).
- Before starting Unreal, close other projects' dev servers and builds: on 2026-12-19 they held about 13 GB.
- Asset scripts run in Unreal's command mode (about 2 GB) instead of the full editor (8 to 9 GB): D-028. A game test still needs about 9 GB free.
- Rebuilding the hero's MetaHuman needs far more: design and cloud stage about 11 GB each, the build stage about 24 GB in all (measured 2026-12-23: the guard stopped it when it started with 16.3 GB free and with 22.3 GB free). That only fits with VS Code and the other programs closed (`Tools/Run/rebuild_ren.ps1`).

---

## 2. Repository & folder structure (proposal)

The `.uproject` lives at the **repository root** so Git, Unreal and VS Code all share one root.

```
Vaultborn/                      (project root; rename from d:\work\prince-of-persia pending — see TODO)
├─ Vaultborn.uproject
├─ Config/                      Unreal .ini settings (committed)
├─ Source/
│  ├─ Vaultborn.Target.cs
│  ├─ VaultbornEditor.Target.cs
│  └─ Vaultborn/               Primary game module
│     ├─ Vaultborn.Build.cs
│     ├─ Core/                  GameMode, GameInstance, subsystems, gameplay tags, logging
│     ├─ Character/             Player character, player controller
│     ├─ Movement/              Custom CharacterMovementComponent, traversal detection
│     ├─ Combat/                Combat component, combo data, hit detection, damage
│     ├─ Animation/             AnimInstance base classes, AnimNotifies
│     ├─ Camera/                Camera manager, lock-on
│     ├─ AI/                    AI controllers, BT tasks/services, attack-token subsystem
│     ├─ Interaction/           Puzzles, levers, interactables
│     └─ UI/                    C++ base widgets (layouts live in Blueprints)
├─ Content/
│  └─ Vaultborn/               All our assets live under one root folder
│     ├─ Characters/  Enemies/  Weapons/
│     ├─ Animations/            (shared animation sets, retarget assets)
│     ├─ Environments/          Maps/  (Gym, Test, Levels)
│     ├─ Input/                 Input Actions + Mapping Contexts
│     ├─ Data/                  Data Assets & tables (combos, weapons, enemies)
│     ├─ UI/  Audio/  VFX/  Materials/
│     └─ Core/                  Game mode / controller Blueprints
├─ Content/<ThirdPartyPacks>/   Fab packs stay in their own folders, untouched
├─ Art/                         Source art (.blend, .fbx, previews), LFS-tracked; imported into Content/ from here
│  └─ Weapons/Oathsplitter/
├─ Docs/                        These documents
├─ Tools/                       Our helper scripts (only when needed)
│  └─ Blender/                  Scripted asset generators (run headless: blender -b --python ...)
├─ .gitignore  .gitattributes   (created in Milestone 0)
```

**Why one module to start:** multiple C++ modules add build complexity. Feature *folders* give the same organisation. We split into separate modules only if compile times or dependencies justify it.

**Why one `Content/Vaultborn/` root:** keeps our assets separate from marketplace/Fab packs and Epic samples, which makes migrating, licensing audits and cleanup safe.

### 2.1 Scaling plan (the project is expected to grow large)

We start simple and add structure **when a measurable need appears**, not before. The planned growth path:

| Trigger | Step |
|---|---|
| Incremental C++ builds regularly feel slow, or systems start depending on each other in tangled ways | Split the game module into focused modules: `VaultbornCore` (shared types, tags, interfaces) → `VaultbornTraversal`, `VaultbornCombat`, `VaultbornAI` → `Vaultborn` (game glue). Lower modules never depend on higher ones. |
| We write editor-only tools (validators, importers, debug panels) | Add a `VaultbornEditor` module, loaded only in the editor and never shipped. |
| Levels become too large for one map | World Partition + Data Layers. |
| Content grows to many chapters/areas | Primary Data Assets + the Asset Manager for controlled loading; optionally Game Feature plugins per chapter. |
| More than one person works on the project | Git LFS file locking for `.uasset`/`.umap`, branch-per-feature, written contribution rules. |

Rules that keep a large project maintainable from day one: feature folders with clear ownership, systems talk through interfaces and Gameplay Tags rather than hard references, tunable values live in Data Assets, every system has a gym/test map, and this document is updated when a decision changes.

---

## 3. C++ vs Blueprint responsibilities (decision)

| C++ owns (systems & rules) | Blueprints own (content & tuning) |
|---|---|
| Character, movement modes, traversal detection | Blueprint subclasses that pick meshes, anim BPs, values |
| Combat rules: combo state, input buffer, hit detection, damage | Which montage/VFX/SFX plays, per-weapon tuning |
| Action-state arbitration (who controls the character right now) | Animation Blueprint graphs (state machines, blends) |
| AI tasks, services, attack-token subsystem | Behavior Tree / Blackboard assets, EQS queries |
| Base widget classes, data structures | UMG widget layout and styling |
| Save system, progression data | Level scripting, cinematics (Sequencer), puzzle wiring |
| Debug tools, console variables, automated tests | |

Rule of thumb: **if it is logic that must be correct, fast or reused → C++. If it is "what it looks/sounds like" or a number designers will tweak → Blueprint or Data Asset.** C++ exposes values with `UPROPERTY(EditDefaultsOnly)` so they can be tuned without recompiling.

---

## 4. Core systems (proposal)

### 4.1 Character & movement — parkour system architecture (v2, 2026-12-12)

The traversal system has five layers. Each layer only talks to the one below it, so any layer can be improved without rewriting the others.

| Layer | What it does | Where (today) | Status |
|---|---|---|---|
| **1. Input & intent** | Turns buttons into *intent* ("jump pressed while moving at a wall"), with coyote time and buffering | `AVBCharacter` input handlers | Done |
| **2. Detection** | Traces the world and describes what is there: ledge (top point, wall point, wall normal, height, thin or deep, room on top), wall to run or climb, floor, gap | `VBLedgeDetection` (namespace, pure functions) + `UVBCharacterMovementComponent::TraceWall` | Done for ledges and walls. Planned: climbable-surface tag, corners, gaps, slide clearance |
| **3. Decision** | Picks **one** action from intent + speed + detection. Example: thin and ≤130 cm → vault; room on top and ≤230 cm → climb onto; airborne and ≤245 cm → grab ledge; tall wall ahead → run up; wall at an angle → wall run | `TryGroundTraversal`, `TryAutoVault`, `TryAirGrab`, `TryStartWallRunInAir` | Done; becomes a data table when the action count grows |
| **4. Execution** | Moves the capsule for each action as a **custom movement mode**: `Traversal` (scripted path), `Hang`, `WallRun`, `WallClimb`. Planned: `Climb` (free climb), `Slide`, `Balance`, `Swing`. Every path is **validated before it starts** (capsule-fit tests at hang and stand points), so the character never visibly teleports into geometry | `UVBCharacterMovementComponent` (`PhysCustom` dispatch) | Done for the current modes |
| **5. Presentation** | Animation matched to the path (D-015), mesh offsets so hands meet the ledge, camera framing per mode | `UVBAnimInstance` (state), `AVBCharacter` (one-shot clips), camera (§4.6) | In progress |

Rules:
- **Traversal and combat stay separate.** Traversal lives in the movement component; combat will live in `UCombatComponent` (§4.4). They meet only through the action-state arbitration (§4.2), e.g. "wall-run attack" is a combat action allowed while the traversal state is WallRun.
- **All tuning is data.** Speeds, heights, reach distances, durations and clip windows are `UPROPERTY(EditDefaultsOnly)` values (or Data Assets later), tuned without recompiling.
- **No level tagging needed for basic parkour.** Ledges are found by traces. Tags are only added for exceptions: "not climbable" and "free-climb surface".
- **Rejected for now: the Mover plugin.** It is flagged *Experimental* in this 5.9 install. CharacterMovementComponent is mature, well-documented and beginner-friendly. Revisit if Mover becomes stable.

#### 4.1.1 Feature coverage (user directive §5)
| Group | Feature | Status |
|---|---|---|
| A. Basic | Idle, walk, run, sprint, jump, landing, falling, directional movement | Done (mechanics); template animations, GASP landings to integrate |
| A. Basic | **Double jump** | Planned. In the story it is an Ember Step air-jump unlocked by breaking a Seal (GDD §12). |
| B. Wall running | Horizontal, left/right, detection, duration, speed, wall jump, consistent distance and orientation | **Done** (autopilot-tested) |
| B. Wall running | Wall-to-wall transitions, exit animations, run animations, lean | Planned (P5) |
| C. Wall climbing | Run up a wall, ledge detection at the top, pull-up, exit | **Done** (mechanics) |
| C. Wall climbing | Free climbing on marked surfaces (stamina/duration) | Planned (P6) |
| D. Ledges | Detection, grab, hang, shimmy, climb up, drop | **Done** (mechanics) |
| D. Ledges | Corner transitions, jump from a ledge (up/sideways/back) | Planned (P6) |
| E. Advanced | Vault, wall jump, running jump, gap jumps, platform transitions | Done (mechanics) |
| E. Advanced | Slide under obstacles, beam balance, pole swing, hook-swing, environmental interaction (levers, plates) | Planned (P6–P8) |

### 4.2 Action-state arbitration
A single `UActionStateComponent` decides which "action" controls the character (Locomotion, Traversal, Attack, Dodge, HitReact, Death) using **Gameplay Tags** (e.g. `State.Attacking`, `State.Invulnerable`) and explicit cancel rules. This is what prevents "spaghetti booleans" (`bIsAttacking && !bIsClimbing && …`) and makes input feel responsive: every action declares *when it can be cancelled and into what*.

### 4.3 Input
- **Enhanced Input** (verified present). Input Actions (`IA_Move`, `IA_Look`, `IA_Jump`, `IA_Dodge`, `IA_LightAttack`, …) and Mapping Contexts (`IMC_Default`, `IMC_Combat`, `IMC_UI`).
- Keyboard/mouse and gamepad from day one.
- C++ **input buffer** (short window, value tuned in playtests) so a button pressed slightly early still triggers the next combo step or dodge.

### 4.4 Combat (custom, not GAS — decision)
- `UCombatComponent` on characters; combos defined in **Data Assets** (`UComboDataAsset`: list of attack steps → montage section, input, damage, hit reaction, next steps).
- Animation-driven timing through **AnimNotifyStates**: `HitWindow`, `ComboWindow`, `CancelWindow`, `InvulnerabilityWindow`.
- Hit detection: per-frame swept traces between weapon sockets during `HitWindow` (no missed hits at high animation speed), each target hit once per swing.
- `UHealthComponent` + a damage interface; hit-stop (brief time dilation), camera shake, hit reactions, launch/knockback.
- Lock-on target selection handled by the camera/targeting code.
- **Why not the Gameplay Ability System (GAS)?** GAS is present and powerful, but it is built for networked games with prediction, and it adds a lot of abstraction. For a single-player, frame-timing-critical action game, a focused custom system is easier to understand, debug and tune. Our data model (tags, data assets, effects) stays GAS-compatible, so migrating later remains possible.

### 4.5 Animation
- C++ `UAnimInstance` base class computes variables (speed, direction, traversal state); the Animation Blueprint only reads them (thread-safe, fast).
- Locomotion: **Motion Matching** (`PoseSearch` + `Chooser`, both verified present, not flagged beta/experimental) — the approach used in Epic's free **Game Animation Sample**. Plan: evaluate that sample in Milestone 1 as our locomotion base (check 5.9 compatibility and disk size first). Fallback: classic state machine + Blend Spaces with Mixamo clips.
- Attacks, dodges, traversal actions: **Animation Montages**, root motion where the animation defines the movement.
- Retargeting to our own character later with IK Rig / IK Retargeter.
- **Traversal animation (D-015):** each traversal action has a clip window (start range, end time, clip height). When an action starts, the capsule path is built from the **clip's own root motion**, stretched so the clip's "arrive on top" moment lands on the real ledge (a lightweight form of motion warping), and the clip plays on the montage slot from the matching start time. Hands and feet stay in sync with the ledge without a full Motion Warping setup. The Motion Warping component replaces this later if needed.
- **Foot IK** on slopes and stairs and **hand IK** on ledges: Control Rig / Full Body IK (plugins enabled), in the polish phase.
- **Distance matching** for starts, stops and landings comes with Motion Matching locomotion (Game Animation Sample) in phase P7.

### 4.6 Camera
- Spring arm (collision probe on, so it never clips through walls) + `AVBPlayerCameraManager` (planned) that blends between **camera modes**. Each mode is a small set of values (arm length, height offset, side offset, FOV, lag, pitch limits), blended over ~0.3 s:

| Mode | When | Framing |
|---|---|---|
| Explore | Default on foot | 420 cm arm, centred, FOV 90 (sprint 100) |
| Wall run | `WallRun` | Shifts **away from the wall** so the wall never blocks the view; slight roll toward the run; looks ahead along the run |
| Climb / hang | `Hang`, `Climb`, `WallClimb` | Pulls back and up, frames the next ledges above and sideways |
| Combat | Enemies nearby | Wider FOV, frames Ren and the nearest threats |
| Lock-on | Lock-on button | Keeps Ren and the target in frame, orbit around the pair |

- Smooth **auto-assist**: when the player isn't touching the camera, it drifts toward the movement direction (never during manual control).
- **Rejected for now: the Gameplay Cameras plugin.** It is *Experimental* in this install.

### 4.7 AI
- `AAIController` subclasses + **Behavior Trees**, Blackboards, AI Perception, EQS (verified present).
- `UAttackTokenSubsystem` (World Subsystem): enemies must hold a token to attack, so groups take turns and fights stay readable and fair — essential for stylish combat.
- StateTree (present, not experimental) is a possible later alternative; we start with Behavior Trees because they are better documented for beginners.

### 4.8 Other systems
- **UI:** UMG for HUD; CommonUI for menus (gamepad navigation).
- **Audio:** MetaSounds; sound hookups via AnimNotifies.
- **VFX:** Niagara.
- **Save/progression:** `USaveGame` + a GameInstance subsystem for checkpoints and unlocks.

---

## 5. Engine plugins — verified in this install (2026-12-11)

| Plugin | Maturity flag in 5.9 | Plan |
|---|---|---|
| EnhancedInput | stable | **Use (M1)** |
| PoseSearch (Motion Matching) | stable | **Evaluate (M1)** |
| Chooser | stable | Evaluate with PoseSearch |
| AnimationWarping | stable | Use (stride/orientation warping) |
| MotionWarping | **Beta** | **Use (M2)** — accepted risk; widely used for traversal |
| AnimationLocomotionLibrary | Beta | Optional helper |
| GameplayAbilities (GAS) | stable | Not used (see §4.4) |
| StateTree / GameplayStateTree | stable | Later option |
| EnvironmentQueryEditor (EQS) | stable | Use (M4) |
| SmartObjects | stable | Later option |
| CommonUI | stable | Use for menus |
| MetaSound, Niagara | stable | Use |
| PCG | stable | Later, environment dressing |
| GameFeatures / ModularGameplay | Beta | Not needed now |
| HairStrands (Groom) | stable | **In use** (MetaHuman hair, 2026-12-19) |
| RigLogic | stable | **In use** (needed to load MetaHuman face assets) |
| MetaHumanCharacter (MetaHuman Creator) | Beta; needs the optional "MetaHuman Creator Core Data" from the Launcher (installed 2026-12-19) | **In use, Editor target only** (builds the hero, `Tools/Unreal/build_ren_metahuman.py`). Its stages need 11 to 18 GB of memory on top of the rest of the PC |
| Mover | **Experimental** | Avoid |
| GameplayCameras | **Experimental** | Avoid |
| ContextualAnimation | **Experimental** | Avoid for now (could suit finishers later) |
| MotionTrajectory, Water, MassGameplay, GameplayInteractions | **Experimental** | Avoid |

---

## 6. Conventions

**C++:** Epic coding standard — prefixes `A` (Actor), `U` (UObject/Component), `F` (struct), `E` (enum), `I` (interface), `b` for booleans; one class per `.h/.cpp` pair; game classes carry the project prefix **`VB`** (e.g. `AVBCharacter`, `UVBCombatComponent`, `FVBAttackStep`).

**Assets:** `BP_` Blueprint · `WBP_` Widget · `ABP_` Anim Blueprint · `AM_` Montage · `AS_` Anim Sequence · `BS_` Blend Space · `SK_` Skeletal Mesh · `SKEL_` Skeleton · `SM_` Static Mesh · `M_` Material · `MI_` Material Instance · `T_` Texture · `NS_` Niagara System · `IA_` Input Action · `IMC_` Mapping Context · `DA_` Data Asset · `DT_` Data Table · `BT_` Behavior Tree · `BB_` Blackboard · `EQS_` query · `MS_` MetaSound · `L_` Level/Map.

**Version control:** Git + Git LFS for binary assets (`.uasset`, `.umap`, `.fbx`, textures, audio). Never commit `Binaries/`, `Intermediate/`, `Saved/`, `DerivedDataCache/`. Unreal binary assets cannot be merged, so work in small commits.

---

## 7. Quality, testing & performance (proposal)

- **Performance target:** 60 FPS at 1080p on the development laptop (RTX 4050) at medium–high scalability. Lumen/Nanite usage decided once the art direction is set and measured with `stat unit` / Unreal Insights.
- **Testing:** Unreal Automation tests for pure logic (combo resolution, input buffer, damage math); gym maps per system (movement gym, combat arena) with fixed measurements; debug drawing toggled by console variables (e.g. traversal traces, hit windows).
- **Definition of done:** a feature is "done" only when it compiles, has been played in the editor, meets its acceptance criteria in `DEVELOPMENT_ROADMAP.md`, and the docs are updated. Untested features are marked as such.

---

## 8. Decision log

| ID | Decision | Status |
|---|---|---|
| D-001 | Codename **Vaultborn** for the project, `.uproject` and C++ module; C++ class prefix **`VB`**. Internal name only — the public title is decided later (with trademark checks). | **Decided — 2026-12-11** |
| D-002 | Engine: UE 5.9.0 installed build at `D:\work\UE_5.9` | Proposed |
| D-003 | Toolchain: Visual Studio 2022 17.14 + MSVC 14.44 (≥ 14.44.35211) + Windows 11 SDK 10.0.26100 | Proposed |
| D-004 | `.uproject` at repo root; single game module with feature folders | Proposed |
| D-005 | CharacterMovementComponent with custom movement modes (not Mover) | Proposed |
| D-006 | Custom combat system with Gameplay Tags + Data Assets (not GAS) | Proposed |
| D-007 | Behavior Trees + attack-token subsystem for enemy AI | Proposed |
| D-008 | Motion Matching locomotion, evaluated via Epic's Game Animation Sample | Proposed — to verify in M1 |
| D-009 | Git + Git LFS; DDC redirected to D: via `UE-LocalDataCachePath` | Proposed |
| D-010 | Editor-only Python (PythonScriptPlugin, Beta) + EditorScriptingUtilities to build/import content reproducibly from `Tools/Unreal/*.py` | Accepted (2026-12-11) |
| D-011 | Dodge implemented inside the movement component (`CalcVelocity`), not with `LaunchCharacter` (which forces Falling mode) | Accepted (2026-12-11) |
| D-012 | Traversal = CMC custom movement modes (Traversal, Hang, WallRun, WallClimb) + trace-based ledge detection (no level tagging). Scripted capsule paths now; Motion Warping will align animations to the same targets later | Accepted (2026-12-11) |
| D-013 | Git LFS without `lockable` for `.uasset/.umap` (solo project: lockable makes files read-only and breaks saving). Re-enable when collaborators join | Accepted (2026-12-11) |
| D-014 | `UVBAnimInstance` (C++) publishes body state (Ground/Air/Traversal/Hang/WallRun/WallClimb), traversal action + 0..1 progress, shimmy amount and wall-run side; the Animation Blueprint only picks clips. One-shot clips play as dynamic montages on `DefaultSlot`. Root motion mode = **IgnoreRootMotion** for now: the movement component moves the capsule (D-012), and clips with root motion (MM_Dash) must not fight it. Revisit with Motion Warping | Accepted (2026-12-12) |
| D-015 | Traversal animation = clip-root-driven paths: the capsule follows the traversal clip's own root motion, stretched so the clip's "arrive on top" moment meets the detected ledge; the clip plays from the matching start time. Clips come from Epic's Game Animation Sample, retargeted to the UE5 mannequin offline (`Tools/Unreal/gasp_export_anims.py`) and imported as FBX (`import_gasp_anims.py`), so the project only holds the clips it uses | Accepted (2026-12-12), implemented in P7a |
| D-016 | World direction: Persian-inspired dark fantasy kingdom (user directive 2026-12-12) replacing the European-gothic city; story unchanged. Hero pipeline: MetaHuman Creator (in-engine) + custom costume; animations stay on the UE5 mannequin skeleton and are retargeted | Accepted (2026-12-12, user) |
| D-017 | Retargeted clips get their IK helper bones baked at import (`import_gasp_anims.py`, engine `CopyBonesModifier`): `ik_foot_l/r` follow `foot_l/r`, `ik_hand_gun` and `ik_hand_r` follow `hand_r`, `ik_hand_l` follows `hand_l`. Reason: the mannequin's foot-IK Control Rig places the feet on the IK bones; clips without those tracks left the legs pinned in the reference pose (the "broken walk" of 2026-12-16). Alternative rejected: switching foot IK off in the animation blueprint (loses ground adaptation) | Accepted (2026-12-19) |
| D-018 | Locomotion = one speed-driven blend space (`BS_VB_Locomotion`) built by script, play rate per gait = game speed / clip speed with the game speeds read from the C++ defaults, inside `ABP_VB_Hero` (a copy of the template animation blueprint; the template stays untouched). Sprint is hold-to-sprint and changes speed through a ground speed limit that ramps (movement component `GetMaxSpeed`), so the blend space sees a smooth speed. Motion Matching stays a later option | Accepted (2026-12-19) |
| D-019 | Wall-run and run-up-the-wall presentation = a run cycle played by the movement component for the length of the move + a whole-mesh lean inside the capsule (`AVBCharacter::UpdateMeshOffset`: roll 30 degrees off the wall for the wall run, pitch 50 degrees back for the run up a wall, feet shifted to the wall). Cheap and independent of the animation blueprint. Per-foot wall IK and spine counter-rotation are a later layer on top, not a replacement | Accepted (2026-12-19) |
| D-020 | Character look = data asset + hidden driver: the mannequin (`SKM_Manny_Simple` + `ABP_VB_Hero`) stays the animated mesh and is hidden; a `UVBBodyLook` (MetaHuman body, face, clothes with their materials, hair grooms with bindings) is spawned at BeginPlay and every skinned part follows the mannequin with `SetLeaderPoseComponent` (same bone names; bones the mannequin lacks, such as the face joints, keep their reference pose). Hair grooms attach to the face. A look whose clothes cover the whole body mesh sets `bBodyCovered` and the body is not spawned (the hero since 2026-12-23: his head and neck are the face mesh, everything else is under the outfit, where a drawn body could only poke through). Why: no retargeting at runtime, every existing clip and system keeps working, and swapping the hero (Kellan now, our own MetaHuman later) is a data change. Cost: the face does not animate until it gets its own animation. | **Decided 2026-12-19** (built and tested) |
| D-021 | The hero's MetaHuman is made by script, not by hand: `build_ren_metahuman.py` (design → cloud → build) and `setup_ren_look.py` (Blueprint → `DA_Ren_Look`), so the look is reproducible and every value is in one file. Three rules that came out of the first build: (1) Ren's shared MetaHuman assets live in `Content/MetaHumans/RenCommon`, not in `Common`, because the engine replaces older files it finds in the shared folder and Kellan's are older; (2) the build script tolerates one known engine report ("Cannot break link" in Epic's face control rig, which arrives after the build has finished) and nothing else; (3) hair grooms are held at detail level 0, strands (`UVBBodyLook::HairDetailLevel`), because a reduced-quality MetaHuman has gaps between its groom levels that only its own Blueprint's LOD sync knows how to skip. Alternative for (3), later: add a LOD sync component to the character and store the Blueprint's level mapping in the look asset; worth it when more MetaHumans are on screen | **Decided 2026-12-19** (built; look test passed, sprint and course tests pending) |
| D-022 | Weapons = **data asset + actor + component** (`Source/Vaultborn/Weapons/`). `UVBWeaponDefinition` holds everything that differs between weapons: per form (sealed, awakened) the mesh, ribbon, glow, light and combat multipliers; where it sits in the hand and when put away; the timings of the change of form. `AVBWeapon` is the sword in the world: it shows the right form, drives the glow through material values, and plays the change of form as a timed sequence (never an instant swap). `UVBWeaponComponent` sits on the character: spawns the weapon, moves it between hand and carry point, starts a change of form, and answers "what are the current combat numbers?" for the future combat system. Three rules: (1) the character holds a **soft reference** to the definition and loads it at BeginPlay, because assets loaded by a C++ constructor are locked in memory for the whole editor session and scripts can then no longer rebuild them; (2) models come from `Tools/Blender/build_eclipse_fang.py`, materials, meshes and the definition from `Tools/Unreal/setup_eclipse_fang.py`, which rebuilds the two shared materials (`M_VB_WeaponSurface`, `M_VB_EnergyPulse`) on every run, so they are changed in the script and not in the editor; (3) glow is one colour and a few numbers on a shared material, so a new weapon needs material instances, not a new material. Model convention: pivot at the middle of the right-hand grip, blade along +Z, cutting edge +X. The ribbon is a chain of seven points pinned to the pommel ring (gravity, air drag, a fixed link length, a keep-out radius round the carrier's body) and its mesh is bent along the chain as a spline mesh, so the weapon material carries the "used with spline meshes" flag; chosen over Chaos Cloth because it costs nothing to run and needs no cloth asset, at the price of not folding or fluttering. Niagara is a module dependency for the weapon's effect slots; no effect exists yet. Alternatives rejected: a Blueprint per weapon (logic would drift into Blueprints); two separate actors for the two forms (the change of form needs both meshes and one timeline) | **Decided 2026-12-23** (built; weapon test `vb.Debug.AutoRun 7` passed; no animations, particles or combat yet) |
| D-023 | Hair environment lighting uses the **uniform integrator**: `r.HairStrands.SkyLighting.IntegrationType=1` in `Config/DefaultEngine.ini` `[SystemSettings]` (that section wins over the scalability presets, which set 2). The default looks up the surrounding light in one direction per strand, which turns white hair into glittering foil next to bright lamps. Found with the hair probe `vb.Debug.AutoRun 8`. If frame rate becomes a problem, lower `r.HairStrands.SkyLighting.SampleCount` (default 16) before going back to 2. A second lesson about white hair (2026-12-23): MetaHuman Creator's "whiteness" does not mean white. The white strands of Epic's hair material keep pigment (`WhiteMelininHigh` 0.05, `WhiteMelininLow` 0.15) and come out mid grey; for silver-white hair `setup_ren_look.py` sets both close to zero in our own hair instance, with `Desat` 1 and `Scatter` 1. What is left of the grey is the engine's hair lighting, not the colour | **Decided 2026-12-23** (verified in game) |
| D-024 | Hand poses that belong to an object are **data on the object, applied in C++ after the animation graph**. `UVBWeaponDefinition::GripPose` lists, per finger bone, how far it is turned from its reference pose; `Tools/Unreal/setup_eclipse_fang.py` works the list out from the hand skeleton and the grip's size (each finger joint bends until the finger touches the grip; the thumb is searched over a grid). `UVBAnimInstance` (now really the parent class of `ABP_VB_Hero`, as D-014 planned; set by `setup_locomotion.py`) blends a 0..1 grip value over 0.12 s when the weapon is drawn or put away, and `FVBAnimInstanceProxy::Evaluate_WithRoot` lets the blueprint's graph produce the pose, then replaces the finger rotations. Why not in the blueprint's graph: a graph cannot be edited by script, and the pose depends on the weapon, not on the clip. Why replace and not add: a grip is the same in every clip. Rule: no member of `UVBAnimInstance` may share a name with a variable of the template blueprint (GroundSpeed, ShouldMove, IsFalling, Velocity, Character, MovementComponent). **The free hand's rest on the put-away weapon** works the same way (added the same day): `FVBWeaponFormData::RestHand` says where the weapon sits relative to the resting hand and `RestHandPose` holds its fingers, both worked out by the same script; the proxy turns them into a goal for the hand relative to the bone the weapon hangs from, bends upper arm and forearm with the engine's two-bone solver (`AnimationCore::SolveTwoBoneIK`, module `AnimationCore`; elbow back and a little outward), gives the hand the goal's rotation and blends bone by bone, eased, so the arm keeps its length on the way. `UVBAnimInstance` decides when: weapon put away and not changing form, on the ground, not dodging, at walking speed or less (`WeaponRestMaxSpeed`), after a short calm (`WeaponRestDelay`). Next uses: two-handed grips, the left hand helping a draw | **Decided 2026-12-23** (built; look, weapon, sprint and course tests) |
| D-025 | The hero's clothes are **modelled by script on his own body** (`Tools/Blender/build_ren_outfit.py`; its input, the body, the built clothes and the head as FBX, comes from `Tools/Unreal/export_ren_body.py`). Method: (1) a smooth one-piece "envelope" of the dressed figure is made from his real bone positions and shrunk onto the body plus MetaHuman's built shirt and shorts; (2) coat and trousers are **cut out of that envelope**, so at rest they cannot cut into him; (3) every point takes its bone weights from the nearest point of the dressed figure, so the clothes bend where he bends; (4) boot shafts come from the envelope, each boot foot is the convex hull of the foot pushed outward (a shoe, no toes), gloves are the hand skin itself pushed outward; (5) tails, collar, cuffs, belts, clasps and edge bindings are built on top. The collar is settled into an oval measured from his real head mesh, so it clears neck and jaw. Second version (2026-12-23): (6) **his neck comes from the head's mesh** (MetaHuman cuts the body's skin away above 144 cm), so the head's neck is added to the dressed figure, and clothes lying over the head mesh's collarbone piece take that mesh's weights; the shirt's top there is that skin's own triangles lifted 0.27 cm, so it can never show through; (7) the coat's body is "draped": per height slice the trunk's convex outline, then a taut line from belt to armpits and belt to hips, points only move outward; (8) armour plates are laid on a regular grid ray-cast onto the coat; the two upper-arm plates are weighted to the upper arm alone (stiff), 10 cm below the joint, because anything over the joint itself cuts into the coat when the arm lifts; (9) the pose test in the previews must turn **every** skeleton in the file: the head arrives with its own, and a test that moves only the body's shows skin that the game never shows. Result: **one skinned mesh `SKM_Ren_Outfit`**, with the body's 342 bones (and, since 2026-12-24, 80 more for the tails on a skeleton asset of its own: D-030), 10 material slots `Ren_*`, UVs projected at 100 cm per UV square so scanned surfaces tile at real size. In game it follows the hidden mannequin like MetaHuman's own clothes (D-020; since 2026-12-24 by copying the pose bone by bone, so its tails can swing: D-030), and it **replaces** the built T-shirt and shorts: loose cloth under a coat would show through in motion, and the body has no skin under them, which coat and trousers cover. `setup_ren_look.py` refuses the import unless the outfit's bind pose matches the body's bone by bone (0.1 cm, 1 degree). Why a script and not a bought outfit: the user chose it on 2026-12-23, and a script can be run again when the body is rebuilt (his height will change). Alternatives rejected: the stand-in's trousers and shoes (cut for another body: legs showed through); cloth under the coat (shows through). Limits: no cloth simulation yet (the tails swing on strips of bones since 2026-12-24, D-030; the rest follows his bones), the coat's body still reads as fitted. Since 2026-12-24: (10) **embroidery is raised silver cord laid on the coat**: a drawing is a list of lines in centimetres, each point is dropped onto the leather by a ray and takes the bone weights of the face it lands on, so it bends with the coat and swings with the tails; a painted drawing was not possible because the surfaces are tiled scans (no place on a texture for one drawing), and cord under 0.5 cm vanishes at the camera's distance | **Decided 2026-12-23** (built; bind-pose check passed; look, weapon, sprint and course tests passed in the game: see the development log) |
| D-026 | **One master material for every scanned surface, world and costume**: `M_VB_Surface` in `/Game/Vaultborn/Materials`, built by the shared helper `Tools/Unreal/vb_assets.py`. Three maps (colour, normal, and one packed map: ambient occlusion in red, roughness in green, metal in blue, the layout Poly Haven ships) and a few values: `Tiling`, `Tint`, `OwnColour` (1 = the scan's colours, 0 = only its light and dark, so brown leather can become black leather), `Brightness`, `RoughnessScale`, `RoughnessAdd`, `Metallic`, `MapMetallic`, `NormalStrength`, `Occlusion`, `GlowColor`, `Glow`. Every surface is a material instance (`MI_St1_*` for the stage, `MI_VB_Ren_*` for the outfit). Its default packed map is our own `T_VB_DefaultARM` (no occlusion, rough, not metal): the engine's white texture cannot be used there (wrong texture kind, and white would mean "all metal"). Rule as for the weapon materials (D-022): the material is changed in the script, not in the editor; the script rebuilds it when a value is missing. The sword keeps its own `M_VB_WeaponSurface` (engraving and glow logic) | **Decided 2026-12-23** (built; used by the outfit and Stage 1) |
| D-027 | **A stage is data plus two scripts.** `Tools/Blender/build_stage01_kit.py` makes the kit (meshes, our own tile textures) and writes `Art/Environment/Stage01/stage01_layout.json`: every piece with place, turn and size, the props, the lights, the eclipse, the sky, the player start and the parkour route, with the route's sizes taken from the gym's measured moves. `Tools/Unreal/build_stage01.py` turns that file into `L_Stage01`: material instances (D-026), kit import with the collision each piece asks for (none, the mesh itself, or its own simple hull), then the actors. Everything it places is tagged `VBStage01` and on a second run only those actors are replaced, so things added by hand in the editor survive. Lighting is fully dynamic (Lumen): one shadow-casting directional light for the eclipse, brazier point lights without shadows (fifteen shadowed fires are too much for a laptop GPU), sky atmosphere, sky light, fog, and a fixed exposure so dusk stays dusk. The layout file's light strengths were tuned for the Blender previews; the script scales them for the game with a few named numbers at its top (`LIGHT_SCALE`, `SUN_LUX_SCALE`, `SUN_COLOUR`, `BLOOM`), and tilts the player start by `START_LOOK_UP` because Unreal takes the first view direction from it. The layout also lists picture viewpoints (`views`); the script places each as a camera actor tagged `VBView` plus its name, and the test pilot's mode 9 (`vb.Debug.AutoRun 9`) takes a screenshot of the start view and then through each of them, so every stage gets comparable pictures from the running game without new code. The fires are one material, `M_St1_Flame`, rebuilt by the script on every run: a shell mesh eaten away by two drifting cloud patterns from our own noise picture, masked (cut out with a dithered edge) and not translucent, because only solid surfaces show in reflections and the pool mirrors the fires; the layout file tells the script where the flame's tip lies in the mesh's UVs (`flame.v_at_tip`), and the material turns V over because Unreal's import does. Nanite is off for the kit and the props: the meshes are light, a see-through material (the eclipse card) cannot be drawn by it, and its extra shaders cost memory this PC does not have. Why not build the level by hand in the editor: the user is a beginner and the PC cannot keep the editor open next to other work; a script is repeatable, shows in git what changed, and can be rebuilt when the Stage 1 design document arrives. Alternatives rejected: Fab environment packs (need the user's account and purchases; kept as a later upgrade); the gothic blockout kit (wrong world) | **Decided 2026-12-23** (see the development log for what is built and tested) |
| D-028 | **Asset scripts run in Unreal's command mode, because the full editor does not fit in this PC's memory next to the user's other work.** `UnrealEditor-Cmd.exe <project> -run=pythonscript -Script=<file> -unattended -nullrhi -nosound`: about 2 GB and 20 to 80 seconds, enough for imports, material instances, meshes and levels. With `-AllowCommandletRendering` instead of `-nullrhi` (about 4.5 GB plus shader workers; `-corelimit=3` keeps it to two workers) materials are also compiled and checked. The full editor (8 to 9 GB) is only needed for pictures taken inside the editor. What scripts must allow for in command mode: (1) without a renderer Unreal refuses to compile a material, so `vb_assets.finish_material` saves it uncompiled and it is compiled the first time a run with a renderer loads it; (2) some editor helpers are not loaded, so scripts fetch them through `editor_tool()`, which loads the module; (3) actors are placed by class (placing "from an asset" returns nothing); (4) there is no usable actor to measure a skinned mesh on, so a bind pose is read from the mesh asset itself. Every run is watched by a small guard that stops Unreal, and only Unreal, when the PC's free memory falls under a floor. The runners are in `Tools/Run/` (in git since 2026-12-24): `run_cmdlet_py.ps1` (a script in command mode; `-Render` when it compiles a material), `run_editor_py.ps1` (a script in the full editor without a window), `run_auto_safe.ps1` (one game test with the test pilot `vb.Debug.AutoRun <mode>`, waits for a marker line in the log, can wait for free memory first) and `rebuild_ren.ps1` (the hero's MetaHuman in three stages) | **Decided 2026-12-23** (in use for the outfit and Stage 1) |
| D-029 | **Downloads and exports stay out of git; what restores them is in git.** The Poly Haven originals (163 MB) are ignored and listed in `Art/Environment/PolyHaven/MANIFEST.md`; `Tools/download_polyhaven.py` fetches missing files again. The hero's body exports (`Art/Characters/Ren/Body/`) are ignored and rewritten by `export_ren_body.py`; they are MetaHuman source data, which must not be published in any case (A-009). In git: the scripts, the manifest, our own kit and outfit source files, and the imported Unreal assets (through LFS) | **Decided 2026-12-23** |
| D-030 | **The coat's tails swing on chains of loose bones, moved by our own small component, not by Chaos Cloth (yet).** The skirt of `SKM_Ren_Outfit` carries 12 chains of 5 links (`tail_<half><chain>_<link>`, six round each half of the coat), built and weighted by `build_ren_outfit.py`, which also measures a rod down each thigh and shin. In the game `UVBSwingingMeshComponent` (a poseable mesh) takes the hidden mannequin's pose bone by bone, the same result as the leader pose the other parts use, and moves the chains on top: each point keeps its speed, loses part of its swing against the body (`SwingDamping`), is held back by the air by the square of its speed (`TrailSpeed`: the speed at which tails trail at 45 degrees), and falls. Then the chains are held together in a fixed order: (1) within reach of where they rest (`MaxSwing`, less higher up); (2) one sheet: neighbouring chains keep their distance, a chain bends at most `MaxBend` from link to link, links keep their length, and the upper point of a link takes 35 % of a correction so a push travels up the chain; (3) out of the body behind them (`MaxInward`), out of the leg rods and above the floor, with the sheet kept again after every push; (4) every link exactly its length, last, so the coat is never drawn short; (5) of what step 3 moved a point by it keeps only `Bounce` as speed. Steps are a fixed 1/120 s, at most 8 a frame. A leader pose cannot do this: it gives a part only the bones the leader has. So the outfit has **its own skeleton asset** (the body's 342 bones plus 80), and Epic's MetaHuman skeleton is not changed; the look script takes an older outfit asset off the body's skeleton before importing, because the importer keeps the skeleton of an asset that exists. All behaviour is data (`FVBClothSwing` in the look asset, values in `setup_ren_look.py`). Why not Chaos Cloth now: it needs a cloth asset painted and tuned by hand in the editor, which a script cannot yet do reliably here, and the full editor does not fit in this PC's memory (D-028); chains are cheap (60 points), work in every test mode and can be rebuilt by script when his body changes. Alternatives rejected: the engine's AnimDynamics or rigid bodies in an animation blueprint (the outfit follows by pose copy and has no animation blueprint; one more asset to build by hand), leaving the tails on the leg bones (looked glued on). Limits: strips, not cloth (no wrinkles); only legs and floor block the tails (not the scabbard, hands or walls); a strip can lie inside a leg for a moment in a fast move | **Decided 2026-12-24** (built; sprint, course, look and weapon tests passed: see the development log) |
| D-031 | **The hero has a light of his own, on a lighting channel of his own.** `AVBCharacter::HeroLight` is a point light attached to the camera (160 cm to its left, 130 cm above it), cool white, without shadows, without bounce (`IndirectLightingIntensity` 0) and without the real falloff by distance, so his brightness does not change as the camera moves nearer or further. It lights **lighting channel 1 only**; `PutInHeroLight` puts every drawn part of the hero and of his sword on channels 0 and 1 when play begins, and the world stays on channel 0. Why: a stage is lit for its mood, and wherever its lights are in front of him (Stage 1: fires and gate) the game's camera sees his unlit back; a black hero hides the costume the game is built around. Why not more light in the stage: it would change the stage's look and still fail in the next stage. Why not an emissive tweak on his materials: it flattens him and glows in the dark. Cost: one unshadowed light. Later: enemies near the camera can be put on the same channel | **Decided 2026-12-24** (built; look test on Stage 1 and weapon test in the gym passed, pictures viewed) |
| D-032 | **The stage builder is a library; each further stage is a small script on top of it.** `Tools/Unreal/build_stage01.py` still builds the forecourt when run, and can be imported: `build_fallen_kingdom.py` sets its names (folders, tags, level) and replaces a few hooks (materials, sky, weather, lights) and reuses import, collision, placing, viewpoints and tagging (D-027). The world's surfaces get a second master material, `M_VB_WorldSurface` (`vb_assets.py`): the scanned surface of D-026 plus wetness, pools of water on faces that point up, and a slow change of brightness over metres so a tiled scan does not repeat visibly. `M_VB_Surface` (hero and forecourt) is not changed, so nothing built before looks different. Why not one script with switches: the second stage differs in sky, weather and light, and switches for all of that would hide the forecourt's working values | **Decided 2026-12-24** (the forecourt rebuilt with the same result; `L_FallenKingdom` built) |
| D-033 | **Weather is one actor in the level, `AVBWeather`** (`Source/Vaultborn/World/VBWeather.h`). It keeps a shell mesh at the player's camera that carries the rain material, fades the rain while the camera stands under a roof (a trace upward), and for a lightning strike brightens the level's moon light and sky dome for a moment at random intervals. Console: `vb.Weather.Rain`, `vb.Weather.Lightning`, `vb.Weather.Strike`. The stage script places it and hands it the shell mesh, the moon light and the sky dome. **This is an interim look**: the rain is a drawn texture on a shell, not particles; there are no splashes or ripples. The actor stays when the rain is replaced: what it owns is "where is the camera, is it under a roof, when does lightning strike" | **Decided 2026-12-24** (built; interim, see `GRAPHICS_AUDIT.md` §3) |
| D-034 | **What the game is made of is read from the running game, not from asset files.** `vb.Debug.LookReport` writes to the log: every drawn part of the hero (skeleton, triangles per detail level, the level in use, materials and their textures as imported and as held in memory, hair strand counts), the picture settings in force (`VBGraphics::LogRenderSettings`), and the level's meshes (`VBGraphics::LogLevelReport`). The look test and the level-views test call it. Rule: a number in `GRAPHICS_AUDIT.md` comes from these lines or from a named file. Quality presets live beside it: `vb.Graphics.Preset low, medium, high, epic, cinematic` sets the engine's overall scalability level; `vb.Graphics.MotionBlur` switches the camera's motion blur. Why in C++ and not a script: asset files say what could be drawn, the game says what is drawn (which detail level, which texture size is in memory) | **Decided 2026-12-24** (built; both tests write the lines) |
| D-035 | **The hero is judged in a neutral room.** `L_LookRoom` (`Tools/Unreal/build_look_room.py`): matte grey floor, plain grey sky, a soft key light and an edge light, fixed exposure, no colour grading, no fog. The look test (test pilot mode 6) takes its eight fixed views there. Rule: before and after pictures of the hero come from this room and the same cameras, so a change in the picture is a change in him and not in the stage's light. Stage pictures are taken as a second set | **Decided 2026-12-24** (built; "before" set in `Docs/Captures/Kael_Visual_Fix/Before/`) |
| D-036 | **The picture's size and frame limit.** (1) `bAllowHighDPIInGameMode=True` (`Config/DefaultEngine.ini`, `[/Script/Engine.UserInterfaceSettings]`): with Windows display scaling the game otherwise sees a smaller desktop, the engine shrinks its window, and Windows stretches the result; this belongs to the project because it is wrong on every scaled screen. (2) `PlayVaultborn.bat` starts full screen at 1920x1080 with `r.ScreenPercentage 67` and `t.MaxFPS 30`. These two are **launcher arguments, not project settings**, because they are this laptop's numbers (a graphics card that throttles from heat), not the game's; they are named at the top of the file for the user to change. Measured: 67% at 1080p costs about what 720p did; 30 is the highest limit that held evenly in all twelve views of Stage 1, 45 did not. Alternatives rejected: lowering the quality groups (it changes the look, which is what is being judged); staying at 720p; no limit (the frame rate swings between 60 and 20). Later: a settings screen in the game replaces the launcher's numbers | **Decided 2026-12-24** (measured; `GRAPHICS_AUDIT.md` §2) |
| D-037 | **The outfit exists in revisions that live side by side; one switch picks the one the hero wears.** `Tools/Blender/build_ren_outfit.py --revision open` (the default) or `closed` writes each revision to its own source folder (`Art/Characters/Ren/OutfitOpen`, `Art/Characters/Ren/Outfit`). `Tools/Unreal/setup_ren_look.py` reads the environment variable `VB_OUTFIT_REVISION` (default `open`), imports that revision into its own content folder with its own skeleton asset and its own material instances (`SKM_Ren_OutfitOpen` with `MI_VB_Ren_<slot>_Open`, beside `SKM_Ren_Outfit` with `MI_VB_Ren_<slot>`), and writes `DA_Ren_Look`. The scanned textures are shared (`Outfit/Surfaces`). **Going back is running the look script again with `closed`**; nothing is deleted or overwritten, and no C++ changes: the character still loads `DA_Ren_Look` by its path. A mesh asset newer than its FBX is not imported again (`VB_OUTFIT_REIMPORT=1` forces it). Why one script with a switch and not the second script `GRAPHICS_AUDIT.md` §6 first planned: body envelope, bone weights, tails, bindings and export are shared, and a copy would drift apart; the closed revision was built again after the change and gave the same counts as before. Why not a second look asset: the game would need a setting to choose between them, and the brief asks for the existing systems to stay as they are. Rules that came out of the open coat: (1) **set-in sleeve weights** (`set_in_sleeves`): leather round the armhole is given to the trunk or to the arm by a rule (how far along the upper arm, how far from the arm's axis) instead of by the nearest skin point; nearest-point weights tie the armpit half to each, and that web lags behind the sleeve as a flap when the arm hangs. The closed coat has this fault, half hidden by its arm plates. (2) `Garment.cover()` is only for simple rounded shapes: on a shape with a hollow (a boot's instep) it pushes the hollow out into lumps, so shaping that makes hollows comes after it. (3) The inner shirt is complete where it can be seen and **left open under each arm**, where it never is: points there took sleeve weights next to trunk weights and jumped by up to 3 cm. (4) Two runs of the Blender script are not identical byte for byte (Blender orders some sets by memory address), so a regression is judged by the log's counts and the pictures, not by comparing files. (5) `--tint` gives every part a loud colour, for finding which part a fault belongs to; never for the game | **Decided 2026-12-25** (built; import and look report passed; movement tests pending) |
| D-038 | **Turns and stops answer sooner than their recordings: the run-on is shortened, not the recording replaced** (2026-12-26, Stage 01 brief, section 13). While a turn or stop recording moves him, the capsule takes only a share of the recording's steps along the old direction (`UVBLocomotionClipsComponent::FollowRoot`, `WarpNow`); the share is found when the move begins by playing the recording's path through in advance (`ShareForRunOn`), so that he runs on for speed times `TurnRunOnSeconds` (0.218 s) or `StopRunOnSeconds` (0.118 s), never below `WarpMinShare` (40 %). The pose follows in `FVBAnimInstanceProxy::LayFeet`: a foot in the air lands nearer by the share, a held foot gets back exactly what the capsule's step lost (so it stands however the share changes), the hips' lead over the capsule is played at the share. The pivot of a turn plays at `TurnPivotRate` (1.7), the turn ends at 60 % of its speed and within 12 degrees, and the stick steers meanwhile: the stretched or cut part of the turn is turned about the foot he stands on (`UVBAnimInstance::GetStandingPoint`), not about the capsule's axis. Switch: `vb.Locomotion.Warp 0`. Test pilot mode 16 judges the run-on with limits (both ends for the brief's three targets). Report: `Docs/Stage01/Chapter01/Reports/S13_turns_and_stops.md`. |
