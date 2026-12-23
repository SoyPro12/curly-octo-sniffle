#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimTypes.h"
#include "Combat/RRTrainingDummy.h"
#include "RRTestWorld.h"
#include "Templates/Function.h"
#include "UObject/StrongObjectPtr.h"

class ARRPlayerCharacter;
class FAutomationTestBase;
class UAnimInstance;
class UAnimMontage;
class UMotionWarpingComponent;
class URRCombatComponent;
class URRMoveset;

namespace RRCombatTest
{
	/** Het spelerspersonage van de game, met de Animation Blueprint. */
	extern const TCHAR* const PlayerCharacterClassPath;

	/** Proefpersonage met dezelfde C++-klasse, mesh en montage, maar met Unreal Animation Framework in plaats van de Animation Blueprint. */
	extern const TCHAR* const UAFCharacterClassPath;

	/** Proefpersonage met een Animation Blueprint die precies doet wat de anim tree van de UAF-proef doet, zonder voet-IK. */
	extern const TCHAR* const UAFComparisonCharacterClassPath;

	/** De trainingspop van de game, met ABP_TrainingDummy, reactie- en nederlaagmontages en RecoverDelay. */
	extern const TCHAR* const TrainingDummyClassPath;

	/** De basisvijand van de game, met zijn mesh, moveset, montages en waarschuwing. */
	extern const TCHAR* const EnemyClassPath;

	/** Curve in de aanvalsmontages die de voet-IK van ABP_Unarmed uitzet. */
	extern const FName DisableFootIKCurveName;

	constexpr float FrameTime = 1.f / 60.f;
	constexpr int32 MaxAttackFrames = 600;

	/** Wereld met een vloer en een spelerspersonage op de oorsprong, kijkend langs +X en klaar om aan te vallen. */
	struct FCombatTestScene
	{
		/** Montages en movesets die de test zelf maakt. Ze hangen aan niets vast; dit houdt ze in leven zolang de scène bestaat. */
		TArray<TStrongObjectPtr<UObject>> TestObjects;

		FRRTestWorld TestWorld;
		ARRPlayerCharacter* Player = nullptr;
		URRCombatComponent* Combat = nullptr;
		UMotionWarpingComponent* MotionWarping = nullptr;

		/** @param CharacterClassPath pad naar de Blueprint-klasse van het personage, een afgeleide van ARRPlayerCharacter. */
		bool Setup(FAutomationTestBase& Test, const TCHAR* CharacterClassPath = PlayerCharacterClassPath);

		template <typename ActorType = ARRTrainingDummy>
		ActorType* SpawnAt(const FVector2D& Location2D)
		{
			return TestWorld.SpawnActor<ActorType>(ActorType::StaticClass(), FVector(Location2D.X, Location2D.Y, GetPlayerHeight()));
		}

		/** Spawnt de echte BP_TrainingDummy, kijkend naar Yaw (graden). Null, met een testfout, als de Blueprint niet laadt. */
		ARRTrainingDummy* SpawnTrainingDummyAt(FAutomationTestBase& Test, const FVector2D& Location2D, double Yaw);

		UAnimInstance* GetAnimInstance() const;

		/** Tikt tot het personage weer vrij is. @return false als de aanval niet binnen de limiet afloopt. */
		bool TickUntilFree();

		/** Tikt frame per frame tot Condition klopt. @return false als dat niet binnen MaxFrames gebeurt. */
		bool TickUntil(TFunctionRef<bool()> Condition, int32 MaxFrames = MaxAttackFrames);

		/** Tikt zo veel frames als nodig om Seconds te laten verstrijken. */
		void TickSeconds(float Seconds);

		/** De eerste aanvalsmontage uit de moveset van het personage (stap 0, eerste aanval), of null. */
		UAnimMontage* FindFirstAttackMontage() const;

		/** Zoals FindFirstAttackMontage, maar met een testfout als de montage ontbreekt. */
		UAnimMontage* GetFirstAttackMontage(FAutomationTestBase& Test) const;

