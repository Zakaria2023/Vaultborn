# Development Log

Newest entries at the top. Each entry: what was done, what was decided, what was verified, what is still untested.

---

## 2026-12-19 (evening): realistic hero in game: the MetaHuman "Kellan" as a stand-in; the user wants white hair and light skin

**Request from the user:** realistic, high-end characters. Chosen route (asked in chat): Kellan from the Game Animation Sample as a stand-in now; world and sword from Fab assets the user adds. During the work: "I want the character to have white hair with white skin".

**Done**
- `Tools/Unreal/gasp_migrate_kellan.py` (runs inside the Game Animation Sample): copies Kellan's meshes, hair grooms, bindings, the 11 materials his Blueprint assigns (hair colour, cloth colours, body skin) and everything they depend on into `Content/MetaHumans/` (263 assets, 231 MB), and writes `Art/Characters/Kellan/kellan_manifest.json`. The sample project is not changed; its gameplay Blueprint is not copied.
- `UVBBodyLook` (`Source/Vaultborn/Character/VBBodyLook.h`): a data asset describing a MetaHuman look: body, face, clothes (each a skinned mesh with its materials) and hair grooms with their bindings.
- `AVBCharacter::ApplyBodyLook` (D-020): at BeginPlay the look's parts are created and follow the mannequin's pose bone by bone; the mannequin is hidden and keeps animating. Nothing else changed: movement, traversal and the animation Blueprint still run on the mannequin.
- `Tools/Unreal/setup_kellan.py`: writes `DA_Kellan_Look` from the manifest and `DA_Hero_Carried` (only the placeholder sword on the back). The full costume blockout `DA_Ren_Blockout` is no longer worn.
- Project settings: plugins `HairStrands` and `RigLogic`; module dependency `HairStrandsCore`; renderer settings for MetaHumans (skin cache shaders, 16-bit bone indices, unlimited bone influences; the same values as the Game Animation Sample); shader compile workers limited to 4 on this 16 GB PC.
- Look test (`vb.Debug.AutoRun 6`) now also takes two close-ups (upper body, face) and logs the frame rate of each view.

