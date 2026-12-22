// Vaultborn - the player's input actions and default key bindings.
//
// A designer can create a "VB Input Config" Data Asset in the editor and assign it to the
// player controller. If none is assigned, CreateDefault() builds the default bindings in code,
// so the game is playable with no editor setup.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "VBInputConfig.generated.h"

class UInputAction;
class UInputMappingContext;

UCLASS(BlueprintType)
class VAULTBORN_API UVBInputConfig : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputMappingContext> MappingContext;

	/** Axis2D: X = right, Y = forward. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> Move;

	/** Axis2D: mouse look (already per-frame deltas). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> Look;

	/** Axis2D: gamepad look (scaled by delta time in the mapping). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> LookGamepad;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> Jump;

	/** Hold to sprint (keyboard: Left Shift). Releasing it returns to the jog. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> Sprint;

	/** Toggle: press once to sprint, stops automatically when you stop moving (gamepad: click the left stick). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> SprintToggle;

	/** Hold to walk slowly. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> SlowWalk;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> Dodge;

	/** Draw the weapon, or put it away (keyboard: R, gamepad: D-pad up). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> DrawWeapon;

	/** Change the weapon's form: sealed to awakened and back (keyboard: F, gamepad: left bumper). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> WeaponForm;

	/** Builds the default actions and keyboard/mouse + gamepad bindings (see GDD "Default controls"). */
	static UVBInputConfig* CreateDefault(UObject* Outer);
};
