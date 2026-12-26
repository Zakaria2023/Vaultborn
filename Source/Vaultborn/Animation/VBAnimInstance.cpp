// Vaultborn - the hero's animation instance: animation state for the Animation Blueprint, the weapon hand's grip,
// the free hand's rest on the put-away weapon, his breath, and his feet held to the ground (foot lock and leg IK).

#include "Animation/VBAnimInstance.h"

#include "Animation/AnimClassInterface.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimNode_AssetPlayerBase.h"
#include "Animation/AnimSequence.h"
#include "Animation/BlendSpace.h"
#include "Animation/VBLocomotionClipsComponent.h"
#include "AnimNodes/AnimNode_Slot.h"
#include "BoneContainer.h"
#include "CollisionQueryParams.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Character/VBCharacter.h"
#include "Movement/VBCharacterMovementComponent.h"
#include "TwoBoneIK.h"
#include "Vaultborn.h"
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

static TAutoConsoleVariable<int32> CVarVBFootLock(
	TEXT("vb.Locomotion.FootLock"), 1,
	TEXT("1: a foot that stands on the ground is held where it stands and the legs reach for the ground under them (slopes, steps). 0: the feet are the clips' own."));

static TAutoConsoleVariable<int32> CVarVBGroundRigInParkour(
	TEXT("vb.Anim.GroundRigInParkour"), 0,
	TEXT("0: the template blueprint's foot rig rests while he vaults, climbs, hangs or runs on a wall. 1: it works there too, as it did until 2026-12-27 (for comparison: it pulls a hanging body down onto a floor close below)."));

namespace
{
	// The foot lock's measures. Heights are the ball of the foot over the height it stands at, which the lock
	// reads off the feet themselves (the lowest each got in the last one to two seconds: the recordings stand
	// 2.5 to 3.7 cm lower than the reference pose, measured 2026-12-25, so no fixed height would do).
	constexpr float FootPlantHeight = 2.f;      // cm: lower than this counts as down ...
	constexpr float FootPlantRise = 60.f;       // ... if it moves up or down by at most this (cm/s) ...
	constexpr float FootPlantSpeed = 220.f;     // ... and over the ground by at most this (cm/s), not gaining
	constexpr float FootTouchHeight = 1.5f;     // cm: this low and this still up and down (FootTouchRise) the foot is on the
	constexpr float FootTouchRise = 40.f;       //     ground whatever the clips say: it is held even while they still move it ...
	constexpr float FootTouchSpeed = 450.f;     // ... at up to this speed (cm/s), not gaining: a foot that comes down sliding
	constexpr float FootLiftHeight = 3.5f;      // cm: higher than this is lifted
	constexpr float FootLiftRise = 110.f;       // cm/s upward: lifting
	constexpr float FootSwingSpeed = 550.f;     // cm/s over the ground: the clip swings the foot on, the hold ends
	constexpr float FootOwnSpeed = 150.f;       // cm/s: a recording that moves its foot this fast over its own ground is stepping; no hold
	constexpr float FootHeelUp = 7.f;           // cm, the ankle over where it stands at rest: the heel is up, the foot about to leave
	constexpr float FootSwingSpeedHeelUp = 150.f; // cm/s and gaining: with the heel up the hold ends this early, or the foot would stick as it leaves
	constexpr float FootGaining = 25.f;         // cm/s more than the frame before: gaining speed
	constexpr float FootMaxPull = 18.f;         // cm: further than this no foot is pulled; the hold is let go (and counted)
	constexpr float FootPullEase = 0.07f;       // s: a foot let go returns to the clip with this time constant (95 % in 0.2 s)
	constexpr float StrideEase = 0.08f;         // s: a foot let go returns to its shortened reach with this time constant
	constexpr float FootTeleport = 60.f;        // cm: a hold further away than this was left behind by a teleport
	constexpr float GroundMost = 25.f;          // cm: a foot is raised or lowered to the ground by this much at most
	constexpr float GroundEase = 14.f;          // 1/s
	constexpr float PelvisMostPull = 8.f;       // cm: the hips go this far toward a held foot the leg cannot reach
	constexpr float PelvisEase = 16.f;          // 1/s
	constexpr float FootTiltMost = 28.f;        // degrees: the sole follows the ground's slope up to this

	struct FVBLeg
	{
		FCompactPoseBoneIndex Thigh{ INDEX_NONE }, Calf{ INDEX_NONE }, Foot{ INDEX_NONE }, Ball{ INDEX_NONE };
		FTransform ThighAt, CalfAt, FootAt;   // in the mesh's space, as the clip has them
		FVector BallAt = FVector::ZeroVector;
		FVector Goal = FVector::ZeroVector;   // where the ankle is to go, in the mesh's space
		FQuat Tilt = FQuat::Identity;
		bool bValid = false;
	};

	/** Where a bone lies in the mesh's space in the reference pose. */
	FVector InMeshSpaceAtRest(const FBoneContainer& Bones, FCompactPoseBoneIndex Bone)
	{
		FTransform Result = Bones.GetRefPoseTransform(Bone);
		for (FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(Bone); Parent.IsValid(); Parent = Bones.GetParentBoneIndex(Parent))
		{
			Result *= Bones.GetRefPoseTransform(Parent);
		}
		return Result.GetLocation();
	}
}

