// Vaultborn - default game mode.

#include "Core/VBGameMode.h"

#include "Character/VBCharacter.h"
#include "Character/VBPlayerController.h"

AVBGameMode::AVBGameMode()
{
	DefaultPawnClass = AVBCharacter::StaticClass();
	PlayerControllerClass = AVBPlayerController::StaticClass();
}
