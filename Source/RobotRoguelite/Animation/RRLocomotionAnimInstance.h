#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "AnimationWarpingTypes.h"
#include "BoneControllers/AnimNode_FootPlacement.h"
#include "Engine/DataAsset.h"
#include "RRLocomotionAnimInstance.generated.h"

class UCharacterMovementComponent;
class UPoseSearchDatabase;

/** In welke toestand de beweging zit; elke toestand heeft een eigen Pose Search-database. */
UENUM(BlueprintType)
enum class ERRLocomotionState : uint8
{
	Idle,
	Moving,
	Stopping,
	InAir,
	LandLight,
	LandHeavy,
};
ENUM_RANGE_BY_FIRST_AND_LAST(ERRLocomotionState, ERRLocomotionState::Idle, ERRLocomotionState::LandHeavy);

/** Wat de keuze van de toestand nodig heeft, los van het personage, zodat tests het rechtstreeks kunnen voeden. */
USTRUCT(BlueprintType)
struct FRRLocomotionInput
{
	GENERATED_BODY()

	/** Snelheid over de grond, cm/s. */
	UPROPERTY(BlueprintReadWrite, Category = "Locomotion")
	float GroundSpeed = 0.f;

	/** De speler geeft input (de Character Movement Component versnelt). */
	UPROPERTY(BlueprintReadWrite, Category = "Locomotion")
	bool bHasAcceleration = false;

	UPROPERTY(BlueprintReadWrite, Category = "Locomotion")
	bool bIsFalling = false;

	/** Seconden sinds de laatste landing; negatief als het personage nog niet geland is. */
	UPROPERTY(BlueprintReadWrite, Category = "Locomotion")
	float TimeSinceLanded = -1.f;

	/** Verticale snelheid op het moment van landen, cm/s (negatief is omlaag). */
	UPROPERTY(BlueprintReadWrite, Category = "Locomotion")
	float LandingVerticalSpeed = 0.f;
};

/**
 * De Pose Search-databases van de beweging per toestand, met de drempels van de keuze. Een asset, zodat een
 * robotniveau (fase 7) een eigen set kan krijgen en een UAF-graph dezelfde keuze kan maken.
 */
UCLASS(BlueprintType)
class ROBOTROGUELITE_API URRLocomotionSet : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Databases")
	TObjectPtr<UPoseSearchDatabase> Idle;

	/** Starts, loops, pivots, draaien: alles met input. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Databases")
	TObjectPtr<UPoseSearchDatabase> Moving;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Databases")
	TObjectPtr<UPoseSearchDatabase> Stopping;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Databases")
	TObjectPtr<UPoseSearchDatabase> InAir;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Databases")
	TObjectPtr<UPoseSearchDatabase> LandLight;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Databases")
	TObjectPtr<UPoseSearchDatabase> LandHeavy;

	/** Onder deze snelheid zonder input staat het personage stil, cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Keuze", meta = (ClampMin = "0"))
	float StopSpeedThreshold = 10.f;

	/** Zo lang na de landing zoekt de beweging in de landingsanimaties, s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Keuze", meta = (ClampMin = "0"))
	float LandingDuration = 0.3f;

	/** Vanaf deze valsnelheid is een landing zwaar, cm/s (positief getal). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Keuze", meta = (ClampMin = "0"))
	float HeavyLandingSpeed = 700.f;

	/**
	 * Hoe lang Motion Matching overblendt naar een nieuwe pose, s. Zoals in GASP: op de grond lang, net na een
	 * landing kort, bij het afzetten van een sprong zeer kort.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blend", meta = (ClampMin = "0"))
	float GroundBlendTime = 0.5f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blend", meta = (ClampMin = "0"))
	float LandingBlendTime = 0.2f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blend", meta = (ClampMin = "0"))
	float JumpBlendTime = 0.15f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blend", meta = (ClampMin = "0"))
	float AirBlendTime = 0.5f;

	/** Hoe snel de wortel van de mesh terug naar de capsule mag, s (halfwaardetijd), stilstaand en in beweging. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wortel", meta = (ClampMin = "0"))
	float RootHalfLifeIdle = 0.1f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wortel", meta = (ClampMin = "0"))
	float RootHalfLifeMoving = 0.3f;

	/**
	 * Hoe planten de voeten (Foot Placement): de waarden van GASP, apart voor stoppen. Een voet staat vast zolang zijn
	 * contactcurve in de animatie zegt dat hij de grond raakt; dat houdt hem op zijn plek als de capsule en de animatie
	 * niet precies even snel gaan.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Voeten")
	FFootPlacementPlantSettings PlantSettings;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Voeten")
	FFootPlacementPlantSettings PlantSettingsStopping;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Voeten")
	FFootPlacementInterpolationSettings InterpolationSettings;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Voeten")
	FFootPlacementInterpolationSettings InterpolationSettingsStopping;

	URRLocomotionSet();

	/** De toestand bij deze invoer. Zuiver: geen personage of wereld nodig. */
	UFUNCTION(BlueprintPure, Category = "Locomotion")
	ERRLocomotionState SelectState(const FRRLocomotionInput& Input) const;

	/** De database van een toestand. */
	UFUNCTION(BlueprintPure, Category = "Locomotion")
	UPoseSearchDatabase* GetDatabase(ERRLocomotionState State) const;
};

