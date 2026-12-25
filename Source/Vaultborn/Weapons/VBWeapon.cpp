// Vaultborn - a weapon in the world.

#include "Weapons/VBWeapon.h"

#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SplineMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "StaticMeshResources.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Vaultborn.h"

namespace VBWeaponNames
{
	// Parameters of M_VB_WeaponSurface and M_VB_EnergyPulse (Tools/Unreal/setup_eclipse_fang.py).
	static const FName Glow(TEXT("Glow"));
	static const FName Overdrive(TEXT("Overdrive"));
	static const FName GlowColor(TEXT("GlowColor"));
	static const FName PulseFade(TEXT("Fade"));
	static const FName RibbonSocket(TEXT("Ribbon"));
}

namespace
{
	template <typename PartType = UStaticMeshComponent>
	PartType* MakeMeshPart(AActor* Owner, const TCHAR* Name)
	{
		PartType* Part = Owner->CreateDefaultSubobject<PartType>(Name);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		return Part;
	}

	float EaseOut(float T)
	{
		const float Inv = 1.f - FMath::Clamp(T, 0.f, 1.f);
		return 1.f - Inv * Inv * Inv;
	}
}

AVBWeapon::AVBWeapon()
{
	PrimaryActorTick.bCanEverTick = true;
	// After the carrier's animation, so the ribbon reads this frame's hand position.
	PrimaryActorTick.TickGroup = TG_PostPhysics;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Blade = MakeMeshPart(this, TEXT("Blade"));
	Blade->SetupAttachment(Root);

	// The ribbon's mesh is bent along a curve that UpdateRibbon gives in world directions, measured from the ring:
	// so the component follows the ring's place but neither the weapon's rotation nor its size.
	Ribbon = MakeMeshPart<USplineMeshComponent>(this, TEXT("Ribbon"));
	Ribbon->SetupAttachment(Blade);
	Ribbon->SetMobility(EComponentMobility::Movable);       // a spline mesh is static unless told otherwise
	Ribbon->SetUsingAbsoluteRotation(true);
	Ribbon->SetUsingAbsoluteScale(true);
	Ribbon->SetForwardAxis(ESplineMeshAxis::Z, false);      // the ribbon is modelled hanging along -Z
	Ribbon->SetStartRoll(UE_HALF_PI, false);                // lays its width across the way it hangs out (UpdateRibbon)
	Ribbon->SetEndRoll(UE_HALF_PI, false);

	Scabbard = MakeMeshPart(this, TEXT("Scabbard"));
	Scabbard->SetupAttachment(Root);

	Pulse = MakeMeshPart(this, TEXT("Pulse"));
	Pulse->SetupAttachment(Root);
	Pulse->SetCastShadow(false);
	Pulse->SetVisibility(false);

	GlowLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("GlowLight"));
	GlowLight->SetupAttachment(Blade);
	GlowLight->SetRelativeLocation(FVector(4.f, 0.f, 45.f));
	GlowLight->SetIntensityUnits(ELightUnits::Candelas);
	GlowLight->SetIntensity(0.f);
	GlowLight->SetAttenuationRadius(450.f);
	// A point with no size, inside the blade. (Given a source radius it reaches out of the metal and shows on the
	// blade as a white ball of light.)
	GlowLight->SetCastShadows(false);
	GlowLight->SetVisibility(false);
}

