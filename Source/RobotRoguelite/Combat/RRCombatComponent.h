#pragma once

#include "CoreMinimal.h"
#include "Combat/RRInputBuffer.h"
#include "Components/ActorComponent.h"
#include "RRCombatComponent.generated.h"

class ACharacter;
class UAnimInstance;
class UAnimMontage;
class UMotionWarpingComponent;
class URRMoveset;
enum class EVisibilityBasedAnimTickOption : uint8;

/** Toestand van een personage in combat. De toestand bepaalt welke acties mogen starten. */
UENUM(BlueprintType)
enum class ERRCombatState : uint8
{
	/** Vrij om een nieuwe actie te starten. */
	Free,
	/** Bezig met een aanval. */
	Attacking
};

/**
 * Combatlogica van een personage, los van input.
 * De speler roept RequestAttack aan vanuit een knop; vijanden en klonen kunnen later TryAttack vanuit AI aanroepen.
 *
 * De aanvallen komen uit een moveset: elke druk speelt de volgende stap van de combo. Een druk die te vroeg komt, wacht
 * in een input buffer tot het combovenster opent, het personage vrij wordt of het landt.
 *
 * De eigenaar moet een ACharacter zijn. Heeft hij ook een UMotionWarpingComponent, dan warpt de aanval naar het doelwit.
 */
