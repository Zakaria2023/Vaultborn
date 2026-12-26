// Vaultborn - the one-shot clips of ordinary movement. See the header.

#include "Animation/VBLocomotionClipsComponent.h"

#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "Animation/VBAnimInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "HAL/IConsoleManager.h"
#include "Misc/ScopeExit.h"
#include "Movement/VBCharacterMovementComponent.h"
#include "UObject/ConstructorHelpers.h"
#include "Vaultborn.h"

namespace VBLocomotionCVars
{
	static int32 Clips = 1;
	static FAutoConsoleVariableRef CVarClips(
		TEXT("vb.Locomotion.Clips"),
		Clips,
		TEXT("1 = starts, stops, turns on the run, jumps, falls and landings play their recorded clips. 0 = the blend space alone (to compare)."),
		ECVF_Default);

	static int32 Warp = 1;
	static FAutoConsoleVariableRef CVarWarp(
		TEXT("vb.Locomotion.Warp"),
		Warp,
		TEXT("1 = a turn or a stop out of a run lets him run on only as far as the game allows (the recording's steps the old way and the stride are shortened), the pivot plays faster, and the stick steers a turn. 0 = as recorded (to compare)."),
		ECVF_Default);

	static int32 Dump = 0;
	static FAutoConsoleVariableRef CVarDump(
		TEXT("vb.Locomotion.Dump"),
		Dump,
		TEXT("1 = when play begins, the log gets every turn and stop recording's root every tenth of a second (where it is, how fast, how far turned)."),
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
		case EVBLocomotionClip::Turn:        return TEXT("turn");
		default:                             return TEXT("none");
		}
	}

	bool AnySet(const TArray<FVBLocomotionClip>& Family)
	{
		for (const FVBLocomotionClip& Each : Family)
		{
			if (Each.IsSet())
			{
				return true;
			}
		}
		return false;
	}

	/** From yaw A to yaw B the short way (degrees, + = to the right). */
	float TurnBetween(float FromYaw, float ToYaw)
	{
		return FMath::FindDeltaAngleDegrees(FromYaw, ToYaw);
	}
}

// ============================================================================ One recording

void FVBLocomotionClip::Measure()
{
	Travel.Reset();
	Height.Reset();
	Place.Reset();
	Yaw.Reset();
	Ahead.Reset();
	Length = 0.f;
	if (!Anim)
	{
		return;
	}
	Length = Anim->GetPlayLength();
	const int32 Count = FMath::FloorToInt32(Length * 60.f) + 1;
	Travel.Reserve(Count);
	Height.Reserve(Count);
	Place.Reserve(Count);
	Yaw.Reserve(Count);
	FTransform First = FTransform::Identity;
	FVector Prev = FVector::ZeroVector;
	float Way = 0.f;
	float Turned = 0.f;
	float LastYaw = 0.f;
	for (int32 i = 0; i < Count; ++i)
	{
		const FTransform Root = Anim->ExtractRootTrackTransform(FAnimExtractContext(double(i) / 60.0), nullptr);
		const FVector At = Root.GetTranslation();
		if (i == 0)
		{
			First = Root;
		}
		else
		{
			Way += FVector::Dist2D(At, Prev);
		}
		Travel.Add(Way);
		Height.Add(At.Z);
		// The mannequin's mesh faces +Y and has its right at -X; a capsule faces +X and has its right at +Y.
		const FVector Rel = First.GetRotation().UnrotateVector(At - First.GetTranslation());
		Place.Add(FVector2f(float(Rel.Y), float(-Rel.X)));
		const float RawYaw = (First.GetRotation().Inverse() * Root.GetRotation()).Rotator().Yaw;
		Turned += FMath::FindDeltaAngleDegrees(LastYaw, RawYaw);
		LastYaw = RawYaw;
		Yaw.Add(Turned);
		Prev = At;
	}
	const int32 Steps = FMath::FloorToInt32(Length * 30.f) + 1;
	Ahead.Reserve(Steps);
	for (int32 i = 0; i < Steps; ++i)
	{
		Ahead.Add(FeetAhead(Anim, double(i) / 30.0));
	}
	// The balls of the feet over the recording's own ground: the pose's place carried along by the recording's root.
	BallOwn[0].Reset();
	BallOwn[1].Reset();
	const USkeleton* Skeleton = Anim->GetSkeleton();
	if (Skeleton)
	{
		const FReferenceSkeleton& Ref = Skeleton->GetReferenceSkeleton();
		const int32 Balls[2] = { Ref.FindBoneIndex(TEXT("ball_l")), Ref.FindBoneIndex(TEXT("ball_r")) };
		for (int32 Foot = 0; Foot < 2 && Balls[0] > 0 && Balls[1] > 0; ++Foot)
		{
			BallOwn[Foot].Reserve(Count);
			for (int32 i = 0; i < Count; ++i)
			{
				const FAnimExtractContext Context(double(i) / 60.0);
				FTransform FromRoot = FTransform::Identity;
				bool bFirst = true;
				for (int32 Index = Balls[Foot]; Index > 0; Index = Ref.GetParentIndex(Index))
				{
					FTransform Local;
					Anim->GetBoneTransform(Local, FSkeletonPoseBoneIndex(Index), Context, false);
					FromRoot = bFirst ? Local : FromRoot * Local;
					bFirst = false;
				}
				const FTransform Root = Anim->ExtractRootTrackTransform(Context, nullptr);
				const FVector Own = First.GetRotation().UnrotateVector(Root.TransformPosition(FromRoot.GetLocation()) - First.GetTranslation());
				BallOwn[Foot].Add(FVector2f(float(Own.X), float(Own.Y)));
			}
		}
	}
}

float FVBLocomotionClip::OwnFootSpeed(int32 Foot, float Time) const
{
	const TArray<FVector2f>& Table = BallOwn[FMath::Clamp(Foot, 0, 1)];
	if (Table.Num() < 3)
	{
		return 0.f;
	}
	const int32 Index = FMath::Clamp(FMath::RoundToInt32(Time * 60.f), 1, Table.Num() - 2);
	return (Table[Index + 1] - Table[Index - 1]).Size() * 30.f;
}

FVector FVBLocomotionClip::BoneFromRoot(const UAnimSequence* Sequence, FName Bone, double Time)
{
	const USkeleton* Skeleton = Sequence ? Sequence->GetSkeleton() : nullptr;
	if (!Skeleton)
	{
		return FVector::ZeroVector;
	}
	const FReferenceSkeleton& Ref = Skeleton->GetReferenceSkeleton();
	const FAnimExtractContext Context(Time);
	// The bone's transform carried up through its parents, the root itself left out (bone 0), so the recording's
	// travel does not count.
	FTransform Result = FTransform::Identity;
	bool bFirst = true;
	for (int32 Index = Ref.FindBoneIndex(Bone); Index > 0; Index = Ref.GetParentIndex(Index))
	{
		FTransform Local;
		Sequence->GetBoneTransform(Local, FSkeletonPoseBoneIndex(Index), Context, false);
		Result = bFirst ? Local : Result * Local;
		bFirst = false;
	}
	return Result.GetLocation();
}

