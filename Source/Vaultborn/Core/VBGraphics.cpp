// Vaultborn - graphics quality presets and the player's picture options.

#include "Core/VBGraphics.h"

#include "Engine/Engine.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"
#include "Vaultborn.h"

namespace VBGraphicsPrivate
{
	static const TCHAR* const PresetNames[VBGraphics::PresetCount] = { TEXT("Low"), TEXT("Medium"), TEXT("High"), TEXT("Epic"), TEXT("Cinematic") };

	// The engine's default amount is 0.5. Fast sword work and parkour smear at that; 0.3 keeps a sense of speed.
	static const float MotionBlurAmountOn = 0.3f;

	static int32 MotionBlur = 1;
	static FAutoConsoleVariableRef CVarMotionBlur(
		TEXT("vb.Graphics.MotionBlur"),
		MotionBlur,
		TEXT("0 = no motion blur on the game camera. 1 = a little (the default)."),
		ECVF_Default);

	static void HandlePreset(const TArray<FString>& Args)
	{
		if (Args.Num() == 0)
		{
			UE_LOG(LogVaultborn, Display, TEXT("Graphics preset: %s"), VBGraphics::GetPresetName(VBGraphics::GetPreset()));
			return;
		}
		int32 Preset = INDEX_NONE;
		for (int32 Index = 0; Index < VBGraphics::PresetCount; ++Index)
		{
			if (Args[0].Equals(PresetNames[Index], ESearchCase::IgnoreCase))
			{
				Preset = Index;
			}
		}
		if (Preset == INDEX_NONE && Args[0].IsNumeric())
		{
			Preset = FCString::Atoi(*Args[0]);
		}
		if (Preset < 0 || Preset >= VBGraphics::PresetCount)
		{
			UE_LOG(LogVaultborn, Warning, TEXT("vb.Graphics.Preset: '%s' is not a preset. Use low, medium, high, epic or cinematic (or 0..4)."), *Args[0]);
			return;
		}
		VBGraphics::SetPreset(Preset, true);
	}

	static FAutoConsoleCommand CmdPreset(
		TEXT("vb.Graphics.Preset"),
		TEXT("Graphics quality: low | medium | high | epic | cinematic (or 0..4). Applied at once and kept for the next start.\n")
		TEXT("Without a value: shows the preset in use."),
		FConsoleCommandWithArgsDelegate::CreateStatic(&HandlePreset));
}

const TCHAR* VBGraphics::GetPresetName(int32 Preset)
{
	return Preset >= 0 && Preset < PresetCount ? VBGraphicsPrivate::PresetNames[Preset] : TEXT("Custom");
}

int32 VBGraphics::GetPreset()
{
	const UGameUserSettings* Settings = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	return Settings ? Settings->GetOverallScalabilityLevel() : INDEX_NONE;
}

void VBGraphics::SetPreset(int32 Preset, bool bKeep)
{
	UGameUserSettings* Settings = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	if (!Settings || Preset < 0 || Preset >= PresetCount)
	{
		return;
	}
	Settings->SetOverallScalabilityLevel(Preset);
	Settings->ApplyNonResolutionSettings();
	if (bKeep)
	{
		Settings->SaveSettings();
	}
	UE_LOG(LogVaultborn, Display, TEXT("Graphics preset: %s%s"), GetPresetName(Preset), bKeep ? TEXT(" (kept for the next start)") : TEXT(""));
}

float VBGraphics::GetMotionBlurAmount()
{
	return VBGraphicsPrivate::MotionBlur != 0 ? VBGraphicsPrivate::MotionBlurAmountOn : 0.f;
}
