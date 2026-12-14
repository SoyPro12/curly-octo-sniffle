#pragma once

#include "CoreMinimal.h"
#include "CombatTargeting.generated.h"

/** Instellingen voor de doelselectie van een aanval. */
USTRUCT(BlueprintType)
struct ROBOTROGUELITE_API FCombatTargetingParams
{
	GENERATED_BODY()

	/** Vijanden verder dan deze afstand (cm, horizontaal) worden genegeerd. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Targeting", meta = (ClampMin = "0"))
	float MaxDistance = 800.f;

	/** Halve openingshoek (graden) rond de gewenste richting. Alleen gebruikt als er een richting is. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Targeting", meta = (ClampMin = "0", ClampMax = "180"))
	float MaxAngleDegrees = 75.f;

	/** Gewicht van de hoek in de score (lager = beter). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Targeting", meta = (ClampMin = "0"))
	float AngleWeight = 0.6f;

	/** Gewicht van de afstand in de score (lager = beter). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Targeting", meta = (ClampMin = "0"))
	float DistanceWeight = 0.4f;
};

/**
 * Pure rekenfuncties voor freeflow-aanvallen, los van actors en de wereld zodat ze testbaar zijn.
 * Alles werkt in het horizontale vlak (Z wordt genegeerd).
 */
struct ROBOTROGUELITE_API FCombatTargeting
{
	/**
	 * Kiest het beste doelwit uit Candidates.
	 * Zonder richting (nulvector) wint het dichtstbijzijnde doelwit binnen MaxDistance.
	 * Met richting tellen alleen doelwitten binnen de kegel, gescoord op hoek en afstand.
	 * @return index in Candidates, of INDEX_NONE als er geen geldig doelwit is.
	 */
	static int32 SelectBestTarget(const FVector& Origin, const FVector& DesiredDirection, TConstArrayView<FVector> Candidates, const FCombatTargetingParams& Params);

	/**
	 * Berekent waar de aanvaller moet uitkomen: StopDistance voor het doelwit, met het gezicht naar het doelwit.
	 * Staat de aanvaller al dichter dan StopDistance, dan blijft hij staan (geen warp achteruit) en draait hij alleen.
	 * Z blijft die van de aanvaller. Liggen beide punten op elkaar, dan blijft FallbackForward de kijkrichting.
	 */
	static FTransform ComputeWarpTransform(const FVector& AttackerLocation, const FVector& TargetLocation, float StopDistance, const FVector& FallbackForward);
};
