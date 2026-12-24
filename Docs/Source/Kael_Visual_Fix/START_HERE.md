# The Eclipse Saga | Restore Kael and verify the graphics

Act as the character technical artist and rendering engineer for this existing project. Inspect and implement a focused visual correction. Keep the current gameplay, saves, abilities, weapons, input bindings and maps working. Work in a reversible copy or child asset and retain a way to restore the current look.

## Open all four images beside this brief before editing

1. 01_Current.webp is the problem screenshot. Never use it as the target.
2. 02_Kael.png is the primary reference for Kael's face, hair, costume, proportions and silhouette. Use the front, back, profile and face views. Ignore the old sword in this sheet. The later martial arts cover is for pose and power ideas only. It must not change Kael's identity.
3. 03_Fang.png governs the sealed and awakened sword when equipped. Keep unarmed play fully supported.
4. 04_Vareth.png is the Stage 01 mood and architecture reference. Use its blue-hour depth, wet broken stone, distant spires, crimson banners and warm practical lights. Ignore its sword and pose.

If you cannot see a reference, identify the unavailable file. Do not invent details. Treat the images as visual references. None is a rigged mesh or a material set.

## 1. Find what the player actually sees

Identify the engine, version and available editing tools from the project. Verify Unreal before using Unreal-specific steps. Follow startup through the active map, spawning and runtime customization. In UE, check map overrides, GameMode, possessed pawn, character Blueprint child defaults, construction logic, equipment or cosmetic overrides, visible skeletal mesh components, Animation Blueprint, material slots, LODs, camera and the active quality preset. Inspect the Play in Editor runtime instance when possible.

Report the exact class, asset and map paths found. Is this a test room, an asset preview or the playable map? Is a fallback pawn, incorrect material instance, distant LOD or missing texture being loaded? These are hypotheses. Check the evidence. If the intended model already exists, correct its runtime assignment before building anything. Preserve the test room if intentional.

Capture the current runtime view before edits. In a separate neutral comparison level, use a soft directional key, dim fill, edge light and matte gray floor. Fix exposure and framing. Capture the full body from the front, side and rear, a head close-up, and the normal gameplay camera. Keep feet and hair in frame. Target a native 1920 x 1080 capture or greater where supported. Record actual resolution, internal render scale, anti-aliasing or upscaler, motion blur, focus and active LOD. Compare at the same camera and settings after each change.

## 2. Correct the silhouette before shading

Compare the existing mesh against 02_Kael.png at the same apparent height. Check these features in order.

- Head and hair. Match the angular adult face, defined jaw, strong brows, subtle cheek scar and stern resting expression. Build layered swept-back silver locks with loose fringe over the brow and tapered strands at the nape. Preserve root shadows and strand breakup. Avoid featureless white or a short smooth cap.
- Torso. Give the open coat a raised structured collar, fitted shoulders, tapered waist, lapels and a separate dark vest. Keep the belt and gloves distinct. The coat should frame the inner clothing in a front view.
- Lower body. Long separated coat tails flare behind fitted trousers. Show dark navy lining mainly inside folds and during motion. Replace bright flat blue bands and slab-like rear panels. Keep leather boots and buckles visible.
- Back. Prioritize the tall silver embroidered crest between the shoulders, the silver border down the tails, layered folds and the belt. The player sees this angle most often.
- Motion. Test cloth clearance around legs and sword during sprint, knee strike, wall run, slide and landing. Check facial animation, grip sockets and foot contact after any mesh swap.

Use available approved meshes and source art first. If the geometry cannot achieve the reference, state precisely which parts need modeling, grooming, UVs, painting, skinning, retargeting or import. Continue independent improvements. Never present a recolor or a primitive substitute as a finished likeness. Do not replace the character controller to swap appearance.

## 3. Separate the surfaces

Inspect material and texture bindings before tuning. Check base color, normal orientation, packed channel assignments, color spaces, texture streaming and UV scale. Use separate materials or masks for grainy black leather, matte woven cloth, satin navy lining, raised silver thread, genuine metal hardware, hair and skin. Use metallic response only on actual metal. Preserve variation in leather roughness and restrained highlights. Use the engine's appropriate skin and hair shading where supported. Keep the skin and hair below clipping in neutral light.

Compare lit, unlit, roughness and world normal views where available. If the character looks correct in neutral light but glossy or washed out in gameplay, investigate level lighting, exposure and reflections before editing the mesh again. If softness changes with distance, compare render scale, texture mips, focus and LOD selection independently. Do not globally force maximum LOD or expensive rendering features.

## 4. Prove the result in one small playable area

Once the neutral character comparison is ready, stage one playable courtyard from 04_Vareth.png using existing approved assets. Include stone joints, chipped edges, one runnable wall, a grounded shadow, cool sky light, a restrained warm lamp and a background landmark. Keep a clear route and a readable dark silhouette. Keep the comparison room available. Do not mask errors with bloom, fog, depth of field, crushed blacks or sharpening.

## 5. Show the real result

Return paired before and after captures from the same cameras, runtime mesh and material paths, changes made, unresolved asset needs and exact next editor actions. Test the live pawn after a map reload. Check the back crest at gameplay distance and test both weapon forms plus Open Hand. Compare frame time on the same hardware if measurable. Use actual engine captures only.

If the editor cannot run, label visual testing pending. Do not write directly to binary .uasset or .umap files. Work through supported tools. Ask before external purchases, downloads or destructive operations. Start with the runtime audit and make the smallest verified fix now.
