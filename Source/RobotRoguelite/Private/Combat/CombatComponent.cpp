#include "Combat/CombatComponent.h"

#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Combat/CombatTargetInterface.h"
#include "Components/SkeletalMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "Kismet/GameplayStatics.h"
#include "MotionWarpingComponent.h"
#include "RobotRoguelite.h"

UCombatComponent::UCombatComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

bool UCombatComponent::TryAttack(FVector DesiredDirection)
{
	if (CombatState != ECombatState::Free)
	{
		return false;
	}

	ACharacter* OwnerCharacter = Cast<ACharacter>(GetOwner());
	UAnimInstance* AnimInstance = OwnerCharacter && OwnerCharacter->GetMesh() ? OwnerCharacter->GetMesh()->GetAnimInstance() : nullptr;
	if (!AnimInstance || !AttackMontage)
	{
		UE_LOG(LogRobotRoguelite, Warning, TEXT("%s: aanval kan niet starten (geen AnimInstance of AttackMontage ingesteld)."), *GetNameSafe(GetOwner()));
		return false;
	}

	AActor* Target = FindBestTarget(DesiredDirection);
	CurrentTarget = Target;
	bHitApplied = false;

	if (UMotionWarpingComponent* MotionWarping = OwnerCharacter->FindComponentByClass<UMotionWarpingComponent>())
	{
		if (Target)
		{
			const FTransform Warp = FCombatTargeting::ComputeWarpTransform(OwnerCharacter->GetActorLocation(), Target->GetActorLocation(), StopDistance, OwnerCharacter->GetActorForwardVector());
			MotionWarping->AddOrUpdateWarpTargetFromTransform(WarpTargetName, Warp);

			if (bDrawDebug)
			{
				DrawDebugSphere(GetWorld(), Warp.GetLocation(), 20.f, 12, FColor::Green, false, 2.f);
				DrawDebugLine(GetWorld(), OwnerCharacter->GetActorLocation(), Warp.GetLocation(), FColor::Green, false, 2.f);
			}
		}
		else
		{
			MotionWarping->RemoveWarpTarget(WarpTargetName);
		}
	}
	else
	{
		UE_LOG(LogRobotRoguelite, Warning, TEXT("%s heeft geen MotionWarpingComponent: de aanval warpt niet."), *GetNameSafe(GetOwner()));
	}

	if (bDrawDebug)
	{
		DrawDebugCircle(GetWorld(), OwnerCharacter->GetActorLocation(), Targeting.MaxDistance, 48, FColor::Yellow, false, 2.f, 0, 2.f, FVector::ForwardVector, FVector::RightVector, false);
	}

	if (AnimInstance->Montage_Play(AttackMontage) <= 0.f)
	{
		CurrentTarget.Reset();
		return false;
	}

	CombatState = ECombatState::Attacking;

	FOnMontageEnded EndDelegate;
	EndDelegate.BindUObject(this, &UCombatComponent::OnAttackMontageEnded);
	AnimInstance->Montage_SetEndDelegate(EndDelegate, AttackMontage);

	OnAttackStarted.Broadcast(Target);
	return true;
}

void UCombatComponent::ApplyAttackHit()
{
	AActor* Owner = GetOwner();
	AActor* Target = CurrentTarget.Get();
	if (bHitApplied || CombatState != ECombatState::Attacking || !Owner || !IsValid(Target))
	{
		return;
	}

	const float Distance = FVector::Dist2D(Owner->GetActorLocation(), Target->GetActorLocation());
	if (Distance > StopDistance + HitTolerance)
	{
		return;
	}

	bHitApplied = true;
	const APawn* OwnerPawn = Cast<APawn>(Owner);
	UGameplayStatics::ApplyDamage(Target, Damage, OwnerPawn ? OwnerPawn->GetController() : nullptr, Owner, nullptr);
	OnAttackHit.Broadcast(Target);
}

AActor* UCombatComponent::FindBestTarget(const FVector& DesiredDirection) const
{
	const AActor* Owner = GetOwner();
	const UWorld* World = GetWorld();
	if (!Owner || !World)
	{
		return nullptr;
	}

	FCollisionObjectQueryParams ObjectParams;
	ObjectParams.AddObjectTypesToQuery(ECC_Pawn);
	ObjectParams.AddObjectTypesToQuery(ECC_WorldDynamic);

	FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(CombatFindTarget), false, Owner);

	TArray<FOverlapResult> Overlaps;
	World->OverlapMultiByObjectType(Overlaps, Owner->GetActorLocation(), FQuat::Identity, ObjectParams, FCollisionShape::MakeSphere(Targeting.MaxDistance), QueryParams);

	TArray<AActor*> Actors;
	TArray<FVector> Locations;
	for (const FOverlapResult& Overlap : Overlaps)
	{
		AActor* Actor = Overlap.GetActor();
		if (!IsValid(Actor) || Actors.Contains(Actor) || !Actor->Implements<UCombatTargetInterface>())
		{
			continue;
		}
		if (!ICombatTargetInterface::Execute_IsTargetable(Actor))
		{
			continue;
		}
		Actors.Add(Actor);
		Locations.Add(Actor->GetActorLocation());
	}

	const int32 BestIndex = FCombatTargeting::SelectBestTarget(Owner->GetActorLocation(), DesiredDirection, Locations, Targeting);
	return Actors.IsValidIndex(BestIndex) ? Actors[BestIndex] : nullptr;
}

void UCombatComponent::OnAttackMontageEnded(UAnimMontage* Montage, bool bInterrupted)
{
	CombatState = ECombatState::Free;
	CurrentTarget.Reset();
}