		/**
		 * Kopie van de eerste aanvalsmontage van het personage, zonder zijn eigen combo- en raakvensters.
		 * Met een venster krijgt de kopie één combovenster van WindowStart tot WindowEnd (s), met het gegeven tick type.
		 */
		UAnimMontage* MakeAttackMontage();
		UAnimMontage* MakeAttackMontage(float WindowStart, float WindowEnd, EMontageNotifyTickType::Type TickType = EMontageNotifyTickType::Queued);

		/** Voegt aan Montage een raakvenster toe van WindowStart tot WindowEnd (s), dat SocketName volgt met een bol van Radius cm. */
		void AddHitWindow(UAnimMontage& Montage, float WindowStart, float WindowEnd, FName SocketName, float Radius, EMontageNotifyTickType::Type TickType = EMontageNotifyTickType::Queued);

		/** Zet een moveset met één stap per montage, zonder voorwaarden, op het combat-component. */
		URRMoveset* UseMoveset(const TArray<UAnimMontage*>& StepMontages);

		/** Zoals hierboven, met de schade van elke stap. Damages heeft evenveel waarden als StepMontages. */
		URRMoveset* UseMoveset(const TArray<UAnimMontage*>& StepMontages, const TArray<float>& Damages);

		/** Zoals UseMoveset, maar zonder ze op het combat-component van de speler te zetten: voor een vijand. */
		URRMoveset* MakeMoveset(const TArray<UAnimMontage*>& StepMontages, const TArray<float>& Damages);

	private:
		double GetPlayerHeight() const;
	};

	// De scenario's hieronder zijn de combat-tests zelf. Ze krijgen de klasse van het personage mee,
	// zodat dezelfde controles tegen elke animatieruntime draaien.

