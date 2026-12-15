#pragma once

#include "CoreMinimal.h"
#include "Combat/RRCombatTarget.h"
#include "GameFramework/Actor.h"
#include "RRTrainingDummy.generated.h"

class UCapsuleComponent;
class URRHealthComponent;
class USkeletalMeshComponent;

/**
 * Trainingspop: staat stil en dient als doelwit om aanvallen op te oefenen.
 * De mesh en de idle-animatie worden in de afgeleide Blueprint ingesteld.
 */
UCLASS()
class ROBOTROGUELITE_API ARRTrainingDummy : public AActor, public IRRCombatTarget
{
	GENERATED_BODY()

public:
	ARRTrainingDummy();

	//~ Begin IRRCombatTarget
	virtual FVector GetCombatTargetLocation() const override;
	/** Een uitgeschakelde pop is geen doelwit meer, zodat de volgende aanval naar een andere warpt. */
	virtual bool CanBeTargetedBy(const AActor& Attacker) const override;
	//~ End IRRCombatTarget

	UCapsuleComponent* GetCapsule() const { return Capsule; }
	USkeletalMeshComponent* GetMesh() const { return Mesh; }
	URRHealthComponent* GetHealthComponent() const { return Health; }

private:
	/** Botst als pawn, zodat het combat-component de pop als doelwit vindt en de speler er niet doorheen loopt. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<UCapsuleComponent> Capsule;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<USkeletalMeshComponent> Mesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<URRHealthComponent> Health;
};
