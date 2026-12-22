// Vaultborn - the weapon a character carries.

#include "Weapons/VBWeaponComponent.h"

#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "Vaultborn.h"
#include "Weapons/VBWeapon.h"

UVBWeaponComponent::UVBWeaponComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UVBWeaponComponent::BeginPlay()
{
	Super::BeginPlay();

	const ACharacter* Carrier = Cast<ACharacter>(GetOwner());
	if (Definition.IsNull() || !Carrier)
	{
		return;
	}
	// Loaded here, once, as the level starts (a short wait at spawn is fine; mid-fight weapon pick-ups would load ahead of time).
	LoadedDefinition = Definition.LoadSynchronous();
	if (!LoadedDefinition || !LoadedDefinition->GetForm(StartForm).Mesh)
	{
		UE_LOG(LogVaultborn, Warning, TEXT("%s: weapon %s is missing or has no mesh for its starting form; carrying nothing."),
			*GetNameSafe(GetOwner()), *Definition.ToString());
		LoadedDefinition = nullptr;
		return;
	}
	FActorSpawnParameters Params;
	Params.Owner = GetOwner();
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Weapon = GetWorld()->SpawnActor<AVBWeapon>(AVBWeapon::StaticClass(), FTransform::Identity, Params);
	if (!Weapon)
	{
		return;
	}
	Weapon->Initialise(LoadedDefinition, Carrier->GetMesh(), StartForm);
	Weapon->OnFormChanged.AddWeakLambda(this, [this](EVBWeaponForm NewForm) { OnFormChanged.Broadcast(NewForm); });
	UE_LOG(LogVaultborn, Log, TEXT("%s: carries %s."), *GetNameSafe(GetOwner()), *LoadedDefinition->DisplayName.ToString());
}

void UVBWeaponComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (Weapon)
	{
		Weapon->Destroy();
		Weapon = nullptr;
	}
	Super::EndPlay(EndPlayReason);
}

void UVBWeaponComponent::ToggleDrawn()
{
	if (Weapon)
	{
		Weapon->SetInHand(!Weapon->IsInHand());
	}
}

bool UVBWeaponComponent::ToggleForm()
{
	return Weapon && Weapon->StartTransform(Weapon->GetForm() == EVBWeaponForm::Sealed ? EVBWeaponForm::Awakened : EVBWeaponForm::Sealed);
}

EVBWeaponForm UVBWeaponComponent::GetForm() const
{
	return Weapon ? Weapon->GetForm() : StartForm;
}

bool UVBWeaponComponent::IsDrawn() const
{
	return Weapon && Weapon->IsInHand();
}

const FVBWeaponFormData* UVBWeaponComponent::GetFormData() const
{
	return Weapon && LoadedDefinition ? &LoadedDefinition->GetForm(Weapon->GetForm()) : nullptr;
}

float UVBWeaponComponent::GetDamageMultiplier() const
{
	const FVBWeaponFormData* Data = GetFormData();
	return Data ? Data->DamageMultiplier : 1.f;
}

float UVBWeaponComponent::GetRangeMultiplier() const
{
	const FVBWeaponFormData* Data = GetFormData();
	return Data ? Data->RangeMultiplier : 1.f;
}

float UVBWeaponComponent::GetAttackSpeedMultiplier() const
{
	const FVBWeaponFormData* Data = GetFormData();
	return Data ? Data->AttackSpeedMultiplier : 1.f;
}

bool UVBWeaponComponent::HasEnergyAttacks() const
{
	const FVBWeaponFormData* Data = GetFormData();
	return Data && Data->bEnergyAttacks;
}
