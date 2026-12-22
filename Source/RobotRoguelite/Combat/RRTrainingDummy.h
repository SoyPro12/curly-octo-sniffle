#pragma once

#include "CoreMinimal.h"
#include "Combat/RRCombatTarget.h"
#include "Combat/RRHitReaction.h"
#include "GameFramework/Actor.h"
#include "RRTrainingDummy.generated.h"

class UAnimMontage;
class UCapsuleComponent;
class URRHealthComponent;
class USkeletalMeshComponent;

/**
 * Trainingspop: staat stil en dient als doelwit om aanvallen op te oefenen.
 * Een treffer kost haar levenspunten en laat haar reageren naar de kant waar de slag binnenkomt. Op nul valt ze neer en
 * staat ze na RecoverDelay weer recht.
 * De mesh, de Animation Blueprint (met een montageslot) en de montages worden in de afgeleide Blueprint ingesteld.
 */
UCLASS()
class ROBOTROGUELITE_API ARRTrainingDummy : public AActor, public IRRCombatTarget
{
	GENERATED_BODY()

public:
	ARRTrainingDummy();

	//~ Begin IRRCombatTarget
	virtual FVector GetCombatTargetLocation() const override;
	/** Een uitgeschakelde pop is geen doelwit meer, zodat de volgende aanval naar een andere warpt. Een vijand mag de pop nooit kiezen: ze heeft geen team. */
	virtual bool CanBeTargetedBy(const AActor& Attacker) const override;
	/** Schade via het levenscomponent, met de aanvaller als instigator, en een reactie- of nederlaagmontage. False als de pop al neerligt. */
	virtual bool ReceiveHit(const FRRHitInfo& Hit) override;
	//~ End IRRCombatTarget

	/**
	 * De montage die de pop speelt na Hit: de reactie, of bij bDefeated de nederlaag, voor de kant waar de slag binnenkomt.
	 * Zonder montage voor die kant de montage van Front; is die er ook niet, dan null. Speelt zelf niets af.
	 */
	UAnimMontage* ChooseReactionMontage(const FRRHitInfo& Hit, bool bDefeated) const;

	UCapsuleComponent* GetCapsule() const { return Capsule; }
	USkeletalMeshComponent* GetMesh() const { return Mesh; }
	URRHealthComponent* GetHealthComponent() const { return Health; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	/** Reactie op een treffer die de pop overleeft, per kant waar de slag binnenkomt. Ontbreekt een kant, dan speelt die van Front. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Reactions")
	TMap<ERRHitDirection, TObjectPtr<UAnimMontage>> HitReactionMontages;

	/**
	 * Neervallen bij de treffer die de pop op nul zet, per kant. Ontbreekt een kant, dan speelt die van Front.
	 * De montage blijft in haar laatste houding staan (zonder automatisch uitfaden) tot de pop rechtstaat.
	 */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Reactions")
	TMap<ERRHitDirection, TObjectPtr<UAnimMontage>> DefeatMontages;

	/** Zo lang (s) blijft de pop liggen voor ze met volle levenspunten rechtstaat. 0: ze blijft liggen. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Reactions", meta = (ClampMin = "0.0", Units = "s"))
	float RecoverDelay = 3.f;

private:
	/** Na de nederlaag, ook een zonder slag: start de timer voor het rechtstaan. */
	UFUNCTION()
	void HandleDefeated(URRHealthComponent* HealthComponent, AActor* DefeatedBy);

	/** Levenspunten weer vol, de nederlaagmontage stopt, en de pop is weer een doelwit. */
	void Recover();

	/** Speelt Montage op de mesh, als de mesh een AnimInstance heeft. @return true als ze speelt. */
	bool PlayMontage(UAnimMontage* Montage);

	/** Botst als pawn, zodat het combat-component de pop als doelwit vindt en de speler er niet doorheen loopt. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<UCapsuleComponent> Capsule;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<USkeletalMeshComponent> Mesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<URRHealthComponent> Health;

	/** De nederlaagmontage die speelt tot de pop rechtstaat. */
	UPROPERTY(Transient)
	TObjectPtr<UAnimMontage> PlayingDefeatMontage;

	FTimerHandle RecoverTimer;
};
