#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Animation/RRLocomotionAnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Character/RRPlayerCharacter.h"
#include "Combat/RRCombatComponent.h"
#include "Combat/RRCombatTestScene.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "PoseSearch/PoseSearchDatabase.h"
#include "PoseSearch/PoseSearchDerivedData.h"
#include "PoseSearch/PoseSearchSchema.h"

using namespace RRCombatTest;

namespace RRLocomotionTest
{
	constexpr EAutomationTestFlags TestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	const TCHAR* const LocomotionSetPath = TEXT("/Game/GASP/MotionMatching/DA_RR_LocomotionSet.DA_RR_LocomotionSet");
	const TCHAR* const SkeletonPath = TEXT("/Game/Characters/Mannequins/Meshes/SK_Mannequin.SK_Mannequin");

	const URRLocomotionSet* LoadSet(FAutomationTestBase& Test)
	{
		const URRLocomotionSet* Set = LoadObject<URRLocomotionSet>(nullptr, LocomotionSetPath);
		Test.TestNotNull(TEXT("DA_RR_LocomotionSet laadt"), Set);
		return Set;
	}

	/** Bouwt de zoekindex van elke database van de set en wacht erop; zonder index vindt Motion Matching niets. */
	bool BuildIndexes(FAutomationTestBase& Test, const URRLocomotionSet& Set)
	{
		using namespace UE::PoseSearch;
		bool bAllBuilt = true;
		for (const ERRLocomotionState State : TEnumRange<ERRLocomotionState>())
		{
			const UPoseSearchDatabase* Database = Set.GetDatabase(State);
			const EAsyncBuildIndexResult Result = Database
				? FAsyncPoseSearchDatabasesManagement::RequestAsyncBuildIndex(Database, ERequestAsyncBuildFlag::ContinueRequest | ERequestAsyncBuildFlag::WaitForCompletion)
				: EAsyncBuildIndexResult::Failed;
			bAllBuilt &= Test.TestEqual(FString::Printf(TEXT("De zoekindex van %s is gebouwd"), *GetNameSafe(Database)), static_cast<int32>(Result), static_cast<int32>(EAsyncBuildIndexResult::Success));
		}
		return bAllBuilt;
	}

	URRLocomotionAnimInstance* GetLocomotion(const FCombatTestScene& Scene)
	{
		return Cast<URRLocomotionAnimInstance>(Scene.GetAnimInstance());
	}

	/**
	 * Meet hoe ver een voet over de grond schuift terwijl hij staat. Of een voet staat, zegt de animatie zelf: haar
	 * contactcurve (contact_l, contact_r), die de AnimGraph omzet naar een snelheid; onder 1 staat de voet, zoals Foot
	 * Placement het ook leest. Eerst alle frames opnemen, dan analyseren: een contact is een reeks van minstens 4 frames
	 * waarin de voet staat; het glijden is de horizontale afstand van de bal van de voet tussen het eerste en het laatste
	 * frame van dat contact.
	 */
	struct FFootSlide
	{
		FName Bone;
		FName ContactCurve;
		TArray<FVector> Samples;
		TArray<bool> Planted;
		TArray<double> Slides;

		void Sample(const USkeletalMeshComponent& Mesh, const UAnimInstance& Anim)
		{
			Samples.Add(Mesh.GetBoneLocation(Bone));
			Planted.Add(Anim.GetCurveValue(ContactCurve) < 1.f);
		}

		/** Analyseert de frames [First, Last). */
		void Analyze(int32 First, int32 Last, FString& Report)
		{
			double MinZ = TNumericLimits<double>::Max();
			double MaxZ = -TNumericLimits<double>::Max();
			for (int32 Index = First; Index < Last; ++Index)
			{
				MinZ = FMath::Min(MinZ, Samples[Index].Z);
				MaxZ = FMath::Max(MaxZ, Samples[Index].Z);
			}
			Report += FString::Printf(TEXT(" %s %.1f-%.1f cm"), *Bone.ToString(), MinZ, MaxZ);
			int32 Start = INDEX_NONE;
			for (int32 Index = First; Index <= Last; ++Index)
			{
				const bool bContact = Index < Last && Planted[Index];
				if (bContact && Start == INDEX_NONE)
				{
					Start = Index;
				}
				else if (!bContact && Start != INDEX_NONE)
				{
					// Een contact van minder dan 4 frames is een voet die de grond schampt, geen stap.
					if (Index - Start >= 4)
					{
						Slides.Add(FVector::Dist2D(Samples[Start], Samples[Index - 1]));
						Report += FString::Printf(TEXT(" [%d+%d %.1f]"), Start, Index - Start, Slides.Last());
					}
					Start = INDEX_NONE;
				}
			}
			Report += TEXT(";");
		}

