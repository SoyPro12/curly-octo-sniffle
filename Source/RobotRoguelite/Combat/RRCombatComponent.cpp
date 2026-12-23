#include "Combat/RRCombatComponent.h"

#include "Algo/Copy.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Combat/RRCombatTarget.h"
#include "Combat/RRCombatTargeting.h"
#include "Combat/RRCombatTeams.h"
#include "Combat/RRHealthComponent.h"
#include "Combat/RRMoveset.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "MotionWarpingComponent.h"
#include "RobotRoguelite.h"
#include "TimerManager.h"
#include "VisualLogger/VisualLogger.h"

namespace
{
	// Het vangnet voor het einde van een reactie of counter komt zo lang (s) na de volle duur van de montage, dus altijd na haar
	// eigen melding.
	constexpr float MontageTimeoutMargin = 0.1f;
}

URRCombatComponent::URRCombatComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void URRCombatComponent::BeginPlay()
{
	Super::BeginPlay();

	OwnerCharacter = Cast<ACharacter>(GetOwner());
	if (!OwnerCharacter)
	{
		UE_LOG(LogRobotRoguelite, Error, TEXT("%s: de eigenaar van een RRCombatComponent moet een ACharacter zijn."), *GetNameSafe(GetOwner()));
		return;
	}

	MotionWarping = OwnerCharacter->FindComponentByClass<UMotionWarpingComponent>();
	if (!MotionWarping)
	{
		UE_LOG(LogRobotRoguelite, Warning, TEXT("%s heeft geen MotionWarpingComponent: aanvallen spelen zonder warp."), *GetNameSafe(GetOwner()));
	}

	Health = OwnerCharacter->FindComponentByClass<URRHealthComponent>();
	if (Health)
	{
		Health->OnDefeated.AddUniqueDynamic(this, &URRCombatComponent::HandleHealthDefeated);
	}

	WarnAboutMovesetProblems();

	// Wie in de lucht drukt, slaat bij de landing. LandedDelegate komt te vroeg: ProcessLanded roept Landed aan voor
	// SetPostLandedPhysics de bewegingsmodus op lopen zet, en dan faalt TryAttack nog op de grondcontrole.
	OwnerCharacter->MovementModeChangedDelegate.AddUniqueDynamic(this, &URRCombatComponent::HandleMovementModeChanged);
}

void URRCombatComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (OwnerCharacter)
	{
		OwnerCharacter->MovementModeChangedDelegate.RemoveDynamic(this, &URRCombatComponent::HandleMovementModeChanged);
	}

	if (Health)
	{
		Health->OnDefeated.RemoveDynamic(this, &URRCombatComponent::HandleHealthDefeated);
	}
	ClearStaggerTimer();
	ClearCounterTimer();

	// Het component kan verdwijnen terwijl het personage blijft: de mesh krijgt dan haar eigen instelling terug.
	CloseAllHitWindows(TEXT("het component stopt"));
	RestoreBoneRefresh();
	CloseCounterWindow();

	Super::EndPlay(EndPlayReason);
}

bool URRCombatComponent::TryAttack()
{
	const URRMoveset* ActiveMoveset = GetMoveset();
	if (!ActiveMoveset || !OwnerCharacter)
	{
		return false;
	}

	UAnimInstance* AnimInstance = GetAnimInstance();
	if (!AnimInstance)
	{
		return false;
	}

	FinishLostAttack();

	// Wie geraakt of verslagen is, of een counter uitvoert, valt niet aan.
	if (CombatState != ERRCombatState::Free && CombatState != ERRCombatState::Attacking)
	{
		return false;
	}

	// Tijdens een aanval kan alleen een vervolgslag starten, en alleen in het combovenster.
	const bool bFollowUp = CombatState == ERRCombatState::Attacking;
	if (bFollowUp && !bComboWindowOpen)
	{
		return false;
	}

	// De aanval is een grondaanval: in de lucht zou het personage horizontaal naar zijn doelwit zweven.
	const UCharacterMovementComponent* Movement = OwnerCharacter->GetCharacterMovement();
	if (!Movement || !Movement->IsMovingOnGround())
	{
		return false;
	}

	const bool bComboContinues = bFollowUp || GetComboStep() != INDEX_NONE;
	const int32 Step = RRCombo::ResolveComboStep(ComboStep, ActiveMoveset->GetNumSteps(), bComboContinues);

	// Elke slag kiest opnieuw een doelwit, ook een vervolgslag, met de stickrichting van dit moment.
	const FVector Direction = GetAttackDirection();
	AActor* Target = FindAttackTarget(Direction);
	FRRAttackContext Context;
	if (const IRRCombatTarget* CombatTarget = Cast<IRRCombatTarget>(Target))
	{
		// Hoek en afstand van voor de draai en de warp: de aanval kiest op hoe het doelwit nu staat.
		const FVector AttackerLocation = OwnerCharacter->GetActorLocation();
		const FVector TargetLocation = CombatTarget->GetCombatTargetLocation();
		Context.bHasTarget = true;
		Context.TargetDistance = FVector::Dist2D(AttackerLocation, TargetLocation);
		Context.TargetAngle = RRCombatTargeting::ComputeHorizontalAngle(AttackerLocation, OwnerCharacter->GetActorForwardVector(), TargetLocation);
		Context.bTargetOnLeft = RRCombatTargeting::IsOnLeft(AttackerLocation, OwnerCharacter->GetActorForwardVector(), TargetLocation);
	}

	const FRRAttackDefinition* Attack = ActiveMoveset->SelectAttack(Step, Context);
	UAnimMontage* Montage = Attack ? Attack->Montage.Get() : nullptr;
	if (!Montage)
	{
		return false;
	}

	// Een nieuwe montage stopt de vorige, en de melding dat die uitfaadt komt dan binnen Montage_Play. Het volgnummer gaat
	// daarom vooraf omhoog: die melding hoort dan bij de vorige aanval en sluit de vervolgslag niet af.
	const uint32 PreviousSerial = AttackSerial;
	++AttackSerial;
	if (AnimInstance->Montage_Play(Montage) <= 0.f)
	{
		// Meestal stopt Montage_Play niets als de montage niet kan spelen, en loopt de vorige aanval gewoon door.
		// Breekt een handler van de vorige montage de AnimInstance af, dan kan die al gestopt zijn zonder dat haar
		// melding telde; de controle op IsAttackMontagePlaying bovenaan maakt het personage dan bij de volgende poging vrij.
		AttackSerial = PreviousSerial;
		return false;
	}

	// Zonder doelwit slaat het personage in de lucht, in de richting van de stick. Alleen de yaw draait. Montage_Play
	// verplaatst nog niets: de root motion van de montage loopt pas bij de volgende tick, en dan al in de nieuwe richting.
	// Zonder stick blijft de kijkrichting.
	const bool bTurnToStick = !Target && !RRCombatTargeting::IsNeutralDirection(Direction);
	if (bTurnToStick)
	{
		const FRotator Rotation = OwnerCharacter->GetActorRotation();
		OwnerCharacter->SetActorRotation(FRotator(Rotation.Pitch, Direction.Rotation().Yaw, Rotation.Roll));
	}

	ComboStep = Step;
	BeginStrike(*AnimInstance, *Montage, Attack->Damage, Target, Attack->StandOffDistance > 0.f ? Attack->StandOffDistance : AttackStandOffDistance);

	UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Aanval stap %d%s: %s, doelwit %s, hoek %.0f graden%s"), Step, bFollowUp ? TEXT(" (vervolgslag)") : TEXT(""), *GetNameSafe(Montage), *GetNameSafe(Target), Context.TargetAngle, bTurnToStick ? TEXT(", draait naar de stick") : TEXT(""));
	UE_VLOG_WORLDTEXT(GetOwner(), LogRRCombat, Log, OwnerCharacter->GetActorLocation() + FVector(0.0, 0.0, 120.0), FColor::Orange, TEXT("Stap %d"), Step);
	SetCombatState(ERRCombatState::Attacking);
	return true;
}

