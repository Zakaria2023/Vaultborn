# Character Design — Kael, "the Exiled Heir" (protagonist)

> Status: **v2.0** (2026-12-23), written from the user's brief of 2026-12-22 ("Main character design, sword design & Unreal Engine integration") and its concept sheet.
> It **replaces v1.0** (Ren Ashvale: charcoal coat with ember-orange lining, six chest Seals, the two-part sword Oathsplitter). Files and assets made before the change still carry the name "Ren"; renaming them is an open housekeeping item (`TODO.md`).
> This is a **written specification**. What exists as a real 3D asset today is listed honestly in §10: the sword and a second version of the costume (with shirt collar and arm armour) do; embroidery and moving cloth do not.
> Story: `GAME_DESIGN_DOCUMENT.md` (being revised) and `STAGE_02_DESIGN.md`. World: `ART_DIRECTION.md`.
>
> **Correction of 2026-12-24. It leads wherever the text below differs.** The user rejected the look as built and set these points (`Docs/Source/Brief_Visual_Production_Correction.txt`, `Docs/Source/Kael_Visual_Fix/02_Kael.png`):
> - Name in the story: **Kael Vareth**. Asset names keep "Ren".
> - The silver-haired concept sheet `02_Kael.png` is the primary reference for his appearance.
> - The coat is worn **open** over a separate fitted black inner shirt: long black leather, a high structured standing collar, midnight-blue lining, a narrow tailored waist, natural shoulders, long separated tails, silver embroidery along collar, front edges, lapels, forearms, sleeves, lower edges, upper back, spine and shoulder seams; belts and buckles; detailed gloves; fitted trousers; leather combat boots.
> - **Removed:** the oversized blue cuffs, the arm plates, the front clasps.
> - Hair: medium length, silver-white, layered, swept back, loose strands over the forehead, longer at the neck.
> - Face: 25 to 30 years, steel-blue eyes, subtle scars, a defined jaw.
> - **Since 2026-12-25 the open coat is built and worn in the game** (§4, "As built, open coat"). The closed coat (§4, "As built, second version") stays in the project untouched as the fallback; one run of the look script puts it back (`TECHNICAL_ARCHITECTURE.md` D-037).
> - How the hero is really made today, with numbers: `GRAPHICS_AUDIT.md` §1.

---

## 1. Identity

| | |
|---|---|
| Name | **Kael** (from the Stage 2 document). Working title: "the Exiled Heir". Heir of the fallen kingdom of **Vareth**. |
| Age / build | 25 to 30. 185 to 190 cm. Athletic and lean: a swordsman who also climbs and runs walls. **Not** a bodybuilder. |
| Bearing | Calm, disciplined, elegant. Cold, confident expression. He moves no more than he has to. |
| Read in one second | A **long black coat with a royal-blue lining**, **silver-white hair swept back**, and a **dark curved sword at the left hip**. |

## 2. Originality rules

The brief names two existing characters as inspiration (the silver-haired swordsman of *Devil May Cry 5* and the black-sword hero of *Bleach*) and asks for **original assets inspired by them, not copies**. The game cannot ship a renamed copy of either, so this is how the line is drawn:

| Taken from the references (mood only) | Made our own |
|---|---|
| Silver-white hair, pale skin, a cold and elegant attitude | The **face**: built in MetaHuman Creator from Epic's presets, not modelled on anyone |
| A long dark coat with a blue lining | The **coat's cut and ornament** (§4): side-fastened in the manner of Vareth's riding coats, embroidered with the sword's moon-sign script |
| A dark, slightly curved sword that has a second, larger form | Both **sword shapes** (§7), the transformation and every attack's look |

Guardrails that still hold from v1.0: the coat is **never red**; no demonic arm; no sand or time dagger; no turban-and-vest "desert prince" costume; never the face, costume or silhouette of an existing game or anime hero.

## 3. Head and face

- **Hair:** silver-white, **swept back**, with loose natural strands. MetaHuman style: `S_SlickBack` (short hair brushed back off the forehead), in game since 2026-12-23. In game it is a light silver: MetaHuman Creator's "white" is the grey of ageing hair, so the look script sets the strands' pigment close to zero (development log, 2026-12-23 about 17:30). **Since 2026-12-24:** `Hair_M_SideSweptFringe`, a medium, layered style with a fringe, the nearest of the library's 38 styles to the sheet, in silver with a little pigment so darker strands show; `S_SlickBack` stays as the way back.
- **Eyes:** steel blue (in game since 2026-12-23).
- **Skin:** pale.
- **Scars:** subtle. Proposal (yours to change): a thin scar through the left eyebrow and a short one along the right jaw.
- **Eyebrows:** dark ash, not white. (Tested: white ones glitter like frost in game.)
- **Clean-shaven** since 2026-12-23: the design sheet shows no beard, and the stubble he was first built with added years.
- **Age 25 to 30:** his built skin is an older man's. Until he is rebuilt with a younger skin, the look script draws the skin's lines at 45 % of their depth.
- **Expression range** for cutscenes: cold calm, contempt, restrained anger, grief, the rare half-smile.

