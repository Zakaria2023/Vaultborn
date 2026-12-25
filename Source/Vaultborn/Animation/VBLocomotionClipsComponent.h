// Vaultborn - the one-shot clips of ordinary movement: stopping, the sprint start, jumping, falling and landing.
//
// The animation blueprint's blend space knows three things: walk, jog, sprint, mixed by speed. Everything between
// them it can only cross-fade, and a cross-fade has no weight: he stopped from a sprint by fading into the idle
// pose in a tenth of a second while his feet slid 30 cm. This component watches how he moves and, at the moments a
// person's body does something of its own, plays the recorded clip for it on the blueprint's montage slot:
//
//   stop          the last steps and the settling of a jog or a sprint. The game's own braking stops him within
//                 a tenth of a second, in which no body can show a stop; so the clip is entered where its root
//                 still has a short way to go (70 cm from a sprint, 30 cm from a jog) and carries him that way at
//                 its own speed. The stick, a jump or a dodge take him out of it at once;
//   start         the lean and the driving first steps from a stand (into a jog or a sprint). The game lets him
//                 gather speed about twice as fast as the recording does, so the clip plays faster than recorded
//                 (up to 1.25 times into a jog, 1.6 times into a sprint) and, while it plays, he goes no faster
//                 than its legs do (UVBCharacterMovementComponent::SetGroundSpeedCap): 0.4 s to a full jog
//                 instead of 0.25 s, with feet that push off the ground instead of sliding over it;
//   jump          the take-off from the moment the feet leave the ground, timed so the clip's highest point is
//                 his highest point; the same clip from its highest point when he merely runs off an edge;
//   fall          the falling loop once the jump clip has run out, and after a wall jump or a vault into the air;
//   landing       a light landing into the run or into a stand; from a long fall with speed the roll, which
//                 carries him over the ground for as long as it lasts (UVBCharacterMovementComponent::SetGroundCarry).
//
// The clips are Epic's Game Animation Sample recordings converted to the mannequin (asset A-005). They play in
// place: the movement component moves him, the clip only shows the body (decision D-014).
//
// The blueprint's graph is not touched: a graph cannot be edited by a script (same reason as FVBAnimInstanceProxy).
// The montage slot is the one traversal and the dodge play on, so a vault or a dodge ends a clip of this component
// by itself, and this component never starts one while a clip of theirs plays.
//
// Not here, because the recordings are not in the project (ANIMATION_REGISTRY): stopping and landing on the other
// foot (only the left-foot variants were converted: when he stops on his right foot the legs cross-fade for a
// tenth of a second), the heavy landing without a roll, the start into a jog, turns on the spot, and the changes
// between jog and sprint.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "VBLocomotionClipsComponent.generated.h"

class ACharacter;
class UAnimInstance;
class UAnimMontage;
class UAnimSequence;
class UVBCharacterMovementComponent;

UENUM()
enum class EVBLocomotionClip : uint8
{
	None,
	Stop,
	SprintStart,
	Jump,
	Fall,
	Land,
	Roll,
};

/** One recording and what was measured of its root when play began (60 times a second). */
USTRUCT()
struct FVBLocomotionClip
{
	GENERATED_BODY()

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn")
	TObjectPtr<UAnimSequence> Anim;

	/** How far the root has gone over the ground since the clip's start (cm), and its height (cm, as recorded). */
	TArray<float> Travel;
	TArray<float> Height;
	float Length = 0.f;

	void Measure();
	bool IsSet() const { return Anim != nullptr && Travel.Num() > 2; }
	float TravelAt(float Time) const { return At(Travel, Time); }
	float HeightAt(float Time) const { return At(Height, Time); }
	float TotalTravel() const { return Travel.Num() > 0 ? Travel.Last() : 0.f; }
	/** The root's speed over the ground around Time (cm/s). */
	float SpeedAt(float Time) const;
	/** The first moment the root has gone Cm. */
	float TimeAtTravel(float Cm) const;
	/** The moment the root stops travelling for good (stop clips). */
	float StopTime() const { return TimeAtTravel(TotalTravel() - 0.5f); }
	/** The moment the root is highest (jump clips). */
	float ApexTime() const;
	/** The last moment before that at which the root is still on the ground it started on (jump clips). */
	float LiftOffTime() const;
	/** The first moment the root is down on the ground the clip ends on (landing clips). */
	float ContactTime() const;

private:
	static float At(const TArray<float>& Table, float Time);
};