void URRCombatComponent::BeginStrike(UAnimInstance& AnimInstance, UAnimMontage& Montage, float Damage, AActor* Target, float StandOffDistance)
{
	// De instantie onderscheidt deze slag van een vorige met dezelfde montage, die misschien nog uitfaadt.
	const FAnimMontageInstance* MontageInstance = AnimInstance.GetActiveInstanceForMontage(&Montage);
	AttackMontageInstanceID = MontageInstance ? MontageInstance->GetInstanceID() : INDEX_NONE;
	CurrentAttackMontage = &Montage;
	CurrentAttackDamage = Damage;
	CurrentTarget = Target;
	bComboWindowOpen = false;
	InputBuffer.Clear();
	UpdateWarpTarget(Target, StandOffDistance);

	// Elke slag begint met een lege lijst geraakte doelwitten. Een raakvenster van de vorige slag telt niet meer.
	CloseAllHitWindows(TEXT("een nieuwe slag begint"));
	HitActors.Reset();
	ForceBoneRefresh();

	// De slag is voorbij zodra de montage begint uit te faden. De eindmelding dient als vangnet.
	FOnMontageBlendingOutStarted BlendingOut = FOnMontageBlendingOutStarted::CreateUObject(this, &URRCombatComponent::HandleAttackMontageFinished, AttackSerial);
	AnimInstance.Montage_SetBlendingOutDelegate(BlendingOut, &Montage);
	FOnMontageEnded Ended = FOnMontageEnded::CreateUObject(this, &URRCombatComponent::HandleAttackMontageFinished, AttackSerial);
	AnimInstance.Montage_SetEndDelegate(Ended, &Montage);
}

void URRCombatComponent::AbortStrike()
{
	// Het volgnummer gaat vooraf omhoog: de melding van de montage die hier stopt, maakt het personage niet vrij.
	++AttackSerial;
	UAnimMontage* Montage = CurrentAttackMontage;
	EndAttack();
	StopMontage(Montage);
}

bool URRCombatComponent::TryCounter()
{
	if (!OwnerCharacter)
	{
		return false;
	}

	FinishLostAttack();

	// Een counter mag op elk moment van een eigen aanval. Zoals een aanval is het een beweging over de grond.
	const UCharacterMovementComponent* Movement = OwnerCharacter->GetCharacterMovement();
	if ((CombatState != ERRCombatState::Free && CombatState != ERRCombatState::Attacking) || !Movement || !Movement->IsMovingOnGround())
	{
		return false;
	}

	// Een luisteraar kan onderweg een aanvaller vernietigen.
	TArray<TWeakObjectPtr<AActor>> Attackers;
	Algo::Copy(FindCounterTargets(), Attackers);
	if (Attackers.IsEmpty())
	{
		return false;
	}

	AActor* Nearest = Attackers[0].Get();
	if (CombatState == ERRCombatState::Attacking)
	{
		AbortStrike();
	}
	InputBuffer.Clear();
	CloseCounterWindow();

	// Een counter staat buiten de combo: de aanval erna begint bij stap 0.
	ComboStep = INDEX_NONE;

	// Eerst de eigen toestand: tijdens de counter komt geen slag meer aan, wat het afbreken van de aanvallers ook in gang zet.
	const bool bStrikes = StartCounterStrike(*Nearest);
	UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Counter op %s, %d aanvallers afgebroken%s"), *GetNameSafe(Nearest), Attackers.Num(), bStrikes ? TEXT("") : TEXT(", zonder montage"));
	SetCombatState(bStrikes ? ERRCombatState::Countering : ERRCombatState::Free);

	for (int32 Index = 0; Index < Attackers.Num(); ++Index)
	{
		// De dichtste krijgt zijn schade van het raakvenster van de montage.
		const bool bHitNow = !bStrikes || Index > 0;
		AActor* Attacker = Attackers[Index].Get();
		if (IRRCombatTarget* CombatTarget = bHitNow ? Cast<IRRCombatTarget>(Attacker) : nullptr)
		{
			// Komt de vuist van de counter ook langs hem, dan telt dat niet als een tweede treffer.
			HitActors.Add(Attacker);
			FRRHitInfo HitInfo = MakeHitInfo(*CombatTarget, CounterDamage);
			HitInfo.HitLocation = CombatTarget->GetCombatTargetLocation();
			CombatTarget->ReceiveHit(HitInfo);
		}

		// Na de schade: anders verving de reactie op de treffer meteen de montage van een gecounterde aanvaller.
		if (URRCombatComponent* AttackerCombat = Attackers[Index].IsValid() ? Attacker->FindComponentByClass<URRCombatComponent>() : nullptr)
		{
			AttackerCombat->HandleCountered(OwnerCharacter);
		}
	}
	return true;
}

