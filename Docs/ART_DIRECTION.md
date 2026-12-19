# Art Direction & World Design

> Status: **v1.0, approved by the user** (2026-12-12). Written from the user's master directive (visual world, character, parkour).
> Related: `GAME_DESIGN_DOCUMENT.md` (story, systems), `CHARACTER_DESIGN.md` (hero), `TECHNICAL_ARCHITECTURE.md` §4 (systems), `DEVELOPMENT_ROADMAP.md` (when).

**Reference rule.** *Devil May Cry 5* is the quality bar for environments, lighting and presentation. *Prince of Persia* is the reference for movement and exploration. Both are **references for quality and feel only**. We never copy their characters, maps, costumes, logos, assets, level layouts, music or story.

What we deliberately avoid:
- time-rewind or "sand of time" mechanics;
- a magic dagger;
- a "prince" protagonist;
- Babylon or any of those games' place names;
- red longcoats with white hair;
- demonic arms;
- twin-brother rivals.

---

## 1. Visual direction

### 1.1 One-line pitch
**A dark fantasy kingdom of Persian-inspired stone, gold and turquoise, cracked open by a violet wound in the sky, shown with the realism and cinematic lighting of a modern character-action game.**

**Scale reference (user, 2026-12-19):** the grandeur of the Final Fantasy series: colossal architecture, soaring towers, glowing crystal light, wide vistas. A reference for scale and wonder only; every design stays our own. The visual target is **realistic and high-end**, so final environments are built from real assets (Megascans, Fab kits), not generated blockout shapes.

### 1.2 Pillars
1. **Grounded realism, heightened mood.** Real-world materials, scale and lighting (scanned stone, worn brass, glazed tile) pushed by dramatic contrast, fog and colour grading. The look is not cartoon or stylised.
2. **Architecture is the playground.** Every arch, cornice, beam and tower is a route. Beauty and gameplay come from the same shapes (§5).
3. **Two lights tell the story.** Warm **ember/amber** light is life: Ren, lanterns, fire, safe routes. Cold **violet** light is the Hollow invasion and danger. Every scene balances the two.
4. **Each place has its own identity.** No two locations share the same palette, light direction and architectural language (§3).
5. **Readable at speed.** The player moving at 9 m/s must read the next ledge, the next enemy and the way forward. Composition, light and value contrast guide the eye.

### 1.3 Cultural respect
The architecture is **inspired by** historical Persian building traditions:
- iwans (vaulted portals) and domes;
- muqarnas (honeycomb vaulting);
- geometric tilework, lattice screens and windcatcher towers;
- garden courtyards with water channels, and underground water channels (qanats).

The kingdom, its history, people, beliefs and script are **fictional**. Rules:
- No real religious inscriptions or symbols. Writing on walls uses an **invented glyph script**.
- No real holy sites, real cities or real historical figures.
- No caricatures. The kingdom's people are dignified, varied and human.

### 1.4 Lighting and rendering style
| Element | Direction |
|---|---|
| Key light | Strong single key per scene (moon, sun, fire or Rift glow) with deep, soft shadows. Night and dusk are the default; daylight is rare and therefore special (desert fortress, royal gardens). |
| Global illumination | **Lumen** (software ray tracing): bounce light off sandstone and gold is a big part of the look. |
| Atmosphere | Volumetric **exponential height fog** in every space. Light shafts through lattice screens and broken domes. Dust motes, embers, rain or blowing sand per location. |
| Materials | Physically based. Stone and plaster are rough and worn; tile and gold are glossy; wet surfaces in rain scenes get reflections (Lumen reflections). |
| Post-process | Filmic tonemapper with mild contrast, bloom on emissive and gold, subtle vignette and film grain, per-location **colour-grading LUT**, and a little chromatic aberration only in Rift-touched areas. |
| Camera | Third person, 85–100° FOV, cinematic framing (§9 of the architecture doc). Depth of field only in cutscenes and photo mode. |

### 1.5 Colour language (global)
| Role | Colour | Hex (guide) |
|---|---|---|
| Ren / life / safe route | Ember orange | `#FF7A1A` |
| Warm architecture | Sandstone | `#C9A27A` |
| Royal accents | Old gold | `#B8892E` |
| Kingdom tilework | Turquoise / cobalt | `#1F8A8A` / `#1B3F8F` |
| Hollow / danger | Violet obsidian / Rift glow | `#2A0F3D` / `#B46CFF` |
| Night base | Blue-grey stone | `#2E3440` |

