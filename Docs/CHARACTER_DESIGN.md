# Character Design — Ren Ashvale (protagonist)

> Status: **v1.0, approved by the user** (2026-12-12). Sword: **option B** (curved sabres).
> This is a **written specification**. No concept art and no 3D model of Ren exist yet. The playable character is still Epic's grey mannequin (placeholder). §11 explains how the real character gets made and who does which step.
> Story and personality: `GAME_DESIGN_DOCUMENT.md` §4–5. World: `ART_DIRECTION.md`.

---

## 1. Identity

| | |
|---|---|
| Name | Ren Ashvale ("the Vaultborn") |
| Age / build | 24. Athletic, lean and agile, like a climber or free-runner with a swordsman's shoulders. **Not** a bodybuilder. About 182 cm. |
| Role | Professional swordsman and traversal expert. The most powerful being in Aurelith, held back by six iron Seals in his chest. |
| Personality in the design | Cocky and theatrical on the outside, with a hint of something haunted. Never fully still: the design should look ready to move. |
| Read in one second | Dark, layered fighter's clothing, a **short split coat with an ember-orange lining**, a **glowing chest seam crossed by six iron Seals**, and a long curved blade on the back. |

Originality guardrails. Ren must **not** have:
- a red longcoat with white hair;
- a demonic arm;
- a sand or time dagger;
- a turban-and-vest "desert prince" costume;
- the face, costume or silhouette of any existing game hero.

---

## 2. Front view
- **Head:** messy, medium-short hair falling over the forehead. Sharp, expressive brows. Light stubble.
  - **Update 2026-12-19 (user):** Ren has **white hair and light skin**. (Before: dark hair with one ash-grey streak.) The guardrail above still holds: white hair is fine, a red longcoat with it is not, so the coat stays charcoal with the ember lining.
- **Torso:**
  - A fitted dark **leather cuirass** (chest armour) over a charcoal linen undershirt. The cuirass is split down the centre and laced, so the **glowing seam** on his chest shows through.
  - **Six dark-iron Seals** riveted across the seam. Over the game they break one by one (story progression is visible on the model).
- **Coat:** a **short split coat** (hip at the front, knee at the back) in charcoal with an **ember-orange inner lining**. Sleeves end at the elbow.
- **Arms:**
  - Left forearm: a **leather vambrace** (arm guard) with a brass edge.
  - Right forearm: **wrapped cloth bindings** for grip.
  - Both hands: **fingerless gloves** with reinforced palms for climbing.
- **Waist:** a wide **embroidered sash** (dark red, with a gold geometric trim in our own pattern) under a **utility belt** with pouches (Ember shards, tools) and the hook-chain coil (Hookblade) on the left hip.
- **Legs:** dark, fitted but flexible trousers with reinforced knees, wrapped at the calf.
- **Boots:** soft-soled **climbing boots** to mid-calf, with wrapped ankles and a hard toe cap. These are distinctive: dark leather with an orange stitch line.

## 3. Back view
- The **coat tails split into two panels** that flare when he runs or jumps. This is his signature silhouette from the camera's view; the camera mostly sees his back.
- The **sword harness** crosses the back diagonally, with Oathsplitter worn **on the back, handle over the right shoulder**.
- A small **ember glow** shows through the coat's back vent when Surge is high.

## 4. Side view
- Slight **forward lean** in the idle pose: weight on the balls of the feet, always ready.
- The sword's length reads clearly past the hip and shoulder.
- The coat tails reach the back of the knee, short enough not to clip the legs during climbing animations.

## 5. Face close-up
- **Structure:** angular jaw, high cheekbones, slightly hooded eyes, a small scar through the right eyebrow.
- **Eyes:** dark amber-brown; in Overdrive they glow ember-orange.
- **Expression range** (needed for cutscenes): cocky grin, focused calm, sudden fear (the stillness panic), grief, laughter.
- **Ethnicity:** a person of this fictional kingdom. In MetaHuman Creator we choose features consistent with the Persian-inspired setting, respectfully and without caricature. This is to be decided with the user during creation.

