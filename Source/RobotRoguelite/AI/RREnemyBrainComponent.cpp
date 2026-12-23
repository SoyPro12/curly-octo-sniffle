#include "AI/RREnemyBrainComponent.h"

#include "Combat/RRAttackTokenSubsystem.h"
#include "Combat/RRCombatComponent.h"
#include "Combat/RRCombatTarget.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "RobotRoguelite.h"
#include "VisualLogger/VisualLogger.h"

URREnemyBrainComponent::URREnemyBrainComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void URREnemyBrainComponent::BeginPlay()
{
	Super::BeginPlay();

	OwnerCharacter = Cast<ACharacter>(GetOwner());
	Combat = OwnerCharacter ? OwnerCharacter->FindComponentByClass<URRCombatComponent>() : nullptr;
	if (!Combat)
	{
		UE_LOG(LogRobotRoguelite, Error, TEXT("%s: de eigenaar van een RREnemyBrainComponent moet een ACharacter met een RRCombatComponent zijn."), *GetNameSafe(GetOwner()));
		SetComponentTickEnabled(false);
		return;
	}
	Combat->OnCombatStateChanged.AddUniqueDynamic(this, &URREnemyBrainComponent::HandleCombatStateChanged);

	// Het brein geeft de invoer, de beweging gebruikt ze in dezelfde frame.
	OwnerCharacter->GetCharacterMovement()->AddTickPrerequisiteComponent(this);

	RandomStream.Initialize(RandomSeed != 0 ? RandomSeed : FMath::Rand());
	OrbitDirection = RandomStream.RandRange(0, 1) == 0 ? -1.0 : 1.0;
}

void URREnemyBrainComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	// Ook als alleen dit component verdwijnt, of het level uit de wereld gaat: het vangnet van de aanvalsmanager ziet alleen
	// een houder die vernietigd is.
	GiveUpTurn();
	if (Combat)
	{
		Combat->OnCombatStateChanged.RemoveDynamic(this, &URREnemyBrainComponent::HandleCombatStateChanged);
	}

	Super::EndPlay(EndPlayReason);
}

void URREnemyBrainComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	if (!bHasChosenTarget)
	{
		AActor* PlayerPawn = UGameplayStatics::GetPlayerPawn(this, 0);
		if (PlayerPawn != Target.Get())
		{
			AssignTarget(PlayerPawn);
		}
	}

	UpdateState();
	UpdateMovement(DeltaTime);
}

void URREnemyBrainComponent::SetTarget(AActor* NewTarget)
{
	bHasChosenTarget = true;
	AssignTarget(NewTarget);
}

void URREnemyBrainComponent::AssignTarget(AActor* NewTarget)
{
	Target = NewTarget;
	TargetCombat = NewTarget ? NewTarget->FindComponentByClass<URRCombatComponent>() : nullptr;
}

void URREnemyBrainComponent::UpdateState()
{
	// Uit Staggered komt de vijand via het combat-component, en uit Defeated nooit.
	if (State == ERREnemyState::Staggered || State == ERREnemyState::Defeated)
	{
		return;
	}

	if (!IsTargetAttackable())
	{
		SetState(ERREnemyState::Idle);
		return;
	}

	const double Distance = GetDistanceToTarget();
	const double TimeInState = GetTimeSeconds() - StateStartTime;
	switch (State)
	{
	case ERREnemyState::Idle:
		if (RREnemyBrain::ShouldEngage(Distance, Tuning))
		{
			SetState(ERREnemyState::Approach);
		}
		break;
	case ERREnemyState::Approach:
		SetState(RREnemyBrain::ChooseApproachOrCircle(State, Distance, Tuning));
		break;
	case ERREnemyState::Circle:
		SetState(RREnemyBrain::ChooseApproachOrCircle(State, Distance, Tuning));
		if (State == ERREnemyState::Circle)
		{
			TryStartTelegraph(Distance);
		}
		break;
	case ERREnemyState::Telegraph:
		if (TimeInState >= Tuning.TelegraphDuration)
		{
			StartAttack();
		}
		break;
	case ERREnemyState::Attack:
		// Het einde van de aanval komt als melding. Verdween de montage zonder melding, dan hield de vijand zijn token voorgoed.
		Combat->FinishLostAttack();
		break;
	case ERREnemyState::Recover:
		if (TimeInState >= Tuning.RecoverDuration)
		{
			SetState(ERREnemyState::Circle);
		}
		break;
	default:
		break;
	}
}

