// Vaultborn - ledge detection with world traces (no tagging needed: any walkable top edge works).

#pragma once

#include "CoreMinimal.h"
#include "Movement/VBTraversalTypes.h"

class ACharacter;

namespace VBLedgeDetection
{
	struct FQuery
	{
		/** Character's feet position (bottom of the capsule). */
		FVector Feet = FVector::ZeroVector;
		/** Horizontal direction to look for a wall. */
		FVector Forward = FVector::ForwardVector;
		/** Accepted ledge heights above the feet (cm). */
		float MinHeight = 40.f;
		float MaxHeight = 230.f;
		/** How far ahead of the capsule's surface a wall may be (cm). */
		float Reach = 60.f;
		/** Height above the feet at which to look for the wall face (cm). */
		float WallProbeHeight = 50.f;
		/** Deepest obstacle that still counts as "thin" for a vault (cm). */
		float MaxVaultDepth = 110.f;
	};

	/** Looks for a ledge in front of the character. Returns false if there is none in range. */
	bool FindLedge(const ACharacter& Character, const FQuery& Query, FVBLedge& OutLedge, bool bDebugDraw);

	/** True if the character's capsule fits at Location (capsule centre) without hitting anything. */
	bool CapsuleFits(const ACharacter& Character, const FVector& Location);
}
