// Vaultborn - character movement: walk / run / sprint, ground dodge and traversal
// (vault, mantle, ledge hang, shimmy, climb up, drop) as custom movement modes.
// Later milestones add wall-run, balance and swing here.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Movement/VBTraversalTypes.h"
#include "VBCharacterMovementComponent.generated.h"

UCLASS()
class VAULTBORN_API UVBCharacterMovementComponent : public UCharacterMovementComponent
{
	GENERATED_BODY()

public:
	UVBCharacterMovementComponent();

	/** Ground speed while sprinting (cm/s). Normal running speed is MaxWalkSpeed. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Movement", meta = (ClampMin = "0"))
	float SprintSpeed = 950.f;

	/** Ground speed while the walk key is held (cm/s). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Movement", meta = (ClampMin = "0"))
	float SlowWalkSpeed = 230.f;

	void SetWantsToSprint(bool bInWants) { bWantsToSprint = bInWants; }
	void SetWantsToSlowWalk(bool bInWants) { bWantsToSlowWalk = bInWants; }

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Movement")
	bool IsSprinting() const;

	/** Starting speed of a dodge (cm/s). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Dodge", meta = (ClampMin = "0"))
	float DodgeSpeed = 1400.f;

	/** Speed at the end of the dodge, as a fraction of DodgeSpeed (the dash eases out). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Dodge", meta = (ClampMin = "0", ClampMax = "1"))
	float DodgeEndSpeedFraction = 0.4f;

	/** How long the dodge drives the character (seconds). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Dodge", meta = (ClampMin = "0.05"))
	float DodgeDuration = 0.3f;

	/** Pause after a dodge ends before the next one can start (seconds). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Dodge", meta = (ClampMin = "0"))
	float DodgeCooldown = 0.15f;

	/** Starts a ground dodge along Direction (flattened). Returns false if not allowed right now. */
	bool StartDodge(const FVector& Direction);

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Dodge")
	bool IsDodging() const { return bIsDodging; }

	bool CanDodge() const;

	// ---------------------------------------------------------------- Traversal tuning (cm, s)

	/** Highest obstacle Ren vaults over (it must also be thin, see MaxVaultDepth). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float VaultMaxHeight = 130.f;

	/** Deepest obstacle that counts as "thin" for a vault. Deeper ones are climbed onto instead. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float MaxVaultDepth = 110.f;

	/** Highest ledge Ren climbs onto straight from the ground when jump is pressed. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float MantleMaxHeight = 230.f;

	/** In the air, ledges from MinHeight to this height above the feet are grabbed and hung from. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float HangMaxHeight = 245.f;

	/** In the air, ledges lower than this above the feet are climbed onto directly instead of hung from. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float AirMantleMaxHeight = 120.f;

	/** While hanging, how far the capsule centre is below the ledge top. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float HangDrop = 105.f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float ShimmySpeed = 180.f;

	/** Running into a low, thin wall at least this fast vaults it automatically. 0 = never. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float AutoVaultMinSpeed = 350.f;

	/** After dropping from a ledge, no new grab for this long. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float RegrabDelay = 0.35f;

	// ---------------------------------------------------------------- Wall running

	/** Horizontal speed along the wall during a wall run (at least; faster entries keep their speed). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|WallRun")
	float WallRunSpeed = 700.f;

	/** Minimum horizontal speed needed to start a wall run. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|WallRun")
	float WallRunMinEntrySpeed = 300.f;

	/** Upward speed at the start of a wall run; gravity then bends it into an arc. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|WallRun")
	float WallRunUpSpeed = 380.f;

	/** Gravity multiplier while wall running (lower = longer, flatter run). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|WallRun")
	float WallRunGravityScale = 0.55f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|WallRun")
	float WallRunMaxTime = 1.1f;

	/** Starting upward speed of a run up a wall; it slows to zero over WallClimbTime. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|WallRun")
	float WallClimbSpeed = 720.f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|WallRun")
	float WallClimbTime = 0.6f;

	/** Wall jump: push away from the wall and up. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|WallRun")
	float WallJumpOffSpeed = 550.f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|WallRun")
	float WallJumpUpSpeed = 650.f;

	/** While wall running / climbing: jump off the wall. */
	bool TryWallJump();

	UFUNCTION(BlueprintPure, Category = "Vaultborn|WallRun")
	bool IsWallRunning() const { return IsCustomMode(EVBCustomMovementMode::WallRun); }

	UFUNCTION(BlueprintPure, Category = "Vaultborn|WallRun")
	bool IsWallClimbing() const { return IsCustomMode(EVBCustomMovementMode::WallClimb); }

	// ---------------------------------------------------------------- Traversal actions

	/** On the ground: vault a low thin obstacle or climb onto a ledge in front. False if none. */
	bool TryGroundTraversal();

	/** While hanging: climb up onto the ledge (if there is room). */
	bool TryClimbUp();

