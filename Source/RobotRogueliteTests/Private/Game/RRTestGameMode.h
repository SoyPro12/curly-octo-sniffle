#pragma once

#include "CoreMinimal.h"
#include "Game/RRGameMode.h"
#include "RRTestGameMode.generated.h"

/** ARRGameMode is abstract; deze subklasse is te spawnen en laat de test de afstelling kiezen, zoals een Blueprint dat doet. */
UCLASS(Transient, NotBlueprintable)
class ARRTestGameMode : public ARRGameMode
{
	GENERATED_BODY()

public:
	void SetAttackTokens(const FRRAttackTokenSettings& NewAttackTokens) { AttackTokens = NewAttackTokens; }
};
