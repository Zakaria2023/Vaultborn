// Vaultborn - character movement.

#include "Movement/VBCharacterMovementComponent.h"

#include "Engine/World.h"

UVBCharacterMovementComponent::UVBCharacterMovementComponent()
{
	// Responsive third-person defaults (tuned in the M1 movement gym).
	MaxWalkSpeed = 500.f;
	MinAnalogWalkSpeed = 20.f;
	MaxAcceleration = 2800.f;
	BrakingDecelerationWalking = 2400.f;
	GroundFriction = 8.f;
	BrakingDecelerationFalling = 1500.f;
	JumpZVelocity = 620.f;   // ~131 cm apex with GravityScale 1.5 (GDD 13: ~128 cm)
	AirControl = 0.45f;
	GravityScale = 1.5f;
	bOrientRotationToMovement = true;
	RotationRate = FRotator(0.f, 720.f, 0.f);
	bUseSeparateBrakingFriction = true;
	BrakingFriction = 6.f;
}

bool UVBCharacterMovementComponent::IsSprinting() const
{
	return bWantsToSprint && IsMovingOnGround() && Velocity.SizeSquared2D() > FMath::Square(MaxWalkSpeed * 0.5f);
}

float UVBCharacterMovementComponent::GetMaxSpeed() const
{
	if (MovementMode == MOVE_Walking || MovementMode == MOVE_NavWalking)
	{
		if (bWantsToSlowWalk)
		{
			return SlowWalkSpeed;
		}
		if (bWantsToSprint)
		{
			return SprintSpeed;
		}
	}
	return Super::GetMaxSpeed();
}

float UVBCharacterMovementComponent::GetWorldTime() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetTimeSeconds() : 0.f;
}

bool UVBCharacterMovementComponent::CanDodge() const
{
	return !bIsDodging
		&& IsMovingOnGround()
		&& (GetWorldTime() - LastDodgeEndTime) >= DodgeCooldown;
}

bool UVBCharacterMovementComponent::StartDodge(const FVector& Direction)
{
	const FVector Flat = FVector(Direction.X, Direction.Y, 0.f).GetSafeNormal();
	if (!CanDodge() || Flat.IsNearlyZero())
	{
		return false;
	}

	DodgeDirection = Flat;
	DodgeStartTime = GetWorldTime();
	bIsDodging = true;
	return true;
}

void UVBCharacterMovementComponent::EndDodge()
{
	if (bIsDodging)
	{
		bIsDodging = false;
		LastDodgeEndTime = GetWorldTime();
	}
}

void UVBCharacterMovementComponent::CalcVelocity(float DeltaTime, float Friction, bool bFluid, float BrakingDeceleration)
{
	if (bIsDodging)
	{
		const float Alpha = (GetWorldTime() - DodgeStartTime) / DodgeDuration;
		if (Alpha >= 1.f || !IsMovingOnGround())
		{
			// Finished (or ran off a ledge): hand control back to normal movement, keeping momentum.
			EndDodge();
		}
		else
		{
			// Ease-out: fast start, slower finish. The dodge ignores input, friction and max speed.
			const float Ease = 1.f - FMath::Square(1.f - Alpha);
			const float Speed = FMath::Lerp(DodgeSpeed, DodgeSpeed * DodgeEndSpeedFraction, Ease);
			const float KeepZ = Velocity.Z;
			Velocity = DodgeDirection * Speed;
			Velocity.Z = KeepZ;
			return;
		}
	}

	Super::CalcVelocity(DeltaTime, Friction, bFluid, BrakingDeceleration);
}

void UVBCharacterMovementComponent::OnMovementModeChanged(EMovementMode PreviousMovementMode, uint8 PreviousCustomMode)
{
	Super::OnMovementModeChanged(PreviousMovementMode, PreviousCustomMode);

	if (!IsMovingOnGround())
	{
		EndDodge();
	}
}
