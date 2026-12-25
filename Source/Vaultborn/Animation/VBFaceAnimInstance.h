// Vaultborn - the face's animation instance: the face follows the body's pose, blinks and moves its eyes.
//
// A MetaHuman's face mesh has several hundred bones of its own (lids, eyes, lips, cheeks) under the head bone. They
// are moved by the face's rig (RigLogic), which runs in the mesh's own post-process Animation Blueprint and reads
// named control values ("curves") such as CTRL_expressions_eyeBlinkL. That blueprint only runs when the face
// evaluates an animation of its own: a face that copies its pose from a leader component bone by bone never
// runs it, and its lids never move.
//
// So the face gets this instance. It has no graph; on the animation thread it
//  - copies the driver mesh's pose, bone by bone by name (what the leader pose did before), and
//  - writes the rig's control values for the lids and the eyes.
// The post-process blueprint then turns those values into bone movement, as it does for any MetaHuman.
//
// The blinking and the eye movement are made here (UVBFaceAnimInstance::NativeUpdateAnimation); no clip is played.

#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "VBFaceAnimInstance.generated.h"

class USkeletalMesh;
class USkeletalMeshComponent;

/** The part that runs on the animation worker thread. Every member is set on the game thread. */
USTRUCT()
struct FVBFaceAnimProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FVBFaceAnimProxy() = default;
	explicit FVBFaceAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	/** The driver's bones in its component's space, this frame. */
	TArray<FTransform> DriverPose;

	/** For each bone of the face mesh: the driver's bone of the same name, or none. */
	TArray<int32> DriverBoneOf;

	/** 0 = lids open, 1 = closed. */
	float Blink = 0.f;

	/** Where the eyes look, away from straight ahead, as a share of the rig's full travel: X to his left, Y up. */
	FVector2D Gaze = FVector2D::ZeroVector;

protected:
	virtual bool Evaluate(FPoseContext& Output) override;
};

UCLASS()
class VAULTBORN_API UVBFaceAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	/** The mesh whose pose the face takes (the hidden mannequin that carries the animation). */
	void Follow(USkeletalMeshComponent* InDriver);

	/** Starts a blink now (for tests; the next blink of its own comes as it would have). */
	void BlinkNow();

	/** How many blinks have begun. For tests. */
	int32 GetBlinkCount() const { return BlinkCount; }

	/** 0 = lids open, 1 = closed, right now. */
	float GetBlink() const { return Blink; }

	/** Where the eyes look right now, in degrees: X to his left, Y up. */
	FVector2D GetGazeDegrees() const { return Gaze; }

	/** How many of the rig's control values this instance writes are known to the face's skeleton. For tests. */
	int32 CountKnownControls(int32& OutAsked) const;

	/** How often he blinks, on average: seconds from one blink to the next lie between these. */
	UPROPERTY(EditAnywhere, Category = "Vaultborn|Face", meta = (ClampMin = "0.5"))
	float BlinkEveryMin = 2.2f;

	UPROPERTY(EditAnywhere, Category = "Vaultborn|Face", meta = (ClampMin = "0.5"))
	float BlinkEveryMax = 6.5f;

	/** Of his blinks, this share is followed at once by a second one. */
	UPROPERTY(EditAnywhere, Category = "Vaultborn|Face", meta = (ClampMin = "0", ClampMax = "1"))
	float DoubleBlinkShare = 0.15f;

	/** How far his eyes wander from straight ahead, in degrees: to the sides, and up or down. */
	UPROPERTY(EditAnywhere, Category = "Vaultborn|Face", meta = (ClampMin = "0"))
	FVector2D GazeRange = FVector2D(7.0, 3.5);

	/** The eye rotation, in degrees, that the rig makes of a control value of 1. */
	UPROPERTY(EditAnywhere, Category = "Vaultborn|Face", meta = (ClampMin = "1"))
	float RigFullLookDegrees = 30.f;

protected:
	virtual void NativeInitializeAnimation() override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;

private:
	void MapBones();

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> Driver;

	/** The meshes the bone map was made for. */
	TWeakObjectPtr<const USkeletalMesh> MappedDriverMesh;
	TWeakObjectPtr<const USkeletalMesh> MappedOwnMesh;

	FRandomStream Chance;
	float Blink = 0.f;
	float BlinkTime = -1.f;         // seconds into the blink under way; below 0: none
	float BlinkWait = 1.5f;         // seconds until the next one
	int32 BlinkCount = 0;
	FVector2D Gaze = FVector2D::ZeroVector;         // degrees
	FVector2D GazeTarget = FVector2D::ZeroVector;
	float GazeWait = 1.f;
};
