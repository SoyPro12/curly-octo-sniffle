#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Combat/CombatTargeting.h"
#include "CombatComponent.generated.h"

class UAnimMontage;

UENUM(BlueprintType)
enum class ECombatState : uint8
{
	Free,
	Attacking
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnCombatTargetEvent, AActor*, Target);

/**
 * Herbruikbare combatlogica, los van de input. Speler, vijanden en klonen gebruiken hetzelfde component.
 * Fase 1: één aanval die met Motion Warping naar het gekozen doelwit springt.
 */
UCLASS(ClassGroup = (Combat), meta = (BlueprintSpawnableComponent))
class ROBOTROGUELITE_API UCombatComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UCombatComponent();

	/**
	 * Start een aanval. DesiredDirection is de stickrichting in wereldruimte (nulvector = dichtstbijzijnde doelwit).
	 * Zonder doelwit speelt de aanval gewoon af zonder warp.
	 * @return true als de aanval gestart is.
	 */
	UFUNCTION(BlueprintCallable, Category = "Combat")
	bool TryAttack(FVector DesiredDirection);

	/** Wordt aangeroepen door UAnimNotify_AttackHit op het moment van de treffer. */
	UFUNCTION(BlueprintCallable, Category = "Combat")
	void ApplyAttackHit();

	UFUNCTION(BlueprintPure, Category = "Combat")
	ECombatState GetCombatState() const { return CombatState; }

	UFUNCTION(BlueprintPure, Category = "Combat")
	AActor* GetCurrentTarget() const { return CurrentTarget.Get(); }

	UPROPERTY(BlueprintAssignable, Category = "Combat")
	FOnCombatTargetEvent OnAttackStarted;

	UPROPERTY(BlueprintAssignable, Category = "Combat")
	FOnCombatTargetEvent OnAttackHit;

	/** Root-motion-aanval met een Motion Warping-notify state die WarpTargetName gebruikt. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack")
	TObjectPtr<UAnimMontage> AttackMontage;

	/** Moet gelijk zijn aan de Warp Target Name in de Motion Warping-notify state van de montage. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack")
	FName WarpTargetName = TEXT("AttackTarget");

	/** Afstand (cm) tussen het midden van aanvaller en doelwit aan het einde van de warp. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack", meta = (ClampMin = "0"))
	float StopDistance = 90.f;

	/** Speling bovenop StopDistance waarbinnen de treffer nog telt (tot fase 2 echte hitdetectie brengt). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack", meta = (ClampMin = "0"))
	float HitTolerance = 75.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack", meta = (ClampMin = "0"))
	float Damage = 10.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Targeting")
	FCombatTargetingParams Targeting;

	/** Teken het zoekbereik en het warp-punt een paar seconden in de wereld. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Debug")
	bool bDrawDebug = false;

private:
	AActor* FindBestTarget(const FVector& DesiredDirection) const;
	void OnAttackMontageEnded(UAnimMontage* Montage, bool bInterrupted);

	UPROPERTY(Transient)
	TWeakObjectPtr<AActor> CurrentTarget;

	ECombatState CombatState = ECombatState::Free;
	bool bHitApplied = false;
};
