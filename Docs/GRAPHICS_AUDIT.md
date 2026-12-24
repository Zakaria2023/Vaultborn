# Graphics Audit

Audit of 2026-12-24, asked for by three briefs of that day (word for word in `Docs/Source/`:
`Brief_Graphics_Audit.txt`, `Brief_Character_Pipeline_Investigation.txt`, `Brief_Visual_Production_Correction.txt`).

**How to read it.** Every number below was read from the running game or from a file, not estimated. The game
writes the read-out itself: type `vb.Debug.LookReport` in the game's console, or run a look test, and the lines
starting `LookReport:`, `RenderReport:` and `LevelReport:` appear in the log (`Saved/Logs/`). Where something
was **not** measured, it says so.

**The short version.**
1. The hero's head is a real MetaHuman. His clothes are not modelled by an artist: a Blender script generated
   them. That is why he looks artificial from the neck down.
2. The game was never drawn at the size asked for. Windows display scaling made it a stretched 1280x720
   picture. Fixed today.
3. The laptop's graphics card overheats within half a minute without a frame limit and cuts its own power.
   The launcher now limits the game to 30 frames a second, which it holds evenly.
4. Stage 1 is built from 39 generated pieces of very simple geometry (the cathedral is 827 triangles). Only
   two boulders and the surface textures are scans of real things.
5. No professional clothing, architecture or rain asset is in the project. Section 4 lists what exists to
   get, with prices. Nothing was bought or downloaded.

---

