#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "RobotRogueliteGameMode.generated.h"

/** Standaard-GameMode. Het spelerspersonage komt uit Config/DefaultGame.ini (PlayerPawnClass). */
UCLASS(Config = Game)
class ROBOTROGUELITE_API ARobotRogueliteGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ARobotRogueliteGameMode();

	virtual UClass* GetDefaultPawnClassForController_Implementation(AController* InController) override;

protected:
	/** Blueprint-subklasse van ARobotCharacter. Leeg of onvindbaar: DefaultPawnClass (de C++-klasse). */
	UPROPERTY(Config, EditDefaultsOnly, Category = "Classes")
	TSoftClassPtr<APawn> PlayerPawnClass;
};
