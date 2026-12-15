#include "Combat/RRTrainingDummy.h"

#include "Combat/RRHealthComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/CollisionProfile.h"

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
