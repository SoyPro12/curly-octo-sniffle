#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "RRCombatTarget.generated.h"

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class URRCombatTarget : public UInterface
{
	GENERATED_BODY()
};

/**
 * Alles wat een aanval als doelwit kan kiezen: de trainingsdummy nu, vijanden en klonen later.
 * Het combat-component zoekt actors met deze interface en weet verder niets over hun klasse.
 */
class ROBOTROGUELITE_API IRRCombatTarget
{
	GENERATED_BODY()

public:
	/** Plek van het doelwit in de wereld. Aanvallers warpen tot op hun aanvalsafstand van dit punt. */
	virtual FVector GetCombatTargetLocation() const = 0;

	/**
	 * False als Attacker dit doelwit niet mag kiezen, bijvoorbeeld omdat het uitgeschakeld is of aan dezelfde kant vecht.
	 * Vijanden en klonen gebruiken hetzelfde combat-component als de speler, dus het doelwit beslist wie het mag aanvallen.
	 */
	virtual bool CanBeTargetedBy(const AActor& Attacker) const { return true; }
};
