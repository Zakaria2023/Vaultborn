// Vaultborn - a chapter of the campaign as the game knows it.
//
// A level that is a chapter holds, placed by its build script (Tools/Unreal/build_fallen_kingdom.py):
//   AVBChapterInfo   one: which stage and chapter this is, its objective, and the height below which the hero has
//                    fallen from the route.
//   AVBCheckpoint    several: a space that counts as "passed" and the spot he is put back at.
//   AVBRoutePoint    the test pilot's way through the chapter (vb.Debug.AutoRun 17); nothing in play.
//
// UVBChapterSubsystem keeps what has been reached and writes it to the save file (UVBSaveGame):
// stage, chapter, last checkpoint, completed tutorials, story events, progression.
//
// A fall: AVBCharacter notices it (below AVBChapterInfo::FallLimitZ), fades the picture out, is put back at the
// last checkpoint with every traversal state cleared, and fades in again (AVBCharacter::UpdateFallRecovery).
//
// The save file is the slot "Vaultborn" (Saved/SaveGames/Vaultborn.sav). Command line:
//   -VBSaveSlot=Name   another slot (the tests use VaultbornTest, so they never touch the player's own)
//   -VBNewGame         begin the chapter from its start, whatever the save says

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Info.h"
#include "GameFramework/SaveGame.h"
#include "Subsystems/WorldSubsystem.h"
#include "VBChapter.generated.h"

class UBoxComponent;

/** What the game remembers between sessions. */
UCLASS()
class VAULTBORN_API UVBSaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	int32 Version = 1;

	UPROPERTY()
	FName Stage;

	UPROPERTY()
	FName Chapter;

	/** The level the checkpoint is in (its package name). */
	UPROPERTY()
	FString Level;

	UPROPERTY()
	FName LastCheckpoint;

	UPROPERTY()
	TArray<FName> CompletedTutorials;

	UPROPERTY()
	TArray<FName> StoryEvents;

	/** How far he has come: the highest checkpoint order reached in the chapter. */
	UPROPERTY()
	int32 Progression = 0;

	UPROPERTY()
	int32 Falls = 0;

	UPROPERTY()
	float PlaySeconds = 0.f;
};

/** One per chapter level: what this chapter is. */
UCLASS()
class VAULTBORN_API AVBChapterInfo : public AInfo
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vaultborn|Chapter")
	FName Stage;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vaultborn|Chapter")
	FName Chapter;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vaultborn|Chapter")
	FText Title;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vaultborn|Chapter")
	FText Objective;

	/** Below this height (cm) he has fallen from the route: fade, and back to the last checkpoint. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vaultborn|Chapter")
	float FallLimitZ = -100000.f;
};

/** A place the chapter remembers him at. The actor's own location and facing are where he is put back. */
UCLASS()
class VAULTBORN_API AVBCheckpoint : public AActor
{
	GENERATED_BODY()

public:
	AVBCheckpoint();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vaultborn|Chapter")
	FName CheckpointId;

	/** Checkpoints count upward along the route; one with a lower number never replaces a higher one. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vaultborn|Chapter")
	int32 Order = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vaultborn|Chapter")
	FText Title;

	/** Walking through this space passes the checkpoint. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vaultborn|Chapter")
	TObjectPtr<UBoxComponent> Box;

protected:
	virtual void BeginPlay() override;

	UFUNCTION()
	void OnBoxOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);
};

/** A point of the test pilot's route through a chapter (vb.Debug.AutoRun 17). */
UCLASS()
class VAULTBORN_API AVBRoutePoint : public AActor
{
	GENERATED_BODY()

public:
	AVBRoutePoint();

	UPROPERTY(EditAnywhere, Category = "Vaultborn|Route")
	int32 Order = 0;

	/** The runs that use this point, one letter each: A the main way, B the advanced way, C recovery. */
	UPROPERTY(EditAnywhere, Category = "Vaultborn|Route")
	FString Variants;

	/** On arriving: nothing, "Jump" (the jump key: a jump, a climb, a wall jump), "Fall" (the point is where he
	 *  falls to: it counts as reached once he has been put back at a checkpoint), "End" (the route is done). */
	UPROPERTY(EditAnywhere, Category = "Vaultborn|Route")
	FName Action;

	/** How he goes to this point: "Sprint", "Jog" or "Walk". */
	UPROPERTY(EditAnywhere, Category = "Vaultborn|Route")
	FName Gait;

	UPROPERTY(EditAnywhere, Category = "Vaultborn|Route")
	float Radius = 60.f;

	/** He stands this long here before he goes on (s). */
	UPROPERTY(EditAnywhere, Category = "Vaultborn|Route")
	float Wait = 0.f;

	/** A strip of pictures that begins when he arrives: its name, every which frame, how many. */
	UPROPERTY(EditAnywhere, Category = "Vaultborn|Route")
	FString Strip;

	UPROPERTY(EditAnywhere, Category = "Vaultborn|Route")
	int32 StripEvery = 2;

	UPROPERTY(EditAnywhere, Category = "Vaultborn|Route")
	int32 StripCount = 16;

	UPROPERTY(EditAnywhere, Category = "Vaultborn|Route")
	FString Note;
};

/** What has been reached in the chapter the world is, and the save file behind it. */
UCLASS()
class VAULTBORN_API UVBChapterSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	static UVBChapterSubsystem* Get(const UObject* WorldContext);

	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

	/** True in a level that holds an AVBChapterInfo. */
	bool HasChapter();
	const AVBChapterInfo* GetInfo();
	float GetFallLimitZ();

	/** The hero passed this checkpoint: remembered and saved (unless a later one already is). */
	void ReachCheckpoint(AVBCheckpoint* Checkpoint);
	AVBCheckpoint* GetLastCheckpoint();
	AVBCheckpoint* FindCheckpoint(FName Id);

	/** Where a fall puts him back: the last checkpoint. False before the first one. */
	bool GetRespawn(FTransform& OutTransform);

	/** Where the game begins when the save holds a checkpoint of this chapter (and -VBNewGame was not given). */
	bool GetResume(FTransform& OutTransform);

	/** Forgets the chapter's progress and writes that. */
	void NewGame();

	/** Each returns true the first time. */
	bool MarkTutorial(FName Tutorial);
	bool MarkStoryEvent(FName Event);
	bool HasTutorial(FName Tutorial);
	bool HasStoryEvent(FName Event);

	void CountFall();
	const UVBSaveGame* GetSave();
	static FString SlotName();

private:
	void Gather();
	void Write();

	bool bGathered = false;
	TWeakObjectPtr<AVBChapterInfo> Info;
	TArray<TWeakObjectPtr<AVBCheckpoint>> Checkpoints;
	TWeakObjectPtr<AVBCheckpoint> Last;

	UPROPERTY()
	TObjectPtr<UVBSaveGame> SaveData;
};