	/** De aanval draait naar de pop en eindigt op de aanvalsafstand. */
	bool AttackWarpsToDummy(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Zonder doelwit binnen bereik legt het personage alleen de afstand van de animatie af. */
	bool AttackWithoutTargetPlaysUnwarped(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Het dichtste doelwit wint; wie de doelwit-interface mist of net buiten bereik staat, telt niet. */
	bool AttackPicksNearestTarget(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Wat USkeletalMeshComponent::InitAnim met een lopende montage doet. */
	enum class EAnimationRestart : uint8
	{
		/** Animation Blueprint: de animatie start opnieuw en de montage is weg. */
		StopsMontage,
		/** UAF: de mesh heeft geen eigen animatie, InitAnim doet niets en de montage loopt door. */
		KeepsMontage
	};

	/** Een gestopte montage maakt het personage meteen weer vrij, en een herstart van de animatie laat het nooit vastzitten. */
	bool AttackInterruptionFreesCharacter(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, EAnimationRestart AnimationRestart);

	/** Aanvallen kan alleen op de grond, en tijdens een aanval kan het personage niet springen. */
	bool AttackGroundOnly(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een verslagen pop is geen doelwit meer. */
	bool AttackSkipsDefeatedTarget(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	// Fase 2: combo en input buffer. De scenario's bouwen hun eigen moveset met combovensters op gekende tijdstippen.

	/** Drie keer drukken in het combovenster geeft stap 0, 1, 2 en weer 0, elk met de montage van die stap. */
	bool ComboChainsSteps(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een druk voor het venster start de volgende stap pas als het venster opent; die vervolgslag warpt opnieuw naar de pop. */
	bool ComboBufferedPressWaitsForWindow(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een druk die ouder is dan InputBufferDuration wanneer het venster opent, start niets. */
	bool ComboStalePressExpires(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Zonder combovenster: een gebufferde druk start de volgende stap als de aanval afloopt; binnen ComboResetDelay gaat de combo verder, daarna niet. */
	bool ComboContinuesAfterAttackEnds(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een druk in de lucht start de aanval bij de landing, en niet als de landing te laat komt. */
	bool ComboBufferedInAir(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Dezelfde montage in twee opeenvolgende stappen: de tweede keer gelden haar eigen vensters, niet die van de eerste. */
	bool ComboSameMontageTwice(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een onderbroken aanval sluit het combovenster en maakt de buffer leeg. */
	bool ComboInterruptionClosesWindowAndBuffer(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Zonder moveset (ook na SetMoveset(nullptr)), met een stap zonder montage of een stap zonder aanvallen start geen
	 * aanval. Een personage dat zo begint, meldt het bij BeginPlay met een waarschuwing.
	 */
	bool MovesetMissingStartsNothing(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Een stap met twee aanvallen: die voor dichtbij (met een bovengrens op de afstand) en daaronder de algemene. Een pop
	 * dichtbij krijgt de eerste, een pop verder en een aanval zonder doelwit krijgen de algemene.
	 */
	bool AttackChoiceByTargetDistance(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	// Fase 3: doelselectie met de stick. De test zet de stick met AddMovementInput vlak voor de druk.

	/**
	 * Twee poppen links en rechts, de linkse dichter. Neutraal kiest de dichtste; de stick kiest de pop in zijn richting,
	 * ook de verre; een stick naar geen van beide kiest niets. GetAttackDirection leest de stick en vergeet hem na een frame.
	 */
	bool AttackStickPicksTarget(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Stick naar een kant zonder pop: het personage draait (alleen de yaw) naar de stick en slaat zonder doelwit en zonder warp. */
	bool AttackStickWithoutTargetTurns(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Een muur tussen het personage en de dichtste pop sluit die pop uit, ook met de stick ernaar. Een omstaander, een
	 * doelwit dat weigert en een verslagen BP_TrainingDummy in de lijn houden het zicht niet tegen.
	 */
	bool AttackLineOfSight(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Midden in de combo de stick naar de andere pop: de vervolgslag gaat naar die pop. */
	bool AttackStickSwitchesTargetMidCombo(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Een druk uit de buffer leest de stick bij de start van de slag, niet bij de druk: stick links bij de druk en rechts als
	 * het combovenster opent, kiest de rechtse pop. Met de stick opzij en geen pop daar draait de gebufferde slag naar de stick.
	 */
	bool AttackBufferedPressReadsStickAtStart(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een aanval met een eigen StandOffDistance eindigt op die afstand van de pop; met 0 op AttackStandOffDistance. */
	bool AttackStandOffPerAttack(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Een stap met een aanval voor doelwitten achter het personage (MinTargetAngle) en daaronder de algemene. Een pop achter
	 * krijgt de eerste, een pop voor en een aanval zonder doelwit krijgen de algemene. De hoek is die van voor de warp.
	 */
	bool AttackChoiceByTargetAngle(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	// Fase 2: hitdetectie. De scenario's zetten zelf een raakvenster in een kopie van de aanvalsmontage.

	/**
	 * Een slag op een pop binnen bereik kost haar één keer de schade van die aanval, met de aanvaller als instigator; een pop
	 * buiten bereik van de vuist verliest niets. Een venster dat opent als de vuist al in de pop zit, raakt ook.
	 */
	bool HitDamagesTargetOnce(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Twee poppen in de baan van de vuist krijgen elk één treffer, ook met een raakvenster als Branching Point. */
	bool HitTwoTargetsInPath(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** De vervolgslag raakt dezelfde pop opnieuw; vensters van de vorige montage-instantie openen of sluiten niets. */
	bool HitNextSwingHitsAgain(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Na een onderbreking in het raakvenster is het venster dicht en volgt geen schade meer. */
	bool HitStopsAfterInterruption(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Tijdens een aanval werkt de mesh zijn botten elke frame bij; daarna staat de instelling terug, ook na vervolgslagen en een onderbreking. */
	bool HitMeshRefreshesBonesDuringAttack(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Eén update na een grote sprong van de vuist raakt een doelwit dat tussen de vorige en de huidige plek staat (lage framerate). */
	bool HitSweepBridgesLargeStep(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een raakvenster dat sluit voor de aanval afloopt, is dicht na zijn einde en raakt daarna niets meer, ook als Branching Point. */
	bool HitWindowClosesAtItsEnd(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Breekt een treffer de aanval af, dan krijgt een tweede doelwit in dezelfde sweep niets meer. */
	bool HitSweepStopsWhenAttackEnds(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	// Fase 2: de echte assets. Deze scenario's spelen de moveset van het personage zelf, tegen BP_TrainingDummy.
	// Tijden, schade en botten komen uit de assets; geen enkel getal uit de spec staat als verwachting in de test.

	/**
	 * De moveset heeft drie stappen. Elke montage heeft één warp-venster voor het aanvalsdoelwit, raakvensters op botten
	 * van de mesh die sluiten voor het uitfaden, een combovenster na het laatste raakvenster en de curve DisableFootIK.
	 * Elke slag recht vooruit draait vroeg naar het doelwit; een draai-aanval houdt Slerp (fase 4, taak 7).
	 * Ontregelde kopieën van een echte montage bewijzen dat de controle elk gebrek ziet.
	 */
	bool RealMovesetIsComplete(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Drie keer drukken, telkens voor het combovenster opent, geeft drie slagen en drie treffers op een BP_TrainingDummy,
	 * samen de schade van de drie aanvallen. Na elke treffer speelt de pop de reactie voor de kant van de slag.
	 */
	bool RealComboHitsDummy(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Een BP_TrainingDummy die de echte slag verslaat, speelt de nederlaag voor de kant van de slag, blijft in die houding,
	 * en staat na RecoverDelay weer recht op haar plek, met volle levenspunten en weer als doelwit.
	 */
	bool RealDummyDefeatedAndRecovers(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Slag 3 raakt van dichtbij met de trap (foot_r) en van verder dan 200 cm met de stoot (hand_l). */
	bool RealThirdStrikeBoneByDistance(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Elke aanval van elke stap bereikt een ver doelwit: per stap staat een nieuwe BP_TrainingDummy op de grootste afstand
	 * binnen MaxWarpDistance waarop de stap die aanval kiest, en de slag warpt tot op de aanvalsafstand van die aanval en
	 * raakt ze één keer met haar schade. Een moveset met een vervolgslag zonder root motion of zonder warp-venster bewijst
	 * dat de controle dat gebrek ziet.
	 */
	bool RealEveryStrikeReachesFarTarget(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Fase 3: de opener op een echte pop op 300, 450 en 600 cm. De opener wordt gekozen, raakt eerst tussen 0,60 en 0,85 s,
	 * staat dan hoogstens 15 cm van zijn eindpositie, en staat na de slag op 110 cm van de pop.
	 */
	bool RealOpenerConnects(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Fase 3: van 150 cm speelt stap 0 niet de opener maar AM_Attack_01. */
	bool RealOpenerNotFromClose(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Fase 3: vier echte poppen zoals in het level (fase3_assets.py, DUMMIES). Met de stick naar een pop raakt de slag die pop
	 * en geen andere, voor elke pop.
	 */
	bool RealStickPicksDummy(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Elke draai-aanval van stap 0 (een aanval met een hoek- of kantvoorwaarde) op een echte pop in haar hoekvak: aan
	 * beide randen en in het midden. De stap kiest die aanval, ze raakt de pop één keer, de capsule draait in geen frame
	 * sneller dan MaxTurnSpeed, en Motion Warping draait na de draai van de animatie hoogstens MaxWarpTurn bij.
	 */
	bool RealTurnAttackPerSector(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	// Fase 4: teams, en de speler als doelwit. Deze scenario's geven de speler zelf een slag, zonder vijand.

	/**
	 * Een slag op de speler kost levenspunten, speelt de reactie voor de kant van de slag (zonder die kant die van Front) en
	 * maakt hem Staggered tot de reactie begint uit te faden. Een nieuwe treffer komt aan en start de reactie opnieuw.
	 */
	bool PlayerHitStaggers(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een slag op een aanvallende speler breekt zijn aanval af: vensters dicht, buffer leeg, combo voorbij, rechtstreeks naar Staggered. */
	bool PlayerHitInterruptsAttack(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Zonder reactiemontage duurt Staggered StaggerDuration, te tellen vanaf de laatste treffer. Met 0 blijft de speler niet hangen. */
	bool StaggerWithoutMontageEnds(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Verdwijnt de reactiemontage zonder melding, of faadt ze nooit uit, dan komt de speler toch vrij. */
	bool StaggerSurvivesLostMontage(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** In Staggered starten aanvallen en springen niet en beweegt de stick de speler niet. Een verse druk start de aanval zodra hij vrij is. */
	bool StaggerBlocksActions(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Op nul levenspunten is de speler Defeated: geen acties, geen doelwit, tot RecoverDelay of Revive. Met RecoverDelay 0 blijft hij liggen. */
	bool PlayerDefeatAndRevive(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** De speler kiest geen doelwit van zijn eigen team, wel een vijand en een doelwit zonder team. Zelf is hij alleen voor zijn eigen team geen doelwit. */
	bool TeamRuleTargetSelection(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een slag die door een doelwit van het eigen team gaat, raakt het niet; een vijand ernaast wel. */
	bool TeamRuleSweep(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een druk tijdens Staggered leest de stick bij de start van de aanval, ook al beweegt de stick de speler dan niet. */
	bool StaggerBufferedAttackReadsStick(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Wat een venster doet als dezelfde montage opnieuw start terwijl het in de vorige instantie de frame ervoor nog open stond. */
	enum class ERepeatedNotify : uint8
	{
		/** Animation Blueprint: elke montage-instantie krijgt haar eigen begin (NoMergeOnConcurrentPlay). */
		BeginsPerInstance,
		/** UAF in 5.9: FUAFNotifyDispatcherComponent vergelijkt alleen de notify, niet de montage-instantie. De nieuwe krijgt geen begin. */
		MergesInstances
	};

	/**
	 * Twee keer dezelfde montage zonder wachten, met een raakvenster dat meteen opent en tot het uitfaden loopt. De tweede slag
	 * raakt beide doelwitten, net als de eerste en een derde na een halve seconde. Bij MergesInstances meldt het scenario alleen
	 * wat de tweede slag doet: de vuist komt even ver, maar het venster opent niet.
	 */
	bool HitSameMontageBackToBack(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, ERepeatedNotify RepeatedNotify);

	// Fase 4: de vijand. De speler is het doelwit; de vijand is de C++-klasse, met een moveset die het scenario zelf maakt.

	/**
	 * Van 1500 cm blijft een vijand in Idle. Binnen EngageDistance loopt hij recht naar de speler, en op de ring loopt hij traag
	 * rond hem, met het gezicht in zijn looprichting. Loopt de speler ver weg, dan komt hij achter hem aan.
	 */
	bool EnemyEngagesAndHoldsRing(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Net buiten de ring blijft de vijand cirkelen, verder weg gaat hij weer naderen. Zijn wachttijd loopt intussen door. */
	bool EnemyKeepsWaitingWhileChasing(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Twee vijanden met één token zijn nooit samen aan het aankondigen of aanvallen, en komen allebei aan de beurt. */
	bool EnemiesTakeTurns(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** De waarschuwing is zichtbaar van het begin van Telegraph tot de slag landt, precies zolang het countervenster open is. */
	bool EnemyWarningFollowsCounterWindow(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Mist de slag, dan verdwijnt de waarschuwing als het raakvenster sluit, niet pas aan het einde van de aanval. Daarna valt er niets te counteren. */
	bool EnemyMissEndsWarning(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Een hele beurt: aankondigen (stil, met een draai naar de speler), één treffer op een speler die stilstaat, token terug,
	 * RecoverDuration terug naar de ring, en pas na een nieuwe wachttijd de volgende.
	 */
	bool EnemyAttackHitsPlayer(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een treffer op een vijand die aankondigt of aanvalt, breekt zijn beurt af en geeft het token terug. Daarna begint een nieuwe wachttijd. */
	bool EnemyHitGivesUpTurn(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Een vijand die verslagen of vernietigd wordt, of zijn brein verliest, houdt zijn token niet vast. Een verslagen vijand laat
	 * pawns door, is geen doelwit meer en verdwijnt na DefeatedLifeSpan.
	 */
	bool EnemyDefeatFreesToken(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een vijand die het doelwit is van een lopende aanval van de speler, beweegt niet; een andere vijand wel. */
	bool EnemyStandsStillWhenAttacked(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een vijand kiest en raakt alleen het team van de speler: geen andere vijand en geen doelwit zonder team. */
	bool EnemyTeamRule(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een vijand die geen token kreeg, vraagt het na TokenRetryInterval opnieuw. */
	bool EnemyRetriesRefusedToken(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Zonder doelwit, of met een verslagen doelwit, gaat de vijand naar Idle en geeft hij zijn beurt terug. */
	bool EnemyWithoutTargetIdles(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Zonder SetTarget is het doelwit de pawn van de eerste speler, ook als die van pawn wisselt. */
	bool EnemyTargetsFirstPlayer(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Achter een muur, voorbij AttackRange of tijdens een aanval die al loopt, kondigt de vijand niets aan. */
	bool EnemyNeedsRangeAndSight(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Vijanden op de ring wijken uit voor elkaar, maar niet voor een verslagen vijand. */
	bool EnemiesKeepApart(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Twee vijanden die elkaar op de ring tegemoet lopen, keren om in plaats van tegenover elkaar stil te vallen, en houden de ring. */
	bool EnemiesTurnAroundWhenTheyMeet(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** De wachttijd voor een aanval ligt tussen het minimum en het maximum en komt uit RandomSeed. */
	bool EnemyWaitComesFromSeed(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Staat de speler hoger dan een aanval reikt, dan kondigt de vijand niets aan, ook al ziet hij hem. */
	bool EnemyIgnoresTargetOnOtherLevel(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Verdwijnt de aanvalsmontage zonder melding, of kan de aanval niet starten, dan gaat de vijand naar Recover en is zijn token vrij. */
	bool EnemyAttackThatStopsGivesUpTurn(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Het countervenster gaat alleen open bij wie vrij is. Het blijft open als de aanval start en als haar raakvenster opent. Het sluit
	 * als de slag raakt, als haar laatste raakvenster sluit zonder treffer, bij het einde van de aanval, bij een treffer en bij een nederlaag. Elke wissel geeft één melding.
	 */
	bool CounterWindowRules(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	// Fase 4: de counter. De countermontage en de instellingen komen van het scenario, de vijand is die van hierboven.

	/**
	 * Een counter tijdens de aankondiging: de aanval komt er nooit, het token is vrij, de speler warpt tot op CounterStandOffDistance, zijn
	 * slag kost de vijand één keer CounterDamage, en de vijand blijft staan tot die landt. De speler verliest niets.
	 */
	bool CounterBreaksTelegraph(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een counter terwijl de aanval van de vijand al loopt, voor zijn raakvenster opent, breekt die aanval af. */
	bool CounterBreaksRunningAttack(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Zonder open countervenster, buiten MaxCounterDistance, bij het eigen team of nadat de slag geland is, gebeurt er niets, en een
	 * eigen aanval loopt door. De druk wordt niet onthouden.
	 */
	bool CounterNothingToCounter(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een slag op de speler tijdens de counter komt niet aan. Levenspunten die zonder slag op nul komen, breken de counter wel af. */
	bool CounterBlocksIncomingHit(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een aanvalsdruk tijdens de counter start stap 0 als de montage begint uit te faden, op het doelwit in de stickrichting van dan. */
	bool CounterBufferedAttackReadsStick(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Twee aanvallers tegelijk zijn allebei afgebroken. De dichtste krijgt de slag van de montage, de andere zijn schade bij de druk en geen
	 * tweede keer. Een vijand die niets aankondigde, blijft erbuiten.
	 */
	bool CounterTwoAttackers(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een aanvalsdruk die bij het uitfaden van de countermontage ouder is dan InputBufferDuration, start geen aanval. */
	bool CounterStalePressExpires(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Een vijand die niets aankondigt maar in de baan van de vuist staat, wordt niet gecounterd, maar krijgt wel één treffer met CounterDamage. */
	bool CounterHitsBystander(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Zonder CounterMontage krijgt de vijand zijn schade meteen en is de speler vrij, ook als hij midden in een aanval zat. */
	bool CounterWithoutMontage(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Verdwijnt de countermontage zonder melding, of faadt ze nooit uit, dan komt de speler toch vrij. Een druk hoeft daar niet op te wachten. */
	bool CounterSurvivesLostMontage(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** DoCounter start de counter, en CounterAction hangt eraan op het moment van indrukken. */
	bool CounterPlayerButton(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Een counter mag aan het begin van een eigen aanval, in haar raakvenster en in haar combovenster. De aanval stopt, haar vensters, haar einde
	 * en een oudere druk tellen niet meer, en de combo begint daarna bij stap 0.
	 */
	bool CounterInterruptsOwnAttack(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** Staggered, verslagen, in de lucht en tijdens een counter start er geen counter, en wordt de druk niet onthouden. */
	bool CounterBlockedStates(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Een gecounterde vijand speelt CounteredMontage, anders zijn reactie van Front, anders niets gedurende StaggerDuration. Een verslagen vijand
	 * blijft liggen.
	 */
	bool CounterReactionOfEnemy(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	// Fase 4: de echte assets van de vijand, de counter en het vroeg draaien. De speler houdt hier de montages van zijn Blueprint. Tijden,
	// schade en afstanden komen uit de assets; elk scenario meldt wat het mat.

	/**
	 * BP_Enemy_Basic heeft een moveset, reacties, nederlagen die blijven staan en een widgetklasse. In de wereld krijgt hij een AI-controller
	 * en een AnimInstance, en is zijn waarschuwing onzichtbaar. Een ontregelde vijand bewijst dat de controle elk gebrek ziet.
	 */
	bool RealEnemyBlueprintIsComplete(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * CounterMontage voldoet aan de eisen voor een aanval, zonder combovenster. CounterAction staat op een toets in IMC_Default, en de speler
	 * heeft reacties en nederlagen die blijven staan. Ontregelde kopieën bewijzen dat de controle elk gebrek ziet.
	 */
	bool RealPlayerCounterSetupIsComplete(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Een echte vijand nadert, cirkelt, kondigt aan en raakt een speler die stilstaat, één keer en met de schade uit zijn moveset. De
	 * waarschuwing staat er tot de slag landt, ook tijdens de uitval. De echte reactie verplaatst de speler niet, en daarna is hij weer vrij.
	 */
	bool RealEnemyAttackHitsPlayer(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Een counter tijdens de waarschuwing, op een vijand op de ring, vlak binnen MaxCounterDistance en recht achter de rug van de speler: de echte
	 * countermontage raakt de vijand één keer met CounterDamage, de speler eindigt op CounterStandOffDistance, en de aanval van de vijand komt er nooit.
	 */
	bool RealCounterConnects(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Een counter terwijl de echte vijand al uitvalt: zijn raakvenster is open, zijn slag nog niet geland. Aan het begin van de uitval,
	 * halverwege en een frame voor de treffer: de slag landt nooit, en de counter raakt.
	 */
	bool RealCounterDuringLunge(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/** De eerste slag van de echte combo landt op een echte vijand die bij de druk nog cirkelde. */
	bool RealPlayerHitsCirclingEnemy(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * De echte nederlaag van de speler, voor elke kant: hij blijft in zijn laatste houding liggen, verschuift hoogstens de root motion van de
	 * montage, en staat na Revive weer recht met volle levenspunten.
	 */
	bool RealDefeatMovesAndRecovers(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);

	/**
	 * Vroeg draaien bij een doelwissel: elke rechte vervolgslag van de echte combo op een pop op 90 en 180 graden, minstens een per stap. De draai is klaar als het eerste
	 * raakvenster opent, gaat nooit sneller dan WarpMaxRotationRate, en de slag raakt. Een kopie zonder vroeg draaien staat dan veel verder.
	 */
	bool RealEarlyTurnOnTargetSwitch(FAutomationTestBase& Test, const TCHAR* CharacterClassPath);
}
