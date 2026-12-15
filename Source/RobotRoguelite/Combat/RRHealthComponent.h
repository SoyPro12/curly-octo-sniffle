#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "RRHealthComponent.generated.h"

class URRHealthComponent;

/**
 * Levenspunten veranderd. Delta is de werkelijk toegepaste verandering, na het afkappen op nul en het maximum.
 * Past een luisteraar zelf de levenspunten aan, dan volgt een geneste melding; luisteraars daarna kunnen de oudere
 * waarde nog krijgen. Lees GetHealth() voor de actuele waarde.
 */
DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(FRRHealthChangedSignature, URRHealthComponent*, HealthComponent, AActor*, Instigator, float, NewHealth, float, Delta);

/** Het maximum is veranderd, bijvoorbeeld na een upgrade. Een healthbar heeft dit nodig voor haar verhouding. */
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FRRMaxHealthChangedSignature, URRHealthComponent*, HealthComponent, float, NewMaxHealth);

/** De levenspunten zijn op nul gekomen. Komt één keer, tot ResetHealth het doelwit terugzet. */
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FRRDefeatedSignature, URRHealthComponent*, HealthComponent, AActor*, Instigator);

/**
 * Levenspunten van alles wat geraakt kan worden: de trainingspop nu, vijanden, de speler en klonen later.
 *
 * Het patroon komt uit Tom Looman's Action Roguelike (RogueAttributeSet en RogueActionComponent): één component houdt
 * de waarde bij, past veranderingen toe via één functie en meldt ze, zodat UI, hit-reacties en de GameMode luisteren in
 * plaats van zelf te rekenen. Bewust eenvoudiger dan zijn attributensysteem; die rol neemt GAS later over (fase 7–8).
 *
 * Intern telt het component de opgelopen schade. Zo start een Blueprint-subklasse met een ander maximum meteen met
 * volle levenspunten, zonder initialisatie in BeginPlay.
 */
UCLASS(ClassGroup = (Combat), meta = (BlueprintSpawnableComponent))
class ROBOTROGUELITE_API URRHealthComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URRHealthComponent();

	/**
	 * Past de levenspunten aan: negatief is schade, positief is genezing. Het resultaat blijft tussen nul en het maximum.
	 * Een verslagen doelwit verandert niet meer; ResetHealth zet het terug. NaN en oneindig worden genegeerd.
	 * @return de werkelijk toegepaste verandering, nul als er niets veranderde.
	 */
	UFUNCTION(BlueprintCallable, Category = "Combat|Health")
	float ApplyHealthChange(AActor* Instigator, float Delta);

	/** Zet de levenspunten terug op het maximum, ook na een nederlaag. */
	UFUNCTION(BlueprintCallable, Category = "Combat|Health")
	void ResetHealth();

	/**
	 * Nieuw maximum, bijvoorbeeld na een upgrade. Vult niet vanzelf bij; staan de levenspunten hoger, dan worden ze
	 * afgekapt en gemeld. Het maximum is minstens 1; NaN en oneindig worden genegeerd.
	 */
	UFUNCTION(BlueprintCallable, Category = "Combat|Health")
	void SetMaxHealth(float NewMaxHealth);

	UFUNCTION(BlueprintPure, Category = "Combat|Health")
	float GetHealth() const { return MaxHealth - DamageTaken; }

	UFUNCTION(BlueprintPure, Category = "Combat|Health")
	float GetMaxHealth() const { return MaxHealth; }

	/**
	 * Hoe vol de levenspunten zijn: 1 bij vol, 0 bij verslagen, altijd tussen 0 en 1. Berekend uit GetHealth() en
	 * GetMaxHealth(), zonder eigen toestand. Wie de verhouding wil volgen, luistert naar OnHealthChanged en
	 * OnMaxHealthChanged.
	 */
	UFUNCTION(BlueprintPure, Category = "Combat|Health")
	float GetHealthFraction() const;

	UFUNCTION(BlueprintPure, Category = "Combat|Health")
	bool IsDefeated() const { return GetHealth() <= 0.f; }

	UPROPERTY(BlueprintAssignable, Category = "Combat|Health")
	FRRHealthChangedSignature OnHealthChanged;

	UPROPERTY(BlueprintAssignable, Category = "Combat|Health")
	FRRMaxHealthChangedSignature OnMaxHealthChanged;

	UPROPERTY(BlueprintAssignable, Category = "Combat|Health")
	FRRDefeatedSignature OnDefeated;

private:
	UPROPERTY(EditDefaultsOnly, Category = "Combat|Health", meta = (ClampMin = "1.0"))
	float MaxHealth = 100.f;

	/** Opgelopen schade, tussen nul en MaxHealth. */
	UPROPERTY(VisibleInstanceOnly, Transient, Category = "Combat|Health")
	float DamageTaken = 0.f;
};
