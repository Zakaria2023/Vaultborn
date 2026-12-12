// Vaultborn - character movement.

#include "Movement/VBCharacterMovementComponent.h"

#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "DrawDebugHelpers.h"
#include "HAL/IConsoleManager.h"
#include "Movement/VBLedgeDetection.h"
#include "Vaultborn.h"

namespace VBMovementCVars
{
	static int32 DebugTraversal = 0;
	static FAutoConsoleVariableRef CVarDebugTraversal(
		TEXT("vb.Debug.Traversal"),
		DebugTraversal,
		TEXT("1 = draw the ledge-detection traces (green = hit, red = blocked/missing)."),
		ECVF_Cheat);
}

UVBCharacterMovementComponent::UVBCharacterMovementComponent()
{
	// Responsive third-person defaults (tuned in the M1 movement gym).
	MaxWalkSpeed = 600.f;
	MinAnalogWalkSpeed = 20.f;
	MaxAcceleration = 4000.f;   // reaches full run speed in ~0.15 s
	BrakingDecelerationWalking = 3000.f;
	GroundFriction = 10.f;
	BrakingDecelerationFalling = 1500.f;
	JumpZVelocity = 620.f;   // ~131 cm apex with GravityScale 1.5 (GDD 13: ~128 cm)
	AirControl = 0.45f;
	GravityScale = 1.5f;
	bOrientRotationToMovement = true;
	RotationRate = FRotator(0.f, 1080.f, 0.f);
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

	if (IsMovingOnGround())
	{
		LastWallNormal = FVector::ZeroVector;
	}

	// Leaving a custom mode for any reason clears its state.
	if (PreviousMovementMode == MOVE_Custom && MovementMode != MOVE_Custom)
	{
		PathPoints.Reset();
		PathCumulative.Reset();
	}
}

// ============================================================================ Traversal

FVector UVBCharacterMovementComponent::GetMoveDirection() const
{
	// Prefer the player's stick/WASD direction, then the current velocity, then where we face.
	const FVector Accel = FVector(GetCurrentAcceleration().X, GetCurrentAcceleration().Y, 0.f);
	if (Accel.SizeSquared() > 1.f)
	{
		return Accel.GetSafeNormal();
	}
	const FVector Vel = FVector(Velocity.X, Velocity.Y, 0.f);
	if (Vel.SizeSquared() > FMath::Square(50.f))
	{
		return Vel.GetSafeNormal();
	}
	return UpdatedComponent ? UpdatedComponent->GetForwardVector().GetSafeNormal2D() : FVector::ForwardVector;
}

bool UVBCharacterMovementComponent::FindLedgeAhead(const FVector& Direction, float MinHeight, float MaxHeight, float Reach, float ProbeHeight, FVBLedge& OutLedge) const
{
	if (!CharacterOwner || !UpdatedComponent)
	{
		return false;
	}
	VBLedgeDetection::FQuery Query;
	Query.Feet = UpdatedComponent->GetComponentLocation() - FVector::UpVector * CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	Query.Forward = Direction;
	Query.MinHeight = MinHeight;
	Query.MaxHeight = MaxHeight;
	Query.Reach = Reach;
	Query.WallProbeHeight = ProbeHeight;
	Query.MaxVaultDepth = MaxVaultDepth;
	return VBLedgeDetection::FindLedge(*CharacterOwner, Query, OutLedge, VBMovementCVars::DebugTraversal != 0);
}

bool UVBCharacterMovementComponent::TryGroundTraversal()
{
	if (!IsMovingOnGround() || bIsDodging)
	{
		return false;
	}

	FVBLedge Ledge;
	if (FindLedgeAhead(GetMoveDirection(), 35.f, MantleMaxHeight, 70.f, 30.f, Ledge))
	{
		if (Ledge.bThin && Ledge.Height <= VaultMaxHeight)
		{
			StartVault(Ledge);
			return true;
		}
		if (Ledge.bRoomOnTop)
		{
			StartMantle(Ledge, 0.25f + Ledge.Height / 450.f);
			return true;
		}
	}

	// Nothing to climb onto: a tall wall right in front is run up instead of jumping.
	return TryStartWallClimbFromGround();
}

