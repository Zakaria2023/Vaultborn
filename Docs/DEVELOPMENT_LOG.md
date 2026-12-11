# Development Log

Newest entries at the top. Each entry: what was done, what was decided, what was verified, what is still untested.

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
