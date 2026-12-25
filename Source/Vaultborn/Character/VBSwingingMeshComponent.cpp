// Vaultborn - a skinned part of a character's look that carries chains of loose bones: the hero's coat and its tails.

#include "Character/VBSwingingMeshComponent.h"

#include "Components/CapsuleComponent.h"
#include "Engine/SkinnedAsset.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "ReferenceSkeleton.h"
#include "Vaultborn.h"

namespace VBCoatCVars
{
	static int32 CarriedBlockers = 1;
	static FAutoConsoleVariableRef CVarCarriedBlockers(
		TEXT("vb.Coat.CarriedBlockers"), CarriedBlockers,
		TEXT("1 = the coat's tails are kept off what he carries at his hip (the scabbard). 0 = they are not; how close they come is still measured (for comparing in tests)."),
		ECVF_Default);
}

UVBSwingingMeshComponent::UVBSwingingMeshComponent()
{
	// After the driver's animation, so this frame's pose is taken and not last frame's (Follow also makes the
	// driver's tick a prerequisite of ours).
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

void UVBSwingingMeshComponent::Follow(USkinnedMeshComponent* InDriver, const FVBClothSwing& InSwing)
{
	Driver = InDriver;
	Swing = InSwing;
	DriverBones.Reset();
	Chains.Reset();
	Points.Reset();
	Pairs.Reset();
	Rods.Reset();
	AnchorBone = INDEX_NONE;
	bHang = true;
	const USkinnedAsset* Mesh = GetSkinnedAsset();
	if (!Driver || !Mesh)
	{
		return;
	}
	AddTickPrerequisiteComponent(Driver);

	const FReferenceSkeleton& Skeleton = Mesh->GetRefSkeleton();
	const int32 NumBones = Skeleton.GetNum();
	const TArray<FTransform>& Local = Skeleton.GetRefBonePose();
	// The mesh as it was built, in its own space (a parent always comes before its children).
	TArray<FTransform> Built;
	Built.SetNum(NumBones);
	DriverBones.SetNumUninitialized(NumBones);
	int32 Shared = 0;
	for (int32 Bone = 0; Bone < NumBones; ++Bone)
	{
		const int32 Parent = Skeleton.GetParentIndex(Bone);
		Built[Bone] = Parent >= 0 ? Local[Bone] * Built[Parent] : Local[Bone];
		DriverBones[Bone] = Driver->GetBoneIndex(Skeleton.GetBoneName(Bone));
		Shared += DriverBones[Bone] != INDEX_NONE ? 1 : 0;
	}
	// Two links that bend by an angle between them span 2 * cos(angle / 2) of a link's length.
	LeastSpan = 2.0 * FMath::Cos(FMath::DegreesToRadians(0.5 * FMath::Clamp(Swing.MaxBend, 5.f, 120.f)));
	if (!Swing.BonePrefix.IsNone())
	{
		BuildChains(Skeleton, Built);
	}
	for (const FVBSwingBlocker& Blocker : Swing.Blockers)
	{
		FRod Rod;
		Rod.FromBone = Skeleton.FindBoneIndex(Blocker.FromBone);
		Rod.ToBone = Skeleton.FindBoneIndex(Blocker.ToBone);
		Rod.FromRadius = Blocker.FromRadius;
		Rod.ToRadius = Blocker.ToRadius;
		if (Rod.FromBone == INDEX_NONE || Rod.ToBone == INDEX_NONE)
		{
			UE_LOG(LogVaultborn, Warning, TEXT("%s: blocker %s - %s names a bone the mesh does not have; left out."),
				*GetNameSafe(Mesh), *Blocker.FromBone.ToString(), *Blocker.ToBone.ToString());
			continue;
		}
		Rods.Add(Rod);
	}
	// The chains can swing out past the bounds the mesh was built with.
	SetBoundsScale(1.5f);
	UE_LOG(LogVaultborn, Log, TEXT("%s: follows %s on %d of %d bones; %d loose chain(s) of %d bone(s), %d blocker(s)."),
		*GetNameSafe(Mesh), *GetNameSafe(Driver), Shared, NumBones, Chains.Num(), Points.Num(), Rods.Num());
}

void UVBSwingingMeshComponent::AddCarriedBlocker(const USceneComponent* Part, const FVector& From, const FVector& To, const FVector& Wide, float HalfWide, float HalfThin, bool bOverCloth)
{
	if (!Part || HalfWide <= 0.f || HalfThin <= 0.f)
	{
		return;
	}
	FCarried Thing;
	Thing.Part = Part;
	Thing.LocalFrom = From;
	Thing.LocalTo = To;
	Thing.LocalWide = Wide;
	Thing.HalfWide = HalfWide;
	Thing.HalfThin = HalfThin;
	Thing.bOverCloth = bOverCloth;
	CarriedThings.Add(Thing);
}

float UVBSwingingMeshComponent::TakeLeastCarriedRoom()
{
	const float Least = LeastCarriedRoom;
	LeastCarriedRoom = 1000.f;
	return Least;
}

int32 UVBSwingingMeshComponent::TakeCarriedCrossings()
{
	const int32 Count = CarriedCrossings;
	CarriedCrossings = 0;
	return Count;
}

void UVBSwingingMeshComponent::BuildChains(const FReferenceSkeleton& Skeleton, const TArray<FTransform>& Built)
{
	// The loose bones by their names: <prefix>_<half><chain>_<link>.
	struct FLoose
	{
		TCHAR Half = 0;
		int32 Number = 0;
		int32 Link = 0;
		int32 Bone = INDEX_NONE;
	};
	TArray<FLoose> Loose;
	const FString Prefix = Swing.BonePrefix.ToString() + TEXT("_");
	for (int32 Bone = 0; Bone < Skeleton.GetNum(); ++Bone)
	{
		const FString Name = Skeleton.GetBoneName(Bone).ToString();
		FString Chain, Link;
		if (!Name.StartsWith(Prefix, ESearchCase::IgnoreCase) || !Name.RightChop(Prefix.Len()).Split(TEXT("_"), &Chain, &Link))
		{
			continue;
		}
		if (Chain.Len() < 2 || !FChar::IsAlpha(Chain[0]) || !Chain.Mid(1).IsNumeric() || !Link.IsNumeric())
		{
			continue;
		}
		Loose.Add({ FChar::ToLower(Chain[0]), FCString::Atoi(*Chain.Mid(1)), FCString::Atoi(*Link), Bone });
	}
	Loose.Sort([](const FLoose& A, const FLoose& B)
	{
		return A.Half != B.Half ? A.Half < B.Half : A.Number != B.Number ? A.Number < B.Number : A.Link < B.Link;
	});

	for (int32 Index = 0; Index < Loose.Num();)
	{
		// One chain: links 0, 1, 2 ... each the child of the one before; link 0 hangs from the body.
		int32 End = Index;
		while (End < Loose.Num() && Loose[End].Half == Loose[Index].Half && Loose[End].Number == Loose[Index].Number)
		{
			++End;
		}
		bool bWhole = End - Index >= 2 && Loose[Index].Link == 0;
		for (int32 At = Index + 1; At < End && bWhole; ++At)
		{
			bWhole = Loose[At].Link == Loose[At - 1].Link + 1 && Skeleton.GetParentIndex(Loose[At].Bone) == Loose[At - 1].Bone;
		}
		const int32 HangsFrom = Skeleton.GetParentIndex(Loose[Index].Bone);
		if (AnchorBone == INDEX_NONE && bWhole)
		{
			AnchorBone = HangsFrom;
		}
		if (!bWhole || HangsFrom == INDEX_NONE || HangsFrom != AnchorBone)
		{
			UE_LOG(LogVaultborn, Warning, TEXT("%s: the chain of %s is broken or hangs from another bone than the others; it will not swing."),
				*GetNameSafe(GetSkinnedAsset()), *Skeleton.GetBoneName(Loose[Index].Bone).ToString());
			Index = End;
			continue;
		}
		FChain Chain;
		Chain.First = Points.Num();
		Chain.Num = End - Index;
		Chain.Half = Loose[Index].Half;
		Chain.Number = Loose[Index].Number;
		const FTransform& Anchor = Built[AnchorBone];
		float Whole = 0.f;
		for (int32 At = Index; At < End; ++At)
		{
			FPoint Point;
			Point.Bone = Loose[At].Bone;
			Point.Link = At - Index;
			Point.Rest = Anchor.InverseTransformPosition(Built[Point.Bone].GetLocation());
			Point.BuiltTurn = Anchor.GetRotation().Inverse() * Built[Point.Bone].GetRotation();
			if (At > Index)
			{
				Point.Length = FVector::Dist(Point.Rest, Points.Last().Rest);
				Whole += Point.Length;
			}
			Points.Add(Point);
		}
		// The further down the chain, the further a point may move.
		float Down = 0.f;
		for (int32 At = 1; At < Chain.Num; ++At)
		{
			FPoint& Point = Points[Chain.First + At];
			Down += Point.Length;
			const float Depth = Whole > UE_KINDA_SMALL_NUMBER ? Down / Whole : 1.f;
			Point.Reach = Swing.MaxSwing * FMath::Pow(Depth, 1.6f);
			Point.Inward = Swing.MaxInward * Depth;
		}
		if (Chains.Num() > 0 && Chains.Last().Half == Chain.Half)
		{
			Chain.Before = Chains.Num() - 1;
			Chains.Last().After = Chains.Num();
		}
		Chains.Add(Chain);
		Index = End;
	}

	// The cloth between neighbouring chains, link by link.
	for (const FChain& Chain : Chains)
	{
		if (Chain.After == INDEX_NONE)
		{
			continue;
		}
		const FChain& Next = Chains[Chain.After];
		for (int32 Link = 1; Link < FMath::Min(Chain.Num, Next.Num); ++Link)
		{
			Pairs.Add({ Chain.First + Link, Next.First + Link, static_cast<float>(FVector::Dist(Points[Chain.First + Link].Rest, Points[Next.First + Link].Rest)) });
		}
	}

	// At each link: the middle of all chains there. "Out" is away from that middle, square to the chain's own run.
	int32 Longest = 0;
	for (const FChain& Chain : Chains)
	{
		Longest = FMath::Max(Longest, Chain.Num);
	}
	TArray<FVector> Middle;
	Middle.Init(FVector::ZeroVector, Longest);
	for (int32 Link = 0; Link < Longest && Chains.Num() > 0; ++Link)
	{
		for (const FChain& Chain : Chains)
		{
			Middle[Link] += Points[Chain.First + FMath::Min(Link, Chain.Num - 1)].Rest;
		}
		Middle[Link] /= Chains.Num();
	}
	for (const FChain& Chain : Chains)
	{
		for (int32 At = 0; At < Chain.Num; ++At)
		{
			FPoint& Point = Points[Chain.First + At];
			const int32 Link = FMath::Min(At, Chain.Num - 2);      // the free end turns with the last link
			Point.RestAlong = (Points[Chain.First + Link + 1].Rest - Points[Chain.First + Link].Rest).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
			const FVector Away = Point.Rest - Middle[At];
			Point.RestOut = (Away - Point.RestAlong * (Away | Point.RestAlong)).GetSafeNormal();
			const FVector Across = AcrossChain(Chain, Link, true);
			const FQuat Frame = Across.IsNearlyZero() ? FQuat::Identity : FRotationMatrix::MakeFromXY(Point.RestAlong, Across).ToQuat();
			Point.FrameTurn = Frame.Inverse() * Point.BuiltTurn;
		}
	}
}

FVector UVBSwingingMeshComponent::AcrossChain(const FChain& Chain, int32 Link, bool bAsBuilt) const
{
	const auto Place = [this, Link, bAsBuilt](const FChain& Of)
	{
		const FPoint& Point = Points[Of.First + FMath::Min(Link, Of.Num - 1)];
		return bAsBuilt ? Point.Rest : Point.Now;
	};
	const FChain& From = Chain.Before != INDEX_NONE ? Chains[Chain.Before] : Chain;
	const FChain& To = Chain.After != INDEX_NONE ? Chains[Chain.After] : Chain;
	return Place(To) - Place(From);
}

void UVBSwingingMeshComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	TakePose(DeltaTime);
	// The engine's part: turns BoneSpaceTransforms into what the renderer draws (UPoseableMeshComponent::RefreshBoneTransforms).
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
}

