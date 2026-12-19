#include "Combat/RRMoveset.h"

#include "Animation/AnimMontage.h"
#include "Misc/DataValidation.h"

#define LOCTEXT_NAMESPACE "RRMoveset"

bool FRRAttackConditions::Matches(const FRRAttackContext& Context) const
{
	const bool bHasDistanceLimit = MinTargetDistance > 0.f || MaxTargetDistance > 0.f;
	const bool bHasAngleLimit = MinTargetAngle > 0.f || MaxTargetAngle > 0.f;
	const bool bHasSideLimit = TargetSide != ERRTargetSide::Any;
	if (!bHasDistanceLimit && !bHasAngleLimit && !bHasSideLimit)
	{
		return true;
	}
	if (!Context.bHasTarget)
	{
		return false;
	}

	const bool bDistanceMatches = !bHasDistanceLimit
		|| (Context.TargetDistance >= MinTargetDistance && (MaxTargetDistance <= 0.f || Context.TargetDistance <= MaxTargetDistance));
	const bool bAngleMatches = !bHasAngleLimit
		|| (Context.TargetAngle >= MinTargetAngle && (MaxTargetAngle <= 0.f || Context.TargetAngle <= MaxTargetAngle));
	const bool bSideMatches = !bHasSideLimit || (TargetSide == ERRTargetSide::Left) == Context.bTargetOnLeft;
	return bDistanceMatches && bAngleMatches && bSideMatches;
}

const FRRAttackDefinition* URRMoveset::SelectAttack(int32 Step, const FRRAttackContext& Context) const
{
	if (!ComboSteps.IsValidIndex(Step))
	{
		return nullptr;
	}

	const TArray<FRRAttackDefinition>& Attacks = ComboSteps[Step].Attacks;
	for (const FRRAttackDefinition& Attack : Attacks)
	{
		if (Attack.Conditions.Matches(Context))
		{
			return &Attack;
		}
	}

	// De algemeenste aanval staat onderaan en speelt als niets anders past.
	return Attacks.IsEmpty() ? nullptr : &Attacks.Last();
}

TArray<FText> URRMoveset::FindProblems() const
{
	TArray<FText> Problems;
	if (ComboSteps.IsEmpty())
	{
		Problems.Add(LOCTEXT("NoSteps", "De moveset heeft geen stappen."));
	}

	for (int32 Step = 0; Step < ComboSteps.Num(); ++Step)
	{
		const TArray<FRRAttackDefinition>& Attacks = ComboSteps[Step].Attacks;
		if (Attacks.IsEmpty())
		{
			Problems.Add(FText::Format(LOCTEXT("StepWithoutAttacks", "Stap {0} heeft geen aanvallen."), Step));
		}

		for (int32 Index = 0; Index < Attacks.Num(); ++Index)
		{
			if (!Attacks[Index].Montage)
			{
				Problems.Add(FText::Format(LOCTEXT("AttackWithoutMontage", "Aanval {1} van stap {0} heeft geen montage."), Step, Index));
			}
		}
	}
	return Problems;
}

#if WITH_EDITOR
EDataValidationResult URRMoveset::IsDataValid(FDataValidationContext& Context) const
{
	EDataValidationResult Result = Super::IsDataValid(Context);

	const TArray<FText> Problems = FindProblems();
	for (const FText& Problem : Problems)
	{
		Context.AddError(Problem);
	}

	if (!Problems.IsEmpty())
	{
		return EDataValidationResult::Invalid;
	}
	return Result == EDataValidationResult::NotValidated ? EDataValidationResult::Valid : Result;
}
#endif

int32 RRCombo::ResolveComboStep(int32 PreviousStep, int32 NumSteps, bool bContinues)
{
	if (NumSteps <= 0)
	{
		return INDEX_NONE;
	}

	// Een vorige stap buiten de moveset hoort bij een andere moveset: dan begint de combo opnieuw.
	const bool bHasPreviousStep = PreviousStep >= 0 && PreviousStep < NumSteps;
	if (!bContinues || !bHasPreviousStep)
	{
		return 0;
	}
	return (PreviousStep + 1) % NumSteps;
}

#undef LOCTEXT_NAMESPACE