/**
 * Animation Instance van de speler met Motion Matching. De AnimGraph (ABP_PlayerMotionMatching) volgt de keten van
 * GASP: Motion Matching (Database = CurrentDatabase) -> DefaultSlot -> Offset Root Bone -> contactcurves ->
 * Foot Placement -> Leg IK -> Pose History. Alle keuzes (database, blendtijd, wortel, voeten) gebeuren hier, met de
 * waarden uit de LocomotionSet; de graph leest ze alleen.
 */
UCLASS()
class ROBOTROGUELITE_API URRLocomotionAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Locomotion")
	TObjectPtr<URRLocomotionSet> LocomotionSet;

	/** De database waar de Motion Matching-node nu in zoekt. */
	UPROPERTY(Transient, BlueprintReadOnly, Category = "Locomotion")
	TObjectPtr<const UPoseSearchDatabase> CurrentDatabase;

	UPROPERTY(Transient, BlueprintReadOnly, Category = "Locomotion")
	ERRLocomotionState State = ERRLocomotionState::Idle;

	UPROPERTY(Transient, BlueprintReadOnly, Category = "Locomotion")
	FRRLocomotionInput LastInput;

	/** Het personage beweegt en wil blijven bewegen (snelheid en input). */
	UPROPERTY(Transient, BlueprintReadOnly, Category = "Locomotion")
	bool bIsMoving = false;

	UPROPERTY(Transient, BlueprintReadOnly, Category = "Locomotion")
	float MotionMatchingBlendTime = 0.5f;

	/** Offset Root Bone: los van de capsule zolang de speler loopt, vast aan de capsule tijdens een montage of in de lucht. */
	UPROPERTY(Transient, BlueprintReadOnly, Category = "Locomotion")
	EOffsetRootBoneMode RootTranslationMode = EOffsetRootBoneMode::Release;

	UPROPERTY(Transient, BlueprintReadOnly, Category = "Locomotion")
	EOffsetRootBoneMode RootRotationMode = EOffsetRootBoneMode::Release;

	UPROPERTY(Transient, BlueprintReadOnly, Category = "Locomotion")
	float RootTranslationHalfLife = 0.1f;

	UPROPERTY(Transient, BlueprintReadOnly, Category = "Locomotion")
	FFootPlacementPlantSettings CurrentPlantSettings;

	UPROPERTY(Transient, BlueprintReadOnly, Category = "Locomotion")
	FFootPlacementInterpolationSettings CurrentInterpolationSettings;

protected:
	virtual void NativeInitializeAnimation() override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

private:
	void UpdateGraphSettings(const UCharacterMovementComponent& Movement, ERRLocomotionState PreviousState);

	bool bWasFalling = false;
	float LandedTime = -1.f;
	float LandingVerticalSpeed = 0.f;
	float LastFallingVerticalSpeed = 0.f;
};