/**
 * The feet on the ground. Three things, all after the clips have had their say:
 *
 *  1. A foot that stands is held where it stands. Clips and the capsule never agree to the centimetre (two clips
 *     cross-fade, a recording hands over to the loop, the capsule brakes on its own curve): without this the
 *     standing foot creeps over the ground. The ball of the foot is what is held, in the world, level only; its
 *     height and the foot's roll from heel to toe stay the clip's. The hold begins when the clip brings the ball
 *     down and almost still, and ends when the clip lifts it or swings it on. A foot is never pulled further than
 *     FootMaxPull: beyond that the hold is let go and counted (the clips disagree with the capsule by more than a
 *     leg should hide). Let go, the foot returns to the clip within a fifth of a second, never at once.
 *  2. Each foot is raised or lowered to the ground under it (slopes, steps), the sole follows the slope, and the
 *     hips come down to the lower foot.
 *  3. The leg reaches its ankle's goal by bending at the knee (two-bone IK). The knee keeps the side it points to
 *     in the clip, the leg is never stretched: where it is too short the hips give toward the foot, up to
 *     PelvisMostPull.
 *
 * Nothing here waits for anything: it works on the pose of the very frame, so the controls lose no time to it.
 */
void FVBAnimInstanceProxy::LayFeet(FCompactPose& Pose)
{
	static const FName Names[2][4] = {
		{ TEXT("thigh_l"), TEXT("calf_l"), TEXT("foot_l"), TEXT("ball_l") },
		{ TEXT("thigh_r"), TEXT("calf_r"), TEXT("foot_r"), TEXT("ball_r") } };
	const FBoneContainer& Bones = Pose.GetBoneContainer();
	const FCompactPoseBoneIndex Pelvis = FindBone(Bones, TEXT("pelvis"));
	if (!Pelvis.IsValid())
	{
		return;
	}
	// The state moves on once a frame, however often the pose is asked for.
	const bool bNewFrame = FeetFrame != FeetFrameDone;
	FeetFrameDone = FeetFrame;
	const float Step = bNewFrame ? FMath::Clamp(FeetDeltaSeconds, 0.f, 0.1f) : 0.f;
	const float Weight = FMath::SmoothStep(0.f, 1.f, FeetWeight);

	// The stride's shortening. Where a turn or a stop lets him run on less far than its recording does, the capsule
	// takes only a share of the recording's steps along one way of the world (StrideAxis); the feet must cover as
	// much less ground, or a standing foot slides (a recorded stride of 150 cm that carries him 75 cm would slide
	// it 75 cm). Each foot therefore carries an offset along that way, Foot.Stride:
	//   - A foot in the air goes where its reach from the hips, played at the share, puts it: it comes down nearer.
	//   - A foot that is held gets back exactly what the capsule's step lost, frame by frame, so it stands however
	//     the share changes meanwhile. (Scaling its reach as well moved a foot planted far out by a quarter of a
	//     metre when the share came in, measured 2026-12-26: the hold strained and let go.)
	//   - From one to the other nothing jumps: what the two differ by at the change fades out with StrideEase.
	// The hips take part: how far the clip has them from where they rest over the capsule, along that way, is played
	// at the share too. A sprint's stop throws them 41 cm ahead of the capsule; left at full size beside a capsule
	// that stops sooner, the body would still be seen to lunge as far as before.
	// Everything below works on the feet and hips so moved.
	const FVector HipAt = InMeshSpace(Pose, Pelvis).GetLocation();
	const FVector StrideWay = FVector(StrideAxis.X, StrideAxis.Y, 0.).GetSafeNormal();   // the world's, level
	const float Shortening = StrideWay.IsNearlyZero() ? 0.f : FMath::Clamp(1.f - StrideShare, 0.f, 1.f);
	const float HipAlong = FVector::DotProduct(MeshToWorld.TransformVectorNoScale(HipAt), StrideWay);
	const float HipRest = FVector::DotProduct(MeshToWorld.TransformVectorNoScale(InMeshSpaceAtRest(Bones, Pelvis)), StrideWay);
	const FVector StrideHips = MeshToWorld.InverseTransformVectorNoScale(-Shortening * (HipAlong - HipRest) * StrideWay);   // mesh space
	const bool bNewWay = bNewFrame && FVector::DotProduct(StrideWay, StrideWayBefore) < 0.999;
	if (bNewFrame)
	{
		StrideWayBefore = StrideWay;
	}

	FVBLeg Legs[2];
	for (int32 i = 0; i < 2; ++i)
	{
		FVBLeg& Leg = Legs[i];
		FFoot& Foot = Feet[i];
		Leg.Thigh = FindBone(Bones, Names[i][0]);
		Leg.Calf = FindBone(Bones, Names[i][1]);
		Leg.Foot = FindBone(Bones, Names[i][2]);
		Leg.Ball = FindBone(Bones, Names[i][3]);
		if (!Leg.Thigh.IsValid() || !Leg.Calf.IsValid() || !Leg.Foot.IsValid() || !Leg.Ball.IsValid())
		{
			Foot.bLocked = false;
			Foot.Pull = FVector::ZeroVector;
			continue;
		}
		Leg.bValid = true;
		Leg.ThighAt = InMeshSpace(Pose, Leg.Thigh);
		Leg.CalfAt = Pose[Leg.Calf] * Leg.ThighAt;
		Leg.FootAt = Pose[Leg.Foot] * Leg.CalfAt;
		Leg.BallAt = (Pose[Leg.Ball] * Leg.FootAt).GetLocation();

		// Where the pose has the ball of the foot (the pull is counted from here), and where the graph alone has it
		// (whether the foot stands is judged by that).
		const FVector Clip = bHandingOver ? GraphBall[i] + FootRest[i] * HandOverShare : Leg.BallAt;   // mesh space
		if (bNewFrame)
		{
			// The clip's ball of the foot from the mesh's origin, turned as the world is: a foot that stands in the
			// recording moves in this by the recording's own step, the other way.
			const FVector Turned = MeshToWorld.TransformVectorNoScale(Clip);
			const FVector Goal = -Shortening * (FVector::DotProduct(Turned, StrideWay) - HipRest) * StrideWay;
			if (Foot.bLocked && Foot.bHasClipBefore)
			{
				Foot.Stride -= Shortening * FVector::DotProduct(Turned - Foot.ClipBefore, StrideWay) * StrideWay;
			}
			else
			{
				const FVector Off = bNewWay ? Foot.Stride - Goal : (Foot.Stride - Foot.StrideGoal) * FMath::Exp(-Step / StrideEase);
				Foot.Stride = Goal + Off;
			}
			Foot.StrideGoal = Goal;
			Foot.ClipBefore = Turned;
			Foot.bHasClipBefore = true;
		}
		const FVector StrideInMesh = MeshToWorld.InverseTransformVectorNoScale(Foot.Stride);
		const FVector Reference = Clip + StrideInMesh;   // mesh space
		const FVector Ball = MeshToWorld.TransformPosition(Reference);
		const FVector Judged = (bHasGraphBall ? GraphBall[i] : Leg.BallAt) + StrideInMesh;
		const FVector JudgedInWorld = MeshToWorld.TransformPosition(Judged);
		if (bNewFrame)
		{
			Foot.LowSeconds += Step;
			if (Foot.LowSeconds >= 1.f)
			{
				Foot.LowBefore = Foot.LowNow;
				Foot.LowNow = 1.e6f;
				Foot.LowSeconds = 0.f;
			}
			Foot.LowNow = FMath::Min(Foot.LowNow, static_cast<float>(Judged.Z));
			Foot.Low = FMath::Min(Foot.LowNow, Foot.LowBefore);
		}
		const float Height = Judged.Z - Foot.Low;
		const float Heel = Leg.FootAt.GetLocation().Z - InMeshSpaceAtRest(Bones, Leg.Foot).Z;
		if (bNewFrame)
		{
			const bool bMeasured = Foot.bHasBefore && Step > 0.f;
			const float Speed = bMeasured ? FVector::Dist2D(JudgedInWorld, Foot.BallBefore) / Step : 0.f;
			const float Rise = bMeasured ? (Height - Foot.HeightBefore) / Step : 0.f;
			Foot.BallBefore = JudgedInWorld;
			Foot.HeightBefore = Height;
			const bool bGaining = Speed > Foot.SpeedBefore + FootGaining;
			Foot.SpeedBefore = Speed;
			Foot.bHasBefore = true;
			Foot.SpeedSeen = Speed;
			Foot.RiseSeen = Rise;
			Foot.HeightSeen = Height;
			Foot.HeelSeen = Heel;

			if (FeetWeight <= 0.f)
			{
				Foot.bLocked = false;
				Foot.Pull = FVector::ZeroVector;
			}
			else if (Foot.bLocked)
			{
				const FVector Pull = (Foot.LockBall - Ball) * FVector(1., 1., 0.);
				if (Pull.Size() > FootTeleport)
				{
					Foot.bLocked = false;
					Foot.Pull = FVector::ZeroVector;
				}
				else if (Height > FootLiftHeight || Rise > FootLiftRise || Speed > FootSwingSpeed || RecordingFootSpeed[i] > FootOwnSpeed
					|| (Heel > FootHeelUp && bGaining && Speed > FootSwingSpeedHeelUp && !bRecordingFootStands[i]))
				{
					Foot.bLocked = false;   // the clip takes the foot off the ground; what pull is left eases out below
				}
				else if (Pull.Size() > FootMaxPull)
				{
					Foot.bLocked = false;
					++FootHoldsStrained;
					Foot.Pull = Pull.GetClampedToMaxSize(FootMaxPull);
				}
				else
				{
					Foot.Pull = Pull;
					FootFurthestPull = FMath::Max(FootFurthestPull, static_cast<float>(Pull.Size()));
				}
			}
			else if (bMeasured && !bGaining && RecordingFootSpeed[i] <= FootOwnSpeed
				&& ((Height < FootPlantHeight && FMath::Abs(Rise) < FootPlantRise && Speed < FootPlantSpeed)
					|| (Height < FootTouchHeight && FMath::Abs(Rise) < FootTouchRise && Speed < FootTouchSpeed)))
			{
				// Held where it is shown right now (the clip's place plus what pull is left), so nothing jumps.
				Foot.bLocked = true;
				Foot.LockBall = Ball + Foot.Pull;
				++FootHolds;
			}
			if (!Foot.bLocked)
			{
				Foot.Pull *= FMath::Exp(-Step / FootPullEase);
			}
			// The ground under the foot, eased: a step's edge must not snap the leg.
			const float Ease = FMath::Clamp(Step * GroundEase, 0.f, 1.f);
			Foot.Ground = FMath::Lerp(Foot.Ground, FeetWeight > 0.f ? FMath::Clamp(GroundUnderFoot[i], -GroundMost, GroundMost) : 0.f, Ease);
			Foot.Normal = FMath::Lerp(Foot.Normal, FeetWeight > 0.f ? GroundNormal[i] : FVector::UpVector, Ease).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		}

		const FVector Pull = Foot.Pull * Weight;
		Foot.ShownBall = Ball + Pull;
		if (bNewFrame)
		{
			Foot.ShownInMeshBefore = Foot.ShownInMesh;
			Foot.ShownInMesh = Reference + MeshToWorld.InverseTransformVectorNoScale(Pull);
		}
		// The ankle goes where the ball of the foot is to be, the foot carried along as it is.
		Leg.Goal = Leg.FootAt.GetLocation() + (Reference - Leg.BallAt) + MeshToWorld.InverseTransformVectorNoScale(Pull) + FVector(0., 0., Foot.Ground * Weight);

		// The sole follows the slope: fully on the ground, less the higher the clip lifts the foot.
		const FVector Facing = MeshToWorld.InverseTransformVectorNoScale(Foot.Normal);
		const float Near = Weight * (1.f - FMath::Clamp((Height - 4.f) / 16.f, 0.f, 1.f));
		const float Angle = FMath::Min(FMath::Acos(FMath::Clamp(static_cast<float>(Facing.Z), -1.f, 1.f)), FMath::DegreesToRadians(FootTiltMost)) * Near;
		const FVector Axis = FVector::CrossProduct(FVector::UpVector, Facing).GetSafeNormal();
		Leg.Tilt = Angle > 0.002f && !Axis.IsNearlyZero() ? FQuat(Axis, Angle) : FQuat::Identity;
	}

	// The hips: down to the lower foot, and toward a held foot that the leg cannot reach.
	const float Drop = FMath::Min3(Feet[0].Ground, Feet[1].Ground, 0.f) * Weight;
	FVector Reach = FVector::ZeroVector;
	int32 Short = 0;
	for (const FVBLeg& Leg : Legs)
	{
		if (!Leg.bValid)
		{
			continue;
		}
		const FVector Hip = Leg.ThighAt.GetLocation() + StrideHips + FVector(0., 0., Drop);
		const double Length = FVector::Dist(Leg.ThighAt.GetLocation(), Leg.CalfAt.GetLocation()) + FVector::Dist(Leg.CalfAt.GetLocation(), Leg.FootAt.GetLocation());
		// As far as the clip itself stretches the leg is never too far.
		const double Can = FMath::Max(0.985 * Length, FVector::Dist(Leg.ThighAt.GetLocation(), Leg.FootAt.GetLocation()));
		const double Far = FVector::Dist(Hip, Leg.Goal);
		if (Far > Can && Far > UE_KINDA_SMALL_NUMBER)
		{
			Reach += (Leg.Goal - Hip) * (1. - Can / Far);
			++Short;
		}
	}
	if (Short > 1)
	{
		Reach *= 0.5;
	}
	const FVector Wanted = FVector(0., 0., Drop) + Reach.GetClampedToMaxSize(PelvisMostPull);
	PelvisShift = bNewFrame ? FMath::Lerp(PelvisShift, Wanted, FMath::Clamp(Step * PelvisEase, 0.f, 1.f)) : PelvisShift;
	if (FeetWeight <= 0.f)
	{
		PelvisShift = FVector::ZeroVector;
	}
	PelvisFurthest = FMath::Max(PelvisFurthest, static_cast<float>(PelvisShift.Size()));
	const FVector HipsMove = PelvisShift + StrideHips;   // the hold's give and the stride's shortening together
	if (!HipsMove.IsNearlyZero(0.01))
	{
		const FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(Pelvis);
		const FQuat ParentTurn = Parent.IsValid() ? InMeshSpace(Pose, Parent).GetRotation() : FQuat::Identity;
		Pose[Pelvis].AddToTranslation(ParentTurn.UnrotateVector(HipsMove));
	}

	for (const FVBLeg& Leg : Legs)
	{
		if (!Leg.bValid)
		{
			continue;
		}
		FTransform ThighAt = Leg.ThighAt, CalfAt = Leg.CalfAt, FootAt = Leg.FootAt;
		ThighAt.AddToTranslation(HipsMove);
		CalfAt.AddToTranslation(HipsMove);
		FootAt.AddToTranslation(HipsMove);
		const bool bMoves = !Leg.Goal.Equals(FootAt.GetLocation(), 0.02);
		const bool bTilts = !Leg.Tilt.IsIdentity(1.e-4);
		if (!bMoves && !bTilts)
		{
			continue;
		}
		const FQuat ThighParentTurn = (ThighAt.GetRotation() * Pose[Leg.Thigh].GetRotation().Inverse()).GetNormalized();
		const FQuat SoleTurn = (Leg.Tilt * FootAt.GetRotation()).GetNormalized();
		if (bMoves)
		{
			// The knee keeps the side it points to in the clip: its place off the line from hip to ankle.
			const FVector Hip = ThighAt.GetLocation(), Knee = CalfAt.GetLocation(), Ankle = FootAt.GetLocation();
			const FVector Line = (Ankle - Hip).GetSafeNormal();
			FVector KneeOut = (Knee - Hip) - Line * FVector::DotProduct(Knee - Hip, Line);
			if (KneeOut.SizeSquared() < 0.25)
			{
				KneeOut = FVector(0., 1., 0.);   // a straight leg bends forward (+Y is forward in the mesh's space)
			}
			AnimationCore::SolveTwoBoneIK(ThighAt, CalfAt, FootAt, Knee + KneeOut.GetSafeNormal() * 100., Leg.Goal, false, 1.0, 1.0);
			const double Length = FVector::Dist(Hip, Knee) + FVector::Dist(Knee, Ankle);
			LegMostStretched = FMath::Max(LegMostStretched, static_cast<float>(FVector::Dist(ThighAt.GetLocation(), FootAt.GetLocation()) / FMath::Max(Length, 1.)));
		}
		Pose[Leg.Thigh].SetRotation((ThighParentTurn.Inverse() * ThighAt.GetRotation()).GetNormalized());
		Pose[Leg.Calf].SetRotation((ThighAt.GetRotation().Inverse() * CalfAt.GetRotation()).GetNormalized());
		Pose[Leg.Foot].SetRotation((CalfAt.GetRotation().Inverse() * SoleTurn).GetNormalized());
	}
}

