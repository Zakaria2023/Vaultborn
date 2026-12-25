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
			"AnimationCore",     // the engine's two-bone solver: the free hand on the scabbard, the legs on the ground (Animation/VBAnimInstance.cpp)
			"AnimGraphRuntime",  // FAnimNode_Slot: the blueprint's slot node is told to keep its ground loops running under a clip (Animation/VBAnimInstance.cpp)
			"HairStrandsCore",   // UGroomComponent: MetaHuman hair on the hero (Character/VBBodyLook.h)
			"Niagara",           // particle effects of the weapon's transformation (Weapons/VBWeapon.h)
			"SlateCore"          // SWindow: the test pilot asks whether the game's window is minimised (Character/VBCharacter.cpp)
		});

		// Lets code include files by feature folder, e.g. #include "Character/VBCharacter.h"
		PublicIncludePaths.AddRange(new string[] {
			"Vaultborn"
		});
	}
}