bool URRCombatComponent::StartCounterStrike(AActor& Target)
{
	UAnimInstance* AnimInstance = GetAnimInstance();
	if (!AnimInstance || !CounterMontage)
	{
		return false;
	}

	++AttackSerial;
	const float Duration = AnimInstance->Montage_Play(CounterMontage, 1.f, EMontagePlayReturnType::Duration);
	if (Duration <= 0.f)
	{
		return false;
	}
	BeginStrike(*AnimInstance, *CounterMontage, CounterDamage, &Target, CounterStandOffDistance);

	// Verdwijnt de montage zonder melding, of faadt ze nooit uit, dan maakt de timer het personage vrij. Tijdens een counter komt
	// geen slag aan, dus blijven hangen zou ook onkwetsbaar zijn. Een montage met snelheid nul duurt oneindig lang.
	if (const UWorld* World = GetWorld())
	{
		const float Timeout = (FMath::IsFinite(Duration) ? Duration : CounterMontage->GetPlayLength()) + MontageTimeoutMargin;
		World->GetTimerManager().SetTimer(CounterTimer, this, &URRCombatComponent::HandleCounterTimeout, Timeout, false);
	}
	return true;
}

void URRCombatComponent::HandleCounterTimeout()
{
	if (CombatState != ERRCombatState::Countering)
	{
		return;
	}

	AbortStrike();
	SetCombatState(ERRCombatState::Free);
	TryBufferedAttack(TEXT("het einde van de counter"));
}

void URRCombatComponent::ClearCounterTimer()
{
	if (const UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(CounterTimer);
	}
}

void URRCombatComponent::HandleCountered(AActor* CounteredBy)
{
	if (!OwnerCharacter || CombatState == ERRCombatState::Defeated)
	{
		return;
	}

	// De uitval laat het personage met de snelheid van zijn root motion achter. Zonder deze stop schuift het nog door, terwijl wie
	// countert warpt naar waar het bij de druk stond en dan tegen zijn capsule vastloopt.
	if (UCharacterMovementComponent* Movement = OwnerCharacter->GetCharacterMovement())
	{
		Movement->StopMovementImmediately();
	}

	EnterStaggered(CounteredMontage ? CounteredMontage.Get() : ChooseReaction(FVector::ZeroVector));
	UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Gecounterd door %s: %s"), *GetNameSafe(CounteredBy), CurrentReactionMontage ? *CurrentReactionMontage->GetName() : TEXT("(geen montage)"));
}

bool URRCombatComponent::HandleIncomingHit(const FRRHitInfo& Hit)
{
	if (!OwnerCharacter || CombatState == ERRCombatState::Countering || CombatState == ERRCombatState::Defeated)
	{
		return false;
	}

	AActor* Instigator = Hit.Instigator.Get();
	if (Health)
	{
		// HandleHealthDefeated kent de slag niet: de nederlaag volgt hieronder, met de kant waar de slag binnenkomt.
		const TGuardValue<bool> ApplyingHit(bApplyingHit, true);
		Health->ApplyHealthChange(Instigator, -Hit.Damage);
	}

	const bool bDefeated = Health && Health->IsDefeated();
	if (bDefeated)
	{
		EnterDefeated(Hit.StrikeDirection);
	}
	else
	{
		EnterStaggered(ChooseReaction(Hit.StrikeDirection));
	}

	UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Geraakt door %s: schade %.1f, levenspunten %.0f, kant %s, %s %s"),
		*GetNameSafe(Instigator), Hit.Damage, Health ? Health->GetHealth() : 0.f,
		*UEnum::GetValueAsString(RRHitReaction::ClassifyHitDirection(OwnerCharacter->GetActorForwardVector(), Hit.StrikeDirection)),
		bDefeated ? TEXT("nederlaag") : TEXT("reactie"), CurrentReactionMontage ? *CurrentReactionMontage->GetName() : TEXT("(geen montage)"));
	OnHitReceived.Broadcast(this, Instigator, Hit.Damage, bDefeated);
	return true;
}

void URRCombatComponent::InterruptForHit()
{
	InputBuffer.Clear();

	if (IsStriking())
	{
		AbortStrike();
	}

	// Het volgnummer gaat vooraf omhoog: de melding van de reactie die hier stopt, maakt het personage niet vrij.
	++ReactionSerial;
	StopMontage(CurrentReactionMontage);
	CurrentReactionMontage = nullptr;

	// Een treffer breekt de combo: de volgende aanval begint bij stap 0.
	ComboStep = INDEX_NONE;

	// Ook tijdens de aankondiging, als er nog geen aanval loopt.
	CloseCounterWindow();
}

UAnimMontage* URRCombatComponent::ChooseReaction(const FVector& StrikeDirection) const
{
	return RRHitReaction::ChooseMontage(HitReactionMontages, OwnerCharacter->GetActorForwardVector(), StrikeDirection);
}