/**
 * The hand-over from a clip to what lies under it. A cross-fade shows two bodies at once for its length; a start
 * recording that is still in its quick first steps and a loop in full stride do not stay in step that long, and the
 * mix put a foot down and took it up again at once (frame-by-frame trace of 2026-12-25). So the clip is ended in no
 * time, the loop shows alone from the next frame, and what the last pose had over it (bone by bone, turn and place)
 * is added on top and fades out. The pose never jumps and there is only ever one stride.
 */
void FVBAnimInstanceProxy::LayHandOver(FCompactPose& Pose)
{
	const int32 Num = Pose.GetNumBones();
	const bool bNewFrame = FeetFrame != PoseFrameDone;
	PoseFrameDone = FeetFrame;
	const float Step = FMath::Clamp(FeetDeltaSeconds, 0.f, 0.1f);

	// The balls of the feet as the graph alone has them: the foot lock judges by these whether a foot stands (what
	// fades out on top of the graph moves a foot the graph keeps still, and must not pass for a swing).
	{
		const FBoneContainer& Bones = Pose.GetBoneContainer();
		const FCompactPoseBoneIndex Left = FindBone(Bones, TEXT("ball_l"));
		const FCompactPoseBoneIndex Right = FindBone(Bones, TEXT("ball_r"));
		bHasGraphBall = Left.IsValid() && Right.IsValid();
		if (bHasGraphBall)
		{
			GraphBall[0] = InMeshSpace(Pose, Left).GetLocation();
			GraphBall[1] = InMeshSpace(Pose, Right).GetLocation();
		}
	}

	bool bBegins = false;
	if (bNewFrame && bHandOver)
	{
		bHandOver = false;
		bBegins = true;
		HandOverRest.Reset();
		if (PoseBefore.Num() == Num && HandOverSeconds > 0.f)
		{
			// The old pose as this frame would have shown it: moved on by what it moved in the frame before.
			// Without that the pose stood still for the one frame of the change, and a planted foot was dragged
			// along by the body for that frame (10 cm at a jog).
			const bool bMoving = PoseBefore2.Num() == Num && PoseStepBefore > 1.e-4f;
			const float Ratio = bMoving ? FMath::Clamp(Step / PoseStepBefore, 0.f, 1.5f) : 0.f;
			HandOverRest.SetNumUninitialized(Num);
			for (const FCompactPoseBoneIndex Bone : Pose.ForEachBoneIndex())
			{
				FTransform Old = PoseBefore[Bone.GetInt()];
				if (bMoving)
				{
					const FTransform& Older = PoseBefore2[Bone.GetInt()];
					FQuat Spin = Old.GetRotation() * Older.GetRotation().Inverse();
					Spin.EnforceShortestArcWith(FQuat::Identity);
					Old.SetRotation((FQuat::Slerp(FQuat::Identity, Spin, Ratio) * Old.GetRotation()).GetNormalized());
					Old.SetTranslation(Old.GetTranslation() + (Old.GetTranslation() - Older.GetTranslation()) * Ratio);
				}
				const FTransform& New = Pose[Bone];
				FQuat Turn = Old.GetRotation() * New.GetRotation().Inverse();
				Turn.EnforceShortestArcWith(FQuat::Identity);
				HandOverRest[Bone.GetInt()] = FTransform(Turn, Old.GetTranslation() - New.GetTranslation());
			}
			HandOverLength = HandOverSeconds;
			HandOverGone = 0.f;
		}
	}
	else if (bNewFrame && HandOverRest.Num() > 0)
	{
		HandOverGone += Step;
	}
	bHandingOver = false;
	HandOverShare = 0.f;
	if (HandOverRest.Num() > 0)
	{
		const float Gone = HandOverLength > 0.f ? HandOverGone / HandOverLength : 1.f;
		if (Gone >= 1.f || HandOverRest.Num() != Num)
		{
			HandOverRest.Reset();
		}
		else
		{
			const float Share = 1.f - FMath::SmoothStep(0.f, 1.f, Gone);
			for (const FCompactPoseBoneIndex Bone : Pose.ForEachBoneIndex())
			{
				const FTransform& Rest = HandOverRest[Bone.GetInt()];
				FTransform& Local = Pose[Bone];
				Local.SetRotation((FQuat::Slerp(FQuat::Identity, Rest.GetRotation(), Share) * Local.GetRotation()).GetNormalized());
				Local.AddToTranslation(Rest.GetTranslation() * Share);
			}
			// The feet by themselves. What fades above is each bone's turn against its parent; a leg that hangs
			// from hips still twisted by the old pose (the end of a turn) would swing its planted foot sideways
			// while the twist fades (400 cm/s, measured 2026-12-25). So each foot goes its own straight way from
			// where the old pose had it to where the graph has it, and the leg is bent to it (LayFeet).
			if (bHasGraphBall)
			{
				if (bBegins)
				{
					const FBoneContainer& Bones = Pose.GetBoneContainer();
					FootRest[0] = InMeshSpace(Pose, FindBone(Bones, TEXT("ball_l"))).GetLocation() - GraphBall[0];
					FootRest[1] = InMeshSpace(Pose, FindBone(Bones, TEXT("ball_r"))).GetLocation() - GraphBall[1];
				}
				bHandingOver = true;
				HandOverShare = Share;
			}
		}
	}
	if (bNewFrame)
	{
		Swap(PoseBefore, PoseBefore2);
		PoseBefore.SetNumUninitialized(Num, EAllowShrinking::No);
		for (const FCompactPoseBoneIndex Bone : Pose.ForEachBoneIndex())
		{
			PoseBefore[Bone.GetInt()] = Pose[Bone];
		}
		PoseStepBefore = Step;
	}
}

