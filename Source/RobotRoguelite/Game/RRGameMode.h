#pragma once

#include "CoreMinimal.h"
#include "Combat/RRAttackTokens.h"
#include "GameFramework/GameModeBase.h"
#include "RRGameMode.generated.h"

/**
 * GameMode van de game. De afgeleide Blueprint kiest het spelerspersonage en de controller, en stelt de aanvalsmanager af.
 * De wave-manager en het portaal komen hier in fase 6.
 */
UCLASS(Abstract)
class ROBOTROGUELITE_API ARRGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	//~ Begin AGameModeBase
	virtual void StartPlay() override;
	//~ End AGameModeBase

protected:
	/** Hoeveel vijanden tegelijk mogen aanvallen, en hoe snel na elkaar. Gaat bij de start van het spel naar URRAttackTokenSubsystem. */
	UPROPERTY(EditDefaultsOnly, Category = "Combat")
	FRRAttackTokenSettings AttackTokens;
};
