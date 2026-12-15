#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "RRGameMode.generated.h"

/**
 * GameMode van de game. Nog leeg: de afgeleide Blueprint kiest het spelerspersonage en de controller.
 * De wave-manager en het portaal komen hier in fase 6.
 */
UCLASS(Abstract)
class ROBOTROGUELITE_API ARRGameMode : public AGameModeBase
{
	GENERATED_BODY()
};
