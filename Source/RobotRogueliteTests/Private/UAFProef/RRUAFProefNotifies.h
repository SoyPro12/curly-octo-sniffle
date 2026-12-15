#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimNotifies/AnimNotify.h"
#include "Animation/AnimNotifies/AnimNotifyState.h"
#include "RRUAFProefNotifies.generated.h"

/** Telt hoe vaak een notify afgaat, zodat een test kan nagaan of de animatieruntime notifies van een montage afvuurt. */
UCLASS(NotBlueprintable, Hidden)
class URRUAFProefCountingNotify : public UAnimNotify
{
	GENERATED_BODY()

public:
	virtual void Notify(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference) override;

	int32 NotifyCount = 0;
};

/** Telt het begin, de ticks en het einde van een notify state. Fase 2 gebruikt zulke vensters voor het raakvenster van een aanval. */
UCLASS(NotBlueprintable, Hidden)
class URRUAFProefCountingNotifyState : public UAnimNotifyState
{
	GENERATED_BODY()

public:
	virtual void NotifyBegin(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float TotalDuration, const FAnimNotifyEventReference& EventReference) override;
	virtual void NotifyTick(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float FrameDeltaTime, const FAnimNotifyEventReference& EventReference) override;
	virtual void NotifyEnd(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference) override;

	int32 BeginCount = 0;
	int32 TickCount = 0;
	int32 EndCount = 0;
};
