#include "Combat/RRHitReaction.h"

#include "Animation/AnimMontage.h"

ERRHitDirection RRHitReaction::ClassifyHitDirection(const FVector& VictimForward, const FVector& StrikeDirection)
{
	const FVector Strike = StrikeDirection.GetSafeNormal2D();
	if (Strike.IsNearlyZero())
	{
		return ERRHitDirection::Front;
	}

	// Zelfde rechterkant als AActor::GetActorRightVector voor een rechtopstaande actor.
	const FVector Forward = VictimForward.GetSafeNormal2D();
	const FVector Right = FVector::CrossProduct(FVector::UpVector, Forward);

	// Positief: de slag beweegt mee met de kijkrichting (komt van achteren) of naar rechts (komt van links).
	const double AlongForward = FVector::DotProduct(Forward, Strike);
	const double AlongRight = FVector::DotProduct(Right, Strike);

	if (FMath::Abs(AlongForward) >= FMath::Abs(AlongRight))
	{
		return AlongForward > 0.0 ? ERRHitDirection::Back : ERRHitDirection::Front;
	}
	return AlongRight > 0.0 ? ERRHitDirection::Left : ERRHitDirection::Right;
}

UAnimMontage* RRHitReaction::ChooseMontage(const TMap<ERRHitDirection, TObjectPtr<UAnimMontage>>& Montages, const FVector& VictimForward, const FVector& StrikeDirection)
{
	const ERRHitDirection Direction = ClassifyHitDirection(VictimForward, StrikeDirection);
	if (const TObjectPtr<UAnimMontage>* Montage = Montages.Find(Direction); Montage && *Montage)
	{
		return *Montage;
	}

	// De algemeenste reactie is die van voor.
	const TObjectPtr<UAnimMontage>* Front = Montages.Find(ERRHitDirection::Front);
	return Front ? Front->Get() : nullptr;
}