**Readability rule:**
- Orange marks Ren and anything the player can use: grabbable ledges get a faint warm edge, hook-points glow amber.
- Violet always means Hollow or danger.
- Turquoise and gold are decoration and are never used for gameplay signals.

---

## 2. World concept — the Kingdom of Aurelith

Aurelith is an ancient highland kingdom built into the walls of a vast canyon at the edge of a salt desert. For a thousand years its kings stacked palaces, temples, bazaars and gardens up the canyon walls, from the water-temples in the deep to the **Gilded Crown**, the royal palace-citadel on the rim. Water was its wealth: qanat channels carried it from the mountains through the rock, feeding gardens that made the desert bloom.

Fifteen years ago the sky **cracked**. Through the **Rift**, a violet-black scar across the heavens, came the **Hollow**: creatures of obsidian glass bound by living shadow. Violet crystal now grows through the stone like frost. Half the kingdom is abandoned, and the rest is under siege. The story of why the sky cracked (the Wheel, the forty children, Ren) is unchanged; see GDD §5.

**Why this world works for the game:**
- The canyon makes everything **vertical**, so traversal is the natural way through the world.
- The journey from the deep temples up to the royal palace *is* the story's arc and the level progression.
- Persian-inspired architecture is full of natural parkour shapes: arcades, cornices, lattice screens, windcatcher towers, flat roofs, garden pergolas and qanat tunnels.

---

## 3. Locations

Ten locations, in story order from the bottom of the canyon to the top. Each has its own architecture, light and palette.

| # | Location | Architecture language | Light & palette | Traversal purpose | Combat / story purpose |
|---|---|---|---|---|---|
| 1 | **The Undervaults** (forgotten underground temples) | Rock-cut halls, rows of squat columns, muqarnas vaults half-collapsed, carved reliefs of the forgotten kings | Pitch dark; **Ren's ember glow** is the main light, plus violet crystal veins. Black, ember, violet. | Tutorial: vault, climb onto, ledge hang, shimmy, climb up | Shardlings; learn combos and dodge. Opening memory echo. |
| 2 | **The Cistern Ward** (underground chambers) | Vast flooded cisterns, forests of columns, qanat tunnels, sluice gates, stone water wheels | Cold cyan light from shafts above, reflections on black water. Teal, wet grey, bronze. | Beams over water, pipe and chain climbs, water-level puzzles | Shield-bearers in narrow walkways; first lever and water puzzle |
| 3 | **Old Varesh** (abandoned city) | Dense mud-brick and stone lanes, bazaar domes, caravanserai courtyards, rooftop terraces, cloth awnings | Dusk orange sky, Rift violet in the clouds, lanterns. Ochre, dusty rose, violet. | Rooftop runs, awning bounces, gap jumps, multiple routes through the streets and over the roofs | Open-street ambushes; first hidden areas |
| 4 | **The Windcatcher Spires** (massive towers) | Rows of tall windcatcher towers (slotted vents), spiral stairs, bridges between towers | Wind-blown night, moonlight through dust. Cold blue, sandstone, white dust. | **Wall-run between towers**, wall-jump shafts, climbing vents, long falls with grab saves | Ranged enemies on other towers: keep moving |
| 5 | **The Great Span** (ancient bridges) | A colossal broken aqueduct-bridge over the abyss, hanging rope bridges, collapsed arches | Huge sky, storm light, lightning silhouettes. Grey, white, distant violet. | Long momentum runs, balance beams, hanging-bridge swings, collapsing sections | Heavies on narrow ground: parry and spacing |
| 6 | **The Ironveil Bastion** (massive stone fortress) | Thick battered walls, round towers, crenellations, siege scaffolding, broken gatehouses, siege damage | Fires burning inside, smoke, warm against cold night. Soot black, fire orange, iron. | Scaffold climbs, rampart wall-runs, breached-wall shortcuts | Big combat arenas in courtyards; first major boss |
| 7 | **The Salt Fortress** (desert fortress) | Sun-baked mud-brick citadel on the canyon rim, salt-crusted walls, ruined caravanserai, wind-carved rock | **The one daylight level**: harsh sun, blowing sand, heat haze. White salt, pale gold, hard shadows. | Sand slides, crumbling walls, climbing sun-bleached towers | Hollow in daylight (they shimmer and are weaker). Story turning point. |
| 8 | **The Walled Gardens** (royal gardens) | Formal quartered gardens with water channels, pools, pavilions, cypress rows, trellises, terraces | Moonlit silver-green with warm pavilion lamps; Rift crystals poisoning the plants. Green, silver, turquoise tile. | Trellis climbs, pergola beams, pool jumps, garden-maze routes, hidden areas | Agile stalkers in foliage; Isska's brother storyline |
| 9 | **The Wheelworks** (ancient mechanical structures) | A buried machine-city of bronze gears, chains, counterweights, rotating rings and pistons around **the Wheel** | Hot amber furnace light and violet Rift leaks. Bronze, brass, deep red. | **Moving platforms**, rotating rings, timing puzzles, chain swings | Act 3 reveal (the Wheel). Trap gauntlets. |
| 10 | **The Gilded Crown** (royal palace) | The royal palace-citadel: great iwan portals, golden domes, mirror-mosaic halls, throne court, collapsing toward the Rift | Blinding gold interiors under a cracked violet sky. Gold, white marble, violet. | Everything combined; the palace collapses during the climb | Final boss: Castellan Orren Vey |