	/** While hanging: let go. */
	void DropFromLedge();

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Traversal")
	bool IsHanging() const { return IsCustomMode(EVBCustomMovementMode::Hang); }

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Traversal")
	bool IsTraversing() const { return IsCustomMode(EVBCustomMovementMode::Traversal); }

	bool IsCustomMode(EVBCustomMovementMode Mode) const
	{
		return MovementMode == MOVE_Custom && CustomMovementMode == static_cast<uint8>(Mode);
	}

	const FVBLedge& GetCurrentLedge() const { return CurrentLedge; }

	// ---------------------------------------------------------------- State for animation

	/** The scripted move in progress (None when not in Traversal mode). */
	UFUNCTION(BlueprintPure, Category = "Vaultborn|Traversal")
	EVBTraversalAction GetTraversalAction() const { return IsTraversing() ? TraversalAction : EVBTraversalAction::None; }

	/** 0..1 progress of the scripted move in progress. */
	UFUNCTION(BlueprintPure, Category = "Vaultborn|Traversal")
	float GetTraversalProgress() const { return IsTraversing() && PathDuration > 0.f ? FMath::Clamp(PathElapsed / PathDuration, 0.f, 1.f) : 0.f; }

	/** Length of the scripted move in progress (s); animation play rate is matched to it. */
	UFUNCTION(BlueprintPure, Category = "Vaultborn|Traversal")
	float GetTraversalDuration() const { return IsTraversing() ? PathDuration : 0.f; }

	/** While wall running: +1 = wall on the right, -1 = wall on the left, 0 = not wall running. */
	UFUNCTION(BlueprintPure, Category = "Vaultborn|WallRun")
	float GetWallRunSide() const;

	/** While hanging: -1..1 sideways shimmy speed (+ = to the character's right). */
	UFUNCTION(BlueprintPure, Category = "Vaultborn|Traversal")
	float GetShimmyAmount() const;

	virtual float GetMaxSpeed() const override;
	virtual void CalcVelocity(float DeltaTime, float Friction, bool bFluid, float BrakingDeceleration) override;

protected:
	virtual void OnMovementModeChanged(EMovementMode PreviousMovementMode, uint8 PreviousCustomMode) override;
	virtual void UpdateCharacterStateBeforeMovement(float DeltaSeconds) override;
	virtual void PhysCustom(float DeltaTime, int32 Iterations) override;
	virtual void PhysicsRotation(float DeltaTime) override;

private:
	void EndDodge();
	float GetWorldTime() const;

	// Traversal internals
	bool FindLedgeAhead(const FVector& Direction, float MinHeight, float MaxHeight, float Reach, float ProbeHeight, FVBLedge& OutLedge) const;
	FVector GetMoveDirection() const;
	void TryAirGrab();
	void TryAutoVault();
	void StartVault(const FVBLedge& Ledge);
	void StartMantle(const FVBLedge& Ledge, float Duration);
	void StartHang(const FVBLedge& Ledge);
	FVector GetHangLocation(const FVBLedge& Ledge) const;
	void StartScriptedMove(EVBTraversalAction Action, TArray<FVector> Points, float Duration, const FVector& FaceDirection, EMovementMode EndMode, const FVector& ExitVelocity);
	void PhysTraversal(float DeltaTime);
	void PhysHang(float DeltaTime);

	// Wall running internals
	bool TraceWall(const FVector& Direction, float Distance, FHitResult& OutHit) const;
	bool TryStartWallRunInAir();
	bool TryStartWallClimbFromGround();
	void StartWallRun(const FHitResult& WallHit);
	void StartWallClimb(const FHitResult& WallHit);
	void EndWallMove(const FVector& ExitVelocity);
	void PhysWallRun(float DeltaTime);
	void PhysWallClimb(float DeltaTime);

	FVector WallNormal = FVector::ZeroVector;
	FVector WallRunDirection = FVector::ZeroVector;
	float WallRunHorizontalSpeed = 0.f;
	float WallMoveElapsed = 0.f;
	/** The wall we last ran on; a new wall run needs a different wall until we land. */
	FVector LastWallNormal = FVector::ZeroVector;

	FVBLedge CurrentLedge;

	// Scripted move (vault / mantle / climb up)
	EVBTraversalAction TraversalAction = EVBTraversalAction::None;
	TArray<FVector> PathPoints;
	TArray<float> PathCumulative;
	float PathDuration = 0.f;
	float PathElapsed = 0.f;
	FQuat PathFaceRotation = FQuat::Identity;
	TEnumAsByte<EMovementMode> PathEndMode = MOVE_Walking;
	FVector PathExitVelocity = FVector::ZeroVector;

	float NoGrabUntil = 0.f;

	bool bWantsToSprint = false;
	bool bWantsToSlowWalk = false;

	bool bIsDodging = false;
	FVector DodgeDirection = FVector::ForwardVector;
	float DodgeStartTime = -1000.f;
	float LastDodgeEndTime = -1000.f;
};
