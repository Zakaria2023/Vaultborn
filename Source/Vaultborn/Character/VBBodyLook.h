// Vaultborn - the visible body of a character when it is not the driver mesh itself: a MetaHuman.
//
// A MetaHuman is several skinned meshes (body, face, clothes) plus hair grooms. Our animation runs on the
// UE5 mannequin skeleton, whose bones have the same names, so the mannequin stays as the hidden "driver"
// and every part follows its pose (AVBCharacter::ApplyBodyLook). A part may also carry chains of loose bones
// that swing (the hero's coat tails; UVBSwingingMeshComponent). Data only; written by
// Tools/Unreal/setup_ren_look.py (the hero) and Tools/Unreal/setup_kellan.py (the earlier stand-in).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "VBBodyLook.generated.h"

class UGroomAsset;
class UGroomBindingAsset;
class UMaterialInterface;
class USkeletalMesh;

/** A rod that loose chains must stay out of (a thigh, a shin): between two bones of the part's own mesh. */
USTRUCT(BlueprintType)
struct FVBSwingBlocker
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blocker")
	FName FromBone;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blocker")
	FName ToBone;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blocker", meta = (ClampMin = "0", Units = "cm"))
	float FromRadius = 8.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blocker", meta = (ClampMin = "0", Units = "cm"))
	float ToRadius = 8.f;
};

/** How the chains of loose bones of a part (coat tails) hang and swing. */
USTRUCT(BlueprintType)
struct FVBClothSwing
{
	GENERATED_BODY()

	/**
	 * Bones named <prefix>_<half><chain>_<link> are loose, e.g. tail_a03_2: half is one letter (chains of one
	 * half are joined side by side like one sheet of cloth), chain and link are numbers counted from 0, link 0
	 * hangs from the body and the last link is the chain's free end. None: nothing swings, the part only follows.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Swing")
	FName BonePrefix;

	/**
	 * The air holds a moving chain back, the harder the faster it moves (by the square of the speed). This is the
	 * speed at which the air pulls as hard as the chain's own weight: running that fast, tails trail behind at
	 * 45 degrees; at half of it they hardly lift (14 degrees). 0: no air.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Swing", meta = (ClampMin = "0", Units = "cm/s"))
	float TrailSpeed = 700.f;

	/** Part of its swinging against the body a chain loses each second: heavy leather settles quickly. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Swing", meta = (ClampMin = "0"))
	float SwingDamping = 3.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Swing", meta = (ClampMin = "0"))
	float GravityScale = 1.f;

	/** How far a chain's free end may be from where it hangs at rest. Higher up the chain may move less. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Swing", meta = (ClampMin = "0", Units = "cm"))
	float MaxSwing = 60.f;

	/**
	 * How far a chain may bend from one link to the next: leather bends, it does not fold. A leg that pushes
	 * the hem swings the whole strip out, it does not tuck the hem up.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Swing", meta = (ClampMin = "5", ClampMax = "120", Units = "deg"))
	float MaxBend = 35.f;

	/** How far a chain's free end may come in toward the body from where it hangs at rest. Higher up: less. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Swing", meta = (ClampMin = "0", Units = "cm"))
	float MaxInward = 4.f;

	/**
	 * How much of the speed a leg (or the body behind the cloth) pushes a chain with stays in the chain:
	 * 0 = the cloth lies on the leg and slides off it, 1 = it is kicked away like a ball.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Swing", meta = (ClampMin = "0", ClampMax = "1"))
	float Bounce = 0.15f;

	/** The chains stay this far off the blockers. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Swing", meta = (ClampMin = "0", Units = "cm"))
	float BlockerGap = 1.5f;

	/** The legs. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Swing")
	TArray<FVBSwingBlocker> Blockers;
};

/** One skinned mesh of the look. */
USTRUCT(BlueprintType)
struct FVBSkinnedPart
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Part")
	TObjectPtr<USkeletalMesh> Mesh = nullptr;

	/** Set (a bone prefix) when the mesh carries chains of loose bones that swing: a coat with tails. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Part")
	FVBClothSwing Swing;

	/**
	 * Materials by slot, replacing the mesh's own; an empty entry keeps the mesh's material.
	 * MetaHuman meshes are shared between characters: this character's skin and cloth colours live here.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Part")
	TArray<TObjectPtr<UMaterialInterface>> Materials;
};

/** One hair groom of the look. */
USTRUCT(BlueprintType)
struct FVBGroom
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Groom")
	TObjectPtr<UGroomAsset> Groom = nullptr;

	/** Ties the groom to the face mesh so it follows the skin. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Groom")
	TObjectPtr<UGroomBindingAsset> Binding = nullptr;

	/** Materials by slot (the hair colour), replacing the groom's own; an empty entry keeps the groom's. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Groom")
	TArray<TObjectPtr<UMaterialInterface>> Materials;
};

UCLASS(BlueprintType)
class VAULTBORN_API UVBBodyLook : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	FVBSkinnedPart Body;

	/**
	 * True when the clothes cover every part of the body mesh. The hero's coat, trousers, boots and gloves do:
	 * his head and neck are the face mesh. The body is then not drawn at all; under the clothes it could only
	 * poke through them when he moves.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	bool bBodyCovered = false;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	FVBSkinnedPart Face;

	/** Torso, legs, feet. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	TArray<FVBSkinnedPart> Clothes;

	/** Hair, eyebrows, eyelashes, beard: attached to the face. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	TArray<FVBGroom> Grooms;

	/**
	 * Detail level every groom is held at: 0 = full strands. -1 lets each groom choose by its size on screen.
	 * A MetaHuman built at reduced quality keeps only some groom levels (1, 3, 5, 7) and relies on its
	 * Blueprint's LOD sync to pick them; left to choose alone, the groom lands on an empty level and the hair
	 * vanishes at a distance. The hero is always near the camera, so strands throughout.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "-1"))
	int32 HairDetailLevel = 0;
};