void URRCombatComponent::EnterStaggered(UAnimMontage* Reaction)
{
	InterruptForHit();

	UAnimInstance* AnimInstance = GetAnimInstance();
	const float MontageDuration = AnimInstance && Reaction ? AnimInstance->Montage_Play(Reaction, 1.f, EMontagePlayReturnType::Duration) : 0.f;

	float Timeout = StaggerDuration;
	if (MontageDuration > 0.f)
	{
		CurrentReactionMontage = Reaction;

		// De reactie is voorbij zodra de montage begint uit te faden, zoals bij een aanval.
		FOnMontageBlendingOutStarted BlendingOut = FOnMontageBlendingOutStarted::CreateUObject(this, &URRCombatComponent::HandleReactionMontageFinished, ReactionSerial);
		AnimInstance->Montage_SetBlendingOutDelegate(BlendingOut, Reaction);
		FOnMontageEnded Ended = FOnMontageEnded::CreateUObject(this, &URRCombatComponent::HandleReactionMontageFinished, ReactionSerial);
		AnimInstance->Montage_SetEndDelegate(Ended, Reaction);

		// Een montage met snelheid nul duurt oneindig lang; dan telt StaggerDuration.
		if (FMath::IsFinite(MontageDuration))
		{
			Timeout = MontageDuration + MontageTimeoutMargin;
		}
	}

	// Wisselt de mesh of de Animation Blueprint midden in de reactie, dan verdwijnt de montage zonder melding. De timer maakt
	// het personage dan vrij. Een duur van nul zou geen timer zetten.
	if (const UWorld* World = GetWorld())
	{
		World->GetTimerManager().SetTimer(StaggerTimer, this, &URRCombatComponent::FinishStagger, FMath::Max(Timeout, UE_KINDA_SMALL_NUMBER), false);
	}
	SetCombatState(ERRCombatState::Staggered);
}

void URRCombatComponent::EnterDefeated(const FVector& StrikeDirection)
{
	if (CombatState == ERRCombatState::Defeated)
	{
		return;
	}

	InterruptForHit();
	ClearStaggerTimer();

	UAnimInstance* AnimInstance = GetAnimInstance();
	UAnimMontage* Montage = RRHitReaction::ChooseMontage(DefeatMontages, OwnerCharacter->GetActorForwardVector(), StrikeDirection);
	if (AnimInstance && Montage && AnimInstance->Montage_Play(Montage) > 0.f)
	{
		CurrentReactionMontage = Montage;
	}
	SetCombatState(ERRCombatState::Defeated);
}

void URRCombatComponent::FinishStagger()
{
	if (CombatState != ERRCombatState::Staggered)
	{
		return;
	}
	ClearStaggerTimer();

	// Komt het einde van de timer, dan kan de montage nog spelen. Haar melding telt niet meer.
	++ReactionSerial;
	StopMontage(CurrentReactionMontage);
	CurrentReactionMontage = nullptr;

	SetCombatState(ERRCombatState::Free);
	TryBufferedAttack(TEXT("het einde van de reactie"));
}

void URRCombatComponent::ClearStaggerTimer()
{
	if (const UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(StaggerTimer);
	}
}

void URRCombatComponent::HandleReactionMontageFinished(UAnimMontage* Montage, bool bInterrupted, uint32 Serial)
{
	if (Serial == ReactionSerial)
	{
		FinishStagger();
	}
}

void URRCombatComponent::HandleHealthDefeated(URRHealthComponent* HealthComponent, AActor* DefeatedBy)
{
	if (!bApplyingHit)
	{
		// Zonder slag is er geen kant: de nederlaag van voor speelt.
		EnterDefeated(FVector::ZeroVector);
	}
}

void URRCombatComponent::Revive()
{
	if (CombatState != ERRCombatState::Defeated)
	{
		return;
	}

	ClearStaggerTimer();

	// De nederlaagmontage houdt haar laatste houding vast; ze stopt pas hier, met haar eigen uitfaden.
	StopMontage(CurrentReactionMontage);
	CurrentReactionMontage = nullptr;

	// Een druk van tijdens de nederlaag start geen aanval bij het rechtstaan.
	InputBuffer.Clear();
	if (Health)
	{
		Health->ResetHealth();
	}
	SetCombatState(ERRCombatState::Free);
}

void URRCombatComponent::SetCombatState(ERRCombatState NewState)
{
	if (NewState == CombatState)
	{
		return;
	}

	const ERRCombatState OldState = CombatState;
	CombatState = NewState;
	UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Toestand: %s naar %s"), *UEnum::GetValueAsString(OldState), *UEnum::GetValueAsString(NewState));
	OnCombatStateChanged.Broadcast(this, NewState, OldState);
}

UAnimInstance* URRCombatComponent::GetAnimInstance() const
{
	const USkeletalMeshComponent* Mesh = OwnerCharacter ? OwnerCharacter->GetMesh() : nullptr;
	return Mesh ? Mesh->GetAnimInstance() : nullptr;
}

void URRCombatComponent::StopMontage(UAnimMontage* Montage) const
{
	UAnimInstance* AnimInstance = GetAnimInstance();
	if (AnimInstance && Montage && AnimInstance->Montage_IsActive(Montage))
	{
		AnimInstance->Montage_StopWithBlendOut(Montage->GetBlendOutArgs(), Montage);
	}
}

bool URRCombatComponent::RequestAttack()
{
	if (TryAttack())
	{
		return true;
	}

	const bool bReplaces = !InputBuffer.IsEmpty();
	InputBuffer.Record(ERRCombatInput::Attack, GetTimeSeconds());
	UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Buffer: druk (%s) onthouden%s"), LexToString(ERRCombatInput::Attack), bReplaces ? TEXT(", vervangt de vorige") : TEXT(""));
	return false;
}

int32 URRCombatComponent::GetComboStep() const
{
	if (CombatState == ERRCombatState::Attacking || ComboStep == INDEX_NONE)
	{
		return ComboStep;
	}

	// Tussen twee aanvallen: de combo leeft nog zolang ComboResetDelay niet voorbij is.
	return GetTimeSeconds() - LastAttackEndTime <= ComboResetDelay ? ComboStep : INDEX_NONE;
}

void URRCombatComponent::SetMoveset(URRMoveset* NewMoveset)
{
	Moveset = NewMoveset;
	ComboStep = INDEX_NONE;
}

void URRCombatComponent::OpenComboWindow(int32 MontageInstanceID)
{
	// Een venster van een oudere montage-instantie, die nog uitfaadt, telt niet.
	if (CombatState != ERRCombatState::Attacking || MontageInstanceID == INDEX_NONE || MontageInstanceID != AttackMontageInstanceID || bComboWindowOpen)
	{
		return;
	}

	bComboWindowOpen = true;
	UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Combovenster open (stap %d)"), ComboStep);
	TryBufferedAttack(TEXT("het combovenster"));
}

