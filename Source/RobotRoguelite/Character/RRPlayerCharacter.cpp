#include "Character/RRPlayerCharacter.h"

#include "Camera/CameraComponent.h"
#include "Combat/RRCombatComponent.h"
#include "Combat/RRHealthComponent.h"
#include "Components/CapsuleComponent.h"
#include "EnhancedInputComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputActionValue.h"
#include "MotionWarpingComponent.h"
#include "RobotRoguelite.h"
#include "TimerManager.h"

ARRPlayerCharacter::ARRPlayerCharacter()
{
	GetCapsuleComponent()->InitCapsuleSize(42.f, 96.f);

	// De controller draait alleen de camera. Het personage draait mee met zijn bewegingsrichting.
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->bOrientRotationToMovement = true;
	Movement->RotationRate = FRotator(0.0, 500.0, 0.0);
	Movement->JumpZVelocity = 500.f;
	Movement->AirControl = 0.35f;
	// Snelheid, versnelling, remmen en wrijving zijn die van GASP (rennen), zodat de capsule beweegt zoals de
	// Motion Matching-animaties: MaxAcceleration 800, GroundFriction 5, en zonder input remmen met 2000.
	Movement->MaxWalkSpeed = 500.f;
	Movement->MinAnalogWalkSpeed = 20.f;
	Movement->MaxAcceleration = 800.f;
	Movement->GroundFriction = 5.f;
	Movement->BrakingDecelerationWalking = 2000.f;
	Movement->BrakingDecelerationFalling = 1500.f;

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->TargetArmLength = 400.f;
	CameraBoom->bUsePawnControlRotation = true;

	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->bUsePawnControlRotation = false;

	MotionWarping = CreateDefaultSubobject<UMotionWarpingComponent>(TEXT("MotionWarping"));
	Combat = CreateDefaultSubobject<URRCombatComponent>(TEXT("Combat"));
	Health = CreateDefaultSubobject<URRHealthComponent>(TEXT("Health"));
}

void ARRPlayerCharacter::BeginPlay()
{
	Super::BeginPlay();

	Combat->OnCombatStateChanged.AddUniqueDynamic(this, &ARRPlayerCharacter::HandleCombatStateChanged);
}

void ARRPlayerCharacter::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	GetWorldTimerManager().ClearTimer(RecoverTimer);

	Super::EndPlay(EndPlayReason);
}

void ARRPlayerCharacter::HandleCombatStateChanged(URRCombatComponent* CombatComponent, ERRCombatState NewState, ERRCombatState OldState)
{
	if (NewState == ERRCombatState::Defeated && RecoverDelay > 0.f)
	{
		GetWorldTimerManager().SetTimer(RecoverTimer, Combat.Get(), &URRCombatComponent::Revive, RecoverDelay, false);
	}
}

FVector ARRPlayerCharacter::GetCombatTargetLocation() const
{
	return GetActorLocation();
}

bool ARRPlayerCharacter::CanBeTargetedBy(const AActor& Attacker) const
{
	return RRCombatTeams::CanTarget(RRCombatTeams::GetTeamOf(Attacker), GetCombatTeam()) && Combat->GetCombatState() != ERRCombatState::Defeated;
}

bool ARRPlayerCharacter::ReceiveHit(const FRRHitInfo& Hit)
{
	return Combat->HandleIncomingHit(Hit);
}

void ARRPlayerCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	UEnhancedInputComponent* EnhancedInput = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (!EnhancedInput)
	{
		UE_LOG(LogRobotRoguelite, Error, TEXT("%s heeft geen Enhanced Input-component: de besturing werkt niet."), *GetNameSafe(this));
		return;
	}

	EnhancedInput->BindAction(JumpAction, ETriggerEvent::Started, this, &ARRPlayerCharacter::DoJumpStart);
	EnhancedInput->BindAction(JumpAction, ETriggerEvent::Completed, this, &ARRPlayerCharacter::DoJumpEnd);
	EnhancedInput->BindAction(MoveAction, ETriggerEvent::Triggered, this, &ARRPlayerCharacter::Move);
	EnhancedInput->BindAction(LookAction, ETriggerEvent::Triggered, this, &ARRPlayerCharacter::Look);
	EnhancedInput->BindAction(MouseLookAction, ETriggerEvent::Triggered, this, &ARRPlayerCharacter::Look);
	EnhancedInput->BindAction(AttackAction, ETriggerEvent::Started, this, &ARRPlayerCharacter::DoAttack);
	EnhancedInput->BindAction(CounterAction, ETriggerEvent::Started, this, &ARRPlayerCharacter::DoCounter);
}

bool ARRPlayerCharacter::CanJumpInternal_Implementation() const
{
	return Combat->GetCombatState() == ERRCombatState::Free && Super::CanJumpInternal_Implementation();
}

void ARRPlayerCharacter::Move(const FInputActionValue& Value)
{
	const FVector2D MovementVector = Value.Get<FVector2D>();
	DoMove(MovementVector.X, MovementVector.Y);
}

void ARRPlayerCharacter::Look(const FInputActionValue& Value)
{
	const FVector2D LookAxisVector = Value.Get<FVector2D>();
	DoLook(LookAxisVector.X, LookAxisVector.Y);
}

void ARRPlayerCharacter::DoMove(float Right, float Forward)
{
	const AController* CurrentController = GetController();
	if (!CurrentController)
	{
		return;
	}

	// Vooruit en rechts volgen de kijkrichting van de camera, zonder helling.
	const FRotator YawRotation(0.0, CurrentController->GetControlRotation().Yaw, 0.0);
	const FRotationMatrix YawMatrix(YawRotation);
	const FVector ForwardDirection = YawMatrix.GetUnitAxis(EAxis::X);
	const FVector RightDirection = YawMatrix.GetUnitAxis(EAxis::Y);

	// De doelkeuze leest de stick ook als het personage niet mag bewegen: een aanval uit de buffer kan net dan starten.
	Combat->SetStickDirection(ForwardDirection * Forward + RightDirection * Right);

	// Geraakt, verslagen of in een counter beweegt de stick het personage niet.
	const ERRCombatState State = Combat->GetCombatState();
	if (State != ERRCombatState::Free && State != ERRCombatState::Attacking)
	{
		return;
	}

	AddMovementInput(ForwardDirection, Forward);
	AddMovementInput(RightDirection, Right);
}

void ARRPlayerCharacter::DoLook(float Yaw, float Pitch)
{
	if (GetController())
	{
		AddControllerYawInput(Yaw);
		AddControllerPitchInput(Pitch);
	}
}

void ARRPlayerCharacter::DoJumpStart()
{
	Jump();
}

void ARRPlayerCharacter::DoJumpEnd()
{
	StopJumping();
}

void ARRPlayerCharacter::DoAttack()
{
	Combat->RequestAttack();
}

void ARRPlayerCharacter::DoCounter()
{
	Combat->TryCounter();
}
