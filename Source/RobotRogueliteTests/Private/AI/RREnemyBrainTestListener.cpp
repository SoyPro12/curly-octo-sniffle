#include "AI/RREnemyBrainTestListener.h"

#include "Algo/Count.h"
#include "Engine/World.h"

void URREnemyBrainTestListener::Listen(URREnemyBrainComponent& Brain)
{
	Brain.OnEnemyStateChanged.AddDynamic(this, &URREnemyBrainTestListener::HandleStateChanged);
}

FString URREnemyBrainTestListener::DescribeStateChanges() const
{
	const UEnum* States = StaticEnum<ERREnemyState>();
	return FString::JoinBy(StateChanges, TEXT(" "), [States](const FStateChange& Change) {
		return States->GetNameStringByValue(static_cast<int64>(Change.OldState)) + TEXT(">") + States->GetNameStringByValue(static_cast<int64>(Change.NewState));
	});
}

int32 URREnemyBrainTestListener::CountEntered(ERREnemyState State) const
{
	return Algo::CountIf(StateChanges, [State](const FStateChange& Change) { return Change.NewState == State; });
}

void URREnemyBrainTestListener::HandleStateChanged(URREnemyBrainComponent* Brain, ERREnemyState NewState, ERREnemyState OldState)
{
	StateChanges.Add({NewState, OldState, Brain->GetWorld()->GetTimeSeconds()});
}
