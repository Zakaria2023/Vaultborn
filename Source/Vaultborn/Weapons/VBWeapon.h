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
class USplineMeshComponent;
class UStaticMeshComponent;

DECLARE_MULTICAST_DELEGATE_OneParam(FVBWeaponFormChangedNative, EVBWeaponForm);

/** One stretch of the scabbard: a flat rod, in the space of the part the scabbard is. */
struct FVBScabbardRod
{
	FVector From = FVector::ZeroVector;     // along its middle
	FVector To = FVector::ZeroVector;
	FVector Wide = FVector::RightVector;    // the direction of its wider side
	float HalfWide = 0.f;                   // cm
	float HalfThin = 0.f;
};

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

	/**
	 * The scabbard on the carrier's body as flat rods, one after the other along it (it is curved, and far wider
	 * than it is thick): the part it is, and the rods in that part's own space. For what must stay clear of it (the
	 * coat's tails). False without a scabbard.
	 */
	bool GetScabbardRods(const USceneComponent*& OutPart, TArray<FVBScabbardRod>& OutRods) const;

	/** How far the ribbon's free end has swung away from hanging straight down, in degrees. 0 without a ribbon. */
	float GetRibbonLean() const;

protected:
	/** How strongly the air holds the ribbon back, per second: the higher, the further it trails behind a moving hilt. */
	UPROPERTY(EditDefaultsOnly, Category = "Weapon|Ribbon", meta = (ClampMin = "0", ClampMax = "20"))
	float RibbonDrag = 1.5f;

	/**
	 * The ribbon keeps this far (cm) from the carrier's upright middle line, from the feet to the shoulders, so it
	 * does not pass through the body. 0 = no check.
	 */
	UPROPERTY(EditDefaultsOnly, Category = "Weapon|Ribbon", meta = (ClampMin = "0"))
	float RibbonBodyRadius = 16.f;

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
	 * Lets the ribbon hang and flow. It is a chain of points pinned to the pommel ring: each point falls, is held
	 * back by the air and stays one link's length from the point above. The ribbon mesh is then bent along a
	 * curve from the ring to the free end (a spline mesh).
	 *
	 * Not cloth simulation: the ribbon bends as one smooth curve; it does not fold, flutter or wrap around things.
	 */
	void UpdateRibbon(float DeltaSeconds);
	void TickTransform(float DeltaSeconds);

	UPROPERTY(VisibleAnywhere, Category = "Weapon")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, Category = "Weapon")
	TObjectPtr<UStaticMeshComponent> Blade;

	UPROPERTY(VisibleAnywhere, Category = "Weapon")
	TObjectPtr<USplineMeshComponent> Ribbon;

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

	/** The ribbon's chain, in world space: [0] is the ring, the last one the free end; and where each was a step ago. */
	static constexpr int32 RibbonLinks = 6;
	FVector RibbonPoints[RibbonLinks + 1];
	FVector RibbonPointsBefore[RibbonLinks + 1];
	/** Level direction toward which the ribbon hangs out; its width lies across it. */
	FVector RibbonHangsToward = FVector::ForwardVector;
	/** Read from the ribbon's mesh (cm): from the ring down to the free end, and from the ring up to the top of the knot. */
	float RibbonLength = 0.f;
	float RibbonTop = 0.f;
	/** Time not yet played by the chain's fixed steps. */
	float RibbonTimeOwed = 0.f;
	/** A new ribbon: hang the chain straight down from the ring. */
	bool bRibbonNew = true;
	/** The weapon changed place at once (hand, hip, back): the chain goes with it and feels no jerk. */
	bool bRibbonCarried = false;
};
