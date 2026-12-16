#include "Combat/RRTrainingDummy.h"

#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Combat/RRHealthComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "RobotRoguelite.h"
#include "TimerManager.h"
#include "VisualLogger/VisualLogger.h"

namespace
{
	// Zelfde capsule als het spelerspersonage, zodat de pop even groot is als een vijand later.
	constexpr float DummyCapsuleRadius = 42.f;
	constexpr float DummyCapsuleHalfHeight = 96.f;
}

ARRTrainingDummy::ARRTrainingDummy()
{
	PrimaryActorTick.bCanEverTick = false;

	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule"));
	Capsule->InitCapsuleSize(DummyCapsuleRadius, DummyCapsuleHalfHeight);
	Capsule->SetCollisionProfileName(UCollisionProfile::Pawn_ProfileName);
	Capsule->SetCanEverAffectNavigation(false);
	SetRootComponent(Capsule);

	Mesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Capsule);
	// De mannequin staat met de voeten op de oorsprong en kijkt langs +Y: zak tot de onderkant van de capsule en draai naar +X.
	Mesh->SetRelativeLocationAndRotation(FVector(0.0, 0.0, -DummyCapsuleHalfHeight), FRotator(0.0, -90.0, 0.0));
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	Health = CreateDefaultSubobject<URRHealthComponent>(TEXT("Health"));
}

FVector ARRTrainingDummy::GetCombatTargetLocation() const
{
	return GetActorLocation();
}

bool ARRTrainingDummy::CanBeTargetedBy(const AActor& Attacker) const
{
	return !Health || !Health->IsDefeated();
}

bool ARRTrainingDummy::ReceiveHit(const FRRHitInfo& Hit)
{
	if (!Health || Health->IsDefeated())
	{
		return false;
	}

	Health->ApplyHealthChange(Hit.Instigator.Get(), -Hit.Damage);

	// Een reactie of nederlaag verplaatst de pop niet: ze is geen Character, dus niemand past de root motion van de montage toe.
	const bool bDefeated = Health->IsDefeated();
	UAnimMontage* Montage = ChooseReactionMontage(Hit, bDefeated);
	const bool bPlaying = PlayMontage(Montage);
	if (bDefeated && bPlaying)
	{
		PlayingDefeatMontage = Montage;
	}

	// De kant staat in de logregel zelf: in een Shipping-build valt de Visual Logger weg, en de berekening mee.
	UE_VLOG(this, LogRRCombat, Log, TEXT("Pop geraakt door %s: schade %.1f, levenspunten %.0f van %.0f, kant %s, %s %s"),
		*GetNameSafe(Hit.Instigator.Get()), Hit.Damage, Health->GetHealth(), Health->GetMaxHealth(),
		*UEnum::GetValueAsString(RRHitReaction::ClassifyHitDirection(GetActorForwardVector(), Hit.StrikeDirection)),
		bDefeated ? TEXT("nederlaag") : TEXT("reactie"), Montage ? *Montage->GetName() : TEXT("(geen montage)"));
	UE_VLOG_WORLDTEXT(this, LogRRCombat, Log, GetActorLocation() + FVector(0.0, 0.0, 120.0), bDefeated ? FColor::Red : FColor::White, TEXT("%.0f / %.0f"), Health->GetHealth(), Health->GetMaxHealth());
	return true;
}

UAnimMontage* ARRTrainingDummy::ChooseReactionMontage(const FRRHitInfo& Hit, bool bDefeated) const
{
	const TMap<ERRHitDirection, TObjectPtr<UAnimMontage>>& Montages = bDefeated ? DefeatMontages : HitReactionMontages;
	const ERRHitDirection Direction = RRHitReaction::ClassifyHitDirection(GetActorForwardVector(), Hit.StrikeDirection);
	if (const TObjectPtr<UAnimMontage>* Montage = Montages.Find(Direction); Montage && *Montage)
	{
		return *Montage;
	}

	// De algemeenste reactie is die van voor.
	const TObjectPtr<UAnimMontage>* Front = Montages.Find(ERRHitDirection::Front);
	return Front ? Front->Get() : nullptr;
}

void ARRTrainingDummy::BeginPlay()
{
	Super::BeginPlay();

	if (Health)
	{
		Health->OnDefeated.AddUniqueDynamic(this, &ARRTrainingDummy::HandleDefeated);
	}
}

void ARRTrainingDummy::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	GetWorldTimerManager().ClearTimer(RecoverTimer);

	Super::EndPlay(EndPlayReason);
}

void ARRTrainingDummy::HandleDefeated(URRHealthComponent* HealthComponent, AActor* DefeatedBy)
{
	if (RecoverDelay > 0.f)
	{
		GetWorldTimerManager().SetTimer(RecoverTimer, this, &ARRTrainingDummy::Recover, RecoverDelay, false);
	}
}

void ARRTrainingDummy::Recover()
{
	if (Health)
	{
		Health->ResetHealth();
	}

	// De nederlaagmontage houdt haar laatste houding vast; ze stopt pas hier, met haar eigen uitfaden.
	UAnimInstance* AnimInstance = Mesh ? Mesh->GetAnimInstance() : nullptr;
	if (AnimInstance && PlayingDefeatMontage)
	{
		AnimInstance->Montage_StopWithBlendOut(PlayingDefeatMontage->GetBlendOutArgs(), PlayingDefeatMontage);
	}
	PlayingDefeatMontage = nullptr;

	UE_VLOG(this, LogRRCombat, Log, TEXT("Pop staat weer recht: levenspunten %.0f"), Health ? Health->GetHealth() : 0.f);
}

bool ARRTrainingDummy::PlayMontage(UAnimMontage* Montage)
{
	UAnimInstance* AnimInstance = Mesh ? Mesh->GetAnimInstance() : nullptr;
	return AnimInstance && Montage && AnimInstance->Montage_Play(Montage) > 0.f;
}
