// Vaultborn - animation state for Ren's Animation Blueprint.
//
// Split of responsibilities: C++ reads the character and movement component once per frame
// and exposes plain variables. The Animation Blueprint (a child of this class, made in the
// editor) only reads them to pick and blend clips; it holds no gameplay logic.

#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Movement/VBTraversalTypes.h"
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

UCLASS()
class VAULTBORN_API UVBAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

protected:
	virtual void NativeInitializeAnimation() override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|State")
	EVBAnimBodyState BodyState = EVBAnimBodyState::Ground;

	/** Horizontal speed (cm/s). */
	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|Locomotion")
	float GroundSpeed = 0.f;

	/** Up/down speed (cm/s); + is up. Splits jump-up from falling. */
	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|Locomotion")
	float VerticalSpeed = 0.f;

	/** True when there is move input and some speed (start/stop blending). */
	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|Locomotion")
	bool bShouldMove = false;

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

	/** While hanging: -1..1, + = shimmying to Ren's right. */
	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float ShimmyAmount = 0.f;

	/** While wall running: +1 = wall on the right, -1 = on the left. Picks the mirrored clip. */
	UPROPERTY(BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float WallRunSide = 0.f;

private:
	UPROPERTY(Transient)
	TObjectPtr<AVBCharacter> Character;

	UPROPERTY(Transient)
	TObjectPtr<UVBCharacterMovementComponent> Movement;
};
