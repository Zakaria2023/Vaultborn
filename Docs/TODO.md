# TODO

> Last updated: 2026-12-19. Owner: **You** = needs you, **Claude** = I can do it (with your approval where noted).

## Done

- [x] D-001 codename **Vaultborn**, class prefix `VB`.
- [x] Creative direction (world, hero, enemies, art): see `GAME_DESIGN_DOCUMENT.md`. The story was rewritten in v0.3 ("Forty Sparks").
- [x] Visual Studio 2022 17.14 installed on D:. The C++ project compiles.
- [x] Editor opens the project. Git + LFS set up.
- [x] Oathsplitter sword blockout and the gothic environment blockout kit (Blender, `Tools/Blender/`).
- [x] **Parkour mechanics:** vault, climb onto, ledge hang, shimmy, climb up, drop, wall run, run up a wall, wall jump. Autopilot-tested.
- [x] **Realistic hero pipeline:** a MetaHuman follows the animated mannequin (`UVBBodyLook`, D-020). Kellan from the Game Animation Sample is the stand-in.
- [x] **M1 so far:**
  - C++ character: run, sprint, slow walk, jump with coyote time and jump buffer, dodge; keyboard, mouse and gamepad.
  - Gothic kit imported.
  - `L_ParkourGym` built, set as the startup map.

## Now (You): two things only you can do

### 1. Install "MetaHuman Creator Core Data" (for the white-haired, light-skinned hero)

The hero will be made with MetaHuman Creator, which is part of your engine. It needs one free add-on.

1. Close the Unreal Editor if it is open.
2. Open the **Epic Games Launcher**.
3. Click **Unreal Engine** on the left, then the **Library** tab at the top.
4. On the **5.9** engine tile, click the small **arrow next to Launch**, then **Options**.
5. Tick **MetaHuman Creator Core Data**. **Read the size it shows.** Drive D: has about 14 GB free. If the add-on is bigger than 10 GB, stop and tell Claude first.
6. Click **Apply** and wait for the download to finish.
7. Tell Claude: "core data installed".

Later, when Claude builds the hero, the editor will ask you once to **sign in with your Epic account** (the face rig and skin textures come from Epic's service). You type the password yourself; Claude never handles it.

### 2. Fab assets for the world and the sword (free ones first)

1. Go to https://www.fab.com and sign in with your Epic account.
2. **Megascans** (free): search for stone walls, cobblestone, ruins, wooden beams, sand and rock. On each item click **Add to My Library**.
3. **Architecture pack:** look at these and check the **price** before anything else: "Tancen - Fantasy Persian Temple & Shrine Architecture Kit", "Middle Eastern Town Gigapack", "The Middle East - An Arabic Persian Environment, Building Kit", "Arabian Palace - A Middle Eastern Environment". Paid packs are your decision.
4. **Sword:** search "greatsword", set **Price: Free** and **Format: Unreal Engine**, pick one you like.
5. Tell Claude the names. Claude then tells you when to open Unreal and click **Add to Project**.

Keep the Unreal Editor closed while Claude is testing (only one copy of Unreal fits in this PC's memory). Closing other projects' dev servers and builds also helps: they were using about 13 GB on 2026-12-19.

## Answered (2026-12-12)

World: Persian-inspired dark fantasy kingdom, yes. Sword: curved sabres, then (2026-12-19) one big two-handed sword on the back. First milestone: P7a, done.

- [x] Game Animation Sample downloaded (2026-12-12) and 14 clips imported into Vaultborn.

## Next download: Mixamo (You, about 15 minutes)

Adobe, free, royalty-free in games. The Game Animation Sample has **no ledge hang or shimmy**.

1. https://www.mixamo.com, sign in with a free Adobe account.
2. Download **Hanging Idle**, **Braced Hang Shimmy**, **Braced Hang To Crouch**, **Freehang Climb**, and **Wall Run** if it exists.
3. Settings: **FBX Binary**, **With Skin**, **30 fps**, tick **In Place** when offered.
4. Save to `D:\work\prince-of-persia\Art\Animations\Mixamo\` and tell Claude.

## Play-test (You, any time)

1. Open `Vaultborn.uproject`. The editor opens straight into **L_ParkourGym**.
2. Press **Play** (green ▶ in the toolbar) or **Alt+P**. Click inside the viewport so it takes the mouse.
3. Controls:

   | Action | Keyboard / mouse | Gamepad |
   | --- | --- | --- |
   | Move | W A S D | Left stick |
   | Look | Mouse | Right stick |
   | Jump / vault / climb onto / run up a wall | Space | A / Cross |
   | Sprint | **Hold** Left Shift | Left stick click (toggle) |
   | Walk slowly (hold) | Left Alt | |
   | Dodge | Left Ctrl | B / Circle |
   | While hanging: shimmy / climb up / let go | A D / Space / Ctrl | Stick / A / B |
   | Wall run | Run along a wall, Space toward it at an angle | |
   | Wall jump (during a wall run) | Space | A |

4. Console (**~** key): `vb.Debug.Movement 1` shows speed, state and FPS. `vb.Debug.Traversal 1` draws the ledge-detection lines.
5. **If it lags in the editor:** go to **Settings** (top right of the editor) → **Engine Scalability Settings** and click **High** instead of Epic. Alternatively, use the ▶ menu → **Standalone Game**, which runs faster than playing inside the editor window.
6. Press **Esc** to stop. Tell Claude what feels wrong.

## Next (Claude)

- [x] Game Animation Sample clips wired: vault, climb onto, ledge grab, climb up, walk / run / sprint, wall run, run up a wall (2026-12-19, autopilot-tested).
- [x] Realistic stand-in hero: the MetaHuman **Kellan** is the visible character (2026-12-19, autopilot-tested, 63 to 79 fps).
- [ ] Our own MetaHuman hero (white hair, light skin) by script, replacing Kellan. Waits for the Core Data (above).
- [ ] First level "The Undervaults" with real assets. Waits for the Fab assets (above).
- [ ] Fit the Fab sword to the hero's back and hands.
- [ ] Tune the last ~10 % of foot slide at run and sprint (`vb.Debug.FootSlide 1`).
- [ ] Wire the sprint start / stop clips and the lean-into-turn clips (already imported).
- [ ] Jump start, fall and landing clips (P7c, already imported).
- [ ] Per-foot IK against the wall and a wall-run camera mode.
- [ ] Tune movement from your feedback.
- [x] Dodge plays the template dash clip (forward dodges); wall jump plays the template wall-jump clip.
- [ ] Backward-hop dodge clip.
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
