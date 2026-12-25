// Vaultborn - the face's animation instance: the body's pose, blinking, eye movement.

#include "Animation/VBFaceAnimInstance.h"

#include "Animation/AnimNodeBase.h"
#include "Animation/Skeleton.h"
#include "BoneContainer.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"

namespace
{
	// The MetaHuman rig's control values this instance writes (0..1 each).
	const FName BlinkLeft(TEXT("CTRL_expressions_eyeBlinkL"));
	const FName BlinkRight(TEXT("CTRL_expressions_eyeBlinkR"));
	const FName LookLeftL(TEXT("CTRL_expressions_eyeLookLeftL"));
	const FName LookLeftR(TEXT("CTRL_expressions_eyeLookLeftR"));
	const FName LookRightL(TEXT("CTRL_expressions_eyeLookRightL"));
	const FName LookRightR(TEXT("CTRL_expressions_eyeLookRightR"));
	const FName LookUpL(TEXT("CTRL_expressions_eyeLookUpL"));
	const FName LookUpR(TEXT("CTRL_expressions_eyeLookUpR"));
	const FName LookDownL(TEXT("CTRL_expressions_eyeLookDownL"));
	const FName LookDownR(TEXT("CTRL_expressions_eyeLookDownR"));

	const FName* const AllControls[] = { &BlinkLeft, &BlinkRight, &LookLeftL, &LookLeftR, &LookRightL, &LookRightR, &LookUpL, &LookUpR, &LookDownL, &LookDownR };

	// One blink: the lids close fast, stay shut for a moment and open more slowly.
	constexpr float BlinkClose = 0.075f;
	constexpr float BlinkShut = 0.03f;
	constexpr float BlinkOpen = 0.15f;
}

bool FVBFaceAnimProxy::Evaluate(FPoseContext& Output)
{
	// The driver's pose, bone by bone by name. A bone the driver has takes the driver's place in the mesh's space;
	// a bone it lacks (every bone of the face itself) keeps its built place on its parent.
	Output.ResetToRefPose();
	FCompactPose& Pose = Output.Pose;
	const FBoneContainer& Bones = Pose.GetBoneContainer();
	TArray<FTransform, TMemStackAllocator<>> InMesh;
	InMesh.SetNumUninitialized(Pose.GetNumBones());
	for (const FCompactPoseBoneIndex Bone : Pose.ForEachBoneIndex())
	{
		const int32 MeshBone = Bones.MakeMeshPoseIndex(Bone).GetInt();
		const int32 Source = DriverBoneOf.IsValidIndex(MeshBone) ? DriverBoneOf[MeshBone] : INDEX_NONE;
		const FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(Bone);
		if (DriverPose.IsValidIndex(Source))
		{
			InMesh[Bone.GetInt()] = DriverPose[Source];
			if (Parent.IsValid())
			{
				Pose[Bone] = DriverPose[Source].GetRelativeTransform(InMesh[Parent.GetInt()]);
				Pose[Bone].NormalizeRotation();
			}
			else
			{
				Pose[Bone] = DriverPose[Source];
			}
		}
		else
		{
			InMesh[Bone.GetInt()] = Parent.IsValid() ? Pose[Bone] * InMesh[Parent.GetInt()] : Pose[Bone];
		}
	}

	// The rig's controls. The post-process blueprint of the face mesh reads them and moves the lids and the eyes.
	Output.Curve.Set(BlinkLeft, Blink);
	Output.Curve.Set(BlinkRight, Blink);
	const float Left = FMath::Clamp(static_cast<float>(Gaze.X), 0.f, 1.f);
	const float Right = FMath::Clamp(static_cast<float>(-Gaze.X), 0.f, 1.f);
	const float Up = FMath::Clamp(static_cast<float>(Gaze.Y), 0.f, 1.f);
	const float Down = FMath::Clamp(static_cast<float>(-Gaze.Y), 0.f, 1.f);
	Output.Curve.Set(LookLeftL, Left);
	Output.Curve.Set(LookLeftR, Left);
	Output.Curve.Set(LookRightL, Right);
	Output.Curve.Set(LookRightR, Right);
	Output.Curve.Set(LookUpL, Up);
	Output.Curve.Set(LookUpR, Up);
	Output.Curve.Set(LookDownL, Down);
	Output.Curve.Set(LookDownR, Down);
	return true;
}

FAnimInstanceProxy* UVBFaceAnimInstance::CreateAnimInstanceProxy()
{
	return new FVBFaceAnimProxy(this);
}

void UVBFaceAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	// The same face blinks at the same moments in every run: tests can compare runs.
	Chance.Initialize(20261225);
	BlinkWait = 1.5f;
	GazeWait = 1.f;
}

void UVBFaceAnimInstance::Follow(USkeletalMeshComponent* InDriver)
{
	Driver = InDriver;
	MappedDriverMesh.Reset();
}

void UVBFaceAnimInstance::BlinkNow()
{
	if (BlinkTime < 0.f)
	{
		BlinkTime = 0.f;
		++BlinkCount;
	}
}

