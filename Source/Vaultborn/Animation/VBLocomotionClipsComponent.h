// Vaultborn - the one-shot clips of ordinary movement: starting, stopping, turning on the run, jumping, falling
// and landing.
//
// The animation blueprint's blend space knows three things: walk, jog, sprint, mixed by speed. Everything between
// them it can only cross-fade, and a cross-fade has no weight: he stopped from a sprint by fading into the idle
// pose in a tenth of a second while his feet slid 30 cm. This component watches how he moves and, at the moments a
// person's body does something of its own, plays the recorded clip for it on the blueprint's montage slot:
//
//   start         the lean and the driving first steps from a stand, into a jog or a sprint; when the stick points
//                 somewhere else than he faces, the start that turns 90 or 180 degrees first;
//   stop          the last steps and the settling of a jog or a sprint;
//   turn          a change of direction on the run by 60 degrees or more: the planted foot, the lean into the new
//                 way, the first strides out of it (90 and 180 degree recordings, at a jog and at a sprint);
//   jump          the take-off from the moment the feet leave the ground, timed so the clip's highest point is
//                 his highest point; the same clip from its highest point when he merely runs off an edge;
//   fall          the falling loop once the jump clip has run out, and after a wall jump or a vault into the air;
//   landing       a light or a heavy landing into the run or into a stand; from a long fall with speed the roll.
//
// The clips are Epic's Game Animation Sample recordings converted to the mannequin (asset A-005). They play in
// place: the movement component moves him, the clip only shows the body (decision D-014).
//
// THE RECORDING MOVES HIM. A start, a stop, a turn and the roll are moves in which the feet push against the
// ground. While one plays, the capsule is not driven by the game's own acceleration and braking (they change his
// speed several times faster than a body can, which is what made the feet slide) but follows the path the
// recording's root took: the same steps over the ground, the same turning, at the rate the clip plays at
// (UVBCharacterMovementComponent::SetGroundCarry). So the feet a recording plants stay where they are planted.
// The stick, a jump or a dodge take him out of any of them at once, except out of the roll.
//
// WHICH FOOT. Most recordings exist twice, beginning on the left foot and on the right. The one is taken whose
// feet stand most like his own at that moment (how far the left foot is ahead of the right, and which way it is
// going), and when a clip ends, the blend space's loop is put to the stride the clip ends in
// (UVBAnimInstance::MatchLocomotionPhase), so that the cross-fade joins two bodies in the same step.
//
// The decisions that take the capsule over are made before the game moves him in a frame (PreMove), from the
// stick as it is in that frame: decided after the move, a stop at 30 frames a second came one frame of the game's
// own braking too late, which is a jog braked from 600 to 260 cm/s. What happens to him (he left the ground, he
// landed) is read after the move (TickComponent).
//
// The blueprint's graph is not touched: a graph cannot be edited by a script (same reason as FVBAnimInstanceProxy).
// The montage slot is the one traversal and the dodge play on, so a vault or a dodge ends a clip of this component
// by itself, and this component never starts one while a clip of theirs plays.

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
	/** A start from a stand (the name is older than the jog's start). */
	SprintStart,
	Jump,
	Fall,
	Land,
	Roll,
	/** A change of direction on the run. */
	Turn,
};

/** One recording and what was measured of it when play began. */
USTRUCT()
struct FVBLocomotionClip
{
	GENERATED_BODY()

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn")
	TObjectPtr<UAnimSequence> Anim;

	/** 60 times a second: how far the root has gone over the ground since the clip's start (cm), and its height (cm). */
	TArray<float> Travel;
	TArray<float> Height;
	/** 60 times a second: where the root is (cm; X = the way he faces at the clip's start, Y = to his right) and how far it has turned (degrees, + = to his right). */
	TArray<FVector2f> Place;
	TArray<float> Yaw;
	/** 30 times a second: how far the left foot is ahead of the right one, along the way the root faces (cm). */
	TArray<float> Ahead;
	/** Where the ball of each foot (0 left, 1 right) is over the ground the recording itself covers, 60 times a second (cm). */
	TArray<FVector2f> BallOwn[2];
	float Length = 0.f;

