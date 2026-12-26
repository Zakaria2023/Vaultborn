// Vaultborn - ledge detection.
//
// The search:
//   1. Wall probe:  a small sphere sweep forward at WallProbeHeight finds a near-vertical wall facing us.
//   2. Top:         downward lines just inside / in front of the wall face find a walkable top surface
//                   within the height range (block tops and cornices sticking out of taller walls);
//                   the space just above that edge must be open from our side (hand room).
//   3. Depth:       a downward line further back tells thin (vaultable) from deep (stand on top).
//   Room to stand on top is checked separately (bRoomOnTop), so hang-only ledges are still found.

#include "Movement/VBLedgeDetection.h"

#include "Components/CapsuleComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"

namespace VBLedgeDetection
{
	static FCollisionQueryParams MakeParams(const ACharacter& Character)
	{
		FCollisionQueryParams Params(SCENE_QUERY_STAT(VBLedge), false, &Character);
		return Params;
	}

	bool CapsuleFits(const ACharacter& Character, const FVector& Location)
	{
		const UCapsuleComponent* Capsule = Character.GetCapsuleComponent();
		const UWorld* World = Character.GetWorld();
		if (!Capsule || !World)
		{
			return false;
		}
		// Shrink slightly so touching a surface does not count as blocked.
		const FCollisionShape Shape = FCollisionShape::MakeCapsule(
			Capsule->GetScaledCapsuleRadius() - 2.f, Capsule->GetScaledCapsuleHalfHeight() - 2.f);
		return !World->OverlapBlockingTestByChannel(Location, FQuat::Identity, Capsule->GetCollisionObjectType(), Shape, MakeParams(Character));
	}

	int32 GLastFail = 0;
	FString GLastFailText;

