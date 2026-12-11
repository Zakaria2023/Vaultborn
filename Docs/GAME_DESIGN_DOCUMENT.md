# Game Design Document

> Status: **Draft v0.2**. Last updated: 2026-12-11.
> Internal codename: **Vaultborn** (D-001). Public title: TBD (checked against existing games and trademarks before announcing).
> Creative direction decided by the dev team (Claude) at the user's request on 2026-12-11. Everything here is **original**; genre references describe *feel*, not content we copy.

---

## 1. High concept

**A cocky half-human relic-bearer climbs a vertical, sky-cracked city from its deepest vault to its golden crown, turning momentum into firepower.**

A third-person action-adventure in which **acrobatic traversal** and **stylish sword combat** share one resource: **Surge**. Running the walls charges you up; fighting with style charges you up; spending Surge unleashes your most spectacular moves. Movement *is* combat preparation, and combat flows straight back into movement.

**Genre references (feel only):** acrobatic action-adventure for traversal, environmental puzzles and cinematic tone; character-action games for combo depth, aerial combat, dodge/parry timing, style ranking and a confident, wise-cracking hero.

**We do not use:** names, characters, story, weapons, music, art, level layouts or recognisable visual identity from existing games. Specifically avoided: red longcoats and white hair, demonic arms, twin-brother rivals, sand/time/dagger themes, Persian palaces.

---

## 2. Design pillars

1. **Flow.** Movement chains naturally: run → wall-run → hook-swing → grab → vault. The player should rarely be forced to stop.
2. **Momentum is power.** Traversal and stylish combat both feed Surge. The best players never stop moving.
3. **Style with substance.** Combat rewards variety, timing and creativity, not button-mashing. Every enemy attack is readable and every defensive move is fair.
4. **The city is the puzzle.** Levels are vertical; routes, timing and spatial reasoning are the main puzzle types.
5. **Responsive, then cinematic.** Animation quality matters, but input is king. The player can always predict when control returns.

---

## 3. World — Aurelith, the Terraced City

Aurelith is a colossal **gothic cathedral-city** carved into the walls of a bottomless canyon. Street upon street of dark stone row-houses with pointed-arch windows, flying buttresses, spires, iron bridges and gaslit alleys are stacked vertically toward a vast cathedral at the top. Its rulers lived at the top, in the **Gilded Crown** (the golden cathedral); its secrets were buried at the bottom, in the **Undervaults**.

*Direction change (2026-12-11, user request):* the environment mood follows modern gothic character-action games: a grand European gothic city at night, rain-wet, invaded by something monstrous. Original take: the invader is the Hollow's **violet obsidian crystal growth**, spreading through streets and walls (no demon trees, no copied city).

Twenty years ago the city's ruler tried to force open the sky to reach the power beyond it. The sky **cracked**. Through the **Rift**, a violet-black scar across the heavens, poured the **Hollow**: creatures of obsidian glass bound together by living shadow. Now the city is half-ruined, half-overgrown, partly frozen mid-collapse, and crawling with Hollow.

**Why this world works for the game:** a vertical city is a natural parkour playground. Collapsed architecture creates traversal puzzles, and the story's journey (bottom → top) *is* the level progression.

### Districts (level order, bottom to top)

| # | District | Traversal theme | Combat theme |
|---|---|---|---|
| 1 | **The Undervaults** | Tutorial: vault, mantle, ledges | Shardlings; learn combos & dodge |
| 2 | **The Cistern Ward** | Water channels, pipes, beams | Shield-bearers; guard breaks |
| 3 | **The Bell District** | Wall-runs between towers, timed bell mechanisms | Ranged enemies; keep moving |
| 4 | **The Hanging Gardens** | Vines, swinging, hook-points | Agile stalkers; reactions |
| 5 | **The Aqueduct Span** | Long momentum runs over the abyss | Heavies on narrow ground; parry |
| 6 | **The Gilded Crown** | Everything combined, collapsing architecture | Final boss |

---

## 4. Characters

### Protagonist — **Ren Ashvale**

- **Who:** 24 years old. Found as a baby inside a sealed vault at the bottom of the city (the "Vaultborn"), raised by the Castellan. Half-human: his heart was replaced with an ancient relic engine, the **Ember Core**, which keeps him alive and lets him absorb kinetic energy.
- **Personality:** cocky, quick with a joke, theatrical in a fight. He hides grief and a fear that he is "not really human" behind the swagger. Grows from showing off to fighting for something.
- **Look:**
  - charcoal-black asymmetric longcoat with **ember-orange lining** that glows brighter as Surge fills;
  - dark, messy hair with one streak of ash-grey;
  - fingerless gloves, wrapped forearms;
  - light leather armour built for climbing;
  - a faint glowing seam over his chest where the Ember Core sits.
