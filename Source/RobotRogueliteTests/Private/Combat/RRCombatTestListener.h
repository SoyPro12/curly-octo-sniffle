#pragma once

#include "CoreMinimal.h"
#include "Combat/RRCombatComponent.h"
#include "UObject/Object.h"
#include "RRCombatTestListener.generated.h"

/** Luistert in de tests naar een combat-component en onthoudt elke wissel van toestand en elke treffer, in volgorde. */
UCLASS(Transient)
class URRCombatTestListener : public UObject
{
	GENERATED_BODY()

public:
	struct FStateChange
	{
		ERRCombatState NewState = ERRCombatState::Free;
		ERRCombatState OldState = ERRCombatState::Free;
	};

	struct FReceivedHit
	{
		TWeakObjectPtr<AActor> Instigator;
		float Damage = 0.f;
		bool bDefeated = false;
		/** De toestand van het component op het moment van de melding. */
		ERRCombatState StateAtHit = ERRCombatState::Free;
	};

	void Listen(URRCombatComponent& Combat);

	/** De wissels als leesbare tekst, bijvoorbeeld "Free>Attacking Attacking>Staggered". */
	FString DescribeStateChanges() const;

	TArray<FStateChange> StateChanges;
	TArray<FReceivedHit> Hits;

private:
	UFUNCTION()
	void HandleStateChanged(URRCombatComponent* CombatComponent, ERRCombatState NewState, ERRCombatState OldState);

	UFUNCTION()
	void HandleHitReceived(URRCombatComponent* CombatComponent, AActor* Instigator, float Damage, bool bDefeated);
};