void URRCombatComponent::CloseComboWindow(int32 MontageInstanceID)
{
	if (!bComboWindowOpen || MontageInstanceID == INDEX_NONE || MontageInstanceID != AttackMontageInstanceID)
	{
		return;
	}

	bComboWindowOpen = false;
	UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Combovenster dicht (stap %d)"), ComboStep);
}

void URRCombatComponent::OpenHitWindow(int32 MontageInstanceID, FName SocketName, float Radius)
{
	// Een venster van een oudere montage-instantie, die nog uitfaadt, telt niet: ook niet dat van een aanval die een counter afbrak.
	if (!IsStriking() || MontageInstanceID == INDEX_NONE || MontageInstanceID != AttackMontageInstanceID)
	{
		return;
	}

	const USkeletalMeshComponent* Mesh = OwnerCharacter ? OwnerCharacter->GetMesh() : nullptr;
	if (!Mesh)
	{
		return;
	}
	if (!Mesh->DoesSocketExist(SocketName))
	{
		UE_LOG(LogRRCombat, Warning, TEXT("%s: het raakvenster in %s volgt '%s', maar de mesh heeft geen bot of socket met die naam."), *GetNameSafe(GetOwner()), *GetNameSafe(CurrentAttackMontage), *SocketName.ToString());
		return;
	}

	// De eerste sweep begint waar het bot nu is. Staat een doelwit al in de bol, dan vindt een sweep van lengte nul het ook.
	FHitWindow* Window = HitWindows.FindByPredicate([SocketName](const FHitWindow& Open) { return Open.SocketName == SocketName; });
	if (!Window)
	{
		Window = &HitWindows.AddDefaulted_GetRef();
	}
	Window->MontageInstanceID = MontageInstanceID;
	Window->SocketName = SocketName;
	Window->Radius = Radius;
	Window->LastLocation = Mesh->GetSocketLocation(SocketName);

	UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Raakvenster open (stap %d): %s, straal %.0f cm"), ComboStep, *SocketName.ToString(), Radius);
}

void URRCombatComponent::UpdateHitWindow(int32 MontageInstanceID, FName SocketName)
{
	// Een venster bestaat alleen voor de montage-instantie van de lopende aanval (zie OpenHitWindow).
	FHitWindow* Window = HitWindows.FindByPredicate([MontageInstanceID, SocketName](const FHitWindow& Open) {
		return Open.MontageInstanceID == MontageInstanceID && Open.SocketName == SocketName;
	});
	if (Window)
	{
		SweepHitWindow(*Window);
	}
}

void URRCombatComponent::CloseHitWindow(int32 MontageInstanceID, FName SocketName)
{
	// Het einde van een venster van een oudere montage-instantie sluit het venster van de lopende slag niet.
	const int32 Removed = HitWindows.RemoveAll([MontageInstanceID, SocketName](const FHitWindow& Open) {
		return Open.MontageInstanceID == MontageInstanceID && Open.SocketName == SocketName;
	});
	if (Removed > 0)
	{
		UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Raakvenster dicht (stap %d): %s"), ComboStep, *SocketName.ToString());

		// Geen enkel bot kan nu nog raken: de slag miste, dus er valt niets meer te counteren. Een aanval met twee raakvensters na
		// elkaar verliest haar waarschuwing zo al in de pauze ertussen, als het eerste venster niets raakte.
		if (HitWindows.IsEmpty())
		{
			CloseCounterWindow();
		}
	}
}

void URRCombatComponent::SweepHitWindow(FHitWindow& Window)
{
	const UWorld* World = GetWorld();
	const USkeletalMeshComponent* Mesh = OwnerCharacter ? OwnerCharacter->GetMesh() : nullptr;
	if (!World || !Mesh)
	{
		return;
	}

	// Van de vorige plek naar de huidige: een snelle slag bij een lage framerate gaat zo niet door een doelwit heen.
	// Een root-motion-montage kan haar notifies twee keer per frame laten tikken; de tweede sweep is dan kort of nul lang.
	// Kopieën: ReceiveHit kan de lijst met vensters veranderen.
	const FName SocketName = Window.SocketName;
	const float Radius = Window.Radius;
	const FVector Start = Window.LastLocation;
	const FVector End = Mesh->GetSocketLocation(SocketName);
	Window.LastLocation = End;

	TArray<FHitResult> Hits;
	const FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(RRHitWindowSweep), false, OwnerCharacter);
	World->SweepMultiByObjectType(Hits, Start, End, FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeSphere(Radius), QueryParams);

	const uint32 Serial = AttackSerial;
	bool bHitSomething = false;
	for (const FHitResult& Hit : Hits)
	{
		AActor* Actor = Hit.GetActor();
		IRRCombatTarget* CombatTarget = Cast<IRRCombatTarget>(Actor);
		if (!CombatTarget || HitActors.Contains(Actor) || !CanAttack(*CombatTarget))
		{
			continue;
		}

		// Eén treffer per doelwit per slag, ook als het doelwit de slag zelf tegenhoudt.
		HitActors.Add(Actor);
		bHitSomething = true;

		// De slag is er: te laat om nog te counteren, ook als het doelwit hem tegenhoudt.
		CloseCounterWindow();

		FRRHitInfo HitInfo = MakeHitInfo(*CombatTarget, CurrentAttackDamage);
		// Ook bij een doelwit dat al in de bol stond, zet de engine een raakpunt (ConvertOverlappedShapeToImpactHit).
		HitInfo.HitLocation = Hit.ImpactPoint;

		const bool bLanded = CombatTarget->ReceiveHit(HitInfo);
		UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Treffer (stap %d): %s met %s, schade %.1f%s"), ComboStep, *GetNameSafe(Actor), *SocketName.ToString(), CurrentAttackDamage, bLanded ? TEXT("") : TEXT(", kwam niet aan"));
		UE_VLOG_WORLDTEXT(GetOwner(), LogRRCombat, Log, HitInfo.HitLocation, bLanded ? FColor::Red : FColor::Silver, TEXT("-%.0f"), bLanded ? CurrentAttackDamage : 0.f);

		// Een treffer kan de slag afbreken, bijvoorbeeld als een luisteraar het personage raakt. Dan stopt deze sweep.
		if (Serial != AttackSerial || !IsStriking() || HitWindows.IsEmpty())
		{
			break;
		}
	}

	UE_VLOG_SEGMENT_THICK(GetOwner(), LogRRCombat, Log, Start, End, bHitSomething ? FColor::Red : FColor::Green, 2, TEXT(""));
	UE_VLOG_WIRESPHERE(GetOwner(), LogRRCombat, Log, End, Radius, bHitSomething ? FColor::Red : FColor::Green, TEXT(""));
}

