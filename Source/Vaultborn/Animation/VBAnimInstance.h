// Vaultborn - the hero's animation instance: the C++ parent class of the Animation Blueprint ABP_VB_Hero.
//
// Split of responsibilities: C++ reads the character and movement component once per frame
// and exposes plain variables. The Animation Blueprint only reads them to pick and blend clips;
// it holds no gameplay logic.
//
// ABP_VB_Hero started as a copy of Epic's template blueprint, which keeps variables of its own
// (GroundSpeed, ShouldMove, IsFalling, Velocity, Character, MovementComponent). No member here may
// carry one of those names, or the blueprint stops compiling.
//
// This class also lays two things over the finished animation (FVBAnimInstanceProxy): the weapon hand's fingers
// closed around the grip, and the free hand resting on the put-away weapon.

#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "Movement/VBTraversalTypes.h"
#include "Weapons/VBWeaponDefinition.h"
#include "VBAnimInstance.generated.h"

class AVBCharacter;
class UVBCharacterMovementComponent;

/** Top-level body state; one state in the Animation Blueprint's main state machine each. */
UENUM(BlueprintType)
enum class EVBAnimBodyState : uint8
{
	Ground,
	Air,
	/** A scripted parkour move (see TraversalAction). */
	Traversal,
	Hang,
	WallRun,
	WallClimb,
};

/**
 * The part of the animation instance that runs on the animation worker thread. It lets the Animation
 * Blueprint's graph produce the pose as usual, then
 *  - turns the finger bones of the weapon hand toward the weapon's grip pose, and
 *  - while the weapon is put away, bends the free arm so that its hand lies on the weapon (the scabbard).
 *
 * Why here and not in the blueprint's graph: both are data that belongs to the weapon (its grip has a size,
 * its scabbard a place on the body), they are computed by a script, and a graph cannot be edited by a script.
 *
 * Every member is set on the game thread by UVBAnimInstance::NativeUpdateAnimation.
 */
USTRUCT()
struct FVBAnimInstanceProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FVBAnimInstanceProxy() = default;
	explicit FVBAnimInstanceProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	/** The weapon hand's fingers around the grip. */
	TArray<FVBBoneTurn> HandPose;

	/** 0 = the animation's own fingers, 1 = the hand pose. */
	float HandPoseAlpha = 0.f;

	/** The resting hand's bone, and the bone the put-away weapon hangs from. */
	FName RestHand = NAME_None;
	FName RestAnchor = NAME_None;

	/** Where the resting hand sits relative to RestAnchor. */
	FTransform RestHandFromAnchor = FTransform::Identity;

	/** The resting hand's fingers. */
	TArray<FVBBoneTurn> RestHandPose;

	/** 0 = the arm follows the animation, 1 = the hand lies on the weapon. */
	float RestAlpha = 0.f;

protected:
	virtual bool Evaluate_WithRoot(FPoseContext& Output, FAnimNode_Base* InRootNode) override;
};

UCLASS()
class VAULTBORN_API UVBAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	/** 0..1: how far the free hand has settled on the put-away weapon. */
	float GetWeaponRestAlpha() const { return WeaponRestAlpha; }

protected:
	virtual void NativeInitializeAnimation() override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;

	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|State")
	EVBAnimBodyState BodyState = EVBAnimBodyState::Ground;

	/** Horizontal speed (cm/s). */
	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|Locomotion")
	float HorizontalSpeed = 0.f;

	/** Up/down speed (cm/s); + is up. Splits jump-up from falling. */
	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|Locomotion")
	float VerticalSpeed = 0.f;

	/** True when there is move input and some speed (start/stop blending). */
	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|Locomotion")
	bool bHasMoveInput = false;

	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|Locomotion")
	bool bIsSprinting = false;

	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|Locomotion")
	bool bIsDodging = false;

	/** Which parkour move is playing while BodyState is Traversal. */
	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|Traversal")
	EVBTraversalAction TraversalAction = EVBTraversalAction::None;

	/** 0..1 progress of that move: drive the clip's time with it so it matches the capsule path. */
	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float TraversalProgress = 0.f;

	/** While hanging: -1..1, + = shimmying to the hero's right. */
	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float ShimmyAmount = 0.f;

	/** While wall running: +1 = wall on the right, -1 = on the left. Picks the mirrored clip. */
	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float WallRunSide = 0.f;

	/** 0..1: how far the weapon hand has closed around the grip. Follows drawing and putting away. */
	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|Weapon")
	float WeaponGripAlpha = 0.f;

	/** Seconds for the hand to close or open. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Weapon", meta = (ClampMin = "0.01"))
	float WeaponGripBlendTime = 0.12f;

	/** 0..1: how far the free hand has settled on the put-away weapon (the left hand on the scabbard). */
	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|Weapon")
	float WeaponRestAlpha = 0.f;

	/** The hand rests on the weapon only while he stands or moves no faster than this (cm/s): running needs both arms. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Weapon", meta = (ClampMin = "0"))
	float WeaponRestMaxSpeed = 260.f;

	/** Seconds he must have been that calm before the hand goes to the weapon. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Weapon", meta = (ClampMin = "0"))
	float WeaponRestDelay = 0.25f;

	/** Seconds for the hand to reach the weapon, and to leave it. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Weapon", meta = (ClampMin = "0.01"))
	float WeaponRestBlendTime = 0.3f;

private:
	UPROPERTY(Transient)
	TObjectPtr<AVBCharacter> Hero;

	UPROPERTY(Transient)
	TObjectPtr<UVBCharacterMovementComponent> HeroMovement;

	/** Whose grip pose the proxy currently holds. */
	TWeakObjectPtr<const UVBWeaponDefinition> GripPoseSource;

	/** Whose rest (and of which form) the proxy currently holds. */
	TWeakObjectPtr<const UVBWeaponDefinition> RestSource;
	EVBWeaponForm RestSourceForm = EVBWeaponForm::Sealed;

	/** Seconds the hero has been calm enough for the hand to rest. */
	float WeaponRestWait = 0.f;
};
