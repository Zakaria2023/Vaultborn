# TODO

> Last updated: 2026-12-11. Owner: **You** = needs you, **Claude** = I can do it (with your approval where noted).

## Done

- [x] D-001 codename **Vaultborn**, class prefix `VB`.
- [x] Creative direction decided (world, hero, story, enemies, art): see `GAME_DESIGN_DOCUMENT.md` v0.2.
- [x] Project skeleton created: `Vaultborn.uproject`, `Source/` (module + targets), `Config/`, placeholder content (mannequin + prototyping kit).
- [x] Build rules validated by Unreal Build Tool (`VaultbornModuleRules.dll` compiled). C++ itself **not compiled yet** (no compiler).
- [x] Git repository with Git LFS, `.gitignore`, `.gitattributes`, first commit.

## Blocking: needed before anything can compile or open in Unreal

### 1. Free disk space (You)

Visual Studio needs roughly 15–20 GB, most of it on C:. C: currently has **23 GB** free, which is too tight (Windows itself needs breathing room).

- Target: **≥ 35 GB free on C:** before installing Visual Studio, **≥ 50 GB free on D:** for the project and shader cache (100 GB later).
- Easy wins:
  - **Settings → System → Storage → Temporary files**: your user temp folder alone holds about **3.5 GB**.
  - **Settings → System → Storage → Cleanup recommendations**.
  - Uninstall programs you no longer use (Settings → Apps → Installed apps, sort by size).
  - On D:, the pnpm package caches can be pruned (`pnpm store prune`); large media folders can move to an external drive.

### 2. Install Visual Studio 2022 (Claude can do it, with your approval)

Why 2022 and not 2026: UE 5.9 bans the compiler shipped with VS 2026 18.10 (MSVC 14.51). VS 2022 17.14 with MSVC 14.44 is a version the engine explicitly prefers.

**Option A, I install it for you** (one command, takes 20–60 minutes, shows the Visual Studio installer progress window). Component IDs are taken from the engine's own `Windows_SDK.json`:

```text
winget install --id Microsoft.VisualStudio.2022.Community --exact --accept-package-agreements --accept-source-agreements --override "--passive --wait --norestart --add Microsoft.VisualStudio.Workload.NativeGame --add Microsoft.VisualStudio.Workload.NativeDesktop --add Microsoft.VisualStudio.Component.VC.14.44.17.14.x86.x64 --add Microsoft.VisualStudio.Component.Windows11SDK.26100 --add Microsoft.Net.Component.4.8.TargetingPack --add Component.Unreal.Ide"
```

**Option B, you install it by hand:**

1. Download **Visual Studio 2022 Community** from visualstudio.microsoft.com (use *Older downloads → 2022* if the main page offers 2026). Run the installer.
2. **Workloads** tab: tick **Game development with C++** and **Desktop development with C++**.
3. Right-hand **Installation details** panel, under *Game development with C++*: tick **Windows 11 SDK (10.0.26100.x)** and **IDE support for Unreal Engine**. Untick **Unreal Engine installer** (the engine is already installed).
4. **Individual components** tab: search and tick **MSVC v143 – VS 2022 C++ x64/x86 build tools (v14.44-17.14)** and **.NET Framework 4.8 targeting pack**.
5. Click **Install**. Afterwards, reopen the Visual Studio Installer and click **Update** if offered.
6. Reboot.

The old *Visual Studio Build Tools 2019* can stay; other projects may use it.

### 3. VS Code C/C++ extension (You, 1 minute)

In VS Code: **Extensions** (Ctrl+Shift+X) → search **C/C++** (publisher Microsoft, id `ms-vscode.cpptools`) → **Install**.

## After the compiler is installed (Claude)

- [ ] Set user environment variable `UE-LocalDataCachePath` = `D:\UE_DDC` so the shader cache doesn't fill C: (needs your approval).
- [ ] Generate project files, compile `VaultbornEditor` (Development, Win64), fix any errors.
- [ ] Open the project in the editor once; confirm the mannequin assets load. *(You: double-click `Vaultborn.uproject`, or run `D:\work\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe` and browse to it.)*
- [ ] Close M0 and start **M1 — Movement foundation**.

## Optional

- [ ] Rename the folder `d:\work\prince-of-persia` → `d:\work\Vaultborn` (purely cosmetic; the project works under either name). Do it with VS Code closed: File Explorer → `D:\work` → right-click → Rename. Then reopen the folder in VS Code.

## Later (not now)

- [ ] Install Blender (M7, for customising our own character and weapons). Needs your approval.
- [ ] Create a private GitHub repository and push (needs your GitHub account; `gh` CLI optional).
- [ ] Evaluate Epic's Game Animation Sample (M1): check 5.9 compatibility and download size first.
