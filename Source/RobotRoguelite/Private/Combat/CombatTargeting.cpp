#include "Combat/CombatTargeting.h"

int32 FCombatTargeting::SelectBestTarget(const FVector& Origin, const FVector& DesiredDirection, TConstArrayView<FVector> Candidates, const FCombatTargetingParams& Params)
{
	const FVector Direction2D = FVector(DesiredDirection.X, DesiredDirection.Y, 0.f).GetSafeNormal();
	const bool bUseDirection = !Direction2D.IsNearlyZero();
	const float MaxDistance = FMath::Max(Params.MaxDistance, KINDA_SMALL_NUMBER);
	const float MaxAngle = FMath::Max(Params.MaxAngleDegrees, KINDA_SMALL_NUMBER);

	int32 BestIndex = INDEX_NONE;
	float BestScore = TNumericLimits<float>::Max();

	for (int32 Index = 0; Index < Candidates.Num(); ++Index)
	{
		const FVector ToTarget = FVector(Candidates[Index].X - Origin.X, Candidates[Index].Y - Origin.Y, 0.f);
		const float Distance = ToTarget.Size();
		if (Distance > Params.MaxDistance)
		{
			continue;
		}

		float AngleDegrees = 0.f;
		if (bUseDirection && Distance > KINDA_SMALL_NUMBER)
		{
			const float Cos = FMath::Clamp(FVector::DotProduct(Direction2D, ToTarget / Distance), -1.f, 1.f);
			AngleDegrees = FMath::RadiansToDegrees(FMath::Acos(Cos));
			if (AngleDegrees > Params.MaxAngleDegrees)
			{
				continue;
			}
		}

		const float Score = bUseDirection
								? Params.AngleWeight * (AngleDegrees / MaxAngle) + Params.DistanceWeight * (Distance / MaxDistance)
								: Distance;

		if (Score < BestScore)
		{
			BestScore = Score;
			BestIndex = Index;
		}
	}

	return BestIndex;
}

FTransform FCombatTargeting::ComputeWarpTransform(const FVector& AttackerLocation, const FVector& TargetLocation, float StopDistance, const FVector& FallbackForward)
{
	const FVector ToTarget = FVector(TargetLocation.X - AttackerLocation.X, TargetLocation.Y - AttackerLocation.Y, 0.f);
	const float Distance = ToTarget.Size();

	FVector Facing = Distance > KINDA_SMALL_NUMBER ? ToTarget / Distance : FVector(FallbackForward.X, FallbackForward.Y, 0.f).GetSafeNormal();
	if (Facing.IsNearlyZero())
	{
		Facing = FVector::ForwardVector;
	}

	FVector Location = AttackerLocation;
	if (Distance > StopDistance)
	{
		Location = FVector(TargetLocation.X, TargetLocation.Y, AttackerLocation.Z) - Facing * StopDistance;
	}

	return FTransform(Facing.Rotation(), Location);
}
