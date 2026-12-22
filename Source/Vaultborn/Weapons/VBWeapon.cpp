// Vaultborn - a weapon in the world.

#include "Weapons/VBWeapon.h"

#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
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
	UStaticMeshComponent* MakeMeshPart(AActor* Owner, const TCHAR* Name)
	{
		UStaticMeshComponent* Part = Owner->CreateDefaultSubobject<UStaticMeshComponent>(Name);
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

	Ribbon = MakeMeshPart(this, TEXT("Ribbon"));
	Ribbon->SetupAttachment(Blade);
	Ribbon->SetUsingAbsoluteRotation(true);     // it hangs by gravity, whichever way the weapon points (UpdateRibbon)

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
	if (Data.Ribbon)
	{
		Ribbon->AttachToComponent(Blade, FAttachmentTransformRules::SnapToTargetNotIncludingScale, VBWeaponNames::RibbonSocket);
	}

	// Every surface gets its own material instance, so the glow can be driven while the game runs.
	GlowMaterials.Reset();
	for (UStaticMeshComponent* Part : { Blade.Get(), Ribbon.Get() })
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
	if (!Ribbon->GetStaticMesh() || !CarrierMesh || DeltaSeconds <= KINDA_SMALL_NUMBER)
	{
		return;
	}
	const FVector Anchor = Ribbon->GetComponentLocation();
	if (!bRibbonHasPrev || FVector::DistSquared(Anchor, RibbonAnchorPrev) > FMath::Square(150.f))
	{
		// First frame, or the weapon changed place (hand, hip, back): no swing from that jump.
		bRibbonHasPrev = true;
		RibbonVelocity = FVector::ZeroVector;
	}
	else
	{
		RibbonVelocity = FMath::VInterpTo(RibbonVelocity, (Anchor - RibbonAnchorPrev) / DeltaSeconds, DeltaSeconds, 10.f);
	}
	RibbonAnchorPrev = Anchor;

	// It hangs straight down and leans away from where the hilt is going, like cloth dragged through air.
	const float Lean = FMath::Min(RibbonVelocity.Size() * 0.01f * RibbonTrail, RibbonMaxLean);
	const FVector Away = -RibbonVelocity.GetSafeNormal();
	const FVector Hang = (FVector::DownVector * FMath::Cos(FMath::DegreesToRadians(Lean)) + Away * FMath::Sin(FMath::DegreesToRadians(Lean))).GetSafeNormal();
	// The strip is modelled hanging along -Z; its flat side keeps facing the way the carrier faces.
	const FQuat Target = FRotationMatrix::MakeFromZX(-Hang, CarrierMesh->GetRightVector()).ToQuat();
	Ribbon->SetWorldRotation(FMath::QInterpTo(Ribbon->GetComponentQuat(), Target, DeltaSeconds, RibbonFollowSpeed));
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
