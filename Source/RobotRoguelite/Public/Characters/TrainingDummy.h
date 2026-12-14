#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Combat/CombatTargetInterface.h"
#include "TrainingDummy.generated.h"

class UCapsuleComponent;
class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnDummyHit, float, DamageAmount, AActor*, DamageCauser);

/** Trainingspop: een doelwit dat niet terugvecht en telt hoe vaak het geraakt is. */
UCLASS()
class ROBOTROGUELITE_API ATrainingDummy : public AActor, public ICombatTargetInterface
{
	GENERATED_BODY()

public:
	ATrainingDummy();

	virtual float TakeDamage(float DamageAmount, struct FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser) override;
	virtual bool IsTargetable_Implementation() const override { return bTargetable; }

	UFUNCTION(BlueprintPure, Category = "Training Dummy")
	int32 GetHitCount() const { return HitCount; }

	UFUNCTION(BlueprintPure, Category = "Training Dummy")
	float GetTotalDamage() const { return TotalDamage; }

	UFUNCTION(BlueprintCallable, Category = "Training Dummy")
	void ResetStats();

	/** Voor hit-feedback in Blueprint (flits, geluid, camera-shake). */
	UPROPERTY(BlueprintAssignable, Category = "Training Dummy")
	FOnDummyHit OnHit;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Training Dummy")
	bool bTargetable = true;

	/** Toon elke treffer kort op het scherm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Training Dummy")
	bool bShowHitsOnScreen = true;

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UCapsuleComponent> Capsule;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> Body;

private:
	int32 HitCount = 0;
	float TotalDamage = 0.f;
};