	bool FindLedge(const ACharacter& Character, const FQuery& Query, FVBLedge& OutLedge, bool bDebugDraw)
	{
		OutLedge = FVBLedge();
		GLastFail = 0;
		GLastFailText.Reset();

		const UWorld* World = Character.GetWorld();
		const UCapsuleComponent* Capsule = Character.GetCapsuleComponent();
		if (!World || !Capsule)
		{
			return false;
		}

		const FVector Up = FVector::UpVector;
		const FVector Fwd = FVector(Query.Forward.X, Query.Forward.Y, 0.f).GetSafeNormal();
		if (Fwd.IsNearlyZero())
		{
			return false;
		}

		const float Radius = Capsule->GetScaledCapsuleRadius();
		const float HalfHeight = Capsule->GetScaledCapsuleHalfHeight();
		const FCollisionQueryParams Params = MakeParams(Character);
		const float ProbeLength = Radius + Query.Reach;
		const float LifeTime = 2.f;

		// 1. Wall probe.
		FHitResult WallHit;
		const FVector ProbeStart = Query.Feet + Up * Query.WallProbeHeight;
		const FVector ProbeEnd = ProbeStart + Fwd * ProbeLength;
		const bool bWall = World->SweepSingleByChannel(WallHit, ProbeStart, ProbeEnd, FQuat::Identity, ECC_Visibility,
			FCollisionShape::MakeSphere(10.f), Params);
		if (bDebugDraw)
		{
			DrawDebugLine(World, ProbeStart, ProbeEnd, bWall ? FColor::Green : FColor::Red, false, LifeTime);
		}
		if (!bWall || WallHit.bStartPenetrating || FMath::Abs(WallHit.ImpactNormal.Z) > 0.3f)
		{
			GLastFail = !bWall ? 1 : WallHit.bStartPenetrating ? 2 : 3;
			return false;
		}
		FVector WallNormal = FVector(WallHit.ImpactNormal.X, WallHit.ImpactNormal.Y, 0.f).GetSafeNormal();
		GLastFailText = FString::Printf(TEXT("wall %s at %s, normal %s;"), *GetNameSafe(WallHit.GetActor()), *WallHit.ImpactPoint.ToCompactString(), *WallHit.ImpactNormal.ToCompactString());
		if (FVector::DotProduct(WallNormal, -Fwd) < 0.5f)
		{
			GLastFail = 4;
			return false;   // wall at too steep an angle to us
		}

		// 2. Top surface. Try a few points from just inside the wall face to a little in front of it,
		//    so both block tops and cornices that stick out of a taller wall are found.
		//    The first point (nearest the wall) with a walkable top in range wins.
		const float TraceTopZ = Query.Feet.Z + Query.MaxHeight + 15.f;
		const FVector WallXY = FVector(WallHit.ImpactPoint.X, WallHit.ImpactPoint.Y, 0.f);
		FHitResult TopHit;
		bool bTop = false;
		// An open joint between two stones can swallow a single line: where the line just inside the face finds
		// nothing at all, it is tried again a hand's width to each side along the wall.
		const FVector Along = FVector(-WallNormal.Y, WallNormal.X, 0.f);
		for (const float Offset : { -20.f, 8.f, 22.f, 36.f })
		{
			for (const float Side : { 0.f, 7.f, -7.f })
			{
				const FVector P = WallXY + WallNormal * Offset + Along * Side;
				const FVector TopStart = FVector(P.X, P.Y, TraceTopZ);
				const FVector TopEnd = FVector(P.X, P.Y, Query.Feet.Z + Query.MinHeight - 5.f);
				FHitResult Hit;
				const bool bHit = World->LineTraceSingleByChannel(Hit, TopStart, TopEnd, ECC_Visibility, Params);
				if (bHit && !Hit.bStartPenetrating && Hit.ImpactNormal.Z >= 0.7f)
				{
					const float H = Hit.ImpactPoint.Z - Query.Feet.Z;
					// Hand room: the space just above this edge, seen from our side, must be open.
					// (This also rejects surfaces hidden inside a wall, e.g. where wall pieces stack.)
					FHitResult HandHit;
					const FVector HandPoint = Hit.ImpactPoint + FVector::UpVector * 12.f;
					const FVector HandStart = HandPoint + WallNormal * (ProbeLength + 20.f);
					const bool bHandBlocked = World->LineTraceSingleByChannel(HandHit, HandStart, HandPoint, ECC_Visibility, Params);
					GLastFailText += FString::Printf(TEXT(" [at %.0f: top %.0f cm, hand %s]"), Offset, H,
						bHandBlocked ? *FString::Printf(TEXT("blocked by %s %.0f cm along"), *GetNameSafe(HandHit.GetActor()), HandHit.Distance) : TEXT("free"));
					if (H >= Query.MinHeight && H <= Query.MaxHeight && !bHandBlocked)
					{
						TopHit = Hit;
						bTop = true;
						if (bDebugDraw)
						{
							DrawDebugLine(World, TopStart, Hit.ImpactPoint, FColor::Green, false, LifeTime);
						}
					}
					break;   // a surface was found here: the lines beside it would say the same
				}
				GLastFailText += FString::Printf(TEXT(" [at %.0f%+.0f: %s]"), Offset, Side, bHit ? *FString::Printf(TEXT("top slopes, normal z %.2f"), Hit.ImpactNormal.Z) : TEXT("nothing under the line"));
				if (bDebugDraw)
				{
					DrawDebugLine(World, TopStart, TopEnd, FColor::Red, false, LifeTime);
				}
				if (bHit || Offset > 0.f)
				{
					break;   // only the line inside the wall is tried again, and only where it found nothing
				}
			}
			if (bTop)
			{
				break;
			}
		}
		if (!bTop)
		{
			GLastFail = 5;
			return false;
		}
		const float Height = TopHit.ImpactPoint.Z - Query.Feet.Z;

		// Refine the wall point right under the edge (the probe may have hit lower on a sloped face).
		FVector WallPoint = FVector(WallHit.ImpactPoint.X, WallHit.ImpactPoint.Y, TopHit.ImpactPoint.Z - 8.f);
		{
			FHitResult EdgeHit;
			const FVector EdgeStart = WallPoint + WallNormal * (ProbeLength + 10.f);
			const FVector EdgeEnd = WallPoint - WallNormal * 30.f;
			if (World->LineTraceSingleByChannel(EdgeHit, EdgeStart, EdgeEnd, ECC_Visibility, Params) && FMath::Abs(EdgeHit.ImpactNormal.Z) < 0.3f)
			{
				WallPoint = EdgeHit.ImpactPoint;
				WallNormal = FVector(EdgeHit.ImpactNormal.X, EdgeHit.ImpactNormal.Y, 0.f).GetSafeNormal();
			}
		}

		OutLedge.WallPoint = WallPoint;
		OutLedge.WallNormal = WallNormal;
		OutLedge.TopPoint = FVector(WallPoint.X, WallPoint.Y, TopHit.ImpactPoint.Z) - WallNormal * 20.f;
		OutLedge.Height = Height;

		// 4. Depth: is the top surface still there MaxVaultDepth behind the edge?
		FHitResult DepthHit;
		const FVector DepthXY = WallPoint - WallNormal * Query.MaxVaultDepth;
		const FVector DepthStart = FVector(DepthXY.X, DepthXY.Y, TopHit.ImpactPoint.Z + 10.f);
		const FVector DepthEnd = FVector(DepthXY.X, DepthXY.Y, Query.Feet.Z - 60.f);
		const bool bDepth = World->LineTraceSingleByChannel(DepthHit, DepthStart, DepthEnd, ECC_Visibility, Params);
		if (bDepth && !DepthHit.bStartPenetrating && DepthHit.ImpactPoint.Z < TopHit.ImpactPoint.Z - 40.f && DepthHit.ImpactNormal.Z > 0.7f)
		{
			// The top ends within MaxVaultDepth and there is floor behind: thin obstacle. A second line beside the
			// first must agree, so that a joint in a deep block is not taken for its far side.
			FHitResult Beside;
			const FVector Shift = FVector(-WallNormal.Y, WallNormal.X, 0.f) * 7.f;
			const bool bBeside = World->LineTraceSingleByChannel(Beside, DepthStart + Shift, DepthEnd + Shift, ECC_Visibility, Params);
			if (!bBeside || Beside.ImpactPoint.Z < TopHit.ImpactPoint.Z - 40.f)
			{
				OutLedge.bThin = true;
				OutLedge.LandingPoint = DepthHit.ImpactPoint - WallNormal * (Radius * 0.5f);
			}
		}
		if (bDebugDraw)
		{
			DrawDebugLine(World, DepthStart, bDepth ? DepthHit.ImpactPoint : DepthEnd, OutLedge.bThin ? FColor::Cyan : FColor::Yellow, false, LifeTime);
		}

		// Room to stand on top?
		const FVector StandPoint = FVector(WallPoint.X, WallPoint.Y, TopHit.ImpactPoint.Z) - WallNormal * (Radius + 10.f) + Up * (HalfHeight + 2.f);
		OutLedge.bRoomOnTop = CapsuleFits(Character, StandPoint);

		if (bDebugDraw)
		{
			DrawDebugSphere(World, OutLedge.TopPoint, 8.f, 8, FColor::Orange, false, LifeTime);
			DrawDebugCapsule(World, StandPoint, HalfHeight, Radius, FQuat::Identity, OutLedge.bRoomOnTop ? FColor::Green : FColor::Red, false, LifeTime);
		}
		return true;
	}
}
