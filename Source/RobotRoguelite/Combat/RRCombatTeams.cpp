#include "Combat/RRCombatTeams.h"

#include "Combat/RRCombatTarget.h"
#include "GameFramework/Actor.h"

bool RRCombatTeams::CanTarget(ERRCombatTeam Attacker, ERRCombatTeam Target)
{
	switch (Attacker)
	{
	case ERRCombatTeam::Player:
		return Target != ERRCombatTeam::Player;
	case ERRCombatTeam::Enemy:
		return Target == ERRCombatTeam::Player;
	case ERRCombatTeam::None:
	default:
		return true;
	}
}

ERRCombatTeam RRCombatTeams::GetTeamOf(const AActor& Actor)
{
	const IRRCombatTarget* CombatTarget = Cast<IRRCombatTarget>(&Actor);
	return CombatTarget ? CombatTarget->GetCombatTeam() : ERRCombatTeam::None;
}
