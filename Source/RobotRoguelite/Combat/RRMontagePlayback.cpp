#include "Combat/RRMontagePlayback.h"

#include "Animation/ActiveMontageInstanceScope.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimNotifies/AnimNotify.h"
#include "Animation/AnimNotifyQueue.h"
#include "Components/SkeletalMeshComponent.h"

namespace
{
	/** De animatie-instantie die de montages van Mesh speelt. Null zolang ze er nog niet is, zoals de eerste frames op UAF. */
	UAnimInstance* FindAnimInstance(const USkeletalMeshComponent* Mesh)
	{
		return Mesh ? Mesh->GetAnimInstance() : nullptr;
	}
}

bool RRMontagePlayback::CanPlay(const USkeletalMeshComponent* Mesh)
{
	return FindAnimInstance(Mesh) != nullptr;
}

FRRMontagePlayback RRMontagePlayback::Play(USkeletalMeshComponent* Mesh, UAnimMontage* Montage)
{
	FRRMontagePlayback Playback;
	UAnimInstance* AnimInstance = FindAnimInstance(Mesh);
	if (!AnimInstance || !Montage)
	{
		return Playback;
	}

	// Montage_Play geeft nul als de montage niet kan spelen (geen lengte, geen slot, een ander skelet) en anders haar
	// lengte gedeeld door haar snelheid. Bij snelheid nul is dat oneindig, en ze speelt dan wel.
	Playback.Duration = AnimInstance->Montage_Play(Montage, 1.f, EMontagePlayReturnType::Duration);
	Playback.bStarted = Playback.Duration != 0.f;
	if (Playback.bStarted)
	{
		const FAnimMontageInstance* MontageInstance = AnimInstance->GetActiveInstanceForMontage(Montage);
		Playback.PlaybackId = MontageInstance ? MontageInstance->GetInstanceID() : INDEX_NONE;
	}
	return Playback;
}

void RRMontagePlayback::Stop(USkeletalMeshComponent* Mesh, UAnimMontage* Montage)
{
	UAnimInstance* AnimInstance = FindAnimInstance(Mesh);
	if (AnimInstance && Montage && AnimInstance->Montage_IsActive(Montage))
	{
		AnimInstance->Montage_StopWithBlendOut(Montage->GetBlendOutArgs(), Montage);
	}
}

bool RRMontagePlayback::IsPlaying(const USkeletalMeshComponent* Mesh, const UAnimMontage* Montage, int32 PlaybackId)
{
	const UAnimInstance* AnimInstance = FindAnimInstance(Mesh);
	if (!AnimInstance || !Montage || PlaybackId == INDEX_NONE)
	{
		return false;
	}

	const FAnimMontageInstance* MontageInstance = AnimInstance->GetActiveInstanceForMontage(Montage);
	return MontageInstance && MontageInstance->GetInstanceID() == PlaybackId;
}

void RRMontagePlayback::NotifyWhenFinished(USkeletalMeshComponent* Mesh, UAnimMontage* Montage, const FRRMontageFinished& OnFinished)
{
	UAnimInstance* AnimInstance = FindAnimInstance(Mesh);
	if (!AnimInstance || !Montage)
	{
		return;
	}

	// De engine heeft twee meldingen met dezelfde vorm. Een melding aan een object dat intussen weg is, valt weg:
	// ExecuteIfBound kijkt dat na.
	FOnMontageBlendingOutStarted BlendingOut = FOnMontageBlendingOutStarted::CreateLambda([OnFinished](UAnimMontage* FinishedMontage, bool bInterrupted) { OnFinished.ExecuteIfBound(FinishedMontage, bInterrupted); });
	AnimInstance->Montage_SetBlendingOutDelegate(BlendingOut, Montage);
	FOnMontageEnded Ended = FOnMontageEnded::CreateLambda([OnFinished](UAnimMontage* FinishedMontage, bool bInterrupted) { OnFinished.ExecuteIfBound(FinishedMontage, bInterrupted); });
	AnimInstance->Montage_SetEndDelegate(Ended, Montage);
}

int32 RRMontagePlayback::GetPlaybackId(const FAnimNotifyEventReference& EventReference)
{
	// FAnimMontageInstance::HandleEvents geeft de montage-instantie als context mee aan elke notify uit een montage.
	const UE::Anim::FAnimNotifyMontageInstanceContext* Context = EventReference.GetContextData<UE::Anim::FAnimNotifyMontageInstanceContext>();
	return Context ? Context->MontageInstanceID : INDEX_NONE;
}

int32 RRMontagePlayback::GetPlaybackId(const FBranchingPointNotifyPayload& BranchingPointPayload)
{
	return BranchingPointPayload.MontageInstanceID;
}