UCLASS(ClassGroup = (Combat), meta = (BlueprintSpawnableComponent))
class ROBOTROGUELITE_API URRCombatComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URRCombatComponent();

	/**
	 * Start de volgende aanval van de combo als dat nu mag, op het doelwit in de stickrichting (zonder stick het dichtste
	 * binnen bereik), en warpt ernaartoe. Zonder doelwit en met de stick in een richting draait het personage eerst naar de stick.
	 * Mag: het personage is vrij en op de grond, of het combovenster van de lopende aanval staat open.
	 * Onthoudt niets: lukt het niet, dan gebeurt er niets.
	 * @return true als de aanval gestart is.
	 */
	UFUNCTION(BlueprintCallable, Category = "Combat")
	bool TryAttack();

	/**
	 * Wat de aanvalsknop aanroept: probeert TryAttack, en zet de druk in de input buffer als dat niet lukt.
	 * @return true als de aanval meteen gestart is; false als de druk in de buffer wacht.
	 */
	UFUNCTION(BlueprintCallable, Category = "Combat")
	bool RequestAttack();

	UFUNCTION(BlueprintPure, Category = "Combat")
	ERRCombatState GetCombatState() const { return CombatState; }

	/** Doelwit van de lopende aanval, of null als er geen aanval loopt of er geen doelwit binnen bereik was. */
	UFUNCTION(BlueprintPure, Category = "Combat")
	AActor* GetCurrentTarget() const { return CurrentTarget.Get(); }

	/**
	 * Stap van de combo, vanaf 0: die van de lopende aanval, of tussen twee aanvallen die van de vorige zolang de combo
	 * nog kan verdergaan. INDEX_NONE (-1) als de combo afgelopen is.
	 */
	UFUNCTION(BlueprintPure, Category = "Combat")
	int32 GetComboStep() const;

	/** True als de lopende aanval in haar combovenster zit: een druk start dan meteen de volgende stap. */
	UFUNCTION(BlueprintPure, Category = "Combat")
	bool IsComboWindowOpen() const { return bComboWindowOpen; }

	/** Zet een andere moveset en begint de combo opnieuw. Null: er start geen aanval meer. */
	void SetMoveset(URRMoveset* NewMoveset);

	/** De moveset die het component gebruikt. Kan null zijn. */
	URRMoveset* GetMoveset() const { return Moveset; }

	/** Naam van het warp target dat de Motion Warping-notify in de aanvalsmontage moet gebruiken. */
	FName GetAttackWarpTargetName() const { return AttackWarpTargetName; }

	float GetMaxWarpDistance() const { return MaxWarpDistance; }
	float GetMaxTargetHeightDifference() const { return MaxTargetHeightDifference; }
	float GetAttackStandOffDistance() const { return AttackStandOffDistance; }
	float GetInputBufferDuration() const { return InputBufferDuration; }
	float GetComboResetDelay() const { return ComboResetDelay; }
	float GetTargetConeHalfAngle() const { return TargetConeHalfAngle; }
	float GetTargetAngleWeight() const { return TargetAngleWeight; }
	float GetTargetDistanceWeight() const { return TargetDistanceWeight; }

	/**
	 * De stickrichting zoals de doelkeuze ze leest: de bewegingsinvoer van deze frame, en is die (bijna) nul, die van de
	 * vorige frame. Horizontaal en niet genormaliseerd; nul als de speler niet stuurt.
	 */
	FVector GetAttackDirection() const;

	/**
	 * Door URRAnimNotifyState_ComboWindow: het combovenster van de montage-instantie MontageInstanceID opent of sluit.
	 * Telt alleen voor de montage-instantie van de lopende aanval. Bij het openen start een verse druk uit de buffer de volgende stap.
	 */
	void OpenComboWindow(int32 MontageInstanceID);
	void CloseComboWindow(int32 MontageInstanceID);

	/**
	 * Door URRAnimNotifyState_HitWindow: het raakvenster van de montage-instantie MontageInstanceID voor bot of socket
	 * SocketName opent, volgt het bot, of sluit. Telt alleen voor de montage-instantie van de lopende aanval.
	 * Openen onthoudt de plek van het bot. Elke update sweept een bol van Radius cm van de vorige plek naar de huidige en
	 * geeft elk doelwit dat ze raakt één treffer per slag, met de schade van de lopende aanval.
	 * Beperking: per bot is er één venster tegelijk. Twee overlappende raakvensters op hetzelfde bot in één montage delen
	 * één ingang: het tweede neemt de straal over, en het einde van het eerste sluit ook het tweede. Vensters op
	 * verschillende botten lopen wel naast elkaar.
	 */
	void OpenHitWindow(int32 MontageInstanceID, FName SocketName, float Radius);
	void UpdateHitWindow(int32 MontageInstanceID, FName SocketName);
	void CloseHitWindow(int32 MontageInstanceID, FName SocketName);

	/** True als de lopende aanval een open raakvenster heeft. */
	bool IsHitWindowOpen() const { return !HitWindows.IsEmpty(); }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	/** De aanvallen van dit personage. Elke stap heeft een montage met root motion en een Motion Warping-venster met AttackWarpTargetName. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Attack")
	TObjectPtr<URRMoveset> Moveset;

	/** Naam van het warp target, gelijk aan de naam in de Motion Warping-notify van de montage. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Attack")
	FName AttackWarpTargetName = TEXT("AttackTarget");

	/** Grootste horizontale afstand (cm) waarover een aanval naar een doelwit warpt. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Attack", meta = (ClampMin = "0.0", Units = "cm"))
	float MaxWarpDistance = 600.f;

	/** Grootste hoogteverschil (cm) met een doelwit. Wie op een ander niveau staat, is geen doelwit. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Attack", meta = (ClampMin = "0.0", Units = "cm"))
	float MaxTargetHeightDifference = 150.f;

	/**
	 * Afstand (cm) tussen het midden van de aanvaller en het midden van het doelwit op het moment van de slag.
	 * Moet groter zijn dan de som van beide capsulestralen (84 cm voor twee mannequins), anders loopt de warp vast tegen het doelwit.
	 */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Attack", meta = (ClampMin = "0.0", Units = "cm"))
	float AttackStandOffDistance = 90.f;

	/** Zo lang (s) blijft een druk in de buffer geldig. Een oudere druk vervalt. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Combo", meta = (ClampMin = "0.0", Units = "s"))
	float InputBufferDuration = 0.4f;

	/** Zo lang (s) na het einde van een aanval gaat de combo verder met de volgende stap. Daarna begint ze bij stap 0. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Combo", meta = (ClampMin = "0.0", Units = "s"))
	float ComboResetDelay = 0.4f;

	/** Halve openingshoek (graden) van de kegel rond de stickrichting waarin een doelwit moet liggen. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Targeting", meta = (ClampMin = "1.0", ClampMax = "180.0", Units = "Degrees"))
	float TargetConeHalfAngle = 60.f;

	/** Gewicht van de hoek met de stickrichting in de score van een doelwit. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Targeting", meta = (ClampMin = "0.0"))
	float TargetAngleWeight = 1.f;

	/** Gewicht van de afstand tot het doelwit in zijn score. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Targeting", meta = (ClampMin = "0.0"))
	float TargetDistanceWeight = 0.5f;

private:
	/** Een open raakvenster: het bot dat het volgt en waar dat bot bij de vorige sweep was. */
	struct FHitWindow
	{
		int32 MontageInstanceID = INDEX_NONE;
		FName SocketName;
		float Radius = 0.f;
		FVector LastLocation = FVector::ZeroVector;
	};

	/**
	 * Het doelwit voor een aanval in de stickrichting Direction (nul: het dichtste), of null. Wie niet in zicht staat,
	 * telt niet.
	 */
	AActor* FindAttackTarget(const FVector& Direction) const;

	/** True als niets dat het zicht blokkeert tussen het midden van de aanvaller en TargetLocation staat. Pawns en doelwitten tellen niet. */
	bool HasLineOfSight(const FVector& TargetLocation) const;

	/** Sweept het raakvenster van zijn vorige plek naar de huidige plek van het bot, en geeft de treffers door. */
	void SweepHitWindow(FHitWindow& Window);

	/** Sluit alle raakvensters, omdat de aanval voorbij is of een nieuwe slag begint. Reason staat in het log. */
	void CloseAllHitWindows(const TCHAR* Reason);

	/** Tijdens een aanval werkt de mesh zijn botten elke frame bij, ook buiten beeld; daarna komt de vorige instelling terug. */
	void ForceBoneRefresh();
	void RestoreBoneRefresh();

	/** Zet het warp target voor de aanval op StandOffDistance van het doelwit, of haalt het weg als er geen doelwit is. */
	void UpdateWarpTarget(const AActor* Target, float StandOffDistance);

	/** True als de montage-instantie van de lopende aanval nog speelt en niet uitfaadt. */
	bool IsAttackMontagePlaying(const UAnimInstance& AnimInstance) const;

	/**
	 * Komt binnen wanneer de aanvalsmontage begint uit te faden en nog eens wanneer ze helemaal gedaan is.
	 * Serial is het volgnummer van de aanval waar de melding bij hoort: meldingen van een oudere aanval tellen niet.
	 */
	void HandleAttackMontageFinished(UAnimMontage* Montage, bool bInterrupted, uint32 Serial);

	/** Sluit de lopende aanval af en maakt het personage weer vrij. */
	void FinishAttack();

	/** Start de volgende stap als er een verse aanvalsdruk in de buffer zit. Een te oude druk vervalt. Moment staat in het log. */
	void TryBufferedAttack(const TCHAR* Moment);

	/** Na een wissel van bewegingsmodus: wie op de grond komt, kan een gebufferde aanval starten. */
	UFUNCTION()
	void HandleMovementModeChanged(ACharacter* Character, EMovementMode PrevMovementMode, uint8 PreviousCustomMode);

	/** Meldt in het log wat aan de moveset ontbreekt. */
	void WarnAboutMovesetProblems() const;

	double GetTimeSeconds() const;

	UPROPERTY(Transient)
	TObjectPtr<ACharacter> OwnerCharacter;

	UPROPERTY(Transient)
	TObjectPtr<UMotionWarpingComponent> MotionWarping;

	/** Montage van de lopende aanval. */
	UPROPERTY(Transient)
	TObjectPtr<UAnimMontage> CurrentAttackMontage;

	TWeakObjectPtr<AActor> CurrentTarget;

	ERRCombatState CombatState = ERRCombatState::Free;

	/** Volgnummer van de laatst gestarte aanval. */
	uint32 AttackSerial = 0;

	/** Montage-instantie van de lopende aanval. Vensters van een andere instantie, ook van dezelfde montage, tellen niet. */
	int32 AttackMontageInstanceID = INDEX_NONE;

	/** Stap van de lopende of laatste aanval, of INDEX_NONE als er nog geen was. */
	int32 ComboStep = INDEX_NONE;

	/** Tijdstip (s) waarop de laatste aanval afliep. */
	double LastAttackEndTime = 0.0;

	bool bComboWindowOpen = false;

	FRRInputBuffer InputBuffer;

	/** Schade van de lopende aanval, uit de moveset. */
	float CurrentAttackDamage = 0.f;

	/** Open raakvensters van de lopende aanval. Meestal één; een montage kan er een per bot hebben. */
	TArray<FHitWindow, TInlineAllocator<2>> HitWindows;

	/** Doelwitten die de lopende slag al geraakt heeft. Elke slag begint met een lege lijst. */
	TArray<TWeakObjectPtr<AActor>, TInlineAllocator<4>> HitActors;

	/** True zolang de instelling van de mesh voor deze aanval op AlwaysTickPoseAndRefreshBones staat. */
	bool bForcingBoneRefresh = false;

	/** De instelling van de mesh van voor de aanval. */
	EVisibilityBasedAnimTickOption SavedVisibilityBasedAnimTickOption{};
};
