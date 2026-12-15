// Tests van de UAF-proef: werkt de combat van fase 1 op een personage dat Unreal Animation Framework gebruikt
// in plaats van de Animation Blueprint? De zes combat-scenario's zijn dezelfde functies als in RRCombatComponentTests.cpp.

#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "AnimationRuntime.h"
#include "Character/RRPlayerCharacter.h"
#include "Combat/RRCombatComponent.h"
#include "Combat/RRCombatTestScene.h"
#include "Component/AnimNextComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/AutomationTest.h"
#include "RRUAFProefLocomotionComponent.h"
#include "RRUAFProefNotifies.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	using namespace RRCombatTest;

	constexpr EAutomationTestFlags RRUAFProefTestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	const FName RootBone(TEXT("root"));
	const FName PelvisBone(TEXT("pelvis"));
	const FName HandBone(TEXT("hand_r"));
	const FName HeadBone(TEXT("head"));
	const FName FootBone(TEXT("foot_l"));

	/** Zonder beeld werkt een Animation Blueprint zijn botten niet bij. Dit zet dat aan, zodat een test de pose kan lezen. */
	void AlwaysRefreshBones(const ARRPlayerCharacter& Player)
	{
		Player.GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	}

	/** Plaats van een bot ten opzichte van de mesh-component. */
	FVector BoneLocation(const ARRPlayerCharacter& Player, FName Bone)
	{
		return Player.GetMesh()->GetSocketTransform(Bone, RTS_Component).GetLocation();
	}

	/** Plaats van een bot in de referentiepose, de houding waarin een mesh staat als niets hem animeert. */
	FVector ReferenceBoneLocation(const ARRPlayerCharacter& Player, FName Bone)
	{
		const FReferenceSkeleton& RefSkeleton = Player.GetMesh()->GetSkeletalMeshAsset()->GetRefSkeleton();
		return FAnimationRuntime::GetComponentSpaceTransformRefPose(RefSkeleton, RefSkeleton.FindBoneIndex(Bone)).GetLocation();
	}

	/** Eén frame van een aanval: waar het personage staat en hoe het erbij staat. */
	struct FAttackFrame
	{
		float MontagePosition = 0.f;
		FVector ActorLocation = FVector::ZeroVector;
		double ActorYaw = 0.0;
		FVector Root = FVector::ZeroVector;
		FVector Pelvis = FVector::ZeroVector;
		FVector Hand = FVector::ZeroVector;
		FVector Head = FVector::ZeroVector;
		FVector Foot = FVector::ZeroVector;
	};

	/** Speelt een aanval met warp naar een pop af en neemt elke frame op. */
	bool RecordWarpedAttack(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, TArray<FAttackFrame>& OutFrames)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath) || !Test.TestNotNull(TEXT("De trainingspop spawnt"), Scene.SpawnAt(FVector2D(350.0, 250.0))))
		{
			return false;
		}
		AlwaysRefreshBones(*Scene.Player);
		Scene.TestWorld.Tick(30, FrameTime);

		if (!Test.TestTrue(TEXT("De aanval start"), Scene.Combat->TryAttack()))
		{
			return false;
		}

		const UAnimMontage* Montage = Scene.Combat->GetAttackMontage();
		for (int32 Frame = 0; Frame < MaxAttackFrames && Scene.Combat->GetCombatState() == ERRCombatState::Attacking; ++Frame)
		{
			Scene.TestWorld.Tick(1, FrameTime);

			FAttackFrame& Recorded = OutFrames.AddDefaulted_GetRef();
			Recorded.MontagePosition = Scene.GetAnimInstance()->Montage_GetPosition(Montage);
			Recorded.ActorLocation = Scene.Player->GetActorLocation();
			Recorded.ActorYaw = Scene.Player->GetActorRotation().Yaw;
			Recorded.Root = BoneLocation(*Scene.Player, RootBone);
			Recorded.Pelvis = BoneLocation(*Scene.Player, PelvisBone);
			Recorded.Hand = BoneLocation(*Scene.Player, HandBone);
			Recorded.Head = BoneLocation(*Scene.Player, HeadBone);
			Recorded.Foot = BoneLocation(*Scene.Player, FootBone);
		}
		return Test.TestTrue(TEXT("De aanval is opgenomen"), OutFrames.Num() > 30);
	}

	struct FNotifyCounts
	{
		int32 Notify = 0;
		int32 Begin = 0;
		int32 Tick = 0;
		int32 End = 0;
	};

	/** Speelt een kopie van de aanvalsmontage met een tellende notify en een tellend notify-venster, en geeft de tellingen terug. */
	bool CountMontageNotifies(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, FNotifyCounts& OutCounts)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}

		UAnimMontage* Montage = DuplicateObject<UAnimMontage>(Scene.Combat->GetAttackMontage(), GetTransientPackage());
		if (!Test.TestNotNull(TEXT("De aanvalsmontage is te kopiëren"), Montage))
		{
			return false;
		}

		URRUAFProefCountingNotify* Notify = NewObject<URRUAFProefCountingNotify>(Montage);
		FAnimNotifyEvent& NotifyEvent = Montage->Notifies.AddDefaulted_GetRef();
		NotifyEvent.NotifyName = TEXT("RRUAFProefCountingNotify");
		NotifyEvent.Notify = Notify;
		NotifyEvent.Link(Montage, 0.3f);

		constexpr float WindowStart = 0.2f;
		constexpr float WindowDuration = 0.4f;
		URRUAFProefCountingNotifyState* NotifyState = NewObject<URRUAFProefCountingNotifyState>(Montage);
		FAnimNotifyEvent& StateEvent = Montage->Notifies.AddDefaulted_GetRef();
		StateEvent.NotifyName = TEXT("RRUAFProefCountingNotifyState");
		StateEvent.NotifyStateClass = NotifyState;
		StateEvent.Link(Montage, WindowStart);
		StateEvent.SetDuration(WindowDuration);
		StateEvent.EndLink.Link(Montage, WindowStart + WindowDuration);
		Montage->RefreshCacheData();

		UAnimInstance* AnimInstance = Scene.GetAnimInstance();
		if (!Test.TestTrue(TEXT("De montage start"), AnimInstance->Montage_Play(Montage) > 0.f))
		{
			return false;
		}
		for (int32 Frame = 0; Frame < MaxAttackFrames && AnimInstance->GetActiveInstanceForMontage(Montage); ++Frame)
		{
			Scene.TestWorld.Tick(1, FrameTime);
		}
		// Een notify kan een frame na de montage nog nakomen.
		Scene.TestWorld.Tick(5, FrameTime);

		OutCounts.Notify = Notify->NotifyCount;
		OutCounts.Begin = NotifyState->BeginCount;
		OutCounts.Tick = NotifyState->TickCount;
		OutCounts.End = NotifyState->EndCount;
		return true;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRunsOnUAFTest, "RobotRoguelite.UAFProef.Character.RunsOnUAF", RRUAFProefTestFlags)
