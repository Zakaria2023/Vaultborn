// Vaultborn - the player character (Ren).

#include "Character/VBCharacter.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Character/VBInputConfig.h"
#include "Character/VBPlayerController.h"
#include "Character/VBSwingingMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/SkeletalMesh.h"
#include "EnhancedInputComponent.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/SpringArmComponent.h"
#include "HAL/IConsoleManager.h"
#include "InputActionValue.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimSequenceBase.h"
#include "Animation/Skeleton.h"
#include "Animation/VBAnimInstance.h"
#include "Animation/VBLocomotionClipsComponent.h"
#include "Animation/VBFaceAnimInstance.h"
#include "AnimationRuntime.h"
#include "Character/VBAttachmentSet.h"
#include "Character/VBBodyLook.h"
#include "Core/VBGraphics.h"
#include "GroomComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/AssetUserData.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "EngineUtils.h"
#include "GroomAsset.h"
#include "Materials/MaterialInterface.h"
#include "Misc/App.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "ProfilingDebugging/CsvProfiler.h"
#include "ReferenceSkeleton.h"
#include "ShaderCompiler.h"
#include "Rendering/SkeletalMeshLODRenderData.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Movement/VBCharacterMovementComponent.h"
#include "UObject/ConstructorHelpers.h"
#include "UObject/UObjectIterator.h"
#include "UnrealClient.h"
#include "Vaultborn.h"
#include "Weapons/VBWeapon.h"
#include "Weapons/VBWeaponComponent.h"
#include "Widgets/SWindow.h"
#include "World/VBChapter.h"

/** cm/s: a foot that the recording itself moves this fast over its own ground is stepping, not planted (a recorded planted foot does under 30). */
static constexpr float FootOwnSpeedLimit = 150.f;

namespace VBCharacterCVars
{
	static int32 DebugMovement = 0;
	static FAutoConsoleVariableRef CVarDebugMovement(
		TEXT("vb.Debug.Movement"),
		DebugMovement,
		TEXT("1 = show the player's movement state on screen (speed, mode, sprint, dodge, coyote time)."),
		ECVF_Cheat);

	static int32 CaseFirst = 1;
	static FAutoConsoleVariableRef CVarCaseFirst(
		TEXT("vb.Debug.CaseFirst"),
		CaseFirst,
		TEXT("The locomotion cases (vb.Debug.AutoRun 16) begin with this case (1 = all of them). For taking the pictures in several short runs when memory is short."),
		ECVF_Default);

	static int32 CaseTrace = 0;
	static FAutoConsoleVariableRef CVarCaseTrace(
		TEXT("vb.Debug.CaseTrace"),
		CaseTrace,
		TEXT("1 = the locomotion cases (vb.Debug.AutoRun 16) write every frame of both feet to the log: where the clip has them, where they are shown, held or free."),
		ECVF_Cheat);

	static int32 AutoRun = 0;
	static FAutoConsoleVariableRef CVarAutoRun(
		TEXT("vb.Debug.AutoRun"),
		AutoRun,
		TEXT("Developer test pilot. 1 = run the course (jump when blocked, climb up after hanging).\n")
		TEXT("2 = run at the left-hand wall at an angle and jump (wall run). 3 = run straight at the left-hand wall and jump (run up, grab).\n")
		TEXT("4 = run forward and dodge once (dash animation).\n")
		TEXT("5 = sprint test on the open lane: jog, hold sprint, release, stop (also measures foot sliding).\n")
		TEXT("6 = look test: stand still, screenshots of the hero from the front, the side and the back.\n")
		TEXT("7 = weapon test: the sword put away, drawn, changing form and on the back, one screenshot each.\n")
		TEXT("8 = hair probe: a close-up of the hair while lighting parts are switched off one at a time.\n")
		TEXT("9 = level views: a screenshot of the game as it starts, then one through every camera actor tagged VBView.\n")
		TEXT("10 = preset sweep: Low to Cinematic at the start view, a screenshot and the measured frame time of each.\n")
		TEXT("11 = run to the level's goal (an actor tagged VBGoal): jump where the floor ends and when blocked.\n")
		TEXT("12 = the wall run of 2, from the level's test spot (an actor tagged VBTestWallRun, the wall on its left).\n")
		TEXT("13 = life test: he stands; his blinking, his eye movement and his breathing are measured and photographed.\n")
		TEXT("14 = gait test on the open lane: walk, jog, turn round, sprint, stop; each foot's planted phases are measured.\n")
		TEXT("15 = transition test on the open floor: sprint start, stops, jumps, landings and the landing roll, each measured.\n")
		TEXT("16 = locomotion cases: straight and turning starts, turns on the run, braking, Shift pressed and let go, steady gaits; each from the same stand, each judged against its limits.\n")
		TEXT("Every mode stands still for the first 2.5 seconds (loading hitches), then starts.\n")
		TEXT("Takes one screenshot the first time it hangs / wall runs / runs up a wall / dodges (Saved/Screenshots)."),
		ECVF_Cheat);

	static int32 AutoRunGpuProfile = 0;
	static FAutoConsoleVariableRef CVarAutoRunGpuProfile(
		TEXT("vb.Debug.AutoRunGpuProfile"),
		AutoRunGpuProfile,
		TEXT("1 = the level views test (AutoRun 9) also writes the graphics card's time per render pass to the log,\n")
		TEXT("once per view, right after the view's screenshot (the engine's ProfileGPU)."),
		ECVF_Cheat);

	static int32 FaceAlive = 1;
	static FAutoConsoleVariableRef CVarFaceAlive(
		TEXT("vb.Face.Alive"),
		FaceAlive,
		TEXT("1 = the hero's face runs its own animation: it follows the body, blinks and moves its eyes (the default).\n")
		TEXT("0 = the face only copies the body's pose, as before: its lids and eyes never move."),
		ECVF_Cheat);

	static int32 RouteVariant = 0;
	static FAutoConsoleVariableRef CVarRouteVariant(
		TEXT("vb.Debug.RouteVariant"),
		RouteVariant,
		TEXT("Which way the route pilot (vb.Debug.AutoRun 17) takes through the chapter: 0 = A, the main way; 1 = B, the advanced way; 2 = C, recovery (a fall, a jump that falls short)."),
		ECVF_Cheat);

	static int32 RouteSeries = 0;
	static FAutoConsoleVariableRef CVarRouteSeries(
		TEXT("vb.Debug.RouteSeries"),
		RouteSeries,
		TEXT("N > 0: the route pilot (vb.Debug.AutoRun 17) takes a picture of every N-th frame of the whole run (VBAuto_Route<variant>_<number>)."),
		ECVF_Cheat);

	static int32 FootSlide = 0;
	static FAutoConsoleVariableRef CVarFootSlide(
		TEXT("vb.Debug.FootSlide"),
		FootSlide,
		TEXT("1 = log twice a second how fast the planted feet slide over the ground (cm/s; near 0 = no foot sliding)\n")
		TEXT("and how far the left foot swings and lifts (a few cm while running = the legs are not animating)."),
		ECVF_Cheat);

	static int32 LogPerf = 0;
	static FAutoConsoleVariableRef CVarLogPerf(
		TEXT("vb.Debug.LogPerf"),
		LogPerf,
		TEXT("1 = write the average frame rate to the log every 2 seconds."),
		ECVF_Default);

	static void HandleLookReport(UWorld* World)
	{
		for (TActorIterator<AVBCharacter> It(World); It; ++It)
		{
			It->LogLookReport(TEXT("console"));
			break;
		}
		VBGraphics::LogRenderSettings();
		VBGraphics::LogLevelReport(World);
	}

	static FAutoConsoleCommandWithWorld CmdLookReport(
		TEXT("vb.Debug.LookReport"),
		TEXT("Audit read-out, written to the log: what the hero is drawn from (meshes, triangles, detail level in use,\n")
		TEXT("texture sizes, hair), the picture settings in force, and what the level is built from."),
		FConsoleCommandWithWorldDelegate::CreateStatic(&HandleLookReport));

	/** One log line per material of a part: its textures with the size they were imported at and the size held in memory now. */
	static void LogPartMaterials(const UMeshComponent* Part)
	{
		for (int32 Slot = 0; Slot < Part->GetNumMaterials(); ++Slot)
		{
			const UMaterialInterface* Material = Part->GetMaterial(Slot);
			if (!Material)
			{
				continue;
			}
			TArray<UTexture*> Used;
			Material->GetUsedTextures(Used);
			FString Line;
			int32 Flats = 0;
			for (const UTexture* Texture : Used)
			{
				const UTexture2D* Flat = Cast<UTexture2D>(Texture);
				if (!Flat || ++Flats > 12)
				{
					continue;
				}
				const FIntPoint Size = Flat->GetImportedSize();
				FString Held = TEXT("virtual texture");
				if (!Flat->VirtualTextureStreaming)
				{
					const int32 Missing = FMath::Max(0, Flat->GetNumMips() - Flat->GetNumResidentMips());
					Held = FString::Printf(TEXT("in memory %d"), FMath::Max(Flat->GetSizeX(), Flat->GetSizeY()) >> Missing);
				}
				Line += FString::Printf(TEXT("%s%s %dx%d (%s)"), Line.IsEmpty() ? TEXT("") : TEXT(", "), *Flat->GetName(), Size.X, Size.Y, *Held);
			}
			UE_LOG(LogVaultborn, Display, TEXT("LookReport:    material %d %s: %d texture(s)%s%s"), Slot, *Material->GetName(), Flats,
				Line.IsEmpty() ? TEXT("") : TEXT(": "), *Line);
		}
	}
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

