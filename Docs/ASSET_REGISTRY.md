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
| A-002 | Level Prototyping kit (gray-box meshes, grid materials, door/jump pad/target) | Environment prototyping | Epic, UE 5.9 template content pack "LevelPrototyping" | Same as A-001 | `Content/LevelPrototyping/` | Placeholder | 2026-12-11 | Used for gym and gray-box maps. |
