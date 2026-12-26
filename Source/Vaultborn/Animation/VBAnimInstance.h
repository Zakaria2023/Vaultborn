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
// This class also lays these over the finished animation (FVBAnimInstanceProxy): the weapon hand's fingers closed
// around the grip, the free hand resting on the put-away weapon, his breathing, his feet held to the ground (a
// standing foot stays where it stands, the legs reach the ground under them, the hips give), and the hand-over
// from a clip to the ground loops (the change of pose fades, the two are never mixed).

#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "Movement/VBTraversalTypes.h"
#include "Weapons/VBWeaponDefinition.h"
#include "VBAnimInstance.generated.h"

class AVBCharacter;
class UAnimSequence;
class UVBCharacterMovementComponent;
struct FAnimNode_AssetPlayerBase;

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
 *  - turns the finger bones of the weapon hand toward the weapon's grip pose,
 *  - while the weapon is put away, bends the free arm so that its hand lies on the weapon (the scabbard), and
 *  - lifts his chest and shoulders with his breath (no clip holds that: it goes on under every clip, slow at
 *    rest, fast and deep after a sprint).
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

	/** How far he has breathed in, times how deep he breathes: 0 = out, 1 = a full quiet breath, more when spent. */
	float Breath = 0.f;

	// ---------------------------------------------------------------- The feet on the ground (see LayFeet)

	/** One foot's hold on the ground. Kept from one evaluation to the next. */
	struct FFoot
	{
		bool bLocked = false;
		bool bHasBefore = false;
		FVector LockBall = FVector::ZeroVector;     // world: where the ball of the foot is held
		FVector Pull = FVector::ZeroVector;         // world, level: how far the foot is moved from where the clip has it
		FVector BallBefore = FVector::ZeroVector;   // world: the clip's own ball of the foot at the last evaluation
		float HeightBefore = 0.f;
		float SpeedBefore = 0.f;
		// The height the ball of this foot stands at: the lowest it got in the last one to two seconds.
		float Low = 0.f, LowNow = 1.e6f, LowBefore = 1.e6f, LowSeconds = 0.f;
		FVector ShownBall = FVector::ZeroVector;    // world: where the ball of the foot was shown at the last evaluation
		FVector ShownInMesh = FVector::ZeroVector;  // the same in the mesh's space, and at the evaluation before that
		FVector ShownInMeshBefore = FVector::ZeroVector;
		float SpeedSeen = 0.f, RiseSeen = 0.f, HeightSeen = 0.f, HeelSeen = 0.f;   // what the last evaluation read off the clip (for tests)
		// The stride's shortening (see LayFeet): how far it moves this foot (the world's ways, level), where the foot's
		// shortened reach alone would have it, and the clip's ball of the foot from the mesh's origin turned as the
		// world is, the last two at the last evaluation.
		FVector Stride = FVector::ZeroVector;
		FVector StrideGoal = FVector::ZeroVector;
		FVector ClipBefore = FVector::ZeroVector;
		bool bHasClipBefore = false;
		float Ground = 0.f;                         // cm, eased: the ground under this foot above (+) the ground under his middle
		FVector Normal = FVector::UpVector;         // eased: which way that ground faces
	};
	FFoot Feet[2];

	/** The mesh in the world for the pose being worked out, the frame's length, and a number that changes every frame. */
	FTransform MeshToWorld = FTransform::Identity;
	float FeetDeltaSeconds = 0.f;
	uint32 FeetFrame = 0;
	uint32 FeetFrameDone = 0;

	/** 0 = the feet are the clip's (in the air, parkour, a dodge, a roll), 1 = planted feet are held and legs reach the ground. */
	float FeetWeight = 0.f;

	/** Set by the game thread each frame: the ground under each foot above (+) the ground under his middle, and its facing. */
	float GroundUnderFoot[2] = { 0.f, 0.f };
	FVector GroundNormal[2] = { FVector::UpVector, FVector::UpVector };

	/** Set by the game thread each frame: how fast the recording that plays moves each foot over its own ground (cm/s; 0 without one). */
	float RecordingFootSpeed[2] = { 0.f, 0.f };

	/** Set by the game thread each frame: a recording that moves him keeps this foot standing on its own ground (false: nobody knows). */
	bool bRecordingFootStands[2] = { false, false };

	/**
	 * Set by the game thread each frame: the stride's shortening (UVBLocomotionClipsComponent::GetStrideWarp). The
	 * feet cover ground along StrideAxis (a way of the world, level) at StrideShare of the recording's (1 = as recorded).
	 */
	FVector StrideAxis = FVector::ForwardVector;
	float StrideShare = 1.f;
	FVector StrideWayBefore = FVector::ForwardVector;   // StrideAxis at the last evaluation, level

	/** The hips' give, eased, in the mesh's space: down to the lower foot, and toward a held foot the leg cannot reach. */
	FVector PelvisShift = FVector::ZeroVector;

	/** For tests, counted up since the last time they were taken. */
	int32 FootHolds = 0;             // times a foot was taken hold of
	int32 FootHoldsStrained = 0;     // times a hold was let go because the foot would have had to be pulled too far
	float FootFurthestPull = 0.f;    // cm
	float LegMostStretched = 0.f;    // hip to ankle, as a share of the leg's length (1 = straight)
	float PelvisFurthest = 0.f;      // cm, the hips' give

	// ---------------------------------------------------------------- Handing over from a clip (see LayHandOver)

	/** Set by the game thread: the pose of this frame replaces the last one at once (a clip was ended without a fade). */
	bool bHandOver = false;

	/** Seconds over which what the old pose had over the new one fades. */
	float HandOverSeconds = 0.2f;

	TArray<FTransform> PoseBefore;     // the last frame's pose as the graph and the hand-over left it, bone by bone
	TArray<FTransform> PoseBefore2;    // and the frame's before that: how the old pose was moving
	float PoseStepBefore = 0.f;        // seconds between those two
	FVector GraphBall[2] = { FVector::ZeroVector, FVector::ZeroVector };   // the balls of the feet as the graph alone has them (mesh space)
	bool bHasGraphBall = false;
	// While a hand-over fades: the feet fade by themselves, each from where the old pose had the ball of the foot to
	// where the graph has it, in a straight line in the mesh's space (FootRest is what is left of that way).
	FVector FootRest[2] = { FVector::ZeroVector, FVector::ZeroVector };
	float HandOverShare = 0.f;         // 1 at the frame of the hand-over, 0 when it is over
	bool bHandingOver = false;
	TArray<FTransform> HandOverRest;   // what the old pose had over the new one
	float HandOverLength = 0.f;
	float HandOverGone = 0.f;
	uint32 PoseFrameDone = 0;