float FVBLocomotionClip::FeetAhead(const UAnimSequence* Sequence, double Time)
{
	// The mannequin's mesh faces +Y.
	return float(BoneFromRoot(Sequence, TEXT("foot_l"), Time).Y - BoneFromRoot(Sequence, TEXT("foot_r"), Time).Y);
}

float FVBLocomotionClip::At(const TArray<float>& Table, float Time, float PerSecond)
{
	if (Table.Num() == 0)
	{
		return 0.f;
	}
	const float Slot = FMath::Clamp(Time * PerSecond, 0.f, float(Table.Num() - 1));
	const int32 Index = FMath::Clamp(FMath::FloorToInt32(Slot), 0, FMath::Max(Table.Num() - 2, 0));
	const int32 Next = FMath::Min(Index + 1, Table.Num() - 1);
	return FMath::Lerp(Table[Index], Table[Next], Slot - Index);
}

FVector2D FVBLocomotionClip::PlaceAt(float Time) const
{
	if (Place.Num() == 0)
	{
		return FVector2D::ZeroVector;
	}
	const float Slot = FMath::Clamp(Time * 60.f, 0.f, float(Place.Num() - 1));
	const int32 Index = FMath::Clamp(FMath::FloorToInt32(Slot), 0, FMath::Max(Place.Num() - 2, 0));
	const int32 Next = FMath::Min(Index + 1, Place.Num() - 1);
	return FVector2D(FMath::Lerp(Place[Index], Place[Next], Slot - Index));
}

float FVBLocomotionClip::AheadTrendAt(float Time) const
{
	const float From = FMath::Max(Time - 0.05f, 0.f);
	const float To = FMath::Min(Time + 0.05f, Length);
	return To > From ? (AheadAt(To) - AheadAt(From)) / (To - From) : 0.f;
}

float FVBLocomotionClip::MatchCost(float Time, float AheadNow, float TrendNow) const
{
	// Feet the same distance apart can be in two different steps: the left foot going forward or coming back.
	const float Trend = AheadTrendAt(Time);
	const bool bOtherStep = FMath::Abs(TrendNow) > 60.f && FMath::Abs(Trend) > 60.f && (TrendNow > 0.f) != (Trend > 0.f);
	return FMath::Abs(AheadAt(Time) - AheadNow) + (bOtherStep ? 40.f : 0.f);
}

float FVBLocomotionClip::SpeedAt(float Time) const
{
	const float From = FMath::Max(Time - 0.05f, 0.f);
	const float To = FMath::Min(Time + 0.05f, Length);
	return To > From ? (TravelAt(To) - TravelAt(From)) / (To - From) : 0.f;
}

