// Vaultborn - the visible body of a character when it is not the driver mesh itself: a MetaHuman.
//
// A MetaHuman is several skinned meshes (body, face, clothes) plus hair grooms. Our animation runs on the
// UE5 mannequin skeleton, whose bones have the same names, so the mannequin stays as the hidden "driver"
// and every part follows its pose (AVBCharacter::ApplyBodyLook). Data only; written by
// Tools/Unreal/setup_kellan.py.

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

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	FVBSkinnedPart Face;

	/** Torso, legs, feet. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	TArray<FVBSkinnedPart> Clothes;

	/** Hair, eyebrows, eyelashes, beard: attached to the face. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	TArray<FVBGroom> Grooms;
};
