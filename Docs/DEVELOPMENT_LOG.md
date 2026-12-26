# Development Log

Newest entries at the top. Each entry: what was done, what was decided, what was verified, what is still untested.

---

## 2026-12-26: Stage 01, Chapter 01 begins; turns and stops answer faster

Since 2026-12-25 the day-to-day record is kept in the progress files of the briefs
(`Docs/VisualOverhaul/PROGRESS.md` for the overhaul and the two locomotion passes,
`Docs/Stage01/Chapter01/PROGRESS.md` for the campaign's first chapter) and in their reports. This entry points there.

**Done today**
- The seventh brief (Stage 01, Chapter 01 "The Return") and its update on parkour, saved word for word in `Docs/Source/`.
- Milestone 1: the stage as it stands, 12 views in the low-memory picture mode and the same 12 at full quality, an
  audit against the brief, route and wall run measured with the new movement (`Docs/Stage01/Chapter01/Reports/M1_baseline_and_audit.md`).
- The brief's section 13: sprint quarter turn 184 to 195 cm of run-on (was 382 to 416), sprint turn back 0.67 to 0.73 s
  (was 1.08 to 1.13), sprint braking 100 cm (was 144 to 158). Decision D-038. Report:
  `Docs/Stage01/Chapter01/Reports/S13_turns_and_stops.md`.

**Verified**: mode 16, 20 of 20 cases within their limits at 60 and 30 steps a second; modes 1, 2, 5, 11, 12, 14, 15 passed.
**Not verified**: how the turns feel at full speed (stills only).

---

## 2026-12-25 (about 01:30): the open coat is in the game (visual correction, step 2); first push to GitHub

The user: "Continue", and later "Push to the github".

**Done**
- **The open coat**, a new outfit revision beside the closed one (asset registry A-015, D-037). A long black leather coat worn open, with lapels; a standing collar that slopes straight down under the jaw; a narrow waist; set-in sleeves with folds at the elbows and raised seams at the armholes; a half belt at the back; four separate tails (slit at the front, the back and both sides; 84 cm, on 16 chains of 6 links); midnight-blue lining on the inside only. Under it a separate fitted black shirt with a V neck and buttons, and two belts with buckles. Trousers, gloves, and ankle boots shaped on his feet. The blue cuffs, the arm plates, the forearm guard and the clasps are gone. The mark of the eclipse on the back and the arches round the hem stay.
- **One script, two revisions**: `Tools/Blender/build_ren_outfit.py --revision open` (default) or `closed`; each writes to its own folder (`Art/Characters/Ren/OutfitOpen/`, `Art/Characters/Ren/Outfit/`). `--tint` colours every part loudly, for finding faults.
- **The look script knows both** (`Tools/Unreal/setup_ren_look.py`, `VB_OUTFIT_REVISION`): the open coat is its own mesh (`SKM_Ren_OutfitOpen`), skeleton and eleven materials (`MI_VB_Ren_<slot>_Open`). `DA_Ren_Look` now points at it. The closed coat's assets were not touched; one run with `closed` puts it back.
- **Pictures**: the eight look-room views of the open coat are in `Docs/Captures/Kael_Visual_Fix/OpenCoat_Step2/`, same names and cameras as `.../Before/`. Both sets are 1280x720.
- **Pushed to GitHub**: `Zakaria2023/Vaultborn`, branch `main`, 59 commits and 1,652 large files (1.8 GB). The repo is **public**. Before pushing, Claude told the user that this publishes Epic's MetaHuman and mannequin files, which Epic's licence does not allow to be shared publicly as editable project files (the registry had said "keep any remote repository private"), and offered to wait until the repo was private. The user chose "Push public as it is". No passwords or keys were found in the history before the push. To take it back: make the repo private on GitHub.

**Findings**
- **Why coats flap at the armpit.** With bone weights taken from the nearest skin point, the leather round the armhole is tied half to the trunk and half to the arm, and that web lags behind the sleeve when the arm hangs: grey flaps on the upper arm. Smoothing the weights (24 and 90 rounds) did not help. A rule did: how far along the upper arm and how far from the arm's axis decides whether a point is sleeve or body (`set_in_sleeves`). The closed coat has the same fault in the game: holes at the armpit in `Before/VBAuto_Look_Upper.png`, half hidden by its plates.
- **The boots crumpled** when their insteps were pulled in before the step that guarantees no skin shows (`cover`): that step is only for rounded shapes and pushed the hollow out into lumps. Shaping now comes after it.
- **Shirt points jumped up to 3 cm** under the arms (sleeve weights next to trunk weights). The shirt is now left open there, where it is never seen.
- Two runs of the Blender script differ in a few counts (Blender orders some sets by memory address). So the closed coat was checked by running the old and the new script and comparing log lines, not files.
- The look test took 7 GB of memory at its peak. With 8.4 GB free the memory guard stopped it after six pictures; with 8.6 GB it passed with 1.7 GB to spare. Under 9 GB free it is a coin toss.

**Verified**
- Blender build of the open coat: exit 0, 82 s; 60,904 points, 75,156 faces; "boots: 0 skin points left uncovered"; "sleeves set in: 1557 of 4676 points"; with the arms down no shirt point jumps more than 1 cm. Previews viewed: quarter, back, boots, shoulder, armpit, reach.
- Closed coat rebuilt with the changed script: same log lines and counts as the committed script gives today (40,622 points, 55,670 faces).
- Unreal import in command mode: exit code 0, 102 s, 3.7 GB; "bind pose 462 bones, 342 shared with the body, largest gap 0.000 cm, largest turn 0.14 degrees"; "tails: 16 chains of 6 links (84.4 cm), 4 leg rods"; ten material slots; "done".
- Look test in the look room (second run): passed, marker found after 29 s. The game's own read-out: `SKM_Ren_OutfitOpen` (VBSwingingMeshComponent), skeleton `SKM_Ren_OutfitOpen_Skeleton`, 462 bones, 115,297 triangles / 79,013 points, 0 cloth assets, all materials `MI_VB_Ren_<slot>_Open`.
- Pictures viewed: Upper, Front, Back, Side, Face, HandFront, HandBack. (Eyes: written, not viewed; the eyes did not change.)
- Push: GitHub's `main` and the local `main` were the same commit afterwards.

**What the pictures show, honestly**
- Better: the silhouette is the sheet's (open coat framing a shirt, lapels, high collar, no plates, cuffs or clasps); the armpit holes are gone; the hands and the sword sit as before.
- Not good yet: the leather is one even scan everywhere, so he still reads as generated; no embroidery along the edges; a seam ridge crosses each upper arm; **from behind the coat clings to his seat** below the half belt instead of falling straight; the boots' insteps show soft pleats.

**Not verified, stated plainly**
- **Movement.** No sprint, course or weapon test has been run with the open coat. Whether the four tails behave, and whether the shirt or a leg shows through in a run, a climb or a wall run, is not known.
- The user has not seen it yet.
- The first run of the look test was stopped by the memory guard (free memory fell to 1.3 GB, the floor is 1.5); only Claude's own game process was stopped.

**Next**
- Step 3: the coat's own UV layout, baked maps and the vine-like silver along its edges. Before that, the movement tests when 9.5 GB is free, and the coat's fall over the seat.

---

## 2026-12-24 (afternoon): the audit; the game had been a stretched 720p picture; the launcher opens Stage 1

The user, on seeing Stage 1 in the game: "The rain and objects and all the design is not real at all and have 0 graphics install what u want for make it realstic even the charcters are not real". Then three briefs arrived: a graphics audit, a character pipeline investigation and a visual production correction (word for word in `Docs/Source/`). The newest one sets the order of work and takes back the open permission to install: ask before every purchase, download or install.

**Done**
- **Stage 1's route** (`L_FallenKingdom`): the bridge, the broken span, the court and the gates of Vareth at midnight, from a 39-piece kit (`Tools/Blender/build_fallen_kingdom_kit.py`, `Tools/Unreal/build_fallen_kingdom.py`), seven more Poly Haven surfaces and a night sky. Rain and lightning through a new actor, `AVBWeather`. The stage builder became a library that other stage scripts import (D-032, D-033).
- **Graphics presets** (`vb.Graphics.Preset`), a motion blur switch, recovery from a fall out of the world, and three more test runs (preset sweep, run to the goal, wall run).
- **A look room** (`L_LookRoom`): a plain grey level for before and after pictures of the hero (D-035). The eight "before" pictures are in `Docs/Captures/Kael_Visual_Fix/Before/`.
- **Hair**: `Hair_M_SideSweptFringe` (medium, layered, with a fringe) in silver, in place of the short white `Hair_S_SlickBack`, which stays in the project.
- **A read-out in the game** of what the hero, the picture and the level are made of: `vb.Debug.LookReport` (D-034).
- **The audit report**: `GRAPHICS_AUDIT.md`, ten sections plus the answers to the ten pipeline questions.
- **The launcher** `PlayVaultborn.bat` opens Stage 1 full screen (it opened the grey gym), at 1920x1080, 67% upscaling and a limit of 30 frames a second (D-036). Stage 1 is also the editor's and the game's start map.

**Findings**
- **The game was never drawn at the size asked for.** Windows display scaling (125%) made it see a 1536x864 desktop; the engine shrank every window to 1280x720 and Windows stretched it. One setting fixes it (`bAllowHighDPIInGameMode`). Every picture before today is 1280x720.
- **The graphics card overheats and cuts its own power**: 84 to 90 degrees, power halved, frame time tripled, within half a minute without a frame limit. With a limit of 30 every view held 33 ms.
- **The hero is half real.** Head and hair are a MetaHuman; the clothes are generated by a Blender script, with two tiling scans on ten materials. The face never moves. Details: `GRAPHICS_AUDIT.md` §1.
- **Stage 1 is simple generated geometry**: the cathedral is 827 triangles, a house 729 to 1,139. The rain is a drawn texture on a shell. The user's judgement is right.

**Verified**
- C++ build: succeeded (after one failed build with four errors in the new read-out, fixed).
- Run to the goal in Stage 1: 23 s, no fall. Wall run on the guard wall: starts.
- Look test in the look room with the new hair: passed, pictures viewed.
- Picture size after the fix: log line "picture 1920 x 1080", screenshot 1920x1080.
- The launcher, started as the user starts it: system resolution 1920x1080, Stage 1 loaded, the hero's look applied, both settings in force, clean exit.

**Not verified, stated plainly**
- 60 frames a second: not reached on this laptop today, not claimed.
- Hair movement in play; the recovery from a fall (no test run fell); the preset sweep (never run); the tuned lightning (pictures not viewed).
- The younger face: its last build stage is still waiting for free memory (`GRAPHICS_AUDIT.md` §8.2).

**Decided by the user (visual production correction)**
- The hero's name in the story is **Kael Vareth**; asset names keep "Ren". The coat is worn **open**. The palace court (`L_Stage01`) becomes **Chapter 04, The Courtyard of Souls**. "Combat and Campaign Vol. 02" leads on combat and controls.
- Order: inspect; open coat and inner clothing; materials and embroidery; hair and face; cloth movement; lighting and rendering; the Chapter 01 entrance; before and after pictures. No unrelated gameplay features during this milestone.

**Next**
- A new outfit revision with the open coat and a complete inner shirt; the current outfit stays as the fallback.

---

## 2026-12-24 (about 04:40): the stage documents arrived; Stage 1 is a different place than the one built

The user: "The attachments is is on the downloads folder on pdf file y can grap it from there".

**Done**
- Found in the user's Downloads folder and copied into `Docs/Source/`: `Stage_01_The_Fallen_Kingdom.pdf` (13 pages), `Stage_02_Beneath_the_Eclipse.pdf` (17), `The_Eclipse_Saga_Stages_03-20.pdf` (41), `Eclipse_Saga_Combat_and_Campaign.pdf` (34). The PDFs (73 MB) stay out of git; a text copy of each is in git beside them.
- Read in full: the Stage 01 document. Read in part: the campaign list and Stage 03 of the stages document; the controls, both melee kits, Stage 01's page and the build instructions of the combat document. The rest is kept as text for when its turn comes.
- The seven concept pictures of the Stage 01 document were taken out of the PDF (no PDF viewer is installed; a small script decodes them) and viewed: four of them so far (two city views, the hero sheet, a monster sheet).
- New: `STAGE_01_DESIGN.md` (requirements, the look, state, plan, three questions) and `CAMPAIGN_AND_COMBAT_DESIGN.md` (index of the two large documents and where they differ).

**The finding**
- The level built on 2026-12-23 as "Stage 1" (a sandstone palace court at dusk) was made without the document and **does not match it**. The document's Stage 1, "The Fallen Kingdom", is a rain-soaked Gothic city at midnight: bridge and gates, streets and market, rooftops, a courtyard fight in three waves, a cathedral tower, a boss in three phases, an altar. Twenty minutes, four enemy types, checkpoints.
- The court is not wasted: it fits chapter 4, "The Courtyard of Souls", if the user agrees.
- The hero sheet shows the coat hanging open over a shirt, with vine-like silver along the edges. As built it closes with clasps and carries three bold motifs.

**Next**
- Chapter 1, "The Return", as a real place: the entrance bridge and the main gates at midnight in the rain (`STAGE_01_DESIGN.md` §5).

---

## 2026-12-24 (about 04:05): the hero can be seen in Stage 1 (a light of his own)

**Why**
- In Stage 1 the fires and the gate are in front of the hero, so from the game's camera he was a black shape: no coat, no embroidery, no silver. The picture `VBAuto_Look_Back.png` of 03:13 shows it.

**Done**
- **A hero light** on the character (`AVBCharacter::HeroLight`, D-031): a soft, cool point light beside and above the camera. It lights only the hero and his sword (lighting channel 1), casts no shadow, does not bounce and does not light the stage. Everything the hero is made of (face, outfit, hair, costume pieces, sword) is put on that channel when play begins (`PutInHeroLight`).
- It keeps the same strength whether the camera is near or far (no falloff by distance), so he does not get brighter and darker as the sprint camera pulls back.

**Verified**
- C++ build: succeeded.
- Look test on `L_Stage01`: passed. `VBAuto_Look_Back.png` viewed: his shape, the mark on his back, the hem band and the blue cuffs can now be seen; the stage itself looks as before. `VBAuto_Look_Upper.png` viewed: the face is not over-lit.
- Weapon test in the gym (a bright scene): passed, `VBAuto_Weapon_Awakened_Back.png` viewed: nothing is washed out.

**Limits, stated plainly**
- The coat is black leather: the light shows its shape through highlights, it does not make it grey. In Stage 1 he is still a dark figure, as he should be at dusk.
- The awakened sword is carried across his back and covers part of the mark there. The sealed sword hangs at his hip and does not.
- Strength 1.2 was chosen from two scenes (Stage 1 and the gym). Other stages may want another value; it is one number on the component.

---

## 2026-12-24 (about 03:45): silver embroidery on the coat

The brief asks for "silver embroidery with original ornamental symbols". The coat was plain black leather.

**Done**
- **The mark of the eclipse on his back**, our own design, 23 x 31 cm between collar and belt: the sun's rim with the moon across it so that a crescent of sun is left, a crown of sixteen rays (long and short in turn), a fang pointing down below it (the blade he carries), and two horns that cradle the sun.
- **A small mark on his right chest** (rim and crescent only). His right, because the coat closes to his left of centre.
- **A band round the hem** on both halves of the tails: a row of 33 pointed arches under one straight cord, stopping short of the front edges and the back slit.
- How it is made (`Tools/Blender/build_ren_outfit.py`, `EMBROIDERY`): every line is a raised silver cord (0.5 to 0.7 cm wide, 0.16 cm high) laid on the coat's surface. Each drawing is a list of lines in centimetres; each point is dropped onto the leather by a ray and takes the bone weights of the leather under it, so the embroidery bends with his back and swings with the tails. It uses the silver trim material the edge bindings already use. 628 cm of cord, about 5,000 more points (the outfit has 40,626).
- Why cord and not a painted texture: the outfit's surfaces are tiled scans (one texture square per metre), so there is no place on a texture for a single drawing. Cord is real shape: it catches the light and stays sharp close up.
- Why 0.7 cm: at the camera's distance one screen dot covers about 0.5 cm of the hero. Thinner lines would flicker or vanish.

**Verified**
- Blender build: exit 0, 14 pictures; "embroidery: 628 cm of silver cord; the mark on the back at 1.00 of its drawn size (23 x 31 cm); 33 arches round the hem". `Ren_Outfit_Back.png` and `Ren_Outfit_Front.png` viewed: the mark is clean and whole, the band runs round both halves.
- Look script in command mode (99 s, 4.1 GB): bind-pose check passed (0.000 cm, 0.14 degrees), 10 material slots, "done".
- Game, weapon test (gym): `VBAuto_Weapon_Sheathed_Back.png` shows the mark on his back and the hem band at the game's camera distance; `VBAuto_Weapon_Drawn_Right.png` shows the chest mark and the band from the front.
- Game, sprint test: the band stays on the hem while the tails stream behind him (`VBAuto_SprintSide.png`, `VBAuto_Jog.png`). Tails from rest / lifted: 31 / 13 cm at 600 cm/s, 23 / 17 cm at 850 cm/s.
- Game, look test on `L_Stage01`: passed, "body look DA_Ren_Look applied (5 parts)".

**Limits, stated plainly**
- **In Stage 1 his back is mostly in shadow** from where the camera starts (the fires are in front of him), so the mark on the back is hard to see there. It shows well in the gym's light. That is a matter of the stage's light, not of the coat.
- The embroidery is bold cord, not fine thread: three motifs, no small script along the edges, nothing on the sleeves or the collar.
- The design is Claude's reading of the brief (eclipse, fang). The user has not seen it yet.

---

## 2026-12-24 (about 03:30): the runner scripts are in the project; the hero rebuild waits for memory

**Done**
- The four scripts that start Unreal for Claude's work are now in git, in `Tools/Run/` (D-028): `run_cmdlet_py.ps1`, `run_editor_py.ps1`, `run_auto_safe.ps1`, `rebuild_ren.ps1`. Each one watches the PC's free memory and stops its own Unreal process, and only that, when memory runs short. They used to sit in a temporary folder that Windows emptied in the middle of a session. All four have been used for real runs.

**The hero rebuild with the younger skin: not finished**
- The first two stages (design, cloud) ran on 2026-12-23 and are saved in `MHC_Ren.uasset`, which is **not committed**.
- The last stage (build) was stopped by the memory guard twice: started with 16.3 GB free (stopped after 243 s) and with 22.3 GB free (stopped after 240 s, 1.0 GB left). Nothing was saved by either run, and nothing is broken: the hero in the game is the one from before.
- The build needs about 24 GB in all. With everything closed except VS Code the PC has about 22 GB, so it does not fit while VS Code is open. The earlier figure of 16 to 17.5 GB in this log was too low.
- How to run it: close VS Code and the other programs, open PowerShell, run `powershell -ExecutionPolicy Bypass -File D:\work\prince-of-persia\Tools\Run\rebuild_ren.ps1 -From build` (about 6 minutes), then open VS Code again. Claude then runs the look script and the look test and judges the face from the pictures.

---

## 2026-12-24 (about 03:15): the coat's tails swing

The user's direction: big visible steps. Until now the coat's tails were glued to the leg bones.

**Done**
- **The coat's skirt carries its own bones**: 12 chains of 5 links (13.3 cm each, 67 cm from hip to hem), six round each half of the coat (the coat is split at the front and at the back). `Tools/Blender/build_ren_outfit.py` builds them, weights the skirt to them and measures a rod down each thigh and shin (9 to 14 cm thick), all written into `Ren_Outfit.json`.
- **A new component moves them in the game**: `UVBSwingingMeshComponent` (D-030). It takes the body's pose bone by bone and swings the chains on top of it: they hang from the hips, fall, are held back by the air, stay joined side by side like one sheet, bend without folding, and are kept off his legs and above the floor.
- The outfit now has **a skeleton asset of its own** (`SKM_Ren_Outfit_Skeleton`, 422 bones, 342 shared with the body), so Epic's MetaHuman skeleton stays untouched.
- How the tails behave is data in the look asset (`FVBClothSwing`), set in `Tools/Unreal/setup_ren_look.py` (`TAIL_SWING`).
- The sprint test now reads how far the tails' ends are from rest and how far they are lifted, turns off the real keyboard and mouse while it runs (a key pressed by the user had slowed the hero to a walk in one run), and takes a side picture and a picture from behind after the stop.

**What went wrong on the way, and the fixes**
- First version: every leg push gave a tail the leg's full speed, so the tails flew up to hip height at a walk. Fixed: of a push the tail keeps 15 % as speed (`bounce`).
- Second version: in a run his heels tucked the hems up link by link, and the coat looked like a short jacket (pictures of 2026-12-23 18:30). Cause: a push moved only the point that was hit, so a chain could fold up on itself. Fixed in three parts: a chain may bend at most 35 degrees from link to link (`max_bend`); a push travels up the chain, so a leg swings the whole strip out; and every link is set to its exact length last, so the coat is never drawn shorter than it is.
- The air now holds a tail back by the square of its speed (`trail_speed` 700 cm/s): hardly anything at a walk, a clear trail at a run. Before, it held back in proportion to the speed and the tails hung on his heels.
- A stalled frame (taking a picture stalls the game) made the tails hang anew. Now they only do that after a jump to another place.

**Verified**
- Blender build: exit 0, 51 s, 14 pictures; "12 loose chains of 5 links of 13.3 cm", "skeleton: 421 bones, 80 of them new", 35,670 points. Pictures `Ren_Outfit_Tails_Quarter.png` and `Ren_Outfit_Tails_Back.png` viewed: the skirt opens like a bell and bends smoothly, no tears.
- C++ build: succeeded, no errors or warnings from project code.
- Look script in command mode: "outfit bind pose: 422 bones, 342 shared with the body; largest gap 0.000 cm, largest turn 0.14 degrees", "tails: 12 chains of 5 links (67.4 cm), 4 leg rods, kept 0.3 cm off them", "done" (91 s, 4.2 GB).
- Sprint test (gym, 7.4 GB): "follows CharacterMesh0 on 80 of 422 bones; 12 loose chain(s) of 72 bone(s), 4 blocker(s)". Tails' ends from rest / lifted: standing 5 / 0 cm; run at 600 cm/s 18 / 9 cm; sprint at 850 cm/s 31 / 19 cm; 17 / 4 cm two seconds after the stop.
- Pictures viewed: `VBAuto_SprintSide.png` (the coat is long and its tails stream behind him to the knee), `VBAuto_Jog.png` (long coat from behind, the back slit opens as a leg swings back, the lining shows), `VBAuto_Stop.png` (standing, the coat hangs to mid-calf).
- Course test (vault, mantle, run up a wall): marker found, pictures viewed, the tails fan out and stay whole. Look test on `L_Stage01` and weapon test: passed, "body look DA_Ren_Look applied (5 parts)".

**Limits, stated plainly**
- **This is not cloth simulation.** The skirt is moved by 12 strips of bones. It swings, trails and opens, but it does not wrinkle or flutter, and only the skirt moves: the coat's body, sleeves and collar still follow the body's bones.
- **Only the legs and the floor block the tails.** The sword on his hip, his hands, walls and enemies do not. A tail can pass through the scabbard.
- A strip can lie a little way inside a leg for a moment in a fast move (the length of the coat wins over the leg).
- After a stop the right half rests against his right leg in the stance he stops in (17 cm from the built shape); it looks natural, but it is not the built shape.
- Judged from still pictures only. How it looks in motion is the user's call on Play.
- One importer note stays: "Imported skeleton has some invalid bind poses"; the bind-pose check of the look script passes all the same.

---

## 2026-12-23 (about 17:30): silver hair, a younger face, no stubble

The user's answer to "what first?": "Yes fix the hair and face".

**Why the hair was grey**
- MetaHuman Creator's "whiteness" stood at its maximum, and the hair was still ash grey. Epic's hair material builds white strands for ageing hair: they keep some pigment (0.05 for the lightest strand, 0.15 for the darkest; material function `MF_Hair_SaltAndPeper`), and the engine's hair colour turns that into a mid grey of about 0.3 on a scale where 1 is white.
- Fixed in our own hair material instance, written by `Tools/Unreal/setup_ren_look.py`: pigment 0.0003 to 0.0012 (a colour of 0.8 to 0.9), the cream tint taken out (`Desat` 1), the soft scatter at its maximum (`Scatter` 1). Epic's files are not changed.

**Why the face looked older than the design's 25 to 30**
- His face is a blend of two of Epic's preset faces. His skin (pores, lines, blemishes) came with the older one, a man in his forties: forehead lines and crow's feet. On top of that he had dark stubble, which the design sheet does not show.
- Done now, in the look script: the stubble (beard and moustache) is left out, and our own copies of the three built skin materials draw the skin's relief at 45 % of its depth. Epic's files are not changed; `GROOMS_LEFT_OUT = ()` and `SKIN_VALUES = None` bring both back.

**Verified**
- Look script in command mode (40 to 52 s, 2.3 GB), three runs: "skin: our copies of the skin materials on 3 slot(s) of the face", "DA_Ren_Look: ... 3 groom(s)", "done".
- Game on `L_Stage01`, look test, three runs: "body look DA_Ren_Look applied (5 parts)", eight pictures each, no material error in the log. Game memory 6.5 GB.
- Pictures viewed: `VBAuto_Look_Face.png`, `VBAuto_Look_Eyes.png`, `VBAuto_Look_Upper.png`, `VBAuto_Look_Front.png`, `VBAuto_Look_Back.png`. The hair is light silver, clearly lighter than before. The forehead lines are faint, the chin is clean, the pores are still there (no wax look). He reads as a man of about thirty.

**Limits, stated plainly**
- **The hair is silver, not pure white.** The second and third run (lighter pigment, more scatter) changed little: the rest is how the engine lights hair. A single white strand reflects only part of the light, and this stage's light is dusk. In daylight it will be lighter. Pure white would need a glow added to the hair, which looks wrong in the dark; not done.
- **The face is smoothed, not replaced.** The lines are drawn weaker; the skin underneath is still the older man's, and the shape of the face (brow, eyes) did not change.
- A first game test was stopped by the memory guard (free memory fell to 1.1 GB). It ran once the user had closed programs.

**Prepared, not run**
- `Tools/Unreal/build_ren_metahuman.py` has a new setting, `FACE_TEXTURE = 28`: the skin of the younger of the two preset faces. It takes effect at the next rebuild of his MetaHuman (design, cloud and build stage; about 16 GB of free memory, which the PC did not have: 10.6 GB at 17:40). That rebuild should also carry the swept-back hair, the eye colour and his height, so it is one job and not two. After it, raise `SKIN_VALUES` in the look script again: a young skin does not need its lines weakened.

---

## 2026-12-23 (about 15:30): the bowls burn with fire, not with glowing cones

**Done**
- **A fire material, `M_St1_Flame`**, built by `Tools/Unreal/build_stage01.py` (`flame_material`). It is not a particle effect. The flame mesh is a shell, and the material eats most of it away with two cloud patterns that drift upward at different speeds; what is left is the fire. It is solid low down and breaks into tongues toward the tip, yellow-orange in the middle and low, red where it is thin, and it fades out toward its outline.
- **Why a solid cut-out surface and not a see-through one:** see-through surfaces do not appear in reflections, and the fires mirrored in the pool are half of this stage's look. The edge is made of single dots (dithering) over a narrow band, so it reads as soft without showing grain.
- **A cloud picture of our own, `T_St1_FlameNoise`** (512 px, three patterns, repeats without a seam), drawn by `Tools/Blender/build_stage01_kit.py` (`make_flame_noise`). Nothing was downloaded.
- **The flames are wider and their foot is sunk into the bowl**, so the fire leaves the coals at its widest. The gate viewpoint moved 1.6 m sideways: a fire stood right in front of it.

**Two mistakes on the way, both found in the pictures**
1. The first run showed no flames at all. Unreal turns a picture's up-down direction over on import, so the material took each flame's foot for its tip and removed nearly everything. The material now measures height the right way round, and the patterns drift up, not down.
2. The second run showed fire, but burnt out to white and grainy, and as a diamond shape up close. Brightness went from 9 to 2, the colours became deeper, the dotted edge narrower, the pattern more stretched upward.

**Verified**
- Level rebuilt in command mode four times (20 to 57 s, 2.2 GB), each time "placed 180 pieces and 12 props", "built", "done". No C++ change.
- Game on `L_Stage01`, level views test, four runs, each "level views done", game memory 6.5 to 6.6 GB. No material error in the log.
- Pictures viewed after the last run: `VBAuto_View_Start.png` (fires along the pool under the eclipse, what Play shows), `VBAuto_View_5_Pool.png` (fires and their reflections), `VBAuto_View_2_Gate.png` (fires close to the camera), `VBAuto_View_1_Court.png` (the court's twelve fires from above). They read as fire at every distance.

**Not verified, known limits**
- **The movement was not seen**: the tests take still pictures. That the patterns drift follows from how the material is built; how it looks in motion is for the user to judge on Play.
- Up close the tips show a few dark red specks, and a flame is still one shell: seen from straight above it is a ring. No sparks, no smoke, no heat shimmer, no sound.
- The firelight on the walls does not flicker yet.

---

## 2026-12-23 (about 15:15): pictures of Stage 1 from fixed viewpoints

**Done**
- **A new test mode, `vb.Debug.AutoRun 9` ("level views").** It takes a picture of the game exactly as the player gets it at the start, then looks through every camera that the level holds for this purpose and takes a picture through each (`AVBCharacter::TickAutoLevelViews`). Such a camera is an ordinary camera actor tagged `VBView`; the tag after it is the view's name.
- **Seven viewpoints for Stage 1**, written in the layout file by `Tools/Blender/build_stage01_kit.py` and placed by `Tools/Unreal/build_stage01.py`: the whole court, the gate, the arcade, the parkour route, the pool, the view back from the gate, and the hero where the game starts. Any later stage gets its pictures the same way, without new code.

**Verified**
- C++ build: succeeded. Level rebuilt in command mode (33 s, 2.2 GB): "placed 7 picture viewpoints", "built", "done".
- Game on `L_Stage01`: "level views: the start view and 7 camera(s)", eight pictures, "level views done". Game memory 6.5 GB.
- **The first view is right** (it was the open point of the entry below): `Saved\Screenshots\WindowsEditor\VBAuto_View_Start.png` shows him from behind in his coat at the head of the pool, the braziers leading to the stairs and the gate, and the whole black sun with its corona above the gate.
- The other pictures, same folder: `VBAuto_View_1_Court.png`, `VBAuto_View_2_Gate.png`, `VBAuto_View_3_Arcade.png`, `VBAuto_View_4_Route.png`, `VBAuto_View_5_Pool.png`, `VBAuto_View_6_FromGate.png`, `VBAuto_View_7_Hero.png`.

**What the pictures show is still weak**
- The flames are plain glowing cones; close to the camera (the gate view) that is obvious.
- The court's outer walls are large flat faces: one stone texture, a tile band on top, no cornice, no wear, no dirt where wall meets floor.
- The wall behind the start is lit flat by the eclipse and looks pale next to the rest.
- The sky is an even dark blue: no stars, no clouds.

---

## 2026-12-23 (about 15:00, 3 of 3): Stage 1's light is tuned

The first version's pictures showed the fires burning out to white. This is the fix, built into the level and seen in the game.

**Done** (`Tools/Unreal/build_stage01.py`, `Tools/Blender/build_stage01_kit.py`)
- **Fires** at 18 % of the layout file's strength, the flames' own glow at a fifth, less bloom (the halo round bright things). Why so much less: the eclipse gives only 2.5 lux, and at full strength a brazier lit the floor 35 times brighter than that. Now a fire is a warm pool about five times brighter than the cold light round it.
- **Eclipse light** a little weaker (70 %) and bluer: the wall that faces it, behind the player's start, had come out as bright as by day.
- **Our own tiles** taken back (less colour, a little darker): they were drawn, not photographed, and shouted over the scanned stone beside them.
- **Start point** 4 m further into the court: he no longer starts standing on a sand drift, and the wall behind him no longer pushes the camera in.
- **First view tilted up by 7 degrees**, so the eclipse above the gate is in the picture when the game starts. (Unreal takes the first view direction from the player start's tilt; the hero himself always stands upright.)

**Verified**
- Layout file made again: only three numbers changed (the start point twice, the sky card that follows it).
- Level rebuilt in command mode, twice (58 s and 77 s, 2.2 GB): "placed 180 pieces and 12 props", "built /Game/Vaultborn/Maps/L_Stage01", "done".
- Look test in the game on the level after each rebuild: passed.
- Picture `Saved\Screenshots\WindowsEditor\VBAuto_Look_Back.png`: a court at dusk, a warm pool of light round every brazier, the fires mirrored in the water, the gate lit from below, the black sun with its white corona above it. Nothing burns out to white. `VBAuto_Look_Front.png`: the wall behind the start is dim, the tiled niches read as tiles.
- Frame rates in the last run: 48 to 58 with the whole figure in view, 28 to 30 close on the face. The PC was short of memory during the run (2 GB free), so these are low readings, not a fair measurement.

**Not verified**
- **The first view as the player gets it** (tilted up) has not been seen in a picture: the look test sets its own cameras, and its camera still cuts the top of the eclipse off.

**Known limits** (unchanged from the first version)
- Flames are plain glowing shapes: no fire effect, no smoke, no stars, no sound.
- The walls are large flat faces of one stone texture; close up they look plain.
- Nobody has walked the level or run its parkour route. No enemies, no story events, no end of level. The Stage 1 design document is still missing.

---

## 2026-12-23 (about 15:00, 2 of 3): the outfit's second version, and its first tests in movement

**Done**
- **Collar.** A real standing collar, 8 cm high at the back, sweeping down under his chin to an open V where the coat closes; silver edge, blue inside.
- **Shirt.** A fitted black neck band, 4 cm high, closes the throat inside the collar (skin showed there before). A thin layer of the same cloth lies over his collarbones and shoulder tops under the coat.
- **Armour, asymmetric as the brief asks.** On the right, the sword arm: two overlapping silver plates on the upper arm. On the left: a guard round the forearm. Each has a raised rim.
- **The coat's body hangs.** It no longer follows every muscle: between chest, belt and hips it is pulled taut like leather (up to 3 cm further out than before).
- Boots overlap more at the ankle (skin showed there with a bent knee). The coat bends more softly at the joints.
- **His body under the clothes is no longer drawn** (`UVBBodyLook::bBodyCovered`): the outfit covers all of it, and drawn it could only poke through. The game now builds him from 7 parts instead of 8.

**Found on the way**
- **His body has no neck.** MetaHuman removed the body's skin above 144 cm (under the T-shirt it built), and the neck and a piece over the collarbones belong to the head's model. The first collar had nothing to shape itself on and crumpled. The script now counts the head's neck as part of his shape.
- **A fault in my test, not in the outfit.** For a long while the previews showed skin at both shoulders when he lifted his arms. The cause: in Blender his head arrives with a skeleton of its own, and the pose test moved only the body's skeleton, so the head's piece over the collarbones stood still while the coat moved. The test now moves every skeleton, and the patches are gone. In the game all parts share one skeleton, so it never happened there.
- **No plate on the shoulder joint.** Three versions were tried; each cut into the coat or tore as soon as the arm went up, which it does in every climb. The plates sit on the upper arm instead, starting 10 cm below the joint. This departs from the design sheet's shoulder plate.
- The silver edge of the collar had small bites in it where a flat band dipped into curved leather. The band is now laid onto the leather and ends at the collar's front corners.

**Verified**
- Blender build: "outfit: 35670 verts, 51995 faces"; "boots: 0 skin points left uncovered"; both arms lifted 120 degrees: 2 of the head's points below the neck have no cloth over them (deep in the fold).
- Unreal import in command mode (147 s, 2.3 GB): "outfit bind pose: 342 bones, 342 shared with the body; largest gap 0.000 cm, largest turn 0.14 degrees"; "DA_Ren_Look: body (covered by the clothes: not drawn), face, 1 clothing part(s), 5 groom(s)".
- C++ build: succeeded.
- **Game, for the first time in movement:** look test on Stage 1 ("body look DA_Ren_Look applied (7 parts)"), weapon test, sprint test and the parkour course in the gym (vault, climb up, wall climb): all four passed. Game memory 6.6 to 7.4 GB.
- Pictures: `Saved\Screenshots\WindowsEditor\VBAuto_Look_Upper.png` (collar, shirt, clasps, forearm guard), `VBAuto_Weapon_Drawn_Right.png` and `VBAuto_Weapon_Awakened_Right.png` (the whole figure in good light: arm plates, guard, blue cuffs, belts, tails with the blue lining), `VBAuto_Look_Back.png` (in the stage). Design views: `Art\Characters\Ren\Outfit\Ren_Outfit_*.png`.

**Known limits**
- The coat's chest still reads as fitted leather, not as a loose coat. A looser cut with folds needs cloth simulation.
- Under a lifted arm the coat makes a few sharp creases at the armpit.
- The tails follow the legs; they do not swing.
- No embroidery. The armour is plain plates without ornament, and there is no shoulder plate (see above).
- The pictures taken in movement are small and blurred. Nobody has yet looked closely at the outfit in a climb or a wall run, and you have not played with it yet.
- His hair looks grey, not silver-white, in the warm firelight of the stage.

---

## 2026-12-23 (about 15:00, 1 of 3): the sword's ribbon hangs and flows

**Done**
- The ribbon on the pommel was one stiff strip that swung as a whole. It is now **a chain of seven points** pinned to the pommel ring: each point falls, is held back by the air, and stays one link's length from the point above it. The ribbon's mesh is bent along that chain (Unreal's "spline mesh"), so it hangs in a curve and trails behind the hilt when he moves (`AVBWeapon::UpdateRibbon`, D-022).
- The chain keeps 16 cm away from his upright middle line, so the ribbon does not pass through his body. When the sword changes place at once (hand, hip, back) the chain goes with it and feels no jerk.
- `Tools/Unreal/setup_eclipse_fang.py`: the weapon material is marked for bent meshes (without it Unreal draws the ribbon with a grey default material and logs "missing usage flag SplineMeshes"), and the script loads the mesh tools itself when it runs in command mode (D-028).
- The sprint test now also logs how far the ribbon leans from hanging straight down.

**Verified**
- C++ build: succeeded.
- Weapon test (`vb.Debug.AutoRun 7`, gym): passed, 20 pictures; no "missing usage flag" line in the log any more. Pictures `Saved\Screenshots\WindowsEditor\VBAuto_Weapon_Drawn_Right.png` (short ribbon on the sealed sword), `VBAuto_Weapon_Awakened_Right.png` (the long ribbon hangs from the pommel down past his knee in a soft curve), `VBAuto_Weapon_Sheathed_Left.png`.
- Sprint test (`vb.Debug.AutoRun 5`): the ribbon leans 24 degrees standing, 73 at the start of the sprint, 162 at full speed (850 cm/s), 76 slowing down, 37 two seconds after he stops.

**Known limits**
- It is not cloth: the ribbon bends as one smooth curve and does not fold, flutter or wrap round things.
- 162 degrees at full sprint means the short ribbon whips up above the hilt for a moment. Nobody has watched it in motion yet; if it looks restless, the air drag (`RibbonDrag`) is the value to raise.
- Standing, it rests against his hip (24 to 37 degrees) and does not hang quite straight.

---

## 2026-12-23 (afternoon, later): Stage 1 exists as a level, and the game starts in it

**Done**
- **`L_Stage01`, the Forecourt of the Eclipse Gate** (asset registry A-012): a palace court of Vareth, 56 x 40 m, under a black sun with a white corona. A long pool down the middle with braziers along it, an arcade with tiled walls on one side, a raised terrace with stairs, and at the far end the domed gate between two towers. Ruin dressing: broken wall bays, fallen and broken columns, rubble, sand drifts, boulders, jars, lanterns. Along the west wall a parkour route sized from the gym's measured moves: two low walls to vault, a flat wall to run along, plinths with gaps to jump, the terrace edge.
- `Tools/Unreal/build_stage01.py` (D-027) builds all of it from `Art/Environment/Stage01/stage01_layout.json`: 11 materials from Poly Haven scans and our own tiles, 29 kit meshes, 6 scanned props, then 180 pieces, 12 props, 15 fire lights, the eclipse (one shadow-casting light and a sky card), sky, fog, a fixed exposure and the player start.
- **The game and the editor now start in Stage 1** (`Config/DefaultEngine.ini`). The grey gym `L_ParkourGym` stays in the project as the test level; the automatic tests name it themselves.

**Found on the way**
- **Nanite.** Unreal's importer switches Nanite (its system for very dense meshes) on for every mesh. The eclipse card's see-through material cannot be drawn by it (log: "Invalid material [MI_St1_Eclipse] used on Nanite static mesh"), and preparing 36 meshes for it at game start took the first game run over the memory limit (7.5 GB after 22 seconds). It is now off for the kit and the props (`NANITE = False`); a dense prop can get it back later, one mesh at a time.
- **A boulder in four copies.** Poly Haven's `boulder_01` holds its four detail levels as four objects in one file; imported as one mesh they lie on top of each other. The script now reads the object names from the file and builds one mesh with real detail levels (37,393 / 19,805 / 10,625 / 5,818 points).
- **Command mode** (D-028): the mesh helper is only there after its module is loaded (`editor_tool()`), and an actor must be placed by class, not "from an asset".
- Two pieces (the stairs and the lattice screen) arrive without their own collision shape; the script uses the mesh itself as collision and says so in its log.
- The memory guard stopped several builds. Every run keeps what it has imported, so short repeated runs finished the job (3, then 15, then 29 meshes, then the props, then the level).

**Verified**
- Build log (`Saved/Logs/VBStage01.log`): 11 materials, "kit: 29 meshes", six props with their sizes, "placed 180 pieces and 12 props", "built /Game/Vaultborn/Maps/L_Stage01", "done"; no piece's size differs from the layout file. Last run: 21 seconds, 2.3 GB.
- Standalone game on `L_Stage01`, look test (`vb.Debug.AutoRun 6`): passed, eight pictures. Game memory 6.7 GB at its peak. Frame rate with the whole figure in view: 68, 73, 69.
- Picture `Saved\Screenshots\WindowsEditor\VBAuto_Look_Back.png`: he stands in his coat at the head of the pool, the braziers lead to the stairs and the gate, the black sun hangs above the gate. It reads as a place, not a test room.

**Known limits (what the pictures show is wrong, and what is missing)**
- **The fires are far too bright**: the floor round the braziers and the front of the gate burn out to white, and the warm light drowns the cold eclipse light. The fix (fires at 18 % strength, weaker flame glow and bloom) is written in the script but the level has not been rebuilt with it yet: Unreal did not fit into memory any more that afternoon.
- The test camera cuts the eclipse off at the top; he starts standing on a sand drift. Also fixed in the script (start point 4 m further in, first view tilted up), also waiting for the rebuild.
- Our own tiles look more drawn than the scanned stone beside them.
- Flames are plain glowing shapes: no fire effect, no smoke, no stars, no sound.
- Nobody has walked the level yet. The parkour route is sized from the gym's measurements but has not been run in the game (the autopilot's course is made for the gym).
- No enemies, no story events, no end of level. It was built before the Stage 1 design document arrived (still missing).

---

## 2026-12-23 (afternoon): the hero wears his coat

**From the user:** "Do not go tiny tiny steps every single time i want to start to see the stage one and the char design ... i want to see something visual now". In the question that followed: "Claude builds them now" for the hero's clothes and "Yes, download" for free Poly Haven scans. So this step is a big one: the whole outfit at once, on his real body, instead of waiting for a bought asset.

**Done**
- **The outfit is in the game.** `SKM_Ren_Outfit` (asset registry A-013): long black leather coat with a standing collar, a closing off to one side with a silver strap and four clasps, royal-blue lining on tails, collar and turned-back cuffs, silver edge bindings, black trousers, boots with straps, gloves, a main belt and a slanted sword belt. It replaces MetaHuman's T-shirt and shorts. The Blender side (`Tools/Blender/build_ren_outfit.py`, D-025) was the commit before this one; this is the Unreal side.
- `Tools/Unreal/setup_ren_look.py`: imports the outfit onto the body's own skeleton, **refuses it unless its bind pose matches the body's bone by bone**, makes its ten materials and puts it into `DA_Ren_Look` instead of the built clothes.
- **One material for every scanned surface** (D-026): `M_VB_Surface`, built by the new shared helper `Tools/Unreal/vb_assets.py` (texture import, the material, its instances). The coat is Poly Haven's leather scan with its brown taken out and black put in (the value `OwnColour`), the trousers a heavy cloth scan; the silver, the blue lining and the soles are instances of the same material. Stage 1 uses the same helper.
- **Asset scripts now run in Unreal's command mode** (D-028): about 2 GB of memory and under a minute, instead of the editor's 8 to 9 GB. Without that, nothing of this day could have been built next to the other programs on this PC.

**Found on the way**
- Without a graphics device Unreal refuses to compile a material ("this editor has no renderer"). `vb_assets.finish_material` then saves it uncompiled; it is compiled the first time a run with graphics loads it, and a mistake in its graph would show up there.
- In command mode a skinned mesh cannot be placed in a level to measure its bones. The bind-pose check reads the bones from the mesh asset itself.

**Verified**
- Script (`Saved/Logs/VBRen_look.log`): "outfit bind pose: 342 bones, 342 shared with the body; largest gap 0.000 cm, largest turn 0.14 degrees"; "10 material slots (Ren_Coat, Ren_Lining, Ren_Accent, Ren_Trousers, Ren_Gloves, Ren_Belt, Ren_Silver, Ren_Trim, Ren_Boots, Ren_Sole)"; "clothes: the outfit instead of the built ['MHC_Ren_Outfits']"; "done".
- Standalone game, look test (`vb.Debug.AutoRun 6`), run on the new Stage 1 level: "body look DA_Ren_Look applied (8 parts)", all eight pictures taken.
- Pictures (`Saved\Screenshots\WindowsEditor\VBAuto_Look_*.png`): from behind, the long coat falls to mid-calf with the split tails, silver binding and a blue edge at the split; from the front and close up, the standing collar with blue inside and a silver rim, the silver closing strap and clasps, blue cuffs with a silver edge, the sword at the hip with his left hand on the scabbard. It reads as the design's figure: black, royal blue, silver, white hair.
- Frame rate in those pictures: 68, 73, 69 (whole figure), 60 (upper body), 43 (face), 29 (eyes), 60, 60 (hand). Measured on the stage, which costs more than the gym, so the numbers cannot be compared with the earlier look tests.

**Not tested yet**
- **Movement.** The course, sprint and weapon tests have not been run with the outfit. Each needs about 9 GB of free memory and the PC had 1 to 5 GB (VS Code 7.5 GB, a Node dev server 4 GB, VS Code's C++ checker 3 GB). So it is **not known yet** whether skin shows when he runs, climbs or hangs. In Blender's stride pose a small triangle of skin shows at the right shoulder beside the collar and a sliver at the left ankle between boot and shaft.

**Known limits**
- A patch of skin shows at the throat inside the collar: there is no inner shirt yet.
- The coat's body is cut close (it reads as tight leather). The tails follow the leg bones and do not swing: no cloth simulation yet.
- No embroidery, no silver shoulder plate or forearm guard, no scars.
- The fingers of his left hand were posed for the scabbard without a coat (see the entry below); against the thick coat they have not been looked at closely.

---

## 2026-12-23 (late night): his left hand rests on the scabbard; false errors in `Vaultborn.Build.cs`

The design says: with the sword at the hip, the left hand rests on the scabbard (`CHARACTER_DESIGN.md` §8). Until now the left arm hung straight down across the hilt. No download was needed for this one.

**Done**
- **Data on the weapon** (`FVBWeaponFormData`): `RestHand` (which hand, and where the weapon sits relative to it; same meaning as the other mounts) and `RestHandPose` (its fingers). Only the sealed form has them: the awakened form is carried on the back.
- **Worked out by `Tools/Unreal/setup_eclipse_fang.py`**: the hand holds the scabbard 12.5 cm down from the sword's pivot, between the scabbard's mouth and its first silver band: palm on the outer flat, fingers across it and closed under the edge, thumb over the top beside the guard. The finger solver that closes the sword hand now also works for the left hand (its bones are the right hand's mirror image). The script refuses to save a rest the arm cannot reach.
- **Applied in C++** (D-024, `FVBAnimInstanceProxy`): after the Animation Blueprint's graph has made the pose, the engine's two-bone solver (`AnimationCore::SolveTwoBoneIK`) bends the left upper arm and forearm until the wrist is at the scabbard, the elbow going back and a little outward; the hand takes the rest's rotation; then the fingers close. New engine module in `Vaultborn.Build.cs`: `AnimationCore` (that solver).
- **When** (`UVBAnimInstance`): the sword is put away and not changing form, he is on the ground, not dodging, and moves at walking speed or less (260 cm/s; the jog is 600). After a quarter of a second of that the hand travels to the scabbard in 0.3 s, eased; it leaves as fast when he starts to run, jumps, climbs, dodges or draws.
- Tests: the look test (`vb.Debug.AutoRun 6`) has two more pictures, `VBAuto_Look_HandFront` and `VBAuto_Look_HandBack`; the sprint test (`vb.Debug.AutoRun 5`) logs how far the hand is on the scabbard at every phase and takes a picture after stopping (`VBAuto_Stop`).

**Found on the way**
- Mirroring the sword hand's hold (blade leaning 30° toward the fingers) would have bent the wrist 43° toward the thumb, which no wrist does. Checked outside Unreal before building anything; with the fingers 8° off square the wrist is straight (3°).

**Verified (standalone game)**
- C++ build: succeeded. Script: "rest: left wrist at 23.5, -1.8, 104.8 in body space, 39.1 cm from the shoulder (the arm is 55.0 cm long)", "done".
- Look test pictures: the left fist is closed around the scabbard just below the guard, wrist straight, elbow bent back; from the front, the side and behind it reads as a swordsman's stance. Frame rate 78, 73, 67 (far), 64 (upper body), 43 (face), 44 (eyes), 60, 60 (hand).
- Weapon test (`vb.Debug.AutoRun 7`): hand on the scabbard while the sword is at the hip; arm hanging free with the sword drawn and with the awakened sword on the back; back on the scabbard after sheathing.
- Sprint test log: hand on the scabbard 1.00 standing, 0.00 at jog, sprint and jog again, 1.00 two seconds after stopping. Pictures agree (arms swing while running).
- Course test (`vb.Debug.AutoRun 1`): vault, mantle, hang, climb-up and wall climb as before, both hands on the edges.

**Known limits**
- The hand lets go of the scabbard for any run. A swordsman often keeps hold of it while jogging; that needs the run clip's arm swing to be judged with it, so it is left for when sword animations exist.
- The fingertips and thumb pass between the scabbard and his hip. No clipping shows in the pictures with the T-shirt and shorts; a thick coat will need a new look.
- The forearm's twist bones are not corrected for the turned wrist. Nothing looks pinched in the pictures (the wrist turns very little).
- The sword still changes place at once when drawn; the left hand does not help the draw.

**VS Code: "errors" in `Vaultborn.Build.cs`** (reported by the user)
- Not real errors: the build compiles that file (it succeeded twice within the same half hour). The file is C#; VS Code's C# extension checks it on its own, without Unreal's build tool, so it marks `UnrealBuildTool`, `ModuleRules` and every name from them as "not found" (9 errors, on lines that have not changed for weeks).
- The complete cure would be to load Unreal's generated rules project into the C# extension; that pulls in the build tool and all engine build files and costs memory this PC needs for Unreal. Instead the C# checker's errors and hints are switched off for this folder in `.vscode/settings.json` (two `dotnet.backgroundAnalysis.*` settings, with a comment). The project has no C# of its own, only Unreal's three build files, and a real mistake in them still fails the build. Result: 0 problems for the file.
- `.vscode/` is local and not in git: on another PC the setting has to be made again.

---

## 2026-12-23 (night, later): outfit in the design's colours; trousers and shoes tried and dropped

**Done**
- `Tools/Unreal/setup_ren_look.py` (`OUTFIT_COLOURS`): our own copies of the built outfit's two materials, `MI_VB_Ren_Shirt` (black cloth, royal-blue stitching, the design's #234D9B) and `MI_VB_Ren_Shorts` (black). Before: charcoal with ember (orange) stitching.

**Tried and dropped: trousers and shoes**
- Idea: until a real costume exists, cover his bare legs and feet with the cargo trousers and running shoes of the stand-in MetaHuman Kellan (asset registry A-007), which are already in the project.
- Result in the look test: **his legs showed through the trousers in large patches and his feet through the shoes**, from every side. Those pieces are cut for Epic's fixed "medium" male body; this hero's body, made in MetaHuman Creator, is a different shape, and nothing hides the body under clothes it was not built with.
- Not committed. The three files the test had created (a one-colour texture, its picture and a shoe material) were removed again; the script holds a note so this is not tried twice.
- What it means for the costume: trousers, boots and coat must come as an outfit that **MetaHuman Creator itself fits to his body** when it builds him (it then also hides the body underneath). Clothes made for the old fixed MetaHuman bodies will not fit. `TODO.md` item 4 now says what to look for on Fab.

**Verified (standalone game, look test)**
- Script: "outfit colours: MI_VB_Ren_Shorts, MI_VB_Ren_Shirt on 8 slot(s)", "done". Pictures: black shirt with a thin blue line at collar, sleeves and hem, black shorts, nothing showing through. He is still barefoot.
- Frame rate with 12.7 GB of memory free at the start: 75, 72, 66 (far views), 59 (upper body), 43 (face), 43 (eyes). So the low close-up numbers of the two runs before (12 to 18) came from the PC being short of memory, not from the new eye materials.

---

## 2026-12-23 (night): steel-blue eyes; everything merged into `main`; VS Code's false error fixed

**From the user**
- "Merge all on the main and start work on the main." Done: `main` moved forward from `d455217` to `012d9eb` (10 commits, no conflicts, nothing rewritten). Work continues on `main`. The branch `p7-traversal-sprint-wallrun` still exists at the same commit.
- "There are error on this file fix it" (`VBCharacter.cpp`). See "VS Code" below.

**Done: eyes**
- The built hero's eye colour is a baked picture of the iris (`T_EyeIrisL_BC`), so it cannot be changed with a value. `Tools/Unreal/setup_ren_look.py` now makes our own copies of the two built eye materials (`MI_VB_Ren_EyeL`, `MI_VB_Ren_EyeR`) with "Use Baked Material" switched off, so the eye material paints the iris itself, and sets the values MetaHuman Creator's eye colour picker would write (`EYE_VALUES`).
- Those values are points on Epic's iris colour chart (`T_iris_color_picker`): blue-grey at the left edge, grey-green in the middle (his built colour, 0.45), brown from 0.7. Chosen: primary colour (0.08, 0.72), secondary colour near the pupil (0.15, 0.45), saturation 1.5.
- The look test (`vb.Debug.AutoRun 6`) has a sixth picture, `VBAuto_Look_Eyes`, taken 42 cm from his face.

**Done: VS Code**
- The error was not a compile error (the build succeeds). VS Code's own code checker said "cannot open source file GroomComponent.h": its list of folders dated from 12 December, before the hair and particle modules were added to `Vaultborn.Build.cs`.
- Fixed by generating the VS Code project files again: `Build.bat -projectfiles -project=<Vaultborn.uproject> -game -VSCode`. Result: 0 problems in the project. These files (`.vscode/`, `Vaultborn.code-workspace`) are local and not in git. **Do this again whenever a module is added to `Vaultborn.Build.cs` or a new `.cpp` file is created.**

**Verified**
- C++ build: succeeded. Look script: "eyes: our copies of the eye materials on 2 slot(s) of the face", "done".
- Look test, twice: the irises are blue-grey in the eye close-up and still read as blue in the face close-up; hair and skin unchanged.
- Frame rate, run 1 / run 2: far views 70, 70, 64 / 73, 70, 64; upper body 17 / 60; face 13 / 42; eyes 44 / 12. The close views swing by a factor of four between runs on this PC (free memory fell to 1.6 to 2.0 GB during the game), so they say nothing reliable about the cost of the new eye materials.

**Known limits**
- The look script's editor was stopped by the memory guard just after it logged "done" (free memory fell to 1.1 GB; it started with 10 GB because VS Code's C++ checker was holding 2.7 GB). Everything had been saved by then: the game loaded the new materials. Start this script only with 10.5 GB free or more.
- The eye close-up is not centred: his idle pose holds the head about 8 cm to the side of the body's middle, where the camera aims.

---

## 2026-12-23 (evening): swept-back hair, without waiting for the big rebuild

The design asks for silver-white hair **swept back** (`CHARACTER_DESIGN.md` §3). The complete way is to rebuild the MetaHuman with that style, which needs about 16 GB of free memory; this PC had 12 to 13 GB. This step gets the style into the game with what the PC can do today.

**Done**
- `Tools/Unreal/setup_ren_look.py` has a new setting, `HAIR_STYLE = "Hair_S_SlickBack"`. When it differs from the style the MetaHuman was built with, the script:
  1. copies that style's hair from MetaHuman Creator's library into `Content/Vaultborn/Characters/Ren/Grooms/` (26 MB);
  2. makes a new binding for his face mesh (`Hair_S_SlickBack_Binding`), with the engine carrying the hair roots over from the library's head (`SKM_Groom_Head_Legacy02`) to his;
  3. puts both into `DA_Ren_Look`, keeping our white strands material `MI_VB_Ren_Hair`.
- Setting `HAIR_STYLE = None` and running the script again brings the built style ("S_Messy") back.

**Verified (standalone game, look test, run twice)**
- Script: exit code 0, "done". Game: "body look DA_Ren_Look applied (8 parts)", no errors.
- Pictures (front, side, upper body, face close-up): the hair is swept back off the forehead, sits on the head all the way round the hairline and above the ear, with no gap and no floating strands. Still silver-white without the foil glitter.
- Frame rate: first run after the change 18 and 11 frames per second in the two close views, while the engine built the new hair's data; second run 75 / 71 / 65 far, 62 upper body, 42 face close-up (the old style gave 41 to 49 in the face close-up).

**Known limits**
- The back of the head was only seen from far away.
- Only the full-detail strands are right. The copied hair's far-distance versions (cards, "helmet") still point at files inside the engine's MetaHuman Creator library, which exists only in the editor. This does not show today because the hero's hair is always held at full detail (D-021), but a packaged game needs the hair from the full rebuild.
- In warm lamp light the hair reads silver-grey rather than white. The colour values were not changed in this step.

**Found on the way:** in Python the engine's `UGroomBlueprintLibrary` is called `unreal.GroomLibrary` (its `ScriptName`). The first run failed on the other name; nothing was saved by that run.

---

## 2026-12-23 (later): the hand closes around the sword's grip; commits are now made per step

**Working rule from the user:** "Commit each step do not stack the files changes." The piled-up work was split into four commits (hero, sword, hair fix, docs); from now on every finished step is committed on its own.

**Done**
- **Grip pose.** `Tools/Unreal/setup_eclipse_fang.py` now works out how the right hand closes around the grip, from the hand's bones (`mannequin_ref_pose.json`) and the grip's size (an oval 3.1 × 2.3 cm, the guard 7 cm above the middle of the hand): every finger joint bends until the finger touches the grip (index 31° / 75° / 29°, middle 57 / 60 / 15, ring 70 / 44 / 33, little finger 76 / 29 / 44); the thumb is tried over a grid of its four movements and takes the pose closest to the grip that enters neither the grip, the fingers nor the guard. The result is stored in `DA_EclipseFang` (`GripPose`, 15 bones).
- **Applied in C++** (D-024): `UVBAnimInstance` blends the grip in over 0.12 s when the sword is drawn and out when it is put away; `FVBAnimInstanceProxy` replaces the finger rotations after the Animation Blueprint's graph has run.
- **`ABP_VB_Hero` now has `UVBAnimInstance` as its parent class** (`setup_locomotion.py`). Until today it was a plain copy of Epic's template and the C++ class was not connected to anything. Three members of the C++ class were renamed so they cannot clash with the template's own variables (`HorizontalSpeed`, `bHasMoveInput`, `Hero` / `HeroMovement`).

**Verified (standalone game, autopilot)**
- C++ build succeeded. Both setup scripts: exit code 0, no errors.
- Weapon test: passed; in the close-ups the hand is a closed fist around the grip just behind the guard, with both forms of the sword.
- Sprint test after the blueprint change: speeds 600 and 850, left foot swings 113 to 129 cm (before: 113 to 132). Locomotion is unchanged.
- Course test after the blueprint change: two vaults (98 cm), four climbs onto ledges (103 to 198 cm) and the run up the end wall, each with its clip; screenshots show the hero animated in each move, the sword at his hip.

**Known limits**
- Seen only from the back of the hand. The palm side and the thumb were not looked at up close.
- The grip pose is computed on the mannequin's hand bones; the visible MetaHuman hand follows those bones, but its skin is a little thicker or thinner in places, so fingers may sink into the grip slightly or float above it.
- The left hand still hangs across the hilt when the sword is at the hip.

---

## 2026-12-23: the sword Eclipse Fang (two forms) built and tested in game; cause of the foil hair found and fixed; new brief recorded

Work of 2026-12-22 (evening) and 2026-12-23. Committed on 2026-12-23 as separate steps: hero `5dbccce`, sword `a9ce44e`, hair fix `eabc8ae`, docs `861ec4c`.

**New direction from the user (2026-12-22)**
- A brief "Main character design, sword design and Unreal Engine integration" with a concept sheet: the hero is now **Kael, the Exiled Heir** (silver-white hair swept back, pale skin, steel-blue eyes, long black coat with royal-blue lining and silver embroidery) and his sword is **Eclipse Fang**, one sword with a sealed and an awakened form. `CHARACTER_DESIGN.md` was rewritten as v2.0. The sheet is used for mood only; face, coat cut, ornaments and sword shapes are our own (`CHARACTER_DESIGN.md` §2).
- A design document for **Stage 2, "Beneath the Eclipse"** (PDF): recorded in `STAGE_02_DESIGN.md`, not started. A message "the rest of the stages" arrived without a file; the Stage 1 document was never received.

**Done: the sword**
- `Tools/Blender/build_eclipse_fang.py` makes the models from numbers: sealed blade, awakened blade, scabbard, short and long ribbon, with attachment points, a detail texture and the engraving texture (our own "moon sign" script), and two preview pictures. Output in `Art/Weapons/EclipseFang/`.
- `Tools/Unreal/setup_eclipse_fang.py` imports them and builds everything in Unreal: the shared materials `M_VB_WeaponSurface` and `M_VB_EnergyPulse`, 8 material instances, 5 meshes with three detail levels each (sealed 10,496 / 4,724 / 1,889 triangles; awakened 12,942 / 5,824 / 2,329; scabbard 4,004 / 1,802 / 721) and the data asset `DA_EclipseFang` (where it sits on the body, glow, timings, combat numbers). The materials are rebuilt on every run, so the script is the place to change them.
- C++ (`Source/Vaultborn/Weapons/`, D-022): `UVBWeaponDefinition` (the data), `AVBWeapon` (the sword in the world: meshes, glow, light, the change of form), `UVBWeaponComponent` (on the character: carries it, draws it, asks for a change of form, gives combat the current numbers).
- The change of form takes 1.2 seconds and is never an instant swap: the blade floods with light and swells, takes its new shape inside the light at 0.5 s, a thin shell of light snaps outward, the light drains and the blade settles.
- New keys: **R** / D-pad up = draw or put away; **F** / left bumper = change form.
- Put away, the sealed sword sits in its scabbard at the left hip; the awakened sword lies across the back. The ribbon hangs from the pommel and swings as one stiff strip.
- Two new autopilot tests: `vb.Debug.AutoRun 7` (weapon: 19 screenshots through draw, both changes of form and sheathing) and `vb.Debug.AutoRun 8` (hair probe: the same close-up with one lighting feature switched off at a time).

**Problems met (sword)**
- **The change of form turned the hero and the floor white.** The flash light was 250 candela a hand's width from his body; even 38 was too much. Now 20 for the flash and 2 at rest, with a weaker glow.
- **The shell of light was invisible, then a huge white dome.** In an additive material Unreal already multiplies colour by opacity, so wiring the rim into both squared it away. Opacity is now unconnected; the rim is thinner and fades faster.
- **A white spot burned into the shirt** when the awakened sword was on the back. Put away, the sword now has no light and half its glow (`CarriedGlow`).
- **The engraving of the awakened blade bled into one white strip.** New material value `GlyphGlow` (0.4 on the blade) and a lower rest glow.
- **The ribbon pointed along the sword** in the first test: the tested program had been built before the ribbon code was written. Rebuilt.
- **The setup script crashed** ("`!IsRooted()`") when rebuilding a material. Cause: the character's C++ constructor loaded the sword's data asset; everything loaded at that moment is locked in memory for the whole editor session (`FUObjectArray::CloseDisregardForGC`) and cannot be edited by a script. Fix: the character now holds only the *path* to the data asset and loads it when the game starts (a "soft reference"). Rule for the future: **constructors must not hard-load content that scripts rebuild.**
- **Test close-ups were taken from far away:** the gameplay camera resets its distance every frame. The test now sets its view every frame.

**Verified (sword)**
- C++ build: succeeded (5 builds over the session, the last after the final code change).
- Setup script: exit code 0, no errors, twice in a row (peak memory 8.1 GB).
- Weapon test, four rounds, every one reached "weapon test done". Log each time: "carries Eclipse Fang", "now awakened (damage x1.60, range x1.40, speed x0.80, energy attacks yes)", "now sealed (damage x1.00, range x1.00, speed x1.00, energy attacks no)".
- Pictures of the last round looked at one by one (`Saved\Screenshots\WindowsEditor\VBAuto_Weapon_*.png`): scabbard at the left hip; sword in the right hand pointing 30° down; sealed blade dark and polished with a silver edge, faint blue engraving and crescent guard; change of form reads as light → new shape → shell → settle and no longer whites out the hero; awakened blade with a clean glowing channel; on the back without a hot spot; back to sealed and sheathed correctly.

**Known limits (sword), not done**
- The hero does not move for any of it: no draw, sheathe or transformation animation, and his fingers stay relaxed around the grip (no grip pose). At the hip his left arm hangs across the hilt (needs a hand-on-scabbard pose).
- No particles (the slots for Niagara effects exist; no effect has been made). The shell of light uses the engine's sphere, whose flat faces show when it is large.
- The ribbon is a stiff strip, not cloth. The engraving is soft at the test's 1280×720.
- The sword does nothing in combat yet: there is no combat system. Not played by hand.

**Done: the white hair's foil look**
- Correction of an earlier report: switching off one hair highlight ("TRT") did **not** fix it.
- The hair probe (`vb.Debug.AutoRun 8`) switched features off one at a time. The foil stayed without the lamps' direct highlights, without the sun and without the sky light. It disappeared only with `r.HairStrands.SkyLighting 0`: the cause is the hair's **environment lighting**. In its default mode each strand looks up the surrounding light in a single direction, so every strand that happens to point at a bright lamp lights up fully, and on white hair that reads as foil (`HairStrandsEnvironmentLighting.usf`).
- Fix: `r.HairStrands.SkyLighting.IntegrationType=1` in `Config/DefaultEngine.ini` under `[SystemSettings]`. Each strand now averages the surrounding light over many directions (the mode Epic's own "Cinematic" quality uses).
- Verified in game from the settings file: the log shows the value 1, and the close-up shows soft silver-white hair with no glitter. Comparison pictures were looked at side by side (old setting forced on the command line against the new one).
- Cost: **not measurable on this PC today.** Frame rate of the face close-up over three runs with the fix: 41, 49, 45; without it: 61, 20, 19. The same view with the same setting swings by a factor of three, because the test runs with other programs open and close to the memory limit (3.7 GB of commit left). So the numbers neither show a cost nor rule one out. To measure properly (GPU time of the hair pass, `stat gpu`) once the PC is free. A cheaper variant (8 samples instead of 16) was tried and was not faster in this noise.

**Also done at the user's request, outside this project:** cache and junk cleared in the other projects under `D:\work` (not `SOT\khallha`, not this project, not the engine): three `.next` folders, two `node_modules\.cache` folders, 54 TypeScript build-info files and one dev log. 4.72 GB freed (D: 23.7 → 28.4 GB free). Kept on purpose: every `node_modules` (93.7 GB in 122 folders: deleting them means reinstalling), `.vercel` (project link settings), files inside a backup folder, and log files tracked in git.

**Not tested / open**
- Sprint test and course test with the new hero and the sword: still not run. Nothing played by hand.
- The hero still has the old look (hair style "S_Messy", grey-green eyes, charcoal shirt and shorts, barefoot). The rebuild for the new brief (swept-back hair, steel-blue eyes) needs about 16 GB of free memory; the PC had 10 to 12 GB.
- Costume, cloth, combat, the four abilities, enemies, HUD, a real level: not started (`CHARACTER_DESIGN.md` §10, `DEVELOPMENT_ROADMAP.md`).

---

## 2026-12-22: Ren's own MetaHuman (white hair, light skin) built by script and shown in game; hair look and final tests still open

Work of 2026-12-19 (night) and 2026-12-22. Committed on 2026-12-23 (`5dbccce`), after the user asked for a commit per step; the open tests are listed at the end of this entry.

**Done**
- The user installed **MetaHuman Creator Core Data** (5.75 GB, 1,816 files) into the engine. In the current Epic Games Launcher it is under **Develop → Tools → Unreal Engine 5.9.0 → "..." → Manage modules and plugins**. The Launcher refuses while any Unreal Editor is open.
- Plugin `MetaHumanCharacter` enabled in `Vaultborn.uproject`, **Editor target only** (it is a tool, the game does not need it).
- `Tools/Unreal/build_ren_metahuman.py`, three stages chosen with `VB_REN_STAGE`:
  - **design**: makes `Content/Vaultborn/Characters/Ren/MHC_Ren` from Epic's preset face "Orlando", moved 40 % towards "Victor" (so it is nobody's stock face); skin tone U 0.08 / V 0.35 (light); hair "S_Messy" in white; eyebrows "M_Thick"; beard and moustache stubble; the Core Data's only outfit (shirt and shorts) in charcoal with ember stitching.
  - **cloud**: face rig (joints only, 77 s) and full-resolution skin textures from Epic's MetaHuman service. The user signed in to Epic once in the browser; the sign-in is kept.
  - **build**: game-ready assets, "Optimized" pipeline at High quality: `Content/MetaHumans/Ren` (90 assets, 286 MB, Blueprint `BP_Ren`) and `Content/MetaHumans/RenCommon` (211 shared assets, 246 MB).
- `Tools/Unreal/setup_ren_look.py`: reads `BP_Ren` and writes `Content/Vaultborn/Characters/Ren/DA_Ren_Look` (body, face, 1 clothing mesh, 5 grooms with bindings and materials).
- C++: `AVBCharacter` now loads `DA_Ren_Look` instead of `DA_Kellan_Look`. New `UVBBodyLook::HairDetailLevel` (default 0): every groom is held at that level with `UGroomComponent::SetForcedLOD` (D-021).

**Problems met**
- **Out of memory, three times** in the design stage ("the paging file is too small"). The MetaHuman stages need a lot: design 11.5 GB, cloud 12.5 GB, build 18.4 GB (peak private memory, 4 cores). They only succeeded once about 16 GB of commit was free, which means other projects' dev servers and builds must be closed.
- **Texture download failed once** with "Server Error" from Epic's service. A retry loop was added; the next attempt worked (face 15 s, body 25 s).
- **The build "failed" twice with `Cannot break link ... Face_ControlBoard_CtrlRig`.** The log shows "MetaHuman Character assembly succeeded" first: the build finishes, then the engine's rig code reports one dangling wire in Epic's face control rig, and a report made during a script call becomes a Python exception (`RigVMController.cpp`, `ReportError`). In the editor window it is only a log line. The script now tolerates exactly that report, checks that `BP_Ren` exists, and saves. My first diagnosis (a clash with Kellan's shared files) was wrong about the cause.
- **Shared folder.** The engine does replace older files in a shared "Common" folder (`DuplicateDepedenciesToNewRoot` in `MetaHumanCharacterBuild.cpp`), and Kellan's are older. So Ren's shared assets go to their own folder, `RenCommon`, and the script saves only Ren's two folders. Kellan's files are unchanged (checked with git).
- **Bald from gameplay distance.** At reduced quality the build keeps only some groom levels (cards for levels 1 and 3, meshes for 5 and 7) and `BP_Ren` uses a LOD sync component to jump between them. Our character lets grooms choose alone, so at distance they chose an empty level. Fixed with `HairDetailLevel` 0 (strands always); the hero is always near the camera.
- **Frost on the face.** White eyebrows and stubble glittered: nearly unpigmented strands pass the lamp light straight through. Dark ash (melanin 0.8, no white strands) looks natural. Tested by editing the built hair materials directly; the value is now in the build script.
- **White hair looks like shiny foil in close-up under the gym's warm lamps. Open.** What was tried:
  - Lower lightness, higher roughness (0.65): little change.
  - Shadows on for the 16 lamp lights: worse (steel-grey hair with gold streaks, 10 to 15 fps slower). Reverted; the level file is back to the committed version.
  - Less specular, roughness 0.85: darker, streaks stay.
  - One start with lamp shadows on ended in a graphics driver hang (`DXGI_ERROR_DEVICE_HUNG`, frame 3). It did not repeat.
- Facts about Epic's hair material `M_hair_v4`, for later: base colour comes from `hairMelanin`, `hairRedness`, `hairDye` and the white-strand mix (`WhiteAmount`, `LightAmount`, `WhiteMelininLow/High`); roughness = `HairRoughness` varied per strand by `RoughnessVariation`; specular = `Spec0/Spec1` times `SpecEdge/SpecFront`.

**Verified (standalone game, autopilot look test, 1280x720 window, 2026-12-19)**
- C++ builds. Log: "body look DA_Ren_Look applied (8 parts)".
- Screenshots: light skin, the blended face, white hair, stubble, charcoal shirt and shorts, barefoot, placeholder sword on the back. Body proportions and joints look right in the idle pose.
- With the hair fix the white hair shows in all three gameplay-camera views.
- Frame rate per view: 81 / 78 / 73 (gameplay camera), 76 (upper body), 65 (face).

**Not tested / open**
- **Sprint test and course test with Ren: not run.** Not played by hand.
- The hair materials on disk hold the last values tried (white, roughness 0.85, no per-strand variation). **That combination has not been looked at in game.**
- `MHC_Ren` (the editable character) still holds the first colours; the build script holds the new ash values. They come together at the next design + build run.
- Planned for that run: hair style "S_SideSweptFringe" (falls over the forehead, as in the design; "S_Messy" is brushed up and makes him look older). Waiting for the user's choice.
- Not done: eye colour (still the preset's grey-green, the design says dark amber-brown), the eyebrow scar, any real costume (the Core Data has one outfit), face animation, LOD sync.
- `setup_ren_look.py` logs a 22 cm reference-pose difference at `spine_05` against the mannequin. That number compares the shared skeletons, not Ren's fitted mesh, so it proves nothing either way; the screenshots show no distortion.

**Blocked on 2026-12-22:** the PC had 7.6 GB of commit free (other projects open in VS Code, Chrome, a TypeScript build). The standalone game needs more than 6.8 GB; the test was stopped by a memory guard when 1.2 GB was left. The design + build run needs about 16 GB free.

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
