#pragma once

#include "CoreMinimal.h"
#include "Combat/RRTrainingDummy.h"
#include "RRTestWorld.h"

class ARRPlayerCharacter;
class FAutomationTestBase;
class UAnimInstance;
class UMotionWarpingComponent;
class URRCombatComponent;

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
}
