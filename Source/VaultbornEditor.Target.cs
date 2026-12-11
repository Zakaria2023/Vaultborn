// Vaultborn - editor build target (what we compile to work in Unreal Editor).

using UnrealBuildTool;
using System.Collections.Generic;

public class VaultbornEditorTarget : TargetRules
{
	public VaultbornEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V8;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
		ExtraModuleNames.Add("Vaultborn");
	}
}
