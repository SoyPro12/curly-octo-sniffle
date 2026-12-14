#include "Characters/TrainingDummy.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "RobotRoguelite.h"
#include "UObject/ConstructorHelpers.h"

ATrainingDummy::ATrainingDummy()
{
	PrimaryActorTick.bCanEverTick = false;

	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule"));
	Capsule->InitCapsuleSize(40.f, 90.f);
	Capsule->SetCollisionProfileName(UCollisionProfile::Pawn_ProfileName);
	RootComponent = Capsule;

	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Capsule);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	// Engine-cilinder is 100x100x100 cm met het draaipunt in het midden: schalen naar 80 breed en 180 hoog.
	Body->SetRelativeScale3D(FVector(0.8f, 0.8f, 1.8f));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (CylinderMesh.Succeeded())
	{
		Body->SetStaticMesh(CylinderMesh.Object);
	}
}

float ATrainingDummy::TakeDamage(float DamageAmount, FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	const float Applied = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);

	++HitCount;
	TotalDamage += Applied;
	OnHit.Broadcast(Applied, DamageCauser);

	UE_LOG(LogRobotRoguelite, Log, TEXT("%s geraakt: %.0f schade (treffer %d)."), *GetName(), Applied, HitCount);
	if (bShowHitsOnScreen && GEngine)
	{
		GEngine->AddOnScreenDebugMessage(-1, 1.5f, FColor::Orange, FString::Printf(TEXT("%s: treffer %d (%.0f schade)"), *GetName(), HitCount, Applied));
	}

	return Applied;
}

void ATrainingDummy::ResetStats()
{
	HitCount = 0;
	TotalDamage = 0.f;
}
