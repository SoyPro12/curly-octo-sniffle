#pragma once

#include "CoreMinimal.h"
#include "Delegates/Delegate.h"

class UAnimMontage;
class USkeletalMeshComponent;
struct FAnimNotifyEventReference;
struct FBranchingPointNotifyPayload;

/** Wat RRMontagePlayback::Play teruggeeft over de montage die het startte. */
struct FRRMontagePlayback
{
	/** True als de montage nu speelt. */
	bool bStarted = false;

	/**
	 * Duur (s) bij de afspeelsnelheid van de montage. Oneindig bij snelheid nul, negatief bij een negatieve snelheid:
	 * kijk dus met Duration > 0 en FMath::IsFinite voor je er een timer op zet. Nul als de montage niet startte.
	 */
	float Duration = 0.f;

	/**
	 * Nummer van deze afspeelbeurt. Twee beurten van dezelfde montage hebben een ander nummer, ook als de eerste nog
	 * uitfaadt. De notify-vensters van de montage geven hetzelfde nummer door (zie GetPlaybackId). INDEX_NONE als de
	 * montage niet startte.
	 */
	int32 PlaybackId = INDEX_NONE;
};

/** De montage begint uit te faden of is helemaal gedaan. bInterrupted: iets anders brak haar af. */
DECLARE_DELEGATE_TwoParams(FRRMontageFinished, UAnimMontage* /*Montage*/, bool /*bInterrupted*/);

/**
 * De ene plek waar de gamemodule montages laat spelen. Het combat-component en de trainingspop praten niet zelf met de
 * animatie-instantie: ze vragen het hier. Vandaag gaat elke functie naar UAnimInstance, die ook onder UAF de montages
 * speelt (de Legacy Montage AnimInstance van UE 5.9, zie docs/specs/uaf-proef.md). Laat Epic montages ooit zonder die
 * instantie spelen, dan veranderen alleen de functies in RRMontagePlayback.cpp.
 *
 * Elke functie verdraagt een null-mesh, een mesh zonder animatie-instantie (de eerste frames op UAF) en een null-montage.
 */
namespace RRMontagePlayback
{
	/** True als Mesh nu een montage kan spelen. */
	ROBOTROGUELITE_API bool CanPlay(const USkeletalMeshComponent* Mesh);

	/** Speelt Montage op Mesh van bij het begin, op haar eigen snelheid. Stopt de andere montages in dezelfde groep. */
	ROBOTROGUELITE_API FRRMontagePlayback Play(USkeletalMeshComponent* Mesh, UAnimMontage* Montage);

	/** Laat Montage uitfaden met haar eigen blend-out, als ze nog speelt. */
	ROBOTROGUELITE_API void Stop(USkeletalMeshComponent* Mesh, UAnimMontage* Montage);

	/** True als de afspeelbeurt PlaybackId van Montage nog speelt en niet uitfaadt. */
	ROBOTROGUELITE_API bool IsPlaying(const USkeletalMeshComponent* Mesh, const UAnimMontage* Montage, int32 PlaybackId);

	/**
	 * Roept OnFinished aan wanneer de lopende afspeelbeurt van Montage begint uit te faden, en nog eens wanneer ze
	 * helemaal gedaan is. Roep dit aan na Play. De meldingen van een vorige beurt van dezelfde montage blijven bij die
	 * beurt horen.
	 */
	ROBOTROGUELITE_API void NotifyWhenFinished(USkeletalMeshComponent* Mesh, UAnimMontage* Montage, const FRRMontageFinished& OnFinished);

	/** Het nummer van de afspeelbeurt die deze notify afvuurt. INDEX_NONE buiten een montage. */
	ROBOTROGUELITE_API int32 GetPlaybackId(const FAnimNotifyEventReference& EventReference);

	/** Zoals hierboven, voor een notify met tick type Branching Point: daar staat het nummer in de payload. */
	ROBOTROGUELITE_API int32 GetPlaybackId(const FBranchingPointNotifyPayload& BranchingPointPayload);
}
