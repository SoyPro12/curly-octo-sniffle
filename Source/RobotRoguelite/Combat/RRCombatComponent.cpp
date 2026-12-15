#include "Combat/RRCombatComponent.h"

#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Combat/RRCombatTarget.h"
#include "Combat/RRCombatTargeting.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "MotionWarpingComponent.h"
#include "RobotRoguelite.h"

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

	if (!AttackMontage)
	{
		UE_LOG(LogRobotRoguelite, Warning, TEXT("%s heeft geen AttackMontage: aanvallen kunnen niet starten."), *GetNameSafe(GetOwner()));
	}
}

bool URRCombatComponent::TryAttack()
{
	if (!AttackMontage || !OwnerCharacter)
	{
		return false;
	}

	const USkeletalMeshComponent* Mesh = OwnerCharacter->GetMesh();
	UAnimInstance* AnimInstance = Mesh ? Mesh->GetAnimInstance() : nullptr;
	if (!AnimInstance)
	{
		return false;
	}

	// Wisselt de mesh of de Animation Blueprint midden in een aanval, dan verdwijnt de montage zonder melding.
	// Zonder deze controle zou het personage voorgoed in de aanval blijven hangen.
	if (CombatState == ERRCombatState::Attacking && !AnimInstance->GetActiveInstanceForMontage(AttackMontage))
	{
		FinishAttack();
	}

	if (CombatState != ERRCombatState::Free)
	{
		return false;
	}

	// De aanval is een grondaanval: in de lucht zou het personage horizontaal naar zijn doelwit zweven.
	const UCharacterMovementComponent* Movement = OwnerCharacter->GetCharacterMovement();
	if (!Movement || !Movement->IsMovingOnGround())
	{
		return false;
	}

	AActor* Target = FindAttackTarget();
	UpdateWarpTarget(Target);

	if (AnimInstance->Montage_Play(AttackMontage) <= 0.f)
	{
		UpdateWarpTarget(nullptr);
		return false;
	}

	// De aanval is voorbij zodra de montage begint uit te faden. De eindmelding dient als vangnet.
	++AttackSerial;
	FOnMontageBlendingOutStarted BlendingOut = FOnMontageBlendingOutStarted::CreateUObject(this, &URRCombatComponent::HandleAttackMontageFinished, AttackSerial);
	AnimInstance->Montage_SetBlendingOutDelegate(BlendingOut, AttackMontage);
	FOnMontageEnded Ended = FOnMontageEnded::CreateUObject(this, &URRCombatComponent::HandleAttackMontageFinished, AttackSerial);
	AnimInstance->Montage_SetEndDelegate(Ended, AttackMontage);

	CurrentTarget = Target;
	CombatState = ERRCombatState::Attacking;
	return true;
}

AActor* URRCombatComponent::FindAttackTarget() const
{
	const UWorld* World = GetWorld();
	if (!World || !OwnerCharacter)
	{
		return nullptr;
	}

	const FVector Origin = OwnerCharacter->GetActorLocation();

	// Doelwitten botsen als pawn: de dummy nu, vijanden en klonen later.
	// De bol is een ruwe voorselectie; SelectNearestTarget past daarna de echte grenzen toe.
	TArray<FOverlapResult> Overlaps;
	const FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(RRFindAttackTarget), false, OwnerCharacter);
	World->OverlapMultiByObjectType(Overlaps, Origin, FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeSphere(MaxWarpDistance), QueryParams);

	TArray<AActor*, TInlineAllocator<8>> Candidates;
	TArray<FVector, TInlineAllocator<8>> CandidateLocations;
	for (const FOverlapResult& Overlap : Overlaps)
	{
		AActor* Actor = Overlap.GetActor();
		const IRRCombatTarget* CombatTarget = Cast<IRRCombatTarget>(Actor);
		if (CombatTarget && CombatTarget->CanBeTargetedBy(*OwnerCharacter) && !Candidates.Contains(Actor))
		{
			Candidates.Add(Actor);
			CandidateLocations.Add(CombatTarget->GetCombatTargetLocation());
		}
	}

	const int32 BestIndex = RRCombatTargeting::SelectNearestTarget(Origin, CandidateLocations, MaxWarpDistance, MaxTargetHeightDifference);
	return Candidates.IsValidIndex(BestIndex) ? Candidates[BestIndex] : nullptr;
}

void URRCombatComponent::UpdateWarpTarget(const AActor* Target)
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
		AttackStandOffDistance);

	MotionWarping->AddOrUpdateWarpTargetFromLocationAndRotation(AttackWarpTargetName, WarpPoint.Location, WarpPoint.Rotation);
}

void URRCombatComponent::HandleAttackMontageFinished(UAnimMontage* Montage, bool bInterrupted, uint32 Serial)
{
	if (Serial == AttackSerial && CombatState == ERRCombatState::Attacking)
	{
		FinishAttack();
	}
}

void URRCombatComponent::FinishAttack()
{
	UpdateWarpTarget(nullptr);
	CurrentTarget = nullptr;
	CombatState = ERRCombatState::Free;
}