void URREnemyBrainComponent::TryStartTelegraph(double Distance)
{
	const double Now = GetTimeSeconds();
	if (!NextAttackTime.IsSet() || Now < NextAttackTime.GetValue() || Combat->GetCombatState() != ERRCombatState::Free)
	{
		return;
	}

	const IRRCombatTarget* CombatTarget = Cast<IRRCombatTarget>(Target.Get());
	if (!CombatTarget)
	{
		return;
	}

	// Het hoogteverschil telt zoals in de doelkeuze van de aanval: die weigert een doelwit op een ander niveau.
	const FVector TargetLocation = CombatTarget->GetCombatTargetLocation();
	RREnemyBrain::FAttackContext Context;
	Context.Distance = Distance;
	Context.HeightDifference = TargetLocation.Z - OwnerCharacter->GetActorLocation().Z;
	Context.MaxHeightDifference = Combat->GetMaxTargetHeightDifference();
	Context.bInSight = Combat->HasLineOfSight(TargetLocation);
	Context.bTargetAttackable = IsTargetAttackable();
	if (!RREnemyBrain::CanStartAttack(Context, Tuning))
	{
		return;
	}

	URRAttackTokenSubsystem* Tokens = UWorld::GetSubsystem<URRAttackTokenSubsystem>(GetWorld());
	if (!Tokens || !Tokens->RequestToken(GetOwner()))
	{
		NextAttackTime = Now + Tuning.TokenRetryInterval;
		return;
	}

	SetState(ERREnemyState::Telegraph);
	if (State == ERREnemyState::Telegraph)
	{
		Combat->OpenCounterWindow();
	}
}

void URREnemyBrainComponent::StartAttack()
{
	// In Telegraph gaf het brein geen bewegingsinvoer, dus de aanval kiest het dichtste doelwit dat de vijand mag aanvallen.
	SetState(ERREnemyState::Attack);
	if (State == ERREnemyState::Attack && !Combat->TryAttack())
	{
		SetState(ERREnemyState::Recover);
	}
}

void URREnemyBrainComponent::SetState(ERREnemyState NewState)
{
	if (NewState == State)
	{
		return;
	}

	const ERREnemyState OldState = State;
	State = NewState;
	StateStartTime = GetTimeSeconds();

	if (NewState != ERREnemyState::Telegraph && NewState != ERREnemyState::Attack)
	{
		GiveUpTurn();
	}

	if (NewState == ERREnemyState::Circle)
	{
		if (!NextAttackTime.IsSet())
		{
			NextAttackTime = StateStartTime + RREnemyBrain::DrawAttackInterval(RandomStream, Tuning);
		}
	}
	else if (NewState != ERREnemyState::Approach)
	{
		NextAttackTime.Reset();
	}

	// Hieruit komt hij niet terug: er is niets meer om bij te werken.
	if (NewState == ERREnemyState::Defeated)
	{
		SetComponentTickEnabled(false);
	}

	UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Vijand: %s naar %s"), *UEnum::GetValueAsString(OldState), *UEnum::GetValueAsString(NewState));
	OnEnemyStateChanged.Broadcast(this, NewState, OldState);
}

void URREnemyBrainComponent::GiveUpTurn()
{
	if (URRAttackTokenSubsystem* Tokens = UWorld::GetSubsystem<URRAttackTokenSubsystem>(GetWorld()))
	{
		Tokens->ReleaseToken(GetOwner());
	}
	if (Combat)
	{
		Combat->CloseCounterWindow();
	}
}

void URREnemyBrainComponent::HandleCombatStateChanged(URRCombatComponent* CombatComponent, ERRCombatState NewCombatState, ERRCombatState OldCombatState)
{
	if (State == ERREnemyState::Defeated)
	{
		return;
	}

	switch (NewCombatState)
	{
	case ERRCombatState::Staggered:
		SetState(ERREnemyState::Staggered);
		break;
	case ERRCombatState::Defeated:
		SetState(ERREnemyState::Defeated);
		break;
	case ERRCombatState::Free:
		if (State == ERREnemyState::Attack)
		{
			SetState(ERREnemyState::Recover);
		}
		else if (State == ERREnemyState::Staggered)
		{
			SetState(ERREnemyState::Circle);
		}
		break;
	default:
		break;
	}
}

