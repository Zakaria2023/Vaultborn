// Vaultborn - the player character (Ren).

#include "Character/VBCharacter.h"

#include "Camera/CameraComponent.h"
#include "Character/VBInputConfig.h"
#include "Character/VBPlayerController.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "EnhancedInputComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "HAL/IConsoleManager.h"
#include "InputActionValue.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimSequenceBase.h"
#include "Movement/VBCharacterMovementComponent.h"
#include "UObject/ConstructorHelpers.h"
#include "UnrealClient.h"
#include "Vaultborn.h"

namespace VBCharacterCVars
{
	static int32 DebugMovement = 0;
	static FAutoConsoleVariableRef CVarDebugMovement(
		TEXT("vb.Debug.Movement"),
		DebugMovement,
		TEXT("1 = show the player's movement state on screen (speed, mode, sprint, dodge, coyote time)."),
		ECVF_Cheat);

	static int32 AutoRun = 0;
	static FAutoConsoleVariableRef CVarAutoRun(
		TEXT("vb.Debug.AutoRun"),
		AutoRun,
		TEXT("Developer test pilot. 1 = run the course (jump when blocked, climb up after hanging).\n")
		TEXT("2 = run at the left-hand wall at an angle and jump (wall run). 3 = run straight at the left-hand wall and jump (run up, grab).\n")
		TEXT("4 = run forward and dodge once (dash animation).\n")
		TEXT("Takes one screenshot the first time it hangs / wall runs / runs up a wall / dodges (Saved/Screenshots)."),
		ECVF_Cheat);

	static int32 LogPerf = 0;
	static FAutoConsoleVariableRef CVarLogPerf(
		TEXT("vb.Debug.LogPerf"),
		LogPerf,
		TEXT("1 = write the average frame rate to the log every 2 seconds."),
		ECVF_Default);
}

