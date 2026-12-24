# TODO

> Last updated: 2026-12-25. Owner: **You** = needs you, **Claude** = I can do it (with your approval where noted).
> The hero is **Kael Vareth, the Exiled Heir** (`CHARACTER_DESIGN.md`). Files made earlier still say "Ren" in their names.
> **Where things stand (2026-12-25):** on 2026-12-24 you rejected the look of the hero and of Stage 1, and you were right (`GRAPHICS_AUDIT.md` says why, with numbers). The work follows your visual correction brief. **Step 2 is built: the hero wears the open coat** (item 4 below). Next is step 3: the coat's own textures and the silver embroidery along its edges.
> **The project is on GitHub** since 2026-12-25 (`Zakaria2023/Vaultborn`, branch `main`). The repo is **public**, your choice; `ASSET_REGISTRY.md` says what that means for Epic's files and how to make it private.

## Done

- [x] D-001 codename **Vaultborn**, class prefix `VB`.
- [x] Creative direction (world, hero, enemies, art): see `GAME_DESIGN_DOCUMENT.md`. The story was rewritten in v0.3 ("Forty Sparks").
- [x] Visual Studio 2022 17.14 installed on D:. The C++ project compiles.
- [x] Editor opens the project. Git + LFS set up.
- [x] Oathsplitter sword blockout and the gothic environment blockout kit (Blender, `Tools/Blender/`).
- [x] **Parkour mechanics:** vault, climb onto, ledge hang, shimmy, climb up, drop, wall run, run up a wall, wall jump. Autopilot-tested.
- [x] **Realistic hero pipeline:** a MetaHuman follows the animated mannequin (`UVBBodyLook`, D-020). Kellan from the Game Animation Sample was the stand-in; since 2026-12-19 the hero is our own MetaHuman, Ren (D-021).
- [x] **MetaHuman Creator Core Data** installed (2026-12-19, 5.75 GB). In the Epic Games Launcher it is under **Develop → Tools → Unreal Engine 5.9.0 → "..." → Manage modules and plugins**. Epic sign-in for MetaHuman Creator done by you (it stays signed in).
- [x] **M1 so far:**
  - C++ character: run, sprint, slow walk, jump with coyote time and jump buffer, dodge; keyboard, mouse and gamepad.
  - Gothic kit imported.
  - `L_ParkourGym` built, set as the startup map.
