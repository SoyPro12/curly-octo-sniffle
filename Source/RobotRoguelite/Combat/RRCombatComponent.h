#pragma once

#include "CoreMinimal.h"
#include "Combat/RRHitReaction.h"
#include "Combat/RRInputBuffer.h"
#include "Components/ActorComponent.h"
#include "RRCombatComponent.generated.h"

class ACharacter;
class UAnimInstance;
class UAnimMontage;
class IRRCombatTarget;
class UMotionWarpingComponent;
class URRCombatComponent;
class URRHealthComponent;
class URRMoveset;
struct FRRHitInfo;
enum class EVisibilityBasedAnimTickOption : uint8;

/** Toestand van een personage in combat. De toestand bepaalt welke acties mogen starten. */
UENUM(BlueprintType)
enum class ERRCombatState : uint8
{
	/** Vrij om een nieuwe actie te starten. */
	Free,
	/** Bezig met een aanval. */
	Attacking,
	/** Bezig met een counter: slagen komen niet aan. */
	Countering,
	/** Geraakt: er start niets tot de reactie begint uit te faden. Een nieuwe treffer komt wel aan. */
	Staggered,
	/** Verslagen: er start niets en het personage is geen doelwit meer, tot Revive. */
	Defeated
};

/** De toestand van het component is veranderd. Een nieuwe treffer in Staggered geeft geen melding: zie OnHitReceived. */
DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FRRCombatStateChangedSignature, URRCombatComponent*, CombatComponent, ERRCombatState, NewState, ERRCombatState, OldState);

/**
 * Een slag kwam aan, na het verlies van de levenspunten en de wissel van toestand. Damage is de schade van de slag, ook als
 * er minder levenspunten over waren. bDefeated: deze slag heeft het personage verslagen.
 */
DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(FRRHitReceivedSignature, URRCombatComponent*, CombatComponent, AActor*, Instigator, float, Damage, bool, bDefeated);

/**
 * Het countervenster is open- of dichtgegaan. Start in een luisteraar geen actie: het venster sluit ook midden in het afbreken
 * van een aanval, als de toestand nog Attacking is. Luister daarvoor naar OnCombatStateChanged, dat pas als laatste komt.
 */
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FRRCounterWindowChangedSignature, URRCombatComponent*, CombatComponent, bool, bOpen);

