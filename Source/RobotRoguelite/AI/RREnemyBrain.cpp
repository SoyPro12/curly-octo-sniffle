#include "AI/RREnemyBrain.h"

#include "Math/RandomStream.h"

namespace
{
	/** De looprichting langs de ring, met lengte 1. Van boven gezien draait Unreal met de klok mee van X naar Y. */
	FVector ComputeOrbitHeading(const RREnemyBrain::FMoveContext& Context)
	{
		const FVector ToTarget = (Context.TargetLocation - Context.Location).GetSafeNormal2D();
		return FVector(ToTarget.Y, -ToTarget.X, 0.0) * Context.OrbitDirection;
	}

	/** Houdt de ring aan, loopt erlangs en wijkt uit voor buren. */
	FVector ComputeCircleInput(const RREnemyBrain::FMoveContext& Context, const FRREnemyTuning& Tuning)
	{
		const FVector ToTarget = (Context.TargetLocation - Context.Location).GetSafeNormal2D();

		// Naar de ring toe, van buiten en van binnen: hoe verder ernaast, hoe sneller, tot volle snelheid op CircleTolerance.
		const double RingError = FVector::Dist2D(Context.Location, Context.TargetLocation) - Tuning.CircleRadius;
		FVector Input = ToTarget * FMath::Clamp(RingError / FMath::Max(Tuning.CircleTolerance, 1.f), -1.0, 1.0);

		// Erlangs.
		Input += ComputeOrbitHeading(Context) * Tuning.StrafeInputScale;

		// Weg van elke buur die te dicht staat: hoe dichter, hoe harder. Op precies dezelfde plek is er geen richting.
		for (const FVector& Neighbour : Context.Neighbours)
		{
			const double Distance = FVector::Dist2D(Context.Location, Neighbour);
			if (Distance < Tuning.SeparationDistance)
			{
				Input += (Context.Location - Neighbour).GetSafeNormal2D() * (1.0 - Distance / Tuning.SeparationDistance);
			}
		}
		return Input.GetClampedToMaxSize2D(1.0);
	}
}

bool RREnemyBrain::ShouldEngage(double Distance, const FRREnemyTuning& Tuning)
{
	return Distance <= Tuning.EngageDistance;
}

ERREnemyState RREnemyBrain::ChooseApproachOrCircle(ERREnemyState Current, double Distance, const FRREnemyTuning& Tuning)
{
	const double Slack = Current == ERREnemyState::Circle ? 2.0 * Tuning.CircleTolerance : Tuning.CircleTolerance;
	return Distance <= Tuning.CircleRadius + Slack ? ERREnemyState::Circle : ERREnemyState::Approach;
}

FVector RREnemyBrain::ComputeMoveInput(ERREnemyState State, const FMoveContext& Context, const FRREnemyTuning& Tuning)
{
	switch (State)
	{
	case ERREnemyState::Approach:
		return (Context.TargetLocation - Context.Location).GetSafeNormal2D();
	case ERREnemyState::Circle:
	case ERREnemyState::Recover:
		return ComputeCircleInput(Context, Tuning);
	default:
		return FVector::ZeroVector;
	}
}

bool RREnemyBrain::ShouldReverseOrbit(const FMoveContext& Context, const FRREnemyTuning& Tuning)
{
	const FVector Heading = ComputeOrbitHeading(Context);
	bool bAhead = false;
	bool bBehind = false;
	for (const FVector& Neighbour : Context.Neighbours)
	{
		if (FVector::Dist2D(Context.Location, Neighbour) < Tuning.SeparationDistance)
		{
			const double Along = FVector::DotProduct(Neighbour - Context.Location, Heading);
			bAhead |= Along > 0.0;
			bBehind |= Along < 0.0;
		}
	}
	return bAhead && !bBehind;
}

bool RREnemyBrain::CanStartAttack(const FAttackContext& Context, const FRREnemyTuning& Tuning)
{
	return Context.bTargetAttackable && Context.bInSight && Context.Distance <= Tuning.AttackRange && FMath::Abs(Context.HeightDifference) <= Context.MaxHeightDifference;
}

float RREnemyBrain::DrawAttackInterval(const FRandomStream& RandomStream, const FRREnemyTuning& Tuning)
{
	return RandomStream.FRandRange(Tuning.MinAttackInterval, FMath::Max(Tuning.MinAttackInterval, Tuning.MaxAttackInterval));
}
