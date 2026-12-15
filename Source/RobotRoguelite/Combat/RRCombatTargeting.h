#pragma once

#include "CoreMinimal.h"

/** Plek en kijkrichting waar een aanval de aanvaller moet afleveren. */
struct FRRWarpPoint
{
	FVector Location = FVector::ZeroVector;
	FRotator Rotation = FRotator::ZeroRotator;
};

/**
 * Rekenfuncties voor doelkeuze en warp.
 * Ze kennen geen wereld en geen actors, zodat ze zonder editor of level te testen zijn.
 * Afstanden zijn in centimeter en worden in het horizontale vlak gemeten.
 */
namespace RRCombatTargeting
{
	/**
	 * Kiest de dichtste kandidaat binnen MaxDistance van de aanvaller.
	 * Kandidaten die meer dan MaxHeightDifference hoger of lager staan, tellen niet mee: die staan op een ander niveau.
	 * @return index in CandidateLocations, of INDEX_NONE als niets binnen bereik staat.
	 */
	ROBOTROGUELITE_API int32 SelectNearestTarget(const FVector& AttackerLocation, TConstArrayView<FVector> CandidateLocations, float MaxDistance, float MaxHeightDifference);

	/**
	 * Berekent waar de aanvaller moet uitkomen om het doelwit te raken: op StandOffDistance voor het doelwit,
	 * op de lijn tussen beide, met het gezicht naar het doelwit en op zijn eigen hoogte.
	 * Staat de aanvaller al dichterbij, dan blijft hij staan en draait hij alleen.
	 */
	ROBOTROGUELITE_API FRRWarpPoint ComputeWarpPoint(const FVector& AttackerLocation, const FRotator& AttackerRotation, const FVector& TargetLocation, float StandOffDistance);
}
