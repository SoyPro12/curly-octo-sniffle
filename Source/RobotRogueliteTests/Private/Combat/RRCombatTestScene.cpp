#include "RRCombatTestScene.h"

#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Character/RRPlayerCharacter.h"
#include "Combat/RRCombatComponent.h"
#include "Combat/RRCombatNotifies.h"
#include "Combat/RRCombatTargeting.h"
#include "Combat/RRHealthComponent.h"
#include "Combat/RRMoveset.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/AutomationTest.h"
#include "MotionWarpingComponent.h"
#include "UObject/Package.h"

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

		/** Tijdstip (s) in de montage waarop ze begint uit te faden. Daar loopt een aanval af. */
		float GetBlendOutStart(const UAnimMontage& Montage)
		{
			return Montage.GetPlayLength() - Montage.GetDefaultBlendOutTime();
		}

		/** Montage van een stap, of null als de stap niet bestaat. */
		UAnimMontage* GetStepMontage(const TArray<UAnimMontage*>& Montages, int32 Step)
		{
			return Montages.IsValidIndex(Step) ? Montages[Step] : nullptr;
		}

		/** Zet het personage Height cm hoger en laat het vallen. */
		void DropFrom(ARRPlayerCharacter& Player, double Height)
		{
			Player.SetActorLocation(Player.GetActorLocation() + FVector(0.0, 0.0, Height));
			Player.GetCharacterMovement()->SetMovementMode(MOVE_Falling);
		}

		/** Tijd (s) tot het vallende personage de vloer raakt, uit zijn hoogte boven RestZ en zijn valsnelheid. */
		double GetTimeToLanding(const ARRPlayerCharacter& Player, double RestZ)
		{
			const UCharacterMovementComponent* Movement = Player.GetCharacterMovement();
			const double Gravity = -Movement->GetGravityZ();
			const double Height = FMath::Max(Player.GetActorLocation().Z - RestZ, 0.0);
			const double DownSpeed = -Movement->Velocity.Z;
			return (-DownSpeed + FMath::Sqrt(DownSpeed * DownSpeed + 2.0 * Gravity * Height)) / Gravity;
		}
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

	bool FCombatTestScene::TickUntil(TFunctionRef<bool()> Condition, int32 MaxFrames)
	{
		for (int32 Frame = 0; Frame < MaxFrames && !Condition(); ++Frame)
		{
			TestWorld.Tick(1, FrameTime);
		}
		return Condition();
	}

	void FCombatTestScene::TickSeconds(float Seconds)
	{
		TestWorld.Tick(FMath::CeilToInt(Seconds / FrameTime), FrameTime);
	}

	UAnimMontage* FCombatTestScene::FindFirstAttackMontage() const
	{
		const URRMoveset* Moveset = Combat->GetMoveset();
		if (!Moveset || Moveset->ComboSteps.IsEmpty() || Moveset->ComboSteps[0].Attacks.IsEmpty())
		{
			return nullptr;
		}
		return Moveset->ComboSteps[0].Attacks[0].Montage;
	}

	UAnimMontage* FCombatTestScene::GetFirstAttackMontage(FAutomationTestBase& Test) const
	{
		UAnimMontage* Montage = FindFirstAttackMontage();
		Test.TestNotNull(TEXT("De moveset van het personage heeft een montage in de eerste aanval van stap 0"), Montage);
		return Montage;
	}

	UAnimMontage* FCombatTestScene::MakeAttackMontage()
	{
		const UAnimMontage* Source = FindFirstAttackMontage();
		if (!Source)
		{
			return nullptr;
		}

		const FName Name = MakeUniqueObjectName(GetTransientPackage(), UAnimMontage::StaticClass(), TEXT("RRTestAttackMontage"));
		UAnimMontage* Montage = DuplicateObject<UAnimMontage>(Source, GetTransientPackage(), Name);
		TestObjects.Emplace(Montage);

		// De echte montage kan al een combovenster hebben. De test kiest zelf waar het ligt.
		Montage->Notifies.RemoveAll([](const FAnimNotifyEvent& Event)
		{
			return Event.NotifyStateClass && Event.NotifyStateClass->IsA<URRAnimNotifyState_ComboWindow>();
		});
		Montage->RefreshCacheData();
		return Montage;
	}

	UAnimMontage* FCombatTestScene::MakeAttackMontage(float WindowStart, float WindowEnd, EMontageNotifyTickType::Type TickType)
	{
		UAnimMontage* Montage = MakeAttackMontage();
		if (!Montage)
		{
			return nullptr;
		}

		FAnimNotifyEvent& Event = Montage->Notifies.AddDefaulted_GetRef();
		Event.NotifyName = TEXT("RRComboWindow");
		Event.NotifyStateClass = NewObject<URRAnimNotifyState_ComboWindow>(Montage);
		Event.MontageTickType = TickType;
		Event.Link(Montage, WindowStart);
		Event.SetDuration(WindowEnd - WindowStart);
		Event.EndLink.Link(Montage, WindowEnd);
		Montage->RefreshCacheData();
		return Montage;
	}

	URRMoveset* FCombatTestScene::UseMoveset(const TArray<UAnimMontage*>& StepMontages)
	{
		URRMoveset* Moveset = NewObject<URRMoveset>(GetTransientPackage());
		TestObjects.Emplace(Moveset);
		for (UAnimMontage* Montage : StepMontages)
		{
			Moveset->ComboSteps.AddDefaulted_GetRef().Attacks.AddDefaulted_GetRef().Montage = Montage;
		}
		Combat->SetMoveset(Moveset);
		return Moveset;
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
		UAnimMontage* Montage = Scene.GetFirstAttackMontage(Test);
		if (!Montage)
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
		const UAnimMontage* Montage = Scene.GetFirstAttackMontage(Test);
		if (!Montage)
		{
			return false;
		}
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
			// Montage_Stop zonder montage stopt alles; de test stopt alleen de aanvalsmontage.
			UAnimMontage* Montage = Scene.GetFirstAttackMontage(Test);
			if (!Montage || !Test.TestTrue(TEXT("De aanval start"), Combat->TryAttack()))
			{
				return false;
			}
			Scene.TestWorld.Tick(10, FrameTime);

			Scene.GetAnimInstance()->Montage_Stop(0.1f, Montage);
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

	bool ComboChainsSteps(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		URRCombatComponent* Combat = Scene.Combat;
		const UAnimMontage* Source = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Source))
		{
			return false;
		}

		// Elke stap een eigen kopie, zodat de test ziet welke montage speelt. Het venster loopt tot de montage uitfaadt.
		const float WindowEnd = GetBlendOutStart(*Source);
		const float WindowStart = WindowEnd * 0.5f;
		const TArray<UAnimMontage*> Montages = {Scene.MakeAttackMontage(WindowStart, WindowEnd), Scene.MakeAttackMontage(WindowStart, WindowEnd), Scene.MakeAttackMontage(WindowStart, WindowEnd)};
		Scene.UseMoveset(Montages);
		const UAnimInstance* AnimInstance = Scene.GetAnimInstance();

		Test.TestEqual(TEXT("Voor de eerste aanval is er geen combostap"), Combat->GetComboStep(), static_cast<int32>(INDEX_NONE));
		Test.TestFalse(TEXT("Voor de eerste aanval is het combovenster dicht"), Combat->IsComboWindowOpen());

		// Vier drukken: stap 0, 1, 2 en daarna weer 0.
		for (int32 Press = 0; Press < 4; ++Press)
		{
			const int32 ExpectedStep = Press % Montages.Num();
			if (Press == 0)
			{
				if (!Test.TestTrue(TEXT("De eerste druk start de aanval"), Combat->RequestAttack()))
				{
					return false;
				}
				Test.TestFalse(TEXT("Voor het combovenster start geen volgende slag"), Combat->TryAttack());
			}
			else
			{
				const int32 PreviousStep = (Press - 1) % Montages.Num();
				if (!Test.TestTrue(*FString::Printf(TEXT("Het combovenster van stap %d opent"), PreviousStep), Scene.TickUntil([Combat] { return Combat->IsComboWindowOpen(); })))
				{
					return false;
				}
				if (!Test.TestTrue(*FString::Printf(TEXT("Druk %d in het combovenster start meteen de volgende slag"), Press + 1), Combat->RequestAttack()))
				{
					return false;
				}
				Test.TestFalse(*FString::Printf(TEXT("Na druk %d speelt de montage van stap %d niet meer"), Press + 1, PreviousStep), AnimInstance->Montage_IsActive(Montages[PreviousStep]));
			}

			Test.TestEqual(*FString::Printf(TEXT("Druk %d speelt stap %d"), Press + 1, ExpectedStep), Combat->GetComboStep(), ExpectedStep);
			Test.TestTrue(*FString::Printf(TEXT("Druk %d speelt de montage van stap %d"), Press + 1, ExpectedStep), AnimInstance->Montage_IsActive(Montages[ExpectedStep]));
			Test.TestEqual(*FString::Printf(TEXT("Na druk %d is het personage aan het aanvallen"), Press + 1), Combat->GetCombatState(), ERRCombatState::Attacking);
			Test.TestFalse(*FString::Printf(TEXT("Na druk %d is het venster van de nieuwe slag nog dicht"), Press + 1), Combat->IsComboWindowOpen());
		}

		Test.TestTrue(TEXT("De laatste aanval loopt af"), Scene.TickUntilFree());
		Test.TestFalse(TEXT("Na de aanval is het combovenster dicht"), Combat->IsComboWindowOpen());

		// Een combovenster met tick type Branching Point krijgt zijn montage-instantie langs een andere weg, en werkt ook.
		const TArray<UAnimMontage*> BranchingPointMontages = {
			Scene.MakeAttackMontage(WindowStart, WindowEnd, EMontageNotifyTickType::BranchingPoint),
			Scene.MakeAttackMontage(WindowStart, WindowEnd, EMontageNotifyTickType::BranchingPoint)};

		// Een moveset zonder stappen start niets.
		Scene.UseMoveset(TArray<UAnimMontage*>());
		Test.TestFalse(TEXT("Een lege moveset start geen aanval"), Combat->TryAttack());

		Scene.UseMoveset(BranchingPointMontages);
		if (!Test.TestTrue(TEXT("Een aanval met een combovenster als Branching Point start"), Combat->RequestAttack()))
		{
			return false;
		}
		if (Test.TestTrue(TEXT("Een combovenster als Branching Point opent"), Scene.TickUntil([Combat] { return Combat->IsComboWindowOpen(); })))
		{
			Test.TestTrue(TEXT("In een combovenster als Branching Point start de volgende slag"), Combat->RequestAttack());
			Test.TestEqual(TEXT("De volgende slag na een Branching Point-venster is stap 1"), Combat->GetComboStep(), 1);
		}
		Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());

		return true;
	}

	bool ComboBufferedPressWaitsForWindow(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		ARRTrainingDummy* Dummy = Scene.SpawnAt(FVector2D(300.0, 0.0));
		URRCombatComponent* Combat = Scene.Combat;
		const UAnimMontage* Source = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("De trainingspop spawnt"), Dummy) || !Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Source))
		{
			return false;
		}

		// De druk komt twee frames na de start. Het venster ligt zo vroeg dat ook het venster van de vervolgslag nog binnen
		// de buffertijd van die druk opent: zou de buffer bij gebruik niet leeg worden, dan startte daar nog een stap.
		const float BufferDuration = Combat->GetInputBufferDuration();
		const float WindowEnd = GetBlendOutStart(*Source);
		const float WindowStart = FMath::Min(WindowEnd * 0.5f, BufferDuration * 0.3f);
		if (!Test.TestTrue(TEXT("Het venster opent na de druk"), WindowStart > 4.f * FrameTime)
			|| !Test.TestTrue(TEXT("Beide vensters openen binnen de buffertijd van de druk"), 2.f * WindowStart + 4.f * FrameTime < BufferDuration))
		{
			return false;
		}

		UAnimMontage* FirstMontage = Scene.MakeAttackMontage(WindowStart, WindowEnd);
		UAnimMontage* SecondMontage = Scene.MakeAttackMontage(WindowStart, WindowEnd);
		Scene.UseMoveset({FirstMontage, SecondMontage});
		const UAnimInstance* AnimInstance = Scene.GetAnimInstance();

		if (!Test.TestTrue(TEXT("De eerste aanval start"), Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestTrue(TEXT("De eerste aanval kiest de pop"), Combat->GetCurrentTarget() == Dummy);

		Scene.TestWorld.Tick(2, FrameTime);
		Test.TestFalse(TEXT("Voor het combovenster start een druk niets"), Combat->RequestAttack());
		Test.TestFalse(TEXT("Een tweede druk voor het venster ook niet"), Combat->RequestAttack());
		Test.TestEqual(TEXT("De gebufferde druk start nog geen volgende stap"), Combat->GetComboStep(), 0);

		// De pop verhuist. De vervolgslag moet haar opnieuw kiezen en de warp opnieuw zetten.
		const FVector PlayerLocationAtPress = Scene.Player->GetActorLocation();
		const FVector NewDummyLocation(PlayerLocationAtPress.X, PlayerLocationAtPress.Y + 350.0, Dummy->GetActorLocation().Z);
		Dummy->SetActorLocation(NewDummyLocation);

		// Tik tot de volgende stap start, en onthoud tot waar de eerste montage kwam.
		float LastFirstPosition = 0.f;
		for (int32 Frame = 0; Frame < MaxAttackFrames && Combat->GetComboStep() == 0 && Combat->GetCombatState() == ERRCombatState::Attacking; ++Frame)
		{
			LastFirstPosition = AnimInstance->Montage_GetPosition(FirstMontage);
			Scene.TestWorld.Tick(1, FrameTime);
		}
		if (!Test.TestEqual(TEXT("De gebufferde druk start de volgende stap"), Combat->GetComboStep(), 1))
		{
			return false;
		}
		Test.TestTrue(TEXT("De volgende stap start niet voor het combovenster"), LastFirstPosition < WindowStart);
		Test.TestTrue(TEXT("De volgende stap start zodra het combovenster opent"), LastFirstPosition + 2.f * FrameTime >= WindowStart);
		Test.TestEqual(TEXT("Het personage is aan het aanvallen"), Combat->GetCombatState(), ERRCombatState::Attacking);
		Test.TestTrue(TEXT("De vervolgslag speelt de montage van stap 1"), AnimInstance->Montage_IsActive(SecondMontage));
		Test.TestTrue(TEXT("De vervolgslag kiest de pop"), Combat->GetCurrentTarget() == Dummy);

		const float StandOff = Combat->GetAttackStandOffDistance();
		const FMotionWarpingTarget* WarpTarget = Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName());
		if (Test.TestNotNull(TEXT("De vervolgslag heeft een warp target"), WarpTarget))
		{
			Test.TestEqual(TEXT("Het warp target ligt op de aanvalsafstand van de verhuisde pop"), FVector::Dist2D(WarpTarget->GetLocation(), NewDummyLocation), static_cast<double>(StandOff), 1.0);
		}

		// De druk is gebruikt: als het venster van de vervolgslag opent, start er niets meer, ook al is hij nog vers.
		// De test kijkt elke frame en naar de montage-instantie: een extra slag kan via stap 0 weer bij stap 1 uitkomen.
		const FAnimMontageInstance* SecondInstance = AnimInstance->GetActiveInstanceForMontage(SecondMontage);
		if (!Test.TestNotNull(TEXT("De vervolgslag heeft een montage-instantie"), SecondInstance))
		{
			return false;
		}
		const int32 SecondInstanceID = SecondInstance->GetInstanceID();
		bool bAnotherAttackStarted = false;
		bool bSecondWindowOpened = false;
		for (int32 Frame = 0; Frame < MaxAttackFrames && !bSecondWindowOpened; ++Frame)
		{
			Scene.TestWorld.Tick(1, FrameTime);
			bAnotherAttackStarted |= Combat->GetComboStep() != 1;
			bSecondWindowOpened = Combat->IsComboWindowOpen();
		}
		Scene.TestWorld.Tick(3, FrameTime);
		bAnotherAttackStarted |= Combat->GetComboStep() != 1;
		const FAnimMontageInstance* InstanceAfterWindow = AnimInstance->GetActiveInstanceForMontage(SecondMontage);
		Test.TestTrue(TEXT("Het combovenster van de vervolgslag opent"), bSecondWindowOpened);
		Test.TestFalse(TEXT("Twee drukken voor het venster geven één volgende stap"), bAnotherAttackStarted);
		Test.TestTrue(TEXT("De montage-instantie van de vervolgslag speelt door"), InstanceAfterWindow && InstanceAfterWindow->GetInstanceID() == SecondInstanceID);

		TArray<FMotionWarpingWindowData> WarpWindows;
		UMotionWarpingUtilities::GetMotionWarpingWindowsForWarpTargetFromAnimation(SecondMontage, Combat->GetAttackWarpTargetName(), WarpWindows);
		if (!Test.TestEqual(TEXT("De montage heeft een Motion Warping-venster voor het aanvalsdoelwit"), WarpWindows.Num(), 1))
		{
			return false;
		}
		const float WarpEndTime = WarpWindows[0].EndTime;

		float LastSecondPosition = 0.f;
		for (int32 Frame = 0; Frame < MaxAttackFrames && Combat->GetCombatState() == ERRCombatState::Attacking && LastSecondPosition < WarpEndTime; ++Frame)
		{
			Scene.TestWorld.Tick(1, FrameTime);
			LastSecondPosition = FMath::Max(LastSecondPosition, AnimInstance->Montage_GetPosition(SecondMontage));
		}
		Test.TestTrue(TEXT("De vervolgslag speelt tot voorbij het warp-venster"), LastSecondPosition >= WarpEndTime);

		const FVector WarpedLocation = Scene.Player->GetActorLocation();
		Test.TestEqual(TEXT("De vervolgslag warpt tot op de aanvalsafstand van de pop"), FVector::Dist2D(WarpedLocation, NewDummyLocation), static_cast<double>(StandOff), 3.0);
		const double ExpectedYaw = (NewDummyLocation - WarpedLocation).Rotation().Yaw;
		const double YawError = FMath::Abs(FRotator::NormalizeAxis(Scene.Player->GetActorRotation().Yaw - ExpectedYaw));
		Test.TestTrue(TEXT("Na de vervolgslag kijkt het personage naar de pop"), YawError < 5.0);

		Test.TestTrue(TEXT("De vervolgslag loopt af"), Scene.TickUntilFree());
		Test.TestEqual(TEXT("Na de vervolgslag start niets meer"), Combat->GetComboStep(), 1);

		return true;
	}

	bool ComboStalePressExpires(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		URRCombatComponent* Combat = Scene.Combat;
		const UAnimMontage* Source = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Source))
		{
			return false;
		}

		// Het venster opent pas als de druk van net na de start al te oud is.
		const float BufferDuration = Combat->GetInputBufferDuration();
		const float WindowEnd = GetBlendOutStart(*Source);
		const float WindowStart = BufferDuration + 0.15f;
		if (!Test.TestTrue(TEXT("De montage is lang genoeg om de druk te laten verlopen voor het venster opent"), WindowStart + 0.05f < WindowEnd))
		{
			return false;
		}

		UAnimMontage* FirstMontage = Scene.MakeAttackMontage(WindowStart, WindowEnd);
		Scene.UseMoveset({FirstMontage, Scene.MakeAttackMontage(WindowStart, WindowEnd)});

		if (!Test.TestTrue(TEXT("De aanval start"), Combat->RequestAttack()))
		{
			return false;
		}
		Scene.TestWorld.Tick(1, FrameTime);
		Test.TestFalse(TEXT("Een druk voor het venster wacht in de buffer"), Combat->RequestAttack());

		if (!Test.TestTrue(TEXT("Het combovenster opent"), Scene.TickUntil([Combat] { return Combat->IsComboWindowOpen(); })))
		{
			return false;
		}
		Test.TestEqual(TEXT("Een te oude druk start geen volgende stap"), Combat->GetComboStep(), 0);
		Test.TestTrue(TEXT("De eerste montage speelt door"), Scene.GetAnimInstance()->Montage_IsActive(FirstMontage));

		Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());
		Scene.TickSeconds(BufferDuration * 0.5f);
		Test.TestEqual(TEXT("Ook als de aanval afloopt, start de te oude druk niets"), Combat->GetCombatState(), ERRCombatState::Free);
		Test.TestEqual(TEXT("De combo staat nog op stap 0"), Combat->GetComboStep(), 0);

		return true;
	}

	bool ComboContinuesAfterAttackEnds(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		// Montages zonder combovenster: de volgende slag kan pas als de aanval afgelopen is.
		URRCombatComponent* Combat = Scene.Combat;
		UAnimMontage* FirstMontage = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), FirstMontage))
		{
			return false;
		}
		UAnimMontage* SecondMontage = Scene.MakeAttackMontage();
		Scene.UseMoveset({FirstMontage, SecondMontage, Scene.MakeAttackMontage()});
		const UAnimInstance* AnimInstance = Scene.GetAnimInstance();

		const float BufferDuration = Combat->GetInputBufferDuration();
		const float ResetDelay = Combat->GetComboResetDelay();
		const float AttackEnd = GetBlendOutStart(*FirstMontage);
		const float PressTime = AttackEnd - BufferDuration * 0.5f;
		if (!Test.TestTrue(TEXT("De druk valt binnen de aanval"), PressTime > FrameTime))
		{
			return false;
		}

		if (!Test.TestTrue(TEXT("De aanval start"), Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestFalse(TEXT("Zonder combovenster start de volgende slag niet tijdens de aanval"), Combat->TryAttack());

		// Een druk kort voor het einde wacht tot het personage vrij is.
		Scene.TickUntil([AnimInstance, FirstMontage, PressTime] { return AnimInstance->Montage_GetPosition(FirstMontage) >= PressTime; });
		Test.TestFalse(TEXT("Tijdens de aanval wacht de druk in de buffer"), Combat->RequestAttack());

		float LastFirstPosition = 0.f;
		for (int32 Frame = 0; Frame < MaxAttackFrames && Combat->GetComboStep() == 0; ++Frame)
		{
			LastFirstPosition = AnimInstance->Montage_GetPosition(FirstMontage);
			Scene.TestWorld.Tick(1, FrameTime);
		}
		if (!Test.TestEqual(TEXT("De gebufferde druk start de volgende stap"), Combat->GetComboStep(), 1))
		{
			return false;
		}
		Test.TestTrue(TEXT("De volgende stap start op het moment dat de aanval afloopt"), LastFirstPosition + 2.f * FrameTime >= AttackEnd);
		Test.TestEqual(TEXT("Het personage is meteen weer aan het aanvallen"), Combat->GetCombatState(), ERRCombatState::Attacking);
		Test.TestTrue(TEXT("De volgende stap speelt de montage van stap 1"), AnimInstance->Montage_IsActive(SecondMontage));

		// Binnen ComboResetDelay na het einde gaat de combo verder.
		Test.TestTrue(TEXT("Stap 1 loopt af"), Scene.TickUntilFree());
		Test.TestEqual(TEXT("Vlak na het einde staat de combo nog op de vorige stap"), Combat->GetComboStep(), 1);
		Scene.TickSeconds(ResetDelay * 0.5f);
		Test.TestTrue(TEXT("Binnen ComboResetDelay start de aanval meteen"), Combat->RequestAttack());
		Test.TestEqual(TEXT("Binnen ComboResetDelay gaat de combo verder"), Combat->GetComboStep(), 2);

		// Later begint de combo opnieuw.
		Test.TestTrue(TEXT("Stap 2 loopt af"), Scene.TickUntilFree());
		Scene.TickSeconds(ResetDelay + 0.1f);
		Test.TestEqual(TEXT("Na ComboResetDelay is de combo afgelopen"), Combat->GetComboStep(), static_cast<int32>(INDEX_NONE));
		Test.TestTrue(TEXT("Na ComboResetDelay start de aanval"), Combat->RequestAttack());
		Test.TestEqual(TEXT("Na ComboResetDelay begint de combo bij stap 0"), Combat->GetComboStep(), 0);

		return true;
	}

	bool ComboBufferedInAir(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		{
			// De druk komt kort voor de landing.
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return false;
			}

			ARRPlayerCharacter* Player = Scene.Player;
			URRCombatComponent* Combat = Scene.Combat;
			const UCharacterMovementComponent* Movement = Player->GetCharacterMovement();
			const double RestZ = Player->GetActorLocation().Z;
			const double BufferDuration = Combat->GetInputBufferDuration();

			DropFrom(*Player, 400.0);
			if (!Test.TestTrue(TEXT("Het personage valt"), Scene.TickUntil([Movement] { return Movement->IsFalling(); }, 10)))
			{
				return false;
			}
			if (!Test.TestTrue(TEXT("Het personage nadert de grond"), Scene.TickUntil([Player, RestZ, BufferDuration] { return GetTimeToLanding(*Player, RestZ) < BufferDuration * 0.5; })))
			{
				return false;
			}
			Test.TestTrue(TEXT("Het personage is nog in de lucht"), Movement->IsFalling());
			Test.TestFalse(TEXT("In de lucht wacht de druk in de buffer"), Combat->RequestAttack());
			Test.TestEqual(TEXT("In de lucht blijft het personage vrij"), Combat->GetCombatState(), ERRCombatState::Free);

			if (!Test.TestTrue(TEXT("Het personage landt"), Scene.TickUntil([Movement] { return Movement->IsMovingOnGround(); })))
			{
				return false;
			}
			Test.TestEqual(TEXT("De aanval start bij de landing"), Combat->GetCombatState(), ERRCombatState::Attacking);
			Test.TestEqual(TEXT("De aanval bij de landing is stap 0"), Combat->GetComboStep(), 0);
		}

		{
			// De druk komt meteen na de sprong: bij de landing is hij te oud.
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return false;
			}

			ARRPlayerCharacter* Player = Scene.Player;
			URRCombatComponent* Combat = Scene.Combat;
			const UCharacterMovementComponent* Movement = Player->GetCharacterMovement();
			const double RestZ = Player->GetActorLocation().Z;

			DropFrom(*Player, 400.0);
			if (!Test.TestTrue(TEXT("Het personage valt"), Scene.TickUntil([Movement] { return Movement->IsFalling(); }, 10)))
			{
				return false;
			}
			Test.TestTrue(TEXT("De val duurt langer dan de buffer"), GetTimeToLanding(*Player, RestZ) > Combat->GetInputBufferDuration() + 0.1);
			Test.TestFalse(TEXT("In de lucht wacht de druk in de buffer"), Combat->RequestAttack());

			if (!Test.TestTrue(TEXT("Het personage landt"), Scene.TickUntil([Movement] { return Movement->IsMovingOnGround(); })))
			{
				return false;
			}
			Test.TestEqual(TEXT("Een druk die bij de landing te oud is, start geen aanval"), Combat->GetCombatState(), ERRCombatState::Free);
			Scene.TestWorld.Tick(5, FrameTime);
			Test.TestEqual(TEXT("Ook daarna start de te oude druk niets"), Combat->GetCombatState(), ERRCombatState::Free);
		}

		return true;
	}

	bool ComboSameMontageTwice(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		URRCombatComponent* Combat = Scene.Combat;
		const UAnimMontage* Source = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Source))
		{
			return false;
		}

		ARRTrainingDummy* Dummy = Scene.SpawnAt(FVector2D(300.0, 0.0));
		if (!Test.TestNotNull(TEXT("De trainingspop spawnt"), Dummy))
		{
			return false;
		}

		const float WindowEnd = GetBlendOutStart(*Source);
		const float WindowStart = WindowEnd * 0.5f;
		UAnimMontage* Montage = Scene.MakeAttackMontage(WindowStart, WindowEnd);
		Scene.UseMoveset({Montage, Montage});
		const UAnimInstance* AnimInstance = Scene.GetAnimInstance();

		TArray<FMotionWarpingWindowData> WarpWindows;
		UMotionWarpingUtilities::GetMotionWarpingWindowsForWarpTargetFromAnimation(Montage, Combat->GetAttackWarpTargetName(), WarpWindows);
		if (!Test.TestEqual(TEXT("De montage heeft een Motion Warping-venster voor het aanvalsdoelwit"), WarpWindows.Num(), 1))
		{
			return false;
		}
		const float WarpEndTime = WarpWindows[0].EndTime;
		Test.AddInfo(FString::Printf(TEXT("Warp-venster %.3f tot %.3f s, combovenster %.3f tot %.3f s."), WarpWindows[0].StartTime, WarpEndTime, WindowStart, WindowEnd));

		if (!Test.TestTrue(TEXT("Stap 0 start"), Combat->RequestAttack()) || !Test.TestTrue(TEXT("Het combovenster van stap 0 opent"), Scene.TickUntil([Combat] { return Combat->IsComboWindowOpen(); })))
		{
			return false;
		}
		const FAnimMontageInstance* FirstInstance = AnimInstance->GetActiveInstanceForMontage(Montage);
		if (!Test.TestNotNull(TEXT("Stap 0 heeft een montage-instantie"), FirstInstance))
		{
			return false;
		}
		const int32 FirstInstanceID = FirstInstance->GetInstanceID();

		if (!Test.TestTrue(TEXT("In het venster start stap 1"), Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestEqual(TEXT("Het is stap 1"), Combat->GetComboStep(), 1);
		Test.TestTrue(TEXT("Dezelfde montage speelt"), AnimInstance->Montage_IsActive(Montage));
		Test.TestTrue(TEXT("De montage begint opnieuw"), AnimInstance->Montage_GetPosition(Montage) < 2.f * FrameTime);
		Test.TestFalse(TEXT("Het venster van de eerste keer telt niet meer"), Combat->IsComboWindowOpen());

		// Een venster dat de eerste instantie nog meldt, telt niet voor de tweede.
		Combat->OpenComboWindow(FirstInstanceID);
		Test.TestFalse(TEXT("Het venster van de eerste instantie opent het venster van stap 1 niet"), Combat->IsComboWindowOpen());

		// De tweede slag eindigt op de aanvalsafstand van de pop, net als de eerste.
		double DistanceAtWarpEnd = -1.0;
		const auto MeasureAtWarpEnd = [&]()
		{
			if (DistanceAtWarpEnd < 0.0 && AnimInstance->Montage_GetPosition(Montage) >= WarpEndTime)
			{
				DistanceAtWarpEnd = FVector::Dist2D(Scene.Player->GetActorLocation(), Dummy->GetCombatTargetLocation());
			}
		};

		// Tot de tweede keer haar eigen venster bereikt, mag de eerste keer het venster niet openen en de aanval niet afsluiten.
		bool bWindowOpenedEarly = false;
		bool bAttackEndedEarly = false;
		for (int32 Frame = 0; Frame < MaxAttackFrames && AnimInstance->Montage_GetPosition(Montage) + FrameTime < WindowStart; ++Frame)
		{
			Scene.TestWorld.Tick(1, FrameTime);
			MeasureAtWarpEnd();
			bWindowOpenedEarly |= Combat->IsComboWindowOpen() && AnimInstance->Montage_GetPosition(Montage) < WindowStart;
			bAttackEndedEarly |= Combat->GetCombatState() != ERRCombatState::Attacking;
		}
		Test.TestFalse(TEXT("De eerste keer opent het venster van de tweede keer niet"), bWindowOpenedEarly);
		Test.TestFalse(TEXT("De meldingen van de eerste keer sluiten de tweede keer niet af"), bAttackEndedEarly);

		if (!Test.TestTrue(TEXT("Het venster van de tweede keer opent"), Scene.TickUntil([Combat] { return Combat->IsComboWindowOpen(); })))
		{
			return false;
		}
		MeasureAtWarpEnd();
		Test.TestTrue(TEXT("Het venster van de tweede keer opent op haar eigen tijdstip"), AnimInstance->Montage_GetPosition(Montage) >= WindowStart - FrameTime);
		Combat->CloseComboWindow(FirstInstanceID);
		Test.TestTrue(TEXT("Het einde van een venster van de eerste instantie sluit het venster van stap 1 niet"), Combat->IsComboWindowOpen());

		// Ligt het einde van het warp-venster na het combovenster, dan tikt de test door tot daar.
		for (int32 Frame = 0; Frame < MaxAttackFrames && DistanceAtWarpEnd < 0.0 && Combat->GetCombatState() == ERRCombatState::Attacking; ++Frame)
		{
			Scene.TestWorld.Tick(1, FrameTime);
			MeasureAtWarpEnd();
		}
		if (Test.TestTrue(TEXT("De tweede slag speelt tot voorbij het warp-venster"), DistanceAtWarpEnd >= 0.0))
		{
			Test.TestEqual(TEXT("De tweede slag met dezelfde montage eindigt op de aanvalsafstand van de pop"), DistanceAtWarpEnd, static_cast<double>(Combat->GetAttackStandOffDistance()), 3.0);
		}

		if (Combat->IsComboWindowOpen())
		{
			Test.TestTrue(TEXT("In het venster van de tweede keer start de volgende slag"), Combat->RequestAttack());
			Test.TestEqual(TEXT("Na de laatste stap begint de reeks opnieuw"), Combat->GetComboStep(), 0);
		}
		Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());

		return true;
	}

	bool ComboInterruptionClosesWindowAndBuffer(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		URRCombatComponent* Combat = Scene.Combat;
		const UAnimMontage* Source = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Source))
		{
			return false;
		}

		const float WindowEnd = GetBlendOutStart(*Source);
		const float WindowStart = WindowEnd * 0.5f;
		const TArray<UAnimMontage*> Montages = {Scene.MakeAttackMontage(WindowStart, WindowEnd), Scene.MakeAttackMontage(WindowStart, WindowEnd)};
		Scene.UseMoveset(Montages);
		UAnimInstance* AnimInstance = Scene.GetAnimInstance();

		// Een druk wacht in de buffer, en de aanval wordt onderbroken, zoals een treffer later zal doen.
		if (!Test.TestTrue(TEXT("De aanval start"), Combat->RequestAttack()))
		{
			return false;
		}
		Scene.TestWorld.Tick(2, FrameTime);
		Test.TestFalse(TEXT("Een druk voor het venster wacht in de buffer"), Combat->RequestAttack());
		// Montage_Stop zonder montage stopt alles; de test stopt alleen de montage van de lopende stap.
		UAnimMontage* FirstMontage = GetStepMontage(Montages, Combat->GetComboStep());
		if (!Test.TestNotNull(TEXT("De lopende stap speelt een montage uit de moveset"), FirstMontage))
		{
			return false;
		}
		AnimInstance->Montage_Stop(0.1f, FirstMontage);
		Test.TestEqual(TEXT("Na een onderbreking is het personage meteen vrij"), Combat->GetCombatState(), ERRCombatState::Free);

		// Een landing is een moment waarop de buffer bekeken wordt. De druk is nog vers; alleen een lege buffer start niets.
		UCharacterMovementComponent* Movement = Scene.Player->GetCharacterMovement();
		Movement->SetMovementMode(MOVE_Falling);
		Movement->SetMovementMode(MOVE_Walking);
		Test.TestTrue(TEXT("Het personage staat weer op de grond"), Movement->IsMovingOnGround());
		Test.TestEqual(TEXT("Na een onderbreking start een landing geen aanval uit de buffer"), Combat->GetCombatState(), ERRCombatState::Free);
		Scene.TickSeconds(Combat->GetInputBufferDuration() * 0.5f);
		Test.TestEqual(TEXT("Een onderbreking maakt de buffer leeg: de oude druk start geen aanval"), Combat->GetCombatState(), ERRCombatState::Free);

		// Het combovenster staat open, en de aanval wordt onderbroken.
		if (!Test.TestTrue(TEXT("Een nieuwe aanval start"), Combat->RequestAttack()) || !Test.TestTrue(TEXT("Het combovenster opent"), Scene.TickUntil([Combat] { return Combat->IsComboWindowOpen(); })))
		{
			return false;
		}
		UAnimMontage* InterruptedMontage = GetStepMontage(Montages, Combat->GetComboStep());
		if (!Test.TestNotNull(TEXT("De lopende stap speelt een montage uit de moveset"), InterruptedMontage))
		{
			return false;
		}
		AnimInstance->Montage_Stop(0.1f, InterruptedMontage);
		Test.TestFalse(TEXT("Een onderbreking sluit het combovenster"), Combat->IsComboWindowOpen());
		Test.TestEqual(TEXT("Na een onderbreking in het venster is het personage vrij"), Combat->GetCombatState(), ERRCombatState::Free);

		// De onderbroken montage faadt nog uit terwijl de volgende aanval loopt. Ze opent of sluit niets meer.
		if (!Test.TestTrue(TEXT("Na de onderbreking start een aanval"), Combat->RequestAttack()))
		{
			return false;
		}
		const UAnimMontage* NextMontage = GetStepMontage(Montages, Combat->GetComboStep());
		if (!Test.TestNotNull(TEXT("De nieuwe aanval speelt een montage uit de moveset"), NextMontage))
		{
			return false;
		}
		bool bWindowOpenedEarly = false;
		bool bAttackEndedEarly = false;
		for (int32 Frame = 0; Frame < MaxAttackFrames && AnimInstance->Montage_GetPosition(NextMontage) + FrameTime < WindowStart; ++Frame)
		{
			Scene.TestWorld.Tick(1, FrameTime);
			bWindowOpenedEarly |= Combat->IsComboWindowOpen();
			bAttackEndedEarly |= Combat->GetCombatState() != ERRCombatState::Attacking;
		}
		Test.TestFalse(TEXT("Voor haar eigen venster is het combovenster van de nieuwe aanval dicht"), bWindowOpenedEarly);
		Test.TestFalse(TEXT("De onderbroken montage sluit de nieuwe aanval niet af"), bAttackEndedEarly);

		return true;
	}
}

#endif // WITH_DEV_AUTOMATION_TESTS