FRRHitInfo URRCombatComponent::MakeHitInfo(const IRRCombatTarget& Target, float Damage) const
{
	// De richting van de slag is de lijn van de aanvaller naar het doelwit, niet de beweging van de vuist.
	FRRHitInfo HitInfo;
	HitInfo.Instigator = OwnerCharacter.Get();
	HitInfo.Damage = Damage;
	HitInfo.StrikeDirection = (Target.GetCombatTargetLocation() - OwnerCharacter->GetActorLocation()).GetSafeNormal2D();
	if (HitInfo.StrikeDirection.IsZero())
	{
		HitInfo.StrikeDirection = OwnerCharacter->GetActorForwardVector().GetSafeNormal2D();
	}
	return HitInfo;
}

void URRCombatComponent::CloseAllHitWindows(const TCHAR* Reason)
{
	if (!HitWindows.IsEmpty())
	{
		HitWindows.Reset();
		UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Raakvenster dicht: %s (stap %d)"), Reason, ComboStep);
	}
}

void URRCombatComponent::ForceBoneRefresh()
{
	// Een ACharacter staat op AlwaysTickPose: buiten beeld en headless worden de botten dan niet bijgewerkt, en zou de vuist
	// voor de sweep stilstaan. Een vervolgslag houdt de bewaarde instelling van voor de eerste slag.
	USkeletalMeshComponent* Mesh = OwnerCharacter ? OwnerCharacter->GetMesh() : nullptr;
	if (!Mesh || bForcingBoneRefresh)
	{
		return;
	}

	SavedVisibilityBasedAnimTickOption = Mesh->VisibilityBasedAnimTickOption;
	Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	bForcingBoneRefresh = true;
}

void URRCombatComponent::RestoreBoneRefresh()
{
	if (!bForcingBoneRefresh)
	{
		return;
	}

	bForcingBoneRefresh = false;
	if (USkeletalMeshComponent* Mesh = OwnerCharacter ? OwnerCharacter->GetMesh() : nullptr)
	{
		Mesh->VisibilityBasedAnimTickOption = SavedVisibilityBasedAnimTickOption;
	}
}

void URRCombatComponent::SetStickDirection(const FVector& Direction)
{
	StickDirection = Direction;
	StickFrame = GFrameCounter;
}

FVector URRCombatComponent::GetAttackDirection() const
{
	if (!OwnerCharacter)
	{
		return FVector::ZeroVector;
	}

	// De invoer van deze frame. Een druk kan voor de bewegingsinvoer van dezelfde frame verwerkt worden; dan telt die van
	// de vorige frame. De pawn zet beide vanzelf op nul als de stick los is.
	FVector Input = OwnerCharacter->GetPendingMovementInputVector();
	if (RRCombatTargeting::IsNeutralDirection(Input))
	{
		Input = OwnerCharacter->GetLastMovementInputVector();
	}

	// Zolang het personage niet mag bewegen, heeft de pawn geen invoer. Een richting die ouder is dan de vorige frame telt niet:
	// dan is de stick los.
	if (RRCombatTargeting::IsNeutralDirection(Input) && GFrameCounter - StickFrame <= 1)
	{
		Input = StickDirection;
	}
	return FVector(Input.X, Input.Y, 0.0);
}

TArray<AActor*> URRCombatComponent::FindAttackableActors(float Radius) const
{
	TArray<AActor*> Actors;
	const UWorld* World = GetWorld();
	if (!World || !OwnerCharacter)
	{
		return Actors;
	}

	// Doelwitten botsen als pawn: de dummy, vijanden, en klonen later.
	TArray<FOverlapResult> Overlaps;
	const FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(RRFindAttackableActors), false, OwnerCharacter);
	World->OverlapMultiByObjectType(Overlaps, OwnerCharacter->GetActorLocation(), FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeSphere(Radius), QueryParams);

	// Een actor met meer dan één pawn-component komt meer dan eens voor; hij wordt één keer bekeken.
	TArray<const AActor*, TInlineAllocator<8>> Seen;
	for (const FOverlapResult& Overlap : Overlaps)
	{
		AActor* Actor = Overlap.GetActor();
		if (!Actor || Seen.Contains(Actor))
		{
			continue;
		}
		Seen.Add(Actor);

		const IRRCombatTarget* CombatTarget = Cast<IRRCombatTarget>(Actor);
		if (CombatTarget && CanAttack(*CombatTarget))
		{
			Actors.Add(Actor);
		}
	}
	return Actors;
}

TArray<AActor*> URRCombatComponent::FindCounterTargets() const
{
	TArray<AActor*> Attackers = FindAttackableActors(MaxCounterDistance);
	const auto GetDistance = [this](const AActor& Actor) { return FVector::Dist2D(OwnerCharacter->GetActorLocation(), CastChecked<IRRCombatTarget>(&Actor)->GetCombatTargetLocation()); };
	Attackers.RemoveAll([this, &GetDistance](const AActor* Actor) {
		const URRCombatComponent* ActorCombat = Actor->FindComponentByClass<URRCombatComponent>();
		return !ActorCombat || !ActorCombat->IsCounterWindowOpen() || GetDistance(*Actor) > MaxCounterDistance;
	});
	Attackers.Sort([&GetDistance](const AActor& A, const AActor& B) { return GetDistance(A) < GetDistance(B); });
	return Attackers;
}

