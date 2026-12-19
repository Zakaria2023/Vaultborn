// Vaultborn - a set of rigid meshes worn on a skeleton: a blockout costume, a weapon carried on the back.
//
// Data only. AVBCharacter::ApplyCostume creates one static mesh component per piece and attaches it to
// the piece's bone. The asset is written by Tools/Unreal/import_ren_blockout.py from the Blender export.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "VBAttachmentSet.generated.h"

class UMaterialInterface;
class UStaticMesh;

USTRUCT(BlueprintType)
struct FVBAttachment
{
	GENERATED_BODY()

	/**
	 * The piece. It is modelled in the body mesh's own space in its reference pose (origin between the feet),
	 * not in the bone's space, so one Blender scene holds the whole costume where it sits on the body.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attachment")
	TObjectPtr<UStaticMesh> Mesh = nullptr;

	/** The bone the piece follows. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attachment")
	FName Bone = NAME_None;
};

UCLASS(BlueprintType)
class VAULTBORN_API UVBAttachmentSet : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attachments")
	TArray<FVBAttachment> Pieces;

	/** Optional: replaces every material of the body mesh (for example dark cloth under the costume pieces). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attachments")
	TObjectPtr<UMaterialInterface> BodyMaterial = nullptr;
};
