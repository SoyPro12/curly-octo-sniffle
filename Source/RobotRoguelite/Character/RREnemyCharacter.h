#pragma once

#include "CoreMinimal.h"
#include "Combat/RRCombatTarget.h"
#include "GameFramework/Character.h"
#include "RREnemyCharacter.generated.h"

class UMotionWarpingComponent;
class URRCombatComponent;
class URREnemyBrainComponent;
class URRHealthComponent;
class UWidgetComponent;
enum class ERRCombatState : uint8;

/**
 * Een vijand: hetzelfde combat- en levenscomponent als de speler, met een brein in plaats van input.
 * Boven zijn hoofd staat een waarschuwing zolang zijn countervenster open is.
 * Mesh, Animation Blueprint, moveset, montages en de widget worden in de afgeleide Blueprint ingesteld.
 */
UCLASS()
class ROBOTROGUELITE_API ARREnemyCharacter : public ACharacter, public IRRCombatTarget
{
	GENERATED_BODY()

public:
	ARREnemyCharacter();

	//~ Begin IRRCombatTarget
	virtual FVector GetCombatTargetLocation() const override;
	virtual ERRCombatTeam GetCombatTeam() const override { return ERRCombatTeam::Enemy; }
	/** Een verslagen vijand is geen doelwit meer; een vijand die net geraakt is wel. */
	virtual bool CanBeTargetedBy(const AActor& Attacker) const override;
	virtual bool ReceiveHit(const FRRHitInfo& Hit) override;
	//~ End IRRCombatTarget

	UMotionWarpingComponent* GetMotionWarping() const { return MotionWarping; }
	URRCombatComponent* GetCombat() const { return Combat; }
	URRHealthComponent* GetHealthComponent() const { return Health; }
	URREnemyBrainComponent* GetBrain() const { return Brain; }
	UWidgetComponent* GetAttackWarning() const { return AttackWarning; }

protected:
	virtual void BeginPlay() override;

	/** Zo lang (s) na zijn nederlaag verdwijnt de vijand uit de wereld. 0: hij blijft liggen. */
	UPROPERTY(EditDefaultsOnly, Category = "Combat|Reactions", meta = (ClampMin = "0.0", Units = "s"))
	float DefeatedLifeSpan = 5.f;

private:
	/** Bij een nederlaag: niemand botst nog tegen hem, en na DefeatedLifeSpan verdwijnt hij. */
	UFUNCTION()
	void HandleCombatStateChanged(URRCombatComponent* CombatComponent, ERRCombatState NewState, ERRCombatState OldState);

	/** De waarschuwing is zichtbaar zolang het countervenster open is. */
	UFUNCTION()
	void HandleCounterWindowChanged(URRCombatComponent* CombatComponent, bool bOpen);

	/** Stuurt de root motion van aanvallen bij zodat ze bij het doelwit uitkomen. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<UMotionWarpingComponent> MotionWarping;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<URRCombatComponent> Combat;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<URRHealthComponent> Health;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<URREnemyBrainComponent> Brain;

	/** De waarschuwing boven zijn hoofd. De widgetklasse komt uit de Blueprint; dit personage zet alleen de zichtbaarheid. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<UWidgetComponent> AttackWarning;
};
