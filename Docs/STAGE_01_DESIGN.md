# Stage 01 — "The Fallen Kingdom"

> Status: **document received 2026-12-24. Chapter 1's route exists as `L_FallenKingdom` with interim art; the rest is not built.**
> Decided by the user on 2026-12-24 (`Docs/Source/Brief_Visual_Production_Correction.txt`): the palace court `L_Stage01` becomes **Chapter 04, The Courtyard of Souls**; the coat is worn open; "Combat and Campaign Vol. 02" leads on combat and controls. The three questions of §6 are answered.
> Source: the user's document `Stage_01_The_Fallen_Kingdom.pdf` (13 pages, 7 concept pictures). A copy is in `Docs/Source/` (the PDF is not in git, its text copy `Stage_01_The_Fallen_Kingdom.txt` is).
> This file keeps the requirements and the plan. It replaces nothing the user wrote; where it shortens, the text copy has the full wording.
> The document's own note applies: *names, lore and timing are proposed creative decisions; the images are concept references, not usable 3D assets.*

## 1. The honest starting point

Claude built a first level called "Stage 1" on 2026-12-23 **without this document** (it had not arrived). That level, the *Forecourt of the Eclipse Gate* (`L_Stage01`: a sandstone palace court with a pool and fire bowls at dusk), is **not** the stage described here. The document asks for a rain-soaked Gothic city at midnight with seven connected chapters, enemies and a boss.

What can be kept: the forecourt is a royal courtyard with columns and open space, which is what chapter 4 ("The Courtyard of Souls") asks for. Proposal: restyle it for night and rain and use it there. It stays untouched until the user agrees.

## 2. What the document asks for

- **Length:** 18 to 22 minutes on a successful first playthrough.
- **Mood:** midnight, rain, thunder, wind, fog; cold moonlight against warm torches; a little blue-white energy. Enemies, goals and climbable surfaces must stay easy to read. No heavy bloom or fog.
- **Architecture:** Gothic mixed with Persian-inspired: stone walls, arches, geometric panels, cathedral towers, statues, broken bridges, rooftops, markets, courtyards, chains, stained glass, crimson banners, rubble, wet stone.
- **Story:** the Kingdom of Vareth was guarded by the Eclipse, a power held through a sacred sword. The king tried to conquer death; the corruption turned citizens into monsters and guards into soulless warriors. Kael Vareth, the last heir, returns after twenty years of exile with Eclipse Fang. A voice calls him to the Cathedral of Silence.
- **Sword:** the stage starts with the sealed sword; the awakened form is unlocked after the boss.

### The seven chapters

| # | Minutes | Place | What the player does | Story beat |
|---|---|---|---|---|
| 1 | 00–02 | **The Return**: entrance bridge and main gates; rain, broken statues, fallen banners, a damaged gate | Learns movement, camera, sprint (Shift), jump, basic vault. Control is given quickly | Short opening scene shows Kael and his glowing sword. Kael: "Twenty years... and nothing has changed." |
| 2 | 02–05 | **The Silent Streets**: abandoned market, narrow streets, ruined stalls, puddles, flickering torches | One Forsaken, then more. Learns light and heavy attacks, combos, dodge, lock-on, parry | A royal symbol reacts to Eclipse Fang and opens the passage. **Checkpoint** |
| 3 | 05–09 | **The Broken District**: collapsed bridges, rooftops, balconies, deep chasms | Sprint jump, wall run left and right, wall jump, ledge grab and pull-up, vault, slide, beam balance, vertical climb, rooftop jump. Recovery platforms, one optional reward | A distant creature moves behind the cathedral towers |
| 4 | 09–12 | **The Courtyard of Souls**: royal courtyard, statues, columns, banners; the gates close | Three short waves: Forsaken; Fallen Knights and an Abyss Stalker; a mix with a Soul Weaver. Learns launchers, air combos, guard break, Crescent Rift | Voice: "You carry his blade... but you are not your father." Kael: "Show yourself." **Checkpoint** |
| 5 | 12–15 | **The Cathedral Ascent**: destroyed tower, broken stairs, chains, beams, stained glass, collapsing platforms | Harder wall runs, climbing, precise jumps, traps. Two mechanisms open the upper passage | Reaches the main chamber. **Checkpoint before the boss** |
| 6 | 15–19 | **The Hollow Guardian**: round cathedral arena, wet stone, moonlight, statues, walls he can use, safe landing platforms | Boss in three phases: 100–65 % heavy melee; 65–30 % faster attacks and shockwaves; 30–0 % exposed core, with an optional attack from the air after a wall move. **A way to win from the ground is required** | Guardian: "The blood of the king... returns." Kael: "I am not my father." |
| 7 | 19–20 | **The Awakening**: ancient altar and underground gate | Eclipse Fang changes to its awakened form; a short memory of the king before an ancient being; progress is saved | Voice: "You were never sent away to protect the kingdom. You were sent away to protect the world from yourself." Two glowing eyes. Next: *Beneath the Eclipse* |

