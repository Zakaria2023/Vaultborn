// Vaultborn - character movement: walk / run / sprint, ground dodge and traversal
// (vault, mantle, ledge hang, shimmy, climb up, drop) as custom movement modes.
// Later milestones add wall-run, balance and swing here.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Movement/VBTraversalTypes.h"
#include "VBCharacterMovementComponent.generated.h"

class UAnimMontage;
class UAnimSequenceBase;

UCLASS()
class VAULTBORN_API UVBCharacterMovementComponent : public UCharacterMovementComponent
{
	GENERATED_BODY()

public:
	UVBCharacterMovementComponent();

	/**
	 * Ground speed while sprinting (cm/s). Normal running (jog) speed is MaxWalkSpeed.
	 * The locomotion blend space places its sprint clip at this speed (Tools/Unreal/setup_locomotion.py
	 * reads it): change it, re-run that script, or the feet slide.
	 */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Movement", meta = (ClampMin = "0"))
	float SprintSpeed = 850.f;

	/** Ground speed while the walk key is held (cm/s). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Movement", meta = (ClampMin = "0"))
	float SlowWalkSpeed = 230.f;

	/** Acceleration on the ground (cm/s^2). From standing to full jog in MaxWalkSpeed / this seconds. In the air MaxAcceleration applies. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Movement", meta = (ClampMin = "1"))
	float GroundAcceleration = 2400.f;

	/** How fast the speed limit rises from jog to sprint (cm/s^2): the sprint builds up instead of snapping. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Movement", meta = (ClampMin = "1"))
	float SpeedLimitRiseRate = 700.f;

	/** How fast the speed limit falls back (sprint to jog, jog to slow walk) once the key is released (cm/s^2). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Movement", meta = (ClampMin = "1"))
	float SpeedLimitFallRate = 900.f;

	/** Current ground speed limit: moves smoothly between SlowWalkSpeed, MaxWalkSpeed and SprintSpeed. */
	UFUNCTION(BlueprintPure, Category = "Vaultborn|Movement")
	float GetGroundSpeedLimit() const { return GroundSpeedLimit > 0.f ? GroundSpeedLimit : MaxWalkSpeed; }
	void SetWantsToSprint(bool bInWants) { bWantsToSprint = bInWants; }
	bool WantsToSprint() const { return bWantsToSprint; }
	void SetWantsToSlowWalk(bool bInWants) { bWantsToSlowWalk = bInWants; }
	bool WantsToSlowWalk() const { return bWantsToSlowWalk; }
	/** The ground speed the held keys ask for: slow walk, jog or sprint (cm/s). */
	float GetWantedGroundSpeed() const { return bWantsToSlowWalk ? SlowWalkSpeed : (bWantsToSprint ? SprintSpeed : MaxWalkSpeed); }
	/**
	 * A recording has brought him up to this ground speed (a start, a turn on the run): the speed limit, which by
	 * itself only rises at SpeedLimitRiseRate, is lifted to it, never above what the held keys ask for. Without
	 * this he would be braked back to the limit the moment the recording lets go of him.
	 */
	void GrantGroundSpeed(float Speed) { GroundSpeedLimit = FMath::Max(GetGroundSpeedLimit(), FMath::Min(Speed, GetWantedGroundSpeed())); }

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

	/**
	 * A clip carries him over the ground (a start, a stop, a turn on the run, the landing roll): from now on he
	 * moves along Direction at Speed whatever the stick says, and the game does not turn him, until EndGroundCarry.
	 * It ends by itself when he leaves the ground or dodges. Call it again each frame as the clip goes on.
	 * bLocksActions: he can neither jump nor dodge meanwhile (the roll). Without it both still work.
	 */
	void SetGroundCarry(const FVector& Direction, float Speed, bool bLocksActions);
	void EndGroundCarry() { bCarried = false; }
	bool IsCarried() const { return bCarried; }
	bool IsCarryLocked() const { return bCarried && bCarryLocks; }

	/**
	 * How far he still goes if the stick is let go now at this ground speed (cm): the engine's own braking, frame
	 * by frame at FrameSeconds a frame. (It depends on the frame time: about 40 cm from a sprint at 200 frames a
	 * second, about 20 cm at 30.)
	 */
	float PredictStopDistance(float Speed, float FrameSeconds) const;

	/**
	 * Called in every frame just before the game moves him, with the frame's length: the stick's wish for this
	 * frame is known (GetCurrentAcceleration), he has not moved yet. For UVBLocomotionClipsComponent, which decides
	 * here whether a recording takes the capsule over; decided after the move, the game's own braking or turning
	 * has already had one frame.
	 */
	DECLARE_DELEGATE_OneParam(FVBPreMove, float);
	FVBPreMove OnPreMove;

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
	float HangDrop = 96.f;   // matches the Game Animation Sample hang pose (feet 192 cm below the top). Measured on Kael
	                         // 2026-12-27: his wrists are then 1 to 5 cm above the top, the palms on it

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float ShimmySpeed = 180.f;

	/** Running into a low, thin wall at least this fast vaults it automatically. 0 = never. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float AutoVaultMinSpeed = 350.f;

	/** After dropping from a ledge, no new grab for this long. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float RegrabDelay = 0.35f;

	/** While hanging, the mesh is pushed this far toward the wall so the hands reach the ledge
	 *  (the capsule itself must stay clear of the wall). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float HangMeshForwardOffset = 20.f;

	/** How much further out than that the body may hang where the wall beside the grip is not straight. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Traversal")
	float HangMaxBackOff = 16.f;

	/** How far the mesh reaches in toward the wall in the hang he is in (the offset above plus what the wall asked for). */
	float GetHangMeshOffset() const { return HangMeshForwardOffset + HangBackOff; }