/**
 * Combatlogica van een personage, los van input.
 * De speler roept RequestAttack aan vanuit een knop; vijanden roepen TryAttack aan vanuit hun brein (URREnemyBrainComponent), klonen later ook.
 *
 * De aanvallen komen uit een moveset: elke druk speelt de volgende stap van de combo. Een druk die te vroeg komt, wacht
 * in een input buffer tot het combovenster opent, het personage vrij wordt of het landt.
 *
 * Wordt het personage zelf geraakt, dan geeft de eigenaar de slag door aan HandleIncomingHit. Dat kost levenspunten (als de
 * eigenaar een URRHealthComponent heeft), breekt de lopende aanval af en speelt een reactie of een nederlaag.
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

	/**
	 * Een slag raakt de eigenaar. Kost hem de schade van de slag, breekt zijn lopende aanval af, maakt de input buffer leeg en
	 * speelt de reactie voor de kant waar de slag binnenkomt: het personage is Staggered tot die begint uit te faden. Op nul
	 * levenspunten speelt de nederlaag en is het Defeated.
	 * @return true als de slag aankwam; false tijdens een counter en bij wie al verslagen is.
	 */
	bool HandleIncomingHit(const FRRHitInfo& Hit);

	/**
	 * Zet een verslagen personage weer recht: levenspunten vol, nederlaagmontage weg, toestand Free. Doet niets bij wie niet verslagen is.
	 * Let op: dit is de enige weg uit Defeated. URRHealthComponent::ResetHealth vult alleen de levenspunten: het personage blijft
	 * dan verslagen, zonder acties en zonder doelwit te zijn. Wie een personage weer recht wil zetten, roept Revive aan.
	 */
	UFUNCTION(BlueprintCallable, Category = "Combat")
	void Revive();

	UPROPERTY(BlueprintAssignable, Category = "Combat")
	FRRCombatStateChangedSignature OnCombatStateChanged;

	UPROPERTY(BlueprintAssignable, Category = "Combat")
	FRRHitReceivedSignature OnHitReceived;

	/**
	 * Opent het countervenster: wie dit personage nu countert, breekt zijn aanval af. Bedoeld voor de aankondiging van een
	 * aanval, dus alleen wie Free is, kan het openen. Het blijft open als de aanval begint, en sluit vanzelf zodra het eerste
	 * raakvenster van de aanval opent, als de aanval stopt, en bij een treffer of nederlaag.
	 * Komt er na de aankondiging geen aanval, dan sluit wie het opende het zelf.
	 */
	void OpenCounterWindow();
	void CloseCounterWindow();

	UFUNCTION(BlueprintPure, Category = "Combat")
	bool IsCounterWindowOpen() const { return bCounterWindowOpen; }

	UPROPERTY(BlueprintAssignable, Category = "Combat")
	FRRCounterWindowChangedSignature OnCounterWindowChanged;

	/**
	 * Sluit een aanval af waarvan de montage zonder melding verdween, bijvoorbeeld doordat de mesh of de Animation Blueprint
	 * wisselde. Zonder deze controle bleef het personage voorgoed in de aanval hangen. Doet niets als er geen aanval loopt of
	 * haar montage nog speelt. TryAttack kijkt dit zelf na; wie op het einde van een aanval wacht, roept het zelf aan.
	 */
	void FinishLostAttack();

	/** True als de eigenaar Target mag kiezen en raken: de teamregel laat het toe, en het doelwit zelf ook. */
	bool CanAttack(const IRRCombatTarget& Target) const;

	/** True als niets dat het zicht blokkeert tussen het midden van de eigenaar en TargetLocation staat. Pawns en doelwitten tellen niet. */
	bool HasLineOfSight(const FVector& TargetLocation) const;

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

	/**
	 * De eigenaar geeft hier elke frame door waar de stick heen wijst (wereld), ook als hij er niet mee mag bewegen. Zo kent een
	 * aanval uit de buffer die net na een treffer start, de stick, terwijl de pawn dan geen bewegingsinvoer heeft.
	 */
	void SetStickDirection(const FVector& Direction);

	/**
	 * De stickrichting zoals de doelkeuze ze leest: de bewegingsinvoer van deze frame, en is die (bijna) nul, die van de
	 * vorige frame, en anders de richting uit SetStickDirection als die van deze of de vorige frame is. Horizontaal en niet
	 * genormaliseerd; nul als de speler niet stuurt.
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

	/** Reactie op een treffer die het personage overleeft, per kant waar de slag binnenkomt. Ontbreekt een kant, dan speelt die van Front. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Reactions")
	TMap<ERRHitDirection, TObjectPtr<UAnimMontage>> HitReactionMontages;

	/**
	 * Neervallen bij de treffer die de levenspunten op nul zet, per kant. Ontbreekt een kant, dan speelt die van Front.
	 * De montage blijft in haar laatste houding staan (zonder automatisch uitfaden) tot Revive.
	 */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Reactions")
	TMap<ERRHitDirection, TObjectPtr<UAnimMontage>> DefeatMontages;

	/** Zo lang (s) blijft het personage Staggered na een treffer waarvoor geen reactiemontage speelt. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combat|Reactions", meta = (ClampMin = "0.0", Units = "s"))
	float StaggerDuration = 0.4f;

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

	/** Ruimt op wat bij de lopende aanval hoort (warp target, vensters, doelwit), zonder de toestand te wijzigen. */
	void EndAttack();

	/** Zet de toestand en meldt een wissel. Een luisteraar kan meteen een nieuwe actie starten: roep dit als laatste stap aan. */
	void SetCombatState(ERRCombatState NewState);

	/** Breekt af wat het personage deed omdat het geraakt is: de aanval, een vorige reactie, de combo en de input buffer. */
	void InterruptForHit();

	/** Na een treffer die het personage overleeft: speelt de reactie, met een timer als vangnet voor haar einde. */
	void EnterStaggered(const FVector& StrikeDirection);

	/** Op nul levenspunten: speelt de nederlaag, die blijft staan tot Revive. */
	void EnterDefeated(const FVector& StrikeDirection);

	/** Maakt een personage dat Staggered is weer vrij. Een druk die kort ervoor kwam, start dan zijn aanval. */
	void FinishStagger();

	void ClearStaggerTimer();

	/** Zoals HandleAttackMontageFinished, voor de reactie met volgnummer Serial. */
	void HandleReactionMontageFinished(UAnimMontage* Montage, bool bInterrupted, uint32 Serial);

	/** De levenspunten kwamen op nul. Voor een nederlaag zonder slag, bijvoorbeeld door een effect; een slag regelt HandleIncomingHit. */
	UFUNCTION()
	void HandleHealthDefeated(URRHealthComponent* HealthComponent, AActor* DefeatedBy);

	/** De AnimInstance die de montages speelt. Null zolang ze er nog niet is, zoals de eerste frames op UAF. */
	UAnimInstance* GetAnimInstance() const;

	/** Laat Montage uitfaden als ze nog speelt. */
	void StopMontage(UAnimMontage* Montage) const;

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

	/** De levenspunten van de eigenaar. Null: treffers kosten niets en verslaan hem nooit. */
	UPROPERTY(Transient)
	TObjectPtr<URRHealthComponent> Health;

	/** Montage van de lopende aanval. */
	UPROPERTY(Transient)
	TObjectPtr<UAnimMontage> CurrentAttackMontage;

	/** Montage van de lopende reactie of nederlaag. */
	UPROPERTY(Transient)
	TObjectPtr<UAnimMontage> CurrentReactionMontage;

	TWeakObjectPtr<AActor> CurrentTarget;

	ERRCombatState CombatState = ERRCombatState::Free;

	/** Volgnummer van de laatst gestarte aanval. */
	uint32 AttackSerial = 0;

	/** Volgnummer van de laatste reactie. Meldingen van een oudere reactie tellen niet. */
	uint32 ReactionSerial = 0;

	/** De laatste richting uit SetStickDirection, en de frame waarin ze binnenkwam. */
	FVector StickDirection = FVector::ZeroVector;
	uint64 StickFrame = 0;

	/** Het einde van Staggered als er geen montage speelt, of als haar meldingen niet komen. */
	FTimerHandle StaggerTimer;

	/** True terwijl HandleIncomingHit de levenspunten verlaagt. */
	bool bApplyingHit = false;

	/** Montage-instantie van de lopende aanval. Vensters van een andere instantie, ook van dezelfde montage, tellen niet. */
	int32 AttackMontageInstanceID = INDEX_NONE;

	/** Stap van de lopende of laatste aanval, of INDEX_NONE als er nog geen was. */
	int32 ComboStep = INDEX_NONE;

	/** Tijdstip (s) waarop de laatste aanval afliep. */
	double LastAttackEndTime = 0.0;

	bool bComboWindowOpen = false;

	bool bCounterWindowOpen = false;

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
