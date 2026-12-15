#include "Combat/RRCombatTargeting.h"

int32 RRCombatTargeting::SelectNearestTarget(const FVector& AttackerLocation, TConstArrayView<FVector> CandidateLocations, float MaxDistance, float MaxHeightDifference)
{
	int32 BestIndex = INDEX_NONE;
	double BestDistanceSquared = FMath::Square(static_cast<double>(MaxDistance));

	for (int32 Index = 0; Index < CandidateLocations.Num(); ++Index)
	{
		if (FMath::Abs(CandidateLocations[Index].Z - AttackerLocation.Z) > static_cast<double>(MaxHeightDifference))
		{
			continue;
		}

		const double DistanceSquared = FVector::DistSquared2D(AttackerLocation, CandidateLocations[Index]);
		if (DistanceSquared <= BestDistanceSquared)
		{
			BestDistanceSquared = DistanceSquared;
			BestIndex = Index;
		}
	}

	return BestIndex;
}

FRRWarpPoint RRCombatTargeting::ComputeWarpPoint(const FVector& AttackerLocation, const FRotator& AttackerRotation, const FVector& TargetLocation, float StandOffDistance)
{
	FRRWarpPoint Result;
	Result.Location = AttackerLocation;
	Result.Rotation = AttackerRotation;

	const FVector ToTarget = (TargetLocation - AttackerLocation).GetSafeNormal2D();
	if (ToTarget.IsNearlyZero())
	{
		// Aanvaller en doelwit staan boven op elkaar: er is geen richting om naartoe te draaien of te bewegen.
		return Result;
	}

	Result.Rotation = FRotator(0.0, ToTarget.Rotation().Yaw, 0.0);

	const double Distance = FVector::Dist2D(AttackerLocation, TargetLocation);
	const double TravelDistance = Distance - static_cast<double>(StandOffDistance);
	if (TravelDistance > 0.0)
	{
		Result.Location = AttackerLocation + ToTarget * TravelDistance;
	}

	return Result;
}
