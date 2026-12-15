#include "RRUAFProefLocomotionComponent.h"

#include "Component/AnimNextComponent.h"
#include "GameFramework/Actor.h"
#include "RobotRogueliteUAFProef.h"

URRUAFProefLocomotionComponent::URRUAFProefLocomotionComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	// Dezelfde groep waarin het UAF-systeem draait: de waarde van deze frame is er voor de boom ze leest.
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

void URRUAFProefLocomotionComponent::BeginPlay()
{
	Super::BeginPlay();

	UAFComponent = GetOwner()->FindComponentByClass<UUAFComponent>();
	if (!UAFComponent)
	{
		UE_LOG(LogRRUAFProef, Warning, TEXT("%s heeft geen UAF-component: de loopsnelheid gaat nergens heen."), *GetNameSafe(GetOwner()));
		SetComponentTickEnabled(false);
	}
}

void URRUAFProefLocomotionComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	if (!UAFComponent)
	{
		return;
	}

	LastSpeed = static_cast<float>(GetOwner()->GetVelocity().Size2D());
	bLastUpdateAccepted = UAFComponent->SetVariable(FUAFInputVariableReference::FromName(SpeedVariableName, SpeedVariableProvider), LastSpeed);

	// Het systeem bestaat de eerste frames nog niet, dus een geweigerde update is pas na het begin een fout.
	if (!bLastUpdateAccepted && !bWarnedAboutRejectedUpdate && GetWorld()->GetTimeSeconds() > 1.f)
	{
		bWarnedAboutRejectedUpdate = true;
		UE_LOG(LogRRUAFProef, Warning, TEXT("%s: UAF neemt de variabele '%s' niet aan. Bestaat ze, met scope Input en type float?"), *GetNameSafe(GetOwner()), *SpeedVariableName.ToString());
	}
}
