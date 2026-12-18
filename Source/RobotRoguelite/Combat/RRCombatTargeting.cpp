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

bool RRCombatTargeting::IsNeutralDirection(const FVector& Direction)
{
	return Direction.SizeSquared2D() < FMath::Square(NeutralDirectionTolerance);
}

double RRCombatTargeting::ComputeHorizontalAngle(const FVector& From, const FVector& Direction, const FVector& To)
{
	const FVector Facing = FVector(Direction.X, Direction.Y, 0.0).GetSafeNormal();
	const FVector ToTarget = FVector(To.X - From.X, To.Y - From.Y, 0.0);
	if (Facing.IsZero() || ToTarget.SizeSquared() < FMath::Square(SameSpotDistance))
	{
		// Geen richting om mee te vergelijken: een doelwit op de plek van de aanvaller ligt in elke kegel.
		return 0.0;
	}

	return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Facing, ToTarget.GetSafeNormal()), -1.0, 1.0)));
}

bool RRCombatTargeting::IsOnLeft(const FVector& From, const FVector& Direction, const FVector& To)
{
	// Z omhoog, X vooruit, Y rechts: een negatieve Z van het kruisproduct is links.
	const double Cross = Direction.X * (To.Y - From.Y) - Direction.Y * (To.X - From.X);
	return Cross < 0.0;
}

TOptional<double> RRCombatTargeting::ScoreTargetInDirection(const FVector& AttackerLocation, const FVector& Direction, const FVector& CandidateLocation, const FTargetSelectionSettings& Settings)
{
	if (FMath::Abs(CandidateLocation.Z - AttackerLocation.Z) > static_cast<double>(Settings.MaxHeightDifference))
	{
		return {};
	}

	const double Distance = FVector::Dist2D(AttackerLocation, CandidateLocation);
	if (Distance > static_cast<double>(Settings.MaxDistance))
	{
		return {};
	}

	const double Angle = ComputeHorizontalAngle(AttackerLocation, Direction, CandidateLocation);
	const double ConeHalfAngle = static_cast<double>(Settings.ConeHalfAngle);
	if (Angle > ConeHalfAngle + ConeEdgeTolerance || ConeHalfAngle <= 0.0)
	{
		return {};
	}

	const double MaxDistance = static_cast<double>(Settings.MaxDistance);
	// Binnen de marge op de rand telt het doelwit als op de rand: geen negatieve hoekscore.
	const double AngleScore = FMath::Max(1.0 - Angle / ConeHalfAngle, 0.0);
	const double DistanceScore = MaxDistance > 0.0 ? 1.0 - Distance / MaxDistance : 1.0;
	return static_cast<double>(Settings.AngleWeight) * AngleScore + static_cast<double>(Settings.DistanceWeight) * DistanceScore;
}

int32 RRCombatTargeting::SelectTargetInDirection(const FVector& AttackerLocation, const FVector& Direction, TConstArrayView<FVector> CandidateLocations, const FTargetSelectionSettings& Settings)
{
	if (IsNeutralDirection(Direction))
	{
		return SelectNearestTarget(AttackerLocation, CandidateLocations, Settings.MaxDistance, Settings.MaxHeightDifference);
	}

	// Scores en afstanden die zo weinig verschillen, zijn gelijk. Zo geven twee doelwitten in spiegelbeeld altijd het
	// eerste in de lijst, ook als de afronding ze een fractie anders maakt.
	constexpr double ScoreTolerance = 1.e-6;
	constexpr double DistanceTolerance = 1.e-3;

	int32 BestIndex = INDEX_NONE;
	double BestScore = 0.0;
	double BestDistance = 0.0;
	for (int32 Index = 0; Index < CandidateLocations.Num(); ++Index)
	{
		const TOptional<double> Score = ScoreTargetInDirection(AttackerLocation, Direction, CandidateLocations[Index], Settings);
		if (!Score.IsSet())
		{
			continue;
		}

		const double Distance = FVector::Dist2D(AttackerLocation, CandidateLocations[Index]);
		const bool bFirst = BestIndex == INDEX_NONE;
		const bool bHigherScore = Score.GetValue() > BestScore + ScoreTolerance;
		const bool bSameScoreButCloser = FMath::Abs(Score.GetValue() - BestScore) <= ScoreTolerance && Distance < BestDistance - DistanceTolerance;
		if (bFirst || bHigherScore || bSameScoreButCloser)
		{
			BestIndex = Index;
			BestScore = Score.GetValue();
			BestDistance = Distance;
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
