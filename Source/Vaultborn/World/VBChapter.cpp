// Vaultborn - a chapter of the campaign: checkpoints, progress and the save file (see VBChapter.h).

#include "World/VBChapter.h"

#include "Character/VBCharacter.h"
#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Vaultborn.h"

// ---------------------------------------------------------------------------- checkpoint, route point

AVBCheckpoint::AVBCheckpoint()
{
	PrimaryActorTick.bCanEverTick = false;
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	Box->SetupAttachment(Root);
	Box->SetBoxExtent(FVector(60.f, 400.f, 300.f));
	// The actor stands where the hero's middle is when he is put back; the space reaches from the ground up.
	Box->SetRelativeLocation(FVector(0.f, 0.f, 200.f));
	Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Box->SetCollisionObjectType(ECC_WorldDynamic);
	Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	Box->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Box->SetGenerateOverlapEvents(true);
	Box->SetCanEverAffectNavigation(false);
}

void AVBCheckpoint::BeginPlay()
{
	Super::BeginPlay();
	Box->OnComponentBeginOverlap.AddDynamic(this, &AVBCheckpoint::OnBoxOverlap);
}

void AVBCheckpoint::OnBoxOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult)
{
	if (Cast<AVBCharacter>(OtherActor))
	{
		if (UVBChapterSubsystem* Chapter = UVBChapterSubsystem::Get(this))
		{
			Chapter->ReachCheckpoint(this);
		}
	}
}

AVBRoutePoint::AVBRoutePoint()
{
	PrimaryActorTick.bCanEverTick = false;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	SetActorEnableCollision(false);
}

// ---------------------------------------------------------------------------- the chapter

UVBChapterSubsystem* UVBChapterSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UVBChapterSubsystem>() : nullptr;
}

bool UVBChapterSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

FString UVBChapterSubsystem::SlotName()
{
	FString Slot;
	if (!FParse::Value(FCommandLine::Get(), TEXT("VBSaveSlot="), Slot) || Slot.IsEmpty())
	{
		Slot = TEXT("Vaultborn");
	}
	return Slot;
}

void UVBChapterSubsystem::Gather()
{
	if (bGathered)
	{
		return;
	}
	bGathered = true;
	UWorld* World = GetWorld();
	for (TActorIterator<AVBChapterInfo> It(World); It; ++It)
	{
		Info = *It;
		break;
	}
	for (TActorIterator<AVBCheckpoint> It(World); It; ++It)
	{
		Checkpoints.Add(*It);
	}
	Checkpoints.Sort([](const TWeakObjectPtr<AVBCheckpoint>& A, const TWeakObjectPtr<AVBCheckpoint>& B)
	{
		return A->Order < B->Order;
	});

	const FString Slot = SlotName();
	SaveData = UGameplayStatics::DoesSaveGameExist(Slot, 0) ? Cast<UVBSaveGame>(UGameplayStatics::LoadGameFromSlot(Slot, 0)) : nullptr;
	const bool bLoaded = SaveData != nullptr;
	if (!SaveData)
	{
		SaveData = NewObject<UVBSaveGame>(this);
	}
	if (Info.IsValid())
	{
		const bool bSameChapter = bLoaded && SaveData->Stage == Info->Stage && SaveData->Chapter == Info->Chapter;
		if (!bSameChapter)
		{
			// Another chapter's save (or none): this chapter begins fresh. What was learned stays learned.
			SaveData->Stage = Info->Stage;
			SaveData->Chapter = Info->Chapter;
			SaveData->LastCheckpoint = NAME_None;
			SaveData->Progression = 0;
		}
		SaveData->Level = World->GetOutermost()->GetName();
		Last = FindCheckpoint(SaveData->LastCheckpoint);
		UE_LOG(LogVaultborn, Display, TEXT("Chapter: %s %s, %d checkpoint(s), falls count below Z %.0f; save slot \"%s\" %s, last checkpoint %s"),
			*Info->Stage.ToString(), *Info->Chapter.ToString(), Checkpoints.Num(), Info->FallLimitZ, *Slot,
			bLoaded ? TEXT("loaded") : TEXT("new"), Last.IsValid() ? *Last->CheckpointId.ToString() : TEXT("none"));
	}
}

bool UVBChapterSubsystem::HasChapter()
{
	Gather();
	return Info.IsValid();
}

const AVBChapterInfo* UVBChapterSubsystem::GetInfo()
{
	Gather();
	return Info.Get();
}

