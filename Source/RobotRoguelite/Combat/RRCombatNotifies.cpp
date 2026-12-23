#include "Combat/RRCombatNotifies.h"

#include "Animation/AnimMontage.h"
#include "Animation/AnimNotifies/AnimNotify.h"
#include "Combat/RRCombatComponent.h"
#include "Combat/RRMontagePlayback.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Actor.h"

namespace
{
	/** Het combat-component van de eigenaar van de mesh. De montage-editor heeft er geen. */
	URRCombatComponent* FindCombatComponent(const USkeletalMeshComponent* MeshComp)
	{
		const AActor* Owner = MeshComp ? MeshComp->GetOwner() : nullptr;
		return Owner ? Owner->FindComponentByClass<URRCombatComponent>() : nullptr;
	}
}

URRAnimNotifyState_ComboWindow::URRAnimNotifyState_ComboWindow()
{
	// Speelt dezelfde montage opnieuw terwijl de vorige instantie nog in haar venster zit, dan krijgt elke instantie
	// haar eigen begin en einde, in plaats van één venster dat de engine voor beide laat doorlopen.
	NotifyStateBehaviorFlags |= static_cast<uint8>(EAnimNotifyStateBehaviorFlags::NoMergeOnConcurrentPlay);

#if WITH_EDITORONLY_DATA
	NotifyColor = FColor(80, 200, 120);
#endif
}

FString URRAnimNotifyState_ComboWindow::GetNotifyName_Implementation() const
{
	return TEXT("Combovenster");
}

void URRAnimNotifyState_ComboWindow::NotifyBegin(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float TotalDuration, const FAnimNotifyEventReference& EventReference)
{
	Super::NotifyBegin(MeshComp, Animation, TotalDuration, EventReference);

	if (URRCombatComponent* Combat = FindCombatComponent(MeshComp))
	{
		Combat->OpenComboWindow(RRMontagePlayback::GetPlaybackId(EventReference));
	}
}

void URRAnimNotifyState_ComboWindow::NotifyEnd(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference)
{
	Super::NotifyEnd(MeshComp, Animation, EventReference);

	if (URRCombatComponent* Combat = FindCombatComponent(MeshComp))
	{
		Combat->CloseComboWindow(RRMontagePlayback::GetPlaybackId(EventReference));
	}
}

void URRAnimNotifyState_ComboWindow::BranchingPointNotifyBegin(FBranchingPointNotifyPayload& BranchingPointPayload)
{
	// Niet via Super: die roept NotifyBegin aan met een lege event reference, zonder afspeelbeurt.
	if (URRCombatComponent* Combat = FindCombatComponent(BranchingPointPayload.SkelMeshComponent))
	{
		Combat->OpenComboWindow(RRMontagePlayback::GetPlaybackId(BranchingPointPayload));
	}
}

void URRAnimNotifyState_ComboWindow::BranchingPointNotifyEnd(FBranchingPointNotifyPayload& BranchingPointPayload)
{
	if (URRCombatComponent* Combat = FindCombatComponent(BranchingPointPayload.SkelMeshComponent))
	{
		Combat->CloseComboWindow(RRMontagePlayback::GetPlaybackId(BranchingPointPayload));
	}
}

#if WITH_EDITOR
bool URRAnimNotifyState_ComboWindow::CanBePlaced(UAnimSequenceBase* Animation) const
{
	return Animation && Animation->IsA<UAnimMontage>();
}
#endif

URRAnimNotifyState_HitWindow::URRAnimNotifyState_HitWindow()
{
	// Zoals bij het combovenster: elke montage-instantie krijgt haar eigen begin, ticks en einde.
	NotifyStateBehaviorFlags |= static_cast<uint8>(EAnimNotifyStateBehaviorFlags::NoMergeOnConcurrentPlay);

#if WITH_EDITORONLY_DATA
	NotifyColor = FColor(220, 70, 60);
#endif
}

FString URRAnimNotifyState_HitWindow::GetNotifyName_Implementation() const
{
	return FString::Printf(TEXT("Raakvenster (%s)"), *SocketName.ToString());
}

void URRAnimNotifyState_HitWindow::NotifyBegin(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float TotalDuration, const FAnimNotifyEventReference& EventReference)
{
	Super::NotifyBegin(MeshComp, Animation, TotalDuration, EventReference);

	if (URRCombatComponent* Combat = FindCombatComponent(MeshComp))
	{
		Combat->OpenHitWindow(RRMontagePlayback::GetPlaybackId(EventReference), SocketName, Radius);
	}
}

void URRAnimNotifyState_HitWindow::NotifyTick(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float FrameDeltaTime, const FAnimNotifyEventReference& EventReference)
{
	Super::NotifyTick(MeshComp, Animation, FrameDeltaTime, EventReference);

	if (URRCombatComponent* Combat = FindCombatComponent(MeshComp))
	{
		Combat->UpdateHitWindow(RRMontagePlayback::GetPlaybackId(EventReference), SocketName);
	}
}

void URRAnimNotifyState_HitWindow::NotifyEnd(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference)
{
	Super::NotifyEnd(MeshComp, Animation, EventReference);

	if (URRCombatComponent* Combat = FindCombatComponent(MeshComp))
	{
		Combat->CloseHitWindow(RRMontagePlayback::GetPlaybackId(EventReference), SocketName);
	}
}

void URRAnimNotifyState_HitWindow::BranchingPointNotifyBegin(FBranchingPointNotifyPayload& BranchingPointPayload)
{
	// Niet via Super: die roept NotifyBegin aan met een lege event reference, zonder afspeelbeurt.
	if (URRCombatComponent* Combat = FindCombatComponent(BranchingPointPayload.SkelMeshComponent))
	{
		Combat->OpenHitWindow(RRMontagePlayback::GetPlaybackId(BranchingPointPayload), SocketName, Radius);
	}
}

void URRAnimNotifyState_HitWindow::BranchingPointNotifyTick(FBranchingPointNotifyPayload& BranchingPointPayload, float FrameDeltaTime)
{
	if (URRCombatComponent* Combat = FindCombatComponent(BranchingPointPayload.SkelMeshComponent))
	{
		Combat->UpdateHitWindow(RRMontagePlayback::GetPlaybackId(BranchingPointPayload), SocketName);
	}
}

void URRAnimNotifyState_HitWindow::BranchingPointNotifyEnd(FBranchingPointNotifyPayload& BranchingPointPayload)
{
	if (URRCombatComponent* Combat = FindCombatComponent(BranchingPointPayload.SkelMeshComponent))
	{
		Combat->CloseHitWindow(RRMontagePlayback::GetPlaybackId(BranchingPointPayload), SocketName);
	}
}

#if WITH_EDITOR
bool URRAnimNotifyState_HitWindow::CanBePlaced(UAnimSequenceBase* Animation) const
{
	return Animation && Animation->IsA<UAnimMontage>();
}
#endif