- [x] **Sword "Eclipse Fang"** (2026-12-23): our own model in two forms (sealed, awakened) with scabbard and ribbon, in the game. **R** draws it, **F** changes its form. Autopilot-tested; pictures in `Saved\Screenshots\WindowsEditor\VBAuto_Weapon_*.png` and `Art\Weapons\EclipseFang\EclipseFang_Preview.png`.
- [x] **White hair no longer looks like foil** (2026-12-23): it was a lighting setting, fixed in `Config/DefaultEngine.ini`.
- [x] **Hair swept back** as in your design (2026-12-23). Pictures: `Saved\Screenshots\WindowsEditor\VBAuto_Look_Face.png` and `VBAuto_Look_Upper.png`.
- [x] **Steel-blue eyes** (2026-12-23). Picture: `Saved\Screenshots\WindowsEditor\VBAuto_Look_Eyes.png`.
- [x] All work merged into `main` (2026-12-23, your request).
- [x] **Left hand on the scabbard** (2026-12-23): when he stands or walks with the sword at his hip, his left hand holds the scabbard; it lets go when he runs, jumps, climbs or draws. Pictures: `Saved\Screenshots\WindowsEditor\VBAuto_Look_HandFront.png` and `VBAuto_Look_HandBack.png`.
- [x] **Stage 1 is a level, and the game starts in it** (2026-12-23): the Forecourt of the Eclipse Gate, a palace court with a pool, braziers, an arcade and a domed gate under the black sun. Pictures from the game: `Saved\Screenshots\WindowsEditor\VBAuto_View_Start.png` (what you see on Play), `VBAuto_View_5_Pool.png`, `VBAuto_View_1_Court.png` and five more `VBAuto_View_*.png`.
- [x] **The coat's tails swing** (2026-12-24): they hang when he stands, stream behind him when he runs, and open at the slits. Pictures: `Saved\Screenshots\WindowsEditor\VBAuto_SprintSide.png`, `VBAuto_Jog.png`, `VBAuto_Stop.png`.
- [x] **The open coat** (2026-12-25): a long black leather coat worn open, with lapels and a high collar, over a separate black shirt with buttons; two belts; four tails; midnight-blue lining inside only; no blue cuffs, no arm plates, no clasps. In the game; the old closed coat is kept and can be put back. Pictures: `Docs\Captures\Kael_Visual_Fix\OpenCoat_Step2\` (after) beside `Docs\Captures\Kael_Visual_Fix\Before\`.
- [x] **The hero wears his coat** (2026-12-23, second version): long black leather coat with a standing collar, blue lining and silver clasps, a black shirt at the throat, silver plates on the right arm and a guard on the left forearm, trousers, boots, gloves, belts, modelled by Claude on his own body. Tested in the game standing, sprinting and climbing. Pictures: `Saved\Screenshots\WindowsEditor\VBAuto_Weapon_Drawn_Right.png`, `VBAuto_Look_Upper.png`, `VBAuto_Look_Back.png`; design views in `Art\Characters\Ren\Outfit\`.

## Now (You): five things only you can do

### 1. Play the game from the launcher, and put the laptop in performance mode (2 minutes)

1. Plug in the charger. Press **Fn + Q** until the light in the power button is **red** (blue = quiet, white = balanced, red = performance). Put the laptop on a hard, flat surface.
2. Close the Unreal Editor if it is open. In the folder `D:\work\prince-of-persia`, double-click **`PlayVaultborn.bat`**.
3. Stage 1 opens full screen after about half a minute. W A S D and the mouse move, **Space** jumps, **Shift** sprints, **Left Ctrl** dodges, **Alt + F4** closes.
4. The game is held to 30 frames a second, because the graphics card overheats without a limit (`GRAPHICS_AUDIT.md` §2.4). To try more once the laptop runs cooler: open `PlayVaultborn.bat` with Notepad and change `set "FPS=30"` to `set "FPS=45"` or `set "FPS=60"`.

What you will see is the route of chapter 1 with **interim art**: the layout and the jumps are real, the buildings and the rain are still the simple ones you rejected.

### 1b. A decision about bought or added assets (when you have time)

`GRAPHICS_AUDIT.md` §4 lists what exists to get: two coats for MetaHumans (about €19 and €33), two Gothic castle kits (about €37 and €75), one free scanned ruin sample (over 20 GB) and free Poly Haven props. None says "Unreal 5.9". Buying and adding from Fab are your clicks; Claude asks before every download. Disk space today: C: 32 GB, D: 21 GB free.

### 2. Look at the sword and say what you think (10 minutes)

1. Open the two pictures in `Art\Weapons\EclipseFang\` (`EclipseFang_Preview.png`, `EclipseFang_Preview_Hilts.png`).
2. Or play: open `Vaultborn.uproject`, press **Play**, then **R** to draw the sword and **F** to change its form.
3. Tell Claude what to change (shape, size, colours, glow, where he carries it).

Known and not done yet: he has no animation for drawing or changing the sword (it changes place at once).

### 3. Run the hero's rebuild once (10 minutes)

What it is: the hero gets the skin of a younger face (the design says 25 to 30). Two of its three stages are done. The last one needs about **24 GB of free memory**, and this PC only has that with VS Code closed, so Claude cannot start it from inside VS Code. On 2026-12-23 it was stopped twice for lack of memory; nothing broke.

1. Save your work in your other projects.
2. Close **all** VS Code windows, running dev servers and builds (`npm run dev`, `tsc`), Chrome, Steam, ChatGPT, Telegram. Keep the Unreal Editor closed.
3. Press the **Windows key**, type `PowerShell`, press **Enter**. A blue or black window opens.
4. Copy this line, paste it into that window (right-click pastes) and press **Enter**:
   `powershell -ExecutionPolicy Bypass -File "D:\work\prince-of-persia\Tools\Run\rebuild_ren.ps1" -From build`
5. Wait. It first waits until enough memory is free, then works for about 6 minutes. It is finished when it prints `finished through the build stage`.
   - If it prints `gave up`: too little memory was free for 40 minutes. Close more programs and run the line again.
   - If it prints `did NOT finish`: tell Claude; the log says why.
6. Open VS Code again and tell Claude: "rebuild done". Claude then checks the new face in the game and shows you pictures.

Other things to know about memory:
- **Game tests need about 9 GB free.** When memory is short, Claude can build but not test.
- **Drive C: is nearly full** (4 GB free at 14:40 on 2026-12-23). Windows grows its swap file there when memory runs short. Freeing space on C: helps as much as closing programs.

### 4. The hero's clothes: the open coat is in the game. Look at it (5 minutes)

On 2026-12-24 you rejected the closed coat with clasps, blue cuffs and arm plates, and set the new design. Since 2026-12-25 he wears it: an **open** black leather coat with lapels and a high collar over a fitted black shirt, midnight-blue lining on the inside, no cuffs, no plates, no clasps.

1. Compare the pictures: open the folder `Docs\Captures\Kael_Visual_Fix\OpenCoat_Step2\` (new) next to `Docs\Captures\Kael_Visual_Fix\Before\` (old). The files have the same names and the same cameras.
2. Or play: double-click **`PlayVaultborn.bat`** (item 1). Run, jump and climb, and watch the four coat tails.
3. Tell Claude what looks wrong. Shape, length, collar, lapels, belts, boots: all of it can be changed.

**To put the old closed coat back:** tell Claude "put the closed coat back". Or do it yourself: close the Unreal Editor and the game, open PowerShell (Windows key, type `PowerShell`, Enter), and paste these two lines one after the other:
   `$env:VB_OUTFIT_REVISION = "closed"`
   `powershell -ExecutionPolicy Bypass -File "D:\work\prince-of-persia\Tools\Run\run_cmdlet_py.ps1" -Script "D:\work\prince-of-persia\Tools\Unreal\setup_ren_look.py" -Log VBRenLook.log -Render`
It takes about two minutes and ends with `exit code 0`. The same two lines with `"open"` bring the open coat back. Nothing is deleted either way.

What is **not** done yet, said plainly:
- The leather is the same even scan everywhere: no wear at the edges, no stitching, no fine silver embroidery along the edges. That is step 3.
- From behind, the coat clings to his seat below the half belt instead of falling straight from it.
- The tails are flat sheets on chains of bones, not cloth. They have not yet been watched in a run or a climb in the game.
- The boots' insteps show soft pleats; a seam ridge crosses each upper arm.

Honest limit: this coat is again generated by a script. It follows your sheet much more closely than the old one; it does not equal a garment tailored by a clothing artist. `GRAPHICS_AUDIT.md` §6 says what a professional outfit would need.

**If you would rather have a bought outfit**, it stays possible as an upgrade. The kind of asset matters: on 2026-12-23 Claude tried the trousers and shoes of the old stand-in character on him, and his legs and feet showed through, because those clothes are cut for one fixed body.

Claude read these Fab pages for you on 2026-12-23. Prices are what the pages showed that day, in euros; check them again before paying.

| | Asset (seller) | Price | What the page says | Claude's view |
| --- | --- | --- | --- | --- |
| A | ["Casual formal Dark Urban Outfit Long Coat, Tactical Boots Metahuman compatible"](https://www.fab.com/listings/c478ff45-2aee-44fe-b504-6c16493bae81) (LeBaronMarket) | about €18 | A whole outfit with a long dark coat and boots. "Parametric garment, fits onto any body shape in MetaHumanCreator". The colour can be changed | **First choice**: closest to your design, and it is the kind that fits his body. Weak points: only 2 ratings (3.5 of 5), and the page does not say which Unreal versions it supports |
| B | ["Coat for MetaHuman, Rigged 3D Model 113"](https://www.fab.com/listings/f385f551-056f-4848-8e36-8f661c58839b) (Nice Pictures) | about €33 | A dark grey belted trench coat, **coat only**. Made for MetaHuman Creator in Unreal 5.6, 5.7 and 5.8 | Clearer about versions, but dearer, and trousers and boots would still be missing |
| C | ["Futuristic coat wear Outfit Metahuman Wardrobe cloth"](https://www.fab.com/listings/51aaaa53-1a20-4844-bccd-68ad461816b5) (elements-vfx) | about €5 | "You can't change color"; rated 1 of 5; the page itself describes texture problems | Not recommended |

1. Open the link of the one you like and sign in with your Epic account. Look at its pictures and check the price.
2. Buying is your decision and your click: Claude never buys anything. No page says "Unreal 5.9", so there is a risk that an asset needs fixing or does not work in our version; Claude cannot test that before it is in the project.
3. When you have it, tell Claude. Claude then tells you when to open Unreal and click **Add to Project**, fits it to him and recolours it to black, royal blue and silver.
4. Fitting happens while the hero is rebuilt, so it also needs the free memory of item 3.

If you search further yourself: the page must say **"MetaHuman Creator"** with **"parametric"**, **"Outfit Asset"** or **"fits any body"**, for Unreal 5.6 or newer. Clothes that only say "for MetaHuman male medium" or "UE4 / UE5 mannequin" will not fit him without an artist's work.

### 5. Sword animations (free ones first), and Fab assets for the world if you want more

The world no longer waits for Fab: Stage 1 is built from free Poly Haven scans (you said yes to the download on 2026-12-23) and from pieces Claude modelled. Fab assets would be an upgrade on top.

1. **Megascans** (free, optional): search for stone walls, cobblestone, ruins, wooden beams, sand and rock. On each item click **Add to My Library**.
2. **Architecture pack** (optional): look at these and check the **price** before anything else: "Tancen - Fantasy Persian Temple & Shrine Architecture Kit", "Middle Eastern Town Gigapack", "The Middle East - An Arabic Persian Environment, Building Kit", "Arabian Palace - A Middle Eastern Environment". Paid packs are your decision.
3. **Sword animations** (combat needs them: draw, sheathe, combos, parry). Claude read these Fab pages on 2026-12-23:
   - **Free, start here:** ["Paragon: Kwang"](https://www.fab.com/listings/f4c67e92-b976-4b5b-ab9f-4c25b010f6f3) by Epic Games. A sword fighter from Epic's own free library, with his animations. Click **Add to My Library**. Claude then copies his sword swings onto our hero and reports which ones are usable (the page does not list them). Epic's one rule: the name "Paragon" may not be used to name or advertise a game.
   - Paid, your decision: ["Katana Animation Set"](https://www.fab.com/listings/7b673da8-07ad-48aa-992f-300aa91ac83b) by Hammerhead, about €42: 55 clips with **unsheathe and sheathe**, two combos, block, dodge. From where Claude looked the page said "not available in your region"; check from your PC.
   - Paid: ["Katana Animation Pack"](https://www.fab.com/listings/81c4944e-f7e5-4990-b659-d4aa8218a011) by 9CG, about €56: about 270 clips, 66 attacks with air combos; no draw or sheathe; rated 4.4 of 5 by 13 buyers.
   - Paid: ["Katana Sword Animations Pack"](https://www.fab.com/listings/ff7ab465-30b3-4020-8e57-2b70e6d93d31) by Raise Creation, about €14: 38 clips, five combos; no draw or sheathe; the page does not say which skeleton it uses, so it may need extra work.
   - Free with an Adobe login: Mixamo (see "Next download" below) has "draw sword" and "sheath sword" clips.
   - Do not download "free" copies of paid packs from other websites: they are pirated and can carry malware.
4. Tell Claude what you added.

Keep the Unreal Editor closed while Claude is testing (only one copy of Unreal fits in this PC's memory).

### Small decisions waiting for your yes or no

- `CHARACTER_DESIGN.md` §3 and §4 hold Claude's proposals: where the scars are, a coat that fastens to one side, a split back for running, silver armour on the right shoulder and left forearm.
- What each of the four abilities does (Crescent Rift, Phantom Step, Eclipse Cut, Abyss Awakening): to be designed together when combat starts.
- May Claude delete the old placeholders that are no longer shown (the grey costume blockout, the Oathsplitter placeholder swords, the stand-in Kellan)? Nothing is deleted without your yes.
- Git: on 2026-12-23 you had everything merged into `main`; every finished step is now committed straight on `main`. The old branch `p7-traversal-sprint-wallrun` holds nothing extra; may Claude delete it?

## Answered

- 2026-12-24: the hero's name in the story is **Kael Vareth**; the coat is worn **open**; the palace court (`L_Stage01`) becomes **Chapter 04, The Courtyard of Souls**; "Combat and Campaign Vol. 02" leads on combat and controls; ask before every purchase, download or install; no unrelated gameplay features during the visual milestone.
- 2026-12-12: world = Persian-inspired dark fantasy kingdom. First milestone: P7a, done.
- 2026-12-19: hero has white hair and light skin.
- 2026-12-22: hero = Kael, the Exiled Heir; sword = Eclipse Fang with a sealed and an awakened form (this replaces the earlier sabres and the two-handed sword).

- [x] Game Animation Sample downloaded (2026-12-12) and 14 clips imported into Vaultborn.

## Next download: Mixamo (You, about 15 minutes)

Adobe, free, royalty-free in games. The Game Animation Sample has **no ledge hang or shimmy**.

1. https://www.mixamo.com, sign in with a free Adobe account.
2. Download **Hanging Idle**, **Braced Hang Shimmy**, **Braced Hang To Crouch**, **Freehang Climb**, and **Wall Run** if it exists.
3. Settings: **FBX Binary**, **With Skin**, **30 fps**, tick **In Place** when offered.
4. Save to `D:\work\prince-of-persia\Art\Animations\Mixamo\` and tell Claude.

## Play-test (You, any time)

0. **The quick way, without the editor:** double-click `PlayVaultborn.bat` ("Now" item 1). The steps below are for playing inside the editor.
1. Open `Vaultborn.uproject`. The editor opens straight into **L_FallenKingdom**, Stage 1 (since 2026-12-24; the palace court `L_Stage01` and the look room `L_LookRoom` are in the same folder). The first start takes a few minutes while Unreal prepares the new materials; it needs about 9 GB of free memory, so close other programs first.
2. Press **Play** (green ▶ in the toolbar) or **Alt+P**. Click inside the viewport so it takes the mouse.
   - The grey test gym is still there: **File → Open Level...**, then **Content → Vaultborn → Maps → L_ParkourGym**. All parkour moves are laid out there.
3. Controls:

   | Action | Keyboard / mouse | Gamepad |
   | --- | --- | --- |
   | Move | W A S D | Left stick |
   | Look | Mouse | Right stick |
   | Jump / vault / climb onto / run up a wall | Space | A / Cross |
   | Sprint | **Hold** Left Shift | Left stick click (toggle) |
   | Walk slowly (hold) | Left Alt | |
   | Dodge | Left Ctrl | B / Circle |
   | Draw the sword / put it away | **R** | D-pad up |
   | Change the sword's form (sealed ↔ awakened) | **F** | Left bumper |
   | While hanging: shimmy / climb up / let go | A D / Space / Ctrl | Stick / A / B |
   | Wall run | Run along a wall, Space toward it at an angle | |
   | Wall jump (during a wall run) | Space | A |

4. Console (**~** key): `vb.Debug.Movement 1` shows speed, state and FPS. `vb.Debug.Traversal 1` draws the ledge-detection lines.
5. **If it lags in the editor:** go to **Settings** (top right of the editor) → **Engine Scalability Settings** and click **High** instead of Epic. Alternatively, use the ▶ menu → **Standalone Game**, which runs faster than playing inside the editor window.
6. Press **Esc** to stop. Tell Claude what feels wrong.

## Next (Claude)

- [x] Game Animation Sample clips wired: vault, climb onto, ledge grab, climb up, walk / run / sprint, wall run, run up a wall (2026-12-19, autopilot-tested).
- [x] Realistic stand-in hero: the MetaHuman **Kellan** is the visible character (2026-12-19, autopilot-tested, 63 to 79 fps).
- [x] Our own MetaHuman hero (white hair, light skin) built by script and shown in game instead of Kellan (2026-12-19, look test: 65 to 81 fps).
- [x] Sword Eclipse Fang: models, materials, both forms, carried at hip and back, timed change of form (2026-12-23, autopilot-tested).
- [x] White hair's foil look fixed (2026-12-23).
- [x] Swept-back hair from MetaHuman Creator's library, bound to his head (2026-12-23, look test passed).
- [x] Steel-blue eyes through our own copies of the eye materials (2026-12-23, look test passed).
- [x] Hair silver instead of grey, stubble removed, the skin's lines drawn weaker (2026-12-23, look test passed). Pictures: `Saved\Screenshots\WindowsEditor\VBAuto_Look_Face.png`, `VBAuto_Look_Upper.png`.
- [ ] Hero rebuild for the new brief: a younger skin, hair and eye colour as part of the MetaHuman, height; then scars. Its last stage needs about 24 GB of free memory, which only fits with VS Code closed: "Now" item 3 above.
- [x] Sprint and course tests with the new hero and the sword (2026-12-23, passed).
- [x] Sword hand: the fingers close around the grip (2026-12-23, autopilot-tested).
- [ ] Sword handling, the rest: draw / sheathe / change-of-form animations (need a source); particles; ribbon as real cloth (since 2026-12-23 it hangs and flows as a bending chain).
- [x] Stand-in outfit in the design's colours: black, royal-blue stitching (2026-12-23). Trousers and shoes from the old stand-in were tried and dropped (they do not fit his body).
- [x] Hero's costume, second version: coat with standing collar, shirt band, arm plates and forearm guard, trousers, boots, gloves, belts, modelled on his body and shown in the game (2026-12-23; look, weapon, sprint and course tests passed).
- [x] Coat tails that swing (2026-12-24): 12 strips of bones in the skirt, held back by the air in a run, kept off his legs (D-030; sprint, course, look and weapon tests passed).
- [x] Silver embroidery (2026-12-24): the mark of the eclipse on his back, a small mark on the chest, a band of arches round the hem. Pictures: `Art\Characters\Ren\Outfit\Ren_Outfit_Back.png`, `Saved\Screenshots\WindowsEditor\VBAuto_Weapon_Sheathed_Back.png`.
- [ ] Costume, the rest: your look at the open coat; its tails watched in sprint, climb and wall run (tests owed); the coat falling straight over the seat; tails that also stay off the scabbard.
- [x] The hero can be seen in Stage 1 (2026-12-24): a soft light of his own that follows the camera and lights only him (D-031). Picture: `Saved\Screenshots\WindowsEditor\VBAuto_Look_Back.png`.
- [x] Audit of the hero, the picture and Stage 1 (2026-12-24): `GRAPHICS_AUDIT.md`. The game is now drawn at the real 1920x1080; the launcher opens Stage 1.
- [x] Hair: medium, layered, with a fringe, in silver (2026-12-24).
- [x] **Visual correction 2: the open coat** with a complete inner shirt, as a new outfit revision beside the old one (2026-12-25; look test passed, D-037). Owed: sprint, course and weapon tests with it.
- [ ] **Visual correction 3: outfit materials and embroidery** (its own UV layout and baked maps; vine-like silver along the edges) (next).
- [ ] Visual correction 4: hair detail by distance (measured), the younger face (needs your rebuild run, item 3), scars, blinking.
- [ ] Visual correction 5: cloth movement and the existing animations with the new coat; Chaos Cloth evaluated.
- [ ] Visual correction 6: hero light on and off compared; anisotropic filtering 16; measured with a cool card.
- [ ] Visual correction 7: the Chapter 01 entrance, "The Return", as one impressive area. Waits for a decision on professional architecture (item 1b).
- [ ] Visual correction 8: before and after pictures from the same cameras.
- [x] First level with real surfaces: Stage 1 "Forecourt of the Eclipse Gate", first version, the game starts in it (2026-12-23, look test passed on it). Since 2026-12-24 it is Chapter 04's court and no longer the start level.
- [x] Stage 1 light tuned (2026-12-23): fires no longer burn out, colder eclipse light, quieter tiles, start point clear of the sand.
- [x] Pictures of Stage 1 from fixed viewpoints, taken in the game (2026-12-23): `Saved\Screenshots\WindowsEditor\VBAuto_View_*.png`, eight pictures, the first one is what you see on Play.
- [x] Stage 1's fires look like fire (2026-12-23): a moving fire material on the bowls, mirrored in the pool. Seen in still pictures only; the movement is for you to judge on Play.
- [ ] Stage 1, the rest: run the parkour route; flickering firelight, sparks, stars, sound; more detail on the walls; then what the Stage 1 document asks for, once it is here.
- [ ] Tune the last ~10 % of foot slide at run and sprint (`vb.Debug.FootSlide 1`).
- [ ] Wire the sprint start / stop clips and the lean-into-turn clips (already imported).
- [ ] Jump start, fall and landing clips (P7c, already imported).
- [ ] Per-foot IK against the wall and a wall-run camera mode.
- [ ] Tune movement from your feedback.
- [x] Dodge plays the template dash clip (forward dodges); wall jump plays the template wall-jump clip.
- [ ] Backward-hop dodge clip.
- [ ] Combat, first step (roadmap C1): light combo with Eclipse Fang in the sealed form, hit detection, dodge invulnerability, training dummy. Then the awakened move set and the four abilities (C2), then a first enemy and HUD (C3).
- [ ] Stage 2 "Beneath the Eclipse" (`STAGE_02_DESIGN.md`): after combat, enemies, HUD and saving exist.

## Realistic graphics (You + Claude)

**Read `GRAPHICS_AUDIT.md` first**: it measures where the game stands and lists what is missing.

The grey gym is a **blockout**: grey shapes used to test sizes and gameplay. Stage 1 has real scanned surfaces from Poly Haven, but on simple pieces Claude generated; you judged it not realistic on 2026-12-24. Getting closer comes from:

- **Quixel Megascans**: photo-scanned stone, cobbles, wood and ruins, free on Fab.
- **A gothic architecture pack from Fab.** Pick it together; check price and license first.
- **Lumen lighting, volumetric fog, rain and post-processing**, set up in Unreal by Claude.

Getting assets from Fab needs **your Epic account**: open the Fab panel inside the editor, sign in, then click **Add to project**. Claude will confirm the exact menu location in UE 5.9 when we do this step.

## Optional

- [ ] Move the shader cache (DDC) from C: to D:. This sets the user environment variable `UE-LocalDataCachePath` = `D:\UE_DDC`, which needs your approval.
- [ ] Rename the folder `d:\work\prince-of-persia` to `d:\work\Vaultborn`. This is purely cosmetic. Do it with VS Code and Unreal closed.
- [ ] Create a private GitHub repository and push to it. This needs your GitHub account.