float UVBChapterSubsystem::GetFallLimitZ()
{
	Gather();
	return Info.IsValid() ? Info->FallLimitZ : -BIG_NUMBER;
}

AVBCheckpoint* UVBChapterSubsystem::FindCheckpoint(FName Id)
{
	Gather();
	if (Id.IsNone())
	{
		return nullptr;
	}
	for (const TWeakObjectPtr<AVBCheckpoint>& Checkpoint : Checkpoints)
	{
		if (Checkpoint.IsValid() && Checkpoint->CheckpointId == Id)
		{
			return Checkpoint.Get();
		}
	}
	return nullptr;
}

AVBCheckpoint* UVBChapterSubsystem::GetLastCheckpoint()
{
	Gather();
	return Last.Get();
}

void UVBChapterSubsystem::ReachCheckpoint(AVBCheckpoint* Checkpoint)
{
	Gather();
	if (!Checkpoint || !Info.IsValid() || Last.Get() == Checkpoint)
	{
		return;
	}
	if (Last.IsValid() && Last->Order >= Checkpoint->Order)
	{
		return;   // he walked back through an earlier one
	}
	Last = Checkpoint;
	SaveData->LastCheckpoint = Checkpoint->CheckpointId;
	SaveData->Progression = FMath::Max(SaveData->Progression, Checkpoint->Order);
	SaveData->PlaySeconds = GetWorld()->GetTimeSeconds();
	Write();
	UE_LOG(LogVaultborn, Display, TEXT("Chapter: checkpoint %d \"%s\" reached at %.1f s; saved"), Checkpoint->Order, *Checkpoint->CheckpointId.ToString(), GetWorld()->GetTimeSeconds());
}

bool UVBChapterSubsystem::GetRespawn(FTransform& OutTransform)
{
	Gather();
	if (!Last.IsValid())
	{
		return false;
	}
	OutTransform = FTransform(FRotator(0.f, Last->GetActorRotation().Yaw, 0.f), Last->GetActorLocation());
	return true;
}

bool UVBChapterSubsystem::GetResume(FTransform& OutTransform)
{
	if (FParse::Param(FCommandLine::Get(), TEXT("VBNewGame")))
	{
		Gather();
		if (Info.IsValid() && Last.IsValid())
		{
			NewGame();
		}
		return false;
	}
	return GetRespawn(OutTransform);
}

void UVBChapterSubsystem::NewGame()
{
	Gather();
	if (!Info.IsValid())
	{
		return;
	}
	Last = nullptr;
	SaveData->LastCheckpoint = NAME_None;
	SaveData->Progression = 0;
	SaveData->Falls = 0;
	SaveData->PlaySeconds = 0.f;
	SaveData->CompletedTutorials.Reset();
	SaveData->StoryEvents.Reset();
	Write();
	UE_LOG(LogVaultborn, Display, TEXT("Chapter: a new game; the save is cleared"));
}

bool UVBChapterSubsystem::MarkTutorial(FName Tutorial)
{
	Gather();
	if (Tutorial.IsNone() || SaveData->CompletedTutorials.Contains(Tutorial))
	{
		return false;
	}
	SaveData->CompletedTutorials.Add(Tutorial);
	Write();
	return true;
}

bool UVBChapterSubsystem::MarkStoryEvent(FName Event)
{
	Gather();
	if (Event.IsNone() || SaveData->StoryEvents.Contains(Event))
	{
		return false;
	}
	SaveData->StoryEvents.Add(Event);
	Write();
	return true;
}

bool UVBChapterSubsystem::HasTutorial(FName Tutorial)
{
	Gather();
	return SaveData->CompletedTutorials.Contains(Tutorial);
}

bool UVBChapterSubsystem::HasStoryEvent(FName Event)
{
	Gather();
	return SaveData->StoryEvents.Contains(Event);
}

void UVBChapterSubsystem::CountFall()
{
	Gather();
	++SaveData->Falls;
}

const UVBSaveGame* UVBChapterSubsystem::GetSave()
{
	Gather();
	return SaveData;
}

void UVBChapterSubsystem::Write()
{
	if (!Info.IsValid())
	{
		return;   // not a chapter: nothing of this level is worth remembering
	}
	if (!UGameplayStatics::SaveGameToSlot(SaveData, SlotName(), 0))
	{
		UE_LOG(LogVaultborn, Warning, TEXT("Chapter: the save file \"%s\" could not be written"), *SlotName());
	}
}
