#pragma once

#include "CoreMinimal.h"
#include "RRCombatTeams.generated.h"

class AActor;

/** Kant waarvoor een actor vecht. Bepaalt samen met IRRCombatTarget::CanBeTargetedBy wie wie mag aanvallen. */
UENUM(BlueprintType)
enum class ERRCombatTeam : uint8
{
	/** Geen kant: de trainingspop, of een actor die geen doelwit is. */
	None,
	Player,
	Enemy
};

/** De teamregel, zonder wereld, zodat ze zonder level te testen is. */
namespace RRCombatTeams
{
	/**
	 * True als een aanvaller van team Attacker een doelwit van team Target mag kiezen en raken. Een aanvaller zonder team
	 * mag alles, de speler alles behalve zijn eigen team, en een vijand alleen de speler: hij laat trainingspoppen met rust.
	 */
	ROBOTROGUELITE_API bool CanTarget(ERRCombatTeam Attacker, ERRCombatTeam Target);

	/** Het team van een actor met IRRCombatTarget. Elke andere actor heeft geen team (None). */
	ROBOTROGUELITE_API ERRCombatTeam GetTeamOf(const AActor& Actor);
}
