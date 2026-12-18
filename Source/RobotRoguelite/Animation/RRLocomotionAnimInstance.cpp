#include "Animation/RRLocomotionAnimInstance.h"

#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "PoseSearch/PoseSearchDatabase.h"

namespace
{
	/** De waarden van GASP (SandboxCharacter_CMC_ABP: PlantSettings_Default en _Stops, InterpolationSettings_Default en _Stops). */
	FFootPlacementPlantSettings MakePlantSettings(float UnplantRadius, float ReplantRadiusRatio)
	{
		FFootPlacementPlantSettings Settings;
		Settings.SpeedThreshold = 1.f;
		Settings.DistanceToGround = 10.f;
		Settings.LockType = EFootPlacementLockType::PivotAroundBall;
		Settings.UnplantRadius = UnplantRadius;
		Settings.ReplantRadiusRatio = ReplantRadiusRatio;
		Settings.UnplantAngle = 60.f;
		Settings.ReplantAngleRatio = 0.2f;
		Settings.MaxExtensionRatio = 0.5f;
		Settings.MinExtensionRatio = 0.2f;
		Settings.SeparatingDistance = 0.f;
		Settings.UnalignmentSpeedThreshold = 100.f;
		Settings.AnkleTwistReduction = 0.75f;
		Settings.bReconstructWorldPlantFromVelocity = false;
		Settings.bAdjustHeelBeforePlanting = false;
		return Settings;
	}

	FFootPlacementInterpolationSettings MakeInterpolationSettings(float UnplantLinearStiffness)
	{
		FFootPlacementInterpolationSettings Settings;
		Settings.UnplantLinearStiffness = UnplantLinearStiffness;
		Settings.UnplantLinearDamping = 1.f;
		Settings.UnplantAngularStiffness = 450.f;
		Settings.UnplantAngularDamping = 1.f;
		Settings.SeparationStiffness = 1000.f;
		Settings.SeparationDamping = 1.f;
		Settings.FloorLinearStiffness = 1000.f;
		Settings.FloorLinearDamping = 1.f;
		Settings.FloorAngularStiffness = 450.f;
		Settings.FloorAngularDamping = 1.f;
		Settings.bEnableFloorInterpolation = true;
		Settings.bSmoothRootBone = false;
		Settings.bEnableSeparationInterpolation = true;
		return Settings;
	}
}

URRLocomotionSet::URRLocomotionSet()
	: PlantSettings(MakePlantSettings(20.f, 0.2f)), PlantSettingsStopping(MakePlantSettings(40.f, 0.75f)), InterpolationSettings(MakeInterpolationSettings(100.f)), InterpolationSettingsStopping(MakeInterpolationSettings(250.f))
{
}

ERRLocomotionState URRLocomotionSet::SelectState(const FRRLocomotionInput& Input) const
{
	if (Input.bIsFalling)
	{
		return ERRLocomotionState::InAir;
	}
	if (Input.TimeSinceLanded >= 0.f && Input.TimeSinceLanded < LandingDuration)
	{
		return -Input.LandingVerticalSpeed >= HeavyLandingSpeed ? ERRLocomotionState::LandHeavy : ERRLocomotionState::LandLight;
	}
	if (Input.bHasAcceleration)
	{
		return ERRLocomotionState::Moving;
	}
	return Input.GroundSpeed > StopSpeedThreshold ? ERRLocomotionState::Stopping : ERRLocomotionState::Idle;
}

UPoseSearchDatabase* URRLocomotionSet::GetDatabase(ERRLocomotionState State) const
{
	switch (State)
	{
	case ERRLocomotionState::Moving:
		return Moving;
	case ERRLocomotionState::Stopping:
		return Stopping;
	case ERRLocomotionState::InAir:
		return InAir;
	case ERRLocomotionState::LandLight:
		return LandLight;
	case ERRLocomotionState::LandHeavy:
		return LandHeavy;
	default:
		return Idle;
	}
}

void URRLocomotionAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	bWasFalling = false;
	LandedTime = -1.f;
	State = ERRLocomotionState::Idle;
	CurrentDatabase = LocomotionSet ? LocomotionSet->GetDatabase(State) : nullptr;
}

void URRLocomotionAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	const ACharacter* Character = Cast<ACharacter>(TryGetPawnOwner());
	const UCharacterMovementComponent* Movement = Character ? Character->GetCharacterMovement() : nullptr;
	if (!Movement || !LocomotionSet)
	{
		return;
	}

	const UWorld* World = GetWorld();
	const float Now = World ? World->GetTimeSeconds() : 0.f;
	const bool bIsFalling = Movement->IsFalling();
	if (bIsFalling)
	{
		LastFallingVerticalSpeed = Movement->Velocity.Z;
	}
	else if (bWasFalling)
	{
		// Net geland: de snelheid van de laatste frame in de lucht telt, want op de grond is Z al nul.
		LandedTime = Now;
		LandingVerticalSpeed = LastFallingVerticalSpeed;
	}
	bWasFalling = bIsFalling;

	FRRLocomotionInput Input;
	Input.GroundSpeed = Movement->Velocity.Size2D();
	Input.bHasAcceleration = !Movement->GetCurrentAcceleration().IsNearlyZero();
	Input.bIsFalling = bIsFalling;
	Input.TimeSinceLanded = LandedTime >= 0.f ? Now - LandedTime : -1.f;
	Input.LandingVerticalSpeed = LandingVerticalSpeed;
	LastInput = Input;

	const ERRLocomotionState PreviousState = State;
	State = LocomotionSet->SelectState(Input);
	if (const UPoseSearchDatabase* Database = LocomotionSet->GetDatabase(State))
	{
		CurrentDatabase = Database;
	}
	UpdateGraphSettings(*Movement, PreviousState);
}

void URRLocomotionAnimInstance::UpdateGraphSettings(const UCharacterMovementComponent& Movement, ERRLocomotionState PreviousState)
{
	const URRLocomotionSet& Set = *LocomotionSet;
	bIsMoving = !Movement.Velocity.IsNearlyZero(0.1) && LastInput.bHasAcceleration;

	// Blendtijd zoals GASP: in de lucht kort bij het afzetten, op de grond kort net na de landing.
	if (LastInput.bIsFalling)
	{
		MotionMatchingBlendTime = Movement.Velocity.Z > 100.f ? Set.JumpBlendTime : Set.AirBlendTime;
	}
	else
	{
		const bool bJustLanded = PreviousState == ERRLocomotionState::InAir || State == ERRLocomotionState::LandLight || State == ERRLocomotionState::LandHeavy;
		MotionMatchingBlendTime = bJustLanded ? Set.LandingBlendTime : Set.GroundBlendTime;
	}

	// Tijdens een montage (aanval, reactie) volgt de wortel de capsule: de montage en Motion Warping sturen dan.
	const bool bMontageInSlot = IsSlotActive(TEXT("DefaultSlot"));
	RootTranslationMode = !bMontageInSlot && !LastInput.bIsFalling && bIsMoving ? EOffsetRootBoneMode::Interpolate : EOffsetRootBoneMode::Release;
	RootRotationMode = bMontageInSlot ? EOffsetRootBoneMode::Release : EOffsetRootBoneMode::Interpolate;
	RootTranslationHalfLife = bIsMoving ? Set.RootHalfLifeMoving : Set.RootHalfLifeIdle;

	const bool bStopping = State == ERRLocomotionState::Stopping;
	CurrentPlantSettings = bStopping ? Set.PlantSettingsStopping : Set.PlantSettings;
	CurrentInterpolationSettings = bStopping ? Set.InterpolationSettingsStopping : Set.InterpolationSettings;
}