AActor* URRCombatComponent::FindAttackTarget(const FVector& Direction) const
{
	if (!OwnerCharacter)
	{
		return nullptr;
	}

	// Een ruwe voorselectie; SelectTargetInDirection past daarna de echte grenzen toe.
	const FVector Origin = OwnerCharacter->GetActorLocation();
	TArray<AActor*, TInlineAllocator<8>> Candidates;
	TArray<FVector, TInlineAllocator<8>> CandidateLocations;
	for (AActor* Actor : FindAttackableActors(MaxWarpDistance))
	{
		// Een doelwit achter een muur is geen kandidaat.
		const FVector TargetLocation = CastChecked<IRRCombatTarget>(Actor)->GetCombatTargetLocation();
		if (!HasLineOfSight(TargetLocation))
		{
			UE_VLOG_SEGMENT(GetOwner(), LogRRCombat, Verbose, Origin, TargetLocation, FColor::Silver, TEXT("Geen zicht: %s"), *GetNameSafe(Actor));
			continue;
		}

		Candidates.Add(Actor);
		CandidateLocations.Add(TargetLocation);
	}

	RRCombatTargeting::FTargetSelectionSettings Settings;
	Settings.MaxDistance = MaxWarpDistance;
	Settings.MaxHeightDifference = MaxTargetHeightDifference;
	Settings.ConeHalfAngle = TargetConeHalfAngle;
	Settings.AngleWeight = TargetAngleWeight;
	Settings.DistanceWeight = TargetDistanceWeight;

	const int32 BestIndex = RRCombatTargeting::SelectTargetInDirection(Origin, Direction, CandidateLocations, Settings);

#if ENABLE_VISUAL_LOG
	// De keuze in de Visual Logger: de stickrichting, elke kandidaat met zijn score (of waarom hij afvalt) en het doelwit.
	if (FVisualLogger::IsRecording())
	{
		const bool bNeutral = RRCombatTargeting::IsNeutralDirection(Direction);
		if (bNeutral)
		{
			UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Doelkeuze: stick neutraal, het dichtste van %d kandidaten"), Candidates.Num());
		}
		else
		{
			const FVector StickEnd = Origin + Direction.GetSafeNormal2D() * 150.0;
			UE_VLOG_ARROW(GetOwner(), LogRRCombat, Log, Origin, StickEnd, FColor::Cyan, TEXT("Stick"));
			UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Doelkeuze: stick naar %.0f graden, kegel %.0f graden, %d kandidaten"), Direction.Rotation().Yaw, TargetConeHalfAngle, Candidates.Num());
		}

		for (int32 Index = 0; Index < Candidates.Num(); ++Index)
		{
			const FVector& Location = CandidateLocations[Index];
			const double Distance = FVector::Dist2D(Origin, Location);
			const FColor Color = Index == BestIndex ? FColor::Green : FColor::Yellow;
			if (bNeutral)
			{
				UE_VLOG_SEGMENT(GetOwner(), LogRRCombat, Log, Origin, Location, Color, TEXT("%s: %.0f cm"), *GetNameSafe(Candidates[Index]), Distance);
				continue;
			}

			const TOptional<double> Score = RRCombatTargeting::ScoreTargetInDirection(Origin, Direction, Location, Settings);
			const double Angle = RRCombatTargeting::ComputeHorizontalAngle(Origin, Direction, Location);
			if (Score.IsSet())
			{
				UE_VLOG_SEGMENT(GetOwner(), LogRRCombat, Log, Origin, Location, Color, TEXT("%s: score %.2f (%.0f graden, %.0f cm)"), *GetNameSafe(Candidates[Index]), Score.GetValue(), Angle, Distance);
			}
			else
			{
				UE_VLOG_SEGMENT(GetOwner(), LogRRCombat, Log, Origin, Location, FColor::Silver, TEXT("%s: buiten kegel of bereik (%.0f graden, %.0f cm)"), *GetNameSafe(Candidates[Index]), Angle, Distance);
			}
		}

		UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Doelkeuze: %s"), Candidates.IsValidIndex(BestIndex) ? *GetNameSafe(Candidates[BestIndex]) : TEXT("geen doelwit"));
	}
#endif

	return Candidates.IsValidIndex(BestIndex) ? Candidates[BestIndex] : nullptr;
}

bool URRCombatComponent::CanAttack(const IRRCombatTarget& Target) const
{
	return OwnerCharacter && RRCombatTeams::CanTarget(RRCombatTeams::GetTeamOf(*OwnerCharacter), Target.GetCombatTeam()) && Target.CanBeTargetedBy(*OwnerCharacter);
}

bool URRCombatComponent::HasLineOfSight(const FVector& TargetLocation) const
{
	const UWorld* World = GetWorld();
	if (!World || !OwnerCharacter)
	{
		return false;
	}

	// Pawns en doelwitten (de aanvaller, het doelwit zelf, andere doelwitten en omstaanders) houden het zicht niet tegen.
	// Raakt de lijn er een, dan loopt ze opnieuw zonder die actor. Na MaxPassedActors zulke actors geldt de lijn als geblokkeerd.
	constexpr int32 MaxPassedActors = 8;
	FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(RRAttackLineOfSight), false, OwnerCharacter);
	const FVector Start = OwnerCharacter->GetActorLocation();
	for (int32 Passed = 0; Passed <= MaxPassedActors; ++Passed)
	{
		FHitResult Hit;
		if (!World->LineTraceSingleByChannel(Hit, Start, TargetLocation, ECC_Visibility, QueryParams))
		{
			return true;
		}

		const AActor* HitActor = Hit.GetActor();
		const UPrimitiveComponent* HitComponent = Hit.GetComponent();
		const bool bPassesThrough = HitActor
			&& (HitActor->IsA<APawn>() || HitActor->Implements<URRCombatTarget>() || (HitComponent && HitComponent->GetCollisionObjectType() == ECC_Pawn));
		if (!bPassesThrough)
		{
			UE_VLOG_LOCATION(GetOwner(), LogRRCombat, Verbose, Hit.ImpactPoint, 8.f, FColor::Silver, TEXT("Zicht geblokkeerd door %s"), *GetNameSafe(HitActor));
			return false;
		}
		QueryParams.AddIgnoredActor(HitActor);
	}

	return false;
}