void AVBWeapon::Initialise(UVBWeaponDefinition* InDefinition, USkeletalMeshComponent* InCarrierMesh, EVBWeaponForm StartForm)
{
	Definition = InDefinition;
	CarrierMesh = InCarrierMesh;
	if (!Definition || !CarrierMesh)
	{
		return;
	}
	GlowLight->SetLightColor(Definition->EnergyColor);
	if (Definition->PulseMesh)
	{
		Pulse->SetStaticMesh(Definition->PulseMesh);
		if (Definition->PulseMaterial)
		{
			PulseMaterial = UMaterialInstanceDynamic::Create(Definition->PulseMaterial, this);
			PulseMaterial->SetVectorParameterValue(VBWeaponNames::GlowColor, Definition->EnergyColor);
			Pulse->SetMaterial(0, PulseMaterial);
		}
	}

	// The scabbard belongs to the sealed form and stays on the body whatever the weapon does.
	const FVBWeaponFormData& SealedData = Definition->Sealed;
	if (SealedData.Scabbard)
	{
		Scabbard->SetStaticMesh(SealedData.Scabbard);
		Scabbard->AttachToComponent(CarrierMesh, FAttachmentTransformRules::SnapToTargetNotIncludingScale, SealedData.Carried.Bone);
		Scabbard->SetRelativeTransform(SealedData.Carried.Offset);
	}
	else
	{
		Scabbard->SetVisibility(false);
	}

	bInHand = false;
	ApplyForm(StartForm);
	ApplyRest();
	UpdateMount();
}

bool AVBWeapon::GetScabbardRods(const USceneComponent*& OutPart, TArray<FVBScabbardRod>& OutRods) const
{
	OutRods.Reset();
	const UStaticMesh* Mesh = Scabbard ? Scabbard->GetStaticMesh() : nullptr;
	if (!Mesh || !Scabbard->IsVisible())
	{
		return false;
	}
	OutPart = Scabbard;
	// It runs along the longest side of the mesh's box. Of the two other sides the smaller is its thickness; the
	// larger holds its width and its curve.
	const FBox Box = Mesh->GetBoundingBox();
	const FVector Size = Box.GetSize();
	const int32 Long = Size.X >= Size.Y && Size.X >= Size.Z ? 0 : Size.Y >= Size.Z ? 1 : 2;
	const int32 SideA = (Long + 1) % 3;
	const int32 SideB = (Long + 2) % 3;
	const int32 WideSide = Size[SideA] >= Size[SideB] ? SideA : SideB;
	const int32 ThinSide = SideA + SideB - WideSide;
	const FVector Scale = Scabbard->GetComponentScale().GetAbs();
	FVector Wide = FVector::ZeroVector;
	Wide[WideSide] = 1.0;

	// Cut across at a few places: at each, the box of the mesh's own points near the cut gives the middle, the
	// width and the thickness there. One rod runs from each cut to the next.
	constexpr int32 Stretches = 4;
	constexpr double Near = 0.3;            // of a stretch, to either side of a cut
	FBox Cuts[Stretches + 1];
	for (FBox& Cut : Cuts)
	{
		Cut.Init();
	}
	const FStaticMeshRenderData* Data = Mesh->GetRenderData();
	const FPositionVertexBuffer* Points = Data && Data->LODResources.Num() > 0 ? &Data->LODResources[0].VertexBuffers.PositionVertexBuffer : nullptr;
	const double Step = Size[Long] / Stretches;
	if (Points && Points->GetNumVertices() > 0 && Points->GetVertexData() != nullptr && Step > UE_KINDA_SMALL_NUMBER)
	{
		for (uint32 Index = 0; Index < Points->GetNumVertices(); ++Index)
		{
			const FVector Point(Points->VertexPosition(Index));
			const double At = (Point[Long] - Box.Min[Long]) / Step;
			const int32 Cut = FMath::Clamp(FMath::RoundToInt32(At), 0, Stretches);
			if (FMath::Abs(At - Cut) <= Near)
			{
				Cuts[Cut] += Point;
			}
		}
	}
	bool bAllCuts = true;
	for (const FBox& Cut : Cuts)
	{
		bAllCuts &= static_cast<bool>(Cut.IsValid);
	}
	if (!bAllCuts)
	{
		// The points cannot be read (a packaged game keeps them only for meshes marked so): one rod, the whole box.
		FVBScabbardRod Rod;
		Rod.HalfWide = static_cast<float>(0.5 * Size[WideSide] * Scale[WideSide]);
		Rod.HalfThin = static_cast<float>(0.5 * Size[ThinSide] * Scale[ThinSide]);
		FVector Half = FVector::ZeroVector;
		Half[Long] = FMath::Max(0.5 * Size[Long] - 0.5 * Size[WideSide], 0.0);
		Rod.From = Box.GetCenter() - Half;
		Rod.To = Box.GetCenter() + Half;
		Rod.Wide = Wide;
		OutRods.Add(Rod);
		return true;
	}
	for (int32 Index = 0; Index < Stretches; ++Index)
	{
		const FVector SizeFrom = Cuts[Index].GetSize();
		const FVector SizeTo = Cuts[Index + 1].GetSize();
		FVBScabbardRod Rod;
		Rod.HalfWide = static_cast<float>(0.5 * FMath::Max(SizeFrom[WideSide], SizeTo[WideSide]) * Scale[WideSide]);
		Rod.HalfThin = static_cast<float>(0.5 * FMath::Max(SizeFrom[ThinSide], SizeTo[ThinSide]) * Scale[ThinSide]);
		Rod.From = Cuts[Index].GetCenter();
		Rod.To = Cuts[Index + 1].GetCenter();
		Rod.From[Long] = Box.Min[Long] + Step * Index;
		Rod.To[Long] = Box.Min[Long] + Step * (Index + 1);
		// A rod's ends are round: the two at the scabbard's own ends start that far in.
		if (Index == 0)
		{
			Rod.From[Long] += FMath::Min(0.5 * SizeFrom[WideSide], 0.5 * Step);
		}
		if (Index == Stretches - 1)
		{
			Rod.To[Long] -= FMath::Min(0.5 * SizeTo[WideSide], 0.5 * Step);
		}
		Rod.Wide = Wide;
		OutRods.Add(Rod);
	}
	return true;
}