## 4. Costume

From the brief:

| Part | Detail | Material |
|---|---|---|
| Coat | Long black combat coat to mid-calf, **high standing collar**, deep royal-blue lining | Black leather, satin sheen, worn lighter at the edges |
| Embroidery | Silver thread with **original ornamental symbols** | The mark of the eclipse on the back and a band of pointed arches round the hem (built 2026-12-24, "As built" below); the moon-sign script of the sword (§7) along the collar and cuffs is still to come |
| Inner layer | Fitted black shirt | Matte cloth |
| Legs | Black tactical trousers | Heavy cloth, reinforced knees |
| Hands | Leather gloves | Black leather |
| Feet | Black combat boots | Leather, soft soles for climbing |
| Fittings | Buckles and belts; the sword belt with two hanging straps for the scabbard | Blackened and silver metal |
| Armour | **Subtle** silver armour, **asymmetric** | Worn silver |

Design choices added here to make it ours (proposals, yours to change):

- The coat **fastens to one side** across the chest, like a riding coat of Vareth, and not down the middle.
- From the waist down the back is **split into two panels** so it opens for running, climbing and wall runs.
- Asymmetry: one silver plate on the **right shoulder** (the sword arm) and one vambrace on the **left forearm** (the guarding arm). Built as two plates on the right **upper arm**: a plate over the shoulder joint cut into the coat whenever he lifted the arm.

**Practicality rule (for parkour):** nothing may block the arms going above the head, and nothing loose may hang below mid-calf. Every piece must survive the hang, climb-up and wall-run animations without visible clipping.

**As built, second version (2026-12-23, `SKM_Ren_Outfit`, asset registry A-013):**

