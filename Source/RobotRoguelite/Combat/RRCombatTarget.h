#pragma once

#include "CoreMinimal.h"
#include "Combat/RRCombatTeams.h"
#include "UObject/Interface.h"
#include "RRCombatTarget.generated.h"

/** Eén treffer van een slag op een doelwit. Het doelwit beslist zelf wat de slag doet (zie IRRCombatTarget::ReceiveHit). */
struct FRRHitInfo
{
	/** Wie slaat. Komt als instigator in de meldingen van de levenspunten. */
	TWeakObjectPtr<AActor> Instigator;

	/** Schade van de aanval, uit de moveset. */
	float Damage = 0.f;

	/** Horizontale richting waarin de slag beweegt, van de aanvaller naar het doelwit, met lengte 1. */
	FVector StrikeDirection = FVector::ForwardVector;

	/** Plek in de wereld waar de slag het doelwit raakt. */
	FVector HitLocation = FVector::ZeroVector;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class URRCombatTarget : public UInterface
{
	GENERATED_BODY()
};

/**
 * Alles wat een aanval als doelwit kan kiezen: de trainingsdummy en de speler nu, vijanden en klonen later.
 * Het combat-component zoekt actors met deze interface en weet verder niets over hun klasse.
 */
class ROBOTROGUELITE_API IRRCombatTarget
{
	GENERATED_BODY()

public:
	/** Plek van het doelwit in de wereld. Aanvallers warpen tot op hun aanvalsafstand van dit punt. */
	virtual FVector GetCombatTargetLocation() const = 0;

	/**
	 * De kant waarvoor dit doelwit vecht. Het combat-component van een aanvaller past er de teamregel (RRCombatTeams::CanTarget)
	 * op toe, bij de doelkeuze en bij elke treffer.
	 */
	virtual ERRCombatTeam GetCombatTeam() const { return ERRCombatTeam::None; }

	/**
	 * False als Attacker dit doelwit niet mag kiezen, bijvoorbeeld omdat het uitgeschakeld is of aan dezelfde kant vecht.
	 * Vijanden en klonen gebruiken hetzelfde combat-component als de speler, dus het doelwit beslist wie het mag aanvallen.
	 */
	virtual bool CanBeTargetedBy(const AActor& Attacker) const { return true; }

	/**
	 * Een slag raakt dit doelwit. Het doelwit verwerkt hem zelf: schade, een reactie, of later een blok met een schild.
	 * De aanvaller weet daar niets van; hij roept dit één keer per slag op elk doelwit dat hij raakt.
	 * @return true als de slag aankwam.
	 */
	virtual bool ReceiveHit(const FRRHitInfo& Hit) = 0;
};
