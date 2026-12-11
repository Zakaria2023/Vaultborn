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

### 4.1 Character & movement
- `AVBCharacter` (C++, derived from `ACharacter`) → `BP_PlayerCharacter` (Blueprint child).
- `UVBCharacterMovementComponent` derived from `UCharacterMovementComponent`, adding **custom movement modes** (`MOVE_Custom` + `PhysCustom`) for: Climb, LedgeHang, WallRun, Balance (beam), PoleSwing.
- `UTraversalComponent`: shape traces that detect ledges, walls, vaultable obstacles and report a traversal candidate. Movement execution uses **Motion Warping** to align animations to the exact ledge/obstacle.
- **Rejected for now: the Mover plugin** — flagged *Experimental* in this 5.9 install. CharacterMovementComponent is mature, well-documented and beginner-friendly. Revisit if Mover becomes stable.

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

### 4.6 Camera
- Spring arm + `AVBPlayerCameraManager` for lock-on framing, traversal framing and combat camera behaviour.
- **Rejected for now: the Gameplay Cameras plugin** — *Experimental* in this install.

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
