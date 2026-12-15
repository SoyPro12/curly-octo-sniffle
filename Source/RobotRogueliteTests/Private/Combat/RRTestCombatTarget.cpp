#include "Combat/RRTestCombatTarget.h"

#include "Components/CapsuleComponent.h"
#include "Engine/CollisionProfile.h"

ARRTestCombatTarget::ARRTestCombatTarget()
{
	PrimaryActorTick.bCanEverTick = false;

	// Zelfde capsule en botsing als ARRTrainingDummy.
	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule"));
	Capsule->InitCapsuleSize(42.f, 96.f);
	Capsule->SetCollisionProfileName(UCollisionProfile::Pawn_ProfileName);
	SetRootComponent(Capsule);
}

bool ARRTestCombatTarget::ReceiveHit(const FRRHitInfo& Hit)
{
	ReceivedHits.Add(Hit);
	if (OnReceivedHit)
	{
		OnReceivedHit();
	}
	return true;
}