void UVBCharacterMovementComponent::TryAutoVault()
{
	if (AutoVaultMinSpeed <= 0.f || bIsDodging || Velocity.SizeSquared2D() < FMath::Square(AutoVaultMinSpeed))
	{
		return;
	}
	// Only when the player is actively pushing forward into the obstacle.
	const FVector Accel = GetCurrentAcceleration().GetSafeNormal2D();
	const FVector Dir = Velocity.GetSafeNormal2D();
	if (FVector::DotProduct(Accel, Dir) < 0.7f)
	{
		return;
	}

	FVBLedge Ledge;
	if (FindLedgeAhead(Dir, 35.f, VaultMaxHeight, 25.f, 30.f, Ledge) && Ledge.bThin)
	{
		StartVault(Ledge);
	}
}

void UVBCharacterMovementComponent::TryAirGrab()
{
	if (GetWorldTime() < NoGrabUntil)
	{
		return;
	}
	// Grab while moving toward the wall: input or momentum must point at it.
	const FVector Dir = GetMoveDirection();
	const bool bPushing = GetCurrentAcceleration().SizeSquared2D() > 1.f || Velocity.SizeSquared2D() > FMath::Square(80.f);
	if (!bPushing)
	{
		return;
	}

	FVBLedge Ledge;
	if (FindLedgeAhead(Dir, 30.f, HangMaxHeight, 45.f, 100.f, Ledge))
	{
		if (Ledge.Height <= AirMantleMaxHeight && Ledge.bRoomOnTop)
		{
			StartMantle(Ledge, 0.3f);
			return;
		}
		if (Ledge.Height > AirMantleMaxHeight)
		{
			StartHang(Ledge);
			if (!IsFalling())
			{
				return;
			}
		}
	}

	TryStartWallRunInAir();
}

void UVBCharacterMovementComponent::UpdateCharacterStateBeforeMovement(float DeltaSeconds)
{
	Super::UpdateCharacterStateBeforeMovement(DeltaSeconds);

	if (!CharacterOwner || !CharacterOwner->IsLocallyControlled())
	{
		return;
	}
	if (IsFalling())
	{
		TryAirGrab();
	}
	else if (IsMovingOnGround())
	{
		TryAutoVault();
	}
}

FVector UVBCharacterMovementComponent::GetHangLocation(const FVBLedge& Ledge) const
{
	const float Radius = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleRadius();
	FVector Location = Ledge.WallPoint + Ledge.WallNormal * (Radius + 3.f);
	Location.Z = Ledge.TopPoint.Z - HangDrop;
	return Location;
}

float UVBCharacterMovementComponent::GetWallRunSide() const
{
	if (!IsWallRunning())
	{
		return 0.f;
	}
	// Right of the run direction (UE is left-handed: Up x Forward = Right).
	const FVector Right = FVector::CrossProduct(FVector::UpVector, WallRunDirection);
	return FVector::DotProduct(-WallNormal, Right) >= 0.f ? 1.f : -1.f;
}

float UVBCharacterMovementComponent::GetShimmyAmount() const
{
	if (!IsHanging() || !UpdatedComponent || ShimmySpeed <= 0.f)
	{
		return 0.f;
	}
	const FVector Right = UpdatedComponent->GetRightVector();
	return FMath::Clamp(FVector::DotProduct(Velocity, Right) / ShimmySpeed, -1.f, 1.f);
}

void UVBCharacterMovementComponent::StartVault(const FVBLedge& Ledge)
{
	UE_LOG(LogVaultborn, Log, TEXT("Traversal: vault (height %.0f cm)"), Ledge.Height);
	const float HalfHeight = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Start = UpdatedComponent->GetComponentLocation();
	const FVector OverEdge = FVector(Ledge.WallPoint.X, Ledge.WallPoint.Y, Ledge.TopPoint.Z + HalfHeight + 8.f);
	const FVector Land = Ledge.LandingPoint + FVector::UpVector * (HalfHeight + 2.f);
	const FVector OverFar = FVector(Land.X, Land.Y, OverEdge.Z) + Ledge.WallNormal * 30.f;

	const float ExitSpeed = FMath::Max(Velocity.Size2D(), 450.f);
	StartScriptedMove(EVBTraversalAction::Vault, { Start, OverEdge, OverFar, Land }, 0.42f, -Ledge.WallNormal, MOVE_Falling, -Ledge.WallNormal * ExitSpeed);
}

