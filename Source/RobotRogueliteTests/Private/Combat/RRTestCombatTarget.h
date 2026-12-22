#pragma once

#include "CoreMinimal.h"
#include "Combat/RRCombatTarget.h"
#include "GameFramework/Actor.h"
#include "Templates/Function.h"
#include "RRTestCombatTarget.generated.h"

class UCapsuleComponent;

/**
 * Doelwit voor de tests: even groot als de trainingspop, onthoudt elke treffer die het krijgt en kan weigeren gekozen te
 * worden. Zo zien de tests wat de aanvaller doorgeeft, los van wat een pop met de treffer doet.
 */
UCLASS(Transient, NotBlueprintable)
class ARRTestCombatTarget : public AActor, public IRRCombatTarget
{
	GENERATED_BODY()

public:
	ARRTestCombatTarget();

	//~ Begin IRRCombatTarget
	virtual FVector GetCombatTargetLocation() const override { return GetActorLocation(); }
	virtual ERRCombatTeam GetCombatTeam() const override { return Team; }
	virtual bool CanBeTargetedBy(const AActor& Attacker) const override { return bTargetable; }
	virtual bool ReceiveHit(const FRRHitInfo& Hit) override;
	//~ End IRRCombatTarget

	/** False: het doelwit weigert elke aanvaller, zoals een verslagen pop. Het team telt hier niet mee: dat past de aanvaller zelf toe. */
	bool bTargetable = true;

	/** De kant waarvoor het doelwit vecht. */
	ERRCombatTeam Team = ERRCombatTeam::None;

	/** Elke treffer die ReceiveHit kreeg, in volgorde. */
	TArray<FRRHitInfo> ReceivedHits;

	/** Loopt na elke treffer, bijvoorbeeld om de aanval van de aanvaller af te breken zoals een counter later. */
	TFunction<void()> OnReceivedHit;

private:
	UPROPERTY()
	TObjectPtr<UCapsuleComponent> Capsule;
};