bool FRRUAFProefRunsOnUAFTest::RunTest(const FString& Parameters)
{
	FCombatTestScene Scene;
	if (!Scene.Setup(*this, UAFCharacterClassPath))
	{
		return false;
	}
	Scene.TestWorld.Tick(30, FrameTime);

	TestNotNull(TEXT("Het proefpersonage heeft een UAF-component"), Scene.Player->FindComponentByClass<UUAFComponent>());

	// UAF laat montages lopen op een kale AnimInstance. Staat hier een Animation Blueprint, dan draait de oude route nog.
	TestTrue(TEXT("Op de mesh draait geen Animation Blueprint"), Scene.GetAnimInstance()->GetClass() == UAnimInstance::StaticClass());

	// Niets anders animeert deze mesh. Staat hij niet in de referentiepose, dan komt de houding van UAF.
	const double HandFromReference = FVector::Dist(BoneLocation(*Scene.Player, HandBone), ReferenceBoneLocation(*Scene.Player, HandBone));
	TestTrue(TEXT("UAF zet het personage in de idle-houding, niet in de referentiepose"), HandFromReference > 10.0);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefWarpsToDummyTest, "RobotRoguelite.UAFProef.Attack.WarpsToDummy", RRUAFProefTestFlags)
bool FRRUAFProefWarpsToDummyTest::RunTest(const FString& Parameters)
{
	return AttackWarpsToDummy(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefWithoutTargetTest, "RobotRoguelite.UAFProef.Attack.WithoutTargetPlaysUnwarped", RRUAFProefTestFlags)
bool FRRUAFProefWithoutTargetTest::RunTest(const FString& Parameters)
{
	return AttackWithoutTargetPlaysUnwarped(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefPicksNearestTargetTest, "RobotRoguelite.UAFProef.Attack.PicksNearestTarget", RRUAFProefTestFlags)
bool FRRUAFProefPicksNearestTargetTest::RunTest(const FString& Parameters)
{
	return AttackPicksNearestTarget(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefInterruptedTest, "RobotRoguelite.UAFProef.Attack.InterruptionFreesCharacter", RRUAFProefTestFlags)
bool FRRUAFProefInterruptedTest::RunTest(const FString& Parameters)
{
	return AttackInterruptionFreesCharacter(*this, UAFCharacterClassPath, EAnimationRestart::KeepsMontage);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefGroundOnlyTest, "RobotRoguelite.UAFProef.Attack.GroundOnly", RRUAFProefTestFlags)
bool FRRUAFProefGroundOnlyTest::RunTest(const FString& Parameters)
{
	return AttackGroundOnly(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefSkipsDefeatedTargetTest, "RobotRoguelite.UAFProef.Attack.SkipsDefeatedTarget", RRUAFProefTestFlags)
bool FRRUAFProefSkipsDefeatedTargetTest::RunTest(const FString& Parameters)
{
	return AttackSkipsDefeatedTarget(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefPoseMatchesTest, "RobotRoguelite.UAFProef.Attack.PoseMatchesAnimBlueprint", RRUAFProefTestFlags)
bool FRRUAFProefPoseMatchesTest::RunTest(const FString& Parameters)
{
	TArray<FAttackFrame> AnimBlueprintFrames;
	TArray<FAttackFrame> UAFFrames;
	if (!RecordWarpedAttack(*this, PlayerCharacterClassPath, AnimBlueprintFrames) || !RecordWarpedAttack(*this, UAFCharacterClassPath, UAFFrames))
	{
		return false;
	}

	TestEqual(TEXT("De aanval duurt op beide personages even lang"), UAFFrames.Num(), AnimBlueprintFrames.Num());

	// De montage faadt 0,25 s in en vanaf 0,85 s weer uit. Daartussen bepaalt alleen de montage de houding.
	constexpr float FullWeightStart = 0.3f;
	constexpr float FullWeightEnd = 0.8f;

	double MaxLocationDifference = 0.0;
	double MaxYawDifference = 0.0;
	double MaxRootOffset = 0.0;
	double MaxPelvisDifference = 0.0;
	double MaxHandDifference = 0.0;
	double MaxHeadDifference = 0.0;
	double MaxFootDifference = 0.0;
	double MaxHandTravel = 0.0;
	int32 ComparedPoses = 0;

	const int32 FrameCount = FMath::Min(UAFFrames.Num(), AnimBlueprintFrames.Num());
	for (int32 Frame = 0; Frame < FrameCount; ++Frame)
	{
		const FAttackFrame& Expected = AnimBlueprintFrames[Frame];
		const FAttackFrame& Actual = UAFFrames[Frame];

		MaxLocationDifference = FMath::Max(MaxLocationDifference, FVector::Dist(Actual.ActorLocation, Expected.ActorLocation));
		MaxYawDifference = FMath::Max(MaxYawDifference, FMath::Abs(FRotator::NormalizeAxis(Actual.ActorYaw - Expected.ActorYaw)));
		MaxRootOffset = FMath::Max(MaxRootOffset, Actual.Root.Size());
		MaxHandTravel = FMath::Max(MaxHandTravel, FVector::Dist(Actual.Hand, UAFFrames[0].Hand));

		if (Expected.MontagePosition >= FullWeightStart && Expected.MontagePosition <= FullWeightEnd)
		{
			++ComparedPoses;
			// De Animation Blueprint van de template zet met een Control Rig de voeten op de grond en laat daarvoor het bekken zakken.
			// De anim tree van de proef heeft die stap niet. Hand en hoofd worden daarom ten opzichte van het bekken vergeleken.
			MaxPelvisDifference = FMath::Max(MaxPelvisDifference, FVector::Dist(Actual.Pelvis, Expected.Pelvis));
			MaxHandDifference = FMath::Max(MaxHandDifference, FVector::Dist(Actual.Hand - Actual.Pelvis, Expected.Hand - Expected.Pelvis));
			MaxHeadDifference = FMath::Max(MaxHeadDifference, FVector::Dist(Actual.Head - Actual.Pelvis, Expected.Head - Expected.Pelvis));
			MaxFootDifference = FMath::Max(MaxFootDifference, FVector::Dist(Actual.Foot, Expected.Foot));
		}
	}

	AddInfo(FString::Printf(TEXT("Grootste verschil tussen UAF en Animation Blueprint over %d frames: plaats %.2f cm, draaiing %.2f graden. Houding (%d frames op vol gewicht): hand %.2f cm en hoofd %.2f cm ten opzichte van het bekken, bekken %.2f cm, voet %.2f cm."),
		FrameCount, MaxLocationDifference, MaxYawDifference, ComparedPoses, MaxHandDifference, MaxHeadDifference, MaxPelvisDifference, MaxFootDifference));

	TestTrue(TEXT("Er zijn houdingen op vol gewicht vergeleken"), ComparedPoses > 10);
	TestTrue(TEXT("Het UAF-personage volgt hetzelfde pad naar de pop"), MaxLocationDifference < 1.0);
	TestTrue(TEXT("Het UAF-personage draait even ver"), MaxYawDifference < 1.0);
	// De root motion verplaatst de capsule. Zou UAF ze ook in de pose laten zitten, dan liep de mesh voor de capsule uit.
	TestTrue(TEXT("Het root-bot van het UAF-personage blijft onder de capsule"), MaxRootOffset < 1.0);
	TestTrue(TEXT("De arm van het UAF-personage slaat echt"), MaxHandTravel > 30.0);
	TestTrue(TEXT("De hand staat op dezelfde plek als met de Animation Blueprint"), MaxHandDifference < 1.0);
	TestTrue(TEXT("Het hoofd staat op dezelfde plek als met de Animation Blueprint"), MaxHeadDifference < 1.0);
	// Bekken en voeten wijken af door de voet-IK van de Animation Blueprint. Dat verschil is bekend en wordt gemeld, niet afgekeurd.
	TestTrue(TEXT("Het bekken wijkt hooguit de hoogte van de voet-IK af"), MaxPelvisDifference < 10.0);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefNotifiesTest, "RobotRoguelite.UAFProef.Montage.NotifiesFire", RRUAFProefTestFlags)
bool FRRUAFProefNotifiesTest::RunTest(const FString& Parameters)
{
	FNotifyCounts AnimBlueprintCounts;
	FNotifyCounts UAFCounts;
	if (!CountMontageNotifies(*this, PlayerCharacterClassPath, AnimBlueprintCounts) || !CountMontageNotifies(*this, UAFCharacterClassPath, UAFCounts))
	{
		return false;
	}

	AddInfo(FString::Printf(TEXT("Notifies met de Animation Blueprint: %d notify, venster %d begin, %d ticks, %d einde. Met UAF: %d notify, venster %d begin, %d ticks, %d einde."),
		AnimBlueprintCounts.Notify, AnimBlueprintCounts.Begin, AnimBlueprintCounts.Tick, AnimBlueprintCounts.End,
		UAFCounts.Notify, UAFCounts.Begin, UAFCounts.Tick, UAFCounts.End));

	// De controle op de Animation Blueprint bewaakt de test zelf: klopt die niet, dan zegt de UAF-telling niets.
	TestEqual(TEXT("Met de Animation Blueprint gaat de notify één keer af"), AnimBlueprintCounts.Notify, 1);
	TestEqual(TEXT("Met de Animation Blueprint begint het venster één keer"), AnimBlueprintCounts.Begin, 1);
	TestEqual(TEXT("Met de Animation Blueprint eindigt het venster één keer"), AnimBlueprintCounts.End, 1);

	TestEqual(TEXT("Met UAF gaat de notify één keer af"), UAFCounts.Notify, 1);
	TestEqual(TEXT("Met UAF begint het venster één keer"), UAFCounts.Begin, 1);
	TestEqual(TEXT("Met UAF eindigt het venster één keer"), UAFCounts.End, 1);
	// Het venster duurt 0,4 s, dus 24 frames van 1/60 s. Een frame meer of minder aan de randen mag.
	// Met de Animation Blueprint tikt het venster twee keer per frame: de engine vuurt de notifies van een root-motion-montage
	// één keer af vanuit de beweging en nog eens na de animatie-update. UAF doet het één keer.
	TestTrue(TEXT("Met UAF tikt het venster één keer per frame"), UAFCounts.Tick >= 22 && UAFCounts.Tick <= 26);
	TestTrue(TEXT("Met de Animation Blueprint tikt het venster minstens elke frame"), AnimBlueprintCounts.Tick >= 22);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefLocomotionTest, "RobotRoguelite.UAFProef.Locomotion.SpeedDrivesBlendSpace", RRUAFProefTestFlags)
bool FRRUAFProefLocomotionTest::RunTest(const FString& Parameters)
{
	FCombatTestScene Scene;
	if (!Scene.Setup(*this, UAFCharacterClassPath))
	{
		return false;
	}

	const URRUAFProefLocomotionComponent* Locomotion = Scene.Player->FindComponentByClass<URRUAFProefLocomotionComponent>();
	if (!TestNotNull(TEXT("Het proefpersonage geeft zijn snelheid door aan UAF"), Locomotion))
	{
		return false;
	}

	// Stilstaan: de voet blijft waar de idle hem zet.
	Scene.TestWorld.Tick(30, FrameTime);
	TestTrue(TEXT("UAF neemt de snelheid aan"), Locomotion->WasLastUpdateAccepted());
	const FVector StandingFoot = BoneLocation(*Scene.Player, FootBone);
	double MaxFootTravelStanding = 0.0;
	for (int32 Frame = 0; Frame < 60; ++Frame)
	{
		Scene.TestWorld.Tick(1, FrameTime);
		MaxFootTravelStanding = FMath::Max(MaxFootTravelStanding, FVector::Dist(BoneLocation(*Scene.Player, FootBone), StandingFoot));
	}

	// Lopen: de blend space krijgt de snelheid en de benen gaan bewegen.
	double MaxFootTravelWalking = 0.0;
	for (int32 Frame = 0; Frame < 90; ++Frame)
	{
		Scene.Player->AddMovementInput(FVector::ForwardVector, 1.f);
		Scene.TestWorld.Tick(1, FrameTime);
		MaxFootTravelWalking = FMath::Max(MaxFootTravelWalking, FVector::Dist(BoneLocation(*Scene.Player, FootBone), StandingFoot));
	}

	AddInfo(FString::Printf(TEXT("Snelheid %.0f cm/s. De voet beweegt %.1f cm bij stilstaan en %.1f cm bij lopen."), Locomotion->GetLastSpeed(), MaxFootTravelStanding, MaxFootTravelWalking));

	TestTrue(TEXT("Het personage loopt"), Scene.Player->GetCharacterMovement()->Velocity.Size2D() > 200.0);
	TestTrue(TEXT("De doorgegeven snelheid is de loopsnelheid"), Locomotion->GetLastSpeed() > 200.f);
	TestTrue(TEXT("Bij stilstaan blijven de voeten staan"), MaxFootTravelStanding < 5.0);
	TestTrue(TEXT("Bij lopen bewegen de benen"), MaxFootTravelWalking > 15.0);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