void UVBSwingingMeshComponent::TakePose(float DeltaTime)
{
	const USkinnedAsset* Mesh = GetSkinnedAsset();
	const int32 NumBones = DriverBones.Num();
	if (!Driver || !Mesh || NumBones == 0 || BoneSpaceTransforms.Num() != NumBones || Mesh->GetRefSkeleton().GetNum() != NumBones)
	{
		return;
	}
	const FReferenceSkeleton& Skeleton = Mesh->GetRefSkeleton();
	const TArray<FTransform>& Local = Skeleton.GetRefBonePose();
	const TArray<FTransform>& DriverPose = Driver->GetComponentSpaceTransforms();
	// Every bone the driver has, where the driver has it. A bone the driver lacks stays on its parent as built:
	// what a leader pose does for a follower.
	Pose.SetNumUninitialized(NumBones);
	for (int32 Bone = 0; Bone < NumBones; ++Bone)
	{
		if (DriverPose.IsValidIndex(DriverBones[Bone]))
		{
			Pose[Bone] = DriverPose[DriverBones[Bone]];
		}
		else
		{
			const int32 Parent = Skeleton.GetParentIndex(Bone);
			Pose[Bone] = Parent >= 0 ? Local[Bone] * Pose[Parent] : Local[Bone];
		}
	}
	if (Points.Num() > 0 && Pose.IsValidIndex(AnchorBone))
	{
		SwingChains(DeltaTime);
	}
	for (int32 Bone = 0; Bone < NumBones; ++Bone)
	{
		const int32 Parent = Skeleton.GetParentIndex(Bone);
		BoneSpaceTransforms[Bone] = Parent >= 0 ? Pose[Bone].GetRelativeTransform(Pose[Parent]) : Pose[Bone];
	}
	MarkRefreshTransformDirty();
}

