#include "Combat/AnimNotify_AttackHit.h"

#include "Combat/CombatComponent.h"
#include "Components/SkeletalMeshComponent.h"

void UAnimNotify_AttackHit::Notify(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference)
{
	Super::Notify(MeshComp, Animation, EventReference);

	if (AActor* Owner = MeshComp ? MeshComp->GetOwner() : nullptr)
	{
		if (UCombatComponent* Combat = Owner->FindComponentByClass<UCombatComponent>())
		{
			Combat->ApplyAttackHit();
		}
	}
}

FString UAnimNotify_AttackHit::GetNotifyName_Implementation() const
{
	return TEXT("Attack Hit");
}