		double Max() const
		{
			double M = 0.0;
			for (double S : Slides)
			{
				M = FMath::Max(M, S);
			}
			return M;
		}
		double Mean() const
		{
			double T = 0.0;
			for (double S : Slides)
			{
				T += S;
			}
			return Slides.Num() ? T / Slides.Num() : 0.0;
		}
	};
}

using namespace RRLocomotionTest;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRLocomotionSelectStateTest, "RobotRoguelite.Animation.Locomotion.SelectState", RRLocomotionTest::TestFlags)
bool FRRLocomotionSelectStateTest::RunTest(const FString& Parameters)
{
	URRLocomotionSet* Set = NewObject<URRLocomotionSet>();
	FRRLocomotionInput Input;
	TestTrue(TEXT("Stil zonder input: Idle"), Set->SelectState(Input) == ERRLocomotionState::Idle);

	Input.bHasAcceleration = true;
	Input.GroundSpeed = 0.f;
	TestTrue(TEXT("Input vanuit stilstand: Moving (de starts)"), Set->SelectState(Input) == ERRLocomotionState::Moving);

	Input.bHasAcceleration = false;
	Input.GroundSpeed = 300.f;
	TestTrue(TEXT("Snelheid zonder input: Stopping"), Set->SelectState(Input) == ERRLocomotionState::Stopping);
	Input.GroundSpeed = Set->StopSpeedThreshold;
	TestTrue(TEXT("Op de stopdrempel: Idle"), Set->SelectState(Input) == ERRLocomotionState::Idle);

	Input.bIsFalling = true;
	Input.bHasAcceleration = true;
	TestTrue(TEXT("In de lucht wint van alles: InAir"), Set->SelectState(Input) == ERRLocomotionState::InAir);

	Input.bIsFalling = false;
	Input.TimeSinceLanded = 0.1f;
	Input.LandingVerticalSpeed = -400.f;
	TestTrue(TEXT("Net geland, traag: LandLight"), Set->SelectState(Input) == ERRLocomotionState::LandLight);
	Input.LandingVerticalSpeed = -Set->HeavyLandingSpeed;
	TestTrue(TEXT("Net geland, snel: LandHeavy"), Set->SelectState(Input) == ERRLocomotionState::LandHeavy);
	Input.TimeSinceLanded = Set->LandingDuration;
	TestTrue(TEXT("Na de landing: terug naar Moving"), Set->SelectState(Input) == ERRLocomotionState::Moving);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRLocomotionSetCompleteTest, "RobotRoguelite.Animation.Locomotion.SetIsComplete", RRLocomotionTest::TestFlags)
