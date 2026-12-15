#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Character/RRPlayerCharacter.h"
#include "Combat/RRCombatComponent.h"
#include "Combat/RRCombatTargeting.h"
#include "Combat/RRHealthComponent.h"
#include "Combat/RRTrainingDummy.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/AutomationTest.h"
#include "MotionWarpingComponent.h"
#include "RRTestWorld.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	constexpr EAutomationTestFlags RRCombatTestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	// De tests draaien tegen het echte spelerspersonage, met de mesh, animaties en montage die de game gebruikt.
	const TCHAR* const PlayerCharacterClassPath = TEXT("/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter.BP_ThirdPersonCharacter_C");

	constexpr float FrameTime = 1.f / 60.f;
	constexpr int32 MaxAttackFrames = 600;

	/** Wereld met een vloer en het spelerspersonage op de oorsprong, kijkend langs +X en klaar om aan te vallen. */
	struct FCombatTestScene
	{
		FRRTestWorld TestWorld;
		ARRPlayerCharacter* Player = nullptr;
		URRCombatComponent* Combat = nullptr;
		UMotionWarpingComponent* MotionWarping = nullptr;

		bool Setup(FAutomationTestBase& Test)
		{
			UClass* PlayerClass = LoadClass<ARRPlayerCharacter>(nullptr, PlayerCharacterClassPath);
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
			return Test.TestTrue(TEXT("Het spelerspersonage staat op de vloer"), Player->GetCharacterMovement()->IsMovingOnGround());
		}

		template <typename ActorType = ARRTrainingDummy>
		ActorType* SpawnAt(const FVector2D& Location2D)
		{
			return TestWorld.SpawnActor<ActorType>(ActorType::StaticClass(), FVector(Location2D.X, Location2D.Y, Player->GetActorLocation().Z));
		}

		UAnimInstance* GetAnimInstance() const
		{
			return Player->GetMesh()->GetAnimInstance();
		}

		/** Tikt tot het personage weer vrij is. @return false als de aanval niet binnen de limiet afloopt. */
		bool TickUntilFree()
		{
			for (int32 Frame = 0; Frame < MaxAttackFrames && Combat->GetCombatState() != ERRCombatState::Free; ++Frame)
			{
				TestWorld.Tick(1, FrameTime);
			}
			return Combat->GetCombatState() == ERRCombatState::Free;
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackWarpsToDummyTest, "RobotRoguelite.Combat.Attack.WarpsToDummy", RRCombatTestFlags)
bool FRRAttackWarpsToDummyTest::RunTest(const FString& Parameters)
{
	FCombatTestScene Scene;
	if (!Scene.Setup(*this))
	{
		return false;
	}

	// De pop staat schuin achter het personage, zodat de aanval ook moet draaien.
	ARRTrainingDummy* Dummy = Scene.SpawnAt(FVector2D(-250.0, 300.0));
	if (!TestNotNull(TEXT("De trainingspop spawnt"), Dummy))
	{
		return false;
	}

	URRCombatComponent* Combat = Scene.Combat;
	UAnimMontage* Montage = Combat->GetAttackMontage();
	if (!TestNotNull(TEXT("Het spelerspersonage heeft een aanvalsmontage"), Montage))
	{
		return false;
	}

	TArray<FMotionWarpingWindowData> WarpWindows;
	UMotionWarpingUtilities::GetMotionWarpingWindowsForWarpTargetFromAnimation(Montage, Combat->GetAttackWarpTargetName(), WarpWindows);
	if (!TestEqual(TEXT("De montage heeft een Motion Warping-venster voor het aanvalsdoelwit"), WarpWindows.Num(), 1))
	{
		return false;
	}
	const float WarpEndTime = WarpWindows[0].EndTime;

	// Tijdens het uitfaden telt de root motion van de montage maar deels mee, dus een venster dat daarin doorloopt, komt niet aan.
	const float BlendOutStartTime = Montage->GetPlayLength() - Montage->GetDefaultBlendOutTime();
	TestTrue(TEXT("Het warp-venster eindigt voor de montage begint uit te faden"), WarpEndTime <= BlendOutStartTime);

	const FVector StartLocation = Scene.Player->GetActorLocation();
	const FVector DummyLocation = Dummy->GetCombatTargetLocation();
	const float StandOff = Combat->GetAttackStandOffDistance();
	const FRRWarpPoint ExpectedWarpPoint = RRCombatTargeting::ComputeWarpPoint(StartLocation, Scene.Player->GetActorRotation(), DummyLocation, StandOff);

	if (!TestTrue(TEXT("De aanval start"), Combat->TryAttack()))
	{
		return false;
	}
	TestEqual(TEXT("Het personage is aan het aanvallen"), Combat->GetCombatState(), ERRCombatState::Attacking);
	TestTrue(TEXT("De pop is het doelwit"), Combat->GetCurrentTarget() == Dummy);
	TestFalse(TEXT("Tijdens een aanval start geen tweede aanval"), Combat->TryAttack());

	const FMotionWarpingTarget* WarpTarget = Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName());
	if (TestNotNull(TEXT("Het warp target is gezet"), WarpTarget))
	{
		TestEqual(TEXT("Het warp target ligt op de aanvalsafstand voor de pop"), WarpTarget->GetLocation(), ExpectedWarpPoint.Location, 0.1f);
	}

	// Tik tot het warp-venster voorbij is of de aanval afloopt, en meet dan waar het personage staat.
	const UAnimInstance* AnimInstance = Scene.GetAnimInstance();
	float LastMontagePosition = 0.f;
	for (int32 Frame = 0; Frame < MaxAttackFrames && Combat->GetCombatState() == ERRCombatState::Attacking && LastMontagePosition < WarpEndTime; ++Frame)
	{
		Scene.TestWorld.Tick(1, FrameTime);
		LastMontagePosition = FMath::Max(LastMontagePosition, AnimInstance->Montage_GetPosition(Montage));
	}
	TestTrue(TEXT("De montage speelt tot voorbij het warp-venster"), LastMontagePosition >= WarpEndTime);

	const FVector WarpedLocation = Scene.Player->GetActorLocation();
	const double DistanceToDummy = FVector::Dist2D(WarpedLocation, DummyLocation);
	const double DistanceTravelled = FVector::Dist2D(WarpedLocation, StartLocation);

	// De capsules raken elkaar op 84 cm. Een krappe tolerantie sluit uit dat de warp tegen de pop is vastgelopen.
	TestEqual(TEXT("Het personage staat op de aanvalsafstand van de pop"), DistanceToDummy, static_cast<double>(StandOff), 3.0);
	TestTrue(TEXT("Het personage heeft de afstand echt overbrugd"), DistanceTravelled > 200.0);

	const double YawError = FMath::Abs(FRotator::NormalizeAxis(Scene.Player->GetActorRotation().Yaw - ExpectedWarpPoint.Rotation.Yaw));
	TestTrue(TEXT("Het personage kijkt naar de pop"), YawError < 5.0);

	TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());
	TestNull(TEXT("Na de aanval is er geen doelwit meer"), Combat->GetCurrentTarget());
	TestNull(TEXT("Na de aanval is het warp target weg"), Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName()));
	TestTrue(TEXT("Na de aanval kan een nieuwe aanval starten"), Combat->TryAttack());

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackWithoutTargetTest, "RobotRoguelite.Combat.Attack.WithoutTargetPlaysUnwarped", RRCombatTestFlags)
bool FRRAttackWithoutTargetTest::RunTest(const FString& Parameters)
{
	FCombatTestScene Scene;
	if (!Scene.Setup(*this))
	{
		return false;
	}

	// Een pop ver buiten bereik telt niet als doelwit.
	URRCombatComponent* Combat = Scene.Combat;
	ARRTrainingDummy* FarDummy = Scene.SpawnAt(FVector2D(Combat->GetMaxWarpDistance() + 200.0, 0.0));
	if (!TestNotNull(TEXT("De trainingspop spawnt"), FarDummy))
	{
		return false;
	}

	const FVector StartLocation = Scene.Player->GetActorLocation();

	if (!TestTrue(TEXT("De aanval start ook zonder doelwit"), Combat->TryAttack()))
	{
		return false;
	}
	TestNull(TEXT("Er is geen doelwit"), Combat->GetCurrentTarget());
	TestNull(TEXT("Er is geen warp target"), Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName()));

	TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());

	// Zonder warp legt het personage precies de afstand af die de animatie zelf meebrengt, in zijn eigen kijkrichting.
	const UAnimMontage* Montage = Combat->GetAttackMontage();
	const double AnimationDistance = UMotionWarpingUtilities::ExtractRootMotionFromAnimation(Montage, 0.f, Montage->GetPlayLength()).GetTranslation().Size2D();
	const double DistanceTravelled = FVector::Dist2D(Scene.Player->GetActorLocation(), StartLocation);
	TestEqual(TEXT("Het personage legt alleen de afstand van de animatie af"), DistanceTravelled, AnimationDistance, 10.0);
	TestEqual(TEXT("Het personage draait niet"), Scene.Player->GetActorRotation().Yaw, 0.0, 1.0);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackPicksNearestTargetTest, "RobotRoguelite.Combat.Attack.PicksNearestTarget", RRCombatTestFlags)
