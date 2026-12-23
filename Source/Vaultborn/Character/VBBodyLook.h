// Vaultborn - the visible body of a character when it is not the driver mesh itself: a MetaHuman.
//
// A MetaHuman is several skinned meshes (body, face, clothes) plus hair grooms. Our animation runs on the
// UE5 mannequin skeleton, whose bones have the same names, so the mannequin stays as the hidden "driver"
// and every part follows its pose (AVBCharacter::ApplyBodyLook). Data only; written by
// Tools/Unreal/setup_ren_look.py (the hero) and Tools/Unreal/setup_kellan.py (the earlier stand-in).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "VBBodyLook.generated.h"

class UGroomAsset;
class UGroomBindingAsset;
class UMaterialInterface;
class USkeletalMesh;

/** One skinned mesh of the look. */
USTRUCT(BlueprintType)
struct FVBSkinnedPart
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Part")
	TObjectPtr<USkeletalMesh> Mesh = nullptr;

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
