// Vaultborn - character movement: walk / run / sprint speeds and the ground dodge.
// Later milestones add custom movement modes here (ledge hang, climb, wall-run, balance).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "VBCharacterMovementComponent.generated.h"

UCLASS()
class VAULTBORN_API UVBCharacterMovementComponent : public UCharacterMovementComponent
{
	GENERATED_BODY()

public:
	UVBCharacterMovementComponent();

	/** Ground speed while sprinting (cm/s). Normal running speed is MaxWalkSpeed. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Movement", meta = (ClampMin = "0"))
	float SprintSpeed = 760.f;

	/** Ground speed while the walk key is held (cm/s). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Movement", meta = (ClampMin = "0"))
	float SlowWalkSpeed = 230.f;

	void SetWantsToSprint(bool bInWants) { bWantsToSprint = bInWants; }
	void SetWantsToSlowWalk(bool bInWants) { bWantsToSlowWalk = bInWants; }

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Movement")
	bool IsSprinting() const;

	/** Starting speed of a dodge (cm/s). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Dodge", meta = (ClampMin = "0"))
	float DodgeSpeed = 1250.f;

	/** Speed at the end of the dodge, as a fraction of DodgeSpeed (the dash eases out). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Dodge", meta = (ClampMin = "0", ClampMax = "1"))
	float DodgeEndSpeedFraction = 0.4f;

	/** How long the dodge drives the character (seconds). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Dodge", meta = (ClampMin = "0.05"))
	float DodgeDuration = 0.3f;

	/** Pause after a dodge ends before the next one can start (seconds). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Vaultborn|Dodge", meta = (ClampMin = "0"))
	float DodgeCooldown = 0.15f;

	/** Starts a ground dodge along Direction (flattened). Returns false if not allowed right now. */
	bool StartDodge(const FVector& Direction);

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Dodge")
	bool IsDodging() const { return bIsDodging; }

	bool CanDodge() const;

	virtual float GetMaxSpeed() const override;
	virtual void CalcVelocity(float DeltaTime, float Friction, bool bFluid, float BrakingDeceleration) override;

protected:
	virtual void OnMovementModeChanged(EMovementMode PreviousMovementMode, uint8 PreviousCustomMode) override;

private:
	void EndDodge();
	float GetWorldTime() const;

	bool bWantsToSprint = false;
	bool bWantsToSlowWalk = false;

	bool bIsDodging = false;
	FVector DodgeDirection = FVector::ForwardVector;
	float DodgeStartTime = -1000.f;
	float LastDodgeEndTime = -1000.f;
};
