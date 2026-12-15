#include "RRCombatTestScene.h"

#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Character/RRPlayerCharacter.h"
#include "Combat/RRCombatComponent.h"
#include "Combat/RRCombatTargeting.h"
#include "Combat/RRHealthComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/AutomationTest.h"
#include "MotionWarpingComponent.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace RRCombatTest
{
	const TCHAR* const PlayerCharacterClassPath = TEXT("/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter.BP_ThirdPersonCharacter_C");
	const TCHAR* const UAFCharacterClassPath = TEXT("/Game/UAFProef/BP_UAFProefCharacter.BP_UAFProefCharacter_C");
	const TCHAR* const UAFComparisonCharacterClassPath = TEXT("/Game/UAFProef/BP_UAFProefVergelijk.BP_UAFProefVergelijk_C");

	namespace
	{
		// Een UAF-personage krijgt zijn montage-instantie pas na de eerste update van het UAF-systeem.
		constexpr int32 MaxAnimInstanceFrames = 30;
	}

	bool FCombatTestScene::Setup(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		UClass* PlayerClass = LoadClass<ARRPlayerCharacter>(nullptr, CharacterClassPath);
		if (!Test.TestNotNull(TEXT("De Blueprint van het spelerspersonage laadt"), PlayerClass))
		{
			return false;
		}

		TestWorld.SpawnFloor();

		const float HalfHeight = PlayerClass->GetDefaultObject<ARRPlayerCharacter>()->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		Player = TestWorld.SpawnActor<ARRPlayerCharacter>(PlayerClass, FVector(0.0, 0.0, HalfHeight + 2.0));
		if (!Test.TestNotNull(TEXT("Het spelerspersonage spawnt"), Player))
		{
			return false;
		}

		// Een controller laat het personage elke tick bewegen, zoals in het spel.
		Player->SpawnDefaultController();

		Combat = Player->GetCombat();
		MotionWarping = Player->GetMotionWarping();

		// Laat het personage eerst op de vloer landen.
		TestWorld.Tick(10, FrameTime);
		if (!Test.TestTrue(TEXT("Het spelerspersonage staat op de vloer"), Player->GetCharacterMovement()->IsMovingOnGround()))
		{
			return false;
		}

		for (int32 Frame = 0; Frame < MaxAnimInstanceFrames && !GetAnimInstance(); ++Frame)
		{
			TestWorld.Tick(1, FrameTime);
		}
		return Test.TestNotNull(TEXT("Het spelerspersonage kan montages spelen"), GetAnimInstance());
	}

	UAnimInstance* FCombatTestScene::GetAnimInstance() const
	{
		return Player->GetMesh()->GetAnimInstance();
	}

	bool FCombatTestScene::TickUntilFree()
	{
		for (int32 Frame = 0; Frame < MaxAttackFrames && Combat->GetCombatState() != ERRCombatState::Free; ++Frame)
		{
			TestWorld.Tick(1, FrameTime);
		}
		return Combat->GetCombatState() == ERRCombatState::Free;
	}

	double FCombatTestScene::GetPlayerHeight() const
	{
		return Player->GetActorLocation().Z;
	}

	bool AttackWarpsToDummy(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		// De pop staat schuin achter het personage, zodat de aanval ook moet draaien.
		ARRTrainingDummy* Dummy = Scene.SpawnAt(FVector2D(-250.0, 300.0));
		if (!Test.TestNotNull(TEXT("De trainingspop spawnt"), Dummy))
		{
			return false;
		}

		URRCombatComponent* Combat = Scene.Combat;
		UAnimMontage* Montage = Combat->GetAttackMontage();
		if (!Test.TestNotNull(TEXT("Het spelerspersonage heeft een aanvalsmontage"), Montage))
		{
			return false;
		}

		TArray<FMotionWarpingWindowData> WarpWindows;
		UMotionWarpingUtilities::GetMotionWarpingWindowsForWarpTargetFromAnimation(Montage, Combat->GetAttackWarpTargetName(), WarpWindows);
		if (!Test.TestEqual(TEXT("De montage heeft een Motion Warping-venster voor het aanvalsdoelwit"), WarpWindows.Num(), 1))
		{
			return false;
		}
		const float WarpEndTime = WarpWindows[0].EndTime;

		// Tijdens het uitfaden telt de root motion van de montage maar deels mee, dus een venster dat daarin doorloopt, komt niet aan.
		const float BlendOutStartTime = Montage->GetPlayLength() - Montage->GetDefaultBlendOutTime();
		Test.TestTrue(TEXT("Het warp-venster eindigt voor de montage begint uit te faden"), WarpEndTime <= BlendOutStartTime);

		const FVector StartLocation = Scene.Player->GetActorLocation();
		const FVector DummyLocation = Dummy->GetCombatTargetLocation();
		const float StandOff = Combat->GetAttackStandOffDistance();
		const FRRWarpPoint ExpectedWarpPoint = RRCombatTargeting::ComputeWarpPoint(StartLocation, Scene.Player->GetActorRotation(), DummyLocation, StandOff);

		if (!Test.TestTrue(TEXT("De aanval start"), Combat->TryAttack()))
		{
			return false;
		}
		Test.TestEqual(TEXT("Het personage is aan het aanvallen"), Combat->GetCombatState(), ERRCombatState::Attacking);
		Test.TestTrue(TEXT("De pop is het doelwit"), Combat->GetCurrentTarget() == Dummy);
		Test.TestFalse(TEXT("Tijdens een aanval start geen tweede aanval"), Combat->TryAttack());

		const FMotionWarpingTarget* WarpTarget = Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName());
		if (Test.TestNotNull(TEXT("Het warp target is gezet"), WarpTarget))
		{
			Test.TestEqual(TEXT("Het warp target ligt op de aanvalsafstand voor de pop"), WarpTarget->GetLocation(), ExpectedWarpPoint.Location, 0.1f);
		}

		// Tik tot het warp-venster voorbij is of de aanval afloopt, en meet dan waar het personage staat.
		const UAnimInstance* AnimInstance = Scene.GetAnimInstance();
		float LastMontagePosition = 0.f;
		for (int32 Frame = 0; Frame < MaxAttackFrames && Combat->GetCombatState() == ERRCombatState::Attacking && LastMontagePosition < WarpEndTime; ++Frame)
		{
			Scene.TestWorld.Tick(1, FrameTime);
			LastMontagePosition = FMath::Max(LastMontagePosition, AnimInstance->Montage_GetPosition(Montage));
		}
		Test.TestTrue(TEXT("De montage speelt tot voorbij het warp-venster"), LastMontagePosition >= WarpEndTime);

		const FVector WarpedLocation = Scene.Player->GetActorLocation();
		const double DistanceToDummy = FVector::Dist2D(WarpedLocation, DummyLocation);
		const double DistanceTravelled = FVector::Dist2D(WarpedLocation, StartLocation);

		// De capsules raken elkaar op 84 cm. Een krappe tolerantie sluit uit dat de warp tegen de pop is vastgelopen.
		Test.TestEqual(TEXT("Het personage staat op de aanvalsafstand van de pop"), DistanceToDummy, static_cast<double>(StandOff), 3.0);
		Test.TestTrue(TEXT("Het personage heeft de afstand echt overbrugd"), DistanceTravelled > 200.0);

		const double YawError = FMath::Abs(FRotator::NormalizeAxis(Scene.Player->GetActorRotation().Yaw - ExpectedWarpPoint.Rotation.Yaw));
		Test.TestTrue(TEXT("Het personage kijkt naar de pop"), YawError < 5.0);

		Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());
		Test.TestNull(TEXT("Na de aanval is er geen doelwit meer"), Combat->GetCurrentTarget());
		Test.TestNull(TEXT("Na de aanval is het warp target weg"), Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName()));
		Test.TestTrue(TEXT("Na de aanval kan een nieuwe aanval starten"), Combat->TryAttack());

		return true;
	}

	bool AttackWithoutTargetPlaysUnwarped(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		// Een pop ver buiten bereik telt niet als doelwit.
		URRCombatComponent* Combat = Scene.Combat;
		ARRTrainingDummy* FarDummy = Scene.SpawnAt(FVector2D(Combat->GetMaxWarpDistance() + 200.0, 0.0));
		if (!Test.TestNotNull(TEXT("De trainingspop spawnt"), FarDummy))
		{
			return false;
		}

		const FVector StartLocation = Scene.Player->GetActorLocation();

		if (!Test.TestTrue(TEXT("De aanval start ook zonder doelwit"), Combat->TryAttack()))
		{
			return false;
		}
		Test.TestNull(TEXT("Er is geen doelwit"), Combat->GetCurrentTarget());
		Test.TestNull(TEXT("Er is geen warp target"), Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName()));

		Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());

		// Zonder warp legt het personage precies de afstand af die de animatie zelf meebrengt, in zijn eigen kijkrichting.
		const UAnimMontage* Montage = Combat->GetAttackMontage();
		const double AnimationDistance = UMotionWarpingUtilities::ExtractRootMotionFromAnimation(Montage, 0.f, Montage->GetPlayLength()).GetTranslation().Size2D();
		const double DistanceTravelled = FVector::Dist2D(Scene.Player->GetActorLocation(), StartLocation);
		Test.TestEqual(TEXT("Het personage legt alleen de afstand van de animatie af"), DistanceTravelled, AnimationDistance, 10.0);
		Test.TestEqual(TEXT("Het personage draait niet"), Scene.Player->GetActorRotation().Yaw, 0.0, 1.0);

		return true;
	}

	bool AttackPicksNearestTarget(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		{
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return false;
			}

			// De verste pop spawnt eerst, zodat de keuze niet toevallig de eerste gevonden actor is.
			ARRTrainingDummy* FarDummy = Scene.SpawnAt(FVector2D(450.0, 100.0));
			ARRTrainingDummy* NearDummy = Scene.SpawnAt(FVector2D(0.0, -300.0));
			// Een personage zonder de doelwit-interface staat het dichtst, maar is geen doelwit.
			ACharacter* Bystander = Scene.SpawnAt<ACharacter>(FVector2D(150.0, 0.0));
			if (!Test.TestNotNull(TEXT("De verste pop spawnt"), FarDummy) || !Test.TestNotNull(TEXT("De dichtste pop spawnt"), NearDummy) || !Test.TestNotNull(TEXT("De omstaander spawnt"), Bystander))
			{
				return false;
			}

			if (Test.TestTrue(TEXT("De aanval start"), Scene.Combat->TryAttack()))
			{
				Test.TestTrue(TEXT("De dichtste pop is het doelwit"), Scene.Combat->GetCurrentTarget() == NearDummy);
			}
		}

		{
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return false;
			}

			// De capsule van deze pop raakt de zoekbol, maar haar midden ligt net buiten bereik.
			ARRTrainingDummy* EdgeDummy = Scene.SpawnAt(FVector2D(Scene.Combat->GetMaxWarpDistance() + 20.0, 0.0));
			if (!Test.TestNotNull(TEXT("De pop op de rand spawnt"), EdgeDummy))
			{
				return false;
			}

			if (Test.TestTrue(TEXT("De aanval start zonder doelwit"), Scene.Combat->TryAttack()))
			{
				Test.TestNull(TEXT("Een pop net buiten bereik is geen doelwit"), Scene.Combat->GetCurrentTarget());
			}
		}

		return true;
	}

	bool AttackInterruptionFreesCharacter(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, EAnimationRestart AnimationRestart)
	{
		{
			// De montage wordt midden in de aanval gestopt, zoals een treffer of een andere actie later zal doen.
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath) || !Test.TestNotNull(TEXT("De trainingspop spawnt"), Scene.SpawnAt(FVector2D(300.0, 0.0))))
			{
				return false;
			}

			URRCombatComponent* Combat = Scene.Combat;
			if (!Test.TestTrue(TEXT("De aanval start"), Combat->TryAttack()))
			{
				return false;
			}
			Scene.TestWorld.Tick(10, FrameTime);

			Scene.GetAnimInstance()->Montage_Stop(0.1f, Combat->GetAttackMontage());
			Test.TestEqual(TEXT("Na een onderbreking is het personage meteen vrij"), Combat->GetCombatState(), ERRCombatState::Free);
			Test.TestNull(TEXT("Na een onderbreking is er geen doelwit meer"), Combat->GetCurrentTarget());
			Test.TestNull(TEXT("Na een onderbreking is het warp target weg"), Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName()));

			// De oude montage faadt nog uit terwijl de nieuwe aanval loopt. Haar eindmelding mag de nieuwe aanval niet afbreken.
			if (Test.TestTrue(TEXT("Een nieuwe aanval kan meteen starten"), Combat->TryAttack()))
			{
				Scene.TestWorld.Tick(12, FrameTime);
				Test.TestEqual(TEXT("De nieuwe aanval loopt door na de eindmelding van de oude"), Combat->GetCombatState(), ERRCombatState::Attacking);
				Test.TestNotNull(TEXT("Het warp target van de nieuwe aanval blijft staan"), Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName()));
			}
		}

		{
			// De animatie start opnieuw midden in de aanval, zoals bij het wisselen van mesh of animatieset.
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return false;
			}

			URRCombatComponent* Combat = Scene.Combat;
			if (!Test.TestTrue(TEXT("De aanval start"), Combat->TryAttack()))
			{
				return false;
			}
			Scene.TestWorld.Tick(10, FrameTime);

			Scene.Player->GetMesh()->InitAnim(true);
			Scene.TestWorld.Tick(2, FrameTime);
			if (AnimationRestart == EAnimationRestart::StopsMontage)
			{
				Test.TestTrue(TEXT("Na een herstart van de animatie kan het personage weer aanvallen"), Combat->TryAttack());
			}
			else
			{
				// De mesh heeft geen eigen animatie om te herstarten: de montage loopt door en de aanval eindigt gewoon.
				Test.TestEqual(TEXT("De aanval loopt door na InitAnim"), Combat->GetCombatState(), ERRCombatState::Attacking);
				Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());
				Test.TestTrue(TEXT("Na de aanval kan het personage weer aanvallen"), Combat->TryAttack());
			}
		}

		return true;
	}

	bool AttackGroundOnly(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		ARRPlayerCharacter* Player = Scene.Player;
		URRCombatComponent* Combat = Scene.Combat;

		Test.TestTrue(TEXT("Op de grond en vrij kan het personage springen"), Player->CanJump());

		// Tijdens een aanval springt het personage niet.
		if (!Test.TestTrue(TEXT("De aanval start op de grond"), Combat->TryAttack()))
		{
			return false;
		}
		Test.TestFalse(TEXT("Tijdens een aanval kan het personage niet springen"), Player->CanJump());
		Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());
		Test.TestTrue(TEXT("Na de aanval kan het personage weer springen"), Player->CanJump());

		// In de lucht start geen aanval.
		Player->SetActorLocation(Player->GetActorLocation() + FVector(0.0, 0.0, 400.0));
		Scene.TestWorld.Tick(3, FrameTime);
		if (Test.TestTrue(TEXT("Het personage valt"), Player->GetCharacterMovement()->IsFalling()))
		{
			Test.TestFalse(TEXT("In de lucht start geen aanval"), Combat->TryAttack());
			Test.TestEqual(TEXT("Het personage blijft vrij"), Combat->GetCombatState(), ERRCombatState::Free);
		}

		// Terug op de grond kan het weer.
		for (int32 Frame = 0; Frame < MaxAttackFrames && !Player->GetCharacterMovement()->IsMovingOnGround(); ++Frame)
		{
			Scene.TestWorld.Tick(1, FrameTime);
		}
		Test.TestTrue(TEXT("Na de landing start de aanval weer"), Combat->TryAttack());

		return true;
	}

	bool AttackSkipsDefeatedTarget(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		ARRTrainingDummy* FarDummy = Scene.SpawnAt(FVector2D(450.0, 0.0));
		ARRTrainingDummy* NearDummy = Scene.SpawnAt(FVector2D(250.0, 0.0));
		if (!Test.TestNotNull(TEXT("De verste pop spawnt"), FarDummy) || !Test.TestNotNull(TEXT("De dichtste pop spawnt"), NearDummy))
		{
			return false;
		}

		URRHealthComponent* NearHealth = NearDummy->GetHealthComponent();
		if (!Test.TestNotNull(TEXT("De pop heeft levenspunten"), NearHealth))
		{
			return false;
		}
		// Zonder nederlaag zou de dichtste pop gekozen worden (zie Attack.PicksNearestTarget).
		Test.TestTrue(TEXT("Een pop met levenspunten is een doelwit"), NearDummy->CanBeTargetedBy(*Scene.Player));
		NearHealth->ApplyHealthChange(Scene.Player, -NearHealth->GetMaxHealth());
		Test.TestTrue(TEXT("De dichtste pop is verslagen"), NearHealth->IsDefeated());
		Test.TestFalse(TEXT("Een verslagen pop is geen doelwit"), NearDummy->CanBeTargetedBy(*Scene.Player));

		if (Test.TestTrue(TEXT("De aanval start"), Scene.Combat->TryAttack()))
		{
			Test.TestTrue(TEXT("Een verslagen pop is geen doelwit meer"), Scene.Combat->GetCurrentTarget() == FarDummy);
		}

		return true;
	}
}

#endif // WITH_DEV_AUTOMATION_TESTS
