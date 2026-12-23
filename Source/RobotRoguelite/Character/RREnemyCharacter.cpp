#include "Character/RREnemyCharacter.h"

#include "AI/RREnemyBrainComponent.h"
#include "AIController.h"
#include "Combat/RRCombatComponent.h"
#include "Combat/RRHealthComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Engine/CollisionProfile.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "MotionWarpingComponent.h"

namespace
{
	// De standaardcapsule van de mannequin. BP_ThirdPersonCharacter verkleint de straal van de speler naar 35 cm.
	constexpr float EnemyCapsuleRadius = 42.f;
	constexpr float EnemyCapsuleHalfHeight = 96.f;

	// Hoogte (cm) van de waarschuwing boven het midden van de capsule: net boven het hoofd.
	constexpr double EnemyWarningHeight = 120.0;
}

ARREnemyCharacter::ARREnemyCharacter()
{
	GetCapsuleComponent()->InitCapsuleSize(EnemyCapsuleRadius, EnemyCapsuleHalfHeight);

	// De mannequin staat met de voeten op de oorsprong en kijkt langs +Y, zoals bij de trainingspop.
	GetMesh()->SetRelativeLocationAndRotation(FVector(0.0, 0.0, -EnemyCapsuleHalfHeight), FRotator(0.0, -90.0, 0.0));

	// Een vijand die achter de speler langs cirkelt, staat dichterbij dan de cameraboom lang is: hij mag de camera niet naar voren
	// trekken.
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	GetMesh()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	AIControllerClass = AAIController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;

	// De vijand kijkt in zijn looprichting. Voor een aanval draait het brein hem naar zijn doelwit.
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->bOrientRotationToMovement = true;
	Movement->RotationRate = FRotator(0.0, 500.0, 0.0);
	Movement->MaxWalkSpeed = 300.f;
	Movement->BrakingDecelerationWalking = 2000.f;

	MotionWarping = CreateDefaultSubobject<UMotionWarpingComponent>(TEXT("MotionWarping"));
	Combat = CreateDefaultSubobject<URRCombatComponent>(TEXT("Combat"));
	Health = CreateDefaultSubobject<URRHealthComponent>(TEXT("Health"));
	Brain = CreateDefaultSubobject<URREnemyBrainComponent>(TEXT("Brain"));

	AttackWarning = CreateDefaultSubobject<UWidgetComponent>(TEXT("AttackWarning"));
	AttackWarning->SetupAttachment(RootComponent);
	AttackWarning->SetRelativeLocation(FVector(0.0, 0.0, EnemyWarningHeight));
	AttackWarning->SetWidgetSpace(EWidgetSpace::Screen);
	AttackWarning->SetDrawAtDesiredSize(true);
	AttackWarning->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	AttackWarning->SetGenerateOverlapEvents(false);
	// Enabled is in UE 5.9 al de standaard, tenzij de cvar WidgetComponent.UseAutomaticTickModeByDefault aan staat. Deze oproep
	// beschermt daartegen: in de stand Automatic stopt een widget in schermruimte met tikken zolang hij niet op het scherm staat,
	// SetVisibility zet dat niet weer aan, en de waarschuwing zou nooit verschijnen.
	AttackWarning->SetTickMode(ETickMode::Enabled);
	AttackWarning->SetVisibility(false);
}

void ARREnemyCharacter::BeginPlay()
{
	Super::BeginPlay();

	Combat->OnCombatStateChanged.AddUniqueDynamic(this, &ARREnemyCharacter::HandleCombatStateChanged);
	Combat->OnCounterWindowChanged.AddUniqueDynamic(this, &ARREnemyCharacter::HandleCounterWindowChanged);
}

FVector ARREnemyCharacter::GetCombatTargetLocation() const
{
	return GetActorLocation();
}

bool ARREnemyCharacter::CanBeTargetedBy(const AActor& Attacker) const
{
	return RRCombatTeams::CanTarget(RRCombatTeams::GetTeamOf(Attacker), GetCombatTeam()) && Combat->GetCombatState() != ERRCombatState::Defeated;
}

bool ARREnemyCharacter::ReceiveHit(const FRRHitInfo& Hit)
{
	return Combat->HandleIncomingHit(Hit);
}

void ARREnemyCharacter::HandleCombatStateChanged(URRCombatComponent* CombatComponent, ERRCombatState NewState, ERRCombatState OldState)
{
	if (NewState == ERRCombatState::Defeated)
	{
		GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		if (DefeatedLifeSpan > 0.f)
		{
			SetLifeSpan(DefeatedLifeSpan);
		}
	}
}

void ARREnemyCharacter::HandleCounterWindowChanged(URRCombatComponent* CombatComponent, bool bOpen)
{
	AttackWarning->SetVisibility(bOpen);
}