Checkpoints: at the entrance, after the streets, after the broken district, after the courtyard, before the boss. A fall respawns nearby; the boss restarts without replaying the stage.

### Enemies and boss

| Name | What it is | Behaviour asked for |
|---|---|---|
| The Forsaken | Corrupted citizens with claws | Patrol, chase, claw combos, can be staggered |
| The Fallen Knight | Broken royal armour, sword | Blocks, heavy strike, counter; needs a guard break |
| The Abyss Stalker | Four-legged obsidian beast | Flanks, jumps, retreats; climbs walls where possible |
| The Soul Weaver | Floating hooded caster | Ranged shots, moves away, supports others; open to attack while casting |
| **The Hollow Guardian** (boss) | 4–5 m corrupted commander: black armour, crimson cape, halberd, exposed blue-white core | Charge, horizontal and vertical swings, ground slam, shockwaves, recovery windows, stagger, weak point, health bar, death scene. No unavoidable damage |

Every enemy needs a readable outline, clear warning moves, sounds and a death.

### Systems the document lists

- **Combat:** light and heavy combos, directional attacks, launchers, air combos, dodge, parry, counter, lock-on, dash attacks, hit reactions, weapon traces, damage, stagger, input buffering, cancel rules, style rank where practical, hit-stop. Crescent Rift is a blue-white energy slash.
- **Parkour:** keep what exists; add slide, beam balance, wall-to-wall transition, double jump "if supported". The wall-run body rules of the earlier brief are repeated.
- **Level building:** all seven areas in simple shapes first, sized from the hero's measured speeds and jumps; playtest the whole route before the art pass. Top-down and side layouts.
- **Pieces to build:** walls, arches, panels, columns, tiles, stairs, balconies, roofs, bridges, beams, ledges, doors, gates, windows, statues, altars, chains, torches, banners, market stalls, crates, barrels, rubble, plants, mechanisms.
- **Scenes and sound:** opening, sword reaction, distant creature, courtyard dialogue, boss intro and phase changes and defeat, awakening, gate reveal (short, skippable). Rain, thunder, wind, creatures, bells, chains, footsteps by surface, cloth, sword, impacts, parry; music for exploring, fighting and the boss.
- **Screen:** health, energy, weapon form, cooldowns, lock-on, boss bar, prompts, objective, checkpoint and stage-complete notices.
- **Performance:** 60 frames per second on a suitable PC, measured.
- **Done means:** all seven chapters connected; 18–22 minutes; every jump physically possible; working enemies and three boss phases; awakening and checkpoints work; no known blockers; a packaged Windows build launches. "Do not claim unverified success."

## 3. The look, from the concept pictures

Seven pictures are in the PDF. They are mood references only (the document says so); nothing in them is copied.

- **The city:** black-grey wet stone, tall Gothic towers, a cathedral on the skyline with a cold blue glow, a full moon behind rain clouds. Arched stone bridges over deep chasms with waterfalls. Timber walkways, railings and ladders. Market stalls with red cloth roofs, crates, carts. Tattered crimson banners with a pale emblem. Small warm torch and window lights. Hooded stone statues.
- **The hero sheet:** the long black coat is worn **open**, with a black shirt and belt under it; tall collar; silver vine-like embroidery on the collar, the front edges, the forearms, the hem and down the spine; blue lining showing at the fronts. Slim, tailored outline. Sword: black scabbard with silver ornament, pale wrapped grip.
- **A monster sheet:** a tall, thin armoured wraith with long claws, torn dark-red cloth and blue glowing eyes and cracks.