int32 UVBFaceAnimInstance::CountKnownControls(int32& OutAsked) const
{
	OutAsked = UE_ARRAY_COUNT(AllControls);
	const USkeletalMeshComponent* Own = GetSkelMeshComponent();
	const USkeletalMesh* Mesh = Own ? Own->GetSkeletalMeshAsset() : nullptr;
	const USkeleton* Skeleton = Mesh ? Mesh->GetSkeleton() : nullptr;
	int32 Known = 0;
	if (Skeleton)
	{
		for (const FName* Control : AllControls)
		{
			Known += Skeleton->GetCurveMetaData(*Control) != nullptr ? 1 : 0;
		}
	}
	return Known;
}

void UVBFaceAnimInstance::MapBones()
{
	const USkeletalMeshComponent* Own = GetSkelMeshComponent();
	const USkeletalMesh* OwnMesh = Own ? Own->GetSkeletalMeshAsset() : nullptr;
	const USkeletalMesh* DriverMesh = Driver ? Driver->GetSkeletalMeshAsset() : nullptr;
	if (OwnMesh == MappedOwnMesh.Get() && DriverMesh == MappedDriverMesh.Get())
	{
		return;
	}
	MappedOwnMesh = OwnMesh;
	MappedDriverMesh = DriverMesh;
	FVBFaceAnimProxy& Proxy = GetProxyOnGameThread<FVBFaceAnimProxy>();
	Proxy.DriverBoneOf.Reset();
	if (!OwnMesh || !DriverMesh)
	{
		return;
	}
	const FReferenceSkeleton& OwnBones = OwnMesh->GetRefSkeleton();
	const FReferenceSkeleton& DriverBones = DriverMesh->GetRefSkeleton();
	Proxy.DriverBoneOf.Reserve(OwnBones.GetNum());
	for (int32 Bone = 0; Bone < OwnBones.GetNum(); ++Bone)
	{
		Proxy.DriverBoneOf.Add(DriverBones.FindBoneIndex(OwnBones.GetBoneName(Bone)));
	}
}

void UVBFaceAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	MapBones();
	FVBFaceAnimProxy& Proxy = GetProxyOnGameThread<FVBFaceAnimProxy>();
	if (Driver && Driver->IsRegistered())
	{
		// The driver has finished this frame's pose: the face's component ticks after it (AVBCharacter::ApplyBodyLook).
		Proxy.DriverPose = Driver->GetComponentSpaceTransforms();
	}
	else
	{
		Proxy.DriverPose.Reset();
	}

	// Blinking.
	if (BlinkTime < 0.f)
	{
		BlinkWait -= DeltaSeconds;
		if (BlinkWait <= 0.f)
		{
			BlinkTime = 0.f;
			++BlinkCount;
		}
	}
	if (BlinkTime >= 0.f)
	{
		BlinkTime += DeltaSeconds;
		if (BlinkTime < BlinkClose)
		{
			Blink = FMath::SmoothStep(0.f, 1.f, BlinkTime / BlinkClose);
		}
		else if (BlinkTime < BlinkClose + BlinkShut)
		{
			Blink = 1.f;
		}
		else if (BlinkTime < BlinkClose + BlinkShut + BlinkOpen)
		{
			Blink = 1.f - FMath::SmoothStep(0.f, 1.f, (BlinkTime - BlinkClose - BlinkShut) / BlinkOpen);
		}
		else
		{
			Blink = 0.f;
			BlinkTime = -1.f;
			BlinkWait = Chance.FRand() < DoubleBlinkShare ? Chance.FRandRange(0.12f, 0.3f)
				: Chance.FRandRange(BlinkEveryMin, FMath::Max(BlinkEveryMin, BlinkEveryMax));
		}
	}

	// The eyes: they rest on a point, then jump to another (they do not glide). Mostly near straight ahead.
	GazeWait -= DeltaSeconds;
	if (GazeWait <= 0.f)
	{
		const FVector2D Before = GazeTarget;
		const bool bAhead = Chance.FRand() < 0.45f;
		const float Reach = bAhead ? 0.2f : 1.f;
		GazeTarget = FVector2D(Chance.FRandRange(-1.f, 1.f) * GazeRange.X * Reach, Chance.FRandRange(-1.f, 1.f) * GazeRange.Y * Reach);
		GazeWait = Chance.FRandRange(0.7f, 2.8f);
		// A large jump of the eyes usually comes with a blink.
		if (FVector2D::Distance(Before, GazeTarget) > 5.0 && Chance.FRand() < 0.4f)
		{
			BlinkNow();
		}
	}
	constexpr float JumpSpeed = 400.f;      // degrees a second
	Gaze = FMath::Vector2DInterpConstantTo(Gaze, GazeTarget, DeltaSeconds, JumpSpeed);

	Proxy.Blink = Blink;
	Proxy.Gaze = Gaze / FMath::Max(RigFullLookDegrees, 1.f);
}