AVBCharacter::AVBCharacter(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer.SetDefaultSubobjectClass<UVBCharacterMovementComponent>(ACharacter::CharacterMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;

	GetCapsuleComponent()->InitCapsuleSize(42.f, 96.f);

	// The camera turns with the mouse / right stick; the body turns toward where it moves.
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	// Character-action framing: hero centred, camera a little above and behind, whole body
	// in view so attacks and traversal read clearly. Only a hint of positional lag.
	CameraBoom->TargetArmLength = 420.f;
	CameraBoom->SocketOffset = FVector(0.f, 0.f, 80.f);
	CameraBoom->bUsePawnControlRotation = true;
	CameraBoom->bEnableCameraLag = true;
	CameraBoom->CameraLagSpeed = 22.f;
	CameraBoom->bEnableCameraRotationLag = false;

	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->bUsePawnControlRotation = false;
	FollowCamera->SetFieldOfView(DefaultFOV);

	// Placeholder body: the template mannequin and its unarmed anim blueprint.
	// Ren's real mesh and animation blueprint replace these in a child Blueprint (M2).
	static ConstructorHelpers::FObjectFinder<USkeletalMesh> MannequinMesh(TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"));
	static ConstructorHelpers::FClassFinder<UAnimInstance> MannequinAnim(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed"));

	USkeletalMeshComponent* Body = GetMesh();
	Body->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -96.f), FRotator(0.f, -90.f, 0.f));
	if (MannequinMesh.Succeeded())
	{
		Body->SetSkeletalMeshAsset(MannequinMesh.Object);
	}
	if (MannequinAnim.Succeeded())
	{
		Body->SetAnimInstanceClass(MannequinAnim.Class);
	}

	// Template one-shot clips that fit our moves (placeholders until the traversal set, ANIMATION_REGISTRY AN-001/002).
	static ConstructorHelpers::FObjectFinder<UAnimSequenceBase> DashAnim(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Dash"));
	static ConstructorHelpers::FObjectFinder<UAnimSequenceBase> WallJumpClip(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_WallJump"));
	DodgeAnim = DashAnim.Object;
	WallJumpAnim = WallJumpClip.Object;
}

void AVBCharacter::BeginPlay()
{
	Super::BeginPlay();

	// Our movement component moves the capsule for every action (dodge, traversal; decision D-012).
	// Clips that carry root motion (e.g. MM_Dash) must not fight it, so root motion is extracted
	// (the mesh stays on the capsule) but not applied. Revisit when Motion Warping arrives.
	if (UAnimInstance* Anim = GetMesh()->GetAnimInstance())
	{
		Anim->SetRootMotionMode(ERootMotionMode::IgnoreRootMotion);
	}
}

void AVBCharacter::PlayActionAnim(UAnimSequenceBase* Anim, float TargetDuration)
{
	UAnimInstance* AnimInstance = GetMesh()->GetAnimInstance();
	if (!Anim || !AnimInstance)
	{
		return;
	}
	const float Length = Anim->GetPlayLength();
	const float PlayRate = (TargetDuration > 0.f && Length > 0.f) ? Length / TargetDuration : 1.f;
	if (!AnimInstance->PlaySlotAnimationAsDynamicMontage(Anim, ActionSlotName, 0.05f, 0.15f, PlayRate))
	{
		UE_LOG(LogVaultborn, Warning, TEXT("%s: could not play %s on slot %s."), *GetNameSafe(this), *GetNameSafe(Anim), *ActionSlotName.ToString());
	}
}

UVBCharacterMovementComponent* AVBCharacter::GetVBMovement() const
{
	return CastChecked<UVBCharacterMovementComponent>(GetCharacterMovement());
}

float AVBCharacter::GetWorldTime() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetTimeSeconds() : 0.f;
}

void AVBCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	AVBPlayerController* VBController = Cast<AVBPlayerController>(GetController());
	const UVBInputConfig* Config = VBController ? VBController->GetInputConfig() : nullptr;

	if (!Input || !Config)
	{
		UE_LOG(LogVaultborn, Error, TEXT("%s: needs an EnhancedInputComponent and an AVBPlayerController with an input config. Input is not bound."), *GetNameSafe(this));
		return;
	}

	Input->BindAction(Config->Move, ETriggerEvent::Triggered, this, &AVBCharacter::Input_Move);
	Input->BindAction(Config->Look, ETriggerEvent::Triggered, this, &AVBCharacter::Input_Look);
	Input->BindAction(Config->LookGamepad, ETriggerEvent::Triggered, this, &AVBCharacter::Input_Look);
	Input->BindAction(Config->Jump, ETriggerEvent::Started, this, &AVBCharacter::Input_JumpStarted);
	Input->BindAction(Config->Jump, ETriggerEvent::Completed, this, &AVBCharacter::Input_JumpCompleted);
	Input->BindAction(Config->Sprint, ETriggerEvent::Started, this, &AVBCharacter::Input_SprintToggle);
	Input->BindAction(Config->SlowWalk, ETriggerEvent::Started, this, &AVBCharacter::Input_SlowWalkStarted);
	Input->BindAction(Config->SlowWalk, ETriggerEvent::Completed, this, &AVBCharacter::Input_SlowWalkCompleted);
	Input->BindAction(Config->Dodge, ETriggerEvent::Started, this, &AVBCharacter::Input_Dodge);
}

void AVBCharacter::Input_Move(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	if (!Controller)
	{
		return;
	}

	// Move relative to where the camera looks (yaw only).
	const FRotator YawRotation(0.f, Controller->GetControlRotation().Yaw, 0.f);
	const FVector Forward = FRotationMatrix(YawRotation).GetUnitAxis(EAxis::X);
	const FVector Right = FRotationMatrix(YawRotation).GetUnitAxis(EAxis::Y);

	AddMovementInput(Forward, Axis.Y);
	AddMovementInput(Right, Axis.X);
}

void AVBCharacter::Input_Look(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	AddControllerYawInput(Axis.X);
	AddControllerPitchInput(Axis.Y);
}

void AVBCharacter::Input_JumpStarted(const FInputActionValue& Value)
{
	UVBCharacterMovementComponent* Move = GetVBMovement();

	// Parkour first: climb up from a hang, or vault / climb onto what is in front of us.
	if (Move->IsHanging())
	{
		Move->TryClimbUp();
		return;
	}
	if (Move->TryWallJump())
	{
		PlayActionAnim(WallJumpAnim, 0.f);
		return;
	}
	if (Move->IsTraversing() || Move->TryGroundTraversal())
	{
		return;
	}

	JumpPressedTime = GetWorldTime();
	Jump();
}

void AVBCharacter::Input_JumpCompleted(const FInputActionValue& Value)
{
	StopJumping();
}

void AVBCharacter::Input_SprintToggle(const FInputActionValue& Value)
{
	bSprintToggled = !bSprintToggled;
	GetVBMovement()->SetWantsToSprint(bSprintToggled);
}

void AVBCharacter::Input_SlowWalkStarted(const FInputActionValue& Value)
{
	GetVBMovement()->SetWantsToSlowWalk(true);
}

void AVBCharacter::Input_SlowWalkCompleted(const FInputActionValue& Value)
{
	GetVBMovement()->SetWantsToSlowWalk(false);
}

void AVBCharacter::Input_Dodge(const FInputActionValue& Value)
{
	// While hanging, the dodge button lets go of the ledge.
	if (GetVBMovement()->IsHanging())
	{
		GetVBMovement()->DropFromLedge();
		return;
	}
	DodgePressedTime = GetWorldTime();
	TryDodge();
}

bool AVBCharacter::TryDodge()
{
	UVBCharacterMovementComponent* Move = GetVBMovement();
	if (!Move->CanDodge())
	{
		return false;
	}

	// Dodge toward the stick / WASD direction; with no input, hop backwards (keeps facing forward).
	FVector Direction = GetLastMovementInputVector();
	const bool bHasInput = !Direction.IsNearlyZero();
	if (!bHasInput)
	{
		Direction = -GetActorForwardVector();
	}

	if (Move->StartDodge(Direction))
	{
		DodgePressedTime = -1000.f;   // consumed
		if (bHasInput)
		{
			// The forward dash clip; the backward hop has no clip yet.
			PlayActionAnim(DodgeAnim, Move->DodgeDuration + 0.2f);
		}
		return true;
	}
	return false;
}

bool AVBCharacter::CanJumpWhileFalling() const
{
	// Coyote time: the first jump is still allowed shortly after running off a ledge.
	return JumpCurrentCount == 0 && (GetWorldTime() - WalkedOffLedgeTime) <= CoyoteTime;
}

void AVBCharacter::OnMovementModeChanged(EMovementMode PrevMovementMode, uint8 PreviousCustomMode)
{
	Super::OnMovementModeChanged(PrevMovementMode, PreviousCustomMode);

	const UCharacterMovementComponent* Move = GetCharacterMovement();
	const bool bWasOnGround = PrevMovementMode == MOVE_Walking || PrevMovementMode == MOVE_NavWalking;
	if (bWasOnGround && Move->IsFalling() && !bPressedJump)
	{
		WalkedOffLedgeTime = GetWorldTime();
	}
}

void AVBCharacter::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);

	WalkedOffLedgeTime = -1000.f;
	const float Now = GetWorldTime();

	// Jump buffer: a jump pressed just before touching down jumps again right away.
	// (A buffered dodge is retried in Tick.)
	if (Now - JumpPressedTime <= JumpBufferTime)
	{
		JumpPressedTime = -1000.f;
		// The engine resets the jump state after Landed(), so press jump on the next tick.
		TWeakObjectPtr<AVBCharacter> WeakThis(this);
		GetWorldTimerManager().SetTimerForNextTick([WeakThis]()
		{
			if (AVBCharacter* Self = WeakThis.Get())
			{
				Self->Jump();
			}
		});
	}
}

void AVBCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	UVBCharacterMovementComponent* Move = GetVBMovement();

	// Sprint is a toggle that turns itself off when you stop moving.
	if (bSprintToggled && Move->IsMovingOnGround() && Move->GetCurrentAcceleration().IsNearlyZero())
	{
		bSprintToggled = false;
		Move->SetWantsToSprint(false);
	}

	// A dodge pressed during the cooldown still fires once allowed.
	if (DodgePressedTime > 0.f && GetWorldTime() - DodgePressedTime <= DodgeBufferTime && !Move->IsDodging())
	{
		TryDodge();
	}

	const float TargetFOV = Move->IsSprinting() ? SprintFOV : DefaultFOV;
	FollowCamera->SetFieldOfView(FMath::FInterpTo(FollowCamera->FieldOfView, TargetFOV, DeltaSeconds, FOVInterpSpeed));

#if !UE_BUILD_SHIPPING
	if (VBCharacterCVars::AutoRun != 0)
	{
		TickAutoRun(DeltaSeconds);
	}
#endif

	// Smoothed frame rate for the debug overlay and the perf log.
	if (DeltaSeconds > 0.f)
	{
		AverageFPS = FMath::Lerp(AverageFPS, 1.f / DeltaSeconds, 0.05f);
	}
	if (VBCharacterCVars::DebugMovement != 0)
	{
		DrawMovementDebug();
	}
	if (VBCharacterCVars::LogPerf != 0)
	{
		PerfLogTimer += DeltaSeconds;
		if (PerfLogTimer >= 2.f)
		{
			PerfLogTimer = 0.f;
			UE_LOG(LogVaultborn, Display, TEXT("Perf: %.1f FPS (%.1f ms)"), AverageFPS, 1000.f / FMath::Max(AverageFPS, 1.f));
		}
	}
}

void AVBCharacter::DrawMovementDebug() const
{
	if (!GEngine)
	{
		return;
	}

	const UVBCharacterMovementComponent* Move = GetVBMovement();
	const bool bCoyote = Move->IsFalling() && CanJumpWhileFalling();
	const FString Text = FString::Printf(
		TEXT("Speed %.0f cm/s | Mode %s | Sprint %s | Dodge %s | Coyote %s | Jumps %d | FPS %.0f"),
		Move->Velocity.Size2D(),
		Move->IsHanging() ? TEXT("Hang") : Move->IsTraversing() ? TEXT("Traversal") : Move->IsWallRunning() ? TEXT("WallRun")
			: Move->IsWallClimbing() ? TEXT("WallClimb") : *Move->GetMovementName(),
		Move->IsSprinting() ? TEXT("on") : TEXT("off"),
		Move->IsDodging() ? TEXT("ACTIVE") : (Move->CanDodge() ? TEXT("ready") : TEXT("cooldown")),
		bCoyote ? TEXT("open") : TEXT("-"),
		JumpCurrentCount,
		AverageFPS);

	GEngine->AddOnScreenDebugMessage(static_cast<uint64>(GetUniqueID()), 0.f, FColor::Orange, Text);
}