void UVBSwingingMeshComponent::SwingChains(float DeltaTime)
{
	const FTransform& ToWorld = GetComponentTransform();
	const FTransform Anchor = Pose[AnchorBone] * ToWorld;

	// A new start, or a jump to another place (a respawn: faster than anything he does): the chains start from
	// where they rest. A stalled frame is not such a jump: he ran on meanwhile, and the chains catch up from as
	// far behind as they may be (Hold), which reads as a tug; hanging them anew would read as a pop.
	constexpr double FasterThanAnyMove = 5000.0;    // cm/s; his fastest move, the dodge, is under 2000
	const double Speed = FVector::Dist(Anchor.GetLocation(), AnchorLast) / FMath::Max(DeltaTime, 1.f / 240.f);
	if (bHang || Speed > FasterThanAnyMove)
	{
		for (FPoint& Point : Points)
		{
			Point.Now = Point.Before = Point.Target = Point.Stepped = Anchor.TransformPosition(Point.Rest);
		}
		AnchorStepped = Anchor;
		TimeOwed = 0.f;
		bHang = false;
	}
	AnchorLast = Anchor.GetLocation();

	for (FRod& Rod : Rods)
	{
		Rod.From = ToWorld.TransformPosition(Pose[Rod.FromBone].GetLocation());
		Rod.To = ToWorld.TransformPosition(Pose[Rod.ToBone].GetLocation());
	}
	for (FCarried& Thing : CarriedThings)
	{
		const USceneComponent* Part = Thing.Part.Get();
		Thing.bThere = Part != nullptr && Part->IsVisible();
		if (Thing.bThere)
		{
			const FTransform& PartToWorld = Part->GetComponentTransform();
			Thing.From = PartToWorld.TransformPosition(Thing.LocalFrom);
			Thing.To = PartToWorld.TransformPosition(Thing.LocalTo);
			Thing.Along = (Thing.To - Thing.From).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
			const FVector Wide = PartToWorld.TransformVectorNoScale(Thing.LocalWide);
			Thing.Thin = (Thing.Along ^ Wide).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			Thing.Wide = Thing.Thin ^ Thing.Along;
		}
	}
	// The floor the character stands on (the foot of their capsule): tails lie on it, they do not sink into it.
	const ACharacter* Wearer = Cast<ACharacter>(GetOwner());
	bFloor = Wearer != nullptr;
	if (Wearer)
	{
		FloorZ = Wearer->GetActorLocation().Z - Wearer->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 1.5;
	}

	// Steps of a fixed length keep the chains steady at any frame rate (as the sword's ribbon does). In each step
	// a point keeps the speed it had; of the part of it that is swinging against the body some dies down, of all
	// of it the air takes some, and it falls. The air takes by the square of the speed: at TrailSpeed as much as
	// the point's weight adds in a step. (Speeds here are ways per step, so that is Way * |Way| * Weight / TrailWay^2.)
	constexpr float StepSeconds = 1.f / 120.f;
	constexpr int32 MostSteps = 8;
	TimeOwed = FMath::Min(TimeOwed + DeltaTime, MostSteps * StepSeconds);
	const int32 Steps = FMath::FloorToInt32(TimeOwed / StepSeconds);
	TimeOwed -= Steps * StepSeconds;
	const float KeptSwing = FMath::Max(0.f, 1.f - Swing.SwingDamping * StepSeconds);
	const FVector Fall(0.0, 0.0, GetWorld()->GetGravityZ() * Swing.GravityScale * StepSeconds * StepSeconds);
	const double Air = Swing.TrailSpeed > 1.f ? FMath::Abs(Fall.Z) / FMath::Square(Swing.TrailSpeed * StepSeconds) : 0.0;
	for (int32 Step = 1; Step <= Steps; ++Step)
	{
		FTransform At;
		At.Blend(AnchorStepped, Anchor, static_cast<float>(Step) / Steps);
		for (FPoint& Point : Points)
		{
			const FVector Target = At.TransformPosition(Point.Rest);
			const FVector Carried = Target - Point.Stepped;     // how far the body itself moved this point's resting place
			Point.Stepped = Point.Target = Target;
			Point.Out = At.TransformVectorNoScale(Point.RestOut);
			const FVector Moved = Point.Now - Point.Before;
			Point.Before = Point.Now;
			const FVector Way = Carried + (Moved - Carried) * KeptSwing;
			Point.Now = Point.Link == 0 ? Target : Point.Now + Way * (1.0 - FMath::Min(0.5, Air * Way.Size())) + Fall;
		}
		Hold();
	}
	if (Steps > 0)
	{
		AnchorStepped = Anchor;
	}
	else
	{
		// A frame shorter than one step: the chains still hang from where the body is now.
		for (FPoint& Point : Points)
		{
			Point.Target = Anchor.TransformPosition(Point.Rest);
			Point.Out = Anchor.TransformVectorNoScale(Point.RestOut);
			if (Point.Link == 0)
			{
				Point.Now = Point.Target;
			}
		}
		Hold();
	}

	// The bones: each sits on its point and turns with the frame of its link (the way the chain runs there, and
	// the way the cloth runs across to the chains beside it).
	const FQuat AnchorTurn = Anchor.GetRotation();
	double Swung = 0.0;
	double Lifted = 0.0;
	for (const FChain& Chain : Chains)
	{
		for (int32 At = 0; At < Chain.Num; ++At)
		{
			const FPoint& Point = Points[Chain.First + At];
			const int32 Link = FMath::Min(At, Chain.Num - 2);
			FVector Along = Points[Chain.First + Link + 1].Now - Points[Chain.First + Link].Now;
			const FVector Across = AcrossChain(Chain, Link, false);
			FQuat Turn = AnchorTurn * Point.BuiltTurn;
			if (Along.Normalize())
			{
				Turn = Across.IsNearlyZero()
					? FQuat::FindBetweenNormals(AnchorTurn.RotateVector(Point.RestAlong), Along) * Turn     // a chain alone: the shortest turn
					: FRotationMatrix::MakeFromXY(Along, Across).ToQuat() * Point.FrameTurn;
			}
			Pose[Point.Bone] = FTransform(Turn, Point.Now).GetRelativeTransform(ToWorld);
		}
		const FPoint& End = Points[Chain.First + Chain.Num - 1];
		Swung += FVector::Dist(End.Now, End.Target);
		Lifted += End.Now.Z - End.Target.Z;
	}
	SwingAtEnds = Chains.Num() > 0 ? static_cast<float>(Swung / Chains.Num()) : 0.f;
	LiftAtEnds = Chains.Num() > 0 ? static_cast<float>(Lifted / Chains.Num()) : 0.f;
	// As it is drawn this frame: how close the cloth is to what he carries.
	KeepOffCarried(false);
}