bool FVBAnimInstanceProxy::Evaluate_WithRoot(FPoseContext& Output, FAnimNode_Base* InRootNode)
{
	const bool bGrips = HandPoseAlpha > UE_KINDA_SMALL_NUMBER && !HandPose.IsEmpty();
	const bool bRests = RestAlpha > UE_KINDA_SMALL_NUMBER && !RestHand.IsNone();
	const bool bBreathes = Breath > UE_KINDA_SMALL_NUMBER;
	// The feet also while their weight is nought, as long as a frame asks for it: their state must be let go of.
	const bool bFeet = FeetWeight > 0.f || Feet[0].bHasBefore || Feet[1].bHasBefore;
	if (InRootNode != GetRootNode())
	{
		return false;	// not the main graph: the engine evaluates it itself
	}

	EvaluateAnimationNode_WithRoot(Output, InRootNode);

	// The hand-over before everything else: it belongs to the clips' pose, the rest is laid over that.
	LayHandOver(Output.Pose);

	// The feet next: the hips may give, and everything above stands on the hips.
	if (bFeet)
	{
		LayFeet(Output.Pose);
	}

	// The breath next: the arm that rests on the weapon is solved on the chest as it stands then.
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

	// The blueprint's slot nodes keep updating what lies under them while a clip covers it. Left alone, the ground
	// loops stand still under a start, turn or stop clip, and the state machine begins anew from its idle state
	// in the frame the clip fades out: the fade then mixed the clip with a stand growing into a run, which showed
	// as a short, stuttered step at every hand-over (found 2026-12-25 in a frame-by-frame trace of the feet).
	// Kept running, the loops are in stride and at speed when they are needed. This is a setting of the node
	// (its "Always Update Source Pose"), set here because a script cannot edit the blueprint's graph.
	if (const IAnimClassInterface* Class = IAnimClassInterface::GetFromClass(GetClass()))
	{
		int32 Slots = 0;
		for (const FStructProperty* Property : Class->GetAnimNodeProperties())
		{
			if (Property && Property->Struct && Property->Struct->IsChildOf(FAnimNode_Slot::StaticStruct()))
			{
				Property->ContainerPtrToValuePtr<FAnimNode_Slot>(this)->bAlwaysUpdateSourcePose = true;
				++Slots;
			}
		}
		// The template's foot rig, found by its name so that this module need not depend on the Control Rig plugin.
		GroundRigStrengths.Reset();
		for (const FStructProperty* Property : Class->GetAnimNodeProperties())
		{
			bool bRig = false;
			for (const UStruct* Each = Property ? Property->Struct.Get() : nullptr; Each && !bRig; Each = Each->GetSuperStruct())
			{
				bRig = Each->GetFName() == TEXT("AnimNode_ControlRig");
			}
			const FFloatProperty* Strength = bRig ? CastField<FFloatProperty>(Property->Struct->FindPropertyByName(TEXT("Alpha"))) : nullptr;
			if (Strength)
			{
				GroundRigStrengths.Add(Strength->ContainerPtrToValuePtr<float>(Property->ContainerPtrToValuePtr<void>(this)));
			}
		}
		GroundRigStrength = 1.f;
		UE_LOG(LogVaultborn, Log, TEXT("Animation: %s has %d anim nodes; %d slot nodes keep what is under them running; %d foot rig node(s) rest during parkour"),
			*GetClass()->GetName(), Class->GetAnimNodeProperties().Num(), Slots, GroundRigStrengths.Num());
	}
}