void AVBWeapon::ApplyRest()
{
	const FVBWeaponFormData& Data = Definition->GetForm(Form);
	// Put away it carries no light of its own: a hand's width from the carrier's back, even a weak one burns a white spot into it.
	SetGlow(Data.RestGlow * (bInHand ? 1.f : Definition->CarriedGlow), 0.f);
	SetLight(bInHand ? Data.RestLight : 0.f);
}

void AVBWeapon::ApplyForm(EVBWeaponForm NewForm)
{
	Form = NewForm;
	const FVBWeaponFormData& Data = Definition->GetForm(Form);
	Blade->SetStaticMesh(Data.Mesh);
	Blade->EmptyOverrideMaterials();
	Ribbon->SetStaticMesh(Data.Ribbon);
	Ribbon->EmptyOverrideMaterials();
	Ribbon->SetVisibility(Data.Ribbon != nullptr);
	RibbonLength = RibbonTop = 0.f;
	if (Data.Ribbon)
	{
		Ribbon->AttachToComponent(Blade, FAttachmentTransformRules::SnapToTargetNotIncludingScale, VBWeaponNames::RibbonSocket);
		// The mesh hangs from its pivot (the ring) along -Z; the knot reaches a little above it.
		const FBox Box = Data.Ribbon->GetBoundingBox();
		RibbonLength = static_cast<float>(-Box.Min.Z);
		RibbonTop = static_cast<float>(FMath::Max(Box.Max.Z, 0.0));
		bRibbonNew = true;
	}

	// Every surface gets its own material instance, so the glow can be driven while the game runs.
	GlowMaterials.Reset();
	for (UStaticMeshComponent* Part : { Blade.Get(), static_cast<UStaticMeshComponent*>(Ribbon.Get()) })
	{
		for (int32 Slot = 0; Slot < Part->GetNumMaterials(); ++Slot)
		{
			if (UMaterialInstanceDynamic* Material = Part->CreateAndSetMaterialInstanceDynamic(Slot))
			{
				Material->SetVectorParameterValue(VBWeaponNames::GlowColor, Definition->EnergyColor);
				GlowMaterials.Add(Material);
			}
		}
	}
}