- **Silhouette goal:** instantly readable from behind (the camera's view). The long coat tail and the glowing orange lining are his signature.

### Companion voice — **Wick**

The consciousness living inside the Ember Core, a tiny, sarcastic ember-spirit voice only Ren can hear. Ancient, tired, secretly protective. Wick delivers tutorials, hints and banter without stopping gameplay, and appears as a small floating flame during story moments.

### Antagonist — **Castellan Orren Vey**

Ren's adoptive father and mentor, the man who sealed baby Ren in the vault and later raised him. Orren believes the Rift can be *finished*: fully opened, it would make Aurelith's people immortal. He needs the Ember Core to do it. He is calm, loving, utterly convinced, and the final boss at the top of the Gilded Crown.

### Supporting

- **Isska Marrow:** a sharp-tongued scavenger and engineer who maps safe routes through the ruins. She runs the hub and the upgrade shop, and is Ren's rival-turned-friend.
- **The Hollow Choir:** the hive voice of the Hollow, heard as whispers near the Rift.

---

## 5. Story outline (three acts)

1. **Awakening (Districts 1–2).** The Undervault seal breaks; Ren is attacked by Hollow and discovers the Ember Core can absorb momentum. Wick wakes up. Ren learns the Castellan has vanished upward.
2. **Ascent (Districts 3–5).** Climbing through the city, Ren meets Isska, fights Hollow champions, and uncovers the truth: Orren caused the Cataclysm, and Ren's Core was built to be the key that finishes the Rift.
3. **The Crown (District 6).** Ren confronts Orren at the top. The final choice is to give up the Core (and his life) to seal the Rift, or to find another way, set up by Wick's sacrifice.

Tone: **stylish and fun on the surface, with real heart underneath.** Target rating roughly Teen (stylised violence, no gore: Hollow shatter into glass and embers).

---

## 6. Core loop

```text
Explore & traverse  →  Spatial / timing puzzle  →  Combat arena
        ↑                (Surge builds)                 ↓
 New routes open  ←  New move / weapon / upgrade  ←  Style rank reward
```

---

## 7. Signature systems

### 7.1 Surge (the unifying resource)

- **Gained by:** uninterrupted traversal chains (wall-run → jump → grab without touching the ground), stylish combat (variety, no repetition, no damage taken), perfect dodges and parries.
- **Spent on:**
  - **Surge Arts:** special attacks, each costing one Surge bar.
  - **Overdrive:** a limited-time empowered state; faster attacks, extra damage, a burning coat.
- **Visual feedback:** the coat lining and chest seam glow brighter as Surge fills, so the player reads Surge on the character, not only on the HUD.

### 7.2 Weapons

| Weapon | Role | Notes |
|---|---|---|
| **Oathsplitter** (sword) | Main melee weapon | **Anime-katana style** (style reference from the user: Bleach; original design, no specific anime sword copied). Two oversized katanas that **lock together side by side**. *Sword mode:* one wide curved two-handed blade; slower, heavy hits, launchers. *Twin mode:* dual katanas; fast, air combos. Switch mid-combo. Look: dark blade, pale cutting edge, glowing ember groove, dark-gold oval guard, black cord-wrapped grip, ember cord tassel. Blockout: `Art/Weapons/Oathsplitter/`. |
| **Hookblade** (chain) | Traversal **and** combat | A bladed hook on an ember chain. *Traversal:* swing from hook-points, zip to ledges. *Combat:* pull small enemies to you, or zip to big ones. |
| Later unlocks | Variety | One additional weapon per act (designed later). |

### 7.3 Style rank

The rank climbs with varied, unhit combat and decays over time or when Ren takes damage:

**Kindle → Spark → Flame → Blaze → Wildfire → ASHEN**

A higher rank gives more Surge and better rewards.

### 7.4 Flow links (traversal ↔ combat)

- Wall-run attack, hook-swing kick, ledge-drop plunge attack.
- Kick off an airborne enemy as if it were a wall (enemy-step).
- Launch an enemy, hook-zip after it, and continue the combo in the air.

---

## 8. Player verbs (target feature set)

| Category | Verbs | First milestone |
|---|---|---|
| Locomotion | walk, run, sprint, jump, land, turn in place | M1 |
| Defensive | dodge / dash (with invulnerability window) | M1 (movement), M3 (i-frames) |
| Traversal I | vault, mantle, ledge hang, shimmy, climb up, drop down | M2 |
| Traversal II | wall-run, wall-jump, beam balance, hook-swing, slide | M5 |
| Combat I | light combo, heavy attack, hit reactions, lock-on | M3–M4 |
| Combat II | launcher, aerial combo, parry, Surge Arts, Overdrive, style rank, twin mode | M6 |
| Puzzle | bell/lever mechanisms, pressure plates, movable objects, timed traps | M7 |

### Default controls (initial; rebinding planned)

| Action | Gamepad | Keyboard / mouse |
|---|---|---|
| Move / look | Left stick / right stick | WASD / mouse |
| Jump / traversal | A (bottom) | Space |
| Light attack | X (left) | Left mouse |
| Heavy attack | Y (top) | Right mouse |
| Dodge | B (right) | Left Shift |
| Lock-on | Right bumper | Middle mouse / Tab |
| Hookblade | Left trigger | E |
| Surge Art / Overdrive | Right trigger | Q |
| Weapon mode switch | Left bumper | F |
| Sprint | Left stick click | Left Ctrl (toggle) |

## 9. Feel targets (to be tuned by playtesting, not final numbers)

- Input buffer: pressing an attack/dodge slightly early still registers.
- Every attack defines its *commit* (cannot cancel), *cancel* (can dodge out) and *combo* windows.
- Hit-stop on impact, camera shake scaled by attack weight, Hollow crack and leak embers when hit.
- Traversal snaps believably to ledges using motion warping, never teleporting visibly.
- Camera never hides the next traversal target or an attacking enemy.

## 10. Enemies — the Hollow

Obsidian-glass bodies held together by violet shadow. When hit they **crack**, and ember light leaks from the cracks (strong hit feedback). On death they **shatter**.

| Enemy | Archetype | Teaches |
|---|---|---|
| **Shardling** | Grunt | Basic combos and dodging |
| **Bulwark** | Shield-bearer | Guard breaks, attacking from behind, hook-pull |
| **Lancer** | Ranged (throws glass spears) | Keep moving; close distance with the hook |
| **Flicker** | Agile, teleport-dashes | Reactions and parry |
| **Colossus** | Heavy | Parry/dodge timing on narrow ground |
| **Choir Champions** | One boss per district | Combine traversal and combat in the arena |

AI groups take turns attacking (attack tokens) so fights stay readable.

## 11. Art direction

- **Palette:**
  - City: cold blue-grey wet stone, black iron, slate roofs; warm **amber gaslight** pools.
  - Rift and Hollow: deep violet-black with violet-white crystal glow.
  - Hero: charcoal with **ember orange**.
  - Gilded Crown: gold and amber, the warmest place in the game.
- **Readability rule:** orange = Ren and player-relevant things (hook-points and grabbable ledges get a faint warm edge); violet = danger.
- **Mood:** night, rain, fog, wet reflective streets, moonlight from above, violet Rift glow in the sky. The Undervaults are pitch dark and lit by Ren's glow; the Crown is blinding gold under the cracked violet sky.
- **Architecture:** original gothic: pointed arches, cornices and window sills (natural grab ledges), buttresses and pinnacles (climbable), beams and iron bridges across streets (balance routes), rose windows, stepped gables. Hollow crystals erupt through the stone.
- **Concept blockout:** `Art/Environment/GothicBlockout/Concept_GothicStreet_Night.png`.
- **Production plan:** Epic's mannequin as a placeholder (M1–M6). Final characters made from a purchased/Fab base mesh or MetaHuman, customised in Blender (M7). Environment built from modular Fab kits matching the palette, plus our own hero props.

## 12. Progression

- Moves and Surge Arts are bought with **Embers** (dropped by Hollow, found in exploration) at Isska's hub.
- New traversal abilities (hook-swing, wall-run upgrades) open earlier areas' hidden routes, which reward exploration.
- Health and Surge capacity upgrades are hidden in hard-to-reach places.

## 13. Level design metrics (parkour)

**Initial targets**, used to build the gothic blockout kit. They are confirmed or tuned by playtesting in the M1/M2 gyms. 1 m = 100 Unreal units.

| Metric | Value | Source / note |
|---|---|---|
| Character capsule | Ø 84 cm × 192 cm | UE 5.9 template default (radius 42, half-height 96) |
| Max step (walk up) | 45 cm | CharacterMovementComponent default |
| Standing jump apex | ~128 cm | Template JumpZVelocity 500, gravity 980 cm/s²; to be tuned |
| Vault (low obstacle) | 50–110 cm high | Kit: `LowWall_Vault_100` (100 cm) |
| Mantle (climb onto) | 110–230 cm | Kit: `Block_Mantle_200` |
| Ledge hang (jump to grab) | 230–300 cm above feet | Window sills at 100 cm, cornice ledges every 400 cm |
| Grabbable ledge depth | ≥ 20 cm (kit uses 35 cm cornices, 18 cm sills) | |
| Storey height / grid | 400 cm | Kit module |
| Wall-run wall | ≥ 300 cm tall, 400–1200 cm long | Facade modules |
| Wall-jump corridor | 300–450 cm wide | |
| Balance beam | 20–30 cm wide (kit: 25 cm) | Kit: `Beam_400`, spans streets |
| Street width | 800 cm | Concept street |

## 13.1 Parkour feel goals

- Every gothic element has a traversal purpose: sills and cornices = ledges, buttresses = climb routes, beams = balance/swing, rooftops = run routes, broken walls = vault/mantle.
- Routes read from a distance: warm-edged ledges and lit windows guide the eye upward.
- Chains of at least 5 traversal moves without touching the street, ending in a combat arena or a vista.

## 14. Out of scope (for now)

Multiplayer, open world, procedural levels, mobile/console ports, branching dialogue.
