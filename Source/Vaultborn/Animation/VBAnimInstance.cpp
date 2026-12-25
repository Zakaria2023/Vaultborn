// Vaultborn - the hero's animation instance: animation state for the Animation Blueprint, the weapon hand's grip
// and the free hand's rest on the put-away weapon.

#include "Animation/VBAnimInstance.h"

#include "Animation/AnimNodeBase.h"
#include "BoneContainer.h"
#include "Character/VBCharacter.h"
#include "Movement/VBCharacterMovementComponent.h"
#include "TwoBoneIK.h"
#include "Weapons/VBWeapon.h"
#include "Weapons/VBWeaponComponent.h"

namespace
{
	/** The bone in this pose. Not valid: the skeleton, or this level of detail, has no such bone. */
	FCompactPoseBoneIndex FindBone(const FBoneContainer& Bones, FName Name)
	{
		const int32 MeshIndex = Bones.GetPoseBoneIndexForBoneName(Name);
		return MeshIndex == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIndex));
	}

	/** Where a bone is in the mesh's own space: its transform carried up through all its parents. */
	FTransform InMeshSpace(const FCompactPose& Pose, FCompactPoseBoneIndex Bone)
	{
		const FBoneContainer& Bones = Pose.GetBoneContainer();
		FTransform Result = Pose[Bone];
		for (FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(Bone); Parent.IsValid(); Parent = Bones.GetParentBoneIndex(Parent))
		{
			Result *= Pose[Parent];
		}
		return Result;
	}

	/**
	 * Turns finger bones toward a hand pose. The pose replaces the clip's finger rotations (it does not add to
	 * them): a grip is the same in every clip.
	 */
	void LayHandPose(FCompactPose& Pose, const TArray<FVBBoneTurn>& HandPose, float Alpha)
	{
		const FBoneContainer& Bones = Pose.GetBoneContainer();
		for (const FVBBoneTurn& Entry : HandPose)
		{
			const FCompactPoseBoneIndex Index = FindBone(Bones, Entry.Bone);
			if (!Index.IsValid())
			{
				continue;
			}
			const FQuat Posed = Bones.GetRefPoseTransform(Index).GetRotation() * Entry.Turn.Quaternion();
			FTransform& Bone = Pose[Index];
			Bone.SetRotation(FQuat::Slerp(Bone.GetRotation(), Posed, Alpha));
		}
	}

	/**
	 * Bends an arm so that its hand arrives at HandFromAnchor relative to the anchor bone, with the hand turned as
	 * that transform says. The arm is the hand's bone, its parent (forearm) and that one's parent (upper arm).
	 */
	void LayHandOnWeapon(FCompactPose& Pose, FName HandName, FName AnchorName, const FTransform& HandFromAnchor, float Alpha)
	{
		const FBoneContainer& Bones = Pose.GetBoneContainer();
		const FCompactPoseBoneIndex Hand = FindBone(Bones, HandName);
		const FCompactPoseBoneIndex Anchor = FindBone(Bones, AnchorName);
		if (!Hand.IsValid() || !Anchor.IsValid())
		{
			return;
		}
		const FCompactPoseBoneIndex Lower = Bones.GetParentBoneIndex(Hand);
		const FCompactPoseBoneIndex Upper = Lower.IsValid() ? Bones.GetParentBoneIndex(Lower) : Lower;
		const FCompactPoseBoneIndex Shoulder = Upper.IsValid() ? Bones.GetParentBoneIndex(Upper) : Upper;
		if (!Shoulder.IsValid())
		{
			return;
		}

		const FTransform ShoulderAt = InMeshSpace(Pose, Shoulder);
		FTransform UpperAt = Pose[Upper] * ShoulderAt;
		FTransform LowerAt = Pose[Lower] * UpperAt;
		FTransform HandAt = Pose[Hand] * LowerAt;
		const FTransform Goal = HandFromAnchor * InMeshSpace(Pose, Anchor);

		// The elbow goes back and a little outward, away from the body. In the mesh's space +X is the hero's left
		// and +Y is forward, so the arm's side shows in the sign of its X.
		const FVector ArmStart = UpperAt.GetLocation();
		const FVector ElbowToward = ArmStart + FVector(ArmStart.X >= 0.0 ? 16.0 : -16.0, -35.0, -20.0);
		AnimationCore::SolveTwoBoneIK(UpperAt, LowerAt, HandAt, ElbowToward, Goal.GetLocation(), false, 1.0, 1.0);

		// Each bone goes its own way from the clip's rotation to the solved one, so the arm keeps its length while
		// the hand travels. Eased, so the hand neither starts nor lands with a jerk.
		const float Eased = FMath::SmoothStep(0.f, 1.f, Alpha);
		const FQuat UpperTurn = ShoulderAt.GetRotation().Inverse() * UpperAt.GetRotation();
		const FQuat LowerTurn = UpperAt.GetRotation().Inverse() * LowerAt.GetRotation();
		const FQuat HandTurn = LowerAt.GetRotation().Inverse() * Goal.GetRotation();
		Pose[Upper].SetRotation(FQuat::Slerp(Pose[Upper].GetRotation(), UpperTurn, Eased));
		Pose[Lower].SetRotation(FQuat::Slerp(Pose[Lower].GetRotation(), LowerTurn, Eased));
		Pose[Hand].SetRotation(FQuat::Slerp(Pose[Hand].GetRotation(), HandTurn, Eased));
	}


	/** Turns a bone by `Turn`, given in the mesh's own space, about the bone's own place. */
	void TurnInMeshSpace(FCompactPose& Pose, FCompactPoseBoneIndex Bone, const FQuat& Turn)
	{
		const FCompactPoseBoneIndex Parent = Pose.GetBoneContainer().GetParentBoneIndex(Bone);
		const FQuat ParentTurn = Parent.IsValid() ? InMeshSpace(Pose, Parent).GetRotation() : FQuat::Identity;
		FTransform& Local = Pose[Bone];
		Local.SetRotation((ParentTurn.Inverse() * Turn * ParentTurn * Local.GetRotation()).GetNormalized());
	}

	/**
	 * His breath: the chest lifts (the upper spine straightens a little, link by link), the shoulders rise, and
	 * the neck gives the same amount back so that his head and his eyes stay where they were.
	 * Amount: 1 = a full quiet breath.
	 */
	void LayBreath(FCompactPose& Pose, float Amount)
	{
		static const FName Spine[] = { TEXT("spine_03"), TEXT("spine_04"), TEXT("spine_05") };
		static const float SpineDegrees[] = { 0.55f, 0.75f, 0.6f };
		static const FName Neck[] = { TEXT("neck_01"), TEXT("head") };
		static const float NeckShare[] = { 0.65f, 0.35f };
		constexpr float ShoulderDegrees = 1.3f;
		// In the mesh's space +X is his left, +Y forward, +Z up. Which way a positive turn about X or Y goes is
		// asked of the engine once, not assumed: the chest must lift (its top goes back), the shoulders must rise.
		static const float Back = FQuat(FVector::XAxisVector, 0.1f).RotateVector(FVector::UpVector).Y < 0.0 ? 1.f : -1.f;
		static const float LeftUp = FQuat(FVector::YAxisVector, 0.1f).RotateVector(FVector::XAxisVector).Z > 0.0 ? 1.f : -1.f;

		const FBoneContainer& Bones = Pose.GetBoneContainer();
		float Sum = 0.f;
		for (int32 Index = 0; Index < UE_ARRAY_COUNT(Spine); ++Index)
		{
			const FCompactPoseBoneIndex Bone = FindBone(Bones, Spine[Index]);
			if (Bone.IsValid())
			{
				const float Degrees = SpineDegrees[Index] * Amount;
				TurnInMeshSpace(Pose, Bone, FQuat(FVector::XAxisVector, FMath::DegreesToRadians(Degrees) * Back));
				Sum += Degrees;
			}
		}
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const FCompactPoseBoneIndex Bone = FindBone(Bones, Side == 0 ? FName(TEXT("clavicle_l")) : FName(TEXT("clavicle_r")));
			if (Bone.IsValid())
			{
				const float Way = (Side == 0 ? 1.f : -1.f) * LeftUp;
				TurnInMeshSpace(Pose, Bone, FQuat(FVector::YAxisVector, FMath::DegreesToRadians(ShoulderDegrees * Amount) * Way));
			}
		}
		for (int32 Index = 0; Index < UE_ARRAY_COUNT(Neck); ++Index)
		{
			const FCompactPoseBoneIndex Bone = FindBone(Bones, Neck[Index]);
			if (Bone.IsValid())
			{
				TurnInMeshSpace(Pose, Bone, FQuat(FVector::XAxisVector, FMath::DegreesToRadians(-Sum * NeckShare[Index]) * Back));
			}
		}
	}
}

