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
		 * Kopie van de eerste aanvalsmontage van het personage, zonder zijn eigen combovensters.
		 * Met een venster krijgt de kopie één combovenster van WindowStart tot WindowEnd (s), met het gegeven tick type.
		 */
		UAnimMontage* MakeAttackMontage();
		UAnimMontage* MakeAttackMontage(float WindowStart, float WindowEnd, EMontageNotifyTickType::Type TickType = EMontageNotifyTickType::Queued);

		/** Zet een moveset met één stap per montage, zonder voorwaarden, op het combat-component. */
		URRMoveset* UseMoveset(const TArray<UAnimMontage*>& StepMontages);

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
}
