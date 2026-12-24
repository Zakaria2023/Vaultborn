// Vaultborn - a level's weather: rain around the camera, and lightning.

#include "World/VBWeather.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace VBWeatherCVars
{
	static int32 Rain = 1;
	static FAutoConsoleVariableRef CVarRain(
		TEXT("vb.Weather.Rain"),
		Rain,
		TEXT("0 = hide the rain. 1 = on (the default)."),
		ECVF_Default);

	static int32 Lightning = 1;
	static FAutoConsoleVariableRef CVarLightning(
		TEXT("vb.Weather.Lightning"),
		Lightning,
		TEXT("0 = no lightning. 1 = on (the default). 2 = hold the flash at full strength (for pictures)."),
		ECVF_Default);

	static FAutoConsoleCommandWithWorld CmdStrike(
		TEXT("vb.Weather.Strike"),
		TEXT("A lightning flash now."),
		FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
		{
			for (TActorIterator<AVBWeather> It(World); It; ++It)
			{
				It->Strike();
			}
		}));
}

namespace
{
	const FName RainAmountParameter(TEXT("Amount"));
	const FName SkyBrightnessParameter(TEXT("Brightness"));
}

AVBWeather::AVBWeather()
{
	PrimaryActorTick.bCanEverTick = true;
	// After the camera has moved for this frame: a shell placed earlier would trail one frame behind it.
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;

	RainShell = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RainShell"));
	SetRootComponent(RainShell);
	RainShell->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	RainShell->SetGenerateOverlapEvents(false);
	RainShell->SetCastShadow(false);
	RainShell->bAffectDynamicIndirectLighting = false;
	RainShell->bAffectDistanceFieldLighting = false;
	RainShell->bReceivesDecals = false;
	RainShell->SetCanEverAffectNavigation(false);
}

void AVBWeather::BeginPlay()
{
	Super::BeginPlay();

	if (RainShell->GetStaticMesh() && RainShell->GetMaterial(0))
	{
		RainMaterial = RainShell->CreateDynamicMaterialInstance(0);
	}
	if (MoonLight && MoonLight->GetLightComponent())
	{
		BaseMoonIntensity = MoonLight->GetLightComponent()->Intensity;
	}
	UStaticMeshComponent* Sky = SkyDome ? SkyDome->GetStaticMeshComponent() : nullptr;
	if (Sky && Sky->GetMaterial(0))
	{
		SkyMaterial = Sky->CreateDynamicMaterialInstance(0);
		BaseSkyBrightness = SkyMaterial->K2_GetScalarParameterValue(SkyBrightnessParameter);
	}
	// The first flash comes early: whoever starts the level sees within moments what kind of night this is.
	NextStrikeTime = GetWorld()->GetTimeSeconds() + FMath::FRandRange(6.f, 12.f);
}

void AVBWeather::Strike()
{
	const float Now = GetWorld()->GetTimeSeconds();
	StrikeTime = Now;
	NextStrikeTime = Now + FMath::FRandRange(LightningMinGap, FMath::Max(LightningMinGap, LightningMaxGap));
}

float AVBWeather::FlashLevel(float SecondsSinceStrike)
{
	const float T = SecondsSinceStrike;
	if (T < 0.f || T >= 0.65f)
	{
		return 0.f;
	}
	if (T < 0.05f)
	{
		return 1.f;      // the strike
	}
	if (T < 0.12f)
	{
		return 0.2f;     // a dip
	}
	if (T < 0.2f)
	{
		return 0.7f;     // the second pulse
	}
	const float Fade = 1.f - (T - 0.2f) / 0.45f;
	return 0.7f * Fade * Fade;
}

void AVBWeather::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	UWorld* World = GetWorld();
	const float Now = World->GetTimeSeconds();

	// ---- rain: the shell stays at the camera; under a roof it fades out
	if (const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0))
	{
		const FVector Eye = Camera->GetCameraLocation();
		RainShell->SetWorldLocation(Eye);

		FCollisionQueryParams Params(SCENE_QUERY_STAT(VBWeatherRoof), false, this);
		Params.AddIgnoredActor(UGameplayStatics::GetPlayerPawn(this, 0));
		const bool bUnderRoof = RoofCheckHeight > 0.f
			&& World->LineTraceTestByChannel(Eye, Eye + FVector(0.f, 0.f, RoofCheckHeight), ECC_Visibility, Params);
		RoofFade = FMath::FInterpConstantTo(RoofFade, bUnderRoof ? 1.f : 0.f, DeltaSeconds, 1.f / RoofFadeTime);
	}
	const float Amount = VBWeatherCVars::Rain != 0 ? RainAmount * (1.f - RoofFade) : 0.f;
	RainShell->SetVisibility(Amount > 0.01f);
	if (RainMaterial)
	{
		RainMaterial->SetScalarParameterValue(RainAmountParameter, Amount);
	}

	// ---- lightning
	if (VBWeatherCVars::Lightning == 1 && LightningMaxGap > 0.f && Now >= NextStrikeTime)
	{
		Strike();
	}
	const float Level = VBWeatherCVars::Lightning == 2 ? 1.f : VBWeatherCVars::Lightning == 1 ? FlashLevel(Now - StrikeTime) : 0.f;
	if (Level > 0.f || bFlashApplied)
	{
		bFlashApplied = Level > 0.f;
		if (MoonLight && MoonLight->GetLightComponent())
		{
			MoonLight->GetLightComponent()->SetIntensity(BaseMoonIntensity * (1.f + Level * (LightningMoonScale - 1.f)));
		}
		if (SkyMaterial)
		{
			SkyMaterial->SetScalarParameterValue(SkyBrightnessParameter, BaseSkyBrightness * (1.f + Level * (LightningSkyScale - 1.f)));
		}
	}
}
