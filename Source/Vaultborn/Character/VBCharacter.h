// Vaultborn - the player character (Ren).
//
// C++ owns movement rules and input handling; Blueprints (a child BP) own the look:
// mesh, animation blueprint, camera tuning, effects. Scope so far: run, sprint, slow walk,
// jump (coyote time + buffering), ground dodge, parkour through the movement component
// (vault, climb onto, ledge hang, shimmy, climb up, drop), and carrying the sword
// (draw, put away, change form) through the weapon component.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "VBCharacter.generated.h"

class UAnimSequenceBase;
class UCameraComponent;
class UPointLightComponent;
class USpringArmComponent;
class UStaticMeshComponent;
class UVBAttachmentSet;
class UVBBodyLook;
class UVBCharacterMovementComponent;
class UVBWeaponComponent;
struct FInputActionValue;

UCLASS()
class VAULTBORN_API AVBCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AVBCharacter(const FObjectInitializer& ObjectInitializer);

	virtual void Tick(float DeltaSeconds) override;

	/**
	 * The engine calls this when an actor drops below the level's kill height (World Settings > Kill Z), and its
	 * own answer is to destroy the actor. The hero is put back on the ground he last stood on instead.
	 */
	virtual void FellOutOfWorld(const UDamageType& DmgType) override;

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Movement")
	UVBCharacterMovementComponent* GetVBMovement() const;

	UFUNCTION(BlueprintPure, Category = "Vaultborn|Weapon")
	UVBWeaponComponent* GetWeaponComponent() const { return WeaponComponent; }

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

	/**
	 * A soft, cool light that travels with the camera and lights only the hero and his sword (lighting channel 1).
	 * Without it he is a black shape whenever a stage's lights are in front of him, and his coat cannot be seen.
	 * It casts no shadow and does not light the world. Strength and colour: this component's Intensity and
	 * Light Color (in a child Blueprint or here in the constructor).
	 */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Camera")
	TObjectPtr<UPointLightComponent> HeroLight;

	/** The sword: Eclipse Fang (set in the constructor; a child Blueprint can give another definition). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Weapon")
	TObjectPtr<UVBWeaponComponent> WeaponComponent;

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
	float SprintFOV = 97.f;

	/** Extra camera distance while sprinting (cm), so the hero stays framed at speed. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Camera", meta = (ClampMin = "0"))
	float SprintArmLengthOffset = 35.f;

	/** Camera lag speed while sprinting (lower = the camera trails a little more). Normal value: the boom's CameraLagSpeed. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Camera", meta = (ClampMin = "0"))
	float SprintCameraLagSpeed = 14.f;

	/** How fast the camera blends into and out of its sprint settings (FOV, distance, lag). */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Camera", meta = (ClampMin = "0"))
	float FOVInterpSpeed = 4.f;

	// --- Wall run / run up a wall: body lean (the mesh only; the capsule stays upright) ---

	/** How far the body leans away from the wall during a wall run (degrees). The feet go to the wall, the head out over the drop. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|WallRun", meta = (ClampMin = "0", ClampMax = "60"))
	float WallRunBodyRoll = 30.f;

	/** How far the body leans back off the wall while running up it (degrees), so the feet run on the wall. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|WallRun", meta = (ClampMin = "0", ClampMax = "80"))
	float WallClimbBodyPitch = 50.f;

	/** How far short of the wall surface the middle of each foot stays (cm): about half a foot's width. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|WallRun", meta = (ClampMin = "0"))
	float WallRunFootInset = 6.f;

	/** How fast the body leans when a wall run or a run up a wall starts, and straightens when it ends. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|WallRun", meta = (ClampMin = "0"))
	float WallRunRollInterpSpeed = 12.f;

	// --- Look ---

	/**
	 * The visible body: a MetaHuman (body, face, clothes, hair) that follows the mannequin's pose.
	 * When set, the mannequin is hidden and only drives the animation. Not set: the mannequin itself is shown.
	 */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Look")
	TObjectPtr<UVBBodyLook> BodyLook;

	/** Rigid pieces that follow single bones: a costume blockout for the mannequin. Not set: none. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Look")
	TObjectPtr<UVBAttachmentSet> Costume;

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
	void Input_SprintStarted(const FInputActionValue& Value);
	void Input_SprintCompleted(const FInputActionValue& Value);
	void Input_SprintToggle(const FInputActionValue& Value);
	void UpdateWantsToSprint();
	void Input_SlowWalkStarted(const FInputActionValue& Value);
	void Input_SlowWalkCompleted(const FInputActionValue& Value);
	void Input_Dodge(const FInputActionValue& Value);
	void Input_DrawWeapon(const FInputActionValue& Value);
	void Input_WeaponForm(const FInputActionValue& Value);

	bool TryDodge();
	/** Plays Anim once on ActionSlotName, sped up or slowed so it lasts TargetDuration seconds (<= 0: natural speed). */
	void PlayActionAnim(UAnimSequenceBase* Anim, float TargetDuration);
	float GetWorldTime() const;
	void DrawMovementDebug() const;
	/** Creates the BodyLook's parts, makes them follow the mannequin and hides the mannequin. */
	void ApplyBodyLook();

