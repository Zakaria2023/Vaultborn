# TODO

> Last updated: 2026-12-11. Owner: **You** = needs you, **Claude** = I can do it (with your approval where noted).

## Done

- [x] D-001 codename **Vaultborn**, class prefix `VB`.
- [x] Creative direction (world, hero, enemies, art): see `GAME_DESIGN_DOCUMENT.md`. The story was rewritten in v0.3 ("Forty Sparks").
- [x] Visual Studio 2022 17.14 installed on D:. The C++ project compiles.
- [x] Editor opens the project. Git + LFS set up.
- [x] Oathsplitter sword blockout and the gothic environment blockout kit (Blender, `Tools/Blender/`).
- [x] **Parkour mechanics:** vault, climb onto, ledge hang, shimmy, climb up, drop, wall run, run up a wall, wall jump. Autopilot-tested.
- [x] **M1 so far:**
  - C++ character: run, sprint, slow walk, jump with coyote time and jump buffer, dodge; keyboard, mouse and gamepad.
  - Gothic kit imported.
  - `L_ParkourGym` built, set as the startup map.

## Now: download the free animation pack (You, about 15 minutes plus download time)

The parkour **moves** work, but the mannequin has no animations for them yet (he stands upright while hanging or wall running). Epic's free **Game Animation Sample** has over 500 motion-capture animations for this exact mannequin, including vaults, climbing onto ledges, jumps and landings.

1. Open the **Epic Games Launcher**, then go to **Unreal Engine → Fab** (or open fab.com in a browser and sign in).
2. Search for **Game Animation Sample**. It's free and made by Epic Games. Click **Add to My Library**.
3. In the Launcher, go to **Unreal Engine → Library → Fab Library**, find **Game Animation Sample** and click **Create Project**.
4. Choose engine version **5.9** if it's offered (otherwise the newest one listed). For the folder, type **`D:\work\GameAnimationSample`**. Click **Create**. It's a multi-GB download; D: has about 37 GB free.
5. Tell Claude when it's finished. Claude then copies the animations into Vaultborn and connects them to the parkour moves.

## Play-test (You, any time)

1. Open `Vaultborn.uproject`. The editor opens straight into **L_ParkourGym**.
2. Press **Play** (green ▶ in the toolbar) or **Alt+P**. Click inside the viewport so it takes the mouse.
3. Controls:

   | Action | Keyboard / mouse | Gamepad |
   | --- | --- | --- |
   | Move | W A S D | Left stick |
   | Look | Mouse | Right stick |
   | Jump / vault / climb onto / run up a wall | Space | A / Cross |
   | Sprint (toggle) | Left Ctrl | Left stick click |
   | Walk slowly (hold) | Left Alt | |
   | Dodge | Left Shift | B / Circle |
   | While hanging: shimmy / climb up / let go | A D / Space / Shift | Stick / A / B |
   | Wall run | Run along a wall, Space toward it at an angle | |
   | Wall jump (during a wall run) | Space | A |

4. Console (**~** key): `vb.Debug.Movement 1` shows speed, state and FPS. `vb.Debug.Traversal 1` draws the ledge-detection lines.
5. **If it lags in the editor:** go to **Settings** (top right of the editor) → **Engine Scalability Settings** and click **High** instead of Epic. Alternatively, use the ▶ menu → **Standalone Game**, which runs faster than playing inside the editor window.
6. Press **Esc** to stop. Tell Claude what feels wrong.

## Next (Claude)

- [ ] Bring in the Game Animation Sample animations (after you download it). Animation Blueprint states for jump, land, vault, mantle, hang, shimmy, wall run and run up wall. Use Motion Warping to line the animations up with the ledges the code finds.
- [ ] Tune movement from your feedback.
- [ ] Dodge animation.
- [ ] M3: sword combat (Oathsplitter light combo, dodge i-frames, training dummy).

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