FAnimNode_AssetPlayerBase* UVBAnimInstance::FindLocomotionPlayer()
{
	if (bLookedForLocomotionPlayer)
	{
		return LocomotionPlayer;
	}
	bLookedForLocomotionPlayer = true;
	const IAnimClassInterface* Class = IAnimClassInterface::GetFromClass(GetClass());
	if (!Class)
	{
		return nullptr;
	}
	// The blueprint's nodes are members of this object. The ground loops' player is the one that plays a blend
	// space; if there are several, the one whose blend space is named for locomotion.
	for (const FStructProperty* Property : Class->GetAnimNodeProperties())
	{
		if (!Property || !Property->Struct || !Property->Struct->IsChildOf(FAnimNode_AssetPlayerBase::StaticStruct()))
		{
			continue;
		}
		FAnimNode_AssetPlayerBase* Node = Property->ContainerPtrToValuePtr<FAnimNode_AssetPlayerBase>(this);
		const UBlendSpace* Space = Node ? Cast<UBlendSpace>(Node->GetAnimAsset()) : nullptr;
		if (Space && (!LocomotionPlayer || Space->GetName().Contains(TEXT("Locomotion"))))
		{
			LocomotionPlayer = Node;
		}
	}
	return LocomotionPlayer;
}

float UVBAnimInstance::GetLocomotionPhase()
{
	const FAnimNode_AssetPlayerBase* Node = FindLocomotionPlayer();
	return Node ? Node->GetAccumulatedTime() : -1.f;
}

