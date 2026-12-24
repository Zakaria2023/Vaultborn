// Vaultborn - graphics quality presets and the player's picture options.

#include "Core/VBGraphics.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"
#include "UnrealClient.h"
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

void VBGraphics::LogRenderSettings()
{
	// The engine's own settings, by their console names. One that this engine version does not have is reported
	// as such instead of being left out.
	static const TCHAR* const Names[] = {
		TEXT("sg.ResolutionQuality"), TEXT("sg.ViewDistanceQuality"), TEXT("sg.AntiAliasingQuality"), TEXT("sg.ShadowQuality"),
		TEXT("sg.GlobalIlluminationQuality"), TEXT("sg.ReflectionQuality"), TEXT("sg.PostProcessQuality"), TEXT("sg.TextureQuality"),
		TEXT("sg.EffectsQuality"), TEXT("sg.ShadingQuality"),
		TEXT("r.ScreenPercentage"), TEXT("r.ScreenPercentage.Default"), TEXT("r.SecondaryScreenPercentage.GameViewport"),
		TEXT("r.AntiAliasingMethod"), TEXT("r.TemporalAA.Upscaler"), TEXT("r.TSR.History.ScreenPercentage"),
		TEXT("r.DynamicGlobalIlluminationMethod"), TEXT("r.ReflectionMethod"), TEXT("r.Lumen.TraceMeshSDFs"),
		TEXT("r.Lumen.HardwareRayTracing"), TEXT("r.RayTracing"),
		TEXT("r.Nanite"), TEXT("r.Shadow.Virtual.Enable"), TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectional"),
		TEXT("r.Shadow.Virtual.SMRT.RayCountDirectional"), TEXT("r.ContactShadows"),
		TEXT("r.AmbientOcclusionLevels"), TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO"),
		TEXT("r.TextureStreaming"), TEXT("r.Streaming.PoolSize"), TEXT("r.Streaming.MipBias"), TEXT("r.MaxAnisotropy"),
		TEXT("r.VirtualTextures"),
		TEXT("r.MaterialQualityLevel"), TEXT("r.DetailMode"), TEXT("r.SkeletalMeshLODBias"), TEXT("r.ViewDistanceScale"),
		TEXT("r.HairStrands.Enable"), TEXT("r.HairStrands.SkyLighting.IntegrationType"),
		TEXT("r.MotionBlurQuality"), TEXT("r.BloomQuality"), TEXT("r.DepthOfFieldQuality"), TEXT("r.Tonemapper.Sharpen"),
		TEXT("r.Tonemapper.Quality"), TEXT("r.VSync"), TEXT("t.MaxFPS"),
	};
	FIntPoint Window(0, 0);
	if (GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport)
	{
		Window = GEngine->GameViewport->Viewport->GetSizeXY();
	}
	UE_LOG(LogVaultborn, Display, TEXT("RenderReport: game picture %d x %d, graphics preset %s"), Window.X, Window.Y, GetPresetName(GetPreset()));
	for (const TCHAR* Name : Names)
	{
		const IConsoleVariable* Setting = IConsoleManager::Get().FindConsoleVariable(Name);
		UE_LOG(LogVaultborn, Display, TEXT("RenderReport: %s = %s"), Name, Setting ? *Setting->GetString() : TEXT("(this engine has no such setting)"));
	}
}

void VBGraphics::LogLevelReport(UWorld* World)
{
	if (!World)
	{
		return;
	}
	TMap<const UStaticMesh*, int32> Placed;      // mesh -> how many times it is drawn
	TSet<const UTexture*> Textures;
	int32 Parts = 0;
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		if (It->IsA<ACharacter>())
		{
			continue;
		}
		TInlineComponentArray<UStaticMeshComponent*> Statics(*It);
		for (const UStaticMeshComponent* Part : Statics)
		{
			const UStaticMesh* Mesh = Part->GetStaticMesh();
			if (!Mesh || !Part->IsVisible())
			{
				continue;
			}
			const UInstancedStaticMeshComponent* Instanced = Cast<UInstancedStaticMeshComponent>(Part);
			Placed.FindOrAdd(Mesh) += Instanced ? Instanced->GetInstanceCount() : 1;
			++Parts;
			for (int32 Slot = 0; Slot < Part->GetNumMaterials(); ++Slot)
			{
				if (const UMaterialInterface* Material = Part->GetMaterial(Slot))
				{
					TArray<UTexture*> Used;
					Material->GetUsedTextures(Used);
					for (const UTexture* Texture : Used)
					{
						Textures.Add(Texture);
					}
				}
			}
		}
	}

	TArray<const UStaticMesh*> Meshes;
	Placed.GenerateKeyArray(Meshes);
	Meshes.Sort([](const UStaticMesh& A, const UStaticMesh& B) { return A.GetNumTriangles(0) > B.GetNumTriangles(0); });
	int64 TrianglesPlaced = 0;
	int32 NaniteMeshes = 0;
	for (const UStaticMesh* Mesh : Meshes)
	{
		const int32 Triangles = Mesh->GetNumTriangles(0);
		const bool bNanite = Mesh->IsNaniteEnabled();
		TrianglesPlaced += static_cast<int64>(Triangles) * Placed[Mesh];
		NaniteMeshes += bNanite ? 1 : 0;
		UE_LOG(LogVaultborn, Display, TEXT("LevelReport: mesh %s: %d triangles, placed %d time(s), Nanite: %s"),
			*Mesh->GetPathName(), Triangles, Placed[Mesh], bNanite ? TEXT("yes") : TEXT("no"));
	}

	// Textures by the longer side of the file they were imported from.
	TMap<int32, int32> BySize;
	for (const UTexture* Texture : Textures)
	{
		if (const UTexture2D* Flat = Cast<UTexture2D>(Texture))
		{
			const FIntPoint Size = Flat->GetImportedSize();
			++BySize.FindOrAdd(FMath::Max(Size.X, Size.Y));
		}
	}
	BySize.KeySort([](int32 A, int32 B) { return A > B; });
	FString Sizes;
	for (const TPair<int32, int32>& Entry : BySize)
	{
		Sizes += FString::Printf(TEXT("%s%d x %d px"), Sizes.IsEmpty() ? TEXT("") : TEXT(", "), Entry.Value, Entry.Key);
	}
	UE_LOG(LogVaultborn, Display, TEXT("LevelReport: %s: %d static mesh part(s) from %d different mesh(es), %lld triangles placed, %d Nanite mesh(es); textures (count x longer side): %s"),
		*World->GetMapName(), Parts, Meshes.Num(), TrianglesPlaced, NaniteMeshes, Sizes.IsEmpty() ? TEXT("none") : *Sizes);
}