void UVBCharacterMovementComponent::StartMantle(const FVBLedge& Ledge, float Duration)
{
	UE_LOG(LogVaultborn, Log, TEXT("Traversal: climb onto (height %.0f cm)"), Ledge.Height);
	const float Radius = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleRadius();
	const float HalfHeight = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Start = UpdatedComponent->GetComponentLocation();
	const FVector AtWall = Ledge.WallPoint + Ledge.WallNormal * (Radius + 3.f);
	const FVector Up = FVector(AtWall.X, AtWall.Y, Ledge.TopPoint.Z + HalfHeight + 5.f);
	const FVector OnTop = FVector(Ledge.WallPoint.X, Ledge.WallPoint.Y, Ledge.TopPoint.Z + HalfHeight + 2.f) - Ledge.WallNormal * (Radius + 12.f);

	StartScriptedMove(EVBTraversalAction::Mantle, { Start, FVector(AtWall.X, AtWall.Y, Start.Z), Up, OnTop }, Duration, -Ledge.WallNormal, MOVE_Walking, FVector::ZeroVector);
}

void UVBCharacterMovementComponent::StartHang(const FVBLedge& Ledge)
{
	CurrentLedge = Ledge;
	const FVector HangLocation = GetHangLocation(Ledge);
	if (!VBLedgeDetection::CapsuleFits(*CharacterOwner, HangLocation))
	{
		return;
	}

	UE_LOG(LogVaultborn, Log, TEXT("Traversal: grab ledge (height %.0f cm above feet)"), Ledge.Height);
	// Short pull into the hang so it doesn't pop.
	StartScriptedMove(EVBTraversalAction::GrabLedge, { UpdatedComponent->GetComponentLocation(), HangLocation }, 0.12f, -Ledge.WallNormal, MOVE_Custom, FVector::ZeroVector);
	// MOVE_Custom as the end mode means "continue into Hang" (see PhysTraversal).
}

bool UVBCharacterMovementComponent::TryClimbUp()
{
	if (!IsHanging() || !CurrentLedge.bRoomOnTop)
	{
		return false;
	}
	const float Radius = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleRadius();
	const float HalfHeight = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Start = UpdatedComponent->GetComponentLocation();
	const FVector Up = FVector(Start.X, Start.Y, CurrentLedge.TopPoint.Z + HalfHeight + 5.f);
	const FVector OnTop = FVector(CurrentLedge.WallPoint.X, CurrentLedge.WallPoint.Y, CurrentLedge.TopPoint.Z + HalfHeight + 2.f)
		- CurrentLedge.WallNormal * (Radius + 12.f);

	UE_LOG(LogVaultborn, Log, TEXT("Traversal: climb up from hang"));
	StartScriptedMove(EVBTraversalAction::ClimbUp, { Start, Up, OnTop }, 0.5f, -CurrentLedge.WallNormal, MOVE_Walking, FVector::ZeroVector);
	return true;
}

void UVBCharacterMovementComponent::DropFromLedge()
{
	if (!IsHanging())
	{
		return;
	}
	NoGrabUntil = GetWorldTime() + RegrabDelay;
	Velocity = CurrentLedge.WallNormal * 80.f;   // ease off the wall
	SetMovementMode(MOVE_Falling);
}

void UVBCharacterMovementComponent::StartScriptedMove(EVBTraversalAction Action, TArray<FVector> Points, float Duration, const FVector& FaceDirection, EMovementMode EndMode, const FVector& ExitVelocity)
{
	TraversalAction = Action;
	PathPoints = MoveTemp(Points);
	PathCumulative.Reset();
	float Total = 0.f;
	PathCumulative.Add(0.f);
	for (int32 i = 1; i < PathPoints.Num(); ++i)
	{
		Total += FVector::Dist(PathPoints[i - 1], PathPoints[i]);
		PathCumulative.Add(Total);
	}
	PathDuration = FMath::Max(Duration, 0.05f);
	PathElapsed = 0.f;
	PathEndMode = EndMode;
	PathExitVelocity = ExitVelocity;
	PathFaceRotation = FaceDirection.GetSafeNormal2D().ToOrientationQuat();

	bIsDodging = false;
	Velocity = FVector::ZeroVector;
	SetMovementMode(MOVE_Custom, static_cast<uint8>(EVBCustomMovementMode::Traversal));
}