void UVBSwingingMeshComponent::Hold()
{
	// The cloth by itself first: how far it may swing, and that it stays one sheet. What this moves a point by is
	// part of its swing: the point keeps the speed.
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		for (FPoint& Point : Points)
		{
			const FVector Off = Point.Now - Point.Target;
			const double Far = Off.Size();
			if (Point.Link > 0 && Far > Point.Reach && Far > UE_KINDA_SMALL_NUMBER)
			{
				Point.Now = Point.Target + Off * (Point.Reach / Far);
			}
		}
		KeepSheet();
	}
	KeepLengths();

	// Then what is in its way: the body behind it, the legs, the floor. The sheet is kept again after every push,
	// so a leg that pushes the hem swings the whole strip out from the hips; it does not tuck the hem up.
	for (FPoint& Point : Points)
	{
		Point.Free = Point.Now;
	}
	for (int32 Pass = 0; Pass < 3; ++Pass)
	{
		// What he carries first and his legs after it: where the two leave the cloth too little room, the cloth
		// stays out of the leg (a leg through the coat shows far more than a coat through a scabbard).
		if (VBCoatCVars::CarriedBlockers != 0)
		{
			KeepOffCarried(true);
		}
		for (FPoint& Point : Points)
		{
			if (Point.Link == 0)
			{
				continue;
			}
			// Not far in toward the body from where it rests.
			const double In = -((Point.Now - Point.Target) | Point.Out);
			if (In > Point.Inward)
			{
				Point.Now += Point.Out * (In - Point.Inward);
			}
			// Out of the legs. A point that got to the body's side of a leg in one fast move is pushed out on the
			// outer side, not through to the other leg.
			for (const FRod& Rod : Rods)
			{
				const FVector Axis = Rod.To - Rod.From;
				const double Span = Axis.SizeSquared();
				const double Part = Span > UE_KINDA_SMALL_NUMBER ? FMath::Clamp(((Point.Now - Rod.From) | Axis) / Span, 0.0, 1.0) : 0.0;
				const FVector Near = Rod.From + Axis * Part;
				const double Radius = FMath::Lerp(Rod.FromRadius, Rod.ToRadius, static_cast<float>(Part)) + Swing.BlockerGap;
				FVector Away = Point.Now - Near;
				if (Away.SizeSquared() >= FMath::Square(Radius))
				{
					continue;
				}
				const double Inside = Away | Point.Out;
				if (Inside < 0.0)
				{
					Away -= Point.Out * (2.0 * Inside);
				}
				if (Away.Normalize())
				{
					Point.Now = Near + Away * Radius;
				}
			}
			if (bFloor && Point.Now.Z < FloorZ)
			{
				Point.Now.Z = FloorZ;
			}
		}
		KeepSheet();
	}
	// Last of all the lengths, so the coat is never drawn shorter than it is (a strip may then lie a little way
	// inside a leg for a moment; a coat that shrinks shows far more).
	KeepLengths();

	// Of the way the body, a leg or the floor moved a point, the point keeps only Bounce as speed: the cloth lies
	// on the leg, it is not kicked off it like a ball. (A point's speed is the way from Before to Now, so moving
	// Before along takes the speed out again.)
	const double Lost = 1.0 - FMath::Clamp(Swing.Bounce, 0.f, 1.f);
	for (FPoint& Point : Points)
	{
		Point.Before += (Point.Now - Point.Free) * Lost;
	}
}

