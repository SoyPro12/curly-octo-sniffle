#include "Combat/RRCombatTestListener.h"

void URRCombatTestListener::Listen(URRCombatComponent& Combat)
{
	Combat.OnCombatStateChanged.AddDynamic(this, &URRCombatTestListener::HandleStateChanged);
	Combat.OnHitReceived.AddDynamic(this, &URRCombatTestListener::HandleHitReceived);
	Combat.OnCounterWindowChanged.AddDynamic(this, &URRCombatTestListener::HandleCounterWindowChanged);
}

FString URRCombatTestListener::DescribeStateChanges() const
{
	const UEnum* States = StaticEnum<ERRCombatState>();
	return FString::JoinBy(StateChanges, TEXT(" "), [States](const FStateChange& Change) {
		return States->GetNameStringByValue(static_cast<int64>(Change.OldState)) + TEXT(">") + States->GetNameStringByValue(static_cast<int64>(Change.NewState));
	});
}

void URRCombatTestListener::HandleStateChanged(URRCombatComponent* CombatComponent, ERRCombatState NewState, ERRCombatState OldState)
{
	StateChanges.Add({NewState, OldState});
}

void URRCombatTestListener::HandleHitReceived(URRCombatComponent* CombatComponent, AActor* Instigator, float Damage, bool bDefeated)
{
	Hits.Add({Instigator, Damage, bDefeated, CombatComponent->GetCombatState()});
}

void URRCombatTestListener::HandleCounterWindowChanged(URRCombatComponent* CombatComponent, bool bOpen)
{
	CounterWindowChanges.Add(bOpen);
}
