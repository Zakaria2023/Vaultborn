// Small helpers for the project's own editor scripts (Tools/Unreal/*.py). Nothing in the game calls them.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "VBDevLibrary.generated.h"

class UMaterial;

UCLASS()
class VAULTBORN_API UVBDevLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Lets an editor script empty the graph of a material that was loaded while the engine started.
	 *
	 * The hero's class loads his look asset in its constructor, and that pulls in his materials. Everything loaded
	 * that early is kept forever by the engine (it is put in the "root set"), and the editor's own "delete all
	 * nodes" function refuses such nodes with a crash. This takes the nodes of ONE material out of the root set, so
	 * that a script can delete them and build the graph again. Returns how many nodes it released. Does nothing in
	 * the packaged game.
	 */
	UFUNCTION(BlueprintCallable, Category = "Vaultborn|Dev")
	static int32 ReleaseMaterialGraph(UMaterial* Material);
};
