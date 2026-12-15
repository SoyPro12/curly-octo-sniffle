#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Variables/UAFInputVariableReference.h"
#include "RRUAFProefLocomotionComponent.generated.h"

class UUAFComponent;

/**
 * Geeft de loopsnelheid van zijn eigenaar elke frame door aan het UAF-systeem van die eigenaar.
 *
 * Een Animation Blueprint haalt zulke waarden zelf op in zijn event graph. Een UAF-systeem draait op een worker thread
 * en mag de actor niet lezen, dus de spelcode duwt de waarde naar een invoervariabele van het systeem.
 * Bestaat alleen voor de UAF-proef.
 */
UCLASS(ClassGroup = (UAFProef), meta = (BlueprintSpawnableComponent))
class ROBOTROGUELITEUAFPROEF_API URRUAFProefLocomotionComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URRUAFProefLocomotionComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Horizontale snelheid (cm/s) die het laatst naar UAF gestuurd is. */
	float GetLastSpeed() const { return LastSpeed; }

	/** Of de laatste poging om de snelheid door te geven gelukt is. */
	bool WasLastUpdateAccepted() const { return bLastUpdateAccepted; }

protected:
	virtual void BeginPlay() override;

	/** Naam van de invoervariabele (float, scope Input) die de snelheid krijgt. */
	UPROPERTY(EditDefaultsOnly, Category = "UAF")
	FName SpeedVariableName = TEXT("Speed");

	/** Het asset dat de variabele declareert: het UAF-systeem zelf of een Shared Variables-asset. Verplicht. */
	UPROPERTY(EditDefaultsOnly, Category = "UAF")
	TObjectPtr<const UObject> SpeedVariableProvider;

	/** Het event van het UAF-systeem dat de anim tree draait. Dit component tikt ervoor, zodat de boom de snelheid van deze frame leest. */
	UPROPERTY(EditDefaultsOnly, Category = "UAF")
	FName SystemEventName = TEXT("PrePhysics");

private:
	UPROPERTY(Transient)
	TObjectPtr<UUAFComponent> UAFComponent;

	/** De variabele, één keer opgezocht bij het begin. */
	FUAFInputVariableReference SpeedVariable;

	float LastSpeed = 0.f;
	bool bLastUpdateAccepted = false;
	bool bWarnedAboutRejectedUpdate = false;
};
