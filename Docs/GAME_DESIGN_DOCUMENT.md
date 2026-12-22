# Game Design Document

> Status: **Draft v0.4** (world moved to a Persian-inspired kingdom; approved by the user 2026-12-12). Last updated: 2026-12-12.
> Internal codename: **Vaultborn** (D-001). Public title: TBD (checked against existing games and trademarks before announcing).
> Creative direction decided by the dev team (Claude) at the user's request on 2026-12-11. Everything here is **original**; genre references describe *feel*, not content we copy.
>
> **⚠ Partly out of date since 2026-12-22.** The user's own briefs now lead: the hero is **Kael, the Exiled Heir** (cold and composed, silver-white hair, long black coat; `CHARACTER_DESIGN.md` v2.0), his sword is **Eclipse Fang** with a sealed and an awakened form, and the kingdom is called **Vareth** (`STAGE_02_DESIGN.md`). Where this document says Ren Ashvale, Oathsplitter, Aurelith, a "cocky" hero or "no white hair", the newer documents win. The story, world and weapon chapters here will be rewritten once all the stage documents have arrived (Stage 1 and the later stages are still missing). The guardrails that still hold: nothing copied from existing games; the coat is never red; no demonic arm; no sand, time-rewind or dagger themes; no "prince" hero.

---

## 1. High concept

**A cocky half-human relic-bearer climbs a vertical, sky-cracked city from its deepest vault to its golden crown, turning momentum into firepower.**

A third-person action-adventure in which **acrobatic traversal** and **stylish sword combat** share one resource: **Surge**. Running the walls charges you up; fighting with style charges you up; spending Surge unleashes your most spectacular moves. Movement *is* combat preparation, and combat flows straight back into movement.

**Genre references (feel only):** acrobatic action-adventure for traversal, environmental puzzles and cinematic tone; character-action games for combo depth, aerial combat, dodge/parry timing, style ranking and a confident, wise-cracking hero.

**We do not use:** names, characters, story, weapons, music, art, level layouts or recognisable visual identity from existing games. Specifically avoided: red longcoats and white hair, demonic arms, twin-brother rivals, time-rewind/sand/dagger themes, a "prince" hero, those games' place names.

*Change 2026-12-12 (user directive):* the world is now a **Persian-inspired dark fantasy kingdom**. Persian architecture is a real culture's heritage, not any game's property; we use it respectfully and fictionally (`ART_DIRECTION.md` §1.3) and keep every element above out.

---

## 2. Design pillars

1. **Flow.** Movement chains naturally: run → wall-run → hook-swing → grab → vault. The player should rarely be forced to stop.
2. **Momentum is power.** Traversal and stylish combat both feed Surge. The best players never stop moving.
3. **Style with substance.** Combat rewards variety, timing and creativity, not button-mashing. Every enemy attack is readable and every defensive move is fair.
4. **The city is the puzzle.** Levels are vertical; routes, timing and spatial reasoning are the main puzzle types.
5. **Responsive, then cinematic.** Animation quality matters, but input is king. The player can always predict when control returns.

---

## 3. World — the Kingdom of Aurelith

**Full world and art direction: `ART_DIRECTION.md`.** Summary:

Aurelith is an ancient **Persian-inspired highland kingdom** built into the walls of a vast canyon at the edge of a salt desert: water-temples in the deep, bazaars and gardens on the terraces, the **Gilded Crown** palace-citadel on the rim. Fifteen years ago the sky **cracked**. The official story says the Castellan tried to force open the heavens; that story is a lie (see §5). Through the **Rift**, a violet-black scar across the heavens, poured the **Hollow**: creatures of obsidian glass bound together by living shadow. Violet crystal grows through the stone; half the kingdom is abandoned and the rest is under siege.

*Direction history:* v0.2–0.3 used a European gothic cathedral-city (2026-12-11). The user's master directive (2026-12-12) moved the architecture to Persian-inspired; the dark, rainy, cinematic mood of modern character-action games stays.

**Why this world works for the game:** the canyon makes everything vertical, so parkour is the natural way through it, and the journey from the deep temples to the royal palace *is* the story's arc and the level order.

### Locations (level order, bottom to top)

