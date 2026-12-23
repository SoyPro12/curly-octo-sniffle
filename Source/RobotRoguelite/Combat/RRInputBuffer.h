#pragma once

#include "CoreMinimal.h"

/** Een druk op een combatknop die de buffer kan onthouden. Fase 5 voegt ontwijken toe. Een counter staat hier niet: die wordt nooit onthouden. */
enum class ERRCombatInput : uint8
{
	None,
	Attack
};

/** Naam van een input, voor het log. */
ROBOTROGUELITE_API const TCHAR* LexToString(ERRCombatInput Input);

/**
 * Onthoudt de laatste druk op een combatknop en het tijdstip ervan.
 * Kent geen wereld: de tijd komt als getal binnen, zodat een test hem zelf kiest. Een nieuwe druk vervangt de vorige.
 */
struct ROBOTROGUELITE_API FRRInputBuffer
{
	/** Onthoudt Input op tijdstip Time (s) en vergeet wat er al in zat. */
	void Record(ERRCombatInput Input, double Time);

	/** De onthouden input als hij niet ouder is dan MaxAge (s) op tijdstip Now, anders None. Laat de buffer zoals hij is. */
	ERRCombatInput Peek(double Now, double MaxAge) const;

	/** Zoals Peek, maar maakt de buffer daarna leeg, ook als de input te oud was. */
	ERRCombatInput Consume(double Now, double MaxAge);

	void Clear();

	bool IsEmpty() const { return Input == ERRCombatInput::None; }

	/** De onthouden input, ongeacht zijn leeftijd. */
	ERRCombatInput GetInput() const { return Input; }

	/** Tijdstip (s) van de onthouden input. */
	double GetTime() const { return Time; }

private:
	ERRCombatInput Input = ERRCombatInput::None;
	double Time = 0.0;
};