void UVBSwingingMeshComponent::KeepOffCarried(bool bMove)
{
	if (CarriedThings.Num() == 0)
	{
		return;
	}
	// Cloth found on the wrong side of a thing that lies over it, this close to it, got there through it.
	constexpr double Caught = 6.0;
	const auto Check = [this, bMove](FPoint& A, FPoint& B)
	{
		for (const FCarried& Thing : CarriedThings)
		{
			if (!Thing.bThere)
			{
				continue;
			}
			// Measured in the rod's own thicknesses the flat rod is a round one, 1 thick from its axis: there the
			// nearest places of the piece of cloth and of the rod are found. A straight piece stays straight.
			const FVector FlatA = Thing.Flat(A.Now - Thing.From);
			const FVector FlatB = Thing.Flat(B.Now - Thing.From);
			const FVector FlatTo = Thing.Flat(Thing.To - Thing.From);
			FVector FlatOnCloth, FlatOnRod;
			FMath::SegmentDistToSegmentSafe(FlatA, FlatB, FVector::ZeroVector, FlatTo, FlatOnCloth, FlatOnRod);
			const double FlatDistance = FVector::Dist(FlatOnCloth, FlatOnRod);
			// How far along each the two places are, and with that the same places in the world.
			const double FlatRun = (FlatB - FlatA).SizeSquared();
			const double At = FlatRun > UE_KINDA_SMALL_NUMBER ? FMath::Clamp(((FlatOnCloth - FlatA) | (FlatB - FlatA)) / FlatRun, 0.0, 1.0) : 0.5;
			const double FlatSpan = FlatTo.SizeSquared();
			const double Part = FlatSpan > UE_KINDA_SMALL_NUMBER ? FMath::Clamp((FlatOnRod | FlatTo) / FlatSpan, 0.0, 1.0) : 0.0;
			const FVector OnCloth = FMath::Lerp(A.Now, B.Now, At);
			const FVector OnRod = FMath::Lerp(Thing.From, Thing.To, Part);
			FVector Away = OnCloth - OnRod;
			const double Distance = Away.Size();
			if (!bMove)
			{
				// In cm: the way from the rod's surface to the cloth, along the line between the two places.
				LeastCarriedRoom = FMath::Min(LeastCarriedRoom, static_cast<float>(FlatDistance > UE_KINDA_SMALL_NUMBER ? Distance * (1.0 - 1.0 / FlatDistance) : -Thing.HalfThin));
				continue;
			}
			const FVector Out = (A.Out + B.Out).GetSafeNormal();
			const double Outside = Away | Out;
			const bool bInside = FlatDistance < 1.0;
			// Past it: beside the rod (not beyond its ends), on the side away from the body, and near.
			const bool bPast = Thing.bOverCloth && !Out.IsNearlyZero() && Outside > 0.0 && Part > 0.03 && Part < 0.97
				&& Distance < FMath::Max(Thing.HalfWide, Thing.HalfThin) + Caught;
			if (!bInside && !bPast)
			{
				continue;
			}
			if (bPast)
			{
				// Back to the body's side: the same place, mirrored in the cloth's own outward direction.
				Away -= Out * (2.0 * Outside);
				CarriedCrossings += bInside ? 0 : 1;
			}
			if (!Away.Normalize())
			{
				Away = Thing.bOverCloth && !Out.IsNearlyZero() ? -Out : Thing.Thin;
			}
			// The rod's surface that way from its axis.
			const double ToSurface = 1.0 / FMath::Max(Thing.Flat(Away).Size(), UE_KINDA_SMALL_NUMBER);
			const FVector Shift = OnRod + Away * ToSurface - OnCloth;
			// The two ends share the move by how near each is to the place that touches. An end on the hips stays.
			if (A.Link == 0 && B.Link == 0)
			{
				continue;
			}
			if (A.Link == 0)
			{
				B.Now += Shift / FMath::Max(At, 0.3);
			}
			else if (B.Link == 0)
			{
				A.Now += Shift / FMath::Max(1.0 - At, 0.3);
			}
			else
			{
				const double Whole = FMath::Square(1.0 - At) + FMath::Square(At);
				A.Now += Shift * ((1.0 - At) / Whole);
				B.Now += Shift * (At / Whole);
			}
		}
	};
	for (const FChain& Chain : Chains)
	{
		for (int32 At = 1; At < Chain.Num; ++At)
		{
			Check(Points[Chain.First + At - 1], Points[Chain.First + At]);
		}
	}
	for (const FPair& Pair : Pairs)
	{
		Check(Points[Pair.A], Points[Pair.B]);
	}
}