| # | Location | Traversal theme | Combat theme |
|---|---|---|---|
| 1 | **The Undervaults** (forgotten temples) | Tutorial: vault, climb onto, ledges | Shardlings; learn combos & dodge |
| 2 | **The Cistern Ward** (underground chambers) | Beams over water, pipes, chains | Shield-bearers; guard breaks |
| 3 | **Old Varesh** (abandoned city) | Rooftop runs, awnings, gap jumps | Street ambushes |
| 4 | **The Windcatcher Spires** (towers) | Wall-runs between towers, wall-jump shafts | Ranged enemies; keep moving |
| 5 | **The Great Span** (ancient bridges) | Long momentum runs, balance, swings | Heavies on narrow ground; parry |
| 6 | **The Ironveil Bastion** (stone fortress) | Scaffold climbs, rampart runs | Courtyard arenas; first major boss |
| 7 | **The Salt Fortress** (desert fortress) | Sand slides, crumbling walls (the one daylight level) | Hollow in daylight |
| 8 | **The Walled Gardens** (royal gardens) | Trellis climbs, pergola beams | Agile stalkers |
| 9 | **The Wheelworks** (ancient machines) | Moving platforms, timing puzzles | Trap gauntlets; Act 3 reveal |
| 10 | **The Gilded Crown** (royal palace) | Everything combined, collapsing palace | Final boss |

---

## 4. Characters

### Protagonist — **Ren Ashvale**

- **Who:** 24 years old. The most powerful being in Aurelith, and he knows it. His heart is an ancient relic engine, the **Ember Core**, which turns every bit of motion around him into raw power. Unlike every other Core ever built, **his has no ceiling.**
- **What he believes:** he was a foundling discovered in a sealed vault after the Cataclysm and raised by the Castellan. Hence the nickname "the Vaultborn".
- **What actually happened:** see §5. He was one of forty children used to hold the sky shut, and the only one who survived.
- **Overpowered by design:** Ren is not weak and does not "become strong". From the first minute he can level a street of Hollow. He is held back by six **Seals**, limiters riveted into his chest. Isska made them, and Ren asked for them. Without the Seals, his power would collapse the terraces of the city and kill the people living on them. **Progression = breaking Seals, not gaining power** (§12).
- **Personality:** loud, cocky, theatrical in a fight, never short of a joke. Underneath:
  - **He cannot stand still.** He taps, hums, paces and sleeps on rooftops. Stillness makes his chest go cold and floods him with panic. He does not know why.
  - When he is overwhelmed, he counts to **forty** under his breath. He does not know why that either.
  - The jokes are armour. He grows from "nothing can touch me" to "I can finally stop running".
