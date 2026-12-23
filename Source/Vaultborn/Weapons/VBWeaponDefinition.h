// Vaultborn - what a weapon is: its two forms (meshes, where it is held and carried, combat numbers) and how it
// changes from one form into the other.
//
// Data only. AVBWeapon shows it, UVBWeaponComponent owns it on the hero. The hero's sword, Eclipse Fang
// (/Game/Vaultborn/Weapons/EclipseFang/DA_EclipseFang), is written by Tools/Unreal/setup_eclipse_fang.py.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "VBWeaponDefinition.generated.h"

class UAnimMontage;
class UMaterialInterface;
class UNiagaraSystem;
class UStaticMesh;

UENUM(BlueprintType)
enum class EVBWeaponForm : uint8
{
	/** The everyday form: fast and precise. */
	Sealed,
	/** The released form: heavier, longer, with energy attacks. */
	Awakened
};

/** A place on the body: a bone and where the weapon's pivot sits relative to it. */
USTRUCT(BlueprintType)
struct FVBWeaponMount
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mount")
	FName Bone = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mount")
	FTransform Offset = FTransform::Identity;
};

/** One bone of a hand pose: how far the bone is turned away from its reference pose, in its own space. */
USTRUCT(BlueprintType)
struct FVBBoneTurn
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pose")
	FName Bone = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pose")
	FRotator Turn = FRotator::ZeroRotator;
};

USTRUCT(BlueprintType)
struct FVBWeaponFormData
{
	GENERATED_BODY()

	/** Blade and hilt. Pivot in the middle of the right hand's grip, blade along +Z, cutting edge toward +X. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	TObjectPtr<UStaticMesh> Mesh = nullptr;

	/** Optional: hangs from the mesh's "Ribbon" socket. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	TObjectPtr<UStaticMesh> Ribbon = nullptr;

	/** Optional: stays on the body at Carried while the weapon is in the hand. Same pivot as Mesh. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	TObjectPtr<UStaticMesh> Scabbard = nullptr;

	/** How bright the engravings and energy parts glow when nothing is happening (the materials' "Glow"). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "0"))
	float RestGlow = 0.f;

	/** Brightness of the small light the weapon carries, in candelas. 0 = no light. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "0"))
	float RestLight = 0.f;

	/** In the hand. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mounts")
	FVBWeaponMount Hand;

	/** Put away: in its scabbard at the hip, or on the back. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mounts")
	FVBWeaponMount Carried;

	/**
	 * Optional: the free hand resting on the weapon while it is put away (Eclipse Fang: the left hand on the
	 * scabbard at the hip). Read like the other mounts: the bone is that hand, and Offset is where the weapon's
	 * pivot sits relative to it. No bone: the hand stays with the animation.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mounts")
	FVBWeaponMount RestHand;

	/** The resting hand's fingers: one entry per finger bone, like UVBWeaponDefinition::GripPose. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mounts")
	TArray<FVBBoneTurn> RestHandPose;

	// --- Combat numbers. Nothing reads them yet: the combat system will (Docs/DEVELOPMENT_ROADMAP.md). ---

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0"))
	float DamageMultiplier = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0"))
	float RangeMultiplier = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0"))
	float AttackSpeedMultiplier = 1.f;

	/** Energy attacks (Crescent Rift and the like) need this form. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat")
	bool bEnergyAttacks = false;
};

UCLASS(BlueprintType)
class VAULTBORN_API UVBWeaponDefinition : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon")
	FVBWeaponFormData Sealed;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon")
	FVBWeaponFormData Awakened;

	/**
	 * The holding hand closed around the grip: one entry per finger bone. Both forms share it (their grips differ
	 * by a millimetre). Laid over the hand's animation while the weapon is drawn (FVBAnimInstanceProxy), because no
	 * clip we have closes the fingers. Empty: the fingers stay as the animation leaves them.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon")
	TArray<FVBBoneTurn> GripPose;

	/** Put away, the weapon sleeps: its glow is multiplied by this and its light goes out. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon", meta = (ClampMin = "0", ClampMax = "1"))
	float CarriedGlow = 0.5f;

	// --- Changing form. The weapon floods with light, changes shape inside the light, then the light drains away. ---

	/** Seconds for the whole change. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Transformation", meta = (ClampMin = "0.1"))
	float TransformDuration = 1.2f;

	/** Seconds into the change at which the shape swaps: the moment the weapon is brightest. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Transformation", meta = (ClampMin = "0.05"))
	float TransformSwapTime = 0.5f;

	/** The materials' "Glow" at the brightest moment. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Transformation", meta = (ClampMin = "0"))
	float TransformGlow = 40.f;

	/**
	 * The weapon light at the brightest moment, in candelas. The light sits in the carrier's hand, half a metre
	 * from their body: a few dozen candelas already light them fully (250 turned the whole hero white).
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Transformation", meta = (ClampMin = "0"))
	float TransformLight = 20.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Transformation")
	FLinearColor EnergyColor = FLinearColor(0.47f, 0.74f, 1.f);

	/** The shell that bursts out from the weapon at the swap (a sphere), its material and how far it reaches (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Transformation")
	TObjectPtr<UStaticMesh> PulseMesh = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Transformation")
	TObjectPtr<UMaterialInterface> PulseMaterial = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Transformation", meta = (ClampMin = "0"))
	float PulseRadius = 260.f;

	/** Optional particles, spawned on the weapon when the change starts / at the swap. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Transformation")
	TObjectPtr<UNiagaraSystem> GatherEffect = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Transformation")
	TObjectPtr<UNiagaraSystem> BurstEffect = nullptr;

	/** Optional: the hero's animation for the change, one per direction. None yet (Docs/ANIMATION_REGISTRY.md). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Transformation")
	TObjectPtr<UAnimMontage> AwakenMontage = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Transformation")
	TObjectPtr<UAnimMontage> SealMontage = nullptr;

	const FVBWeaponFormData& GetForm(EVBWeaponForm Form) const
	{
		return Form == EVBWeaponForm::Awakened ? Awakened : Sealed;
	}
};
