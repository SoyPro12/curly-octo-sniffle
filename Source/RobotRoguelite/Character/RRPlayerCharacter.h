#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "RRPlayerCharacter.generated.h"

class UCameraComponent;
class UInputAction;
class UMotionWarpingComponent;
class URRCombatComponent;
class USpringArmComponent;
struct FInputActionValue;

/**
 * Spelerspersonage in third person, met een camera die om het personage draait.
 * Beweging en camera komen uit de Third Person-template. Combat zit in het RRCombatComponent:
 * dit personage vertaalt alleen input naar oproepen op dat component.
 * Mesh, Animation Blueprint en input-assets worden in de afgeleide Blueprint ingesteld.
 */
UCLASS(Abstract)
class ROBOTROGUELITE_API ARRPlayerCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	ARRPlayerCharacter();

	/** Beweegt ten opzichte van de camera. Ook bruikbaar vanuit UI of touch. */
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

	USpringArmComponent* GetCameraBoom() const { return CameraBoom; }
	UCameraComponent* GetFollowCamera() const { return FollowCamera; }
	UMotionWarpingComponent* GetMotionWarping() const { return MotionWarping; }
	URRCombatComponent* GetCombat() const { return Combat; }

protected:
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

	/** Tijdens een aanval kan het personage niet springen: de warp loopt over de grond. */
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

private:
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
};