float UVBAnimInstance::MatchLocomotionPhase(float Speed)
{
	FAnimNode_AssetPlayerBase* Node = FindLocomotionPlayer();
	const UBlendSpace* Space = Node ? Cast<UBlendSpace>(Node->GetAnimAsset()) : nullptr;
	if (!Space)
	{
		return -1.f;
	}
	// The loop nearest to his speed, in the column that goes straight ahead (sample value: direction, speed).
	const UAnimSequence* Loop = nullptr;
	float Rate = 1.f;
	float BestOff = BIG_NUMBER;
	for (const FBlendSample& Sample : Space->GetBlendSamples())
	{
		const float Off = FMath::Abs(float(Sample.SampleValue.Y) - Speed) + 10.f * FMath::Abs(float(Sample.SampleValue.X));
		if (Sample.Animation && Off < BestOff)
		{
			Loop = Sample.Animation;
			Rate = Sample.RateScale;
			BestOff = Off;
		}
	}
	if (!Loop || Loop->GetPlayLength() <= 0.f)
	{
		return -1.f;
	}
	constexpr int32 Moments = 64;
	FLoopFeet* Feet = LoopFeet.FindByPredicate([Loop](const FLoopFeet& Each) { return Each.Loop == Loop; });
	if (!Feet)
	{
		Feet = &LoopFeet.AddDefaulted_GetRef();
		Feet->Loop = Loop;
		for (int32 Foot = 0; Foot < 2; ++Foot)
		{
			Feet->Ball[Foot].Reserve(Moments);
			for (int32 i = 0; i < Moments; ++i)
			{
				Feet->Ball[Foot].Add(FVBLocomotionClip::BoneFromRoot(Loop, Foot == 0 ? FName(TEXT("ball_l")) : FName(TEXT("ball_r")), double(Loop->GetPlayLength()) * i / Moments));
			}
		}
	}
	// His feet as the next frame would show them if nothing changed: where they were shown, moved on as they moved.
	const FVBAnimInstanceProxy& Proxy = GetProxyOnGameThread<FVBAnimInstanceProxy>();
	const float Step = FMath::Clamp(Proxy.FeetDeltaSeconds, 1.f / 240.f, 0.1f);
	FVector Want[2], WantSpeed[2];
	for (int32 Foot = 0; Foot < 2; ++Foot)
	{
		WantSpeed[Foot] = (Proxy.Feet[Foot].ShownInMesh - Proxy.Feet[Foot].ShownInMeshBefore) / Step;
		Want[Foot] = Proxy.Feet[Foot].ShownInMesh + WantSpeed[Foot] * Step;
	}
	// The moment of the loop whose feet are nearest to that: where they are (height counts double: it tells a foot
	// on the ground from one in the air) and how they move (a foot swinging forward is not a foot standing, even in
	// the same place: 100 cm/s of difference counts like 3 cm).
	const float PerSecond = Rate / Loop->GetPlayLength();   // loops a second
	int32 Best = 0;
	float BestCost = BIG_NUMBER;
	for (int32 i = 0; i < Moments; ++i)
	{
		float Cost = 0.f;
		for (int32 Foot = 0; Foot < 2; ++Foot)
		{
			const TArray<FVector>& Ball = Feet->Ball[Foot];
			const FVector LoopSpeed = (Ball[(i + 1) % Moments] - Ball[(i + Moments - 1) % Moments]) * (0.5f * Moments * PerSecond);
			Cost += FVector::Dist2D(Ball[i], Want[Foot]) + 2.f * FMath::Abs(Ball[i].Z - Want[Foot].Z) + 0.03f * FVector::Dist(LoopSpeed, WantSpeed[Foot]);
		}
		if (Cost < BestCost)
		{
			Best = i;
			BestCost = Cost;
		}
	}
	PendingPhase = float(Best) / Moments;
	PendingPhaseRate = PerSecond;
	PendingPhaseUpdates = 1;   // the loops run on under a clip (see NativeInitializeAnimation), so once is enough
	UE_LOG(LogVaultborn, Log, TEXT("Locomotion: the loop %s is put to %.2f of its stride (it stood at %.2f): its feet there are %.0f and %.0f cm from his (left, right), unlikeness %.0f"),
		*Loop->GetName(), PendingPhase, GetLocomotionPhase(), FVector::Dist(Feet->Ball[0][Best], Want[0]), FVector::Dist(Feet->Ball[1][Best], Want[1]), BestCost);
	return PendingPhase;
}