## 6. Costume details (for modelling and texturing)
| Part | Detail |
|---|---|
| Coat | Waxed canvas outer, wool-felt inner, ember silk lining. Frayed hem; burn marks near the bottom. Small brass buckles at the chest. |
| Cuirass | Hardened leather plates sewn to a quilted base. Laced centre opening. Stamped with our geometric pattern. |
| Seals | Six hand-forged iron bands with rivets. They glow orange at the edges when Surge is full; they crack and fall away with progression. |
| Vambrace | Tooled leather with a thin brass edge. It takes sword-block scratches (texture detail). |
| Sash | Woven wool, dark red, with a gold-thread geometric border (original pattern). |
| Belt and pouches | Three pouches, a small knife, the Hookblade chain coil. |
| Boots | Soft soles (climbing), hard toe, wrapped ankles, orange stitching. |
| Wear and tear | Dust, ash, climbing scuffs on knees and palms. **No** blood on the base costume. |

**Practicality rule (for parkour):** no large shoulder pads, no long skirts, no loose capes below the knee, nothing that blocks the arms going above the head. Every piece must survive the hang, climb-up and wall-run animations without visible clipping.

## 7. Material specifications
| Material | Look | Notes |
|---|---|---|
| Skin | Realistic subsurface scattering | MetaHuman skin shader |
| Hair | Strand-based groom in cutscenes, cards in gameplay | MetaHuman hair |
| Leather (cuirass, vambrace, boots) | Dark brown-black, satin sheen, worn edges lighter | Roughness 0.5–0.7 |
| Canvas coat | Charcoal, matte, slightly frayed | Cloth simulation on the tails only (cost control) |
| Silk lining | Ember orange, slight sheen | **Emissive mask**, brightens with Surge |
| Iron Seals | Dark iron, hammered, rust in the crevices | Emissive orange edge |
| Brass trims | Aged brass, rubbed bright on edges | Metallic 1, roughness 0.35 |
| Wool sash | Dark red, fuzzy, gold thread | Fabric shading |

## 8. Colour palette
| Use | Colour | Hex (guide) |
|---|---|---|
| Base (coat, trousers) | Charcoal | `#26262B` |
| Leather | Black-brown | `#2B1E17` |
| Signature lining and glow | Ember orange | `#FF7A1A` |
| Sash | Deep red | `#6E1B1B` |
| Trims | Aged brass / old gold | `#9C7A3C` |
| Seals | Dark iron | `#3A3A3F` |
| Hair | White (user, 2026-12-19) | `#E8E6E1` |

About 70% dark neutrals, 20% leather and brass, and 10% ember orange. The orange is reserved for the most important read: the lining, the chest and the sword's groove.

## 9. Weapon — Oathsplitter
The mechanics are unchanged (GDD §7.2): **two blades that lock together side by side** into one big two-handed blade (heavy, slow, launchers), or separate into a fast twin set (air combos). The user chose an **anime-katana style** on 2026-12-11. The Persian-inspired world raises a style question for the user to decide:

| Option | Look | Fit |
|---|---|---|
| **A. Keep the anime katanas** (current blockout) | Straight-backed katanas, cord-wrapped grips, oval guards | Strong anime flair; in the story it's explained as foreign steel forged from the Wheel's own metal. |
| **B. Curved sabres — CHOSEN by the user (2026-12-12)** | Two **deeply curved sabres** (Persian-sabre-inspired curve, our own profile). Dark blade, pale edge, **ember groove**, brass guard with our geometric piercing, cord-wrapped grip, ember tassel | Fits the kingdom; the curve makes very readable, stylish swing arcs. Keeps the lock-together mechanic. |
| C. Hybrid | Katana grip and guard with a sabre-curved blade | A compromise. |