public:
	/**
	 * Writes what the hero is drawn from right now to the log ("LookReport:" lines), for audits: every part's
	 * mesh, skeleton, triangles per detail level and the level in use, its materials with their texture sizes,
	 * the hair's strand counts, and what he carries. Moment names the occasion in the first line.
	 * Console: vb.Debug.LookReport (also writes the picture settings and what the level is built from).
	 */
	void LogLookReport(const TCHAR* Moment) const;

protected:
	/** Puts everything the hero is made of, and his sword, in the hero light as well as the world's lights. */
	void PutInHeroLight();
	UPROPERTY(Transient)
	TArray<TObjectPtr<USceneComponent>> LookComponents;

	/** Creates the Costume's pieces and attaches them to their bones. */
	void ApplyCostume();
	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> CostumeComponents;

	/** Moves and leans the mesh inside the capsule: in toward a ledge while hanging, leaning off the wall in a wall run or a run up a wall. */
	void UpdateMeshOffset(float DeltaSeconds);

	/** World time when we last went from walking to falling without jumping (for coyote time). */
	float WalkedOffLedgeTime = -1000.f;
	float JumpPressedTime = -1000.f;
	float DodgePressedTime = -1000.f;
	bool bSprintToggled = false;
	bool bSprintHeld = false;
	/** 0 = normal camera, 1 = full sprint camera; blended with FOVInterpSpeed. */
	float SprintCameraAlpha = 0.f;
	float DefaultArmLength = 420.f;
	float DefaultCameraLagSpeed = 22.f;
	float AverageFPS = 60.f;
	float PerfLogTimer = 0.f;

	/** Mesh position and rotation inside the capsule when no offset is applied (read back from the mesh in BeginPlay). */
	FVector BaseMeshLocation = FVector(0.f, 0.f, -96.f);
	FQuat BaseMeshRotation = FRotator(0.f, -90.f, 0.f).Quaternion();
	/** Current push of the mesh toward the wall (hanging), smoothed. */
	float MeshForwardOffset = 0.f;
	/** Current wall-run lean (degrees), smoothed. Positive = wall on the right. */
	float MeshRoll = 0.f;
	/** Current lean back while running up a wall (degrees), smoothed. */
	float MeshPitch = 0.f;

	/**
	 * Where he last stood on solid ground: two samples, the newer first, one every SafeGroundInterval seconds.
	 * A fall out of the world returns him to the older one: the newer may be the very edge he fell from.
	 */
	void RememberSafeGround();
	FVector SafeGroundLocation[2];
	FRotator SafeGroundRotation[2];
	int32 SafeGroundCount = 0;
	float SafeGroundTime = 0.f;

