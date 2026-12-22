// Vaultborn - a weapon in the world: its meshes on the carrier's body, in the hand or put away, and the change
// from one form into the other.
//
// It only shows the weapon. Who may draw it or change it, and what its numbers mean in a fight, is decided by
// UVBWeaponComponent and (later) the combat system. What it looks like comes from a UVBWeaponDefinition.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Weapons/VBWeaponDefinition.h"
#include "VBWeapon.generated.h"

class UMaterialInstanceDynamic;
class UPointLightComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;

DECLARE_MULTICAST_DELEGATE_OneParam(FVBWeaponFormChangedNative, EVBWeaponForm);

UCLASS()
class VAULTBORN_API AVBWeapon : public AActor
{
	GENERATED_BODY()

public:
	AVBWeapon();

	virtual void Tick(float DeltaSeconds) override;

	/** Puts the weapon on its carrier, put away, in StartForm. Call once, right after spawning. */
	void Initialise(UVBWeaponDefinition* InDefinition, USkeletalMeshComponent* InCarrierMesh, EVBWeaponForm StartForm);

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Weapon")
	EVBWeaponForm GetForm() const { return Form; }

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Weapon")
	bool IsInHand() const { return bInHand; }

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Weapon")
	bool IsTransforming() const { return TransformTime >= 0.f; }

	/** Moves the weapon between the hand and where it is carried. (No draw animation yet: it changes place at once.) */
	void SetInHand(bool bNewInHand);

	/** Starts the change into NewForm; the weapon comes into the hand for it. False while a change is running or if it already has that form. */
	bool StartTransform(EVBWeaponForm NewForm);

	/** Fires at the swap, when the weapon takes its new shape. */
	FVBWeaponFormChangedNative OnFormChanged;

	UStaticMeshComponent* GetBlade() const { return Blade; }

protected:
	/** How strongly the ribbon trails behind movement: its lean, in degrees, per 100 cm/s of hilt speed. */
	UPROPERTY(EditDefaultsOnly, Category = "Weapon|Ribbon", meta = (ClampMin = "0"))
	float RibbonTrail = 7.f;

	/** The most the ribbon leans away from hanging straight down (degrees). */
	UPROPERTY(EditDefaultsOnly, Category = "Weapon|Ribbon", meta = (ClampMin = "0", ClampMax = "89"))
	float RibbonMaxLean = 70.f;

	/** How quickly the ribbon follows (higher = stiffer). */
	UPROPERTY(EditDefaultsOnly, Category = "Weapon|Ribbon", meta = (ClampMin = "0"))
	float RibbonFollowSpeed = 7.f;

private:
	/** Meshes, ribbon and materials of a form. */
	void ApplyForm(EVBWeaponForm NewForm);
	/** Attaches the weapon where it belongs now (hand or carried, for the current form). */
	void UpdateMount();
	/** Glow = brightness of engravings and energy parts. Overdrive (0..1) turns every surface into light. */
	void SetGlow(float Glow, float Overdrive);
	void SetLight(float Candelas);
	/** Glow and light of the current form when nothing is happening: full in the hand, asleep when put away. */
	void ApplyRest();
	/**
	 * Lets the ribbon hang down and trail behind the hilt's movement. A stand-in for cloth simulation:
	 * the ribbon is a rigid strip that swings as a whole (Docs/TODO.md).
	 */
	void UpdateRibbon(float DeltaSeconds);
	void TickTransform(float DeltaSeconds);

	UPROPERTY(VisibleAnywhere, Category = "Weapon")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, Category = "Weapon")
	TObjectPtr<UStaticMeshComponent> Blade;

	UPROPERTY(VisibleAnywhere, Category = "Weapon")
	TObjectPtr<UStaticMeshComponent> Ribbon;

	/** Stays on the carrier's body, not on the weapon. */
	UPROPERTY(VisibleAnywhere, Category = "Weapon")
	TObjectPtr<UStaticMeshComponent> Scabbard;

	UPROPERTY(VisibleAnywhere, Category = "Weapon")
	TObjectPtr<UStaticMeshComponent> Pulse;

	UPROPERTY(VisibleAnywhere, Category = "Weapon")
	TObjectPtr<UPointLightComponent> GlowLight;

	UPROPERTY(Transient)
	TObjectPtr<UVBWeaponDefinition> Definition;

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> CarrierMesh;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> GlowMaterials;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> PulseMaterial;

	EVBWeaponForm Form = EVBWeaponForm::Sealed;
	EVBWeaponForm PendingForm = EVBWeaponForm::Sealed;
	bool bInHand = false;
	/** Seconds into the running change; negative = none. */
	float TransformTime = -1.f;
	bool bSwapped = false;
	float GlowAtStart = 0.f;
	float LightAtStart = 0.f;
	FVector RibbonAnchorPrev = FVector::ZeroVector;
	FVector RibbonVelocity = FVector::ZeroVector;
	bool bRibbonHasPrev = false;
};