bool FVBAnimInstanceProxy::Evaluate_WithRoot(FPoseContext& Output, FAnimNode_Base* InRootNode)
{
	const bool bGrips = HandPoseAlpha > UE_KINDA_SMALL_NUMBER && !HandPose.IsEmpty();
	const bool bRests = RestAlpha > UE_KINDA_SMALL_NUMBER && !RestHand.IsNone();
	const bool bBreathes = Breath > UE_KINDA_SMALL_NUMBER;
	if ((!bGrips && !bRests && !bBreathes) || InRootNode != GetRootNode())
	{
		return false;	// nothing to add: the engine evaluates the graph itself
	}

	EvaluateAnimationNode_WithRoot(Output, InRootNode);

	// The breath first: the arm that rests on the weapon is solved on the chest as it stands then.
	if (bBreathes)
	{
		LayBreath(Output.Pose, Breath);
	}
	if (bRests)
	{
		LayHandOnWeapon(Output.Pose, RestHand, RestAnchor, RestHandFromAnchor, RestAlpha);
		LayHandPose(Output.Pose, RestHandPose, FMath::SmoothStep(0.f, 1.f, RestAlpha));
	}
	if (bGrips)
	{
		LayHandPose(Output.Pose, HandPose, HandPoseAlpha);
	}
	return true;
}

