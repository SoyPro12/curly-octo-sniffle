#include "RRUAFProefLocomotionComponent.h"

#include "Component/AnimNextComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/PawnMovementComponent.h"
#include "RobotRogueliteUAFProef.h"

URRUAFProefLocomotionComponent::URRUAFProefLocomotionComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

void URRUAFProefLocomotionComponent::BeginPlay()
{
	Super::BeginPlay();

	AActor* Owner = GetOwner();
	UAFComponent = Owner->FindComponentByClass<UUAFComponent>();
	if (!UAFComponent || !SpeedVariableProvider || SpeedVariableName.IsNone())
	{
		UE_LOG(LogRRUAFProef, Warning, TEXT("%s: geen UAF-component, of de variabele voor de loopsnelheid is niet ingesteld. De snelheid gaat nergens heen."), *GetNameSafe(Owner));
		UAFComponent = nullptr;
		SetComponentTickEnabled(false);
		return;
	}

	SpeedVariable = FUAFInputVariableReference::FromName(SpeedVariableName, SpeedVariableProvider);

	// Eerst de beweging, dan dit component, dan het UAF-systeem: zo leest de anim tree de snelheid van deze frame.
	if (UPawnMovementComponent* Movement = Owner->FindComponentByClass<UPawnMovementComponent>())
	{
		AddTickPrerequisiteComponent(Movement);
	}
	UAFComponent->AddComponentPrerequisite(this, SystemEventName);
}

void URRUAFProefLocomotionComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	if (!UAFComponent)
	{
		return;
	}

	LastSpeed = static_cast<float>(GetOwner()->GetVelocity().Size2D());
	bLastUpdateAccepted = UAFComponent->SetVariable(SpeedVariable, LastSpeed);

	// Het systeem bestaat de eerste frames nog niet, dus een geweigerde update is pas na het begin een fout.
	if (!bLastUpdateAccepted && !bWarnedAboutRejectedUpdate && GetWorld()->GetTimeSeconds() > 1.f)
	{
		bWarnedAboutRejectedUpdate = true;
		UE_LOG(LogRRUAFProef, Warning, TEXT("%s: UAF neemt de variabele '%s' niet aan. Bestaat ze, met scope Input en type float?"), *GetNameSafe(GetOwner()), *SpeedVariableName.ToString());
	}
}
