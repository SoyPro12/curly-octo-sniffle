#pragma once

#include "CoreMinimal.h"
#include "RRHitReaction.generated.h"

/** Kant van het slachtoffer die een slag raakt. Bepaalt later welke hit-reactie speelt. */
UENUM(BlueprintType)
enum class ERRHitDirection : uint8
{
	Front,
	Back,
	Left,
	Right
};

/**
 * Rekenwerk voor hit-reacties, zonder wereld of actors, zodat het zonder level te testen is.
 * Idee uit Tom Looman's Action Roguelike (FHitReactConfig::GetAnimFromAngle): kies de reactie-animatie op basis van
 * de kant waar de slag binnenkomt. Hier zonder dode zone: de as waar de slag het meest langs gaat, wint.
 */
namespace RRHitReaction
{
	/**
	 * Bepaalt welke kant van het slachtoffer een slag raakt. Alles wordt in het horizontale vlak bekeken; de rechterkant
	 * volgt uit de kijkrichting. Bij een slag op precies 45 graden wint voor of achter.
	 * @param VictimForward kijkrichting van het slachtoffer.
	 * @param StrikeDirection richting waarin de slag beweegt, van de aanvaller naar het slachtoffer. De lengte telt niet.
	 * @return Front als de slag geen horizontale richting heeft.
	 */
	ROBOTROGUELITE_API ERRHitDirection ClassifyHitDirection(const FVector& VictimForward, const FVector& StrikeDirection);
}