FVBFootLockFigures UVBAnimInstance::TakeFootLockFigures()
{
	FVBAnimInstanceProxy& Proxy = GetProxyOnGameThread<FVBAnimInstanceProxy>();
	FVBFootLockFigures Out;
	Out.Holds = Proxy.FootHolds;
	Out.Strained = Proxy.FootHoldsStrained;
	Out.FurthestPullCm = Proxy.FootFurthestPull;
	Out.MostStretched = Proxy.LegMostStretched;
	Out.PelvisFurthestCm = Proxy.PelvisFurthest;
	Proxy.FootHolds = Proxy.FootHoldsStrained = 0;
	Proxy.FootFurthestPull = Proxy.LegMostStretched = Proxy.PelvisFurthest = 0.f;
	return Out;
}

void UVBAnimInstance::HandOver(float Seconds)
{
	FVBAnimInstanceProxy& Proxy = GetProxyOnGameThread<FVBAnimInstanceProxy>();
	Proxy.bHandOver = true;
	Proxy.HandOverSeconds = Seconds;
}

bool UVBAnimInstance::GetStandingPoint(FVector& OutPoint)
{
	const FVBAnimInstanceProxy& Proxy = GetProxyOnGameThread<FVBAnimInstanceProxy>();
	FVector Sum = FVector::ZeroVector;
	int32 Held = 0;
	for (const FVBAnimInstanceProxy::FFoot& Foot : Proxy.Feet)
	{
		if (Foot.bLocked)
		{
			Sum += Foot.LockBall;
			++Held;
		}
	}
	if (Held == 0 || Proxy.FeetWeight <= 0.f)
	{
		return false;
	}
	OutPoint = Sum / Held;
	return true;
}

