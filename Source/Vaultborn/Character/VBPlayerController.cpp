// Vaultborn - player controller.

#include "Character/VBPlayerController.h"

#include "Character/VBInputConfig.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "InputMappingContext.h"
#include "Vaultborn.h"

UVBInputConfig* AVBPlayerController::GetInputConfig()
{
	if (!InputConfig)
	{
		InputConfig = UVBInputConfig::CreateDefault(this);
	}
	return InputConfig;
}

void AVBPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();

	if (!IsLocalPlayerController())
	{
		return;
	}

	UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer());
	UVBInputConfig* Config = GetInputConfig();
	if (Subsystem && Config && Config->MappingContext)
	{
		Subsystem->AddMappingContext(Config->MappingContext, 0);
	}
	else
	{
		UE_LOG(LogVaultborn, Error, TEXT("AVBPlayerController: could not register the input mapping context."));
	}
}
