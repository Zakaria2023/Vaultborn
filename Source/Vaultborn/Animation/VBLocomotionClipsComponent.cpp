// Vaultborn - the one-shot clips of ordinary movement. See the header.

#include "Animation/VBLocomotionClipsComponent.h"

#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "HAL/IConsoleManager.h"
#include "Movement/VBCharacterMovementComponent.h"
#include "UObject/ConstructorHelpers.h"
#include "Vaultborn.h"

namespace VBLocomotionCVars
{
	static int32 Clips = 1;
	static FAutoConsoleVariableRef CVarClips(
		TEXT("vb.Locomotion.Clips"),
		Clips,
		TEXT("1 = stops, the sprint start, jumps, falls and landings play their recorded clips. 0 = the blend space alone (to compare)."),
		ECVF_Default);
}

namespace
{
	const TCHAR* KindName(EVBLocomotionClip Kind)
	{
		switch (Kind)
		{
		case EVBLocomotionClip::Stop:        return TEXT("stop");
		case EVBLocomotionClip::SprintStart: return TEXT("start");
		case EVBLocomotionClip::Jump:        return TEXT("jump");
		case EVBLocomotionClip::Fall:        return TEXT("fall");
		case EVBLocomotionClip::Land:        return TEXT("landing");
		case EVBLocomotionClip::Roll:        return TEXT("landing roll");
		default:                             return TEXT("none");
		}
	}
}

// ============================================================================ One recording

void FVBLocomotionClip::Measure()
{
	Travel.Reset();
	Height.Reset();
	Length = 0.f;
	if (!Anim)
	{
		return;
	}
	Length = Anim->GetPlayLength();
	const int32 Count = FMath::FloorToInt32(Length * 60.f) + 1;
	Travel.Reserve(Count);
	Height.Reserve(Count);
	FVector Prev = FVector::ZeroVector;
	float Way = 0.f;
	for (int32 i = 0; i < Count; ++i)
	{
		const FVector Root = Anim->ExtractRootTrackTransform(FAnimExtractContext(double(i) / 60.0), nullptr).GetTranslation();
		if (i > 0)
		{
			Way += FVector::Dist2D(Root, Prev);
		}
		Travel.Add(Way);
		Height.Add(Root.Z);
		Prev = Root;
	}
}

float FVBLocomotionClip::At(const TArray<float>& Table, float Time)
{
	if (Table.Num() == 0)
	{
		return 0.f;
	}
	const float Slot = FMath::Clamp(Time * 60.f, 0.f, float(Table.Num() - 1));
	const int32 Index = FMath::Clamp(FMath::FloorToInt32(Slot), 0, FMath::Max(Table.Num() - 2, 0));
	const int32 Next = FMath::Min(Index + 1, Table.Num() - 1);
	return FMath::Lerp(Table[Index], Table[Next], Slot - Index);
}

float FVBLocomotionClip::SpeedAt(float Time) const
{
	const float From = FMath::Max(Time - 0.05f, 0.f);
	const float To = FMath::Min(Time + 0.05f, Length);
	return To > From ? (TravelAt(To) - TravelAt(From)) / (To - From) : 0.f;
}

float FVBLocomotionClip::TimeAtTravel(float Cm) const
{
	if (Cm <= 0.f || Travel.Num() < 2)
	{
		return 0.f;
	}
	for (int32 i = 1; i < Travel.Num(); ++i)
	{
		if (Travel[i] >= Cm)
		{
			const float Span = Travel[i] - Travel[i - 1];
			return (i - 1 + (Span > 0.f ? (Cm - Travel[i - 1]) / Span : 0.f)) / 60.f;
		}
	}
	return Length;
}

float FVBLocomotionClip::ApexTime() const
{
	int32 Best = 0;
	for (int32 i = 1; i < Height.Num(); ++i)
	{
		if (Height[i] > Height[Best])
		{
			Best = i;
		}
	}
	return Best / 60.f;
}