Location design rules:
- Each location gets its own **post-process LUT, fog colour, sky and key-light direction**.
- Each introduces **one new traversal idea** and **one new enemy or combat idea**.
- Each has at least **three hidden areas** (exploration rewards, GDD §12) and **one environmental puzzle**.

---

## 4. Modular environment asset list

**Grid and metrics.** Everything snaps to a **400 cm grid** (100 cm sub-grid) and follows the parkour metrics in GDD §13:
- grabbable ledges are 18–35 cm deep;
- vault walls are 50–110 cm high;
- climb-onto blocks are 110–230 cm high;
- the storey height is 400 cm.

These shapes are gameplay-critical, so we build them first as **our own blockouts in Blender** (exact sizes). The final art then replaces the blockout one-for-one.

**Sources, in this order:**
1. Quixel **Megascans**: free with an Epic account, through the Fab plugin in the editor. Surfaces, rocks, debris, foliage.
2. **Fab** modular packs for architecture. Chosen with the user; price and license are checked first.
3. Our own **Blender** models for hero pieces and anything that must hit exact metrics.

### 4.1 Kits
| Kit | Pieces (each with variants: clean / worn / broken / crystal-infested) | Gameplay role | Locations |
|---|---|---|---|
| **A. Royal & city core** | Wall 400 (plain, arched window, door, lattice screen); iwan portal 800; arcade bay (column + arch 400); muqarnas cornice (ledge 35 cm); parapet and crenellation (grab); balcony with lattice; flat roof 400; dome small/large with drum; stairs 200×400 and grand 800; decorated column; floor tile sets; statues (original kings and beasts) | Ledges, roof routes, wall-runs along arcades, climb routes on lattices | 3, 8, 10 |
| **B. Fortress** | Battered wall 600 tall; round tower; rampart walkway; gatehouse; crenellations; siege scaffolding (climbable); breach damage pieces; wooden hoardings | Climbs, rampart runs, shortcuts | 6, 7 |
| **C. Underground** | Rock-cut hall; squat column; cistern column + capital; qanat tunnel (straight, bend, shaft); sluice gate; broken vault; carved relief panels | Beams, pipes, water levels, tight climbs | 1, 2 |
| **D. Desert** | Mud-brick walls (low, high, ruined); adobe towers; caravanserai arcade; salt-crusted rock; sand drift meshes; landscape materials | Sand slides, crumbling walls | 3, 7 |
| **E. Gardens** | Water channel 400; pool; pavilion; trellis/pergola (climbable); terrace wall; fountain; cypress, plane tree, rose and vine foliage | Trellis climbs, pergola beams | 8 |
| **F. Mechanical** | Gear sets (bronze); chain spans; counterweights; pistons; rotating ring platform; lift cage; **the Wheel** (hero asset) | Moving platforms, timing puzzles | 9 |
| **G. Windcatcher towers** | Windcatcher shaft modules (slotted vents), spiral stair core, tower bridge, tower cap | Wall-run walls, vent climbs | 4 |
| **H. Bridges** | Aqueduct arch spans (broken), rope bridge, plank sections, hanging cages | Balance, swing, collapse | 5 |
| **T. Traversal props** (used everywhere) | Balance beam 25 cm; swing pole; **hook-point**; cloth awning (bounce); climbable vine and banner; breakable floor; ladder-free climb niches; pressure plate; lever; timed trap blades | Core parkour vocabulary | All |
| **R. Rift / Hollow** | Violet obsidian crystal clusters (S/M/L, wall, floor, ceiling); corrupted-stone decals; Rift sky | Danger readability; some crystals are destructible or block routes | All |