FAnimInstanceProxy* UVBAnimInstance::CreateAnimInstanceProxy()
{
	return new FVBAnimInstanceProxy(this);
}

void UVBAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();

	Hero = Cast<AVBCharacter>(TryGetPawnOwner());
	HeroMovement = Hero ? Hero->GetVBMovement() : nullptr;
}

void UVBAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	if (!HeroMovement)
	{
		// Editor preview or a non-Vaultborn pawn: stay in the idle defaults.
		return;
	}

	const FVector Velocity = HeroMovement->Velocity;
	HorizontalSpeed = Velocity.Size2D();
	VerticalSpeed = Velocity.Z;
	bHasMoveInput = HorizontalSpeed > 3.f && !HeroMovement->GetCurrentAcceleration().IsNearlyZero();
	bIsSprinting = HeroMovement->IsSprinting();
	bIsDodging = HeroMovement->IsDodging();

	TraversalAction = HeroMovement->GetTraversalAction();
	TraversalProgress = HeroMovement->GetTraversalProgress();
	ShimmyAmount = HeroMovement->GetShimmyAmount();
	WallRunSide = HeroMovement->GetWallRunSide();

	if (HeroMovement->IsTraversing())
	{
		BodyState = EVBAnimBodyState::Traversal;
	}
	else if (HeroMovement->IsHanging())
	{
		BodyState = EVBAnimBodyState::Hang;
	}
	else if (HeroMovement->IsWallRunning())
	{
		BodyState = EVBAnimBodyState::WallRun;
	}
	else if (HeroMovement->IsWallClimbing())
	{
		BodyState = EVBAnimBodyState::WallClimb;
	}
	else if (HeroMovement->IsFalling())
	{
		BodyState = EVBAnimBodyState::Air;
	}
	else
	{
		BodyState = EVBAnimBodyState::Ground;
	}

	// The weapon hand: closed around the grip while the weapon is drawn.
	const UVBWeaponComponent* Weapon = Hero->GetWeaponComponent();
	const UVBWeaponDefinition* Held = Weapon && Weapon->IsDrawn() ? Weapon->GetLoadedDefinition() : nullptr;
	WeaponGripAlpha = FMath::FInterpConstantTo(WeaponGripAlpha, Held ? 1.f : 0.f, DeltaSeconds, 1.f / WeaponGripBlendTime);

	FVBAnimInstanceProxy& Proxy = GetProxyOnGameThread<FVBAnimInstanceProxy>();
	Proxy.HandPoseAlpha = WeaponGripAlpha;
	if (Held && GripPoseSource != Held)
	{
		// Kept after the weapon is put away, so the hand can open again from the same pose.
		Proxy.HandPose = Held->GripPose;
		GripPoseSource = Held;
	}

	// The free hand: on the put-away weapon while he stands or walks, off it for everything livelier.
	const AVBWeapon* Carried = Weapon ? Weapon->GetWeapon() : nullptr;
	const UVBWeaponDefinition* Definition = Weapon ? Weapon->GetLoadedDefinition() : nullptr;
	const FVBWeaponFormData* Rest = nullptr;
	if (Carried && Definition && !Weapon->IsDrawn() && !Carried->IsTransforming())
	{
		const FVBWeaponFormData& Form = Definition->GetForm(Carried->GetForm());
		Rest = Form.RestHand.Bone.IsNone() ? nullptr : &Form;
	}
	const bool bCalm = Rest && BodyState == EVBAnimBodyState::Ground && !bIsDodging && HorizontalSpeed <= WeaponRestMaxSpeed;
	WeaponRestWait = bCalm ? WeaponRestWait + DeltaSeconds : 0.f;
	const bool bRests = bCalm && WeaponRestWait >= WeaponRestDelay;
	WeaponRestAlpha = FMath::FInterpConstantTo(WeaponRestAlpha, bRests ? 1.f : 0.f, DeltaSeconds, 1.f / WeaponRestBlendTime);

	// His breath. Sprinting spends him; standing or walking gives it back. Spent, he breathes faster and deeper.
	const bool bSpending = bIsSprinting && HorizontalSpeed > 500.f;
	Exertion = FMath::Clamp(Exertion + DeltaSeconds * (bSpending ? 1.f / SecondsToSpent : -1.f / SecondsToRested), 0.f, 1.f);
	const float Rate = FMath::Lerp(BreathsPerMinute, BreathsPerMinuteSpent, Exertion) / 60.f;
	BreathPhase += DeltaSeconds * Rate;
	if (BreathPhase >= 1.f)
	{
		BreathPhase = FMath::Frac(BreathPhase);
		++BreathCount;
	}
	// In over the first 0.4 of a breath, out over the rest: breathing out takes longer.
	BreathIn = BreathPhase < 0.4f ? FMath::SmoothStep(0.f, 1.f, BreathPhase / 0.4f) : 1.f - FMath::SmoothStep(0.f, 1.f, (BreathPhase - 0.4f) / 0.6f);
	Proxy.Breath = BreathIn * BreathDepth * FMath::Lerp(1.f, BreathDepthSpent, Exertion);

	Proxy.RestAlpha = WeaponRestAlpha;
	if (Rest && (RestSource != Definition || RestSourceForm != Carried->GetForm()))
	{
		// Kept after the hand has left, so it can travel back from the same place.
		Proxy.RestHand = Rest->RestHand.Bone;
		Proxy.RestAnchor = Rest->Carried.Bone;
		// The weapon hangs at Carried.Offset from its bone, and sits at RestHand.Offset from the hand.
		Proxy.RestHandFromAnchor = Rest->RestHand.Offset.Inverse() * Rest->Carried.Offset;
		Proxy.RestHandPose = Rest->RestHandPose;
		RestSource = Definition;
		RestSourceForm = Carried->GetForm();
	}
}
