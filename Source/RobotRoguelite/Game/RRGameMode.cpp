#include "Game/RRGameMode.h"

#include "Combat/RRAttackTokenSubsystem.h"
#include "Engine/World.h"

void ARRGameMode::StartPlay()
{
	// Voor Super: die start BeginPlay van de actors, en een vijand mag van bij zijn begin een token vragen.
	if (URRAttackTokenSubsystem* Tokens = UWorld::GetSubsystem<URRAttackTokenSubsystem>(GetWorld()))
	{
		Tokens->SetSettings(AttackTokens);
	}

	Super::StartPlay();
}
