# TODO

> Last updated: 2026-12-11. Owner: **You** = needs you, **Claude** = I can do it (with your approval where noted).

## Done

- [x] D-001 codename **Vaultborn**, class prefix `VB`.
- [x] Creative direction (world, hero, enemies, art): see `GAME_DESIGN_DOCUMENT.md`. The story was rewritten in v0.3 ("Forty Sparks").
- [x] Visual Studio 2022 17.14 installed on D:. The C++ project compiles.
- [x] Editor opens the project. Git + LFS set up.
- [x] Oathsplitter sword blockout and the gothic environment blockout kit (Blender, `Tools/Blender/`).
- [x] **M1 so far:**
  - C++ character: run, sprint, slow walk, jump with coyote time and jump buffer, dodge; keyboard, mouse and gamepad.
  - Gothic kit imported.
  - `L_ParkourGym` built, set as the startup map.

## Now: play-test M1 (You, 10 minutes)

1. Open `Vaultborn.uproject`. The editor opens straight into **L_ParkourGym**.
2. Press **Play** (green ▶ in the toolbar) or **Alt+P**. Click inside the viewport so it takes the mouse.
3. Controls:

   | Action | Keyboard / mouse | Gamepad |
   | --- | --- | --- |
   | Move | W A S D | Left stick |
   | Look | Mouse | Right stick |
   | Jump | Space | A / Cross |
   | Sprint (toggle) | Left Ctrl | Left stick click |
   | Walk slowly (hold) | Left Alt | |
   | Dodge | Left Shift | B / Circle |

4. Press the **tilde key** (~, left of 1) to open the console, type `vb.Debug.Movement 1` and press Enter. Speed and movement state appear on screen.
5. Press **Esc** to stop playing.
6. Tell Claude what feels wrong, for example: too floaty, too slow, camera too close, dodge too short.

Known placeholders: the dodge has no animation yet (the character slides), and the hero is the grey template mannequin.

## Next (Claude)

- [ ] Tune movement from your feedback.
- [ ] Locomotion animation: evaluate Epic's Game Animation Sample (Motion Matching). Check its size and 5.9 compatibility first.
- [ ] Dodge animation (placeholder from a free source, recorded in the asset registry).
- [ ] Close M1, then start **M2: Traversal I** (vault, mantle, ledge grab, shimmy, climb up). The gym already has the test blocks.

## Realistic graphics (You + Claude)

The Blender pieces are a **blockout**: grey shapes used to test sizes and gameplay. They are not the final art. Realistic, DMC5-level visuals come from:

- **Quixel Megascans**: photo-scanned stone, cobbles, wood and ruins, free on Fab.
- **A gothic architecture pack from Fab.** Pick it together; check price and license first.
- **Lumen lighting, volumetric fog, rain and post-processing**, set up in Unreal by Claude.

Getting assets from Fab needs **your Epic account**: open the Fab panel inside the editor, sign in, then click **Add to project**. Claude will confirm the exact menu location in UE 5.9 when we do this step.

## Optional

- [ ] Move the shader cache (DDC) from C: to D:. This sets the user environment variable `UE-LocalDataCachePath` = `D:\UE_DDC`, which needs your approval.
- [ ] Rename the folder `d:\work\prince-of-persia` to `d:\work\Vaultborn`. This is purely cosmetic. Do it with VS Code and Unreal closed.
- [ ] Create a private GitHub repository and push to it. This needs your GitHub account.
