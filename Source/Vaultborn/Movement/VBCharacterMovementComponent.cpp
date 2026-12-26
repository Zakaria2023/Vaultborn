// Vaultborn - character movement.

#include "Movement/VBCharacterMovementComponent.h"

#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "DrawDebugHelpers.h"
#include "HAL/IConsoleManager.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimSequenceBase.h"
#include "Components/SkeletalMeshComponent.h"
#include "Movement/VBLedgeDetection.h"
#include "Vaultborn.h"

namespace VBMovementCVars
{
	static int32 DebugTraversal = 0;
	static FAutoConsoleVariableRef CVarDebugTraversal(
		TEXT("vb.Debug.Traversal"),
		DebugTraversal,
		TEXT("1 = draw the ledge-detection traces (green = hit, red = blocked/missing). 2 = also log, for every obstacle he runs at, why the running vault did or did not begin."),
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
		return GetGroundSpeedLimit();
	}
	if (MovementMode == MOVE_Falling)
	{
		// Keep the take-off speed: a sprint jump is not braked down to jog speed in the air.
		return FMath::Max(Super::GetMaxSpeed(), GetGroundSpeedLimit());
	}
	return Super::GetMaxSpeed();
}

float UVBCharacterMovementComponent::GetMaxAcceleration() const
{
	if (MovementMode == MOVE_Walking || MovementMode == MOVE_NavWalking)
	{
		return GroundAcceleration;
	}
	return Super::GetMaxAcceleration();
}

void UVBCharacterMovementComponent::UpdateGroundSpeedLimit(float DeltaSeconds)
{
	if (GroundSpeedLimit <= 0.f)
	{
		GroundSpeedLimit = MaxWalkSpeed;
	}
	if (!IsMovingOnGround())
	{
		return;   // keep the limit through jumps and traversal; it settles again on landing
	}
	const float Target = bWantsToSlowWalk ? SlowWalkSpeed : (bWantsToSprint ? SprintSpeed : MaxWalkSpeed);
	if (Target > GroundSpeedLimit)
	{
		// Build the sprint up from the speed we actually have: holding sprint while standing
		// still must not let the next step jump straight to full sprint.
		const float Base = FMath::Max(MaxWalkSpeed, FMath::Min(GroundSpeedLimit, Velocity.Size2D() + 50.f));
		GroundSpeedLimit = FMath::Min(Target, Base + SpeedLimitRiseRate * DeltaSeconds);
	}
	else
	{
		GroundSpeedLimit = FMath::FInterpConstantTo(GroundSpeedLimit, Target, DeltaSeconds, SpeedLimitFallRate);
	}
}

float UVBCharacterMovementComponent::GetWorldTime() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetTimeSeconds() : 0.f;
}

bool UVBCharacterMovementComponent::CanDodge() const
{
	return !bIsDodging
		&& !IsCarryLocked()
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
	bCarried = false;   // a dodge out of the last steps of a stop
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

	if (bCarried)
	{
		if (!IsMovingOnGround())
		{
			bCarried = false;   // rolled off an edge: he falls like anyone else
		}
		else
		{
			const float KeepZ = Velocity.Z;
			Velocity = CarryDirection * CarrySpeed;
			Velocity.Z = KeepZ;
			return;
		}
	}

	Super::CalcVelocity(DeltaTime, Friction, bFluid, BrakingDeceleration);
}

void UVBCharacterMovementComponent::SetGroundCarry(const FVector& Direction, float Speed, bool bLocksActions)
{
	const FVector Flat = FVector(Direction.X, Direction.Y, 0.f).GetSafeNormal();
	if (Flat.IsNearlyZero() || !IsMovingOnGround())
	{
		return;
	}
	bCarried = true;
	bCarryLocks = bLocksActions;
	CarryDirection = Flat;
	CarrySpeed = FMath::Max(Speed, 0.f);
}

