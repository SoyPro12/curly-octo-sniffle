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

	/** Grenzen en gewichten voor de doelkeuze met een stickrichting. */
	struct FTargetSelectionSettings
	{
		/** Grootste horizontale afstand (cm) tot een kandidaat. */
		float MaxDistance = 600.f;

		/** Grootste hoogteverschil (cm) met een kandidaat. */
		float MaxHeightDifference = 150.f;

		/** Halve openingshoek (graden) van de kegel rond de stickrichting. */
		float ConeHalfAngle = 60.f;

		/** Gewicht van de hoek in de score: hoe dichter bij de stickrichting, hoe hoger. */
		float AngleWeight = 1.f;

		/** Gewicht van de afstand in de score: hoe dichter bij de aanvaller, hoe hoger. */
		float DistanceWeight = 0.5f;
	};

	/** Een stickrichting (horizontaal) die korter is dan dit, telt als neutraal. */
	constexpr double NeutralDirectionTolerance = 1.e-4;

	/** Een doelwit dat horizontaal dichter dan dit (cm) bij de aanvaller staat, heeft hoek 0: het ligt in elke kegel. */
	constexpr double SameSpotDistance = 1.0;

	/** Marge (graden) op de rand van de kegel: de afronding van de hoek mag een doelwit precies op de rand niet uitsluiten. */
	constexpr double ConeEdgeTolerance = 0.01;

	/** True als Direction horizontaal (bijna) nul is: de speler stuurt niet. */
	ROBOTROGUELITE_API bool IsNeutralDirection(const FVector& Direction);

	/**
	 * Horizontale hoek (graden, 0 tot 180) tussen Direction en de richting van From naar To.
	 * Staat To horizontaal dichter dan SameSpotDistance bij From, of is Direction (bijna) nul, dan is de hoek 0.
	 */
	ROBOTROGUELITE_API double ComputeHorizontalAngle(const FVector& From, const FVector& Direction, const FVector& To);

	/** True als To horizontaal links van Direction ligt, gezien vanaf From. Recht ervoor of erachter: false. */
	ROBOTROGUELITE_API bool IsOnLeft(const FVector& From, const FVector& Direction, const FVector& To);

	/**
	 * Score van één kandidaat voor de stickrichting Direction:
	 * AngleWeight * (1 - hoek / ConeHalfAngle) + DistanceWeight * (1 - afstand / MaxDistance), hoek en afstand horizontaal.
	 * @return geen waarde als de kandidaat buiten bereik, op een ander niveau of buiten de kegel staat.
	 */
	ROBOTROGUELITE_API TOptional<double> ScoreTargetInDirection(const FVector& AttackerLocation, const FVector& Direction, const FVector& CandidateLocation, const FTargetSelectionSettings& Settings);

	/**
	 * Kiest het doelwit in de stickrichting Direction: de kandidaat in de kegel met de hoogste score (zie
	 * ScoreTargetInDirection). Bij een gelijke score het dichtste, en is ook dat gelijk, het eerste in de lijst.
	 * Direction hoeft niet genormaliseerd te zijn; is ze (bijna) nul, dan is het resultaat dat van SelectNearestTarget.
	 * @return index in CandidateLocations, of INDEX_NONE als niets in de kegel en binnen bereik staat.
	 */
	ROBOTROGUELITE_API int32 SelectTargetInDirection(const FVector& AttackerLocation, const FVector& Direction, TConstArrayView<FVector> CandidateLocations, const FTargetSelectionSettings& Settings);

	/**
	 * Berekent waar de aanvaller moet uitkomen om het doelwit te raken: op StandOffDistance voor het doelwit,
	 * op de lijn tussen beide, met het gezicht naar het doelwit en op zijn eigen hoogte.
	 * Staat de aanvaller al dichterbij, dan blijft hij staan en draait hij alleen.
	 */
	ROBOTROGUELITE_API FRRWarpPoint ComputeWarpPoint(const FVector& AttackerLocation, const FRotator& AttackerRotation, const FVector& TargetLocation, float StandOffDistance);
}