protected:
	virtual bool Evaluate_WithRoot(FPoseContext& Output, FAnimNode_Base* InRootNode) override;

private:
	void LayHandOver(FCompactPose& Pose);
	void LayFeet(FCompactPose& Pose);
};

/** What the foot lock did since it was last asked. For tests. */
struct FVBFootLockFigures
{
	int32 Holds = 0;
	int32 Strained = 0;
	float FurthestPullCm = 0.f;
	float MostStretched = 0.f;
	float PelvisFurthestCm = 0.f;
};

UCLASS()
class VAULTBORN_API UVBAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	/** 0..1: how far the free hand has settled on the put-away weapon. */
	float GetWeaponRestAlpha() const { return WeaponRestAlpha; }

	/** 0 = breathed out, 1 = breathed in, right now. */
	float GetBreath() const { return BreathIn; }

	/** How many breaths he has begun. For tests. */
	int32 GetBreathCount() const { return BreathCount; }

	/** 0 = rested, 1 = spent (after sprinting): his breath is faster and deeper. */
	float GetExertion() const { return Exertion; }

	/**
	 * Puts the ground loops (the blueprint's walk, jog and sprint blend space) to the moment of their stride in
	 * which their feet are where his feet are shown right now and move the way they move, for a body at Speed.
	 * Called when a one-shot clip hands over to the loops, so that the loop goes on from the clip's own step.
	 * Returns where in the loop that is (0..1), or -1 if the blueprint has no such loop.
	 */
	float MatchLocomotionPhase(float Speed);

	/** Where the ground loops are in their stride (0..1), or -1. For tests. */
	float GetLocomotionPhase();

	/**
	 * A clip that covered the ground loops is being ended in this frame without a fade (its montage stopped in no
	 * time): the pose changes over to what lies under it at once, and what the clip's pose had over it fades
	 * within Seconds. One body the whole time, never two strides mixed.
	 */
	void HandOver(float Seconds);

	/** What the foot lock did since this was last called (the counts start again). For tests. */
	FVBFootLockFigures TakeFootLockFigures();

	/** In words: one foot's hold as the last pose had it (0 left, 1 right). For tests. */
	FString DescribeFoot(int32 Index);

	/**
	 * Where he stands: the place in the world of the foot that is held to the ground (both held: between them).
	 * False while no foot is held. A turn that is stretched or cut turns him about this point.
	 */
	bool GetStandingPoint(FVector& OutPoint);

	/** 0..1: how far the feet are held to the ground right now (0 in the air, in parkour, a dodge and a roll). */
	float GetFootLockWeight() const { return FootLockWeight; }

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

	/** Breaths a minute at rest, and when he is spent. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Breath", meta = (ClampMin = "1"))
	float BreathsPerMinute = 14.f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Breath", meta = (ClampMin = "1"))
	float BreathsPerMinuteSpent = 34.f;

	/** How deep he breathes at rest (1 = the built amount: the chest rises a few millimetres), and how many times deeper when spent. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Breath", meta = (ClampMin = "0"))
	float BreathDepth = 1.f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Breath", meta = (ClampMin = "1"))
	float BreathDepthSpent = 2.4f;

	/** Seconds of sprinting until he is spent, and seconds of rest until he has his breath back. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Breath", meta = (ClampMin = "0.1"))
	float SecondsToSpent = 6.f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Breath", meta = (ClampMin = "0.1"))
	float SecondsToRested = 12.f;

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

	/** The blueprint's player of the ground loops (a node inside this very object), found when first asked for. */
	FAnimNode_AssetPlayerBase* FindLocomotionPlayer();
	FAnimNode_AssetPlayerBase* LocomotionPlayer = nullptr;
	bool bLookedForLocomotionPlayer = false;

	/**
	 * The foot rig of the template blueprint (its Control Rig node, CR_Mannequin_FootIK): it looks for ground under
	 * the feet and sets feet and hips down onto it. The blueprint lets it look whenever he is not falling, and that
	 * is also true of every parkour state. Hanging from an edge with a floor not far below, it pulled his whole body
	 * down to stand on that floor, hands and all (measured 2026-12-27: 13 to 17 cm, the hands slid down the wall).
	 * So its strength is taken away for as long as a parkour state lasts. These point at the strength of each such
	 * node, which lies inside this very object.
	 */
	TArray<float*> GroundRigStrengths;
	float GroundRigStrength = 1.f;

	/** A loop of the blend space and where the balls of its feet are (left, right; mesh space), at 64 moments of the loop. */
	struct FLoopFeet
	{
		TWeakObjectPtr<const UAnimSequence> Loop;
		TArray<FVector> Ball[2];
	};
	TArray<FLoopFeet> LoopFeet;

	// The stride asked for by MatchLocomotionPhase is set again in the next two updates: a blueprint's state
	// machine that was hidden under a clip starts its players anew in the update in which it shows again.
	float PendingPhase = 0.f;
	float PendingPhaseRate = 0.f;   // loops a second
	int32 PendingPhaseUpdates = 0;

	float FootLockWeight = 0.f;

	float BreathPhase = 0.f;        // 0..1 through one breath: in for the first 0.4, out for the rest
	float BreathIn = 0.f;
	float Exertion = 0.f;
	int32 BreathCount = 0;
};
