# Asset Registry

> Every third-party or custom asset that enters the project is recorded here **at the moment it is added**, including where it came from and its licence. This protects the project commercially.

## Rules
1. Record the licence terms *as shown at download time* (Fab listing licence, Mixamo/Adobe terms, Epic sample licence). If unsure whether commercial use is allowed, do not ship it until confirmed.
2. Third-party packs stay in their own `Content/` folder, unmodified. We copy or reference what we need into `Content/Vaultborn/`.
3. No assets ripped or recreated from existing games.
4. Placeholder assets are marked `Placeholder` and must be replaced before release.

## Status values
`Evaluating` · `Placeholder` · `In use` · `Final` · `Removed`

## Registry

| ID | Asset / Pack | Type | Source | Licence | Content path | Status | Added | Notes |
|---|---|---|---|---|---|---|---|---|
| A-001 | UE5 Mannequins (Manny & Quinn: meshes, materials, Control Rigs, unarmed/pistol/rifle anims) | Characters + animations | Epic, UE 5.9 template content pack "Characters" (`Templates/TemplateResources/High/Characters`) | Epic content shipped with Unreal Engine; use in Unreal Engine projects under the UE EULA | `Content/Characters/Mannequins/` | Placeholder | 2026-12-11 | Stand-in for Ren until M7. Pistol/rifle anims are unused. |
| A-003 | **Oathsplitter** blockout v0.2: Ren's sword, two katanas (`SM_Oathsplitter_Spine`, `SM_Oathsplitter_Edge`) with `BladeBase`/`BladeTip` sockets | Weapon (static meshes) | **Original**, generated in Blender 5.3.1 by `Tools/Blender/build_oathsplitter_blockout.py` | Ours | Source: `Art/Weapons/Oathsplitter/` (FBX, .blend, preview). Not yet imported into Unreal. | Placeholder (blockout) | 2026-12-11 | Anime-katana style requested by the user (Bleach as a style reference only; no specific anime sword copied). Each katana: 150 cm incl. tassel, 100 cm blade. Pivot = centre of the combined grip. |
| A-004 | **Gothic blockout kit** (13 gray-box pieces: walls plain/window/door, ledge, buttress, beam, floor, stairs, vault wall, mantle block, gable roof, gas lamp, rift-crystal cluster) + night concept render | Environment blockout | **Original**, `Tools/Blender/build_gothic_blockout_kit.py` (Blender 5.3.1) | Ours | Source: `Art/Environment/GothicBlockout/`. Imported to `/Game/Vaultborn/Environment/GothicBlockout` (complex-as-simple collision) by `Tools/Unreal/build_parkour_gym.py`; used in `L_ParkourGym`. | Placeholder (blockout) | 2026-12-11 | Built to GDD §13 parkour metrics. Use complex collision for window/door walls in UE. |
| A-002 | Level Prototyping kit (gray-box meshes, grid materials, door/jump pad/target) | Environment prototyping | Epic, UE 5.9 template content pack "LevelPrototyping" | Same as A-001 | `Content/LevelPrototyping/` | Placeholder | 2026-12-11 | Used for gym and gray-box maps. |
| A-005 | **Game Animation Sample** (Epic): 14 clips selected (vault, hurdle, mantle, 2.5 m climb, catch-cliff, jump start/fall/land/roll), retargeted from the UEFN mannequin to the UE5 mannequin | Animations | Fab listing "Game Animation Sample" by Epic Games (free, added to the user's library 2026-12-12). Full sample project at `C:\Users\Lenovo\Documents\Unreal Projects\GameAnimationSample` (UE 5.9, 7 GB), not part of this repo | Epic sample content for use in Unreal Engine projects (Fab Standard License / UE EULA). Verify the exact listing terms before release | FBX: `Art/Animations/GASP/` (+ `clips.json`). Assets: `/Game/Vaultborn/Animations/GASP/AS_*` | Placeholder | 2026-12-12 | Made by `Tools/Unreal/gasp_export_anims.py` (runs in the sample project; saves nothing there) and `import_gasp_anims.py`. Wiring to gameplay paused for the plan review (D-015). |