float UVBCharacterMovementComponent::PredictStopDistance(float Speed, float FrameSeconds) const
{
	// UCharacterMovementComponent::ApplyVelocityBraking: in every frame, in sub-steps no longer than
	// BrakingSubStepTime, the speed drops by (friction * speed + braking deceleration) * step, until it is under
	// 10 cm/s; then the capsule moves for the frame with the speed it has left.
	const float Friction = FMath::Max(0.f, (bUseSeparateBrakingFriction ? BrakingFriction : GroundFriction) * BrakingFrictionFactor);
	const float Decel = FMath::Max(0.f, BrakingDecelerationWalking);
	if (Friction <= 0.f && Decel <= 0.f)
	{
		return BIG_NUMBER;
	}
	const float MaxStep = FMath::Clamp(BrakingSubStepTime, 1.f / 75.f, 1.f / 33.f);
	const float Frame = FMath::Clamp(FrameSeconds, 0.002f, 0.1f);
	float Distance = 0.f;
	for (int32 i = 0; i < 2000 && Speed > 10.f; ++i)
	{
		float Remaining = Frame;
		while (Remaining >= 0.0001f && Speed > 0.f)
		{
			const float Step = (Remaining > MaxStep && Friction > 0.f) ? FMath::Min(MaxStep, Remaining * 0.5f) : Remaining;
			Remaining -= Step;
			Speed = FMath::Max(Speed - (Friction * Speed + Decel) * Step, 0.f);
		}
		if (Speed <= 10.f)
		{
			break;
		}
		Distance += Speed * Frame;
	}
	return Distance;
}