void AVBWeapon::UpdateMount()
{
	if (!Definition || !CarrierMesh)
	{
		return;
	}
	const FVBWeaponFormData& Data = Definition->GetForm(Form);
	const FVBWeaponMount& Mount = bInHand ? Data.Hand : Data.Carried;
	AttachToComponent(CarrierMesh, FAttachmentTransformRules::SnapToTargetNotIncludingScale, Mount.Bone);
	SetActorRelativeTransform(Mount.Offset);
	bRibbonCarried = true;
}

void AVBWeapon::SetInHand(bool bNewInHand)
{
	if (Definition && bInHand != bNewInHand && !IsTransforming())
	{
		bInHand = bNewInHand;
		UpdateMount();
		ApplyRest();
	}
}

void AVBWeapon::SetGlow(float Glow, float Overdrive)
{
	for (UMaterialInstanceDynamic* Material : GlowMaterials)
	{
		Material->SetScalarParameterValue(VBWeaponNames::Glow, Glow);
		Material->SetScalarParameterValue(VBWeaponNames::Overdrive, Overdrive);
	}
}

void AVBWeapon::SetLight(float Candelas)
{
	GlowLight->SetIntensity(Candelas);
	GlowLight->SetVisibility(Candelas > 0.01f);
}

bool AVBWeapon::StartTransform(EVBWeaponForm NewForm)
{
	if (!Definition || IsTransforming() || NewForm == Form || !Definition->GetForm(NewForm).Mesh)
	{
		return false;
	}
	if (!bInHand)
	{
		bInHand = true;
		UpdateMount();
	}
	PendingForm = NewForm;
	TransformTime = 0.f;
	bSwapped = false;
	const FVBWeaponFormData& Data = Definition->GetForm(Form);
	GlowAtStart = Data.RestGlow;
	LightAtStart = Data.RestLight;

	if (Definition->GatherEffect)
	{
		UNiagaraFunctionLibrary::SpawnSystemAttached(Definition->GatherEffect, Blade, NAME_None, FVector(0.f, 0.f, 40.f),
			FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, true);
	}
	UAnimMontage* Montage = NewForm == EVBWeaponForm::Awakened ? Definition->AwakenMontage : Definition->SealMontage;
	if (Montage)
	{
		if (UAnimInstance* Anim = CarrierMesh->GetAnimInstance())
		{
			Anim->Montage_Play(Montage);
		}
	}
	return true;
}

void AVBWeapon::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Definition && IsTransforming())
	{
		TickTransform(DeltaSeconds);
	}
	UpdateRibbon(DeltaSeconds);
}