In all options: about 100 cm blade, 150 cm total; an ember-orange glowing groove that brightens with Surge; worn on the back.

**Update 2026-12-19 (user):** the weapon on Ren's back is Oathsplitter in **sword mode: one big, broad, straight two-handed blade** (about 122 cm blade, 166 cm total) with a glowing ember seam down the middle where the two halves lock. The curved sabres remain the twin mode. The coat becomes a **long coat to mid-calf** (charcoal, ember lining, open at the front), replacing the short split coat in sections 2 to 4. DMC5's hero is a reference for presence only: no red coat, no white hair, none of that game's weapon designs. A placeholder of both exists in game (`DA_Ren_Blockout`); the real versions need real assets (section 11).

## 10. Silhouette studies (to produce)
Silhouettes are checked as **solid black shapes** from the gameplay camera (behind and above, about 4 m away). Must pass:
1. **Running from behind:** split coat tails and the diagonal sword read instantly.
2. **Hanging from a ledge:** arms, coat tails and sword do not merge into one blob.
3. **Mid wall-run (side):** forward lean, coat flare and sword angle read clearly.
4. **Combat stance:** the weapon is the clearest shape.
5. **Next to a Hollow enemy:** Ren is clearly smaller and darker with an orange accent; the enemy is angular, glassy and violet.

How we make them: Claude builds a **proxy blockout** of Ren in Blender (simple shapes: body, coat panels, sword) and renders these five silhouettes, as was done for the sword blockout. They are proportion checks, not final art.

## 11. Production pipeline (who does what)
| Step | How | Who | Status |
|---|---|---|---|
| 1. Concept art | (a) Proxy blockout silhouettes and turnaround rendered in Blender, and (b) painted concept art from a human artist or an image tool the user chooses. Claude cannot paint concept art. | Claude (a), User (b) | To do |
| 2. Body and face | **MetaHuman Creator**, built into UE 5.9 (plugin found in this install). It makes a realistic, fully rigged human inside the editor. | User at the controls, Claude guides step by step. Some MetaHuman steps may need an Epic account sign-in. | To do |
| 3. Costume modelling | Blender (or Marvelous Designer for cloth). Retopology, UVs and textures (Substance Painter or Blender). MetaHuman outfit packs on Fab are an alternative. | A 3D artist, or the user with guidance. Claude can make **blockout** pieces and do the engine setup, not final sculpted clothing. | To do |
| 4. Rig and skinning | The MetaHuman body comes rigged. Costume pieces are skinned to the MetaHuman skeleton (Blender) or fitted with the MetaHuman outfit tools. | Artist / user | To do |
| 5. Animation | All gameplay animations are made for the UE5 mannequin skeleton (Game Animation Sample, Mixamo) and **retargeted** to Ren with IK Retargeter, the same method already used to bring in the sample's animations (`Tools/Unreal/gasp_export_anims.py`). | Claude | Pipeline proven 2026-12-12 |
| 6. Engine integration | Ren Blueprint (child of `AVBCharacter`): mesh, Animation Blueprint (child of `UVBAnimInstance`), Seals and lining emissive driven by Surge, coat-tail cloth physics, LODs. | Claude | To do |

**Status 2026-12-19:** the game shows the Game Animation Sample's "Kellan" MetaHuman as a realistic stand-in (D-020, `DA_Kellan_Look`). Step 2 is next: our own MetaHuman with white hair and light skin, made with MetaHuman Creator by script once the user has installed the Core Data (TODO.md). It replaces Kellan by changing one data asset.

## 12. Animation requirements
The full list, with sources and status, is in `ANIMATION_REGISTRY.md` → *Required animation set*. Character-specific notes:
- Idle has the **restless** quality: weight shifts, a finger tap. After 6 s of stillness he fidgets (a story clue).
- The coat tails and sword need cloth and physics settings that hold up at sprint and wall-run speeds.
- Facial animation for cutscenes: MetaHuman facial rig (Live Link Face or MetaHuman Animator later).
