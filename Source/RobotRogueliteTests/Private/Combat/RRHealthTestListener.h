#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "RRHealthTestListener.generated.h"

class AActor;
class URRHealthComponent;

/**
 * Luistert in de tests naar een levenscomponent en telt wat er gemeld wordt. Een UObject, omdat de meldingen dynamic
 * delegates zijn (bindbaar vanuit Blueprint) en die alleen aan UFUNCTIONs binden.
 */
UCLASS(Transient)
class URRHealthTestListener : public UObject
{
	GENERATED_BODY()

public:
	void Listen(URRHealthComponent& Health);

	int32 ChangedCount = 0;
	float LastNewHealth = 0.f;
	float LastDelta = 0.f;
	UPROPERTY()
	TObjectPtr<AActor> LastInstigator;

	int32 MaxChangedCount = 0;
	float LastMaxHealth = 0.f;

	int32 DefeatedCount = 0;
	UPROPERTY()
	TObjectPtr<AActor> DefeatedBy;

	/** Groter dan nul: doet bij de eerste melding zelf nog zoveel schade, zoals een bloeding of een "execute"-upgrade later. */
	float FollowUpDamage = 0.f;

	/** Zet het doelwit terug zodra het op nul komt, zoals een "tweede leven"-upgrade later. */
	bool bResetWhenEmptied = false;

private:
	UFUNCTION()
	void HandleHealthChanged(URRHealthComponent* HealthComponent, AActor* Instigator, float NewHealth, float Delta);

	UFUNCTION()
	void HandleMaxHealthChanged(URRHealthComponent* HealthComponent, float NewMaxHealth);

	UFUNCTION()
	void HandleDefeated(URRHealthComponent* HealthComponent, AActor* Instigator);
};
