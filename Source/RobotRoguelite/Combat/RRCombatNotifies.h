#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimNotifies/AnimNotifyState.h"
#include "RRCombatNotifies.generated.h"

/**
 * Combovenster: het deel van een aanvalsmontage waarin de volgende slag mag starten.
 * Meldt het begin en het einde aan het URRCombatComponent van de eigenaar van de mesh. Zonder component, zoals in de
 * montage-editor, doet het niets. Het component negeert vensters van een oudere montage-instantie.
 */
UCLASS(meta = (DisplayName = "Combovenster"))
class ROBOTROGUELITE_API URRAnimNotifyState_ComboWindow : public UAnimNotifyState
{
	GENERATED_BODY()

public:
	URRAnimNotifyState_ComboWindow();

	virtual FString GetNotifyName_Implementation() const override;
	virtual void NotifyBegin(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float TotalDuration, const FAnimNotifyEventReference& EventReference) override;
	virtual void NotifyEnd(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference) override;

	// Met tick type Branching Point geeft de engine een lege event reference door aan NotifyBegin en NotifyEnd.
	// De montage-instantie staat dan in de payload.
	virtual void BranchingPointNotifyBegin(FBranchingPointNotifyPayload& BranchingPointPayload) override;
	virtual void BranchingPointNotifyEnd(FBranchingPointNotifyPayload& BranchingPointPayload) override;

#if WITH_EDITOR
	/** Alleen in een montage: het component herkent een venster aan de montage-instantie die het afspeelt. */
	virtual bool CanBePlaced(UAnimSequenceBase* Animation) const override;
#endif
};
