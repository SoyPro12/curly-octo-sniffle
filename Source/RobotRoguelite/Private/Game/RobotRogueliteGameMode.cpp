#include "Game/RobotRogueliteGameMode.h"

#include "Characters/RobotCharacter.h"
#include "RobotRoguelite.h"

ARobotRogueliteGameMode::ARobotRogueliteGameMode()
{
	DefaultPawnClass = ARobotCharacter::StaticClass();
}

UClass* ARobotRogueliteGameMode::GetDefaultPawnClassForController_Implementation(AController* InController)
{
	if (!PlayerPawnClass.IsNull())
	{
		if (UClass* Loaded = PlayerPawnClass.LoadSynchronous())
		{
			return Loaded;
		}
		UE_LOG(LogRobotRoguelite, Warning, TEXT("PlayerPawnClass %s niet gevonden, val terug op %s."), *PlayerPawnClass.ToString(), *GetNameSafe(DefaultPawnClass));
	}
	return Super::GetDefaultPawnClassForController_Implementation(InController);
}