bool FRRLocomotionSetCompleteTest::RunTest(const FString& Parameters)
{
	const URRLocomotionSet* Set = LoadSet(*this);
	const USkeleton* Skeleton = LoadObject<USkeleton>(nullptr, SkeletonPath);
	if (!Set || !TestNotNull(TEXT("SK_Mannequin laadt"), Skeleton))
	{
		return false;
	}
	for (const ERRLocomotionState State : TEnumRange<ERRLocomotionState>())
	{
		const UPoseSearchDatabase* Database = Set->GetDatabase(State);
		const FString Name = UEnum::GetValueAsString(State);
		if (!TestNotNull(FString::Printf(TEXT("%s heeft een database"), *Name), Database))
		{
			continue;
		}
		TestTrue(FString::Printf(TEXT("%s heeft animaties"), *Name), Database->GetNumAnimationAssets() > 0);
		const UPoseSearchSchema* Schema = Database->Schema;
		TestTrue(FString::Printf(TEXT("Het schema van %s zoekt op SK_Mannequin"), *Name),
			Schema && Schema->GetRoledSkeletons().Num() == 1 && Schema->GetRoledSkeletons()[0].Skeleton == Skeleton);
		for (int32 Index = 0; Index < Database->GetNumAnimationAssets(); ++Index)
		{
			const UAnimSequenceBase* Sequence = Cast<UAnimSequenceBase>(Database->GetAnimationAsset(Index));
			if (!Sequence || Sequence->GetSkeleton() != Skeleton || !Sequence->GetPathName().StartsWith(TEXT("/Game/GASP/")))
			{
				AddError(FString::Printf(TEXT("%s: animatie %d staat niet geretarget in /Game/GASP (%s)"), *Name, Index, *GetPathNameSafe(Sequence)));
			}
		}
	}

	// De speler speelt de Animation Blueprint met Motion Matching, met deze set.
	UClass* PlayerClass = LoadClass<ARRPlayerCharacter>(nullptr, PlayerCharacterClassPath);
	const ARRPlayerCharacter* Player = PlayerClass ? PlayerClass->GetDefaultObject<ARRPlayerCharacter>() : nullptr;
	UClass* AnimClass = Player ? Player->GetMesh()->GetAnimClass() : nullptr;
	const URRLocomotionAnimInstance* AnimDefaults = AnimClass ? Cast<URRLocomotionAnimInstance>(AnimClass->GetDefaultObject()) : nullptr;
	if (TestNotNull(TEXT("De speler speelt een Animation Blueprint op URRLocomotionAnimInstance"), AnimDefaults))
	{
		TestTrue(TEXT("Met DA_RR_LocomotionSet"), AnimDefaults->LocomotionSet.Get() == Set);
	}
	// De capsule beweegt zoals in GASP (rennen), anders passen de animaties niet bij de snelheid en glijden de voeten.
	if (const UCharacterMovementComponent* Movement = Player ? Player->GetCharacterMovement() : nullptr)
	{
		TestEqual(TEXT("MaxWalkSpeed zoals GASP"), Movement->MaxWalkSpeed, 500.f);
		TestEqual(TEXT("MaxAcceleration zoals GASP"), Movement->MaxAcceleration, 800.f);
		TestEqual(TEXT("GroundFriction zoals GASP"), Movement->GroundFriction, 5.f);
		TestEqual(TEXT("BrakingDecelerationWalking zoals GASP zonder input"), Movement->BrakingDecelerationWalking, 2000.f);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRLocomotionWalkStopTurnTest, "RobotRoguelite.Animation.Locomotion.WalkStopTurn", RRLocomotionTest::TestFlags)
bool FRRLocomotionWalkStopTurnTest::RunTest(const FString& Parameters)
{
	const URRLocomotionSet* Set = LoadSet(*this);
	if (!Set || !BuildIndexes(*this, *Set))
	{
		return false;
	}
	FCombatTestScene Scene;
	if (!Scene.Setup(*this))
	{
		return false;
	}
	URRLocomotionAnimInstance* Locomotion = GetLocomotion(Scene);
	if (!TestNotNull(TEXT("De speler speelt URRLocomotionAnimInstance"), Locomotion))
	{
		return false;
	}
	USkeletalMeshComponent& Mesh = *Scene.Player->GetMesh();
	// Zonder beeld ververst de mesh zijn botten niet (AlwaysTickPose); de meting heeft ze elke frame nodig.
	Mesh.VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	const UCharacterMovementComponent& Movement = *Scene.Player->GetCharacterMovement();

	// Stilstaan: de toestand is Idle.
	Scene.TestWorld.Tick(60, FrameTime);
	TestTrue(TEXT("Stilstaand: Idle"), Locomotion->State == ERRLocomotionState::Idle);
	TestTrue(TEXT("Stilstaand zoekt Motion Matching in de idle-database"), Locomotion->CurrentDatabase.Get() == Set->Idle.Get());
	FFootSlide Feet[] = {{TEXT("ball_l"), TEXT("contact_l")}, {TEXT("ball_r"), TEXT("contact_r")}};
	const FVector PelvisAtRest = Mesh.GetBoneLocation(TEXT("pelvis"));
	TestTrue(TEXT("In rust staat het personage rechtop (bekken minstens 80 cm boven de vloer)"), PelvisAtRest.Z > 80.0);

	auto Run = [&](const FVector& Direction, int32 Frames, ERRLocomotionState* SeenState = nullptr) {
		double MaxPelvisStep = 0.0;
		FVector LastPelvis = Mesh.GetBoneLocation(TEXT("pelvis")) - Scene.Player->GetActorLocation();
		for (int32 Frame = 0; Frame < Frames; ++Frame)
		{
			if (!Direction.IsNearlyZero())
			{
				Scene.Player->AddMovementInput(Direction, 1.f);
			}
			Scene.TestWorld.Tick(1, FrameTime);
			for (FFootSlide& Foot : Feet)
			{
				Foot.Sample(Mesh, *Locomotion);
			}
			const FVector Pelvis = Mesh.GetBoneLocation(TEXT("pelvis")) - Scene.Player->GetActorLocation();
			MaxPelvisStep = FMath::Max(MaxPelvisStep, FVector::Dist(Pelvis, LastPelvis));
			LastPelvis = Pelvis;
		}
		return MaxPelvisStep;
	};

	// Lopen: na de start in de Moving-database, op volle snelheid.
	const double StartStep = Run(FVector::ForwardVector, 120);
	TestTrue(TEXT("Met input: Moving"), Locomotion->State == ERRLocomotionState::Moving);
	TestTrue(TEXT("Met input zoekt Motion Matching in de Moving-database"), Locomotion->CurrentDatabase.Get() == Set->Moving.Get());
	TestTrue(TEXT("Het personage rent (meer dan 400 cm/s)"), Movement.Velocity.Size2D() > 400.0);

	const int32 RunEnd = Feet[0].Samples.Num();
	// Keren: de input draait om, het personage maakt een pivot.
	const double PivotStep = Run(-FVector::ForwardVector, 90);
	TestTrue(TEXT("Na de pivot rent het personage de andere kant op"), Movement.Velocity.X < -300.0);

	// Stoppen: zonder input naar Stopping en dan Idle.
	bool bSawStopping = false;
	double StopStep = 0.0;
	for (int32 Frame = 0; Frame < 120; ++Frame)
	{
		StopStep = FMath::Max(StopStep, Run(FVector::ZeroVector, 1));
		bSawStopping |= Locomotion->State == ERRLocomotionState::Stopping;
	}
	FString Heights;
	for (FFootSlide& Foot : Feet)
	{
		Foot.Analyze(0, RunEnd, Heights);
		Foot.Analyze(RunEnd, Foot.Samples.Num(), Heights);
	}
	AddInfo(FString::Printf(TEXT("Hoogte van de bal (start en rennen; keren en stoppen):%s"), *Heights));
	TestTrue(TEXT("Zonder input: eerst Stopping"), bSawStopping);
	TestTrue(TEXT("Daarna weer Idle"), Locomotion->State == ERRLocomotionState::Idle);
	TestTrue(TEXT("Het personage staat stil"), Movement.Velocity.Size2D() < 1.0);

	const double MaxSlide = FMath::Max(Feet[0].Max(), Feet[1].Max());
	const double MeanSlide = (Feet[0].Mean() + Feet[1].Mean()) / 2.0;
	AddInfo(FString::Printf(TEXT("Voetcontacten: %d links, %d rechts. Glijden per contact: gemiddeld %.1f cm, hoogstens %.1f cm."),
		Feet[0].Slides.Num(), Feet[1].Slides.Num(), MeanSlide, MaxSlide));
	AddInfo(FString::Printf(TEXT("Grootste sprong van het bekken in één frame: start %.1f, pivot %.1f, stop %.1f cm."), StartStep, PivotStep, StopStep));
	TestTrue(TEXT("De voeten zetten stappen"), Feet[0].Slides.Num() >= 3 && Feet[1].Slides.Num() >= 3);
	// De voet-IK mag de voeten niet tegen de vloer houden (de Control Rig van ABP_Unarmed deed dat): bij het rennen komt
	// de bal van elke voet hoog van de grond.
	for (const FFootSlide& Foot : Feet)
	{
		double Highest = 0.0;
		for (int32 Index = 0; Index < RunEnd; ++Index)
		{
			Highest = FMath::Max(Highest, Foot.Samples[Index].Z);
		}
		TestTrue(FString::Printf(TEXT("Bij het rennen tilt %s op (hoogste stand %.1f cm, meer dan 30 cm)"), *Foot.Bone.ToString(), Highest), Highest > 30.0);
	}
	TestTrue(TEXT("Gemiddeld glijdt een voet minder dan 3 cm per contact"), MeanSlide < 3.0);
	// Gemeten op 18 dec 2026: alle contacten 0,0 cm, behalve één kort contact (4 frames) midden in de pivot, 15,5 cm. De
	// grens laat die pivot toe en vangt een terugval naar het glijden van zonder Foot Placement (93 cm in de pivot).
	TestTrue(TEXT("Geen voet glijdt meer dan 20 cm in één contact"), MaxSlide < 20.0);
	// Bij 500 cm/s legt het personage 8,3 cm per frame af; een knip in de pose is een sprong daarboven.
	TestTrue(TEXT("Geen knip in de pose (bekken minder dan 6 cm per frame ten opzichte van het personage)"), FMath::Max3(StartStep, PivotStep, StopStep) < 6.0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRLocomotionAttackFromRunTest, "RobotRoguelite.Animation.Locomotion.AttackFromRun", RRLocomotionTest::TestFlags)
bool FRRLocomotionAttackFromRunTest::RunTest(const FString& Parameters)
{
	const URRLocomotionSet* Set = LoadSet(*this);
	if (!Set || !BuildIndexes(*this, *Set))
	{
		return false;
	}
	FCombatTestScene Scene;
	if (!Scene.Setup(*this))
	{
		return false;
	}
	URRLocomotionAnimInstance* Locomotion = GetLocomotion(Scene);
	if (!TestNotNull(TEXT("De speler speelt URRLocomotionAnimInstance"), Locomotion))
	{
		return false;
	}
	USkeletalMeshComponent& Mesh = *Scene.Player->GetMesh();
	// Zonder beeld ververst de mesh zijn botten niet (AlwaysTickPose); de meting heeft ze elke frame nodig.
	Mesh.VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	double MaxPelvisStep = 0.0;
	FVector LastPelvis = Mesh.GetBoneLocation(TEXT("pelvis")) - Scene.Player->GetActorLocation();
	auto Step = [&](bool bInput) {
		if (bInput)
		{
			Scene.Player->AddMovementInput(FVector::ForwardVector, 1.f);
		}
		Scene.TestWorld.Tick(1, FrameTime);
		const FVector Pelvis = Mesh.GetBoneLocation(TEXT("pelvis")) - Scene.Player->GetActorLocation();
		MaxPelvisStep = FMath::Max(MaxPelvisStep, FVector::Dist(Pelvis, LastPelvis));
		LastPelvis = Pelvis;
	};

	for (int32 Frame = 0; Frame < 60; ++Frame)
	{
		Step(true);
	}
	TestTrue(TEXT("Voor de aanval: Moving"), Locomotion->State == ERRLocomotionState::Moving);

	// Een aanval zonder doelwit, uit het lopen: de montage speelt in de DefaultSlot boven Motion Matching.
	Scene.Player->DoAttack();
	Step(false);
	const UAnimMontage* Montage = Locomotion->GetCurrentActiveMontage();
	TestNotNull(TEXT("De aanval speelt een montage"), Montage);
	int32 Frames = 0;
	while (Locomotion->GetCurrentActiveMontage() && Frames++ < MaxAttackFrames)
	{
		Step(false);
	}
	TestTrue(TEXT("De montage eindigt"), Locomotion->GetCurrentActiveMontage() == nullptr);

	// Weer input: het lopen hervat.
	for (int32 Frame = 0; Frame < 90; ++Frame)
	{
		Step(true);
	}
	TestTrue(TEXT("Na de aanval: weer Moving"), Locomotion->State == ERRLocomotionState::Moving);
	TestTrue(TEXT("Na de aanval rent het personage weer (meer dan 300 cm/s)"), Scene.Player->GetCharacterMovement()->Velocity.Size2D() > 300.0);
	AddInfo(FString::Printf(TEXT("Grootste sprong van het bekken in één frame, van lopen naar slag en terug: %.1f cm."), MaxPelvisStep));
	TestTrue(TEXT("Geen knip van lopen naar slag en terug (bekken minder dan 6 cm per frame)"), MaxPelvisStep < 6.0);
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