	void Measure();
	bool IsSet() const { return Anim != nullptr && Travel.Num() > 2; }
	float TravelAt(float Time) const { return At(Travel, Time, 60.f); }
	float HeightAt(float Time) const { return At(Height, Time, 60.f); }
	float TotalTravel() const { return Travel.Num() > 0 ? Travel.Last() : 0.f; }
	FVector2D PlaceAt(float Time) const;
	float YawAt(float Time) const { return At(Yaw, Time, 60.f); }
	float TotalYaw() const { return Yaw.Num() > 0 ? Yaw.Last() : 0.f; }
	float AheadAt(float Time) const { return At(Ahead, Time, 30.f); }

	/**
	 * How fast the recording itself moves the ball of a foot over its own ground at Time (cm/s at rate 1): next to
	 * nothing while the recorded foot stands, hundreds while the recorded man steps. This is the recording's own
	 * account of which foot is planted, free of how the game plays it.
	 */
	float OwnFootSpeed(int32 Foot, float Time) const;
	bool HasOwnFootSpeed() const { return BallOwn[0].Num() >= 3 && BallOwn[1].Num() >= 3; }
	/** How fast the left foot gains on the right one around Time (cm/s). */
	float AheadTrendAt(float Time) const;
	/** How unlike the clip's feet at Time are to feet that stand AheadNow apart and change at TrendNow (cm; 0 = alike). */
	float MatchCost(float Time, float AheadNow, float TrendNow) const;
	/** The root's speed over the ground around Time (cm/s). */
	float SpeedAt(float Time) const;
	/** The first moment the root has gone Cm. */
	float TimeAtTravel(float Cm) const;
	/** The moment the root stops travelling for good (stop clips). */
	float StopTime() const { return TimeAtTravel(TotalTravel() - 0.5f); }
	/**
	 * The speed the recording runs at in its first, and in its last, three tenths of a second (cm/s). The very end
	 * is left out: a clip that came through FBX holds its last frame for a thirtieth of a second.
	 */
	float SpeedAtStart() const { return Length > 0.3f ? TravelAt(0.3f) / 0.3f : 0.f; }
	float SpeedAtEnd() const { return Length > 0.5f ? (TravelAt(Length - EndHold) - TravelAt(Length - EndHold - 0.3f)) / 0.3f : 0.f; }
	static constexpr float EndHold = 0.07f;
	/** The moment the root begins to move or to turn (start clips). */
	float MoveBeginTime() const;
	/** The moment a run begins to become something else: it slows down or turns (turn clips). */
	float TurnBeginTime() const;
	/**
	 * The first moment from which on the turn is done and the root runs at SpeedShare of the recording's final
	 * speed or more (starts and turns).
	 */
	float SteadyTime(float SpeedShare = 0.9f, float YawSlack = 3.f) const;
	/**
	 * How far the recording's root still goes the way it faces at Entry (cm): the furthest point of its path along
	 * that way, not its end (a turn back comes back). Its turning is played at YawShare. With Share under 1 its steps
	 * along that way are shortened to Share, the shortening coming in and going out as AdvanceWarp has it; Rate is
	 * how fast it plays (clip seconds per game second).
	 */
	float RunOnFrom(float Entry, float Until, float YawShare, float Share = 1.f, float EaseSeconds = 0.f, float Rate = 1.f) const;
	/**
	 * One step of the shortening: Now goes toward Goal while the root still travels the old way (AlongShare: that
	 * part of its step, 0..1), and back to 1 once it no longer does; a full change takes EaseSeconds.
	 */
	static float AdvanceWarp(float Now, float Goal, float AlongShare, float EaseSeconds, float DeltaSeconds);
	/** The moment the root is highest (jump clips). */
	float ApexTime() const;
	/** The last moment before that at which the root is still on the ground it started on (jump clips). */
	float LiftOffTime() const;
	/** The last moment before its root stops at which the recording still travels at Speed or faster (cm/s at rate 1). */
	float LastTimeAtSpeed(float Speed) const;

	/** The first moment the root is down on the ground the clip ends on (landing clips). */
	float ContactTime() const;

	/** How far the left foot is ahead of the right in a recording at Time, along the way its root faces (cm). */
	static float FeetAhead(const UAnimSequence* Sequence, double Time);

	/** Where a bone is in a recording at Time as the recording's root sees it (the root's own travel left out). */
	static FVector BoneFromRoot(const UAnimSequence* Sequence, FName Bone, double Time);

private:
	static float At(const TArray<float>& Table, float Time, float PerSecond);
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

	/** How fast the recording that plays moves the ball of a foot (0 left, 1 right) over its own ground right now (cm/s); 0 without one. For tests. */
	float GetRecordingFootSpeed(int32 Foot) const;