void UVBCharacterMovementComponent::PhysCustom(float DeltaTime, int32 Iterations)
{
	if (DeltaTime < MIN_TICK_TIME || !CharacterOwner)
	{
		return;
	}
	if (IsCustomMode(EVBCustomMovementMode::Traversal))
	{
		PhysTraversal(DeltaTime);
	}
	else if (IsCustomMode(EVBCustomMovementMode::Hang))
	{
		PhysHang(DeltaTime);
	}
	else if (IsCustomMode(EVBCustomMovementMode::WallRun))
	{
		PhysWallRun(DeltaTime);
	}
	else if (IsCustomMode(EVBCustomMovementMode::WallClimb))
	{
		PhysWallClimb(DeltaTime);
	}
	else
	{
		Super::PhysCustom(DeltaTime, Iterations);
	}
}

void UVBCharacterMovementComponent::PhysTraversal(float DeltaTime)
{
	if (PathPoints.Num() < 2)
	{
		SetMovementMode(MOVE_Falling);
		return;
	}

	PathElapsed += DeltaTime;
	const float Alpha = FMath::Clamp(PathElapsed / PathDuration, 0.f, 1.f);
	// Ease in/out along the whole path, measured by distance so each segment gets fair time.
	const float Target = FMath::InterpEaseInOut(0.f, PathCumulative.Last(), Alpha, 2.f);

	FVector NewLocation = PathPoints.Last();
	for (int32 i = 1; i < PathPoints.Num(); ++i)
	{
		if (Target <= PathCumulative[i])
		{
			const float SegLen = PathCumulative[i] - PathCumulative[i - 1];
			const float T = SegLen > KINDA_SMALL_NUMBER ? (Target - PathCumulative[i - 1]) / SegLen : 1.f;
			NewLocation = FMath::Lerp(PathPoints[i - 1], PathPoints[i], T);
			break;
		}
	}

	const FVector OldLocation = UpdatedComponent->GetComponentLocation();
	const FVector Delta = NewLocation - OldLocation;
	const FQuat NewRotation = FQuat::Slerp(UpdatedComponent->GetComponentQuat(), PathFaceRotation, FMath::Min(1.f, DeltaTime * 15.f));
	// No sweep: the path is validated before it starts (room checks), and sweeping would snag on the edge.
	MoveUpdatedComponent(Delta, NewRotation, false);
	Velocity = Delta / DeltaTime;

	if (Alpha >= 1.f)
	{
		UpdatedComponent->SetWorldRotation(PathFaceRotation);
		if (PathEndMode == MOVE_Custom)
		{
			Velocity = FVector::ZeroVector;
			SetMovementMode(MOVE_Custom, static_cast<uint8>(EVBCustomMovementMode::Hang));
		}
		else
		{
			Velocity = PathExitVelocity;
			SetMovementMode(PathEndMode);
		}
	}
}