Differences from the hero as built today (`CHARACTER_DESIGN.md`): his coat closes with clasps instead of hanging open; it reads bulkier; the embroidery is three bold motifs instead of vines along the edges; he has arm plates the sheet does not show.

## 4. State on 2026-12-24

| The stage needs | State |
|---|---|
| Movement: run, sprint, jump, vault, climb, ledge, wall run, wall jump | **Exists**, tested in the parkour gym |
| Slide, beam balance, wall-to-wall, double jump | Nothing |
| Hero and sword with two forms | **Exists** (coat, embroidery, swinging tails; sword changes form). No attack animations |
| The seven places | Chapter 1's route is playable in `L_FallenKingdom` (bridge, broken span, court, gates; the hero reaches the goal in 23 s in the test run). Its look is **interim**: simple generated pieces, judged not realistic by the user (`GRAPHICS_AUDIT.md` §3). Chapter 4's court exists as `L_Stage01`, still in its dusk look. The other five: nothing |
| Night, rain, wet stone, moon, torches | First version in `L_FallenKingdom`: night sky, moon, fog, fires, wet surfaces with pools, lightning. The rain is a drawn texture, not particles |
| Combat | Nothing. Needs attack animations the project does not have |
| Four enemies and their behaviour | Nothing (no models, no animations, no AI) |
| The boss | Nothing |
| Screen (health and so on), checkpoints, saving | Nothing |
| Scenes, voices, sound, music | Nothing |

## 5. Plan: the order of work

The whole stage is a large job: seven places, four enemies, a boss, combat, sound and scenes. It will take many steps. Each step below ends with something the user can see or play.

1. **Chapter 1, "The Return", as a real place** (next): the entrance bridge and the main gates at midnight in the rain, with wet dark stone, banners, torches, broken statues and the cathedral on the skyline. Playable with the movement that exists. It becomes what the game starts in.
2. **Chapters 3 and 5 as routes**: the Broken District and the Cathedral Ascent use the parkour that exists; slide and beam balance are added on the way.
3. **Chapter 2 and 4 as places**: streets and market; the courtyard (the forecourt, restyled, if the user agrees).
4. **Combat core** and the first enemy (the Forsaken). Blocked until attack animations are in the project (`TODO.md`).
5. The other three enemies, then the boss and its arena.
6. Checkpoints and saving, the screen, the awakening scene, sound.
7. A full playthrough with a stopwatch, fixes, a packaged build.

### Where this plan differs from the document, and why

- **Real surfaces from the start, not grey blocks first.** The document asks for a grey test version of all seven areas before any art. The user said on 2026-12-23 that they do not want to look at grey training stages any more. So each chapter is built with its real surfaces straight away, sized from the hero's measured movement, and corrected after play.
- **One design file per stage, not ten.** The document lists thirteen files to maintain (story, layout, parkour, enemies, boss, registers, test plan...). The user's standing rule is no unnecessary files. This file holds the stage's design in sections; assets and animations stay in the existing registers (`ASSET_REGISTRY.md`, `ANIMATION_REGISTRY.md`).
- **Originality.** The document names existing games as references for feel and says not to copy them. Hero, enemies, boss and places are our own designs.

## 6. For the user to decide (answered 2026-12-24)

Answers: 1. yes, it becomes Chapter 04; 2. open; 3. "Combat and Campaign Vol. 02" leads. Still open: which professional architecture to build Chapter 1's entrance from (`GRAPHICS_AUDIT.md` §4).

1. May the forecourt built on 2026-12-23 become chapter 4 (restyled for night and rain), or should it be dropped?
2. The hero's coat: keep it closed with clasps as built, or change it to hang open over a shirt as on the sheet? (A change means rebuilding the coat's front.)
3. The later document *Combat and Campaign* changes the controls and adds fighting without the sword (`CAMPAIGN_AND_COMBAT_DESIGN.md`). Which document leads where they differ?