float FVBLocomotionClip::LiftOffTime() const
{
	if (Height.Num() == 0)
	{
		return 0.f;
	}
	for (int32 i = FMath::RoundToInt32(ApexTime() * 60.f); i >= 0; --i)
	{
		if (Height[i] - Height[0] < 1.f)
		{
			return i / 60.f;
		}
	}
	return 0.f;
}

float FVBLocomotionClip::ContactTime() const
{
	for (int32 i = 0; i < Height.Num(); ++i)
	{
		if (Height[i] - Height.Last() < 1.5f)
		{
			return i / 60.f;
		}
	}
	return 0.f;
}

// ============================================================================ The component

UVBLocomotionClipsComponent::UVBLocomotionClipsComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;

	// Epic's Game Animation Sample recordings, converted to the mannequin (asset A-005; Tools/Unreal/gasp_export_anims.py
	// and import_gasp_anims.py). A child Blueprint can set others.
	static ConstructorHelpers::FObjectFinder<UAnimSequence> RunStopClip(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Run_Stop_F_Lfoot"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> SprintStopClip(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Sprint_Stop_F_Lfoot"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> SprintStartClip(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Sprint_Start_F_Lfoot"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> JumpRunClip(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Jump_F_Start_Run_Lfoot"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> JumpStandClip(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Jump_F_Start_Stand_Lfoot"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> FallClip(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Jump_Loop_Fall"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> LandRunClip(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Jump_F_Land_Run_Light_Lfoot"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> LandStandClip(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Jump_F_Land_Stand_Light_Lfoot"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> LandRollClip(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Jump_F_Land_Roll_Lfoot"));
	RunStop.Anim = RunStopClip.Object;
	SprintStop.Anim = SprintStopClip.Object;
	SprintStart.Anim = SprintStartClip.Object;
	JumpRun.Anim = JumpRunClip.Object;
	JumpStand.Anim = JumpStandClip.Object;
	FallLoop.Anim = FallClip.Object;
	LandRun.Anim = LandRunClip.Object;
	LandStand.Anim = LandStandClip.Object;
	LandRoll.Anim = LandRollClip.Object;
}

void UVBLocomotionClipsComponent::BeginPlay()
{
	Super::BeginPlay();

	Hero = Cast<ACharacter>(GetOwner());
	Move = Hero ? Cast<UVBCharacterMovementComponent>(Hero->GetCharacterMovement()) : nullptr;
	if (!Hero || !Move || !Hero->GetMesh())
	{
		SetComponentTickEnabled(false);
		return;
	}
	// After he has moved this frame, before his pose for this frame is worked out.
	AddTickPrerequisiteComponent(Move);
	Hero->GetMesh()->AddTickPrerequisiteComponent(this);

	for (FVBLocomotionClip* Each : { &RunStop, &SprintStop, &SprintStart, &RunStart, &JumpRun, &JumpStand, &FallLoop, &LandRun, &LandStand, &LandRoll })
	{
		Each->Measure();
	}
	UE_LOG(LogVaultborn, Log, TEXT("Locomotion clips: the jog's stop ends its travel at %.2f s (%.0f cm), the sprint's at %.2f s (%.0f cm); jump from a run leaves the ground at %.2f s and is highest at %.2f s, from a stand %.2f and %.2f s; landings touch down at %.2f s (run), %.2f s (stand), %.2f s (roll)."),
		RunStop.StopTime(), RunStop.TotalTravel(), SprintStop.StopTime(), SprintStop.TotalTravel(),
		JumpRun.LiftOffTime(), JumpRun.ApexTime(), JumpStand.LiftOffTime(), JumpStand.ApexTime(),
		LandRun.ContactTime(), LandStand.ContactTime(), LandRoll.ContactTime());
}

float UVBLocomotionClipsComponent::Position() const
{
	return Montage.IsValid() && Anim ? Anim->Montage_GetPosition(Montage.Get()) : 0.f;
}

FString UVBLocomotionClipsComponent::Describe() const
{
	return Clip == EVBLocomotionClip::None ? FString(TEXT("no clip"))
		: FString::Printf(TEXT("%s at %.2f s"), KindName(Clip), Position());
}

void UVBLocomotionClipsComponent::SetRate(float Rate)
{
	PlayRate = Rate;
	if (Montage.IsValid() && Anim)
	{
		Anim->Montage_SetPlayRate(Montage.Get(), Rate);
	}
}

void UVBLocomotionClipsComponent::Play(EVBLocomotionClip Kind, FVBLocomotionClip& In, float StartTime, float BlendIn, float BlendOut, float Rate, int32 Loops)
{
	if (bCarrying)
	{
		bCarrying = false;
		Move->EndGroundCarry();
	}
	if (bCapping)
	{
		bCapping = false;
		Move->ClearGroundSpeedCap();
	}
	const float From = FMath::Clamp(StartTime, 0.f, FMath::Max(In.Length - 0.05f, 0.f));
	// Starting a montage ends the others of its group (one of ours that still plays) over this one's blend-in.
	UAnimMontage* New = Anim->PlaySlotAnimationAsDynamicMontage(In.Anim, SlotName, BlendIn, BlendOut, Rate, Loops, -1.f, From);
	if (!New)
	{
		UE_LOG(LogVaultborn, Warning, TEXT("Locomotion: could not play %s on slot %s"), *GetNameSafe(In.Anim), *SlotName.ToString());
		Forget();
		return;
	}
	Montage = New;
	Clip = Kind;
	Recording = &In;
	PlayRate = Rate;
	EndTime = In.Length * Loops;
	StartedAt = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	bRising = false;
	++Started[static_cast<int32>(Kind)];
	UE_LOG(LogVaultborn, Log, TEXT("Locomotion: %s, %s from %.2f s at rate %.2f (ground speed %.0f, up %.0f)"),
		KindName(Kind), *GetNameSafe(In.Anim), From, Rate, Move->Velocity.Size2D(), Move->Velocity.Z);
}

void UVBLocomotionClipsComponent::Leave(float BlendOut)
{
	if (Montage.IsValid() && Anim)
	{
		Anim->Montage_Stop(BlendOut, Montage.Get());
	}
	Forget();
}

void UVBLocomotionClipsComponent::Forget()
{
	if (bCarrying && Move)
	{
		Move->EndGroundCarry();
	}
	if (bCapping && Move)
	{
		Move->ClearGroundSpeedCap();
	}
	bCarrying = false;
	bCapping = false;
	Clip = EVBLocomotionClip::None;
	Recording = nullptr;
	Montage.Reset();
	bRising = false;
}

void UVBLocomotionClipsComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	Anim = Hero && Hero->GetMesh() ? Hero->GetMesh()->GetAnimInstance() : nullptr;
	if (!Anim || !Move)
	{
		return;
	}
	const bool bGround = Move->IsMovingOnGround();
	const bool bFalling = Move->MovementMode == MOVE_Falling;
	const FVector Velocity = Move->Velocity;
	const float Speed = Velocity.Size2D();
	const bool bInput = !Move->GetCurrentAcceleration().IsNearlyZero();
	const float StoodBefore = StoodSeconds;
	StoodSeconds = (bGround && Speed < 30.f) ? StoodSeconds + DeltaTime : 0.f;
	FallingSeconds = bFalling ? FallingSeconds + DeltaTime : 0.f;

	// A clip of ours that someone else ended (a vault or a dodge started theirs), or that ran out.
	if (Clip != EVBLocomotionClip::None && (!Montage.IsValid() || !Anim->Montage_IsActive(Montage.Get())))
	{
		Forget();
	}
	// Someone else's clip is on the slot (not counting one that is fading out): nothing of ours starts.
	const FAnimMontageInstance* Top = Anim->GetActiveMontageInstance();
	const bool bForeign = Top && Top->Montage != Montage.Get();

	if (VBLocomotionCVars::Clips == 0)
	{
		if (Clip != EVBLocomotionClip::None)
		{
			Leave(0.2f);
		}
	}
	else
	{
		// The clip that plays.
		switch (Clip)
		{
		case EVBLocomotionClip::Stop:
			TickStop(Speed, bInput || !bGround || Move->IsDodging());
			break;
		case EVBLocomotionClip::SprintStart:
			TickSprintStart(Speed, bInput, bGround);
			break;
		case EVBLocomotionClip::Jump:
		case EVBLocomotionClip::Fall:
			TickAir(Velocity, bFalling);
			if (!bFalling && !bGround)
			{
				Leave(0.15f);   // caught a ledge or a wall without a clip of their own
			}
			break;
		case EVBLocomotionClip::Land:
		case EVBLocomotionClip::Roll:
			TickLand(Speed, bInput, bGround);
			break;
		default:
			break;
		}

		// What begins now.
		if (!bForeign)
		{
			if (bWasGround && bFalling)
			{
				// Off the ground: a jump (he goes up), or he ran off an edge (the same clip from its highest point on).
				FVBLocomotionClip& Jump = (Speed >= RunningMinSpeed && JumpRun.IsSet()) ? JumpRun : JumpStand;
				if (Jump.IsSet())
				{
					if (Velocity.Z > 150.f)
					{
						const float LiftOff = Jump.LiftOffTime();
						const float ClipRise = Jump.ApexTime() - LiftOff;
						const float RealRise = Velocity.Z / FMath::Max(-Move->GetGravityZ(), 1.f);
						Play(EVBLocomotionClip::Jump, Jump, LiftOff, 0.08f, 0.25f, FMath::Clamp(ClipRise / FMath::Max(RealRise, 0.05f), 0.7f, 1.6f));
						bRising = true;
					}
					else
					{
						Play(EVBLocomotionClip::Jump, Jump, Jump.ApexTime(), 0.25f, 0.25f, 1.f);
					}
					if (Clip == EVBLocomotionClip::Jump)
					{
						EndTime = Jump.Length - 0.35f;
					}
				}
			}
			else if (bWasFalling && bGround)
			{
				StartLanding(-LastVelocity.Z, Speed, bInput);
			}
			else if (bFalling && Clip == EVBLocomotionClip::None && FallingSeconds > 0.2f && FallLoop.IsSet())
			{
				// In the air with no clip: after a wall jump, a drop from a ledge, a vault that ends in the air.
				Play(EVBLocomotionClip::Fall, FallLoop, 0.f, 0.3f, 0.25f, 1.f, 1000);
			}
			else if (bGround && Clip == EVBLocomotionClip::None && !Move->IsDodging() && !Move->IsCarried())
			{
				// How he moved when the stick was let go. This runs after the game has already braked him for one frame,
				// and at 30 frames a second that one frame takes a jog from 600 to 260 cm/s: judged by the speed left,
				// no stop ever began at that frame rate (found 2026-12-25 in the first run with fixed steps of 1/30 s).
				const FVector Before = LastVelocity.SizeSquared2D() > Velocity.SizeSquared2D() ? LastVelocity : Velocity;
				const float SpeedBefore = Before.Size2D();
				const bool bAhead = FVector::DotProduct(Hero->GetActorForwardVector(), Before.GetSafeNormal2D()) > 0.7f;
				if (bHadInput && !bInput && SpeedBefore >= StopMinSpeed && bAhead)
				{
					// The stick was let go at speed. The clip is entered where its root still has the stop's distance
					// to go (or as far as the game's own braking would take him, if that is further), and from
					// there it carries him: he moves as the recording moves, so the feet it plants stay planted.
					const bool bFromSprint = SpeedBefore >= SprintStopMinSpeed && SprintStop.IsSet();
					FVBLocomotionClip& Stop = bFromSprint ? SprintStop : RunStop;
					if (Stop.IsSet())
					{
						const float Braking = Move->PredictStopDistance(Speed, DeltaTime);
						const float Remaining = FMath::Max(Braking, bFromSprint ? SprintStopDistance : RunStopDistance);
						CarryDirection = Before.GetSafeNormal2D();
						Play(EVBLocomotionClip::Stop, Stop, Stop.TimeAtTravel(FMath::Max(Stop.TotalTravel() - Remaining, 0.f)), 0.12f, 0.3f, 1.f);
						if (Clip == EVBLocomotionClip::Stop)
						{
							bCarrying = true;
							Move->SetGroundCarry(CarryDirection, Stop.SpeedAt(Position()), false);
							EndTime = Stop.StopTime() + (bFromSprint ? SprintStopSettle : RunStopSettle);
							UE_LOG(LogVaultborn, Log, TEXT("Locomotion: let go at %.0f cm/s; the clip carries him %.0f cm more (the game's own braking: %.0f cm) and plays on until %.2f s"), SpeedBefore, Remaining, Braking, EndTime);
						}
					}
				}
				else if (bInput && !Move->WantsToSlowWalk() && StoodBefore >= 0.15f && Speed < 150.f)
				{
					// From a stand into a jog or a sprint. He goes no faster than the clip's legs while it plays.
					// Each gait has its own recording: the sprint's start under a jog reads as a launch that is then
					// taken back, and measured worse than no clip at all (feet 68 + 99 cm against 118 + 23 cm).
					const bool bSprint = Move->WantsToSprint();
					FVBLocomotionClip& Start = bSprint ? SprintStart : RunStart;
					if (Start.IsSet())
					{
						Play(EVBLocomotionClip::SprintStart, Start, SprintStartEntry, 0.15f, 0.3f, 1.f);
						if (Clip == EVBLocomotionClip::SprintStart)
						{
							EndTime = SprintStartEnd;
							StartMaxRate = bSprint ? SprintStartMaxRate : RunStartMaxRate;
							bCapping = true;
							Move->SetGroundSpeedCap(FMath::Max(Start.SpeedAt(SprintStartEntry), 60.f) * StartMaxRate);
						}
					}
				}
			}
		}
	}

	bWasGround = bGround;
	bWasFalling = bFalling;
	bHadInput = bInput;
	LastVelocity = Velocity;
}

void UVBLocomotionClipsComponent::TickStop(float Speed, bool bEnds)
{
	if (bEnds)
	{
		Leave(0.2f);   // he moves on, dodges, or the ground is gone
		return;
	}
	const float Now = Position();
	if (bCarrying)
	{
		if (Now < Recording->StopTime() && Move->IsCarried())
		{
			Move->SetGroundCarry(CarryDirection, Recording->SpeedAt(Now), false);
		}
		else
		{
			// The recording's root has arrived. From here the clip is only the body settling.
			bCarrying = false;
			Move->EndGroundCarry();
		}
	}
	if (Now >= EndTime)
	{
		Leave(0.3f);
	}
}

void UVBLocomotionClipsComponent::TickSprintStart(float Speed, bool bInput, bool bGround)
{
	if (!bGround)
	{
		return;   // a jump: its clip replaces this one below
	}
	if (!bInput)
	{
		Leave(0.15f);
		return;
	}
	if (Move->WantsToSlowWalk())
	{
		Leave(0.25f);
		return;
	}
	const float Now = Position();
	const float Legs = FMath::Max(Recording->SpeedAt(Now), 60.f);   // how fast the recording goes here (cm/s)
	// Into a sprint the start may play faster than into a jog; the key can be pressed or let go on the way.
	StartMaxRate = FMath::FInterpConstantTo(StartMaxRate, Move->WantsToSprint() ? SprintStartMaxRate : RunStartMaxRate, GetWorld()->GetDeltaSeconds(), 2.f);
	// Left when the clip is at its end, or once its legs carry his full speed at about the rate the loops play at.
	const float Limit = Move->GetGroundSpeedLimit();
	if (Now >= EndTime || (Speed >= 0.97f * Limit && Limit / Legs <= StartLeaveRate))
	{
		Leave(0.3f);
		return;
	}
	// He goes no faster than these legs can; the clip plays as fast as he really goes.
	Move->SetGroundSpeedCap(Legs * StartMaxRate);
	SetRate(FMath::Clamp(Speed / Legs, 0.9f, StartMaxRate));
}

void UVBLocomotionClipsComponent::TickAir(const FVector& Velocity, bool bFalling)
{
	if (!bFalling || Clip != EVBLocomotionClip::Jump)
	{
		return;
	}
	if (bRising && Velocity.Z <= 0.f)
	{
		// Past the highest point: the way down is as long as it is, the clip plays at its own speed.
		bRising = false;
		SetRate(1.f);
	}
	if (Position() >= EndTime && FallLoop.IsSet())
	{
		Play(EVBLocomotionClip::Fall, FallLoop, 0.f, 0.3f, 0.25f, 1.f, 1000);
	}
}

void UVBLocomotionClipsComponent::StartLanding(float FallSpeed, float Speed, bool bInput)
{
	if (FallSpeed < LandMinFallSpeed)
	{
		if (Clip != EVBLocomotionClip::None)
		{
			Leave(0.15f);
		}
		return;
	}
	const bool bMoving = Speed >= RunningMinSpeed;
	if (FallSpeed >= RollFallSpeed && (bMoving || bInput) && LandRoll.IsSet())
	{
		// A long fall with speed: he rolls it off. The roll carries him along the way he was going.
		const float Contact = LandRoll.ContactTime();
		const float Rate = FMath::Clamp(Speed / FMath::Max(LandRoll.SpeedAt(Contact + 0.1f), 200.f), 1.f, 1.25f);
		CarryDirection = bMoving ? Move->Velocity.GetSafeNormal2D() : Hero->GetActorForwardVector().GetSafeNormal2D();
		Play(EVBLocomotionClip::Roll, LandRoll, Contact, 0.1f, 0.25f, Rate);
		if (Clip == EVBLocomotionClip::Roll)
		{
			EndTime = Contact + RollSeconds;
			bCarrying = true;
			Move->SetGroundCarry(CarryDirection, LandRoll.SpeedAt(Contact) * Rate, true);
		}
		return;
	}
	if (FallSpeed >= RollFallSpeed && !bSaidNoHeavyLanding)
	{
		bSaidNoHeavyLanding = true;
		UE_LOG(LogVaultborn, Warning, TEXT("Locomotion: a hard landing on the spot (%.0f cm/s down) has no recording of its own in the project; the light landing plays."), FallSpeed);
	}
	FVBLocomotionClip& Land = (bMoving && LandRun.IsSet()) ? LandRun : LandStand;
	if (!Land.IsSet())
	{
		if (Clip != EVBLocomotionClip::None)
		{
			Leave(0.15f);
		}
		return;
	}
	const float Contact = Land.ContactTime();
	const bool bRun = &Land == &LandRun;
	const float Rate = bRun ? FMath::Clamp(Speed / FMath::Max(Land.SpeedAt(Contact + 0.1f), 100.f), 0.85f, 1.35f) : 1.f;
	Play(EVBLocomotionClip::Land, Land, Contact, 0.08f, 0.25f, Rate);
	if (Clip == EVBLocomotionClip::Land)
	{
		EndTime = Contact + (bRun ? LandRunSeconds : LandStandSeconds);
	}
}

void UVBLocomotionClipsComponent::TickLand(float Speed, bool bInput, bool bGround)
{
	if (!bGround)
	{
		return;   // off the ground again (the movement component has let go of him): the jump's clip replaces this one
	}
	const float Now = Position();
	if (Clip == EVBLocomotionClip::Roll)
	{
		if (Now >= EndTime)
		{
			Leave(0.25f);
			return;
		}
		Move->SetGroundCarry(CarryDirection, Recording->SpeedAt(Now) * PlayRate, true);
		return;
	}
	const bool bRun = Recording == &LandRun;
	if (Now >= EndTime)
	{
		Leave(bRun ? 0.25f : 0.3f);
	}
	else if (bRun && !bInput)
	{
		Leave(0.15f);   // landed running and let go: he stops (the stop clip may follow)
	}
	else if (!bRun && bInput && Now >= Recording->ContactTime() + 0.2f)
	{
		Leave(0.2f);    // landed on the spot and has caught his weight: the stick takes him out of it
	}
}
