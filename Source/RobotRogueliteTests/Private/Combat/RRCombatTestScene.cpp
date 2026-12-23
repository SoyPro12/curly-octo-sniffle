#include "RRCombatTestScene.h"

#include "AI/RREnemyBrainComponent.h"
#include "AI/RREnemyBrainTestListener.h"
#include "AIController.h"
#include "AnimNotifyState_MotionWarping.h"
#include "Animation/AnimCurveTypes.h"
#include "Animation/AnimData/IAnimationDataController.h"
#include "Animation/AnimData/IAnimationDataModel.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "Character/RREnemyCharacter.h"
#include "Character/RRPlayerCharacter.h"
#include "Combat/RRAttackTokenSubsystem.h"
#include "Combat/RRCombatComponent.h"
#include "Combat/RRCombatNotifies.h"
#include "Combat/RRCombatTargeting.h"
#include "Combat/RRCombatTeams.h"
#include "Combat/RRCombatTestListener.h"
#include "Combat/RRHealthComponent.h"
#include "Combat/RRHealthTestListener.h"
#include "Combat/RRTestCombatTarget.h"
#include "Combat/RRMoveset.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "EnhancedInputComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/CollisionProfile.h"
#include "Blueprint/UserWidget.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "Misc/AutomationTest.h"
#include "MotionWarpingComponent.h"
#include "RootMotionModifier.h"
#include "UObject/Package.h"
#include "UObject/UnrealType.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace RRCombatTest
{
	const TCHAR* const PlayerCharacterClassPath = TEXT("/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter.BP_ThirdPersonCharacter_C");
	const TCHAR* const UAFCharacterClassPath = TEXT("/Game/UAFProef/BP_UAFProefCharacter.BP_UAFProefCharacter_C");
	const TCHAR* const UAFComparisonCharacterClassPath = TEXT("/Game/UAFProef/BP_UAFProefVergelijk.BP_UAFProefVergelijk_C");
	const TCHAR* const TrainingDummyClassPath = TEXT("/Game/Combat/Blueprints/BP_TrainingDummy.BP_TrainingDummy_C");
	const TCHAR* const EnemyClassPath = TEXT("/Game/Combat/Blueprints/BP_Enemy_Basic.BP_Enemy_Basic_C");
	const FName DisableFootIKCurveName(TEXT("DisableFootIK"));

	namespace
	{
		/** True voor een draai-aanval: een aanval die alleen past bij een doelwit onder een hoek of aan een kant. */
		bool HasDirectionCondition(const FRRAttackDefinition& Attack)
		{
			const FRRAttackConditions& Conditions = Attack.Conditions;
			return Conditions.MinTargetAngle > 0.f || Conditions.MaxTargetAngle > 0.f || Conditions.TargetSide != ERRTargetSide::Any;
		}

		/** De aanvallen van stap Step zonder hoek- of kantvoorwaarde, in volgorde. */
		TArray<const FRRAttackDefinition*> GetStraightAttacks(const URRMoveset& Moveset, int32 Step)
		{
			TArray<const FRRAttackDefinition*> Attacks;
			if (Moveset.ComboSteps.IsValidIndex(Step))
			{
				for (const FRRAttackDefinition& Attack : Moveset.ComboSteps[Step].Attacks)
				{
					if (!HasDirectionCondition(Attack))
					{
						Attacks.Add(&Attack);
					}
				}
			}
			return Attacks;
		}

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

		/** De eerste aanval van stap Step zonder hoek- of kantvoorwaarde (dus geen draai-aanval), of null. */
		const FRRAttackDefinition* GetStepAttack(const URRMoveset* Moveset, int32 Step)
		{
			if (!Moveset || !Moveset->ComboSteps.IsValidIndex(Step))
			{
				return nullptr;
			}
			for (const FRRAttackDefinition& Attack : Moveset->ComboSteps[Step].Attacks)
			{
				if (!HasDirectionCondition(Attack))
				{
					return &Attack;
				}
			}
			return nullptr;
		}

		/** De aanval van stap Step waarvan de montage nu speelt, of null. */
		const FRRAttackDefinition* FindPlayingAttack(const UAnimInstance& AnimInstance, const URRMoveset& Moveset, int32 Step)
		{
			if (!Moveset.ComboSteps.IsValidIndex(Step))
			{
				return nullptr;
			}
			for (const FRRAttackDefinition& Attack : Moveset.ComboSteps[Step].Attacks)
			{
				if (Attack.Montage && AnimInstance.Montage_IsActive(Attack.Montage))
				{
					return &Attack;
				}
			}
			return nullptr;
		}

		/** De aanvalsafstand (cm) waarop Attack eindigt: haar eigen StandOffDistance, of anders die van het component. */
		double GetStandOff(const URRCombatComponent& Combat, const FRRAttackDefinition& Attack)
		{
			return Attack.StandOffDistance > 0.f ? Attack.StandOffDistance : Combat.GetAttackStandOffDistance();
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
		// Een draai-aanval draait de root zelf; de tests met een eigen montage verwachten een slag recht vooruit.
		const FRRAttackDefinition* Attack = GetStepAttack(Combat->GetMoveset(), 0);
		return Attack ? Attack->Montage.Get() : nullptr;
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
		// De kopie neemt RF_Standalone van het asset over en bleef anders in een open editor achter. TestObjects houdt ze
		// vast zolang de scène bestaat.
		Montage->ClearFlags(RF_Public | RF_Standalone);
		TestObjects.Emplace(Montage);

		// De echte montage kan al een combo- of raakvenster hebben. De test kiest zelf waar ze liggen.
		Montage->Notifies.RemoveAll([](const FAnimNotifyEvent& Event) {
			return Event.NotifyStateClass && (Event.NotifyStateClass->IsA<URRAnimNotifyState_ComboWindow>() || Event.NotifyStateClass->IsA<URRAnimNotifyState_HitWindow>());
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

	void FCombatTestScene::AddHitWindow(UAnimMontage& Montage, float WindowStart, float WindowEnd, FName SocketName, float Radius, EMontageNotifyTickType::Type TickType)
	{
		URRAnimNotifyState_HitWindow* HitWindow = NewObject<URRAnimNotifyState_HitWindow>(&Montage);
		HitWindow->SocketName = SocketName;
		HitWindow->Radius = Radius;

		FAnimNotifyEvent& Event = Montage.Notifies.AddDefaulted_GetRef();
		Event.NotifyName = TEXT("RRHitWindow");
		Event.NotifyStateClass = HitWindow;
		Event.MontageTickType = TickType;
		Event.Link(&Montage, WindowStart);
		Event.SetDuration(WindowEnd - WindowStart);
		Event.EndLink.Link(&Montage, WindowEnd);
		Montage.RefreshCacheData();
	}

	URRMoveset* FCombatTestScene::UseMoveset(const TArray<UAnimMontage*>& StepMontages)
	{
		TArray<float> Damages;
		Damages.Init(FRRAttackDefinition().Damage, StepMontages.Num());
		return UseMoveset(StepMontages, Damages);
	}

	URRMoveset* FCombatTestScene::UseMoveset(const TArray<UAnimMontage*>& StepMontages, const TArray<float>& Damages)
	{
		URRMoveset* Moveset = MakeMoveset(StepMontages, Damages);
		Combat->SetMoveset(Moveset);
		return Moveset;
	}

	URRMoveset* FCombatTestScene::MakeMoveset(const TArray<UAnimMontage*>& StepMontages, const TArray<float>& Damages)
	{
		check(StepMontages.Num() == Damages.Num());
		URRMoveset* Moveset = NewObject<URRMoveset>(GetTransientPackage());
		TestObjects.Emplace(Moveset);
		for (int32 Step = 0; Step < StepMontages.Num(); ++Step)
		{
			FRRAttackDefinition& Attack = Moveset->ComboSteps.AddDefaulted_GetRef().Attacks.AddDefaulted_GetRef();
			Attack.Montage = StepMontages[Step];
			Attack.Damage = Damages[Step];
		}
		return Moveset;
	}

	ARRTrainingDummy* FCombatTestScene::SpawnTrainingDummyAt(FAutomationTestBase& Test, const FVector2D& Location2D, double Yaw)
	{
		UClass* DummyClass = LoadClass<ARRTrainingDummy>(nullptr, TrainingDummyClassPath);
		if (!Test.TestNotNull(TEXT("De Blueprint van de trainingspop laadt"), DummyClass))
		{
			return nullptr;
		}
		ARRTrainingDummy* Dummy = TestWorld.SpawnActor<ARRTrainingDummy>(DummyClass, FVector(Location2D.X, Location2D.Y, GetPlayerHeight()), FRotator(0.0, Yaw, 0.0));
		Test.TestNotNull(TEXT("De trainingspop spawnt"), Dummy);
		return Dummy;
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
		const FVector StartLocation = Scene.Player->GetActorLocation();
		const FRotator StartRotation = Scene.Player->GetActorRotation();
		const FVector DummyLocation = Dummy->GetCombatTargetLocation();

		if (!Test.TestTrue(TEXT("De aanval start"), Combat->TryAttack()))
		{
			return false;
		}

		// De moveset kiest de aanval uit de afstand tot de pop; die aanval bepaalt de montage en de aanvalsafstand.
		const FRRAttackDefinition* Attack = Combat->GetMoveset() ? FindPlayingAttack(*Scene.GetAnimInstance(), *Combat->GetMoveset(), 0) : nullptr;
		if (!Test.TestNotNull(TEXT("Er speelt een aanval van stap 0"), Attack))
		{
			return false;
		}
		const UAnimMontage* Montage = Attack->Montage;
		const float StandOff = static_cast<float>(GetStandOff(*Combat, *Attack));
		Test.AddInfo(FString::Printf(TEXT("De pop staat op %.1f cm; de aanval is %s met aanvalsafstand %.0f cm."), FVector::Dist2D(StartLocation, DummyLocation), *Montage->GetName(), StandOff));
		const FRRWarpPoint ExpectedWarpPoint = RRCombatTargeting::ComputeWarpPoint(StartLocation, StartRotation, DummyLocation, StandOff);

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

		// De capsules van de speler (35 cm) en de pop (42 cm) raken elkaar op 77 cm. Een krappe tolerantie sluit uit dat de warp tegen de pop is vastgelopen.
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

		// Zonder doelwit kiest de moveset de algemene aanval van stap 0 (de laatste), niet een aanval met een afstandsvoorwaarde.
		const FRRAttackDefinition* Attack = Combat->GetMoveset() ? FindPlayingAttack(*Scene.GetAnimInstance(), *Combat->GetMoveset(), 0) : nullptr;
		if (!Test.TestNotNull(TEXT("Er speelt een aanval van stap 0"), Attack))
		{
			return false;
		}
		const UAnimMontage* Montage = Attack->Montage;
		Test.TestTrue(TEXT("Zonder doelwit speelt de laatste aanval van stap 0"), Attack == &Combat->GetMoveset()->ComboSteps[0].Attacks.Last());

		Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());

		// Zonder warp legt het personage precies de afstand af die de animatie zelf meebrengt, in zijn eigen kijkrichting.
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
			// Met de echte moveset is de nieuwe aanval de volgende stap van de combo, met een andere montage. Dezelfde montage
			// die opnieuw start terwijl de vorige instantie uitfaadt, bewaakt ComboSameMontageTwice.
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
		Test.TestTrue(TEXT("De volgende stap start zodra het combovenster opent"), LastFirstPosition < WindowStart);
		Test.TestTrue(TEXT("De volgende stap start niet voor het combovenster"), LastFirstPosition + 2.f * FrameTime >= WindowStart);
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
		const auto MeasureAtWarpEnd = [&]() {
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

	bool MovesetMissingStartsNothing(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		URRCombatComponent* Combat = Scene.Combat;
		URRMoveset* RealMoveset = Combat->GetMoveset();
		if (!Test.TestNotNull(TEXT("Het personage heeft een moveset"), RealMoveset))
		{
			return false;
		}

		// SetMoveset(nullptr): sinds de terugval op AttackMontage weg is, blijft er dan niets over om te spelen.
		Combat->SetMoveset(nullptr);
		Test.TestNull(TEXT("Na SetMoveset(nullptr) heeft het personage geen moveset"), Combat->GetMoveset());
		Test.TestFalse(TEXT("Zonder moveset start TryAttack geen aanval"), Combat->TryAttack());
		Test.TestFalse(TEXT("Zonder moveset start RequestAttack geen aanval"), Combat->RequestAttack());
		Scene.TestWorld.Tick(5, FrameTime);
		Test.TestEqual(TEXT("Zonder moveset blijft het personage vrij"), Combat->GetCombatState(), ERRCombatState::Free);

		// Een stap met een aanval zonder montage, en een stap zonder aanvallen.
		URRMoveset* WithoutMontage = NewObject<URRMoveset>(GetTransientPackage());
		Scene.TestObjects.Emplace(WithoutMontage);
		WithoutMontage->ComboSteps.AddDefaulted_GetRef().Attacks.AddDefaulted();
		Combat->SetMoveset(WithoutMontage);
		Test.TestFalse(TEXT("Een stap met een aanval zonder montage start geen aanval"), Combat->TryAttack());

		URRMoveset* WithoutAttacks = NewObject<URRMoveset>(GetTransientPackage());
		Scene.TestObjects.Emplace(WithoutAttacks);
		WithoutAttacks->ComboSteps.AddDefaulted();
		Combat->SetMoveset(WithoutAttacks);
		Test.TestFalse(TEXT("Een stap zonder aanvallen start geen aanval"), Combat->TryAttack());
		Test.TestEqual(TEXT("Zonder speelbare aanval blijft het personage vrij"), Combat->GetCombatState(), ERRCombatState::Free);

		// Tegenproef: met de echte moveset start de aanval wel. De weigeringen hierboven komen dus van de moveset.
		Combat->SetMoveset(RealMoveset);
		Test.TestTrue(TEXT("Met de echte moveset start de aanval weer"), Combat->TryAttack());
		Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());

		URRMoveset* WithoutSteps = NewObject<URRMoveset>(GetTransientPackage());
		Scene.TestObjects.Emplace(WithoutSteps);

		// De waarschuwing bij BeginPlay. ARRPlayerCharacter is abstract, dus de test spawnt de Blueprint van het personage
		// uitgesteld en zet de moveset voor BeginPlay. Elk personage meldt zijn probleem precies één keer.
		const auto SpawnWithMoveset = [&Test, &Scene](URRMoveset* Moveset, double Y) {
			const FTransform Transform(Scene.Player->GetActorLocation() + FVector(0.0, Y, 0.0));
			ARRPlayerCharacter* Other = Scene.TestWorld.GetWorld().SpawnActorDeferred<ARRPlayerCharacter>(Scene.Player->GetClass(), Transform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
			if (Test.TestNotNull(TEXT("Een tweede personage spawnt"), Other))
			{
				Other->GetCombat()->SetMoveset(Moveset);
				Other->FinishSpawning(Transform);
			}
		};
		Test.AddExpectedMessage(TEXT("heeft geen moveset: aanvallen kunnen niet starten."), ELogVerbosity::Warning, EAutomationExpectedMessageFlags::Contains, 1, false);
		SpawnWithMoveset(nullptr, 400.0);
		Test.AddExpectedMessage(TEXT("heeft een moveset zonder stappen"), ELogVerbosity::Warning, EAutomationExpectedMessageFlags::Contains, 1, false);
		SpawnWithMoveset(WithoutSteps, 800.0);
		Test.AddExpectedMessage(TEXT("Aanval 0 van stap 0 heeft geen montage. Daar start geen aanval."), ELogVerbosity::Warning, EAutomationExpectedMessageFlags::Contains, 1, false);
		SpawnWithMoveset(WithoutMontage, 1200.0);
		Test.AddExpectedMessage(TEXT("Stap 0 heeft geen aanvallen. Daar start geen aanval."), ELogVerbosity::Warning, EAutomationExpectedMessageFlags::Contains, 1, false);
		SpawnWithMoveset(WithoutAttacks, 1600.0);

		return true;
	}

	bool AttackChoiceByTargetDistance(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		URRCombatComponent* Combat = Scene.Combat;
		UAnimMontage* CloseMontage = Scene.MakeAttackMontage();
		UAnimMontage* GeneralMontage = Scene.MakeAttackMontage();
		ARRTrainingDummy* Dummy = Scene.SpawnAt(FVector2D(150.0, 0.0));
		if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), CloseMontage) || !Test.TestNotNull(TEXT("De pop spawnt"), Dummy))
		{
			return false;
		}

		// Eén stap met twee aanvallen: eerst die voor dichtbij, met een bovengrens op de afstand, daaronder de algemene.
		constexpr float CloseRange = 250.f;
		URRMoveset* Moveset = NewObject<URRMoveset>(GetTransientPackage());
		Scene.TestObjects.Emplace(Moveset);
		FRRComboStep& Step = Moveset->ComboSteps.AddDefaulted_GetRef();
		FRRAttackDefinition& CloseAttack = Step.Attacks.AddDefaulted_GetRef();
		CloseAttack.Montage = CloseMontage;
		CloseAttack.Conditions.MaxTargetDistance = CloseRange;
		Step.Attacks.AddDefaulted_GetRef().Montage = GeneralMontage;
		Combat->SetMoveset(Moveset);
		const UAnimInstance* AnimInstance = Scene.GetAnimInstance();

		// Speelt één aanval met de pop op Distance cm voor het personage en kijkt welke montage speelt.
		const auto CheckChoice = [&](const TCHAR* Situation, double Distance, bool bExpectTarget, const UAnimMontage* Expected, const UAnimMontage* Other) {
			const FVector PlayerLocation = Scene.Player->GetActorLocation();
			Dummy->SetActorLocation(FVector(PlayerLocation.X + Distance, PlayerLocation.Y, Dummy->GetActorLocation().Z));
			if (!Test.TestTrue(*FString::Printf(TEXT("De aanval start (%s)"), Situation), Combat->TryAttack()))
			{
				return;
			}
			Test.TestTrue(*FString::Printf(TEXT("De pop is %s (%s)"), bExpectTarget ? TEXT("het doelwit") : TEXT("geen doelwit"), Situation), (Combat->GetCurrentTarget() == Dummy) == bExpectTarget);
			Test.TestTrue(*FString::Printf(TEXT("%s: de juiste aanval speelt"), Situation), AnimInstance->Montage_IsActive(Expected));
			Test.TestFalse(*FString::Printf(TEXT("%s: de andere aanval speelt niet"), Situation), AnimInstance->Montage_IsActive(Other));
			Test.TestTrue(*FString::Printf(TEXT("De aanval loopt af (%s)"), Situation), Scene.TickUntilFree());
			Scene.TickSeconds(0.5f);
		};

		// De afstanden liggen zo dat een afstand tot het warp-punt (90 cm minder) of tot de rand van de capsule een andere
		// keuze zou geven dan de afstand tot de pop zelf.
		CheckChoice(TEXT("pop dichtbij"), CloseRange - 100.0, true, CloseMontage, GeneralMontage);
		CheckChoice(TEXT("pop verder dan de bovengrens"), CloseRange + 50.0, true, GeneralMontage, CloseMontage);
		CheckChoice(TEXT("geen doelwit"), Combat->GetMaxWarpDistance() + 300.0, false, GeneralMontage, CloseMontage);

		return true;
	}

	namespace
	{
		/** Zet het personage terug op de oorsprong, kijkend langs +X en stil. */
		void ResetPlayer(FCombatTestScene& Scene, double Height)
		{
			Scene.Player->SetActorLocationAndRotation(FVector(0.0, 0.0, Height), FRotator::ZeroRotator, false, nullptr, ETeleportType::TeleportPhysics);
			Scene.Player->GetCharacterMovement()->StopMovementImmediately();
		}

		/** Zet de stick in Direction (wereld, horizontaal), zoals ARRPlayerCharacter::DoMove dat doet. */
		void PushStick(FCombatTestScene& Scene, const FVector& Direction)
		{
			Scene.Player->AddMovementInput(Direction, 1.f);
		}

		/** Een muur die het zicht blokkeert (BlockAll, dus ook ECC_Visibility), met het midden op Center. */
		AActor* SpawnWall(FCombatTestScene& Scene, const FVector& Center, const FVector& HalfExtent)
		{
			AActor* Wall = Scene.TestWorld.SpawnActor<AActor>(AActor::StaticClass(), Center);
			if (!Wall)
			{
				return nullptr;
			}
			UBoxComponent* Box = NewObject<UBoxComponent>(Wall, TEXT("WallBox"));
			Box->SetBoxExtent(HalfExtent);
			Box->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
			Wall->SetRootComponent(Box);
			Box->RegisterComponent();
			Box->SetWorldLocation(Center);
			return Wall;
		}

		/** Tikt tot het warp-venster van Montage voorbij is of de aanval of counter afloopt. @return true als de montage tot voorbij het venster speelde. */
		bool TickPastWarpWindow(FCombatTestScene& Scene, FAutomationTestBase& Test, const UAnimMontage* Montage)
		{
			TArray<FMotionWarpingWindowData> WarpWindows;
			UMotionWarpingUtilities::GetMotionWarpingWindowsForWarpTargetFromAnimation(Montage, Scene.Combat->GetAttackWarpTargetName(), WarpWindows);
			if (!Test.TestEqual(TEXT("De montage heeft een Motion Warping-venster voor het aanvalsdoelwit"), WarpWindows.Num(), 1))
			{
				return false;
			}
			const float WarpEndTime = WarpWindows[0].EndTime;
			const UAnimInstance* AnimInstance = Scene.GetAnimInstance();
			float LastPosition = 0.f;
			for (int32 Frame = 0; Frame < MaxAttackFrames && Scene.Combat->GetCombatState() != ERRCombatState::Free && LastPosition < WarpEndTime; ++Frame)
			{
				Scene.TestWorld.Tick(1, FrameTime);
				LastPosition = FMath::Max(LastPosition, AnimInstance->Montage_GetPosition(Montage));
			}
			return Test.TestTrue(TEXT("De montage speelt tot voorbij het warp-venster"), LastPosition >= WarpEndTime);
		}
	}

	bool AttackStickPicksTarget(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		URRCombatComponent* Combat = Scene.Combat;
		UAnimMontage* Montage = Scene.MakeAttackMontage();
		ARRTrainingDummy* LeftDummy = Scene.SpawnAt(FVector2D(0.0, -250.0));
		ARRTrainingDummy* RightDummy = Scene.SpawnAt(FVector2D(0.0, 400.0));
		if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Montage) || !Test.TestNotNull(TEXT("De linkse pop spawnt"), LeftDummy) || !Test.TestNotNull(TEXT("De rechtse pop spawnt"), RightDummy))
		{
			return false;
		}
		Scene.UseMoveset({Montage});
		const double Height = Scene.Player->GetActorLocation().Z;
		const FVector Right(0.0, 1.0, 0.0);

		// De stick zoals het component hem leest: deze frame, dan nog één frame als vorige invoer, daarna niets meer.
		Test.TestTrue(TEXT("Zonder stick is de richting nul"), Combat->GetAttackDirection().IsNearlyZero());
		PushStick(Scene, Right + FVector(0.0, 0.0, 0.5));
		Test.TestEqual(TEXT("De richting is de stick van deze frame, horizontaal"), Combat->GetAttackDirection(), Right, 1.e-4f);
		Scene.TestWorld.Tick(1, FrameTime);
		Test.TestEqual(TEXT("Een frame later is de richting die van de vorige frame"), Combat->GetAttackDirection(), Right, 1.e-4f);
		Scene.TestWorld.Tick(1, FrameTime);
		Test.TestTrue(TEXT("Twee frames later is de stick vergeten"), Combat->GetAttackDirection().IsNearlyZero());
		ResetPlayer(Scene, Height);
		Scene.TestWorld.Tick(1, FrameTime);

		// Speelt één aanval met de stick in Stick (nul: neutraal) en kijkt welk doelwit ze kiest.
		const auto CheckChoice = [&](const TCHAR* Situation, const FVector& Stick, const AActor* Expected) {
			if (!Stick.IsZero())
			{
				PushStick(Scene, Stick);
			}
			if (!Test.TestTrue(*FString::Printf(TEXT("De aanval start (%s)"), Situation), Combat->RequestAttack()))
			{
				return;
			}
			Test.TestTrue(*FString::Printf(TEXT("%s: het juiste doelwit (%s, verwacht %s)"), Situation, *GetNameSafe(Combat->GetCurrentTarget()), *GetNameSafe(Expected)), Combat->GetCurrentTarget() == Expected);
			Test.TestTrue(*FString::Printf(TEXT("De aanval loopt af (%s)"), Situation), Scene.TickUntilFree());
			Scene.TickSeconds(0.5f);
			ResetPlayer(Scene, Height);
			Scene.TestWorld.Tick(1, FrameTime);
		};

		CheckChoice(TEXT("stick neutraal"), FVector::ZeroVector, LeftDummy);
		CheckChoice(TEXT("stick naar rechts, de verre pop"), Right, RightDummy);
		CheckChoice(TEXT("stick naar links"), -Right, LeftDummy);
		CheckChoice(TEXT("stick schuin rechtsvoor, binnen de kegel van de rechtse pop"), FVector(0.5, 1.0, 0.0), RightDummy);
		CheckChoice(TEXT("stick vooruit, beide poppen buiten de kegel"), FVector::ForwardVector, nullptr);

		// De stick van deze frame gaat voor op die van de vorige frame: vorige frame links, nu rechts, dan de druk.
		PushStick(Scene, -Right);
		Scene.TestWorld.Tick(1, FrameTime);
		ResetPlayer(Scene, Height);
		Test.TestEqual(TEXT("Na een frame is de vorige stick nog leesbaar"), Combat->GetAttackDirection(), -Right, 1.e-4f);
		PushStick(Scene, Right);
		Test.TestEqual(TEXT("Vorige frame links, deze frame rechts: de richting is rechts"), Combat->GetAttackDirection(), Right, 1.e-4f);
		// De stick van deze frame staat al; CheckChoice duwt hem niet nog eens.
		CheckChoice(TEXT("vorige frame links, deze frame rechts"), FVector::ZeroVector, RightDummy);

		return true;
	}

	bool AttackStickWithoutTargetTurns(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		// De pop staat recht vooruit; de stick wijst opzij, buiten de kegel.
		URRCombatComponent* Combat = Scene.Combat;
		UAnimMontage* Montage = Scene.MakeAttackMontage();
		ARRTrainingDummy* Dummy = Scene.SpawnAt(FVector2D(300.0, 0.0));
		if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Montage) || !Test.TestNotNull(TEXT("De pop spawnt"), Dummy))
		{
			return false;
		}
		Scene.UseMoveset({Montage});
		const FVector StartLocation = Scene.Player->GetActorLocation();
		const FVector Stick(0.0, 1.0, 0.0);

		PushStick(Scene, Stick);
		if (!Test.TestTrue(TEXT("De aanval start"), Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestNull(TEXT("Er is geen doelwit"), Combat->GetCurrentTarget());
		Test.TestNull(TEXT("Er is geen warp target"), Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName()));
		const FRotator Rotation = Scene.Player->GetActorRotation();
		Test.TestEqual(TEXT("Het personage draait meteen naar de stick"), Rotation.Yaw, 90.0, 0.5);
		Test.TestEqual(TEXT("Alleen de yaw draait (pitch)"), Rotation.Pitch, 0.0, 0.01);
		Test.TestEqual(TEXT("Alleen de yaw draait (roll)"), Rotation.Roll, 0.0, 0.01);

		Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());

		// Zonder warp legt het personage de afstand van de animatie af, in de richting van de stick.
		const double AnimationDistance = UMotionWarpingUtilities::ExtractRootMotionFromAnimation(Montage, 0.f, Montage->GetPlayLength()).GetTranslation().Size2D();
		const FVector Travelled = Scene.Player->GetActorLocation() - StartLocation;
		Test.TestEqual(TEXT("Het personage legt alleen de afstand van de animatie af"), Travelled.Size2D(), AnimationDistance, 10.0);
		if (AnimationDistance > 20.0)
		{
			Test.TestTrue(TEXT("Het personage beweegt in de richting van de stick"), Travelled.Y > 0.8 * Travelled.Size2D());
		}
		Test.TestEqual(TEXT("Na de aanval kijkt het personage nog naar de stick"), Scene.Player->GetActorRotation().Yaw, 90.0, 1.0);

		return true;
	}

	bool AttackLineOfSight(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		{
			// Een muur tussen het personage en de dichtste pop. Zonder stick wordt de andere pop gekozen.
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return false;
			}
			const double Height = Scene.Player->GetActorLocation().Z;
			UAnimMontage* Montage = Scene.MakeAttackMontage();
			ARRTrainingDummy* HiddenDummy = Scene.SpawnAt(FVector2D(300.0, 0.0));
			ARRTrainingDummy* VisibleDummy = Scene.SpawnAt(FVector2D(0.0, 400.0));
			AActor* Wall = SpawnWall(Scene, FVector(150.0, 0.0, Height), FVector(10.0, 150.0, 200.0));
			if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Montage) || !Test.TestNotNull(TEXT("De pop achter de muur spawnt"), HiddenDummy) || !Test.TestNotNull(TEXT("De zichtbare pop spawnt"), VisibleDummy) || !Test.TestNotNull(TEXT("De muur spawnt"), Wall))
			{
				return false;
			}
			Scene.UseMoveset({Montage});

			if (Test.TestTrue(TEXT("De aanval start (neutraal)"), Scene.Combat->RequestAttack()))
			{
				Test.TestTrue(TEXT("Een pop achter een muur is geen doelwit: de zichtbare pop wordt gekozen"), Scene.Combat->GetCurrentTarget() == VisibleDummy);
			}
		}

		{
			// De stick wijst naar de pop achter de muur: geen doelwit, ook al is ze de enige in de kegel.
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return false;
			}
			const double Height = Scene.Player->GetActorLocation().Z;
			UAnimMontage* Montage = Scene.MakeAttackMontage();
			ARRTrainingDummy* HiddenDummy = Scene.SpawnAt(FVector2D(300.0, 0.0));
			ARRTrainingDummy* VisibleDummy = Scene.SpawnAt(FVector2D(0.0, 400.0));
			AActor* Wall = SpawnWall(Scene, FVector(150.0, 0.0, Height), FVector(10.0, 150.0, 200.0));
			if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Montage) || !Test.TestNotNull(TEXT("De pop achter de muur spawnt"), HiddenDummy) || !Test.TestNotNull(TEXT("De zichtbare pop spawnt"), VisibleDummy) || !Test.TestNotNull(TEXT("De muur spawnt"), Wall))
			{
				return false;
			}
			Scene.UseMoveset({Montage});

			PushStick(Scene, FVector::ForwardVector);
			if (Test.TestTrue(TEXT("De aanval start (stick naar de muur)"), Scene.Combat->RequestAttack()))
			{
				Test.TestNull(TEXT("Stick naar een pop achter een muur: geen doelwit"), Scene.Combat->GetCurrentTarget());
			}
		}

		{
			// Pawns en andere doelwitten in de lijn houden het zicht niet tegen: een omstaander, een doelwit dat weigert en
			// een verslagen BP_TrainingDummy staan tussen het personage en de pop.
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return false;
			}
			UAnimMontage* Montage = Scene.MakeAttackMontage();
			ARRTrainingDummy* Target = Scene.SpawnTrainingDummyAt(Test, FVector2D(450.0, 0.0), 180.0);
			ARRTrainingDummy* DefeatedDummy = Scene.SpawnTrainingDummyAt(Test, FVector2D(330.0, 0.0), 180.0);
			ARRTestCombatTarget* Refusing = Scene.SpawnAt<ARRTestCombatTarget>(FVector2D(230.0, 0.0));
			ACharacter* Bystander = Scene.SpawnAt<ACharacter>(FVector2D(130.0, 0.0));
			if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Montage) || !Target || !DefeatedDummy || !Test.TestNotNull(TEXT("Het weigerende doelwit spawnt"), Refusing) || !Test.TestNotNull(TEXT("De omstaander spawnt"), Bystander))
			{
				return false;
			}
			Scene.UseMoveset({Montage});
			Refusing->bTargetable = false;

			// Zonder meer blokkeren capsules het zicht niet. Hier wel, zoals een vijand met zo'n botsingsprofiel: de lijn moet
			// er dan nog altijd door, omdat het pawns en doelwitten zijn.
			for (const AActor* InLine : {static_cast<AActor*>(Refusing), static_cast<AActor*>(Bystander)})
			{
				UCapsuleComponent* InLineCapsule = InLine->FindComponentByClass<UCapsuleComponent>();
				if (Test.TestNotNull(TEXT("Het obstakel in de lijn heeft een capsule"), InLineCapsule))
				{
					InLineCapsule->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
				}
			}
			URRHealthComponent* DefeatedHealth = DefeatedDummy->GetHealthComponent();
			if (!Test.TestNotNull(TEXT("De pop heeft levenspunten"), DefeatedHealth))
			{
				return false;
			}
			DefeatedHealth->ApplyHealthChange(Scene.Player, -DefeatedHealth->GetMaxHealth());
			Scene.TestWorld.Tick(5, FrameTime);
			Test.TestFalse(TEXT("De verslagen pop is geen doelwit"), DefeatedDummy->CanBeTargetedBy(*Scene.Player));

			if (Test.TestTrue(TEXT("De aanval start (neutraal, iets in de lijn)"), Scene.Combat->RequestAttack()))
			{
				Test.TestTrue(TEXT("Pawns en doelwitten in de lijn blokkeren het zicht niet"), Scene.Combat->GetCurrentTarget() == Target);
			}
		}

		return true;
	}

	bool AttackStickSwitchesTargetMidCombo(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		URRCombatComponent* Combat = Scene.Combat;
		const UAnimMontage* Source = Scene.MakeAttackMontage();
		ARRTrainingDummy* LeftDummy = Scene.SpawnAt(FVector2D(0.0, -250.0));
		ARRTrainingDummy* RightDummy = Scene.SpawnAt(FVector2D(0.0, 250.0));
		if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Source) || !Test.TestNotNull(TEXT("De linkse pop spawnt"), LeftDummy) || !Test.TestNotNull(TEXT("De rechtse pop spawnt"), RightDummy))
		{
			return false;
		}

		const float WindowEnd = GetBlendOutStart(*Source);
		const float WindowStart = WindowEnd * 0.5f;
		UAnimMontage* FirstMontage = Scene.MakeAttackMontage(WindowStart, WindowEnd);
		UAnimMontage* SecondMontage = Scene.MakeAttackMontage(WindowStart, WindowEnd);
		Scene.UseMoveset({FirstMontage, SecondMontage});
		const FVector Right(0.0, 1.0, 0.0);

		PushStick(Scene, -Right);
		if (!Test.TestTrue(TEXT("De eerste slag start"), Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestTrue(TEXT("De eerste slag gaat naar de linkse pop"), Combat->GetCurrentTarget() == LeftDummy);

		if (!Test.TestTrue(TEXT("Het combovenster opent"), Scene.TickUntil([Combat] { return Combat->IsComboWindowOpen(); })))
		{
			return false;
		}

		PushStick(Scene, Right);
		if (!Test.TestTrue(TEXT("De vervolgslag start in het combovenster"), Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestEqual(TEXT("De vervolgslag is stap 1"), Combat->GetComboStep(), 1);
		Test.TestTrue(TEXT("De vervolgslag gaat naar de rechtse pop"), Combat->GetCurrentTarget() == RightDummy);
		const FMotionWarpingTarget* WarpTarget = Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName());
		if (Test.TestNotNull(TEXT("De vervolgslag heeft een warp target"), WarpTarget))
		{
			Test.TestEqual(TEXT("Het warp target ligt op de aanvalsafstand van de rechtse pop"), FVector::Dist2D(WarpTarget->GetLocation(), RightDummy->GetActorLocation()), static_cast<double>(Combat->GetAttackStandOffDistance()), 1.0);
		}
		Test.TestTrue(TEXT("De vervolgslag loopt af"), Scene.TickUntilFree());

		return true;
	}

	bool AttackBufferedPressReadsStickAtStart(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		const FVector Right(0.0, 1.0, 0.0);

		// Speelt de eerste slag, drukt kort voor het combovenster (dat op WindowStart opent) met PressStick en zet daarna elke frame StartStick tot de
		// gebufferde druk de volgende slag start. @return false als de volgende slag niet start.
		const auto PlayBufferedPress = [&Test](FCombatTestScene& Scene, float WindowStart, const FVector& PressStick, const FVector& StartStick) {
			URRCombatComponent* Combat = Scene.Combat;
			const UAnimInstance* AnimInstance = Scene.GetAnimInstance();
			const UAnimMontage* FirstMontage = Combat->GetMoveset()->ComboSteps[0].Attacks[0].Montage;
			// De druk valt binnen de buffertijd voor het venster.
			const float PressTime = FMath::Max(WindowStart - 0.5f * Combat->GetInputBufferDuration(), FrameTime);
			if (!Test.TestTrue(TEXT("De druk komt voor het combovenster"), Scene.TickUntil([AnimInstance, FirstMontage, PressTime] { return AnimInstance->Montage_GetPosition(FirstMontage) >= PressTime; })))
			{
				return false;
			}
			Test.TestFalse(TEXT("Bij de druk is het combovenster nog dicht"), Combat->IsComboWindowOpen());
			if (!PressStick.IsZero())
			{
				PushStick(Scene, PressStick);
			}
			Test.TestFalse(TEXT("De druk wacht in de buffer"), Combat->RequestAttack());

			for (int32 Frame = 0; Frame < MaxAttackFrames && Combat->GetComboStep() == 0 && Combat->GetCombatState() == ERRCombatState::Attacking; ++Frame)
			{
				if (!StartStick.IsZero())
				{
					PushStick(Scene, StartStick);
				}
				Scene.TestWorld.Tick(1, FrameTime);
			}
			return Test.TestEqual(TEXT("De gebufferde druk start de volgende slag"), Combat->GetComboStep(), 1);
		};

		{
			// Stick links bij de druk, rechts als het venster opent: de vervolgslag gaat naar rechts.
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return false;
			}
			const UAnimMontage* Source = Scene.MakeAttackMontage();
			ARRTrainingDummy* LeftDummy = Scene.SpawnAt(FVector2D(0.0, -250.0));
			ARRTrainingDummy* RightDummy = Scene.SpawnAt(FVector2D(0.0, 250.0));
			if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Source) || !Test.TestNotNull(TEXT("De linkse pop spawnt"), LeftDummy) || !Test.TestNotNull(TEXT("De rechtse pop spawnt"), RightDummy))
			{
				return false;
			}
			const float WindowEnd = GetBlendOutStart(*Source);
			const float WindowStart = WindowEnd * 0.5f;
			Scene.UseMoveset({Scene.MakeAttackMontage(WindowStart, WindowEnd), Scene.MakeAttackMontage(WindowStart, WindowEnd)});

			PushStick(Scene, -Right);
			if (!Test.TestTrue(TEXT("De eerste slag start"), Scene.Combat->RequestAttack()) || !Test.TestTrue(TEXT("De eerste slag gaat naar de linkse pop"), Scene.Combat->GetCurrentTarget() == LeftDummy))
			{
				return false;
			}
			if (PlayBufferedPress(Scene, WindowStart, -Right, Right))
			{
				Test.TestTrue(TEXT("De gebufferde slag kiest met de stick van de start: de rechtse pop"), Scene.Combat->GetCurrentTarget() == RightDummy);
			}
			Test.TestTrue(TEXT("De vervolgslag loopt af"), Scene.TickUntilFree());
		}

		{
			// Zonder stick bij de druk, de stick opzij (geen pop daar) als het venster opent: de vervolgslag draait naar de stick.
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return false;
			}
			const UAnimMontage* Source = Scene.MakeAttackMontage();
			ARRTrainingDummy* Dummy = Scene.SpawnAt(FVector2D(300.0, 0.0));
			if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Source) || !Test.TestNotNull(TEXT("De pop spawnt"), Dummy))
			{
				return false;
			}
			const float WindowEnd = GetBlendOutStart(*Source);
			const float WindowStart = WindowEnd * 0.5f;
			Scene.UseMoveset({Scene.MakeAttackMontage(WindowStart, WindowEnd), Scene.MakeAttackMontage(WindowStart, WindowEnd)});

			if (!Test.TestTrue(TEXT("De eerste slag start"), Scene.Combat->RequestAttack()) || !Test.TestTrue(TEXT("De eerste slag gaat naar de pop"), Scene.Combat->GetCurrentTarget() == Dummy))
			{
				return false;
			}
			const double YawBefore = Scene.Player->GetActorRotation().Yaw;
			if (PlayBufferedPress(Scene, WindowStart, FVector::ZeroVector, Right))
			{
				Test.TestNull(TEXT("Met de stick opzij heeft de gebufferde slag geen doelwit"), Scene.Combat->GetCurrentTarget());
				Test.TestEqual(TEXT("Bij de start uit de buffer draait het personage naar de stick"), Scene.Player->GetActorRotation().Yaw, 90.0, 0.5);
				Test.AddInfo(FString::Printf(TEXT("Yaw voor de gebufferde slag: %.1f graden."), YawBefore));
			}
			Test.TestTrue(TEXT("De vervolgslag loopt af"), Scene.TickUntilFree());
		}

		return true;
	}

	bool AttackStandOffPerAttack(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		constexpr float OwnStandOff = 150.f;
		for (const bool bOwnStandOff : {true, false})
		{
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return false;
			}

			URRCombatComponent* Combat = Scene.Combat;
			UAnimMontage* Montage = Scene.MakeAttackMontage();
			ARRTrainingDummy* Dummy = Scene.SpawnAt(FVector2D(450.0, 0.0));
			if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Montage) || !Test.TestNotNull(TEXT("De pop spawnt"), Dummy))
			{
				return false;
			}
			URRMoveset* Moveset = Scene.UseMoveset({Montage});
			Moveset->ComboSteps[0].Attacks[0].StandOffDistance = bOwnStandOff ? OwnStandOff : 0.f;
			const double Expected = bOwnStandOff ? OwnStandOff : Combat->GetAttackStandOffDistance();
			const TCHAR* Situation = bOwnStandOff ? TEXT("eigen eindafstand") : TEXT("eindafstand 0");
			if (!Test.TestTrue(TEXT("Beide eindafstanden verschillen"), !FMath::IsNearlyEqual(OwnStandOff, Combat->GetAttackStandOffDistance(), 10.f)))
			{
				return false;
			}

			const FVector DummyLocation = Dummy->GetCombatTargetLocation();
			if (!Test.TestTrue(*FString::Printf(TEXT("De aanval start (%s)"), Situation), Combat->RequestAttack()))
			{
				return false;
			}
			const FMotionWarpingTarget* WarpTarget = Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName());
			if (Test.TestNotNull(*FString::Printf(TEXT("Het warp target is gezet (%s)"), Situation), WarpTarget))
			{
				Test.TestEqual(*FString::Printf(TEXT("Het warp target ligt op de eindafstand van de aanval (%s)"), Situation), FVector::Dist2D(WarpTarget->GetLocation(), DummyLocation), Expected, 0.1);
			}
			if (TickPastWarpWindow(Scene, Test, Montage))
			{
				Test.TestEqual(*FString::Printf(TEXT("Het personage eindigt op de eindafstand van de aanval (%s)"), Situation), FVector::Dist2D(Scene.Player->GetActorLocation(), DummyLocation), Expected, 3.0);
			}
			Test.TestTrue(*FString::Printf(TEXT("De aanval loopt af (%s)"), Situation), Scene.TickUntilFree());
		}

		return true;
	}

	bool AttackChoiceByTargetAngle(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		URRCombatComponent* Combat = Scene.Combat;
		UAnimMontage* BehindMontage = Scene.MakeAttackMontage();
		UAnimMontage* GeneralMontage = Scene.MakeAttackMontage();
		ARRTrainingDummy* Dummy = Scene.SpawnAt(FVector2D(250.0, 0.0));
		if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), BehindMontage) || !Test.TestNotNull(TEXT("De pop spawnt"), Dummy))
		{
			return false;
		}

		// Eén stap met twee aanvallen: eerst die voor doelwitten achter het personage, daaronder de algemene.
		constexpr float BehindAngle = 120.f;
		URRMoveset* Moveset = NewObject<URRMoveset>(GetTransientPackage());
		Scene.TestObjects.Emplace(Moveset);
		FRRComboStep& Step = Moveset->ComboSteps.AddDefaulted_GetRef();
		FRRAttackDefinition& BehindAttack = Step.Attacks.AddDefaulted_GetRef();
		BehindAttack.Montage = BehindMontage;
		BehindAttack.Conditions.MinTargetAngle = BehindAngle;
		Step.Attacks.AddDefaulted_GetRef().Montage = GeneralMontage;
		Combat->SetMoveset(Moveset);
		const UAnimInstance* AnimInstance = Scene.GetAnimInstance();
		const double Height = Scene.Player->GetActorLocation().Z;

		// Speelt één aanval met de pop op Location2D, het personage op de oorsprong kijkend langs +X, en kijkt welke montage speelt.
		const auto CheckChoice = [&](const TCHAR* Situation, const FVector2D& Location2D, bool bExpectTarget, const UAnimMontage* Expected, const UAnimMontage* Other, const FVector& Stick = FVector::ZeroVector) {
			ResetPlayer(Scene, Height);
			Scene.TestWorld.Tick(1, FrameTime);
			Dummy->SetActorLocation(FVector(Location2D.X, Location2D.Y, Dummy->GetActorLocation().Z));
			if (!Stick.IsZero())
			{
				PushStick(Scene, Stick);
			}
			if (!Test.TestTrue(*FString::Printf(TEXT("De aanval start (%s)"), Situation), Combat->RequestAttack()))
			{
				return;
			}
			Test.TestTrue(*FString::Printf(TEXT("De pop is %s (%s)"), bExpectTarget ? TEXT("het doelwit") : TEXT("geen doelwit"), Situation), (Combat->GetCurrentTarget() == Dummy) == bExpectTarget);
			Test.TestTrue(*FString::Printf(TEXT("%s: de juiste aanval speelt"), Situation), AnimInstance->Montage_IsActive(Expected));
			Test.TestFalse(*FString::Printf(TEXT("%s: de andere aanval speelt niet"), Situation), AnimInstance->Montage_IsActive(Other));
			Test.TestTrue(*FString::Printf(TEXT("De aanval loopt af (%s)"), Situation), Scene.TickUntilFree());
			Scene.TickSeconds(0.5f);
		};

		// De hoek is die tussen de kijkrichting en de pop, van voor de warp: na de warp kijkt het personage altijd naar de pop.
		CheckChoice(TEXT("pop recht achter"), FVector2D(-250.0, 0.0), true, BehindMontage, GeneralMontage);
		CheckChoice(TEXT("pop schuin achter, net binnen de hoekgrens"), FVector2D(-150.0, 240.0), true, BehindMontage, GeneralMontage);
		CheckChoice(TEXT("pop opzij, onder de hoekgrens"), FVector2D(0.0, 250.0), true, GeneralMontage, BehindMontage);
		CheckChoice(TEXT("pop recht vooruit"), FVector2D(250.0, 0.0), true, GeneralMontage, BehindMontage);
		CheckChoice(TEXT("geen doelwit"), FVector2D(Combat->GetMaxWarpDistance() + 300.0, 0.0), false, GeneralMontage, BehindMontage);

		// Ook met de stick: de hoek blijft die met de kijkrichting, niet die met de stick. Stick naar achteren, pop achter:
		// de pop ligt recht in de stick (hoek 0 met de stick), maar 180 graden van de kijkrichting.
		CheckChoice(TEXT("stick naar achteren, pop achter"), FVector2D(-250.0, 0.0), true, BehindMontage, GeneralMontage, -FVector::ForwardVector);

		return true;
	}

	namespace
	{
		// De vuist van de aanvalsmontage komt tot ongeveer 55 cm van de as van een pop op de aanvalsafstand (gemeten op
		// AM_Attack_01). Met deze straal raakt de bol de capsule van de pop (42 cm) ruim, ook als de animatie wat verschilt.
		const FName HitTestSocket(TEXT("hand_r"));
		constexpr float HitTestRadius = 40.f;

		/** Volgt de levenspunten van een pop: hoeveel meldingen, van wie. Blijft leven zolang de scène bestaat. */
		URRHealthTestListener* ListenTo(FCombatTestScene& Scene, const ARRTrainingDummy& Dummy)
		{
			URRHealthTestListener* Listener = NewObject<URRHealthTestListener>(GetTransientPackage());
			Scene.TestObjects.Emplace(Listener);
			Listener->Listen(*Dummy.GetHealthComponent());
			return Listener;
		}

		float GetDamageTaken(const ARRTrainingDummy& Dummy)
		{
			const URRHealthComponent* Health = Dummy.GetHealthComponent();
			return Health->GetMaxHealth() - Health->GetHealth();
		}

		/** Montage-instantie die Montage nu speelt, of INDEX_NONE. */
		int32 GetInstanceID(const UAnimInstance& AnimInstance, const UAnimMontage* Montage)
		{
			const FAnimMontageInstance* Instance = AnimInstance.GetActiveInstanceForMontage(Montage);
			return Instance ? Instance->GetInstanceID() : INDEX_NONE;
		}

		/** Tikt tot de aanval afloopt en onthoudt of er onderweg een raakvenster open stond. */
		bool TickAttackWatchingHitWindow(FCombatTestScene& Scene, bool& bOutHitWindowOpened)
		{
			bOutHitWindowOpened = Scene.Combat->IsHitWindowOpen();
			for (int32 Frame = 0; Frame < MaxAttackFrames && Scene.Combat->GetCombatState() == ERRCombatState::Attacking; ++Frame)
			{
				Scene.TestWorld.Tick(1, FrameTime);
				bOutHitWindowOpened |= Scene.Combat->IsHitWindowOpen();
			}
			return Scene.Combat->GetCombatState() == ERRCombatState::Free;
		}
	}

	bool HitDamagesTargetOnce(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		ARRTrainingDummy* Target = Scene.SpawnAt(FVector2D(300.0, 0.0));
		// Opzij en verder weg: geen doelwit, en de vuist komt er nooit in de buurt.
		ARRTrainingDummy* FarDummy = Scene.SpawnAt(FVector2D(0.0, -400.0));
		// Naast de pop, in de baan van de vuist (zoals in HitTwoTargetsInPath), maar het weigert eerst deze aanvaller.
		ARRTestCombatTarget* Refuser = Scene.SpawnAt<ARRTestCombatTarget>(FVector2D(300.0, 35.0));
		UAnimMontage* Montage = Scene.MakeAttackMontage();
		UAnimMontage* LateMontage = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("De pop spawnt"), Target) || !Test.TestNotNull(TEXT("De verre pop spawnt"), FarDummy) || !Test.TestNotNull(TEXT("Het testdoelwit spawnt"), Refuser)
			|| !Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Montage))
		{
			return false;
		}
		Refuser->bTargetable = false;

		// Het venster loopt tot het einde van de montage, dus nog door wanneer de aanval al afgelopen is.
		Scene.AddHitWindow(*Montage, 0.f, Montage->GetPlayLength(), HitTestSocket, HitTestRadius);
		constexpr float Damage = 17.f;
		Scene.UseMoveset({Montage}, {Damage});
		const URRHealthTestListener* TargetEvents = ListenTo(Scene, *Target);

		if (!Test.TestTrue(TEXT("De aanval start"), Scene.Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestTrue(TEXT("De pop is het doelwit"), Scene.Combat->GetCurrentTarget() == Target);
		Test.TestFalse(TEXT("Voor de eerste update is er nog geen treffer"), GetDamageTaken(*Target) > 0.f);

		// Een raakvenster met een bot dat de mesh niet heeft, opent niet en meldt dat in het log.
		const int32 InstanceID = GetInstanceID(*Scene.GetAnimInstance(), Montage);
		Test.AddExpectedMessage(TEXT("geen bot of socket met die naam"), ELogVerbosity::Warning, EAutomationExpectedMessageFlags::Contains, 1, false);
		Scene.Combat->OpenHitWindow(InstanceID, TEXT("RRGeenBot"), HitTestRadius);
		Test.TestFalse(TEXT("Een raakvenster met een onbekend bot opent niet"), Scene.Combat->IsHitWindowOpen());

		bool bHitWindowOpened = false;
		if (!Test.TestTrue(TEXT("De aanval loopt af"), TickAttackWatchingHitWindow(Scene, bHitWindowOpened)))
		{
			return false;
		}
		Test.TestTrue(TEXT("Het raakvenster opent tijdens de aanval"), bHitWindowOpened);
		Test.TestFalse(TEXT("Als de aanval afloopt, is het raakvenster dicht, ook al loopt het in de montage nog door"), Scene.Combat->IsHitWindowOpen());

		Test.TestEqual(TEXT("De pop verliest één keer de schade van de aanval"), GetDamageTaken(*Target), Damage);
		Test.TestEqual(TEXT("Eén melding van schade"), TargetEvents->ChangedCount, 1);
		Test.TestTrue(TEXT("De aanvaller is de instigator"), TargetEvents->LastInstigator == Scene.Player);
		Test.TestEqual(TEXT("Een pop buiten bereik van de vuist verliest niets"), GetDamageTaken(*FarDummy), 0.f);
		Test.TestEqual(TEXT("Een doelwit dat de aanvaller niet goedkeurt, krijgt geen treffer"), Refuser->ReceivedHits.Num(), 0);

		// Het uitfaden van de montage doet niets meer: haar raakvenster hoort bij een aanval die voorbij is.
		Scene.TestWorld.Tick(10, FrameTime);
		Test.TestEqual(TEXT("Na de aanval komt er geen schade meer bij"), GetDamageTaken(*Target), Damage);

		// Een venster dat pas opent als de vuist al in de pop zit: de eerste sweep heeft dan (bijna) lengte nul.
		const float LateEnd = Montage->GetPlayLength() - Montage->GetDefaultBlendOutTime();
		const float LateStart = LateEnd - 3.f * FrameTime;
		Scene.AddHitWindow(*LateMontage, LateStart, LateEnd, HitTestSocket, HitTestRadius);
		constexpr float LateDamage = 5.f;
		Scene.UseMoveset({LateMontage}, {LateDamage});
		Scene.TickSeconds(Scene.Combat->GetComboResetDelay() + 0.1f);

		if (!Test.TestTrue(TEXT("De tweede aanval start"), Scene.Combat->RequestAttack()))
		{
			return false;
		}
		const UAnimInstance* AnimInstance = Scene.GetAnimInstance();
		Scene.TickUntil([AnimInstance, LateMontage, LateStart] { return AnimInstance->Montage_GetPosition(LateMontage) >= LateStart - FrameTime; });
		const FVector HandAtOpen = Scene.Player->GetMesh()->GetSocketLocation(HitTestSocket);
		const double HandToTarget = FVector::Dist2D(HandAtOpen, Target->GetActorLocation());
		Test.AddInfo(FString::Printf(TEXT("Bij het openen van het late venster staat de vuist %.1f cm van de as van de pop."), HandToTarget));
		Test.TestTrue(TEXT("Bij het openen van het late venster zit de pop al in de bol"), HandToTarget < Target->GetCapsule()->GetScaledCapsuleRadius() + HitTestRadius - 5.0);

		Test.TestTrue(TEXT("De tweede aanval loopt af"), Scene.TickUntilFree());
		Test.TestEqual(TEXT("Een venster dat opent met de pop al in de bol, raakt"), GetDamageTaken(*Target), Damage + LateDamage);

		// Nu keurt het testdoelwit de aanvaller goed. Het krijgt één treffer en ziet wat de aanvaller doorgeeft.
		Refuser->bTargetable = true;
		Scene.UseMoveset({Montage}, {Damage});
		if (!Test.TestTrue(TEXT("De derde aanval start"), Scene.Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestTrue(TEXT("De pop blijft het doelwit"), Scene.Combat->GetCurrentTarget() == Target);
		Test.TestTrue(TEXT("De derde aanval loopt af"), Scene.TickUntilFree());
		Test.TestEqual(TEXT("De derde aanval raakt de pop opnieuw"), GetDamageTaken(*Target), Damage + LateDamage + Damage);
		if (Test.TestEqual(TEXT("Een doelwit dat de aanvaller goedkeurt, krijgt één treffer"), Refuser->ReceivedHits.Num(), 1))
		{
			const FRRHitInfo& Hit = Refuser->ReceivedHits[0];
			const FVector RefuserLocation = Refuser->GetActorLocation();
			const FVector ExpectedDirection = (RefuserLocation - Scene.Player->GetActorLocation()).GetSafeNormal2D();
			Test.TestTrue(TEXT("De treffer noemt de aanvaller"), Hit.Instigator.Get() == Scene.Player);
			Test.TestEqual(TEXT("De treffer draagt de schade van de aanval"), Hit.Damage, Damage);
			Test.TestEqual(TEXT("De slag gaat horizontaal van de aanvaller naar het doelwit"), Hit.StrikeDirection, ExpectedDirection, 0.02f);
			Test.TestTrue(TEXT("De plek van de treffer ligt op het doelwit"), FVector::Dist2D(Hit.HitLocation, RefuserLocation) <= 42.0 + 1.0);
		}

		return true;
	}

	bool HitTwoTargetsInPath(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		// Twee poppen naast elkaar, de tweede aan de kant van de rechterhand. De eerste staat het dichtst en is het doelwit.
		// De tweede staat ver genoeg opzij dat het personage op de aanvalsafstand haar capsule niet raakt.
		ARRTrainingDummy* Target = Scene.SpawnAt(FVector2D(300.0, 0.0));
		ARRTrainingDummy* Neighbour = Scene.SpawnAt(FVector2D(300.0, 35.0));
		UAnimMontage* Montage = Scene.MakeAttackMontage();
		UAnimMontage* BranchingPointMontage = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("De pop spawnt"), Target) || !Test.TestNotNull(TEXT("De tweede pop spawnt"), Neighbour) || !Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Montage))
		{
			return false;
		}

		const float WindowEnd = GetBlendOutStart(*Montage);
		Scene.AddHitWindow(*Montage, 0.f, WindowEnd, HitTestSocket, HitTestRadius);
		Scene.AddHitWindow(*BranchingPointMontage, 0.f, WindowEnd, HitTestSocket, HitTestRadius, EMontageNotifyTickType::BranchingPoint);
		constexpr float Damage = 19.f;
		constexpr float BranchingPointDamage = 7.f;
		Scene.UseMoveset({Montage, BranchingPointMontage}, {Damage, BranchingPointDamage});

		if (!Test.TestTrue(TEXT("De aanval start"), Scene.Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestTrue(TEXT("De dichtste pop is het doelwit"), Scene.Combat->GetCurrentTarget() == Target);
		if (!Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree()))
		{
			return false;
		}
		Test.TestEqual(TEXT("Het doelwit krijgt één treffer"), GetDamageTaken(*Target), Damage);
		Test.TestEqual(TEXT("De pop ernaast, ook in de baan van de vuist, krijgt één treffer"), GetDamageTaken(*Neighbour), Damage);

		// Hetzelfde met een raakvenster als Branching Point: de montage-instantie komt dan langs een andere weg binnen.
		if (!Test.TestTrue(TEXT("De aanval met een raakvenster als Branching Point start"), Scene.Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestEqual(TEXT("Het is de tweede stap"), Scene.Combat->GetComboStep(), 1);
		bool bHitWindowOpened = false;
		Test.TestTrue(TEXT("De aanval loopt af"), TickAttackWatchingHitWindow(Scene, bHitWindowOpened));
		Test.TestTrue(TEXT("Een raakvenster als Branching Point opent"), bHitWindowOpened);
		Test.TestEqual(TEXT("Met een raakvenster als Branching Point krijgt het doelwit één treffer"), GetDamageTaken(*Target), Damage + BranchingPointDamage);
		Test.TestEqual(TEXT("Met een raakvenster als Branching Point krijgt de pop ernaast één treffer"), GetDamageTaken(*Neighbour), Damage + BranchingPointDamage);

		return true;
	}

	bool HitNextSwingHitsAgain(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		ARRTrainingDummy* Target = Scene.SpawnAt(FVector2D(300.0, 0.0));
		const UAnimMontage* Source = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("De pop spawnt"), Target) || !Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Source))
		{
			return false;
		}

		// Het combovenster opent als de vuist de pop al geraakt heeft. Het raakvenster loopt erdoor tot het einde, zodat het
		// venster van de eerste slag nog open staat wanneer de vervolgslag start.
		const float WindowEnd = GetBlendOutStart(*Source);
		const float ComboStart = WindowEnd - 0.1f;
		UAnimMontage* FirstMontage = Scene.MakeAttackMontage(ComboStart, WindowEnd);
		UAnimMontage* SecondMontage = Scene.MakeAttackMontage(ComboStart, WindowEnd);
		Scene.AddHitWindow(*FirstMontage, 0.f, WindowEnd, HitTestSocket, HitTestRadius);
		Scene.AddHitWindow(*SecondMontage, 0.f, WindowEnd, HitTestSocket, HitTestRadius);
		constexpr float FirstDamage = 11.f;
		constexpr float SecondDamage = 13.f;
		Scene.UseMoveset({FirstMontage, SecondMontage}, {FirstDamage, SecondDamage});
		const URRHealthTestListener* TargetEvents = ListenTo(Scene, *Target);
		URRCombatComponent* Combat = Scene.Combat;
		const UAnimInstance* AnimInstance = Scene.GetAnimInstance();

		if (!Test.TestTrue(TEXT("De eerste slag start"), Combat->RequestAttack()) || !Test.TestTrue(TEXT("Het combovenster van de eerste slag opent"), Scene.TickUntil([Combat] { return Combat->IsComboWindowOpen(); })))
		{
			return false;
		}
		Test.TestEqual(TEXT("De eerste slag raakt de pop één keer"), GetDamageTaken(*Target), FirstDamage);
		Test.TestTrue(TEXT("Het raakvenster van de eerste slag staat nog open"), Combat->IsHitWindowOpen());
		const int32 FirstInstanceID = GetInstanceID(*AnimInstance, FirstMontage);

		if (!Test.TestTrue(TEXT("In het combovenster start de vervolgslag"), Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestEqual(TEXT("Het is de tweede stap"), Combat->GetComboStep(), 1);
		Test.TestFalse(TEXT("De vervolgslag begint zonder open raakvenster"), Combat->IsHitWindowOpen());

		// Een raakvenster van de eerste montage-instantie, die nog uitfaadt, telt niet voor de vervolgslag.
		Combat->OpenHitWindow(FirstInstanceID, HitTestSocket, HitTestRadius);
		Test.TestFalse(TEXT("Een raakvenster van de vorige montage-instantie opent niets"), Combat->IsHitWindowOpen());

		if (!Test.TestTrue(TEXT("Het raakvenster van de vervolgslag opent"), Scene.TickUntil([Combat] { return Combat->IsHitWindowOpen(); })))
		{
			return false;
		}
		Combat->CloseHitWindow(FirstInstanceID, HitTestSocket);
		Test.TestTrue(TEXT("Het einde van een raakvenster van de vorige montage-instantie sluit het venster van de vervolgslag niet"), Combat->IsHitWindowOpen());

		Test.TestTrue(TEXT("De vervolgslag loopt af"), Scene.TickUntilFree());
		Test.TestEqual(TEXT("De vervolgslag raakt de pop opnieuw, met haar eigen schade"), GetDamageTaken(*Target), FirstDamage + SecondDamage);
		Test.TestEqual(TEXT("Twee slagen, twee meldingen van schade"), TargetEvents->ChangedCount, 2);

		return true;
	}

	bool HitStopsAfterInterruption(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		ARRTrainingDummy* Target = Scene.SpawnAt(FVector2D(300.0, 0.0));
		UAnimMontage* Montage = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("De pop spawnt"), Target) || !Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Montage))
		{
			return false;
		}

		Scene.AddHitWindow(*Montage, 0.f, GetBlendOutStart(*Montage), HitTestSocket, HitTestRadius);
		Scene.UseMoveset({Montage}, {23.f});
		URRCombatComponent* Combat = Scene.Combat;
		UAnimInstance* AnimInstance = Scene.GetAnimInstance();

		// Onderbreek de aanval in het raakvenster, voor de vuist bij de pop is.
		constexpr float InterruptTime = 0.3f;
		if (!Test.TestTrue(TEXT("De aanval start"), Combat->RequestAttack())
			|| !Test.TestTrue(TEXT("De montage komt tot het moment van de onderbreking"), Scene.TickUntil([AnimInstance, Montage] { return AnimInstance->Montage_GetPosition(Montage) >= InterruptTime; })))
		{
			return false;
		}
		Test.TestTrue(TEXT("Het raakvenster staat open"), Combat->IsHitWindowOpen());
		Test.TestEqual(TEXT("Voor de onderbreking is de pop nog niet geraakt"), GetDamageTaken(*Target), 0.f);
		const int32 InstanceID = GetInstanceID(*AnimInstance, Montage);

		AnimInstance->Montage_Stop(0.2f, Montage);
		Test.TestEqual(TEXT("Na de onderbreking is het personage vrij"), Combat->GetCombatState(), ERRCombatState::Free);
		Test.TestFalse(TEXT("Een onderbreking sluit het raakvenster"), Combat->IsHitWindowOpen());

		// Zet de pop waar de vuist is. Een sweep zou haar nu zeker raken.
		const FVector Hand = Scene.Player->GetMesh()->GetSocketLocation(HitTestSocket);
		Target->SetActorLocation(FVector(Hand.X, Hand.Y, Target->GetActorLocation().Z));
		Combat->UpdateHitWindow(InstanceID, HitTestSocket);
		Test.TestEqual(TEXT("Een update van het onderbroken raakvenster raakt niets"), GetDamageTaken(*Target), 0.f);

		Scene.TestWorld.Tick(20, FrameTime);
		Test.TestEqual(TEXT("Terwijl de onderbroken montage uitfaadt, volgt geen schade"), GetDamageTaken(*Target), 0.f);

		return true;
	}

	bool HitMeshRefreshesBonesDuringAttack(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		const UAnimMontage* Source = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Source))
		{
			return false;
		}
		const float WindowEnd = GetBlendOutStart(*Source);
		const TArray<UAnimMontage*> Montages = {Scene.MakeAttackMontage(WindowEnd * 0.5f, WindowEnd), Scene.MakeAttackMontage(WindowEnd * 0.5f, WindowEnd)};
		Scene.UseMoveset(Montages);
		URRCombatComponent* Combat = Scene.Combat;
		USkeletalMeshComponent* Mesh = Scene.Player->GetMesh();

		// Een andere instelling dan de standaard van ACharacter, zodat de test ziet dat de vorige waarde terugkomt.
		constexpr EVisibilityBasedAnimTickOption Original = EVisibilityBasedAnimTickOption::OnlyTickMontagesAndRefreshBonesWhenPlayingMontages;
		constexpr EVisibilityBasedAnimTickOption DuringAttack = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		Mesh->VisibilityBasedAnimTickOption = Original;

		if (!Test.TestTrue(TEXT("De aanval start"), Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestEqual(TEXT("Tijdens de aanval werkt de mesh zijn botten altijd bij"), Mesh->VisibilityBasedAnimTickOption, DuringAttack);

		// Een reeks: de vervolgslag houdt de instelling, en pas na de laatste slag komt de oude terug.
		if (!Test.TestTrue(TEXT("Het combovenster opent"), Scene.TickUntil([Combat] { return Combat->IsComboWindowOpen(); })) || !Test.TestTrue(TEXT("De vervolgslag start"), Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestEqual(TEXT("Tijdens de vervolgslag werkt de mesh zijn botten altijd bij"), Mesh->VisibilityBasedAnimTickOption, DuringAttack);
		Test.TestTrue(TEXT("De vervolgslag loopt af"), Scene.TickUntilFree());
		Test.TestEqual(TEXT("Na de reeks staat de instelling van de mesh terug"), Mesh->VisibilityBasedAnimTickOption, Original);

		// Een onderbreking zet de instelling meteen terug.
		Scene.TickSeconds(Combat->GetComboResetDelay() + 0.1f);
		if (!Test.TestTrue(TEXT("Een nieuwe aanval start"), Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestEqual(TEXT("Tijdens de nieuwe aanval werkt de mesh zijn botten altijd bij"), Mesh->VisibilityBasedAnimTickOption, DuringAttack);
		Scene.TestWorld.Tick(5, FrameTime);
		UAnimMontage* Playing = GetStepMontage(Montages, Combat->GetComboStep());
		if (!Test.TestNotNull(TEXT("De lopende stap speelt een montage uit de moveset"), Playing))
		{
			return false;
		}
		Scene.GetAnimInstance()->Montage_Stop(0.1f, Playing);
		Test.TestEqual(TEXT("Na een onderbreking staat de instelling van de mesh terug"), Mesh->VisibilityBasedAnimTickOption, Original);

		return true;
	}

	namespace
	{
		/**
		 * Zet het personage in één stap zo neer dat het bot SocketName horizontaal op BoneTarget staat, zonder te tikken:
		 * de houding blijft dezelfde, alleen de mesh verschuift. @return true als het bot echt mee verschoven is.
		 */
		bool MovePlayerSoBoneIsAt(FAutomationTestBase& Test, FCombatTestScene& Scene, FName SocketName, const FVector2D& BoneTarget, const TCHAR* What)
		{
			const USkeletalMeshComponent* Mesh = Scene.Player->GetMesh();
			const FVector ActorLocation = Scene.Player->GetActorLocation();
			const FVector Offset = Mesh->GetSocketLocation(SocketName) - ActorLocation;
			Scene.Player->SetActorLocation(FVector(BoneTarget.X - Offset.X, BoneTarget.Y - Offset.Y, ActorLocation.Z));
			const FVector BoneAfter = Mesh->GetSocketLocation(SocketName);
			return Test.TestTrue(*FString::Printf(TEXT("Het bot staat %s"), What), FVector2D::Distance(FVector2D(BoneAfter.X, BoneAfter.Y), BoneTarget) < 0.5);
		}

		/** Speelt een aanval met een kort raakvenster aan het begin, voor de vuist bij de pop komt. */
		bool CheckEarlyHitWindowCloses(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, EMontageNotifyTickType::Type TickType)
		{
			const TCHAR* Kind = TickType == EMontageNotifyTickType::BranchingPoint ? TEXT(" (Branching Point)") : TEXT("");
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return false;
			}

			ARRTrainingDummy* Target = Scene.SpawnAt(FVector2D(300.0, 0.0));
			UAnimMontage* Montage = Scene.MakeAttackMontage();
			if (!Test.TestNotNull(TEXT("De pop spawnt"), Target) || !Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Montage))
			{
				return false;
			}

			// Tot 0,2 s staat het personage nog ver van de pop. Zou het venster openblijven tot het einde van de aanval, dan
			// raakte de vuist de pop wel (zie HitDamagesTargetOnce, met dezelfde straal).
			constexpr float WindowEnd = 0.2f;
			Scene.AddHitWindow(*Montage, 0.f, WindowEnd, HitTestSocket, HitTestRadius, TickType);
			Scene.UseMoveset({Montage}, {15.f});
			URRCombatComponent* Combat = Scene.Combat;
			const UAnimInstance* AnimInstance = Scene.GetAnimInstance();

			if (!Test.TestTrue(*FString::Printf(TEXT("De aanval start%s"), Kind), Combat->RequestAttack())
				|| !Test.TestTrue(*FString::Printf(TEXT("Het korte raakvenster opent%s"), Kind), Scene.TickUntil([Combat] { return Combat->IsHitWindowOpen(); }, 10)))
			{
				return false;
			}
			Scene.TickUntil([AnimInstance, Montage, WindowEnd] { return AnimInstance->Montage_GetPosition(Montage) >= WindowEnd + 3.f * FrameTime; });
			Test.TestEqual(*FString::Printf(TEXT("Na het venster loopt de aanval nog%s"), Kind), Combat->GetCombatState(), ERRCombatState::Attacking);
			Test.TestFalse(*FString::Printf(TEXT("Na zijn einde is het raakvenster dicht, terwijl de aanval nog loopt%s"), Kind), Combat->IsHitWindowOpen());

			Test.TestTrue(*FString::Printf(TEXT("De aanval loopt af%s"), Kind), Scene.TickUntilFree());
			Test.TestEqual(*FString::Printf(TEXT("Na het venster raakt de vuist de pop niet meer%s"), Kind), GetDamageTaken(*Target), 0.f);
			return true;
		}
	}

	bool HitSweepBridgesLargeStep(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		// Ver buiten MaxWarpDistance: geen warp-doelwit, de aanval speelt zonder warp en de test verplaatst het personage zelf.
		URRCombatComponent* Combat = Scene.Combat;
		const FVector2D TargetLocation(Combat->GetMaxWarpDistance() + 400.0, 0.0);
		ARRTestCombatTarget* Target = Scene.SpawnAt<ARRTestCombatTarget>(TargetLocation);
		UAnimMontage* Montage = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("Het testdoelwit spawnt"), Target) || !Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Montage))
		{
			return false;
		}
		Scene.UseMoveset({Montage}, {9.f});

		if (!Test.TestTrue(TEXT("De aanval start"), Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestNull(TEXT("Het testdoelwit is geen warp-doelwit"), Combat->GetCurrentTarget());
		const int32 InstanceID = GetInstanceID(*Scene.GetAnimInstance(), Montage);

		// Aan beide kanten staat de vuist verder dan de straal plus de capsule: alleen de weg ertussen raakt het doelwit.
		constexpr float Radius = 20.f;
		const double Clearance = 42.0 + Radius + 30.0;
		const FVector2D Before = TargetLocation - FVector2D(Clearance, 0.0);
		const FVector2D After = TargetLocation + FVector2D(Clearance, 0.0);

		if (!MovePlayerSoBoneIsAt(Test, Scene, HitTestSocket, Before, TEXT("voor het doelwit")))
		{
			return false;
		}
		Combat->OpenHitWindow(InstanceID, HitTestSocket, Radius);
		if (!Test.TestTrue(TEXT("Het raakvenster opent"), Combat->IsHitWindowOpen()))
		{
			return false;
		}
		Combat->UpdateHitWindow(InstanceID, HitTestSocket);
		Test.TestEqual(TEXT("Zolang de vuist voor het doelwit blijft, raakt ze niets"), Target->ReceivedHits.Num(), 0);

		// Eén grote stap in één update, zoals bij een lage framerate.
		if (!MovePlayerSoBoneIsAt(Test, Scene, HitTestSocket, After, TEXT("voorbij het doelwit")))
		{
			return false;
		}
		Combat->UpdateHitWindow(InstanceID, HitTestSocket);
		Test.TestEqual(TEXT("De sweep over de hele weg raakt het doelwit dat ertussen stond"), Target->ReceivedHits.Num(), 1);

		Combat->UpdateHitWindow(InstanceID, HitTestSocket);
		Test.TestEqual(TEXT("Een update zonder beweging geeft geen treffer bij"), Target->ReceivedHits.Num(), 1);

		if (MovePlayerSoBoneIsAt(Test, Scene, HitTestSocket, Before, TEXT("terug voor het doelwit")))
		{
			Combat->UpdateHitWindow(InstanceID, HitTestSocket);
			Test.TestEqual(TEXT("Terug door het doelwit in dezelfde slag geeft geen tweede treffer"), Target->ReceivedHits.Num(), 1);
		}

		return true;
	}

	bool HitWindowClosesAtItsEnd(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		const bool bQueued = CheckEarlyHitWindowCloses(Test, CharacterClassPath, EMontageNotifyTickType::Queued);
		const bool bBranchingPoint = CheckEarlyHitWindowCloses(Test, CharacterClassPath, EMontageNotifyTickType::BranchingPoint);
		return bQueued && bBranchingPoint;
	}

	bool HitSweepStopsWhenAttackEnds(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		// Twee doelwitten achter elkaar, ver buiten MaxWarpDistance. Eén sweep van voor het eerste tot voorbij het tweede
		// raakt ze allebei.
		URRCombatComponent* Combat = Scene.Combat;
		const FVector2D FirstLocation(Combat->GetMaxWarpDistance() + 400.0, 0.0);
		const FVector2D SecondLocation = FirstLocation + FVector2D(120.0, 0.0);
		ARRTestCombatTarget* First = Scene.SpawnAt<ARRTestCombatTarget>(FirstLocation);
		ARRTestCombatTarget* Second = Scene.SpawnAt<ARRTestCombatTarget>(SecondLocation);
		UAnimMontage* Montage = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("Het eerste testdoelwit spawnt"), First) || !Test.TestNotNull(TEXT("Het tweede testdoelwit spawnt"), Second)
			|| !Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Montage))
		{
			return false;
		}
		Scene.UseMoveset({Montage}, {9.f});
		UAnimInstance* AnimInstance = Scene.GetAnimInstance();

		constexpr float Radius = 20.f;
		const double Clearance = 42.0 + Radius + 30.0;
		const FVector2D Before = FirstLocation - FVector2D(Clearance, 0.0);
		const FVector2D After = SecondLocation + FVector2D(Clearance, 0.0);

		const auto SweepAcrossBoth = [&]() -> bool {
			const int32 InstanceID = GetInstanceID(*AnimInstance, Montage);
			if (!MovePlayerSoBoneIsAt(Test, Scene, HitTestSocket, Before, TEXT("voor de doelwitten")))
			{
				return false;
			}
			Combat->OpenHitWindow(InstanceID, HitTestSocket, Radius);
			if (!MovePlayerSoBoneIsAt(Test, Scene, HitTestSocket, After, TEXT("voorbij de doelwitten")))
			{
				return false;
			}
			Combat->UpdateHitWindow(InstanceID, HitTestSocket);
			return true;
		};

		// Eerst zonder onderbreking: de sweep raakt allebei. Zonder dit zou de controle hieronder niets bewijzen.
		if (!Test.TestTrue(TEXT("De eerste aanval start"), Combat->RequestAttack()) || !SweepAcrossBoth())
		{
			return false;
		}
		Test.TestEqual(TEXT("Zonder onderbreking raakt één sweep het eerste doelwit"), First->ReceivedHits.Num(), 1);
		Test.TestEqual(TEXT("Zonder onderbreking raakt één sweep ook het tweede doelwit"), Second->ReceivedHits.Num(), 1);
		AnimInstance->Montage_Stop(0.1f, Montage);

		// Nu breekt elk doelwit de aanval af zodra het geraakt wordt, zoals een counter later. Welk het eerst komt, maakt
		// niet uit: na de eerste treffer is de aanval voorbij.
		const auto StopAttack = [AnimInstance, Montage] { AnimInstance->Montage_Stop(0.1f, Montage); };
		First->OnReceivedHit = StopAttack;
		Second->OnReceivedHit = StopAttack;
		if (!Test.TestTrue(TEXT("De tweede aanval start"), Combat->RequestAttack()) || !SweepAcrossBoth())
		{
			return false;
		}
		const int32 NewHits = First->ReceivedHits.Num() + Second->ReceivedHits.Num() - 2;
		Test.TestEqual(TEXT("Breekt de eerste treffer de aanval af, dan krijgt het tweede doelwit niets meer"), NewHits, 1);
		Test.TestEqual(TEXT("De aanval is afgebroken"), Combat->GetCombatState(), ERRCombatState::Free);
		Test.TestFalse(TEXT("Het raakvenster is dicht"), Combat->IsHitWindowOpen());

		return true;
	}

	namespace
	{
		const FName HeadBone(TEXT("head"));

		/** Een raakvenster zoals het in een montage staat. */
		struct FHitWindowTimes
		{
			FName SocketName;
			float Radius = 0.f;
			float Start = 0.f;
			float End = 0.f;
		};

		/** Begin en einde (s) van een notify state in een montage. */
		struct FWindowTimes
		{
			float Start = 0.f;
			float End = 0.f;
		};

		TArray<FHitWindowTimes> GetHitWindows(const UAnimMontage& Montage)
		{
			TArray<FHitWindowTimes> Windows;
			for (const FAnimNotifyEvent& Event : Montage.Notifies)
			{
				if (const URRAnimNotifyState_HitWindow* HitWindow = Cast<URRAnimNotifyState_HitWindow>(Event.NotifyStateClass))
				{
					Windows.Add({HitWindow->SocketName, HitWindow->Radius, Event.GetTriggerTime(), Event.GetEndTriggerTime()});
				}
			}
			return Windows;
		}

		TArray<FWindowTimes> GetComboWindows(const UAnimMontage& Montage)
		{
			TArray<FWindowTimes> Windows;
			for (const FAnimNotifyEvent& Event : Montage.Notifies)
			{
				if (Event.NotifyStateClass && Event.NotifyStateClass->IsA<URRAnimNotifyState_ComboWindow>())
				{
					Windows.Add({Event.GetTriggerTime(), Event.GetEndTriggerTime()});
				}
			}
			return Windows;
		}

		/** De curve DisableFootIK zoals de animatie ze bij het afspelen leest, of null. */
		const FAnimCurveBase* FindDisableFootIKCurve(const UAnimMontage& Montage)
		{
			return Montage.GetCurveData().GetCurveData(DisableFootIKCurveName);
		}

		/**
		 * Zoveel capsulestralen van het personage moet de animatie in haar warp-venster zelf horizontaal afleggen.
		 * Skew Warp (UE 5.9, RootMotionModifier_SkewWarp.cpp) vervormt de root motion van het venster tot het personage op het
		 * doelwit aankomt. Is die root motion bijna nul (onder 2e-4 cm), dan schuift het het personage zelf in een rechte lijn
		 * naar het doelwit. Een animatie die ter plaatse slaat, komt dan toch aan en raakt, dus RealEveryStrikeReachesFarTarget
		 * keurt ze niet af: deze regel moet het doen. Eén capsulestraal is een stap die je ziet. De drie slagen uit de template
		 * leggen elk meer dan het dubbele af (zie DescribeAttackMontage in RealMovesetIsComplete).
		 */
		constexpr double MinWarpRootTravelInCapsuleRadii = 1.0;

		/** Kleinste afstand (cm) die een aanval van Player in haar warp-venster zelf moet afleggen. */
		double GetMinWarpRootTravel(const ARRPlayerCharacter& Player)
		{
			return MinWarpRootTravelInCapsuleRadii * Player.GetCapsuleComponent()->GetScaledCapsuleRadius();
		}

		/**
		 * Horizontale afstand (cm) die de root van Montage zelf aflegt van Start tot End (s), zoals Skew Warp ze leest.
		 * Die meting negeert bEnableRootMotion van de animatie.
		 */
		double GetRootTravel2D(const UAnimMontage& Montage, float Start, float End)
		{
			return UMotionWarpingUtilities::ExtractRootMotionFromAnimation(&Montage, Start, End).GetTranslation().Size2D();
		}

		/** Een aanval heeft een combovenster; een counter staat buiten de combo en heeft er geen. */
		enum class EComboWindowRule : uint8
		{
			Required,
			Forbidden
		};

		/**
		 * Wat de montage van een aanval of counter mist volgens fase 2; leeg als alles klopt. Alle tijden komen uit de montage zelf.
		 * Een lijst in plaats van testfouten, zodat de test met ontregelde kopieën kan nagaan dat de controle elk gebrek ziet.
		 * @param MinWarpRootTravel kleinste afstand (cm) die de animatie in haar warp-venster zelf aflegt (GetMinWarpRootTravel).
		 */
		TArray<FString> FindAttackMontageProblems(const UAnimMontage& Montage, const USkeletalMeshComponent& Mesh, FName WarpTargetName, double MinWarpRootTravel, EComboWindowRule ComboWindowRule = EComboWindowRule::Required)
		{
			// Tijden in een montage zijn floats: een venster dat precies op het begin van het uitfaden eindigt, is op tijd.
			constexpr float Tolerance = 0.001f;
			const float BlendOutStart = GetBlendOutStart(Montage);
			TArray<FString> Problems;

			TArray<FMotionWarpingWindowData> WarpWindows;
			UMotionWarpingUtilities::GetMotionWarpingWindowsForWarpTargetFromAnimation(&Montage, WarpTargetName, WarpWindows);
			if (WarpWindows.Num() != 1)
			{
				Problems.Add(FString::Printf(TEXT("%d warp-vensters voor %s in plaats van één"), WarpWindows.Num(), *WarpTargetName.ToString()));
			}

			// De warp vervormt een stap uit de animatie; zonder root motion of zonder stap is er niets om te vervormen.
			if (!Montage.HasRootMotion())
			{
				Problems.Add(TEXT("de animatie heeft geen root motion"));
			}
			float WarpEnd = 0.f;
			for (const FMotionWarpingWindowData& Warp : WarpWindows)
			{
				WarpEnd = FMath::Max(WarpEnd, Warp.EndTime);
				const double RootTravel = GetRootTravel2D(Montage, Warp.StartTime, Warp.EndTime);
				if (RootTravel < MinWarpRootTravel)
				{
					Problems.Add(FString::Printf(TEXT("de animatie legt in het warp-venster van %.3f tot %.3f s zelf %.1f cm af, minder dan %.1f cm: ze blijft ter plaatse en Skew Warp schuift het personage naar het doelwit"),
						Warp.StartTime, Warp.EndTime, RootTravel, MinWarpRootTravel));
				}
			}

			const TArray<FHitWindowTimes> HitWindows = GetHitWindows(Montage);
			if (HitWindows.IsEmpty())
			{
				Problems.Add(TEXT("geen raakvenster"));
			}
			float LastHitEnd = 0.f;
			for (const FHitWindowTimes& HitWindow : HitWindows)
			{
				LastHitEnd = FMath::Max(LastHitEnd, HitWindow.End);
				if (HitWindow.End > BlendOutStart + Tolerance)
				{
					Problems.Add(FString::Printf(TEXT("het raakvenster van %s sluit op %.3f s, na het begin van het uitfaden op %.3f s"), *HitWindow.SocketName.ToString(), HitWindow.End, BlendOutStart));
				}
				if (!Mesh.DoesSocketExist(HitWindow.SocketName))
				{
					Problems.Add(FString::Printf(TEXT("het raakvenster volgt %s, maar de mesh heeft geen bot of socket met die naam"), *HitWindow.SocketName.ToString()));
				}
			}

			const TArray<FWindowTimes> ComboWindows = GetComboWindows(Montage);
			if (ComboWindows.IsEmpty() && ComboWindowRule == EComboWindowRule::Required)
			{
				Problems.Add(TEXT("geen combovenster"));
			}
			if (!ComboWindows.IsEmpty() && ComboWindowRule == EComboWindowRule::Forbidden)
			{
				Problems.Add(TEXT("wel een combovenster, terwijl deze slag buiten de combo staat"));
			}
			for (const FWindowTimes& ComboWindow : ComboWindows)
			{
				if (ComboWindow.Start < LastHitEnd - Tolerance)
				{
					Problems.Add(FString::Printf(TEXT("het combovenster opent op %.3f s, voor het laatste raakvenster sluit op %.3f s"), ComboWindow.Start, LastHitEnd));
				}
				// Een druk uit de buffer start de volgende slag zodra het combovenster opent. Loopt de warp dan nog, dan komt het
				// personage niet aan.
				if (!WarpWindows.IsEmpty() && ComboWindow.Start < WarpEnd - Tolerance)
				{
					Problems.Add(FString::Printf(TEXT("het combovenster opent op %.3f s, voor het warp-venster eindigt op %.3f s"), ComboWindow.Start, WarpEnd));
				}
				if (ComboWindow.End > BlendOutStart + Tolerance)
				{
					Problems.Add(FString::Printf(TEXT("het combovenster sluit op %.3f s, na het begin van het uitfaden op %.3f s"), ComboWindow.End, BlendOutStart));
				}
			}

			// Zonder de curve, of met een waarde onder 1, houdt de voet-IK van ABP_Unarmed tijdens de slag een voet bij de grond.
			if (!FindDisableFootIKCurve(Montage))
			{
				Problems.Add(FString::Printf(TEXT("geen curve %s"), *DisableFootIKCurveName.ToString()));
			}
			else
			{
				for (float Time = 0.f; Time <= BlendOutStart; Time += FrameTime)
				{
					const float Value = Montage.EvaluateCurveData(DisableFootIKCurveName, FAnimExtractContext(static_cast<double>(Time)));
					if (Value < 0.99f)
					{
						Problems.Add(FString::Printf(TEXT("%s staat op %.3f s op %.2f in plaats van 1"), *DisableFootIKCurveName.ToString(), Time, Value));
						break;
					}
				}
			}

			return Problems;
		}

		/** De instellingen van het eerste Motion Warping-venster van Montage voor WarpTargetName, of null. */
		const URootMotionModifier_Warp* FindWarpModifier(const UAnimMontage& Montage, FName WarpTargetName)
		{
			TArray<FMotionWarpingWindowData> WarpWindows;
			UMotionWarpingUtilities::GetMotionWarpingWindowsForWarpTargetFromAnimation(&Montage, WarpTargetName, WarpWindows);
			return WarpWindows.IsEmpty() ? nullptr : Cast<URootMotionModifier_Warp>(WarpWindows[0].AnimNotify->RootMotionModifier);
		}

		/**
		 * Wat er mis is met de draai naar het doelwit; leeg als alles klopt. Een slag recht vooruit draait vroeg: de draai is klaar voor
		 * hij raakt (RealEarlyTurnOnTargetSwitch meet dat). Een draai-aanval houdt Slerp, want haar draai zit in de animatie.
		 */
		TArray<FString> FindWarpTurnProblems(const UAnimMontage& Montage, FName WarpTargetName, bool bTurnAttack)
		{
			const URootMotionModifier_Warp* Modifier = FindWarpModifier(Montage, WarpTargetName);
			if (!Modifier)
			{
				return {TEXT("geen warp-venster om mee te draaien")};
			}

			TArray<FString> Problems;
			const FString Method = StaticEnum<EMotionWarpRotationMethod>()->GetNameStringByValue(static_cast<int64>(Modifier->RotationMethod));
			if (bTurnAttack)
			{
				if (Modifier->RotationMethod != EMotionWarpRotationMethod::Slerp)
				{
					Problems.Add(FString::Printf(TEXT("een draai-aanval draait met %s in plaats van Slerp"), *Method));
				}
				return Problems;
			}
			if (Modifier->RotationMethod != EMotionWarpRotationMethod::SlerpWithClampedRate)
			{
				Problems.Add(FString::Printf(TEXT("de slag draait niet vroeg: %s in plaats van SlerpWithClampedRate"), *Method));
			}
			if (Modifier->WarpRotationTimeMultiplier <= 0.f || Modifier->WarpRotationTimeMultiplier >= 1.f)
			{
				Problems.Add(FString::Printf(TEXT("de slag draait niet vroeg: WarpRotationTimeMultiplier is %.3f, niet tussen 0 en 1"), Modifier->WarpRotationTimeMultiplier));
			}
			if (Modifier->WarpMaxRotationRate <= 0.f)
			{
				Problems.Add(FString::Printf(TEXT("de draai heeft geen grens: WarpMaxRotationRate is %.0f"), Modifier->WarpMaxRotationRate));
			}
			return Problems;
		}

		/** Korte beschrijving van de vensters van een montage, voor het testverslag. */
		FString DescribeAttackMontage(const UAnimMontage& Montage, FName WarpTargetName)
		{
			FString Description = FString::Printf(TEXT("%s: lengte %.3f s, uitfaden vanaf %.3f s"), *Montage.GetName(), Montage.GetPlayLength(), GetBlendOutStart(Montage));
			TArray<FMotionWarpingWindowData> WarpWindows;
			UMotionWarpingUtilities::GetMotionWarpingWindowsForWarpTargetFromAnimation(&Montage, WarpTargetName, WarpWindows);
			for (const FMotionWarpingWindowData& Warp : WarpWindows)
			{
				Description += FString::Printf(TEXT(", warp %.3f tot %.3f (de root legt daarin zelf %.1f cm af)"), Warp.StartTime, Warp.EndTime, GetRootTravel2D(Montage, Warp.StartTime, Warp.EndTime));
			}
			for (const FHitWindowTimes& HitWindow : GetHitWindows(Montage))
			{
				Description += FString::Printf(TEXT(", raakvenster %s %.3f tot %.3f (straal %.0f cm)"), *HitWindow.SocketName.ToString(), HitWindow.Start, HitWindow.End, HitWindow.Radius);
			}
			for (const FWindowTimes& ComboWindow : GetComboWindows(Montage))
			{
				Description += FString::Printf(TEXT(", combovenster %.3f tot %.3f"), ComboWindow.Start, ComboWindow.End);
			}
			if (const URootMotionModifier_Warp* Modifier = FindWarpModifier(Montage, WarpTargetName))
			{
				Description += FString::Printf(TEXT(", draai %s x %.3f tot %.0f graden/s"), *StaticEnum<EMotionWarpRotationMethod>()->GetNameStringByValue(static_cast<int64>(Modifier->RotationMethod)),
					Modifier->WarpRotationTimeMultiplier, Modifier->WarpMaxRotationRate);
			}
			Description += FindDisableFootIKCurve(Montage) ? TEXT(", met DisableFootIK") : TEXT(", zonder DisableFootIK");
			return Description;
		}

		/** Kopie van Source om in de test te ontregelen. Het echte asset verandert niet; de kopie leeft zolang de scène. */
		UAnimMontage* CopyMontage(FCombatTestScene& Scene, const UAnimMontage& Source)
		{
			const FName Name = MakeUniqueObjectName(GetTransientPackage(), UAnimMontage::StaticClass(), TEXT("RRTestBrokenMontage"));
			UAnimMontage* Copy = DuplicateObject<UAnimMontage>(&Source, GetTransientPackage(), Name);
			// Zonder RF_Standalone (dat de kopie van het asset overneemt) blijft ze niet achter in een open editor.
			Copy->ClearFlags(RF_Public | RF_Standalone);
			Scene.TestObjects.Emplace(Copy);
			return Copy;
		}

		/** Kopie van Source om in de test te ontregelen, zoals CopyMontage. */
		URRMoveset* CopyMoveset(FCombatTestScene& Scene, const URRMoveset& Source)
		{
			const FName Name = MakeUniqueObjectName(GetTransientPackage(), URRMoveset::StaticClass(), TEXT("RRTestBrokenMoveset"));
			URRMoveset* Copy = DuplicateObject<URRMoveset>(&Source, GetTransientPackage(), Name);
			Copy->ClearFlags(RF_Public | RF_Standalone);
			Scene.TestObjects.Emplace(Copy);
			return Copy;
		}

		/** Zet de draai-instellingen op het warp-venster van Montage (een kopie). @return false als er geen venster is. */
		bool SetWarpTurn(UAnimMontage& Montage, FName WarpTargetName, EMotionWarpRotationMethod Method, float TimeMultiplier, float MaxRotationRate)
		{
			const URootMotionModifier_Warp* Original = FindWarpModifier(Montage, WarpTargetName);
			FAnimNotifyEvent* Event = Montage.Notifies.FindByPredicate([Original](const FAnimNotifyEvent& Candidate) {
				const UAnimNotifyState_MotionWarping* Warp = Cast<UAnimNotifyState_MotionWarping>(Candidate.NotifyStateClass);
				return Original && Warp && Warp->RootMotionModifier == Original;
			});
			if (!Event)
			{
				return false;
			}

			// Een eigen notify-object met een eigen modifier, zodat de echte montage haar instellingen houdt.
			UAnimNotifyState_MotionWarping* Own = DuplicateObject<UAnimNotifyState_MotionWarping>(CastChecked<UAnimNotifyState_MotionWarping>(Event->NotifyStateClass), &Montage);
			URootMotionModifier_Warp* Modifier = Cast<URootMotionModifier_Warp>(Own->RootMotionModifier);
			if (!Modifier || Modifier == Original)
			{
				return false;
			}
			Modifier->RotationMethod = Method;
			Modifier->WarpRotationTimeMultiplier = TimeMultiplier;
			Modifier->WarpMaxRotationRate = MaxRotationRate;
			Event->NotifyStateClass = Own;
			Montage.RefreshCacheData();
			return true;
		}

		/** Naam van de kopieën van een animatie, in het transient package. */
		const TCHAR* const TestSequenceCopyName = TEXT("RRTestSequenceCopy");

		/**
		 * Een animatie kopiëren in de editor vraagt haar compressie aan voor het subobject AssetImportData van de kopie geladen
		 * is; de compressie laadt het dan zelf en meldt dat als waarschuwing. Alleen die melding over de eigen kopieën telt niet.
		 */
		void ExpectSequenceCopyWarnings(FAutomationTestBase& Test)
		{
			Test.AddExpectedMessagePlain(FString::Printf(TEXT("EnsureDependenciesAreLoaded: [ConditionalPostLoad Dependency] /Engine/Transient.%s"), TestSequenceCopyName),
				ELogVerbosity::Warning, EAutomationExpectedMessageFlags::Contains, -1);
		}

		/**
		 * Vervangt elke animatie in Montage (een kopie) door een eigen kopie waarop Edit loopt, zodat het echte asset ongewijzigd
		 * blijft. @return false als de montage geen animatie heeft of Edit faalt.
		 */
		bool EditSequenceCopies(FCombatTestScene& Scene, UAnimMontage& Montage, TFunctionRef<bool(UAnimSequence&)> Edit)
		{
			bool bEdited = false;
			for (FSlotAnimationTrack& Slot : Montage.SlotAnimTracks)
			{
				for (FAnimSegment& Segment : Slot.AnimTrack.AnimSegments)
				{
					const UAnimSequence* Sequence = Cast<UAnimSequence>(Segment.GetAnimReference());
					if (!Sequence)
					{
						continue;
					}
					const FName Name = MakeUniqueObjectName(GetTransientPackage(), UAnimSequence::StaticClass(), TestSequenceCopyName);
					UAnimSequence* SequenceCopy = DuplicateObject<UAnimSequence>(Sequence, GetTransientPackage(), Name);
					SequenceCopy->ClearFlags(RF_Public | RF_Standalone);
					Scene.TestObjects.Emplace(SequenceCopy);
					if (!Edit(*SequenceCopy))
					{
						return false;
					}
					Segment.SetAnimReference(SequenceCopy);
					bEdited = true;
				}
			}
			return bEdited;
		}

		bool DisableRootMotion(UAnimSequence& Sequence)
		{
			Sequence.bEnableRootMotion = false;
			return true;
		}

		/**
		 * Zet de root over de hele animatie op zijn plek in de eerste key: root motion blijft aan, maar de animatie legt geen
		 * afstand af. Zo ziet een export die ter plaatse blijft eruit.
		 */
		bool FlattenRootTranslation(UAnimSequence& Sequence)
		{
#if WITH_EDITOR
			const USkeleton* Skeleton = Sequence.GetSkeleton();
			const IAnimationDataModel* Model = Sequence.GetDataModel();
			if (!Skeleton || !Model || !Sequence.bEnableRootMotion)
			{
				return false;
			}
			const FName RootName = Skeleton->GetReferenceSkeleton().GetBoneName(0);
			TArray<FTransform> Keys;
			Model->GetBoneTrackTransforms(RootName, Keys);
			if (Keys.IsEmpty())
			{
				return false;
			}
			TArray<FVector> Positions;
			TArray<FQuat> Rotations;
			TArray<FVector> Scales;
			for (const FTransform& Key : Keys)
			{
				Positions.Add(Keys[0].GetTranslation());
				Rotations.Add(Key.GetRotation());
				Scales.Add(Key.GetScale3D());
			}
			return Sequence.GetController().SetBoneTrackKeys(RootName, Positions, Rotations, Scales, false);
#else
			return false;
#endif
		}

		/** Laat een notify state in Montage lopen van Start tot End (s). */
		void MoveWindow(UAnimMontage& Montage, FAnimNotifyEvent& Event, float Start, float End)
		{
			Event.Link(&Montage, Start);
			Event.SetDuration(End - Start);
			Event.EndLink.Link(&Montage, End);
		}

		FAnimNotifyEvent* FindNotifyEvent(UAnimMontage& Montage, TFunctionRef<bool(const FAnimNotifyEvent&)> Predicate)
		{
			return Montage.Notifies.FindByPredicate(Predicate);
		}

		bool IsHitWindowEvent(const FAnimNotifyEvent& Event)
		{
			return Event.NotifyStateClass && Event.NotifyStateClass->IsA<URRAnimNotifyState_HitWindow>();
		}

		bool IsComboWindowEvent(const FAnimNotifyEvent& Event)
		{
			return Event.NotifyStateClass && Event.NotifyStateClass->IsA<URRAnimNotifyState_ComboWindow>();
		}

		/** Einde (s) van het laatste Motion Warping-venster in Montage, of een negatief getal zonder venster. */
		float GetLastWarpEnd(const UAnimMontage& Montage)
		{
			TArray<FMotionWarpingWindowData> WarpWindows;
			UMotionWarpingUtilities::GetMotionWarpingWindowsFromAnimation(&Montage, WarpWindows);
			float WarpEnd = -1.f;
			for (const FMotionWarpingWindowData& Warp : WarpWindows)
			{
				WarpEnd = FMath::Max(WarpEnd, Warp.EndTime);
			}
			return WarpEnd;
		}

		/** Laat het combovenster van Montage (een kopie) 0,1 s voor het einde van de warp openen. @return false als dat niet kan. */
		bool OpenComboWindowBeforeWarpEnds(UAnimMontage& Montage)
		{
			constexpr float Early = 0.1f;
			const float WarpEnd = GetLastWarpEnd(Montage);
			FAnimNotifyEvent* ComboWindow = FindNotifyEvent(Montage, IsComboWindowEvent);
			if (!ComboWindow || WarpEnd <= Early)
			{
				return false;
			}
			MoveWindow(Montage, *ComboWindow, WarpEnd - Early, ComboWindow->GetEndTriggerTime());
			Montage.RefreshCacheData();
			return true;
		}

		/**
		 * De controle van de montages bewaakt zichzelf: elke ontregelde kopie van Source moet het gebrek geven dat bij die
		 * ontregeling hoort. Een kopie kan ook een ander gebrek geven (een raakvenster dat later sluit, laat het combovenster
		 * te vroeg openen), maar telt pas als haar eigen controle het ziet.
		 */
		void CheckProblemsAreSeen(FAutomationTestBase& Test, FCombatTestScene& Scene, const UAnimMontage& Source, const USkeletalMeshComponent& Mesh, FName WarpTargetName, double MinWarpRootTravel,
			EComboWindowRule ComboWindowRule = EComboWindowRule::Required)
		{
			const auto Expect = [&](const TCHAR* What, const TCHAR* ExpectedProblem, TFunctionRef<bool(UAnimMontage&)> Break) {
				UAnimMontage* Copy = CopyMontage(Scene, Source);
				if (!Test.TestTrue(*FString::Printf(TEXT("Een montage %s is te maken uit een kopie"), What), Break(*Copy)))
				{
					return;
				}
				Copy->RefreshCacheData();
				const TArray<FString> Problems = FindAttackMontageProblems(*Copy, Mesh, WarpTargetName, MinWarpRootTravel, ComboWindowRule);
				const bool bSeen = Problems.ContainsByPredicate([ExpectedProblem](const FString& Problem) { return Problem.Contains(ExpectedProblem); });
				Test.TestTrue(*FString::Printf(TEXT("De controle ziet een montage %s (gezien: %s)"), What, *FString::Join(Problems, TEXT("; "))), bSeen);
			};

			// Zonder ontregeling ziet de controle niets: elk gebrek hieronder komt van de ontregeling.
			Test.TestTrue(TEXT("Een ongewijzigde kopie van de echte montage heeft geen gebreken"), FindAttackMontageProblems(*CopyMontage(Scene, Source), Mesh, WarpTargetName, MinWarpRootTravel, ComboWindowRule).IsEmpty());

			const float BlendOutStart = GetBlendOutStart(Source);
			const float PlayLength = Source.GetPlayLength();

			// De curves die de animatie afspeelt, zijn alleen langs GetCurveData te bereiken. Het gaat om een kopie.
			const auto MutableCurves = [](UAnimMontage& Montage) -> FRawCurveTracks& { return const_cast<FRawCurveTracks&>(Montage.GetCurveData()); };
			Expect(TEXT("zonder curve DisableFootIK"), TEXT("geen curve"), [&](UAnimMontage& Copy) { return MutableCurves(Copy).DeleteCurveData(DisableFootIKCurveName); });
			Expect(TEXT("met DisableFootIK op een half"), TEXT("DisableFootIK staat op"), [&](UAnimMontage& Copy) {
				FFloatCurve* Curve = static_cast<FFloatCurve*>(MutableCurves(Copy).GetCurveData(DisableFootIKCurveName));
				if (!Curve)
				{
					return false;
				}
				Curve->FloatCurve.Reset();
				Curve->FloatCurve.AddKey(0.f, 0.5f);
				return true;
			});

			Expect(TEXT("met een tweede warp-venster"), TEXT("warp-vensters voor"), [&](UAnimMontage& Copy) {
				TArray<FMotionWarpingWindowData> WarpWindows;
				UMotionWarpingUtilities::GetMotionWarpingWindowsForWarpTargetFromAnimation(&Copy, WarpTargetName, WarpWindows);
				const FAnimNotifyEvent* Warp = WarpWindows.IsEmpty() ? nullptr : FindNotifyEvent(Copy, [&WarpWindows](const FAnimNotifyEvent& Event) { return Event.NotifyStateClass.Get() == WarpWindows[0].AnimNotify.Get(); });
				if (!Warp)
				{
					return false;
				}
				const FAnimNotifyEvent Extra = *Warp;
				Copy.Notifies.Add(Extra);
				return true;
			});

			// Root motion uit: het personage krijgt geen stap, ook niet met een warp-venster.
			Expect(TEXT("zonder root motion"), TEXT("geen root motion"), [&](UAnimMontage& Copy) { return EditSequenceCopies(Scene, Copy, DisableRootMotion); });
			// Root motion aan, maar de root blijft op zijn plek: Skew Warp schuift het personage dan zelf naar het doelwit.
			Expect(TEXT("met een animatie die in haar warp-venster ter plaatse blijft"), TEXT("Skew Warp schuift"), [&](UAnimMontage& Copy) {
				return EditSequenceCopies(Scene, Copy, FlattenRootTranslation) && Copy.HasRootMotion();
			});

			Expect(TEXT("zonder raakvenster"), TEXT("geen raakvenster"), [](UAnimMontage& Copy) { return Copy.Notifies.RemoveAll(IsHitWindowEvent) > 0; });
			Expect(TEXT("met een raakvenster dat na het begin van het uitfaden sluit"), TEXT("het raakvenster van"), [&](UAnimMontage& Copy) {
				FAnimNotifyEvent* HitWindow = FindNotifyEvent(Copy, IsHitWindowEvent);
				const float LateEnd = FMath::Min(BlendOutStart + 0.05f, PlayLength);
				if (!HitWindow || LateEnd <= BlendOutStart)
				{
					return false;
				}
				MoveWindow(Copy, *HitWindow, HitWindow->GetTime(), LateEnd);
				return true;
			});
			Expect(TEXT("met een raakvenster op een bot dat de mesh niet heeft"), TEXT("maar de mesh heeft geen bot"), [](UAnimMontage& Copy) {
				FAnimNotifyEvent* HitWindow = FindNotifyEvent(Copy, IsHitWindowEvent);
				if (!HitWindow)
				{
					return false;
				}
				// Een eigen notify-object, zodat de echte montage haar bot houdt.
				URRAnimNotifyState_HitWindow* Renamed = DuplicateObject<URRAnimNotifyState_HitWindow>(CastChecked<URRAnimNotifyState_HitWindow>(HitWindow->NotifyStateClass), &Copy);
				Renamed->SocketName = TEXT("RRGeenBot");
				HitWindow->NotifyStateClass = Renamed;
				return true;
			});

			if (ComboWindowRule == EComboWindowRule::Forbidden)
			{
				Expect(TEXT("met een combovenster"), TEXT("wel een combovenster"), [&](UAnimMontage& Copy) {
					FAnimNotifyEvent& Event = Copy.Notifies.AddDefaulted_GetRef();
					Event.NotifyName = TEXT("RRComboWindow");
					Event.NotifyStateClass = NewObject<URRAnimNotifyState_ComboWindow>(&Copy);
					MoveWindow(Copy, Event, BlendOutStart - 0.1f, BlendOutStart);
					return true;
				});
				return;
			}

			Expect(TEXT("met een combovenster dat opent voor het warp-venster eindigt"), TEXT("voor het warp-venster eindigt"), OpenComboWindowBeforeWarpEnds);
			Expect(TEXT("zonder combovenster"), TEXT("geen combovenster"), [](UAnimMontage& Copy) { return Copy.Notifies.RemoveAll(IsComboWindowEvent) > 0; });
			Expect(TEXT("met een combovenster dat opent voor het raakvenster sluit"), TEXT("het combovenster opent op"), [&](UAnimMontage& Copy) {
				FAnimNotifyEvent* ComboWindow = FindNotifyEvent(Copy, IsComboWindowEvent);
				float LastHitEnd = 0.f;
				for (const FHitWindowTimes& HitWindow : GetHitWindows(Copy))
				{
					LastHitEnd = FMath::Max(LastHitEnd, HitWindow.End);
				}
				if (!ComboWindow || LastHitEnd <= 0.1f)
				{
					return false;
				}
				MoveWindow(Copy, *ComboWindow, LastHitEnd - 0.1f, ComboWindow->GetEndTriggerTime());
				return true;
			});
			Expect(TEXT("met een combovenster dat na het begin van het uitfaden sluit"), TEXT("het combovenster sluit op"), [&](UAnimMontage& Copy) {
				FAnimNotifyEvent* ComboWindow = FindNotifyEvent(Copy, IsComboWindowEvent);
				if (!ComboWindow || PlayLength <= BlendOutStart)
				{
					return false;
				}
				MoveWindow(Copy, *ComboWindow, ComboWindow->GetTime(), PlayLength);
				return true;
			});
		}

		/** Zoals CheckProblemsAreSeen, voor de draai naar het doelwit van Source (FindWarpTurnProblems). */
		void CheckWarpTurnProblemsAreSeen(FAutomationTestBase& Test, FCombatTestScene& Scene, const UAnimMontage& Source, FName WarpTargetName, bool bTurnAttack)
		{
			const auto Expect = [&](const TCHAR* What, const TCHAR* ExpectedProblem, EMotionWarpRotationMethod Method, float TimeMultiplier, float MaxRotationRate) {
				UAnimMontage* Copy = CopyMontage(Scene, Source);
				if (!Test.TestTrue(*FString::Printf(TEXT("%s: een kopie %s is te maken"), *Source.GetName(), What), SetWarpTurn(*Copy, WarpTargetName, Method, TimeMultiplier, MaxRotationRate)))
				{
					return;
				}
				const TArray<FString> Problems = FindWarpTurnProblems(*Copy, WarpTargetName, bTurnAttack);
				Test.TestTrue(*FString::Printf(TEXT("%s: de controle ziet een kopie %s (gezien: %s)"), *Source.GetName(), What, *FString::Join(Problems, TEXT("; "))),
					Problems.Num() == 1 && Problems[0].Contains(ExpectedProblem));
				Test.TestTrue(*FString::Printf(TEXT("%s: de echte montage bleef zoals ze was"), *Source.GetName()), FindWarpTurnProblems(Source, WarpTargetName, bTurnAttack).IsEmpty());
			};
			constexpr float Early = 0.5f;
			constexpr float Rate = 500.f;
			if (bTurnAttack)
			{
				Expect(TEXT("die vroeg draait"), TEXT("in plaats van Slerp"), EMotionWarpRotationMethod::SlerpWithClampedRate, Early, Rate);
				return;
			}
			Expect(TEXT("met Slerp"), TEXT("in plaats van SlerpWithClampedRate"), EMotionWarpRotationMethod::Slerp, Early, Rate);
			Expect(TEXT("die over het hele venster draait"), TEXT("WarpRotationTimeMultiplier"), EMotionWarpRotationMethod::SlerpWithClampedRate, 1.f, Rate);
			Expect(TEXT("zonder grens op de draaisnelheid"), TEXT("WarpMaxRotationRate"), EMotionWarpRotationMethod::SlerpWithClampedRate, Early, 0.f);
		}

		using FDummyMontageMap = TMap<ERRHitDirection, TObjectPtr<UAnimMontage>>;

		/**
		 * De montagelijst PropertyName van de pop (HitReactionMontages of DefeatMontages), zoals de Blueprint ze vult.
		 * De lijsten zijn protected; de test leest ze via reflectie, zoals RRTrainingDummyTests.cpp.
		 */
		FDummyMontageMap* FindDummyMontages(FAutomationTestBase& Test, ARRTrainingDummy& Dummy, const TCHAR* PropertyName)
		{
			const FMapProperty* Property = FindFProperty<FMapProperty>(ARRTrainingDummy::StaticClass(), PropertyName);
			if (!Test.TestNotNull(*FString::Printf(TEXT("De pop heeft de montagelijst %s"), PropertyName), Property))
			{
				return nullptr;
			}
			return Property->ContainerPtrToValuePtr<FDummyMontageMap>(&Dummy);
		}

		UAnimMontage* FindDummyMontage(const FDummyMontageMap* Montages, ERRHitDirection Direction)
		{
			const TObjectPtr<UAnimMontage>* Montage = Montages ? Montages->Find(Direction) : nullptr;
			return Montage ? Montage->Get() : nullptr;
		}

		/** RecoverDelay van de pop, zoals de Blueprint het zet. Negatief als de property ontbreekt. */
		float GetRecoverDelay(FAutomationTestBase& Test, const ARRTrainingDummy& Dummy)
		{
			const FFloatProperty* Property = FindFProperty<FFloatProperty>(ARRTrainingDummy::StaticClass(), TEXT("RecoverDelay"));
			if (!Test.TestNotNull(TEXT("De pop heeft RecoverDelay"), Property))
			{
				return -1.f;
			}
			return Property->GetPropertyValue_InContainer(&Dummy);
		}

		FVector GetBoneInComponent(const USkeletalMeshComponent& Mesh, FName Bone)
		{
			return Mesh.GetSocketTransform(Bone, RTS_Component).GetLocation();
		}

		/** Kortste afstand (cm) van de baan From-To tot de rand van Capsule. Nul of minder: de baan raakt de capsule. */
		double GetGapToCapsule(const FVector& From, const FVector& To, const UCapsuleComponent& Capsule)
		{
			const FVector Center = Capsule.GetComponentLocation();
			const FVector HalfAxis = Capsule.GetUpVector() * (Capsule.GetScaledCapsuleHalfHeight() - Capsule.GetScaledCapsuleRadius());
			FVector OnPath;
			FVector OnAxis;
			FMath::SegmentDistToSegmentSafe(From, To, Center - HalfAxis, Center + HalfAxis, OnPath, OnAxis);
			return FVector::Dist(OnPath, OnAxis) - Capsule.GetScaledCapsuleRadius();
		}
	}

	bool RealMovesetIsComplete(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		const URRMoveset* Moveset = Scene.Combat->GetMoveset();
		if (!Test.TestNotNull(TEXT("Het personage heeft een moveset"), Moveset))
		{
			return false;
		}
		Test.TestEqual(TEXT("De moveset heeft drie stappen"), Moveset->GetNumSteps(), 3);

		const USkeletalMeshComponent& Mesh = *Scene.Player->GetMesh();
		const FName WarpTargetName = Scene.Combat->GetAttackWarpTargetName();
		const double MinWarpRootTravel = GetMinWarpRootTravel(*Scene.Player);
		Test.AddInfo(FString::Printf(TEXT("Een aanval moet in haar warp-venster zelf minstens %.1f cm afleggen (%.1f keer de capsulestraal)."), MinWarpRootTravel, MinWarpRootTravelInCapsuleRadii));
		ExpectSequenceCopyWarnings(Test);
		const UAnimMontage* TurnSource = nullptr;
		for (int32 Step = 0; Step < Moveset->GetNumSteps(); ++Step)
		{
			const TArray<FRRAttackDefinition>& Attacks = Moveset->ComboSteps[Step].Attacks;
			Test.TestFalse(*FString::Printf(TEXT("Stap %d heeft een aanval"), Step), Attacks.IsEmpty());
			for (const FRRAttackDefinition& Attack : Attacks)
			{
				const UAnimMontage* Montage = Attack.Montage;
				if (!Test.TestNotNull(*FString::Printf(TEXT("Elke aanval van stap %d heeft een montage"), Step), Montage))
				{
					continue;
				}
				const FRRAttackConditions& Conditions = Attack.Conditions;
				Test.AddInfo(FString::Printf(TEXT("Stap %d: %s, schade %.0f, afstand %.0f tot %.0f cm, hoek %.0f tot %.0f graden, aanvalsafstand %.0f cm."), Step,
					*DescribeAttackMontage(*Montage, WarpTargetName), Attack.Damage, Conditions.MinTargetDistance, Conditions.MaxTargetDistance, Conditions.MinTargetAngle,
					Conditions.MaxTargetAngle, GetStandOff(*Scene.Combat, Attack)));
				for (const FString& Problem : FindAttackMontageProblems(*Montage, Mesh, WarpTargetName, MinWarpRootTravel))
				{
					Test.AddError(FString::Printf(TEXT("Stap %d, %s: %s."), Step, *Montage->GetName(), *Problem));
				}
				const bool bTurnAttack = HasDirectionCondition(Attack);
				for (const FString& Problem : FindWarpTurnProblems(*Montage, WarpTargetName, bTurnAttack))
				{
					Test.AddError(FString::Printf(TEXT("Stap %d, %s: %s."), Step, *Montage->GetName(), *Problem));
				}
				if (bTurnAttack && !TurnSource)
				{
					TurnSource = Montage;
				}
			}
		}

		const UAnimMontage* Source = Scene.GetFirstAttackMontage(Test);
		if (!Source)
		{
			return false;
		}
		CheckProblemsAreSeen(Test, Scene, *Source, Mesh, WarpTargetName, MinWarpRootTravel);
		CheckWarpTurnProblemsAreSeen(Test, Scene, *Source, WarpTargetName, false);
		if (Test.TestNotNull(TEXT("De moveset heeft een draai-aanval"), TurnSource))
		{
			CheckWarpTurnProblemsAreSeen(Test, Scene, *TurnSource, WarpTargetName, true);
		}

		return true;
	}

	bool RealComboHitsDummy(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		URRCombatComponent* Combat = Scene.Combat;
		const URRMoveset* Moveset = Combat->GetMoveset();
		if (!Test.TestNotNull(TEXT("Het personage heeft een moveset"), Moveset) || !Test.TestEqual(TEXT("De moveset heeft drie stappen"), Moveset->GetNumSteps(), 3))
		{
			return false;
		}
		const int32 NumSteps = Moveset->GetNumSteps();

		// De pop kijkt naar het personage: elke slag komt van voor.
		ARRTrainingDummy* Dummy = Scene.SpawnTrainingDummyAt(Test, FVector2D(300.0, 0.0), 180.0);
		if (!Dummy)
		{
			return false;
		}
		const FDummyMontageMap* Reactions = FindDummyMontages(Test, *Dummy, TEXT("HitReactionMontages"));
		const UAnimMontage* FrontReaction = FindDummyMontage(Reactions, ERRHitDirection::Front);
		const UAnimMontage* BackReaction = FindDummyMontage(Reactions, ERRHitDirection::Back);
		const UAnimInstance* DummyAnimInstance = Dummy->GetMesh()->GetAnimInstance();
		if (!Test.TestNotNull(TEXT("De pop heeft een reactie van voor"), FrontReaction) || !Test.TestNotNull(TEXT("De pop kan montages spelen"), DummyAnimInstance))
		{
			return false;
		}

		float TotalDamage = 0.f;
		for (int32 Step = 0; Step < NumSteps; ++Step)
		{
			const FRRAttackDefinition* Attack = GetStepAttack(Moveset, Step);
			TotalDamage += Attack ? Attack->Damage : 0.f;
		}
		// De pop moet de drie slagen overleven, zodat elke treffer een reactie geeft, ook als de schade later anders wordt afgesteld.
		Dummy->GetHealthComponent()->SetMaxHealth(2.f * TotalDamage);
		if (!Test.TestTrue(TEXT("De pop overleeft de drie slagen, zodat elke treffer een reactie geeft"), TotalDamage < Dummy->GetHealthComponent()->GetMaxHealth()))
		{
			return false;
		}

		const URRHealthTestListener* Events = ListenTo(Scene, *Dummy);
		const UAnimInstance* AnimInstance = Scene.GetAnimInstance();
		const float BufferDuration = Combat->GetInputBufferDuration();
		float ExpectedDamage = 0.f;

		if (!Test.TestTrue(TEXT("De eerste druk start de aanval"), Combat->RequestAttack()))
		{
			return false;
		}
		for (int32 Step = 0; Step < NumSteps; ++Step)
		{
			const int32 Strike = Step + 1;
			Test.TestEqual(*FString::Printf(TEXT("Slag %d is stap %d"), Strike, Step), Combat->GetComboStep(), Step);
			const FRRAttackDefinition* Attack = FindPlayingAttack(*AnimInstance, *Moveset, Step);
			if (!Test.TestNotNull(*FString::Printf(TEXT("Slag %d speelt een montage van stap %d"), Strike, Step), Attack))
			{
				return false;
			}
			const UAnimMontage* Montage = Attack->Montage;
			ExpectedDamage += Attack->Damage;

			// De speler drukt de volgende slag te vroeg, voor het combovenster opent, maar binnen de buffertijd.
			const bool bLastStrike = Step == NumSteps - 1;
			const TArray<FWindowTimes> ComboWindows = GetComboWindows(*Montage);
			if (!bLastStrike && !Test.TestFalse(*FString::Printf(TEXT("%s heeft een combovenster"), *Montage->GetName()), ComboWindows.IsEmpty()))
			{
				return false;
			}
			const float WindowStart = bLastStrike ? 0.f : ComboWindows[0].Start;
			const float PressTime = FMath::Max(WindowStart - 0.5f * BufferDuration, FrameTime);

			bool bPressed = bLastStrike;
			bool bHit = false;
			float LastPosition = 0.f;
			for (int32 Frame = 0; Frame < MaxAttackFrames && Combat->GetComboStep() == Step && Combat->GetCombatState() == ERRCombatState::Attacking; ++Frame)
			{
				LastPosition = AnimInstance->Montage_GetPosition(Montage);
				if (!bPressed && LastPosition >= PressTime)
				{
					bPressed = true;
					Test.TestFalse(*FString::Printf(TEXT("Bij de druk na slag %d is het combovenster nog dicht"), Strike), Combat->IsComboWindowOpen());
					Test.TestFalse(*FString::Printf(TEXT("De druk na slag %d wacht in de buffer"), Strike), Combat->RequestAttack());
				}

				Scene.TestWorld.Tick(1, FrameTime);

				if (!bHit && Events->ChangedCount >= Strike)
				{
					bHit = true;
					Test.TestTrue(*FString::Printf(TEXT("Na treffer %d speelt de pop de reactie van voor"), Strike), DummyAnimInstance->Montage_IsActive(FrontReaction));
					Test.TestTrue(*FString::Printf(TEXT("De reactie op treffer %d begint opnieuw"), Strike), DummyAnimInstance->Montage_GetPosition(FrontReaction) <= 2.f * FrameTime);
					Test.TestFalse(*FString::Printf(TEXT("Na treffer %d speelt de reactie van achter niet"), Strike), BackReaction && DummyAnimInstance->Montage_IsActive(BackReaction));
				}
			}
			Test.TestTrue(*FString::Printf(TEXT("Slag %d raakt de pop"), Strike), bHit);
			Test.TestEqual(*FString::Printf(TEXT("Slag %d raakt de pop één keer"), Strike), Events->ChangedCount, Strike);

			if (!bLastStrike)
			{
				// De slag raakte voor de volgende begon: het combovenster opent pas na het raakvenster.
				if (!Test.TestEqual(*FString::Printf(TEXT("De gebufferde druk start na slag %d de volgende stap"), Strike), Combat->GetComboStep(), Step + 1))
				{
					return false;
				}
				Test.TestTrue(*FString::Printf(TEXT("Slag %d start zodra het combovenster van slag %d opent"), Strike + 1, Strike), LastPosition < WindowStart);
				Test.TestTrue(*FString::Printf(TEXT("Slag %d start niet voor het combovenster van slag %d"), Strike + 1, Strike), LastPosition + 2.f * FrameTime >= WindowStart);
			}
		}

		Test.TestTrue(TEXT("De laatste slag loopt af"), Scene.TickUntilFree());
		Test.TestEqual(TEXT("Drie slagen, drie treffers"), Events->ChangedCount, NumSteps);
		Test.TestEqual(TEXT("De pop verliest samen de schade van de drie aanvallen uit de moveset"), GetDamageTaken(*Dummy), ExpectedDamage, 0.01f);
		Test.TestTrue(TEXT("De aanvaller is de instigator"), Events->LastInstigator == Scene.Player);

		return true;
	}

	namespace
	{
		const FName RootBone(TEXT("root"));

		/** Richting van een slag die een pop die langs +X kijkt op kant Side raakt. Haar rechterkant is +Y. */
		FVector GetStrikeDirectionToSide(ERRHitDirection Side)
		{
			switch (Side)
			{
			case ERRHitDirection::Back:
				return FVector(1.0, 0.0, 0.0);
			case ERRHitDirection::Left:
				return FVector(0.0, 1.0, 0.0);
			case ERRHitDirection::Right:
				return FVector(0.0, -1.0, 0.0);
			default:
				return FVector(-1.0, 0.0, 0.0);
			}
		}

		/**
		 * De nederlaag voor Side op een eigen BP_TrainingDummy, met een rechtstreekse treffer: aan het einde van de montage
		 * moet het bot root op de oorsprong van de mesh staan. Anders schuift de mesh bij het inzakken van haar capsule af
		 * (taak 3 zette daarom root motion aan op de MM_Death_*-animaties).
		 */
		void CheckDefeatKeepsRootOnCapsule(FAutomationTestBase& Test, FCombatTestScene& Scene, ERRHitDirection Side, const FVector2D& Location)
		{
			const FString SideName = UEnum::GetDisplayValueAsText(Side).ToString();
			ARRTrainingDummy* Dummy = Scene.SpawnTrainingDummyAt(Test, Location, 0.0);
			if (!Dummy)
			{
				return;
			}
			const UAnimMontage* Defeat = FindDummyMontage(FindDummyMontages(Test, *Dummy, TEXT("DefeatMontages")), Side);
			USkeletalMeshComponent* Mesh = Dummy->GetMesh();
			const UAnimInstance* AnimInstance = Mesh->GetAnimInstance();
			if (!Defeat || !Test.TestNotNull(TEXT("De pop kan montages spelen"), AnimInstance))
			{
				return;
			}
			Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
			Scene.TestWorld.Tick(5, FrameTime);

			FRRHitInfo Hit;
			Hit.Instigator = Scene.Player;
			Hit.Damage = Dummy->GetHealthComponent()->GetMaxHealth();
			Hit.StrikeDirection = GetStrikeDirectionToSide(Side);
			Hit.HitLocation = Dummy->GetActorLocation() - Hit.StrikeDirection * 40.0;
			Dummy->ReceiveHit(Hit);
			if (!Test.TestTrue(*FString::Printf(TEXT("Een slag op de kant %s speelt de nederlaag voor die kant"), *SideName), AnimInstance->Montage_IsActive(Defeat)))
			{
				return;
			}

			Scene.TickUntil([AnimInstance, Defeat] {
				return !AnimInstance->Montage_IsActive(Defeat) || AnimInstance->Montage_GetPosition(Defeat) >= Defeat->GetPlayLength() - 0.01f;
			});
			const FVector Root = GetBoneInComponent(*Mesh, RootBone);
			Test.AddInfo(FString::Printf(TEXT("Nederlaag %s (%s): aan het einde staat root %.2f cm van de oorsprong van de mesh."), *SideName, *Defeat->GetName(), Root.Size()));
			Test.TestTrue(*FString::Printf(TEXT("Aan het einde van de nederlaag %s staat root binnen 1 cm van de oorsprong van de mesh"), *SideName), Root.Size() < 1.0);
		}
	}

	bool RealDummyDefeatedAndRecovers(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		const FRRAttackDefinition* FirstAttack = GetStepAttack(Scene.Combat->GetMoveset(), 0);
		if (!Test.TestNotNull(TEXT("De moveset heeft een eerste aanval"), FirstAttack))
		{
			return false;
		}

		// De pop kijkt opzij, naar +Y. Het personage slaat langs +X, dus op haar rechterkant.
		ARRTrainingDummy* Dummy = Scene.SpawnTrainingDummyAt(Test, FVector2D(300.0, 0.0), 90.0);
		if (!Dummy)
		{
			return false;
		}
		const FDummyMontageMap* Defeats = FindDummyMontages(Test, *Dummy, TEXT("DefeatMontages"));
		const UAnimMontage* RightDefeat = FindDummyMontage(Defeats, ERRHitDirection::Right);
		const UAnimMontage* FrontDefeat = FindDummyMontage(Defeats, ERRHitDirection::Front);
		float RecoverDelay = GetRecoverDelay(Test, *Dummy);
		USkeletalMeshComponent* DummyMesh = Dummy->GetMesh();
		const UAnimInstance* DummyAnimInstance = DummyMesh->GetAnimInstance();
		if (!Test.TestNotNull(TEXT("De pop heeft een nederlaag voor rechts"), RightDefeat) || !Test.TestNotNull(TEXT("De pop kan montages spelen"), DummyAnimInstance)
			|| !Test.TestTrue(TEXT("De pop staat na een tijd weer recht"), RecoverDelay > 0.f))
		{
			return false;
		}
		// Was de nederlaag van rechts dezelfde als die van voor, dan bewees de kant hieronder niets.
		Test.TestTrue(TEXT("De nederlaag van rechts is een andere dan die van voor"), RightDefeat != FrontDefeat);

		// De test kijkt na het einde van de nederlaagmontage nog een halve seconde of de pop blijft liggen. Is RecoverDelay
		// daarvoor te kort afgesteld, dan krijgt alleen deze pop er meer; het asset blijft zoals het is.
		constexpr float HoldCheck = 0.5f;
		const float NeededRecoverDelay = RightDefeat->GetPlayLength() + HoldCheck + 0.5f;
		if (RecoverDelay < NeededRecoverDelay)
		{
			Test.AddInfo(FString::Printf(TEXT("RecoverDelay %.2f s is korter dan de nederlaag plus de controle; deze pop krijgt %.2f s."), RecoverDelay, NeededRecoverDelay));
			FindFProperty<FFloatProperty>(ARRTrainingDummy::StaticClass(), TEXT("RecoverDelay"))->SetPropertyValue_InContainer(Dummy, NeededRecoverDelay);
			RecoverDelay = GetRecoverDelay(Test, *Dummy);
		}

		// Zonder beeld werkt de mesh van de pop haar botten niet bij. De test leest haar houding.
		DummyMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		Scene.TestWorld.Tick(10, FrameTime);
		const FVector StandingHead = GetBoneInComponent(*DummyMesh, HeadBone);
		const FVector StartLocation = Dummy->GetActorLocation();
		const FRotator StartRotation = Dummy->GetActorRotation();

		// De eerste slag van de echte combo verslaat haar: haar maximum is de schade van die aanval.
		URRHealthComponent* Health = Dummy->GetHealthComponent();
		Health->SetMaxHealth(FirstAttack->Damage);
		const float MaxHealth = Health->GetMaxHealth();
		if (!Test.TestEqual(TEXT("Eén slag is genoeg om de pop te verslaan"), MaxHealth, FirstAttack->Damage))
		{
			return false;
		}

		if (!Test.TestTrue(TEXT("De aanval start"), Scene.Combat->RequestAttack()) || !Test.TestTrue(TEXT("De pop is het doelwit"), Scene.Combat->GetCurrentTarget() == Dummy)
			|| !Test.TestTrue(TEXT("De slag verslaat de pop"), Scene.TickUntil([Health] { return Health->IsDefeated(); })))
		{
			return false;
		}
		const UWorld& World = Scene.TestWorld.GetWorld();
		const double DefeatTime = World.GetTimeSeconds();
		Test.TestTrue(TEXT("De pop speelt de nederlaag voor haar rechterkant"), DummyAnimInstance->Montage_IsActive(RightDefeat));
		Test.TestFalse(TEXT("De nederlaag van voor speelt niet"), FrontDefeat && DummyAnimInstance->Montage_IsActive(FrontDefeat));
		Test.TestFalse(TEXT("Een verslagen pop is geen doelwit"), Dummy->CanBeTargetedBy(*Scene.Player));

		// Tot het einde van de nederlaagmontage, en een halve seconde langer: de pop blijft in die houding.
		Scene.TickUntil([DummyAnimInstance, RightDefeat] {
			return !DummyAnimInstance->Montage_IsActive(RightDefeat) || DummyAnimInstance->Montage_GetPosition(RightDefeat) >= RightDefeat->GetPlayLength() - 0.01f;
		});
		Test.TestTrue(TEXT("De nederlaagmontage speelt tot haar einde"), DummyAnimInstance->Montage_GetPosition(RightDefeat) >= RightDefeat->GetPlayLength() - 0.01f);
		const FVector HeadAtEnd = GetBoneInComponent(*DummyMesh, HeadBone);
		if (!Test.TestTrue(TEXT("De nederlaagmontage en de controle erna duren korter dan RecoverDelay"), World.GetTimeSeconds() + HoldCheck + 0.2 < DefeatTime + RecoverDelay))
		{
			return false;
		}
		Scene.TickSeconds(HoldCheck);
		const FVector HeadHeld = GetBoneInComponent(*DummyMesh, HeadBone);
		Test.AddInfo(FString::Printf(TEXT("Hoofd van de pop: staand op %.1f cm hoogte, na de nederlaag op %.1f cm (%.1f cm verschoven), %.2f s later %.2f cm verder."),
			StandingHead.Z, HeadAtEnd.Z, FVector::Dist(HeadAtEnd, StandingHead), HoldCheck, FVector::Dist(HeadHeld, HeadAtEnd)));
		Test.TestTrue(TEXT("Na haar einde speelt de nederlaagmontage nog"), DummyAnimInstance->Montage_IsActive(RightDefeat));
		Test.TestTrue(TEXT("De nederlaag zet de pop in een andere houding dan staan"), FVector::Dist(HeadAtEnd, StandingHead) > 20.0);
		Test.TestTrue(TEXT("De pop blijft in de houding van de nederlaag"), FVector::Dist(HeadHeld, HeadAtEnd) < 1.0);
		Test.TestTrue(TEXT("De pop ligt nog"), Health->IsDefeated());
		Test.TestEqual(TEXT("Een nederlaag verplaatst de pop niet"), Dummy->GetActorLocation(), StartLocation);

		// Na RecoverDelay staat ze weer recht.
		Scene.TickUntil([&World, DefeatTime, RecoverDelay] { return World.GetTimeSeconds() >= DefeatTime + RecoverDelay + 2.f * FrameTime; });
		Test.TestFalse(TEXT("Na RecoverDelay is de pop niet meer verslagen"), Health->IsDefeated());
		Test.TestEqual(TEXT("Na RecoverDelay zijn de levenspunten vol"), Health->GetHealth(), MaxHealth);
		Test.TestTrue(TEXT("Na RecoverDelay is de pop weer een doelwit"), Dummy->CanBeTargetedBy(*Scene.Player));
		Test.TestFalse(TEXT("Na RecoverDelay stopt de nederlaagmontage"), DummyAnimInstance->Montage_IsActive(RightDefeat));

		Scene.TickSeconds(RightDefeat->GetDefaultBlendOutTime() + 0.2f);
		const FVector HeadRecovered = GetBoneInComponent(*DummyMesh, HeadBone);
		Test.AddInfo(FString::Printf(TEXT("Na het rechtstaan staat het hoofd %.1f cm van waar het voor de slag stond."), FVector::Dist(HeadRecovered, StandingHead)));
		Test.TestTrue(TEXT("Na het rechtstaan staat de pop weer zoals voor de slag"), FVector::Dist(HeadRecovered, StandingHead) < 5.0);
		Test.TestEqual(TEXT("De pop staat op haar plek"), Dummy->GetActorLocation(), StartLocation);
		Test.TestEqual(TEXT("De pop kijkt dezelfde kant op"), Dummy->GetActorRotation(), StartRotation);

		// De actor verschuift nooit (niets past root motion op de pop toe). Of de mesh op haar capsule blijft, hangt af van
		// het bot root in de nederlaagmontages: elke kant met een montage, elk op een eigen pop ver van het personage.
		Test.TestTrue(TEXT("De pop heeft nederlaagmontages"), Defeats && !Defeats->IsEmpty());
		if (Defeats)
		{
			double Offset = 0.0;
			for (const TPair<ERRHitDirection, TObjectPtr<UAnimMontage>>& Entry : *Defeats)
			{
				if (Entry.Value)
				{
					Offset += 250.0;
					CheckDefeatKeepsRootOnCapsule(Test, Scene, Entry.Key, FVector2D(-300.0, -Offset));
				}
			}
		}

		return true;
	}

	namespace
	{
		/**
		 * Speelt slag 3 van de echte moveset op een pop, en kijkt met welk bot hij raakt.
		 * @param Distance afstand (cm) tot de pop; 0 betekent de aanvalsafstand van het personage.
		 */
		bool CheckThirdStrikeBone(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, double Distance, FName ExpectedBone, const TCHAR* Label)
		{
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return false;
			}
			if (Distance <= 0.0)
			{
				Distance = Scene.Combat->GetAttackStandOffDistance();
			}

			const FRRAttackDefinition* ThirdAttack = GetStepAttack(Scene.Combat->GetMoveset(), 2);
			UAnimMontage* Montage = ThirdAttack ? ThirdAttack->Montage.Get() : nullptr;
			if (!Test.TestNotNull(TEXT("De moveset heeft een derde slag met een montage"), Montage))
			{
				return false;
			}
			const float Damage = ThirdAttack->Damage;
			// Alleen de derde slag, zodat hij ook van ver kan starten. In een combo speelt hij altijd vanaf de aanvalsafstand.
			Scene.UseMoveset({Montage}, {Damage});

			ARRTrainingDummy* Dummy = Scene.SpawnTrainingDummyAt(Test, FVector2D(Distance, 0.0), 180.0);
			if (!Dummy)
			{
				return false;
			}
			const URRHealthTestListener* Events = ListenTo(Scene, *Dummy);
			const TArray<FHitWindowTimes> Windows = GetHitWindows(*Montage);
			const USkeletalMeshComponent* Mesh = Scene.Player->GetMesh();
			const UAnimInstance* AnimInstance = Scene.GetAnimInstance();

			if (!Test.TestTrue(*FString::Printf(TEXT("Slag 3 %s start"), Label), Scene.Combat->RequestAttack()))
			{
				return false;
			}
			Test.TestTrue(*FString::Printf(TEXT("Slag 3 %s kiest de pop"), Label), Scene.Combat->GetCurrentTarget() == Dummy);

			// Frame per frame tot de treffer: waar elk bot van een raakvenster vandaan kwam en waar het nu is.
			const auto GetBones = [Mesh, &Windows] {
				TArray<FVector> Bones;
				for (const FHitWindowTimes& Window : Windows)
				{
					Bones.Add(Mesh->GetSocketLocation(Window.SocketName));
				}
				return Bones;
			};
			TArray<FVector> Previous = GetBones();
			TArray<double> Gaps;
			float HitPosition = -1.f;
			for (int32 Frame = 0; Frame < MaxAttackFrames && HitPosition < 0.f && Scene.Combat->GetCombatState() == ERRCombatState::Attacking; ++Frame)
			{
				Scene.TestWorld.Tick(1, FrameTime);
				TArray<FVector> Current = GetBones();
				if (Events->ChangedCount > 0)
				{
					HitPosition = AnimInstance->Montage_GetPosition(Montage);
					for (int32 Index = 0; Index < Windows.Num(); ++Index)
					{
						Gaps.Add(GetGapToCapsule(Previous[Index], Current[Index], *Dummy->GetCapsule()));
					}
				}
				Previous = MoveTemp(Current);
			}
			if (!Test.TestTrue(*FString::Printf(TEXT("Slag 3 %s raakt de pop"), Label), HitPosition >= 0.f))
			{
				return false;
			}

			// Het bot dat raakte, is dat van een raakvenster dat op dat moment open stond (een frame speling aan de randen)
			// en waarvan het bot in die frame tot binnen de straal van de bol bij de pop kwam. De sweep van het component volgt
			// dezelfde baan; een paar cm speling, omdat de test het bot na de frame leest. Er moet precies één zo'n venster zijn.
			constexpr double GapTolerance = 3.0;
			FString Measured = FString::Printf(TEXT("Slag 3 %s (%.0f cm): treffer op %.3f s in de montage."), Label, Distance, HitPosition);
			TArray<int32> OpenWindows;
			TArray<int32> HittingWindows;
			for (int32 Index = 0; Index < Windows.Num(); ++Index)
			{
				const FHitWindowTimes& Window = Windows[Index];
				Measured += FString::Printf(TEXT(" Venster %s %.3f tot %.3f s: baan van het bot in die frame %.1f cm van de rand van de pop (straal %.0f)."),
					*Window.SocketName.ToString(), Window.Start, Window.End, Gaps[Index], Window.Radius);
				if (HitPosition >= Window.Start - FrameTime && HitPosition <= Window.End + FrameTime)
				{
					OpenWindows.Add(Index);
					if (Gaps[Index] <= Window.Radius + GapTolerance)
					{
						HittingWindows.Add(Index);
					}
				}
			}
			Test.AddInfo(Measured);

			Test.TestFalse(*FString::Printf(TEXT("Bij de treffer %s stond een raakvenster open"), Label), OpenWindows.IsEmpty());
			if (Test.TestEqual(*FString::Printf(TEXT("Bij de treffer %s kwam precies één bot van een open raakvenster binnen de straal bij de pop"), Label), HittingWindows.Num(), 1))
			{
				const FName HitBone = Windows[HittingWindows[0]].SocketName;
				Test.TestTrue(*FString::Printf(TEXT("Slag 3 %s raakt met %s (gemeten: %s)"), Label, *ExpectedBone.ToString(), *HitBone.ToString()), HitBone == ExpectedBone);
			}

			Test.TestTrue(*FString::Printf(TEXT("Slag 3 %s loopt af"), Label), Scene.TickUntilFree());
			Test.TestEqual(*FString::Printf(TEXT("Slag 3 %s raakt één keer"), Label), Events->ChangedCount, 1);
			Test.TestEqual(*FString::Printf(TEXT("Slag 3 %s kost de schade van de aanval"), Label), GetDamageTaken(*Dummy), Damage);
			return true;
		}
	}

	bool RealThirdStrikeBoneByDistance(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		// Van dichtbij: de pop staat op de aanvalsafstand, de uitval gebeurt ter plaatse. Van ver: verder dan 200 cm.
		constexpr double AtStandOff = 0.0;
		constexpr double FarDistance = 300.0;
		const bool bClose = CheckThirdStrikeBone(Test, CharacterClassPath, AtStandOff, TEXT("foot_r"), TEXT("van dichtbij"));
		const bool bFar = CheckThirdStrikeBone(Test, CharacterClassPath, FarDistance, TEXT("hand_l"), TEXT("van ver"));
		return bClose && bFar;
	}

	namespace
	{
		// Zo ver (cm) binnen MaxWarpDistance staat het verre doelwit. Iets verder telt de pop niet meer als doelwit (zie
		// Attack.PicksNearestTarget).
		constexpr double NearMaxWarpMargin = 10.0;

		// Speling (cm) op de aanvalsafstand aan het einde van het warp-venster, zoals in AttackWarpsToDummy. Krap genoeg om
		// uit te sluiten dat de warp tegen de pop vastliep of te kort kwam.
		constexpr double WarpArrivalTolerance = 3.0;

		// Zoveel keer de schade van de zwaarste aanval van een stap krijgt de pop als levenspunten: ze overleeft de slag ruim.
		constexpr float DummyHealthInStrikes = 4.f;

		// Stap (cm) waarmee FindFarDistanceFor van ver naar dichtbij zoekt.
		constexpr double FarDistanceSearchStep = 5.0;

		/** Aantal combo's dat nodig is om elke aanval van elke stap één keer te spelen: het grootste aantal aanvallen in een stap. */
		int32 GetNumAttackVariants(const URRMoveset& Moveset)
		{
			int32 NumVariants = 0;
			for (int32 Step = 0; Step < Moveset.ComboSteps.Num(); ++Step)
			{
				NumVariants = FMath::Max(NumVariants, GetStraightAttacks(Moveset, Step).Num());
			}
			return NumVariants;
		}

		/**
		 * Grootste afstand (cm), hoogstens MaxDistance, waarop stap Step van Moveset de aanval Wanted kiest voor een doelwit
		 * recht voor het personage, ook NearMaxWarpMargin dichterbij en verderaf. Zo valt een kleine meetfout op de afstand
		 * niet over de rand van haar voorwaarden. Negatief als zo'n afstand niet bestaat.
		 */
		double FindFarDistanceFor(const URRMoveset& Moveset, int32 Step, const FRRAttackDefinition& Wanted, double MaxDistance)
		{
			const auto Picks = [&](double Distance) {
				FRRAttackContext Context;
				Context.bHasTarget = true;
				Context.TargetDistance = static_cast<float>(Distance);
				Context.TargetAngle = 0.f;
				return Moveset.SelectAttack(Step, Context) == &Wanted;
			};
			for (double Distance = MaxDistance; Distance > NearMaxWarpMargin; Distance -= FarDistanceSearchStep)
			{
				if (Picks(Distance) && Picks(Distance - NearMaxWarpMargin) && Picks(Distance + NearMaxWarpMargin))
				{
					return Distance;
				}
			}
			return -1.0;
		}

		/**
		 * Speelt de moveset van het personage als één combo, met voor elke slag een nieuwe BP_TrainingDummy recht voor het
		 * personage. Per stap speelt de aanval met index Variant (of de laatste als de stap er minder heeft): de pop staat op
		 * de grootste afstand binnen MaxWarpDistance waarop de stap die aanval kiest (FindFarDistanceFor). Zodra het
		 * combovenster van een slag opent, verdwijnt de pop van die slag, staat de volgende ver weg, en start een druk de
		 * volgende stap. Die stap moet dus zelf de afstand overbruggen, tot de aanvalsafstand van zijn eigen aanval.
		 * Stopt bij de eerste slag die niet klopt: zonder treffer staat de pop nog en kiest de volgende slag haar.
		 * @param OutMeasurements per slag wat er gemeten is, voor het testverslag.
		 * @return wat niet klopt, met de stap erin; leeg als elke slag op de aanvalsafstand aankomt en zijn pop één keer raakt
		 *         met de schade van zijn aanval. Een lijst in plaats van testfouten, zodat de test met een ontregelde
		 *         moveset kan nagaan dat de controle het gebrek ziet.
		 */
		TArray<FString> PlayComboOnFarTargets(FAutomationTestBase& Test, FCombatTestScene& Scene, int32 Variant, TArray<FString>& OutMeasurements)
		{
			TArray<FString> Problems;
			URRCombatComponent* Combat = Scene.Combat;
			const URRMoveset* Moveset = Combat->GetMoveset();
			const UAnimInstance* AnimInstance = Scene.GetAnimInstance();
			if (!Moveset || Moveset->GetNumSteps() == 0 || !AnimInstance)
			{
				Problems.Add(TEXT("het personage heeft geen moveset met stappen, of kan geen montages spelen"));
				return Problems;
			}

			const int32 NumSteps = Moveset->GetNumSteps();
			const FName WarpTargetName = Combat->GetAttackWarpTargetName();
			const double MaxTargetDistance = Combat->GetMaxWarpDistance() - NearMaxWarpMargin;

			ARRTrainingDummy* PreviousDummy = nullptr;
			for (int32 Step = 0; Step < NumSteps; ++Step)
			{
				const int32 Strike = Step + 1;
				const FString Label = FString::Printf(TEXT("Slag %d (stap %d)"), Strike, Step);
				// De pop staat recht vooruit: draai-aanvallen (hoek- of kantvoorwaarde) kiest de stap dan nooit. Die hebben hun
				// eigen test (RealTurnAttackPerSector).
				const TArray<const FRRAttackDefinition*> StepAttacks = GetStraightAttacks(*Moveset, Step);
				if (StepAttacks.IsEmpty())
				{
					Problems.Add(FString::Printf(TEXT("%s: de stap heeft geen aanval recht vooruit"), *Label));
					return Problems;
				}
				const FRRAttackDefinition& WantedAttack = *StepAttacks[FMath::Min(Variant, StepAttacks.Num() - 1)];
				const FString WantedName = WantedAttack.Montage ? WantedAttack.Montage->GetName() : FString(TEXT("(geen montage)"));
				const double TargetDistance = FindFarDistanceFor(*Moveset, Step, WantedAttack, MaxTargetDistance);
				if (TargetDistance < 0.0)
				{
					Problems.Add(FString::Printf(TEXT("%s, %s: geen afstand binnen %.0f cm waarop de stap deze aanval kiest"), *Label, *WantedName, MaxTargetDistance));
					return Problems;
				}

				// De pop van de vorige slag is weg: de enige pop binnen bereik is de verre.
				if (PreviousDummy)
				{
					PreviousDummy->Destroy();
				}
				const FVector Start = Scene.Player->GetActorLocation();
				const FVector Forward = Scene.Player->GetActorForwardVector().GetSafeNormal2D();
				const FVector2D DummyLocation2D(Start.X + Forward.X * TargetDistance, Start.Y + Forward.Y * TargetDistance);
				ARRTrainingDummy* Dummy = Scene.SpawnTrainingDummyAt(Test, DummyLocation2D, Scene.Player->GetActorRotation().Yaw + 180.0);
				if (!Dummy)
				{
					Problems.Add(FString::Printf(TEXT("%s: de pop spawnt niet"), *Label));
					return Problems;
				}
				PreviousDummy = Dummy;
				// Een verslagen pop is geen doelwit meer en speelt haar nederlaag; dat zegt niets over het bereik van de slag.
				// Ze krijgt dus zoveel levenspunten dat de zwaarste aanval van deze stap haar niet verslaat, ook niet als de
				// schade in de moveset hoger afgesteld wordt. Voor ListenTo, zodat die wijziging niet als treffer telt.
				float MaxStepDamage = 0.f;
				for (const FRRAttackDefinition& StepAttack : Moveset->ComboSteps[Step].Attacks)
				{
					MaxStepDamage = FMath::Max(MaxStepDamage, StepAttack.Damage);
				}
				URRHealthComponent* DummyHealth = Dummy->GetHealthComponent();
				DummyHealth->SetMaxHealth(DummyHealthInStrikes * MaxStepDamage);
				DummyHealth->ResetHealth();
				const URRHealthTestListener* Events = ListenTo(Scene, *Dummy);
				const double StartDistance = FVector::Dist2D(Start, Dummy->GetCombatTargetLocation());

				// Na slag 1 valt de druk in het combovenster van de vorige slag: dan gaat de combo altijd verder, los van
				// ComboResetDelay. Dat het echt de volgende stap is, zegt GetComboStep en de montage die speelt.
				if (!Combat->RequestAttack())
				{
					Problems.Add(FString::Printf(TEXT("%s: de druk start geen aanval"), *Label));
					return Problems;
				}
				if (Combat->GetComboStep() != Step)
				{
					Problems.Add(FString::Printf(TEXT("%s: de druk start stap %d in plaats van stap %d"), *Label, Combat->GetComboStep(), Step));
					return Problems;
				}
				const FRRAttackDefinition* Attack = FindPlayingAttack(*AnimInstance, *Moveset, Step);
				if (!Attack)
				{
					Problems.Add(FString::Printf(TEXT("%s: er speelt geen montage van deze stap"), *Label));
					return Problems;
				}
				const UAnimMontage* Montage = Attack->Montage;
				if (Combat->GetCurrentTarget() != Dummy)
				{
					Problems.Add(FString::Printf(TEXT("%s, %s: de pop op %.1f cm is niet het doelwit"), *Label, *Montage->GetName(), StartDistance));
					return Problems;
				}
				if (Attack != &WantedAttack)
				{
					Problems.Add(FString::Printf(TEXT("%s: de pop op %.1f cm geeft %s in plaats van %s"), *Label, StartDistance, *Montage->GetName(), *WantedName));
					return Problems;
				}
				const double StandOff = GetStandOff(*Combat, *Attack);

				TArray<FMotionWarpingWindowData> WarpWindows;
				UMotionWarpingUtilities::GetMotionWarpingWindowsForWarpTargetFromAnimation(Montage, WarpTargetName, WarpWindows);
				float WarpEnd = -1.f;
				for (const FMotionWarpingWindowData& Warp : WarpWindows)
				{
					WarpEnd = FMath::Max(WarpEnd, Warp.EndTime);
				}

				// Tot het combovenster opent (dan start de volgende slag), of voor de laatste slag tot de aanval afloopt. Het
				// raakvenster sluit voor het combovenster opent (RealMovesetIsComplete), dus de treffer valt daarvoor.
				const bool bLastStep = Step == NumSteps - 1;
				double DistanceAtWarpEnd = -1.0;
				double TravelledAtWarpEnd = -1.0;
				float HitPosition = -1.f;
				float LastPosition = 0.f;
				for (int32 Frame = 0; Frame < MaxAttackFrames && Combat->GetCombatState() == ERRCombatState::Attacking && (bLastStep || !Combat->IsComboWindowOpen()); ++Frame)
				{
					Scene.TestWorld.Tick(1, FrameTime);
					const float Position = AnimInstance->Montage_GetPosition(Montage);
					LastPosition = FMath::Max(LastPosition, Position);
					if (DistanceAtWarpEnd < 0.0 && WarpEnd >= 0.f && Position >= WarpEnd)
					{
						DistanceAtWarpEnd = FVector::Dist2D(Scene.Player->GetActorLocation(), Dummy->GetCombatTargetLocation());
						TravelledAtWarpEnd = FVector::Dist2D(Scene.Player->GetActorLocation(), Start);
					}
					if (HitPosition < 0.f && Events->ChangedCount > 0)
					{
						HitPosition = Position;
					}
				}

				const float DamageTaken = GetDamageTaken(*Dummy);
				const FString AtWarpEnd = DistanceAtWarpEnd >= 0.0
					? FString::Printf(TEXT("aan het einde van het warp-venster (%.3f s) %.1f cm afgelegd en %.1f cm van de pop (aanvalsafstand %.0f)"), WarpEnd, TravelledAtWarpEnd, DistanceAtWarpEnd, StandOff)
					: FString(TEXT("geen meting aan het einde van een warp-venster"));
				const FString HitAt = HitPosition >= 0.f ? FString::Printf(TEXT(", de eerste op %.3f s in de montage"), HitPosition) : FString();
				OutMeasurements.Add(FString::Printf(TEXT("%s, %s: pop op %.1f cm; %s; na de slag %.1f cm van de pop; %d treffer(s)%s; schade %.1f, de aanval doet %.1f."),
					*Label, *Montage->GetName(), StartDistance, *AtWarpEnd, FVector::Dist2D(Scene.Player->GetActorLocation(), Dummy->GetCombatTargetLocation()), Events->ChangedCount, *HitAt, DamageTaken, Attack->Damage));

				const int32 ProblemsBefore = Problems.Num();
				if (WarpEnd < 0.f)
				{
					Problems.Add(FString::Printf(TEXT("%s, %s: de montage heeft geen warp-venster voor %s"), *Label, *Montage->GetName(), *WarpTargetName.ToString()));
				}
				else if (DistanceAtWarpEnd < 0.0)
				{
					// Wat er echt gebeurde voor de warp afliep.
					if (Combat->GetCombatState() != ERRCombatState::Attacking)
					{
						Problems.Add(FString::Printf(TEXT("%s, %s: de aanval liep af op %.3f s in de montage, voor het einde van het warp-venster op %.3f s"), *Label, *Montage->GetName(), LastPosition, WarpEnd));
					}
					else if (!bLastStep && Combat->IsComboWindowOpen())
					{
						Problems.Add(FString::Printf(TEXT("%s, %s: het combovenster opende op %.3f s in de montage, voor het einde van het warp-venster op %.3f s; de volgende slag start dan voor het personage aankomt"),
							*Label, *Montage->GetName(), LastPosition, WarpEnd));
					}
					else
					{
						Problems.Add(FString::Printf(TEXT("%s, %s: de montage kwam niet voorbij het einde van het warp-venster op %.3f s (laatst op %.3f s)"), *Label, *Montage->GetName(), WarpEnd, LastPosition));
					}
				}
				else if (FMath::Abs(DistanceAtWarpEnd - StandOff) > WarpArrivalTolerance)
				{
					Problems.Add(FString::Printf(TEXT("%s, %s: het personage staat aan het einde van het warp-venster op %.1f cm van de pop in plaats van op de aanvalsafstand %.0f cm"),
						*Label, *Montage->GetName(), DistanceAtWarpEnd, StandOff));
				}

				if (Events->ChangedCount == 0)
				{
					Problems.Add(FString::Printf(TEXT("%s, %s: de slag raakt de pop niet"), *Label, *Montage->GetName()));
				}
				else if (Events->ChangedCount != 1)
				{
					Problems.Add(FString::Printf(TEXT("%s, %s: de slag raakt de pop %d keer in plaats van één keer"), *Label, *Montage->GetName(), Events->ChangedCount));
				}
				if (Events->ChangedCount > 0 && !FMath::IsNearlyEqual(DamageTaken, Attack->Damage, 0.01f))
				{
					Problems.Add(FString::Printf(TEXT("%s, %s: de pop verliest %.2f in plaats van de schade van de aanval, %.2f"), *Label, *Montage->GetName(), DamageTaken, Attack->Damage));
				}

				if (!bLastStep && !Combat->IsComboWindowOpen())
				{
					Problems.Add(FString::Printf(TEXT("%s, %s: het combovenster opent niet, dus de volgende stap kan niet in de combo starten"), *Label, *Montage->GetName()));
				}
				if (Problems.Num() > ProblemsBefore)
				{
					return Problems;
				}
			}

			if (!Scene.TickUntilFree())
			{
				Problems.Add(TEXT("de laatste slag loopt niet af"));
			}
			return Problems;
		}

		/** Kopie van Source waarvan de animaties geen root motion hebben. Een warp-venster heeft dan niets om te vervormen. */
		UAnimMontage* CopyWithoutRootMotion(FCombatTestScene& Scene, const UAnimMontage& Source)
		{
			UAnimMontage* Copy = CopyMontage(Scene, Source);
			EditSequenceCopies(Scene, *Copy, DisableRootMotion);
			return Copy;
		}

		/** Kopie van Source zonder Motion Warping-venster. Het personage legt alleen de afstand van de animatie af. */
		UAnimMontage* CopyWithoutWarpWindow(FCombatTestScene& Scene, const UAnimMontage& Source)
		{
			UAnimMontage* Copy = CopyMontage(Scene, Source);
			Copy->Notifies.RemoveAll([](const FAnimNotifyEvent& Event) {
				return Event.NotifyStateClass && Event.NotifyStateClass->IsA<UAnimNotifyState_MotionWarping>();
			});
			Copy->RefreshCacheData();
			return Copy;
		}

		/** Kopie van Source waarvan het combovenster opent terwijl de warp nog loopt. */
		UAnimMontage* CopyWithEarlyComboWindow(FCombatTestScene& Scene, const UAnimMontage& Source)
		{
			UAnimMontage* Copy = CopyMontage(Scene, Source);
			OpenComboWindowBeforeWarpEnds(*Copy);
			return Copy;
		}

		/**
		 * Speelt de combo op verre doelwitten met een kopie van de moveset van het personage waarin elke aanval van BrokenStep
		 * ontregeld is, en kijkt na dat de controle precies die stap afkeurt met elk van ExpectedProblems. Elke variant
		 * (PlayComboOnFarTargets) speelt in een eigen scène, zodat elke aanval van BrokenStep ontregeld aan de beurt komt.
		 * ExpectedProblems moet elke variant zien; ExpectedInSomeVariant minstens één, voor een gebrek dat niet bij elke
		 * aanval hetzelfde gevolg heeft.
		 */
		void CheckFarTargetProblemIsSeen(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, int32 NumVariants, int32 BrokenStep, const TCHAR* What,
			TFunctionRef<UAnimMontage*(FCombatTestScene&, const UAnimMontage&)> Break, TFunctionRef<bool(const UAnimMontage&)> IsBroken, const TArray<const TCHAR*>& ExpectedProblems,
			const TArray<const TCHAR*>& ExpectedInSomeVariant = {})
		{
			TArray<FString> AllProblems;
			for (int32 Variant = 0; Variant < NumVariants; ++Variant)
			{
				FCombatTestScene Scene;
				if (!Scene.Setup(Test, CharacterClassPath))
				{
					return;
				}
				const URRMoveset* RealMoveset = Scene.Combat->GetMoveset();
				if (!RealMoveset || !RealMoveset->ComboSteps.IsValidIndex(BrokenStep))
				{
					Test.AddError(FString::Printf(TEXT("De moveset heeft geen stap %d om te ontregelen"), BrokenStep));
					return;
				}

				URRMoveset* Broken = CopyMoveset(Scene, *RealMoveset);
				for (FRRAttackDefinition& Attack : Broken->ComboSteps[BrokenStep].Attacks)
				{
					if (!Attack.Montage)
					{
						continue;
					}
					Attack.Montage = Break(Scene, *Attack.Montage);
					if (!Test.TestTrue(*FString::Printf(TEXT("Een montage %s is te maken uit een kopie van %s"), What, *Attack.Montage->GetName()), IsBroken(*Attack.Montage)))
					{
						return;
					}
				}
				Scene.Combat->SetMoveset(Broken);

				TArray<FString> Measurements;
				const TArray<FString> Problems = PlayComboOnFarTargets(Test, Scene, Variant, Measurements);
				const FString Seen = FString::Join(Problems, TEXT("; "));
				AllProblems.Append(Problems);
				Test.AddInfo(FString::Printf(TEXT("Variant %d, stap %d %s: %s Afgekeurd: %s."), Variant, BrokenStep, What, *FString::Join(Measurements, TEXT(" ")), *Seen));

				// De stappen ervoor zijn echt en slagen; de controle keurt alleen de ontregelde stap af.
				const FString StepTag = FString::Printf(TEXT("(stap %d)"), BrokenStep);
				Test.TestFalse(*FString::Printf(TEXT("Variant %d: de controle keurt een stap %d %s af"), Variant, BrokenStep, What), Problems.IsEmpty());
				Test.TestTrue(*FString::Printf(TEXT("Variant %d: de controle keurt alleen stap %d %s af (gezien: %s)"), Variant, BrokenStep, What, *Seen),
					Problems.ContainsByPredicate([&StepTag](const FString& Problem) { return Problem.Contains(StepTag); })
						&& !Problems.ContainsByPredicate([&StepTag](const FString& Problem) { return !Problem.Contains(StepTag); }));
				for (const TCHAR* Expected : ExpectedProblems)
				{
					Test.TestTrue(*FString::Printf(TEXT("Variant %d: de controle ziet bij stap %d %s: \"%s\" (gezien: %s)"), Variant, BrokenStep, What, Expected, *Seen),
						Problems.ContainsByPredicate([Expected](const FString& Problem) { return Problem.Contains(Expected); }));
				}
			}
			for (const TCHAR* Expected : ExpectedInSomeVariant)
			{
				Test.TestTrue(*FString::Printf(TEXT("Een variant: de controle ziet bij stap %d %s: \"%s\" (gezien: %s)"), BrokenStep, What, Expected, *FString::Join(AllProblems, TEXT("; "))),
					AllProblems.ContainsByPredicate([Expected](const FString& Problem) { return Problem.Contains(Expected); }));
			}
		}
	}

	bool RealEveryStrikeReachesFarTarget(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		// Variant V speelt per stap de aanval met index V (of de laatste); samen spelen de varianten elke aanval van elke stap,
		// elk op een afstand binnen haar eigen voorwaarden en tot haar eigen aanvalsafstand.
		int32 NumSteps = 0;
		int32 NumVariants = 1;
		for (int32 Variant = 0; Variant < NumVariants; ++Variant)
		{
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return false;
			}
			const URRMoveset* Moveset = Scene.Combat->GetMoveset();
			if (!Test.TestNotNull(TEXT("Het personage heeft een moveset"), Moveset) || !Test.TestTrue(TEXT("De moveset heeft stappen"), Moveset->GetNumSteps() > 0))
			{
				return false;
			}
			NumSteps = Moveset->GetNumSteps();
			NumVariants = GetNumAttackVariants(*Moveset);

			TArray<FString> Measurements;
			const TArray<FString> Problems = PlayComboOnFarTargets(Test, Scene, Variant, Measurements);
			for (const FString& Measurement : Measurements)
			{
				Test.AddInfo(FString::Printf(TEXT("Variant %d: %s"), Variant, *Measurement));
			}
			for (const FString& Problem : Problems)
			{
				Test.AddError(FString::Printf(TEXT("Variant %d: %s"), Variant, *Problem));
			}
			Test.TestEqual(*FString::Printf(TEXT("Variant %d: elke stap van de moveset is gespeeld op een ver doelwit"), Variant), Measurements.Num(), NumSteps);
		}

		// De controle bijt: een vervolgslag zonder root motion, of zonder warp-venster, haalt de verre pop niet. Beide in een
		// vervolgslag, want daar speelden de andere tests de slag altijd vanaf de aanvalsafstand. Een animatie die ter plaatse
		// blijft met root motion aan, haalt de pop hier wel (Skew Warp schuift het personage); die vangt RealMovesetIsComplete
		// (MinWarpRootTravelInCapsuleRadii).
		if (!Test.TestTrue(TEXT("De moveset heeft een vervolgslag om te ontregelen"), NumSteps >= 2))
		{
			return false;
		}
		ExpectSequenceCopyWarnings(Test);
		CheckFarTargetProblemIsSeen(Test, CharacterClassPath, NumVariants, 1, TEXT("zonder root motion"), CopyWithoutRootMotion,
			[](const UAnimMontage& Montage) { return !Montage.HasRootMotion(); },
			// De opener raakt ook zonder root motion: de root blijft dan in de pose, de mesh legt de 500 cm van de animatie zelf
			// af en de hand haalt de pop terwijl de capsule stilstaat. Alleen een aanval met een korte stap mist dan.
			{TEXT("in plaats van op de aanvalsafstand")}, {TEXT("raakt de pop niet")});
		CheckFarTargetProblemIsSeen(Test, CharacterClassPath, NumVariants, NumSteps - 1, TEXT("zonder warp-venster"), CopyWithoutWarpWindow,
			[](const UAnimMontage& Montage) {
				return Montage.HasRootMotion() && !Montage.Notifies.ContainsByPredicate([](const FAnimNotifyEvent& Event) {
					return Event.NotifyStateClass && Event.NotifyStateClass->IsA<UAnimNotifyState_MotionWarping>();
				});
			},
			{TEXT("raakt de pop niet")});
		// Opent het combovenster terwijl de warp nog loopt, dan start de volgende slag voor het personage aankomt. De melding
		// zegt dat, en niet dat de aanval afliep.
		CheckFarTargetProblemIsSeen(Test, CharacterClassPath, NumVariants, 1, TEXT("met een combovenster voor het einde van de warp"), CopyWithEarlyComboWindow,
			[](const UAnimMontage& Montage) {
				const TArray<FWindowTimes> ComboWindows = GetComboWindows(Montage);
				return !ComboWindows.IsEmpty() && ComboWindows[0].Start < GetLastWarpEnd(Montage);
			},
			{TEXT("het combovenster opende op")});

		return true;
	}

	namespace
	{
		// Fase 3: de opener van stap 0 raakt binnen zijn raakvenster (0,60 tot 0,85 s) en eindigt op 110 cm van de pop.
		constexpr float OpenerHitStart = 0.60f;
		constexpr float OpenerHitEnd = 0.85f;
		constexpr double OpenerStandOff = 110.0;

		// Zo ver (cm) mag de aanvaller bij de treffer nog van zijn eindpositie staan: de slag landt als hij aankomt.
		constexpr double OpenerArrivalAtHit = 15.0;

		/** Geeft Dummy zoveel levenspunten dat een paar slagen met Damage haar niet verslaan, en volgt haar treffers. */
		const URRHealthTestListener* PrepareRealDummy(FCombatTestScene& Scene, ARRTrainingDummy& Dummy, float Damage)
		{
			URRHealthComponent* Health = Dummy.GetHealthComponent();
			Health->SetMaxHealth(DummyHealthInStrikes * FMath::Max(Damage, 1.f));
			Health->ResetHealth();
			return ListenTo(Scene, Dummy);
		}

		/** De opener van de echte moveset: de eerste aanval van stap 0, met een kleinste afstand. Null met een testfout als die ontbreekt. */
		const FRRAttackDefinition* GetOpener(FAutomationTestBase& Test, const URRMoveset* Moveset)
		{
			const FRRAttackDefinition* Opener = GetStepAttack(Moveset, 0);
			if (!Test.TestNotNull(TEXT("Stap 0 heeft een aanval"), Opener) || !Test.TestNotNull(TEXT("De opener heeft een montage"), Opener->Montage.Get()))
			{
				return nullptr;
			}
			Test.TestTrue(*FString::Printf(TEXT("De eerste aanval van stap 0 (%s) is de opener"), *Opener->Montage->GetName()), Opener->Montage->GetName().Contains(TEXT("Opener")));
			Test.TestTrue(TEXT("De opener heeft een kleinste afstand"), Opener->Conditions.MinTargetDistance > 0.f);
			Test.TestEqual(TEXT("De opener eindigt op zijn eigen aanvalsafstand"), static_cast<double>(Opener->StandOffDistance), OpenerStandOff, 0.01);
			return Opener;
		}

		/** Eén opener op een echte pop op Distance cm recht voor het personage. */
		void CheckOpenerConnectsFrom(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, double Distance)
		{
			const FString Label = FString::Printf(TEXT("Van %.0f cm"), Distance);
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return;
			}
			URRCombatComponent* Combat = Scene.Combat;
			const URRMoveset* Moveset = Combat->GetMoveset();
			const FRRAttackDefinition* Opener = GetOpener(Test, Moveset);
			ARRTrainingDummy* Dummy = Scene.SpawnTrainingDummyAt(Test, FVector2D(Distance, 0.0), 180.0);
			if (!Opener || !Dummy)
			{
				return;
			}
			const URRHealthTestListener* Events = PrepareRealDummy(Scene, *Dummy, Opener->Damage);
			const UAnimInstance* AnimInstance = Scene.GetAnimInstance();

			const FVector StartLocation = Scene.Player->GetActorLocation();
			const FVector DummyLocation = Dummy->GetCombatTargetLocation();
			const FRRWarpPoint EndPoint = RRCombatTargeting::ComputeWarpPoint(StartLocation, Scene.Player->GetActorRotation(), DummyLocation, OpenerStandOff);

			if (!Test.TestTrue(*FString::Printf(TEXT("%s: de aanval start"), *Label), Combat->TryAttack()))
			{
				return;
			}
			Test.TestTrue(*FString::Printf(TEXT("%s: de pop is het doelwit"), *Label), Combat->GetCurrentTarget() == Dummy);
			const FRRAttackDefinition* Attack = FindPlayingAttack(*AnimInstance, *Moveset, 0);
			if (!Test.TestTrue(*FString::Printf(TEXT("%s: de opener speelt (gezien: %s)"), *Label, Attack && Attack->Montage ? *Attack->Montage->GetName() : TEXT("niets")), Attack == Opener))
			{
				return;
			}

			const UAnimMontage* Montage = Opener->Montage;
			float HitPosition = -1.f;
			float HitElapsed = -1.f;
			double FromEndAtHit = -1.0;
			float Elapsed = 0.f;
			for (int32 Frame = 0; Frame < MaxAttackFrames && Combat->GetCombatState() == ERRCombatState::Attacking; ++Frame)
			{
				Scene.TestWorld.Tick(1, FrameTime);
				Elapsed += FrameTime;
				if (HitPosition < 0.f && Events->ChangedCount > 0)
				{
					HitPosition = AnimInstance->Montage_GetPosition(Montage);
					HitElapsed = Elapsed;
					FromEndAtHit = FVector::Dist2D(Scene.Player->GetActorLocation(), EndPoint.Location);
				}
			}
			const double FinalDistance = FVector::Dist2D(Scene.Player->GetActorLocation(), DummyLocation);
			Test.AddInfo(FString::Printf(TEXT("%s: eerste treffer op %.3f s in de montage (%.3f s na de start), dan %.1f cm van de eindpositie; na de slag %.1f cm van de pop; %d treffer(s), schade %.1f."),
				*Label, HitPosition, HitElapsed, FromEndAtHit, FinalDistance, Events->ChangedCount, GetDamageTaken(*Dummy)));

			if (!Test.TestTrue(*FString::Printf(TEXT("%s: de opener raakt de pop"), *Label), HitPosition >= 0.f))
			{
				return;
			}
			// De treffer telt in de frame waarin het raakvenster de pop vindt; de positie is die aan het einde van die frame.
			Test.TestTrue(*FString::Printf(TEXT("%s: de eerste treffer valt tussen %.2f en %.2f s (gemeten %.3f s)"), *Label, OpenerHitStart, OpenerHitEnd, HitPosition),
				HitPosition >= OpenerHitStart && HitPosition <= OpenerHitEnd + FrameTime);
			Test.TestTrue(*FString::Printf(TEXT("%s: bij de treffer staat de aanvaller hoogstens %.0f cm van zijn eindpositie (gemeten %.1f cm)"), *Label, OpenerArrivalAtHit, FromEndAtHit),
				FromEndAtHit <= OpenerArrivalAtHit);
			Test.TestEqual(*FString::Printf(TEXT("%s: de opener raakt één keer"), *Label), Events->ChangedCount, 1);
			Test.TestEqual(*FString::Printf(TEXT("%s: na de aanval staat de aanvaller op de aanvalsafstand van de opener"), *Label), FinalDistance, OpenerStandOff, WarpArrivalTolerance);
		}
	}

	bool RealOpenerConnects(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		// De kleinste afstand van de opener, het midden, en de grens van MaxWarpDistance.
		for (const double Distance : {300.0, 450.0, 600.0})
		{
			CheckOpenerConnectsFrom(Test, CharacterClassPath, Distance);
		}
		return true;
	}

	bool RealOpenerNotFromClose(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}
		URRCombatComponent* Combat = Scene.Combat;
		const URRMoveset* Moveset = Combat->GetMoveset();
		const FRRAttackDefinition* Opener = GetOpener(Test, Moveset);
		ARRTrainingDummy* Dummy = Scene.SpawnTrainingDummyAt(Test, FVector2D(150.0, 0.0), 180.0);
		if (!Opener || !Dummy)
		{
			return false;
		}
		const FRRAttackDefinition& General = Moveset->ComboSteps[0].Attacks.Last();
		PrepareRealDummy(Scene, *Dummy, General.Damage);

		if (!Test.TestTrue(TEXT("De aanval start"), Combat->TryAttack()))
		{
			return false;
		}
		Test.TestTrue(TEXT("De pop is het doelwit"), Combat->GetCurrentTarget() == Dummy);
		const FRRAttackDefinition* Attack = FindPlayingAttack(*Scene.GetAnimInstance(), *Moveset, 0);
		const FString Playing = Attack && Attack->Montage ? Attack->Montage->GetName() : FString(TEXT("niets"));
		Test.TestTrue(*FString::Printf(TEXT("Van 150 cm speelt de opener niet (gezien: %s)"), *Playing), Attack != Opener);
		Test.TestTrue(*FString::Printf(TEXT("Van 150 cm speelt de algemene aanval van stap 0, AM_Attack_01 (gezien: %s)"), *Playing), Attack == &General && Playing == TEXT("AM_Attack_01"));
		Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());
		return true;
	}

	namespace
	{
		// Grenzen uit docs/specs/fase-3-draaien.md. De draai van de GASP-animaties haalt hoogstens 500 graden per seconde.
		constexpr double MaxTurnSpeed = 720.0;
		// Hoekvakken van 45 graden: aan de rand draait Skew Warp de halve breedte bij. Een graad marge voor de meting.
		constexpr double MaxWarpTurn = 22.5 + 1.0;
		// Afstand (cm) van de pop: binnen bereik van de draai-aanvallen, onder de kleinste afstand van de opener.
		constexpr double TurnTargetDistance = 200.0;
		// Zo ver (graden) binnen de rand van het hoekvak staat de pop bij de randmetingen.
		constexpr double SectorEdgeMargin = 2.0;

		/** Eén draai-aanval op een pop onder Angle graden (rechts positief) van de kijkrichting. */
		void CheckTurnAttackAt(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, int32 AttackIndex, double Angle)
		{
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return;
			}
			URRCombatComponent* Combat = Scene.Combat;
			const URRMoveset* Moveset = Combat->GetMoveset();
			if (!Moveset || !Moveset->ComboSteps.IsValidIndex(0) || !Moveset->ComboSteps[0].Attacks.IsValidIndex(AttackIndex))
			{
				Test.AddError(TEXT("De moveset van het personage veranderde tijdens de test"));
				return;
			}
			const FRRAttackDefinition& Wanted = Moveset->ComboSteps[0].Attacks[AttackIndex];
			const FString Label = FString::Printf(TEXT("%s op %.1f graden"), Wanted.Montage ? *Wanted.Montage->GetName() : TEXT("(geen montage)"), Angle);

			const double StartYaw = Scene.Player->GetActorRotation().Yaw;
			const double DummyYaw = StartYaw + Angle;
			const FVector Start = Scene.Player->GetActorLocation();
			const FVector Toward = FRotator(0.0, DummyYaw, 0.0).Vector();
			ARRTrainingDummy* Dummy = Scene.SpawnTrainingDummyAt(Test, FVector2D(Start.X + Toward.X * TurnTargetDistance, Start.Y + Toward.Y * TurnTargetDistance), DummyYaw + 180.0);
			if (!Dummy)
			{
				return;
			}
			const URRHealthTestListener* Events = PrepareRealDummy(Scene, *Dummy, Wanted.Damage);
			const UAnimInstance* AnimInstance = Scene.GetAnimInstance();

			if (!Test.TestTrue(*FString::Printf(TEXT("%s: de aanval start"), *Label), Combat->TryAttack()))
			{
				return;
			}
			Test.TestTrue(*FString::Printf(TEXT("%s: de pop is het doelwit"), *Label), Combat->GetCurrentTarget() == Dummy);
			const FRRAttackDefinition* Playing = FindPlayingAttack(*AnimInstance, *Moveset, 0);
			if (!Test.TestTrue(*FString::Printf(TEXT("%s: de stap kiest deze draai-aanval (gezien: %s)"), *Label, Playing && Playing->Montage ? *Playing->Montage->GetName() : TEXT("niets")), Playing == &Wanted))
			{
				return;
			}

			double PreviousYaw = Scene.Player->GetActorRotation().Yaw;
			double MaxSpeed = 0.0;
			for (int32 Frame = 0; Frame < MaxAttackFrames && Combat->GetCombatState() == ERRCombatState::Attacking; ++Frame)
			{
				Scene.TestWorld.Tick(1, FrameTime);
				const double Yaw = Scene.Player->GetActorRotation().Yaw;
				MaxSpeed = FMath::Max(MaxSpeed, FMath::Abs(FRotator::NormalizeAxis(Yaw - PreviousYaw)) / FrameTime);
				PreviousYaw = Yaw;
			}

			const UAnimMontage* Montage = Wanted.Montage;
			const double AnimationYaw = UMotionWarpingUtilities::ExtractRootMotionFromAnimation(Montage, 0.f, Montage->GetPlayLength()).Rotator().Yaw;
			const double Turned = FRotator::NormalizeAxis(Scene.Player->GetActorRotation().Yaw - StartYaw);
			const double WarpTurn = FMath::Abs(FRotator::NormalizeAxis(Turned - AnimationYaw));
			Test.AddInfo(FString::Printf(TEXT("%s: gedraaid %.1f graden, waarvan de animatie %.1f; warp %.1f graden; snelste frame %.0f graden/s; %d treffer(s)."),
				*Label, Turned, AnimationYaw, WarpTurn, MaxSpeed, Events->ChangedCount));

			Test.TestEqual(*FString::Printf(TEXT("%s: de aanval raakt de pop één keer"), *Label), Events->ChangedCount, 1);
			Test.TestTrue(*FString::Printf(TEXT("%s: de capsule draait hoogstens %.0f graden/s (gemeten %.0f)"), *Label, MaxTurnSpeed, MaxSpeed), MaxSpeed <= MaxTurnSpeed);
			Test.TestTrue(*FString::Printf(TEXT("%s: de warp draait hoogstens %.1f graden bij (gemeten %.1f)"), *Label, MaxWarpTurn, WarpTurn), WarpTurn <= MaxWarpTurn);
			Test.TestTrue(*FString::Printf(TEXT("%s: na de aanval kijkt het personage naar de pop (afwijking %.1f graden)"), *Label, FRotator::NormalizeAxis(Turned - Angle)),
				FMath::Abs(FRotator::NormalizeAxis(Turned - Angle)) <= 5.0);
		}
	}

	bool RealTurnAttackPerSector(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Probe;
		if (!Probe.Setup(Test, CharacterClassPath))
		{
			return false;
		}
		const URRMoveset* Moveset = Probe.Combat->GetMoveset();
		if (!Test.TestTrue(TEXT("Het personage heeft een moveset met een stap 0"), Moveset && Moveset->ComboSteps.IsValidIndex(0)))
		{
			return false;
		}

		int32 NumTurnAttacks = 0;
		const TArray<FRRAttackDefinition>& Attacks = Moveset->ComboSteps[0].Attacks;
		for (int32 Index = 0; Index < Attacks.Num(); ++Index)
		{
			const FRRAttackConditions& Conditions = Attacks[Index].Conditions;
			if (!HasDirectionCondition(Attacks[Index]))
			{
				continue;
			}
			++NumTurnAttacks;
			const double Low = Conditions.MinTargetAngle;
			const double High = Conditions.MaxTargetAngle > 0.f ? Conditions.MaxTargetAngle : 180.0;
			// Rechts is positief; een vak zonder kant (naar achter) meten we links.
			const double Sign = Conditions.TargetSide == ERRTargetSide::Right ? 1.0 : -1.0;
			for (const double Angle : {Low + SectorEdgeMargin, 0.5 * (Low + High), High - SectorEdgeMargin})
			{
				CheckTurnAttackAt(Test, CharacterClassPath, Index, Sign * Angle);
			}
		}
		Test.TestTrue(TEXT("Stap 0 heeft draai-aanvallen"), NumTurnAttacks > 0);
		return true;
	}

	bool RealStickPicksDummy(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		// Zoals DUMMIES in Tools/EditorScripts/fase3_assets.py: hoek (graden, vanaf de kijkrichting van de speler, rechts is
		// positief) en afstand (cm). Elke pop kijkt naar de start van de speler.
		struct FDummyPlacement
		{
			const TCHAR* Name;
			double Angle;
			double Distance;
		};
		const FDummyPlacement Placements[] = {
			{TEXT("TrainingDummy"), -40.0, 260.0},
			{TEXT("TrainingDummy_2"), -8.0, 480.0},
			{TEXT("TrainingDummy_3"), 25.0, 330.0},
			{TEXT("TrainingDummy_4"), 55.0, 520.0},
		};
		constexpr int32 NumDummies = UE_ARRAY_COUNT(Placements);

		// Elke slag in een eigen scène: het personage staat op de start, de combo begint bij stap 0 en geen pop is al geraakt.
		for (int32 Chosen = 0; Chosen < NumDummies; ++Chosen)
		{
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return false;
			}
			URRCombatComponent* Combat = Scene.Combat;
			const URRMoveset* Moveset = Combat->GetMoveset();
			if (!Test.TestNotNull(TEXT("Het personage heeft een moveset"), Moveset))
			{
				return false;
			}
			float MaxDamage = 0.f;
			for (const FRRAttackDefinition& Attack : Moveset->ComboSteps[0].Attacks)
			{
				MaxDamage = FMath::Max(MaxDamage, Attack.Damage);
			}

			ARRTrainingDummy* Dummies[NumDummies] = {};
			const URRHealthTestListener* Events[NumDummies] = {};
			for (int32 Index = 0; Index < NumDummies; ++Index)
			{
				const double Radians = FMath::DegreesToRadians(Placements[Index].Angle);
				const FVector2D Location(FMath::Cos(Radians) * Placements[Index].Distance, FMath::Sin(Radians) * Placements[Index].Distance);
				Dummies[Index] = Scene.SpawnTrainingDummyAt(Test, Location, Placements[Index].Angle + 180.0);
				if (!Dummies[Index])
				{
					return false;
				}
				Events[Index] = PrepareRealDummy(Scene, *Dummies[Index], MaxDamage);
			}

			const FDummyPlacement& Target = Placements[Chosen];
			const double Radians = FMath::DegreesToRadians(Target.Angle);
			PushStick(Scene, FVector(FMath::Cos(Radians), FMath::Sin(Radians), 0.0));
			if (!Test.TestTrue(*FString::Printf(TEXT("Stick naar %s: de aanval start"), Target.Name), Combat->TryAttack()))
			{
				return false;
			}
			const FRRAttackDefinition* Attack = FindPlayingAttack(*Scene.GetAnimInstance(), *Moveset, 0);
			const AActor* CurrentTarget = Combat->GetCurrentTarget();
			Test.TestTrue(*FString::Printf(TEXT("Stick naar %s: die pop is het doelwit (gekozen: %s)"), Target.Name, CurrentTarget ? *CurrentTarget->GetName() : TEXT("geen")),
				CurrentTarget == Dummies[Chosen]);
			Test.TestTrue(*FString::Printf(TEXT("Stick naar %s: de aanval loopt af"), Target.Name), Scene.TickUntilFree());

			FString Hits;
			for (int32 Index = 0; Index < NumDummies; ++Index)
			{
				Hits += FString::Printf(TEXT(" %s %d"), Placements[Index].Name, Events[Index]->ChangedCount);
			}
			Test.AddInfo(FString::Printf(TEXT("Stick naar %s (%.0f graden, %.0f cm): %s; treffers:%s."), Target.Name, Target.Angle, Target.Distance,
				Attack && Attack->Montage ? *Attack->Montage->GetName() : TEXT("geen aanval"), *Hits));
			for (int32 Index = 0; Index < NumDummies; ++Index)
			{
				const int32 Expected = Index == Chosen ? 1 : 0;
				Test.TestEqual(*FString::Printf(TEXT("Stick naar %s: %s wordt %d keer geraakt"), Target.Name, Placements[Index].Name, Expected), Events[Index]->ChangedCount, Expected);
			}
		}
		return true;
	}

	namespace
	{
		using FReactionMontages = TMap<ERRHitDirection, TObjectPtr<UAnimMontage>>;

		/** Wat een testscène met de reactie- en nederlaagmontages uit de Blueprint van de speler doet. */
		enum class EPlayerMontages : uint8
		{
			/** Leeg: het scenario vult ze zelf, of wil geen root motion van een nederlaag. */
			Cleared,
			/** Zoals in de Blueprint, voor de scenario's op de echte assets. */
			FromBlueprint
		};

		/**
		 * Alles wat een scenario met een geraakte speler nodig heeft: een vijandig testdoelwit als aanvaller, een luisteraar op
		 * het combat-component, en de instellingen van de reacties. Die zijn EditDefaultsOnly en komen uit de Blueprint; de
		 * scenario's beginnen met lege montagelijsten en vullen ze zelf, los van wat het asset heeft.
		 */
		struct FHitScene
		{
			FCombatTestScene Scene;
			ARRTestCombatTarget* Enemy = nullptr;
			URRHealthComponent* Health = nullptr;
			URRCombatTestListener* Events = nullptr;
			FReactionMontages* Reactions = nullptr;
			FReactionMontages* Defeats = nullptr;
			float* StaggerDuration = nullptr;
			float* RecoverDelay = nullptr;

			bool Setup(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, EPlayerMontages PlayerMontages = EPlayerMontages::Cleared)
			{
				if (!Scene.Setup(Test, CharacterClassPath))
				{
					return false;
				}

				// Ver achter de speler en buiten MaxWarpDistance: een aanval van de speler kiest de aanvaller niet.
				Enemy = Scene.SpawnAt<ARRTestCombatTarget>(FVector2D(-Scene.Combat->GetMaxWarpDistance() - 200.0, 0.0));
				Health = Scene.Player->GetHealthComponent();
				Reactions = FindMontages(Test, TEXT("HitReactionMontages"));
				Defeats = FindMontages(Test, TEXT("DefeatMontages"));
				StaggerDuration = FindFloat(Test, *Scene.Combat, TEXT("StaggerDuration"));
				RecoverDelay = FindFloat(Test, *Scene.Player, TEXT("RecoverDelay"));
				if (!Test.TestNotNull(TEXT("De aanvaller spawnt"), Enemy) || !Test.TestNotNull(TEXT("De speler heeft levenspunten"), Health) || !Reactions || !Defeats || !StaggerDuration || !RecoverDelay)
				{
					return false;
				}
				Enemy->Team = ERRCombatTeam::Enemy;
				if (PlayerMontages == EPlayerMontages::Cleared)
				{
					Reactions->Reset();
					Defeats->Reset();
				}

				Events = NewObject<URRCombatTestListener>(GetTransientPackage());
				Scene.TestObjects.Emplace(Events);
				Events->Listen(*Scene.Combat);
				return true;
			}

			/** Een slag van de aanvaller op de speler. StrikeDirection is de richting waarin de slag beweegt. */
			bool HitPlayer(float Damage, const FVector& StrikeDirection)
			{
				FRRHitInfo Hit;
				Hit.Instigator = Enemy;
				Hit.Damage = Damage;
				Hit.StrikeDirection = StrikeDirection.GetSafeNormal2D();
				Hit.HitLocation = Scene.Player->GetActorLocation() - Hit.StrikeDirection * 40.0;
				return Scene.Player->ReceiveHit(Hit);
			}

			/** Een slag van voor: tegen de kijkrichting van de speler in. */
			bool HitPlayerFromFront(float Damage) { return HitPlayer(Damage, -Scene.Player->GetActorForwardVector()); }

			ERRCombatState GetState() const { return Scene.Combat->GetCombatState(); }

		private:
			FReactionMontages* FindMontages(FAutomationTestBase& Test, const TCHAR* PropertyName)
			{
				const FMapProperty* Property = FindFProperty<FMapProperty>(URRCombatComponent::StaticClass(), PropertyName);
				if (!Test.TestNotNull(*FString::Printf(TEXT("Het combat-component heeft de montagelijst %s"), PropertyName), Property))
				{
					return nullptr;
				}
				return Property->ContainerPtrToValuePtr<FReactionMontages>(Scene.Combat);
			}

			static float* FindFloat(FAutomationTestBase& Test, UObject& Object, const TCHAR* PropertyName)
			{
				const FFloatProperty* Property = FindFProperty<FFloatProperty>(Object.GetClass(), PropertyName);
				if (!Test.TestNotNull(*FString::Printf(TEXT("%s heeft %s"), *Object.GetName(), PropertyName), Property))
				{
					return nullptr;
				}
				return Property->ContainerPtrToValuePtr<float>(&Object);
			}
		};
	}

	bool PlayerHitStaggers(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FHitScene Hit;
		if (!Hit.Setup(Test, CharacterClassPath))
		{
			return false;
		}
		FCombatTestScene& Scene = Hit.Scene;
		UAnimMontage* Front = Scene.MakeAttackMontage();
		UAnimMontage* Back = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("De reactie van voor is er"), Front) || !Test.TestNotNull(TEXT("De reactie van achter is er"), Back))
		{
			return false;
		}
		Hit.Reactions->Add(ERRHitDirection::Front, Front);
		Hit.Reactions->Add(ERRHitDirection::Back, Back);

		const UAnimInstance* AnimInstance = Scene.GetAnimInstance();
		const float MaxHealth = Hit.Health->GetMaxHealth();
		constexpr float Damage = 15.f;
		constexpr float SecondDamage = 5.f;
		Test.TestTrue(TEXT("Een vijand mag de speler kiezen"), Scene.Player->CanBeTargetedBy(*Hit.Enemy));

		// Een slag in de rug.
		if (!Test.TestTrue(TEXT("De slag komt aan"), Hit.HitPlayer(Damage, Scene.Player->GetActorForwardVector())))
		{
			return false;
		}
		Test.TestEqual(TEXT("De speler verliest de schade van de slag"), Hit.Health->GetHealth(), MaxHealth - Damage);
		Test.TestEqual(TEXT("De speler is Staggered"), Hit.GetState(), ERRCombatState::Staggered);
		Test.TestTrue(TEXT("Een slag in de rug speelt de reactie van achter"), AnimInstance->Montage_IsActive(Back));
		Test.TestFalse(TEXT("De reactie van voor speelt niet"), AnimInstance->Montage_IsActive(Front));
		Test.TestTrue(TEXT("Een speler die Staggered is, blijft een doelwit"), Scene.Player->CanBeTargetedBy(*Hit.Enemy));
		if (Test.TestEqual(TEXT("Eén melding van de treffer"), Hit.Events->Hits.Num(), 1))
		{
			const URRCombatTestListener::FReceivedHit& Received = Hit.Events->Hits[0];
			Test.TestTrue(TEXT("De melding noemt de aanvaller"), Received.Instigator.Get() == Hit.Enemy);
			Test.TestEqual(TEXT("De melding draagt de schade"), Received.Damage, Damage);
			Test.TestFalse(TEXT("De slag versloeg de speler niet"), Received.bDefeated);
			Test.TestEqual(TEXT("Bij de melding is de speler al Staggered"), Received.StateAtHit, ERRCombatState::Staggered);
		}

		// Een nieuwe treffer komt aan en start dezelfde reactie opnieuw. Het uitfaden van de vorige maakt de speler niet vrij.
		Scene.TickSeconds(0.3f);
		Test.TestTrue(TEXT("De reactie speelt echt af"), AnimInstance->Montage_GetPosition(Back) > 0.2f);
		Test.TestTrue(TEXT("Een slag op een speler die Staggered is, komt aan"), Hit.HitPlayer(SecondDamage, Scene.Player->GetActorForwardVector()));
		Test.TestEqual(TEXT("De tweede slag kost ook levenspunten"), Hit.Health->GetHealth(), MaxHealth - Damage - SecondDamage);
		Test.TestTrue(TEXT("De reactie begint opnieuw"), AnimInstance->Montage_GetPosition(Back) < 0.05f);
		Test.TestEqual(TEXT("Twee meldingen van een treffer"), Hit.Events->Hits.Num(), 2);

		// De speler is vrij zodra de reactie begint uit te faden, dus voor het vangnet, dat pas na de hele montage komt.
		const double HitTime = Scene.TestWorld.GetWorld().GetTimeSeconds();
		const float BlendOutStart = GetBlendOutStart(*Back);
		Test.TestTrue(TEXT("Het uitfaden begint ruim voor het einde van de montage"), Back->GetPlayLength() - BlendOutStart > 5.f * FrameTime);
		Test.TestTrue(TEXT("De speler komt weer vrij"), Scene.TickUntilFree());
		Test.TestEqual(TEXT("De speler is vrij als de tweede reactie begint uit te faden"), Scene.TestWorld.GetWorld().GetTimeSeconds() - HitTime, static_cast<double>(BlendOutStart), 3.0 * FrameTime);
		Test.TestEqual(TEXT("De wissels van toestand"), Hit.Events->DescribeStateChanges(), FString(TEXT("Free>Staggered Staggered>Free")));

		// Van links is er geen reactie: die van voor speelt.
		Test.TestTrue(TEXT("Een slag van links komt aan"), Hit.HitPlayer(1.f, Scene.Player->GetActorRightVector()));
		Test.TestTrue(TEXT("Zonder reactie voor links speelt die van voor"), AnimInstance->Montage_IsActive(Front));
		Test.TestEqual(TEXT("Ook dan is de speler Staggered"), Hit.GetState(), ERRCombatState::Staggered);
		Test.TestTrue(TEXT("De speler komt weer vrij na de derde slag"), Scene.TickUntilFree());
		Test.TestTrue(TEXT("Daarna kan de speler weer aanvallen"), Scene.Combat->TryAttack());

		return true;
	}

	bool PlayerHitInterruptsAttack(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FHitScene Hit;
		if (!Hit.Setup(Test, CharacterClassPath))
		{
			return false;
		}
		FCombatTestScene& Scene = Hit.Scene;
		URRCombatComponent* Combat = Scene.Combat;
		ARRTrainingDummy* Target = Scene.SpawnAt(FVector2D(300.0, 0.0));
		const UAnimMontage* Source = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("De pop spawnt"), Target) || !Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Source))
		{
			return false;
		}
		const float WindowEnd = GetBlendOutStart(*Source);
		const float ComboStart = WindowEnd * 0.5f;
		const TArray<UAnimMontage*> Montages = {Scene.MakeAttackMontage(ComboStart, WindowEnd), Scene.MakeAttackMontage(ComboStart, WindowEnd)};
		for (UAnimMontage* Montage : Montages)
		{
			Scene.AddHitWindow(*Montage, 0.f, WindowEnd, HitTestSocket, HitTestRadius);
		}
		Scene.UseMoveset(Montages);
		UAnimInstance* AnimInstance = Scene.GetAnimInstance();
		const EVisibilityBasedAnimTickOption TickOption = Scene.Player->GetMesh()->VisibilityBasedAnimTickOption;

		// Zonder reactiemontage duurt Staggered kort. De druk in de buffer is dan nog vers: alleen een lege buffer start niets.
		constexpr float ShortStagger = 0.1f;
		*Hit.StaggerDuration = ShortStagger;
		if (!Test.TestTrue(TEXT("De aanval start"), Combat->RequestAttack()) || !Test.TestTrue(TEXT("Het raakvenster opent"), Scene.TickUntil([Combat] { return Combat->IsHitWindowOpen(); }, 10)))
		{
			return false;
		}
		Test.TestFalse(TEXT("Een druk voor het combovenster wacht in de buffer"), Combat->RequestAttack());
		Test.TestTrue(TEXT("De slag op de aanvallende speler komt aan"), Hit.HitPlayerFromFront(10.f));

		Test.TestEqual(TEXT("De speler is Staggered"), Hit.GetState(), ERRCombatState::Staggered);
		Test.TestFalse(TEXT("De aanvalsmontage stopt, ook zonder reactiemontage"), AnimInstance->Montage_IsActive(Montages[0]));
		Test.TestFalse(TEXT("Het raakvenster is dicht"), Combat->IsHitWindowOpen());
		Test.TestNull(TEXT("Er is geen doelwit meer"), Combat->GetCurrentTarget());
		Test.TestNull(TEXT("Het warp target is weg"), Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName()));
		Test.TestEqual(TEXT("De instelling van de mesh staat terug"), Scene.Player->GetMesh()->VisibilityBasedAnimTickOption, TickOption);
		Test.TestEqual(TEXT("De combo is voorbij"), Combat->GetComboStep(), static_cast<int32>(INDEX_NONE));

		Test.TestTrue(TEXT("Staggered is voorbij terwijl de druk nog vers zou zijn"), Scene.TickUntil([&Hit] { return Hit.GetState() != ERRCombatState::Staggered; }, FMath::CeilToInt(ShortStagger / FrameTime) + 3));
		Test.TestEqual(TEXT("De druk van voor de treffer start geen aanval"), Hit.GetState(), ERRCombatState::Free);
		Scene.TestWorld.Tick(5, FrameTime);
		Test.TestEqual(TEXT("De speler blijft vrij"), Hit.GetState(), ERRCombatState::Free);
		Test.TestEqual(TEXT("De aanval gaat rechtstreeks over in Staggered"), Hit.Events->DescribeStateChanges(), FString(TEXT("Free>Attacking Attacking>Staggered Staggered>Free")));
		Test.TestEqual(TEXT("De afgebroken aanval raakt de pop niet"), GetDamageTaken(*Target), 0.f);

		// Met een open combovenster, en nu met een reactiemontage. De combo begon opnieuw bij stap 0.
		UAnimMontage* Front = Scene.MakeAttackMontage();
		Hit.Reactions->Add(ERRHitDirection::Front, Front);
		if (!Test.TestTrue(TEXT("Een nieuwe aanval start"), Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestEqual(TEXT("Na de treffer begint de combo bij stap 0"), Combat->GetComboStep(), 0);
		if (!Test.TestTrue(TEXT("Het combovenster opent"), Scene.TickUntil([Combat] { return Combat->IsComboWindowOpen(); })))
		{
			return false;
		}
		Test.TestTrue(TEXT("De tweede slag komt aan"), Hit.HitPlayerFromFront(10.f));
		Test.TestFalse(TEXT("Het combovenster is dicht"), Combat->IsComboWindowOpen());
		Test.TestFalse(TEXT("De aanvalsmontage stopt"), AnimInstance->Montage_IsActive(Montages[0]));
		Test.TestTrue(TEXT("De reactie speelt"), AnimInstance->Montage_IsActive(Front));

		// De afgebroken montage faadt uit en meldt haar einde: dat maakt de speler niet vrij.
		Scene.TickSeconds(Montages[0]->GetDefaultBlendOutTime() + 0.1f);
		Test.TestEqual(TEXT("De eindmelding van de afgebroken aanval maakt de speler niet vrij"), Hit.GetState(), ERRCombatState::Staggered);
		Test.TestFalse(TEXT("Tijdens de reactie is er geen raakvenster"), Combat->IsHitWindowOpen());
		Test.TestTrue(TEXT("De speler komt weer vrij"), Scene.TickUntilFree());

		return true;
	}

	bool StaggerWithoutMontageEnds(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FHitScene Hit;
		if (!Hit.Setup(Test, CharacterClassPath))
		{
			return false;
		}
		FCombatTestScene& Scene = Hit.Scene;
		const float Duration = *Hit.StaggerDuration;
		const int32 DurationFrames = FMath::CeilToInt(Duration / FrameTime);
		if (!Test.TestTrue(TEXT("StaggerDuration is lang genoeg om te meten"), DurationFrames > 10))
		{
			return false;
		}

		Test.TestTrue(TEXT("Een slag zonder reactiemontage komt aan"), Hit.HitPlayerFromFront(10.f));
		Test.TestEqual(TEXT("Ook zonder montage is de speler Staggered"), Hit.GetState(), ERRCombatState::Staggered);
		Scene.TestWorld.Tick(DurationFrames - 3, FrameTime);
		Test.TestEqual(TEXT("Voor StaggerDuration is de speler nog Staggered"), Hit.GetState(), ERRCombatState::Staggered);

		// Een nieuwe treffer begint opnieuw te tellen.
		Test.TestTrue(TEXT("De tweede slag komt aan"), Hit.HitPlayerFromFront(10.f));
		Scene.TestWorld.Tick(DurationFrames - 3, FrameTime);
		Test.TestEqual(TEXT("De tweede treffer begint opnieuw te tellen"), Hit.GetState(), ERRCombatState::Staggered);
		Scene.TestWorld.Tick(6, FrameTime);
		Test.TestEqual(TEXT("Na StaggerDuration is de speler vrij"), Hit.GetState(), ERRCombatState::Free);

		// Met StaggerDuration 0 blijft de speler niet hangen: een timer van nul seconden bestaat niet.
		*Hit.StaggerDuration = 0.f;
		Test.TestTrue(TEXT("De derde slag komt aan"), Hit.HitPlayerFromFront(10.f));
		Scene.TestWorld.Tick(3, FrameTime);
		Test.TestEqual(TEXT("Met StaggerDuration 0 is de speler meteen weer vrij"), Hit.GetState(), ERRCombatState::Free);

		return true;
	}

	bool StaggerSurvivesLostMontage(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FHitScene Hit;
		if (!Hit.Setup(Test, CharacterClassPath))
		{
			return false;
		}
		FCombatTestScene& Scene = Hit.Scene;
		UAnimMontage* Front = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("De reactie van voor is er"), Front))
		{
			return false;
		}
		Hit.Reactions->Add(ERRHitDirection::Front, Front);
		const int32 LimitFrames = FMath::CeilToInt((Front->GetPlayLength() + 0.3f) / FrameTime);
		const auto IsFree = [&Hit] { return Hit.GetState() == ERRCombatState::Free; };

		// De animatie start opnieuw midden in de reactie. Met een Animation Blueprint is de montage dan weg zonder melding; op
		// UAF doet InitAnim niets en loopt ze gewoon af.
		Test.TestTrue(TEXT("De slag komt aan"), Hit.HitPlayerFromFront(1.f));
		Scene.TestWorld.Tick(10, FrameTime);
		Scene.Player->GetMesh()->InitAnim(true);
		Test.TestTrue(TEXT("Na een herstart van de animatie komt de speler vrij"), Scene.TickUntil(IsFree, LimitFrames));

		// Een montage waarvan de meldingen verloren gaan, op elke runtime.
		UAnimInstance* AnimInstance = Scene.GetAnimInstance();
		Test.TestTrue(TEXT("De tweede slag komt aan"), Hit.HitPlayerFromFront(1.f));
		FAnimMontageInstance* Instance = AnimInstance->GetActiveInstanceForMontage(Front);
		if (!Test.TestNotNull(TEXT("De reactie speelt"), Instance))
		{
			return false;
		}
		Instance->OnMontageBlendingOutStarted.Unbind();
		Instance->OnMontageEnded.Unbind();
		Scene.TickSeconds(GetBlendOutStart(*Front) * 0.5f);
		Test.TestEqual(TEXT("Halverwege de reactie is de speler nog Staggered"), Hit.GetState(), ERRCombatState::Staggered);
		Test.TestTrue(TEXT("Zonder meldingen van de montage komt de speler toch vrij"), Scene.TickUntil(IsFree, LimitFrames));

		// Een reactie die niet vanzelf uitfaadt, bijvoorbeeld een verkeerd ingestelde montage, houdt de speler niet vast.
		Front->bEnableAutoBlendOut = false;
		Test.TestTrue(TEXT("De derde slag komt aan"), Hit.HitPlayerFromFront(1.f));
		Test.TestTrue(TEXT("Na een reactie die niet uitfaadt, komt de speler vrij"), Scene.TickUntil(IsFree, LimitFrames));
		Test.TestFalse(TEXT("De reactie stopt als de speler vrijkomt"), AnimInstance->Montage_IsActive(Front));
		Test.TestTrue(TEXT("Daarna kan de speler weer aanvallen"), Scene.Combat->TryAttack());

		return true;
	}

	bool StaggerBlocksActions(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FHitScene Hit;
		if (!Hit.Setup(Test, CharacterClassPath))
		{
			return false;
		}
		FCombatTestScene& Scene = Hit.Scene;
		ARRPlayerCharacter* Player = Scene.Player;
		URRCombatComponent* Combat = Scene.Combat;

		// Vrij en tijdens een aanval telt de stick: de doelkeuze van de volgende slag leest hem.
		Player->DoMove(0.f, 1.f);
		Test.TestFalse(TEXT("Vrij geeft de stick bewegingsinvoer"), Player->GetPendingMovementInputVector().IsNearlyZero());
		Scene.TestWorld.Tick(1, FrameTime);
		if (!Test.TestTrue(TEXT("De aanval start"), Combat->TryAttack()))
		{
			return false;
		}
		Player->DoMove(0.f, 1.f);
		Test.TestFalse(TEXT("Tijdens een aanval geeft de stick bewegingsinvoer"), Player->GetPendingMovementInputVector().IsNearlyZero());
		Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());
		Scene.TickSeconds(0.5f);
		Test.TestTrue(TEXT("Vrij kan de speler springen"), Player->CanJump());

		// Zonder reactiemontage, zodat alleen de stick de speler zou kunnen verplaatsen.
		*Hit.StaggerDuration = 1.f;
		Test.TestTrue(TEXT("De slag komt aan"), Hit.HitPlayerFromFront(10.f));
		const FVector StartLocation = Player->GetActorLocation();

		Test.TestFalse(TEXT("Staggered start geen aanval"), Combat->TryAttack());
		Test.TestFalse(TEXT("Ook de aanvalsknop start niets"), Combat->RequestAttack());
		Test.TestFalse(TEXT("Staggered kan de speler niet springen"), Player->CanJump());
		Player->DoJumpStart();
		bool bLeftGround = false;
		bool bInput = false;
		for (int32 Frame = 0; Frame < 30; ++Frame)
		{
			Player->DoMove(1.f, 1.f);
			bInput |= !Player->GetPendingMovementInputVector().IsNearlyZero();
			Scene.TestWorld.Tick(1, FrameTime);
			bLeftGround |= !Player->GetCharacterMovement()->IsMovingOnGround();
		}
		Player->DoJumpEnd();
		Test.TestEqual(TEXT("Na een halve seconde is de speler nog Staggered"), Hit.GetState(), ERRCombatState::Staggered);
		Test.TestFalse(TEXT("Staggered geeft de stick geen bewegingsinvoer"), bInput);
		Test.TestFalse(TEXT("De springknop doet niets"), bLeftGround);
		Test.TestTrue(TEXT("De stick beweegt de speler niet"), FVector::Dist2D(Player->GetActorLocation(), StartLocation) < 1.0);

		// Een verse druk wacht in de buffer en start zodra de speler vrij is, zoals een druk aan het einde van een aanval.
		Scene.TickSeconds(1.f - 0.5f - Combat->GetInputBufferDuration() * 0.5f);
		Test.TestEqual(TEXT("Kort voor het einde is de speler nog Staggered"), Hit.GetState(), ERRCombatState::Staggered);
		Test.TestFalse(TEXT("Een druk kort voor het einde start nog niets"), Combat->RequestAttack());
		Test.TestTrue(TEXT("Als Staggered voorbij is, start de verse druk de aanval"), Scene.TickUntil([&Hit] { return Hit.GetState() == ERRCombatState::Attacking; }, FMath::CeilToInt(Combat->GetInputBufferDuration() / FrameTime)));

		return true;
	}

	bool PlayerDefeatAndRevive(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		{
			FHitScene Hit;
			if (!Hit.Setup(Test, CharacterClassPath))
			{
				return false;
			}
			FCombatTestScene& Scene = Hit.Scene;
			ARRPlayerCharacter* Player = Scene.Player;
			URRCombatComponent* Combat = Scene.Combat;
			UAnimMontage* Reaction = Scene.MakeAttackMontage();
			UAnimMontage* FrontDefeat = Scene.MakeAttackMontage();
			UAnimMontage* Defeat = Scene.MakeAttackMontage();
			if (!Test.TestNotNull(TEXT("De reactie is er"), Reaction) || !Test.TestNotNull(TEXT("De nederlaag is er"), Defeat))
			{
				return false;
			}
			Defeat->bEnableAutoBlendOut = false;
			Hit.Reactions->Add(ERRHitDirection::Front, Reaction);
			Hit.Defeats->Add(ERRHitDirection::Front, FrontDefeat);
			Hit.Defeats->Add(ERRHitDirection::Back, Defeat);
			const UAnimInstance* AnimInstance = Scene.GetAnimInstance();
			const float MaxHealth = Hit.Health->GetMaxHealth();
			const float HoldTime = Defeat->GetPlayLength() + 0.3f;
			Test.TestEqual(TEXT("De speler staat standaard na 3 s weer recht"), *Hit.RecoverDelay, 3.f);
			if (!Test.TestTrue(TEXT("De nederlaagmontage en de controle erna duren korter dan RecoverDelay"), HoldTime + 0.5f < *Hit.RecoverDelay))
			{
				return false;
			}

			// De laatste slag valt midden in een eigen aanval, in de rug.
			if (!Test.TestTrue(TEXT("De aanval start"), Combat->TryAttack()))
			{
				return false;
			}
			Scene.TestWorld.Tick(5, FrameTime);
			Test.TestTrue(TEXT("De laatste slag komt aan"), Hit.HitPlayer(MaxHealth + 10.f, Player->GetActorForwardVector()));
			Test.TestEqual(TEXT("De speler is Defeated"), Hit.GetState(), ERRCombatState::Defeated);
			Test.TestTrue(TEXT("De nederlaag voor een slag in de rug speelt"), AnimInstance->Montage_IsActive(Defeat));
			Test.TestFalse(TEXT("De nederlaag van voor speelt niet"), AnimInstance->Montage_IsActive(FrontDefeat));
			Test.TestFalse(TEXT("De reactie speelt niet"), AnimInstance->Montage_IsActive(Reaction));
			Test.TestFalse(TEXT("Een verslagen speler is geen doelwit"), Player->CanBeTargetedBy(*Hit.Enemy));
			if (Test.TestEqual(TEXT("Eén melding van de treffer"), Hit.Events->Hits.Num(), 1))
			{
				Test.TestTrue(TEXT("De melding zegt dat de speler verslagen is"), Hit.Events->Hits[0].bDefeated);
				Test.TestEqual(TEXT("De melding draagt de schade van de slag"), Hit.Events->Hits[0].Damage, MaxHealth + 10.f);
			}

			Test.TestFalse(TEXT("Een slag op een verslagen speler komt niet aan"), Hit.HitPlayerFromFront(10.f));
			Test.TestEqual(TEXT("Een slag die niet aankomt, wordt niet gemeld"), Hit.Events->Hits.Num(), 1);
			Test.TestFalse(TEXT("Een verslagen speler valt niet aan"), Combat->TryAttack());
			Test.TestFalse(TEXT("Een verslagen speler springt niet"), Player->CanJump());
			Player->DoMove(0.f, 1.f);
			Test.TestTrue(TEXT("Een verslagen speler beweegt niet met de stick"), Player->GetPendingMovementInputVector().IsNearlyZero());

			Scene.TickSeconds(HoldTime);
			Test.TestEqual(TEXT("Na de nederlaagmontage ligt de speler nog"), Hit.GetState(), ERRCombatState::Defeated);
			Test.TestTrue(TEXT("De nederlaag blijft in haar laatste houding"), AnimInstance->Montage_IsActive(Defeat) && AnimInstance->Montage_GetPosition(Defeat) >= Defeat->GetPlayLength() - 0.05f);

			// Vlak voor het rechtstaan: nog verslagen. Een druk van nu start straks geen aanval.
			Scene.TickSeconds(*Hit.RecoverDelay - HoldTime - 0.1f);
			Test.TestEqual(TEXT("Voor RecoverDelay ligt de speler nog"), Hit.GetState(), ERRCombatState::Defeated);
			Test.TestFalse(TEXT("De aanvalsknop doet niets"), Combat->RequestAttack());
			Scene.TickSeconds(0.2f);
			Test.TestEqual(TEXT("Na RecoverDelay is de speler vrij"), Hit.GetState(), ERRCombatState::Free);
			Test.TestEqual(TEXT("Na RecoverDelay zijn de levenspunten vol"), Hit.Health->GetHealth(), MaxHealth);
			Test.TestFalse(TEXT("Na RecoverDelay stopt de nederlaagmontage"), AnimInstance->Montage_IsActive(Defeat));
			Test.TestTrue(TEXT("Na RecoverDelay is de speler weer een doelwit"), Player->CanBeTargetedBy(*Hit.Enemy));
			Test.TestEqual(TEXT("De wissels van toestand"), Hit.Events->DescribeStateChanges(), FString(TEXT("Free>Attacking Attacking>Defeated Defeated>Free")));

			// Een druk van tijdens de nederlaag wacht ook niet meer op een landing.
			UCharacterMovementComponent* Movement = Player->GetCharacterMovement();
			Movement->SetMovementMode(MOVE_Falling);
			Movement->SetMovementMode(MOVE_Walking);
			Test.TestEqual(TEXT("De druk van tijdens de nederlaag start geen aanval"), Hit.GetState(), ERRCombatState::Free);
			Test.TestTrue(TEXT("Een nieuwe aanval start"), Combat->TryAttack());
		}

		{
			// RecoverDelay 0: de speler blijft liggen tot iets Revive aanroept.
			FHitScene Hit;
			if (!Hit.Setup(Test, CharacterClassPath))
			{
				return false;
			}
			FCombatTestScene& Scene = Hit.Scene;
			*Hit.RecoverDelay = 0.f;
			const float MaxHealth = Hit.Health->GetMaxHealth();

			Test.TestTrue(TEXT("Een gewone slag komt aan"), Hit.HitPlayerFromFront(10.f));
			Scene.TestWorld.Tick(3, FrameTime);
			Test.TestTrue(TEXT("De laatste slag, op een speler die Staggered is, komt aan"), Hit.HitPlayerFromFront(MaxHealth));
			Scene.TickSeconds(*Hit.StaggerDuration + 0.2f);
			Test.TestEqual(TEXT("Het einde van Staggered maakt een verslagen speler niet vrij"), Hit.GetState(), ERRCombatState::Defeated);
			Scene.TickSeconds(4.f);
			Test.TestEqual(TEXT("Met RecoverDelay 0 blijft de speler liggen"), Hit.GetState(), ERRCombatState::Defeated);

			Scene.Combat->Revive();
			Test.TestEqual(TEXT("Revive maakt de speler vrij"), Hit.GetState(), ERRCombatState::Free);
			Test.TestEqual(TEXT("Revive vult de levenspunten"), Hit.Health->GetHealth(), MaxHealth);

			// Wie niet verslagen is, krijgt van Revive niets terug.
			Hit.Health->ApplyHealthChange(Hit.Enemy, -10.f);
			Scene.Combat->Revive();
			Test.TestEqual(TEXT("Revive geneest geen speler die nog staat"), Hit.Health->GetHealth(), MaxHealth - 10.f);

			// Een nederlaag zonder slag, bijvoorbeeld door een effect.
			Hit.Health->ApplyHealthChange(Hit.Enemy, -MaxHealth);
			Test.TestEqual(TEXT("Ook zonder slag is een speler op nul verslagen"), Hit.GetState(), ERRCombatState::Defeated);
			Test.TestFalse(TEXT("Ook dan is hij geen doelwit"), Scene.Player->CanBeTargetedBy(*Hit.Enemy));
		}

		return true;
	}

	bool TeamRuleTargetSelection(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		// Het dichtste doelwit is van het team van de speler, dan komt een vijand, dan een doelwit zonder team.
		URRCombatComponent* Combat = Scene.Combat;
		ARRTestCombatTarget* Friend = Scene.SpawnAt<ARRTestCombatTarget>(FVector2D(200.0, 0.0));
		ARRTestCombatTarget* Enemy = Scene.SpawnAt<ARRTestCombatTarget>(FVector2D(0.0, 350.0));
		ARRTestCombatTarget* Neutral = Scene.SpawnAt<ARRTestCombatTarget>(FVector2D(0.0, -500.0));
		UAnimMontage* Montage = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("Het doelwit van het eigen team spawnt"), Friend) || !Test.TestNotNull(TEXT("De vijand spawnt"), Enemy) || !Test.TestNotNull(TEXT("Het doelwit zonder team spawnt"), Neutral)
			|| !Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Montage))
		{
			return false;
		}
		Friend->Team = ERRCombatTeam::Player;
		Enemy->Team = ERRCombatTeam::Enemy;
		Scene.UseMoveset({Montage});

		const auto CheckTarget = [&](const TCHAR* What, const AActor* Expected) {
			if (Test.TestTrue(*FString::Printf(TEXT("%s: de aanval start"), What), Combat->TryAttack()))
			{
				const AActor* Chosen = Combat->GetCurrentTarget();
				Test.TestTrue(*FString::Printf(TEXT("%s (gekozen: %s)"), What, *GetNameSafe(Chosen)), Chosen == Expected);
				Scene.GetAnimInstance()->Montage_Stop(0.f, Montage);
			}
		};
		CheckTarget(TEXT("De speler kiest de vijand, niet het dichtere doelwit van zijn eigen team"), Enemy);
		Enemy->bTargetable = false;
		CheckTarget(TEXT("Zonder vijand kiest de speler het doelwit zonder team"), Neutral);
		Friend->Team = ERRCombatTeam::None;
		CheckTarget(TEXT("Zonder team is het dichtste doelwit wel een keuze"), Friend);

		// De speler als doelwit.
		Enemy->bTargetable = true;
		Friend->Team = ERRCombatTeam::Player;
		Test.TestEqual(TEXT("De speler is van het team Player"), RRCombatTeams::GetTeamOf(*Scene.Player), ERRCombatTeam::Player);
		Test.TestTrue(TEXT("Een vijand mag de speler kiezen"), Scene.Player->CanBeTargetedBy(*Enemy));
		Test.TestTrue(TEXT("Een aanvaller zonder team mag de speler kiezen"), Scene.Player->CanBeTargetedBy(*Neutral));
		Test.TestFalse(TEXT("Een aanvaller van het eigen team mag de speler niet kiezen"), Scene.Player->CanBeTargetedBy(*Friend));

		return true;
	}

	bool TeamRuleSweep(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		// Naast elkaar in de baan van de vuist, zoals in HitTwoTargetsInPath: de vijand is het doelwit van de slag.
		ARRTestCombatTarget* Enemy = Scene.SpawnAt<ARRTestCombatTarget>(FVector2D(300.0, 0.0));
		ARRTestCombatTarget* Friend = Scene.SpawnAt<ARRTestCombatTarget>(FVector2D(300.0, 35.0));
		UAnimMontage* Montage = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("De vijand spawnt"), Enemy) || !Test.TestNotNull(TEXT("Het doelwit van het eigen team spawnt"), Friend) || !Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Montage))
		{
			return false;
		}
		Enemy->Team = ERRCombatTeam::Enemy;
		Friend->Team = ERRCombatTeam::Player;
		Scene.AddHitWindow(*Montage, 0.f, GetBlendOutStart(*Montage), HitTestSocket, HitTestRadius);
		Scene.UseMoveset({Montage});
		const double Height = Scene.Player->GetActorLocation().Z;

		if (!Test.TestTrue(TEXT("De aanval start"), Scene.Combat->TryAttack()))
		{
			return false;
		}
		Test.TestTrue(TEXT("De vijand is het doelwit"), Scene.Combat->GetCurrentTarget() == Enemy);
		Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());
		Test.TestEqual(TEXT("De vijand krijgt één treffer"), Enemy->ReceivedHits.Num(), 1);
		Test.TestEqual(TEXT("Het doelwit van het eigen team in de baan van de vuist krijgt niets"), Friend->ReceivedHits.Num(), 0);

		// Dezelfde slag, van dezelfde plek, raakt het wel zodra het geen team meer heeft: het stond dus echt in de baan.
		Friend->Team = ERRCombatTeam::None;
		Scene.TickSeconds(0.5f);
		ResetPlayer(Scene, Height);
		Scene.TestWorld.Tick(1, FrameTime);
		if (!Test.TestTrue(TEXT("De tweede aanval start"), Scene.Combat->TryAttack()))
		{
			return false;
		}
		Test.TestTrue(TEXT("De tweede aanval loopt af"), Scene.TickUntilFree());
		Test.TestEqual(TEXT("De tweede slag raakt ook de vijand"), Enemy->ReceivedHits.Num(), 2);
		Test.TestEqual(TEXT("Zonder team krijgt hetzelfde doelwit wel een treffer"), Friend->ReceivedHits.Num(), 1);

		return true;
	}

	bool StaggerBufferedAttackReadsStick(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FHitScene Hit;
		if (!Hit.Setup(Test, CharacterClassPath))
		{
			return false;
		}
		FCombatTestScene& Scene = Hit.Scene;
		URRCombatComponent* Combat = Scene.Combat;

		// Het verste doelwit staat recht vooruit, het dichtste opzij en dus buiten de kegel van een stick naar voren.
		ARRTestCombatTarget* Far = Scene.SpawnAt<ARRTestCombatTarget>(FVector2D(500.0, 0.0));
		ARRTestCombatTarget* Near = Scene.SpawnAt<ARRTestCombatTarget>(FVector2D(0.0, -250.0));
		UAnimMontage* Montage = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("Het verste doelwit spawnt"), Far) || !Test.TestNotNull(TEXT("Het dichtste doelwit spawnt"), Near) || !Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Montage))
		{
			return false;
		}
		Scene.UseMoveset({Montage});
		constexpr int32 StaggerFrames = 30;
		*Hit.StaggerDuration = StaggerFrames * FrameTime;
		const double Height = Scene.Player->GetActorLocation().Z;

		// De stick wijst naar voren tot frame StickFrames van Staggered; de druk komt kort voor het einde.
		const auto CheckTarget = [&](const TCHAR* What, int32 StickFrames, const AActor* Expected) {
			ResetPlayer(Scene, Height);
			Scene.TestWorld.Tick(3, FrameTime);
			Test.TestTrue(*FString::Printf(TEXT("%s: de slag komt aan"), What), Hit.HitPlayerFromFront(1.f));
			for (int32 Frame = 0; Frame < StaggerFrames + 5 && Hit.GetState() == ERRCombatState::Staggered; ++Frame)
			{
				if (Frame < StickFrames)
				{
					Scene.Player->DoMove(0.f, 1.f);
				}
				if (Frame == StaggerFrames - 10)
				{
					Test.TestFalse(*FString::Printf(TEXT("%s: de druk wacht in de buffer"), What), Combat->RequestAttack());
				}
				Scene.TestWorld.Tick(1, FrameTime);
			}
			if (Test.TestEqual(*FString::Printf(TEXT("%s: na Staggered start de aanval"), What), Hit.GetState(), ERRCombatState::Attacking))
			{
				const AActor* Chosen = Combat->GetCurrentTarget();
				Test.TestTrue(*FString::Printf(TEXT("%s (gekozen: %s)"), What, *GetNameSafe(Chosen)), Chosen == Expected);
			}
			Test.TestTrue(*FString::Printf(TEXT("%s: de aanval loopt af"), What), Scene.TickUntilFree());
			Scene.TickSeconds(0.5f);
		};
		CheckTarget(TEXT("Met de stick naar voren kiest de aanval het verste doelwit"), StaggerFrames + 5, Far);
		CheckTarget(TEXT("Met de stick intussen los kiest de aanval het dichtste doelwit"), StaggerFrames - 5, Near);

		return true;
	}

	bool HitSameMontageBackToBack(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, ERepeatedNotify RepeatedNotify)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}
		ARRTestCombatTarget* Target = Scene.SpawnAt<ARRTestCombatTarget>(FVector2D(300.0, 0.0));
		ARRTestCombatTarget* Neighbour = Scene.SpawnAt<ARRTestCombatTarget>(FVector2D(300.0, 35.0));
		UAnimMontage* Montage = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("Het doelwit spawnt"), Target) || !Test.TestNotNull(TEXT("Het doelwit ernaast spawnt"), Neighbour) || !Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), Montage))
		{
			return false;
		}
		Scene.AddHitWindow(*Montage, 0.f, GetBlendOutStart(*Montage), HitTestSocket, HitTestRadius);
		Scene.UseMoveset({Montage});
		const USkeletalMeshComponent* Mesh = Scene.Player->GetMesh();

		// Speelt een slag en meet elke frame het raakvenster en de afstand van de vuist tot het doelwit ernaast.
		const auto Swing = [&](const TCHAR* What, bool bExpectHits) {
			const int32 TargetHits = Target->ReceivedHits.Num();
			const int32 NeighbourHits = Neighbour->ReceivedHits.Num();
			if (!Test.TestTrue(*FString::Printf(TEXT("%s: de aanval start"), What), Scene.Combat->TryAttack()))
			{
				return;
			}
			int32 Frames = 0;
			int32 OpenFrames = 0;
			double Closest = UE_BIG_NUMBER;
			for (; Frames < MaxAttackFrames && Scene.Combat->GetCombatState() == ERRCombatState::Attacking; ++Frames)
			{
				Scene.TestWorld.Tick(1, FrameTime);
				OpenFrames += Scene.Combat->IsHitWindowOpen() ? 1 : 0;
				Closest = FMath::Min(Closest, FVector::Dist2D(Mesh->GetSocketLocation(HitTestSocket), Neighbour->GetActorLocation()));
			}
			const int32 NewTargetHits = Target->ReceivedHits.Num() - TargetHits;
			const int32 NewNeighbourHits = Neighbour->ReceivedHits.Num() - NeighbourHits;
			Test.AddInfo(FString::Printf(TEXT("%s: raakvenster open in %d van %d frames, vuist op zijn dichtst %.1f cm van de as van het doelwit ernaast; treffers: doelwit %d, ernaast %d."),
				What, OpenFrames, Frames, Closest, NewTargetHits, NewNeighbourHits));
			Test.TestTrue(*FString::Printf(TEXT("%s: de vuist komt tot in het doelwit ernaast"), What), Closest < 42.0 + HitTestRadius);
			if (bExpectHits)
			{
				Test.TestTrue(*FString::Printf(TEXT("%s: het raakvenster opent"), What), OpenFrames > 0);
				Test.TestEqual(*FString::Printf(TEXT("%s: het doelwit krijgt één treffer"), What), NewTargetHits, 1);
				Test.TestEqual(*FString::Printf(TEXT("%s: het doelwit ernaast krijgt één treffer"), What), NewNeighbourHits, 1);
			}
		};
		Swing(TEXT("Slag 1"), true);
		Swing(TEXT("Slag 2, meteen erna"), RepeatedNotify == ERepeatedNotify::BeginsPerInstance);
		Scene.TickSeconds(0.5f);
		Swing(TEXT("Slag 3, een halve seconde later van dezelfde plek"), true);

		return true;
	}

	namespace
	{
		/** Een vijand in een scenario, met zijn luisteraars en de afstelling die hij gebruikt. */
		struct FEnemyTestEnemy
		{
			ARREnemyCharacter* Character = nullptr;
			URRCombatComponent* Combat = nullptr;
			URREnemyBrainComponent* Brain = nullptr;
			URREnemyBrainTestListener* States = nullptr;
			URRCombatTestListener* Events = nullptr;
			/** Hoort bij het brein: een wijziging telt meteen. */
			FRREnemyTuning* Tuning = nullptr;

			ERREnemyState GetState() const { return Brain->GetState(); }
			/** Elke wachttijd vanaf nu duurt Interval (s). Een wachttijd die al loopt, verandert niet. */
			void SetAttackInterval(float Interval) const
			{
				Tuning->MinAttackInterval = Interval;
				Tuning->MaxAttackInterval = Interval;
			}
			bool IsWarningVisible() const { return Character->GetAttackWarning()->IsVisible(); }
			/** Het tijdstip van de laatste wissel naar State, of -1. */
			double GetLastEntered(ERREnemyState State) const
			{
				const int32 Index = States->StateChanges.FindLastByPredicate([State](const URREnemyBrainTestListener::FStateChange& Change) { return Change.NewState == State; });
				return Index == INDEX_NONE ? -1.0 : States->StateChanges[Index].Time;
			}
		};

		/** Een wachttijd die in geen enkel scenario verstrijkt. */
		constexpr float EnemyTestNever = 1000.f;

		constexpr float EnemyTestDamage = 7.f;

		/**
		 * De speler op de oorsprong, zonder de reactie- en nederlaagmontages van zijn Blueprint, en vijanden van de C++-klasse met de mesh en de Animation
		 * Blueprint van de game. Hun moveset heeft één slag, met een raakvenster vanaf HitWindowStart. SpawnRealEnemy geeft BP_Enemy_Basic zoals hij is.
		 */
		struct FEnemyTestScene
		{
			static constexpr float HitWindowStart = 0.3f;

			FCombatTestScene Scene;
			UAnimMontage* AttackMontage = nullptr;
			URRMoveset* EnemyMoveset = nullptr;
			URRAttackTokenSubsystem* Tokens = nullptr;
			URRHealthComponent* PlayerHealth = nullptr;

			bool Setup(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, EPlayerMontages PlayerMontages = EPlayerMontages::Cleared)
			{
				if (!Scene.Setup(Test, CharacterClassPath))
				{
					return false;
				}
				AttackMontage = Scene.MakeAttackMontage();
				Tokens = Scene.TestWorld.GetWorld().GetSubsystem<URRAttackTokenSubsystem>();
				PlayerHealth = Scene.Player->GetHealthComponent();
				if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), AttackMontage) || !Test.TestNotNull(TEXT("De wereld heeft een aanvalsmanager"), Tokens)
					|| !Test.TestNotNull(TEXT("De speler heeft levenspunten"), PlayerHealth))
				{
					return false;
				}
				// Een reactie of nederlaag met root motion zou de speler verplaatsen, en de afstanden in de scenario's mee.
				for (const TCHAR* MontagesName : {TEXT("HitReactionMontages"), TEXT("DefeatMontages")})
				{
					const FMapProperty* Montages = FindFProperty<FMapProperty>(URRCombatComponent::StaticClass(), MontagesName);
					if (!Test.TestNotNull(*FString::Printf(TEXT("Het combat-component heeft de montagelijst %s"), MontagesName), Montages))
					{
						return false;
					}
					if (PlayerMontages == EPlayerMontages::Cleared)
					{
						Montages->ContainerPtrToValuePtr<FReactionMontages>(Scene.Combat)->Reset();
					}
				}
				Scene.AddHitWindow(*AttackMontage, HitWindowStart, GetBlendOutStart(*AttackMontage), HitTestSocket, HitTestRadius);
				EnemyMoveset = Scene.MakeMoveset({AttackMontage}, {EnemyTestDamage});
				return true;
			}

			/** Elke vijand mag altijd meteen een token krijgen zolang er een vrij is. */
			void RemoveTokenDelays()
			{
				FRRAttackTokenSettings Settings;
				Settings.MinTimeBetweenGrants = 0.f;
				Settings.HolderCooldown = 0.f;
				Tokens->SetSettings(Settings);
			}

			/**
			 * Een vijand op Location2D, kijkend langs +X, die met AttackInterval tussen zijn aanvallen de speler als doelwit heeft.
			 * Zonder bTargetPlayer kiest het brein zelf zijn doelwit. Seed bepaalt zijn looprichting op de ring en zijn wachttijden.
			 */
			bool SpawnEnemy(FAutomationTestBase& Test, const FVector2D& Location2D, float AttackInterval, FEnemyTestEnemy& Out, bool bTargetPlayer = true, int32 Seed = 1)
			{
				// Altijd van het personage met de Animation Blueprint, ook als de speler op UAF draait.
				UClass* AppearanceClass = LoadClass<ARRPlayerCharacter>(nullptr, PlayerCharacterClassPath);
				const FTransform Transform(FVector(Location2D.X, Location2D.Y, Scene.Player->GetActorLocation().Z));
				Out.Character = Scene.TestWorld.GetWorld().SpawnActorDeferred<ARREnemyCharacter>(ARREnemyCharacter::StaticClass(), Transform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
				if (!Test.TestNotNull(TEXT("De Blueprint van het spelerspersonage laadt"), AppearanceClass) || !Test.TestNotNull(TEXT("De vijand spawnt"), Out.Character))
				{
					return false;
				}
				USkeletalMeshComponent* Appearance = AppearanceClass->GetDefaultObject<ARRPlayerCharacter>()->GetMesh();
				Out.Character->GetMesh()->SetSkeletalMeshAsset(Appearance->GetSkeletalMeshAsset());
				Out.Character->GetMesh()->SetAnimInstanceClass(Appearance->GetAnimClass());
				Out.Character->GetCombat()->SetMoveset(EnemyMoveset);
				if (!FinishSpawningEnemy(Test, Transform, Seed, bTargetPlayer, Out))
				{
					return false;
				}
				Out.SetAttackInterval(AttackInterval);
				return true;
			}

			/** De echte BP_Enemy_Basic op Location2D, met zijn eigen afstelling, moveset, montages en widget. De speler is zijn doelwit. */
			bool SpawnRealEnemy(FAutomationTestBase& Test, const FVector2D& Location2D, FEnemyTestEnemy& Out)
			{
				UClass* EnemyClass = LoadClass<ARREnemyCharacter>(nullptr, EnemyClassPath);
				if (!Test.TestNotNull(TEXT("BP_Enemy_Basic laadt en is een kind van ARREnemyCharacter"), EnemyClass))
				{
					return false;
				}
				const FTransform Transform(FVector(Location2D.X, Location2D.Y, Scene.Player->GetActorLocation().Z));
				Out.Character = Scene.TestWorld.GetWorld().SpawnActorDeferred<ARREnemyCharacter>(EnemyClass, Transform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
				return Test.TestNotNull(TEXT("BP_Enemy_Basic spawnt"), Out.Character) && FinishSpawningEnemy(Test, Transform, 1, true, Out);
			}

			/** Tweede deel van het spawnen van Out.Character: zijn zaadje, luisteraars en doelwit. */
			bool FinishSpawningEnemy(FAutomationTestBase& Test, const FTransform& Transform, int32 Seed, bool bTargetPlayer, FEnemyTestEnemy& Out)
			{
				Out.Combat = Out.Character->GetCombat();
				Out.Brain = Out.Character->GetBrain();

				const FStructProperty* TuningProperty = FindFProperty<FStructProperty>(URREnemyBrainComponent::StaticClass(), TEXT("Tuning"));
				const FIntProperty* SeedProperty = FindFProperty<FIntProperty>(URREnemyBrainComponent::StaticClass(), TEXT("RandomSeed"));
				if (!Test.TestNotNull(TEXT("Het brein heeft een afstelling"), TuningProperty) || !Test.TestNotNull(TEXT("Het brein heeft een zaadje"), SeedProperty))
				{
					return false;
				}
				Out.Tuning = TuningProperty->ContainerPtrToValuePtr<FRREnemyTuning>(Out.Brain);
				SeedProperty->SetPropertyValue_InContainer(Out.Brain, Seed);

				Out.States = NewObject<URREnemyBrainTestListener>(GetTransientPackage());
				Out.Events = NewObject<URRCombatTestListener>(GetTransientPackage());
				Scene.TestObjects.Emplace(Out.States);
				Scene.TestObjects.Emplace(Out.Events);
				Out.States->Listen(*Out.Brain);
				Out.Events->Listen(*Out.Combat);

				Out.Character->FinishSpawning(Transform);
				if (bTargetPlayer)
				{
					Out.Brain->SetTarget(Scene.Player);
				}
				return true;
			}

			double GetNow() const { return Scene.TestWorld.GetWorld().GetTimeSeconds(); }

			double GetDistance(const FEnemyTestEnemy& Enemy) const { return FVector::Dist2D(Enemy.Character->GetActorLocation(), Scene.Player->GetActorLocation()); }

			bool TickUntilState(const FEnemyTestEnemy& Enemy, ERREnemyState State, int32 MaxFrames = MaxAttackFrames)
			{
				return Scene.TickUntil([&Enemy, State] { return Enemy.GetState() == State; }, MaxFrames);
			}

			/** Zet de speler op Distance cm van de vijand, in de richting waarin hij nu al staat. */
			void MovePlayerToDistance(const FEnemyTestEnemy& Enemy, double Distance)
			{
				const FVector EnemyLocation = Enemy.Character->GetActorLocation();
				const FVector Direction = (Scene.Player->GetActorLocation() - EnemyLocation).GetSafeNormal2D();
				FVector Location = EnemyLocation + Direction * Distance;
				Location.Z = Scene.Player->GetActorLocation().Z;
				Scene.Player->SetActorLocation(Location, false, nullptr, ETeleportType::TeleportPhysics);
			}

			/** Een slag van de speler op de vijand, van de speler weg. */
			bool HitEnemy(const FEnemyTestEnemy& Enemy, float Damage)
			{
				FRRHitInfo Hit;
				Hit.Instigator = Scene.Player;
				Hit.Damage = Damage;
				Hit.StrikeDirection = (Enemy.Character->GetActorLocation() - Scene.Player->GetActorLocation()).GetSafeNormal2D();
				Hit.HitLocation = Enemy.Character->GetActorLocation();
				return Enemy.Character->ReceiveHit(Hit);
			}

			/** De vijand heeft zijn beurt teruggegeven: geen token, geen countervenster, geen waarschuwing. */
			void TestTurnGivenUp(FAutomationTestBase& Test, const TCHAR* What, const FEnemyTestEnemy& Enemy)
			{
				Test.TestFalse(*FString::Printf(TEXT("%s: de vijand heeft geen token meer"), What), Tokens->HasToken(Enemy.Character));
				Test.TestFalse(*FString::Printf(TEXT("%s: het countervenster is dicht"), What), Enemy.Combat->IsCounterWindowOpen());
				Test.TestFalse(*FString::Printf(TEXT("%s: de waarschuwing is weg"), What), Enemy.IsWarningVisible());
			}
		};
	}

	bool EnemyEngagesAndHoldsRing(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Near;
		FEnemyTestEnemy Far;
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, FVector2D(0.0, 1100.0), EnemyTestNever, Near) || !Fight.SpawnEnemy(Test, FVector2D(1500.0, 0.0), EnemyTestNever, Far))
		{
			return false;
		}
		FCombatTestScene& Scene = Fight.Scene;
		const FVector FarStart = Far.Character->GetActorLocation();
		Test.TestNotNull(TEXT("De vijand krijgt vanzelf een AI-controller"), Cast<AAIController>(Near.Character->GetController()));
		Test.TestEqual(TEXT("Een vijand begint in Idle"), Near.GetState(), ERREnemyState::Idle);
		Test.TestEqual(TEXT("Zijn capsule houdt de camera van de speler niet tegen"), Near.Character->GetCapsuleComponent()->GetCollisionResponseToChannel(ECC_Camera), ECR_Ignore);
		Test.TestEqual(TEXT("Zijn mesh houdt de camera van de speler niet tegen"), Near.Character->GetMesh()->GetCollisionResponseToChannel(ECC_Camera), ECR_Ignore);

		Scene.TickSeconds(1.f);
		Test.TestEqual(TEXT("Binnen EngageDistance nadert de vijand"), Near.GetState(), ERREnemyState::Approach);
		Test.TestEqual(TEXT("Hij nadert met 300 cm/s"), Near.Character->GetVelocity().Size2D(), 300.0, 5.0);
		Test.TestTrue(TEXT("Hij loopt recht naar de speler"), FMath::Abs(Near.Character->GetActorLocation().X) < 1.0 && Near.Character->GetVelocity().Y < 0.0);
		if (!Test.TestTrue(TEXT("De vijand komt op de ring"), Fight.TickUntilState(Near, ERREnemyState::Circle)))
		{
			return false;
		}
		const double Radius = Near.Tuning->CircleRadius;
		const double Tolerance = Near.Tuning->CircleTolerance;
		Test.TestEqual(TEXT("Hij cirkelt vanaf de ring plus de speling"), Fight.GetDistance(Near), Radius + Tolerance, 6.0);

		// Even tot rust laten komen, en dan drie seconden meten.
		Scene.TickSeconds(1.f);
		double Closest = UE_BIG_NUMBER;
		double Farthest = 0.0;
		double Walked = 0.0;
		double WorstFacing = 1.0;
		constexpr int32 MeasureFrames = 180;
		for (int32 Frame = 0; Frame < MeasureFrames; ++Frame)
		{
			const FVector Before = Near.Character->GetActorLocation();
			Scene.TestWorld.Tick(1, FrameTime);
			Walked += FVector::Dist2D(Before, Near.Character->GetActorLocation());
			Closest = FMath::Min(Closest, Fight.GetDistance(Near));
			Farthest = FMath::Max(Farthest, Fight.GetDistance(Near));
			WorstFacing = FMath::Min(WorstFacing, FVector::DotProduct(Near.Character->GetVelocity().GetSafeNormal2D(), Near.Character->GetActorForwardVector()));
		}
		Test.AddInfo(FString::Printf(TEXT("Op de ring: afstand %.0f tot %.0f cm, %.0f cm gelopen in 3 s."), Closest, Farthest, Walked));
		Test.TestTrue(TEXT("De vijand houdt de ring"), Closest > Radius - Tolerance && Farthest < Radius + Tolerance);
		Test.TestEqual(TEXT("Hij loopt traag rond de speler"), Walked / (MeasureFrames * FrameTime), 300.0 * Near.Tuning->StrafeInputScale, 15.0);
		Test.TestTrue(TEXT("Hij kijkt in zijn looprichting"), WorstFacing > 0.95);
		Test.TestEqual(TEXT("De wissels van toestand"), Near.States->DescribeStateChanges(), FString(TEXT("Idle>Approach Approach>Circle")));

		Test.TestEqual(TEXT("Van 1500 cm blijft een vijand in Idle"), Far.GetState(), ERREnemyState::Idle);
		Test.TestTrue(TEXT("Hij staat stil"), FVector::Dist2D(FarStart, Far.Character->GetActorLocation()) < 1.0);

		// Eenmaal betrokken komt de vijand achter de speler aan, ook van voorbij EngageDistance.
		Fight.MovePlayerToDistance(Near, Near.Tuning->EngageDistance + 500.0);
		Scene.TickSeconds(1.f);
		Test.TestEqual(TEXT("Loopt de speler weg, dan nadert de vijand opnieuw"), Near.GetState(), ERREnemyState::Approach);
		Test.TestTrue(TEXT("Hij komt echt dichterbij"), Fight.GetDistance(Near) < Near.Tuning->EngageDistance + 300.0);

		return true;
	}

	bool EnemyKeepsWaitingWhileChasing(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemy;
		constexpr float Interval = 1.f;
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), Interval, Enemy))
		{
			return false;
		}
		if (!Test.TestTrue(TEXT("De vijand komt op de ring"), Fight.TickUntilState(Enemy, ERREnemyState::Circle, 10)))
		{
			return false;
		}
		const double WaitStart = Fight.GetNow();

		// Tussen de twee grenzen blijft hij cirkelen.
		Fight.MovePlayerToDistance(Enemy, Enemy.Tuning->CircleRadius + 1.5 * Enemy.Tuning->CircleTolerance);
		Fight.Scene.TestWorld.Tick(1, FrameTime);
		Test.TestEqual(TEXT("Net buiten de ring blijft de vijand cirkelen"), Enemy.GetState(), ERREnemyState::Circle);

		Fight.MovePlayerToDistance(Enemy, 700.0);
		Fight.Scene.TestWorld.Tick(1, FrameTime);
		Test.TestEqual(TEXT("Verder weg gaat hij er weer op af"), Enemy.GetState(), ERREnemyState::Approach);
		if (!Test.TestTrue(TEXT("Hij haalt de speler in"), Fight.TickUntilState(Enemy, ERREnemyState::Circle)))
		{
			return false;
		}
		Test.TestTrue(TEXT("De wachttijd is intussen om"), Fight.GetNow() - WaitStart > Interval);
		Fight.Scene.TestWorld.Tick(2, FrameTime);
		Test.TestEqual(TEXT("De wachttijd liep door tijdens het naderen: hij kondigt meteen aan"), Enemy.GetState(), ERREnemyState::Telegraph);

		return true;
	}

	bool EnemiesTakeTurns(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemies[2];
		constexpr float Interval = 0.2f;
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), Interval, Enemies[0]) || !Fight.SpawnEnemy(Test, FVector2D(-350.0, 0.0), Interval, Enemies[1]))
		{
			return false;
		}

		const auto IsBusy = [](const FEnemyTestEnemy& Enemy) { return Enemy.GetState() == ERREnemyState::Telegraph || Enemy.GetState() == ERREnemyState::Attack; };
		int32 MostBusy = 0;
		bool bTokensMatch = true;
		const bool bBothHadATurn = Fight.Scene.TickUntil([&] {
			const int32 NumBusy = (IsBusy(Enemies[0]) ? 1 : 0) + (IsBusy(Enemies[1]) ? 1 : 0);
			MostBusy = FMath::Max(MostBusy, NumBusy);
			bTokensMatch &= NumBusy == Fight.Tokens->GetNumTokensHeld();
			return Enemies[0].States->CountEntered(ERREnemyState::Recover) > 0 && Enemies[1].States->CountEntered(ERREnemyState::Recover) > 0; });

		Test.AddInfo(FString::Printf(TEXT("Beide vijanden hadden hun beurt na %.1f s."), Fight.GetNow()));
		Test.TestTrue(TEXT("Beide vijanden komen aan de beurt"), bBothHadATurn);
		Test.TestEqual(TEXT("Er is nooit meer dan één vijand aan het aankondigen of aanvallen"), MostBusy, 1);
		Test.TestTrue(TEXT("Wie bezig is, heeft een token, en verder niemand"), bTokensMatch);
		Test.TestEqual(TEXT("De ene krijgt geen tweede beurt voor de andere er een had"), Enemies[0].States->CountEntered(ERREnemyState::Telegraph) + Enemies[1].States->CountEntered(ERREnemyState::Telegraph), 2);

		return true;
	}

	bool EnemyWarningFollowsCounterWindow(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemy;
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), 0.2f, Enemy))
		{
			return false;
		}
		const UWidgetComponent* Warning = Enemy.Character->GetAttackWarning();
		Test.TestFalse(TEXT("De waarschuwing is onzichtbaar tot de vijand aankondigt"), Enemy.IsWarningVisible());
		Test.TestEqual(TEXT("De waarschuwing staat in schermruimte"), Warning->GetWidgetSpace(), EWidgetSpace::Screen);
		Test.TestEqual(TEXT("De waarschuwing botst niet"), Warning->GetCollisionEnabled(), ECollisionEnabled::NoCollision);
		Test.TestTrue(TEXT("De waarschuwing hangt boven zijn hoofd"), Warning->GetComponentLocation().Z > Enemy.Character->GetActorLocation().Z + Enemy.Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());

		URRCombatTestListener* PlayerEvents = NewObject<URRCombatTestListener>(GetTransientPackage());
		Fight.Scene.TestObjects.Emplace(PlayerEvents);
		PlayerEvents->Listen(*Fight.Scene.Combat);

		// Elke frame: zichtbaar is precies counterbaar, en dat is van de aankondiging tot de slag landt.
		int32 Mismatches = 0;
		int32 WrongFrames = 0;
		int32 LungeFrames = 0;
		const bool bRecovered = Fight.Scene.TickUntil([&] {
			const ERREnemyState State = Enemy.GetState();
			const bool bExpectOpen = State == ERREnemyState::Telegraph || (State == ERREnemyState::Attack && PlayerEvents->Hits.IsEmpty());
			LungeFrames += Enemy.IsWarningVisible() && Enemy.Combat->IsHitWindowOpen() ? 1 : 0;
			Mismatches += Enemy.IsWarningVisible() != Enemy.Combat->IsCounterWindowOpen() ? 1 : 0;
			WrongFrames += Enemy.IsWarningVisible() != bExpectOpen ? 1 : 0;
			return State == ERREnemyState::Recover; });
		if (!Test.TestTrue(TEXT("De vijand kondigt aan, valt aan en is klaar"), bRecovered))
		{
			return false;
		}
		Test.TestEqual(TEXT("De waarschuwing en het countervenster zijn altijd samen open"), Mismatches, 0);
		Test.TestEqual(TEXT("De slag raakt de speler"), PlayerEvents->Hits.Num(), 1);
		Test.TestEqual(TEXT("De waarschuwing staat er van het begin van Telegraph tot de frame van de treffer"), WrongFrames, 0);
		Test.TestTrue(*FString::Printf(TEXT("Ze blijft staan als het raakvenster opent en de vuist nog onderweg is (%d frames)"), LungeFrames), LungeFrames > 0);
		Test.TestTrue(TEXT("Het countervenster ging één keer open en één keer dicht"), Enemy.Events->CounterWindowChanges == TArray<bool>({true, false}));
		Test.TestEqual(TEXT("De aankondiging duurt TelegraphDuration"), Enemy.GetLastEntered(ERREnemyState::Attack) - Enemy.GetLastEntered(ERREnemyState::Telegraph), static_cast<double>(Enemy.Tuning->TelegraphDuration), 2.0 * FrameTime);

		return true;
	}

	bool EnemyMissEndsWarning(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemy;
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), 0.2f, Enemy))
		{
			return false;
		}
		// Een raakvenster dat ruim voor het einde van de aanval sluit.
		constexpr float HitWindowEnd = 0.5f;
		FAnimNotifyEvent* HitWindow = FindNotifyEvent(*Fight.AttackMontage, IsHitWindowEvent);
		if (!Test.TestNotNull(TEXT("De aanval heeft een raakvenster"), HitWindow))
		{
			return false;
		}
		MoveWindow(*Fight.AttackMontage, *HitWindow, FEnemyTestScene::HitWindowStart, HitWindowEnd);
		Fight.AttackMontage->RefreshCacheData();

		const UAnimInstance* EnemyAnim = Enemy.Character->GetMesh()->GetAnimInstance();
		const float FullHealth = Fight.PlayerHealth->GetHealth();
		if (!Test.TestTrue(TEXT("De vijand valt aan"), Fight.TickUntilState(Enemy, ERREnemyState::Attack)))
		{
			return false;
		}
		// De speler is weg voor de vuist aankomt.
		Fight.MovePlayerToDistance(Enemy, 900.0);
		if (!Test.TestTrue(TEXT("Het raakvenster opent"), Fight.Scene.TickUntil([&Enemy] { return Enemy.Combat->IsHitWindowOpen(); }, 60)))
		{
			return false;
		}
		int32 WrongFrames = 0;
		Test.TestTrue(TEXT("Het raakvenster sluit"), Fight.Scene.TickUntil([&] {
			WrongFrames += Enemy.IsWarningVisible() != Enemy.Combat->IsHitWindowOpen() ? 1 : 0;
			return !Enemy.Combat->IsHitWindowOpen(); }));
		const float ClosePosition = EnemyAnim->Montage_GetPosition(Fight.AttackMontage);
		Test.AddInfo(FString::Printf(TEXT("De waarschuwing verdwijnt op %.3f s in de montage; de aanval loopt tot %.3f s."), ClosePosition, GetBlendOutStart(*Fight.AttackMontage)));
		Test.TestEqual(TEXT("De waarschuwing staat er tot het raakvenster sluit, en geen frame langer"), WrongFrames, 0);
		Test.TestFalse(TEXT("Het countervenster is dicht"), Enemy.Combat->IsCounterWindowOpen());
		Test.TestEqual(TEXT("Dat is aan het einde van het raakvenster"), ClosePosition, HitWindowEnd, 2.f * FrameTime);
		Test.TestTrue(TEXT("Zijn aanval loopt dan nog"), Enemy.GetState() == ERREnemyState::Attack && EnemyAnim->Montage_IsActive(Fight.AttackMontage));

		// Wie nu dichtbij staat, heeft niets meer te counteren.
		Fight.MovePlayerToDistance(Enemy, 200.0);
		Test.TestFalse(TEXT("Na een gemiste slag start er geen counter"), Fight.Scene.Combat->TryCounter());
		Test.TestTrue(TEXT("De aanval loopt gewoon af"), Fight.TickUntilState(Enemy, ERREnemyState::Recover));
		Test.TestTrue(TEXT("Het countervenster ging één keer open en één keer dicht"), Enemy.Events->CounterWindowChanges == TArray<bool>({true, false}));
		Test.TestEqual(TEXT("De speler verliest niets"), Fight.PlayerHealth->GetHealth(), FullHealth);

		return true;
	}

	bool EnemyAttackHitsPlayer(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemy;
		constexpr float Interval = 0.5f;
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, FVector2D(0.0, 380.0), Interval, Enemy))
		{
			return false;
		}
		FCombatTestScene& Scene = Fight.Scene;
		Fight.RemoveTokenDelays();
		URRCombatTestListener* PlayerEvents = NewObject<URRCombatTestListener>(GetTransientPackage());
		Scene.TestObjects.Emplace(PlayerEvents);
		PlayerEvents->Listen(*Scene.Combat);
		const float FullHealth = Fight.PlayerHealth->GetHealth();

		// Hoe ver (graden) de vijand naast de speler kijkt.
		const auto GetFacingError = [&] { return RRCombatTargeting::ComputeHorizontalAngle(Enemy.Character->GetActorLocation(), Enemy.Character->GetActorForwardVector(), Scene.Player->GetActorLocation()); };
		if (!Test.TestTrue(TEXT("De vijand kondigt een aanval aan"), Fight.TickUntilState(Enemy, ERREnemyState::Telegraph)))
		{
			return false;
		}
		Test.TestEqual(TEXT("De wachttijd begint op de ring"), Fight.GetNow() - Enemy.GetLastEntered(ERREnemyState::Circle), static_cast<double>(Interval), 2.0 * FrameTime);
		Test.TestTrue(TEXT("Hij heeft een token"), Fight.Tokens->HasToken(Enemy.Character));
		Test.TestTrue(TEXT("Bij het begin van de aankondiging kijkt hij nog opzij"), GetFacingError() > 30.0);
		Scene.TickSeconds(0.2f);
		const FVector TelegraphLocation = Enemy.Character->GetActorLocation();
		Scene.TickSeconds(0.3f);
		Test.TestEqual(TEXT("Hij kondigt nog aan"), Enemy.GetState(), ERREnemyState::Telegraph);
		Test.TestTrue(TEXT("Tijdens de aankondiging staat hij stil"), FVector::Dist2D(TelegraphLocation, Enemy.Character->GetActorLocation()) < 1.0);
		Test.TestTrue(TEXT("Aan het einde van de aankondiging kijkt hij naar de speler"), GetFacingError() < 1.0);

		if (!Test.TestTrue(TEXT("De aanval begint"), Fight.TickUntilState(Enemy, ERREnemyState::Attack)))
		{
			return false;
		}
		Test.TestTrue(TEXT("De speler is het doelwit van de aanval"), Enemy.Combat->GetCurrentTarget() == Scene.Player);
		Test.TestTrue(TEXT("Tijdens de aanval heeft hij zijn token nog"), Fight.Tokens->HasToken(Enemy.Character));
		if (!Test.TestTrue(TEXT("De aanval loopt af"), Fight.TickUntilState(Enemy, ERREnemyState::Recover)))
		{
			return false;
		}
		Test.TestEqual(TEXT("De speler verliest de schade van één slag"), Fight.PlayerHealth->GetHealth(), FullHealth - EnemyTestDamage);
		if (Test.TestEqual(TEXT("De speler kreeg één treffer"), PlayerEvents->Hits.Num(), 1))
		{
			Test.TestTrue(TEXT("De treffer kwam van de vijand"), PlayerEvents->Hits[0].Instigator.Get() == Enemy.Character);
		}
		Fight.TestTurnGivenUp(Test, TEXT("Na de aanval"), Enemy);

		// In Recover gaat hij terug naar de ring; daarna begint een nieuwe wachttijd.
		const double AttackDistance = Fight.GetDistance(Enemy);
		if (!Test.TestTrue(TEXT("Na Recover cirkelt hij weer"), Fight.TickUntilState(Enemy, ERREnemyState::Circle)))
		{
			return false;
		}
		Test.TestEqual(TEXT("Recover duurt RecoverDuration"), Fight.GetNow() - Enemy.GetLastEntered(ERREnemyState::Recover), static_cast<double>(Enemy.Tuning->RecoverDuration), 2.0 * FrameTime);
		Test.TestTrue(TEXT("In Recover loopt hij terug naar de ring"), Fight.GetDistance(Enemy) > AttackDistance + 100.0);
		Test.TestEqual(TEXT("De wissels van toestand"), Enemy.States->DescribeStateChanges(), FString(TEXT("Idle>Approach Approach>Circle Circle>Telegraph Telegraph>Attack Attack>Recover Recover>Circle")));
		Test.TestTrue(TEXT("Hij kondigt een tweede aanval aan"), Fight.TickUntilState(Enemy, ERREnemyState::Telegraph));
		Test.TestEqual(TEXT("Dat is na een nieuwe wachttijd op de ring"), Fight.GetNow() - Enemy.GetLastEntered(ERREnemyState::Circle), static_cast<double>(Interval), 2.0 * FrameTime);

		return true;
	}

	bool EnemyHitGivesUpTurn(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemy;
		constexpr float Interval = 0.5f;
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), Interval, Enemy))
		{
			return false;
		}
		Fight.RemoveTokenDelays();
		const float FullHealth = Fight.PlayerHealth->GetHealth();

		// Eerst tijdens de aankondiging, daarna tijdens de aanval, voor zijn raakvenster opent.
		for (const ERREnemyState HitState : {ERREnemyState::Telegraph, ERREnemyState::Attack})
		{
			const FString Name = StaticEnum<ERREnemyState>()->GetNameStringByValue(static_cast<int64>(HitState));
			if (!Test.TestTrue(*FString::Printf(TEXT("De vijand komt in %s"), *Name), Fight.TickUntilState(Enemy, HitState)))
			{
				return false;
			}
			Fight.Scene.TestWorld.Tick(5, FrameTime);
			Test.TestTrue(*FString::Printf(TEXT("%s: de waarschuwing staat er"), *Name), Enemy.IsWarningVisible());
			Test.TestTrue(*FString::Printf(TEXT("%s: de slag op de vijand komt aan"), *Name), Fight.HitEnemy(Enemy, 5.f));
			Test.TestEqual(*FString::Printf(TEXT("%s: de vijand is Staggered"), *Name), Enemy.GetState(), ERREnemyState::Staggered);
			Fight.TestTurnGivenUp(Test, *Name, Enemy);
			Test.TestEqual(*FString::Printf(TEXT("%s: de vijand is nog een doelwit"), *Name), Enemy.Character->CanBeTargetedBy(*Fight.Scene.Player), true);

			if (!Test.TestTrue(*FString::Printf(TEXT("%s: als hij weer vrij is, cirkelt hij"), *Name), Fight.TickUntilState(Enemy, ERREnemyState::Circle, 60)))
			{
				return false;
			}
			Test.TestEqual(*FString::Printf(TEXT("%s: zijn combat-component is dan vrij"), *Name), Enemy.Combat->GetCombatState(), ERRCombatState::Free);
			Test.TestTrue(*FString::Printf(TEXT("%s: hij kondigt later opnieuw aan"), *Name), Fight.TickUntilState(Enemy, ERREnemyState::Telegraph));
			Test.TestEqual(*FString::Printf(TEXT("%s: dat is na een nieuwe wachttijd"), *Name), Fight.GetNow() - Enemy.GetLastEntered(ERREnemyState::Circle), static_cast<double>(Interval), 2.0 * FrameTime);
		}
		Test.TestEqual(TEXT("Geen van beide aanvallen raakte de speler"), Fight.PlayerHealth->GetHealth(), FullHealth);

		return true;
	}

	bool EnemyDefeatFreesToken(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemy;
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), 0.2f, Enemy))
		{
			return false;
		}
		FCombatTestScene& Scene = Fight.Scene;
		Fight.RemoveTokenDelays();
		const FFloatProperty* LifeSpanProperty = FindFProperty<FFloatProperty>(ARREnemyCharacter::StaticClass(), TEXT("DefeatedLifeSpan"));
		if (!Test.TestNotNull(TEXT("De vijand heeft DefeatedLifeSpan"), LifeSpanProperty))
		{
			return false;
		}
		Test.TestEqual(TEXT("Een verslagen vijand verdwijnt standaard na 5 s"), LifeSpanProperty->GetPropertyValue_InContainer(Enemy.Character), 5.f);
		constexpr float LifeSpan = 1.f;
		LifeSpanProperty->SetPropertyValue_InContainer(Enemy.Character, LifeSpan);

		// Verslagen tijdens de aankondiging.
		if (!Test.TestTrue(TEXT("De vijand kondigt aan"), Fight.TickUntilState(Enemy, ERREnemyState::Telegraph)))
		{
			return false;
		}
		const UCapsuleComponent* Capsule = Enemy.Character->GetCapsuleComponent();
		Test.TestEqual(TEXT("Een vijand die rechtstaat, houdt pawns tegen"), Capsule->GetCollisionResponseToChannel(ECC_Pawn), ECR_Block);
		Test.TestTrue(TEXT("De laatste slag komt aan"), Fight.HitEnemy(Enemy, 1000.f));
		Test.TestEqual(TEXT("De vijand is Defeated"), Enemy.GetState(), ERREnemyState::Defeated);
		Test.TestFalse(TEXT("Zijn brein tikt niet meer"), Enemy.Brain->IsComponentTickEnabled());
		Fight.TestTurnGivenUp(Test, TEXT("Verslagen"), Enemy);
		Test.TestEqual(TEXT("Zijn capsule laat pawns door"), Capsule->GetCollisionResponseToChannel(ECC_Pawn), ECR_Ignore);
		Test.TestFalse(TEXT("Hij is geen doelwit meer"), Enemy.Character->CanBeTargetedBy(*Scene.Player));
		Test.TestFalse(TEXT("Een slag op een verslagen vijand komt niet aan"), Fight.HitEnemy(Enemy, 1.f));

		const FVector DefeatLocation = Enemy.Character->GetActorLocation();
		Scene.TickSeconds(LifeSpan - 0.1f);
		Test.TestEqual(TEXT("Hij blijft Defeated"), Enemy.GetState(), ERREnemyState::Defeated);
		Test.TestEqual(TEXT("Hij blijft op de vloer liggen"), Enemy.Character->GetActorLocation(), DefeatLocation, 5.f);
		Enemy.Combat->Revive();
		Fight.HitEnemy(Enemy, 1.f);
		Test.TestEqual(TEXT("Ook als zijn combat-component weer rechtstaat en geraakt wordt, blijft het brein Defeated"), Enemy.GetState(), ERREnemyState::Defeated);
		const TWeakObjectPtr<ARREnemyCharacter> Weak(Enemy.Character);
		Test.TestTrue(TEXT("Voor DefeatedLifeSpan is hij er nog"), Weak.IsValid());
		Scene.TickSeconds(0.2f);
		Test.TestFalse(TEXT("Na DefeatedLifeSpan is hij weg"), Weak.IsValid());

		// Vernietigd tijdens de aankondiging: de volgende vijand krijgt het token.
		FEnemyTestEnemy Destroyed;
		if (!Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), 0.2f, Destroyed) || !Test.TestTrue(TEXT("De tweede vijand kondigt aan"), Fight.TickUntilState(Destroyed, ERREnemyState::Telegraph)))
		{
			return false;
		}
		Destroyed.Character->Destroy();
		Test.TestEqual(TEXT("Een vernietigde vijand houdt geen token vast"), Fight.Tokens->GetNumTokensHeld(), 0);
		FEnemyTestEnemy Next;
		if (!Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), 0.2f, Next) || !Test.TestTrue(TEXT("De derde vijand krijgt het token"), Fight.TickUntilState(Next, ERREnemyState::Telegraph, 60)))
		{
			return false;
		}

		// Verdwijnt alleen het brein, dan bestaat de houder nog: alleen EndPlay geeft het token dan terug.
		Next.Brain->DestroyComponent();
		Fight.TestTurnGivenUp(Test, TEXT("Zonder brein"), Next);

		return true;
	}

	bool EnemyStandsStillWhenAttacked(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Attacked;
		FEnemyTestEnemy Other;
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), EnemyTestNever, Attacked) || !Fight.SpawnEnemy(Test, FVector2D(-350.0, 0.0), EnemyTestNever, Other))
		{
			return false;
		}
		FCombatTestScene& Scene = Fight.Scene;

		// De slag van de speler raakt niets: alleen de aanval zelf mag de vijand laten stilstaan.
		Scene.UseMoveset({Scene.MakeAttackMontage()});
		Scene.TickSeconds(0.5f);
		Test.TestTrue(TEXT("De vijand cirkelt"), Attacked.GetState() == ERREnemyState::Circle && Attacked.Character->GetVelocity().Size2D() > 50.0);
		PushStick(Scene, (Attacked.Character->GetActorLocation() - Scene.Player->GetActorLocation()).GetSafeNormal2D());
		if (!Test.TestTrue(TEXT("De aanval van de speler start"), Scene.Combat->TryAttack()) || !Test.TestTrue(TEXT("De vijand is het doelwit"), Scene.Combat->GetCurrentTarget() == Attacked.Character))
		{
			return false;
		}

		// Een paar frames om te remmen; daarna staat hij stil tot de aanval voorbij is.
		Scene.TestWorld.Tick(10, FrameTime);
		const FVector AttackedLocation = Attacked.Character->GetActorLocation();
		const FVector OtherLocation = Other.Character->GetActorLocation();
		Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());
		Test.TestTrue(TEXT("De vijand die aangevallen wordt, beweegt niet"), FVector::Dist2D(AttackedLocation, Attacked.Character->GetActorLocation()) < 1.0);
		Test.TestTrue(TEXT("De andere vijand beweegt wel"), FVector::Dist2D(OtherLocation, Other.Character->GetActorLocation()) > 30.0);
		Scene.TickSeconds(0.5f);
		Test.TestTrue(TEXT("Na de aanval beweegt hij weer"), FVector::Dist2D(AttackedLocation, Attacked.Character->GetActorLocation()) > 30.0);

		return true;
	}

	bool EnemyTeamRule(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		// Ver van de speler. Het brein heeft geen doelwit en doet niets: de test laat het combat-component zelf aanvallen.
		const FVector2D Origin(0.0, 2000.0);
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemy;
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, Origin, EnemyTestNever, Enemy, false))
		{
			return false;
		}
		FCombatTestScene& Scene = Fight.Scene;
		Scene.TestWorld.Tick(5, FrameTime);
		UAnimInstance* AnimInstance = Enemy.Character->GetMesh()->GetAnimInstance();
		const FTransform Start = Enemy.Character->GetActorTransform();

		const auto SpawnTarget = [&Scene, &Origin](const FVector2D& Offset, ERRCombatTeam Team) {
			ARRTestCombatTarget* Target = Scene.SpawnAt<ARRTestCombatTarget>(Origin + Offset);
			Target->Team = Team;
			return Target;
		};
		const auto TestTarget = [&](const TCHAR* What, const AActor* Expected) {
			if (Test.TestTrue(*FString::Printf(TEXT("%s: de aanval start"), What), Enemy.Combat->TryAttack()))
			{
				const AActor* Chosen = Enemy.Combat->GetCurrentTarget();
				Test.TestTrue(*FString::Printf(TEXT("%s (gekozen: %s)"), What, *GetNameSafe(Chosen)), Chosen == Expected);
				AnimInstance->Montage_Stop(0.f, Fight.AttackMontage);
			}
		};

		// De doelkeuze: het verste doelwit is van het team van de speler.
		ARRTestCombatTarget* Neutral = SpawnTarget(FVector2D(0.0, -200.0), ERRCombatTeam::None);
		ARRTestCombatTarget* Ally = SpawnTarget(FVector2D(-250.0, 0.0), ERRCombatTeam::Enemy);
		ARRTestCombatTarget* Victim = SpawnTarget(FVector2D(450.0, 0.0), ERRCombatTeam::Player);
		TestTarget(TEXT("De vijand kiest het team van de speler, niet een dichtere vijand of een doelwit zonder team"), Victim);
		Victim->bTargetable = false;
		TestTarget(TEXT("Zonder doelwit van het team van de speler kiest hij niemand"), nullptr);
		Victim->bTargetable = true;
		Neutral->Team = ERRCombatTeam::Player;
		TestTarget(TEXT("Was het dichtste doelwit van het team van de speler, dan koos hij dat"), Neutral);

		// De sweep: beide andere doelwitten staan naast het slachtoffer in de baan van de vuist, zoals in TeamRuleSweep.
		Neutral->Team = ERRCombatTeam::None;
		Victim->SetActorLocation(Start.GetLocation() + FVector(300.0, 0.0, 0.0));
		Neutral->SetActorLocation(Start.GetLocation() + FVector(300.0, 35.0, 0.0));
		Ally->SetActorLocation(Start.GetLocation() + FVector(300.0, 35.0, 0.0));
		const auto Swing = [&](const TCHAR* What) {
			Enemy.Character->SetActorTransform(Start, false, nullptr, ETeleportType::TeleportPhysics);
			Enemy.Character->GetCharacterMovement()->StopMovementImmediately();
			Scene.TickSeconds(0.5f);
			Test.TestTrue(*FString::Printf(TEXT("%s: de slag start"), What), Enemy.Combat->TryAttack());
			Test.TestTrue(*FString::Printf(TEXT("%s: de slag loopt af"), What), Scene.TickUntil([&Enemy] { return Enemy.Combat->GetCombatState() == ERRCombatState::Free; }));
		};
		Swing(TEXT("Slag 1"));
		Test.TestEqual(TEXT("Het slachtoffer krijgt één treffer"), Victim->ReceivedHits.Num(), 1);
		Test.TestEqual(TEXT("Een andere vijand in de baan van de vuist krijgt niets"), Ally->ReceivedHits.Num(), 0);
		Test.TestEqual(TEXT("Een doelwit zonder team in de baan van de vuist krijgt niets"), Neutral->ReceivedHits.Num(), 0);

		// Ze stonden echt in de baan: van het team van de speler krijgen ze de slag wel.
		Ally->Team = ERRCombatTeam::Player;
		Neutral->Team = ERRCombatTeam::Player;
		Swing(TEXT("Slag 2"));
		Test.TestEqual(TEXT("Met het team van de speler krijgt de eerste een treffer"), Ally->ReceivedHits.Num(), 1);
		Test.TestEqual(TEXT("Met het team van de speler krijgt de tweede een treffer"), Neutral->ReceivedHits.Num(), 1);
		Test.TestEqual(TEXT("Zonder doelwit blijft het brein in Idle"), Enemy.States->DescribeStateChanges(), FString());

		// Wie de vijand zelf mag aanvallen.
		Test.TestEqual(TEXT("Een vijand is van het team Enemy"), RRCombatTeams::GetTeamOf(*Enemy.Character), ERRCombatTeam::Enemy);
		Test.TestTrue(TEXT("De speler mag een vijand kiezen"), Enemy.Character->CanBeTargetedBy(*Scene.Player));
		Ally->Team = ERRCombatTeam::Enemy;
		Test.TestFalse(TEXT("Een vijand mag een andere vijand niet kiezen"), Enemy.Character->CanBeTargetedBy(*Ally));

		return true;
	}

	bool EnemyRetriesRefusedToken(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemy;
		constexpr float Interval = 0.5f;
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), Interval, Enemy))
		{
			return false;
		}
		Enemy.Tuning->TokenRetryInterval = 0.6f;
		FRRAttackTokenSettings Settings;
		Settings.MaxTokens = 0;
		Fight.Tokens->SetSettings(Settings);
		if (!Test.TestTrue(TEXT("De vijand komt op de ring"), Fight.TickUntilState(Enemy, ERREnemyState::Circle, 10)))
		{
			return false;
		}

		// De eerste aanvraag, na de wachttijd, wordt geweigerd. Kort daarna komt er een token vrij.
		Fight.Scene.TickSeconds(Interval + 0.1f);
		Test.TestEqual(TEXT("Zonder token kondigt de vijand niet aan"), Enemy.GetState(), ERREnemyState::Circle);
		Settings.MaxTokens = 1;
		Fight.Tokens->SetSettings(Settings);
		Test.TestTrue(TEXT("Hij vraagt het later opnieuw"), Fight.TickUntilState(Enemy, ERREnemyState::Telegraph, 120));
		Test.TestEqual(TEXT("Dat is TokenRetryInterval na de weigering"), Fight.GetNow() - Enemy.GetLastEntered(ERREnemyState::Circle), static_cast<double>(Interval + Enemy.Tuning->TokenRetryInterval), 3.0 * FrameTime);

		return true;
	}

	bool EnemyWithoutTargetIdles(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemy;
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), 0.2f, Enemy))
		{
			return false;
		}
		FCombatTestScene& Scene = Fight.Scene;
		Fight.RemoveTokenDelays();

		// De speler wordt verslagen terwijl de vijand aankondigt.
		if (!Test.TestTrue(TEXT("De vijand kondigt aan"), Fight.TickUntilState(Enemy, ERREnemyState::Telegraph)))
		{
			return false;
		}
		Fight.PlayerHealth->ApplyHealthChange(nullptr, -Fight.PlayerHealth->GetMaxHealth());
		Scene.TestWorld.Tick(1, FrameTime);
		Test.TestEqual(TEXT("Met een verslagen doelwit gaat de vijand naar Idle"), Enemy.GetState(), ERREnemyState::Idle);
		Fight.TestTurnGivenUp(Test, TEXT("Met een verslagen doelwit"), Enemy);
		Scene.TestWorld.Tick(10, FrameTime);
		const FVector IdleLocation = Enemy.Character->GetActorLocation();
		Scene.TickSeconds(0.5f);
		Test.TestTrue(TEXT("In Idle staat hij stil"), FVector::Dist2D(IdleLocation, Enemy.Character->GetActorLocation()) < 1.0);

		// Staat de speler weer recht, dan begint het opnieuw, met een nieuwe wachttijd.
		Scene.Combat->Revive();
		Scene.TestWorld.Tick(3, FrameTime);
		Test.TestEqual(TEXT("Staat de speler weer recht, dan doet de vijand weer mee"), Enemy.GetState(), ERREnemyState::Circle);
		if (!Test.TestTrue(TEXT("Hij kondigt opnieuw aan"), Fight.TickUntilState(Enemy, ERREnemyState::Telegraph)))
		{
			return false;
		}

		Enemy.Brain->SetTarget(nullptr);
		Scene.TestWorld.Tick(1, FrameTime);
		Test.TestEqual(TEXT("Zonder doelwit gaat de vijand naar Idle"), Enemy.GetState(), ERREnemyState::Idle);
		Fight.TestTurnGivenUp(Test, TEXT("Zonder doelwit"), Enemy);

		return true;
	}

	bool EnemyTargetsFirstPlayer(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemy;
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, FVector2D(800.0, 0.0), EnemyTestNever, Enemy, false))
		{
			return false;
		}
		FCombatTestScene& Scene = Fight.Scene;
		Scene.TestWorld.Tick(5, FrameTime);
		Test.TestNull(TEXT("Zonder speler heeft de vijand geen doelwit"), Enemy.Brain->GetTarget());
		Test.TestEqual(TEXT("Zonder speler staat hij stil"), Enemy.GetState(), ERREnemyState::Idle);

		APlayerController* Controller = Scene.TestWorld.SpawnActor<APlayerController>(APlayerController::StaticClass(), FVector::ZeroVector);
		if (!Test.TestNotNull(TEXT("De controller van de speler spawnt"), Controller))
		{
			return false;
		}
		Controller->SetPawn(Scene.Player);
		Scene.TestWorld.Tick(1, FrameTime);
		Test.TestTrue(TEXT("De pawn van de eerste speler is het doelwit"), Enemy.Brain->GetTarget() == Scene.Player);
		Test.TestEqual(TEXT("De vijand gaat erop af"), Enemy.GetState(), ERREnemyState::Approach);

		Controller->SetPawn(nullptr);
		Scene.TestWorld.Tick(1, FrameTime);
		Test.TestNull(TEXT("Verliest de speler zijn pawn, dan heeft de vijand geen doelwit meer"), Enemy.Brain->GetTarget());

		return true;
	}

	bool EnemyNeedsRangeAndSight(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemy;
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), 0.2f, Enemy))
		{
			return false;
		}
		FCombatTestScene& Scene = Fight.Scene;
		// Zonder rondlopen blijft de vijand achter de muur.
		Enemy.Tuning->StrafeInputScale = 0.f;
		AActor* Wall = SpawnWall(Scene, FVector(175.0, 0.0, 100.0), FVector(10.0, 200.0, 200.0));
		if (!Test.TestNotNull(TEXT("De muur spawnt"), Wall))
		{
			return false;
		}

		Scene.TickSeconds(1.f);
		Test.TestEqual(TEXT("Achter een muur kondigt de vijand niet aan"), Enemy.GetState(), ERREnemyState::Circle);
		Wall->Destroy();
		Enemy.Tuning->AttackRange = 200.f;
		Scene.TickSeconds(0.5f);
		Test.TestEqual(TEXT("Verder dan AttackRange kondigt hij niet aan"), Enemy.GetState(), ERREnemyState::Circle);

		// Zijn combat-component valt al aan, buiten het brein om. Een aankondiging zou dan geen countervenster hebben.
		Test.TestTrue(TEXT("Een aanval buiten het brein om start"), Enemy.Combat->TryAttack());
		Enemy.Tuning->AttackRange = 450.f;
		Scene.TestWorld.Tick(5, FrameTime);
		Test.TestEqual(TEXT("Tijdens een aanval kondigt hij er geen aan"), Enemy.GetState(), ERREnemyState::Circle);
		Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntil([&Enemy] { return Enemy.Combat->GetCombatState() == ERRCombatState::Free; }));
		Scene.TestWorld.Tick(2, FrameTime);
		Test.TestEqual(TEXT("Vrij, in zicht en binnen AttackRange kondigt hij meteen aan"), Enemy.GetState(), ERREnemyState::Telegraph);

		return true;
	}

	bool EnemiesKeepApart(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy First;
		FEnemyTestEnemy Second;
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, FVector2D(350.0, -45.0), EnemyTestNever, First) || !Fight.SpawnEnemy(Test, FVector2D(350.0, 45.0), EnemyTestNever, Second))
		{
			return false;
		}
		FCombatTestScene& Scene = Fight.Scene;
		First.Tuning->StrafeInputScale = 0.f;
		Second.Tuning->StrafeInputScale = 0.f;
		const auto GetGap = [&] { return FVector::Dist2D(First.Character->GetActorLocation(), Second.Character->GetActorLocation()); };

		Scene.TickSeconds(2.f);
		Test.AddInfo(FString::Printf(TEXT("Van 90 cm uit elkaar tot %.0f cm."), GetGap()));
		Test.TestTrue(TEXT("Twee vijanden op dezelfde plek van de ring gaan uit elkaar"), GetGap() > 130.0);

		// Voor een verslagen vijand wijkt niemand uit.
		Fight.HitEnemy(First, 1000.f);
		const FVector Beside = Second.Character->GetActorLocation() + (Second.Character->GetActorLocation() - Scene.Player->GetActorLocation()).GetSafeNormal2D().RotateAngleAxis(90.0, FVector::UpVector) * 60.0;
		First.Character->SetActorLocation(Beside, false, nullptr, ETeleportType::TeleportPhysics);
		const FVector SecondLocation = Second.Character->GetActorLocation();
		Scene.TickSeconds(1.f);
		Test.TestTrue(TEXT("Voor een verslagen vijand wijkt hij niet uit"), FVector::Dist2D(SecondLocation, Second.Character->GetActorLocation()) < 5.0);

		return true;
	}

	namespace
	{
		/** De looprichting op de ring die een brein met dit zaadje trekt: zijn eerste waarde, voor zijn wachttijden. */
		double DrawEnemyTestOrbit(const FRandomStream& RandomStream)
		{
			return RandomStream.RandRange(0, 1) == 0 ? -1.0 : 1.0;
		}

		/** Het eerste zaadje dat de looprichting OrbitDirection geeft. */
		int32 FindEnemyTestSeed(double OrbitDirection)
		{
			int32 Seed = 1;
			while (DrawEnemyTestOrbit(FRandomStream(Seed)) != OrbitDirection)
			{
				++Seed;
			}
			return Seed;
		}
	}

	bool EnemiesTurnAroundWhenTheyMeet(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		// Op 60 graden van elkaar op de ring, elk met de looprichting naar de ander toe.
		const FVector2D RingPoint(350.0 * FMath::Cos(UE_DOUBLE_PI / 6.0), 350.0 * FMath::Sin(UE_DOUBLE_PI / 6.0));
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemies[2];
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, FVector2D(RingPoint.X, -RingPoint.Y), EnemyTestNever, Enemies[0], true, FindEnemyTestSeed(1.0))
			|| !Fight.SpawnEnemy(Test, RingPoint, EnemyTestNever, Enemies[1], true, FindEnemyTestSeed(-1.0)))
		{
			return false;
		}
		FCombatTestScene& Scene = Fight.Scene;
		const auto GetGap = [&Enemies] { return FVector::Dist2D(Enemies[0].Character->GetActorLocation(), Enemies[1].Character->GetActorLocation()); };
		const double StartGap = GetGap();
		const double Separation = Enemies[0].Tuning->SeparationDistance;
		if (!Test.TestTrue(TEXT("De vijanden lopen naar elkaar toe tot ze elkaar in de weg staan"), Scene.TickUntil([&] { return GetGap() < Separation; }, 120)))
		{
			return false;
		}
		Scene.TickSeconds(0.5f);

		double Walked[2] = {0.0, 0.0};
		double WorstRingError = 0.0;
		constexpr int32 MeasureFrames = 120;
		for (int32 Frame = 0; Frame < MeasureFrames; ++Frame)
		{
			const FVector Before[2] = {Enemies[0].Character->GetActorLocation(), Enemies[1].Character->GetActorLocation()};
			Scene.TestWorld.Tick(1, FrameTime);
			for (int32 Index = 0; Index < 2; ++Index)
			{
				Walked[Index] += FVector::Dist2D(Before[Index], Enemies[Index].Character->GetActorLocation());
				WorstRingError = FMath::Max(WorstRingError, FMath::Abs(Fight.GetDistance(Enemies[Index]) - Enemies[Index].Tuning->CircleRadius));
			}
		}
		Test.AddInfo(FString::Printf(TEXT("Van %.0f cm uit elkaar; na de ontmoeting %.0f en %.0f cm gelopen in 2 s, daarna %.0f cm uit elkaar, hoogstens %.0f cm naast de ring."), StartGap, Walked[0], Walked[1], GetGap(), WorstRingError));
		Test.TestTrue(TEXT("De eerste blijft niet stilstaan"), Walked[0] > 200.0);
		Test.TestTrue(TEXT("De tweede blijft niet stilstaan"), Walked[1] > 200.0);
		Test.TestTrue(TEXT("Ze lopen van elkaar weg"), GetGap() > Separation + 100.0);
		Test.TestTrue(TEXT("Ze houden de ring"), WorstRingError < Enemies[0].Tuning->CircleTolerance);

		return true;
	}

	bool EnemyWaitComesFromSeed(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		if (!Fight.Setup(Test, CharacterClassPath))
		{
			return false;
		}
		Fight.RemoveTokenDelays();

		// Een zaadje zonder bijzondere betekenis; de test trekt dezelfde waarden als het brein.
		constexpr int32 Seed = 4321;
		FEnemyTestEnemy Enemy;
		if (!Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), 0.f, Enemy, true, Seed))
		{
			return false;
		}
		Enemy.Tuning->MinAttackInterval = 0.5f;
		Enemy.Tuning->MaxAttackInterval = 3.f;
		const FRandomStream Expected(Seed);
		DrawEnemyTestOrbit(Expected);

		for (const TCHAR* What : {TEXT("De eerste wachttijd"), TEXT("De tweede wachttijd")})
		{
			const float Interval = RREnemyBrain::DrawAttackInterval(Expected, *Enemy.Tuning);
			if (!Test.TestTrue(*FString::Printf(TEXT("%s: de vijand kondigt aan"), What), Fight.TickUntilState(Enemy, ERREnemyState::Telegraph)))
			{
				return false;
			}
			Test.AddInfo(FString::Printf(TEXT("%s is %.2f s."), What, Interval));
			Test.TestEqual(*FString::Printf(TEXT("%s komt uit het zaadje"), What), Fight.GetNow() - Enemy.GetLastEntered(ERREnemyState::Circle), static_cast<double>(Interval), 2.0 * FrameTime);
			Test.TestTrue(*FString::Printf(TEXT("%s: de vijand valt aan"), What), Fight.TickUntilState(Enemy, ERREnemyState::Attack));
		}

		return true;
	}

	bool EnemyIgnoresTargetOnOtherLevel(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemy;
		if (!Fight.Setup(Test, CharacterClassPath))
		{
			return false;
		}
		FCombatTestScene& Scene = Fight.Scene;

		// De speler op een zuil van 2 m, zo smal dat ze het zicht niet blokkeert.
		constexpr double PillarHeight = 200.0;
		const FVector GroundLocation = Scene.Player->GetActorLocation();
		AActor* Pillar = SpawnWall(Scene, FVector(0.0, 0.0, PillarHeight * 0.5), FVector(30.0, 30.0, PillarHeight * 0.5));
		Scene.Player->SetActorLocation(GroundLocation + FVector(0.0, 0.0, PillarHeight), false, nullptr, ETeleportType::TeleportPhysics);
		if (!Test.TestNotNull(TEXT("De zuil spawnt"), Pillar) || !Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), 0.2f, Enemy))
		{
			return false;
		}
		// SpawnEnemy zet een vijand op de hoogte van de speler; deze staat op de vloer.
		Enemy.Character->SetActorLocation(FVector(350.0, 0.0, GroundLocation.Z), false, nullptr, ETeleportType::TeleportPhysics);
		Enemy.Tuning->StrafeInputScale = 0.f;

		Scene.TickSeconds(1.f);
		Test.TestTrue(TEXT("De speler staat hoger dan een aanval reikt"), Scene.Player->GetActorLocation().Z - Enemy.Character->GetActorLocation().Z > Enemy.Combat->GetMaxTargetHeightDifference());
		Test.TestTrue(TEXT("De vijand ziet de speler wel"), Enemy.Combat->HasLineOfSight(Scene.Player->GetActorLocation()));
		Test.TestEqual(TEXT("Op een ander niveau kondigt de vijand niet aan"), Enemy.GetState(), ERREnemyState::Circle);
		Test.TestEqual(TEXT("Hij vraagt ook geen token"), Fight.Tokens->GetNumTokensHeld(), 0);

		Pillar->Destroy();
		Scene.Player->SetActorLocation(GroundLocation, false, nullptr, ETeleportType::TeleportPhysics);
		Scene.TestWorld.Tick(2, FrameTime);
		Test.TestEqual(TEXT("Op hetzelfde niveau kondigt hij meteen aan"), Enemy.GetState(), ERREnemyState::Telegraph);

		return true;
	}

	bool EnemyAttackThatStopsGivesUpTurn(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemy;
		if (!Fight.Setup(Test, CharacterClassPath) || !Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), 0.2f, Enemy))
		{
			return false;
		}
		FCombatTestScene& Scene = Fight.Scene;
		Fight.RemoveTokenDelays();

		// De montage verdwijnt midden in de aanval zonder melding.
		if (!Test.TestTrue(TEXT("De vijand valt aan"), Fight.TickUntilState(Enemy, ERREnemyState::Attack)))
		{
			return false;
		}
		Scene.TestWorld.Tick(5, FrameTime);
		UAnimInstance* AnimInstance = Enemy.Character->GetMesh()->GetAnimInstance();
		FAnimMontageInstance* Instance = AnimInstance->GetActiveInstanceForMontage(Fight.AttackMontage);
		if (!Test.TestNotNull(TEXT("De aanvalsmontage speelt"), Instance))
		{
			return false;
		}
		Instance->OnMontageBlendingOutStarted.Unbind();
		Instance->OnMontageEnded.Unbind();
		AnimInstance->Montage_Stop(0.f, Fight.AttackMontage);
		Test.TestEqual(TEXT("Het verlies van de montage geeft zelf geen melding"), Enemy.GetState(), ERREnemyState::Attack);
		Scene.TestWorld.Tick(2, FrameTime);
		Test.TestEqual(TEXT("De vijand blijft niet in een aanval zonder montage hangen"), Enemy.GetState(), ERREnemyState::Recover);
		Test.TestEqual(TEXT("Zijn combat-component is weer vrij"), Enemy.Combat->GetCombatState(), ERRCombatState::Free);
		Fight.TestTurnGivenUp(Test, TEXT("Zonder montage"), Enemy);

		// Een aanval die niet kan starten: tijdens de aankondiging verdwijnt de moveset.
		if (!Test.TestTrue(TEXT("De vijand kondigt opnieuw aan"), Fight.TickUntilState(Enemy, ERREnemyState::Telegraph)))
		{
			return false;
		}
		Enemy.Combat->SetMoveset(nullptr);
		Enemy.States->StateChanges.Reset();
		Test.TestTrue(TEXT("Een aanval die niet start, gaat naar Recover"), Fight.TickUntilState(Enemy, ERREnemyState::Recover, 60));
		Test.TestEqual(TEXT("De wissels van toestand"), Enemy.States->DescribeStateChanges(), FString(TEXT("Telegraph>Attack Attack>Recover")));
		Fight.TestTurnGivenUp(Test, TEXT("Zonder aanval"), Enemy);

		return true;
	}

	bool CounterWindowRules(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FHitScene Hit;
		if (!Hit.Setup(Test, CharacterClassPath))
		{
			return false;
		}
		FCombatTestScene& Scene = Hit.Scene;
		URRCombatComponent* Combat = Scene.Combat;
		UAnimMontage* WithHitWindow = Scene.MakeAttackMontage();
		UAnimMontage* WithoutHitWindow = Scene.MakeAttackMontage();
		if (!Test.TestNotNull(TEXT("Het personage heeft een aanvalsmontage"), WithHitWindow))
		{
			return false;
		}
		// Twee botten na elkaar dicht, ruim voor de aanval afloopt.
		constexpr float FirstEnd = 0.3f;
		constexpr float LastEnd = 0.4f;
		Scene.AddHitWindow(*WithHitWindow, 0.2f, FirstEnd, HitTestSocket, HitTestRadius);
		Scene.AddHitWindow(*WithHitWindow, 0.2f, LastEnd, TEXT("hand_l"), HitTestRadius);
		const UAnimInstance* AnimInstance = Scene.GetAnimInstance();
		TArray<bool>& Changes = Hit.Events->CounterWindowChanges;
		const auto TestChanges = [&](const TCHAR* What, const TArray<bool>& Expected) {
			Test.TestTrue(*FString::Printf(TEXT("%s: de meldingen kloppen (%d gekregen)"), What, Changes.Num()), Changes == Expected);
			Changes.Reset();
		};

		Test.TestFalse(TEXT("Het venster begint dicht"), Combat->IsCounterWindowOpen());
		Combat->CloseCounterWindow();
		TestChanges(TEXT("Een dicht venster sluiten"), {});
		Combat->OpenCounterWindow();
		Combat->OpenCounterWindow();
		Test.TestTrue(TEXT("Het venster is open"), Combat->IsCounterWindowOpen());
		Combat->CloseCounterWindow();
		Test.TestFalse(TEXT("Het venster is dicht"), Combat->IsCounterWindowOpen());
		TestChanges(TEXT("Twee keer openen en sluiten"), {true, false});

		// De start van de aanval en haar raakvensters houden het open. De slag mist: het laatste raakvenster sluit het, niet het eerste.
		Scene.UseMoveset({WithHitWindow});
		Combat->OpenCounterWindow();
		Test.TestTrue(TEXT("De aanval start"), Combat->TryAttack());
		Test.TestTrue(TEXT("Als de aanval start, blijft het venster open"), Combat->IsCounterWindowOpen());
		Test.TestTrue(TEXT("Het raakvenster opent"), Scene.TickUntil([Combat] { return Combat->IsHitWindowOpen(); }));
		Test.TestTrue(TEXT("Als het raakvenster opent, blijft het countervenster open"), Combat->IsCounterWindowOpen());
		Scene.TickUntil([&] { return AnimInstance->Montage_GetPosition(WithHitWindow) >= 0.5f * (FirstEnd + LastEnd); });
		Test.TestTrue(TEXT("Zolang een ander bot nog kan raken, blijft het open"), Combat->IsHitWindowOpen() && Combat->IsCounterWindowOpen());
		Test.TestTrue(TEXT("Het laatste raakvenster sluit"), Scene.TickUntil([Combat] { return !Combat->IsHitWindowOpen(); }));
		Test.TestEqual(TEXT("De aanval loopt dan nog"), Combat->GetCombatState(), ERRCombatState::Attacking);
		Test.TestFalse(TEXT("Een gemiste slag sluit het countervenster met zijn laatste raakvenster"), Combat->IsCounterWindowOpen());
		Combat->OpenCounterWindow();
		Test.TestFalse(TEXT("Tijdens een aanval gaat het niet meer open"), Combat->IsCounterWindowOpen());
		TestChanges(TEXT("Een aanval die mist"), {true, false});
		Test.TestTrue(TEXT("De aanval loopt af"), Scene.TickUntilFree());

		// Een aanval die raakt: de treffer sluit het, voor het doelwit hem verwerkt en terwijl het raakvenster nog open is.
		UAnimMontage* Landing = Scene.MakeAttackMontage();
		Scene.AddHitWindow(*Landing, 0.2f, GetBlendOutStart(*Landing), HitTestSocket, HitTestRadius);
		Scene.UseMoveset({Landing});
		const FVector InFront = Scene.Player->GetActorLocation() + Scene.Player->GetActorForwardVector() * 300.0;
		ARRTestCombatTarget* Target = Scene.SpawnAt<ARRTestCombatTarget>(FVector2D(InFront.X, InFront.Y));
		bool bOpenAtHit = true;
		Target->OnReceivedHit = [&] { bOpenAtHit = Combat->IsCounterWindowOpen(); };
		Combat->OpenCounterWindow();
		Test.TestTrue(TEXT("De aanval op het doelwit start"), Combat->TryAttack());
		int32 LungeFrames = 0;
		Test.TestTrue(TEXT("De slag raakt"), Scene.TickUntil([&] {
			LungeFrames += Combat->IsHitWindowOpen() && Combat->IsCounterWindowOpen() ? 1 : 0;
			return !Target->ReceivedHits.IsEmpty(); }));
		Test.TestTrue(TEXT("Tot dan was het countervenster open, ook met het raakvenster open"), LungeFrames > 0);
		Test.TestFalse(TEXT("De treffer zelf komt met het countervenster al dicht"), bOpenAtHit);
		Test.TestTrue(TEXT("Na de treffer is het dicht, en het raakvenster nog open"), Combat->IsHitWindowOpen() && !Combat->IsCounterWindowOpen());
		TestChanges(TEXT("Een aanval die raakt"), {true, false});
		Test.TestTrue(TEXT("De rakende aanval loopt af"), Scene.TickUntilFree());
		Target->Destroy();

		// Een aanval zonder raakvenster sluit het bij haar einde.
		Scene.UseMoveset({WithoutHitWindow});
		Combat->OpenCounterWindow();
		Test.TestTrue(TEXT("De tweede aanval start"), Combat->TryAttack());
		Scene.TickSeconds(0.3f);
		Test.TestTrue(TEXT("Zonder raakvenster blijft het open"), Combat->IsCounterWindowOpen());
		Test.TestTrue(TEXT("De tweede aanval loopt af"), Scene.TickUntilFree());
		Test.TestFalse(TEXT("Het einde van de aanval sluit het venster"), Combat->IsCounterWindowOpen());
		TestChanges(TEXT("Een aanval zonder raakvenster"), {true, false});

		// Een treffer en een nederlaag sluiten het, ook als er geen aanval loopt, en daarna gaat het niet open.
		Combat->OpenCounterWindow();
		Test.TestTrue(TEXT("De slag komt aan"), Hit.HitPlayerFromFront(1.f));
		Test.TestFalse(TEXT("Een treffer sluit het venster"), Combat->IsCounterWindowOpen());
		Combat->OpenCounterWindow();
		TestChanges(TEXT("Een treffer"), {true, false});
		Test.TestTrue(TEXT("De speler komt weer vrij"), Scene.TickUntilFree());
		Combat->OpenCounterWindow();
		Hit.Health->ApplyHealthChange(Hit.Enemy, -Hit.Health->GetMaxHealth());
		Test.TestFalse(TEXT("Een nederlaag sluit het venster"), Combat->IsCounterWindowOpen());
		Combat->OpenCounterWindow();
		TestChanges(TEXT("Een nederlaag"), {true, false});

		// Verdwijnt het component, dan sluit het venster nog.
		Combat->Revive();
		Combat->OpenCounterWindow();
		Changes.Reset();
		Combat->DestroyComponent();
		TestChanges(TEXT("Een component dat verdwijnt"), {false});

		return true;
	}

	namespace
	{
		/** De beschermde instelling PropertyName van Object, of null met een testfout. */
		template <typename ValueType>
		ValueType* FindCounterTestSetting(FAutomationTestBase& Test, UObject& Object, const TCHAR* PropertyName)
		{
			const FProperty* Property = FindFProperty<FProperty>(Object.GetClass(), PropertyName);
			if (!Test.TestNotNull(*FString::Printf(TEXT("%s heeft %s"), *Object.GetName(), PropertyName), Property))
			{
				return nullptr;
			}
			return Property->ContainerPtrToValuePtr<ValueType>(&Object);
		}

		/** Een schade die geen enkele aanval of standaardwaarde heeft. */
		constexpr float CounterTestDamage = 21.f;

		/** Wijkt af van AttackStandOffDistance, en is kort genoeg om de vuist van de testmontage te laten raken. */
		constexpr float CounterTestStandOff = 100.f;

		/** Het raakvenster van de testmontage, vanaf haar begin (s). */
		constexpr float CounterTestHitStart = 0.2f;

		/**
		 * De speler van FEnemyTestScene met een countermontage die de test zelf maakt en met eigen counterinstellingen, los van wat
		 * de Blueprint heeft. Zijn eigen aanval heeft geen raakvenster.
		 */
		struct FCounterTestScene
		{
			FEnemyTestScene Fight;
			UAnimMontage* CounterMontage = nullptr;
			UAnimMontage* OwnAttack = nullptr;
			TObjectPtr<UAnimMontage>* MontageSetting = nullptr;
			float* DamageSetting = nullptr;
			float* MaxDistance = nullptr;
			float* RecoverDelay = nullptr;
			URRCombatTestListener* PlayerEvents = nullptr;

			bool Setup(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, float HitRadius = HitTestRadius)
			{
				if (!Fight.Setup(Test, CharacterClassPath))
				{
					return false;
				}
				FCombatTestScene& Scene = Fight.Scene;
				CounterMontage = Scene.MakeAttackMontage();
				OwnAttack = Scene.MakeAttackMontage();
				MontageSetting = FindCounterTestSetting<TObjectPtr<UAnimMontage>>(Test, *Scene.Combat, TEXT("CounterMontage"));
				DamageSetting = FindCounterTestSetting<float>(Test, *Scene.Combat, TEXT("CounterDamage"));
				MaxDistance = FindCounterTestSetting<float>(Test, *Scene.Combat, TEXT("MaxCounterDistance"));
				RecoverDelay = FindCounterTestSetting<float>(Test, *Scene.Player, TEXT("RecoverDelay"));
				float* StandOff = FindCounterTestSetting<float>(Test, *Scene.Combat, TEXT("CounterStandOffDistance"));
				if (!Test.TestNotNull(TEXT("De countermontage is er"), CounterMontage) || !MontageSetting || !DamageSetting || !MaxDistance || !RecoverDelay || !StandOff)
				{
					return false;
				}
				Scene.AddHitWindow(*CounterMontage, CounterTestHitStart, GetBlendOutStart(*CounterMontage) - 0.1f, HitTestSocket, HitRadius);
				Scene.UseMoveset({OwnAttack});
				*MontageSetting = CounterMontage;
				*DamageSetting = CounterTestDamage;
				*MaxDistance = 500.f;
				*StandOff = CounterTestStandOff;

				PlayerEvents = NewObject<URRCombatTestListener>(GetTransientPackage());
				Scene.TestObjects.Emplace(PlayerEvents);
				PlayerEvents->Listen(*Scene.Combat);
				return true;
			}

			ERRCombatState GetState() const { return Fight.Scene.Combat->GetCombatState(); }

			static float GetDamageTaken(const FEnemyTestEnemy& Enemy)
			{
				const URRHealthComponent* Health = Enemy.Character->GetHealthComponent();
				return Health->GetMaxHealth() - Health->GetHealth();
			}

			static bool SetStaggerDuration(FAutomationTestBase& Test, const FEnemyTestEnemy& Enemy, float Duration)
			{
				float* Setting = FindCounterTestSetting<float>(Test, *Enemy.Combat, TEXT("StaggerDuration"));
				if (Setting)
				{
					*Setting = Duration;
				}
				return Setting != nullptr;
			}

			/** Opent zelf het countervenster van de vijand, zonder op zijn beurt te wachten, en countert hem. */
			bool OpenAndCounter(FAutomationTestBase& Test, const TCHAR* What, const FEnemyTestEnemy& Enemy)
			{
				Fight.Scene.TickUntil([&Enemy] { return Enemy.Combat->GetCombatState() == ERRCombatState::Free; });
				Enemy.Combat->OpenCounterWindow();
				return Test.TestTrue(*FString::Printf(TEXT("%s: het countervenster van de vijand is open"), What), Enemy.Combat->IsCounterWindowOpen())
					&& Test.TestTrue(*FString::Printf(TEXT("%s: de counter start"), What), Fight.Scene.Combat->TryCounter());
			}

			/** Een slag van de vijand op de speler. */
			bool HitPlayer(const FEnemyTestEnemy& Enemy, float Damage)
			{
				FRRHitInfo Hit;
				Hit.Instigator = Enemy.Character;
				Hit.Damage = Damage;
				Hit.StrikeDirection = (Fight.Scene.Player->GetActorLocation() - Enemy.Character->GetActorLocation()).GetSafeNormal2D();
				Hit.HitLocation = Fight.Scene.Player->GetActorLocation();
				return Fight.Scene.Player->ReceiveHit(Hit);
			}

			/** Laat de countermontage verdwijnen zonder dat ze haar einde meldt. Zonder bStop speelt ze door. */
			bool LoseMontageMessages(FAutomationTestBase& Test, bool bStop)
			{
				UAnimInstance* AnimInstance = Fight.Scene.GetAnimInstance();
				FAnimMontageInstance* Instance = AnimInstance->GetActiveInstanceForMontage(CounterMontage);
				if (!Test.TestNotNull(TEXT("De countermontage speelt"), Instance))
				{
					return false;
				}
				Instance->OnMontageBlendingOutStarted.Unbind();
				Instance->OnMontageEnded.Unbind();
				if (bStop)
				{
					AnimInstance->Montage_Stop(0.f, CounterMontage);
				}
				return Test.TestEqual(TEXT("Zonder melding is de speler nog aan het counteren"), GetState(), ERRCombatState::Countering);
			}
		};
	}

	bool CounterBreaksTelegraph(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCounterTestScene Counter;
		FEnemyTestEnemy Enemy;
		// De vijand is al lang weer vrij als de slag landt: alleen de lopende counter houdt hem dan op zijn plaats.
		if (!Counter.Setup(Test, CharacterClassPath) || !Counter.Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), 0.2f, Enemy) || !Counter.SetStaggerDuration(Test, Enemy, 0.1f))
		{
			return false;
		}
		FEnemyTestScene& Fight = Counter.Fight;
		FCombatTestScene& Scene = Fight.Scene;
		URRCombatComponent* Combat = Scene.Combat;
		const float FullHealth = Fight.PlayerHealth->GetHealth();
		if (!Test.TestTrue(TEXT("De vijand kondigt een aanval aan"), Fight.TickUntilState(Enemy, ERREnemyState::Telegraph)))
		{
			return false;
		}
		// Een tweede aanval zou de meting storen.
		Enemy.Tuning->MinAttackInterval = EnemyTestNever;
		Enemy.Tuning->MaxAttackInterval = EnemyTestNever;
		Scene.TestWorld.Tick(15, FrameTime);
		Test.TestTrue(TEXT("Voor de counter heeft de vijand een token"), Fight.Tokens->HasToken(Enemy.Character));
		Test.TestEqual(TEXT("In de aankondiging loopt nog geen aanval"), Enemy.Combat->GetCombatState(), ERRCombatState::Free);

		const FVector EnemyLocation = Enemy.Character->GetActorLocation();
		const FRRWarpPoint Expected = RRCombatTargeting::ComputeWarpPoint(Scene.Player->GetActorLocation(), Scene.Player->GetActorRotation(), EnemyLocation, CounterTestStandOff);
		if (!Test.TestTrue(TEXT("De counter start"), Combat->TryCounter()))
		{
			return false;
		}
		Test.TestEqual(TEXT("De speler is aan het counteren"), Counter.GetState(), ERRCombatState::Countering);
		Test.TestTrue(TEXT("De countermontage speelt"), Scene.GetAnimInstance()->Montage_IsActive(Counter.CounterMontage));
		Test.TestTrue(TEXT("De vijand is het doelwit van de counter"), Combat->GetCurrentTarget() == Enemy.Character);
		Test.TestEqual(TEXT("De vijand is Staggered"), Enemy.GetState(), ERREnemyState::Staggered);
		Test.TestEqual(TEXT("Zijn combat-component ook"), Enemy.Combat->GetCombatState(), ERRCombatState::Staggered);
		Fight.TestTurnGivenUp(Test, TEXT("Na de counter"), Enemy);
		Test.TestEqual(TEXT("De druk zelf kost de vijand nog niets"), Counter.GetDamageTaken(Enemy), 0.f);
		if (const FMotionWarpingTarget* WarpTarget = Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName()); Test.TestNotNull(TEXT("Het warp target is gezet"), WarpTarget))
		{
			Test.TestEqual(TEXT("Het ligt op CounterStandOffDistance van de vijand"), WarpTarget->GetLocation(), Expected.Location, 0.1f);
		}

		if (!Test.TestTrue(TEXT("De slag van de counter landt"), Scene.TickUntil([&] { return Counter.GetDamageTaken(Enemy) > 0.f; }, 120)))
		{
			return false;
		}
		const float HitPosition = Scene.GetAnimInstance()->Montage_GetPosition(Counter.CounterMontage);
		Test.AddInfo(FString::Printf(TEXT("De slag landt op %.2f s in de countermontage."), HitPosition));
		Test.TestEqual(TEXT("Dat is tijdens de counter"), Counter.GetState(), ERRCombatState::Countering);
		Test.TestTrue(TEXT("Dat is in haar raakvenster"), HitPosition >= CounterTestHitStart - FrameTime && Combat->IsHitWindowOpen());
		Test.TestEqual(TEXT("De vijand was toen al weer vrij en op de ring"), Enemy.States->CountEntered(ERREnemyState::Circle), 2);
		Test.TestTrue(TEXT("Toch bleef hij staan tot de slag landde"), FVector::Dist2D(EnemyLocation, Enemy.Character->GetActorLocation()) < 1.0);
		if (TickPastWarpWindow(Scene, Test, Counter.CounterMontage))
		{
			Test.TestEqual(TEXT("De speler eindigt op CounterStandOffDistance"), Fight.GetDistance(Enemy), static_cast<double>(CounterTestStandOff), 3.0);
		}

		Test.TestTrue(TEXT("De counter loopt af"), Scene.TickUntilFree());
		Test.TestNull(TEXT("Na de counter is er geen doelwit meer"), Combat->GetCurrentTarget());
		Test.TestNull(TEXT("Na de counter is het warp target weg"), Scene.MotionWarping->FindWarpTarget(Combat->GetAttackWarpTargetName()));
		Scene.TickSeconds(1.5f);
		Test.TestEqual(TEXT("De vijand verliest één keer CounterDamage"), Counter.GetDamageTaken(Enemy), CounterTestDamage);
		Test.TestEqual(TEXT("Dat is één treffer"), Enemy.Events->Hits.Num(), 1);
		Test.TestEqual(TEXT("De aangekondigde aanval komt er nooit"), Enemy.States->CountEntered(ERREnemyState::Attack), 0);
		Test.TestEqual(TEXT("De speler verliest niets"), Fight.PlayerHealth->GetHealth(), FullHealth);
		Test.TestEqual(TEXT("De wissels van de speler"), Counter.PlayerEvents->DescribeStateChanges(), FString(TEXT("Free>Countering Countering>Free")));

		return true;
	}

	bool CounterBreaksRunningAttack(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCounterTestScene Counter;
		FEnemyTestEnemy Enemy;
		if (!Counter.Setup(Test, CharacterClassPath) || !Counter.Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), 0.2f, Enemy))
		{
			return false;
		}
		FEnemyTestScene& Fight = Counter.Fight;
		FCombatTestScene& Scene = Fight.Scene;
		const float FullHealth = Fight.PlayerHealth->GetHealth();
		if (!Test.TestTrue(TEXT("De vijand valt aan"), Fight.TickUntilState(Enemy, ERREnemyState::Attack)))
		{
			return false;
		}
		Enemy.Tuning->MinAttackInterval = EnemyTestNever;
		Enemy.Tuning->MaxAttackInterval = EnemyTestNever;
		Scene.TestWorld.Tick(5, FrameTime);
		const UAnimInstance* EnemyAnim = Enemy.Character->GetMesh()->GetAnimInstance();
		Test.TestTrue(TEXT("Zijn aanval loopt, zijn raakvenster is nog niet open"), EnemyAnim->Montage_IsActive(Fight.AttackMontage) && !Enemy.Combat->IsHitWindowOpen());

		if (!Test.TestTrue(TEXT("De counter start"), Scene.Combat->TryCounter()))
		{
			return false;
		}
		Test.TestFalse(TEXT("De aanvalsmontage van de vijand stopt"), EnemyAnim->Montage_IsActive(Fight.AttackMontage));
		Test.TestNull(TEXT("De vijand heeft geen doelwit meer"), Enemy.Combat->GetCurrentTarget());
		Test.TestEqual(TEXT("De vijand is Staggered"), Enemy.GetState(), ERREnemyState::Staggered);
		Fight.TestTurnGivenUp(Test, TEXT("Na de counter"), Enemy);

		Test.TestTrue(TEXT("De counter loopt af"), Scene.TickUntilFree());
		Scene.TickSeconds(1.f);
		Test.TestEqual(TEXT("De speler verliest niets"), Fight.PlayerHealth->GetHealth(), FullHealth);
		Test.TestEqual(TEXT("De vijand verliest één keer CounterDamage"), Counter.GetDamageTaken(Enemy), CounterTestDamage);
		Test.TestEqual(TEXT("De aanval van de vijand liep nooit gewoon af"), Enemy.States->CountEntered(ERREnemyState::Recover), 0);

		return true;
	}

	bool CounterNothingToCounter(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCounterTestScene Counter;
		FEnemyTestEnemy Enemy;
		FEnemyTestEnemy Other;
		if (!Counter.Setup(Test, CharacterClassPath) || !Counter.Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), 0.3f, Enemy) || !Counter.Fight.SpawnEnemy(Test, FVector2D(200.0, -300.0), EnemyTestNever, Other))
		{
			return false;
		}
		FEnemyTestScene& Fight = Counter.Fight;
		FCombatTestScene& Scene = Fight.Scene;
		URRCombatComponent* Combat = Scene.Combat;
		const float FullHealth = Fight.PlayerHealth->GetHealth();

		float* BufferDuration = FindCounterTestSetting<float>(Test, *Combat, TEXT("InputBufferDuration"));
		if (!BufferDuration)
		{
			return false;
		}
		*BufferDuration = 10.f;

		// Een vijand die alleen cirkelt, en een druk net voor de aankondiging.
		Scene.TestWorld.Tick(15, FrameTime);
		Test.TestEqual(TEXT("De vijand cirkelt"), Enemy.GetState(), ERREnemyState::Circle);
		Test.TestFalse(TEXT("Zonder countervenster start er geen counter"), Combat->TryCounter());
		if (!Test.TestTrue(TEXT("Kort daarna kondigt de vijand een aanval aan"), Fight.TickUntilState(Enemy, ERREnemyState::Telegraph, 15)))
		{
			return false;
		}
		Scene.TestWorld.Tick(5, FrameTime);
		Test.TestEqual(TEXT("De druk van ervoor wordt niet onthouden"), Counter.GetState(), ERRCombatState::Free);
		Test.TestTrue(TEXT("De aankondiging loopt door"), Enemy.Combat->IsCounterWindowOpen());

		// Net buiten bereik, en iemand van zijn eigen team.
		const float Distance = static_cast<float>(Fight.GetDistance(Enemy));
		*Counter.MaxDistance = Distance - 5.f;
		Test.TestFalse(TEXT("Net buiten MaxCounterDistance start er geen counter"), Combat->TryCounter());
		Test.TestTrue(TEXT("De andere vijand staat dicht genoeg"), FVector::Dist2D(Other.Character->GetActorLocation(), Enemy.Character->GetActorLocation()) < 450.0);
		Test.TestFalse(TEXT("Een vijand countert zijn eigen team niet"), Other.Combat->TryCounter());
		Test.TestTrue(TEXT("De aankondiging loopt nog altijd door"), Enemy.Combat->IsCounterWindowOpen());
		Test.TestEqual(TEXT("De vijand verloor niets"), Counter.GetDamageTaken(Enemy), 0.f);

		// Te laat: de slag is geland. De speler is al weer vrij terwijl de aanval en haar raakvenster nog lopen.
		*Counter.MaxDistance = Distance + 5.f;
		float* StaggerDuration = FindCounterTestSetting<float>(Test, *Combat, TEXT("StaggerDuration"));
		if (!StaggerDuration)
		{
			return false;
		}
		*StaggerDuration = 0.05f;
		Test.TestTrue(TEXT("De slag raakt de speler"), Scene.TickUntil([&] { return Fight.PlayerHealth->GetHealth() < FullHealth; }, 120));
		Test.TestTrue(TEXT("De speler is snel weer vrij"), Scene.TickUntil([&] { return Counter.GetState() == ERRCombatState::Free; }, 10));
		Test.TestTrue(TEXT("De aanval van de vijand loopt dan nog, met een open raakvenster"), Enemy.GetState() == ERREnemyState::Attack && Enemy.Combat->IsHitWindowOpen());
		Test.TestFalse(TEXT("Na de treffer start er geen counter"), Combat->TryCounter());
		Test.TestEqual(TEXT("De speler blijft vrij"), Counter.GetState(), ERRCombatState::Free);
		Test.TestTrue(TEXT("De aanval van de vijand loopt af"), Fight.TickUntilState(Enemy, ERREnemyState::Recover));
		Test.TestEqual(TEXT("Dat kost hem de schade van de aanval"), Fight.PlayerHealth->GetHealth(), FullHealth - EnemyTestDamage);

		// Een druk voor niets breekt een eigen aanval niet af.
		Test.TestTrue(TEXT("De speler komt weer vrij"), Scene.TickUntilFree());
		Test.TestTrue(TEXT("De eigen aanval start"), Combat->TryAttack());
		const double AttackStart = Fight.GetNow();
		Scene.TestWorld.Tick(5, FrameTime);
		Test.TestFalse(TEXT("Er is niets te counteren"), Combat->TryCounter());
		Test.TestEqual(TEXT("De eigen aanval loopt door"), Counter.GetState(), ERRCombatState::Attacking);
		Test.TestTrue(TEXT("Haar montage speelt nog"), Scene.GetAnimInstance()->Montage_IsActive(Counter.OwnAttack));

		// Een druk in de buffer zou aan het einde van de aanval nog vers zijn en dan iets starten.
		Scene.TickSeconds(static_cast<float>(AttackStart + GetBlendOutStart(*Counter.OwnAttack) + 0.1 - Fight.GetNow()));
		Test.TestEqual(TEXT("De druk voor niets start ook na de aanval niets"), Counter.GetState(), ERRCombatState::Free);

		return true;
	}

	bool CounterBlocksIncomingHit(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCounterTestScene Counter;
		FEnemyTestEnemy Enemy;
		if (!Counter.Setup(Test, CharacterClassPath) || !Counter.Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), EnemyTestNever, Enemy) || !Counter.OpenAndCounter(Test, TEXT("Eerste counter"), Enemy))
		{
			return false;
		}
		FCombatTestScene& Scene = Counter.Fight.Scene;
		URRCombatComponent* Combat = Scene.Combat;
		URRHealthComponent* Health = Counter.Fight.PlayerHealth;
		const float FullHealth = Health->GetHealth();

		Scene.TestWorld.Tick(5, FrameTime);
		Test.TestFalse(TEXT("Een slag tijdens de counter komt niet aan"), Counter.HitPlayer(Enemy, 10.f));
		Test.TestEqual(TEXT("Hij kost geen levenspunten"), Health->GetHealth(), FullHealth);
		Test.TestEqual(TEXT("De counter loopt door"), Counter.GetState(), ERRCombatState::Countering);
		Test.TestTrue(TEXT("De countermontage speelt nog"), Scene.GetAnimInstance()->Montage_IsActive(Counter.CounterMontage));
		Test.TestEqual(TEXT("Er is geen melding van een treffer"), Counter.PlayerEvents->Hits.Num(), 0);
		Test.TestTrue(TEXT("De counter loopt af"), Scene.TickUntilFree());
		Test.TestTrue(TEXT("Na de counter komt een slag wel aan"), Counter.HitPlayer(Enemy, 10.f));
		Test.TestTrue(TEXT("De speler komt weer vrij"), Scene.TickUntilFree());

		// Levenspunten die zonder slag op nul komen, breken de counter wel af.
		*Counter.RecoverDelay = 0.f;
		if (!Counter.OpenAndCounter(Test, TEXT("Tweede counter"), Enemy) || !Test.TestTrue(TEXT("Het raakvenster opent"), Scene.TickUntil([Combat] { return Combat->IsHitWindowOpen(); }, 60)))
		{
			return false;
		}
		Health->ApplyHealthChange(Enemy.Character, -Health->GetMaxHealth());
		Test.TestEqual(TEXT("Zonder levenspunten is de speler verslagen"), Counter.GetState(), ERRCombatState::Defeated);
		Test.TestFalse(TEXT("De countermontage stopt"), Scene.GetAnimInstance()->Montage_IsActive(Counter.CounterMontage));
		Test.TestFalse(TEXT("Haar raakvenster is dicht"), Combat->IsHitWindowOpen());
		Test.TestNull(TEXT("Er is geen doelwit meer"), Combat->GetCurrentTarget());
		Scene.TickSeconds(Counter.CounterMontage->GetPlayLength() + 0.3f);
		Test.TestEqual(TEXT("Het einde van de counter zet hem niet recht"), Counter.GetState(), ERRCombatState::Defeated);

		return true;
	}

	bool CounterBufferedAttackReadsStick(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCounterTestScene Counter;
		FEnemyTestEnemy Enemy;
		if (!Counter.Setup(Test, CharacterClassPath) || !Counter.Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), EnemyTestNever, Enemy))
		{
			return false;
		}
		FCombatTestScene& Scene = Counter.Fight.Scene;
		ARRPlayerCharacter* Player = Scene.Player;
		URRCombatComponent* Combat = Scene.Combat;
		Scene.TestWorld.Tick(5, FrameTime);

		// Na de counter staat de vijand vlak voor de speler. Het andere doelwit staat verder, haaks op de lijn naar de vijand.
		const FVector EnemyLocation = Enemy.Character->GetActorLocation();
		const FVector ToEnemy = (EnemyLocation - Player->GetActorLocation()).GetSafeNormal2D();
		const FVector FarLocation = EnemyLocation + FVector::CrossProduct(FVector::UpVector, ToEnemy) * 450.0;
		const FVector ToFar = (FarLocation - (EnemyLocation - ToEnemy * CounterTestStandOff)).GetSafeNormal2D();
		ARRTestCombatTarget* Far = Scene.SpawnAt<ARRTestCombatTarget>(FVector2D(FarLocation.X, FarLocation.Y));
		if (!Test.TestNotNull(TEXT("Het verste doelwit spawnt"), Far) || !Counter.OpenAndCounter(Test, TEXT("Counter"), Enemy))
		{
			return false;
		}

		// De stick wijst bij de druk nog naar de vijand, en pas kort voor het einde naar het verste doelwit.
		const float BlendOutStart = GetBlendOutStart(*Counter.CounterMontage);
		const double StartTime = Counter.Fight.GetNow();
		bool bPressed = false;
		bool bInput = false;
		for (int32 Frame = 0; Frame < MaxAttackFrames && Counter.GetState() == ERRCombatState::Countering; ++Frame)
		{
			const float Position = Scene.GetAnimInstance()->Montage_GetPosition(Counter.CounterMontage);
			const FVector Stick = Position < BlendOutStart - 0.1f ? ToEnemy : ToFar;
			const FRotationMatrix Camera(FRotator(0.0, Player->GetController()->GetControlRotation().Yaw, 0.0));
			Player->DoMove(static_cast<float>(FVector::DotProduct(Stick, Camera.GetUnitAxis(EAxis::Y))), static_cast<float>(FVector::DotProduct(Stick, Camera.GetUnitAxis(EAxis::X))));
			bInput |= !Player->GetPendingMovementInputVector().IsNearlyZero();
			if (!bPressed && Position >= BlendOutStart - 0.25f)
			{
				bPressed = true;
				Test.TestFalse(TEXT("De druk tijdens de counter wacht in de buffer"), Combat->RequestAttack());
			}
			Scene.TestWorld.Tick(1, FrameTime);
		}
		Test.TestTrue(TEXT("Er is gedrukt tijdens de counter"), bPressed);
		Test.TestFalse(TEXT("Tijdens de counter beweegt de stick de speler niet"), bInput);
		Test.TestEqual(TEXT("De aanval start als de countermontage begint uit te faden"), Counter.Fight.GetNow() - StartTime, static_cast<double>(BlendOutStart), 3.0 * FrameTime);
		Test.TestEqual(TEXT("De wissels van de speler"), Counter.PlayerEvents->DescribeStateChanges(), FString(TEXT("Free>Countering Countering>Free Free>Attacking")));
		Test.TestTrue(TEXT("De vijand staat dichter dan het andere doelwit"), Counter.Fight.GetDistance(Enemy) < FVector::Dist2D(Player->GetActorLocation(), FarLocation) - 100.0);
		Test.TestTrue(*FString::Printf(TEXT("De aanval kiest het doelwit in de stickrichting (gekozen: %s)"), *GetNameSafe(Combat->GetCurrentTarget())), Combat->GetCurrentTarget() == Far);
		Test.TestEqual(TEXT("De combo begint bij stap 0"), Combat->GetComboStep(), 0);

		return true;
	}

	bool CounterTwoAttackers(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		constexpr float WideRadius = 100.f;
		FCounterTestScene Counter;
		FEnemyTestEnemy Near;
		FEnemyTestEnemy Beside;
		FEnemyTestEnemy Bystander;
		if (!Counter.Setup(Test, CharacterClassPath, WideRadius) || !Counter.Fight.SpawnEnemy(Test, FVector2D(-350.0, 0.0), 0.2f, Beside) || !Counter.Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), 0.2f, Near)
			|| !Counter.Fight.SpawnEnemy(Test, FVector2D(0.0, -350.0), EnemyTestNever, Bystander) || !Counter.SetStaggerDuration(Test, Beside, 3.f))
		{
			return false;
		}
		FEnemyTestScene& Fight = Counter.Fight;
		FCombatTestScene& Scene = Fight.Scene;
		FRRAttackTokenSettings Settings;
		Settings.MaxTokens = 2;
		Settings.MinTimeBetweenGrants = 0.f;
		Fight.Tokens->SetSettings(Settings);
		if (!Test.TestTrue(TEXT("Twee vijanden kondigen tegelijk een aanval aan"), Scene.TickUntil([&] { return Near.GetState() == ERREnemyState::Telegraph && Beside.GetState() == ERREnemyState::Telegraph; })))
		{
			return false;
		}
		Test.TestEqual(TEXT("Er zijn twee tokens uit"), Fight.Tokens->GetNumTokensHeld(), 2);
		const float FullHealth = Fight.PlayerHealth->GetHealth();

		// Zet de tweede naast de eerste, zodat de vuist van de counter ook langs hem komt.
		const FVector NearLocation = Near.Character->GetActorLocation();
		const FVector Side = FVector::CrossProduct(FVector::UpVector, (NearLocation - Scene.Player->GetActorLocation()).GetSafeNormal2D());
		Beside.Character->SetActorLocation(NearLocation + Side * 90.0, false, nullptr, ETeleportType::TeleportPhysics);
		Test.TestTrue(TEXT("De eerste staat het dichtst"), Fight.GetDistance(Near) < Fight.GetDistance(Beside) - 5.0);

		if (!Test.TestTrue(TEXT("De counter start"), Scene.Combat->TryCounter()))
		{
			return false;
		}
		Test.TestTrue(TEXT("De dichtste is het doelwit"), Scene.Combat->GetCurrentTarget() == Near.Character);
		Test.TestEqual(TEXT("De dichtste is Staggered"), Near.GetState(), ERREnemyState::Staggered);
		Test.TestEqual(TEXT("De tweede is Staggered"), Beside.GetState(), ERREnemyState::Staggered);
		Fight.TestTurnGivenUp(Test, TEXT("De dichtste"), Near);
		Fight.TestTurnGivenUp(Test, TEXT("De tweede"), Beside);
		Test.TestEqual(TEXT("De dichtste verliest nog niets"), Counter.GetDamageTaken(Near), 0.f);
		Test.TestEqual(TEXT("De tweede krijgt CounterDamage op het moment van de druk"), Counter.GetDamageTaken(Beside), CounterTestDamage);

		double Closest = UE_BIG_NUMBER;
		Scene.TickUntil([&] {
			if (Scene.Combat->IsHitWindowOpen())
			{
				Closest = FMath::Min(Closest, FVector::Dist2D(Scene.Player->GetMesh()->GetSocketLocation(HitTestSocket), Beside.Character->GetActorLocation()));
			}
			return Counter.GetState() == ERRCombatState::Free; });
		Test.TestTrue(*FString::Printf(TEXT("De vuist komt langs de tweede (%.0f cm)"), Closest), Closest < 42.0 + WideRadius - 5.0);
		Test.TestEqual(TEXT("De slag van de montage raakt de dichtste"), Counter.GetDamageTaken(Near), CounterTestDamage);
		Test.TestEqual(TEXT("De tweede krijgt geen tweede treffer"), Counter.GetDamageTaken(Beside), CounterTestDamage);
		Test.TestEqual(TEXT("Wie geen aanval aankondigde, wordt niet gecounterd"), Bystander.States->CountEntered(ERREnemyState::Staggered), 0);
		Test.TestEqual(TEXT("De speler verliest niets"), Fight.PlayerHealth->GetHealth(), FullHealth);

		return true;
	}

	bool CounterStalePressExpires(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCounterTestScene Counter;
		FEnemyTestEnemy Enemy;
		if (!Counter.Setup(Test, CharacterClassPath) || !Counter.Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), EnemyTestNever, Enemy) || !Counter.OpenAndCounter(Test, TEXT("Counter"), Enemy))
		{
			return false;
		}
		FCombatTestScene& Scene = Counter.Fight.Scene;
		const double PressTime = Counter.Fight.GetNow();
		Test.TestFalse(TEXT("De druk vroeg in de counter start nog niets"), Scene.Combat->RequestAttack());
		Test.TestTrue(TEXT("De counter loopt af"), Scene.TickUntil([&Counter] { return Counter.GetState() != ERRCombatState::Countering; }));
		Test.TestTrue(TEXT("De druk is dan ouder dan InputBufferDuration"), Counter.Fight.GetNow() - PressTime > Scene.Combat->GetInputBufferDuration() + 0.1);
		Scene.TestWorld.Tick(5, FrameTime);
		Test.TestEqual(TEXT("Een te oude druk start geen aanval na de counter"), Counter.PlayerEvents->DescribeStateChanges(), FString(TEXT("Free>Countering Countering>Free")));

		return true;
	}

	bool CounterHitsBystander(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		constexpr float WideRadius = 100.f;
		FCounterTestScene Counter;
		FEnemyTestEnemy Attacker;
		FEnemyTestEnemy Bystander;
		if (!Counter.Setup(Test, CharacterClassPath, WideRadius) || !Counter.Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), EnemyTestNever, Attacker) || !Counter.Fight.SpawnEnemy(Test, FVector2D(-350.0, 0.0), EnemyTestNever, Bystander))
		{
			return false;
		}
		FCombatTestScene& Scene = Counter.Fight.Scene;

		// Naast de aanvaller, in de baan van de vuist. Zonder doelwit blijft hij daar staan.
		Bystander.Brain->SetTarget(nullptr);
		Scene.TestWorld.Tick(5, FrameTime);
		const FVector AttackerLocation = Attacker.Character->GetActorLocation();
		const FVector Side = FVector::CrossProduct(FVector::UpVector, (AttackerLocation - Scene.Player->GetActorLocation()).GetSafeNormal2D());
		Bystander.Character->SetActorLocation(AttackerLocation + Side * 90.0, false, nullptr, ETeleportType::TeleportPhysics);
		Test.TestFalse(TEXT("De omstaander kondigt niets aan"), Bystander.Combat->IsCounterWindowOpen());
		if (!Counter.OpenAndCounter(Test, TEXT("Counter"), Attacker))
		{
			return false;
		}
		Test.TestEqual(TEXT("De druk breekt de omstaander niet af"), Bystander.Combat->GetCombatState(), ERRCombatState::Free);
		Test.TestEqual(TEXT("De druk kost de omstaander niets"), Counter.GetDamageTaken(Bystander), 0.f);

		Test.TestTrue(TEXT("De counter loopt af"), Scene.TickUntilFree());
		Test.TestEqual(TEXT("De slag raakt de aanvaller"), Counter.GetDamageTaken(Attacker), CounterTestDamage);
		Test.TestEqual(TEXT("De slag raakt ook de omstaander, met CounterDamage"), Counter.GetDamageTaken(Bystander), CounterTestDamage);
		Test.TestEqual(TEXT("De omstaander krijgt één treffer"), Bystander.Events->Hits.Num(), 1);

		return true;
	}

	bool CounterWithoutMontage(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCounterTestScene Counter;
		FEnemyTestEnemy Enemy;
		if (!Counter.Setup(Test, CharacterClassPath) || !Counter.Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), 0.2f, Enemy))
		{
			return false;
		}
		FEnemyTestScene& Fight = Counter.Fight;
		FCombatTestScene& Scene = Fight.Scene;
		*Counter.MontageSetting = nullptr;
		if (!Test.TestTrue(TEXT("De vijand kondigt een aanval aan"), Fight.TickUntilState(Enemy, ERREnemyState::Telegraph)))
		{
			return false;
		}
		Enemy.Tuning->MinAttackInterval = EnemyTestNever;
		Enemy.Tuning->MaxAttackInterval = EnemyTestNever;

		Test.TestTrue(TEXT("Ook zonder montage lukt de counter"), Scene.Combat->TryCounter());
		Test.TestEqual(TEXT("De vijand krijgt CounterDamage meteen"), Counter.GetDamageTaken(Enemy), CounterTestDamage);
		Test.TestEqual(TEXT("De vijand is Staggered"), Enemy.GetState(), ERREnemyState::Staggered);
		Fight.TestTurnGivenUp(Test, TEXT("Zonder montage"), Enemy);
		Scene.TestWorld.Tick(10, FrameTime);
		Test.TestEqual(TEXT("De speler blijft de hele tijd vrij"), Counter.PlayerEvents->DescribeStateChanges(), FString());
		Test.TestEqual(TEXT("De speler is vrij"), Counter.GetState(), ERRCombatState::Free);

		// Midden in een eigen aanval stopt die, en is de speler meteen vrij.
		if (!Test.TestTrue(TEXT("De eigen aanval start"), Scene.Combat->TryAttack()))
		{
			return false;
		}
		if (!Counter.OpenAndCounter(Test, TEXT("Tijdens een aanval"), Enemy))
		{
			return false;
		}
		Test.TestEqual(TEXT("De speler is meteen vrij"), Counter.PlayerEvents->DescribeStateChanges(), FString(TEXT("Free>Attacking Attacking>Free")));
		Test.TestFalse(TEXT("Zijn aanvalsmontage stopt"), Scene.GetAnimInstance()->Montage_IsActive(Counter.OwnAttack));
		Test.TestNull(TEXT("Er is geen doelwit meer"), Scene.Combat->GetCurrentTarget());
		Test.TestEqual(TEXT("De vijand krijgt opnieuw CounterDamage"), Counter.GetDamageTaken(Enemy), 2.f * CounterTestDamage);

		return true;
	}

	bool CounterSurvivesLostMontage(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCounterTestScene Counter;
		FEnemyTestEnemy Enemy;
		if (!Counter.Setup(Test, CharacterClassPath) || !Counter.Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), EnemyTestNever, Enemy))
		{
			return false;
		}
		FCombatTestScene& Scene = Counter.Fight.Scene;
		*Counter.DamageSetting = 1.f;
		const int32 LimitFrames = FMath::CeilToInt((Counter.CounterMontage->GetPlayLength() + 0.3f) / FrameTime);
		const auto IsFree = [&Counter] { return Counter.GetState() == ERRCombatState::Free; };

		// De animatie start opnieuw midden in de counter. Met een Animation Blueprint is de montage dan weg zonder melding.
		if (!Counter.OpenAndCounter(Test, TEXT("Herstart van de animatie"), Enemy))
		{
			return false;
		}
		Scene.TestWorld.Tick(10, FrameTime);
		Scene.Player->GetMesh()->InitAnim(true);
		Test.TestTrue(TEXT("Na een herstart van de animatie komt de speler vrij"), Scene.TickUntil(IsFree, LimitFrames));

		// De meldingen gaan verloren, op elke runtime.
		if (!Counter.OpenAndCounter(Test, TEXT("Zonder meldingen"), Enemy) || !Counter.LoseMontageMessages(Test, false))
		{
			return false;
		}
		Scene.TickSeconds(GetBlendOutStart(*Counter.CounterMontage) * 0.5f);
		Test.TestEqual(TEXT("Halverwege is de speler nog aan het counteren"), Counter.GetState(), ERRCombatState::Countering);
		Test.TestTrue(TEXT("Zonder meldingen komt de speler toch vrij"), Scene.TickUntil(IsFree, LimitFrames));

		// Een montage die niet vanzelf uitfaadt.
		Counter.CounterMontage->bEnableAutoBlendOut = false;
		if (!Counter.OpenAndCounter(Test, TEXT("Zonder uitfaden"), Enemy))
		{
			return false;
		}
		Test.TestTrue(TEXT("Na een montage die niet uitfaadt, komt de speler vrij"), Scene.TickUntil(IsFree, LimitFrames));
		Test.TestFalse(TEXT("De montage stopt dan"), Scene.GetAnimInstance()->Montage_IsActive(Counter.CounterMontage));
		Counter.CounterMontage->bEnableAutoBlendOut = true;

		// Een druk hoeft niet op het vangnet te wachten: noch een aanval, noch een nieuwe counter.
		if (!Counter.OpenAndCounter(Test, TEXT("Aanval erna"), Enemy) || !Counter.LoseMontageMessages(Test, true))
		{
			return false;
		}
		Test.TestTrue(TEXT("Is de montage weg, dan start een aanval meteen"), Scene.Combat->RequestAttack());
		Test.TestTrue(TEXT("Die aanval loopt af"), Scene.TickUntilFree());
		if (!Counter.OpenAndCounter(Test, TEXT("Counter erna"), Enemy) || !Counter.LoseMontageMessages(Test, true) || !Counter.OpenAndCounter(Test, TEXT("Nieuwe counter"), Enemy))
		{
			return false;
		}
		Test.TestTrue(TEXT("De nieuwe counter loopt af"), Scene.TickUntilFree());

		return true;
	}

	bool CounterPlayerButton(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCounterTestScene Counter;
		FEnemyTestEnemy Enemy;
		if (!Counter.Setup(Test, CharacterClassPath) || !Counter.Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), EnemyTestNever, Enemy))
		{
			return false;
		}
		FCombatTestScene& Scene = Counter.Fight.Scene;
		ARRPlayerCharacter* Player = Scene.Player;
		Scene.TestWorld.Tick(5, FrameTime);
		Player->DoCounter();
		Test.TestEqual(TEXT("Zonder aankondiging doet de knop niets"), Counter.GetState(), ERRCombatState::Free);
		Enemy.Combat->OpenCounterWindow();
		Player->DoCounter();
		Test.TestEqual(TEXT("De knop start de counter"), Counter.GetState(), ERRCombatState::Countering);
		Test.TestFalse(TEXT("Tijdens de counter kan de speler niet springen"), Player->CanJump());
		Test.TestTrue(TEXT("De counter loopt af"), Scene.TickUntilFree());

		// CounterAction hangt aan die knop zodra een speler het personage bestuurt.
		TObjectPtr<UInputAction>* ActionSetting = FindCounterTestSetting<TObjectPtr<UInputAction>>(Test, *Player, TEXT("CounterAction"));
		APlayerController* Controller = Scene.TestWorld.SpawnActor<APlayerController>(APlayerController::StaticClass(), FVector::ZeroVector);
		if (!ActionSetting || !Test.TestNotNull(TEXT("De controller van de speler spawnt"), Controller))
		{
			return false;
		}
		UInputAction* Action = NewObject<UInputAction>(GetTransientPackage());
		Scene.TestObjects.Emplace(Action);
		*ActionSetting = Action;
		// De testwereld heeft geen lokale speler; zonder deze oproepen maakt het personage geen input-component.
		Controller->SetAsLocalPlayerController();
		Controller->Possess(Player);
		Player->PawnClientRestart();
		const UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(Player->InputComponent);
		if (!Test.TestNotNull(TEXT("De speler heeft een Enhanced Input-component"), Input))
		{
			return false;
		}
		TArray<const FEnhancedInputActionEventBinding*> Bindings;
		for (const TUniquePtr<FEnhancedInputActionEventBinding>& Binding : Input->GetActionEventBindings())
		{
			if (Binding->GetAction() == Action)
			{
				Bindings.Add(Binding.Get());
			}
		}
		if (!Test.TestEqual(TEXT("CounterAction is één keer gebonden"), Bindings.Num(), 1))
		{
			return false;
		}
		Test.TestEqual(TEXT("Ze reageert op het indrukken"), static_cast<int32>(Bindings[0]->GetTriggerEvent()), static_cast<int32>(ETriggerEvent::Started));
		Scene.TickUntil([&Enemy] { return Enemy.Combat->GetCombatState() == ERRCombatState::Free; });
		Enemy.Combat->OpenCounterWindow();
		Bindings[0]->Execute(FInputActionInstance());
		Test.TestEqual(TEXT("De actie start de counter"), Counter.GetState(), ERRCombatState::Countering);

		return true;
	}

	bool CounterInterruptsOwnAttack(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCounterTestScene Counter;
		FEnemyTestEnemy Enemy;
		if (!Counter.Setup(Test, CharacterClassPath) || !Counter.Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), EnemyTestNever, Enemy))
		{
			return false;
		}
		FCombatTestScene& Scene = Counter.Fight.Scene;
		URRCombatComponent* Combat = Scene.Combat;
		const float BlendOutStart = GetBlendOutStart(*Counter.OwnAttack);
		const TArray<UAnimMontage*> Steps = {Scene.MakeAttackMontage(BlendOutStart * 0.6f, BlendOutStart), Scene.MakeAttackMontage(BlendOutStart * 0.6f, BlendOutStart)};
		for (UAnimMontage* Step : Steps)
		{
			Scene.AddHitWindow(*Step, BlendOutStart * 0.2f, BlendOutStart * 0.5f, HitTestSocket, HitTestRadius);
		}
		Scene.UseMoveset(Steps);
		float* BufferDuration = FindCounterTestSetting<float>(Test, *Combat, TEXT("InputBufferDuration"));
		if (!BufferDuration)
		{
			return false;
		}
		// Een druk vervalt hier niet vanzelf: alleen een lege buffer start niets. De slagen in de lucht brengen de speler ver weg.
		*BufferDuration = 10.f;
		*Counter.MaxDistance = 3000.f;
		*Counter.DamageSetting = 1.f;

		const auto CheckMoment = [&](const TCHAR* What, TFunctionRef<bool()> Reached, bool bPressFirst) {
			const auto Describe = [What](const TCHAR* Check) { return FString::Printf(TEXT("%s: %s"), What, Check); };
			Scene.TickUntil([&Enemy] { return Enemy.Combat->GetCombatState() == ERRCombatState::Free; });
			Counter.PlayerEvents->StateChanges.Reset();
			UAnimInstance* AnimInstance = Scene.GetAnimInstance();

			// Van de vijand weg, zodat de eigen slag hem niet raakt.
			PushStick(Scene, (Scene.Player->GetActorLocation() - Enemy.Character->GetActorLocation()).GetSafeNormal2D());
			if (!Test.TestTrue(*Describe(TEXT("de eigen aanval start")), Combat->TryAttack()))
			{
				return;
			}
			Test.TestEqual(*Describe(TEXT("na een counter begint de combo bij stap 0")), Combat->GetComboStep(), 0);
			if (!Test.TestTrue(*Describe(TEXT("het moment komt")), Scene.TickUntil(Reached)))
			{
				return;
			}
			if (bPressFirst)
			{
				Test.TestFalse(*Describe(TEXT("een druk voor de counter wacht in de buffer")), Combat->RequestAttack());
			}
			const int32 AttackInstance = GetInstanceID(*AnimInstance, Steps[0]);
			if (!Counter.OpenAndCounter(Test, What, Enemy))
			{
				return;
			}
			const double StartTime = Counter.Fight.GetNow();
			Test.TestEqual(*Describe(TEXT("de aanval gaat rechtstreeks over in de counter")), Counter.PlayerEvents->DescribeStateChanges(), FString(TEXT("Free>Attacking Attacking>Countering")));
			Test.TestFalse(*Describe(TEXT("de aanvalsmontage stopt")), AnimInstance->Montage_IsActive(Steps[0]));
			Test.TestFalse(*Describe(TEXT("het raakvenster van de aanval is dicht")), Combat->IsHitWindowOpen());
			Test.TestFalse(*Describe(TEXT("het combovenster van de aanval is dicht")), Combat->IsComboWindowOpen());
			Test.TestTrue(*Describe(TEXT("de vijand is het doelwit")), Combat->GetCurrentTarget() == Enemy.Character);

			// De oude montage faadt nog uit: haar vensters en haar einde tellen niet meer.
			Combat->OpenHitWindow(AttackInstance, HitTestSocket, HitTestRadius);
			Test.TestFalse(*Describe(TEXT("een raakvenster van de afgebroken aanval opent niet")), Combat->IsHitWindowOpen());
			Combat->OpenComboWindow(GetInstanceID(*AnimInstance, Counter.CounterMontage));
			Test.TestFalse(*Describe(TEXT("een counter heeft geen combovenster")), Combat->IsComboWindowOpen());
			Scene.TickUntil([&Counter] { return Counter.GetState() != ERRCombatState::Countering; });
			Test.TestEqual(*Describe(TEXT("de counter speelt tot ze uitfaadt")), Counter.Fight.GetNow() - StartTime, static_cast<double>(GetBlendOutStart(*Counter.CounterMontage)), 3.0 * FrameTime);
			Test.TestEqual(*Describe(TEXT("de druk van voor de counter start geen aanval")), Counter.GetState(), ERRCombatState::Free);
		};
		CheckMoment(TEXT("Aan het begin"), [] { return true; }, true);
		CheckMoment(TEXT("Met een open raakvenster"), [Combat] { return Combat->IsHitWindowOpen(); }, true);
		CheckMoment(TEXT("Met een open combovenster"), [Combat] { return Combat->IsComboWindowOpen(); }, false);
		Test.TestTrue(TEXT("Daarna start een aanval"), Combat->TryAttack());
		Test.TestEqual(TEXT("Ook die begint bij stap 0"), Combat->GetComboStep(), 0);

		return true;
	}

	bool CounterBlockedStates(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCounterTestScene Counter;
		FEnemyTestEnemy First;
		FEnemyTestEnemy Second;
		if (!Counter.Setup(Test, CharacterClassPath) || !Counter.Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), EnemyTestNever, First) || !Counter.Fight.SpawnEnemy(Test, FVector2D(-350.0, 0.0), EnemyTestNever, Second))
		{
			return false;
		}
		FCombatTestScene& Scene = Counter.Fight.Scene;
		const UCharacterMovementComponent* Movement = Scene.Player->GetCharacterMovement();
		float* BufferDuration = FindCounterTestSetting<float>(Test, *Scene.Combat, TEXT("InputBufferDuration"));
		if (!BufferDuration)
		{
			return false;
		}
		// Een druk die toch in de buffer kwam, vervalt niet: hij zou iets starten zodra de speler vrij is of landt.
		*BufferDuration = 10.f;
		*Counter.MaxDistance = 1500.f;
		*Counter.RecoverDelay = 0.f;
		Scene.TestWorld.Tick(5, FrameTime);

		// De tweede vijand is telkens te counteren; alleen de toestand van de speler houdt het tegen.
		const auto TestBlocked = [&](const TCHAR* What, ERRCombatState State) {
			Second.Combat->OpenCounterWindow();
			Test.TestEqual(*FString::Printf(TEXT("%s: de toestand klopt"), What), Counter.GetState(), State);
			Test.TestFalse(*FString::Printf(TEXT("%s: er start geen counter"), What), Scene.Combat->TryCounter());
			Test.TestEqual(*FString::Printf(TEXT("%s: de toestand blijft"), What), Counter.GetState(), State);
			Test.TestTrue(*FString::Printf(TEXT("%s: het venster van de vijand blijft open"), What), Second.Combat->IsCounterWindowOpen());
			Test.TestEqual(*FString::Printf(TEXT("%s: de vijand verliest niets"), What), Counter.GetDamageTaken(Second), 0.f);
		};

		Test.TestTrue(TEXT("De slag op de speler komt aan"), Counter.HitPlayer(First, 5.f));
		TestBlocked(TEXT("Staggered"), ERRCombatState::Staggered);
		Test.TestTrue(TEXT("Staggered gaat voorbij"), Scene.TickUntil([&Counter] { return Counter.GetState() != ERRCombatState::Staggered; }));
		Scene.TestWorld.Tick(3, FrameTime);
		Test.TestEqual(TEXT("De druk tijdens Staggered wordt niet onthouden"), Counter.GetState(), ERRCombatState::Free);

		DropFrom(*Scene.Player, 100.0);
		Test.TestTrue(TEXT("De speler valt"), Scene.TickUntil([Movement] { return Movement->IsFalling(); }, 10));
		TestBlocked(TEXT("In de lucht"), ERRCombatState::Free);
		Test.TestTrue(TEXT("De speler landt"), Scene.TickUntil([Movement] { return Movement->IsMovingOnGround(); }));
		Test.TestEqual(TEXT("De druk in de lucht wordt niet onthouden"), Counter.GetState(), ERRCombatState::Free);

		Second.Combat->CloseCounterWindow();
		if (!Counter.OpenAndCounter(Test, TEXT("Counter op de eerste"), First))
		{
			return false;
		}
		Scene.TestWorld.Tick(5, FrameTime);
		TestBlocked(TEXT("Tijdens een counter"), ERRCombatState::Countering);
		Test.TestTrue(TEXT("De eerste blijft het doelwit"), Scene.Combat->GetCurrentTarget() == First.Character);
		Test.TestTrue(TEXT("De counter loopt af"), Scene.TickUntilFree());

		Counter.Fight.PlayerHealth->ApplyHealthChange(First.Character, -Counter.Fight.PlayerHealth->GetMaxHealth());
		TestBlocked(TEXT("Verslagen"), ERRCombatState::Defeated);
		Scene.Combat->Revive();
		Second.Combat->OpenCounterWindow();
		Test.TestTrue(TEXT("Weer recht countert de speler de tweede wel"), Scene.Combat->TryCounter());

		return true;
	}

	bool CounterReactionOfEnemy(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCounterTestScene Counter;
		FEnemyTestEnemy Enemy;
		if (!Counter.Setup(Test, CharacterClassPath) || !Counter.Fight.SpawnEnemy(Test, FVector2D(350.0, 0.0), EnemyTestNever, Enemy))
		{
			return false;
		}
		FCombatTestScene& Scene = Counter.Fight.Scene;
		FReactionMontages* Reactions = FindCounterTestSetting<FReactionMontages>(Test, *Enemy.Combat, TEXT("HitReactionMontages"));
		TObjectPtr<UAnimMontage>* Countered = FindCounterTestSetting<TObjectPtr<UAnimMontage>>(Test, *Enemy.Combat, TEXT("CounteredMontage"));
		if (!Reactions || !Countered)
		{
			return false;
		}
		UAnimMontage* CounteredMontage = Scene.MakeAttackMontage();
		UAnimMontage* Front = Scene.MakeAttackMontage();
		UAnimMontage* Back = Scene.MakeAttackMontage();
		*Countered = CounteredMontage;
		Reactions->Add(ERRHitDirection::Front, Front);
		Reactions->Add(ERRHitDirection::Back, Back);
		Scene.TestWorld.Tick(5, FrameTime);
		const UAnimInstance* EnemyAnim = Enemy.Character->GetMesh()->GetAnimInstance();
		const auto IsEnemyFree = [&Enemy] { return Enemy.Combat->GetCombatState() == ERRCombatState::Free; };

		// De vijand staat met zijn rug naar de speler: een gewone slag speelt de reactie van achter.
		const auto TurnAway = [&] { Enemy.Character->SetActorRotation((Enemy.Character->GetActorLocation() - Scene.Player->GetActorLocation()).GetSafeNormal2D().Rotation()); };

		// Zonder countermontage komt de schade samen met de counter. De reactie op de treffer verdringt CounteredMontage niet.
		*Counter.MontageSetting = nullptr;
		TurnAway();
		if (!Counter.OpenAndCounter(Test, TEXT("Met CounteredMontage"), Enemy))
		{
			return false;
		}
		const double StartTime = Counter.Fight.GetNow();
		Test.TestEqual(TEXT("De vijand is Staggered"), Enemy.Combat->GetCombatState(), ERRCombatState::Staggered);
		Test.TestEqual(TEXT("Hij kreeg CounterDamage"), Counter.GetDamageTaken(Enemy), CounterTestDamage);
		Test.TestTrue(TEXT("CounteredMontage speelt"), EnemyAnim->Montage_IsActive(CounteredMontage));
		Test.TestFalse(TEXT("De reactie van achter speelt niet"), EnemyAnim->Montage_IsActive(Back));
		Test.TestTrue(TEXT("De vijand komt weer vrij"), Scene.TickUntil(IsEnemyFree));
		Test.TestEqual(TEXT("Dat is als CounteredMontage begint uit te faden"), Counter.Fight.GetNow() - StartTime, static_cast<double>(GetBlendOutStart(*CounteredMontage)), 3.0 * FrameTime);

		// Zonder die montage: de reactie van voor, ook al staat hij met zijn rug naar de speler. De counter zelf kost niets.
		*Countered = nullptr;
		TurnAway();
		Enemy.Combat->HandleCountered(Scene.Player);
		Test.TestEqual(TEXT("Zonder CounteredMontage is de vijand ook Staggered"), Enemy.Combat->GetCombatState(), ERRCombatState::Staggered);
		Test.TestTrue(TEXT("Zijn reactie van Front speelt"), EnemyAnim->Montage_IsActive(Front));
		Test.TestEqual(TEXT("Gecounterd worden kost zelf geen levenspunten"), Counter.GetDamageTaken(Enemy), CounterTestDamage);
		Test.TestTrue(TEXT("De vijand komt opnieuw vrij"), Scene.TickUntil(IsEnemyFree));

		// Zonder enige montage: StaggerDuration.
		Reactions->Reset();
		constexpr float ShortStagger = 0.25f;
		Counter.SetStaggerDuration(Test, Enemy, ShortStagger);
		Enemy.Combat->HandleCountered(Scene.Player);
		Test.TestEqual(TEXT("Zonder montage is de vijand ook Staggered"), Enemy.Combat->GetCombatState(), ERRCombatState::Staggered);
		const double LastStart = Counter.Fight.GetNow();
		Test.TestTrue(TEXT("Ook dan komt hij vrij"), Scene.TickUntil(IsEnemyFree));
		Test.TestEqual(TEXT("Dat is na StaggerDuration"), Counter.Fight.GetNow() - LastStart, static_cast<double>(ShortStagger), 2.0 * FrameTime);

		// Wie verslagen is, blijft liggen.
		Test.TestTrue(TEXT("De laatste slag komt aan"), Counter.Fight.HitEnemy(Enemy, 1000.f));
		Enemy.Combat->HandleCountered(Scene.Player);
		Test.TestEqual(TEXT("Een verslagen vijand blijft verslagen"), Enemy.Combat->GetCombatState(), ERRCombatState::Defeated);

		return true;
	}

	namespace
	{
		/** De kanten waarvoor de Blueprints een reactie en een nederlaag hebben (docs/specs/fase-4-vijanden.md, taak 5). */
		const TArray<ERRHitDirection> RealReactionSides = {ERRHitDirection::Front, ERRHitDirection::Back};
		const TArray<ERRHitDirection> RealDefeatSides = {ERRHitDirection::Front, ERRHitDirection::Back, ERRHitDirection::Left, ERRHitDirection::Right};

		FString GetHitSideName(ERRHitDirection Side)
		{
			return StaticEnum<ERRHitDirection>()->GetNameStringByValue(static_cast<int64>(Side));
		}

		/** Wat er mis is met één montagelijst van een combat-component. */
		void FindReactionProblems(const FReactionMontages& Montages, const TCHAR* What, const TArray<ERRHitDirection>& Sides, bool bShouldBlendOut, TArray<FString>& OutProblems)
		{
			for (const ERRHitDirection Side : Sides)
			{
				const TObjectPtr<UAnimMontage>* Montage = Montages.Find(Side);
				if (!Montage || !*Montage)
				{
					OutProblems.Add(FString::Printf(TEXT("geen %s voor %s"), What, *GetHitSideName(Side)));
				}
				else if ((*Montage)->bEnableAutoBlendOut != bShouldBlendOut)
				{
					OutProblems.Add(FString::Printf(TEXT("de %s voor %s (%s) %s"), What, *GetHitSideName(Side), *(*Montage)->GetName(), bShouldBlendOut ? TEXT("faadt nooit uit") : TEXT("faadt vanzelf uit")));
				}
			}
		}

		/** De reactie- en nederlaagmontages van een combat-component uit zijn Blueprint, of null met een testfout. */
		struct FRealReactions
		{
			FReactionMontages* Hits = nullptr;
			FReactionMontages* Defeats = nullptr;

			bool Find(FAutomationTestBase& Test, URRCombatComponent& Combat)
			{
				Hits = FindCounterTestSetting<FReactionMontages>(Test, Combat, TEXT("HitReactionMontages"));
				Defeats = FindCounterTestSetting<FReactionMontages>(Test, Combat, TEXT("DefeatMontages"));
				return Hits && Defeats;
			}

			/** Een reactie eindigt vanzelf (daarna is het personage vrij); een nederlaag blijft staan tot Revive. */
			TArray<FString> FindProblems() const
			{
				TArray<FString> Problems;
				FindReactionProblems(*Hits, TEXT("reactie"), RealReactionSides, true, Problems);
				FindReactionProblems(*Defeats, TEXT("nederlaag"), RealDefeatSides, false, Problems);
				return Problems;
			}

			/** Ontregelt de lijsten van dit ene personage een voor een en kijkt na dat FindProblems het ziet. De assets blijven zoals ze zijn. */
			void CheckProblemsAreSeen(FAutomationTestBase& Test, FCombatTestScene& Scene) const
			{
				const auto Expect = [&](FReactionMontages& Montages, const TCHAR* What, const TCHAR* ExpectedProblem, TFunctionRef<void(TObjectPtr<UAnimMontage>&)> Break) {
					const FReactionMontages Original = Montages;
					TObjectPtr<UAnimMontage>* Front = Montages.Find(ERRHitDirection::Front);
					if (Front && *Front)
					{
						Break(*Front);
						const TArray<FString> Problems = FindProblems();
						Test.TestTrue(*FString::Printf(TEXT("De controle ziet %s (gezien: %s)"), What, *FString::Join(Problems, TEXT("; "))), Problems.Num() == 1 && Problems[0].Contains(ExpectedProblem));
					}
					Montages = Original;
				};
				const auto Remove = [](TObjectPtr<UAnimMontage>& Montage) { Montage = nullptr; };
				const auto FlipBlendOut = [&Scene](TObjectPtr<UAnimMontage>& Montage) {
					UAnimMontage* Copy = CopyMontage(Scene, *Montage);
					Copy->bEnableAutoBlendOut = !Copy->bEnableAutoBlendOut;
					Montage = Copy;
				};
				Expect(*Hits, TEXT("een lege reactie"), TEXT("geen reactie voor Front"), Remove);
				Expect(*Hits, TEXT("een reactie zonder uitfaden"), TEXT("faadt nooit uit"), FlipBlendOut);
				Expect(*Defeats, TEXT("een lege nederlaag"), TEXT("geen nederlaag voor Front"), Remove);
				Expect(*Defeats, TEXT("een nederlaag die uitfaadt"), TEXT("faadt vanzelf uit"), FlipBlendOut);
			}
		};

		/** Wat BP_Enemy_Basic mist; leeg als alles klopt. */
		TArray<FString> FindRealEnemyProblems(const FEnemyTestEnemy& Enemy, const FRealReactions& Reactions)
		{
			TArray<FString> Problems = Reactions.FindProblems();
			if (const URRMoveset* Moveset = Enemy.Combat->GetMoveset())
			{
				for (const FText& Problem : Moveset->FindProblems())
				{
					Problems.Add(FString::Printf(TEXT("de moveset: %s"), *Problem.ToString()));
				}
			}
			else
			{
				Problems.Add(TEXT("geen moveset"));
			}
			if (!Enemy.Character->GetAttackWarning()->GetWidgetClass())
			{
				Problems.Add(TEXT("geen widgetklasse voor de waarschuwing"));
			}
			return Problems;
		}
	}

	bool RealEnemyBlueprintIsComplete(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemy;
		FRealReactions Reactions;
		if (!Fight.Setup(Test, CharacterClassPath, EPlayerMontages::FromBlueprint) || !Fight.SpawnRealEnemy(Test, FVector2D(3000.0, 0.0), Enemy) || !Reactions.Find(Test, *Enemy.Combat))
		{
			return false;
		}
		Test.TestTrue(TEXT("De vijand is de Blueprint, niet de C++-klasse zelf"), Enemy.Character->GetClass() != ARREnemyCharacter::StaticClass() && Enemy.Character->IsA<ARREnemyCharacter>());
		for (const FString& Problem : FindRealEnemyProblems(Enemy, Reactions))
		{
			Test.AddError(FString::Printf(TEXT("BP_Enemy_Basic: %s."), *Problem));
		}

		// Met zijn echte widgetklasse in de wereld: hij tikt, en de widget bestaat maar is niet te zien.
		Fight.Scene.TestWorld.Tick(10, FrameTime);
		const UWidgetComponent* Warning = Enemy.Character->GetAttackWarning();
		const UUserWidget* Widget = Warning->GetWidget();
		Test.AddInfo(FString::Printf(TEXT("De waarschuwing is %s, met widget %s."), *GetNameSafe(Warning->GetWidgetClass()), *GetNameSafe(Widget)));
		Test.TestTrue(TEXT("De vijand maakt zijn widget"), Widget && Widget->GetClass() == Warning->GetWidgetClass());
		Test.TestFalse(TEXT("De waarschuwing is onzichtbaar"), Enemy.IsWarningVisible());
		Test.TestNotNull(TEXT("De vijand krijgt een AI-controller"), Cast<AAIController>(Enemy.Character->GetController()));
		Test.TestNotNull(TEXT("De vijand heeft een AnimInstance"), Enemy.Character->GetMesh()->GetAnimInstance());
		Test.TestTrue(TEXT("De vijand hoort bij het team van de vijanden"), Enemy.Character->GetCombatTeam() == ERRCombatTeam::Enemy);
		Test.TestTrue(TEXT("De vijand staat op de vloer"), Enemy.Character->GetCharacterMovement()->IsMovingOnGround());
		Test.TestEqual(TEXT("Buiten EngageDistance blijft hij in Idle"), Enemy.GetState(), ERREnemyState::Idle);

		// De controle ziet elk gebrek, op deze ene vijand.
		const auto Expect = [&](const TCHAR* What, const TCHAR* ExpectedProblem) {
			const TArray<FString> Problems = FindRealEnemyProblems(Enemy, Reactions);
			Test.TestTrue(*FString::Printf(TEXT("De controle ziet een vijand %s (gezien: %s)"), What, *FString::Join(Problems, TEXT("; "))), Problems.Num() == 1 && Problems[0].Contains(ExpectedProblem));
		};
		Reactions.CheckProblemsAreSeen(Test, Fight.Scene);
		if (URRMoveset* Moveset = Enemy.Combat->GetMoveset(); Moveset && !Moveset->ComboSteps.IsEmpty() && !Moveset->ComboSteps[0].Attacks.IsEmpty())
		{
			URRMoveset* WithoutMontage = CopyMoveset(Fight.Scene, *Moveset);
			WithoutMontage->ComboSteps[0].Attacks[0].Montage = nullptr;
			Enemy.Combat->SetMoveset(WithoutMontage);
			Expect(TEXT("met een aanval zonder montage"), TEXT("de moveset:"));
			Enemy.Combat->SetMoveset(nullptr);
			Expect(TEXT("zonder moveset"), TEXT("geen moveset"));
			Enemy.Combat->SetMoveset(Moveset);
		}
		Enemy.Character->GetAttackWarning()->SetWidgetClass(nullptr);
		Expect(TEXT("zonder widgetklasse"), TEXT("geen widgetklasse"));

		return true;
	}

	namespace
	{
		/** De toetsen van Action in Context. */
		TArray<FString> FindMappedKeys(const UInputMappingContext& Context, const UInputAction* Action)
		{
			TArray<FString> Keys;
			for (const FEnhancedActionKeyMapping& Mapping : Context.GetMappings())
			{
				if (Action && Mapping.Action == Action && Mapping.Key.IsValid())
				{
					Keys.Add(Mapping.Key.ToString());
				}
			}
			return Keys;
		}
	}

	bool RealPlayerCounterSetupIsComplete(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Scene;
		FRealReactions Reactions;
		if (!Scene.Setup(Test, CharacterClassPath) || !Reactions.Find(Test, *Scene.Combat))
		{
			return false;
		}
		const TObjectPtr<UAnimMontage>* CounterMontage = FindCounterTestSetting<TObjectPtr<UAnimMontage>>(Test, *Scene.Combat, TEXT("CounterMontage"));
		const TObjectPtr<UInputAction>* CounterAction = FindCounterTestSetting<TObjectPtr<UInputAction>>(Test, *Scene.Player, TEXT("CounterAction"));
		const UInputMappingContext* Context = LoadObject<UInputMappingContext>(nullptr, TEXT("/Game/Input/IMC_Default.IMC_Default"));
		if (!CounterMontage || !CounterAction || !Test.TestNotNull(TEXT("CounterMontage is gezet"), CounterMontage->Get()) || !Test.TestNotNull(TEXT("CounterAction is gezet"), CounterAction->Get())
			|| !Test.TestNotNull(TEXT("IMC_Default laadt"), Context))
		{
			return false;
		}

		// De slag van de counter: dezelfde eisen als aan een aanval, maar zonder combovenster.
		const UAnimMontage& Montage = **CounterMontage;
		const USkeletalMeshComponent& Mesh = *Scene.Player->GetMesh();
		const FName WarpTargetName = Scene.Combat->GetAttackWarpTargetName();
		const double MinWarpRootTravel = GetMinWarpRootTravel(*Scene.Player);
		Test.AddInfo(DescribeAttackMontage(Montage, WarpTargetName));
		TArray<FString> Problems = FindAttackMontageProblems(Montage, Mesh, WarpTargetName, MinWarpRootTravel, EComboWindowRule::Forbidden);
		Problems.Append(FindWarpTurnProblems(Montage, WarpTargetName, false));
		for (const FString& Problem : Problems)
		{
			Test.AddError(FString::Printf(TEXT("%s: %s."), *Montage.GetName(), *Problem));
		}
		ExpectSequenceCopyWarnings(Test);
		CheckProblemsAreSeen(Test, Scene, Montage, Mesh, WarpTargetName, MinWarpRootTravel, EComboWindowRule::Forbidden);
		CheckWarpTurnProblemsAreSeen(Test, Scene, Montage, WarpTargetName, false);

		// De knop.
		const TArray<FString> Keys = FindMappedKeys(*Context, *CounterAction);
		Test.AddInfo(FString::Printf(TEXT("%s staat in IMC_Default op: %s."), *(*CounterAction)->GetName(), *FString::Join(Keys, TEXT(", "))));
		Test.TestFalse(TEXT("CounterAction staat op een toets in IMC_Default"), Keys.IsEmpty());
		UInputMappingContext* Unmapped = DuplicateObject<UInputMappingContext>(Context, GetTransientPackage(), MakeUniqueObjectName(GetTransientPackage(), UInputMappingContext::StaticClass(), TEXT("RRTestMappingContext")));
		Unmapped->ClearFlags(RF_Public | RF_Standalone);
		Scene.TestObjects.Emplace(Unmapped);
		Unmapped->UnmapAllKeysFromAction(*CounterAction);
		Test.TestTrue(TEXT("De controle ziet een IMC_Default zonder de counter"), FindMappedKeys(*Unmapped, *CounterAction).IsEmpty() && !Unmapped->GetMappings().IsEmpty());

		// Geraakt en verslagen worden.
		for (const FString& Problem : Reactions.FindProblems())
		{
			Test.AddError(FString::Printf(TEXT("De speler: %s."), *Problem));
		}
		Reactions.CheckProblemsAreSeen(Test, Scene);

		return true;
	}

	namespace
	{
		// Zoveel (cm) mag de speler door een echte reactie verschuiven: AM_HitReact_* heeft geen root motion. Gemeten: 0,00.
		constexpr double RealReactionMaxShift = 0.5;

		// Zoveel (cm) mag een vijand nog uitlopen als de speler hem aanvalt: hij remt en blijft dan staan. Gemeten: 0,9.
		constexpr double RealEnemyMaxDrift = 5.0;

		// Waar een echte vijand begint: buiten zijn ring en binnen EngageDistance, zodat hij zelf nadert en cirkelt.
		const FVector2D RealEnemyStart(700.0, 0.0);

		URRCombatTestListener* ListenToPlayer(FCombatTestScene& Scene)
		{
			URRCombatTestListener* Events = NewObject<URRCombatTestListener>(GetTransientPackage());
			Scene.TestObjects.Emplace(Events);
			Events->Listen(*Scene.Combat);
			return Events;
		}

		float GetLostHealth(const URRHealthComponent& Health)
		{
			return Health.GetMaxHealth() - Health.GetHealth();
		}
	}

	bool RealEnemyAttackHitsPlayer(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemy;
		FRealReactions Reactions;
		if (!Fight.Setup(Test, CharacterClassPath, EPlayerMontages::FromBlueprint) || !Fight.SpawnRealEnemy(Test, RealEnemyStart, Enemy) || !Reactions.Find(Test, *Fight.Scene.Combat))
		{
			return false;
		}
		FCombatTestScene& Scene = Fight.Scene;
		const URRCombatTestListener* PlayerEvents = ListenToPlayer(Scene);
		const URRMoveset* EnemyMoveset = Enemy.Combat->GetMoveset();
		const UAnimInstance* EnemyAnim = Enemy.Character->GetMesh()->GetAnimInstance();
		if (!Test.TestNotNull(TEXT("De vijand heeft een moveset"), EnemyMoveset) || !Test.TestNotNull(TEXT("De vijand kan montages spelen"), EnemyAnim)
			|| !Test.TestTrue(TEXT("De vijand kondigt een aanval aan"), Fight.TickUntilState(Enemy, ERREnemyState::Telegraph)))
		{
			return false;
		}
		// Een tweede aanval zou de meting storen.
		Enemy.SetAttackInterval(EnemyTestNever);
		const double WarningStart = Fight.GetNow();
		const double StartDistance = Fight.GetDistance(Enemy);
		const FVector PlayerStart = Scene.Player->GetActorLocation();
		Test.TestTrue(TEXT("Hij staat op zijn ring"), FMath::Abs(StartDistance - Enemy.Tuning->CircleRadius) <= 2.0 * Enemy.Tuning->CircleTolerance);

		// Elke frame: de waarschuwing is zichtbaar tot en met de frame voor de treffer.
		const FRRAttackDefinition* Attack = nullptr;
		double WarningEnd = -1.0;
		double HitTime = -1.0;
		float HitPosition = -1.f;
		int32 LungeFrames = 0;
		bool bReactionPlays = false;
		int32 WrongFrames = 0;
		double PlayerShift = 0.0;
		const bool bEnded = Scene.TickUntil([&] {
			const ERREnemyState State = Enemy.GetState();
			if (!Attack && State == ERREnemyState::Attack)
			{
				Attack = FindPlayingAttack(*EnemyAnim, *EnemyMoveset, Enemy.Combat->GetComboStep());
			}
			LungeFrames += Enemy.IsWarningVisible() && Enemy.Combat->IsHitWindowOpen() ? 1 : 0;
			const bool bExpectWarning = State == ERREnemyState::Telegraph || (State == ERREnemyState::Attack && PlayerEvents->Hits.IsEmpty());
			WrongFrames += Enemy.IsWarningVisible() != bExpectWarning ? 1 : 0;
			if (WarningEnd < 0.0 && !Enemy.IsWarningVisible())
			{
				WarningEnd = Fight.GetNow();
			}
			if (HitTime < 0.0 && !PlayerEvents->Hits.IsEmpty())
			{
				HitTime = Fight.GetNow();
				HitPosition = Attack ? EnemyAnim->Montage_GetPosition(Attack->Montage) : -1.f;
				for (const auto& [Side, Reaction] : *Reactions.Hits)
				{
					bReactionPlays |= Reaction && Scene.GetAnimInstance()->Montage_IsActive(Reaction);
				}
			}
			PlayerShift = FMath::Max(PlayerShift, FVector::Dist2D(PlayerStart, Scene.Player->GetActorLocation()));
			return State != ERREnemyState::Telegraph && State != ERREnemyState::Attack && Scene.Combat->GetCombatState() == ERRCombatState::Free; });

		Test.AddInfo(FString::Printf(TEXT("Van %.0f cm, met %s: de waarschuwing staat er %.3f s, waarvan %d frames met een open raakvenster. De treffer valt %.3f s na haar begin (%.3f s in de montage), %.0f frames na het verdwijnen van de waarschuwing. De speler verschuift hoogstens %.2f cm."), StartDistance,
			Attack ? *Attack->Montage->GetName() : TEXT("geen aanval"), WarningEnd - WarningStart, LungeFrames, HitTime - WarningStart, HitPosition, (HitTime - WarningEnd) / FrameTime, PlayerShift));
		Test.TestTrue(TEXT("De aanval loopt af en de speler is weer vrij"), bEnded);
		if (!Test.TestNotNull(TEXT("De vijand speelt een aanval uit zijn moveset"), Attack) || !Test.TestEqual(TEXT("De speler krijgt één treffer"), PlayerEvents->Hits.Num(), 1))
		{
			return false;
		}
		Test.TestEqual(TEXT("De waarschuwing staat er van het begin van de aankondiging tot de treffer"), WrongFrames, 0);
		Test.TestEqual(TEXT("Ze verdwijnt in de frame van de treffer"), WarningEnd, HitTime, 0.001);
		Test.TestTrue(TEXT("Ze staat er ook tijdens de uitval, met het raakvenster open"), LungeFrames > 0);
		const TArray<FHitWindowTimes> HitWindows = GetHitWindows(*Attack->Montage);
		Test.TestTrue(TEXT("De treffer valt in een raakvenster van de montage"),
			HitWindows.ContainsByPredicate([HitPosition](const FHitWindowTimes& Window) { return HitPosition >= Window.Start - FrameTime && HitPosition <= Window.End + FrameTime; }));
		Test.TestTrue(TEXT("De treffer komt van de vijand"), PlayerEvents->Hits[0].Instigator.Get() == Enemy.Character);
		Test.TestEqual(TEXT("De speler verliest de schade uit de moveset van de vijand"), GetLostHealth(*Fight.PlayerHealth), Attack->Damage);
		Test.TestTrue(TEXT("De speler speelt een van zijn echte reacties"), bReactionPlays);
		Test.TestEqual(TEXT("De wissels van de speler"), PlayerEvents->DescribeStateChanges(), FString(TEXT("Free>Staggered Staggered>Free")));
		Test.TestTrue(*FString::Printf(TEXT("De reactie verschuift de speler hoogstens %.1f cm (gemeten %.2f)"), RealReactionMaxShift, PlayerShift), PlayerShift <= RealReactionMaxShift);

		return true;
	}

	namespace
	{
		// Zo ver (cm) binnen MaxCounterDistance staat de verre vijand bij de druk.
		constexpr double RealCounterEdgeMargin = 5.0;

		/** Waar de vijand staat bij de druk op counter. */
		enum class ERealCounterCase : uint8
		{
			/** Op zijn ring, schuin voor de speler: waar hij stond toen hij aankondigde. */
			OnRing,
			/** Vlak binnen MaxCounterDistance, in dezelfde richting. */
			AtMaxDistance,
			/** Op zijn ring, recht achter de rug van de speler: het gewone geval bij vijanden die rondcirkelen. */
			BehindPlayer
		};

		/** Eén echte counter tijdens de aankondiging. */
		void CheckRealCounter(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, ERealCounterCase Case)
		{
			FEnemyTestScene Fight;
			FEnemyTestEnemy Enemy;
			if (!Fight.Setup(Test, CharacterClassPath, EPlayerMontages::FromBlueprint) || !Fight.SpawnRealEnemy(Test, RealEnemyStart, Enemy))
			{
				return;
			}
			FCombatTestScene& Scene = Fight.Scene;
			URRCombatComponent* Combat = Scene.Combat;
			const TObjectPtr<UAnimMontage>* CounterMontage = FindCounterTestSetting<TObjectPtr<UAnimMontage>>(Test, *Combat, TEXT("CounterMontage"));
			const float* CounterDamage = FindCounterTestSetting<float>(Test, *Combat, TEXT("CounterDamage"));
			const float* MaxDistance = FindCounterTestSetting<float>(Test, *Combat, TEXT("MaxCounterDistance"));
			const float* StandOff = FindCounterTestSetting<float>(Test, *Combat, TEXT("CounterStandOffDistance"));
			const TCHAR* From = Case == ERealCounterCase::AtMaxDistance ? TEXT("Van ver") : (Case == ERealCounterCase::BehindPlayer ? TEXT("Achter de rug") : TEXT("Van op de ring"));
			if (!CounterMontage || !CounterDamage || !MaxDistance || !StandOff || !Test.TestNotNull(TEXT("De speler heeft een countermontage"), CounterMontage->Get())
				|| !Test.TestTrue(*FString::Printf(TEXT("%s: de vijand kondigt een aanval aan"), From), Fight.TickUntilState(Enemy, ERREnemyState::Telegraph)))
			{
				return;
			}
			// Een tweede aanval zou de meting storen.
			Enemy.SetAttackInterval(EnemyTestNever);
			Scene.TickSeconds(0.5f * Enemy.Tuning->TelegraphDuration);
			if (Case == ERealCounterCase::AtMaxDistance)
			{
				Fight.MovePlayerToDistance(Enemy, *MaxDistance - RealCounterEdgeMargin);
			}
			else if (Case == ERealCounterCase::BehindPlayer)
			{
				const FVector AwayFromEnemy = Scene.Player->GetActorLocation() - Enemy.Character->GetActorLocation();
				Scene.Player->SetActorRotation(FRotator(0.0, AwayFromEnemy.Rotation().Yaw, 0.0));
			}
			Test.TestTrue(*FString::Printf(TEXT("%s: bij de druk staat de waarschuwing er"), From), Enemy.IsWarningVisible());

			const FVector EnemyLocation = Enemy.Character->GetActorLocation();
			const double StartDistance = Fight.GetDistance(Enemy);
			const double StartAngle = RRCombatTargeting::ComputeHorizontalAngle(Scene.Player->GetActorLocation(), Scene.Player->GetActorForwardVector(), EnemyLocation);
			if (Case == ERealCounterCase::BehindPlayer)
			{
				Test.TestEqual(*FString::Printf(TEXT("%s: bij de druk staat de vijand recht achter de speler"), From), StartAngle, 180.0, 1.0);
			}
			if (!Test.TestTrue(*FString::Printf(TEXT("%s (%.0f cm): de counter start"), From, StartDistance), Combat->TryCounter()))
			{
				return;
			}
			Test.TestTrue(*FString::Printf(TEXT("%s: de echte countermontage speelt"), From), Scene.GetAnimInstance()->Montage_IsActive(*CounterMontage));
			Fight.TestTurnGivenUp(Test, From, Enemy);

			const double PressTime = Fight.GetNow();
			double AngleAtHitWindow = -1.0;
			double AngleAtHit = -1.0;
			double HitTime = -1.0;
			float HitPosition = -1.f;
			const bool bEnded = Scene.TickUntil([&] {
				const double Angle = RRCombatTargeting::ComputeHorizontalAngle(Scene.Player->GetActorLocation(), Scene.Player->GetActorForwardVector(), EnemyLocation);
				if (AngleAtHitWindow < 0.0 && Combat->IsHitWindowOpen())
				{
					AngleAtHitWindow = Angle;
				}
				if (HitTime < 0.0 && !Enemy.Events->Hits.IsEmpty())
				{
					AngleAtHit = Angle;
					HitTime = Fight.GetNow();
					HitPosition = Scene.GetAnimInstance()->Montage_GetPosition(*CounterMontage);
				}
				return Combat->GetCombatState() == ERRCombatState::Free; });
			const double EndDistance = FVector::Dist2D(Scene.Player->GetActorLocation(), EnemyLocation);
			Test.AddInfo(FString::Printf(TEXT("%s, %.0f cm en %.0f graden naast de kijkrichting: de treffer valt %.3f s na de druk (%.3f s in de montage). De capsule staat %.1f graden van de vijand als het raakvenster opent, en %.1f bij de treffer. De speler eindigt op %.1f cm van waar de vijand stond (CounterStandOffDistance %.0f), de vijand schoof %.1f cm."),
				From, StartDistance, StartAngle, HitTime - PressTime, HitPosition, AngleAtHitWindow, AngleAtHit, EndDistance, *StandOff, FVector::Dist2D(EnemyLocation, Enemy.Character->GetActorLocation())));
			Test.TestTrue(*FString::Printf(TEXT("%s: de counter loopt af"), From), bEnded);
			Test.TestEqual(*FString::Printf(TEXT("%s: de speler eindigt op CounterStandOffDistance"), From), EndDistance, static_cast<double>(*StandOff), WarpArrivalTolerance);

			// Lang genoeg voor de aangekondigde aanval, als die toch nog kwam.
			Scene.TickSeconds(1.5f);
			if (Test.TestEqual(*FString::Printf(TEXT("%s: de slag raakt de vijand één keer"), From), Enemy.Events->Hits.Num(), 1))
			{
				Test.TestTrue(*FString::Printf(TEXT("%s: de treffer komt van de speler"), From), Enemy.Events->Hits[0].Instigator.Get() == Scene.Player);
				Test.TestTrue(*FString::Printf(TEXT("%s: de treffer valt in een raakvenster van de countermontage (%.3f s)"), From, HitPosition),
					GetHitWindows(**CounterMontage).ContainsByPredicate([HitPosition](const FHitWindowTimes& Window) { return HitPosition >= Window.Start - FrameTime && HitPosition <= Window.End + FrameTime; }));
			}
			Test.TestEqual(*FString::Printf(TEXT("%s: de vijand verliest CounterDamage"), From), GetLostHealth(*Enemy.Character->GetHealthComponent()), *CounterDamage);
			Test.TestEqual(*FString::Printf(TEXT("%s: de aangekondigde aanval komt er nooit"), From), Enemy.States->CountEntered(ERREnemyState::Attack), 0);
			Test.TestEqual(*FString::Printf(TEXT("%s: de speler verliest niets"), From), GetLostHealth(*Fight.PlayerHealth), 0.f);
			Test.TestEqual(*FString::Printf(TEXT("%s: het token is terug"), From), Fight.Tokens->GetNumTokensHeld(), 0);
		}
	}

	bool RealCounterConnects(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		for (const ERealCounterCase Case : {ERealCounterCase::OnRing, ERealCounterCase::AtMaxDistance, ERealCounterCase::BehindPlayer})
		{
			CheckRealCounter(Test, CharacterClassPath, Case);
		}
		return true;
	}

	namespace
	{
		// Zoveel (cm) mag een vijand na de druk op counter nog verschuiven: hij stopt waar hij onderbroken wordt. Gemeten: 0,0.
		// De meting loopt tot het einde van de counter: krijgt CounteredMontage later root motion (achteruit wankelen), meet dan alleen
		// de eerste frames na de druk.
		constexpr double RealCounteredMaxShift = 0.5;

		/** De uitval van een echte vijand, in frames vanaf het begin van zijn toestand Attack. */
		struct FRealLunge
		{
			int32 HitWindowOpens = INDEX_NONE;
			int32 Hits = INDEX_NONE;
		};

		/** Speelt de aankondiging van een echte vijand uit, tot en met de frame waarin zijn aanval begint. */
		bool StartRealLunge(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, FEnemyTestScene& Fight, FEnemyTestEnemy& Enemy)
		{
			if (!Fight.Setup(Test, CharacterClassPath, EPlayerMontages::FromBlueprint) || !Fight.SpawnRealEnemy(Test, RealEnemyStart, Enemy)
				|| !Test.TestTrue(TEXT("De vijand valt aan"), Fight.TickUntilState(Enemy, ERREnemyState::Attack)))
			{
				return false;
			}
			// Een tweede aanval zou de meting storen.
			Enemy.SetAttackInterval(EnemyTestNever);
			return true;
		}

		/** Laat een echte vijand toeslaan zonder counter, en meet wanneer zijn raakvenster opent en zijn slag landt. */
		bool MeasureRealLunge(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, FRealLunge& Out)
		{
			FEnemyTestScene Fight;
			FEnemyTestEnemy Enemy;
			if (!StartRealLunge(Test, CharacterClassPath, Fight, Enemy))
			{
				return false;
			}
			for (int32 Frame = 1; Frame < MaxAttackFrames && Out.Hits == INDEX_NONE && Enemy.GetState() == ERREnemyState::Attack; ++Frame)
			{
				Fight.Scene.TestWorld.Tick(1, FrameTime);
				Out.HitWindowOpens = Out.HitWindowOpens == INDEX_NONE && Enemy.Combat->IsHitWindowOpen() ? Frame : Out.HitWindowOpens;
				Out.Hits = GetLostHealth(*Fight.PlayerHealth) > 0.f ? Frame : INDEX_NONE;
			}
			return Test.TestTrue(TEXT("Zonder counter opent zijn raakvenster eerst, en landt de slag pas later"), Out.HitWindowOpens != INDEX_NONE && Out.Hits > Out.HitWindowOpens + 1);
		}

		/** Een counter PressFrame frames na het begin van de aanval, als het raakvenster al open is en de slag nog niet geland. */
		void CheckRealCounterDuringLunge(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, const TCHAR* Moment, int32 PressFrame)
		{
			FEnemyTestScene Fight;
			FEnemyTestEnemy Enemy;
			if (!StartRealLunge(Test, CharacterClassPath, Fight, Enemy))
			{
				return;
			}
			FCombatTestScene& Scene = Fight.Scene;
			URRCombatComponent* Combat = Scene.Combat;
			const TObjectPtr<UAnimMontage>* CounterMontage = FindCounterTestSetting<TObjectPtr<UAnimMontage>>(Test, *Combat, TEXT("CounterMontage"));
			const float* CounterDamage = FindCounterTestSetting<float>(Test, *Combat, TEXT("CounterDamage"));
			const float* StandOff = FindCounterTestSetting<float>(Test, *Combat, TEXT("CounterStandOffDistance"));
			const UAnimInstance* EnemyAnim = Enemy.Character->GetMesh()->GetAnimInstance();
			const FRRAttackDefinition* Attack = FindPlayingAttack(*EnemyAnim, *Enemy.Combat->GetMoveset(), 0);
			if (!CounterMontage || !*CounterMontage || !CounterDamage || !StandOff || !Test.TestNotNull(TEXT("De vijand speelt zijn aanval"), Attack))
			{
				return;
			}
			const FVector LungeStart = Enemy.Character->GetActorLocation();
			Scene.TestWorld.Tick(PressFrame, FrameTime);
			Test.TestTrue(*FString::Printf(TEXT("%s: het raakvenster van de vijand is open en de slag nog niet geland"), Moment), Enemy.Combat->IsHitWindowOpen() && GetLostHealth(*Fight.PlayerHealth) == 0.f);
			Test.TestTrue(*FString::Printf(TEXT("%s: de waarschuwing staat er nog"), Moment), Enemy.IsWarningVisible());

			const float PressPosition = EnemyAnim->Montage_GetPosition(Attack->Montage);
			const FVector EnemyLocation = Enemy.Character->GetActorLocation();
			const double PressDistance = Fight.GetDistance(Enemy);
			if (!Test.TestTrue(*FString::Printf(TEXT("%s: de counter start"), Moment), Combat->TryCounter()))
			{
				return;
			}
			Test.TestFalse(*FString::Printf(TEXT("%s: de aanval van de vijand stopt"), Moment), EnemyAnim->Montage_IsActive(Attack->Montage));
			Test.TestEqual(*FString::Printf(TEXT("%s: de vijand is Staggered"), Moment), Enemy.GetState(), ERREnemyState::Staggered);
			Fight.TestTurnGivenUp(Test, Moment, Enemy);

			const double PressTime = Fight.GetNow();
			double HitTime = -1.0;
			float HitPosition = -1.f;
			const bool bEnded = Scene.TickUntil([&] {
				if (HitTime < 0.0 && !Enemy.Events->Hits.IsEmpty())
				{
					HitTime = Fight.GetNow();
					HitPosition = Scene.GetAnimInstance()->Montage_GetPosition(*CounterMontage);
				}
				return Combat->GetCombatState() == ERRCombatState::Free; });
			const double EndDistance = FVector::Dist2D(Scene.Player->GetActorLocation(), EnemyLocation);
			const double EnemyShift = FVector::Dist2D(EnemyLocation, Enemy.Character->GetActorLocation());
			Test.AddInfo(FString::Printf(TEXT("%s (%.3f s in zijn montage): de vijand is %.1f cm uitgevallen en staat op %.1f cm. De counter raakt %.3f s na de druk (%.3f s in de montage). Na de druk schuift de vijand nog %.1f cm. De speler eindigt op %.1f cm van waar de vijand bij de druk stond (CounterStandOffDistance %.0f), en op %.1f cm van waar hij nu staat."),
				Moment, PressPosition, FVector::Dist2D(LungeStart, EnemyLocation), PressDistance, HitTime - PressTime, HitPosition, EnemyShift, EndDistance, *StandOff, Fight.GetDistance(Enemy)));
			Test.TestTrue(*FString::Printf(TEXT("%s: de counter loopt af"), Moment), bEnded);
			Test.TestTrue(*FString::Printf(TEXT("%s: de vijand stopt waar hij gecounterd wordt (verschoven: %.1f cm)"), Moment, EnemyShift), EnemyShift <= RealCounteredMaxShift);
			Test.TestEqual(*FString::Printf(TEXT("%s: de speler eindigt op CounterStandOffDistance"), Moment), EndDistance, static_cast<double>(*StandOff), WarpArrivalTolerance);

			Scene.TickSeconds(1.5f);
			Test.TestEqual(*FString::Printf(TEXT("%s: de slag raakt de vijand één keer"), Moment), Enemy.Events->Hits.Num(), 1);
			Test.TestEqual(*FString::Printf(TEXT("%s: de vijand verliest CounterDamage"), Moment), GetLostHealth(*Enemy.Character->GetHealthComponent()), *CounterDamage);
			Test.TestEqual(*FString::Printf(TEXT("%s: de slag van de vijand landt nooit"), Moment), GetLostHealth(*Fight.PlayerHealth), 0.f);
			Test.TestEqual(*FString::Printf(TEXT("%s: zijn aanval liep niet gewoon af"), Moment), Enemy.States->CountEntered(ERREnemyState::Recover), 0);
			Test.TestEqual(*FString::Printf(TEXT("%s: het token is terug"), Moment), Fight.Tokens->GetNumTokensHeld(), 0);
		}
	}

	bool RealCounterDuringLunge(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		// Elke scène verloopt hetzelfde (vast zaadje, vaste framestap): de eerste uitval zegt wanneer de slag in de volgende zou landen.
		FRealLunge Lunge;
		if (!MeasureRealLunge(Test, CharacterClassPath, Lunge))
		{
			return false;
		}
		Test.AddInfo(FString::Printf(TEXT("Zonder counter opent het raakvenster %d frames na het begin van de aanval, en landt de slag na %d frames."), Lunge.HitWindowOpens, Lunge.Hits));
		CheckRealCounterDuringLunge(Test, CharacterClassPath, TEXT("Als het raakvenster opent"), Lunge.HitWindowOpens);
		CheckRealCounterDuringLunge(Test, CharacterClassPath, TEXT("Halverwege de uitval"), (Lunge.HitWindowOpens + Lunge.Hits) / 2);
		CheckRealCounterDuringLunge(Test, CharacterClassPath, TEXT("Een frame voor de treffer"), Lunge.Hits - 1);
		return true;
	}

	bool RealPlayerHitsCirclingEnemy(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FEnemyTestScene Fight;
		FEnemyTestEnemy Enemy;
		if (!Fight.Setup(Test, CharacterClassPath, EPlayerMontages::FromBlueprint) || !Fight.SpawnRealEnemy(Test, RealEnemyStart, Enemy))
		{
			return false;
		}
		// Hij mag niet zelf aanvallen: het gaat om een vijand die rondloopt.
		Enemy.SetAttackInterval(EnemyTestNever);
		FCombatTestScene& Scene = Fight.Scene;
		const URRMoveset* Moveset = Scene.Combat->GetMoveset();
		if (!Test.TestNotNull(TEXT("De speler heeft een moveset"), Moveset) || !Test.TestTrue(TEXT("De vijand komt op de ring"), Fight.TickUntilState(Enemy, ERREnemyState::Circle)))
		{
			return false;
		}
		Scene.TickSeconds(1.f);
		const double EnemySpeed = Enemy.Character->GetVelocity().Size2D();
		const double StartDistance = Fight.GetDistance(Enemy);
		Test.TestTrue(TEXT("Bij de druk cirkelt de vijand nog"), Enemy.GetState() == ERREnemyState::Circle && EnemySpeed > 50.0);

		const FVector EnemyLocation = Enemy.Character->GetActorLocation();
		if (!Test.TestTrue(TEXT("De eerste slag start"), Scene.Combat->RequestAttack()))
		{
			return false;
		}
		Test.TestTrue(TEXT("De vijand is het doelwit"), Scene.Combat->GetCurrentTarget() == Enemy.Character);
		Test.TestEqual(TEXT("Het is de eerste slag van de combo"), Scene.Combat->GetComboStep(), 0);
		const FRRAttackDefinition* Attack = FindPlayingAttack(*Scene.GetAnimInstance(), *Moveset, 0);
		if (!Test.TestNotNull(TEXT("De slag komt uit de moveset"), Attack))
		{
			return false;
		}

		const double PressTime = Fight.GetNow();
		double HitTime = -1.0;
		double EnemyShift = 0.0;
		const bool bEnded = Scene.TickUntil([&] {
			if (HitTime < 0.0)
			{
				EnemyShift = FVector::Dist2D(EnemyLocation, Enemy.Character->GetActorLocation());
				HitTime = Enemy.Events->Hits.IsEmpty() ? -1.0 : Fight.GetNow();
			}
			return Scene.Combat->GetCombatState() == ERRCombatState::Free; });
		Test.AddInfo(FString::Printf(TEXT("De vijand liep %.0f cm/s op %.0f cm. %s raakt %.3f s na de druk; de vijand liep tot dan nog %.1f cm uit."), EnemySpeed, StartDistance, *Attack->Montage->GetName(), HitTime - PressTime, EnemyShift));
		Test.TestTrue(TEXT("De slag loopt af"), bEnded);
		Test.TestTrue(*FString::Printf(TEXT("De vijand blijft staan zodra hij het doelwit is (uitgelopen: %.1f cm)"), EnemyShift), EnemyShift <= RealEnemyMaxDrift);
		Test.TestEqual(TEXT("De slag raakt de vijand één keer"), Enemy.Events->Hits.Num(), 1);
		Test.TestEqual(TEXT("De vijand verliest de schade van die aanval"), GetLostHealth(*Enemy.Character->GetHealthComponent()), Attack->Damage);

		return true;
	}

	namespace
	{
		// Speling (cm) op de verschuiving bij een nederlaag, voor afronding en de laatste framestap.
		constexpr double RealDefeatShiftTolerance = 1.0;

		/** De echte nederlaag van de speler voor een slag op kant Side, tot en met Revive. */
		void CheckRealDefeat(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, ERRHitDirection Side)
		{
			FHitScene Hit;
			if (!Hit.Setup(Test, CharacterClassPath, EPlayerMontages::FromBlueprint))
			{
				return;
			}
			FCombatTestScene& Scene = Hit.Scene;
			const FString SideName = GetHitSideName(Side);
			const TObjectPtr<UAnimMontage>* Found = Hit.Defeats->Find(Side);
			const UAnimMontage* Defeat = Found ? Found->Get() : nullptr;
			if (!Test.TestNotNull(*FString::Printf(TEXT("%s: de speler heeft een nederlaagmontage"), *SideName), Defeat))
			{
				return;
			}
			// De test zet hem zelf recht, lang nadat de montage haar einde bereikte.
			*Hit.RecoverDelay = 0.f;
			const float MaxHealth = Hit.Health->GetMaxHealth();
			const FVector Start = Scene.Player->GetActorLocation();
			const double RootTravel = GetRootTravel2D(*Defeat, 0.f, Defeat->GetPlayLength());

			Test.TestTrue(*FString::Printf(TEXT("%s: de laatste slag komt aan"), *SideName), Hit.HitPlayer(MaxHealth, GetStrikeDirectionToSide(Side)));
			const UAnimInstance* AnimInstance = Scene.GetAnimInstance();
			Test.TestTrue(*FString::Printf(TEXT("%s: de nederlaag voor die kant speelt"), *SideName), AnimInstance->Montage_IsActive(Defeat));
			double FarthestShift = 0.0;
			const int32 Frames = FMath::CeilToInt((Defeat->GetPlayLength() + 1.f) / FrameTime);
			for (int32 Frame = 0; Frame < Frames; ++Frame)
			{
				Scene.TestWorld.Tick(1, FrameTime);
				FarthestShift = FMath::Max(FarthestShift, FVector::Dist2D(Start, Scene.Player->GetActorLocation()));
			}
			const double Shift = FVector::Dist2D(Start, Scene.Player->GetActorLocation());
			const FAnimMontageInstance* Instance = AnimInstance->GetActiveInstanceForMontage(Defeat);
			Test.AddInfo(FString::Printf(TEXT("%s, %s (%.2f s): de speler verschuift %.1f cm, onderweg hoogstens %.1f cm; de root motion van de montage is %.1f cm. Een seconde na het einde weegt de montage %.2f."), *SideName, *Defeat->GetName(),
				Defeat->GetPlayLength(), Shift, FarthestShift, RootTravel, Instance ? Instance->GetWeight() : 0.f));

			Test.TestEqual(*FString::Printf(TEXT("%s: de speler blijft Defeated"), *SideName), Hit.GetState(), ERRCombatState::Defeated);
			Test.TestTrue(*FString::Printf(TEXT("%s: hij blijft in zijn laatste houding, op vol gewicht"), *SideName),
				Instance && Instance->GetPosition() >= Defeat->GetPlayLength() - 0.05f && Instance->GetWeight() > 0.99f);
			Test.TestTrue(*FString::Printf(TEXT("%s: hij verschuift hoogstens zo ver als de root motion van de montage (%.1f van %.1f cm)"), *SideName, Shift, RootTravel), Shift <= RootTravel + RealDefeatShiftTolerance);
			Test.TestTrue(*FString::Printf(TEXT("%s: de val verplaatst hem echt"), *SideName), Shift > 0.5 * RootTravel);

			Scene.Combat->Revive();
			Test.TestEqual(*FString::Printf(TEXT("%s: na Revive is hij Free"), *SideName), Hit.GetState(), ERRCombatState::Free);
			Test.TestEqual(*FString::Printf(TEXT("%s: na Revive zijn zijn levenspunten vol"), *SideName), Hit.Health->GetHealth(), MaxHealth);
			Test.TestFalse(*FString::Printf(TEXT("%s: na Revive stopt de nederlaagmontage"), *SideName), AnimInstance->Montage_IsActive(Defeat));
		}
	}

	bool RealDefeatMovesAndRecovers(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		for (const ERRHitDirection Side : RealDefeatSides)
		{
			CheckRealDefeat(Test, CharacterClassPath, Side);
		}
		return true;
	}

	namespace
	{
		/** Een doelwissel naar een pop onder Angle graden, en hoeveel graden daarvan nog over mogen zijn als het eerste raakvenster opent. */
		struct FEarlyTurnCase
		{
			double Angle;
			double MaxRemaining;
		};

		// fase2_assets.py mikt op 1 procent rest (EARLY_TURN_REMAINING), maar begrenst ook de draaisnelheid; door die grens blijft er in werkelijkheid
		// 0,7 tot 2,8 procent van de hoek over. Gemeten op 90 en 180 graden: opener 0,6 en 1,7, Kimodo-stoot 0,7 en 2,1, slag 3 0,7 en 5,0 graden.
		// Slag 3 heeft de kortste aanloop en bepaalt de grens op 180 graden.
		constexpr FEarlyTurnCase EarlyTurnCases[] = {{90.0, 3.0}, {180.0, 7.0}};
		// Zonder vroeg draaien staat de capsule op dat moment minstens zoveel keer de grens van het doelwit.
		constexpr double EarlyTurnLateFactor = 4.0;
		// Speling op WarpMaxRotationRate voor de framestap: de capsule draait per frame, de grens telt per seconde.
		constexpr double EarlyTurnRateMargin = 1.02;

		struct FEarlyTurnResult
		{
			FString AttackName;
			float HitWindowStart = 0.f;
			double AngleAtHitWindow = -1.0;
			double AngleAtHit = -1.0;
			double MaxTurnSpeed = 0.0;
			double MaxTurnRate = 0.0;
			int32 Hits = 0;
			float DamageTaken = 0.f;
			float AttackDamage = 0.f;
		};

		/**
		 * Speelt de echte combo op een pop voor het personage tot stap Step, en stuurt die slag met de stick naar een tweede pop onder Angle graden
		 * van de kijkrichting van dat moment. AttackIndex kiest de aanval van de stap; de pop staat zo ver dat de stap die aanval kiest. Zonder
		 * bTurnEarly speelt de stap een kopie die over het hele warp-venster draait, zoals voor fase 4.
		 */
		bool PlayStrikeOnSwitchedTarget(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, int32 Step, int32 AttackIndex, double Angle, bool bTurnEarly, FEarlyTurnResult& Out)
		{
			FCombatTestScene Scene;
			if (!Scene.Setup(Test, CharacterClassPath))
			{
				return false;
			}
			URRCombatComponent* Combat = Scene.Combat;
			const FName WarpTargetName = Combat->GetAttackWarpTargetName();
			const URRMoveset* Moveset = Combat->GetMoveset();
			if (!Test.TestTrue(TEXT("De moveset heeft de gevraagde aanval"), Moveset && GetStraightAttacks(*Moveset, Step).IsValidIndex(AttackIndex)))
			{
				return false;
			}
			if (!bTurnEarly)
			{
				URRMoveset* Late = CopyMoveset(Scene, *Moveset);
				for (FRRAttackDefinition& Attack : Late->ComboSteps[Step].Attacks)
				{
					UAnimMontage* Copy = CopyMontage(Scene, *Attack.Montage);
					Attack.Montage = Copy;
					if (!Test.TestTrue(TEXT("Een kopie die over het hele venster draait, is te maken"), SetWarpTurn(*Copy, WarpTargetName, EMotionWarpRotationMethod::Slerp, 1.f, 0.f)))
					{
						return false;
					}
				}
				Combat->SetMoveset(Late);
				Moveset = Late;
			}
			const FRRAttackDefinition& Wanted = *GetStraightAttacks(*Moveset, Step)[AttackIndex];
			const URootMotionModifier_Warp* Warp = FindWarpModifier(*Wanted.Montage, WarpTargetName);
			const TArray<FHitWindowTimes> HitWindows = GetHitWindows(*Wanted.Montage);
			if (!Test.TestNotNull(TEXT("De aanval heeft een warp-venster"), Warp) || !Test.TestFalse(TEXT("De aanval heeft een raakvenster"), HitWindows.IsEmpty()))
			{
				return false;
			}
			Out.AttackName = Wanted.Montage->GetName();
			Out.AttackDamage = Wanted.Damage;
			Out.MaxTurnRate = Warp->WarpMaxRotationRate;
			Out.HitWindowStart = HitWindows[0].Start;
			for (const FHitWindowTimes& Window : HitWindows)
			{
				Out.HitWindowStart = FMath::Min(Out.HitWindowStart, Window.Start);
			}

			// De slagen ervoor, op een pop recht voor het personage.
			ARRTrainingDummy* FrontDummy = Scene.SpawnTrainingDummyAt(Test, FVector2D(150.0, 0.0), 180.0);
			if (!FrontDummy)
			{
				return false;
			}
			PrepareRealDummy(Scene, *FrontDummy, 100.f);
			for (int32 Previous = 0; Previous < Step; ++Previous)
			{
				if (!Test.TestTrue(TEXT("De slag ervoor start"), Combat->RequestAttack()) || !Test.TestEqual(TEXT("De combo loopt door"), Combat->GetComboStep(), Previous)
					|| !Test.TestTrue(TEXT("Het combovenster opent"), Scene.TickUntil([Combat] { return Combat->IsComboWindowOpen(); })))
				{
					return false;
				}
			}

			// De doelwissel, zodra het kan.
			const double TargetYaw = Scene.Player->GetActorRotation().Yaw + Angle;
			const FVector Toward = FRotator(0.0, TargetYaw, 0.0).Vector();
			const double Distance = Wanted.Conditions.MinTargetDistance > 0.f ? Wanted.Conditions.MinTargetDistance + 100.0 : TurnTargetDistance;
			const FVector Location = Scene.Player->GetActorLocation() + Toward * Distance;
			ARRTrainingDummy* Dummy = Scene.SpawnTrainingDummyAt(Test, FVector2D(Location.X, Location.Y), TargetYaw + 180.0);
			if (!Dummy)
			{
				return false;
			}
			const URRHealthTestListener* Events = PrepareRealDummy(Scene, *Dummy, Wanted.Damage);
			PushStick(Scene, Toward);
			const UAnimInstance* AnimInstance = Scene.GetAnimInstance();
			if (!Test.TestTrue(TEXT("De slag op de tweede pop start"), Combat->RequestAttack()) || !Test.TestEqual(TEXT("Het is de volgende stap"), Combat->GetComboStep(), Step)
				|| !Test.TestTrue(TEXT("De tweede pop is het doelwit"), Combat->GetCurrentTarget() == Dummy)
				|| !Test.TestTrue(*FString::Printf(TEXT("De stap kiest %s"), *Out.AttackName), FindPlayingAttack(*AnimInstance, *Moveset, Step) == &Wanted))
			{
				return false;
			}

			double PreviousYaw = Scene.Player->GetActorRotation().Yaw;
			for (int32 Frame = 0; Frame < MaxAttackFrames && Combat->GetCombatState() == ERRCombatState::Attacking; ++Frame)
			{
				Scene.TestWorld.Tick(1, FrameTime);
				const double Yaw = Scene.Player->GetActorRotation().Yaw;
				Out.MaxTurnSpeed = FMath::Max(Out.MaxTurnSpeed, FMath::Abs(FRotator::NormalizeAxis(Yaw - PreviousYaw)) / FrameTime);
				PreviousYaw = Yaw;
				const double AngleToDummy = RRCombatTargeting::ComputeHorizontalAngle(Scene.Player->GetActorLocation(), Scene.Player->GetActorForwardVector(), Dummy->GetCombatTargetLocation());
				if (Out.AngleAtHitWindow < 0.0 && AnimInstance->Montage_GetPosition(Wanted.Montage) >= Out.HitWindowStart)
				{
					Out.AngleAtHitWindow = AngleToDummy;
				}
				if (Out.AngleAtHit < 0.0 && Events->ChangedCount > 0)
				{
					Out.AngleAtHit = AngleToDummy;
				}
			}
			Out.Hits = Events->ChangedCount;
			Out.DamageTaken = GetDamageTaken(*Dummy);
			return Test.TestTrue(TEXT("De slag speelt tot zijn eerste raakvenster"), Out.AngleAtHitWindow >= 0.0);
		}
	}

	bool RealEarlyTurnOnTargetSwitch(FAutomationTestBase& Test, const TCHAR* CharacterClassPath)
	{
		FCombatTestScene Probe;
		if (!Probe.Setup(Test, CharacterClassPath))
		{
			return false;
		}
		const URRMoveset* Moveset = Probe.Combat->GetMoveset();
		if (!Test.TestTrue(TEXT("Het personage heeft een moveset met vervolgslagen"), Moveset && Moveset->GetNumSteps() > 1))
		{
			return false;
		}

		for (int32 Step = 1; Step < Moveset->GetNumSteps(); ++Step)
		{
			const int32 NumStraightAttacks = GetStraightAttacks(*Moveset, Step).Num();
			int32 NumMeasured = 0;
			for (int32 AttackIndex = 0; AttackIndex < NumStraightAttacks; ++AttackIndex)
			{
				for (const auto& [Angle, MaxRemaining] : EarlyTurnCases)
				{
					FEarlyTurnResult Early;
					FEarlyTurnResult Late;
					if (!PlayStrikeOnSwitchedTarget(Test, CharacterClassPath, Step, AttackIndex, Angle, true, Early) || !PlayStrikeOnSwitchedTarget(Test, CharacterClassPath, Step, AttackIndex, Angle, false, Late))
					{
						continue;
					}
					++NumMeasured;
					const FString Label = FString::Printf(TEXT("Slag %d, %s, pop op %.0f graden"), Step + 1, *Early.AttackName, Angle);
					Test.AddInfo(FString::Printf(TEXT("%s: als het raakvenster opent (%.3f s), staat de capsule %.1f graden van het doelwit, zonder vroeg draaien %.1f; bij de treffer %.1f, zonder %.1f. Snelste frame %.0f graden/s (grens %.0f), zonder %.0f. Treffers %d, zonder %d."),
						*Label, Early.HitWindowStart, Early.AngleAtHitWindow, Late.AngleAtHitWindow, Early.AngleAtHit, Late.AngleAtHit, Early.MaxTurnSpeed, Early.MaxTurnRate, Late.MaxTurnSpeed, Early.Hits, Late.Hits));
					Test.TestTrue(*FString::Printf(TEXT("%s: de draai is klaar voor de slag, op hoogstens %.1f graden (gemeten %.1f)"), *Label, MaxRemaining, Early.AngleAtHitWindow), Early.AngleAtHitWindow <= MaxRemaining);
					Test.TestTrue(*FString::Printf(TEXT("%s: zonder vroeg draaien staat de capsule dan duidelijk verder (%.1f tegen %.1f graden)"), *Label, Late.AngleAtHitWindow, Early.AngleAtHitWindow),
						Late.AngleAtHitWindow > EarlyTurnLateFactor * MaxRemaining);
					Test.TestTrue(*FString::Printf(TEXT("%s: de draai blijft onder WarpMaxRotationRate (%.0f van %.0f graden/s)"), *Label, Early.MaxTurnSpeed, Early.MaxTurnRate), Early.MaxTurnSpeed <= EarlyTurnRateMargin * Early.MaxTurnRate);
					Test.TestEqual(*FString::Printf(TEXT("%s: de slag raakt de pop één keer"), *Label), Early.Hits, 1);
					Test.TestEqual(*FString::Printf(TEXT("%s: met de schade van die aanval"), *Label), Early.DamageTaken, Early.AttackDamage, 0.01f);
				}
			}
			// Zonder rechte slag zou deze stap slagen zonder dat er iets gemeten is. Krijgt een vervolgstap ooit alleen draai-aanvallen, dan horen
			// die hier hun eigen meting te krijgen: RealTurnAttackPerSector speelt alleen stap 0.
			Test.TestTrue(*FString::Printf(TEXT("Slag %d heeft minstens een rechte slag om te meten"), Step + 1), NumStraightAttacks > 0);
			Test.TestEqual(*FString::Printf(TEXT("Slag %d: elke rechte slag is op elke hoek gemeten"), Step + 1), NumMeasured, NumStraightAttacks * static_cast<int32>(UE_ARRAY_COUNT(EarlyTurnCases)));
		}
		return true;
	}
}

#endif // WITH_DEV_AUTOMATION_TESTS