void AVBWeapon::UpdateRibbon(float DeltaSeconds)
{
	if (!Ribbon->GetStaticMesh() || !CarrierMesh || RibbonLength <= KINDA_SMALL_NUMBER || DeltaSeconds <= KINDA_SMALL_NUMBER)
	{
		return;
	}
	const FVector Ring = Ribbon->GetComponentLocation();
	const float Link = RibbonLength / RibbonLinks;
	if (bRibbonNew)
	{
		for (int32 Index = 0; Index <= RibbonLinks; ++Index)
		{
			RibbonPoints[Index] = RibbonPointsBefore[Index] = Ring - FVector(0.f, 0.f, Link * Index);
		}
		RibbonTimeOwed = 0.f;
	}
	else if (bRibbonCarried)
	{
		const FVector Jump = Ring - RibbonPoints[0];
		for (int32 Index = 0; Index <= RibbonLinks; ++Index)
		{
			RibbonPoints[Index] += Jump;
			RibbonPointsBefore[Index] += Jump;
		}
	}
	bRibbonNew = bRibbonCarried = false;

	// The carrier's body, as an upright cylinder from the feet to the shoulders around the middle of their capsule.
	const AActor* Carrier = CarrierMesh->GetOwner();
	const FVector Middle = Carrier ? Carrier->GetActorLocation() : FVector::ZeroVector;
	const bool bBody = Carrier && RibbonBodyRadius > 0.f;
	constexpr float ShouldersAboveMiddle = 60.f;

	// Keeps every point out of the body and one link's length from the point above it.
	const auto Hold = [&]()
	{
		for (int32 Pass = 0; Pass < 3; ++Pass)
		{
			for (int32 Index = 1; Index <= RibbonLinks; ++Index)
			{
				FVector& Point = RibbonPoints[Index];
				if (bBody && Point.Z < Middle.Z + ShouldersAboveMiddle)
				{
					const FVector Out = FVector(Point.X - Middle.X, Point.Y - Middle.Y, 0.0);
					const double Distance = Out.Size();
					if (Distance < RibbonBodyRadius && Distance > UE_KINDA_SMALL_NUMBER)
					{
						Point += Out * ((RibbonBodyRadius - Distance) / Distance);
					}
				}
				const FVector FromAbove = Point - RibbonPoints[Index - 1];
				const double Length = FromAbove.Size();
				if (Length > UE_KINDA_SMALL_NUMBER)
				{
					Point = RibbonPoints[Index - 1] + FromAbove * (Link / Length);
				}
			}
		}
	};

	// Steps of a fixed length keep the chain steady at any frame rate. Each point keeps going the way it went,
	// loses a part of that speed to the air, and falls.
	constexpr float StepSeconds = 1.f / 120.f;
	constexpr int32 MostSteps = 8;
	RibbonTimeOwed = FMath::Min(RibbonTimeOwed + DeltaSeconds, MostSteps * StepSeconds);
	const int32 Steps = FMath::FloorToInt32(RibbonTimeOwed / StepSeconds);
	RibbonTimeOwed -= Steps * StepSeconds;
	const FVector RingBefore = RibbonPoints[0];
	const float Kept = FMath::Max(0.f, 1.f - RibbonDrag * StepSeconds);
	const FVector Fall(0.f, 0.f, GetWorld()->GetGravityZ() * StepSeconds * StepSeconds);
	for (int32 Step = 1; Step <= Steps; ++Step)
	{
		RibbonPoints[0] = FMath::Lerp(RingBefore, Ring, static_cast<float>(Step) / Steps);
		for (int32 Index = 1; Index <= RibbonLinks; ++Index)
		{
			const FVector Now = RibbonPoints[Index];
			RibbonPoints[Index] += (Now - RibbonPointsBefore[Index]) * Kept + Fall;
			RibbonPointsBefore[Index] = Now;
		}
		Hold();
	}
	RibbonPoints[0] = Ring;
	if (Steps == 0)
	{
		Hold();     // a frame shorter than one step: the chain still follows the ring
	}

	// The mesh, bent along one curve from the free end (the mesh's lowest point) up to the top of the knot. The
	// component's own space is the world's directions measured from the ring (see the constructor).
	const FVector End = RibbonPoints[RibbonLinks];
	const FVector UpAtRing = (RibbonPoints[0] - RibbonPoints[1]).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	const FVector UpAtEnd = (RibbonPoints[RibbonLinks - 1] - End).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	const float Span = RibbonLength + RibbonTop;
	Ribbon->SetStartAndEnd(End - Ring, UpAtEnd * Span, UpAtRing * RibbonTop, UpAtRing * Span, false);

	// Its width lies level, across the direction it hangs out to. That direction is followed without ever turning
	// it around, or the ribbon would flip over each time it swings through straight-down.
	FVector Toward(End.X - Ring.X, End.Y - Ring.Y, 0.0);
	if (Toward.SizeSquared() > 4.0)
	{
		Toward.Normalize();
		if ((Toward | RibbonHangsToward) < 0.0)
		{
			Toward = -Toward;
		}
		RibbonHangsToward = FMath::Lerp(RibbonHangsToward, Toward, FMath::Min(1.f, DeltaSeconds * 8.f)).GetSafeNormal2D(UE_SMALL_NUMBER, RibbonHangsToward);
	}
	// The engine builds each slice's frame from this direction and the curve's own; the level direction across
	// the swing is never parallel to a curve that lies in the swing's plane.
	Ribbon->SetSplineUpDir(FVector(-RibbonHangsToward.Y, RibbonHangsToward.X, 0.0), false);
	Ribbon->UpdateMesh();
	Ribbon->UpdateBounds();
}