- **Look (full spec: `CHARACTER_DESIGN.md`):** a short charcoal split coat with an **ember-orange lining** that glows brighter as Surge fills; a laced leather cuirass over a glowing chest seam crossed by **six dark iron Seals** (they break one by one as the game goes on); dark messy hair with one ash-grey streak; vambrace, wrapped forearm, fingerless climbing gloves, embroidered sash, utility belt, soft-soled climbing boots. Practical for parkour: nothing below the knee, nothing blocking the arms.
- **Silhouette goal:** instantly readable from behind (the camera's view). The split coat tails, the sword on the back and the orange lining are his signature.

### Companion voice — **Wick**

A sarcastic ember-spirit voice inside the Core that only Ren can hear. Wick is ancient-sounding, tired and secretly protective. Wick delivers tutorials, hints and banter without stopping gameplay, and appears as a small floating flame during story moments. Ren assumes Wick is the Core's original spirit, centuries old.

**The truth (Act 3 reveal):** Wick is not one voice but **thirty-nine**: the last sparks of the other children who died on the Wheel, carried in Ren's Core ever since. Clues are planted all game:
- Wick is bad at "ancient history" but knows children's rhymes;
- Wick says "we" when tired;
- Wick panics when Ren stands still too long.
After the reveal, Wick's voice splits into many young voices in key moments.

### Antagonist — **Castellan Orren Vey**

Ren's adoptive father and the city's former ruler. Calm, gentle, devoted to Aurelith, and the man who built **the Wheel**. Fifteen years ago, Orren chose forty orphans over a city of a hundred thousand people. When the Wheel broke, he took the blame for the Cataclysm to protect a nine-year-old boy, then raised that boy with real love and real guilt.

Now the Rift is widening, and Orren has a plan: **build a new Wheel with new children.** He is not a madman. He is a father who believes the arithmetic, which is what makes him the final boss.

### Supporting

- **Isska Marrow:** a sharp-tongued scavenger and engineer who maps safe routes through the ruins. She runs the hub and the upgrade shop, and **built Ren's Seals**. Her younger brother **Pell** was taken to the Kindling program and never came home. She has spent fifteen years looking for what happened to him, without knowing Ren carries part of the answer. Rival, then friend, then the closest thing Ren has to a sister.
- **The Hollow Choir:** the hive voice of the Hollow, heard as whispers near the Rift. The Hollow are drawn to Ren's Core like moths: it is the brightest thing in the city.

## 5. Story: "Forty Sparks"

### 5.1 The hidden past (what really happened)

Fifteen years ago, the Rift first opened as a hairline crack in the sky. Castellan Orren found that it could be held shut by **motion**. Living Ember Cores, kept constantly moving, push back against it.

- **The Kindling program:** in secret, Orren took **forty orphans** from the Undervault orphanages and fitted each child with a small Ember Core.
- **The Wheel:** a vast iron wheel in the deepest vault. The children had to **run inside it**, in shifts, every night.
- **The rule:** a Core that stops moving goes cold, and a cold Core stops its child's heart. So the children were never allowed to stop.
- **Ren's childhood:** Ren ran from age five to age nine. He was fast, so the others were rotated off while he kept going. He sang the counting rhyme ("one spark, two spark… forty sparks, home") so the younger ones could keep pace.
- **The night of the Cataclysm:** a little girl collapsed and her Core went cold. Nine-year-old Ren jammed the Wheel with his own body to stop it, so she could rest.
  - **The Wheel broke. The sky cracked open.** The Hollow poured in.
  - In the collapse, thirty-nine Cores went dark. Their last sparks flowed into the only Core still burning, Ren's. **That is why his Core has no ceiling.** He is carrying forty hearts.
- **The cover-up:** Orren found the boy in the sealed Wheel chamber and buried the program. He publicly took the blame ("the Castellan tried to open the sky"). Then he raised Ren as his son. Trauma and the Core sealed away Ren's memories of age five to nine.

**What the player knows vs. what Ren knows:**
- the player learns this piece by piece through **Ember Echoes**, playable memories (§5.3);
- Ren, at first, remembers nothing.

### 5.2 Three acts

1. **Act 1: Unstoppable (Districts 1–2).**
   - **Prologue:** the Undervault seal breaks, and the game opens with a power fantasy. Ren, with all six Seals on, casually wipes out a Hollow horde.
   - **The problem:** the Rift is widening, and the Castellan has vanished upward with the old Kindling files.
   - Isska explains the Seals.
   - **First Ember Echo:** a child running in the dark, counting. Ren dismisses it as a nightmare.
2. **Act 2: The Wheel Remembers (Districts 3–5).**
   - Climbing the city, Ren breaks Seals and grows more frighteningly strong. The Echoes grow clearer: the Wheel, the rhyme, a little girl's face.
   - **The midpoint gut-punch:** Ren and Isska find the Kindling ledger. Forty names. Pell's is one of them, and so is Ren's.
   - Ren realises he caused the Cataclysm, and that Orren has been protecting him.
   - Isska leaves him. Ren stops making jokes.
3. **Act 3: Forty Sparks (District 6).**
   - **Orren's plan is revealed:** in the Gilded Crown, Orren is building **a new Wheel**, and has gathered new orphans "to save everyone".
   - Isska returns: she would rather fight beside Ren than lose another child to a wheel.
   - **Wick's truth is revealed:** the thirty-nine children speak with their own voices for the first time. Pell is among them.
   - **Final battle:** Ren against Orren, who is wearing a prototype Core, at the top of the Crown. **All Seals broken: Ren at full, terrifying power.**
   - **The ending choice:**
     - **"Home" (true ending):** Ren lets the thirty-nine sparks go. They become a ring of fire that stitches the sky shut: the children running one last time, freely, and then resting. Ren loses most of his power, and for the first time in his life he **stands still** and is not afraid. Orren lives to face the city.
     - **"Keep running" (bitter ending):** Ren keeps the power and holds the Rift alone, forever moving, a god who can never rest.

### 5.3 Ember Echoes (childhood memory levels)

- Short playable memories where you control **nine-year-old Ren**. He is weak, cannot fight and cannot stop moving: if he stands still, the screen frosts over and you restart.
- They are the opposite of the overpowered adult gameplay, and that contrast is the point.
- **Content:** they show fear, exhaustion, kindness between the children, and loss **by implication** (a cold, empty running lane; a dropped scarf). They never show violence against children.

### 5.4 Themes

- Power that comes from pain is still pain.
- Running away from the past and running to survive look the same from outside.
- Love can be real and still have done terrible harm (Orren).
- The game's core mechanic, **momentum is power**, *is* Ren's trauma. When the game finally lets him stop, the player feels it.

### 5.5 Content rules (user decision, 2026-12-11)

- **No sex scenes, no nudity, no sexual content, and no sexualised camera work or costumes**, for any character. Relationships are family, friendship and rivalry. There is no romance subplot.
- **Child characters:** their suffering is shown through implication, emotion and environment, never graphic. No child is ever shown being hurt on screen.
- **Violence:** stylised. Hollow shatter into glass and embers. No gore.
- **Target rating:** about Teen / PEGI 12–16, depending on the final presentation of the Echo scenes.

Tone: **stylish and fun on the surface, with real heart underneath.** Ren jokes because he is hurting. The game does both.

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
| **Oathsplitter** (sword) | Main melee weapon | **Two deeply curved sabres** (Persian-sabre-inspired curve, our own profile; user choice 2026-12-12, replacing the earlier anime-katana style) that **lock together side by side**. *Sword mode:* one wide curved two-handed blade; slower, heavy hits, launchers. *Twin mode:* dual sabres; fast, air combos. Switch mid-combo. Look: dark blade, pale cutting edge, glowing ember groove, brass guard with our own geometric piercing, cord-wrapped grip, ember tassel. Blockout: `Art/Weapons/Oathsplitter/`. |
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
| Dodge (while hanging: let go) | B (right) | Left Ctrl |
| Lock-on | Right bumper | Middle mouse / Tab |
| Hookblade | Left trigger | E |
| Surge Art / Overdrive | Right trigger | Q |
| Weapon mode switch | Left bumper | F |
| Sprint | Left stick click (toggle) | Left Shift (hold) |
| Walk slowly | | Left Alt (hold) |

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

**Full direction: `ART_DIRECTION.md`** (visual pillars, lighting, colour language, ten locations, modular kits, rendering budget). Key rules:
- Realistic, cinematic, dark fantasy; Persian-inspired stone, gold and turquoise under a violet Rift sky.
- **Orange = Ren and usable things** (grabbable ledges get a faint warm edge); **violet = danger**.
- Every location has its own palette, light and architectural language.
- **Production plan:** mannequin placeholder now; Ren built with MetaHuman Creator + a custom costume (`CHARACTER_DESIGN.md` §11); environments from our own Blender blockouts, then Megascans and Fab kits.
- *Earlier concept (gothic, superseded):* `Art/Environment/GothicBlockout/Concept_GothicStreet_Night.png`.

## 12. Progression

- **The Seals (main progression):** Ren starts overpowered but limited by six Seals. Each district climax breaks one Seal and unleashes a new tier of power: new Surge Arts, a bigger Overdrive, and new traversal abilities such as the air-dash and hook-zip. With all Seals broken, Act 3 plays as a full power fantasy against the strongest Hollow. Enemies scale in number and cunning, not in sponginess. The challenge comes from style, timing and crowds, not from Ren being weak.
- Moves and Surge Arts are bought with **Embers** (dropped by Hollow, found in exploration) at Isska's hub.
- New traversal abilities (hook-swing, wall-run upgrades) open earlier areas' hidden routes, which reward exploration.
- Health and Surge capacity upgrades are hidden in hard-to-reach places.

## 13. Level design metrics (parkour)

**Initial targets**, used to build the blockout kits (gothic kit now; the Persian kit uses the same metrics). They are confirmed or tuned by playtesting in the M1/M2 gyms. 1 m = 100 Unreal units.

| Metric | Value | Source / note |
|---|---|---|
| Character capsule | Ø 84 cm × 192 cm | UE 5.9 template default (radius 42, half-height 96) |
| Max step (walk up) | 45 cm | CharacterMovementComponent default |
| Standing jump apex | ~131 cm | M1: JumpZVelocity 620, GravityScale 1.5 (snappier fall); to be tuned |
| Walk / run / sprint speed | 230 / 600 / 850 cm/s | Run raised after the first play-test ("too slow"). Sprint lowered from 950 to 850 (2026-12-19) so the sprint animation matches the ground speed without looking sped-up. Sprint eases in over about 0.4 s and back out in about 0.3 s |
| Vault / climb-onto / grab | ≤130 cm thin / ≤230 cm / ledge ≤245 cm above feet in the air | Run up a wall adds about 2 m of reach (grabs a 4 m cornice) |
| Wall run | 700 cm/s, about 1.1 s, rising arc | Jump along a wall at an angle; Space = wall jump |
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

- Every architectural element has a traversal purpose: sills, cornices and muqarnas = ledges, lattice screens and trellises = climb routes, beams = balance/swing, flat roofs = run routes, broken walls = vault/mantle, windcatcher towers = wall-runs.
- Routes read from a distance: warm-edged ledges and lit windows guide the eye upward.
- Chains of at least 5 traversal moves without touching the street, ending in a combat arena or a vista.

## 14. Out of scope (for now)

Multiplayer, open world, procedural levels, mobile/console ports, branching dialogue.
