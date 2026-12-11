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
#include "Movement/VBCharacterMovementComponent.h"
#include "UObject/ConstructorHelpers.h"
#include "Vaultborn.h"

namespace VBCharacterCVars
{
	static int32 DebugMovement = 0;
	static FAutoConsoleVariableRef CVarDebugMovement(
		TEXT("vb.Debug.Movement"),
		DebugMovement,
		TEXT("1 = show the player's movement state on screen (speed, mode, sprint, dodge, coyote time)."),
		ECVF_Cheat);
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
	CameraBoom->TargetArmLength = 380.f;
	CameraBoom->SocketOffset = FVector(0.f, 40.f, 60.f);   // slightly over the right shoulder
	CameraBoom->bUsePawnControlRotation = true;
	CameraBoom->bEnableCameraLag = true;
	CameraBoom->CameraLagSpeed = 12.f;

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
	if (Direction.IsNearlyZero())
	{
		Direction = -GetActorForwardVector();
	}

	if (Move->StartDodge(Direction))
	{
		DodgePressedTime = -1000.f;   // consumed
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

	if (VBCharacterCVars::DebugMovement != 0)
	{
		DrawMovementDebug();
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
		TEXT("Speed %.0f cm/s | Mode %s | Sprint %s | Dodge %s | Coyote %s | Jumps %d"),
		Move->Velocity.Size2D(),
		*Move->GetMovementName(),
		Move->IsSprinting() ? TEXT("on") : TEXT("off"),
		Move->IsDodging() ? TEXT("ACTIVE") : (Move->CanDodge() ? TEXT("ready") : TEXT("cooldown")),
		bCoyote ? TEXT("open") : TEXT("-"),
		JumpCurrentCount);

	GEngine->AddOnScreenDebugMessage(static_cast<uint64>(GetUniqueID()), 0.f, FColor::Orange, Text);
}