| Part of the brief | In the game | Missing |
|---|---|---|
| Coat | Long black leather coat to mid-calf; standing collar, high at the back and open in a V at the front; royal-blue lining (tails, collar, turned-back cuffs); closing off to one side with a silver strap and four clasps; back split into two tails; silver edge bindings. Its body hangs taut between chest and belt | Still reads as fitted; a looser cut with folds needs cloth simulation. The tails swing since 2026-12-24 (strips of bones, not cloth) |
| Embroidery | Since 2026-12-24, as raised silver cord: **the mark of the eclipse** on the back (sun's rim, crescent, sixteen rays, a fang pointing down, two horns; 23 x 31 cm, our own design), a small mark on the right chest, a band of pointed arches round the hem | Your opinion on the design. Nothing yet on sleeves and collar; no fine script along the edges |
| Inner layer | A fitted black neck band inside the collar, and the shirt's top over the collarbones | The rest of the shirt (never seen under the closed coat) |
| Legs | Black trousers (heavy cloth scan) | Reinforced knees |
| Hands, feet | Black leather gloves; black boots with straps and soles | |
| Fittings | Main belt with buckle, slanted sword belt | The two hanging straps for the scabbard |
| Armour | Two overlapping silver plates on the right upper arm; a silver guard round the left forearm | A plate on the shoulder itself (tried, it cut into the coat); ornament on the plates |

Made by script on his own body (D-025), so it can be made again when his body is rebuilt. His body under it is not drawn. Tested standing and **in movement** (sprint, vault, climb, wall climb: development log, 2026-12-23); not yet looked at closely in movement. **Rejected by the user on 2026-12-24; the fallback since 2026-12-25.**

**As built, open coat (2026-12-25, `SKM_Ren_OutfitOpen`, asset registry A-015). This is what he wears now.**

| Part of the correction | In the game | Missing |
|---|---|---|
| Coat, worn open | Long black leather coat, open down the front, framing the shirt; lapels; a narrow tailored waist; natural shoulders with set-in sleeves; soft folds at the elbows; raised seams at the armholes; a half belt at the back | The leather is even everywhere: no wear, no stitching, no creases painted in (step 3). A seam ridge crosses the upper arm. From behind, the coat clings to his seat below the half belt instead of falling straight |
| Collar | High standing collar, higher at the back, sloping straight down under the jaw to the lapels; narrow silver edge | Ornament on it |
| Lining | Midnight blue (`#15275F`), on the inside only: it shows where the tails open and inside the collar | A satin sheen of its own |
| Tails | Four separate tails (slit at the front, the back and both sides), 84 cm, swinging on 16 chains of 6 links | They are flat sheets, not cloth: no wrinkles. Not yet seen in movement in the game |
| Inner shirt | A separate fitted black shirt with a V neck and a row of buttons, complete down to the belts (left open only under the arms, where it is never seen) | Cloth folds |
| Belts | Two belts with silver buckles across the shirt, under the coat fronts | The two hanging straps for the scabbard |
| Hands, legs, feet | Black leather gloves; fitted black trousers; ankle boots shaped on his feet (narrow instep, tapered toe), with soles | The boots' insteps show soft pleats; reinforced knees; detail on the gloves |
| Embroidery | The mark of the eclipse on the back and the band of arches round the hem, as raised silver cord; narrow silver bindings on collar, lapels and edges | The vine-like silver along collar, front edges, lapels, sleeves, spine and shoulder seams: step 3 |
| Removed | The blue cuffs, the two arm plates, the forearm guard and the front clasps are gone | |

Seen in the game in the look room on 2026-12-25 (pictures: `Docs\Captures\Kael_Visual_Fix\OpenCoat_Step2\`). Honest judgement: the silhouette now follows the sheet (open coat, shirt, lapels, collar, no plates or cuffs), and the holes the closed coat showed at the armpits are gone. It is still a generated outfit on two tiling scans and does not yet look like the sheet's tailored, embroidered leather; steps 3 and 5 are for that.

## 5. Colour palette (from the brief)

| Use | Colour | Hex |
|---|---|---|
| Coat, base black | Near-black | `#101114` |
| Lining, deep | Deep royal blue | `#101D42` |
| Lining, lit; ribbon | Royal blue | `#234D9B` |
| Silver: embroidery, armour, sword fittings | Cool silver | `#B8BEC8` |
| Dark metal, leather | Warm charcoal | `#252328` |
| Energy (sword glow, effects) | White-blue | `#B9DFFF` |
| Hair | Silver-white | `#E8E6E1` |

About 75 % black and charcoal, 15 % blue, 10 % silver. The white-blue glow is reserved for the awakened sword and its attacks.

## 6. Cloth and hair movement

Required by the brief: the coat, the sword's ribbon and the hair react to every movement (run, jump, wall run, climb, attacks) **without clipping** through the body. Tool: Chaos Cloth for the coat and ribbon, the groom's own physics for the hair.

Status: **no cloth simulation exists yet.** The ribbon hangs and flows as a chain of points that bends its mesh (2026-12-23); it does not fold or flutter as cloth would. The coat's tails swing since 2026-12-24 on 12 strips of loose bones (`TECHNICAL_ARCHITECTURE.md` D-030): they hang, trail behind a run, open at the slits and are kept off his legs. That is movement, not cloth: the skirt does not wrinkle, and the coat's body and sleeves still follow his bones. Chaos Cloth stays the later upgrade. The open coat (2026-12-25) has four tails on 16 strips of 6 links (84 cm); in the game they have only been seen standing so far.

## 7. Weapon — Eclipse Fang

One sword with two forms. **Built and in the game** (2026-12-23); details of how in `TECHNICAL_ARCHITECTURE.md` D-022.

| | Sealed | Awakened |
|---|---|---|
| Character | Fast, precise, elegant | Heavy, long, with energy attacks |
| Size | 112 cm overall, 82 cm blade, 3.7 cm wide | 153 cm overall, 112 cm blade, up to 15 cm wide |
| Blade | Blackened steel with a silver cutting edge; a gentle curve; the back is sharpened for the last third | Two dark, obsidian-like plates around a **glowing white-blue core**; the back plate ends in a second point, the "fang" |
| Hilt | Crescent guard, black leather grip under a spiral of silver wire, ring pommel | The same family, larger; dark collar |
| Details | A band of engraved **moon signs** (our own script) that glows faintly | The signs and the core glow; a small light travels with the blade |
| Ribbon | Short, midnight blue, from the pommel ring | Long, flowing |
| Carried | In a black lacquer scabbard with silver bands at the **left hip** | Across the **back**, grip over the right shoulder (the scabbard stays at the hip, empty) |
| First combat numbers | damage ×1.0, reach ×1.0, speed ×1.0 | damage ×1.6, reach ×1.4, speed ×0.8, energy attacks unlocked |

**What makes it ours.** The curve, the sharpened back edge and the hilt proportions come from the Persian-inspired sabres of the game's own kingdom. The guard is a crescent (the eclipse), not a round or cross guard. The grip is wire-wound, not a diamond cord wrap. The awakened form is two plates around a core with a back fang, not a cleaver. The engraving is a script of moon phases drawn for this game.

**Transformation** (1.2 seconds, never an instant swap): the blade floods with light and swells slightly → at the brightest moment (0.5 s) it takes its new shape inside the light → a thin shell of light snaps outward → the light drains and the new blade settles to its size. The combat numbers change at the moment of the swap.

**Controls:** **R** (gamepad: D-pad up) draws the sword or puts it away. **F** (gamepad: left bumper) changes its form.

**In the hand:** his fingers close around the grip in a fist just behind the guard (a pose computed from the hand's bones and the grip's size, `TECHNICAL_ARCHITECTURE.md` D-024). The hand opens again when the sword is put away.

**At the hip:** while he stands or walks, his left hand holds the scabbard just below the guard, elbow bent back (also computed, D-024). The hand lets go when he runs, jumps, climbs, dodges or draws.

Not done for the weapon: the hero's own animations for drawing, sheathing and transforming (he does not move; the sword changes place at once), particles (the slots exist, no Niagara effect is made), real cloth for the ribbon (it flows as a bending chain, §6).

## 8. Combat style and abilities (from the brief; none built yet)

- Style: precise and economical. Light and heavy attacks, quick-draw cuts from the scabbard, combos, aerial attacks, parry and counter.
- Four named abilities: **Crescent Rift**, **Phantom Step**, **Eclipse Cut**, **Abyss Awakening**. Their exact behaviour is to be designed with the user when the combat system is built (`DEVELOPMENT_ROADMAP.md`, combat track).
- The sealed form is the fast, technical set; the awakened form is the heavy set and the only one with energy attacks.

## 9. Animation requirements

The full list with sources and status is in `ANIMATION_REGISTRY.md`. Character-specific notes:

- Idle is **still and composed** (the opposite of v1.0's restless idle). With the sword at the hip, the left hand rests on the scabbard.
- Parkour moves keep the sword and coat clear of the wall and of the body; wall contact uses hand and foot IK.
- Sword animations needed first: draw, sheathe, awaken, seal, and a hand pose that closes around the grip.
- Facial animation for cutscenes: the MetaHuman facial rig (Live Link Face or MetaHuman Animator later).

## 10. What exists today, and who makes the rest

| Piece | State (2026-12-23) | How it gets finished | Who |
|---|---|---|---|
| Body and face | **In game**: our own MetaHuman (`MHC_Ren`), light skin, a face blended from two of Epic's presets; clean-shaven, skin lines softened (2026-12-23) | Rebuild by script with a younger skin and the hair, eyes and height of §1 and §3 | Claude; its last stage needs about 24 GB of free memory, which this PC only has with VS Code closed (`TODO.md`, "Now" item 3) |
| Hair | **In game**: silver-white, swept back (`S_SlickBack`, taken from MetaHuman Creator's library and bound to his head by `setup_ren_look.py`, 2026-12-23). The foil look is fixed (D-023); grey turned to silver (2026-12-23). | The rebuild makes the same style part of the MetaHuman itself, with its far-distance versions (needed before a game is packaged). Hair physics: not started. | Claude |
| Eyes, scars | Eyes **in game**: steel blue (our own copies of the eye materials, `setup_ren_look.py`, 2026-12-23). No scars. | The rebuild writes the same colour into the MetaHuman itself; scars need a skin-texture edit (to be worked out) | Claude |
| Clothes | **In game since 2026-12-25: the open coat** (`SKM_Ren_OutfitOpen`, §4 "As built, open coat"): open leather coat with lapels and collar, a separate shirt, belts, trousers, boots and gloves; next come its own textures and the embroidery along the edges (visual correction, step 3), then cloth movement (step 5). **Before it, second version** (2026-12-23, now the fallback): coat with standing collar, shirt band, arm plates and forearm guard, trousers, boots, gloves and belts as one outfit modelled by script on his own body (`SKM_Ren_Outfit`, §4 "As built"). You chose this on 2026-12-23 ("Claude builds them now"). Tested in the game standing and in movement | Your opinion; looser coat body; ornament on the armour. Silver embroidery since 2026-12-24 (§4 "As built"). The tails swing since 2026-12-24 (strips of bones, D-030); real cloth simulation stays an upgrade. A bought outfit that MetaHuman Creator fits to his body stays possible as an upgrade (`TODO.md`). Clothes cut for Epic's old fixed bodies do not fit him (tested 2026-12-23: his legs showed through) | Claude; you say what looks wrong |
| Sword, both forms, scabbard, ribbons | **In game and tested** (§7), held in a closed fist; left hand on the scabbard at the hip | Animations, particles, cloth ribbon | Claude; animations need a source (`ANIMATION_REGISTRY.md`) |
| Combat and abilities | Nothing | Combat track | Claude |
| Face animation | Nothing | Later | Claude + you |

Earlier assets that are no longer used but still in the project (removing them needs your permission): the mannequin costume blockout and the Oathsplitter placeholders (`ASSET_REGISTRY.md` A-003, A-006) and the stand-in MetaHuman Kellan (A-007).