void UVBCharacterMovementComponent::PhysHang(float DeltaTime)
{
	Velocity = FVector::ZeroVector;

	const FVector Right = FVector::CrossProduct(FVector::UpVector, -CurrentLedge.WallNormal);
	const float Input = FVector::DotProduct(GetCurrentAcceleration().GetSafeNormal2D(), Right);
	if (FMath::Abs(Input) < 0.3f)
	{
		return;
	}

	// Try to move sideways, then re-find the ledge there. No ledge (end of the edge) = no move.
	const FVector Current = UpdatedComponent->GetComponentLocation();
	const FVector Desired = Current + Right * FMath::Sign(Input) * ShimmySpeed * DeltaTime;
	const float HalfHeight = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();

	VBLedgeDetection::FQuery Query;
	Query.Feet = Desired - FVector::UpVector * HalfHeight;
	Query.Forward = -CurrentLedge.WallNormal;
	const float ExpectedHeight = HangDrop + HalfHeight;
	Query.MinHeight = ExpectedHeight - 30.f;
	Query.MaxHeight = ExpectedHeight + 30.f;
	Query.Reach = 25.f;
	Query.WallProbeHeight = ExpectedHeight - 25.f;
	Query.MaxVaultDepth = MaxVaultDepth;

	FVBLedge NewLedge;
	if (!VBLedgeDetection::FindLedge(*CharacterOwner, Query, NewLedge, VBMovementCVars::DebugTraversal != 0))
	{
		return;
	}
	const FVector NewLocation = GetHangLocation(NewLedge);
	if (!VBLedgeDetection::CapsuleFits(*CharacterOwner, NewLocation))
	{
		return;
	}

	CurrentLedge = NewLedge;
	const FVector Delta = NewLocation - Current;
	MoveUpdatedComponent(Delta, (-NewLedge.WallNormal).ToOrientationQuat(), false);
	Velocity = Delta / DeltaTime;
}

void UVBCharacterMovementComponent::PhysicsRotation(float DeltaTime)
{
	// Traversal and hang set the rotation themselves (face the wall).
	if (MovementMode == MOVE_Custom)
	{
		return;
	}
	Super::PhysicsRotation(DeltaTime);
}

// ============================================================================ Wall running

bool UVBCharacterMovementComponent::TraceWall(const FVector& Direction, float Distance, FHitResult& OutHit) const
{
	const UWorld* World = GetWorld();
	if (!World || !CharacterOwner)
	{
		return false;
	}
	const FVector Dir = Direction.GetSafeNormal2D();
	const float Radius = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleRadius();
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(VBWall), false, CharacterOwner);
	const FVector Center = UpdatedComponent->GetComponentLocation();

	// Chest first, then knees: a window or gap at one height should not end the run.
	for (const float Offset : { 30.f, -40.f })
	{
		const FVector Start = Center + FVector::UpVector * Offset;
		if (World->LineTraceSingleByChannel(OutHit, Start, Start + Dir * (Radius + Distance), ECC_Visibility, Params)
			&& FMath::Abs(OutHit.ImpactNormal.Z) < 0.3f)
		{
			if (VBMovementCVars::DebugTraversal != 0)
			{
				DrawDebugLine(World, Start, OutHit.ImpactPoint, FColor::Purple, false, 1.f);
			}
			return true;
		}
	}
	return false;
}

bool UVBCharacterMovementComponent::TryStartWallRunInAir()
{
	const FVector Vel2D = FVector(Velocity.X, Velocity.Y, 0.f);
	const float Speed = Vel2D.Size();
	if (Speed < 50.f || Velocity.Z < -350.f)
	{
		return false;
	}
	const FVector VelDir = Vel2D / Speed;
	const FVector Side = FVector::CrossProduct(FVector::UpVector, VelDir);

	for (const FVector& Dir : { VelDir, Side, -Side })
	{
		FHitResult Hit;
		if (!TraceWall(Dir, 45.f, Hit))
		{
			continue;
		}
		const FVector Normal = FVector(Hit.ImpactNormal.X, Hit.ImpactNormal.Y, 0.f).GetSafeNormal();
		if (!LastWallNormal.IsZero() && FVector::DotProduct(Normal, LastWallNormal) > 0.9f)
		{
			return false;   // same wall again: land (or wall-jump to another wall) first
		}
		// The player must not be steering away from the wall.
		const FVector Accel = GetCurrentAcceleration().GetSafeNormal2D();
		if (!Accel.IsNearlyZero() && FVector::DotProduct(Accel, -Normal) < -0.2f)
		{
			return false;
		}
		// The wall must be tall enough to run on (it continues above the head).
		FHitResult HeadHit;
		const FVector Head = UpdatedComponent->GetComponentLocation() + FVector::UpVector * 80.f;
		const FCollisionQueryParams Params(SCENE_QUERY_STAT(VBWallHead), false, CharacterOwner);
		const float Radius = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleRadius();
		if (!GetWorld()->LineTraceSingleByChannel(HeadHit, Head, Head - Normal * (Radius + 60.f), ECC_Visibility, Params))
		{
			continue;
		}

		const float HeadOn = FVector::DotProduct(VelDir, -Normal);
		if (HeadOn > 0.75f)
		{
			if (Velocity.Z > -100.f)
			{
				StartWallClimb(Hit);
				return true;
			}
			return false;
		}
		if (Speed >= WallRunMinEntrySpeed)
		{
			StartWallRun(Hit);
			return true;
		}
		return false;
	}
	return false;
}

