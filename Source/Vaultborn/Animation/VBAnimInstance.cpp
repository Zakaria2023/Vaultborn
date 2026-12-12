// Vaultborn - animation state for Ren's Animation Blueprint.

#include "Animation/VBAnimInstance.h"

#include "Character/VBCharacter.h"
#include "Movement/VBCharacterMovementComponent.h"

void UVBAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();

	Character = Cast<AVBCharacter>(TryGetPawnOwner());
	Movement = Character ? Character->GetVBMovement() : nullptr;
}

void UVBAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	if (!Movement)
	{
		// Editor preview or a non-Vaultborn pawn: stay in the idle defaults.
		return;
	}

	const FVector Velocity = Movement->Velocity;
	GroundSpeed = Velocity.Size2D();
	VerticalSpeed = Velocity.Z;
	bShouldMove = GroundSpeed > 3.f && !Movement->GetCurrentAcceleration().IsNearlyZero();
	bIsSprinting = Movement->IsSprinting();
	bIsDodging = Movement->IsDodging();

	TraversalAction = Movement->GetTraversalAction();
	TraversalProgress = Movement->GetTraversalProgress();
	ShimmyAmount = Movement->GetShimmyAmount();
	WallRunSide = Movement->GetWallRunSide();

	if (Movement->IsTraversing())
	{
		BodyState = EVBAnimBodyState::Traversal;
	}
	else if (Movement->IsHanging())
	{
		BodyState = EVBAnimBodyState::Hang;
	}
	else if (Movement->IsWallRunning())
	{
		BodyState = EVBAnimBodyState::WallRun;
	}
	else if (Movement->IsWallClimbing())
	{
		BodyState = EVBAnimBodyState::WallClimb;
	}
	else if (Movement->IsFalling())
	{
		BodyState = EVBAnimBodyState::Air;
	}
	else
	{
		BodyState = EVBAnimBodyState::Ground;
	}
}
