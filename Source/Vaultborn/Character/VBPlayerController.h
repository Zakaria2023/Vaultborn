// Vaultborn - player controller: owns the input configuration and registers it with Enhanced Input.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "VBPlayerController.generated.h"

class UVBInputConfig;

UCLASS()
class VAULTBORN_API AVBPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	/** Returns the assigned input config, or builds the default one on first use. */
	UVBInputConfig* GetInputConfig();

protected:
	virtual void SetupInputComponent() override;

	/** Optional: assign a VB Input Config data asset to override the default bindings. */
	UPROPERTY(EditDefaultsOnly, Category = "Vaultborn|Input")
	TObjectPtr<UVBInputConfig> InputConfig;
};