bool UVBCharacterMovementComponent::TryStartWallClimbFromGround()
{
	FHitResult Hit;
	const FVector Dir = GetMoveDirection();
	if (!TraceWall(Dir, 55.f, Hit))
	{
		return false;
	}
	const FVector Normal = FVector(Hit.ImpactNormal.X, Hit.ImpactNormal.Y, 0.f).GetSafeNormal();
	if (FVector::DotProduct(Dir, -Normal) < 0.75f)
	{
		return false;   // not facing the wall: a normal jump (and maybe a wall run) instead
	}
	StartWallClimb(Hit);
	return true;
}

void UVBCharacterMovementComponent::StartWallRun(const FHitResult& WallHit)
{
	WallNormal = FVector(WallHit.ImpactNormal.X, WallHit.ImpactNormal.Y, 0.f).GetSafeNormal();
	const FVector Vel2D = FVector(Velocity.X, Velocity.Y, 0.f);
	WallRunDirection = (Vel2D - WallNormal * FVector::DotProduct(Vel2D, WallNormal)).GetSafeNormal();
	WallRunHorizontalSpeed = FMath::Max(WallRunSpeed, Vel2D.Size());
	LastWallNormal = WallNormal;
	WallMoveElapsed = 0.f;
	bIsDodging = false;

	const float StartUp = FMath::Max(Velocity.Z, WallRunUpSpeed);
	UE_LOG(LogVaultborn, Log, TEXT("Traversal: wall run (speed %.0f)"), WallRunHorizontalSpeed);
	SetMovementMode(MOVE_Custom, static_cast<uint8>(EVBCustomMovementMode::WallRun));
	Velocity = WallRunDirection * WallRunHorizontalSpeed + FVector::UpVector * StartUp;
}

void UVBCharacterMovementComponent::StartWallClimb(const FHitResult& WallHit)
{
	WallNormal = FVector(WallHit.ImpactNormal.X, WallHit.ImpactNormal.Y, 0.f).GetSafeNormal();
	LastWallNormal = WallNormal;
	WallMoveElapsed = 0.f;
	bIsDodging = false;

	UE_LOG(LogVaultborn, Log, TEXT("Traversal: run up wall"));
	SetMovementMode(MOVE_Custom, static_cast<uint8>(EVBCustomMovementMode::WallClimb));
	Velocity = FVector::UpVector * WallClimbSpeed;
}

void UVBCharacterMovementComponent::EndWallMove(const FVector& ExitVelocity)
{
	SetMovementMode(MOVE_Falling);
	Velocity = ExitVelocity;
}

bool UVBCharacterMovementComponent::TryWallJump()
{
	FVector Exit;
	if (IsWallRunning())
	{
		Exit = WallNormal * WallJumpOffSpeed + FVector::UpVector * WallJumpUpSpeed + WallRunDirection * WallRunHorizontalSpeed * 0.5f;
	}
	else if (IsWallClimbing())
	{
		Exit = WallNormal * WallJumpOffSpeed + FVector::UpVector * WallJumpUpSpeed;   // flip back off the wall
	}
	else
	{
		return false;
	}
	UE_LOG(LogVaultborn, Log, TEXT("Traversal: wall jump"));
	UpdatedComponent->SetWorldRotation(Exit.GetSafeNormal2D().ToOrientationQuat());
	EndWallMove(Exit);
	return true;
}

