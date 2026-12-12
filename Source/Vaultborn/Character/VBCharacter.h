// Vaultborn - the player character (Ren).
//
// C++ owns movement rules and input handling; Blueprints (a child BP) own the look:
// mesh, animation blueprint, camera tuning, effects. Scope so far: run, sprint, slow walk,
// jump (coyote time + buffering), ground dodge, and parkour through the movement component
// (vault, climb onto, ledge hang, shimmy, climb up, drop).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "VBCharacter.generated.h"

class UAnimSequenceBase;
class UCameraComponent;
class USpringArmComponent;
class UVBCharacterMovementComponent;
struct FInputActionValue;

UCLASS()
class VAULTBORN_API AVBCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AVBCharacter(const FObjectInitializer& ObjectInitializer);

	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Movement")
	UVBCharacterMovementComponent* GetVBMovement() const;

	USpringArmComponent* GetCameraBoom() const { return CameraBoom; }
	UCameraComponent* GetFollowCamera() const { return FollowCamera; }

protected:
	virtual void BeginPlay() override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual void Landed(const FHitResult& Hit) override;
	virtual void OnMovementModeChanged(EMovementMode PrevMovementMode, uint8 PreviousCustomMode = 0) override;
	virtual bool CanJumpWhileFalling() const override;

	// --- Components ---

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Camera")
	TObjectPtr<USpringArmComponent> CameraBoom;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Camera")
	TObjectPtr<UCameraComponent> FollowCamera;

	// --- Tuning ---

	/** After running off a ledge, you can still jump for this long (seconds). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0"))
	float CoyoteTime = 0.15f;

	/** Pressing jump this long before landing still jumps on landing (seconds). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Jump", meta = (ClampMin = "0"))
	float JumpBufferTime = 0.15f;

	/** A dodge pressed this long before it is allowed (e.g. just before landing) still happens (seconds). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Dodge", meta = (ClampMin = "0"))
	float DodgeBufferTime = 0.15f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Camera", meta = (ClampMin = "5", ClampMax = "170"))
	float DefaultFOV = 90.f;

	/** Camera field of view while sprinting (a small widen sells speed). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Camera", meta = (ClampMin = "5", ClampMax = "170"))
	float SprintFOV = 100.f;

	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Camera", meta = (ClampMin = "0"))
	float FOVInterpSpeed = 6.f;

	// --- One-shot action animations (played on the anim blueprint's montage slot) ---

	/** Played on a dodge with stick input (the character faces the dodge direction). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Animation")
	TObjectPtr<UAnimSequenceBase> DodgeAnim;

	/** Played when jumping off a wall. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Animation")
	TObjectPtr<UAnimSequenceBase> WallJumpAnim;

	/** Montage slot in the animation blueprint that one-shot actions play on. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Animation")
	FName ActionSlotName = TEXT("DefaultSlot");

private:
	// Input handlers
	void Input_Move(const FInputActionValue& Value);
	void Input_Look(const FInputActionValue& Value);
	void Input_JumpStarted(const FInputActionValue& Value);
	void Input_JumpCompleted(const FInputActionValue& Value);
	void Input_SprintToggle(const FInputActionValue& Value);
	void Input_SlowWalkStarted(const FInputActionValue& Value);
	void Input_SlowWalkCompleted(const FInputActionValue& Value);
	void Input_Dodge(const FInputActionValue& Value);

	bool TryDodge();
	/** Plays Anim once on ActionSlotName, sped up or slowed so it lasts TargetDuration seconds (<= 0: natural speed). */
	void PlayActionAnim(UAnimSequenceBase* Anim, float TargetDuration);
	float GetWorldTime() const;
	void DrawMovementDebug() const;

	/** World time when we last went from walking to falling without jumping (for coyote time). */
	float WalkedOffLedgeTime = -1000.f;
	float JumpPressedTime = -1000.f;
	float DodgePressedTime = -1000.f;
	bool bSprintToggled = false;
	float AverageFPS = 60.f;
	float PerfLogTimer = 0.f;

#if !UE_BUILD_SHIPPING
	/** Developer test pilot (vb.Debug.AutoRun). */
	void TickAutoRun(float DeltaSeconds);
	void AutoRunScreenshot(const TCHAR* Name, uint8 Bit);
	FVector AutoRunDirection = FVector::ZeroVector;
	float AutoRunTimer = 0.f;
	uint8 AutoRunShotsTaken = 0;
	bool bAutoRunDidTraversal = false;
#endif
};