float FVBLocomotionClip::LastTimeAtSpeed(float Speed) const
{
	for (float Time = StopTime(); Time > 0.f; Time -= 1.f / 60.f)
	{
		if (SpeedAt(Time) >= Speed)
		{
			return Time;
		}
	}
	return 0.f;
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

float FVBLocomotionClip::MoveBeginTime() const
{
	for (int32 i = 0; i < Travel.Num(); ++i)
	{
		if (Travel[i] > 1.5f || FMath::Abs(Yaw[i]) > 2.f)
		{
			return FMath::Max(i - 3, 0) / 60.f;
		}
	}
	return 0.f;
}

float FVBLocomotionClip::TurnBeginTime() const
{
	const float Speed = SpeedAtStart();
	for (int32 i = 6; i < Travel.Num(); ++i)
	{
		const float Time = i / 60.f;
		if (SpeedAt(Time) < 0.92f * Speed || FMath::Abs(Yaw[i]) > 4.f)
		{
			return FMath::Max(i - 2, 0) / 60.f;
		}
	}
	return 0.f;
}

float FVBLocomotionClip::AdvanceWarp(float Now, float Goal, float AlongShare, float EaseSeconds, float DeltaSeconds)
{
	const float Target = AlongShare > 0.15f ? Goal : 1.f;
	if (EaseSeconds <= 0.f)
	{
		return Target;
	}
	// A full change (from as recorded to the goal, or back) takes EaseSeconds.
	const float PerSecond = FMath::Max(1.f - FMath::Min(Goal, Now), 0.1f) / EaseSeconds;
	return FMath::FInterpConstantTo(Now, Target, DeltaSeconds, PerSecond);
}

float FVBLocomotionClip::RunOnFrom(float Entry, float Until, float YawShare, float Share, float EaseSeconds, float Rate) const
{
	// The same sums as UVBLocomotionClipsComponent::FollowRoot, a sixtieth of the recording at a time, in a frame
	// whose X is the way the root faces at Entry.
	const float Step = 1.f / 60.f;
	float Along = 0.f, Furthest = 0.f, Facing = 0.f, Now = 1.f;
	for (float Time = Entry; Time < Until - 1.e-4f; Time += Step)
	{
		const float Next = FMath::Min(Time + Step, Until);
		const float ClipYaw = YawAt(Time);
		const float Turn = (YawAt(Next) - ClipYaw) * YawShare;
		const FVector2D Local = (PlaceAt(Next) - PlaceAt(Time)).GetRotated(-ClipYaw);
		const FVector2D World = Local.GetRotated(Facing + 0.5f * Turn);
		Facing += Turn;
		float Forward = static_cast<float>(World.X);
		const float Size = static_cast<float>(World.Size());
		const float AlongShare = Size > 1.e-3f ? FMath::Max(Forward, 0.f) / Size : 0.f;
		Now = AdvanceWarp(Now, Share, AlongShare, EaseSeconds, (Next - Time) / FMath::Max(Rate, 0.1f));
		if (Forward > 0.f)
		{
			Forward *= Now;
		}
		Along += Forward;
		Furthest = FMath::Max(Furthest, Along);
	}
	return Furthest;
}

float FVBLocomotionClip::SteadyTime(float SpeedShare, float YawSlack) const
{
	const float Speed = SpeedAtEnd();
	const float Total = TotalYaw();
	const int32 Last = FMath::Max(Travel.Num() - 1 - FMath::CeilToInt32(EndHold * 60.f), 0);
	for (int32 i = Last; i >= 0; --i)
	{
		if (FMath::Abs(Yaw[i] - Total) > YawSlack || SpeedAt(i / 60.f) < SpeedShare * Speed)
		{
			return FMath::Min(i + 1, Last) / 60.f;
		}
	}
	return 0.f;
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
	auto Load = [](const TCHAR* Name) -> UAnimSequence*
	{
		ConstructorHelpers::FObjectFinder<UAnimSequence> Finder(*FString::Printf(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_%s"), Name));
		return Finder.Object;
	};
	auto Fill = [&Load](TArray<FVBLocomotionClip>& Family, std::initializer_list<const TCHAR*> Names)
	{
		for (const TCHAR* Name : Names)
		{
			Family.AddDefaulted_GetRef().Anim = Load(Name);
		}
	};
	Fill(RunStops, { TEXT("Run_Stop_F_Lfoot"), TEXT("Run_Stop_F_Rfoot") });
	Fill(SprintStops, { TEXT("Sprint_Stop_F_Lfoot"), TEXT("Sprint_Stop_F_Rfoot") });
	Fill(RunStarts, { TEXT("Run_Start_F_Lfoot"), TEXT("Run_Start_F_Rfoot") });
	Fill(SprintStarts, { TEXT("Sprint_Start_F_Lfoot"), TEXT("Sprint_Start_F_Rfoot") });
	Fill(RunRefaces, { TEXT("Run_Reface_Start_F_L_090"), TEXT("Run_Reface_Start_F_R_090"), TEXT("Run_Reface_Start_F_L_180"), TEXT("Run_Reface_Start_F_R_180") });
	Fill(SprintRefaces, { TEXT("Sprint_Reface_Start_F_L_090"), TEXT("Sprint_Reface_Start_F_R_090"), TEXT("Sprint_Reface_Start_F_L_180"), TEXT("Sprint_Reface_Start_F_R_180") });
	Fill(RunTurns, { TEXT("Run_Turn_L_090_Lfoot"), TEXT("Run_Turn_L_090_Rfoot"), TEXT("Run_Turn_R_090_Lfoot"), TEXT("Run_Turn_R_090_Rfoot"),
		TEXT("Run_Turn_L_180_Lfoot"), TEXT("Run_Turn_L_180_Rfoot"), TEXT("Run_Turn_R_180_Lfoot"), TEXT("Run_Turn_R_180_Rfoot") });
	Fill(SprintTurns, { TEXT("Sprint_Turn_L_090_Lfoot"), TEXT("Sprint_Turn_L_090_Rfoot"), TEXT("Sprint_Turn_R_090_Lfoot"), TEXT("Sprint_Turn_R_090_Rfoot"),
		TEXT("Sprint_Turn_L_180_Lfoot"), TEXT("Sprint_Turn_L_180_Rfoot"), TEXT("Sprint_Turn_R_180_Lfoot"), TEXT("Sprint_Turn_R_180_Rfoot") });
	Fill(JumpRuns, { TEXT("Jump_F_Start_Run_Lfoot"), TEXT("Jump_F_Start_Run_Rfoot") });
	JumpStand.Anim = Load(TEXT("Jump_F_Start_Stand_Lfoot"));
	FallLoop.Anim = Load(TEXT("Jump_Loop_Fall"));
	LandRun.Anim = Load(TEXT("Jump_F_Land_Run_Light_Lfoot"));
	LandStand.Anim = Load(TEXT("Jump_F_Land_Stand_Light_Lfoot"));
	LandRunHeavy.Anim = Load(TEXT("Jump_F_Land_Run_Heavy_Lfoot"));
	LandStandHeavy.Anim = Load(TEXT("Jump_F_Land_Stand_Heavy_Lfoot"));
	LandRoll.Anim = Load(TEXT("Jump_F_Land_Roll_Lfoot"));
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
	Move->OnPreMove.BindUObject(this, &UVBLocomotionClipsComponent::PreMove);

	const double Began = FPlatformTime::Seconds();
	int32 Measured = 0;
	for (TArray<FVBLocomotionClip>* Family : { &RunStops, &SprintStops, &RunStarts, &SprintStarts, &RunRefaces, &SprintRefaces, &RunTurns, &SprintTurns, &JumpRuns })
	{
		for (FVBLocomotionClip& Each : *Family)
		{
			Each.Measure();
			++Measured;
		}
	}
	for (FVBLocomotionClip* Each : { &JumpStand, &FallLoop, &LandRun, &LandStand, &LandRunHeavy, &LandStandHeavy, &LandRoll })
	{
		Each->Measure();
		++Measured;
	}
	UE_LOG(LogVaultborn, Log, TEXT("Locomotion clips: %d recordings measured in %.0f ms."), Measured, (FPlatformTime::Seconds() - Began) * 1000.0);
	for (const TArray<FVBLocomotionClip>* Family : { &RunStarts, &SprintStarts, &RunRefaces, &SprintRefaces })
	{
		for (const FVBLocomotionClip& Each : *Family)
		{
			if (Each.IsSet())
			{
				UE_LOG(LogVaultborn, Log, TEXT("Locomotion clips: start %s: moves from %.2f s, turns %.0f deg, steady at %.2f s (%.0f cm/s, %.0f cm from the start); left foot ahead by %.0f cm at its start"),
					*GetNameSafe(Each.Anim), Each.MoveBeginTime(), Each.TotalYaw(), Each.SteadyTime(), Each.SpeedAtEnd(), Each.TravelAt(Each.SteadyTime()), Each.AheadAt(Each.MoveBeginTime()));
			}
		}
	}
	for (const TArray<FVBLocomotionClip>* Family : { &RunTurns, &SprintTurns })
	{
		for (const FVBLocomotionClip& Each : *Family)
		{
			if (Each.IsSet())
			{
				const float Begin = Each.TurnBeginTime();
				const float Steady = Each.SteadyTime(TurnExitSpeedShare);
				UE_LOG(LogVaultborn, Log, TEXT("Locomotion clips: turn %s: runs in at %.0f cm/s, turns %.0f deg from %.2f s to %.2f s (%.2f s, %.0f cm of ground), out at %.0f cm/s; left foot ahead by %.0f cm at its start"),
					*GetNameSafe(Each.Anim), Each.SpeedAtStart(), Each.TotalYaw(), Begin, Steady, Steady - Begin, Each.TravelAt(Steady) - Each.TravelAt(Begin), Each.SpeedAtEnd(), Each.AheadAt(Begin));
			}
		}
	}
	for (const TArray<FVBLocomotionClip>* Family : { &RunStops, &SprintStops })
	{
		for (const FVBLocomotionClip& Each : *Family)
		{
			if (Each.IsSet())
			{
				UE_LOG(LogVaultborn, Log, TEXT("Locomotion clips: stop %s: its root stops at %.2f s after %.0f cm"), *GetNameSafe(Each.Anim), Each.StopTime(), Each.TotalTravel());
			}
		}
	}
}

void UVBLocomotionClipsComponent::DumpClips() const
{
	for (const TArray<FVBLocomotionClip>* Family : { &RunTurns, &SprintTurns, &RunStops, &SprintStops })
	{
		for (const FVBLocomotionClip& Each : *Family)
		{
			if (!Each.IsSet())
			{
				continue;
			}
			FString Table;
			for (float Time = 0.f; Time <= Each.Length; Time += 0.1f)
			{
				const FVector2D Place = Each.PlaceAt(Time);
				Table += FString::Printf(TEXT(" | %.1f: %.0f %.0f, %.0f cm/s, %.0f deg, feet %.0f %.0f"), Time, Place.X, Place.Y, Each.SpeedAt(Time), Each.YawAt(Time),
					Each.OwnFootSpeed(0, Time), Each.OwnFootSpeed(1, Time));
			}
			UE_LOG(LogVaultborn, Display, TEXT("ClipDump: %s (%.2f s)%s"), *GetNameSafe(Each.Anim), Each.Length, *Table);
		}
	}
	UE_LOG(LogVaultborn, Display, TEXT("ClipDump: done"));
}

float UVBLocomotionClipsComponent::Position() const
{
	return Montage.IsValid() && Anim ? Anim->Montage_GetPosition(Montage.Get()) : 0.f;
}

float UVBLocomotionClipsComponent::GetRecordingFootSpeed(int32 Foot) const
{
	return Clip != EVBLocomotionClip::None && Recording ? Recording->OwnFootSpeed(Foot, Position()) * PlayRate : 0.f;
}

bool UVBLocomotionClipsComponent::GetRecordingFootStands(int32 Foot) const
{
	// Only a recording that moves him can say so: its ground is then the game's ground.
	return Clip != EVBLocomotionClip::None && Recording && bFollowing && Recording->HasOwnFootSpeed()
		&& Recording->OwnFootSpeed(Foot, Position()) * PlayRate < FootStandsSpeed;
}

FString UVBLocomotionClipsComponent::Describe() const
{
	return Clip == EVBLocomotionClip::None ? FString(TEXT("no clip"))
		: FString::Printf(TEXT("%s at %.2f s%s"), KindName(Clip), Position(), bFollowing ? TEXT(" (moves him)") : TEXT(""));
}

void UVBLocomotionClipsComponent::Play(EVBLocomotionClip Kind, FVBLocomotionClip& In, float StartTime, float BlendIn, float BlendOut, float Rate, int32 Loops)
{
	StopFollowing();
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
	EntryRate = 1.f;
	EntryAt = From;
	EndTime = In.Length * Loops;
	FollowUntil = 0.f;
	YawScale = 1.f;
	WarpGoal = 1.f;
	bRising = false;
	++Started[static_cast<int32>(Kind)];
	UE_LOG(LogVaultborn, Log, TEXT("Locomotion: %s, %s from %.2f s at rate %.2f (ground speed %.0f, up %.0f; his left foot %.0f cm ahead, the clip's %.0f cm)"),
		KindName(Kind), *GetNameSafe(In.Anim), From, Rate, Move->Velocity.Size2D(), Move->Velocity.Z, AheadNow, In.AheadAt(From));
}

void UVBLocomotionClipsComponent::Leave(float BlendOut, bool bMatchLoop)
{
	if (bMatchLoop && Recording && Move->IsMovingOnGround())
	{
		// The loop underneath takes up the stride this clip is in, the clip ends in this very frame, and what its
		// pose had over the loop's fades out on top of the loop (UVBAnimInstance::HandOver): one body, one stride.
		if (UVBAnimInstance* Instance = Cast<UVBAnimInstance>(Anim))
		{
			// The loop is fitted for the speed he is getting to while the hand-over fades, not for the speed of this
			// instant: a sprint's turn that ends early leaves him at a jog's speed and back at a sprint 0.15 s later.
			// Fitted to the jog's loop, his feet were 35 cm from the sprint loop's that then showed (2026-12-26).
			const float Speed = Move->Velocity.Size2D();
			const bool bDriven = !Move->GetCurrentAcceleration().IsNearlyZero();
			Instance->MatchLocomotionPhase(bDriven ? FMath::Clamp(Move->GetWantedGroundSpeed(), Speed - LoopMatchReach, Speed + LoopMatchReach) : Speed);
			Instance->HandOver(BlendOut);
			BlendOut = 0.f;
		}
	}
	if (bFollowing)
	{
		Move->GrantGroundSpeed(Move->Velocity.Size2D());   // the speed the recording gave him is his to keep
	}
	if (Montage.IsValid() && Anim)
	{
		Anim->Montage_Stop(BlendOut, Montage.Get());
	}
	Forget();
}

void UVBLocomotionClipsComponent::Forget()
{
	StopFollowing();
	Clip = EVBLocomotionClip::None;
	Recording = nullptr;
	Montage.Reset();
	WarpGoal = 1.f;
	bRising = false;
}

void UVBLocomotionClipsComponent::StopFollowing()
{
	if (bFollowing)
	{
		bFollowing = false;
		if (Move)
		{
			Move->EndGroundCarry();
		}
	}
}

void UVBLocomotionClipsComponent::FollowRoot(float DeltaTime, bool bLocksActions)
{
	if (!Recording || DeltaTime <= 0.f)
	{
		return;
	}
	// What the clip shows in this frame is its root's step from where it stands now to where the frame takes it.
	const float Now = Position();
	const float Next = FMath::Min(Now + PlayRate * DeltaTime, Recording->Length);
	const float ClipYaw = Recording->YawAt(Now);
	const float Turn = (Recording->YawAt(Next) - ClipYaw) * YawScale;
	// The step as his body has it (ahead, to his right), then as the world has it from the way he faces.
	const FVector2D Local = (Recording->PlaceAt(Next) - Recording->PlaceAt(Now)).GetRotated(-ClipYaw);
	const float Facing = Hero->GetActorRotation().Yaw;
	FVector Step = FRotator(0.f, Facing + 0.5f * Turn, 0.f).RotateVector(FVector(Local.X, Local.Y, 0.f));
	if (FMath::Abs(Turn) > 0.001f)
	{
		Hero->SetActorRotation(FRotator(0.f, Facing + Turn, 0.f));
	}
	// The run-on the old way is shortened (see GetStrideWarp): only steps that still go that way, never the way back.
	{
		const float Along = static_cast<float>(FVector::DotProduct(Step, WarpAxis));
		const float Size = static_cast<float>(Step.Size2D());
		AlongShareNow = Size > 1.e-3f ? FMath::Max(Along, 0.f) / Size : 0.f;
		WarpNow = FVBLocomotionClip::AdvanceWarp(WarpNow, WarpGoal, AlongShareNow, WarpEase, DeltaTime);
		bWarpAdvanced = true;
		if (Along > 0.f && WarpNow < 0.999f)
		{
			Step -= (1.f - WarpNow) * Along * WarpAxis;
		}
	}
	// Where the recording's turn is stretched or cut to the stick (YawScale), the difference is turned about the foot
	// he stands on, as a man does who turns further or less far over a planted foot: his body swings around it.
	// Turned about the capsule's own axis, the standing foot was dragged around it instead (a stick 135 degrees off
	// played by the half turn's recording: 7 to 10 cm, the hold strained and let go; measured 2026-12-26).
	const float Extra = Turn - (Recording->YawAt(Next) - ClipYaw);
	if (FMath::Abs(Extra) > 0.001f)
	{
		FVector Stands;
		UVBAnimInstance* Instance = Cast<UVBAnimInstance>(Anim);
		if (Instance && Instance->GetStandingPoint(Stands))
		{
			const FVector Arm = (Hero->GetActorLocation() - Stands) * FVector(1., 1., 0.);
			if (Arm.SizeSquared() < FMath::Square(PivotReach))
			{
				Step += FRotator(0.f, Extra, 0.f).RotateVector(Arm) - Arm;
			}
		}
	}
	const float StepSpeed = Step.Size2D() / DeltaTime;
	Move->SetGroundCarry(StepSpeed > 1.f ? Step : Hero->GetActorForwardVector(), StepSpeed > 1.f ? StepSpeed : 0.f, bLocksActions);
	bFollowing = Move->IsCarried();
}

FVBLocomotionClip* UVBLocomotionClipsComponent::PickByFeet(TArray<FVBLocomotionClip>& Family, TFunctionRef<bool(const FVBLocomotionClip&)> Fits,
	TFunctionRef<float(const FVBLocomotionClip&)> EntryTime, float& OutEntry, float EarlySeconds) const
{
	FVBLocomotionClip* Best = nullptr;
	float BestCost = BIG_NUMBER;
	for (FVBLocomotionClip& Each : Family)
	{
		if (!Each.IsSet() || !Fits(Each))
		{
			continue;
		}
		const float Latest = EntryTime(Each);
		const float Earliest = FMath::Max(Latest - EarlySeconds, 0.f);
		for (float Entry = Latest; Entry >= Earliest - 0.001f; Entry -= 1.f / 30.f)
		{
			const float Cost = (bHasAhead ? Each.MatchCost(Entry, AheadNow, TrendNow) : 0.f)
				+ (EarlySeconds > 0.f ? 40.f * (Latest - Entry) / EarlySeconds : 0.f);
			if (Cost < BestCost)
			{
				Best = &Each;
				BestCost = Cost;
				OutEntry = Entry;
			}
			if (EarlySeconds <= 0.f)
			{
				break;
			}
		}
	}
	return Best;
}

// ============================================================================ Before the game moves him

void UVBLocomotionClipsComponent::PreMove(float DeltaTime)
{
	Anim = Hero && Hero->GetMesh() ? Hero->GetMesh()->GetAnimInstance() : nullptr;
	if (!Anim || !Move)
	{
		return;
	}
	const FVector Velocity = Move->Velocity;
	const float Speed = Velocity.Size2D();
	const FVector Accel = Move->GetCurrentAcceleration();
	const bool bInput = !Accel.IsNearlyZero();
	const FVector Wish = bInput ? Accel.GetSafeNormal2D() : FVector::ZeroVector;
	// The stride's shortening goes out by itself in every frame in which no recording's step carried it on.
	ON_SCOPE_EXIT
	{
		if (!bWarpAdvanced)
		{
			WarpNow = FVBLocomotionClip::AdvanceWarp(WarpNow, 1.f, 0.f, WarpEase, DeltaTime);
		}
	};
	bWarpAdvanced = false;
	if (VBLocomotionCVars::Clips == 0)
	{
		StopFollowing();
		bHadInput = bInput;
		return;
	}
	// A clip of ours that someone else ended (a vault or a dodge started theirs), or that ran out.
	if (Clip != EVBLocomotionClip::None && (!Montage.IsValid() || !Anim->Montage_IsActive(Montage.Get())))
	{
		Forget();
	}
	if (Move->IsMovingOnGround())
	{
		PreMoveClip(DeltaTime, Speed, bInput, Wish);
		if (Clip == EVBLocomotionClip::None && !bForeign && !Move->IsDodging() && !Move->IsCarried())
		{
			bool bBegan = false;
			if (bHadInput && !bInput)
			{
				bBegan = TryStop(DeltaTime, Speed, Velocity);
			}
			else if (bInput)
			{
				bBegan = TryTurn(DeltaTime, Speed, Velocity, Wish) || TryStart(Wish);
			}
			if (bBegan && Clip != EVBLocomotionClip::None)
			{
				FollowRoot(DeltaTime, false);
			}
		}
	}
	else
	{
		StopFollowing();
	}
	bHadInput = bInput;
}

void UVBLocomotionClipsComponent::PreMoveClip(float DeltaTime, float Speed, bool bInput, const FVector& Wish)
{
	const float Now = Position();
	switch (Clip)
	{
	case EVBLocomotionClip::Stop:
		if (bInput || Move->IsDodging())
		{
			Leave(0.2f, bInput);   // he moves on, or dodges
			return;
		}
		if (EntryRate > 1.f)
		{
			const float Rate = FMath::Lerp(EntryRate, 1.f, FMath::SmoothStep(0.f, 1.f, (Now - EntryAt) / StopRateEase));
			if (!FMath::IsNearlyEqual(Rate, PlayRate, 0.002f))
			{
				PlayRate = Rate;
				Anim->Montage_SetPlayRate(Montage.Get(), Rate);
			}
		}
		if (bFollowing)
		{
			if (Now < FollowUntil)
			{
				FollowRoot(DeltaTime, false);
			}
			else
			{
				// The recording's root has arrived: from here the clip is only the body settling. What speed the
				// capsule has left from the last step is not the recording's (its feet stand): it ends here.
				StopFollowing();
				Move->Velocity = FVector(0., 0., Move->Velocity.Z);
			}
		}
		if (Now >= EndTime)
		{
			Leave(0.3f);
		}
		return;

	case EVBLocomotionClip::SprintStart:
	{
		if (!bInput)
		{
			Leave(0.15f, true);   // let go again: the stop may follow at once
			return;
		}
		if (Move->WantsToSlowWalk() || Move->IsDodging() || FVector::DotProduct(Wish, WishAtStart) < 0.5f)
		{
			Leave(0.2f, true);    // a walk, a dodge, or the stick swung somewhere else
			return;
		}
		const bool bTurned = FMath::Abs(Recording->YawAt(Now) - Recording->TotalYaw()) < 3.f;
		const float Carried = Recording->SpeedAt(Now) * PlayRate;
		if (Now >= EndTime || (bTurned && Carried >= 0.97f * Move->GetWantedGroundSpeed()))
		{
			Leave(0.3f, true);    // up to speed: the loops take over, in step
			return;
		}
		if (bTurned)
		{
			// The stick steers him while the start drives him.
			const float Facing = Hero->GetActorRotation().Yaw;
			const float Off = TurnBetween(Facing, Wish.Rotation().Yaw);
			const float Steer = FMath::Clamp(Off, -StartSteerRate * DeltaTime, StartSteerRate * DeltaTime);
			if (FMath::Abs(Steer) > 0.01f)
			{
				Hero->SetActorRotation(FRotator(0.f, Facing + Steer, 0.f));
			}
			WishAtStart = Wish;
		}
		FollowRoot(DeltaTime, false);
		return;
	}

	case EVBLocomotionClip::Turn:
	{
		if (!bInput)
		{
			Leave(0.2f, true);
			return;
		}
		if (Move->IsDodging() || FVector::DotProduct(Wish, WishAtStart) < 0.5f)
		{
			Leave(0.2f, true);    // he changed his mind in the middle of it
			return;
		}
		if (Now >= EndTime)
		{
			Leave(0.25f, true);
			return;
		}
		if (VBLocomotionCVars::Warp != 0)
		{
			// The plant and the pivot play faster than recorded: there the root hardly travels, so playing it
			// faster costs no ground and no stride, only waiting.
			const float RunIn = FMath::Max(Recording->SpeedAtStart(), 100.f);
			const float Pivot = 1.f - FMath::SmoothStep(0.45f, 0.75f, Recording->SpeedAt(Now) / RunIn);
			const float Rate = FMath::Lerp(EntryRate, FMath::Max(EntryRate, TurnPivotRate), Pivot);
			if (!FMath::IsNearlyEqual(Rate, PlayRate, 0.002f))
			{
				PlayRate = Rate;
				Anim->Montage_SetPlayRate(Montage.Get(), Rate);
			}
			// The stick still steers. While the recording turns, the rest of its turn is played to end where the
			// stick points now; once it has turned, he is steered as in a start.
			const float Facing = Hero->GetActorRotation().Yaw;
			const float Off = TurnBetween(Facing, Wish.Rotation().Yaw);
			const float Left = Recording->TotalYaw() - Recording->YawAt(Now);
			if (FMath::Abs(Left) > 8.f)
			{
				// Straight back is as much one way round as the other: counted the way the recording turns.
				float Asked = Off;
				if (Asked * Left < 0.f && FMath::Abs(Off) > 150.f)
				{
					Asked += Left > 0.f ? 360.f : -360.f;
				}
				YawScale = FMath::Clamp(Asked / Left, 0.4f, 1.6f);
			}
			else
			{
				YawScale = 1.f;
				const float Steer = FMath::Clamp(Off, -TurnSteerRate * DeltaTime, TurnSteerRate * DeltaTime);
				if (FMath::Abs(Steer) > 0.01f)
				{
					Hero->SetActorRotation(FRotator(0.f, Facing + Steer, 0.f));
				}
			}
			WishAtStart = Wish;
		}
		FollowRoot(DeltaTime, false);
		return;
	}

	case EVBLocomotionClip::Roll:
		if (Now >= EndTime)
		{
			Leave(0.25f, true);
			return;
		}
		FollowRoot(DeltaTime, true);
		return;

	default:
		return;
	}
}

bool UVBLocomotionClipsComponent::TryStop(float DeltaTime, float Speed, const FVector& Velocity)
{
	if (Speed < StopMinSpeed || FVector::DotProduct(Hero->GetActorForwardVector(), Velocity.GetSafeNormal2D()) < 0.7f)
	{
		return false;
	}
	// The stick was let go at speed. The clip is entered where its root still has the stop's distance to go (or as
	// far as the game's own braking would take him, if that is further), and from there it moves him.
	const bool bFromSprint = Speed >= SprintStopMinSpeed && AnySet(SprintStops);
	const float Braking = Move->PredictStopDistance(Speed, DeltaTime);
	const float Remaining = FMath::Max(Braking, bFromSprint ? SprintStopDistance : RunStopDistance);
	// It may be entered a little earlier (StopExtraDistance more ground) where its feet stand more like his own.
	float Entry = 0.f;
	const float Early = StopExtraDistance / FMath::Max(Speed * 0.6f, 100.f);
	FVBLocomotionClip* Stop = PickByFeet(bFromSprint ? SprintStops : RunStops,
		[](const FVBLocomotionClip&) { return true; },
		[this, Remaining, Speed](const FVBLocomotionClip& Each)
		{
			return FMath::Min(Each.TimeAtTravel(FMath::Max(Each.TotalTravel() - Remaining, 0.f)), Each.LastTimeAtSpeed(StopEntrySpeedShare * Speed / StopMaxRate));
		}, Entry, Early);
	if (!Stop)
	{
		return false;
	}
	// Where the recording is entered it already brakes: at its own rate the capsule would lose the difference in
	// one frame (850 to 650 cm/s out of a sprint, measured 2026-12-25: the loop underneath shortens its stride with
	// the speed, and the standing foot jumped 25 cm). So it begins at the rate that gives him the speed he has, and
	// eases to its own within a quarter of a second: the same ground, covered a little sooner.
	const float Rate = FMath::Clamp(Speed / FMath::Max(Stop->SpeedAt(Entry), 100.f), 1.f, StopMaxRate);
	Play(EVBLocomotionClip::Stop, *Stop, Entry, bFromSprint ? 0.2f : 0.15f, 0.3f, Rate);
	if (Clip != EVBLocomotionClip::Stop)
	{
		return false;
	}
	EntryRate = Rate;
	EntryAt = Entry;
	FollowUntil = Stop->StopTime();
	EndTime = FollowUntil + (bFromSprint ? SprintStopSettle : RunStopSettle);
	// He stops within his speed times StopRunOnSeconds, counted from the moment the stick was let go (one frame ago).
	WarpAxis = Velocity.GetSafeNormal2D();
	const float Allowed = FMath::Max(Speed * StopRunOnSeconds - Speed * DeltaTime, 10.f);
	WarpGoal = ShareForRunOn(*Stop, Entry, FollowUntil, 1.f, Allowed, Rate);
	UE_LOG(LogVaultborn, Log, TEXT("Locomotion: let go at %.0f cm/s; the clip takes him %.0f cm more (the game's own braking: %.0f cm), played at %.0f %% of that, and plays on until %.2f s"),
		Speed, Stop->TotalTravel() - Stop->TravelAt(Entry), Braking, 100.f * WarpGoal, EndTime);
	return true;
}

bool UVBLocomotionClipsComponent::TryStart(const FVector& Wish)
{
	if (Move->WantsToSlowWalk() || StoodSeconds < 0.15f)
	{
		return false;
	}
	const bool bSprint = Move->WantsToSprint();
	const float Angle = TurnBetween(Hero->GetActorRotation().Yaw, Wish.Rotation().Yaw);
	FVBLocomotionClip* Start = nullptr;
	float Entry = 0.f;
	float Scale = 1.f;
	if (FMath::Abs(Angle) >= RefaceMinAngle)
	{
		// The stick points somewhere else than he faces: the start that turns first, the recording that turns
		// nearest to what is asked, played to the angle that is asked.
		float BestOff = BIG_NUMBER;
		for (FVBLocomotionClip& Each : bSprint ? SprintRefaces : RunRefaces)
		{
			const float Off = FMath::Abs(TurnBetween(Each.TotalYaw(), Angle));
			if (Each.IsSet() && FMath::Abs(Each.TotalYaw()) > 30.f && Off < BestOff)
			{
				Start = &Each;
				BestOff = Off;
			}
		}
		if (Start)
		{
			// The same turn counted the recording's way round (straight back is as much left as right).
			const float Total = Start->TotalYaw();
			const float Asked = Total + TurnBetween(Total, Angle);
			Scale = FMath::Clamp(Asked / Total, 0.5f, 1.5f);
			Entry = Start->MoveBeginTime();
		}
	}
	if (!Start)
	{
		Start = PickByFeet(bSprint ? SprintStarts : RunStarts,
			[](const FVBLocomotionClip&) { return true; },
			[](const FVBLocomotionClip& Each) { return Each.MoveBeginTime(); }, Entry);
		Scale = 1.f;
	}
	if (!Start)
	{
		return false;
	}
	Play(EVBLocomotionClip::SprintStart, *Start, Entry, 0.15f, 0.3f, bSprint ? SprintStartRate : RunStartRate);
	if (Clip != EVBLocomotionClip::SprintStart)
	{
		return false;
	}
	YawScale = Scale;
	WishAtStart = Wish;
	EndTime = FMath::Min(Start->SteadyTime() + 0.1f, Start->Length - 0.3f);
	UE_LOG(LogVaultborn, Log, TEXT("Locomotion: the stick is %.0f deg off the way he faces; the start turns %.0f deg and moves him until %.2f s at the latest"), Angle, Start->TotalYaw() * Scale, EndTime);
	return true;
}

float UVBLocomotionClipsComponent::ShareForRunOn(const FVBLocomotionClip& In, float Entry, float Until, float YawShare, float AllowedCm, float Rate) const
{
	if (VBLocomotionCVars::Warp == 0 || In.RunOnFrom(Entry, Until, YawShare) <= AllowedCm)
	{
		return 1.f;
	}
	float Low = WarpMinShare, High = 1.f;
	if (In.RunOnFrom(Entry, Until, YawShare, Low, WarpEase, Rate) >= AllowedCm)
	{
		return Low;    // as short as steps may get: he runs on a little further than asked
	}
	for (int32 i = 0; i < 12; ++i)
	{
		const float Mid = 0.5f * (Low + High);
		(In.RunOnFrom(Entry, Until, YawShare, Mid, WarpEase, Rate) > AllowedCm ? High : Low) = Mid;
	}
	return Low;
}

bool UVBLocomotionClipsComponent::TryTurn(float DeltaTime, float Speed, const FVector& Velocity, const FVector& Wish)
{
	if (Speed < TurnMinSpeed)
	{
		return false;
	}
	const float Heading = Velocity.Rotation().Yaw;
	const float Angle = TurnBetween(Heading, Wish.Rotation().Yaw);
	if (FMath::Abs(Angle) < TurnMinAngle)
	{
		return false;
	}
	const bool bSprint = Speed >= SprintStopMinSpeed && AnySet(SprintTurns);
	const float Want = FMath::Abs(Angle) >= TurnBackAngle ? 180.f : 90.f;
	// Straight back is as much a turn over the left as over the right: there the feet decide.
	const bool bEitherSide = FMath::Abs(Angle) > 165.f;
	float Entry = 0.f;
	FVBLocomotionClip* Turn = PickByFeet(bSprint ? SprintTurns : RunTurns,
		[Want, Angle, bEitherSide](const FVBLocomotionClip& Each)
		{
			const float Total = Each.TotalYaw();
			return FMath::Abs(FMath::Abs(Total) - Want) < 25.f && (bEitherSide || (Total > 0.f) == (Angle > 0.f));
		},
		[](const FVBLocomotionClip& Each) { return Each.TurnBeginTime(); }, Entry, TurnEarlySeconds);
	if (!Turn)
	{
		return false;
	}
	const float Rate = FMath::Clamp(Speed / FMath::Max(Turn->SpeedAtStart(), 100.f), 1.f, TurnMaxRate);
	Play(EVBLocomotionClip::Turn, *Turn, Entry, TurnBlendIn, 0.25f, Rate);
	if (Clip != EVBLocomotionClip::Turn)
	{
		return false;
	}
	const float Total = Turn->TotalYaw();
	const float Asked = Total + TurnBetween(Total, Angle);
	YawScale = FMath::Clamp(Asked / Total, 0.6f, 1.45f);
	WishAtStart = Wish;
	EntryRate = Rate;
	const bool bQuick = VBLocomotionCVars::Warp != 0;
	EndTime = FMath::Min(Turn->SteadyTime(bQuick ? TurnExitSpeedShare : 0.8f, bQuick ? TurnExitYawSlack : 3.f), Turn->Length - 0.2f);
	// From the way he runs, not from wherever the game has begun to turn him.
	Hero->SetActorRotation(FRotator(0.f, Heading, 0.f));
	// He runs on the old way for his speed times TurnRunOnSeconds at most, counted from the stick's change (one frame ago).
	WarpAxis = Velocity.GetSafeNormal2D();
	const float Allowed = FMath::Max(Speed * TurnRunOnSeconds - Speed * DeltaTime, 10.f);
	const float Own = Turn->RunOnFrom(Entry, EndTime, YawScale);
	WarpGoal = ShareForRunOn(*Turn, Entry, EndTime, YawScale, Allowed, Rate);
	UE_LOG(LogVaultborn, Log, TEXT("Locomotion: the stick is %.0f deg off the way he runs; the turn goes %.0f deg and moves him until %.2f s; its run-on of %.0f cm is played at %.0f %%"),
		Angle, Total * YawScale, EndTime, Own, 100.f * WarpGoal);
	return true;
}

// ============================================================================ After the game has moved him

void UVBLocomotionClipsComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (VBLocomotionCVars::Dump != 0 && !bDumped)
	{
		bDumped = true;
		DumpClips();
	}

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
	StoodSeconds = (bGround && Speed < 30.f) ? StoodSeconds + DeltaTime : 0.f;
	FallingSeconds = bFalling ? FallingSeconds + DeltaTime : 0.f;

	// His feet as the last frame showed them (this frame's pose is worked out after this).
	{
		const USkeletalMeshComponent* Mesh = Hero->GetMesh();
		const float Ahead = float(Mesh->GetSocketTransform(TEXT("foot_l"), RTS_Component).GetLocation().Y - Mesh->GetSocketTransform(TEXT("foot_r"), RTS_Component).GetLocation().Y);
		if (bHasAhead && DeltaTime > 0.f)
		{
			TrendNow = FMath::Lerp(TrendNow, (Ahead - AheadNow) / DeltaTime, 0.6f);
		}
		AheadNow = Ahead;
		bHasAhead = true;
	}

	// A clip of ours that someone else ended (a vault or a dodge started theirs), or that ran out.
	if (Clip != EVBLocomotionClip::None && (!Montage.IsValid() || !Anim->Montage_IsActive(Montage.Get())))
	{
		Forget();
	}
	// Someone else's clip is on the slot (not counting one that is fading out): nothing of ours starts.
	const FAnimMontageInstance* Top = Anim->GetActiveMontageInstance();
	bForeign = Top && Top->Montage != Montage.Get();
	if (bFollowing && !Move->IsCarried())
	{
		bFollowing = false;   // the movement component let go of him by itself: off the ground, or a dodge
	}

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
		case EVBLocomotionClip::Jump:
		case EVBLocomotionClip::Fall:
			TickAir(Velocity, bFalling);
			if (!bFalling && !bGround)
			{
				Leave(0.15f);   // caught a ledge or a wall without a clip of their own
			}
			break;
		case EVBLocomotionClip::Land:
			TickLand(Speed, bInput, bGround);
			break;
		case EVBLocomotionClip::Stop:
		case EVBLocomotionClip::SprintStart:
		case EVBLocomotionClip::Turn:
		case EVBLocomotionClip::Roll:
			if (!bGround && !bFalling)
			{
				Leave(0.15f);   // a wall or a ledge took him
			}
			break;
		default:
			break;
		}

		// What begins now, from what happened to him in this frame.
		if (!bForeign)
		{
			if (bWasGround && bFalling)
			{
				// Off the ground: a jump (he goes up), or he ran off an edge (the same clip from its highest point on).
				float LiftOff = 0.f;
				FVBLocomotionClip* Running = Speed >= RunningMinSpeed
					? PickByFeet(JumpRuns, [](const FVBLocomotionClip&) { return true; }, [](const FVBLocomotionClip& Each) { return FMath::Max(Each.LiftOffTime() - 0.1f, 0.f); }, LiftOff)
					: nullptr;
				FVBLocomotionClip& Jump = Running ? *Running : JumpStand;
				if (Jump.IsSet())
				{
					if (Velocity.Z > 150.f)
					{
						LiftOff = Jump.LiftOffTime();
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
			else if (bFalling && Clip != EVBLocomotionClip::None && Clip != EVBLocomotionClip::Jump && Clip != EVBLocomotionClip::Fall)
			{
				Leave(0.2f);   // a ground clip, and the ground is gone
			}
		}
	}

	bWasGround = bGround;
	bWasFalling = bFalling;
	LastVelocity = Velocity;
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
		PlayRate = 1.f;
		if (Montage.IsValid())
		{
			Anim->Montage_SetPlayRate(Montage.Get(), 1.f);
		}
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
		// A long fall with speed: he rolls it off. The roll moves him the way he faces from the next frame on.
		const float Contact = LandRoll.ContactTime();
		const float Rate = FMath::Clamp(Speed / FMath::Max(LandRoll.SpeedAt(Contact + 0.1f), 200.f), 1.f, 1.25f);
		if (bMoving)
		{
			Hero->SetActorRotation(FRotator(0.f, Move->Velocity.Rotation().Yaw, 0.f));
		}
		Play(EVBLocomotionClip::Roll, LandRoll, Contact, 0.1f, 0.25f, Rate);
		if (Clip == EVBLocomotionClip::Roll)
		{
			EndTime = Contact + RollSeconds;
		}
		return;
	}
	const bool bHeavy = FallSpeed >= HeavyFallSpeed;
	FVBLocomotionClip* Land = bMoving
		? (bHeavy && LandRunHeavy.IsSet() ? &LandRunHeavy : &LandRun)
		: (bHeavy && LandStandHeavy.IsSet() ? &LandStandHeavy : &LandStand);
	if (!Land->IsSet())
	{
		Land = &LandStand;
	}
	if (!Land->IsSet())
	{
		if (Clip != EVBLocomotionClip::None)
		{
			Leave(0.15f);
		}
		return;
	}
	const float Contact = Land->ContactTime();
	const bool bRun = Land == &LandRun || Land == &LandRunHeavy;
	const float Rate = bRun ? FMath::Clamp(Speed / FMath::Max(Land->SpeedAt(Contact + 0.1f), 100.f), 0.85f, 1.35f) : 1.f;
	Play(EVBLocomotionClip::Land, *Land, Contact, 0.08f, 0.25f, Rate);
	if (Clip == EVBLocomotionClip::Land)
	{
		EndTime = Contact + (Land == &LandRun ? LandRunSeconds : Land == &LandRunHeavy ? LandRunHeavySeconds : Land == &LandStandHeavy ? LandStandHeavySeconds : LandStandSeconds);
	}
}

void UVBLocomotionClipsComponent::TickLand(float Speed, bool bInput, bool bGround)
{
	if (!bGround)
	{
		return;   // off the ground again: the jump's clip replaces this one
	}
	const float Now = Position();
	const bool bRun = Recording == &LandRun || Recording == &LandRunHeavy;
	const bool bHeavy = Recording == &LandRunHeavy || Recording == &LandStandHeavy;
	if (Now >= EndTime)
	{
		Leave(bRun ? 0.25f : 0.3f, bRun);
	}
	else if (bRun && !bInput)
	{
		Leave(0.15f);   // landed running and let go: he stops
	}
	else if (!bRun && bInput && Now >= Recording->ContactTime() + (bHeavy ? 0.45f : 0.2f))
	{
		Leave(0.2f);    // landed on the spot and has caught his weight: the stick takes him out of it
	}
}
