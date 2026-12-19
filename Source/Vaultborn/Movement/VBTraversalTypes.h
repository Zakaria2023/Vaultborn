// Vaultborn - shared traversal types: custom movement modes and ledge data.

#pragma once

#include "CoreMinimal.h"
#include "VBTraversalTypes.generated.h"

class UAnimSequenceBase;

/** Values used with MOVE_Custom in UVBCharacterMovementComponent. */
UENUM(BlueprintType)
enum class EVBCustomMovementMode : uint8
{
	None		UMETA(Hidden),
	/** Following a scripted path (vault, mantle, climb up). Input is ignored until it ends. */
	Traversal,
	/** Hanging from a ledge with the hands; can shimmy left/right, climb up or drop. */
	Hang,
	/** Running sideways along a wall (jump at a wall at an angle). */
	WallRun,
	/** Running straight up a wall (jump into a wall head-on); grabs a ledge if one comes in reach. */
	WallClimb,
};

/** Which scripted move is running while in EVBCustomMovementMode::Traversal. The animation blueprint picks its clip from this. */
UENUM(BlueprintType)
enum class EVBTraversalAction : uint8
{
	None,
	/** Over a low, thin obstacle without stopping. */
	Vault,
	/** Climbing onto something from the ground (or from the air, if it is low). */
	Mantle,
	/** The short pull from the air into a ledge hang. */
	GrabLedge,
	/** From a hang up onto the ledge. */
	ClimbUp,
};

/**
 * One traversal animation and the part of it gameplay uses (decision D-015).
 * The capsule follows the clip's own root motion between the start and end times, stretched so
 * the moment the clip arrives on top lines up with the real ledge.
 */
USTRUCT(BlueprintType)
struct FVBTraversalAnim
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Traversal")
	TObjectPtr<UAnimSequenceBase> Anim = nullptr;

	/** Clip time range the move may start from. The start is picked inside it so the clip's
	 *  distance to the edge matches ours (closer to the wall = later start). Equal values = fixed start. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Traversal", meta = (ClampMin = "0"))
	float EarliestStart = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Traversal", meta = (ClampMin = "0"))
	float LatestStart = 0.f;

	/** Clip time where control returns to normal movement (the clip blends out from here). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Traversal", meta = (ClampMin = "0"))
	float EndTime = 1.f;

	/** Playback speed; above 1 makes the move snappier than the source mocap. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Traversal", meta = (ClampMin = "0.1"))
	float PlayRate = 1.f;

	bool IsSet() const { return Anim != nullptr && EndTime > LatestStart && LatestStart >= EarliestStart; }
};

/** A ledge found in front of the character. */
USTRUCT(BlueprintType)
struct FVBLedge
{
	GENERATED_BODY()

	/** Point on the top surface, just behind the edge. */
	UPROPERTY(BlueprintReadOnly, Category = "Ledge")
	FVector TopPoint = FVector::ZeroVector;

	/** Point on the wall face just below the edge. */
	UPROPERTY(BlueprintReadOnly, Category = "Ledge")
	FVector WallPoint = FVector::ZeroVector;

	/** Horizontal normal of the wall, pointing toward the character. */
	UPROPERTY(BlueprintReadOnly, Category = "Ledge")
	FVector WallNormal = FVector::ZeroVector;

	/** Height of the top surface above the character's feet (cm). */
	UPROPERTY(BlueprintReadOnly, Category = "Ledge")
	float Height = 0.f;

	/** True if the obstacle is thin enough to vault over; then LandingPoint is the floor behind it. */
	UPROPERTY(BlueprintReadOnly, Category = "Ledge")
	bool bThin = false;

	UPROPERTY(BlueprintReadOnly, Category = "Ledge")
	FVector LandingPoint = FVector::ZeroVector;

	/** True if the character's capsule fits standing on top. */
	UPROPERTY(BlueprintReadOnly, Category = "Ledge")
	bool bRoomOnTop = false;
};
