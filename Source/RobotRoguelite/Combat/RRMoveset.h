#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "RRMoveset.generated.h"

class UAnimMontage;

/** Wat een aanval over de toestand weet wanneer hij gekozen wordt. */
struct FRRAttackContext
{
	bool bHasTarget = false;

	/** Horizontale afstand (cm) tot het doelwit. Telt alleen als er een doelwit is. */
	float TargetDistance = 0.f;

	/**
	 * Horizontale hoek (graden, 0 tot 180) tussen de kijkrichting van de aanvaller en de richting naar het doelwit,
	 * gemeten voor de aanval draait of warpt. Telt alleen als er een doelwit is.
	 */
	float TargetAngle = 0.f;

	/** True als het doelwit links van de kijkrichting staat. Telt alleen als er een doelwit is. */
	bool bTargetOnLeft = false;
};

/** Aan welke kant van de kijkrichting het doelwit moet staan. */
UENUM(BlueprintType)
enum class ERRTargetSide : uint8
{
	Any,
	Left,
	Right
};

/** Wanneer een aanval mag spelen. Zonder grenzen past ze altijd. */
USTRUCT(BlueprintType)
struct ROBOTROGUELITE_API FRRAttackConditions
{
	GENERATED_BODY()

	/** Kleinste horizontale afstand (cm) tot het doelwit. Samen met MaxTargetDistance 0: geen afstandsgrens. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0.0", Units = "cm"))
	float MinTargetDistance = 0.f;

	/** Grootste horizontale afstand (cm) tot het doelwit. 0 betekent geen bovengrens. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0.0", Units = "cm"))
	float MaxTargetDistance = 0.f;

	/**
	 * Kleinste hoek (graden) tussen de kijkrichting van de aanvaller en de richting naar het doelwit.
	 * Samen met MaxTargetAngle 0: geen hoekgrens.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0.0", ClampMax = "180.0", Units = "Degrees"))
	float MinTargetAngle = 0.f;

	/** Grootste hoek (graden) tussen de kijkrichting van de aanvaller en de richting naar het doelwit. 0 betekent geen bovengrens. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0.0", ClampMax = "180.0", Units = "Degrees"))
	float MaxTargetAngle = 0.f;

	/** Kant van het doelwit, voor aanvallen met een ingebouwde draai naar links of rechts. Any: geen grens. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat")
	ERRTargetSide TargetSide = ERRTargetSide::Any;

	/** True als de aanval in deze context mag spelen. Een afstands-, hoek- of kantgrens vraagt een doelwit; alle grenzen moeten kloppen. */
	bool Matches(const FRRAttackContext& Context) const;
};

/** Eén aanval: de montage die speelt, de schade en wanneer ze mag. */
USTRUCT(BlueprintType)
struct ROBOTROGUELITE_API FRRAttackDefinition
{
	GENERATED_BODY()

	/** Montage van de aanval, met root motion, een warp-venster en de notify states voor het raak- en combovenster. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat")
	TObjectPtr<UAnimMontage> Montage;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0.0"))
	float Damage = 10.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat")
	FRRAttackConditions Conditions;

	/**
	 * Afstand (cm) tussen aanvaller en doelwit aan het einde van de warp van deze aanval.
	 * 0: de AttackStandOffDistance van het combat-component.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0.0", Units = "cm"))
	float StandOffDistance = 0.f;
};

/** Eén plaats in de combo. Van de aanvallen speelt de eerste waarvan de voorwaarden kloppen; past er geen, dan de laatste. */
USTRUCT(BlueprintType)
struct ROBOTROGUELITE_API FRRComboStep
{
	GENERATED_BODY()

	/** Van specifiek naar algemeen: de algemeenste aanval staat onderaan. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat")
	TArray<FRRAttackDefinition> Attacks;
};

/**
 * De aanvallen van een personage als data: een combo is een lijst stappen.
 * Een personage met een andere klasse of op een ander robotniveau krijgt een andere moveset.
 */
UCLASS(BlueprintType)
class ROBOTROGUELITE_API URRMoveset : public UDataAsset
{
	GENERATED_BODY()

public:
	/** De stappen van de combo, in volgorde. Na de laatste begint de reeks opnieuw. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat")
	TArray<FRRComboStep> ComboSteps;

	int32 GetNumSteps() const { return ComboSteps.Num(); }

	/**
	 * Kiest de aanval voor Step: de eerste waarvan de voorwaarden kloppen met Context, en anders de laatste.
	 * @return null als Step niet bestaat of geen aanvallen heeft.
	 */
	const FRRAttackDefinition* SelectAttack(int32 Step, const FRRAttackContext& Context) const;

	/** Beschrijft wat aan deze moveset ontbreekt om te kunnen aanvallen. Leeg als alles klopt. */
	TArray<FText> FindProblems() const;

#if WITH_EDITOR
	virtual EDataValidationResult IsDataValid(FDataValidationContext& Context) const override;
#endif
};

/** Rekenwerk voor de combo, zonder wereld. */
namespace RRCombo
{
	/**
	 * De stap die nu speelt.
	 * @param PreviousStep stap van de vorige aanval, of INDEX_NONE als er nog geen was.
	 * @param bContinues true als de combo verdergaat (combovenster open, of binnen ComboResetDelay na de vorige aanval).
	 * @return de volgende stap als de combo verdergaat, met 0 na de laatste; anders 0. INDEX_NONE als er geen stappen zijn.
	 */
	ROBOTROGUELITE_API int32 ResolveComboStep(int32 PreviousStep, int32 NumSteps, bool bContinues);
}
