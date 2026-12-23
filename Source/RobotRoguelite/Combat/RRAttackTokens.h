#pragma once

#include "CoreMinimal.h"
#include "RRAttackTokens.generated.h"

/** Hoeveel vijanden tegelijk mogen aanvallen, en hoe snel na elkaar. De knoppen voor de moeilijkheid. */
USTRUCT(BlueprintType)
struct ROBOTROGUELITE_API FRRAttackTokenSettings
{
	GENERATED_BODY()

	/** Aantal vijanden dat tegelijk een aanval mag aankondigen of uitvoeren. Bij 0 valt niemand aan. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Attack Tokens", meta = (ClampMin = "0"))
	int32 MaxTokens = 1;

	/** Kortste tijd (s) tussen twee toekenningen, ook als er tokens vrij zijn. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Attack Tokens", meta = (ClampMin = "0.0", Units = "s"))
	float MinTimeBetweenGrants = 1.f;

	/** Zolang (s) moet een vijand wachten nadat hij zijn token teruggaf, zodat een andere eerst aan de beurt komt. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Attack Tokens", meta = (ClampMin = "0.0", Units = "s"))
	float HolderCooldown = 2.f;
};

/**
 * De pot met aanvalstokens: wie een token heeft, mag aanvallen.
 * Kent geen wereld en geen actors: houders zijn getallen en de tijd (s) komt als argument binnen, zodat een test ze zelf
 * kiest. URRAttackTokenSubsystem koppelt de pot aan de actors van een wereld.
 */
struct ROBOTROGUELITE_API FRRAttackTokenPool
{
	/** Nieuwe instellingen, meteen van kracht. Neemt niemand zijn token af, ook niet als MaxTokens daalt. */
	void SetSettings(const FRRAttackTokenSettings& NewSettings) { Settings = NewSettings; }

	/**
	 * Vraagt een token voor Id op tijdstip Now.
	 * @return true als Id daarna een token heeft, ook als hij er al een had. Dat laatste telt niet als nieuwe toekenning.
	 */
	bool TryAcquire(uint32 Id, double Now);

	/** Geeft het token van Id terug en start zijn HolderCooldown. Doet niets als Id geen token heeft. */
	void Release(uint32 Id, double Now);

	/** Vergeet Id helemaal: zijn token komt vrij en zijn cooldown vervalt. Voor een houder die niet meer bestaat. */
	void Forget(uint32 Id);

	bool Holds(uint32 Id) const { return Holders.Contains(Id); }

	int32 NumHeld() const { return Holders.Num(); }

private:
	FRRAttackTokenSettings Settings;

	TSet<uint32> Holders;

	/** Tijdstip (s) waarop een houder zijn token het laatst teruggaf. */
	TMap<uint32, double> ReleaseTimes;

	/** Tijdstip (s) van de laatste toekenning, aan wie ook. Leeg tot de eerste. */
	TOptional<double> LastGrantTime;
};
