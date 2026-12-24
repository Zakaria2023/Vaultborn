// Vaultborn - a skinned part of a character's look that carries chains of loose bones: the hero's coat and its tails.
//
// The other parts of a look follow the hidden mannequin through the engine's leader pose. A leader pose gives a
// part only the bones the leader has, and the coat has more: chains of bones down its tails. So this component
// takes the mannequin's pose itself, bone by bone (the same result as a leader pose), and moves the loose chains
// on top of it. Every chain hangs from the hips, falls, swings, is held back by the air when he runs, stays
// joined to the chains beside it like one sheet of cloth, bends without folding, and is kept off his legs.
//
// Which bones are loose and how they behave is data: FVBClothSwing in the look asset (Character/VBBodyLook.h).
// The chains and the leg rods are made by Tools/Blender/build_ren_outfit.py.

#pragma once

#include "CoreMinimal.h"
#include "Character/VBBodyLook.h"
#include "Components/PoseableMeshComponent.h"
#include "VBSwingingMeshComponent.generated.h"

struct FReferenceSkeleton;

UCLASS()
class VAULTBORN_API UVBSwingingMeshComponent : public UPoseableMeshComponent
{
	GENERATED_BODY()

public:
	UVBSwingingMeshComponent();

	/** Whose pose to take, and how the loose chains swing. Call once the mesh is set and the component registered. */
	void Follow(USkinnedMeshComponent* InDriver, const FVBClothSwing& InSwing);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	int32 GetNumChains() const { return Chains.Num(); }

	/** How far the chains' free ends are from where they hang at rest, on average, in cm. For tests. */
	float GetSwingAtEnds() const { return SwingAtEnds; }

	/** How far above where they hang at rest the chains' free ends are, on average, in cm. For tests. */
	float GetLiftAtEnds() const { return LiftAtEnds; }

private:
	/** One bone of a chain. */
	struct FPoint
	{
		int32 Bone = INDEX_NONE;
		int32 Link = 0;
		// As the mesh was built, in the space of the bone the chains hang from:
		FVector Rest = FVector::ZeroVector;         // where the bone sits
		FVector RestOut = FVector::ZeroVector;      // away from the body there (zero: not known)
		FVector RestAlong = FVector::ForwardVector; // the way its link runs
		FQuat BuiltTurn = FQuat::Identity;          // the bone's rotation
		FQuat FrameTurn = FQuat::Identity;          // the bone's rotation, measured from the frame of its link and the chains beside it
		float Length = 0.f;                         // to the point above
		float Reach = 0.f;                          // how far it may be from where it rests
		float Inward = 0.f;                         // how far of that toward the body
		// In the world:
		FVector Now = FVector::ZeroVector;
		FVector Before = FVector::ZeroVector;
		FVector Free = FVector::ZeroVector;         // where it was this step before the body, the legs and the floor moved it
		FVector Target = FVector::ZeroVector;       // where it rests on the body as it stands now
		FVector Stepped = FVector::ZeroVector;      // the same, at the last step taken
		FVector Out = FVector::ZeroVector;
	};

	struct FChain
	{
		int32 First = 0;            // in Points
		int32 Num = 0;
		TCHAR Half = 0;
		int32 Number = 0;
		int32 Before = INDEX_NONE;  // the chains beside it in the same half (in Chains)
		int32 After = INDEX_NONE;
	};

	/** Two points side by side on neighbouring chains: the cloth between them. */
	struct FPair
	{
		int32 A = 0;
		int32 B = 0;
		float Rest = 0.f;
	};

	struct FRod
	{
		int32 FromBone = INDEX_NONE;
		int32 ToBone = INDEX_NONE;
		float FromRadius = 0.f;
		float ToRadius = 0.f;
		FVector From = FVector::ZeroVector;     // in the world, this frame
		FVector To = FVector::ZeroVector;
	};

	void BuildChains(const FReferenceSkeleton& Skeleton, const TArray<FTransform>& Built);
	/** Writes this frame's pose into BoneSpaceTransforms: the driver's bones, then the loose chains. */
	void TakePose(float DeltaTime);
	void SwingChains(float DeltaTime);
	/** Keeps the chains whole, within reach of where they rest, out of the legs and above the floor. */
	void Hold();
	/** One round of what makes the chains a sheet: the cloth between them, no folds, the links' lengths. */
	void KeepSheet();
	/** From the hips down, every link exactly its length. */
	void KeepLengths();
	/** From the chain before to the chain after, at one link: the way the cloth runs across there. */
	FVector AcrossChain(const FChain& Chain, int32 Link, bool bAsBuilt) const;

	UPROPERTY(Transient)
	TObjectPtr<USkinnedMeshComponent> Driver;

	FVBClothSwing Swing;
	/** For each of our bones: the driver's bone of the same name, or none. */
	TArray<int32> DriverBones;
	/** This frame's pose in the component's space. */
	TArray<FTransform> Pose;
	TArray<FChain> Chains;
	TArray<FPoint> Points;
	TArray<FPair> Pairs;
	TArray<FRod> Rods;
	int32 AnchorBone = INDEX_NONE;
	FTransform AnchorStepped = FTransform::Identity;    // the bone the chains hang from, at the last step taken
	FVector AnchorLast = FVector::ZeroVector;           // and where it was last frame
	float TimeOwed = 0.f;
	bool bHang = true;                                  // next frame the chains start from where they rest
	bool bFloor = false;
	double FloorZ = 0.0;
	float SwingAtEnds = 0.f;
	float LiftAtEnds = 0.f;
	double LeastSpan = 1.9;                             // of a link's length, from a point to the next but one: from MaxBend
};
