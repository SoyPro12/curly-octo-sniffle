#pragma once

#include "CoreMinimal.h"
#include "Combat/RRAttackTokens.h"
#include "Subsystems/WorldSubsystem.h"
#include "UObject/ObjectKey.h"
#include "RRAttackTokenSubsystem.generated.h"

class AActor;

/**
 * De aanvalsmanager: één pot met aanvalstokens per spelwereld. Een vijand vraagt een token voor hij zijn aanval
 * aankondigt en geeft het terug als zijn aanval voorbij is. De regels staan in FRRAttackTokenPool; dit subsystem koppelt
 * ze aan actors en aan de wereldtijd. ARRGameMode geeft de instellingen door; zonder die GameMode gelden de standaardwaarden.
 */
UCLASS()
class ROBOTROGUELITE_API URRAttackTokenSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	/** Vraagt een token voor Holder. True als hij daarna een token heeft, ook als hij er al een had. */
	bool RequestToken(AActor* Holder);

	/** Geeft het token van Holder terug. Mag altijd: zonder token gebeurt er niets. */
	void ReleaseToken(AActor* Holder);

	bool HasToken(const AActor* Holder) const;

	/** Nieuwe instellingen, meteen van kracht. Neemt niemand zijn token af. */
	UFUNCTION(BlueprintCallable, Category = "Combat|Attack Tokens")
	void SetSettings(const FRRAttackTokenSettings& NewSettings);

	/** Aantal tokens in handen van actors die nog bestaan. */
	UFUNCTION(BlueprintPure, Category = "Combat|Attack Tokens")
	int32 GetNumTokensHeld() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	/** Vergeet elke houder die niet meer bestaat, met zijn token en zijn cooldown. */
	void ForgetDestroyedHolders();

	FRRAttackTokenPool Pool;

	/**
	 * Het nummer in de pot van elke actor die ooit een token vroeg en nog bestaat. De sleutel verwijst zwak en blijft uniek:
	 * een nieuwe actor op de plaats van een vernietigde krijgt een eigen nummer en erft dus geen token of cooldown.
	 */
	TMap<TObjectKey<AActor>, uint32> HolderIds;

	uint32 NextHolderId = 1;
};
