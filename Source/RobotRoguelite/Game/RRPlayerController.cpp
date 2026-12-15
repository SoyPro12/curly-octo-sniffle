#include "Game/RRPlayerController.h"

#include "Blueprint/UserWidget.h"
#include "Engine/LocalPlayer.h"
#include "EnhancedInputSubsystems.h"
#include "InputMappingContext.h"
#include "RobotRoguelite.h"
#include "Widgets/Input/SVirtualJoystick.h"

void ARRPlayerController::BeginPlay()
{
	Super::BeginPlay();

	if (!IsLocalPlayerController() || !ShouldUseTouchControls())
	{
		return;
	}

	MobileControlsWidget = CreateWidget<UUserWidget>(this, MobileControlsWidgetClass);
	if (MobileControlsWidget)
	{
		MobileControlsWidget->AddToPlayerScreen(0);
	}
	else
	{
		UE_LOG(LogRobotRoguelite, Error, TEXT("De widget voor touch-besturing kon niet gemaakt worden."));
	}
}

void ARRPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();

	if (!IsLocalPlayerController())
	{
		return;
	}

	UEnhancedInputLocalPlayerSubsystem* InputSubsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer());
	if (!InputSubsystem)
	{
		return;
	}

	for (const UInputMappingContext* Context : DefaultMappingContexts)
	{
		InputSubsystem->AddMappingContext(Context, 0);
	}

	if (!ShouldUseTouchControls())
	{
		for (const UInputMappingContext* Context : MobileExcludedMappingContexts)
		{
			InputSubsystem->AddMappingContext(Context, 0);
		}
	}
}

bool ARRPlayerController::ShouldUseTouchControls() const
{
	return SVirtualJoystick::ShouldDisplayTouchInterface() || bForceTouchControls;
}
