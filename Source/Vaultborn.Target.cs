// Vaultborn - game build target (the packaged game).

using UnrealBuildTool;
using System.Collections.Generic;

public class VaultbornTarget : TargetRules
{
	public VaultbornTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.V8;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
		ExtraModuleNames.Add("Vaultborn");
	}
}