void URREnemyBrainComponent::UpdateMovement(float DeltaTime)
{
	const AActor* TargetActor = Target.Get();
	if (!TargetActor)
	{
		return;
	}

	if (State == ERREnemyState::Telegraph)
	{
		// Even snel als het personage in zijn looprichting draait. Alleen de yaw.
		const FRotator Rotation = OwnerCharacter->GetActorRotation();
		const FVector ToTarget = TargetActor->GetActorLocation() - OwnerCharacter->GetActorLocation();
		const float MaxTurn = static_cast<float>(OwnerCharacter->GetCharacterMovement()->GetDeltaRotation(DeltaTime).Yaw);
		const float Yaw = FMath::FixedTurn(static_cast<float>(Rotation.Yaw), static_cast<float>(ToTarget.Rotation().Yaw), MaxTurn);
		OwnerCharacter->SetActorRotation(FRotator(Rotation.Pitch, Yaw, Rotation.Roll));
		return;
	}

	// Valt zijn doelwit hem aan, dan blijft de vijand staan: de slag warpt naar waar hij bij de start stond.
	if (TargetCombat.IsValid() && TargetCombat->GetCurrentTarget() == GetOwner())
	{
		return;
	}

	TArray<FVector, TInlineAllocator<8>> Neighbours;
	if (State == ERREnemyState::Circle || State == ERREnemyState::Recover)
	{
		Neighbours = FindNeighbours();
	}
	RREnemyBrain::FMoveContext Context;
	Context.Location = OwnerCharacter->GetActorLocation();
	Context.TargetLocation = TargetActor->GetActorLocation();
	Context.Neighbours = Neighbours;
	Context.OrbitDirection = OrbitDirection;
	if (RREnemyBrain::ShouldReverseOrbit(Context, Tuning))
	{
		OrbitDirection = -OrbitDirection;
		Context.OrbitDirection = OrbitDirection;
	}
	OwnerCharacter->AddMovementInput(RREnemyBrain::ComputeMoveInput(State, Context, Tuning));
}

bool URREnemyBrainComponent::IsTargetAttackable() const
{
	const IRRCombatTarget* CombatTarget = Cast<IRRCombatTarget>(Target.Get());
	return CombatTarget && Combat->CanAttack(*CombatTarget);
}

double URREnemyBrainComponent::GetDistanceToTarget() const
{
	return FVector::Dist2D(OwnerCharacter->GetActorLocation(), Target->GetActorLocation());
}

TArray<FVector, TInlineAllocator<8>> URREnemyBrainComponent::FindNeighbours() const
{
	TArray<FVector, TInlineAllocator<8>> Neighbours;
	const UWorld* World = GetWorld();
	if (!World || Tuning.SeparationDistance <= 0.f)
	{
		return Neighbours;
	}

	TArray<FOverlapResult> Overlaps;
	const FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(RREnemyNeighbours), false, OwnerCharacter);
	World->OverlapMultiByObjectType(Overlaps, OwnerCharacter->GetActorLocation(), FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeSphere(Tuning.SeparationDistance), QueryParams);

	// Een vijand met meer dan één pawn-component komt meer dan eens voor, maar duwt één keer.
	TArray<const AActor*, TInlineAllocator<8>> Seen;
	for (const FOverlapResult& Overlap : Overlaps)
	{
		const AActor* Actor = Overlap.GetActor();
		if (!Actor || Seen.Contains(Actor))
		{
			continue;
		}
		Seen.Add(Actor);

		const URREnemyBrainComponent* Brain = Actor->FindComponentByClass<URREnemyBrainComponent>();
		if (Brain && Brain->GetState() != ERREnemyState::Defeated)
		{
			Neighbours.Add(Actor->GetActorLocation());
		}
	}
	return Neighbours;
}

double URREnemyBrainComponent::GetTimeSeconds() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetTimeSeconds() : 0.0;
}