void UVBSwingingMeshComponent::KeepSheet()
{
	constexpr float MostStretch = 1.05f;    // cloth between two chains gives this little
	constexpr float MostBunch = 0.6f;       // and folds up this far
	// Of what a link or a bend is out by, the upper point takes this share and the lower one the rest: the upper
	// one carries more cloth. The point the chain hangs from takes none, it sits on the body.
	constexpr double UpperShare = 0.35;

	for (const FPair& Pair : Pairs)
	{
		const FVector Between = Points[Pair.B].Now - Points[Pair.A].Now;
		const double Distance = Between.Size();
		const double Wanted = FMath::Clamp(Distance, static_cast<double>(Pair.Rest * MostBunch), static_cast<double>(Pair.Rest * MostStretch));
		if (Distance > UE_KINDA_SMALL_NUMBER && Wanted != Distance)
		{
			const FVector Shift = Between * (0.5 * (Distance - Wanted) / Distance);
			Points[Pair.A].Now += Shift;
			Points[Pair.B].Now -= Shift;
		}
	}
	for (const FChain& Chain : Chains)
	{
		// A strip bends, it does not fold: a point and the next but one stay apart.
		for (int32 At = 2; At < Chain.Num; ++At)
		{
			FPoint& Upper = Points[Chain.First + At - 2];
			FPoint& Lower = Points[Chain.First + At];
			const double Least = 0.5 * (Points[Chain.First + At - 1].Length + Lower.Length) * LeastSpan;
			FVector Between = Lower.Now - Upper.Now;
			double Distance = Between.Size();
			if (Distance >= Least)
			{
				continue;
			}
			if (Distance <= UE_KINDA_SMALL_NUMBER)
			{
				// Folded flat onto itself: open it the way it hangs at rest.
				Between = Lower.Target - Upper.Target;
				Distance = Between.Size();
				if (Distance <= UE_KINDA_SMALL_NUMBER)
				{
					continue;
				}
				Upper.Now -= Between * (UE_KINDA_SMALL_NUMBER / Distance);
			}
			const FVector Shift = Between * ((Least - Distance) / Distance);
			const double Share = Upper.Link == 0 ? 0.0 : UpperShare;
			Upper.Now -= Shift * Share;
			Lower.Now += Shift * (1.0 - Share);
		}
		// A link keeps its length.
		for (int32 At = 1; At < Chain.Num; ++At)
		{
			FPoint& Upper = Points[Chain.First + At - 1];
			FPoint& Lower = Points[Chain.First + At];
			const FVector Between = Lower.Now - Upper.Now;
			const double Distance = Between.Size();
			if (Distance > UE_KINDA_SMALL_NUMBER)
			{
				const FVector Shift = Between * ((Distance - Lower.Length) / Distance);
				const double Share = Upper.Link == 0 ? 0.0 : UpperShare;
				Upper.Now += Shift * Share;
				Lower.Now -= Shift * (1.0 - Share);
			}
		}
	}
}

void UVBSwingingMeshComponent::KeepLengths()
{
	for (const FChain& Chain : Chains)
	{
		for (int32 At = 1; At < Chain.Num; ++At)
		{
			FPoint& Point = Points[Chain.First + At];
			const FVector& Above = Points[Chain.First + At - 1].Now;
			const FVector FromAbove = Point.Now - Above;
			const double Length = FromAbove.Size();
			if (Length > UE_KINDA_SMALL_NUMBER)
			{
				Point.Now = Above + FromAbove * (Point.Length / Length);
			}
		}
	}
}