UCLASS()
class VAULTBORN_API UVBLocomotionClipsComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UVBLocomotionClipsComponent();

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** What plays now (None: the blueprint's own blend space shows). */
	EVBLocomotionClip GetClip() const { return Clip; }

	/** How often each kind has been started since play began. For tests. */
	int32 GetStarted(EVBLocomotionClip Kind) const { return Started[static_cast<int32>(Kind)]; }

	/** In words: which clip plays and where in it. For tests. */
	FString Describe() const;

	// ---------------------------------------------------------------- The recordings

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FVBLocomotionClip RunStop;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FVBLocomotionClip SprintStop;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FVBLocomotionClip SprintStart;

	/** The start into a jog. Unset: the sprint's start is used for it, left earlier. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FVBLocomotionClip RunStart;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FVBLocomotionClip JumpRun;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FVBLocomotionClip JumpStand;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FVBLocomotionClip FallLoop;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FVBLocomotionClip LandRun;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FVBLocomotionClip LandStand;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FVBLocomotionClip LandRoll;

	/** The blueprint's montage slot (the one traversal and the dodge use). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FName SlotName = TEXT("DefaultSlot");

	// ---------------------------------------------------------------- Stopping

	/** Letting go of the stick at this ground speed or more plays a stop clip (cm/s). Under it he just stops. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Stop", meta = (ClampMin = "0"))
	float StopMinSpeed = 350.f;

	/** At this speed or more it is the sprint's stop (cm/s). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Stop", meta = (ClampMin = "0"))
	float SprintStopMinSpeed = 725.f;

	/** How long after the root has stopped the clip still plays, settling (s); the rest of the recording is idle. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Stop", meta = (ClampMin = "0"))
	float RunStopSettle = 0.7f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Stop", meta = (ClampMin = "0"))
	float SprintStopSettle = 0.9f;

	/**
	 * How far the stop still carries him after the stick is let go (cm), at least: the clip is entered where its
	 * root has this far left. Longer when the game's own braking would take him further.
	 */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Stop", meta = (ClampMin = "0"))
	float RunStopDistance = 30.f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Stop", meta = (ClampMin = "0"))
	float SprintStopDistance = 70.f;

	// ---------------------------------------------------------------- Sprint start

	/** The sprint start plays from here (s): before it the recording stands. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|SprintStart", meta = (ClampMin = "0"))
	float SprintStartEntry = 0.2f;

	/** ... and is left here (s): from about 1.5 s on the recording is a steady sprint. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|SprintStart", meta = (ClampMin = "0"))
	float SprintStartEnd = 1.6f;

	/** The start plays no faster than this (into a sprint, into a jog), and he goes no faster than its legs do then. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|SprintStart", meta = (ClampMin = "1"))
	float SprintStartMaxRate = 1.6f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|SprintStart", meta = (ClampMin = "1"))
	float RunStartMaxRate = 1.25f;

	/** A start is left once its legs go as fast as he does at no more than this rate (the loops play at about 1.14). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|SprintStart", meta = (ClampMin = "1"))
	float StartLeaveRate = 1.15f;

	// ---------------------------------------------------------------- Jumping and landing

	/** At this ground speed or more a jump or a landing is the running one (cm/s). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0"))
	float RunningMinSpeed = 250.f;

	/** Landing slower than this needs no clip (cm/s downward): a step down. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0"))
	float LandMinFallSpeed = 300.f;

	/** Landing at this speed or more (cm/s downward; a fall of about 3 m) while moving is a roll. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0"))
	float RollFallSpeed = 950.f;

	/** How long the roll lasts from touching down until he is up and running again (s). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0.1"))
	float RollSeconds = 1.1f;

	/** How long the light landings play after touching down (s): into the run, into the stand. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0.1"))
	float LandRunSeconds = 0.4f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0.1"))
	float LandStandSeconds = 0.75f;

private:
	void Play(EVBLocomotionClip Kind, FVBLocomotionClip& Recording, float StartTime, float BlendIn, float BlendOut, float Rate, int32 Loops = 1);
	/** Blends the playing clip out and forgets it. */
	void Leave(float BlendOut);
	/** Forgets the clip (someone else ended it, or it ran out). */
	void Forget();
	float Position() const;
	void SetRate(float Rate);

	void TickStop(float Speed, bool bEnds);
	void TickSprintStart(float Speed, bool bInput, bool bGround);
	void TickAir(const FVector& Velocity, bool bFalling);
	void TickLand(float Speed, bool bInput, bool bGround);
	void StartLanding(float FallSpeed, float Speed, bool bInput);

	UPROPERTY(Transient)
	TObjectPtr<ACharacter> Hero;

	UPROPERTY(Transient)
	TObjectPtr<UVBCharacterMovementComponent> Move;

	UPROPERTY(Transient)
	TObjectPtr<UAnimInstance> Anim;

	EVBLocomotionClip Clip = EVBLocomotionClip::None;
	FVBLocomotionClip* Recording = nullptr;      // one of the members above
	TWeakObjectPtr<UAnimMontage> Montage;
	float PlayRate = 1.f;
	float EndTime = 0.f;                         // the clip is left when it gets here
	float StartedAt = 0.f;                       // world time
	bool bCarrying = false;                      // the clip moves him (the roll, the last steps of a stop)
	bool bCapping = false;                       // the clip holds his speed down (a start)
	float StartMaxRate = 1.f;                    // of the start that plays
	bool bRising = false;                        // jump: still on the way up
	FVector CarryDirection = FVector::ForwardVector;

	// The frame before.
	bool bWasGround = true;
	bool bWasFalling = false;
	bool bHadInput = false;
	FVector LastVelocity = FVector::ZeroVector;
	float StoodSeconds = 0.f;
	float FallingSeconds = 0.f;
	bool bSaidNoHeavyLanding = false;

	int32 Started[7] = { 0, 0, 0, 0, 0, 0, 0 };
};
