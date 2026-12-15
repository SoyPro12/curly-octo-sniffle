#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "RRPlayerController.generated.h"

class UInputMappingContext;
class UUserWidget;

/**
 * PlayerController van de speler. Voegt de Input Mapping Contexts toe en toont touch-besturing waar dat nodig is.
 * Overgenomen uit de Third Person-template.
 */
UCLASS(Abstract)
class ROBOTROGUELITE_API ARRPlayerController : public APlayerController
{
	GENERATED_BODY()

protected:
	virtual void BeginPlay() override;
	virtual void SetupInputComponent() override;

	/** True als de speler de touch-besturing op het scherm krijgt. */
	bool ShouldUseTouchControls() const;

	/** Mapping contexts die altijd actief zijn. */
	UPROPERTY(EditDefaultsOnly, Category = "Input|Input Mappings")
	TArray<TObjectPtr<UInputMappingContext>> DefaultMappingContexts;

	/** Mapping contexts die wegvallen bij touch-besturing, zoals kijken met de muis. */
	UPROPERTY(EditDefaultsOnly, Category = "Input|Input Mappings")
	TArray<TObjectPtr<UInputMappingContext>> MobileExcludedMappingContexts;

	UPROPERTY(EditDefaultsOnly, Category = "Input|Touch Controls")
	TSubclassOf<UUserWidget> MobileControlsWidgetClass;

	UPROPERTY(Transient)
	TObjectPtr<UUserWidget> MobileControlsWidget;

	/** Toont de touch-besturing ook op platformen zonder touchscreen. */
	UPROPERTY(EditDefaultsOnly, Config, Category = "Input|Touch Controls")
	bool bForceTouchControls = false;
};
