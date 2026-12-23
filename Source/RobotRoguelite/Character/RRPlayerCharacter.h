#pragma once

#include "CoreMinimal.h"
#include "Combat/RRCombatTarget.h"
#include "GameFramework/Character.h"
#include "RRPlayerCharacter.generated.h"

class UCameraComponent;
class UInputAction;
class UMotionWarpingComponent;
class URRCombatComponent;
class URRHealthComponent;
class USpringArmComponent;
struct FInputActionValue;
enum class ERRCombatState : uint8;

/**
 * Spelerspersonage in third person, met een camera die om het personage draait.
 * Beweging en camera komen uit de Third Person-template. Combat zit in het RRCombatComponent:
 * dit personage vertaalt alleen input naar oproepen op dat component, en geeft de slagen die het krijgt eraan door.
 * Mesh, Animation Blueprint en input-assets worden in de afgeleide Blueprint ingesteld.
 */
UCLASS(Abstract)
class ROBOTROGUELITE_API ARRPlayerCharacter : public ACharacter, public IRRCombatTarget
{
	GENERATED_BODY()

public:
	ARRPlayerCharacter();

	//~ Begin IRRCombatTarget
	virtual FVector GetCombatTargetLocation() const override;
	virtual ERRCombatTeam GetCombatTeam() const override { return ERRCombatTeam::Player; }
	/** Een verslagen speler is geen doelwit meer; een speler die net geraakt is wel. */
	virtual bool CanBeTargetedBy(const AActor& Attacker) const override;
	virtual bool ReceiveHit(const FRRHitInfo& Hit) override;
	//~ End IRRCombatTarget

	/**
	 * Beweegt ten opzichte van de camera, zolang het combat-component Free of Attacking is. De richting gaat altijd naar het
	 * combat-component, voor de doelkeuze. Ook bruikbaar vanuit UI of touch.
	 */
	UFUNCTION(BlueprintCallable, Category = "Input")
	virtual void DoMove(float Right, float Forward);

	UFUNCTION(BlueprintCallable, Category = "Input")
	virtual void DoLook(float Yaw, float Pitch);

	UFUNCTION(BlueprintCallable, Category = "Input")
	virtual void DoJumpStart();

	UFUNCTION(BlueprintCallable, Category = "Input")
	virtual void DoJumpEnd();

	/** Start een aanval via het combat-component. */
	UFUNCTION(BlueprintCallable, Category = "Input")
	virtual void DoAttack();

	/** Countert via het combat-component wie nu een aanval aankondigt. Is er niets te counteren, dan gebeurt er niets. */
	UFUNCTION(BlueprintCallable, Category = "Input")
	virtual void DoCounter();

	USpringArmComponent* GetCameraBoom() const { return CameraBoom; }
	UCameraComponent* GetFollowCamera() const { return FollowCamera; }
	UMotionWarpingComponent* GetMotionWarping() const { return MotionWarping; }
	URRCombatComponent* GetCombat() const { return Combat; }
	URRHealthComponent* GetHealthComponent() const { return Health; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

	/** Alleen wie vrij is, springt. Tijdens een aanval niet, want de warp loopt over de grond; geraakt of verslagen ook niet. */
	virtual bool CanJumpInternal_Implementation() const override;

	void Move(const FInputActionValue& Value);
	void Look(const FInputActionValue& Value);

	UPROPERTY(EditDefaultsOnly, Category = "Input")
	TObjectPtr<UInputAction> JumpAction;

	UPROPERTY(EditDefaultsOnly, Category = "Input")
	TObjectPtr<UInputAction> MoveAction;

	UPROPERTY(EditDefaultsOnly, Category = "Input")
	TObjectPtr<UInputAction> LookAction;

	UPROPERTY(EditDefaultsOnly, Category = "Input")
	TObjectPtr<UInputAction> MouseLookAction;

	UPROPERTY(EditDefaultsOnly, Category = "Input")
	TObjectPtr<UInputAction> AttackAction;

	UPROPERTY(EditDefaultsOnly, Category = "Input")
	TObjectPtr<UInputAction> CounterAction;

	/** Zo lang (s) blijft de speler liggen voor hij met volle levenspunten rechtstaat. 0: hij blijft liggen. */
	UPROPERTY(EditDefaultsOnly, Category = "Combat|Reactions", meta = (ClampMin = "0.0", Units = "s"))
	float RecoverDelay = 3.f;

private:
	/** Start bij een nederlaag de timer voor het rechtstaan. */
	UFUNCTION()
	void HandleCombatStateChanged(URRCombatComponent* CombatComponent, ERRCombatState NewState, ERRCombatState OldState);

	/** Houdt de camera achter het personage en trekt hem dichterbij bij een botsing. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<USpringArmComponent> CameraBoom;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<UCameraComponent> FollowCamera;

	/** Stuurt de root motion van aanvallen bij zodat ze bij het doelwit uitkomen. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<UMotionWarpingComponent> MotionWarping;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<URRCombatComponent> Combat;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<URRHealthComponent> Health;

	FTimerHandle RecoverTimer;
};
