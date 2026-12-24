// Vaultborn - the player character (Ren).

#include "Character/VBCharacter.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Character/VBInputConfig.h"
#include "Character/VBPlayerController.h"
#include "Character/VBSwingingMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "EnhancedInputComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "HAL/IConsoleManager.h"
#include "InputActionValue.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimSequenceBase.h"
#include "Animation/Skeleton.h"
#include "Animation/VBAnimInstance.h"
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
#include "Rendering/SkeletalMeshLODRenderData.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Movement/VBCharacterMovementComponent.h"
#include "UObject/ConstructorHelpers.h"
#include "UObject/UObjectIterator.h"
#include "UnrealClient.h"
#include "Vaultborn.h"
#include "Weapons/VBWeapon.h"
#include "Weapons/VBWeaponComponent.h"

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
		TEXT("5 = sprint test on the open lane: jog, hold sprint, release, stop (also measures foot sliding).\n")
		TEXT("6 = look test: stand still, screenshots of the hero from the front, the side and the back.\n")
		TEXT("7 = weapon test: the sword put away, drawn, changing form and on the back, one screenshot each.\n")
		TEXT("8 = hair probe: a close-up of the hair while lighting parts are switched off one at a time.\n")
		TEXT("9 = level views: a screenshot of the game as it starts, then one through every camera actor tagged VBView.\n")
		TEXT("10 = preset sweep: Low to Cinematic at the start view, a screenshot and the measured frame time of each.\n")
		TEXT("11 = run to the level's goal (an actor tagged VBGoal): jump where the floor ends and when blocked.\n")
		TEXT("12 = the wall run of 2, from the level's test spot (an actor tagged VBTestWallRun, the wall on its left).\n")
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
	USkeletalMeshComponent* Face = AddSkinned(BodyLook->Face);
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
	if (VBCharacterCVars::FootSlide != 0 || VBCharacterCVars::AutoRun == 5)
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
	const float TargetForward = bMeshToWall ? Move->HangMeshForwardOffset : 0.f;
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
void AVBCharacter::AutoRunScreenshot(const TCHAR* Name, uint32 Bit)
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
	int32 Mode = VBCharacterCVars::AutoRun;
	if (Mode == 5)
	{
		TickAutoSprintTest();
		return;
	}
	if (Mode == 6)
	{
		TickAutoLookTest();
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
			UE_LOG(LogVaultborn, Display, TEXT("AutoRun: goal reached after %.1f s"), GetWorldTime() - 2.5f);
			return;
		}
		AutoRunDirection = ToGoal.GetSafeNormal2D();
		// What the player sees on the way: a picture every 3 seconds.
		if (GetWorldTime() - AutoRunSeriesTime >= 3.f && GetWorldTime() > 4.f)
		{
			AutoRunSeriesTime = GetWorldTime();
			const FString Name = FString::Printf(TEXT("VBAuto_Run_%02d"), ++AutoRunSeriesCount);
			FScreenshotRequest::RequestScreenshot(Name, false, false);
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
	if (GetWorldTime() < 2.5f)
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
		if (Mode == 11 && AutoRunGapJumpTime > 0.f && GetWorldTime() - AutoRunGapJumpTime > 0.3f)
		{
			AutoRunScreenshot(TEXT("Gap"), 8192);
		}
		return;
	}
	if (Mode == 11 && AutoRunGapJumpTime > 0.f)
	{
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: landed at X %.0f, %.2f s after the jump"), GetActorLocation().X, GetWorldTime() - AutoRunGapJumpTime);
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
				AutoRunGapJumpTime = GetWorldTime();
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
	const float T = GetWorldTime() - 2.5f;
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
		const UVBSwingingMeshComponent* Coat = nullptr;
		for (int32 Index = 0; Index < LookComponents.Num() && !Coat; ++Index)
		{
			Coat = Cast<UVBSwingingMeshComponent>(LookComponents[Index]);
		}
		UE_LOG(LogVaultborn, Display, TEXT("AutoRun: sprint test phase %s (speed %.0f, hand on the scabbard %.2f, ribbon leans %.0f degrees, coat tails %.0f cm from rest and %.0f cm up)"), PhaseNames[Phase],
			GetVBMovement()->Velocity.Size2D(), Anim ? Anim->GetWeaponRestAlpha() : -1.f, Sword ? Sword->GetRibbonLean() : -1.f,
			Coat ? Coat->GetSwingAtEnds() : -1.f, Coat ? Coat->GetLiftAtEnds() : 0.f);
		bSprintHeld = Phase == 1;
		UpdateWantsToSprint();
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
		AutoRunView((AutoRunShotsTaken & 256) != 0 ? 12.f : (AutoRunShotsTaken & 4096) != 0 ? 35.f : 90.f, 520.f, 0.f);
	}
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
	const float T = GetWorldTime() - 8.f;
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

void AVBCharacter::TickAutoLevelViews()
{
	// From world time 8 s (the level's materials and the hero's look have loaded by then): first the game as the
	// player gets it at the start, untouched. Then every camera the level holds for this purpose: a camera actor
	// tagged "VBView", the tag after it being the view's name; in the order of those names. 2.5 seconds per view,
	// the screenshot after 2: the lighting (Lumen) needs a moment on a new view before it has settled.
	static const FName ViewTag(TEXT("VBView"));
	const float StepSeconds = 2.5f;
	const float T = GetWorldTime() - 8.f;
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
		FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("VBAuto_%s"), *Name), false, false);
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
	const float T = GetWorldTime() - 8.f;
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
			FScreenshotRequest::RequestScreenshot(Name, false, false);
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

	const float T = GetWorldTime() - 8.f;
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
		FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("VBAuto_%s"), Step.Shot), false, false);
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
	const float T = GetWorldTime() - 8.f;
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
	const UVBCharacterMovementComponent* Move = GetVBMovement();
	static const FName Balls[2] = { TEXT("ball_l"), TEXT("ball_r") };
	if (Move->IsMovingOnGround())
	{
		for (int32 i = 0; i < 2; ++i)
		{
			const FVector Ball = GetMesh()->GetBoneLocation(Balls[i]);
			// What we read now is what the previous frame showed, so its time step is the previous one.
			if (bFootSlideHasPrev && FootSlidePrevDelta > 0.f)
			{
				FootSlideSamples.Add(FVector::Dist2D(Ball, FootSlidePrev[i]) / FootSlidePrevDelta);
			}
			FootSlidePrev[i] = Ball;
		}
		bFootSlideHasPrev = true;
	}
	else
	{
		bFootSlideHasPrev = false;
	}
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
		const float Slide = FootSlideSamples.Num() > 0 ? FootSlideSamples[FootSlideSamples.Num() / 10] : 0.f;
		UE_LOG(LogVaultborn, Display, TEXT("FootSlide: ground speed %.0f cm/s, planted foot slides %.0f cm/s (%d samples), left foot swings %.0f cm, lifts %.0f cm"),
			FootSlideSpeedSum / FMath::Max(FootSlideFrames, 1), Slide, FootSlideSamples.Num(),
			FootSwingMax.X - FootSwingMin.X, FootSwingMax.Z - FootSwingMin.Z);
		FootSlideSamples.Reset();
		FootSwingMin = FVector(BIG_NUMBER);
		FootSwingMax = FVector(-BIG_NUMBER);
		FootSlideTimer = 0.f;
		FootSlideSpeedSum = 0.f;
		FootSlideFrames = 0;
	}
}
#endif