FString UVBAnimInstance::DescribeFoot(int32 Index)
{
	const FVBAnimInstanceProxy& Proxy = GetProxyOnGameThread<FVBAnimInstanceProxy>();
	const FVBAnimInstanceProxy::FFoot& Foot = Proxy.Feet[FMath::Clamp(Index, 0, 1)];
	return FString::Printf(TEXT("%s pull %.1f %.1f clip %.1f %.1f shown %.1f %.1f over %.1f heel %.1f speed %.0f rise %.0f weight %.2f"),
		Foot.bLocked ? TEXT("held") : TEXT("free"), Foot.Pull.X, Foot.Pull.Y, Foot.BallBefore.X, Foot.BallBefore.Y, Foot.ShownBall.X, Foot.ShownBall.Y,
		Foot.HeightSeen, Foot.HeelSeen, Foot.SpeedSeen, Foot.RiseSeen, Proxy.FeetWeight);
}

void UVBAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	if (PendingPhaseUpdates > 0)
	{
		if (FAnimNode_AssetPlayerBase* Node = FindLocomotionPlayer())
		{
			Node->SetAccumulatedTime(PendingPhase);
		}
		PendingPhase = FMath::Frac(PendingPhase + DeltaSeconds * PendingPhaseRate);
		--PendingPhaseUpdates;
	}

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

	// The template's foot rig rests in every parkour state: there the clips alone place the body (see GroundRigStrengths).
	{
		const bool bParkour = BodyState == EVBAnimBodyState::Traversal || BodyState == EVBAnimBodyState::Hang
			|| BodyState == EVBAnimBodyState::WallRun || BodyState == EVBAnimBodyState::WallClimb;
		const bool bRests = bParkour && CVarVBGroundRigInParkour.GetValueOnGameThread() == 0;
		GroundRigStrength = FMath::FInterpConstantTo(GroundRigStrength, bRests ? 0.f : 1.f, DeltaSeconds, 1.f / 0.1f);
		for (float* Strength : GroundRigStrengths)
		{
			*Strength = GroundRigStrength;
		}
	}

	// The weapon hand: closed around the grip while the weapon is drawn.
	const UVBWeaponComponent* Weapon = Hero->GetWeaponComponent();
	const UVBWeaponDefinition* Held = Weapon && Weapon->IsDrawn() ? Weapon->GetLoadedDefinition() : nullptr;
	WeaponGripAlpha = FMath::FInterpConstantTo(WeaponGripAlpha, Held ? 1.f : 0.f, DeltaSeconds, 1.f / WeaponGripBlendTime);

	FVBAnimInstanceProxy& Proxy = GetProxyOnGameThread<FVBAnimInstanceProxy>();
	Proxy.HandPoseAlpha = WeaponGripAlpha;

	// The feet: held to the ground while he stands or runs on it. Let go for a take-off (he is in the air), for
	// parkour (every traversal state), for a dodge and for the landing roll: there the clips move the feet freely.
	{
		const UVBLocomotionClipsComponent* Clips = Hero->GetLocomotionClips();
		const bool bRolls = Clips && Clips->GetClip() == EVBLocomotionClip::Roll;
		const bool bHolds = CVarVBFootLock.GetValueOnGameThread() != 0 && BodyState == EVBAnimBodyState::Ground && !bIsDodging && !bRolls;
		FootLockWeight = FMath::FInterpConstantTo(FootLockWeight, bHolds ? 1.f : 0.f, DeltaSeconds, 1.f / 0.1f);
		const USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
		Proxy.MeshToWorld = Mesh->GetComponentTransform();
		Proxy.FeetDeltaSeconds = DeltaSeconds;
		++Proxy.FeetFrame;
		Proxy.FeetWeight = FootLockWeight;
		for (int32 i = 0; i < 2; ++i)
		{
			Proxy.RecordingFootSpeed[i] = Clips ? Clips->GetRecordingFootSpeed(i) : 0.f;
			Proxy.bRecordingFootStands[i] = Clips && Clips->GetRecordingFootStands(i);
		}
		Proxy.StrideShare = Clips ? Clips->GetStrideWarp(Proxy.StrideAxis) : 1.f;

		// The ground under each foot against the ground under his middle: nought on a level floor, so nothing
		// changes there; on a slope or a step the legs reach for it.
		Proxy.GroundUnderFoot[0] = Proxy.GroundUnderFoot[1] = 0.f;
		Proxy.GroundNormal[0] = Proxy.GroundNormal[1] = FVector::UpVector;
		const UWorld* World = GetWorld();
		if (FootLockWeight > 0.f && World)
		{
			const FVector Middle = Proxy.MeshToWorld.GetLocation();
			FCollisionQueryParams Params(SCENE_QUERY_STAT(VBFootGround), false, Hero);
			auto GroundAt = [World, &Params, &Middle](const FVector& At, float& OutHeight, FVector& OutNormal)
			{
				FHitResult Hit;
				const FVector From(At.X, At.Y, Middle.Z + 50.);
				const FVector To(At.X, At.Y, Middle.Z - 50.);
				if (World->LineTraceSingleByObjectType(Hit, From, To, FCollisionObjectQueryParams(ECC_WorldStatic), Params) && Hit.ImpactNormal.Z > 0.6)
				{
					OutHeight = static_cast<float>(Hit.ImpactPoint.Z);
					OutNormal = Hit.ImpactNormal;
					return true;
				}
				return false;
			};
			float MiddleHeight = 0.f;
			FVector MiddleNormal;
			if (GroundAt(Middle, MiddleHeight, MiddleNormal))
			{
				for (int32 i = 0; i < 2; ++i)
				{
					float Height = 0.f;
					FVector Normal;
					if (Proxy.Feet[i].bHasBefore && GroundAt(Proxy.Feet[i].ShownBall, Height, Normal))
					{
						Proxy.GroundUnderFoot[i] = Height - MiddleHeight;
						Proxy.GroundNormal[i] = Normal;
					}
				}
			}
		}
	}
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
