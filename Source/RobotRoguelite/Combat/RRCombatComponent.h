#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "RRCombatComponent.generated.h"

class ACharacter;
class UAnimMontage;
class UMotionWarpingComponent;

/** Toestand van een personage in combat. De toestand bepaalt welke acties mogen starten. */
UENUM(BlueprintType)
enum class ERRCombatState : uint8
{
	/** Vrij om een nieuwe actie te starten. */
	Free,
	/** Bezig met een aanval. */
	Attacking
};

/**
 * Combatlogica van een personage, los van input.
 * De speler roept TryAttack aan vanuit een knop; vijanden en klonen kunnen later hetzelfde vanuit AI doen.
 *
 * De eigenaar moet een ACharacter zijn. Heeft hij ook een UMotionWarpingComponent, dan warpt de aanval naar het doelwit.
 */
UCLASS(ClassGroup = (Combat), meta = (BlueprintSpawnableComponent))
class ROBOTROGUELITE_API URRCombatComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URRCombatComponent();

	/**
	 * Start een aanval op het dichtste doelwit binnen bereik en warpt ernaartoe.
	 * Zonder doelwit binnen bereik speelt de aanval zonder warp: het personage volgt dan alleen de animatie.
	 * @return true als de aanval gestart is; false als het personage bezig is, in de lucht hangt of de aanval niet kan spelen.
	 */
	UFUNCTION(BlueprintCallable, Category = "Combat")
	bool TryAttack();

	UFUNCTION(BlueprintPure, Category = "Combat")
	ERRCombatState GetCombatState() const { return CombatState; }

	/** Doelwit van de lopende aanval, of null als er geen aanval loopt of er geen doelwit binnen bereik was. */
	UFUNCTION(BlueprintPure, Category = "Combat")
	AActor* GetCurrentTarget() const { return CurrentTarget.Get(); }

	UAnimMontage* GetAttackMontage() const { return AttackMontage; }

	/** Naam van het warp target dat de Motion Warping-notify in de aanvalsmontage moet gebruiken. */
	FName GetAttackWarpTargetName() const { return AttackWarpTargetName; }

	float GetMaxWarpDistance() const { return MaxWarpDistance; }
	float GetMaxTargetHeightDifference() const { return MaxTargetHeightDifference; }
	float GetAttackStandOffDistance() const { return AttackStandOffDistance; }

protected:
	virtual void BeginPlay() override;

	/** Montage van de aanval. Heeft root motion en een Motion Warping-venster met AttackWarpTargetName nodig om te warpen. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Attack")
	TObjectPtr<UAnimMontage> AttackMontage;

	/** Naam van het warp target, gelijk aan de naam in de Motion Warping-notify van de montage. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Attack")
	FName AttackWarpTargetName = TEXT("AttackTarget");

	/** Grootste horizontale afstand (cm) waarover een aanval naar een doelwit warpt. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Attack", meta = (ClampMin = "0.0", Units = "cm"))
	float MaxWarpDistance = 600.f;

	/** Grootste hoogteverschil (cm) met een doelwit. Wie op een ander niveau staat, is geen doelwit. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Attack", meta = (ClampMin = "0.0", Units = "cm"))
	float MaxTargetHeightDifference = 150.f;

	/**
	 * Afstand (cm) tussen het midden van de aanvaller en het midden van het doelwit op het moment van de slag.
	 * Moet groter zijn dan de som van beide capsulestralen (84 cm voor twee mannequins), anders loopt de warp vast tegen het doelwit.
	 */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Attack", meta = (ClampMin = "0.0", Units = "cm"))
	float AttackStandOffDistance = 90.f;

private:
	/** Dichtste doelwit binnen bereik, of null. */
	AActor* FindAttackTarget() const;

	/** Zet het warp target voor de aanval, of haalt het weg als er geen doelwit is. */
	void UpdateWarpTarget(const AActor* Target);

	/**
	 * Komt binnen wanneer de aanvalsmontage begint uit te faden en nog eens wanneer ze helemaal gedaan is.
	 * Serial is het volgnummer van de aanval waar de melding bij hoort: meldingen van een oudere aanval tellen niet.
	 */
	void HandleAttackMontageFinished(UAnimMontage* Montage, bool bInterrupted, uint32 Serial);

	/** Sluit de lopende aanval af en maakt het personage weer vrij. */
	void FinishAttack();

	UPROPERTY(Transient)
	TObjectPtr<ACharacter> OwnerCharacter;

	UPROPERTY(Transient)
	TObjectPtr<UMotionWarpingComponent> MotionWarping;

	TWeakObjectPtr<AActor> CurrentTarget;

	ERRCombatState CombatState = ERRCombatState::Free;

	/** Volgnummer van de laatst gestarte aanval. */
	uint32 AttackSerial = 0;
};