float AVBWeapon::GetRibbonLean() const
{
	if (!Ribbon->GetStaticMesh() || RibbonLength <= KINDA_SMALL_NUMBER)
	{
		return 0.f;
	}
	const FVector Hangs = (RibbonPoints[RibbonLinks] - RibbonPoints[0]).GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector);
	return static_cast<float>(FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(-Hangs.Z, -1.0, 1.0))));
}

void AVBWeapon::TickTransform(float DeltaSeconds)
{
	TransformTime += DeltaSeconds;
	const float SwapTime = FMath::Min(Definition->TransformSwapTime, Definition->TransformDuration - 0.05f);
	const bool bGrowing = PendingForm == EVBWeaponForm::Awakened;

	if (TransformTime < SwapTime)
	{
		// The weapon floods with light.
		const float K = TransformTime / SwapTime;
		SetGlow(FMath::Lerp(GlowAtStart, Definition->TransformGlow, K * K), K * K);
		SetLight(FMath::Lerp(LightAtStart, Definition->TransformLight, K * K));
		Blade->SetRelativeScale3D(FVector(1.f + (bGrowing ? 0.07f : -0.05f) * K));
		return;
	}

	if (!bSwapped)
	{
		// Inside the light it takes its new shape, and the light bursts outward.
		bSwapped = true;
		ApplyForm(PendingForm);
		Pulse->SetVisibility(Pulse->GetStaticMesh() != nullptr);
		if (Definition->BurstEffect)
		{
			UNiagaraFunctionLibrary::SpawnSystemAttached(Definition->BurstEffect, Blade, NAME_None, FVector(0.f, 0.f, 40.f),
				FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, true);
		}
		const FVBWeaponFormData& NewData = Definition->GetForm(Form);
		UE_LOG(LogVaultborn, Display, TEXT("%s: now %s (damage x%.2f, range x%.2f, speed x%.2f, energy attacks %s)."),
			*Definition->DisplayName.ToString(), Form == EVBWeaponForm::Awakened ? TEXT("awakened") : TEXT("sealed"),
			NewData.DamageMultiplier, NewData.RangeMultiplier, NewData.AttackSpeedMultiplier, NewData.bEnergyAttacks ? TEXT("yes") : TEXT("no"));
		OnFormChanged.Broadcast(Form);
	}

	const FVBWeaponFormData& Data = Definition->GetForm(Form);
	const float K = FMath::Clamp((TransformTime - SwapTime) / (Definition->TransformDuration - SwapTime), 0.f, 1.f);
	const float Fade = (1.f - K) * (1.f - K);
	// The light drains away and the new shape settles to its size.
	SetGlow(FMath::Lerp(Data.RestGlow, Definition->TransformGlow, Fade), Fade);
	SetLight(FMath::Lerp(Data.RestLight, Definition->TransformLight, Fade));
	Blade->SetRelativeScale3D(FVector(FMath::Lerp(bGrowing ? 0.80f : 1.15f, 1.f, EaseOut(K * 1.6f))));
	if (Pulse->IsVisible())
	{
		// The mesh is the engine's 1 m sphere: scale = diameter in metres.
		// Quick: out and gone in the first 60 % of the settling time, so it reads as a snap of light, not a dome.
		const float Radius = FMath::Lerp(15.f, Definition->PulseRadius, EaseOut(K * 1.6f));
		Pulse->SetRelativeScale3D(FVector(Radius / 50.f));
		if (PulseMaterial)
		{
			PulseMaterial->SetScalarParameterValue(VBWeaponNames::PulseFade, FMath::Square(FMath::Clamp(1.f - K * 1.6f, 0.f, 1.f)));
		}
	}

	if (K >= 1.f)
	{
		TransformTime = -1.f;
		Pulse->SetVisibility(false);
		Blade->SetRelativeScale3D(FVector::OneVector);
		ApplyRest();
	}
}
