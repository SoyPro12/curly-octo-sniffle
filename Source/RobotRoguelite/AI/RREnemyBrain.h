#pragma once

#include "CoreMinimal.h"
#include "RREnemyBrain.generated.h"

struct FRandomStream;

/** Wat een vijand aan het doen is. De overgangen staan in URREnemyBrainComponent. */
UENUM(BlueprintType)
enum class ERREnemyState : uint8
{
	/** Staat stil tot zijn doelwit dichtbij genoeg komt. */
	Idle,
	/** Loopt recht naar het doelwit. */
	Approach,
	/** Houdt de ring rond het doelwit aan en wacht op zijn beurt. */
	Circle,
	/** Kondigt zijn aanval aan: staat stil, draait naar het doelwit, en het countervenster staat open. */
	Telegraph,
	Attack,
	/** Na zijn aanval: beweegt zoals in Circle, maar vraagt nog geen token. */
	Recover,
	/** Geraakt. */
	Staggered,
	/** Verslagen. Hieruit komt hij niet terug. */
	Defeated
};

/** De afstelling van een vijand: afstanden, snelheid op de ring en timing. */
USTRUCT(BlueprintType)
struct ROBOTROGUELITE_API FRREnemyTuning
{
	GENERATED_BODY()

	/** Komt het doelwit binnen deze afstand (cm), dan gaat de vijand erop af. Daarna blijft hij betrokken, hoe ver het ook wegloopt. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0.0", Units = "cm"))
	float EngageDistance = 1200.f;

	/** Straal (cm) van de ring rond het doelwit waarop de vijand op zijn beurt wacht. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0.0", Units = "cm"))
	float CircleRadius = 350.f;

	/**
	 * Speling (cm) op de ring. De vijand cirkelt vanaf CircleRadius plus één keer deze waarde en gaat pas weer op zijn doelwit af
	 * voorbij CircleRadius plus twee keer. Zo ver van de ring loopt hij er op volle snelheid naar terug.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "1.0", Units = "cm"))
	float CircleTolerance = 50.f;

	/** Hoe snel de vijand rond zijn doelwit loopt, als deel van zijn loopsnelheid. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float StrafeInputScale = 0.4f;

	/** Op de ring wijkt de vijand uit voor andere vijanden die dichter dan dit (cm) bij hem staan. 0: hij wijkt niet uit. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0.0", Units = "cm"))
	float SeparationDistance = 150.f;

	/** Grootste afstand (cm) tot het doelwit om een aanval aan te kondigen. Hou ze onder MaxWarpDistance van het combat-component. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0.0", Units = "cm"))
	float AttackRange = 450.f;

	/** Zo lang (s) kondigt de vijand zijn aanval aan. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0.0", Units = "s"))
	float TelegraphDuration = 0.6f;

	/** Zo lang (s) na zijn aanval begint de vijand niet aan een volgende wachttijd. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0.0", Units = "s"))
	float RecoverDuration = 1.f;

	/** Kortste wachttijd (s) op de ring voor een aanval. De vijand trekt telkens een toevallige waarde tussen de kortste en de langste. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0.0", Units = "s"))
	float MinAttackInterval = 1.5f;

	/** Langste wachttijd (s) op de ring voor een aanval. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0.0", Units = "s"))
	float MaxAttackInterval = 4.f;

	/** Kreeg de vijand geen token, dan vraagt hij het na zoveel tijd (s) opnieuw. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0.0", Units = "s"))
	float TokenRetryInterval = 0.5f;
};

/**
 * Het rekenwerk van het brein, zonder wereld en zonder actors, zodat het zonder level te testen is.
 * Afstanden zijn in centimeter en worden horizontaal gemeten. Bewegingsinvoer is horizontaal en hoogstens 1 lang.
 */
namespace RREnemyBrain
{
	/** Waar de vijand staat tegenover zijn doelwit en de andere vijanden. */
	struct FMoveContext
	{
		FVector Location = FVector::ZeroVector;
		FVector TargetLocation = FVector::ZeroVector;

		/** Andere vijanden in de buurt. Wie verder dan SeparationDistance staat, telt niet. */
		TConstArrayView<FVector> Neighbours;

		/** Kant waarlangs de vijand rond zijn doelwit loopt, van boven gezien: 1 met de klok mee, -1 ertegen in. */
		double OrbitDirection = 1.0;
	};

	/** Wat telt om een aanval te mogen beginnen. */
	struct FAttackContext
	{
		/** Horizontale afstand (cm) tot het doelwit. */
		double Distance = 0.0;

		/** Hoeveel hoger (positief) of lager (negatief) het doelwit staat (cm). */
		double HeightDifference = 0.0;

		/** Grootste hoogteverschil (cm) waarover de aanval een doelwit kiest: MaxTargetHeightDifference van het combat-component. */
		double MaxHeightDifference = 0.0;

		bool bInSight = false;
		bool bTargetAttackable = false;
	};

	/** True als een vijand die nog stilstaat, op een doelwit op Distance afgaat. */
	ROBOTROGUELITE_API bool ShouldEngage(double Distance, const FRREnemyTuning& Tuning);

	/**
	 * Approach of Circle, naargelang de afstand. Tussen CircleRadius plus één en plus twee keer CircleTolerance blijft Current
	 * gelden, zodat een vijand op de grens niet elke frame wisselt.
	 */
	ROBOTROGUELITE_API ERREnemyState ChooseApproachOrCircle(ERREnemyState Current, double Distance, const FRREnemyTuning& Tuning);

	/** De bewegingsinvoer in State: naar het doelwit in Approach, op de ring in Circle en Recover, en nul in elke andere toestand. */
	ROBOTROGUELITE_API FVector ComputeMoveInput(ERREnemyState State, const FMoveContext& Context, const FRREnemyTuning& Tuning);

	/**
	 * True als de vijand op de ring beter omkeert: een buur binnen SeparationDistance staat voor hem in zijn looprichting. Zonder
	 * omkeren houdt het uitwijken twee vijanden die elkaar tegemoet lopen, tegenover elkaar stil.
	 * Staat er ook een buur achter hem, dan keert hij niet om: hij zou elke frame van richting wisselen.
	 */
	ROBOTROGUELITE_API bool ShouldReverseOrbit(const FMoveContext& Context, const FRREnemyTuning& Tuning);

	/** True als een aanval nu mag beginnen, los van de wachttijd en het token. */
	ROBOTROGUELITE_API bool CanStartAttack(const FAttackContext& Context, const FRREnemyTuning& Tuning);

	/** Trekt een nieuwe wachttijd (s) voor een aanval, tussen MinAttackInterval en MaxAttackInterval. */
	ROBOTROGUELITE_API float DrawAttackInterval(const FRandomStream& RandomStream, const FRREnemyTuning& Tuning);
}
