#include "RRTestWorld.h"

#include "Components/BoxComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/Engine.h"
#include "GameFramework/Actor.h"
#include "GameFramework/WorldSettings.h"

FRRTestWorld::FRRTestWorld()
{
	const FName WorldName = MakeUniqueObjectName(GetTransientPackage(), UWorld::StaticClass(), TEXT("RRTestWorld"));
	World = UWorld::CreateWorld(EWorldType::Game, false, WorldName, GetTransientPackage());
	check(World);
	World->AddToRoot();

	FWorldContext& WorldContext = GEngine->CreateNewWorldContext(EWorldType::Game);
	WorldContext.SetCurrentWorld(World);

	World->InitializeActorsForPlay(FURL());
	World->GetWorldSettings()->NotifyBeginPlay();
}

FRRTestWorld::~FRRTestWorld()
{
	World->EndPlay(EEndPlayReason::LevelTransition);

	GEngine->ShutdownWorldNetDriver(World);
	World->DestroyWorld(true);
	World->SetPhysicsScene(nullptr);
	GEngine->DestroyWorldContext(World);
	World->RemoveFromRoot();
	World = nullptr;
}

void FRRTestWorld::Tick(int32 Frames, float DeltaSeconds)
{
	for (int32 Frame = 0; Frame < Frames; ++Frame)
	{
		World->Tick(LEVELTICK_All, DeltaSeconds);
		++GFrameCounter;
	}
}

AActor* FRRTestWorld::SpawnFloor()
{
	const FVector HalfExtent(5000.0, 5000.0, 50.0);

	AActor* Floor = SpawnActor<AActor>(AActor::StaticClass(), FVector(0.0, 0.0, -HalfExtent.Z));
	check(Floor);

	UBoxComponent* Box = NewObject<UBoxComponent>(Floor, TEXT("FloorBox"));
	Box->SetBoxExtent(HalfExtent);
	Box->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	Floor->SetRootComponent(Box);
	Box->RegisterComponent();
	Box->SetWorldLocation(FVector(0.0, 0.0, -HalfExtent.Z));

	return Floor;
}