void URRCombatComponent::UpdateWarpTarget(const AActor* Target, float StandOffDistance)
{
	if (!MotionWarping || !OwnerCharacter)
	{
		return;
	}

	const IRRCombatTarget* CombatTarget = Cast<IRRCombatTarget>(Target);
	if (!CombatTarget)
	{
		MotionWarping->RemoveWarpTarget(AttackWarpTargetName);
		return;
	}

	const FRRWarpPoint WarpPoint = RRCombatTargeting::ComputeWarpPoint(
		OwnerCharacter->GetActorLocation(),
		OwnerCharacter->GetActorRotation(),
		CombatTarget->GetCombatTargetLocation(),
		StandOffDistance);

	MotionWarping->AddOrUpdateWarpTargetFromLocationAndRotation(AttackWarpTargetName, WarpPoint.Location, WarpPoint.Rotation);
}

bool URRCombatComponent::IsAttackMontagePlaying(const UAnimInstance& AnimInstance) const
{
	const FAnimMontageInstance* MontageInstance = CurrentAttackMontage ? AnimInstance.GetActiveInstanceForMontage(CurrentAttackMontage) : nullptr;
	return MontageInstance && MontageInstance->GetInstanceID() == AttackMontageInstanceID;
}

void URRCombatComponent::HandleAttackMontageFinished(UAnimMontage* Montage, bool bInterrupted, uint32 Serial)
{
	if (Serial != AttackSerial || !IsStriking())
	{
		return;
	}

	const TCHAR* Moment = CombatState == ERRCombatState::Countering ? TEXT("het einde van de counter") : TEXT("het einde van de aanval");
	FinishAttack();

	// Een onderbreking van buitenaf (later een ontwijking) gaat voor: een oude druk mag haar niet overschrijven.
	if (bInterrupted)
	{
		if (!InputBuffer.IsEmpty())
		{
			UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Buffer: druk (%s) vervallen door een onderbreking"), LexToString(InputBuffer.GetInput()));
			InputBuffer.Clear();
		}
		return;
	}

	TryBufferedAttack(Moment);
}

void URRCombatComponent::FinishAttack()
{
	EndAttack();
	SetCombatState(ERRCombatState::Free);
}

void URRCombatComponent::FinishLostAttack()
{
	if (!IsStriking())
	{
		return;
	}

	const UAnimInstance* AnimInstance = GetAnimInstance();
	if (!AnimInstance || !IsAttackMontagePlaying(*AnimInstance))
	{
		FinishAttack();
	}
}

void URRCombatComponent::OpenCounterWindow()
{
	if (bCounterWindowOpen || CombatState != ERRCombatState::Free)
	{
		return;
	}

	bCounterWindowOpen = true;
	UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Countervenster open"));
	OnCounterWindowChanged.Broadcast(this, true);
}

void URRCombatComponent::CloseCounterWindow()
{
	if (!bCounterWindowOpen)
	{
		return;
	}

	bCounterWindowOpen = false;
	UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Countervenster dicht"));
	OnCounterWindowChanged.Broadcast(this, false);
}

void URRCombatComponent::EndAttack()
{
	UpdateWarpTarget(nullptr, AttackStandOffDistance);
	CurrentTarget = nullptr;
	CurrentAttackMontage = nullptr;
	AttackMontageInstanceID = INDEX_NONE;
	LastAttackEndTime = GetTimeSeconds();

	if (bComboWindowOpen)
	{
		bComboWindowOpen = false;
		UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Combovenster dicht: de aanval is voorbij (stap %d)"), ComboStep);
	}

	CloseAllHitWindows(TEXT("de aanval is voorbij"));
	RestoreBoneRefresh();
	CloseCounterWindow();
	ClearCounterTimer();
}

void URRCombatComponent::TryBufferedAttack(const TCHAR* Moment)
{
	if (InputBuffer.IsEmpty())
	{
		return;
	}

	// Geen Tick: of een druk vervallen is, blijkt uit zijn tijdstip op het moment dat een aanval weer mag.
	const double Now = GetTimeSeconds();
	const double Age = Now - InputBuffer.GetTime();
	if (InputBuffer.Peek(Now, InputBufferDuration) != ERRCombatInput::Attack)
	{
		UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Buffer: druk (%s) vervallen bij %s, %.2f s oud"), LexToString(InputBuffer.GetInput()), Moment, Age);
		InputBuffer.Clear();
		return;
	}

	// Een gestarte aanval maakt de buffer leeg. Lukt het niet, dan blijft de druk wachten tot hij vervalt.
	if (TryAttack())
	{
		UE_VLOG(GetOwner(), LogRRCombat, Log, TEXT("Buffer: druk gebruikt bij %s, %.2f s oud"), Moment, Age);
	}
}

void URRCombatComponent::HandleMovementModeChanged(ACharacter* Character, EMovementMode PrevMovementMode, uint8 PreviousCustomMode)
{
	const UCharacterMovementComponent* Movement = Character ? Character->GetCharacterMovement() : nullptr;
	if (Movement && Movement->IsMovingOnGround())
	{
		TryBufferedAttack(TEXT("de landing"));
	}
}

void URRCombatComponent::WarnAboutMovesetProblems() const
{
	const URRMoveset* ActiveMoveset = GetMoveset();
	if (!ActiveMoveset)
	{
		UE_LOG(LogRRCombat, Warning, TEXT("%s heeft geen moveset: aanvallen kunnen niet starten."), *GetNameSafe(GetOwner()));
		return;
	}

	if (ActiveMoveset->GetNumSteps() == 0)
	{
		UE_LOG(LogRRCombat, Warning, TEXT("%s heeft een moveset zonder stappen (%s): aanvallen kunnen niet starten."), *GetNameSafe(GetOwner()), *GetNameSafe(ActiveMoveset));
		return;
	}

	// Een stap zonder aanvallen, of een gekozen aanval zonder montage, start niets.
	for (const FText& Problem : ActiveMoveset->FindProblems())
	{
		UE_LOG(LogRRCombat, Warning, TEXT("%s, moveset %s: %s Daar start geen aanval."), *GetNameSafe(GetOwner()), *GetNameSafe(ActiveMoveset), *Problem.ToString());
	}
}

double URRCombatComponent::GetTimeSeconds() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetTimeSeconds() : 0.0;
}