#if !UE_BUILD_SHIPPING
	/** Developer test pilot (vb.Debug.AutoRun). */
	void TickAutoRun(float DeltaSeconds);
	void AutoRunScreenshot(const TCHAR* Name, uint32 Bit);
	/** AutoRun 5: jog, hold sprint, release, stop - along the open lane. */
	void TickAutoSprintTest();
	/** AutoRun 6: stand still while the camera looks at the hero from the front, the side and the back. */
	void TickAutoLookTest();
	/** AutoRun 7: the sword put away, drawn, changing form and on the back, one screenshot each. */
	void TickAutoWeaponTest();
	/** AutoRun 8: a close-up of the hair while lighting parts are switched off one at a time, one screenshot each. */
	void TickAutoHairProbe();
	/**
	 * AutoRun 9: pictures of the level. The game as the player gets it at the start, then through every camera
	 * actor tagged "VBView" (the next tag is the view's name), one screenshot each. A level's build script places
	 * those cameras (Tools/Unreal/build_stage01.py).
	 */
	void TickAutoLevelViews();
	TArray<TWeakObjectPtr<AActor>> AutoViewCameras;
	/**
	 * AutoRun 10: the five graphics presets one after the other at the start view; a screenshot and the measured
	 * frame time of each. The preset that was in use comes back at the end and nothing is written to the settings.
	 */
	void TickAutoPresetSweep();
	int32 AutoPresetAtStart = -1;
	int32 AutoGpuProfiledStep = -1;
	/** Frame times of the current measuring window (modes 9 and 10): real seconds and frames. */
	double AutoPerfSeconds = 0.0;
	int32 AutoPerfFrames = 0;
	/** AutoRun 11: the level's goal (an actor tagged VBGoal), when the pilot last jumped because the floor ended. */
	TWeakObjectPtr<AActor> AutoRunGoal;
	float AutoRunGapJumpTime = 0.f;
	float AutoRunSeriesTime = 0.f;
	int32 AutoRunSeriesCount = 0;
	bool bAutoRunGoalSearched = false;
	bool bAutoRunGoalReached = false;
	/**
	 * Points the camera for a test shot. ArmLength 0 = the gameplay camera; otherwise a portrait lens aimed
	 * Height above the capsule centre and Forward in front of it (for what the hero holds out).
	 */
	void AutoRunView(float Yaw, float ArmLength, float Height, float Forward = 0.f);
	int32 AutoTestStep = -1;
	/** vb.Debug.FootSlide: how fast planted feet slide over the ground and how far the legs swing, logged twice a second. */
	void MeasureFootSlide(float DeltaSeconds);
	/** Logs the body lean and how far the feet, hips and head are from the wall that lies along ToWall. */
	void LogWallPose(const TCHAR* MoveName, const FVector& ToWall) const;
	FVector FootSlidePrev[2];
	bool bFootSlideHasPrev = false;
	float FootSlidePrevDelta = 0.f;
	/** Horizontal world speed of both feet, one sample per foot per frame, for the current window. */
	TArray<float> FootSlideSamples;
	float FootSlideSpeedSum = 0.f;
	int32 FootSlideFrames = 0;
	float FootSlideTimer = 0.f;
	/** Left foot's range of travel in the window (character space, cm): tells a moving leg from a frozen one. */
	FVector FootSwingMin = FVector(BIG_NUMBER);
	FVector FootSwingMax = FVector(-BIG_NUMBER);
	int32 AutoSprintPhase = -1;
	FVector AutoRunDirection = FVector::ZeroVector;
	float AutoRunTimer = 0.f;
	float AutoRunWallRunTime = 0.f;
	float AutoRunWallClimbTime = 0.f;
	uint32 AutoRunShotsTaken = 0;
	bool bAutoRunInputOff = false;
	bool bAutoRunDidTraversal = false;
	bool bAutoRunWasHanging = false;
#endif
};