	// The hero light: beside and above the camera, so it lights him from a direction and not like a headlamp.
	// Lighting channel 1 only: the hero's parts are put on that channel in BeginPlay, the world is not on it.
	HeroLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("HeroLight"));
	HeroLight->SetupAttachment(FollowCamera);
	HeroLight->SetRelativeLocation(FVector(0.f, -160.f, 130.f));
	HeroLight->LightingChannels.bChannel0 = false;
	HeroLight->LightingChannels.bChannel1 = true;
	HeroLight->CastShadows = false;
	// Not the real falloff by the square of the distance: the camera moves nearer and further (sprint, walls
	// behind it), and his brightness must not pump with it.
	HeroLight->bUseInverseSquaredFalloff = false;
	HeroLight->LightFalloffExponent = 1.f;
	HeroLight->AttenuationRadius = 1500.f;
	HeroLight->Intensity = 1.2f;
	HeroLight->LightColor = FColor(190, 218, 255);     // the cold light of the eclipse
	HeroLight->IndirectLightingIntensity = 0.f;        // it must not bounce into the world
	HeroLight->VolumetricScatteringIntensity = 0.f;

	// Placeholder body: the template mannequin. ABP_VB_Hero is a copy of the template unarmed anim blueprint
	// whose locomotion uses BS_VB_Locomotion (GASP loops, speed-matched; Tools/Unreal/setup_locomotion.py).
	// Ren's real mesh and animation blueprint replace these in a child Blueprint (M2).
	static ConstructorHelpers::FObjectFinder<USkeletalMesh> MannequinMesh(TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"));
	static ConstructorHelpers::FClassFinder<UAnimInstance> MannequinAnim(TEXT("/Game/Vaultborn/Animations/ABP_VB_Hero"));

	USkeletalMeshComponent* Body = GetMesh();
	Body->SetRelativeLocationAndRotation(BaseMeshLocation, FRotator(0.f, -90.f, 0.f));
	if (MannequinMesh.Succeeded())
	{
		Body->SetSkeletalMeshAsset(MannequinMesh.Object);
	}
	if (MannequinAnim.Succeeded())
	{
		Body->SetAnimInstanceClass(MannequinAnim.Class);
	}

	// The hero's look: his own MetaHuman (white hair, light skin), built by Tools/Unreal/build_ren_metahuman.py
	// and listed by Tools/Unreal/setup_ren_look.py. His clothes are MetaHuman Creator's default outfit until a
	// real costume exists. Without the asset the mannequin itself is shown. The earlier stand-in (DA_Kellan_Look),
	// the costume blockout (DA_Ren_Blockout) and the placeholder sword (DA_Hero_Carried) stay available as assets.
	// ("Ren" in asset names is the hero's earlier working name; he is Kael now. Docs/CHARACTER_DESIGN.md.)
	static ConstructorHelpers::FObjectFinder<UVBBodyLook> RenLook(TEXT("/Game/Vaultborn/Characters/Ren/DA_Ren_Look"));
	BodyLook = RenLook.Object;

	// The sword, Eclipse Fang: models from Tools/Blender/build_eclipse_fang.py, assets and this definition from
	// Tools/Unreal/setup_eclipse_fang.py. Without the asset he carries nothing. Named by path only: the
	// component loads it when play begins (see UVBWeaponComponent::Definition for why).
	WeaponComponent = CreateDefaultSubobject<UVBWeaponComponent>(TEXT("Weapon"));
	WeaponComponent->Definition = FSoftObjectPath(TEXT("/Game/Vaultborn/Weapons/EclipseFang/DA_EclipseFang.DA_EclipseFang"));

	// Stops, the sprint start, jumps, falls and landings (the clips are named in the component's own constructor).
	LocomotionClips = CreateDefaultSubobject<UVBLocomotionClipsComponent>(TEXT("LocomotionClips"));

	// Template one-shot clips that fit our moves (placeholders until the traversal set, ANIMATION_REGISTRY AN-001/002).
	static ConstructorHelpers::FObjectFinder<UAnimSequenceBase> DashAnim(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Dash"));
	static ConstructorHelpers::FObjectFinder<UAnimSequenceBase> WallJumpClip(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_WallJump"));
	DodgeAnim = DashAnim.Object;
	WallJumpAnim = WallJumpClip.Object;

	// Traversal clips from Epic's Game Animation Sample (asset A-005), retargeted to this mannequin.
	// Windows (earliest start, latest start, end) were measured from the sample's own montages
	// and root curves (DEVELOPMENT_LOG 2026-12-12). A child Blueprint can override all of this.
	static ConstructorHelpers::FObjectFinder<UAnimSequenceBase> VaultRun(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Traversal_Vault_1_0_run_F_Lfoot"));
	static ConstructorHelpers::FObjectFinder<UAnimSequenceBase> VaultStand(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Traversal_Vault_1_0_stand_F_Lfoot"));
	static ConstructorHelpers::FObjectFinder<UAnimSequenceBase> MantleRun(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Traversal_Mantle_1_0_run_F_Lfoot"));
	static ConstructorHelpers::FObjectFinder<UAnimSequenceBase> MantleStand(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Traversal_Mantle_1_0_stand_F_Lfoot"));
	static ConstructorHelpers::FObjectFinder<UAnimSequenceBase> ClimbRun(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Traversal_Climb_Start_2_5_run_F_Lfoot"));
	static ConstructorHelpers::FObjectFinder<UAnimSequenceBase> ClimbStand(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Traversal_Climb_Start_2_5_stand_F_Lfoot"));
	static ConstructorHelpers::FObjectFinder<UAnimSequenceBase> CatchCliff(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Traversal_Catch_Cliff_high_stand"));
	static ConstructorHelpers::FObjectFinder<UAnimSequenceBase> SprintLoop(TEXT("/Game/Vaultborn/Animations/GASP/AS_Neutral_Sprint_Loop_F"));

	auto SetClip = [](FVBTraversalAnim& Clip, UAnimSequenceBase* Anim, float EarliestStart, float LatestStart, float EndTime, float PlayRate)
	{
		Clip.Anim = Anim;
		Clip.EarliestStart = EarliestStart;
		Clip.LatestStart = LatestStart;
		Clip.EndTime = EndTime;
		Clip.PlayRate = PlayRate;
	};
	UVBCharacterMovementComponent* Move = CastChecked<UVBCharacterMovementComponent>(GetCharacterMovement());
	SetClip(Move->VaultRunAnim, VaultRun.Object, 0.30f, 0.75f, 1.45f, 1.15f);
	SetClip(Move->VaultStandAnim, VaultStand.Object, 0.00f, 0.25f, 0.95f, 1.20f);
	SetClip(Move->MantleRunAnim, MantleRun.Object, 0.20f, 0.55f, 0.95f, 1.15f);
	SetClip(Move->MantleStandAnim, MantleStand.Object, 0.00f, 0.45f, 1.42f, 1.25f);
	SetClip(Move->HighMantleRunAnim, ClimbRun.Object, 0.30f, 0.65f, 2.10f, 1.30f);
	SetClip(Move->HighMantleStandAnim, ClimbStand.Object, 0.00f, 0.50f, 1.90f, 1.35f);
	SetClip(Move->LedgeGrabAnim, CatchCliff.Object, 0.98f, 0.98f, 1.10f, 1.00f);   // ends on the hang pose
	SetClip(Move->ClimbUpAnim, CatchCliff.Object, 1.10f, 1.10f, 2.50f, 1.30f);
	// Wall run and run up a wall: the sprint loop, with the body leaned off the wall (UpdateMeshOffset) so the
	// feet run on it. The loop covers 711 cm/s at rate 1 (measured by setup_locomotion.py); the wall run is 700 cm/s.
	// (EndTime only has to be past the start: these loops are stopped when the move ends.)
	SetClip(Move->WallRunAnim, SprintLoop.Object, 0.00f, 0.00f, 1.00f, 700.f / 711.f);
	SetClip(Move->WallClimbAnim, SprintLoop.Object, 0.00f, 0.00f, 1.00f, 1.00f);
}

void AVBCharacter::BeginPlay()
{
	Super::BeginPlay();

	// Mesh offsets (hang, wall run) are applied on top of wherever the mesh sits (constructor or a child Blueprint).
	BaseMeshLocation = GetMesh()->GetRelativeLocation();
	BaseMeshRotation = GetMesh()->GetRelativeRotation().Quaternion();

	ApplyBodyLook();
	ApplyCostume();
	PutInHeroLight();
	KeepCoatOffScabbard();

	// The sprint camera blends from whatever the boom is set to (constructor or a child Blueprint).
	DefaultArmLength = CameraBoom->TargetArmLength;
	DefaultCameraLagSpeed = CameraBoom->CameraLagSpeed;

	// Our movement component moves the capsule for every action (dodge, traversal; decision D-012).
	// Clips that carry root motion (e.g. MM_Dash) must not fight it, so root motion is extracted
	// (the mesh stays on the capsule) but not applied. Revisit when Motion Warping arrives.
	if (UAnimInstance* Anim = GetMesh()->GetAnimInstance())
	{
		Anim->SetRootMotionMode(ERootMotionMode::IgnoreRootMotion);
	}
}

void AVBCharacter::KeepCoatOffScabbard()
{
	// The sword exists by now (its component made it when play began), and its scabbard hangs at his hip, over the
	// coat. The coat's tails are loose; without this they swing through it.
	const AVBWeapon* Sword = WeaponComponent ? WeaponComponent->GetWeapon() : nullptr;
	const USceneComponent* Scabbard = nullptr;
	TArray<FVBScabbardRod> Rods;
	if (!Sword || !Sword->GetScabbardRods(Scabbard, Rods) || Rods.Num() == 0)
	{
		return;
	}
	constexpr float Room = 0.6f;    // cm between the scabbard and the leather
	for (USceneComponent* Component : LookComponents)
	{
		if (UVBSwingingMeshComponent* Coat = Cast<UVBSwingingMeshComponent>(Component))
		{
			double Length = 0.0;
			for (const FVBScabbardRod& Rod : Rods)
			{
				Coat->AddCarriedBlocker(Scabbard, Rod.From, Rod.To, Rod.Wide, Rod.HalfWide + Room, Rod.HalfThin + Room, true);
				Length += FVector::Dist(Rod.From, Rod.To);
			}
			UE_LOG(LogVaultborn, Log, TEXT("%s: its tails are kept off the scabbard (%d flat rod(s), %.0f cm in all; at the mouth %.1f cm wide and %.1f cm thick, at the tip %.1f and %.1f; %.1f cm of room)."),
				*GetNameSafe(Coat->GetSkinnedAsset()), Rods.Num(), Length, 2.f * Rods[0].HalfWide, 2.f * Rods[0].HalfThin,
				2.f * Rods.Last().HalfWide, 2.f * Rods.Last().HalfThin, Room);
		}
	}
}

void AVBCharacter::PutInHeroLight()
{
	// Channel 0 is the world's lights, channel 1 the hero light. The sword exists by now: its component made it
	// when play began.
	TArray<AActor*, TInlineAllocator<2>> Lit;
	Lit.Add(this);
	if (AVBWeapon* Sword = WeaponComponent ? WeaponComponent->GetWeapon() : nullptr)
	{
		Lit.Add(Sword);
	}
	for (const AActor* Actor : Lit)
	{
		TInlineComponentArray<UPrimitiveComponent*> Parts(Actor);
		for (UPrimitiveComponent* Part : Parts)
		{
			Part->SetLightingChannels(true, true, false);
		}
	}
}

void AVBCharacter::ApplyBodyLook()
{
	if (!BodyLook || !BodyLook->Body.Mesh)
	{
		return;
	}
	USkeletalMeshComponent* Driver = GetMesh();
	auto SetMaterials = [](UMeshComponent* Part, const TArray<TObjectPtr<UMaterialInterface>>& Materials)
	{
		for (int32 Slot = 0; Slot < Materials.Num(); ++Slot)
		{
			if (Materials[Slot])
			{
				Part->SetMaterial(Slot, Materials[Slot]);
			}
		}
	};
	auto AddSkinned = [this, Driver, &SetMaterials](const FVBSkinnedPart& Entry) -> USkeletalMeshComponent*
	{
		if (!Entry.Mesh)
		{
			return nullptr;
		}
		USkeletalMeshComponent* Part = NewObject<USkeletalMeshComponent>(this);
		Part->SetSkeletalMeshAsset(Entry.Mesh);
		SetMaterials(Part, Entry.Materials);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		Part->SetupAttachment(Driver);
		Part->RegisterComponent();
		// Same bone names as the mannequin: the part takes its pose bone by bone.
		Part->SetLeaderPoseComponent(Driver);
		LookComponents.Add(Part);
		return Part;
	};

	// A part with chains of loose bones (a coat with tails): it takes the mannequin's pose itself and swings its
	// chains on top (UVBSwingingMeshComponent); a leader pose would leave those bones where they were built.
	auto AddSwinging = [this, Driver, &SetMaterials](const FVBSkinnedPart& Entry)
	{
		UVBSwingingMeshComponent* Part = NewObject<UVBSwingingMeshComponent>(this);
		Part->SetSkinnedAsset(Entry.Mesh);
		SetMaterials(Part, Entry.Materials);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		Part->SetupAttachment(Driver);
		Part->RegisterComponent();
		Part->Follow(Driver, Entry.Swing);
		LookComponents.Add(Part);
	};

	if (!BodyLook->bBodyCovered)
	{
		AddSkinned(BodyLook->Body);
	}
	// The face: with a life of its own (it takes the body's pose itself, blinks and moves its eyes; its rig runs),
	// or, switched off, a plain copy of the body's pose like the other parts.
	USkeletalMeshComponent* Face = nullptr;
	if (BodyLook->Face.Mesh)
	{
		Face = NewObject<USkeletalMeshComponent>(this);
		Face->SetSkeletalMeshAsset(BodyLook->Face.Mesh);
		SetMaterials(Face, BodyLook->Face.Materials);
		Face->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Face->SetGenerateOverlapEvents(false);
		Face->SetCanEverAffectNavigation(false);
		Face->SetupAttachment(Driver);
		Face->SetAnimInstanceClass(UVBFaceAnimInstance::StaticClass());
		// Its hair hangs on it and the camera comes close: its bones are kept up to date whether drawn or not.
		Face->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		Face->RegisterComponent();
		// After the driver each frame: the face takes the pose the driver has just finished, not last frame's.
		Face->AddTickPrerequisiteComponent(Driver);
		if (UVBFaceAnimInstance* Life = Cast<UVBFaceAnimInstance>(Face->GetAnimInstance()))
		{
			Life->Follow(Driver);
			int32 Asked = 0;
			const int32 Known = Life->CountKnownControls(Asked);
			UE_LOG(LogVaultborn, Log, TEXT("%s: the face animates itself (%s); its skeleton knows %d of the %d rig controls for lids and eyes; rig blueprint on the mesh: %s."),
				*GetNameSafe(BodyLook->Face.Mesh), *GetNameSafe(Face->GetAnimClass()), Known, Asked,
				*GetNameSafe(BodyLook->Face.Mesh->GetPostProcessAnimBlueprint().Get()));
		}
		else
		{
			UE_LOG(LogVaultborn, Warning, TEXT("%s: the face got no animation of its own; it copies the body's pose instead."), *GetNameSafe(BodyLook->Face.Mesh));
			Face->SetLeaderPoseComponent(Driver);
		}
		LookComponents.Add(Face);
		LivingFace = Face->LeaderPoseComponent.IsValid() ? nullptr : Face;
		UpdateFaceLife();
	}
	for (const FVBSkinnedPart& Cloth : BodyLook->Clothes)
	{
		if (Cloth.Mesh && !Cloth.Swing.BonePrefix.IsNone())
		{
			AddSwinging(Cloth);
		}
		else
		{
			AddSkinned(Cloth);
		}
	}
	if (Face)
	{
		for (const FVBGroom& Entry : BodyLook->Grooms)
		{
			if (!Entry.Groom)
			{
				continue;
			}
			UGroomComponent* Hair = NewObject<UGroomComponent>(this);
			Hair->SetGroomAsset(Entry.Groom, Entry.Binding);
			SetMaterials(Hair, Entry.Materials);
			Hair->SetupAttachment(Face);
			Hair->RegisterComponent();
			if (BodyLook->HairDetailLevel >= 0)
			{
				Hair->SetForcedLOD(BodyLook->HairDetailLevel);
			}
			LookComponents.Add(Hair);
		}
	}

	// The mannequin keeps animating as the invisible driver: its bones must stay up to date while hidden.
	Driver->SetVisibility(false, false);
	Driver->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	UE_LOG(LogVaultborn, Log, TEXT("%s: body look %s applied (%d parts)."), *GetNameSafe(this), *GetNameSafe(BodyLook), LookComponents.Num());
}

void AVBCharacter::UpdateFaceLife()
{
	const int32 Wanted = VBCharacterCVars::FaceAlive != 0 ? 1 : 0;
	if (!LivingFace || Wanted == FaceAliveApplied)
	{
		return;
	}
	FaceAliveApplied = Wanted;
	// A leader pose takes over from the face's own animation; without one the face animates itself again.
	LivingFace->SetLeaderPoseComponent(Wanted ? nullptr : GetMesh());
	UE_LOG(LogVaultborn, Log, TEXT("%s: the face %s."), *GetNameSafe(this),
		Wanted ? TEXT("animates itself (follows the body, blinks, moves its eyes)") : TEXT("only copies the body's pose (vb.Face.Alive 0)"));
}

void AVBCharacter::LogLookReport(const TCHAR* Moment) const
{
	USkeletalMeshComponent* Driver = GetMesh();
	UE_LOG(LogVaultborn, Display, TEXT("LookReport (%s): look asset %s; animation driver %s, %s, animated by %s"), Moment, *GetPathNameSafe(BodyLook),
		*GetPathNameSafe(Driver->GetSkeletalMeshAsset()), Driver->IsVisible() ? TEXT("drawn") : TEXT("not drawn (it only carries the animation)"),
		*GetNameSafe(Driver->GetAnimClass()));

	for (const USceneComponent* Component : LookComponents)
	{
		if (const USkinnedMeshComponent* Skinned = Cast<USkinnedMeshComponent>(Component))
		{
			const USkeletalMesh* Asset = Cast<USkeletalMesh>(Skinned->GetSkinnedAsset());
			if (!Asset)
			{
				continue;
			}
			FString Levels;
			int32 UVSets = 0;
			if (const FSkeletalMeshRenderData* Data = Asset->GetResourceForRendering())
			{
				for (int32 Level = 0; Level < Data->LODRenderData.Num(); ++Level)
				{
					const FSkeletalMeshLODRenderData& Lod = Data->LODRenderData[Level];
					Levels += FString::Printf(TEXT("%sLOD%d %d triangles / %u points"), Level > 0 ? TEXT(", ") : TEXT(""), Level, Lod.GetTotalFaces(), Lod.GetNumVertices());
				}
				if (Data->LODRenderData.Num() > 0)
				{
					UVSets = static_cast<int32>(Data->LODRenderData[0].GetNumTexCoords());
				}
			}
			FString UserData;
			if (const TArray<UAssetUserData*>* Extras = Asset->GetAssetUserDataArray())
			{
				for (const UAssetUserData* Extra : *Extras)
				{
					if (Extra)
					{
						UserData += FString::Printf(TEXT("%s%s"), UserData.IsEmpty() ? TEXT("") : TEXT(", "), *Extra->GetClass()->GetName());
					}
				}
			}
			const USkeletalMeshComponent* Animated = Cast<USkeletalMeshComponent>(Skinned);
			UE_LOG(LogVaultborn, Display, TEXT("LookReport:  part %s (%s): skeleton %s, %d bones; %s; %d UV set(s); %d morph target(s); %d cloth asset(s); physics asset %s; extra data: %s"),
				*Asset->GetPathName(), *Component->GetClass()->GetName(), *GetNameSafe(Asset->GetSkeleton()), Asset->GetRefSkeleton().GetNum(), *Levels, UVSets,
				Asset->GetMorphTargets().Num(), Asset->GetMeshClothingAssets().Num(), *GetNameSafe(Asset->GetPhysicsAsset()), UserData.IsEmpty() ? TEXT("none") : *UserData);
			UE_LOG(LogVaultborn, Display, TEXT("LookReport:    detail level in use: LOD%d (forced setting %d; 0 = chosen by size on screen); pose: %s; face/post-process animation class on the mesh: %s, running: %s"),
				Skinned->GetPredictedLODLevel(), Skinned->GetForcedLOD(),
				Skinned->LeaderPoseComponent.IsValid() ? TEXT("copied bone by bone from the driver") : TEXT("its own (driver's pose plus swinging chains)"),
				*GetNameSafe(Asset->GetPostProcessAnimBlueprint().Get()), Animated && Animated->GetPostProcessInstance() ? TEXT("yes") : TEXT("no"));
			VBCharacterCVars::LogPartMaterials(Skinned);
		}
		else if (const UGroomComponent* Hair = Cast<UGroomComponent>(Component))
		{
			UGroomAsset* Groom = Hair->GroomAsset;
			if (!Groom)
			{
				continue;
			}
			int32 Strands = 0;
			int32 Points = 0;
			int32 Guides = 0;
			for (const FHairGroupInfoWithVisibility& Group : Groom->GetHairGroupsInfo())
			{
				Strands += Group.NumCurves;
				Points += Group.NumCurveVertices;
				Guides += Group.NumGuides;
			}
			FString Kinds;
			for (const FHairGroupsLOD& Group : Groom->GetHairGroupsLOD())
			{
				for (int32 Level = 0; Level < Group.LODs.Num(); ++Level)
				{
					const EGroomGeometryType Kind = Group.LODs[Level].GeometryType;
					Kinds += FString::Printf(TEXT("%s%d %s"), Kinds.IsEmpty() ? TEXT("") : TEXT(", "), Level,
						Kind == EGroomGeometryType::Strands ? TEXT("strands") : Kind == EGroomGeometryType::Cards ? TEXT("cards") : TEXT("mesh"));
				}
			}
			bool bSimulated = false;
			for (const FHairGroupsPhysics& Group : Groom->GetHairGroupsPhysics())
			{
				bSimulated |= Group.SolverSettings.EnableSimulation;
			}
			UE_LOG(LogVaultborn, Display, TEXT("LookReport:  hair %s: %d strands with %d points, %d guides; detail levels: %s; held at level %d of %d; physics simulation: %s"),
				*Groom->GetPathName(), Strands, Points, Guides, *Kinds, Hair->GetForcedLOD(), Hair->GetNumLODs(), bSimulated ? TEXT("on") : TEXT("off"));
			VBCharacterCVars::LogPartMaterials(Hair);
		}
	}

	// What he carries: static meshes on him and on actors attached to him (sword, scabbard).
	TArray<AActor*> Carried;
	GetAttachedActors(Carried, true, true);
	TArray<const AActor*> Owners;
	Owners.Add(this);
	for (const AActor* Actor : Carried)
	{
		Owners.Add(Actor);
	}
	for (const AActor* Holder : Owners)
	{
		TInlineComponentArray<UStaticMeshComponent*> Statics(Holder);
		for (const UStaticMeshComponent* Part : Statics)
		{
			if (const UStaticMesh* Asset = Part->GetStaticMesh())
			{
				UE_LOG(LogVaultborn, Display, TEXT("LookReport:  carried %s: %d triangles, Nanite: %s, %s"), *Asset->GetPathName(), Asset->GetNumTriangles(0),
					Asset->IsNaniteEnabled() ? TEXT("yes") : TEXT("no"), Part->IsVisible() ? TEXT("drawn") : TEXT("hidden"));
				VBCharacterCVars::LogPartMaterials(Part);
			}
		}
	}
}

void AVBCharacter::ApplyCostume()
{
	USkeletalMeshComponent* Body = GetMesh();
	const USkeletalMesh* BodyMesh = Body->GetSkeletalMeshAsset();
	if (!Costume || !BodyMesh)
	{
		return;
	}
	const FReferenceSkeleton& RefSkeleton = BodyMesh->GetRefSkeleton();
	for (const FVBAttachment& Piece : Costume->Pieces)
	{
		const int32 BoneIndex = RefSkeleton.FindBoneIndex(Piece.Bone);
		if (!Piece.Mesh || BoneIndex == INDEX_NONE)
		{
			UE_LOG(LogVaultborn, Warning, TEXT("%s: costume piece %s skipped (no mesh, or no bone %s)."),
				*GetNameSafe(this), *GetNameSafe(Piece.Mesh), *Piece.Bone.ToString());
			continue;
		}
		// The piece was modelled where it sits on the body in the reference pose; undoing the bone's
		// reference transform puts it there, and from then on it follows the bone.
		const FTransform BoneRef = FAnimationRuntime::GetComponentSpaceTransformRefPose(RefSkeleton, BoneIndex);
		UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this);
		Part->SetStaticMesh(Piece.Mesh);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		Part->SetupAttachment(Body, Piece.Bone);
		Part->SetRelativeTransform(FTransform::Identity.GetRelativeTransform(BoneRef));
		Part->RegisterComponent();
		CostumeComponents.Add(Part);
	}
	if (Costume->BodyMaterial)
	{
		for (int32 Slot = 0; Slot < Body->GetNumMaterials(); ++Slot)
		{
			Body->SetMaterial(Slot, Costume->BodyMaterial);
		}
	}
	UE_LOG(LogVaultborn, Log, TEXT("%s: costume %s applied (%d pieces)."), *GetNameSafe(this), *GetNameSafe(Costume), CostumeComponents.Num());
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

void AVBCharacter::RememberSafeGround()
{
	// Twice in the time a jog covers four metres: the older sample then lies a few steps back from any edge.
	const float SafeGroundInterval = 0.35f;
	const UVBCharacterMovementComponent* Move = GetVBMovement();
	const float Now = GetWorldTime();
	if (Now - SafeGroundTime < SafeGroundInterval || !Move->IsMovingOnGround() || !Move->CurrentFloor.IsWalkableFloor())
	{
		return;
	}
	// Ground that can move away (a platform, a crate) is no place to come back to.
	const UPrimitiveComponent* Floor = Move->CurrentFloor.HitResult.GetComponent();
	if (!Floor || Floor->Mobility != EComponentMobility::Static)
	{
		return;
	}
	SafeGroundTime = Now;
	SafeGroundLocation[1] = SafeGroundCount > 0 ? SafeGroundLocation[0] : GetActorLocation();
	SafeGroundRotation[1] = SafeGroundCount > 0 ? SafeGroundRotation[0] : GetActorRotation();
	SafeGroundLocation[0] = GetActorLocation();
	SafeGroundRotation[0] = GetActorRotation();
	SafeGroundCount = FMath::Min(SafeGroundCount + 1, 2);
}

void AVBCharacter::FellOutOfWorld(const UDamageType& DmgType)
{
	if (SafeGroundCount == 0)
	{
		Super::FellOutOfWorld(DmgType);   // never stood anywhere: nothing to return to
		return;
	}
	const FVector FellAt = GetActorLocation();
	UVBCharacterMovementComponent* Move = GetVBMovement();
	Move->StopMovementImmediately();
	Move->SetMovementMode(MOVE_Falling);   // also ends a hang, a wall run or a vault he fell out of the world in
	// A finger above where he stood, so he settles onto the ground instead of starting inside it.
	TeleportTo(SafeGroundLocation[1] + FVector(0.f, 0.f, 2.f), SafeGroundRotation[1], false, true);
	// The newer sample may be the edge he went over: forget it, so a second fall right away comes back here too.
	SafeGroundLocation[0] = SafeGroundLocation[1];
	SafeGroundRotation[0] = SafeGroundRotation[1];
	UE_LOG(LogVaultborn, Display, TEXT("Fell out of the world at %s; back on the ground at %s"), *FellAt.ToCompactString(), *SafeGroundLocation[1].ToCompactString());
}

void AVBCharacter::PlaceAt(const FTransform& Where)
{
	UVBCharacterMovementComponent* Move = GetVBMovement();
	Move->StopMovementImmediately();
	Move->SetMovementMode(MOVE_Falling);   // ends a hang, a wall run, a vault or a dodge; he settles onto the ground
	StopJumping();
	JumpPressedTime = -1000.f;
	DodgePressedTime = -1000.f;
	WalkedOffLedgeTime = -1000.f;
	if (UAnimInstance* Anim = GetMesh()->GetAnimInstance())
	{
		Anim->Montage_Stop(0.1f);   // whatever clip was playing belongs to the place he left
	}
	const FRotator Facing(0.f, Where.Rotator().Yaw, 0.f);
	// A finger above the spot, so he settles onto the ground instead of starting inside it.
	TeleportTo(Where.GetLocation() + FVector(0.f, 0.f, 2.f), Facing, false, true);
	if (Controller)
	{
		Controller->SetControlRotation(FRotator(-6.f, Facing.Yaw, 0.f));
	}
	// The place he stood before is no place to come back to any more.
	SafeGroundCount = 0;
}

void AVBCharacter::UpdateFallRecovery()
{
	UVBChapterSubsystem* Chapter = UVBChapterSubsystem::Get(this);
	if (!Chapter || !Chapter->HasChapter())
	{
		return;
	}
	const float Now = GetWorldTime();
	APlayerController* Player = Cast<APlayerController>(Controller);
	if (!bResumeChecked && Controller)
	{
		// The game begins where the save file says he last was.
		bResumeChecked = true;
		FTransform At;
		if (Chapter->GetResume(At))
		{
			PlaceAt(At);
			UE_LOG(LogVaultborn, Display, TEXT("Chapter: the game begins at the saved checkpoint \"%s\" (%s)"),
				*Chapter->GetLastCheckpoint()->CheckpointId.ToString(), *At.GetLocation().ToCompactString());
		}
	}
	if (FallRecoverStage == 0)
	{
		if (GetActorLocation().Z >= Chapter->GetFallLimitZ())
		{
			return;
		}
		FallRecoverStage = 1;
		FallRecoverTime = Now;
		Chapter->CountFall();
		if (Player)
		{
			Player->SetIgnoreMoveInput(true);
			if (Player->PlayerCameraManager)
			{
				Player->PlayerCameraManager->StartCameraFade(0.f, 1.f, FallFadeOut, FLinearColor::Black, false, true);
			}
		}
		UE_LOG(LogVaultborn, Display, TEXT("Chapter: he fell from the route at %s; the picture fades"), *GetActorLocation().ToCompactString());
		return;
	}
	if (FallRecoverStage == 1 && Now - FallRecoverTime >= FallFadeOut)
	{
		FTransform At;
		const TCHAR* Where = TEXT("the last checkpoint");
		if (!Chapter->GetRespawn(At))
		{
			// Before the first checkpoint: where the level begins.
			Where = TEXT("the start");
			At = FTransform(GetActorRotation(), SafeGroundCount > 0 ? SafeGroundLocation[1] : GetActorLocation());
			for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
			{
				At = FTransform(It->GetActorRotation(), It->GetActorLocation());
				break;
			}
		}
		PlaceAt(At);
		// What was held when he fell is let go: he stands, at a jog's pace, until the player says otherwise.
		bSprintToggled = false;
		UpdateWantsToSprint();
		FallRecoverStage = 2;
		FallRecoverTime = Now;
		UE_LOG(LogVaultborn, Display, TEXT("Chapter: back at %s (%s)"), Where, *At.GetLocation().ToCompactString());
		return;
	}
	if (FallRecoverStage == 2 && Now - FallRecoverTime >= FallDarkSeconds)
	{
		if (Player)
		{
			Player->SetIgnoreMoveInput(false);
			if (Player->PlayerCameraManager)
			{
				Player->PlayerCameraManager->StartCameraFade(1.f, 0.f, FallFadeIn, FLinearColor::Black, false, false);
			}
		}
		FallRecoverStage = 0;
		++FallRecoveries;
		const UVBCharacterMovementComponent* Move = GetVBMovement();
		UE_LOG(LogVaultborn, Display, TEXT("Chapter: recovered from fall %d: on the ground %s, speed %.0f, the picture fades in"),
			FallRecoveries, Move->IsMovingOnGround() ? TEXT("yes") : TEXT("no"), Move->Velocity.Size());
	}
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
	Input->BindAction(Config->Sprint, ETriggerEvent::Started, this, &AVBCharacter::Input_SprintStarted);
	Input->BindAction(Config->Sprint, ETriggerEvent::Completed, this, &AVBCharacter::Input_SprintCompleted);
	if (Config->SprintToggle)
	{
		Input->BindAction(Config->SprintToggle, ETriggerEvent::Started, this, &AVBCharacter::Input_SprintToggle);
	}
	Input->BindAction(Config->SlowWalk, ETriggerEvent::Started, this, &AVBCharacter::Input_SlowWalkStarted);
	Input->BindAction(Config->SlowWalk, ETriggerEvent::Completed, this, &AVBCharacter::Input_SlowWalkCompleted);
	Input->BindAction(Config->Dodge, ETriggerEvent::Started, this, &AVBCharacter::Input_Dodge);
	if (Config->DrawWeapon)
	{
		Input->BindAction(Config->DrawWeapon, ETriggerEvent::Started, this, &AVBCharacter::Input_DrawWeapon);
	}
	if (Config->WeaponForm)
	{
		Input->BindAction(Config->WeaponForm, ETriggerEvent::Started, this, &AVBCharacter::Input_WeaponForm);
	}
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
	if (Move->IsCarryLocked())
	{
		return;   // in the landing roll: he cannot jump out of the middle of it
	}

	JumpPressedTime = GetWorldTime();
	Jump();
}

void AVBCharacter::Input_JumpCompleted(const FInputActionValue& Value)
{
	StopJumping();
}

void AVBCharacter::Input_SprintStarted(const FInputActionValue& Value)
{
	bSprintHeld = true;
	UpdateWantsToSprint();
}

void AVBCharacter::Input_SprintCompleted(const FInputActionValue& Value)
{
	bSprintHeld = false;
	bSprintToggled = false;   // releasing the sprint key also ends a gamepad toggle
	UpdateWantsToSprint();
}

void AVBCharacter::Input_SprintToggle(const FInputActionValue& Value)
{
	bSprintToggled = !bSprintToggled;
	UpdateWantsToSprint();
}

void AVBCharacter::UpdateWantsToSprint()
{
	// The movement component turns "wants to sprint" into a smooth speed change (see its GetMaxSpeed).
	GetVBMovement()->SetWantsToSprint(bSprintHeld || bSprintToggled);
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

void AVBCharacter::Input_DrawWeapon(const FInputActionValue& Value)
{
	WeaponComponent->ToggleDrawn();
}

void AVBCharacter::Input_WeaponForm(const FInputActionValue& Value)
{
	WeaponComponent->ToggleForm();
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
	UpdateFaceLife();

	UVBCharacterMovementComponent* Move = GetVBMovement();

	// The gamepad sprint toggle turns itself off when you stop moving (holding the key does not).
	if (bSprintToggled && Move->IsMovingOnGround() && Move->GetCurrentAcceleration().IsNearlyZero())
	{
		bSprintToggled = false;
		UpdateWantsToSprint();
	}

	// A dodge pressed during the cooldown still fires once allowed.
	if (DodgePressedTime > 0.f && GetWorldTime() - DodgePressedTime <= DodgeBufferTime && !Move->IsDodging())
	{
		TryDodge();
	}

	UpdateMeshOffset(DeltaSeconds);
	RememberSafeGround();
	UpdateFallRecovery();

	// The player's motion blur option (vb.Graphics.MotionBlur) is a setting of this camera, not of the level.
	FollowCamera->PostProcessSettings.bOverride_MotionBlurAmount = true;
	FollowCamera->PostProcessSettings.MotionBlurAmount = VBGraphics::GetMotionBlurAmount();

	// Sprint camera: slightly wider, slightly further back, trailing a little more. All three blend together.
	SprintCameraAlpha = FMath::FInterpTo(SprintCameraAlpha, Move->IsSprinting() ? 1.f : 0.f, DeltaSeconds, FOVInterpSpeed);
	FollowCamera->SetFieldOfView(FMath::Lerp(DefaultFOV, SprintFOV, SprintCameraAlpha));
	CameraBoom->TargetArmLength = DefaultArmLength + SprintArmLengthOffset * SprintCameraAlpha;
	CameraBoom->CameraLagSpeed = FMath::Lerp(DefaultCameraLagSpeed, SprintCameraLagSpeed, SprintCameraAlpha);

#if !UE_BUILD_SHIPPING
	if (VBCharacterCVars::AutoRun != 0)
	{
		TickAutoRun(DeltaSeconds);
	}
	if (VBCharacterCVars::FootSlide != 0 || VBCharacterCVars::AutoRun == 5 || VBCharacterCVars::AutoRun == 14 || VBCharacterCVars::AutoRun == 15 || VBCharacterCVars::AutoRun == 16)
	{
		MeasureFootSlide(DeltaSeconds);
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

void AVBCharacter::UpdateMeshOffset(float DeltaSeconds)
{
	const UVBCharacterMovementComponent* Move = GetVBMovement();

	// Hands to the ledge: while hanging, the mesh moves in toward the wall (the capsule must stay clear of it).
	const bool bMeshToWall = Move->IsHanging() || Move->GetTraversalAction() == EVBTraversalAction::GrabLedge;
	const float TargetForward = bMeshToWall ? Move->GetHangMeshOffset() : 0.f;
	float NewForward = FMath::FInterpTo(MeshForwardOffset, TargetForward, DeltaSeconds, 10.f);
	if (FMath::IsNearlyEqual(NewForward, TargetForward, 0.02f))
	{
		NewForward = TargetForward;
	}

	// Wall run: the body leans away from the wall. GetWallRunSide is +1 with the wall on the right, -1 on the left, 0 off the wall.
	const float TargetRoll = Move->GetWallRunSide() * WallRunBodyRoll;
	float NewRoll = FMath::FInterpTo(MeshRoll, TargetRoll, DeltaSeconds, WallRunRollInterpSpeed);
	if (FMath::IsNearlyEqual(NewRoll, TargetRoll, 0.05f))
	{
		NewRoll = TargetRoll;
	}

	// Run up a wall: the wall is straight ahead and the body leans back off it.
	const float TargetPitch = Move->IsWallClimbing() ? WallClimbBodyPitch : 0.f;
	float NewPitch = FMath::FInterpTo(MeshPitch, TargetPitch, DeltaSeconds, WallRunRollInterpSpeed);
	if (FMath::IsNearlyEqual(NewPitch, TargetPitch, 0.05f))
	{
		NewPitch = TargetPitch;
	}

	if (NewForward == MeshForwardOffset && NewRoll == MeshRoll && NewPitch == MeshPitch)
	{
		return;
	}
	MeshForwardOffset = NewForward;
	MeshRoll = NewRoll;
	MeshPitch = NewPitch;

	// A lean turns the body about the capsule centre (the hips): the head swings out from the wall and the
	// feet swing in toward it and up a little. In both wall moves the movement component holds the capsule
	// centre one radius + 2 cm off the wall (PhysWallRun, PhysWallClimb), so that distance minus
	// WallRunFootInset is where the feet belong at full lean.
	const float FeetToWall = GetCapsuleComponent()->GetScaledCapsuleRadius() + 2.f - WallRunFootInset;
	auto FeetShift = [FeetToWall](float AngleDeg, float FullAngleDeg)
	{
		const float FullSin = FMath::Sin(FMath::DegreesToRadians(FullAngleDeg));
		return FullSin > KINDA_SMALL_NUMBER ? FeetToWall * FMath::Sin(FMath::DegreesToRadians(AngleDeg)) / FullSin : 0.f;
	};
	const float RollRad = FMath::DegreesToRadians(MeshRoll);
	const float PitchRad = FMath::DegreesToRadians(MeshPitch);
	const FVector Location(
		BaseMeshLocation.X + MeshForwardOffset + FeetShift(MeshPitch, WallClimbBodyPitch),
		BaseMeshLocation.Y + FeetShift(MeshRoll, WallRunBodyRoll),
		BaseMeshLocation.Z * FMath::Cos(RollRad) * FMath::Cos(PitchRad));
	// Roll about the character's forward axis (wall run), lean back about its right axis (run up a wall).
	const FQuat Lean = FQuat(FVector::ForwardVector, RollRad) * FQuat(FVector::RightVector, -PitchRad);
	GetMesh()->SetRelativeLocationAndRotation(Location, Lean * BaseMeshRotation);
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
bool AVBCharacter::AutoRunStrip(const TCHAR* Name, bool bStart, int32 Slot, int32 Every, int32 Count)
{
	// Every: a picture of every so-many-th frame (1 = each frame, 1/30 s apart; 3 = 0.1 s apart, for moves that take longer).
	Every = FMath::Max(Every, 1);
	int32& Frame = AutoRunStripFrame[Slot];
	const int32 Last = Count * Every;
	if (Frame > Last || (Frame == 0 && !bStart))
	{
		return false;
	}
	// A run started with fixed steps (run_auto_safe.ps1 -FixedFps) keeps its own step from start to end; otherwise
	// the game takes fixed steps of 1/30 s only while a strip is taken.
	static const bool bRunIsFixed = FParse::Param(FCommandLine::Get(), TEXT("UseFixedTimeStep"));
	if (Frame == 0 && !bRunIsFixed)
	{
		FApp::SetFixedDeltaTime(1.0 / 30.0);
		FApp::SetUseFixedTimeStep(true);
	}
	++Frame;
	if (Frame > Last)
	{
		if (!bRunIsFixed)
		{
			FApp::SetUseFixedTimeStep(false);
		}
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: strip VBAuto_%s done (%d pictures, %d/30 s apart)"), Name, Count, Every);
		return false;
	}
	if ((Frame - 1) % Every == 0)
	{
		AutoRunShoot(FString::Printf(TEXT("VBAuto_%s_%02d"), Name, (Frame - 1) / Every + 1));
	}
	return true;
}

void AVBCharacter::AutoRunShoot(const FString& Name)
{
	if (AutoRunCanShoot())
	{
		const int32 Jobs = GShaderCompilingManager ? GShaderCompilingManager->GetNumRemainingJobs() : 0;
		if (Jobs > 0)
		{
			UE_LOG(LogVaultborn, Warning, TEXT("AutoRun: picture %s is taken while %d shader(s) are still being compiled: a surface may show the grey stand-in"), *Name, Jobs);
		}
		FScreenshotRequest::RequestScreenshot(Name, false, false);
	}
}

bool AVBCharacter::AutoRunCanShoot()
{
	// A minimised window has a picture of 8 x 8 pixels behind it, and the engine stops with an error when a
	// screenshot is copied out of that. No picture then; the test itself goes on.
	const UGameViewportClient* View = GEngine ? GEngine->GameViewport.Get() : nullptr;
	const TSharedPtr<SWindow> Window = View ? View->GetWindow() : nullptr;
	const bool bCan = Window.IsValid() && !Window->IsWindowMinimized() && Window->GetViewportSize().X >= 64.f && Window->GetViewportSize().Y >= 64.f;
	if (!bCan && !bAutoRunSaidNoPicture)
	{
		bAutoRunSaidNoPicture = true;
		UE_LOG(LogVaultborn, Warning, TEXT("AutoRun: the game's window is minimised or hidden: no pictures can be taken while it is."));
	}
	return bCan;
}

void AVBCharacter::AutoRunScreenshot(const TCHAR* Name, uint32 Bit)
{
	if ((AutoRunShotsTaken & Bit) == 0)
	{
		AutoRunShotsTaken |= Bit;
		AutoRunShoot(FString::Printf(TEXT("VBAuto_%s"), Name));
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
	// The pilot steers by code; the real keyboard and mouse must not. A key pressed while the test window has the
	// focus reaches the game: Left Alt is slow walk, and one Alt+Tab turned a sprint test into a walk.
	if (!bAutoRunInputOff)
	{
		bAutoRunInputOff = true;
		if (APlayerController* Player = Cast<APlayerController>(Controller))
		{
			DisableInput(Player);
		}
	}
	// A material the game meets for the first time is drawn with the engine's grey stand-in until its shaders are
	// compiled, and a picture taken then shows nothing true. So the pilot's clock does not run before the compiler
	// has been idle for a second. Once the test has begun it is never held again: a pilot that stopped steering
	// half-way through a run would spoil the run (a picture taken while shaders compile says so in the log).
	if (!bAutoRunBegun)
	{
		const int32 Jobs = GShaderCompilingManager ? GShaderCompilingManager->GetNumRemainingJobs() : 0;
		const bool bBusy = Jobs > 0 && AutoRunHeldSeconds < 300.f;
		if (bBusy && AutoRunHeldSeconds == 0.f)
		{
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: %d shader(s) are being compiled; the test waits for them"), Jobs);
		}
		AutoRunIdleSeconds = bBusy ? 0.f : AutoRunIdleSeconds + DeltaSeconds;
		// Held while the compiler works, and for a second after it (jobs come in batches).
		if (bBusy || (AutoRunHeldSeconds > 0.f && AutoRunIdleSeconds < 1.f))
		{
			AutoRunHeldSeconds += DeltaSeconds;
			return;
		}
		// Every test stands still for its first 2.5 seconds; a compile that starts in the first two is still waited for.
		if (GetWorldTime() >= 2.f)
		{
			bAutoRunBegun = true;
			if (AutoRunHeldSeconds > 0.f)
			{
				UE_LOG(LogVaultborn, Display, TEXT("AutoRun: the shaders took %.0f s%s; the test begins"), AutoRunHeldSeconds,
					Jobs > 0 ? TEXT(" and are not done (it does not wait longer)") : TEXT(""));
			}
		}
	}
	int32 Mode = VBCharacterCVars::AutoRun;
	if (Mode == 5)
	{
		TickAutoSprintTest();
		return;
	}
	if (Mode == 14)
	{
		TickAutoGaitTest();
		return;
	}
	if (Mode == 15)
	{
		TickAutoTransitionTest();
		return;
	}
	if (Mode == 16)
	{
		TickAutoLocomotionCases();
		return;
	}
	if (Mode == 6)
	{
		TickAutoLookTest();
		return;
	}
	if (Mode == 13)
	{
		TickAutoLifeTest();
		return;
	}
	if (Mode == 7)
	{
		TickAutoWeaponTest();
		return;
	}
	if (Mode == 8)
	{
		TickAutoHairProbe();
		return;
	}
	if (Mode == 9)
	{
		TickAutoLevelViews();
		return;
	}
	if (Mode == 10)
	{
		TickAutoPresetSweep();
		return;
	}
	if (Mode == 17 || Mode == 18)
	{
		TickAutoRoute(DeltaSeconds);
		return;
	}
	if (Mode == 11)
	{
		// Straight at the level's goal, wherever he stands: a fall that put him back somewhere else changes nothing.
		static const FName GoalTag(TEXT("VBGoal"));
		if (!bAutoRunGoalSearched)
		{
			bAutoRunGoalSearched = true;
			for (TActorIterator<AActor> It(GetWorld()); It && !AutoRunGoal.IsValid(); ++It)
			{
				if (It->Tags.Contains(GoalTag))
				{
					AutoRunGoal = *It;
				}
			}
			if (!AutoRunGoal.IsValid())
			{
				UE_LOG(LogVaultborn, Warning, TEXT("AutoRun: this level has no actor tagged VBGoal; nothing to run to"));
			}
		}
		if (!AutoRunGoal.IsValid() || bAutoRunGoalReached)
		{
			return;
		}
		const FVector ToGoal = AutoRunGoal->GetActorLocation() - GetActorLocation();
		if (ToGoal.Size2D() < 150.f)
		{
			bAutoRunGoalReached = true;
			AutoRunScreenshot(TEXT("Goal"), 16384);
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: goal reached after %.1f s"), AutoRunTime() - 2.5f);
			return;
		}
		AutoRunDirection = ToGoal.GetSafeNormal2D();
		// What the player sees on the way: a picture every 3 seconds.
		if (AutoRunTime() - AutoRunSeriesTime >= 3.f && AutoRunTime() > 4.f)
		{
			AutoRunSeriesTime = AutoRunTime();
			const FString Name = FString::Printf(TEXT("VBAuto_Run_%02d"), ++AutoRunSeriesCount);
			AutoRunShoot(Name);
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: screenshot %s at X %.0f"), *Name, GetActorLocation().X);
		}
	}
	if (Mode == 12)
	{
		// The wall-run test of mode 2, from the level's own test spot.
		static const FName SpotTag(TEXT("VBTestWallRun"));
		if (AutoRunDirection.IsNearlyZero())
		{
			for (TActorIterator<AActor> It(GetWorld()); It; ++It)
			{
				if (It->Tags.Contains(SpotTag))
				{
					TeleportTo(It->GetActorLocation(), It->GetActorRotation(), false, true);
					Controller->SetControlRotation(It->GetActorRotation());
					UE_LOG(LogVaultborn, Display, TEXT("AutoRun: wall-run test from %s"), *It->GetActorLocation().ToCompactString());
					break;
				}
			}
		}
		Mode = 2;
	}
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
		if (!bAutoRunWasHanging)
		{
			bAutoRunWasHanging = true;
			AutoRunTimer = 0.f;
		}
		if (AutoRunTimer > 0.4f)
		{
			AutoRunScreenshot(TEXT("Hang"), 1);
		}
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
	// Wall run: wait until the lean has blended in, measure it once, then two screenshots a moment apart.
	AutoRunWallRunTime = Move->IsWallRunning() ? AutoRunWallRunTime + DeltaSeconds : 0.f;
	if (AutoRunWallRunTime > 0.35f)
	{
		if ((AutoRunShotsTaken & 2) == 0)
		{
			LogWallPose(TEXT("wall run"), GetActorRightVector() * Move->GetWallRunSide());
		}
		AutoRunScreenshot(TEXT("WallRun"), 2);
	}
	if (AutoRunWallRunTime > 0.6f)
	{
		AutoRunScreenshot(TEXT("WallRun2"), 512);
	}
	// Run up a wall: the same, a little earlier (the move is shorter).
	AutoRunWallClimbTime = Move->IsWallClimbing() ? AutoRunWallClimbTime + DeltaSeconds : 0.f;
	if (AutoRunWallClimbTime > 0.25f)
	{
		if ((AutoRunShotsTaken & 4) == 0)
		{
			LogWallPose(TEXT("run up wall"), GetActorForwardVector());
		}
		AutoRunScreenshot(TEXT("WallClimb"), 4);
	}
	if (AutoRunWallClimbTime > 0.4f)
	{
		AutoRunScreenshot(TEXT("WallClimb2"), 1024);
	}
	if (Mode == 4 && Move->IsDodging() && AutoRunTimer > 0.12f)
	{
		AutoRunScreenshot(TEXT("Dodge"), 8);
	}
	bAutoRunWasHanging = false;
	if (Move->IsTraversing() && Move->GetTraversalProgress() >= 0.5f)
	{
		switch (Move->GetTraversalAction())
		{
		case EVBTraversalAction::Vault:   AutoRunScreenshot(TEXT("Vault"), 16); break;
		case EVBTraversalAction::Mantle:  AutoRunScreenshot(TEXT("Mantle"), 32); break;
		case EVBTraversalAction::ClimbUp: AutoRunScreenshot(TEXT("ClimbUp"), 64); break;
		default: break;
		}
	}
	if (Move->MovementMode == MOVE_Custom)
	{
		bAutoRunDidTraversal = true;
		return;   // let traversal finish
	}
	// Wall tests (2/3) are one-shot: once the move is done and we are back on the ground, stand still.
	if (Mode >= 2 && Mode <= 4 && bAutoRunDidTraversal && Move->IsMovingOnGround())
	{
		return;
	}
	// Mode 4 is one-shot too: stop once the dodge is over.
	if (Mode == 4 && (AutoRunShotsTaken & 8) != 0 && !Move->IsDodging())
	{
		return;
	}
	// Stand still while the first (long, loading) frames pass: the "jump when blocked" rule of mode 1
	// must not fire before the hero has started running, and screenshots should be clean.
	if (AutoRunTime() < 2.5f)
	{
		AutoRunTimer = 0.f;
		return;
	}

	AddMovementInput(AutoRunDirection, 1.f);

	if (!Move->IsMovingOnGround())
	{
		if (Mode == 1 || Mode == 11)
		{
			AutoRunTimer = 0.f;
		}
		if (Mode == 11 && AutoRunGapJumpTime > 0.f && AutoRunTime() - AutoRunGapJumpTime > 0.3f)
		{
			AutoRunScreenshot(TEXT("Gap"), 8192);
		}
		return;
	}
	if (Mode == 11 && AutoRunGapJumpTime > 0.f)
	{
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: landed at X %.0f, %.2f s after the jump"), GetActorLocation().X, AutoRunTime() - AutoRunGapJumpTime);
		AutoRunGapJumpTime = 0.f;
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
	else if (Mode == 2 || Mode == 3)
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
		if (Mode == 11 && !bJump)
		{
			// Where the floor ends a step ahead: jump.
			FHitResult Hit;
			const FVector Ahead = GetActorLocation() + AutoRunDirection * 70.f;
			const float Down = GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 150.f;
			const FCollisionQueryParams Params(SCENE_QUERY_STAT(VBAutoRunFloor), false, this);
			if (!GetWorld()->LineTraceSingleByChannel(Hit, Ahead, Ahead - FVector(0.f, 0.f, Down), ECC_Visibility, Params))
			{
				bJump = true;
				AutoRunGapJumpTime = AutoRunTime();
				UE_LOG(LogVaultborn, Display, TEXT("AutoRun: the floor ends ahead, jump at X %.0f (speed %.0f)"), GetActorLocation().X, Move->Velocity.Size2D());
			}
		}
	}
	if (bJump)
	{
		AutoRunTimer = 0.f;
		Input_JumpStarted(FInputActionValue());
	}
}

void AVBCharacter::AutoRouteLogState()
{
	const UVBCharacterMovementComponent* Move = GetVBMovement();
	const float Now = AutoRunTime();
	FString State;
	if (IsRecoveringFromFall())
	{
		State = TEXT("fall recovery");
	}
	else if (Move->IsHanging())
	{
		State = TEXT("hang");
	}
	else if (Move->IsWallRunning())
	{
		State = Move->GetWallRunSide() > 0.f ? TEXT("wall run (wall on his right)") : TEXT("wall run (wall on his left)");
	}
	else if (Move->IsWallClimbing())
	{
		State = TEXT("run up wall");
	}
	else if (Move->IsTraversing())
	{
		switch (Move->GetTraversalAction())
		{
		case EVBTraversalAction::Vault:     State = TEXT("vault"); break;
		case EVBTraversalAction::Mantle:    State = TEXT("climb onto"); break;
		case EVBTraversalAction::GrabLedge: State = TEXT("catch ledge"); break;
		case EVBTraversalAction::ClimbUp:   State = TEXT("climb up"); break;
		default:                            State = TEXT("traversal"); break;
		}
	}
	else if (Move->IsFalling())
	{
		State = TEXT("air");
	}
	else
	{
		const EVBLocomotionClip Clip = LocomotionClips ? LocomotionClips->GetClip() : EVBLocomotionClip::None;
		State = Clip == EVBLocomotionClip::Roll ? TEXT("landing roll") : Clip == EVBLocomotionClip::Land ? TEXT("landing") : TEXT("ground");
	}

	// Measured on every frame of a wall run: how far the balls of the feet are from the wall's surface.
	if (Move->IsWallRunning())
	{
		const FVector ToWall = GetActorRightVector() * Move->GetWallRunSide();
		FHitResult Wall;
		const FCollisionQueryParams Params(SCENE_QUERY_STAT(VBAutoRoute), false, this);
		if (GetWorld()->LineTraceSingleByChannel(Wall, GetActorLocation(), GetActorLocation() + ToWall * 140.f, ECC_Visibility, Params))
		{
			const float Feet[2] = {
				float(FVector::DotProduct(GetMesh()->GetBoneLocation(TEXT("ball_l")) - Wall.ImpactPoint, Wall.ImpactNormal)),
				float(FVector::DotProduct(GetMesh()->GetBoneLocation(TEXT("ball_r")) - Wall.ImpactPoint, Wall.ImpactNormal)) };
			const float Hips = FVector::DotProduct(GetMesh()->GetBoneLocation(TEXT("pelvis")) - Wall.ImpactPoint, Wall.ImpactNormal);
			const float Head = FVector::DotProduct(GetMesh()->GetBoneLocation(TEXT("head")) - Wall.ImpactPoint, Wall.ImpactNormal);
			for (int32 i = 0; i < 2; ++i)
			{
				AutoRouteWallNearest[i] = AutoRouteWallFrames == 0 ? Feet[i] : FMath::Min(AutoRouteWallNearest[i], Feet[i]);
				AutoRouteWallFurthest[i] = AutoRouteWallFrames == 0 ? Feet[i] : FMath::Max(AutoRouteWallFurthest[i], Feet[i]);
			}
			++AutoRouteWallFrames;
			AutoRouteWallTouching += FMath::Min(Feet[0], Feet[1]) <= 12.f ? 1 : 0;
			AutoRouteWallLean = FMath::Max(AutoRouteWallLean, FMath::Abs(MeshRoll));
			UE_LOG(LogVaultborn, Display, TEXT("RouteWall: %.3f s: lean %.0f deg; cm from the wall: left foot %.0f, right foot %.0f, hips %.0f, head %.0f; %.0f cm above the road"),
				Now, FMath::Abs(MeshRoll), Feet[0], Feet[1], Hips, Head, GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		}
	}
	// And on every frame of a hang, of the catch before it and of the climb after it: how far each wrist is from the
	// edge (out from the wall, and up), where the clip stands and how far the body's middle is below the edge.
	const EVBTraversalAction Action = Move->GetTraversalAction();
	if (Move->IsHanging() || Action == EVBTraversalAction::GrabLedge || Action == EVBTraversalAction::ClimbUp)
	{
		const FVBLedge& Ledge = Move->GetCurrentLedge();
		float Worst = 0.f;
		FString Text;
		for (const TCHAR* Bone : { TEXT("hand_l"), TEXT("hand_r") })
		{
			const FVector Hand = GetMesh()->GetBoneLocation(Bone);
			const float Out = FVector::DotProduct(Hand - Ledge.WallPoint, Ledge.WallNormal);
			const float Up = Hand.Z - Ledge.TopPoint.Z;
			Worst = FMath::Max(Worst, FMath::Sqrt(Out * Out + Up * Up));
			Text += FString::Printf(TEXT(" %s %.0f out, %.0f up;"), Bone, Out, Up);
		}
		if (Move->IsHanging())
		{
			++AutoRouteHangFrames;
			AutoRouteHangWorst = FMath::Max(AutoRouteHangWorst, Worst);
		}
		const float Middle = GetActorLocation().Z;
		UE_LOG(LogVaultborn, Display, TEXT("RouteHang: %.3f s (%s, clip at %.2f s): wrists, cm from the edge:%s body's middle %.0f cm below it; above his middle: mesh %.0f, hips %.0f, head %.0f, shoulders %.0f / %.0f"),
			Now, Move->IsHanging() ? TEXT("hang") : Action == EVBTraversalAction::ClimbUp ? TEXT("climb up") : TEXT("catch"),
			Move->GetTraversalClipTime(), *Text, Ledge.TopPoint.Z - Middle,
			GetMesh()->GetComponentLocation().Z - Middle, GetMesh()->GetBoneLocation(TEXT("pelvis")).Z - Middle, GetMesh()->GetBoneLocation(TEXT("head")).Z - Middle,
			GetMesh()->GetBoneLocation(TEXT("upperarm_l")).Z - Middle, GetMesh()->GetBoneLocation(TEXT("upperarm_r")).Z - Middle);
	}

	if (State == AutoRouteState)
	{
		return;
	}
	const FVector Here = GetActorLocation();
	const float Feet = Here.Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	if (AutoRouteState.StartsWith(TEXT("wall run")) && AutoRouteWallFrames > 0)
	{
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: route: %s: %d frames, %.2f s, %.0f cm along the wall, lean up to %.0f deg; a foot within 12 cm of the wall in %d frames; left foot %.0f to %.0f cm from it, right foot %.0f to %.0f cm"),
			*AutoRouteState, AutoRouteWallFrames, Now - AutoRouteStateTime, FVector::Dist2D(Here, AutoRouteStateAt), AutoRouteWallLean, AutoRouteWallTouching,
			AutoRouteWallNearest[0], AutoRouteWallFurthest[0], AutoRouteWallNearest[1], AutoRouteWallFurthest[1]);
		AutoRouteWallFrames = AutoRouteWallTouching = 0;
		AutoRouteWallLean = 0.f;
	}
	if (AutoRouteState == TEXT("hang") && AutoRouteHangFrames > 0)
	{
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: route: hang: %d frames, %.2f s; the wrist furthest from the edge was %.0f cm from it"), AutoRouteHangFrames, Now - AutoRouteStateTime, AutoRouteHangWorst);
		AutoRouteHangFrames = 0;
		AutoRouteHangWorst = 0.f;
	}
	if (AutoRouteState == TEXT("air"))
	{
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: route: the air took %.2f s and %.0f cm over the ground; fastest fall %.0f cm/s"), Now - AutoRouteStateTime, FVector::Dist2D(Here, AutoRouteStateAt), AutoRouteAirTopSpeed);
	}
	UE_LOG(LogVaultborn, Display, TEXT("AutoRun: route: %.2f s: %s -> %s at X %.0f Y %.0f, feet at Z %.0f (speed %.0f over the ground, %.0f up)"),
		Now - AutoRouteBegan, AutoRouteState.IsEmpty() ? TEXT("start") : *AutoRouteState, *State, Here.X, Here.Y, Feet, Move->Velocity.Size2D(), Move->Velocity.Z);
	if (State != TEXT("ground") && State != TEXT("air"))
	{
		AutoRouteMoves.Add(State);
	}
	AutoRouteState = State;
	AutoRouteStateTime = Now;
	AutoRouteStateAt = Here;
	AutoRouteAirTopSpeed = 0.f;
}

void AVBCharacter::TickAutoRoute(float DeltaSeconds)
{
	UVBCharacterMovementComponent* Move = GetVBMovement();
	const float Now = AutoRunTime();
	UVBChapterSubsystem* Chapter = UVBChapterSubsystem::Get(this);
	const TCHAR Letter = TEXT("ABC")[FMath::Clamp(VBCharacterCVars::RouteVariant, 0, 2)];
	if (AutoRouteIndex < 0)
	{
		if (Now < 2.5f)
		{
			return;
		}
		AutoRouteIndex = 0;
		if (VBCharacterCVars::AutoRun == 18)
		{
			// Nothing is run: where did the game begin?
			const AVBCheckpoint* Last = Chapter ? Chapter->GetLastCheckpoint() : nullptr;
			const float Off = Last ? float(FVector::Dist2D(GetActorLocation(), Last->GetActorLocation())) : -1.f;
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: resume check: the save holds checkpoint %s; he stands at %s, %.0f cm from it, %s"),
				Last ? *Last->CheckpointId.ToString() : TEXT("none"), *GetActorLocation().ToCompactString(), Off, Move->IsMovingOnGround() ? TEXT("on the ground") : TEXT("not on the ground"));
			if (Off >= 0.f && Off < 150.f && Move->IsMovingOnGround())
			{
				UE_LOG(LogVaultborn, Display, TEXT("AutoRun: QUALITY PASSED: the game began at the saved checkpoint"));
			}
			else
			{
				UE_LOG(LogVaultborn, Display, TEXT("AutoRun: QUALITY FAILED: the game did not begin at a saved checkpoint"));
			}
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: resume check done"));
			bAutoRouteFailed = true;   // nothing more to do
			return;
		}
		// A run begins at the chapter's start, whatever the save file says.
		if (Chapter)
		{
			Chapter->NewGame();
		}
		for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
		{
			PlaceAt(FTransform(It->GetActorRotation(), It->GetActorLocation()));
			break;
		}
		for (TActorIterator<AVBRoutePoint> It(GetWorld()); It; ++It)
		{
			if (It->Variants.Contains(FString::Chr(Letter)))
			{
				AutoRoute.Add(*It);
			}
		}
		AutoRoute.Sort([](const TWeakObjectPtr<AVBRoutePoint>& A, const TWeakObjectPtr<AVBRoutePoint>& B) { return A->Order < B->Order; });
		AutoRouteFrom = GetActorLocation();
		AutoRouteBegan = Now;
		AutoRouteMovedTime = Now;
		AutoRouteMovedAt = GetActorLocation();
		AutoRouteFalls = FallRecoveries;
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: route %c: %d points, from %s"), Letter, AutoRoute.Num(), *GetActorLocation().ToCompactString());
		if (AutoRoute.Num() == 0)
		{
			UE_LOG(LogVaultborn, Warning, TEXT("AutoRun: this level has no route points for variant %c"), Letter);
		}
	}
	if (bAutoRouteReleaseJump)
	{
		bAutoRouteReleaseJump = false;
		Input_JumpCompleted(FInputActionValue());
	}
	if (bAutoRoutePressJump && !Move->IsTraversing())
	{
		// One frame after the point: the stick already points at the next one, the way a player aims and then jumps.
		// While a vault or a climb still plays the key would do nothing: he presses as it ends.
		bAutoRoutePressJump = false;
		Input_JumpStarted(FInputActionValue());
		bAutoRouteReleaseJump = true;
		AutoRouteJumpTime = Now;
	}
	if (bAutoRouteFailed || AutoRouteIndex >= AutoRoute.Num())
	{
		return;
	}

	// Pictures: either the series of the whole run (every so-many-th frame), or the strips that have begun. Not both:
	// the engine takes one picture a frame, and the series holds every strip's frames anyway (the log says where
	// each one begins in it).
	if (VBCharacterCVars::RouteSeries > 0)
	{
		if ((AutoRouteSeriesFrame++ % VBCharacterCVars::RouteSeries) == 0)
		{
			AutoRunShoot(FString::Printf(TEXT("VBAuto_Route%c_%04d"), Letter, AutoRouteSeriesFrame / VBCharacterCVars::RouteSeries + 1));
		}
	}
	else
	{
		for (int32 i = 0; i < AutoRouteStrips.Num(); ++i)
		{
			AutoRunStrip(*AutoRouteStrips[i].Name, true, i, AutoRouteStrips[i].Every, AutoRouteStrips[i].Count);
		}
	}

	AutoRouteLogState();
	if (Move->IsFalling())
	{
		AutoRouteAirTopSpeed = FMath::Max(AutoRouteAirTopSpeed, float(-Move->Velocity.Z));
	}

	AVBRoutePoint* Point = AutoRoute[AutoRouteIndex].Get();
	const FVector Here = GetActorLocation();
	FVector Target = Point->GetActorLocation();
	bool bFallPoint = Point->Action == TEXT("Fall");
	auto Fail = [this, Letter](const FString& Why)
	{
		bAutoRouteFailed = true;
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: QUALITY FAILED: route %c: %s"), Letter, *Why);
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: route done"));
	};

	// A fall the route did not ask for ends the run: he would only run at the same gap again.
	if (FallRecoveries > AutoRouteFalls && !bFallPoint)
	{
		Fail(FString::Printf(TEXT("he fell on the way to point %d (%s) and was put back at a checkpoint"), Point->Order, *Point->Note));
		return;
	}
	if (IsRecoveringFromFall())
	{
		AutoRouteMovedTime = Now;
		return;
	}
	// He hangs: a moment for the picture, then up.
	if (Move->IsHanging())
	{
		AutoRouteMovedTime = Now;
		if (Now - AutoRouteStateTime > 0.35f && !Move->TryClimbUp())
		{
			Fail(FString::Printf(TEXT("he hangs at %s with no room to climb up"), *Here.ToCompactString()));
		}
		return;
	}

	// A point he has reached hands over to the next one in the same frame: the stick is never let go between two
	// points (a frame without it reads as "stick released" and begins a stop).
	for (int32 Guard = 0; Guard < 4; ++Guard)
	{
		const FVector Leg = (Target - AutoRouteFrom).GetSafeNormal2D();
		const bool bReached = bFallPoint ? FallRecoveries > AutoRouteFalls
			: (FVector::Dist2D(Here, Target) < Point->Radius || (!Leg.IsNearlyZero() && FVector::DotProduct(Here - Target, Leg) >= 0.f));
		if (!bReached)
		{
			break;
		}
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: route: point %d at %.2f s, at X %.0f Y %.0f Z %.0f, speed %.0f: %s"),
			Point->Order, Now - AutoRouteBegan, Here.X, Here.Y, Here.Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight(), Move->Velocity.Size2D(), *Point->Note);
		if (!Point->Strip.IsEmpty() && VBCharacterCVars::RouteSeries > 0)
		{
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: route: part %s begins at picture %d of the series (%.2f s)"),
				*Point->Strip, AutoRouteSeriesFrame / VBCharacterCVars::RouteSeries + 1, Now - AutoRouteBegan);
		}
		else if (!Point->Strip.IsEmpty() && AutoRouteStrips.Num() < UE_ARRAY_COUNT(AutoRunStripFrame))
		{
			AutoRouteStrips.Add({ Point->Strip + FString::Chr(Letter), FMath::Max(Point->StripEvery, 1), FMath::Max(Point->StripCount, 1) });
		}
		if (Point->Action == TEXT("Jump"))
		{
			bAutoRoutePressJump = true;
			AutoRouteJumpTime = Now;
		}
		if (Point->Wait > 0.f)
		{
			AutoRouteWaitUntil = Now + Point->Wait;
		}
		AutoRouteFrom = bFallPoint ? Here : Target;
		AutoRouteFalls = FallRecoveries;
		const bool bEnd = Point->Action == TEXT("End");
		++AutoRouteIndex;
		if (bEnd || AutoRouteIndex >= AutoRoute.Num())
		{
			AutoRouteIndex = AutoRoute.Num();
			if (bSprintHeld)
			{
				bSprintHeld = false;
				UpdateWantsToSprint();
			}
			const UVBSaveGame* Save = Chapter ? Chapter->GetSave() : nullptr;
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: route %c: every point reached; %.1f s from the first step to the last point; %d fall(s) put him back; the save holds checkpoint %s (progression %d)"),
				Letter, Now - AutoRouteBegan, FallRecoveries, Save ? *Save->LastCheckpoint.ToString() : TEXT("-"), Save ? Save->Progression : 0);
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: route %c: moves in order: %s"), Letter, *FString::Join(AutoRouteMoves, TEXT(", ")));
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: QUALITY PASSED: route %c ran from its start to its end"), Letter);
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: route done"));
			return;
		}
		Point = AutoRoute[AutoRouteIndex].Get();
		Target = Point->GetActorLocation();
		bFallPoint = Point->Action == TEXT("Fall");
	}

	// Nothing has moved for a long time: the route is stuck.
	if (FVector::Dist(Here, AutoRouteMovedAt) > 50.f || Move->MovementMode == MOVE_Custom)
	{
		AutoRouteMovedAt = Here;
		AutoRouteMovedTime = Now;
	}
	else if (Now - AutoRouteMovedTime > 6.f)
	{
		Fail(FString::Printf(TEXT("he got no further than %s on the way to point %d (%s)"), *Here.ToCompactString(), Point->Order, *Point->Note));
		return;
	}

	if (Now < AutoRouteWaitUntil)
	{
		AutoRouteMovedTime = Now;
		return;   // he stands
	}
	const bool bSprint = Point->Gait == TEXT("Sprint");
	if (bSprintHeld != bSprint)
	{
		bSprintHeld = bSprint;
		UpdateWantsToSprint();
	}
	Move->SetWantsToSlowWalk(Point->Gait == TEXT("Walk"));
	const FVector Dir = (Target - Here).GetSafeNormal2D();
	AddMovementInput(Dir, 1.f);
	// The camera looks where he goes, the way a player keeps it.
	const FRotator Look = FMath::RInterpTo(Controller->GetControlRotation(), FRotator(-10.f, Dir.Rotation().Yaw, 0.f), DeltaSeconds, 2.5f);
	Controller->SetControlRotation(Look);

	// Stopped by something he can climb: the jump key.
	const bool bStopped = Move->IsMovingOnGround() && Move->Velocity.Size2D() < 60.f;
	AutoRouteBlockedFor = bStopped ? AutoRouteBlockedFor + DeltaSeconds : 0.f;
	if (AutoRouteBlockedFor > 0.3f && Now - AutoRouteJumpTime > 0.6f)
	{
		FHitResult Hit;
		const FCollisionQueryParams Params(SCENE_QUERY_STAT(VBAutoRouteAhead), false, this);
		const FVector Start = Here - FVector(0.f, 0.f, 40.f);
		if (GetWorld()->LineTraceSingleByChannel(Hit, Start, Start + Dir * 110.f, ECC_Visibility, Params))
		{
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: route: stopped by something %.0f cm ahead at X %.0f Y %.0f: the jump key"), Hit.Distance, Here.X, Here.Y);
			Input_JumpStarted(FInputActionValue());
			bAutoRouteReleaseJump = true;
			AutoRouteJumpTime = Now;
			AutoRouteBlockedFor = 0.f;
		}
	}
}

void AVBCharacter::TickAutoSprintTest()
{
	// Timeline (seconds after world time 2.5, once loading hitches are over):
	// 0 jog -> 2.0 hold sprint -> 4.5 release (jog) -> 6.0 let go of the stick (stop) -> 8.0 done.
	// Each phase change also logs how far the free hand lies on the put-away sword (0 = arm swings free, 1 = on
	// the scabbard): it must be off while he runs and back once he stands. And how far the sword's ribbon leans
	// away from hanging straight down: it must trail while he runs and hang again once he stands. And how far the
	// free ends of the coat's tails are from where they hang at rest (-1: the look has no swinging part), and
	// how far above it: far while he runs, back near nothing once he stands. Tails that trail lift a hand or two;
	// tails that lift much more than that ride up on his legs.
	// Pictures: the sprint from behind, then from the side (where trailing tails show), then the jog from behind
	// and to one side, then the stop from almost straight behind (further along, the gym's blocks stand between a
	// side camera and him; the lane behind him is clear, he just ran along it).
	static const TCHAR* PhaseNames[] = { TEXT("jog"), TEXT("sprint"), TEXT("release"), TEXT("stop"), TEXT("done") };
	const float T = AutoRunTime() - 2.5f;
	if (T < 0.f)
	{
		return;
	}
	const int32 Phase = T < 2.f ? 0 : T < 4.5f ? 1 : T < 6.f ? 2 : T < 8.f ? 3 : 4;
	if (Phase != AutoSprintPhase)
	{
		AutoSprintPhase = Phase;
		const UVBAnimInstance* Anim = Cast<UVBAnimInstance>(GetMesh()->GetAnimInstance());
		const AVBWeapon* Sword = WeaponComponent->GetWeapon();
		UVBSwingingMeshComponent* Coat = nullptr;
		for (int32 Index = 0; Index < LookComponents.Num() && !Coat; ++Index)
		{
			Coat = Cast<UVBSwingingMeshComponent>(LookComponents[Index]);
		}
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: sprint test phase %s (speed %.0f, hand on the scabbard %.2f, ribbon leans %.0f degrees, coat tails %.0f cm from rest and %.0f cm up)"), PhaseNames[Phase],
			GetVBMovement()->Velocity.Size2D(), Anim ? Anim->GetWeaponRestAlpha() : -1.f, Sword ? Sword->GetRibbonLean() : -1.f,
			Coat ? Coat->GetSwingAtEnds() : -1.f, Coat ? Coat->GetLiftAtEnds() : 0.f);
		// The phase that just ended: how close the coat came to the scabbard in it (negative: that far inside it).
		if (Coat && Coat->GetNumCarriedBlockers() > 0)
		{
			const float Least = Coat->TakeLeastCarriedRoom();
			const int32 Crossings = Coat->TakeCarriedCrossings();
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: coat and scabbard before phase %s: least room %.1f cm, brought back from past it %d time(s)"),
				PhaseNames[Phase], Least, Crossings);
		}
		bSprintHeld = Phase == 1;
		UpdateWantsToSprint();
	}
	{
		// Each foot's planted phases, the steady stretches apart from the changes of speed before them.
		static const float CutTimes[] = { 0.8f, 2.f, 2.8f, 4.5f, 5.3f, 6.f, 8.f };
		static const TCHAR* CutNames[] = { TEXT("getting up to a jog"), TEXT("the jog"), TEXT("getting up to the sprint"), TEXT("the sprint"),
			TEXT("coming down to a jog"), TEXT("the jog after the sprint"), TEXT("stopping") };
		if (AutoFootCut < UE_ARRAY_COUNT(CutTimes) && T >= CutTimes[AutoFootCut])
		{
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: feet, %s: %s"), CutNames[AutoFootCut], *TakeFootContacts());
			++AutoFootCut;
		}
	}
	if (Phase <= 2)
	{
		// Run along +X on the open lane at Y = +200 (clear of the course and the practice blocks).
		const float SteerY = FMath::Clamp((200.f - GetActorLocation().Y) / 150.f, -1.f, 1.f);
		AddMovementInput(FVector(1.f, SteerY, 0.f).GetSafeNormal(), 1.f);
	}
	if (Phase == 1 && T > 3.4f)
	{
		AutoRunScreenshot(TEXT("Sprint"), 128);
	}
	if (T > 3.5f && Phase <= 3)
	{
		// From the side, a second after the last picture (taking one stalls the game for a moment, and the tails
		// need that second to trail again). The boom must not pull in for the gym's blocks beside the lane.
		CameraBoom->bDoCollisionTest = false;
		// Nearer for the two strips of frames in a row (the sprint from his left side, where the scabbard hangs;
		// the jog from behind his left shoulder), from a moment before each begins.
		const bool bNear = (Phase == 1 && T > 3.7f && AutoRunStripFrame[0] <= AutoRunStripFrames)
			|| (Phase == 2 && T > 5.1f && AutoRunStripFrame[1] <= AutoRunStripFrames);
		AutoRunView((AutoRunShotsTaken & 256) != 0 ? 12.f : (AutoRunShotsTaken & 4096) != 0 ? 35.f : 90.f, bNear ? 330.f : 520.f, 0.f);
	}
	AutoRunStrip(TEXT("SprintStrip"), Phase == 1 && T > 3.9f, 0);
	AutoRunStrip(TEXT("JogStrip"), Phase == 2 && T > 5.3f, 1);
	if (Phase == 1 && T > 4.4f)
	{
		AutoRunScreenshot(TEXT("SprintSide"), 4096);
	}
	if (Phase == 2 && T > 5.8f)
	{
		AutoRunScreenshot(TEXT("Jog"), 256);
	}
	if (Phase == 3 && T > 7.6f)
	{
		AutoRunScreenshot(TEXT("Stop"), 2048);
	}
}

void AVBCharacter::TickAutoGaitTest()
{
	// Steady walking, jogging and sprinting in a straight line, long enough to count many planted phases of each
	// foot (the sprint test's stretches are short). Made for the look room: a bare floor of 80 m by 80 m with the
	// start at its middle. Seconds after pilot time 2.5:
	// 0 walk along -X -> 4.2 turn round and jog along +X -> 9.2 let go (stop) -> 9.8 jog back along -X
	// -> 10.4 hold sprint -> 14.4 let go -> 15.8 done.
	// Three strips of frames in a row (the walk, the jog and the sprint) from a near camera at his side.
	const float T = AutoRunTime() - 2.5f;
	if (T < 0.f)
	{
		return;
	}
	if (!bAutoGaitLane)
	{
		bAutoGaitLane = true;
		AutoGaitLaneY = GetActorLocation().Y;
	}
	static const float CutTimes[] = { 0.8f, 4.2f, 5.2f, 9.2f, 10.4f, 11.3f, 14.4f, 15.6f };
	static const TCHAR* CutNames[] = { TEXT("getting up to a walk"), TEXT("the walk"), TEXT("turning round and getting up to a jog"), TEXT("the jog"),
		TEXT("stopping, turning round and starting again"), TEXT("getting up to the sprint"), TEXT("the sprint"), TEXT("stopping from the sprint") };
	if (AutoFootCut < UE_ARRAY_COUNT(CutTimes) && T >= CutTimes[AutoFootCut])
	{
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: feet, %s (he moves at %.0f cm/s): %s"), CutNames[AutoFootCut], GetVBMovement()->Velocity.Size2D(), *TakeFootContacts());
		// The same stretch: how close the coat's tails came to the scabbard (negative: that far inside it).
		UVBSwingingMeshComponent* Coat = nullptr;
		for (int32 Index = 0; Index < LookComponents.Num() && !Coat; ++Index)
		{
			Coat = Cast<UVBSwingingMeshComponent>(LookComponents[Index]);
		}
		if (Coat)
		{
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: coat, %s: tails %.0f cm from rest and %.0f cm up; %d scabbard blocker(s), least room %.1f cm, brought back from past it %d time(s)"),
				CutNames[AutoFootCut], Coat->GetSwingAtEnds(), Coat->GetLiftAtEnds(), Coat->GetNumCarriedBlockers(),
				Coat->GetNumCarriedBlockers() > 0 ? Coat->TakeLeastCarriedRoom() : 0.f, Coat->GetNumCarriedBlockers() > 0 ? Coat->TakeCarriedCrossings() : 0);
		}
		++AutoFootCut;
	}
	const bool bWalk = T < 4.2f;
	const bool bSprint = T >= 10.4f && T < 14.4f;
	const bool bGo = T < 9.2f || (T >= 9.8f && T < 14.4f);
	const float Along = T < 4.2f ? -1.f : (T < 9.5f ? 1.f : -1.f);
	GetVBMovement()->SetWantsToSlowWalk(bWalk);
	if (bSprintHeld != bSprint)
	{
		bSprintHeld = bSprint;
		UpdateWantsToSprint();
	}
	if (bGo)
	{
		// Straight along the line he started on: a curve would itself move the planted foot.
		const float SteerY = FMath::Clamp((AutoGaitLaneY - GetActorLocation().Y) / 300.f, -1.f, 1.f);
		AddMovementInput(FVector(Along, SteerY * 0.2f, 0.f).GetSafeNormal(), 1.f);
	}
	// Every frame of 0.8 s of the steady jog goes into the log (FootTrace: ...), to see how a planted foot moves.
	bAutoFootTrace = T > 5.6f && T < 6.4f;
	// From the side and near, hips to floor, so the feet on the ground can be read off the strips. The camera
	// keeps its side of the lane when he turns round.
	CameraBoom->bDoCollisionTest = false;
	AutoRunView(-90.f - GetActorRotation().Yaw, 300.f, -45.f);
	// The strips come at the end of each stretch: saving a picture makes a frame long, and long frames are no
	// steps to measure a foot over, so the second before each strip is what the feet are measured in.
	AutoRunStrip(TEXT("GaitWalk"), T > 3.2f && T < 4.2f, 0);
	AutoRunStrip(TEXT("GaitJog"), T > 8.2f && T < 9.2f, 1);
	AutoRunStrip(TEXT("GaitSprint"), T > 13.4f && T < 14.4f, 2);
	if (T >= 15.8f && AutoSprintPhase != 99)
	{
		AutoSprintPhase = 99;
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: gait test done"));
	}
}

void AVBCharacter::TickAutoTransitionTest()
{
	// The changes of movement, one after the other, on the look room's bare floor (80 m by 80 m, start at its
	// middle; he goes back and forth along X). Seconds after pilot time 2.5:
	//  0.5 sprint from a stand        2.6 let go (the sprint's stop)
	//  4.6 jog                        6.8 let go (the jog's stop)
	//  8.8 jog, 9.8 jump              11.4 let go
	// 13.0 jump on the spot
	// 15.0 jog, 15.8 lifted 4.5 m into the air while jogging (a long fall with speed: the roll), 18.2 let go
	// 20.0 lifted 4.5 m on the spot (a hard landing without speed)
	// Then the turns on the run:
	// 22.6 jog straight ahead from a stand (-X)    24.4 the stick swings back (+X): the turn back at a jog
	// 26.4 the stick swings 90 degrees (+Y)         28.0 let go
	// 29.8 sprint toward -X, 90 degrees off the way he faces (a start that turns first)
	// 31.6 the stick swings back (+X): the turn back at a sprint                  33.8 let go
	// 35.6 done.
	// The starts at 4.6, 8.8 and 15.0 point the opposite way to the one he faces: starts that turn back first.
	// Measured: each foot while it is down (how far it goes over the ground: stops and starts are where feet
	// slide), and twenty times a second during each change which clip plays, where his hips and feet are.
	// Pictures: a strip of eight for each change, from his side.
	const float T = AutoRunTime() - 2.5f;
	CameraBoom->bDoCollisionTest = false;
	AutoRunView(-90.f - GetActorRotation().Yaw, 430.f, -15.f);
	if (T < 0.f)
	{
		// The first picture of a run stalls the game for a second or two (found 2026-12-25: the stall fell on the
		// first step of the sprint start, and the start was over before the test saw it). So one picture is taken
		// and thrown away while he still stands.
		if (T > -1.2f)
		{
			AutoRunScreenshot(TEXT("TransWarmUp"), 1);
		}
		return;
	}
	if (!bAutoGaitLane)
	{
		bAutoGaitLane = true;
		AutoGaitLaneY = GetActorLocation().Y;
	}
	UVBCharacterMovementComponent* Move = GetVBMovement();
	static const float CutTimes[] = { 1.7f, 2.6f, 4.4f, 5.6f, 6.8f, 8.6f, 22.5f, 24.0f, 24.4f, 26.0f, 26.4f, 27.6f, 28.0f, 29.7f, 31.2f, 31.6f, 33.4f, 33.8f, 35.5f };
	static const TCHAR* CutNames[] = { TEXT("starting into the sprint from a stand"), TEXT("the sprint"), TEXT("stopping from the sprint"),
		TEXT("getting up to a jog"), TEXT("the jog"), TEXT("stopping from the jog"),
		TEXT("the jumps and falls (not a stride test)"), TEXT("starting into a jog straight ahead"), TEXT("the jog before the turn back"),
		TEXT("turning back at a jog"), TEXT("the jog before the 90 degree turn"), TEXT("turning 90 degrees at a jog"), TEXT("the jog after it"),
		TEXT("stopping from that jog"), TEXT("starting into a sprint with a 90 degree turn"), TEXT("the sprint before the turn back"),
		TEXT("turning back at a sprint"), TEXT("the sprint after it"), TEXT("stopping from that sprint") };
	if (AutoFootCut < UE_ARRAY_COUNT(CutTimes) && T >= CutTimes[AutoFootCut])
	{
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: feet, %s (he moves at %.0f cm/s): %s"), CutNames[AutoFootCut], Move->Velocity.Size2D(), *TakeFootContacts());
		++AutoFootCut;
	}
	const bool bSprint = T < 2.6f || (T >= 29.8f && T < 33.8f);
	const bool bGo = (T >= 0.5f && T < 2.6f) || (T >= 4.6f && T < 6.8f) || (T >= 8.8f && T < 11.4f) || (T >= 15.f && T < 18.2f)
		|| (T >= 22.6f && T < 28.f) || (T >= 29.8f && T < 33.8f);
	const float Along = T < 4.6f ? 1.f : (T < 8.8f ? -1.f : (T < 15.f ? 1.f : -1.f));
	if (bSprintHeld != bSprint)
	{
		bSprintHeld = bSprint;
		UpdateWantsToSprint();
	}
	if (bGo && T < 22.6f)
	{
		const float SteerY = FMath::Clamp((AutoGaitLaneY - GetActorLocation().Y) / 300.f, -1.f, 1.f);
		AddMovementInput(FVector(Along, SteerY * 0.2f, 0.f).GetSafeNormal(), 1.f);
	}
	else if (bGo)
	{
		// The turns: the stick points exactly along an axis and swings in one frame, as a thumb does.
		const FVector Stick = T < 24.4f ? FVector(-1.f, 0.f, 0.f) : T < 26.4f ? FVector(1.f, 0.f, 0.f) : T < 28.f ? FVector(0.f, 1.f, 0.f)
			: T < 31.6f ? FVector(-1.f, 0.f, 0.f) : FVector(1.f, 0.f, 0.f);
		AddMovementInput(Stick, 1.f);
	}
	static const float StepTimes[] = { 9.8f, 13.f, 15.8f, 20.f };
	static const TCHAR* StepNames[] = { TEXT("jump from the jog"), TEXT("jump on the spot"), TEXT("lifted 4.5 m while jogging"), TEXT("lifted 4.5 m on the spot") };
	if (AutoTransitionStep < UE_ARRAY_COUNT(StepTimes) && T >= StepTimes[AutoTransitionStep])
	{
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: %s (ground speed %.0f)"), StepNames[AutoTransitionStep], Move->Velocity.Size2D());
		if (AutoTransitionStep < 2)
		{
			Input_JumpStarted(FInputActionValue());
		}
		else
		{
			SetActorLocation(GetActorLocation() + FVector(0.f, 0.f, 450.f), false, nullptr, ETeleportType::TeleportPhysics);
			Move->SetMovementMode(MOVE_Falling);
		}
		++AutoTransitionStep;
	}
	const bool bTrace = (T > 0.4f && T < 1.9f) || (T > 2.5f && T < 4.2f) || (T > 4.5f && T < 5.7f) || (T > 6.7f && T < 8.4f) || (T > 9.7f && T < 11.2f)
		|| (T > 12.9f && T < 14.8f) || (T > 15.7f && T < 18.6f) || (T > 19.9f && T < 21.8f)
		|| (T > 22.5f && T < 23.8f) || (T > 24.3f && T < 26.f) || (T > 26.3f && T < 27.6f) || (T > 29.7f && T < 31.2f) || (T > 31.5f && T < 33.4f);
	if (bTrace && T - AutoTransitionTraceTime >= 0.05f)
	{
		AutoTransitionTraceTime = T;
		const float FloorZ = GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		const FVector Left = GetMesh()->GetBoneLocation(TEXT("ball_l"));
		const FVector Right = GetMesh()->GetBoneLocation(TEXT("ball_r"));
		const FVector Hips = GetMesh()->GetBoneLocation(TEXT("pelvis"));
		UE_LOG(LogVaultborn, Display, TEXT("Trans: t %.2f, %s, speed %.0f up %.0f, facing %.0f, at %.0f %.0f; above his capsule's bottom: hips %.0f, left foot %.0f, right foot %.0f; left foot %.0f ahead of the right; hips %.0f ahead of his capsule"),
			T, LocomotionClips ? *LocomotionClips->Describe() : TEXT("-"), Move->Velocity.Size2D(), Move->Velocity.Z, GetActorRotation().Yaw, GetActorLocation().X, GetActorLocation().Y,
			Hips.Z - FloorZ, Left.Z - FloorZ, Right.Z - FloorZ,
			FVector::DotProduct(Left - Right, GetActorForwardVector()),
			FVector::DotProduct(Hips - GetActorLocation(), GetActorForwardVector()));
	}
	AutoRunStrip(TEXT("TransSprintStart"), T >= 0.45f, 0, 3);
	AutoRunStrip(TEXT("TransSprintStop"), T >= 2.55f, 1, 3);
	AutoRunStrip(TEXT("TransJogStart"), T >= 4.55f, 7, 3);
	AutoRunStrip(TEXT("TransJogStop"), T >= 6.75f, 2, 3);
	AutoRunStrip(TEXT("TransJump"), T >= 9.75f, 3, 3);
	AutoRunStrip(TEXT("TransStandJump"), T >= 12.95f, 4, 3);
	AutoRunStrip(TEXT("TransRoll"), T >= 16.4f, 5, 5);
	AutoRunStrip(TEXT("TransHardLanding"), T >= 20.6f, 6, 3);
	AutoRunStrip(TEXT("TransJogStartAhead"), T >= 22.55f, 8, 3);
	AutoRunStrip(TEXT("TransJogTurnBack"), T >= 24.35f, 9, 4);
	AutoRunStrip(TEXT("TransJogTurn90"), T >= 26.35f, 10, 3);
	AutoRunStrip(TEXT("TransSprintStart90"), T >= 29.75f, 11, 3);
	AutoRunStrip(TEXT("TransSprintTurnBack"), T >= 31.55f, 12, 5);
	if (T >= 35.6f && AutoSprintPhase != 99)
	{
		AutoSprintPhase = 99;
		if (LocomotionClips)
		{
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: clips started: stop %d, start %d, turn %d, jump %d, fall %d, landing %d, landing roll %d"),
				LocomotionClips->GetStarted(EVBLocomotionClip::Stop), LocomotionClips->GetStarted(EVBLocomotionClip::SprintStart),
				LocomotionClips->GetStarted(EVBLocomotionClip::Turn),
				LocomotionClips->GetStarted(EVBLocomotionClip::Jump), LocomotionClips->GetStarted(EVBLocomotionClip::Fall),
				LocomotionClips->GetStarted(EVBLocomotionClip::Land), LocomotionClips->GetStarted(EVBLocomotionClip::Roll));
		}
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: transition test done"));
	}
}

namespace
{
	/** One case of the locomotion test (mode 16). The stick's directions are the world's: he starts facing +X, so -Y is his left. */
	struct FVBLocomotionCase
	{
		const TCHAR* Name;
		int32 Kind;            // 0 a start from a stand, 1 a turn on the run, 2 braking, 3 Shift pressed and let go, 4 a steady gait
		int32 RunUpGait;       // 0 none (from a stand), 1 walk, 2 jog, 3 sprint: how he runs up along +X
		float RunUpSeconds;
		FVector2D Stick;       // during the change; zero: let go
		int32 Gait;            // during the change: 1 walk, 2 jog, 3 sprint
		float Seconds;         // how long the change is measured
		float AnswerLimit;     // seconds within which the change must have happened (0: not judged)
		int32 PictureEvery;    // a picture every so many 1/30 s
		float TravelMost = 0.f;   // turns and braking: cm he may still go the old way after the change, at most (0: not judged)
		float TravelLeast = 0.f;  // ... and at least (0: not judged). Under it the change is harder than asked for.
		float AnswerLeast = 0.f;  // seconds the change must take at least (0: not judged)
	};

	// The limits. Drift and steady sliding are the brief's ("Locomotion second pass", 2026-12-25); the others are
	// this test's own reading of "no snapping", "no separation from the capsule" and "responsive controls".
	// Since 2026-12-26 (the Stage 01 brief, section 13) how far he still goes the old way is judged too. Three of
	// those figures are the brief's own targets, given as ranges, and both ends count: a sprint's quarter turn
	// 150 to 220 cm, a sprint's stop 80 to 120 cm, a sprint's turn back done in 0.6 to 0.8 s. The jog's figures are
	// this test's own, scaled from them by the speeds (600 against 850 cm/s).
	constexpr float CaseDriftLimitCm = 5.f;         // a planted foot, from where it came down to where it lifted
	constexpr float CaseSlideLimitPercent = 3.f;    // steady gaits: sliding per foot, of the ground covered meanwhile
	constexpr float CaseHipsSpeedLimit = 450.f;     // cm/s, the hips against the capsule (a pose that pops moves them 600 and more)
	constexpr float CaseHipsReachLimit = 60.f;      // cm, the hips from the capsule's axis (a lean is 30)

	const FVBLocomotionCase LocomotionCases[] = {
		{ TEXT("straight jog start"),              0, 0, 0.f,  FVector2D(1., 0.),  2, 1.6f, 0.8f, 3 },
		{ TEXT("straight sprint start"),           0, 0, 0.f,  FVector2D(1., 0.),  3, 1.8f, 1.2f, 3 },
		{ TEXT("jog start, 90 degrees left"),      0, 0, 0.f,  FVector2D(0., -1.), 2, 1.8f, 1.1f, 4 },
		{ TEXT("jog start, 90 degrees right"),     0, 0, 0.f,  FVector2D(0., 1.),  2, 1.8f, 1.1f, 4 },
		{ TEXT("jog start, 180 degrees"),          0, 0, 0.f,  FVector2D(-1., 0.), 2, 2.0f, 1.3f, 4 },
		{ TEXT("sprint start, 180 degrees"),       0, 0, 0.f,  FVector2D(-1., 0.), 3, 2.2f, 1.6f, 4 },
		{ TEXT("jog, turn back (180 degrees)"),    1, 2, 1.6f, FVector2D(-1., 0.), 2, 2.2f, 0.8f, 5, 135.f },
		{ TEXT("jog, turn 90 degrees left"),       1, 2, 1.6f, FVector2D(0., -1.), 2, 1.8f, 0.8f, 4, 155.f },
		{ TEXT("jog, turn 90 degrees right"),      1, 2, 1.6f, FVector2D(0., 1.),  2, 1.8f, 0.8f, 4, 155.f },
		{ TEXT("sprint, turn back (180 degrees)"), 1, 3, 2.0f, FVector2D(-1., 0.), 3, 2.6f, 0.8f, 6, 190.f, 0.f, 0.6f },
		{ TEXT("sprint, turn 90 degrees left"),    1, 3, 2.0f, FVector2D(0., -1.), 3, 2.0f, 1.0f, 4, 220.f, 150.f },
		{ TEXT("sprint, turn 90 degrees right"),   1, 3, 2.0f, FVector2D(0., 1.),  3, 2.0f, 1.0f, 4, 220.f, 150.f },
		{ TEXT("jog braking"),                     2, 2, 1.6f, FVector2D(0., 0.),  2, 1.8f, 0.8f, 3, 85.f },
		{ TEXT("sprint braking"),                  2, 3, 2.0f, FVector2D(0., 0.),  2, 2.0f, 0.9f, 3, 120.f, 80.f },
		{ TEXT("Shift pressed and let go three times at a jog"), 3, 2, 1.6f, FVector2D(1., 0.), 2, 2.4f, 0.f, 9 },
		{ TEXT("steady walk"),                     4, 1, 1.4f, FVector2D(1., 0.),  1, 3.2f, 0.f, 3 },
		{ TEXT("steady jog"),                      4, 2, 1.6f, FVector2D(1., 0.),  2, 2.8f, 0.f, 2 },
		{ TEXT("steady sprint"),                   4, 3, 2.2f, FVector2D(1., 0.),  3, 2.8f, 0.f, 2 },
		// Stick angles no recording was made for (2026-12-26): the recording nearest to the angle is played and its
		// turn is stretched or cut to where the stick points. Limits as for the quarter turns of the same gait.
		{ TEXT("sprint, turn 135 degrees left"),   1, 3, 2.0f, FVector2D(-0.7071, -0.7071), 3, 2.2f, 1.0f, 5, 220.f },
		{ TEXT("jog, turn 135 degrees right"),     1, 2, 1.6f, FVector2D(-0.7071, 0.7071),  2, 2.0f, 0.8f, 4, 155.f },
	};
}

void AVBCharacter::BeginAutoCaseChange()
{
	TakeFootFigures();   // what the feet did before the change does not belong to it
	bAutoFootTrace = VBCharacterCVars::CaseTrace != 0;
	if (bAutoFootTrace)
	{
		UE_LOG(LogVaultborn, Display, TEXT("FootTrace: case %d begins at t %.3f"), AutoCase + 1, GetWorldTime());
	}
	if (UVBAnimInstance* Anim = Cast<UVBAnimInstance>(GetMesh()->GetAnimInstance()))
	{
		Anim->TakeFootLockFigures();
	}
	AutoCaseChangeAt = GetActorLocation();
	AutoCaseAnswer = -1.f;
	AutoCaseGround = 0.f;
	AutoCaseHipsFastest = 0.f;
	AutoCaseHipsFurthest = 0.f;
	bAutoCaseHipsBefore = false;
	if (LocomotionClips)
	{
		AutoCaseClips[0] = LocomotionClips->GetStarted(EVBLocomotionClip::SprintStart);
		AutoCaseClips[1] = LocomotionClips->GetStarted(EVBLocomotionClip::Turn);
		AutoCaseClips[2] = LocomotionClips->GetStarted(EVBLocomotionClip::Stop);
	}
}

void AVBCharacter::TickAutoLocomotionCases()
{
	const float Now = AutoRunTime();
	if (Now < 3.f)
	{
		return;
	}
	UVBCharacterMovementComponent* Move = GetVBMovement();
	// A fixed camera direction, from his front left and a little above, so turns to either side stay readable.
	CameraBoom->bDoCollisionTest = false;
	CameraBoom->TargetArmLength = 560.f;
	CameraBoom->SocketOffset = FVector::ZeroVector;
	CameraBoom->TargetOffset = FVector(0.f, 0.f, -10.f);
	FollowCamera->SetFieldOfView(40.f);
	Controller->SetControlRotation(FRotator(-14.f, -120.f, 0.f));

	const int32 FirstCase = FMath::Clamp(VBCharacterCVars::CaseFirst - 1, 0, int32(UE_ARRAY_COUNT(LocomotionCases)) - 1);
	if (AutoCase < 0)
	{
		AutoCase = FirstCase;
		AutoCasePhase = 0;
		AutoCasePhaseTime = Now;
		AutoCaseHome = GetActorLocation();
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: locomotion cases: %d cases; limits: a planted foot drifts under %.0f cm, steady sliding under %.0f %% per foot, hips under %.0f cm/s against the capsule and within %.0f cm of it, and each change within its own time"),
			int32(UE_ARRAY_COUNT(LocomotionCases)) - FirstCase, CaseDriftLimitCm, CaseSlideLimitPercent, CaseHipsSpeedLimit, CaseHipsReachLimit);
	}
	const int32 Count = UE_ARRAY_COUNT(LocomotionCases);
	if (AutoCase >= Count)
	{
		if (AutoSprintPhase != 99)
		{
			AutoSprintPhase = 99;
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: locomotion cases: %d of %d within their limits"), AutoCasesWithin, Count - FirstCase);
			if (AutoCaseOver.Num() == 0)
			{
				UE_LOG(LogVaultborn, Display, TEXT("AutoRun: QUALITY PASSED: every case within its limits"));
			}
			else
			{
				UE_LOG(LogVaultborn, Display, TEXT("AutoRun: QUALITY FAILED: %d of %d cases over their limits: %s"), AutoCaseOver.Num(), Count - FirstCase, *FString::Join(AutoCaseOver, TEXT("; ")));
			}
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: locomotion cases done"));
		}
		return;
	}
	const FVBLocomotionCase& Case = LocomotionCases[AutoCase];
	const float Since = Now - AutoCasePhaseTime;
	auto SetGait = [this, Move](int32 Gait)
	{
		Move->SetWantsToSlowWalk(Gait == 1);
		const bool bSprint = Gait == 3;
		if (bSprintHeld != bSprint)
		{
			bSprintHeld = bSprint;
			UpdateWantsToSprint();
		}
	};

	if (AutoCasePhase == 0)
	{
		// Every case from the same stand: the same place, facing +X, at rest.
		if (!bAutoCasePlaced)
		{
			bAutoCasePlaced = true;
			SetGait(2);
			Move->StopMovementImmediately();
			SetActorLocationAndRotation(AutoCaseHome, FRotator::ZeroRotator, false, nullptr, ETeleportType::TeleportPhysics);
		}
		if (Since >= 1.4f)
		{
			AutoCasePhase = Case.RunUpGait > 0 ? 1 : 2;
			AutoCasePhaseTime = Now;
			if (AutoCasePhase == 2)
			{
				BeginAutoCaseChange();
			}
		}
		return;
	}
	if (AutoCasePhase == 1)
	{
		SetGait(Case.RunUpGait);
		AddMovementInput(FVector::ForwardVector, 1.f);
		if (Since >= Case.RunUpSeconds)
		{
			AutoCasePhase = 2;
			AutoCasePhaseTime = Now;
			BeginAutoCaseChange();
		}
		return;
	}

	// The change.
	const FVector Stick(Case.Stick.X, Case.Stick.Y, 0.);
	int32 Gait = Case.Gait;
	if (Case.Kind == 3)
	{
		Gait = (FMath::FloorToInt32(Since / 0.4f) % 2 == 0) ? 3 : 2;   // Shift: 0.4 s down, 0.4 s up
	}
	SetGait(Gait);
	if (!Stick.IsNearlyZero())
	{
		AddMovementInput(Stick, 1.f);
	}
	const FVector Velocity = Move->Velocity;
	const float Wanted = Move->GetWantedGroundSpeed();
	if (AutoCaseAnswer < 0.f)
	{
		const bool bThere = Case.Kind == 0 ? (Velocity.Size2D() >= 0.9f * Wanted && FVector::DotProduct(Velocity.GetSafeNormal2D(), Stick) > 0.94f)
			: Case.Kind == 1 ? FVector::DotProduct(Velocity, Stick) >= 0.8f * Wanted
			: Case.Kind == 2 ? Velocity.Size2D() < 10.f
			: false;
		if (bThere)
		{
			AutoCaseAnswer = Since;
		}
	}
	AutoCaseGround = FMath::Max(AutoCaseGround, float(GetActorLocation().X - AutoCaseChangeAt.X));
	{
		// The hips as the capsule sees them: the mesh hangs rigidly in the capsule, so this is free of his travel.
		const FVector Hips = GetMesh()->GetBoneLocation(TEXT("pelvis"), EBoneSpaces::ComponentSpace);
		const float Step = GetWorld()->GetDeltaSeconds();
		if (bAutoCaseHipsBefore && Step > 0.f)
		{
			AutoCaseHipsFastest = FMath::Max(AutoCaseHipsFastest, float(FVector::Dist(Hips, AutoCaseHipsBefore)) / Step);
			if (bAutoFootTrace)
			{
				UE_LOG(LogVaultborn, Display, TEXT("HipsTrace: t %.3f hips %.1f %.1f %.1f moved at %.0f cm/s | %s"), Now, Hips.X, Hips.Y, Hips.Z,
					float(FVector::Dist(Hips, AutoCaseHipsBefore)) / Step, LocomotionClips ? *LocomotionClips->Describe() : TEXT(""));
			}
		}
		AutoCaseHipsFurthest = FMath::Max(AutoCaseHipsFurthest, float(Hips.Size2D()));
		AutoCaseHipsBefore = Hips;
		bAutoCaseHipsBefore = true;
	}
	AutoRunStrip(*FString::Printf(TEXT("Case%02d"), AutoCase + 1), true, AutoCase, Case.PictureEvery);

	if (Since < Case.Seconds)
	{
		return;
	}
	// Judged.
	const FFootFigures Feet = TakeFootFigures();
	TArray<FString> Over;
	FString Text;
	if (Case.Kind == 4)
	{
		Text = FString::Printf(TEXT("sliding left %.1f %% (%d strides), right %.1f %% (%d strides)"), Feet.SlidePercent[0], Feet.Strides[0], Feet.SlidePercent[1], Feet.Strides[1]);
		for (int32 i = 0; i < 2; ++i)
		{
			if (Feet.Strides[i] < 3)
			{
				Over.Add(FString::Printf(TEXT("%s foot not measured (%d strides)"), i == 0 ? TEXT("left") : TEXT("right"), Feet.Strides[i]));
			}
			else if (Feet.SlidePercent[i] >= CaseSlideLimitPercent)
			{
				Over.Add(FString::Printf(TEXT("%s foot slides %.1f %%"), i == 0 ? TEXT("left") : TEXT("right"), Feet.SlidePercent[i]));
			}
		}
	}
	else
	{
		Text = FString::Printf(TEXT("worst planted contact: left drifted %.1f cm (went %.1f), right drifted %.1f cm (went %.1f), %d + %d contacts"),
			Feet.WorstDriftCm[0], Feet.WorstWayCm[0], Feet.WorstDriftCm[1], Feet.WorstWayCm[1], Feet.Contacts[0], Feet.Contacts[1]);
		if (Feet.Contacts[0] + Feet.Contacts[1] == 0)
		{
			Over.Add(TEXT("no planted contact measured"));
		}
		for (int32 i = 0; i < 2; ++i)
		{
			if (Feet.WorstDriftCm[i] >= CaseDriftLimitCm)
			{
				Over.Add(FString::Printf(TEXT("%s foot drifts %.1f cm"), i == 0 ? TEXT("left") : TEXT("right"), Feet.WorstDriftCm[i]));
			}
		}
	}
	Text += FString::Printf(TEXT("; hips at most %.0f cm/s against the capsule and %.0f cm from it"), AutoCaseHipsFastest, AutoCaseHipsFurthest);
	if (AutoCaseHipsFastest >= CaseHipsSpeedLimit)
	{
		Over.Add(FString::Printf(TEXT("hips jump at %.0f cm/s"), AutoCaseHipsFastest));
	}
	if (AutoCaseHipsFurthest >= CaseHipsReachLimit)
	{
		Over.Add(FString::Printf(TEXT("hips %.0f cm from the capsule"), AutoCaseHipsFurthest));
	}
	if (Case.AnswerLimit > 0.f)
	{
		const FString Allowed = Case.AnswerLeast > 0.f ? FString::Printf(TEXT("asked: %.1f to %.1f"), Case.AnswerLeast, Case.AnswerLimit) : FString::Printf(TEXT("limit %.1f"), Case.AnswerLimit);
		Text += AutoCaseAnswer >= 0.f ? FString::Printf(TEXT("; done after %.2f s (%s)"), AutoCaseAnswer, *Allowed) : FString(TEXT("; never done within the case"));
		if (AutoCaseAnswer < 0.f || AutoCaseAnswer > Case.AnswerLimit)
		{
			Over.Add(AutoCaseAnswer < 0.f ? FString(TEXT("the change never happened")) : FString::Printf(TEXT("takes %.2f s"), AutoCaseAnswer));
		}
		else if (AutoCaseAnswer < Case.AnswerLeast)
		{
			Over.Add(FString::Printf(TEXT("done in %.2f s, sooner than asked"), AutoCaseAnswer));
		}
	}
	if (Case.Kind == 1 || Case.Kind == 2)
	{
		Text += FString::Printf(TEXT("; %.0f cm more the old way"), AutoCaseGround);
		if (Case.TravelMost > 0.f)
		{
			Text += Case.TravelLeast > 0.f ? FString::Printf(TEXT(" (asked: %.0f to %.0f)"), Case.TravelLeast, Case.TravelMost) : FString::Printf(TEXT(" (limit %.0f)"), Case.TravelMost);
			if (AutoCaseGround > Case.TravelMost)
			{
				Over.Add(FString::Printf(TEXT("runs on %.0f cm"), AutoCaseGround));
			}
			else if (AutoCaseGround < Case.TravelLeast)
			{
				Over.Add(FString::Printf(TEXT("runs on only %.0f cm, shorter than asked"), AutoCaseGround));
			}
		}
	}
	if (UVBAnimInstance* Anim = Cast<UVBAnimInstance>(GetMesh()->GetAnimInstance()))
	{
		const FVBFootLockFigures Lock = Anim->TakeFootLockFigures();
		Text += FString::Printf(TEXT("; foot lock: %d holds, %d let go under strain, furthest pull %.1f cm, legs at most %.0f %% of their length, hips gave %.1f cm"),
			Lock.Holds, Lock.Strained, Lock.FurthestPullCm, 100.f * Lock.MostStretched, Lock.PelvisFurthestCm);
	}
	if (LocomotionClips)
	{
		Text += FString::Printf(TEXT("; clips: %d start, %d turn, %d stop"),
			LocomotionClips->GetStarted(EVBLocomotionClip::SprintStart) - AutoCaseClips[0],
			LocomotionClips->GetStarted(EVBLocomotionClip::Turn) - AutoCaseClips[1],
			LocomotionClips->GetStarted(EVBLocomotionClip::Stop) - AutoCaseClips[2]);
	}
	if (Over.Num() == 0)
	{
		++AutoCasesWithin;
	}
	else
	{
		AutoCaseOver.Add(FString::Printf(TEXT("%s (%s)"), Case.Name, *FString::Join(Over, TEXT(", "))));
	}
	UE_LOG(LogVaultborn, Display, TEXT("AutoRun: case %02d, %s: %s => %s"), AutoCase + 1, Case.Name, *Text,
		Over.Num() == 0 ? TEXT("WITHIN its limits") : *FString::Printf(TEXT("OVER: %s"), *FString::Join(Over, TEXT(", "))));
	++AutoCase;
	AutoCasePhase = 0;
	AutoCasePhaseTime = Now;
	bAutoCasePlaced = false;
}

void AVBCharacter::TickAutoLookTest()
{
	// From world time 8 s (the look's materials have loaded by then), one second per view: front, left side and
	// back from the gameplay camera (he faces +X at the start), then close-ups with a portrait lens: upper body,
	// face, the eyes from 42 cm (about 31 cm of his face across the picture), and his left arm with the hand on
	// the scabbard, from the front left and from behind his left shoulder.
	struct FLookView
	{
		const TCHAR* Name;
		float Yaw;          // around the hero, 180 = from the front
		float ArmLength;    // 0 = the gameplay camera as it is
		float Height;       // close-ups: aim point above the capsule centre
	};
	static const FLookView Views[] = {
		{ TEXT("Look_Front"), 180.f, 0.f, 0.f },
		{ TEXT("Look_Side"), -90.f, 0.f, 0.f },
		{ TEXT("Look_Back"), 0.f, 0.f, 0.f },
		{ TEXT("Look_Upper"), 150.f, 210.f, 42.f },
		{ TEXT("Look_Face"), 160.f, 90.f, 70.f },
		{ TEXT("Look_Eyes"), 172.f, 42.f, 66.f },
		{ TEXT("Look_HandFront"), 125.f, 130.f, 4.f },
		{ TEXT("Look_HandBack"), 50.f, 130.f, 4.f },
	};
	const float T = AutoRunTime() - 8.f;
	const int32 Index = FMath::FloorToInt32(T);
	if (T < 0.f || Index >= UE_ARRAY_COUNT(Views))
	{
		return;
	}
	const FLookView& View = Views[Index];
	AutoRunView(View.Yaw, View.ArmLength, View.Height);
	// Frame rate of this view, measured over the half second before its screenshot.
	static int32 MeasuredView = INDEX_NONE;
	static int32 MeasuredFrames = 0;
	static double MeasureStart = 0.0;
	const float Into = T - Index;
	const uint16 Bit = static_cast<uint16>(1 << Index);     // this test runs alone, so it may use the low bits
	if (Into > 0.1f && (AutoRunShotsTaken & Bit) == 0)
	{
		if (MeasuredView != Index)
		{
			MeasuredView = Index;
			MeasuredFrames = 0;
			MeasureStart = FPlatformTime::Seconds();
		}
		else
		{
			++MeasuredFrames;
		}
		if (Into > 0.6f)
		{
			const double Elapsed = FPlatformTime::Seconds() - MeasureStart;
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: view %s: %.0f frames per second"), View.Name, Elapsed > 0.0 ? MeasuredFrames / Elapsed : 0.0);
			AutoRunScreenshot(View.Name, Bit);
			// Audit read-out at the gameplay camera (first view) and at the face close-up: the detail level in use
			// differs between the two.
			if (Index == 0)
			{
				VBGraphics::LogRenderSettings();
				VBGraphics::LogLevelReport(GetWorld());
			}
			if (Index == 0 || Index == 4)
			{
				LogLookReport(View.Name);
			}
		}
	}
}

void AVBCharacter::TickAutoLifeTest()
{
	// From world time 8 s (the look's materials have loaded by then), 14 seconds:
	//   0 .. 6   the face from the front, close. At 3 s a blink is started and 8 frames in a row are taken of it.
	//   6 .. 14  his upper body from his left side. One picture breathed in, one breathed out.
	// All the while: how often he blinks, how far his lids and his eyes really move (measured on the face's bones,
	// not on what was asked of them), how often he breathes and how far his chest travels.
	const float T = AutoRunTime() - 8.f;
	if (T < 0.f || (AutoRunShotsTaken & 8) != 0)
	{
		return;
	}
	static const FName HeadName(TEXT("head"));
	static const FName ChestName(TEXT("spine_05"));
	static const FName HipsName(TEXT("pelvis"));
	static int32 LidBone = INDEX_NONE;
	static int32 EyeBone = INDEX_NONE;
	static bool bSearched = false;
	static double LidLow = 0.0, LidHigh = 0.0, EyeMost = 0.0, AskedMost = 0.0, ChestLow = 0.0, ChestHigh = 0.0, ChestBack = 0.0, ChestFront = 0.0;
	static FQuat EyeFirst = FQuat::Identity;
	static bool bFirst = true;
	static int32 BlinksAtStart = 0, BreathsAtStart = 0;

	USkeletalMeshComponent* Face = nullptr;
	UVBFaceAnimInstance* Life = nullptr;
	for (USceneComponent* Component : LookComponents)
	{
		USkeletalMeshComponent* Skinned = Cast<USkeletalMeshComponent>(Component);
		Life = Skinned ? Cast<UVBFaceAnimInstance>(Skinned->GetAnimInstance()) : nullptr;
		if (Life)
		{
			Face = Skinned;
			break;
		}
	}
	const UVBAnimInstance* Body = Cast<UVBAnimInstance>(GetMesh()->GetAnimInstance());

	if (T < 6.f)
	{
		AutoRunView(172.f, 46.f, 66.f);
	}
	else
	{
		AutoRunView(90.f, 150.f, 40.f);
	}

	if (Face && !bSearched)
	{
		// The left upper lid's first bone and the left eye's bone, by what a MetaHuman face calls them.
		bSearched = true;
		const FReferenceSkeleton& Bones = Face->GetSkeletalMeshAsset()->GetRefSkeleton();
		for (int32 Bone = 0; Bone < Bones.GetNum(); ++Bone)
		{
			const FString Name = Bones.GetBoneName(Bone).ToString();
			if (LidBone == INDEX_NONE && Name.Contains(TEXT("_L_EyelidUpperA")))
			{
				LidBone = Bone;
			}
			if (Name.Equals(TEXT("FACIAL_L_Eye"), ESearchCase::IgnoreCase))
			{
				EyeBone = Bone;
			}
		}
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: life: measured on the face's bones %s (upper lid) and %s (eye)"),
			LidBone != INDEX_NONE ? *Bones.GetBoneName(LidBone).ToString() : TEXT("none found"),
			EyeBone != INDEX_NONE ? *Bones.GetBoneName(EyeBone).ToString() : TEXT("none found"));
	}

	// Measure, from the first half second on (the camera has arrived by then).
	if (T > 0.5f)
	{
		const int32 Head = Face ? Face->GetBoneIndex(HeadName) : INDEX_NONE;
		double Lid = 0.0;
		FQuat Eye = FQuat::Identity;
		if (Face && Head != INDEX_NONE)
		{
			const FTransform HeadAt = Face->GetBoneTransform(Head, FTransform::Identity);
			if (LidBone != INDEX_NONE)
			{
				// Along the head's own up-and-down, wherever the head is turned: the lid's way over the eye.
				const FVector InHead = HeadAt.InverseTransformPosition(Face->GetBoneTransform(LidBone, FTransform::Identity).GetLocation());
				const FVector Up = HeadAt.InverseTransformVectorNoScale(FVector::UpVector);
				Lid = InHead | Up;
			}
			if (EyeBone != INDEX_NONE)
			{
				Eye = HeadAt.GetRotation().Inverse() * Face->GetBoneTransform(EyeBone, FTransform::Identity).GetRotation();
			}
		}
		const USkeletalMeshComponent* Driver = GetMesh();
		const int32 Chest = Driver->GetBoneIndex(ChestName);
		const int32 Hips = Driver->GetBoneIndex(HipsName);
		FVector ChestAt = FVector::ZeroVector;
		if (Chest != INDEX_NONE && Hips != INDEX_NONE)
		{
			ChestAt = Driver->GetBoneTransform(Chest, FTransform::Identity).GetLocation() - Driver->GetBoneTransform(Hips, FTransform::Identity).GetLocation();
		}
		if (bFirst)
		{
			bFirst = false;
			LidLow = LidHigh = Lid;
			EyeFirst = Eye;
			ChestLow = ChestHigh = ChestAt.Z;
			ChestBack = ChestFront = ChestAt.Y;
			BlinksAtStart = Life ? Life->GetBlinkCount() : 0;
			BreathsAtStart = Body ? Body->GetBreathCount() : 0;
		}
		LidLow = FMath::Min(LidLow, Lid);
		LidHigh = FMath::Max(LidHigh, Lid);
		EyeMost = FMath::Max(EyeMost, static_cast<double>(FMath::RadiansToDegrees(EyeFirst.AngularDistance(Eye))));
		AskedMost = FMath::Max(AskedMost, Life ? Life->GetGazeDegrees().Size() : 0.0);
		ChestLow = FMath::Min(ChestLow, ChestAt.Z);
		ChestHigh = FMath::Max(ChestHigh, ChestAt.Z);
		ChestBack = FMath::Min(ChestBack, ChestAt.Y);
		ChestFront = FMath::Max(ChestFront, ChestAt.Y);
	}

	// The blink, frame by frame.
	if (T > 3.f && (AutoRunShotsTaken & 1) == 0)
	{
		AutoRunShotsTaken |= 1;
		if (Life)
		{
			Life->BlinkNow();
		}
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: life: a blink started for the strip of frames"));
	}
	AutoRunStrip(TEXT("BlinkStrip"), T > 3.f && T < 6.f, 0);
	if (T > 5.2f && T < 6.f)
	{
		AutoRunScreenshot(TEXT("Life_Face"), 16);
	}

	// The breath: a picture at its top and one at its bottom.
	if (Body && T > 7.f)
	{
		if (Body->GetBreath() > 0.985f)
		{
			AutoRunScreenshot(TEXT("Life_BreathIn"), 2);
		}
		if (Body->GetBreath() < 0.015f && (AutoRunShotsTaken & 2) != 0)
		{
			AutoRunScreenshot(TEXT("Life_BreathOut"), 4);
		}
	}

	if (T > 14.f)
	{
		AutoRunShotsTaken |= 8;
		const float Seconds = T - 0.5f;
		if (Life)
		{
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: life: %d blinks in %.0f s (one of them asked for by the test); the upper lid travels %.2f cm; the eye turns up to %.1f degrees (asked: up to %.1f)"),
				Life->GetBlinkCount() - BlinksAtStart, Seconds, LidHigh - LidLow, EyeMost, AskedMost);
		}
		else
		{
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: life: the face has no animation of its own (vb.Face.Alive 0, or no face): no blinking, no eye movement"));
		}
		if (Body)
		{
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: life: %d breaths begun in %.0f s (exertion %.2f); his chest travels %.2f cm up and down and %.2f cm back and forth above his hips"),
				Body->GetBreathCount() - BreathsAtStart, Seconds, Body->GetExertion(), ChestHigh - ChestLow, ChestFront - ChestBack);
		}
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: life test done"));
	}
}

void AVBCharacter::TickAutoLevelViews()
{
	// From world time 8 s (the level's materials and the hero's look have loaded by then): first the game as the
	// player gets it at the start, untouched. Then every camera the level holds for this purpose: a camera actor
	// tagged "VBView", the tag after it being the view's name; in the order of those names. 2.5 seconds per view,
	// the screenshot after 2: the lighting (Lumen) needs a moment on a new view before it has settled.
	static const FName ViewTag(TEXT("VBView"));
	const float StepSeconds = 2.5f;
	const float T = AutoRunTime() - 8.f;
	APlayerController* Player = Cast<APlayerController>(Controller);
	if (T < 0.f || !Player)
	{
		return;
	}
	auto ViewName = [](const AActor* Camera)
	{
		const int32 At = Camera->Tags.IndexOfByKey(ViewTag);
		return Camera->Tags.IsValidIndex(At + 1) ? Camera->Tags[At + 1].ToString() : Camera->GetName();
	};
	if (AutoTestStep < 0)
	{
		AutoTestStep = 0;       // from here on: how many of the views have had their screenshot
		for (TActorIterator<ACameraActor> It(GetWorld()); It; ++It)
		{
			if (It->Tags.Contains(ViewTag))
			{
				AutoViewCameras.Add(*It);
			}
		}
		AutoViewCameras.Sort([&ViewName](const TWeakObjectPtr<AActor>& A, const TWeakObjectPtr<AActor>& B)
		{
			return ViewName(A.Get()) < ViewName(B.Get());
		});
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: level views: the start view and %d camera(s)"), AutoViewCameras.Num());
		// The engine's own frame recorder runs alongside (Saved/Profiling/CSV): game, render and GPU time per frame.
		GEngine->Exec(GetWorld(), TEXT("csvprofile start"));
	}
	const int32 Views = AutoViewCameras.Num() + 1;
	const int32 Step = FMath::FloorToInt32(T / StepSeconds);       // 0 = the start view, then the cameras
	if (Step >= Views)
	{
		if (AutoTestStep <= Views)
		{
			AutoTestStep = Views + 1;
			GEngine->Exec(GetWorld(), TEXT("csvprofile stop"));
		}
		// The recorder writes its file over the next frames: the test's end is announced once that has had time.
		if (AutoTestStep == Views + 1 && T > Views * StepSeconds + 4.f)
		{
			AutoTestStep = Views + 2;
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: level views done"));
		}
		return;
	}
	AActor* Camera = Step > 0 ? AutoViewCameras[Step - 1].Get() : nullptr;
	const FString Name = Camera ? FString::Printf(TEXT("View_%s"), *ViewName(Camera)) : FString(TEXT("View_Start"));
	if (Camera && Player->GetViewTarget() != Camera)
	{
		Player->SetViewTarget(Camera);
	}
	// Frame time: measured over the second second of each view, once the view has settled and before its picture.
	const float InStep = T - Step * StepSeconds;
	if (InStep < 1.f)
	{
		if (AutoPerfFrames != 0)
		{
			AutoPerfSeconds = 0.0;
			AutoPerfFrames = 0;
		}
	}
	else if (AutoTestStep <= Step)
	{
		if (AutoPerfFrames == 0)
		{
			CSV_EVENT_GLOBAL(TEXT("%s"), *Name);
		}
		AutoPerfSeconds += FApp::GetDeltaTime();
		++AutoPerfFrames;
	}
	if (InStep > 2.f && AutoTestStep <= Step)
	{
		AutoTestStep = Step + 1;
		const double Ms = AutoPerfFrames > 0 ? 1000.0 * AutoPerfSeconds / AutoPerfFrames : 0.0;
		AutoRunShoot(FString::Printf(TEXT("VBAuto_%s"), *Name));
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: screenshot VBAuto_%s (%.1f ms a frame, %.0f fps, over %d frames)"), *Name, Ms, Ms > 0.0 ? 1000.0 / Ms : 0.0, AutoPerfFrames);
		if (Step == 0)
		{
			// Audit read-out of the game as the player gets it: picture settings, the level's meshes, the hero.
			VBGraphics::LogRenderSettings();
			VBGraphics::LogLevelReport(GetWorld());
			LogLookReport(TEXT("View_Start"));
		}
	}
	// Where the graphics card's time goes, per render pass: after the picture, so that it disturbs neither.
	if (VBCharacterCVars::AutoRunGpuProfile != 0 && InStep > 2.2f && AutoGpuProfiledStep != Step)
	{
		AutoGpuProfiledStep = Step;
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: GPU profile of %s"), *Name);
		GEngine->Exec(GetWorld(), TEXT("ProfileGPU"));
	}
}

void AVBCharacter::TickAutoPresetSweep()
{
	// From world time 8 s, six seconds per preset, Low first: switch, let the picture settle for 3.5 s (the
	// lighting rebuilds itself after a change of quality), measure frame times for 2 s, then the screenshot.
	const float StepSeconds = 6.f;
	const float T = AutoRunTime() - 8.f;
	if (T < 0.f)
	{
		return;
	}
	if (AutoTestStep < 0)
	{
		AutoTestStep = 0;
		AutoPresetAtStart = VBGraphics::GetPreset();
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: preset sweep; in use at the start: %s"), VBGraphics::GetPresetName(AutoPresetAtStart));
		GEngine->Exec(GetWorld(), TEXT("csvprofile start"));
	}
	const int32 Step = FMath::FloorToInt32(T / StepSeconds);
	if (Step >= VBGraphics::PresetCount)
	{
		if (AutoTestStep < 100)
		{
			AutoTestStep = 100;
			GEngine->Exec(GetWorld(), TEXT("csvprofile stop"));
			if (AutoPresetAtStart >= 0)
			{
				VBGraphics::SetPreset(AutoPresetAtStart, false);
			}
		}
		if (AutoTestStep == 100 && T > VBGraphics::PresetCount * StepSeconds + 4.f)
		{
			AutoTestStep = 101;
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: preset sweep done"));
		}
		return;
	}
	const float InStep = T - Step * StepSeconds;
	if (AutoTestStep == Step * 2)
	{
		AutoTestStep = Step * 2 + 1;
		VBGraphics::SetPreset(Step, false);
		AutoPerfSeconds = 0.0;
		AutoPerfFrames = 0;
	}
	if (InStep > 3.5f && AutoTestStep == Step * 2 + 1)
	{
		if (AutoPerfFrames == 0)
		{
			CSV_EVENT_GLOBAL(TEXT("Preset_%s"), VBGraphics::GetPresetName(Step));
		}
		AutoPerfSeconds += FApp::GetDeltaTime();
		++AutoPerfFrames;
		if (InStep > 5.5f)
		{
			AutoTestStep = Step * 2 + 2;
			const double Ms = 1000.0 * AutoPerfSeconds / AutoPerfFrames;
			const FString Name = FString::Printf(TEXT("VBAuto_Preset_%d_%s"), Step, VBGraphics::GetPresetName(Step));
			AutoRunShoot(Name);
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: screenshot %s (%.1f ms a frame, %.0f fps, over %d frames)"), *Name, Ms, 1000.0 / Ms, AutoPerfFrames);
		}
	}
}

void AVBCharacter::AutoRunView(float Yaw, float ArmLength, float Height, float Forward)
{
	const bool bCloseUp = ArmLength > 0.f;
	Controller->SetControlRotation(FRotator(bCloseUp ? 0.f : -6.f, GetActorRotation().Yaw + Yaw, 0.f));
	if (bCloseUp)
	{
		CameraBoom->TargetArmLength = ArmLength;
		CameraBoom->SocketOffset = FVector::ZeroVector;
		CameraBoom->TargetOffset = GetActorForwardVector() * Forward + FVector(0.f, 0.f, Height);
		FollowCamera->SetFieldOfView(40.f);
	}
}

void AVBCharacter::TickAutoWeaponTest()
{
	// From world time 8 s. The camera circles the hero (yaw 180 = from the front, 90 = from his left, where the
	// scabbard hangs, -90 = from his right, the sword hand) with the portrait lens of AutoRunView: at arm length
	// L it shows about 0.73 L across and 0.41 L up and down, so 560 holds the whole body and 800 a 2.4 m ring.
	enum class EDo : uint8 { View, Shot, Draw, PutAway, ChangeForm, Done };
	struct FStep
	{
		float Time;
		EDo Do;
		float Yaw;
		float ArmLength;
		float Height;
		const TCHAR* Shot;
		float Forward;      // omitted = 0
	};
	static const FStep Steps[] = {
		{ 0.0f, EDo::View, 135.f, 560.f, 0.f, nullptr },
		{ 0.9f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Sheathed_FrontLeft") },
		{ 1.0f, EDo::View, 90.f, 340.f, -5.f, nullptr },
		{ 1.9f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Sheathed_Left") },
		{ 2.0f, EDo::View, 0.f, 560.f, 0.f, nullptr },
		{ 2.9f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Sheathed_Back") },
		{ 3.0f, EDo::Draw, -125.f, 560.f, 0.f, nullptr },
		{ 3.9f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Drawn_Right") },
		{ 4.0f, EDo::View, -100.f, 300.f, -15.f, nullptr, 25.f },
		{ 4.9f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Drawn_Close") },
		{ 5.0f, EDo::View, -90.f, 165.f, -25.f, nullptr, 36.f },            // the sword alone, from the sword hand's side
		{ 5.9f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Sealed_Detail") },
		{ 6.0f, EDo::View, -125.f, 420.f, -10.f, nullptr },
		// The change takes 1.2 s and swaps shape 0.5 s in (DA_EclipseFang). Awakening is watched from near ...
		{ 6.8f, EDo::ChangeForm, -125.f, 420.f, -10.f, nullptr },
		{ 7.22f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Transform_Peak") },
		{ 7.42f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Transform_Burst") },
		{ 7.62f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Transform_Ring") },
		{ 7.85f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Transform_Settle") },
		{ 8.6f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Awakened_Right") },
		{ 8.7f, EDo::View, -100.f, 380.f, -15.f, nullptr, 30.f },
		{ 9.6f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Awakened_Close") },
		{ 9.7f, EDo::View, -90.f, 225.f, -33.f, nullptr, 50.f },
		{ 10.6f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Awakened_Detail") },
		{ 10.7f, EDo::PutAway, 0.f, 560.f, 0.f, nullptr },
		{ 11.6f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Awakened_Back") },
		{ 11.7f, EDo::View, 40.f, 560.f, 0.f, nullptr },
		{ 12.6f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Awakened_BackLeft") },
		// ... and sealing from far enough to hold the whole shell of light.
		{ 12.7f, EDo::View, -125.f, 800.f, 0.f, nullptr },
		{ 13.5f, EDo::ChangeForm, -125.f, 800.f, 0.f, nullptr },
		{ 13.92f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Seal_Peak") },
		{ 14.12f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Seal_Burst") },
		{ 14.32f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Seal_Ring") },
		{ 15.3f, EDo::View, -125.f, 560.f, 0.f, nullptr },
		{ 16.1f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Sealed_Again") },
		{ 16.2f, EDo::PutAway, 135.f, 560.f, 0.f, nullptr },
		{ 17.1f, EDo::Shot, 0.f, 0.f, 0.f, TEXT("Weapon_Sheathed_Again") },
		{ 17.3f, EDo::Done, 0.f, 0.f, 0.f, nullptr },
	};

	// The gameplay camera takes its arm length and lens back every frame, so the view of the latest step is set
	// every frame as well. (Set once per step, as at first, every "close-up" came out at gameplay distance.)
	for (int32 Index = AutoTestStep; Index >= 0; --Index)
	{
		if (Steps[Index].Do != EDo::Shot && Steps[Index].Do != EDo::Done)
		{
			AutoRunView(Steps[Index].Yaw, Steps[Index].ArmLength, Steps[Index].Height, Steps[Index].Forward);
			break;
		}
	}

	const float T = AutoRunTime() - 8.f;
	const int32 Next = AutoTestStep + 1;
	if (Next >= UE_ARRAY_COUNT(Steps) || T < Steps[Next].Time)
	{
		return;
	}
	AutoTestStep = Next;
	const FStep& Step = Steps[Next];
	AVBWeapon* Weapon = WeaponComponent->GetWeapon();
	switch (Step.Do)
	{
	case EDo::Shot:
		AutoRunShoot(FString::Printf(TEXT("VBAuto_%s"), Step.Shot));
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: screenshot VBAuto_%s (weapon %s, %s, %s)"), Step.Shot,
			!Weapon ? TEXT("missing") : Weapon->GetForm() == EVBWeaponForm::Awakened ? TEXT("awakened") : TEXT("sealed"),
			Weapon && Weapon->IsInHand() ? TEXT("in hand") : TEXT("put away"),
			Weapon && Weapon->IsTransforming() ? TEXT("changing") : TEXT("at rest"));
		break;
	case EDo::Draw:
		if (!WeaponComponent->IsDrawn())
		{
			WeaponComponent->ToggleDrawn();
		}
		break;
	case EDo::PutAway:
		if (WeaponComponent->IsDrawn())
		{
			WeaponComponent->ToggleDrawn();
		}
		break;
	case EDo::ChangeForm:
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: change form %s"), WeaponComponent->ToggleForm() ? TEXT("started") : TEXT("REFUSED"));
		break;
	case EDo::Done:
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: weapon test done"));
		break;
	default:
		break;
	}
}

void AVBCharacter::TickAutoHairProbe()
{
	// From world time 8 s, the face close-up of the look test. Every 1.4 s one thing is switched off (everything
	// else back on), and a screenshot is taken once the picture has settled: whichever shot loses the fault names its cause.
	enum class ELights : uint8 { All, NoLamps, NoSun, NoSky };
	struct FProbe
	{
		const TCHAR* Name;
		const TCHAR* Commands;      // console commands, separated by |
		ELights Lights;
	};
	static const TCHAR* Restore = TEXT("r.HairStrands.Components.R 1|r.HairStrands.Components.TT 1|r.HairStrands.Components.TRT 1|")
		TEXT("r.HairStrands.Components.GlobalScattering 1|r.HairStrands.Components.LocalScattering 1|r.HairStrands.SkyLighting 1");
	static const FProbe Probes[] = {
		{ TEXT("Hair_0_All"), TEXT(""), ELights::All },
		{ TEXT("Hair_1_NoDirectLobes"), TEXT("r.HairStrands.Components.R 0|r.HairStrands.Components.TT 0|r.HairStrands.Components.TRT 0"), ELights::All },
		{ TEXT("Hair_2_NoGlobalScatter"), TEXT("r.HairStrands.Components.GlobalScattering 0"), ELights::All },
		{ TEXT("Hair_3_NoLocalScatter"), TEXT("r.HairStrands.Components.LocalScattering 0"), ELights::All },
		{ TEXT("Hair_4_NoSkyOnHair"), TEXT("r.HairStrands.SkyLighting 0"), ELights::All },
		{ TEXT("Hair_5_NoLamps"), TEXT(""), ELights::NoLamps },
		{ TEXT("Hair_6_NoSun"), TEXT(""), ELights::NoSun },
		{ TEXT("Hair_7_NoSkyLight"), TEXT(""), ELights::NoSky },
	};
	const float Period = 1.4f;
	const float T = AutoRunTime() - 8.f;
	const int32 Index = FMath::FloorToInt32(T / Period);
	if (T < 0.f || Index > UE_ARRAY_COUNT(Probes))
	{
		return;
	}
	AutoRunView(160.f, 90.f, 70.f);
	auto Apply = [this](const TCHAR* Commands, ELights Lights)
	{
		TArray<FString> List;
		FString(Commands).ParseIntoArray(List, TEXT("|"));
		for (const FString& Command : List)
		{
			GEngine->Exec(GetWorld(), *Command);
		}
		for (TObjectIterator<ULightComponentBase> It; It; ++It)
		{
			if (It->GetWorld() != GetWorld() || It->GetOwner() == WeaponComponent->GetWeapon())
			{
				continue;
			}
			const bool bOff = (Lights == ELights::NoLamps && It->IsA<UPointLightComponent>())
				|| (Lights == ELights::NoSun && It->IsA<UDirectionalLightComponent>())
				|| (Lights == ELights::NoSky && It->IsA<USkyLightComponent>());
			It->SetVisibility(!bOff);
		}
	};
	if (Index != AutoTestStep)
	{
		AutoTestStep = Index;
		Apply(Restore, ELights::All);
		if (Index == UE_ARRAY_COUNT(Probes))
		{
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: hair probe done"));
			return;
		}
		Apply(Probes[Index].Commands, Probes[Index].Lights);
	}
	if (Index < UE_ARRAY_COUNT(Probes) && T - Index * Period > Period - 0.2f)
	{
		AutoRunScreenshot(Probes[Index].Name, static_cast<uint16>(1 << Index));
	}
}

void AVBCharacter::LogWallPose(const TCHAR* MoveName, const FVector& ToWall) const
{
	// Find the wall, then measure bones against its surface (positive = on our side of the wall).
	const FVector Start = GetActorLocation();
	FHitResult Wall;
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(VBAutoRun), false, this);
	if (ToWall.IsNearlyZero() || !GetWorld()->LineTraceSingleByChannel(Wall, Start, Start + ToWall * 120.f, ECC_Visibility, Params))
	{
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: %s pose: no wall found"), MoveName);
		return;
	}
	auto FromWall = [this, &Wall](const TCHAR* Bone)
	{
		return FVector::DotProduct(GetMesh()->GetBoneLocation(Bone) - Wall.ImpactPoint, Wall.ImpactNormal);
	};
	UE_LOG(LogVaultborn, Display, TEXT("AutoRun: %s pose: lean %.0f deg sideways, %.0f deg back; cm from the wall: left foot %.0f, right foot %.0f, hips %.0f, head %.0f"),
		MoveName, FMath::Abs(MeshRoll), MeshPitch,
		FromWall(TEXT("ball_l")), FromWall(TEXT("ball_r")), FromWall(TEXT("pelvis")), FromWall(TEXT("head")));
}

void AVBCharacter::MeasureFootSlide(float DeltaSeconds)
{
	// A planted foot does not move over the ground. While running, each foot is planted for part of every
	// stride, so the slowest the feet get in the world (the 10th percentile of both feet's horizontal speed
	// over the window) is how fast the planted foot slides. Legs that do not animate show the full ground speed.
	//
	// That figure picks the feet's best moments out of both feet together. The second measurement below takes each
	// foot by itself and every frame of its planted phases: a phase begins when the ball of the foot comes down to
	// within 1 cm of its planted height (the lowest it got in the last one to two seconds, so a change of gait or a
	// slope does not throw it) and ends when it rises 2 cm above it (thresholds since widened, see below). What the foot
	// travels over the ground meanwhile is sliding, counted against the ground he covers in the same time.
	const UVBCharacterMovementComponent* Move = GetVBMovement();
	static const FName Balls[2] = { TEXT("ball_l"), TEXT("ball_r") };
	// A frame that took long (a picture being saved) is no step to measure a foot's speed over.
	const bool bStep = bFootSlideHasPrev && FootSlidePrevDelta > 0.f && FootSlidePrevDelta < 0.1f;
	// Reading in step (found 2026-12-25 from a frame-by-frame trace). When this runs, the capsule has already
	// moved for the new frame, but the bones still hold the pose worked out in the frame before: read together,
	// the body is one frame ahead of the pose. At an even frame rate that only shifts everything by a constant;
	// frames are never even, and at 600 cm/s every millisecond of difference showed as 0.6 cm of "sliding".
	// The picture on screen never had that fault (a frame is drawn with its own body and its own pose). So the
	// feet are now placed with the mesh and the body as they stood when the pose was worked out. The first
	// figure of the FootSlide line is still read the old way, for comparison with earlier reports.
	const FTransform MeshNow = GetMesh()->GetComponentTransform();
	const FVector BodyNow = GetActorLocation();
	if (Move->IsMovingOnGround())
	{
		const FTransform PoseSpace = bFootPoseSpace ? FootPoseSpace : MeshNow;
		const FVector Body = bFootPoseSpace ? FootPoseBody : BodyNow;
		const float FloorZ = Body.Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		const float Now = GetWorldTime();
		for (int32 i = 0; i < 2; ++i)
		{
			const FVector BallAsRead = GetMesh()->GetBoneLocation(Balls[i]);
			const FVector Ball = PoseSpace.TransformPosition(GetMesh()->GetBoneLocation(Balls[i], EBoneSpaces::ComponentSpace));
			// What we read now is what the previous frame showed, so its time step is the previous one.
			if (bFootSlideHasPrev && FootSlidePrevDelta > 0.f)
			{
				FootSlideSamples.Add(FVector::Dist2D(BallAsRead, FootSlidePrev[i]) / FootSlidePrevDelta);
				FootSlideSamplesInStep.Add(FVector::Dist2D(Ball, FootStepPrev[i]) / FootSlidePrevDelta);
			}
			FootSlidePrev[i] = BallAsRead;
			FootStepPrev[i] = Ball;

			FFootContacts& Foot = FootContacts[i];
			const float Height = Ball.Z - FloorZ;
			// The planted height is the lowest the foot got in the last one to two seconds (every gait puts each foot
			// down at least once a second). It was followed upward at 1 cm a second before; one low reading (the
			// landing pose at the start of a level, 12 cm down) then hid every planted phase for the next 12 seconds:
			// the sprint test in the gym counted none at all.
			Foot.LowSecond += FMath::Min(FootSlidePrevDelta, 0.1f);
			if (Foot.LowSecond >= 1.f)
			{
				Foot.LowBefore = Foot.LowNow;
				Foot.LowNow = BIG_NUMBER;
				Foot.LowSecond = 0.f;
			}
			Foot.LowNow = FMath::Min(Foot.LowNow, Height);
			Foot.Low = FMath::Min(Foot.LowNow, Foot.LowBefore);
			// Planted is decided by height and by how fast the foot moves up or down only, never by how it moves
			// over the ground (that is what is being measured). First version: within 1 cm of the lowest height.
			// The recorded feet dip a centimetre or two below their usual planted height once a stride, so that
			// found one phase in ten. Second: within 2.5 cm, and hardly moving up or down; in the walk that also
			// caught the other foot swinging forward low over the ground. Now: within 1.5 cm of the lowest height
			// to begin (2.5 cm to stay) and hardly moving up or down.
			const float Rise = bStep ? FMath::Abs(Height - Foot.LastHeight) / FootSlidePrevDelta : 0.f;
			Foot.LastHeight = Height;
			// Since 2026-12-25 a recording that moves him has a say too: where the recorded man himself moves the
			// foot over his own ground (a quick low step in a turning start: 500 cm/s within 2 cm of the floor),
			// the foot is not planted, however low it is. That speed is the recording's alone (its pose carried by
			// its own root), not how the game shows it: a foot the recording keeps still and the game lets slide
			// is counted exactly as before. Loops have no ground of their own, so there height alone decides.
			const float OwnSpeed = LocomotionClips ? LocomotionClips->GetRecordingFootSpeed(i) : 0.f;
			const bool bDown = Height < Foot.Low + (Foot.bDown ? 2.5f : 1.5f) && Rise < (Foot.bDown ? 60.f : 25.f) && OwnSpeed < FootOwnSpeedLimit;
			if (bAutoFootTrace && bStep)
			{
				UVBAnimInstance* Anim = Cast<UVBAnimInstance>(GetMesh()->GetAnimInstance());
				UE_LOG(LogVaultborn, Display, TEXT("FootTrace: %s t %.3f dt %.4f body %.1f %.1f foot %.1f %.1f height %.1f low %.1f %s | %s | %s own %.0f loop %.3f"),
					i == 0 ? TEXT("L") : TEXT("R"), Now, FootSlidePrevDelta, Body.X, Body.Y, Ball.X, Ball.Y, Height, Foot.Low, bDown ? TEXT("down") : TEXT("-"),
					Anim ? *Anim->DescribeFoot(i) : TEXT(""), LocomotionClips ? *LocomotionClips->Describe() : TEXT(""), OwnSpeed, Anim ? Anim->GetLocomotionPhase() : -1.f);
			}
			if (!bStep)
			{
				// Nothing to measure over this frame: the phase in progress is dropped, not counted.
				Foot.bDown = false;
				Foot.TimeAtLastDown = -1.f;
				continue;
			}
			if (bDown && !Foot.bDown)
			{
				Foot.Path.Reset();
				Foot.Times.Reset();
				Foot.Path.Add(Ball);
				Foot.Times.Add(0.f);
				Foot.BodyAtDown = Body;
				// A stride: from one touch-down of this foot to its next.
				if (Foot.TimeAtLastDown >= 0.f && Now - Foot.TimeAtLastDown < 1.5f)
				{
					++Foot.Strides;
					Foot.StrideCm += FVector::Dist2D(Body, Foot.BodyAtLastDown);
					Foot.StrideSeconds += Now - Foot.TimeAtLastDown;
				}
				Foot.BodyAtLastDown = Body;
				Foot.TimeAtLastDown = Now;
			}
			else if (bDown)
			{
				Foot.Path.Add(Ball);
				Foot.Times.Add(Foot.Times.Last() + FootSlidePrevDelta);
			}
			else if (Foot.bDown)
			{
				EndFootContact(Foot);
			}
			if (bDown)
			{
				Foot.BodyNow = Body;
			}
			Foot.bDown = bDown;
		}
		bFootSlideHasPrev = true;
		bFootPoseSpace = true;
	}
	else
	{
		bFootSlideHasPrev = false;
		bFootPoseSpace = false;
		for (FFootContacts& Foot : FootContacts)
		{
			Foot.bDown = false;
			Foot.TimeAtLastDown = -1.f;
		}
	}
	FootPoseSpace = MeshNow;
	FootPoseBody = BodyNow;
	FootSlidePrevDelta = DeltaSeconds;
	{
		const FVector LeftLocal = GetActorTransform().InverseTransformPosition(GetMesh()->GetBoneLocation(Balls[0]));
		FootSwingMin = FootSwingMin.ComponentMin(LeftLocal);
		FootSwingMax = FootSwingMax.ComponentMax(LeftLocal);
	}
	FootSlideSpeedSum += Move->Velocity.Size2D();
	++FootSlideFrames;
	FootSlideTimer += DeltaSeconds;
	if (FootSlideTimer >= 0.5f)
	{
		FootSlideSamples.Sort();
		FootSlideSamplesInStep.Sort();
		const float Slide = FootSlideSamples.Num() > 0 ? FootSlideSamples[FootSlideSamples.Num() / 10] : 0.f;
		const float SlideInStep = FootSlideSamplesInStep.Num() > 0 ? FootSlideSamplesInStep[FootSlideSamplesInStep.Num() / 10] : 0.f;
		UE_LOG(LogVaultborn, Display, TEXT("FootSlide: ground speed %.0f cm/s, planted foot slides %.0f cm/s (%d samples; read in step with the pose: %.0f cm/s), left foot swings %.0f cm, lifts %.0f cm"),
			FootSlideSpeedSum / FMath::Max(FootSlideFrames, 1), Slide, FootSlideSamples.Num(), SlideInStep,
			FootSwingMax.X - FootSwingMin.X, FootSwingMax.Z - FootSwingMin.Z);
		FootSlideSamples.Reset();
		FootSlideSamplesInStep.Reset();
		FootSwingMin = FVector(BIG_NUMBER);
		FootSwingMax = FVector(-BIG_NUMBER);
		FootSlideTimer = 0.f;
		FootSlideSpeedSum = 0.f;
		FootSlideFrames = 0;
		if (VBCharacterCVars::FootSlide != 0 && VBCharacterCVars::AutoRun == 0)
		{
			// By hand (no test running that reports the feet itself): every four windows, if he moved.
			static int32 Windows = 0;
			if (++Windows % 4 == 0 && FootContacts[0].Phases + FootContacts[1].Phases > 0)
			{
				UE_LOG(LogVaultborn, Display, TEXT("FootContact: %s"), *TakeFootContacts());
			}
		}
	}
}

void AVBCharacter::EndFootContact(FFootContacts& Foot)
{
	const int32 Num = Foot.Path.Num();
	const float Seconds = Num > 0 ? Foot.Times.Last() : 0.f;
	const FVector BodyMove = (Foot.BodyNow - Foot.BodyAtDown) * FVector(1.f, 1.f, 0.f);
	const float BodyCm = BodyMove.Size();
	// Every planted moment counts here, also while he stops, starts or stands: how far the foot went over the
	// ground while it was down. (The percentages below are for strides only.)
	float Way = 0.f;
	for (int32 k = 1; k < Num; ++k)
	{
		Way += FVector::Dist2D(Foot.Path[k], Foot.Path[k - 1]);
	}
	Foot.AllSlidCm += Way;
	Foot.AllSeconds += Seconds;
	if (Num >= 2)
	{
		// One contact by itself: the way the foot went while down, and how far it lifted from where it came down.
		++Foot.Contacts;
		Foot.WorstWayCm = FMath::Max(Foot.WorstWayCm, Way);
		Foot.WorstDriftCm = FMath::Max(Foot.WorstDriftCm, static_cast<float>(FVector::Dist2D(Foot.Path[Num - 1], Foot.Path[0])));
	}
	// Standing, turning on the spot or shuffling is not a stride: only phases he travels over count.
	if (Seconds <= 0.f || BodyCm / Seconds < 50.f)
	{
		return;
	}
	// Two readings are one step over the ground, and that is a measurement. (Three were asked for until
	// 2026-12-25: at 30 frames a second a sprinting foot is down for two or three frames, and the steady sprint
	// then counted no stride at all.)
	if (Num < 2)
	{
		++Foot.Brief;
		return;
	}
	// Where the foot was at a time within the phase (straight between the frames).
	auto At = [&Foot, Num](float Time)
	{
		for (int32 k = 1; k < Num; ++k)
		{
			if (Time <= Foot.Times[k])
			{
				const float Span = Foot.Times[k] - Foot.Times[k - 1];
				return FMath::Lerp(Foot.Path[k - 1], Foot.Path[k], Span > 0.f ? (Time - Foot.Times[k - 1]) / Span : 0.f);
			}
		}
		return Foot.Path[Num - 1];
	};
	float Slid = 0.f;
	for (int32 k = 1; k < Num; ++k)
	{
		Slid += FVector::Dist2D(Foot.Path[k], Foot.Path[k - 1]);
	}
	// The middle half of the phase: the foot rolls on at its start and off at its end, in between it should lie still.
	const float From = Seconds * 0.25f;
	const float To = Seconds * 0.75f;
	float Core = 0.f;
	FVector Last = At(From);
	for (int32 k = 1; k < Num; ++k)
	{
		if (Foot.Times[k] > From && Foot.Times[k] < To)
		{
			Core += FVector::Dist2D(Foot.Path[k], Last);
			Last = Foot.Path[k];
		}
	}
	Core += FVector::Dist2D(At(To), Last);
	++Foot.Phases;
	Foot.PlantedSeconds += Seconds;
	Foot.SlidCm += Slid;
	Foot.CoreSlidCm += Core;
	Foot.AlongCm += FVector::DotProduct((Foot.Path[Num - 1] - Foot.Path[0]) * FVector(1.f, 1.f, 0.f), BodyMove / BodyCm);
	Foot.BodyCm += BodyCm;
}

void AVBCharacter::CloseFootContactsForReport()
{
	for (FFootContacts& Foot : FootContacts)
	{
		// A foot that is down right now: what it did so far belongs to this report, the rest to the next.
		if (Foot.bDown && Foot.Path.Num() >= 2)
		{
			const FVector Here = Foot.Path.Last();
			EndFootContact(Foot);
			Foot.Path.Reset();
			Foot.Times.Reset();
			Foot.Path.Add(Here);
			Foot.Times.Add(0.f);
			Foot.BodyAtDown = Foot.BodyNow;
		}
	}
}

AVBCharacter::FFootFigures AVBCharacter::TakeFootFigures()
{
	CloseFootContactsForReport();
	FFootFigures Out;
	for (int32 i = 0; i < 2; ++i)
	{
		FFootContacts& Foot = FootContacts[i];
		Out.Contacts[i] = Foot.Contacts;
		Out.WorstDriftCm[i] = Foot.WorstDriftCm;
		Out.WorstWayCm[i] = Foot.WorstWayCm;
		Out.Strides[i] = Foot.Phases;
		Out.SlidePercent[i] = Foot.BodyCm > 0.f ? 100.f * Foot.SlidCm / Foot.BodyCm : 0.f;
		Foot.ClearTotals();
	}
	return Out;
}

FString AVBCharacter::TakeFootContacts()
{
	static const TCHAR* Names[2] = { TEXT("left"), TEXT("right") };
	FString Text;
	float BodyCm = 0.f, AlongCm = 0.f, Seconds = 0.f, StrideCm = 0.f, StrideSeconds = 0.f;
	int32 Strides = 0;
	float AllSlid[2] = { 0.f, 0.f }, AllSeconds[2] = { 0.f, 0.f }, WorstWay[2] = { 0.f, 0.f }, WorstDrift[2] = { 0.f, 0.f };
	int32 Contacts[2] = { 0, 0 };
	CloseFootContactsForReport();
	for (int32 i = 0; i < 2; ++i)
	{
		FFootContacts& Foot = FootContacts[i];
		AllSlid[i] = Foot.AllSlidCm;
		AllSeconds[i] = Foot.AllSeconds;
		Contacts[i] = Foot.Contacts;
		WorstWay[i] = Foot.WorstWayCm;
		WorstDrift[i] = Foot.WorstDriftCm;
		if (Foot.Phases == 0)
		{
			Text += FString::Printf(TEXT("%s foot: no planted phase measured (%d too short); "), Names[i], Foot.Brief);
		}
		else
		{
			// Over the middle half of a phase he covers half of what he covers over the whole of it.
			Text += FString::Printf(TEXT("%s foot: %d planted phases of %.2f s, it slides %.1f cm in each = %.1f %% of the ground he covers meanwhile (%.1f %% in the middle half of the phase), on balance %.1f cm %s; "),
				Names[i], Foot.Phases, Foot.PlantedSeconds / Foot.Phases, Foot.SlidCm / Foot.Phases,
				100.f * Foot.SlidCm / Foot.BodyCm, 100.f * Foot.CoreSlidCm / (0.5f * Foot.BodyCm),
				FMath::Abs(Foot.AlongCm) / Foot.Phases, Foot.AlongCm >= 0.f ? TEXT("ahead") : TEXT("back"));
		}
		BodyCm += Foot.BodyCm;
		AlongCm += Foot.AlongCm;
		Seconds += Foot.PlantedSeconds;
		StrideCm += Foot.StrideCm;
		StrideSeconds += Foot.StrideSeconds;
		Strides += Foot.Strides;
		Foot.ClearTotals();
	}
	if (Strides > 0 && StrideSeconds > 0.f)
	{
		Text += FString::Printf(TEXT("a stride is %.0f cm in %.2f s; "), StrideCm / Strides, StrideSeconds / Strides);
	}
	if (Seconds > 0.f && BodyCm - AlongCm > 1.f)
	{
		// Under a body moving ahead, a foot that stays in place moves back at the body's speed. The animation
		// moves it back at its own speed; the difference is the sliding along his way.
		Text += FString::Printf(TEXT("under him the planted foot is carried back at %.0f cm/s while he moves at %.0f cm/s (the legs would have to play %.2f times as fast, or reach that much further, to stay in place)"),
			(BodyCm - AlongCm) / Seconds, BodyCm / Seconds, BodyCm / (BodyCm - AlongCm));
	}
	// Per contact (one touch-down to the lift-off after it): the way gone while down, and the drift, which is how far
	// the foot lifted from where it came down. The worst contact of each foot is named.
	Text += FString::Printf(TEXT("; while down, the left foot went %.0f cm over the ground in %.2f s (%d contacts; the worst one went %.1f cm and drifted %.1f cm) and the right one %.0f cm in %.2f s (%d contacts; the worst one went %.1f cm and drifted %.1f cm)"),
		AllSlid[0], AllSeconds[0], Contacts[0], WorstWay[0], WorstDrift[0], AllSlid[1], AllSeconds[1], Contacts[1], WorstWay[1], WorstDrift[1]);
	return Text;
}
#endif