bool FRRAttackPicksNearestTargetTest::RunTest(const FString& Parameters)
{
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(*this))
		{
			return false;
		}

		// De verste pop spawnt eerst, zodat de keuze niet toevallig de eerste gevonden actor is.
		ARRTrainingDummy* FarDummy = Scene.SpawnAt(FVector2D(450.0, 100.0));
		ARRTrainingDummy* NearDummy = Scene.SpawnAt(FVector2D(0.0, -300.0));
		// Een personage zonder de doelwit-interface staat het dichtst, maar is geen doelwit.
		ACharacter* Bystander = Scene.SpawnAt<ACharacter>(FVector2D(150.0, 0.0));
		if (!TestNotNull(TEXT("De verste pop spawnt"), FarDummy) || !TestNotNull(TEXT("De dichtste pop spawnt"), NearDummy) || !TestNotNull(TEXT("De omstaander spawnt"), Bystander))
		{
			return false;
		}

		if (TestTrue(TEXT("De aanval start"), Scene.Combat->TryAttack()))
		{
			TestTrue(TEXT("De dichtste pop is het doelwit"), Scene.Combat->GetCurrentTarget() == NearDummy);
		}
	}

	{
		FCombatTestScene Scene;
		if (!Scene.Setup(*this))
		{
			return false;
		}

		// De capsule van deze pop raakt de zoekbol, maar haar midden ligt net buiten bereik.
		ARRTrainingDummy* EdgeDummy = Scene.SpawnAt(FVector2D(Scene.Combat->GetMaxWarpDistance() + 20.0, 0.0));
		if (!TestNotNull(TEXT("De pop op de rand spawnt"), EdgeDummy))
		{
			return false;
		}

		if (TestTrue(TEXT("De aanval start zonder doelwit"), Scene.Combat->TryAttack()))
		{
			TestNull(TEXT("Een pop net buiten bereik is geen doelwit"), Scene.Combat->GetCurrentTarget());
		}
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackInterruptedTest, "RobotRoguelite.Combat.Attack.InterruptionFreesCharacter", RRCombatTestFlags)
bool FRRAttackInterruptedTest::RunTest(const FString& Parameters)
{
	{
		// De montage wordt midden in de aanval gestopt, zoals een treffer of een andere actie later zal doen.
		FCombatTestScene Scene;
		if (!Scene.Setup(*this) || !TestNotNull(TEXT("De trainingspop spawnt"), Scene.SpawnAt(FVector2D(300.0, 0.0))))
		{
			return false;
		}

		URRCombatComponent* Combat = Scene.Combat;
		if (!TestTrue(TEXT("De aanval start"), Combat->TryAttack()))
		{
			return false;
		}
		Scene.TestWorld.Tick(10, FrameTime);

		Scene.GetAnimInstance()->Montage_Stop(0.1f, Combat->GetAttackMontage());
		TestEqual(TEXT("Na een onderbreking is het personage meteen vrij"), Combat->GetCombatState(), ERRCombatState::Free);
		TestNull(TEXT("Na een onderbreking is er geen doelwit meer"), Combat->GetCurrentTarget());
		TestNull(TEXT("Na een onderbreking is het warp target weg"), Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName()));

		// De oude montage faadt nog uit terwijl de nieuwe aanval loopt. Haar eindmelding mag de nieuwe aanval niet afbreken.
		if (TestTrue(TEXT("Een nieuwe aanval kan meteen starten"), Combat->TryAttack()))
		{
			Scene.TestWorld.Tick(12, FrameTime);
			TestEqual(TEXT("De nieuwe aanval loopt door na de eindmelding van de oude"), Combat->GetCombatState(), ERRCombatState::Attacking);
			TestNotNull(TEXT("Het warp target van de nieuwe aanval blijft staan"), Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName()));
		}
	}

	{
		// De Animation Blueprint start opnieuw midden in de aanval, zoals bij het wisselen van mesh of animatieset.
		FCombatTestScene Scene;
		if (!Scene.Setup(*this))
		{
			return false;
		}

		URRCombatComponent* Combat = Scene.Combat;
		if (!TestTrue(TEXT("De aanval start"), Combat->TryAttack()))
		{
			return false;
		}
		Scene.TestWorld.Tick(10, FrameTime);

		Scene.Player->GetMesh()->InitAnim(true);
		Scene.TestWorld.Tick(2, FrameTime);
		TestTrue(TEXT("Na een herstart van de animatie kan het personage weer aanvallen"), Combat->TryAttack());
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackGroundOnlyTest, "RobotRoguelite.Combat.Attack.GroundOnly", RRCombatTestFlags)
bool FRRAttackGroundOnlyTest::RunTest(const FString& Parameters)
{
	FCombatTestScene Scene;
	if (!Scene.Setup(*this))
	{
		return false;
	}

	ARRPlayerCharacter* Player = Scene.Player;
	URRCombatComponent* Combat = Scene.Combat;

	TestTrue(TEXT("Op de grond en vrij kan het personage springen"), Player->CanJump());

	// Tijdens een aanval springt het personage niet.
	if (!TestTrue(TEXT("De aanval start op de grond"), Combat->TryAttack()))
	{
		return false;
	}
	TestFalse(TEXT("Tijdens een aanval kan het personage niet springen"), Player->CanJump());
	TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());
	TestTrue(TEXT("Na de aanval kan het personage weer springen"), Player->CanJump());

	// In de lucht start geen aanval.
	Player->SetActorLocation(Player->GetActorLocation() + FVector(0.0, 0.0, 400.0));
	Scene.TestWorld.Tick(3, FrameTime);
	if (TestTrue(TEXT("Het personage valt"), Player->GetCharacterMovement()->IsFalling()))
	{
		TestFalse(TEXT("In de lucht start geen aanval"), Combat->TryAttack());
		TestEqual(TEXT("Het personage blijft vrij"), Combat->GetCombatState(), ERRCombatState::Free);
	}

	// Terug op de grond kan het weer.
	for (int32 Frame = 0; Frame < MaxAttackFrames && !Player->GetCharacterMovement()->IsMovingOnGround(); ++Frame)
	{
		Scene.TestWorld.Tick(1, FrameTime);
	}
	TestTrue(TEXT("Na de landing start de aanval weer"), Combat->TryAttack());

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackSkipsDefeatedTargetTest, "RobotRoguelite.Combat.Attack.SkipsDefeatedTarget", RRCombatTestFlags)
bool FRRAttackSkipsDefeatedTargetTest::RunTest(const FString& Parameters)
{
	FCombatTestScene Scene;
	if (!Scene.Setup(*this))
	{
		return false;
	}

	ARRTrainingDummy* FarDummy = Scene.SpawnAt(FVector2D(450.0, 0.0));
	ARRTrainingDummy* NearDummy = Scene.SpawnAt(FVector2D(250.0, 0.0));
	if (!TestNotNull(TEXT("De verste pop spawnt"), FarDummy) || !TestNotNull(TEXT("De dichtste pop spawnt"), NearDummy))
	{
		return false;
	}

	URRHealthComponent* NearHealth = NearDummy->GetHealthComponent();
	if (!TestNotNull(TEXT("De pop heeft levenspunten"), NearHealth))
	{
		return false;
	}
	// Zonder nederlaag zou de dichtste pop gekozen worden (zie Attack.PicksNearestTarget).
	TestTrue(TEXT("Een pop met levenspunten is een doelwit"), NearDummy->CanBeTargetedBy(*Scene.Player));
	NearHealth->ApplyHealthChange(Scene.Player, -NearHealth->GetMaxHealth());
	TestTrue(TEXT("De dichtste pop is verslagen"), NearHealth->IsDefeated());
	TestFalse(TEXT("Een verslagen pop is geen doelwit"), NearDummy->CanBeTargetedBy(*Scene.Player));

	if (TestTrue(TEXT("De aanval start"), Scene.Combat->TryAttack()))
	{
		TestTrue(TEXT("Een verslagen pop is geen doelwit meer"), Scene.Combat->GetCurrentTarget() == FarDummy);
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
