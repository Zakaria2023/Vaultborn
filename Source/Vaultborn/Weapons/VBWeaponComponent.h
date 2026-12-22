// Vaultborn - the weapon a character carries: spawns it, draws and sheathes it, changes its form, and answers
// what its current form means in numbers.
//
// The character (input) and, later, the combat system talk to this component, never to the weapon actor directly.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Weapons/VBWeaponDefinition.h"
#include "VBWeaponComponent.generated.h"

class AVBWeapon;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FVBWeaponFormChanged, EVBWeaponForm, NewForm);

UCLASS(ClassGroup = "Vaultborn", meta = (BlueprintSpawnableComponent))
class VAULTBORN_API UVBWeaponComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UVBWeaponComponent();

	/**
	 * The weapon. Not set: the character carries none.
	 *
	 * A soft reference, loaded when play begins. A hard reference set in a C++ constructor would load the weapon's
	 * meshes and materials while the editor starts, and whatever is loaded then stays locked in memory for the
	 * session (FUObjectArray::CloseDisregardForGC roots it): tools can no longer rebuild those assets.
	 */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Weapon")
	TSoftObjectPtr<UVBWeaponDefinition> Definition;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Weapon")
	EVBWeaponForm StartForm = EVBWeaponForm::Sealed;

	/** Draws the weapon, or puts it away. */
	UFUNCTION(BlueprintCallable, Category = "Vaultborn|Weapon")
	void ToggleDrawn();

	/** Changes sealed to awakened or back. False if it cannot right now. */
	UFUNCTION(BlueprintCallable, Category = "Vaultborn|Weapon")
	bool ToggleForm();

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Weapon")
	AVBWeapon* GetWeapon() const { return Weapon; }

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Weapon")
	EVBWeaponForm GetForm() const;

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Weapon")
	bool IsDrawn() const;

	/** The weapon's data once play has begun; null without a weapon. */
	const UVBWeaponDefinition* GetLoadedDefinition() const { return LoadedDefinition; }

	/** Combat numbers of the current form (1 without a weapon). */
	UFUNCTION(BlueprintPure, Category = "Vaultborn|Weapon")
	float GetDamageMultiplier() const;

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Weapon")
	float GetRangeMultiplier() const;

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Weapon")
	float GetAttackSpeedMultiplier() const;

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Weapon")
	bool HasEnergyAttacks() const;

	/** Fires when the weapon has taken a new form. */
	UPROPERTY(BlueprintAssignable, Category = "Vaultborn|Weapon")
	FVBWeaponFormChanged OnFormChanged;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	const FVBWeaponFormData* GetFormData() const;

	/** Definition, once loaded. */
	UPROPERTY(Transient)
	TObjectPtr<UVBWeaponDefinition> LoadedDefinition;

	UPROPERTY(Transient)
	TObjectPtr<AVBWeapon> Weapon;
};