void UVBCharacterMovementComponent::PhysWallRun(float DeltaTime)
{
	WallMoveElapsed += DeltaTime;
	float UpSpeed = Velocity.Z + GetGravityZ() * WallRunGravityScale * DeltaTime;

	FHitResult WallHit;
	if (WallMoveElapsed > WallRunMaxTime || !TraceWall(-WallNormal, 40.f, WallHit))
	{
		// Out of time, or the wall ended: carry on through the air.
		EndWallMove(WallRunDirection * WallRunHorizontalSpeed * 0.9f + WallNormal * 120.f + FVector::UpVector * UpSpeed);
		return;
	}

	// Follow the wall (it may curve) and keep a constant small gap to it.
	WallNormal = FVector(WallHit.ImpactNormal.X, WallHit.ImpactNormal.Y, 0.f).GetSafeNormal();
	const FVector Along = WallRunDirection - WallNormal * FVector::DotProduct(WallRunDirection, WallNormal);
	WallRunDirection = Along.GetSafeNormal();

	const float Radius = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleRadius();
	const FVector Center = UpdatedComponent->GetComponentLocation();
	const float Gap = FVector::DotProduct(Center - WallHit.ImpactPoint, WallNormal) - (Radius + 2.f);
	const FVector Correction = -WallNormal * FMath::Clamp(Gap, -5.f, 5.f);

	const FVector Delta = (WallRunDirection * WallRunHorizontalSpeed + FVector::UpVector * UpSpeed) * DeltaTime + Correction;
	FHitResult MoveHit;
	SafeMoveUpdatedComponent(Delta, WallRunDirection.ToOrientationQuat(), true, MoveHit);
	if (MoveHit.IsValidBlockingHit())
	{
		if (MoveHit.ImpactNormal.Z > 0.7f)
		{
			Velocity = WallRunDirection * WallRunHorizontalSpeed;
			SetMovementMode(MOVE_Walking);   // ran down onto a floor
			return;
		}
		if (FVector::DotProduct(MoveHit.ImpactNormal, WallRunDirection) < -0.5f)
		{
			EndWallMove(WallNormal * 150.f);   // ran into something ahead
			return;
		}
		SlideAlongSurface(Delta, 1.f - MoveHit.Time, MoveHit.Normal, MoveHit, true);
	}
	Velocity = WallRunDirection * WallRunHorizontalSpeed + FVector::UpVector * UpSpeed;
}

void UVBCharacterMovementComponent::PhysWallClimb(float DeltaTime)
{
	WallMoveElapsed += DeltaTime;
	const float Alpha = WallMoveElapsed / FMath::Max(WallClimbTime, 0.05f);
	if (Alpha >= 1.f)
	{
		EndWallMove(WallNormal * 120.f);   // out of momentum: slide off
		return;
	}

	// A ledge in reach? Grab it (or climb straight on if it is low enough).
	FVBLedge Ledge;
	if (FindLedgeAhead(-WallNormal, 30.f, HangMaxHeight, 45.f, 100.f, Ledge))
	{
		if (Ledge.Height <= AirMantleMaxHeight && Ledge.bRoomOnTop)
		{
			StartMantle(Ledge, 0.3f);
			return;
		}
		if (Ledge.Height > AirMantleMaxHeight)
		{
			StartHang(Ledge);
			if (!IsWallClimbing())
			{
				return;
			}
		}
	}

	FHitResult WallHit;
	if (!TraceWall(-WallNormal, 40.f, WallHit))
	{
		EndWallMove(FVector::UpVector * Velocity.Z);
		return;
	}
	WallNormal = FVector(WallHit.ImpactNormal.X, WallHit.ImpactNormal.Y, 0.f).GetSafeNormal();

	const float UpSpeed = FMath::Lerp(WallClimbSpeed, 0.f, Alpha);
	const float Radius = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleRadius();
	const float Gap = FVector::DotProduct(UpdatedComponent->GetComponentLocation() - WallHit.ImpactPoint, WallNormal) - (Radius + 2.f);
	const FVector Delta = FVector::UpVector * UpSpeed * DeltaTime - WallNormal * FMath::Clamp(Gap, -5.f, 5.f);

	FHitResult MoveHit;
	SafeMoveUpdatedComponent(Delta, (-WallNormal).ToOrientationQuat(), true, MoveHit);
	if (MoveHit.IsValidBlockingHit() && MoveHit.ImpactNormal.Z < -0.5f)
	{
		EndWallMove(WallNormal * 120.f);   // bumped the head
		return;
	}
	Velocity = FVector::UpVector * UpSpeed;
}