	/**
	 * True where a recording that moves him keeps this foot still on its own ground (slower than FootStandsSpeed).
	 * False without such a recording: then nobody knows. The foot hold uses it: a foot the recording keeps standing
	 * is not let go for looking as if it were about to leave (the fade into the recording looks like that).
	 */
	bool GetRecordingFootStands(int32 Foot) const;

	/** True while a recording moves him. */
	bool IsFollowingRoot() const { return bFollowing; }

	/**
	 * The stride's shortening right now. A turn or a stop out of a run lets him run on less far than its recording
	 * does: the recording's steps along OutAxis (a way of the world, level) move him only the returned share of
	 * their length (1 = as recorded), and the pose has to shorten the feet's reach from the hips along that way by
	 * the same share, or the standing foot would slide.
	 */
	float GetStrideWarp(FVector& OutAxis) const { OutAxis = WarpAxis; return WarpNow; }

	/** How often each kind has been started since play began. For tests. */
	int32 GetStarted(EVBLocomotionClip Kind) const { return Started[static_cast<int32>(Kind)]; }

	/** In words: which clip plays and where in it. For tests. */
	FString Describe() const;

	// ---------------------------------------------------------------- The recordings (left foot, right foot)

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	TArray<FVBLocomotionClip> RunStops;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	TArray<FVBLocomotionClip> SprintStops;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	TArray<FVBLocomotionClip> RunStarts;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	TArray<FVBLocomotionClip> SprintStarts;

	/** Starts that turn first: 90 and 180 degrees, to either side. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	TArray<FVBLocomotionClip> RunRefaces;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	TArray<FVBLocomotionClip> SprintRefaces;

	/** Turns on the run: 90 and 180 degrees, to either side, from either foot. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	TArray<FVBLocomotionClip> RunTurns;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	TArray<FVBLocomotionClip> SprintTurns;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	TArray<FVBLocomotionClip> JumpRuns;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FVBLocomotionClip JumpStand;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FVBLocomotionClip FallLoop;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FVBLocomotionClip LandRun;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FVBLocomotionClip LandStand;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FVBLocomotionClip LandRunHeavy;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Clips")
	FVBLocomotionClip LandStandHeavy;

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

	// ---------------------------------------------------------------- Starting

	/**
	 * How fast a start plays (1 = as recorded). The recordings take about a second to a full jog; the game used to
	 * give him his full speed in a quarter of a second. Faster than recorded keeps the stick's answer quick.
	 */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Start", meta = (ClampMin = "0.5"))
	float RunStartRate = 1.35f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Start", meta = (ClampMin = "0.5"))
	float SprintStartRate = 1.5f;

	/** The stick this far or more off the way he faces (degrees): the start that turns first. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Start", meta = (ClampMin = "10", ClampMax = "170"))
	float RefaceMinAngle = 50.f;

	/** While a start moves him, the stick steers him at this many degrees a second. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Start", meta = (ClampMin = "0"))
	float StartSteerRate = 240.f;

	// ---------------------------------------------------------------- Turning on the run

	/** At this ground speed or more a sharp change of direction plays a turn clip (cm/s). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Turn", meta = (ClampMin = "0"))
	float TurnMinSpeed = 420.f;

	/** The stick this far or more off the way he runs (degrees) is such a change. Less is steering. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Turn", meta = (ClampMin = "30", ClampMax = "170"))
	float TurnMinAngle = 70.f;

	/** From this angle on it is the 180 degree recording, under it the 90 degree one, fitted to the angle. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Turn", meta = (ClampMin = "90", ClampMax = "180"))
	float TurnBackAngle = 125.f;

	/** How fast a turn plays, at most (the recordings run slower than he does: they play at least as fast as the loops). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Turn", meta = (ClampMin = "1"))
	float TurnMaxRate = 1.4f;

	/**
	 * A turn lets go of him once it has turned him (to within TurnExitYawSlack degrees) and brought him back up to
	 * this share of the recording's final speed; the game's own acceleration and steering give him the rest. Lower
	 * answers the stick sooner. (0.8 and 3 degrees until 2026-12-26: the recorded runners take a second and more to
	 * get back up to speed, and a sprint's turn back took 1.08 s.)
	 */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Turn", meta = (ClampMin = "0.3", ClampMax = "1"))
	float TurnExitSpeedShare = 0.6f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Turn", meta = (ClampMin = "0", ClampMax = "45"))
	float TurnExitYawSlack = 12.f;

