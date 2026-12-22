// Vaultborn - the hero's animation instance: animation state for the Animation Blueprint, and the weapon hand's grip.

#include "Animation/VBAnimInstance.h"

#include "Animation/AnimNodeBase.h"
#include "BoneContainer.h"
#include "Character/VBCharacter.h"
#include "Movement/VBCharacterMovementComponent.h"
#include "Weapons/VBWeaponComponent.h"

bool FVBAnimInstanceProxy::Evaluate_WithRoot(FPoseContext& Output, FAnimNode_Base* InRootNode)
{
	if (HandPoseAlpha <= UE_KINDA_SMALL_NUMBER || HandPose.IsEmpty() || InRootNode != GetRootNode())
	{
		return false;	// nothing to add: the engine evaluates the graph itself
	}

	EvaluateAnimationNode_WithRoot(Output, InRootNode);

	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	for (const FVBBoneTurn& Entry : HandPose)
	{
		const int32 MeshIndex = Bones.GetPoseBoneIndexForBoneName(Entry.Bone);
		if (MeshIndex == INDEX_NONE)
		{
			continue;
		}
		const FCompactPoseBoneIndex Index = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIndex));
		if (Index.GetInt() == INDEX_NONE)
		{
			continue;	// the bone is not part of this level of detail
		}
		// The pose replaces the clip's finger rotation (it does not add to it): a grip is the same in every clip.
		const FQuat Gripping = Bones.GetRefPoseTransform(Index).GetRotation() * Entry.Turn.Quaternion();
		FTransform& Bone = Output.Pose[Index];
		Bone.SetRotation(FQuat::Slerp(Bone.GetRotation(), Gripping, HandPoseAlpha));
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
}
