#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "CombatTargetInterface.generated.h"

UINTERFACE(MinimalAPI, Blueprintable)
class UCombatTargetInterface : public UInterface
{
	GENERATED_BODY()
};

/** Alles wat de speler kan aanvallen (trainingspop, later vijanden en klonen) implementeert dit. */
class ROBOTROGUELITE_API ICombatTargetInterface
{
	GENERATED_BODY()

public:
	/** Mag dit doelwit nu gekozen worden? Bijvoorbeeld false als het neergeslagen of dood is. */
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Combat")
	bool IsTargetable() const;
};
