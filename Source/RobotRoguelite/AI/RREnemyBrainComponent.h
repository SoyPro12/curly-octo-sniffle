#pragma once

#include "CoreMinimal.h"
#include "AI/RREnemyBrain.h"
#include "Components/ActorComponent.h"
#include "Math/RandomStream.h"
#include "RREnemyBrainComponent.generated.h"

class ACharacter;
class URRCombatComponent;
class URREnemyBrainComponent;
enum class ERRCombatState : uint8;

/** De vijand is van toestand veranderd. */
DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FRREnemyStateChangedSignature, URREnemyBrainComponent*, Brain, ERREnemyState, NewState, ERREnemyState, OldState);

/**
 * Het brein van een vijand: gaat op zijn doelwit af, cirkelt eromheen, vraagt een token aan de aanvalsmanager, kondigt zijn
 * aanval aan en valt aan. Het rekenwerk staat in RREnemyBrain; de aanval, de treffers en het countervenster zitten in het
 * URRCombatComponent van de eigenaar.
 *
 * Een token en een open countervenster horen alleen bij Telegraph en Attack: elke andere toestand geeft ze terug.
 * De eigenaar moet een ACharacter met een URRCombatComponent zijn.
 */
UCLASS(ClassGroup = (Combat), meta = (BlueprintSpawnableComponent))
class ROBOTROGUELITE_API URREnemyBrainComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URREnemyBrainComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	UFUNCTION(BlueprintPure, Category = "Combat|Enemy")
	ERREnemyState GetState() const { return State; }

	UPROPERTY(BlueprintAssignable, Category = "Combat|Enemy")
	FRREnemyStateChangedSignature OnEnemyStateChanged;

	/**
	 * Kiest zelf het doelwit, bijvoorbeeld in een test. Null: de vijand heeft geen doelwit en staat stil.
	 * Zonder deze oproep is het doelwit de pawn van de eerste speler, ook als die van pawn wisselt.
	 */
	void SetTarget(AActor* NewTarget);

	AActor* GetTarget() const { return Target.Get(); }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Enemy")
	FRREnemyTuning Tuning;

	/**
	 * Zaadje voor de wachttijden en de looprichting op de ring: met hetzelfde zaadje verloopt alles hetzelfde.
	 * 0: elke vijand krijgt een eigen, toevallig zaadje, zodat vijanden van dezelfde klasse niet gelijk lopen.
	 */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Enemy")
	int32 RandomSeed = 0;

private:
	/** Zet het doelwit en zoekt zijn combat-component op. */
	void AssignTarget(AActor* NewTarget);

	/** De overgangen die op afstand en tijd wachten. Wat het combat-component meldt, komt binnen via HandleCombatStateChanged. */
	void UpdateState();

	/** Bewegingsinvoer voor deze frame, of in Telegraph de draai naar het doelwit. */
	void UpdateMovement(float DeltaTime);

	/** Op de ring: vraagt een token als de wachttijd om is en een aanval kan, en kondigt de aanval aan als hij het krijgt. */
	void TryStartTelegraph(double Distance);

	/** Na de aankondiging. Start de aanval niet, dan gaat de vijand meteen door naar Recover. */
	void StartAttack();

	/** Zet de toestand, ruimt op wat er niet bij hoort (token, countervenster, wachttijd) en meldt de wissel als laatste. */
	void SetState(ERREnemyState NewState);

	/** Token terug en countervenster dicht. Doet niets als er geen van beide is. */
	void GiveUpTurn();

	/** Geraakt, verslagen, weer vrij, of klaar met de aanval. */
	UFUNCTION()
	void HandleCombatStateChanged(URRCombatComponent* CombatComponent, ERRCombatState NewCombatState, ERRCombatState OldCombatState);

	/** True als er een doelwit is dat de vijand mag aanvallen. Een verslagen doelwit weigert zelf. */
	bool IsTargetAttackable() const;

	/** Horizontale afstand (cm) tot het doelwit. Er moet een doelwit zijn. */
	double GetDistanceToTarget() const;

	/** De plaatsen van de andere vijanden binnen SeparationDistance die nog rechtstaan. */
	TArray<FVector, TInlineAllocator<8>> FindNeighbours() const;

	double GetTimeSeconds() const;

	UPROPERTY(Transient)
	TObjectPtr<ACharacter> OwnerCharacter;

	UPROPERTY(Transient)
	TObjectPtr<URRCombatComponent> Combat;

	TWeakObjectPtr<AActor> Target;

	/** Het combat-component van het doelwit, om te zien wie het aanvalt. Null als het er geen heeft. */
	TWeakObjectPtr<const URRCombatComponent> TargetCombat;

	/** True zodra SetTarget het doelwit koos: het volgt dan niet meer de eerste speler. */
	bool bHasChosenTarget = false;

	ERREnemyState State = ERREnemyState::Idle;

	/** Tijdstip (s) waarop de huidige toestand begon. */
	double StateStartTime = 0.0;

	/**
	 * Tijdstip (s) waarop de vijand weer een token mag vragen. Leeg tot hij op de ring komt. Loopt door als hij zijn doelwit
	 * achterna moet: anders zou een speler die blijft bewegen, nooit aangevallen worden.
	 */
	TOptional<double> NextAttackTime;

	FRandomStream RandomStream;

	/** Zie RREnemyBrain::FMoveContext::OrbitDirection. Keert om als een andere vijand in de weg staat. */
	double OrbitDirection = 1.0;
};