void UVBCharacterMovementComponent::OnMovementModeChanged(EMovementMode PreviousMovementMode, uint8 PreviousCustomMode)
{
	Super::OnMovementModeChanged(PreviousMovementMode, PreviousCustomMode);

	if (!IsMovingOnGround())
	{
		EndDodge();
		bCarried = false;
	}

	if (IsMovingOnGround())
	{
		LastWallNormal = FVector::ZeroVector;
	}

	// Leaving a custom mode for any reason clears its state and blends its clip out.
	if (PreviousMovementMode == MOVE_Custom && MovementMode != MOVE_Custom)
	{
		PathPoints.Reset();
		PathCumulative.Reset();
		StopTraversalClip(0.2f);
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
	const bool bFound = FindLedgeAhead(Dir, 35.f, VaultMaxHeight, 25.f, 30.f, Ledge);
	if (VBMovementCVars::DebugTraversal >= 2)
	{
		FHitResult Hit;
		const FCollisionQueryParams Params(SCENE_QUERY_STAT(VBAutoVaultDebug), false, CharacterOwner);
		const FVector Start = UpdatedComponent->GetComponentLocation() - FVector(0.f, 0.f, 60.f);
		if (GetWorld()->LineTraceSingleByChannel(Hit, Start, Start + Dir * 140.f, ECC_Visibility, Params))
		{
			UE_LOG(LogVaultborn, Display, TEXT("AutoVault: wall %.0f cm ahead, speed %.0f: found %d (fail step %d), thin %d, height %.0f, room %d; %s"),
				Hit.Distance, Velocity.Size2D(), bFound ? 1 : 0, VBLedgeDetection::GLastFail, Ledge.bThin ? 1 : 0, Ledge.Height, Ledge.bRoomOnTop ? 1 : 0, *VBLedgeDetection::GLastFailText);
		}
	}
	if (bFound && Ledge.bThin)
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

	UpdateGroundSpeedLimit(DeltaSeconds);
	OnPreMove.ExecuteIfBound(DeltaSeconds);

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

bool UVBCharacterMovementComponent::FindHangLocation(const FVBLedge& Ledge, FVector& OutLocation, float& OutBackOff) const
{
	// A broken edge is rarely straight: where the wall beside the grip stands a little forward, the body hangs that
	// much further out (the mesh reaches in by the same amount, so the hands stay on the edge).
	const FVector Ideal = GetHangLocation(Ledge);
	for (OutBackOff = 0.f; OutBackOff <= HangMaxBackOff + 0.01f; OutBackOff += 4.f)
	{
		OutLocation = Ideal + Ledge.WallNormal * OutBackOff;
		if (VBLedgeDetection::CapsuleFits(*CharacterOwner, OutLocation))
		{
			return true;
		}
	}
	return false;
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

const FVBTraversalAnim& UVBCharacterMovementComponent::PickClip(const FVBTraversalAnim& Run, const FVBTraversalAnim& Stand) const
{
	const bool bRunning = Velocity.Size2D() >= RunningTraversalMinSpeed;
	const FVBTraversalAnim& Preferred = bRunning ? Run : Stand;
	const FVBTraversalAnim& Other = bRunning ? Stand : Run;
	return Preferred.IsSet() ? Preferred : Other;
}

void UVBCharacterMovementComponent::StartVault(const FVBLedge& Ledge)
{
	UE_LOG(LogVaultborn, Log, TEXT("Traversal: vault (height %.0f cm)"), Ledge.Height);
	const FVector Start = UpdatedComponent->GetComponentLocation();
	const FVector Forward = -Ledge.WallNormal;

	FClipTarget Target;
	Target.DistToEdge = FMath::Max(0.f, FVector::DotProduct(Ledge.WallPoint - Start, Forward));
	Target.TopZ = Ledge.TopPoint.Z;
	Target.LandZ = Ledge.LandingPoint.Z;
	Target.bSweepOnTop = false;   // over a thin wall: sweeping would snag on its far edge
	if (StartClipMove(EVBTraversalAction::Vault, PickClip(VaultRunAnim, VaultStandAnim), Target, Forward, MOVE_Falling))
	{
		return;
	}

	// Fallback without an animation: a hand-made path.
	const float HalfHeight = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector OverEdge = FVector(Ledge.WallPoint.X, Ledge.WallPoint.Y, Ledge.TopPoint.Z + HalfHeight + 8.f);
	const FVector Land = Ledge.LandingPoint + FVector::UpVector * (HalfHeight + 2.f);
	const FVector OverFar = FVector(Land.X, Land.Y, OverEdge.Z) + Ledge.WallNormal * 30.f;
	const float ExitSpeed = FMath::Max(Velocity.Size2D(), 450.f);
	StartScriptedMove(EVBTraversalAction::Vault, { Start, OverEdge, OverFar, Land }, 0.42f, Forward, MOVE_Falling, Forward * ExitSpeed);
}

void UVBCharacterMovementComponent::StartMantle(const FVBLedge& Ledge, float Duration)
{
	UE_LOG(LogVaultborn, Log, TEXT("Traversal: climb onto (height %.0f cm)"), Ledge.Height);
	const FVector Start = UpdatedComponent->GetComponentLocation();
	const FVector Forward = -Ledge.WallNormal;

	FClipTarget Target;
	Target.DistToEdge = FMath::Max(0.f, FVector::DotProduct(Ledge.WallPoint - Start, Forward));
	Target.TopZ = Ledge.TopPoint.Z;
	const FVBTraversalAnim& Clip = Ledge.Height <= LowMantleMaxHeight
		? PickClip(MantleRunAnim, MantleStandAnim)
		: PickClip(HighMantleRunAnim, HighMantleStandAnim);
	if (StartClipMove(EVBTraversalAction::Mantle, Clip, Target, Forward, MOVE_Walking))
	{
		return;
	}

	const float Radius = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleRadius();
	const float HalfHeight = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector AtWall = Ledge.WallPoint + Ledge.WallNormal * (Radius + 3.f);
	const FVector Up = FVector(AtWall.X, AtWall.Y, Ledge.TopPoint.Z + HalfHeight + 5.f);
	const FVector OnTop = FVector(Ledge.WallPoint.X, Ledge.WallPoint.Y, Ledge.TopPoint.Z + HalfHeight + 2.f) - Ledge.WallNormal * (Radius + 12.f);
	StartScriptedMove(EVBTraversalAction::Mantle, { Start, FVector(AtWall.X, AtWall.Y, Start.Z), Up, OnTop }, Duration, Forward, MOVE_Walking, FVector::ZeroVector);
}

void UVBCharacterMovementComponent::StartHang(const FVBLedge& Ledge)
{
	FVector HangLocation;
	float BackOff = 0.f;
	if (!FindHangLocation(Ledge, HangLocation, BackOff))
	{
		return;
	}
	CurrentLedge = Ledge;
	HangBackOff = BackOff;

	UE_LOG(LogVaultborn, Log, TEXT("Traversal: grab ledge (height %.0f cm above feet; the body hangs %.0f cm further out than on a straight wall)"), Ledge.Height, BackOff);
	// Short pull into the hang so it doesn't pop. The catch clip is started so it reaches its
	// hang pose (LedgeGrabAnim.EndTime) when the pull ends; the pose is then held (HoldHangPose).
	const float PullTime = 0.12f;
	StartScriptedMove(EVBTraversalAction::GrabLedge, { UpdatedComponent->GetComponentLocation(), HangLocation }, PullTime, -Ledge.WallNormal, MOVE_Custom, FVector::ZeroVector);
	// MOVE_Custom as the end mode means "continue into Hang" (see PhysTraversal).
	if (LedgeGrabAnim.IsSet())
	{
		const float StartTime = FMath::Max(LedgeGrabAnim.EarliestStart, LedgeGrabAnim.EndTime - PullTime * LedgeGrabAnim.PlayRate);
		PlayTraversalClip(LedgeGrabAnim, StartTime, 0.08f);
	}
}

bool UVBCharacterMovementComponent::TryClimbUp()
{
	if (!IsHanging() || !CurrentLedge.bRoomOnTop)
	{
		return false;
	}
	const float Radius = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleRadius();
	UE_LOG(LogVaultborn, Log, TEXT("Traversal: climb up from hang"));

	FClipTarget Target;
	// The mesh hangs HangMeshForwardOffset closer to the wall than the capsule; the capsule closes
	// that gap during the climb while the character blends the mesh offset back to zero.
	Target.DistToEdge = FMath::Max(0.f, Radius + 3.f - HangMeshForwardOffset);
	Target.TopZ = CurrentLedge.TopPoint.Z;
	if (StartClipMove(EVBTraversalAction::ClimbUp, ClimbUpAnim, Target, -CurrentLedge.WallNormal, MOVE_Walking))
	{
		return true;
	}

	const float HalfHeight = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Start = UpdatedComponent->GetComponentLocation();
	const FVector Up = FVector(Start.X, Start.Y, CurrentLedge.TopPoint.Z + HalfHeight + 5.f);
	const FVector OnTop = FVector(CurrentLedge.WallPoint.X, CurrentLedge.WallPoint.Y, CurrentLedge.TopPoint.Z + HalfHeight + 2.f)
		- CurrentLedge.WallNormal * (Radius + 12.f);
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
	bPathTimed = false;
	PathSweepFromIndex = INDEX_NONE;
	PathDuration = FMath::Max(Duration, 0.05f);
	PathElapsed = 0.f;
	PathEndMode = EndMode;
	PathExitVelocity = ExitVelocity;
	PathFaceRotation = FaceDirection.GetSafeNormal2D().ToOrientationQuat();

	bIsDodging = false;
	Velocity = FVector::ZeroVector;
	SetMovementMode(MOVE_Custom, static_cast<uint8>(EVBCustomMovementMode::Traversal));
}

// ---------------------------------------------------------------------------- Clip-driven traversal (D-015)

const TArray<FVector2f>* UVBCharacterMovementComponent::GetRootSamples(const UAnimSequenceBase* Anim)
{
	if (!Anim)
	{
		return nullptr;
	}
	if (const TArray<FVector2f>* Found = RootSampleCache.Find(Anim))
	{
		return Found;
	}
	TArray<FVector2f>& Samples = RootSampleCache.Add(Anim);
	const int32 Count = FMath::FloorToInt32(Anim->GetPlayLength() * 60.f) + 1;
	Samples.Reserve(Count);
	for (int32 i = 0; i < Count; ++i)
	{
		const FTransform Root = Anim->ExtractRootTrackTransform(FAnimExtractContext(double(i) / 60.0), nullptr);
		// Mannequin clips face +Y. The mesh is turned -90 degrees, so +Y is the character's forward.
		Samples.Add(FVector2f(Root.GetTranslation().Y, Root.GetTranslation().Z));
	}
	return &Samples;
}

bool UVBCharacterMovementComponent::StartClipMove(EVBTraversalAction Action, const FVBTraversalAnim& Clip, const FClipTarget& Target, const FVector& FaceDirection, EMovementMode EndMode)
{
	if (!Clip.IsSet() || !CharacterOwner || !UpdatedComponent)
	{
		return false;
	}
	const TArray<FVector2f>* SamplesPtr = GetRootSamples(Clip.Anim);
	if (!SamplesPtr || SamplesPtr->Num() < 3)
	{
		return false;
	}
	const TArray<FVector2f>& S = *SamplesPtr;
	constexpr float SampleRate = 60.f;
	const int32 Last = FMath::Min(S.Num() - 1, FMath::FloorToInt32(Clip.EndTime * SampleRate));
	const int32 First = FMath::Clamp(FMath::RoundToInt32(Clip.EarliestStart * SampleRate), 0, Last - 1);
	const int32 LatestFirst = FMath::Clamp(FMath::RoundToInt32(Clip.LatestStart * SampleRate), First, Last - 1);

	// The clip's highest point, and the first moment it gets (almost) there: "arriving on the edge".
	float ClipTop = S[First].Y;
	for (int32 i = First; i <= Last; ++i)
	{
		ClipTop = FMath::Max(ClipTop, S[i].Y);
	}
	const float Threshold = ClipTop - FMath::Max(2.f, 0.03f * (ClipTop - S[First].Y));
	int32 TopIndex = INDEX_NONE;
	for (int32 i = First; i <= Last; ++i)
	{
		if (S[i].Y >= Threshold)
		{
			TopIndex = i;
			break;
		}
	}
	if (TopIndex == INDEX_NONE || TopIndex <= First)
	{
		return false;
	}
	const float EdgeFwd = S[TopIndex].X;

	// Start where the clip's distance to the edge best matches ours (a cheap "pose search").
	int32 StartIndex = First;
	float BestError = TNumericLimits<float>::Max();
	for (int32 i = First; i <= FMath::Min(LatestFirst, TopIndex - 1); ++i)
	{
		const float Error = FMath::Abs((EdgeFwd - S[i].X) - Target.DistToEdge);
		if (Error < BestError)
		{
			BestError = Error;
			StartIndex = i;
		}
	}

	const FVector Start = UpdatedComponent->GetComponentLocation();
	const float HalfHeight = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const float FeetZ = Start.Z - HalfHeight;
	const FVector Forward = FaceDirection.GetSafeNormal2D();
	constexpr float Clearance = 2.f;   // keep the capsule just above surfaces

	// Stretch the rising part so the clip arrives exactly on our edge.
	const float ClipRise = ClipTop - S[StartIndex].Y;
	const float ScaleUp = ClipRise > 1.f ? FMath::Clamp((Target.TopZ + Clearance - FeetZ) / ClipRise, 0.2f, 4.f) : 1.f;
	const float ClipDist = EdgeFwd - S[StartIndex].X;
	const bool bScaleForward = ClipDist > 10.f;   // clips that climb straight up move forward over time instead
	const float ScaleForward = bScaleForward ? FMath::Clamp(Target.DistToEdge / ClipDist, 0.3f, 3.f) : 1.f;

	TArray<FVector> Points;
	Points.Reserve(Last - StartIndex + 1);
	int32 SweepFrom = INDEX_NONE;
	for (int32 i = StartIndex; i <= Last; ++i)
	{
		float Along = 0.f;
		float Z = 0.f;
		bool bLanded = false;
		if (i <= TopIndex)
		{
			Along = bScaleForward
				? (S[i].X - S[StartIndex].X) * ScaleForward
				: Target.DistToEdge * float(i - StartIndex) / float(TopIndex - StartIndex);
			Z = FeetZ + (S[i].Y - S[StartIndex].Y) * ScaleUp;
		}
		else
		{
			// On and past the edge: the clip's own motion, unscaled.
			Along = Target.DistToEdge + (S[i].X - EdgeFwd);
			Z = Target.TopZ + Clearance + (S[i].Y - ClipTop);
			if (Target.LandZ.IsSet())
			{
				if (Z <= Target.LandZ.GetValue() + Clearance)
				{
					Z = Target.LandZ.GetValue() + Clearance;
					bLanded = true;
				}
			}
			else
			{
				Z = FMath::Max(Z, Target.TopZ + Clearance);
			}
			if (Target.bSweepOnTop && SweepFrom == INDEX_NONE)
			{
				SweepFrom = Points.Num();
			}
		}
		Points.Add(FVector(Start.X, Start.Y, 0.f) + Forward * Along + FVector(0.f, 0.f, Z + HalfHeight));
		if (bLanded)
		{
			break;
		}
	}
	if (Points.Num() < 2)
	{
		return false;
	}

	const float Dt = 1.f / (SampleRate * Clip.PlayRate);
	FVector ExitVelocity = (Points.Last() - Points[Points.Num() - 2]) / Dt;
	if (EndMode == MOVE_Walking)
	{
		ExitVelocity.Z = 0.f;
	}

	const float StartTime = StartIndex / SampleRate;
	PlayTraversalClip(Clip, StartTime, 0.12f);   // without an anim instance the move still happens

	TraversalAction = Action;
	PathPoints = MoveTemp(Points);
	PathCumulative.Reset();
	bPathTimed = true;
	PathSampleDt = Dt;
	PathSweepFromIndex = SweepFrom;
	PathDuration = Dt * (PathPoints.Num() - 1);
	PathElapsed = 0.f;
	PathEndMode = EndMode;
	PathExitVelocity = ExitVelocity;
	PathFaceRotation = Forward.ToOrientationQuat();
	bIsDodging = false;
	Velocity = FVector::ZeroVector;
	SetMovementMode(MOVE_Custom, static_cast<uint8>(EVBCustomMovementMode::Traversal));

	UE_LOG(LogVaultborn, Log, TEXT("Traversal: clip %s %.2f-%.2f s (%.2f s), scale fwd %.2f up %.2f"),
		*GetNameSafe(Clip.Anim), StartTime, StartTime + (PathPoints.Num() - 1) / SampleRate, PathDuration, ScaleForward, ScaleUp);
	return true;
}

bool UVBCharacterMovementComponent::PlayTraversalClip(const FVBTraversalAnim& Clip, float StartTime, float BlendIn, float RateScale, int32 LoopCount)
{
	UAnimInstance* AnimInstance = CharacterOwner && CharacterOwner->GetMesh() ? CharacterOwner->GetMesh()->GetAnimInstance() : nullptr;
	if (!AnimInstance || !Clip.Anim)
	{
		return false;
	}
	UAnimMontage* Montage = AnimInstance->PlaySlotAnimationAsDynamicMontage(Clip.Anim, TraversalSlotName, BlendIn, 0.25f, Clip.PlayRate * RateScale, LoopCount, -1.f, StartTime);
	ActiveTraversalMontage = Montage;
	if (!Montage)
	{
		UE_LOG(LogVaultborn, Warning, TEXT("Traversal: could not play %s on slot %s"), *GetNameSafe(Clip.Anim), *TraversalSlotName.ToString());
	}
	return Montage != nullptr;
}

void UVBCharacterMovementComponent::StopTraversalClip(float BlendOut)
{
	UAnimMontage* Montage = ActiveTraversalMontage.Get();
	ActiveTraversalMontage.Reset();
	UAnimInstance* AnimInstance = CharacterOwner && CharacterOwner->GetMesh() ? CharacterOwner->GetMesh()->GetAnimInstance() : nullptr;
	if (Montage && AnimInstance && AnimInstance->Montage_IsActive(Montage))
	{
		AnimInstance->Montage_Stop(BlendOut, Montage);
	}
}

float UVBCharacterMovementComponent::GetTraversalClipTime() const
{
	UAnimMontage* Montage = ActiveTraversalMontage.Get();
	const UAnimInstance* AnimInstance = CharacterOwner && CharacterOwner->GetMesh() ? CharacterOwner->GetMesh()->GetAnimInstance() : nullptr;
	return Montage && AnimInstance && AnimInstance->Montage_IsActive(Montage) ? AnimInstance->Montage_GetPosition(Montage) : -1.f;
}

void UVBCharacterMovementComponent::HoldHangPose()
{
	UAnimMontage* Montage = ActiveTraversalMontage.Get();
	UAnimInstance* AnimInstance = CharacterOwner && CharacterOwner->GetMesh() ? CharacterOwner->GetMesh()->GetAnimInstance() : nullptr;
	if (Montage && AnimInstance && AnimInstance->Montage_IsPlaying(Montage)
		&& AnimInstance->Montage_GetPosition(Montage) >= LedgeGrabAnim.EndTime)
	{
		AnimInstance->Montage_Pause(Montage);
	}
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
		StopTraversalClip(0.2f);
		SetMovementMode(MOVE_Falling);
		return;
	}

	PathElapsed += DeltaTime;
	FVector NewLocation = PathPoints.Last();
	bool bDone = false;
	bool bSweep = false;
	if (bPathTimed)
	{
		// Clip-driven: one point per clip sample, evenly spaced in time.
		const float Index = PathElapsed / PathSampleDt;
		const int32 LastIndex = PathPoints.Num() - 1;
		const int32 I0 = FMath::Min(FMath::FloorToInt32(Index), LastIndex);
		const int32 I1 = FMath::Min(I0 + 1, LastIndex);
		NewLocation = FMath::Lerp(PathPoints[I0], PathPoints[I1], FMath::Clamp(Index - I0, 0.f, 1.f));
		bDone = I0 >= LastIndex;
		bSweep = PathSweepFromIndex != INDEX_NONE && I0 >= PathSweepFromIndex;
	}
	else
	{
		const float Alpha = FMath::Clamp(PathElapsed / PathDuration, 0.f, 1.f);
		// Ease in/out along the whole path, measured by distance so each segment gets fair time.
		const float Target = FMath::InterpEaseInOut(0.f, PathCumulative.Last(), Alpha, 2.f);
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
		bDone = Alpha >= 1.f;
	}

	const FVector OldLocation = UpdatedComponent->GetComponentLocation();
	const FVector Delta = NewLocation - OldLocation;
	const FQuat NewRotation = FQuat::Slerp(UpdatedComponent->GetComponentQuat(), PathFaceRotation, FMath::Min(1.f, DeltaTime * 15.f));
	if (bSweep)
	{
		// On top of the ledge: sweep, and stop early if something stands in the way.
		FHitResult Hit;
		SafeMoveUpdatedComponent(Delta, NewRotation, true, Hit);
		if (Hit.IsValidBlockingHit() && Hit.ImpactNormal.Z < GetWalkableFloorZ())
		{
			UpdatedComponent->SetWorldRotation(PathFaceRotation);
			Velocity = FVector::ZeroVector;
			StopTraversalClip(0.25f);
			SetMovementMode(MOVE_Walking);
			return;
		}
	}
	else
	{
		// No sweep: the path is validated before it starts (room checks), and sweeping would snag on the edge.
		MoveUpdatedComponent(Delta, NewRotation, false);
	}
	Velocity = (UpdatedComponent->GetComponentLocation() - OldLocation) / DeltaTime;

	if (bDone)
	{
		UpdatedComponent->SetWorldRotation(PathFaceRotation);
		if (PathEndMode == MOVE_Custom)
		{
			Velocity = FVector::ZeroVector;
			SetMovementMode(MOVE_Custom, static_cast<uint8>(EVBCustomMovementMode::Hang));
		}
		else
		{
			StopTraversalClip(0.25f);
			Velocity = PathExitVelocity;
			SetMovementMode(PathEndMode);
		}
	}
}

void UVBCharacterMovementComponent::PhysHang(float DeltaTime)
{
	Velocity = FVector::ZeroVector;
	HoldHangPose();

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
	FVector NewLocation;
	float NewBackOff = 0.f;
	if (!FindHangLocation(NewLedge, NewLocation, NewBackOff))
	{
		return;
	}

	CurrentLedge = NewLedge;
	HangBackOff = NewBackOff;
	const FVector Delta = NewLocation - Current;
	MoveUpdatedComponent(Delta, (-NewLedge.WallNormal).ToOrientationQuat(), false);
	Velocity = Delta / DeltaTime;
}

void UVBCharacterMovementComponent::PhysicsRotation(float DeltaTime)
{
	// Traversal and hang set the rotation themselves (face the wall). A clip that carries him keeps him facing its way.
	if (MovementMode == MOVE_Custom || bCarried)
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

	// The run cycle, stride matched to the speed along the wall. Enough loops to outlast the longest wall run;
	// leaving the wall run (OnMovementModeChanged) blends it out.
	if (WallRunAnim.Anim)
	{
		const float RateScale = WallRunHorizontalSpeed / FMath::Max(WallRunSpeed, 1.f);
		const float ClipLength = FMath::Max(WallRunAnim.Anim->GetPlayLength(), 0.1f);
		const int32 Loops = FMath::CeilToInt(WallRunMaxTime * WallRunAnim.PlayRate * RateScale / ClipLength) + 1;
		PlayTraversalClip(WallRunAnim, WallRunAnim.EarliestStart, 0.1f, RateScale, Loops);
	}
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
	if (WallClimbAnim.IsSet())
	{
		PlayTraversalClip(WallClimbAnim, WallClimbAnim.EarliestStart, 0.1f);
	}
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
	// The wall is looked for further out than a wall run may begin (45 cm): a run that began at the limit must not
	// end in the same frame; the correction below then draws him in to the wall.
	if (WallMoveElapsed > WallRunMaxTime || !TraceWall(-WallNormal, 60.f, WallHit))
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