	/**
	 * A turn lets him run on the old way for his speed times this, at most (s): 0.218 is 185 cm out of a sprint and
	 * 131 cm out of a jog. The recordings run on further (a sprint's quarter turn: 388 cm); their steps along the old
	 * way are shortened to fit, and the stride with them.
	 */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Turn", meta = (ClampMin = "0.05"))
	float TurnRunOnSeconds = 0.218f;

	/** The same for a stop: 0.118 is 100 cm out of a sprint. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Stop", meta = (ClampMin = "0.05"))
	float StopRunOnSeconds = 0.118f;

	/** Steps are never shortened below this share of the recording's own: shorter than that no longer reads as running. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Turn", meta = (ClampMin = "0.2", ClampMax = "1"))
	float WarpMinShare = 0.4f;

	/** Seconds over which the shortening comes in and goes out. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Turn", meta = (ClampMin = "0.02"))
	float WarpEase = 0.12f;

	/**
	 * While a turn's recording plants its foot and pivots (its root slower than 45 % of its run-in speed, easing out
	 * up to 75 %), it plays at this rate at least: the recorded man takes 0.6 s over a half turn on the spot.
	 */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Turn", meta = (ClampMin = "1"))
	float TurnPivotRate = 1.7f;

	/**
	 * Seconds over which a turn's recording fades in. The recording is entered where it already brakes, its hips up
	 * to 14 cm lower than the running loop's; over 0.12 s the fade alone moved the hips at 468 cm/s (a stick 135
	 * degrees off at a sprint, 2026-12-26), which reads as a jolt. The capsule answers at once all the same: only
	 * the pose takes this long to arrive.
	 */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Turn", meta = (ClampMin = "0.05"))
	float TurnBlendIn = 0.18f;

	/** cm: a held foot further than this from the capsule's axis is no point to turn him about (see FollowRoot). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Turn", meta = (ClampMin = "0"))
	float PivotReach = 90.f;

	/** cm/s: a recording that moves its foot slower than this over its own ground keeps it standing (GetRecordingFootStands). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Feet", meta = (ClampMin = "0"))
	float FootStandsSpeed = 60.f;

	/**
	 * cm/s: when a recording hands over to the loops, the loop is fitted for the speed his gait asks for, as far as
	 * that is within this of the speed he has (what he gains or loses while the hand-over fades).
	 */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Feet", meta = (ClampMin = "0"))
	float LoopMatchReach = 400.f;

	/** While a turn moves him, the stick still steers: once the recording has turned, at this many degrees a second. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Turn", meta = (ClampMin = "0"))
	float TurnSteerRate = 240.f;

	/**
	 * A turn or a stop may begin up to this much earlier in its recording (s of run-in, cm of ground) when the
	 * feet there stand more like his own: he runs on for a step before he plants, on the foot the recording plants.
	 */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Turn", meta = (ClampMin = "0"))
	float TurnEarlySeconds = 0.15f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Stop", meta = (ClampMin = "0"))
	float StopExtraDistance = 60.f;

	/** A stop begins at the rate that gives him the speed he has (at most this), and eases to the recording's own within StopRateEase seconds. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Stop", meta = (ClampMin = "1"))
	float StopMaxRate = 1.35f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Stop", meta = (ClampMin = "0.05"))
	float StopRateEase = 0.25f;

	/**
	 * A stop is entered no later than where the recording, at StopMaxRate, still travels at this share of his speed:
	 * entered later, he would lose the difference in one frame (600 to 400 cm/s out of a jog, measured 2026-12-25).
	 */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Stop", meta = (ClampMin = "0", ClampMax = "1"))
	float StopEntrySpeedShare = 0.9f;

	// ---------------------------------------------------------------- Jumping and landing

	/** At this ground speed or more a jump or a landing is the running one (cm/s). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0"))
	float RunningMinSpeed = 250.f;

	/** Landing slower than this needs no clip (cm/s downward): a step down. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0"))
	float LandMinFallSpeed = 300.f;

	/** Landing at this speed or more (cm/s downward; a fall of about 1.8 m) is a heavy landing. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0"))
	float HeavyFallSpeed = 740.f;

	/** Landing at this speed or more (cm/s downward; a fall of about 3 m) while moving is a roll. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0"))
	float RollFallSpeed = 950.f;

	/** How long the roll lasts from touching down until he is up and running again (s). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0.1"))
	float RollSeconds = 1.1f;

	/** How long the landings play after touching down (s): into the run, into the stand, light and heavy. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0.1"))
	float LandRunSeconds = 0.4f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0.1"))
	float LandStandSeconds = 0.75f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0.1"))
	float LandRunHeavySeconds = 0.6f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0.1"))
	float LandStandHeavySeconds = 1.3f;

private:
	/** Before the game moves him in this frame. Bound to the movement component. */
	void PreMove(float DeltaTime);

