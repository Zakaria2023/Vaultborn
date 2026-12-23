// Vaultborn - primary game module build rules.
// Dependencies are added only when a feature actually needs them (see Docs/TECHNICAL_ARCHITECTURE.md).

using UnrealBuildTool;

public class Vaultborn : ModuleRules
{
	public Vaultborn(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"GameplayTags"
		});

		PrivateDependencyModuleNames.AddRange(new string[] {
			"AnimationCore",     // the engine's two-bone arm solver: the free hand on the scabbard (Animation/VBAnimInstance.cpp)
			"HairStrandsCore",   // UGroomComponent: MetaHuman hair on the hero (Character/VBBodyLook.h)
			"Niagara"            // particle effects of the weapon's transformation (Weapons/VBWeapon.h)
		});

		// Lets code include files by feature folder, e.g. #include "Character/VBCharacter.h"
		PublicIncludePaths.AddRange(new string[] {
			"Vaultborn"
		});
	}
}
