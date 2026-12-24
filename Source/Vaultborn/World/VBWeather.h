// Vaultborn - a level's weather: rain around the camera, and lightning.
//
// The rain is a shell of streaked sheets (a static mesh with a scrolling material) that this actor keeps at the
// camera, so it rains wherever the player looks without filling the level with rain. It fades out while the
// camera stands under a roof. Lightning brightens the level's moon light and its sky for a moment, at random
// intervals. A level's build script places one of these and points it at that light and that sky
// (Tools/Unreal/build_fallen_kingdom.py).
//
// C++ owns when and where; how the streaks and the sky look is their materials' business. The materials are
// spoken to through two scalar parameters: the rain's "Amount" (0..1) and the sky's "Brightness".
//
//   vb.Weather.Rain 0        hides the rain (1 = on, the default)
//   vb.Weather.Lightning 0   0 = no lightning, 1 = on (the default), 2 = hold the flash at full (for pictures)
//   vb.Weather.Strike        a flash now

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VBWeather.generated.h"

class ADirectionalLight;
class AStaticMeshActor;
class UMaterialInstanceDynamic;
class UStaticMeshComponent;

UCLASS()
class VAULTBORN_API AVBWeather : public AActor
{
	GENERATED_BODY()

public:
	AVBWeather();

	virtual void Tick(float DeltaSeconds) override;

	/** Starts a lightning flash now. */
	UFUNCTION(BlueprintCallable, Category = "Vaultborn|Weather")
	void Strike();

	UStaticMeshComponent* GetRainShell() const { return RainShell; }

protected:
	virtual void BeginPlay() override;

	/** The rain's mesh. Its first material needs a scalar parameter "Amount". */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vaultborn|Weather")
	TObjectPtr<UStaticMeshComponent> RainShell;

	/** How hard it rains: 0 not at all, 1 the material's full strength. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vaultborn|Weather|Rain", meta = (ClampMin = "0", ClampMax = "1"))
	float RainAmount = 1.f;

	/** The camera counts as under a roof when something solid is at most this far above it (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vaultborn|Weather|Rain", meta = (ClampMin = "0"))
	float RoofCheckHeight = 3000.f;

	/** Seconds the rain takes to fade when the camera goes under a roof or comes out from under it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vaultborn|Weather|Rain", meta = (ClampMin = "0.01"))
	float RoofFadeTime = 0.5f;

	/** The light a flash brightens (the level's moon). */
	UPROPERTY(EditInstanceOnly, BlueprintReadOnly, Category = "Vaultborn|Weather|Lightning")
	TObjectPtr<ADirectionalLight> MoonLight;

	/** The sky a flash brightens: its first material needs a scalar parameter "Brightness". */
	UPROPERTY(EditInstanceOnly, BlueprintReadOnly, Category = "Vaultborn|Weather|Lightning")
	TObjectPtr<AStaticMeshActor> SkyDome;

	/** Seconds between flashes: a random time between these two. A maximum of 0 = no lightning in this level. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vaultborn|Weather|Lightning", meta = (ClampMin = "0"))
	float LightningMinGap = 11.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vaultborn|Weather|Lightning", meta = (ClampMin = "0"))
	float LightningMaxGap = 30.f;

	/** At the peak of a flash the moon light is this many times its own strength. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vaultborn|Weather|Lightning", meta = (ClampMin = "1"))
	float LightningMoonScale = 14.f;

	/** At the peak of a flash the sky is this many times its own brightness. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vaultborn|Weather|Lightning", meta = (ClampMin = "1"))
	float LightningSkyScale = 5.f;

private:
	/** How bright a flash is this long after it began, 0..1: a hard strike, a dip, a second pulse, a fade. */
	static float FlashLevel(float SecondsSinceStrike);

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> RainMaterial;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> SkyMaterial;

	float BaseMoonIntensity = 0.f;
	float BaseSkyBrightness = 1.f;
	/** 0 = the camera is under the open sky, 1 = under a roof. */
	float RoofFade = 0.f;
	float StrikeTime = -1000.f;
	float NextStrikeTime = 0.f;
	bool bFlashApplied = false;
};
