#pragma once

#include "CoreMinimal.h"
#include "Engine/World.h"

class AActor;

/**
 * Lege spelwereld voor tests, zonder level, GameMode of speler.
 * De test tikt de wereld zelf, zodat beweging en animatie synchroon en voorspelbaar verlopen.
 * De wereld wordt opgeruimd wanneer dit object uit scope gaat.
 */
class FRRTestWorld
{
public:
	FRRTestWorld();
	~FRRTestWorld();

	FRRTestWorld(const FRRTestWorld&) = delete;
	FRRTestWorld& operator=(const FRRTestWorld&) = delete;

	UWorld& GetWorld() const { return *World; }

	/** Laat de wereld een aantal frames van DeltaSeconds lopen. */
	void Tick(int32 Frames = 1, float DeltaSeconds = 1.f / 60.f);

	/** Zet een vlakke vloer neer met de bovenkant op Z = 0. */
	AActor* SpawnFloor();

	template <typename ActorType>
	ActorType* SpawnActor(UClass* Class, const FVector& Location, const FRotator& Rotation = FRotator::ZeroRotator)
	{
		FActorSpawnParameters SpawnParameters;
		SpawnParameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		return World->SpawnActor<ActorType>(Class, Location, Rotation, SpawnParameters);
	}

private:
	UWorld* World = nullptr;
};