## Answers to the ten pipeline questions

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Is the playable character a MetaHuman? | **Partly.** Head, face, skin, eyes, teeth, eyebrows, lashes and hair: yes. Clothes: no. The MetaHuman body exists but is not drawn. | `LookReport`: face `/Game/MetaHumans/Ren/Face/SKM_MHC_Ren_FaceMesh`; outfit `/Game/Vaultborn/Characters/Ren/Outfit/SKM_Ren_Outfit`; body skipped by `bBodyCovered` (`VBCharacter.cpp`, `ApplyBodyLook`) |
| 2 | What is in `Content/MetaHumans`? | Four folders: `Ren` (90 files, 286 MB: his built face, body, grooms, baked textures), `RenCommon` (211 files, 246 MB: shared rig, eye, skin and teeth materials), `Kellan` (57 files, 79 MB: the earlier stand-in, not used in the game) and `Common` (206 files, 151 MB: Kellan's shared files). | Folder listing of 2026-12-24 |
| 3 | Is the character generated procedurally with Blender Python? | **The clothes are. The head is not.** | `Tools/Blender/build_ren_outfit.py` writes `Art/Characters/Ren/Outfit/SKM_Ren_Outfit.fbx` |
| 4 | Which scripts made what? | Clothes: `Tools/Blender/build_ren_outfit.py`. Sword: `Tools/Blender/build_eclipse_fang.py` + `Tools/Unreal/setup_eclipse_fang.py`. Face and body: `Tools/Unreal/build_ren_metahuman.py` (drives Epic's MetaHuman Creator; no Blender). Hair: no script made it; `Tools/Unreal/setup_ren_look.py` copies a style from Epic's library and colours it. | The files themselves |
| 5 | Handmade, imported professional or procedural geometry? | Face, body, hair: Epic's professional MetaHuman data. Clothes, sword, Stage 1's 39 kit pieces: procedural, by our scripts. Two boulders: scans from Poly Haven. **Nothing is handmade by an artist.** | Section 1 and section 5 |
| 6 | Real PBR textures? From where? | Yes, from **Poly Haven** (CC0), 2K: 29 assets listed in `Art/Environment/PolyHaven/MANIFEST.md`. None from Megascans. The face's textures come from MetaHuman. The sword's are drawn by its script. | Manifest; `LevelReport` texture count |
| 7 | Why does he look simplistic and artificial? | See section 3. In one line: generated clothes without folds, seams or wear, on tiling textures; a design built from an older written brief that the concept sheet contradicts; a face that never moves. | Sections 1 and 3 |
| 8 | Does `PlayVaultborn.bat` launch the final stage or a test level? | **Until today it launched the grey test gym**, in a 1600x900 window that was really 1280x720. Now it launches Stage 1 full screen at 1920x1080. | Section 2.1 |
| 9 | Highest character detail level in a close-up? | Face: level 0 of 4 (34,514 triangles), in use at the game camera and in the close-up, not forced. Outfit: it has only one level (75,645 triangles). Hair: held at level 0 of 8 (strands). | `LookReport` at the views Front and Face |
| 10 | Is the runtime character different from the project's assets? | **No.** The game shows exactly what `DA_Ren_Look` lists. One thing to know: an invisible mannequin plays the animations and the visible parts copy its bones. | `LookReport`: driver `/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple`, not drawn |

---

## 1. Current character asset information

The hero is assembled when play begins from one data asset, `/Game/Vaultborn/Characters/Ren/DA_Ren_Look`
(class `UVBBodyLook`, `Source/Vaultborn/Character/VBBodyLook.h`). Asset names still say "Ren"; his name in the
story is **Kael Vareth**.

### 1.1 The parts

| Part | Asset | Made by | Geometry | Skeleton |
|---|---|---|---|---|
| Animation driver (invisible) | `/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple` with `ABP_VB_Hero` | Epic's template | not drawn | UE5 mannequin |
| Face and neck | `/Game/MetaHumans/Ren/Face/SKM_MHC_Ren_FaceMesh` | MetaHuman Creator, driven by `Tools/Unreal/build_ren_metahuman.py` | level 0: 34,514 triangles / 19,283 points; level 1: 6,872; level 2: 1,524; level 3: 356 | `Face_Archetype_Skeleton`, 875 bones |
| Body | `Content/MetaHumans/Ren/Body/` | same | **not drawn** (covered by the outfit) | MetaHuman body |
| Outfit | `/Game/Vaultborn/Characters/Ren/Outfit/SKM_Ren_Outfit` | `Tools/Blender/build_ren_outfit.py` (1,871 lines) | one level: 75,645 triangles / 54,959 points | `SKM_Ren_Outfit_Skeleton`, 422 bones (the body's 342 plus 80 for the coat tails) |
| Hair | `/Game/Vaultborn/Characters/Ren/Grooms/Hair_M_SideSweptFringe` | Epic's MetaHuman library, copied and coloured by `Tools/Unreal/setup_ren_look.py` | 46,900 strands, 1,229,493 points, 1,034 guides | bound to the face mesh |
| Eyebrows, eyelashes | from `Content/MetaHumans/Ren/Grooms/` | MetaHuman | 1,194 and 227 strands | bound to the face mesh |
| Sword and scabbard | `/Game/Vaultborn/Weapons/EclipseFang/SM_EclipseFang_Sealed`, `_Scabbard`, `_RibbonShort` | `Tools/Blender/build_eclipse_fang.py` | 10,496 + 4,004 + 200 triangles | none (static meshes) |

In a close-up the game draws about 125,000 triangles of hero plus the hair strands.

### 1.2 How the MetaHuman was built

- Script: `Tools/Unreal/build_ren_metahuman.py`, three stages (design, cloud, build). Two of Epic's preset
  faces, "Orlando" and "Victor", are blended 60/40.
- Build setting: pipeline **"Optimized"**, quality **"High"** (`MetaHumanDefaultPipelineType.OPTIMIZED`,
  `MetaHumanQualityLevel.HIGH`). Not "Cinematic". The skin material in use is named for detail level 1
  (`MI_VB_Ren_Skin_LOD1`), which fits that.
- Skin: the built face uses skin texture 85, an older-looking skin. A rebuild with a younger skin (28) is
  **half done**: see section 8.2.

### 1.3 How the outfit was built

`Tools/Blender/build_ren_outfit.py` does not model clothes the way an artist does. It:
1. wraps a smooth shell round the dressed body and shrinks it on;
2. cuts coat and trousers out of that shell, pushes them outward and smooths them;
3. cuts gloves and boots out of his own skin, pushed outward;
4. generates tails, collar, cuffs, belts and buckles by rule, armour plates as lifted patches, and embroidery
   as raised cord (an eclipse mark on the back, a small one on the chest, a band of arches at the hem).

There is no sculpting, no sewing pattern, no simulated drape, no folds, no seams and no stitched edges.

### 1.4 Textures, UVs and materials

| Part | Textures (size as imported) | UV sets | Notes |
|---|---|---|---|
| Face skin | normal map 4096, colour 2048, roughness/specular 4096 (virtual textures); animated wrinkle normal maps 1024 and colour maps 512 | 1 | MetaHuman's skin material with subsurface scattering, through our instance `MI_VB_Ren_Skin_LOD1` |
| Eyes, teeth | 2048 | 1 | MetaHuman materials; eyes steel blue through `MI_VB_Ren_EyeL`, `_EyeR` |
| Outfit, 10 slots | three **tiling** 2048 maps each (colour, normal, packed occlusion/roughness/metal) from only two scans: `T_brown_leather_*` and `T_denim_fabric_06_*` | 1, projected at 100 cm per square | **No unique textures.** Nothing on the outfit is painted for this outfit: no wrinkle map, no wear, no stitching, no embroidery map. `MI_VB_Ren_Silver` has no texture at all |
| Sword | `T_EclipseFang_Glyphs` 2048x256, `T_EclipseFang_Detail` 512 | 1 | drawn by the script |

The ten outfit materials (`Content/Vaultborn/Characters/Ren/Materials/`): `MI_VB_Ren_Coat`, `_Lining`,
`_Accent`, `_Trim`, `_Trousers`, `_Boots`, `_Sole`, `_Gloves`, `_Belt`, `_Silver`. All are instances of one
master material, `M_VB_Surface`; they differ in tint and roughness, not in structure.

**Texture streaming.** At the game camera the coat's maps are held in memory at 256 px and the face's at
64 px; in the face close-up the coat's are at 2048 and the skin's at full size. That is the engine working as
intended (it loads what the distance needs), not a fault.

### 1.5 What does not exist

| Feature | State | Evidence |
|---|---|---|
| Facial animation (blinking, eye movement, expressions) | **None.** The face copies the mannequin's bones, and the mannequin has no face bones, so the face holds one neutral pose. | `ApplyBodyLook` in `VBCharacter.cpp`; decision D-020 |
| Cloth simulation | **None.** 0 cloth assets on the outfit. The tails swing on 12 chains of bones moved by `UVBSwingingMeshComponent`. | `LookReport`: "cloth assets 0" |
| Hair movement | The asset's simulation switch is on. Whether the hair really moves in play was **not confirmed**. | `LookReport`; no motion test done |
| Lower detail levels for the outfit | None: one level at every distance. | `LookReport` |
| Scars | None. | — |

---

## 2. Current rendering configuration

### 2.1 The launcher, `PlayVaultborn.bat`

| | Until 2026-12-24 (commit `577b3aa`) | Now (commit `3f7e07f`) |
|---|---|---|
| Level | `/Game/Vaultborn/Maps/L_ParkourGym`, **the grey test gym** | `/Game/Vaultborn/Maps/L_FallenKingdom`, Stage 1 (`look` and `gym` as a word after the file name open the other two) |
| Window | `-windowed -ResX=1600 -ResY=900` | `-fullscreen -ResX=1920 -ResY=1080` |
| Picture really drawn | **1280x720, stretched by Windows** (section 2.3) | 1920x1080 |
| Quality settings forced | none | `r.ScreenPercentage 67` and `t.MaxFPS 30` (section 2.4) |

So the old launcher did not force low quality settings. It showed a development test level, and the picture
was smaller than asked because of the fault in section 2.3.

### 2.2 Settings in force (read in Stage 1)

| Setting | Value |
|---|---|
| Engine | Unreal Engine 5.9, run as `UnrealEditor.exe -game` (a development build, not a packaged game) |
| Graphics API | DirectX 12, shader model 6 |
| PC | Lenovo LOQ 15IAX9E laptop, 16 GB of memory |
| Graphics card | NVIDIA RTX 4050 Laptop, 6 GB, driver 617.71 |
| Screen | 1920x1080, 144 Hz, Windows display scaling 125% |
| Quality groups (`sg.*`) | all 3 ("Epic"), except `sg.ResolutionQuality` 0, so our preset reads "Custom" |
| Anti-aliasing | Temporal Super Resolution (`r.AntiAliasingMethod` 4) |
| Global illumination and reflections | Lumen, software tracing (`r.RayTracing` 0) |
| Nanite | engine switch on, but **no mesh in the game uses it** |
| Shadows | virtual shadow maps, contact shadows on |
| Ambient occlusion | Lumen's short-range occlusion |
| Texture streaming | on, pool 1000 MB, virtual textures on |
| Anisotropic filtering | 8 |
| Material quality | high (`r.MaterialQualityLevel` 1) |
| Skinned-mesh detail bias | 0 (no forced reduction) |
| Sharpening | engine default (not added) |
| Vertical sync | off |
| Lighting | fully dynamic, no baked light (`r.AllowStaticLighting` False) |

Project settings: `Config/DefaultEngine.ini`. Presets and the motion blur switch: `Source/Vaultborn/Core/VBGraphics.cpp`
(`vb.Graphics.Preset`, `vb.Graphics.MotionBlur`).

### 2.3 Fault found and fixed: the game ran at a stretched 1280x720

- Windows scales this screen by 125%. A program that does not declare itself "DPI aware" is told the desktop
  is 1536x864.
- The engine refuses a window larger than the desktop it sees and picks a smaller standard size. The
  launcher's 1600x900 and the tests' 1920x1080 both became **1280x720**. Windows then stretched that picture
  by 1.25.
- Evidence before: log line "game picture 1280 x 720"; screenshots 1280x720.
- Fix: `bAllowHighDPIInGameMode=True` under `[/Script/Engine.UserInterfaceSettings]` in `Config/DefaultEngine.ini`.
- Evidence after: "picture 1920 x 1080"; screenshot 1920x1080; the launcher test's log shows a system
  resolution of 1920x1080.

Every picture of the game before today, including the eight "before" pictures in
`Docs/Captures/Kael_Visual_Fix/Before/`, is 1280x720 for this reason.

### 2.4 Finding: the graphics card overheats and cuts its own power

- Measured by reading the card once a second during test runs: it reaches **84 to 90 °C**. In slow
  stretches it draws 21 to 27 W at 99% load; in fast stretches 32 to 52 W. Same work, half the power: the
  laptop is protecting itself.
- The same view took 15 ms in one run and 45 ms in another, with nothing else running.

Frame time per view in Stage 1 (twelve fixed views, milliseconds; 16.7 ms = 60 frames a second, 33.3 ms = 30):

| Run | Views 1 to 12 | Comment |
|---|---|---|
| 1280x720 (the old picture) | 17 17 14 12 20 18 19 48 17 22 49 15 | card started at 70 °C |
| 1920x1080, 67% | 61 44 55 16 52 53 49 54 17 62 48 47 | card started hot (80 °C); 16 to 17 ms where not throttled |
| 1920x1080, 100% | 65 31 18 29 57 60 53 61 54 62 53 52 | 18 to 31 ms where not throttled |
| 1920x1080, 67%, limit 45 | 60 24 51 41 23 58 50 22 23 63 50 49 | unsteady |
| **1920x1080, 67%, limit 30** | **33 in all twelve** | steady; card 86 to 88 °C at 16 to 33 W |

What this means:
- 1920x1080 at 67% costs about the same as the old 720p picture when the card is not throttled. The "67%" is
  how much of each side is drawn before the engine sharpens the picture up to 1080p.
- A steady 30 is the honest number for this laptop today. A steady 60 was **not** reached and is not claimed.
- Where the time goes (one profile of the start view, taken while throttled): hair about 9 ms, anti-aliasing
  about 8 ms, Lumen tracing about 4 ms, shadows about 3 ms, fog about 2 ms. Hair is the largest single item.

---

## 3. Identified visual quality problems

Ordered by how much they hurt the picture.

| # | Problem | Evidence |
|---|---|---|
| 1 | **The clothes are generated, not tailored.** The coat reads as a smooth, glossy tube: no folds at elbows or waist, no seams, no hems with thickness, no stitching. | Section 1.3; pictures in `Docs/Captures/Kael_Visual_Fix/Before/` |
| 2 | **The outfit has no textures of its own.** Ten materials tile two scans. Leather and cloth differ in tint and roughness only; nothing is worn at the edges or creased. | `LookReport` material list; section 1.4 |
| 3 | **The design is not the concept sheet's.** The outfit was built from the earlier written brief: a closed coat with clasps, blue cuffs, arm plates. `Docs/Source/Kael_Visual_Fix/02_Kael.png` shows an open coat over a shirt, vine-like silver along the edges, no arm plates. | Asset registry A-013; the sheet |
| 4 | **Holes at the shoulder** where the coat meets the arm in some poses. | "Before" pictures |
| 5 | **The face never moves.** No blinking, no eye movement, no breathing. | Section 1.5 |
| 6 | **The face was built older than the design** (skin 85) and at "High", not "Cinematic". | Section 1.2 |
| 7 | **Stage 1 is simple generated geometry.** 39 of its 45 meshes are ours, 12 to 2,106 triangles each: the cathedral 827, a house 729 to 1,139, a statue 392, a wall section 612. Scanned textures on flat shapes read as a model, not a place. | `LevelReport`, `Saved/Logs/audit_stage_900.log` |
| 8 | **The rain is a picture, not rain.** A 192-triangle shell round the camera (`SM_FK_RainShell`) with a drawn streak texture (`T_FK_Rain`), moved by `AVBWeather`. No drops, no splashes, no ripples, no wet-surface reaction to drops. The fires are a moving material on a shell, with no sparks or smoke. | `VBWeather.cpp`; `build_fallen_kingdom.py`, `rain_material()` |
| 9 | **The picture was a stretched 720p.** Fixed. | Section 2.3 |
| 10 | **Unsteady frame rate from heat.** Limited to a steady 30 for now. | Section 2.4 |
| 11 | **The hair was a short white cap.** Changed today to a medium layered style with a fringe, in silver (`Hair_M_SideSweptFringe`). It is still a preset style, not one made for him. | Commit `9f8ae39` |

---

## 4. Missing professional assets

Nothing in this section was bought or downloaded. Prices and versions are as the pages showed them on
2026-12-24. **None of these lists Unreal Engine 5.9**; each needs a check before anyone pays.

| Need | Candidate | Price | What it is | Open risk |
|---|---|---|---|---|
| Long coat for a MetaHuman | [Coat for MetaHuman 113](https://www.fab.com/listings/f385f551-056f-4848-8e36-8f661c58839b) | 32.78 EUR | a dark-grey trench coat as a MetaHuman package, 4K textures | lists UE 5.6 to 5.8; a trench coat, not Kael's coat: colour and silver trim would still be our work |
| Coat, trousers, boots with cloth physics | [Workbrand Dresswear](https://www.fab.com/listings/fb3adac2-5541-4643-bc19-e1ef9789c0dd) | 18.72 EUR | a long coat with Chaos Cloth, trousers, boots | made for the older MetaHuman male bodies; fit to our body unknown |
| Gothic architecture | [Gothic Castle [Modular]](https://www.fab.com/listings/47e68148-38f0-4bf3-a836-5f2aa321dfe9) | 37.46 EUR | modular castle pieces | version, size on disk |
| Gothic architecture | [Modular Medieval Castle](https://www.fab.com/listings/45cbe62a-55c5-4f9c-8f6c-19486ca663c0) | 74.94 EUR | modular castle pieces, 14.6 GB | disk space (section 8.4) |
| Ruins, scanned | [Dark Ruins Megascans Sample](https://www.fab.com/listings/836ed2f8-e2d6-49be-98d3-59d104bd351e) | free | Quixel's scanned ruins as a UE 5.5 sample project | over 20 GB by a [forum report](https://forums.unrealengine.com/t/brand-new-megascans-sample-pack/2233577); has to be installed as its own project first; a known [download problem](https://forums.unrealengine.com/t/dark-ruins-megascans-sample-not-able-to-download/2258722) in the Launcher |
| Rain | [LumioLab Rain Free Sample](https://www.fab.com/listings/3f0bed35-4bd6-4d55-9533-a1126d4c6c96) | free | a rain plugin for UE 5.8 | a C++ plugin not listed for 5.9; may not compile |
| Props | Poly Haven models (CC0, free): `gothic_statue`, `horse_statue_01`, `lion_head`, `marble_bust_01`, `large_castle_door`, `large_iron_gate`, `Lantern_01`, `street_lamp_01`, `stone_fire_pit`, `Barrel_01`, rocks and cliffs | free | scans of real objects | Poly Haven has no Gothic buildings |

Also checked:
- Quixel's "Medieval Game Environment" appears not to have moved to Fab ([forum thread](https://forums.unrealengine.com/t/any-way-to-get-quixels-medieval-game-environment-since-it-was-not-migrated-to-fab/2082159)).
- Epic's MetaHuman library on this PC has 38 hair styles but only one garment (a shirt and shorts).
- The engine ships no rain particle system.

**Not found anywhere:** a ready-made coat that matches the concept sheet. Whatever is bought, the open cut,
the midnight-blue lining and the silver embroidery remain work to do.

---

## 5. Existing asset limitations

| Asset | What it is good for | Its limit |
|---|---|---|
| MetaHuman face `SKM_MHC_Ren_FaceMesh` | A real, professional head. Keep it. | Built at "High"; older skin; no animation plays on it |
| Hair `Hair_M_SideSweptFringe` | Real strand hair | A library preset. Its lower detail levels (cards, meshes) still point into Epic's library, so a packaged game needs the rebuild or its own copies. Held at the costliest level at every distance (about 9 ms of a frame in the one profile taken) |
| Outfit `SKM_Ren_Outfit` | Fits his body exactly, bends with him, can be regenerated when his body changes | Generated: no folds, seams or thickness; one detail level; tiling textures; closed-coat design |
| Coat tails on `UVBSwingingMeshComponent` | Cheap, works in every test | Strips of bones, not cloth: no wrinkles, no flutter; only legs and floor block them |
| Sword `SM_EclipseFang_*` | Original design, own engraving texture | Generated geometry and drawn textures; no Nanite; no particles |
| Stage 1 kit `SM_FK_*` (39 meshes, `Tools/Blender/build_fallen_kingdom_kit.py`) | A playable route with correct jump and vault sizes and working collision | Blockout-level shapes carrying scanned textures. This is interim art (commit `b7fcfb0` says so) |
| Poly Haven surfaces (2K) | Real scanned materials, free for commercial use | 2K, tiling, no blending between materials, no decals |
| Rain shell and fire shells | Cost almost nothing | Not particle effects |
| Hero light (`AVBCharacter::HeroLight`) | Keeps a black-coated hero visible against bright fires | An artificial light that only he receives; its effect on realism has not been compared on and off yet |

---

## 6. Recommended character creation pipeline

Keep what is professional, replace what is generated. Nothing existing is deleted; every change is a new
revision next to the old one.

| Part | Recommendation | Who does it |
|---|---|---|
| Head, face, skin, eyes | Keep the MetaHuman. Finish the rebuild with the younger skin (target age 25 to 30). Add subtle scars afterwards. | Rebuild: the user starts one command (section 8.2). Rest: Claude |
| Body | Keep the MetaHuman body as the base under the clothes. | — |
| Hair | Keep strand hair. Choose the detail level by distance instead of forcing the top one, after measuring. Longer term: a groom made for Kael in Blender, imported as an Alembic file. | Claude |
| Clothes | **Two routes, see below.** | — |
| Face animation | Blinking and eye movement through the face's own control curves, without touching the body's animation. | Claude |
| Cloth movement | Keep the bone chains as the fallback; evaluate Chaos Cloth on the tails. | Claude, needs the editor open |

**Clothes, route A: generated, improved (no purchase).** A new outfit revision from a second script:
an open coat, a complete inner shirt, layered pieces with thickness, panels cut along real seam lines, a
drape computed by Blender's cloth solver instead of smoothing, a proper UV layout, and textures baked for this
outfit (wrinkles, edge wear, stitching, embroidery). This can be done now. **Honest limit:** it will look
clearly better than today and it will still not equal a garment tailored by a clothing artist.

**Clothes, route B: professional.** Either a bought outfit (section 4) adapted to Kael, or a garment made by
an artist. What an artist would need to deliver:
- made in Marvelous Designer or sculpted in Blender or ZBrush, on our exported body (`Tools/Unreal/export_ren_body.py` writes it);
- a game mesh of 60,000 to 100,000 triangles with three detail levels;
- skinned to the MetaHuman body skeleton (our 342 bones), tails left free for cloth;
- one or two 4K texture sets: colour, normal, and occlusion/roughness/metal, with baked folds;
- separate pieces: coat, inner shirt, trousers, boots, gloves, belts.

Route A is what Claude builds next. Route B stays the user's decision, because it costs money.

---

## 7. Recommended rendering improvements

| Improvement | State |
|---|---|
| Draw the real 1920x1080 (display-scaling fix) | **Done and verified** (section 2.3) |
| Launcher opens Stage 1, full screen | **Done and verified** |
| Frame limit of 30 so the picture is steady | **Done and verified** (section 2.4) |
| Upscaling from 67% | **Done and verified**: costs about what 720p did |
| Anisotropic filtering 16 instead of 8 (sharper ground at a flat angle) | Proposed. Cheap. Not yet tested |
| Hair detail by distance instead of always the top level | Proposed. Must be measured with a cool card first |
| Hero light: compare on and off | Not yet done |
| Nanite for the dense meshes (the boulders, later bought architecture) | Proposed for when real architecture arrives. Costs memory |
| Hardware ray tracing | **Not recommended** on this card: 6 GB of memory, already at its heat limit |
| More post-processing (bloom, sharpening, depth of field) | **Not recommended.** It would hide problems, not fix them |

Not claimed anywhere: 60 frames a second, "AAA quality", or any target that was not measured.

---

## 8. Required manual operations

These are things only the user can do. Each is optional.

### 8.1 Put the laptop in performance mode (recommended, 10 seconds)
1. Plug in the charger.
2. Press **Fn + Q**. Each press changes the mode, and the light in the power button shows which one:
   blue = quiet, white = balanced, **red = performance**. Stop at red. (The same choice is in the
   **Lenovo Vantage** app under "Thermal mode".)
3. Put the laptop on a hard, flat surface so the vents underneath are free.
4. Later, to try a higher frame rate: open `PlayVaultborn.bat` with Notepad, change `set "FPS=30"` to
   `set "FPS=45"` or `set "FPS=60"`, save.

### 8.2 Finish the younger face (a few minutes, needs free memory)
The rebuild's first two stages are done; the last one stopped because the PC did not have about 24 GB of
free memory (memory plus page file). The build itself is short: the first one, on 2026-12-19, took about
four minutes. To finish it:
1. Close **every** VS Code window and other large programs.
2. Press the Windows key, type `powershell`, press Enter.
3. Paste this line and press Enter:
   `powershell -ExecutionPolicy Bypass -File "D:\work\prince-of-persia\Tools\Run\rebuild_ren.ps1" -From build`
4. Wait until it says it is done. It stops by itself if memory runs short; nothing is damaged then.
5. Open VS Code again and write "rebuild done".

If it should go wrong, the old face comes back with:
`git checkout -- Content/MetaHumans Content/Vaultborn/Characters/Ren/MHC_Ren.uasset`

### 8.3 Play the game
Double-click `PlayVaultborn.bat` in the project folder. Move: W A S D and the mouse. Space: jump.
Shift: sprint. Left Ctrl: dodge. Alt + F4: close.

### 8.4 If assets are to be bought or added from Fab
Fab sign-in, "Add to library", payment and the download in the Epic Games Launcher are the user's own
clicks. Free disk space measured today: **C: 32 GB, D: 21 GB.** The Dark Ruins sample alone needs over 20 GB,
so space has to be freed before it.

---

## 9. Assets that need replacement

| Asset | Replace with | Old one |
|---|---|---|
| `SKM_Ren_Outfit` (closed coat) | a new revision with the open coat (route A), or a professional outfit (route B) | kept as the fallback look |
| The ten tiling outfit materials | materials with baked, outfit-specific maps: matte cloth, worn leather, satin lining, brushed silver, silver thread, dark metal | kept |
| Built face with skin 85 | the rebuild with skin 28 | restorable through git |
| Stage 1's 39 kit meshes | real architecture: bought modular pieces or scanned ruins, placed on the same route so collision and jumps stay | kept as the collision and layout reference |
| Rain shell | a particle rain with splashes | kept as the cheap fallback |
| Fire shells | particle fire with sparks and smoke | kept |
| `Hair_M_SideSweptFringe` (preset) | later: a groom made for Kael | kept; `Hair_S_SlickBack` also kept |

Nothing in this list is deleted without the user's yes.

---

## 10. Estimated implementation priorities

The order is the one the visual correction brief sets.

| # | Step | Size | Depends on |
|---|---|---|---|
| 1 | Inspect the runtime assets and the rebuild status | **done** (this document) | — |
| 2 | New outfit revision: open coat, complete inner shirt, no blue cuffs, no arm plates, no clasps | large | nothing |
| 3 | Outfit materials and embroidery: a real UV layout, baked maps, vine-like silver along the edges | large | step 2 |
| 4 | Hair and face: detail by distance, younger skin, scars, blinking | medium | section 8.2 for the skin |
| 5 | Cloth movement and existing animations checked with the new coat | medium | step 2 |
| 6 | Lighting and rendering: hero light on and off, anisotropic 16, measured | small | a cool card |
| 7 | Chapter 01 entrance, "The Return", as one impressive playable area | large | a decision on section 4 (architecture) |
| 8 | Before and after pictures from the same cameras, at the true 1920x1080 | small | steps 2 to 6 |

The "before" pictures were taken at 1280x720 (section 2.3). The "after" pictures will be 1920x1080; the
comparison will say so and not present the sharper picture as an art improvement.