	void Play(EVBLocomotionClip Kind, FVBLocomotionClip& Recording, float StartTime, float BlendIn, float BlendOut, float Rate, int32 Loops = 1);
	/** Blends the playing clip out and forgets it. bMatchLoop: the loop underneath is put to the clip's stride. */
	void Leave(float BlendOut, bool bMatchLoop = false);
	/** Forgets the clip (someone else ended it, or it ran out). */
	void Forget();
	float Position() const;

	/** This frame's step of the capsule and its turning, from the recording's root. */
	void FollowRoot(float DeltaTime, bool bLocksActions);
	void StopFollowing();

	/**
	 * The recording of a family, and the moment in it, whose feet stand most like his own. Each recording is tried
	 * from its entry time back to EarlySeconds before it; beginning earlier costs (40 cm of likeness for the whole
	 * span), so it is only done for feet that fit clearly better. Null if the family has no recording that fits.
	 */
	FVBLocomotionClip* PickByFeet(TArray<FVBLocomotionClip>& Family, TFunctionRef<bool(const FVBLocomotionClip&)> Fits,
		TFunctionRef<float(const FVBLocomotionClip&)> EntryTime, float& OutEntry, float EarlySeconds = 0.f) const;

	bool TryStop(float DeltaTime, float Speed, const FVector& Velocity);
	bool TryStart(const FVector& Wish);
	bool TryTurn(float DeltaTime, float Speed, const FVector& Velocity, const FVector& Wish);
	/** The share (WarpMinShare..1) at which a recording's steps the old way have to be played for it to run on AllowedCm from Entry. */
	float ShareForRunOn(const FVBLocomotionClip& In, float Entry, float Until, float YawShare, float AllowedCm, float Rate) const;
	void PreMoveClip(float DeltaTime, float Speed, bool bInput, const FVector& Wish);
	void TickAir(const FVector& Velocity, bool bFalling);
	void TickLand(float Speed, bool bInput, bool bGround);
	void StartLanding(float FallSpeed, float Speed, bool bInput);
	/** vb.Locomotion.Dump: every turn and stop recording's root, a tenth of a second apart, into the log. */
	void DumpClips() const;
	bool bDumped = false;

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
	float EntryRate = 1.f;                       // a stop: the rate it began at (his speed over the recording's there) ...
	float EntryAt = 0.f;                         // ... and where in the recording it began; the rate eases to 1 from there
	float EndTime = 0.f;                         // the clip is left when it gets here
	float FollowUntil = 0.f;                     // the recording moves him until it gets here
	bool bFollowing = false;                     // the recording moves him
	bool bFollowLocks = false;                   // ... and he can neither jump nor dodge out of it (the roll)
	float YawScale = 1.f;                        // a turn recorded as 90 degrees played as 75: 0.83
	// The shortening of the run-on (GetStrideWarp).
	FVector WarpAxis = FVector::ForwardVector;   // the way he ran when the turn or the stop began
	float WarpGoal = 1.f;                        // the share the recording's steps along it are played at
	float WarpNow = 1.f;                         // ... right now (eased)
	float AlongShareNow = 0.f;                   // how much of the recording's step goes along it right now (0..1)
	bool bWarpAdvanced = false;                  // this frame a recording's step carried the shortening on
	FVector WishAtStart = FVector::ForwardVector; // where the stick pointed when a turn or a start began
	bool bRising = false;                        // jump: still on the way up
	bool bForeign = false;                       // someone else's clip is on the slot

	// The frame before.
	bool bWasGround = true;
	bool bWasFalling = false;
	bool bHadInput = false;
	FVector LastVelocity = FVector::ZeroVector;
	float StoodSeconds = 0.f;
	float FallingSeconds = 0.f;
	// His feet as last shown: the left one this far ahead of the right (cm), changing this fast (cm/s).
	float AheadNow = 0.f;
	float TrendNow = 0.f;
	bool bHasAhead = false;

	int32 Started[8] = { 0, 0, 0, 0, 0, 0, 0, 0 };
};