#if !UE_BUILD_SHIPPING
void AVBCharacter::AutoRunScreenshot(const TCHAR* Name, uint8 Bit)
{
	if ((AutoRunShotsTaken & Bit) == 0)
	{
		AutoRunShotsTaken |= Bit;
		FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("VBAuto_%s"), Name), false, false);
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: screenshot VBAuto_%s"), Name);
	}
}

void AVBCharacter::TickAutoRun(float DeltaSeconds)
{
	UVBCharacterMovementComponent* Move = GetVBMovement();
	if (!Controller)
	{
		return;
	}
	const int32 Mode = VBCharacterCVars::AutoRun;
	if (AutoRunDirection.IsNearlyZero())
	{
		const FVector Fwd = GetActorForwardVector().GetSafeNormal2D();
		const FVector Right = FVector::CrossProduct(FVector::UpVector, Fwd);
		// Modes 2/3 use the left-hand facade: the right side has practice blocks in the way.
		AutoRunDirection = Mode == 2 ? (Fwd * 0.9f - Right * 0.42f).GetSafeNormal()   // ~25 degrees toward the left wall
			: Mode == 3 ? -Right
			: Fwd;
	}

	AutoRunTimer += DeltaSeconds;
	if (Move->IsHanging())
	{
		AutoRunScreenshot(TEXT("Hang"), 1);
		if (AutoRunTimer > 0.8f)
		{
			AutoRunTimer = 0.f;
			if (!Move->TryClimbUp() && Mode == 3)
			{
				Move->DropFromLedge();   // no room on top of a cornice: let go
			}
		}
		return;
	}
	if (Move->IsWallRunning() && AutoRunTimer > 0.15f)
	{
		AutoRunScreenshot(TEXT("WallRun"), 2);
	}
	if (Move->IsWallClimbing() && AutoRunTimer > 0.25f)
	{
		AutoRunScreenshot(TEXT("WallClimb"), 4);
	}
	if (Mode == 4 && Move->IsDodging() && AutoRunTimer > 0.12f)
	{
		AutoRunScreenshot(TEXT("Dodge"), 8);
	}
	if (Move->MovementMode == MOVE_Custom)
	{
		bAutoRunDidTraversal = true;
		return;   // let traversal finish
	}
	// Wall tests (2/3) are one-shot: once the move is done and we are back on the ground, stand still.
	if (Mode >= 2 && bAutoRunDidTraversal && Move->IsMovingOnGround())
	{
		return;
	}
	// Mode 4 is one-shot too: stop once the dodge is over.
	if (Mode == 4 && (AutoRunShotsTaken & 8) != 0 && !Move->IsDodging())
	{
		return;
	}
	// Mode 4: stand still while the first (long, loading) frames pass, so the screenshot is clean.
	if (Mode == 4 && GetWorldTime() < 2.5f)
	{
		AutoRunTimer = 0.f;
		return;
	}

	AddMovementInput(AutoRunDirection, 1.f);

	if (!Move->IsMovingOnGround())
	{
		if (Mode == 1)
		{
			AutoRunTimer = 0.f;
		}
		return;
	}

	// Modes 2/3: jump once a wall is close ahead. Mode 1: jump when blocked for a moment.
	bool bJump = false;
	if (Mode == 4)
	{
		if (!Move->IsDodging() && (AutoRunShotsTaken & 8) == 0 && AutoRunTimer > 0.6f && TryDodge())
		{
			AutoRunTimer = 0.f;
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: dodge"));
		}
	}
	else if (Mode >= 2)
	{
		FHitResult Hit;
		const FVector Start = GetActorLocation();
		const FCollisionQueryParams Params(SCENE_QUERY_STAT(VBAutoRun), false, this);
		bJump = GetWorld()->LineTraceSingleByChannel(Hit, Start, Start + AutoRunDirection * (Mode == 2 ? 260.f : 110.f), ECC_Visibility, Params);
	}
	else
	{
		bJump = Move->Velocity.Size2D() < 100.f && AutoRunTimer > 0.25f;
		if (Move->Velocity.Size2D() >= 100.f)
		{
			AutoRunTimer = 0.f;
		}
	}
	if (bJump)
	{
		AutoRunTimer = 0.f;
		Input_JumpStarted(FInputActionValue());
	}
}
#endif