**Problems met**
- First run: Kellan's hair was blond and his clothes had a checkerboard. Cause: the sample's Blueprint puts his materials on the components; the meshes alone carry defaults. Fixed by copying those assignments (above).
- First run crashed with "out of memory" while compiling the MetaHuman skin shaders: 10 shader workers, and the PC was almost full (other projects' Node.js build and dev server were using about 13 GB). Fixed by the 4-worker limit; the build of the other project had also ended by the retry.

**Verified (standalone game, autopilot, 1280x720 window)**
- Build succeeded. Log: "body look DA_Kellan_Look applied (9 parts)", "costume DA_Hero_Carried applied (1 pieces)".
- Look test screenshots: realistic face and skin, black hair, eyebrows, lashes and stubble, orange and white hoodie, dark trousers, shoes; the sword sits on his back. Frame rate per view: 79 / 76 / 70 (gameplay camera), 66 (upper body close-up), 63 (face close-up).
- Sprint test: speeds 600 / 850, left foot swings 113 to 132 cm: the same as with the mannequin.
- Course test: vault, climb onto and run up a wall play correctly on Kellan (screenshots).

**Not tested / known limits**
- Played by hand: not yet. Ledge hang, wall run and dodge were not looked at with Kellan.
- The face does not animate (no blinking or expressions): the face follows the head bones only.
- Each part picks its own level of detail; MetaHuman's LOD sync is not set up. Hair uses strands at every distance (not tuned for cost).
- The first start after these changes takes several minutes (shaders), later starts about 30 seconds.
- Kellan wears modern clothes. He is a stand-in for scale, skin and hair quality, not the hero's design.

**Decided (user, 2026-12-19):** the hero has **white hair and light skin**. Kellan cannot be changed that way (his skin tone is in his face and body textures), so the hero will be made with **MetaHuman Creator** (plugin `MetaHumanCharacter`, shipped with UE 5.9). Its scripting examples were read (`Engine/Plugins/MetaHuman/MetaHumanCharacter/Content/Python/examples`): create, skin, grooms, clothing, rig and assembly can be scripted. Two things are needed from the user first: the optional **MetaHuman Creator Core Data** (Epic Games Launcher; not installed: there is no `Content/Optional` folder in the plugin), and an **Epic sign-in inside the editor** for the rig and texture requests (assembly refuses an unrigged character). See TODO.md.

**Licence note:** Kellan and the MetaHuman assets are Epic content for use in Unreal Engine projects. They must not be published as source files (for example in a public repository).

---

## 2026-12-19 (later): Ren placeholder costume and sword in game; the user wants realistic assets

**Requests from the user:** "build the character design, the sword design and the first level"; then, after seeing the result: "it is so ugly", wants the feel of DMC5's hero and sword and a world with the grandeur of Final Fantasy, **as style references only, nothing copied**, and "so realistic, high graphics".

**Done**
- `Tools/Unreal/export_mannequin_ref_pose.py`: writes the mannequin's bone positions to `Art/Characters/Ren/mannequin_ref_pose.json`.
- `Tools/Blender/build_ren_blockout.py`: generates Oathsplitter v0.3 (twin mode: two curved sabres; sword mode: one broad two-handed blade with a glowing seam) and Ren's costume as rigid pieces fitted to the mannequin (hair with ash streak, cuirass with seam and six Seals, long charcoal coat with ember lining, sash, belt, vambrace, arm wraps, boots, sword on the back). Preview renders in `Art/Characters/Ren/`.
- `Tools/Unreal/import_ren_blockout.py`: imports the meshes and writes `DA_Ren_Blockout` (`UVBAttachmentSet`). `AVBCharacter::ApplyCostume` attaches each piece to its bone at BeginPlay and darkens the body.
- `vb.Debug.AutoRun 6`: look test (front, side, back screenshots).

**Verified:** build succeeded; look test in the standalone game shows the 15 pieces on the hero from the front, side and back. **Not checked:** how the rigid coat and sword clip during sprinting, climbing and wall runs.

**Honest status:** this is a **placeholder made of simple shapes**. The user judged it ugly, correctly: it is not a character design deliverable and will not reach the target quality by more scripting. It stays only as a silhouette and colour stand-in.

**Decided (user, 2026-12-19)**
- Hero look: long dramatic coat and one big two-handed sword on the back (our own design; DMC5 is a reference for presence, not something to copy).
- World: grand high-fantasy scale in the spirit of Final Fantasy, on top of the Persian-inspired kingdom, original designs.
- Visual target: realistic, high-end. Therefore the next visual work uses **real assets** (MetaHuman, Megascans / Fab kits), not generated shapes.

**Found on this PC:** the Game Animation Sample contains a realistic MetaHuman, **Kellan** (`Content/MetaHumans/Kellan`, about 300 MB). The engine has the MetaHuman Creator plugin (`MetaHumanCharacter`).

**Not done:** the first level. It is waiting for the user's choice of asset route (asked in chat).

**Leftover file:** `SM_Ren_SabresOnBack` (FBX and asset) was replaced by `SM_Ren_SwordOnBack` and is unused; delete with the user's permission.

---

## 2026-12-19: Traversal clips wired (P7a), hold-to-sprint, speed-matched locomotion, wall-run and run-up-the-wall presentation

**Requests from the user:** wire the Game Animation Sample clips to the parkour moves (P7a); hold Left Shift to sprint with matching animation and no foot sliding; fix the broken walk/run ("the feet break"); fix the wall-run animation; "there is no climbing here, so he must walk on the wall" (the run up a plain wall played a climbing clip).

**Done**
- **Traversal clips (P7a, D-015):** vault, climb onto (three heights), ledge grab and climb up play their GASP clips. The capsule follows each clip's own root motion, stretched to the real ledge (`FVBTraversalAnim`, `StartClipMove`). While hanging the mesh moves 20 cm in toward the wall.
- **Sprint:** hold **Left Shift** (gamepad: left-stick click toggles). Dodge moved to **Left Ctrl** (user's choice). Speeds 230 walk / 600 run / 850 sprint. Sprint eases in (about 0.4 s) and out (about 0.3 s) through a ground speed limit in the movement component. Sprint camera: FOV 90 to 97, 35 cm further back, slightly more lag.
- **Locomotion animation:** 13 GASP locomotion clips imported (27 clips total). `Tools/Unreal/setup_locomotion.py` builds the blend space `BS_VB_Locomotion` (idle, walk, run, sprint; each clip's play rate = game speed / clip speed, read from the C++ defaults) and `ABP_VB_Hero`, a copy of the template animation blueprint that uses it. The template blueprint is untouched.
- **The walk/run bug and its fix (D-017):** with the GASP clips the legs barely moved (left foot travel 1 to 2 cm per stride) while the body slid forward. Cause: the retargeted clips had **no keys for the IK helper bones** (`ik_foot_l`, `ik_foot_r`, `ik_hand_*`; 89 bone tracks instead of 159), and the animation blueprint's foot-IK Control Rig places the feet on exactly those bones, so the feet were pinned in the reference pose. Fix: `import_gasp_anims.py` now bakes the IK bones from the real feet and hands into every clip after import (engine `CopyBonesModifier`, two passes) and checks the result (0.0 cm error on all 27 clips).
- **Wall run:** the sprint loop plays for the whole wall run (stride matched to the 700 cm/s wall speed), independent of stick input, and the body leans 30 degrees off the wall so the feet reach it (`AVBCharacter::UpdateMeshOffset`; mesh only, the capsule stays upright).
- **Run up a wall:** plays the sprint loop with the body leaned back 50 degrees so the feet run on the wall, instead of the climbing clip.
- **Tools:** `vb.Debug.AutoRun 5` (sprint test), `vb.Debug.FootSlide 1` (foot travel and planted-foot slide), wall-pose measurement in the autopilot. Every autopilot mode now stands still for the first 2.5 s. Gym labels updated to the new keys.

**Verified** (standalone game, autopilot, 2026-12-19; build succeeded)
- Sprint test: 600 jog, 850 sprint, back to 600 on release, stop. Left foot travels 117 to 131 cm per stride and lifts 48 to 75 cm at jog and sprint (was 1 to 2 cm). Screenshots show a normal stride.
- Course: vault over the 98 cm walls with the vault clip; climb onto 90, 120 and 198 cm with their clips; no playback warnings.
- Wall run: lean 30 degrees, planted foot 5 cm from the wall, head 78 cm out; two screenshots show different stride phases.
- Run up a wall: lean 48 degrees back, planted foot at the wall; run up and grab still ends in a hang (ledge 243 cm above the feet).

**Not done / untested**
- **Small foot slide remains:** the meter reads the planted foot drifting about 70 cm/s at 600 and 50 to 100 cm/s at 850 (roughly 10 %). Not tuned yet.
- Sprint start / stop clips and the lean into turns are imported or planned but **not wired**.
- No per-foot IK against the wall: the lean is a whole-body tilt, so feet touch the wall with their edge and can dip a few cm into it. No wall-run camera mode.
- Climb up from a hang and the hang pose were photographed but not judged frame by frame. Hang idle / shimmy still have no clips (Mixamo, TODO).
- The sprint camera, gamepad sprint toggle and Ctrl dodge were **not** tested by hand: needs the user's play-test.
- The test pilot still gets stuck running up a wall that is too tall to grab near the end of the course (a pilot limit, not a game bug).
- One start of the game crashed in the graphics driver at frame 3 (D3D12 page fault) and worked on the retry; watch for repeats.

---

## 2026-12-12: Animations from the Game Animation Sample, master plan (art direction, character, parkour architecture)

**Requests from the user:** get real animations (the user downloaded Epic's Game Animation Sample through the Launcher); then a master directive asking for a complete plan first: visual direction, Persian-inspired world, protagonist spec, environment asset list, parkour architecture, animation requirements, roadmap.

**Done**
- **Dodge and wall-jump animations:** the dodge plays the template `MM_Dash` clip (forward dodges), the wall jump plays `MM_WallJump`. Root motion is ignored (D-014) so the C++ dodge keeps control. Verified in the standalone game with autopilot mode `vb.Debug.AutoRun 4` (no playback warning; mesh stays on the capsule). The wall-jump clip is **not** play-tested yet.
- **`UVBAnimInstance`** (C++): body state, traversal action and progress, shimmy amount, wall-run side for a future Animation Blueprint. Compiles; **not used yet** (no Animation Blueprint is parented to it).
- **Movement component:** `EVBTraversalAction` (Vault / Mantle / GrabLedge / ClimbUp) recorded for each scripted move, plus getters.
- **Game Animation Sample pipeline:**
  - `Tools/Unreal/gasp_export_anims.py` retargets 14 clips (UEFN → UE5 mannequin, with the sample's own retargeter) and exports FBX to `Art/Animations/GASP/`. It saves nothing into the sample project.
  - `Tools/Unreal/import_gasp_anims.py` imports them to `/Game/Vaultborn/Animations/GASP` (14/14 OK).
  - The sample's montage warp windows and the clips' root curves were measured. These numbers drive the clip-root-driven traversal design (D-015).
- **VS Code IntelliSense errors** ("cannot open CoreMinimal.h") fixed by regenerating the VS Code project files (the compile database listed only 1 of 8 source files).
- **Plan documents:** new `ART_DIRECTION.md` and `CHARACTER_DESIGN.md`; updated GDD v0.4 (Persian-inspired kingdom, 10 locations), TECHNICAL_ARCHITECTURE (5-layer parkour architecture, feature coverage table, camera modes, D-015, D-016), ANIMATION_REGISTRY (required animation set), ROADMAP v0.2 (phases P1–P10, small milestones), ASSET_REGISTRY (A-005).

**Decided / proposed**
- D-014 accepted (anim instance state, IgnoreRootMotion).
- D-015 and D-016 proposed: waiting for the user's confirmation. Traversal clip wiring is **paused** until the plan is approved (the directive asked for the plan first).

**Not done / untested**
- The imported GASP clips are not yet played by any gameplay code.
- No concept art, no MetaHuman, no Persian blockout kit yet: these are specifications only.

---

## 2026-12-11: Parkour (vault, climb onto, hang, shimmy, wall run, run up wall), speed and performance

**Feedback from the user:** the character felt slow and laggy, could not climb boxes or hang from them, should run on walls like the classic acrobatic games, and the jump animation looks bad.

**Done**
- **Speed:**
  - run 500→600 cm/s, sprint 760→950, acceleration 4000, turn rate 1080°/s, dodge 1400;
  - camera lag reduced (lag speed 22, no rotation lag);
  - camera centred behind the hero, as in character-action games (`SocketOffset (0,0,80)`, arm 420).
- **Lag:** gym point lights no longer cast shadows (22 shadowed lights were the main GPU cost); only the moon does.
- **Traversal** (`Movement/VBLedgeDetection`, `VBTraversalTypes`, custom modes in `UVBCharacterMovementComponent`; D-012):
  - **Ground (Space):**
    - vault a thin obstacle up to 130 cm (also automatic when running into it);
    - climb onto a ledge up to 230 cm;
    - run up a tall wall.
  - **Air:**
    - auto-grab ledges up to 245 cm above the feet and hang;
    - low ledges are climbed straight onto;
    - jumping along a wall at an angle starts a **wall run**;
    - jumping head-on starts a **run up the wall** that auto-grabs a ledge in reach.
  - **Hang:** A/D shimmy (follows the ledge, stops at its end), Space climb up (if there is room), Shift/B drop.
  - **Wall run / run up:** Space = wall jump (chain to another wall).
- **Debug:**
  - `vb.Debug.Traversal 1` draws the detection traces;
  - `vb.Debug.LogPerf 1` logs FPS;
  - `vb.Debug.AutoRun 1/2/3` is a test pilot (course / wall run / run up + grab) that screenshots each move.
- **Gym additions:**
  - a 3 m grab wall on the course;
  - hang practice blocks at 2.6 / 3.0 / 3.4 m;
  - a 6 m shimmy ledge;
  - plain, buttress-free walls for wall running;
  - signs.
- `.gitattributes`: removed `lockable` (D-013). It kept `.uasset/.umap` read-only, which made level saves fail.

**Verified (standalone game, 1280×720, autopilot)**
- Course: vault ×2, climb onto (94, 95, 198, 111 cm), grab ledge + climb up, run up wall.
- Wall run along the left facade at 700 cm/s.
- Run up the facade, then grab the 4 m cornice (243 cm above the feet).
- 70–86 FPS at 720p, with some dips to about 40.
- Screenshots: `Saved/Screenshots/WindowsEditor/VBAuto_*.png`.

**Not yet done / known issues**
- **No traversal animations:** the mannequin stands upright while hanging, wall running and climbing. Next step: Epic's free Game Animation Sample (needs the user's Epic account to download).
- The jump animation is the template's basic one.
- Shimmy is untested by the autopilot.
- Performance in the editor at full resolution was not measured; the user reported lag there.

---

## 2026-12-11: M1 movement character, parkour gym, story v0.3

**Done**
- **C++ (Source/Vaultborn):**
  - `AVBCharacter`:
    - spring-arm camera with lag and sprint FOV;
    - mannequin placeholder mesh + `ABP_Unarmed`;
    - Enhanced Input bindings;
    - coyote time (0.15 s) through the engine's own `CanJumpWhileFalling()` hook;
    - jump buffer (0.15 s);
    - dodge buffer;
    - `vb.Debug.Movement` overlay.
  - `UVBCharacterMovementComponent`:
    - sprint 760 / run 500 / slow walk 230 cm/s;
    - JumpZ 620 with GravityScale 1.5 (about 131 cm apex);
    - ground dodge implemented in `CalcVelocity` (1250 to 500 cm/s ease-out over 0.3 s, about 225 cm, 0.15 s cooldown). It stays in walking mode, so it follows slopes and ends cleanly at ledges.
  - `AVBGameMode` set as the global default game mode.
- **Plugins:** enabled `PythonScriptPlugin` + `EditorScriptingUtilities`, Editor only (D-010).
- **`Tools/Unreal/build_parkour_gym.py`:**
  - imports the 13 kit FBX files into `/Game/Vaultborn/Environment/GothicBlockout` and sets complex-as-simple collision;
  - builds `/Game/Vaultborn/Maps/L_ParkourGym`:
    - 1 m jump walls;
    - stairs;
    - 2 m rooftop blocks with 1.5 / 2.5 / 3.5 / 5.5 m (sprint) gaps;
    - 25 cm balance beam;
    - coyote drop;
    - crystal dodge arena;
    - two-storey gothic facades with cornices;
    - cathedral end wall;
    - gas lamps with warm lights;
    - moon, sky atmosphere, real-time sky light, volumetric fog, fixed-exposure post process;
    - in-world labels.
  - Re-running it only replaces actors tagged `VBGym`.
- **Story rewrite (user request):** GDD v0.3 "Forty Sparks":
  - an overpowered hero with a tragic childhood: the Wheel, forty children, Wick = the 39 lost sparks;
  - progression = breaking six Seals;
  - content rules §5.5: **no sex scenes or sexual content**.

**Verified**
- `VaultbornEditor` build succeeded.
- The gym script ran in the editor with no Python errors. The log confirmed all 13 meshes with the expected bounds. Blender +Y arrives as Unreal −Y, which the script detects and handles.
- The level was saved.
- Scene-capture renders were inspected. Street, lamps, low walls, stairs and labels are visible in `VBGym_Start`; crystal arena and cathedral front in `VBGym_Arena`. The stairs climb the right way.
  - The first rooftop camera sat inside a roof (black image); it was moved.
  - The editor viewport screenshot (`HighResShot`) produced no file while the editor window was in the background, so the script now uses SceneCapture2D.

**Not yet done / untested**
- Movement feel is not play-tested by a human yet; tuning values are first guesses.
- The dodge has no animation (glides).
- Only the mouse, keyboard and code paths were compiled. Gamepad was not tested on hardware.
- The editor's `-ExecutePythonScript` quits after the script finishes; use `-ExecCmds="py <script>"` to keep the editor open.

---

## 2026-12-11 — Editor opens; gothic environment direction + blockout kit

**Done**
- Launched UnrealEditor with `Vaultborn.uproject`. Log: "Engine is initialized" after 203 s, shaders compiled, no errors. The editor added AndroidFileServer defaults to `DefaultEngine.ini` (automatic, harmless).
- The user asked for a DMC5-like environment and Prince-of-Persia-like parkour. The world became a **gothic cathedral-city at night**, with the Hollow's violet crystals as the invader (original take). GDD §3, §11 and §13 updated with parkour metrics.
- `Tools/Blender/build_gothic_blockout_kit.py` builds 13 gray-box kit pieces to those metrics, exports FBX to `Art/Environment/GothicBlockout/`, and renders a night concept street.

**Verified**
- All 13 FBX pieces exported with the expected dimensions (e.g. walls 400×50×400 cm, ledge 35 cm deep, beam 25 cm, vault wall 100 cm, mantle block 200 cm). The concept render was inspected.

**Not yet done / untested**
- Kit not yet imported into Unreal; no playable level yet (needs the M1 character first).

---

## 2026-12-11 — Visual Studio 2022 installed; first successful C++ build

**Done**
- Installed Visual Studio Community 2022 17.14 (`17.14.37930.15`) with winget, with user approval, to `D:\VisualStudio\2022\Community`.
  - Components: Game dev with C++, Desktop C++, VC tools, Windows 11 SDK 10.0.26100, .NET 4.8 targeting pack, Unreal IDE support. Package cache disabled (`--nocache`).
  - The Windows SDK and VS shared components live on C: (the shared path was already fixed by the existing VS 2019 Build Tools).
- Generated VS Code project files with UBT. This replaced the temporary `.vscode/c_cpp_properties.json` with UBT's compile-commands setup.
- Built `VaultbornEditor Win64 Development`.

**Verified**
- The MSVC folder is named `14.44.35207`, but `cl.exe` reports **19.44.35230**. UBT confirmed it is using the "Visual Studio 14.44.35230 toolchain", which is above the banned range (≤ 14.44.35210).
- Build result: **Succeeded**, producing `Binaries/Win64/UnrealEditor-Vaultborn.dll`. The only warning came from the engine's own Fab plugin, not our code.
- VS Code reports no diagnostics for `Vaultborn.h`.
- Note: only ~1.3 GB of RAM was free during the build, so UBT limited itself to 1 parallel action (~3.5 min). Closing other apps speeds builds up.

**Not yet done / untested**
- Opening the project in the Unreal editor (first open compiles shaders).
- DDC redirect (`UE-LocalDataCachePath`) not set yet.

---

## 2026-12-11 — Oathsplitter blockout (Blender) + VS Code IntelliSense

**Done**
- `Tools/Blender/build_oathsplitter_blockout.py`: generates Ren's sword headlessly in Blender 5.3.1. It does not touch the user's open Blender window.
- The user asked for a Bleach-like sword style, so v0.2 is an anime-katana design: two katanas that lock side by side (Sword mode) or split (Twin mode). No specific anime sword was copied.
- Outputs in `Art/Weapons/Oathsplitter/`: `SM_Oathsplitter_Spine.fbx`, `SM_Oathsplitter_Edge.fbx` (each 592 verts, sockets `BladeBase`/`BladeTip`), `Oathsplitter_Blockout.blend`, preview PNG.
- `.vscode/c_cpp_properties.json` (local, git-ignored): temporary IntelliSense include paths to Unreal headers so VS Code can resolve `CoreMinimal.h` before project files can be generated.

**Verified**
- The script ran without errors; the preview render was inspected (labels, silhouettes, ember groove, edge band visible).

**Not yet done / untested**
- FBX import into Unreal (blocked: editor can't open the C++ project until VS 2022 is installed).
- The IntelliSense config is a hand-written approximation. Whether it clears every red underline is unconfirmed.

---

## 2026-12-11 — Creative direction + M0 project skeleton

At the user's request, the dev team made all creative decisions and started the first step.

**Done**
- GDD v0.2: world (Aurelith, the Terraced City), hero Ren Ashvale, companion Wick, antagonist Castellan Orren Vey, three-act story, Surge system, Oathsplitter/Hookblade weapons, style ranks, the Hollow enemy roster, art direction, controls.
- Project skeleton: `Vaultborn.uproject`, `Source/Vaultborn.Target.cs`, `Source/VaultbornEditor.Target.cs`, `Source/Vaultborn/{Vaultborn.Build.cs, Vaultborn.h, Vaultborn.cpp}`, `Config/{DefaultEngine, DefaultGame, DefaultInput}.ini`. Values (BuildSettingsVersion.V8, EngineIncludeOrderVersion.Unreal5_9) were copied from the engine's own template, not guessed.
- Placeholder content: Epic mannequins + level prototyping kit (asset registry A-001, A-002).
- `.gitignore`, `.gitattributes` (LFS for `.uasset/.umap`/media, lockable), `git init -b main`, LFS installed locally for the repo.

**Verified**
- Unreal Build Tool compiled the project's build rules (`VaultbornModuleRules.dll`) with no errors and discovered both targets. It then stopped with "Visual Studio x64 must be installed" (the expected blocker).
- All 157 `.uasset` files are tracked by LFS; no generated folders are staged.

**Found:** Blender 5.3.1 is installed at `D:\Program Files\Blender Foundation\Blender 5.3`. The Epic Games Launcher is installed at `%LOCALAPPDATA%\Epic Games\Launcher`.

**Not yet done / untested**
- C++ has not been compiled; the editor cannot open the project until Visual Studio 2022 is installed.

---

## 2026-12-11 — Codename decided: Vaultborn

- D-001 decided: codename **Vaultborn**, C++ class prefix `VB`. Internal only; public title later.
- Docs updated with the name; added a scaling plan (TECHNICAL_ARCHITECTURE §2.1) because the project is expected to grow large.
- Pending: rename the folder `d:\work\prince-of-persia` → `d:\work\Vaultborn` (user, with VS Code closed).

---

## 2026-12-11 — Project kickoff: environment inspection & initial docs

**Done**
- Inspected the workspace: `d:\work\prince-of-persia` was empty and not a git repository. No existing Unreal project.
- Found Unreal Engine **5.9.0** (installed build) at `D:\work\UE_5.9`, including the Third Person C++ template.
- Read the engine's toolchain requirements (`Engine\Config\Windows\Windows_SDK.json`).
- Verified which engine plugins exist in this install and their Beta/Experimental flags.
- Verified the DDC override environment variable `UE-LocalDataCachePath` in `BaseEngine.ini`.
- Created `Docs/` with: GAME_DESIGN_DOCUMENT, TECHNICAL_ARCHITECTURE, DEVELOPMENT_ROADMAP, ASSET_REGISTRY, ANIMATION_REGISTRY, DEVELOPMENT_LOG, TODO.

**Blockers found**
- C++ toolchain too old: only VS Build Tools 2019 (MSVC 14.29); UE 5.9 needs VS 2022 ≥ 17.14 / MSVC ≥ 14.38 (preferred 14.44.35211+).
- Windows SDK missing.
- Low free disk space: C: 22 GB, D: 19 GB.

**Proposed decisions** (see TECHNICAL_ARCHITECTURE §8): CharacterMovementComponent + custom modes; custom combat (not GAS); Behavior Trees + attack tokens; Motion Matching evaluation; `.uproject` at repo root.

**Not yet done / untested**
- No gameplay code written (by design).
- No Unreal project created; nothing compiled.
