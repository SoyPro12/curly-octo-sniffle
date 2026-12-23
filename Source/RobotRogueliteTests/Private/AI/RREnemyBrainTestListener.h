#pragma once

#include "CoreMinimal.h"
#include "AI/RREnemyBrainComponent.h"
#include "UObject/Object.h"
#include "RREnemyBrainTestListener.generated.h"

/** Luistert in de tests naar een brein en onthoudt elke wissel van toestand, in volgorde en met het tijdstip. */
UCLASS(Transient)
class URREnemyBrainTestListener : public UObject
{
	GENERATED_BODY()

public:
	struct FStateChange
	{
		ERREnemyState NewState = ERREnemyState::Idle;
		ERREnemyState OldState = ERREnemyState::Idle;
		double Time = 0.0;
	};

	void Listen(URREnemyBrainComponent& Brain);

	/** De wissels als leesbare tekst, bijvoorbeeld "Idle>Approach Approach>Circle". */
	FString DescribeStateChanges() const;

	/** Hoe vaak de vijand in State kwam. */
	int32 CountEntered(ERREnemyState State) const;

	TArray<FStateChange> StateChanges;

private:
	UFUNCTION()
	void HandleStateChanged(URREnemyBrainComponent* Brain, ERREnemyState NewState, ERREnemyState OldState);
};