	// ---------------------------------------------------------------- Traversal animations (D-015)
	// Unset entries fall back to the plain scripted paths (no animation).

	/** Name of the montage slot in the animation blueprint that traversal clips play on. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|TraversalAnim")
	FName TraversalSlotName = TEXT("DefaultSlot");

	/** Below this horizontal speed the standing version of a move is used. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|TraversalAnim")
	float RunningTraversalMinSpeed = 250.f;

	/** Climb-onto heights up to this use the ~1 m clips; higher ones use the ~2.5 m climb clips. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|TraversalAnim")
	float LowMantleMaxHeight = 150.f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|TraversalAnim")
	FVBTraversalAnim VaultRunAnim;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|TraversalAnim")
	FVBTraversalAnim VaultStandAnim;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|TraversalAnim")
	FVBTraversalAnim MantleRunAnim;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|TraversalAnim")
	FVBTraversalAnim MantleStandAnim;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|TraversalAnim")
	FVBTraversalAnim HighMantleRunAnim;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|TraversalAnim")
	FVBTraversalAnim HighMantleStandAnim;

	/** From the air into the hang. Its EndTime is the hang pose, which is held while hanging. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|TraversalAnim")
	FVBTraversalAnim LedgeGrabAnim;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|TraversalAnim")
	FVBTraversalAnim ClimbUpAnim;

	/** Run cycle played (not path-driven) while running up a wall; the character leans the body back so the feet are on the wall. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|TraversalAnim")
	FVBTraversalAnim WallClimbAnim;

	/**
	 * Run cycle looped during a wall run, so the legs keep running whatever the stick does.
	 * PlayRate is the rate at which the clip's stride covers WallRunSpeed; a faster wall run plays it faster.
	 */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|TraversalAnim")
	FVBTraversalAnim WallRunAnim;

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

	/** Where the clip of the move he is in stands (seconds into the recording), or -1 when none plays. For measuring. */
	float GetTraversalClipTime() const;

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
	virtual float GetMaxAcceleration() const override;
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
	bool FindHangLocation(const FVBLedge& Ledge, FVector& OutLocation, float& OutBackOff) const;
	float HangBackOff = 0.f;
	void StartScriptedMove(EVBTraversalAction Action, TArray<FVector> Points, float Duration, const FVector& FaceDirection, EMovementMode EndMode, const FVector& ExitVelocity);

	// Clip-driven traversal (D-015)
	struct FClipTarget
	{
		/** Horizontal distance from the capsule centre to the edge, along the move direction (cm). */
		float DistToEdge = 0.f;
		/** World Z of the top surface. */
		float TopZ = 0.f;
		/** For moves that go over and down (vault): world Z of the floor behind. Unset = stay on top. */
		TOptional<float> LandZ;
		/** Sweep the capsule once on top (stops at walls on the top surface). */
		bool bSweepOnTop = true;
	};
	/** Builds a path from Clip's root motion to fit Target and starts it with the clip playing. False if the clip can't be used. */
	bool StartClipMove(EVBTraversalAction Action, const FVBTraversalAnim& Clip, const FClipTarget& Target, const FVector& FaceDirection, EMovementMode EndMode);
	/** Root (forward, up) of Anim sampled at 60 Hz from time 0; cached per clip. */
	const TArray<FVector2f>* GetRootSamples(const UAnimSequenceBase* Anim);
	/** Starts Clip on the traversal slot from StartTime (RateScale multiplies Clip.PlayRate); returns false without an anim instance. */
	bool PlayTraversalClip(const FVBTraversalAnim& Clip, float StartTime, float BlendIn, float RateScale = 1.f, int32 LoopCount = 1);
	void StopTraversalClip(float BlendOut);
	void HoldHangPose();
	const FVBTraversalAnim& PickClip(const FVBTraversalAnim& Run, const FVBTraversalAnim& Stand) const;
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
	/** Clip-driven paths: points are evenly spaced in time (PathSampleDt apart) instead of eased by distance. */
	bool bPathTimed = false;
	float PathSampleDt = 1.f / 60.f;
	/** Points from this index on are swept (the part on top of the ledge). INDEX_NONE = never. */
	int32 PathSweepFromIndex = INDEX_NONE;

	TMap<const UAnimSequenceBase*, TArray<FVector2f>> RootSampleCache;   // keys are kept alive by the FVBTraversalAnim properties
	TWeakObjectPtr<UAnimMontage> ActiveTraversalMontage;

	float NoGrabUntil = 0.f;

	bool bWantsToSprint = false;
	bool bWantsToSlowWalk = false;
	/** See GetGroundSpeedLimit. 0 until the first update. */
	float GroundSpeedLimit = 0.f;
	void UpdateGroundSpeedLimit(float DeltaSeconds);

	bool bCarried = false;
	bool bCarryLocks = false;
	FVector CarryDirection = FVector::ForwardVector;
	float CarrySpeed = 0.f;

	bool bIsDodging = false;
	FVector DodgeDirection = FVector::ForwardVector;
	float DodgeStartTime = -1000.f;
	float LastDodgeEndTime = -1000.f;
};