### 4.2 Materials (master materials + instances)
- **Stone:** sandstone, limestone, basalt (underground). Worn, wet and dusty variants are blended per instance.
- **Mud-brick and plaster:** cracked plaster over brick reveals.
- **Glazed tile:** turquoise and cobalt geometric patterns. The patterns are our own, generated as textures.
- **Metals:** gold leaf, brass and bronze (aged), black iron.
- **Wood and fabric:** cedar, rope, cloth awnings and banners (wind via world-position offset).
- **Organic:** water (calm, flowing), sand, salt crust, foliage.
- **Rift crystal:** violet obsidian with emissive cracks and refraction.

### 4.3 Decals and set dressing
Cracks, soot, water stains, tile breaks, blood-free battle damage, sand drifts, crystal creep, debris piles, broken pottery, carpets, lanterns, braziers.

### 4.4 Effects (Niagara)
Embers, dust motes, blowing sand, rain and splashes, waterfalls and drips, torch and brazier fire, crystal sparkle, Rift storms, collapsing-masonry dust.

---

## 5. Level design rules

1. **No beautiful dead ends.** Every major architectural element has a traversal or storytelling job. Arches = ledges, towers = climbs, roofs = routes, beams = balance, gardens = trellis climbs.
2. **Multiple routes.** Each section offers a ground route and a higher, harder route. The high route is faster and earns more Surge (GDD §7.1).
3. **Vertical first.** Every area goes up or down at least two storeys.
4. **Readable guidance.** The eye is led by light: warm lamps, lit windows and the faint warm edge on grabbable ledges. Never rely on yellow paint.
5. **Rhythm.** Explore → traverse → puzzle → fight → vista → reward. Combat arenas are flat and open; traversal spaces are tight and vertical.
6. **Hidden areas** sit behind optional hard traversal (wall-run off-route, crumbling walls, crawlspaces) and reward health/Surge upgrades or Embers.
7. **Traps** (blades, collapsing floors, crushing gears) always have a visible tell and a safe rhythm.
8. **Gray-box first.** Every level is built and played in blockout before any art is placed. Art never changes the collision metrics.

---

## 6. Rendering features and performance

The development laptop has an **RTX 4050 Laptop GPU (6 GB video memory)**, 16 GB RAM and runs **UE 5.9**. Features are turned on deliberately and measured, never blindly.

| Feature | Plan | Why / cost control |
|---|---|---|
| **Nanite** | On for all static architecture and rocks | Lets us use dense scanned meshes; cheap on this GPU for opaque meshes. Foliage tested separately. |
| **Lumen** GI and reflections | On, **software ray tracing**, High quality | The "realistic light bounce" look. Hardware ray tracing is tested later as an Epic-only option. |
| **Virtual Shadow Maps** | On for the key light | Sharp, stable shadows on Nanite geometry. Local lights cast shadows only where they matter (decision from the lag fix). |
| **Temporal Super Resolution** | On; render at ~67% and upscale to 1080p | Main performance lever on a 6 GB GPU. |
| Volumetric fog | On, with a moderate grid | The atmosphere depends on it; the grid size is the cost dial. |
| Texture streaming pool | 2–3 GB | Fits 6 GB with headroom. |
| Hero character | MetaHuman at lower LOD settings in gameplay; full quality in cutscenes | MetaHumans are expensive; one hero is fine. |

**Performance target:** 60 FPS at 1080p on **High** scalability on the development laptop. A **Low/Medium/High/Epic** scalability menu must work, so "too slow" is always fixable with a setting. Every art pass is measured with `stat unit` / `stat gpu` before and after.
