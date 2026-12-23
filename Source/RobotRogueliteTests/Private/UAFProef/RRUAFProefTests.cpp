// Tests van de UAF-proef: werkt de combat van fase 1 op een personage dat Unreal Animation Framework gebruikt
// in plaats van de Animation Blueprint? De combat-scenario's zijn dezelfde functies als in RRCombatComponentTests.cpp.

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
#include "UObject/StrongObjectPtr.h"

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

	/** Deel van de montage (s) waarin ze op vol gewicht speelt: na het infaden en voor het uitfaden. */
	struct FFullWeightRange
	{
		float Start = 0.f;
		float End = 0.f;
	};

	/** Speelt een aanval met warp naar een pop af en neemt elke frame op. */
	bool RecordWarpedAttack(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, TArray<FAttackFrame>& OutFrames, FFullWeightRange* OutFullWeight = nullptr)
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

		const UAnimMontage* Montage = Scene.GetFirstAttackMontage(Test);
		if (!Montage)
		{
			return false;
		}
		if (OutFullWeight)
		{
			// Een frame marge aan beide kanten.
			OutFullWeight->Start = Montage->BlendIn.GetBlendTime() + FrameTime;
			OutFullWeight->End = Montage->GetPlayLength() - Montage->GetDefaultBlendOutTime() - FrameTime;
		}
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

	/** Grootste verschillen tussen twee opnames van dezelfde aanval. Houdingen tellen alleen waar de montage op vol gewicht speelt. */
	struct FPoseDifference
	{
		double Location = 0.0;
		double Yaw = 0.0;
		double MontagePosition = 0.0;
		double Hand = 0.0;
		double Head = 0.0;
		double Pelvis = 0.0;
		double Foot = 0.0;
		double HandFromPelvis = 0.0;
		double HeadFromPelvis = 0.0;
		int32 ComparedPoses = 0;
	};

	/** Houdingen tellen alleen in FullWeight: daar bepaalt alleen de montage de houding, en staat de voet-IK van ABP_Unarmed uit. */
	FPoseDifference ComparePoses(const TArray<FAttackFrame>& ExpectedFrames, const TArray<FAttackFrame>& ActualFrames, const FFullWeightRange& FullWeight)
	{
		const float FullWeightStart = FullWeight.Start;
		const float FullWeightEnd = FullWeight.End;

		FPoseDifference Difference;
		const int32 FrameCount = FMath::Min(ExpectedFrames.Num(), ActualFrames.Num());
		for (int32 Frame = 0; Frame < FrameCount; ++Frame)
		{
			const FAttackFrame& Expected = ExpectedFrames[Frame];
			const FAttackFrame& Actual = ActualFrames[Frame];

			Difference.Location = FMath::Max(Difference.Location, FVector::Dist(Actual.ActorLocation, Expected.ActorLocation));
			Difference.Yaw = FMath::Max(Difference.Yaw, FMath::Abs(FRotator::NormalizeAxis(Actual.ActorYaw - Expected.ActorYaw)));
			Difference.MontagePosition = FMath::Max(Difference.MontagePosition, static_cast<double>(FMath::Abs(Actual.MontagePosition - Expected.MontagePosition)));

			if (Expected.MontagePosition >= FullWeightStart && Expected.MontagePosition <= FullWeightEnd)
			{
				++Difference.ComparedPoses;
				Difference.Hand = FMath::Max(Difference.Hand, FVector::Dist(Actual.Hand, Expected.Hand));
				Difference.Head = FMath::Max(Difference.Head, FVector::Dist(Actual.Head, Expected.Head));
				Difference.Pelvis = FMath::Max(Difference.Pelvis, FVector::Dist(Actual.Pelvis, Expected.Pelvis));
				Difference.Foot = FMath::Max(Difference.Foot, FVector::Dist(Actual.Foot, Expected.Foot));
				Difference.HandFromPelvis = FMath::Max(Difference.HandFromPelvis, FVector::Dist(Actual.Hand - Actual.Pelvis, Expected.Hand - Expected.Pelvis));
				Difference.HeadFromPelvis = FMath::Max(Difference.HeadFromPelvis, FVector::Dist(Actual.Head - Actual.Pelvis, Expected.Head - Expected.Pelvis));
			}
		}
		return Difference;
	}

	/** Bekken van het personage in rust, ten opzichte van de mesh-component, na een seconde stilstaan op de vloer. */
	bool MeasurePelvisAtRest(FAutomationTestBase& Test, const TCHAR* CharacterClassPath, FVector& OutPelvis)
	{
		FCombatTestScene Scene;
		if (!Scene.Setup(Test, CharacterClassPath))
		{
			return false;
		}
		AlwaysRefreshBones(*Scene.Player);
		Scene.TestWorld.Tick(60, FrameTime);
		OutPelvis = BoneLocation(*Scene.Player, PelvisBone);
		return true;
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

		// De kopie en haar notifies hangen aan niets vast. De sterke verwijzing houdt ze in leven als de wereld tijdens het tikken opruimt.
		const UAnimMontage* Source = Scene.GetFirstAttackMontage(Test);
		if (!Source)
		{
			return false;
		}
		const TStrongObjectPtr<UAnimMontage> MontageKeeper(DuplicateObject<UAnimMontage>(Source, GetTransientPackage()));
		UAnimMontage* Montage = MontageKeeper.Get();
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

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefComboChainsStepsTest, "RobotRoguelite.UAFProef.Attack.ComboChainsSteps", RRUAFProefTestFlags)
bool FRRUAFProefComboChainsStepsTest::RunTest(const FString& Parameters)
{
	return ComboChainsSteps(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefComboBufferedPressWaitsForWindowTest, "RobotRoguelite.UAFProef.Attack.ComboBufferedPressWaitsForWindow", RRUAFProefTestFlags)
bool FRRUAFProefComboBufferedPressWaitsForWindowTest::RunTest(const FString& Parameters)
{
	return ComboBufferedPressWaitsForWindow(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefComboStalePressExpiresTest, "RobotRoguelite.UAFProef.Attack.ComboStalePressExpires", RRUAFProefTestFlags)
bool FRRUAFProefComboStalePressExpiresTest::RunTest(const FString& Parameters)
{
	return ComboStalePressExpires(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefComboContinuesAfterAttackEndsTest, "RobotRoguelite.UAFProef.Attack.ComboContinuesAfterAttackEnds", RRUAFProefTestFlags)
bool FRRUAFProefComboContinuesAfterAttackEndsTest::RunTest(const FString& Parameters)
{
	return ComboContinuesAfterAttackEnds(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefComboBufferedInAirTest, "RobotRoguelite.UAFProef.Attack.ComboBufferedInAir", RRUAFProefTestFlags)
bool FRRUAFProefComboBufferedInAirTest::RunTest(const FString& Parameters)
{
	return ComboBufferedInAir(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefComboSameMontageTwiceTest, "RobotRoguelite.UAFProef.Attack.ComboSameMontageTwice", RRUAFProefTestFlags)
bool FRRUAFProefComboSameMontageTwiceTest::RunTest(const FString& Parameters)
{
	return ComboSameMontageTwice(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefComboInterruptionTest, "RobotRoguelite.UAFProef.Attack.ComboInterruptionClosesWindowAndBuffer", RRUAFProefTestFlags)
bool FRRUAFProefComboInterruptionTest::RunTest(const FString& Parameters)
{
	return ComboInterruptionClosesWindowAndBuffer(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefMovesetMissingTest, "RobotRoguelite.UAFProef.Attack.MovesetMissingStartsNothing", RRUAFProefTestFlags)
bool FRRUAFProefMovesetMissingTest::RunTest(const FString& Parameters)
{
	return MovesetMissingStartsNothing(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefAttackChoiceByTargetDistanceTest, "RobotRoguelite.UAFProef.Attack.AttackChoiceByTargetDistance", RRUAFProefTestFlags)
bool FRRUAFProefAttackChoiceByTargetDistanceTest::RunTest(const FString& Parameters)
{
	return AttackChoiceByTargetDistance(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefStickPicksTargetTest, "RobotRoguelite.UAFProef.Attack.StickPicksTarget", RRUAFProefTestFlags)
bool FRRUAFProefStickPicksTargetTest::RunTest(const FString& Parameters)
{
	return AttackStickPicksTarget(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefStickWithoutTargetTurnsTest, "RobotRoguelite.UAFProef.Attack.StickWithoutTargetTurns", RRUAFProefTestFlags)
bool FRRUAFProefStickWithoutTargetTurnsTest::RunTest(const FString& Parameters)
{
	return AttackStickWithoutTargetTurns(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefLineOfSightExcludesTargetTest, "RobotRoguelite.UAFProef.Attack.LineOfSightExcludesTarget", RRUAFProefTestFlags)
bool FRRUAFProefLineOfSightExcludesTargetTest::RunTest(const FString& Parameters)
{
	return AttackLineOfSight(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefStickSwitchesTargetMidComboTest, "RobotRoguelite.UAFProef.Attack.StickSwitchesTargetMidCombo", RRUAFProefTestFlags)
bool FRRUAFProefStickSwitchesTargetMidComboTest::RunTest(const FString& Parameters)
{
	return AttackStickSwitchesTargetMidCombo(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefBufferedPressReadsStickAtStartTest, "RobotRoguelite.UAFProef.Attack.BufferedPressReadsStickAtStart", RRUAFProefTestFlags)
bool FRRUAFProefBufferedPressReadsStickAtStartTest::RunTest(const FString& Parameters)
{
	return AttackBufferedPressReadsStickAtStart(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefStandOffPerAttackTest, "RobotRoguelite.UAFProef.Attack.StandOffPerAttack", RRUAFProefTestFlags)
bool FRRUAFProefStandOffPerAttackTest::RunTest(const FString& Parameters)
{
	return AttackStandOffPerAttack(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefAttackChoiceByTargetAngleTest, "RobotRoguelite.UAFProef.Attack.AttackChoiceByTargetAngle", RRUAFProefTestFlags)
bool FRRUAFProefAttackChoiceByTargetAngleTest::RunTest(const FString& Parameters)
{
	return AttackChoiceByTargetAngle(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefHitDamagesTargetOnceTest, "RobotRoguelite.UAFProef.Attack.HitDamagesTargetOnce", RRUAFProefTestFlags)
bool FRRUAFProefHitDamagesTargetOnceTest::RunTest(const FString& Parameters)
{
	return HitDamagesTargetOnce(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefHitTwoTargetsInPathTest, "RobotRoguelite.UAFProef.Attack.HitTwoTargetsInPath", RRUAFProefTestFlags)
bool FRRUAFProefHitTwoTargetsInPathTest::RunTest(const FString& Parameters)
{
	return HitTwoTargetsInPath(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefHitNextSwingHitsAgainTest, "RobotRoguelite.UAFProef.Attack.HitNextSwingHitsAgain", RRUAFProefTestFlags)
bool FRRUAFProefHitNextSwingHitsAgainTest::RunTest(const FString& Parameters)
{
	return HitNextSwingHitsAgain(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefHitStopsAfterInterruptionTest, "RobotRoguelite.UAFProef.Attack.HitStopsAfterInterruption", RRUAFProefTestFlags)
bool FRRUAFProefHitStopsAfterInterruptionTest::RunTest(const FString& Parameters)
{
	return HitStopsAfterInterruption(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefHitMeshRefreshesBonesTest, "RobotRoguelite.UAFProef.Attack.HitMeshRefreshesBonesDuringAttack", RRUAFProefTestFlags)
bool FRRUAFProefHitMeshRefreshesBonesTest::RunTest(const FString& Parameters)
{
	return HitMeshRefreshesBonesDuringAttack(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefHitSweepBridgesLargeStepTest, "RobotRoguelite.UAFProef.Attack.HitSweepBridgesLargeStep", RRUAFProefTestFlags)
bool FRRUAFProefHitSweepBridgesLargeStepTest::RunTest(const FString& Parameters)
{
	return HitSweepBridgesLargeStep(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefHitWindowClosesAtItsEndTest, "RobotRoguelite.UAFProef.Attack.HitWindowClosesAtItsEnd", RRUAFProefTestFlags)
bool FRRUAFProefHitWindowClosesAtItsEndTest::RunTest(const FString& Parameters)
{
	return HitWindowClosesAtItsEnd(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefHitSweepStopsWhenAttackEndsTest, "RobotRoguelite.UAFProef.Attack.HitSweepStopsWhenAttackEnds", RRUAFProefTestFlags)
bool FRRUAFProefHitSweepStopsWhenAttackEndsTest::RunTest(const FString& Parameters)
{
	return HitSweepStopsWhenAttackEnds(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealMovesetIsCompleteTest, "RobotRoguelite.UAFProef.Attack.RealMovesetIsComplete", RRUAFProefTestFlags)
bool FRRUAFProefRealMovesetIsCompleteTest::RunTest(const FString& Parameters)
{
	return RealMovesetIsComplete(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealComboHitsDummyTest, "RobotRoguelite.UAFProef.Attack.RealComboHitsDummy", RRUAFProefTestFlags)
bool FRRUAFProefRealComboHitsDummyTest::RunTest(const FString& Parameters)
{
	return RealComboHitsDummy(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealDummyDefeatedAndRecoversTest, "RobotRoguelite.UAFProef.Attack.RealDummyDefeatedAndRecovers", RRUAFProefTestFlags)
bool FRRUAFProefRealDummyDefeatedAndRecoversTest::RunTest(const FString& Parameters)
{
	return RealDummyDefeatedAndRecovers(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealThirdStrikeBoneByDistanceTest, "RobotRoguelite.UAFProef.Attack.RealThirdStrikeBoneByDistance", RRUAFProefTestFlags)
bool FRRUAFProefRealThirdStrikeBoneByDistanceTest::RunTest(const FString& Parameters)
{
	// Het UAF-personage heeft geen voet-IK: de trap raakt hier ook zonder de curve DisableFootIK.
	return RealThirdStrikeBoneByDistance(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealEveryStrikeReachesFarTargetTest, "RobotRoguelite.UAFProef.Attack.RealEveryStrikeReachesFarTarget", RRUAFProefTestFlags)
bool FRRUAFProefRealEveryStrikeReachesFarTargetTest::RunTest(const FString& Parameters)
{
	return RealEveryStrikeReachesFarTarget(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealOpenerConnectsTest, "RobotRoguelite.UAFProef.Attack.RealOpenerConnects", RRUAFProefTestFlags)
bool FRRUAFProefRealOpenerConnectsTest::RunTest(const FString& Parameters)
{
	return RealOpenerConnects(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealOpenerNotFromCloseTest, "RobotRoguelite.UAFProef.Attack.RealOpenerNotFromClose", RRUAFProefTestFlags)
bool FRRUAFProefRealOpenerNotFromCloseTest::RunTest(const FString& Parameters)
{
	return RealOpenerNotFromClose(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealTurnAttackPerSectorTest, "RobotRoguelite.UAFProef.Attack.RealTurnAttackPerSector", RRUAFProefTestFlags)
bool FRRUAFProefRealTurnAttackPerSectorTest::RunTest(const FString& Parameters)
{
	return RealTurnAttackPerSector(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealStickPicksDummyTest, "RobotRoguelite.UAFProef.Attack.RealStickPicksDummy", RRUAFProefTestFlags)
bool FRRUAFProefRealStickPicksDummyTest::RunTest(const FString& Parameters)
{
	return RealStickPicksDummy(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefPlayerHitStaggersTest, "RobotRoguelite.UAFProef.Hit.PlayerHitStaggers", RRUAFProefTestFlags)
bool FRRUAFProefPlayerHitStaggersTest::RunTest(const FString& Parameters)
{
	return PlayerHitStaggers(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefPlayerHitInterruptsAttackTest, "RobotRoguelite.UAFProef.Hit.PlayerHitInterruptsAttack", RRUAFProefTestFlags)
bool FRRUAFProefPlayerHitInterruptsAttackTest::RunTest(const FString& Parameters)
{
	return PlayerHitInterruptsAttack(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefStaggerWithoutMontageEndsTest, "RobotRoguelite.UAFProef.Hit.StaggerWithoutMontageEnds", RRUAFProefTestFlags)
bool FRRUAFProefStaggerWithoutMontageEndsTest::RunTest(const FString& Parameters)
{
	return StaggerWithoutMontageEnds(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefStaggerSurvivesLostMontageTest, "RobotRoguelite.UAFProef.Hit.StaggerSurvivesLostMontage", RRUAFProefTestFlags)
bool FRRUAFProefStaggerSurvivesLostMontageTest::RunTest(const FString& Parameters)
{
	return StaggerSurvivesLostMontage(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefStaggerBlocksActionsTest, "RobotRoguelite.UAFProef.Hit.StaggerBlocksActions", RRUAFProefTestFlags)
bool FRRUAFProefStaggerBlocksActionsTest::RunTest(const FString& Parameters)
{
	return StaggerBlocksActions(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefPlayerDefeatAndReviveTest, "RobotRoguelite.UAFProef.Hit.PlayerDefeatAndRevive", RRUAFProefTestFlags)
bool FRRUAFProefPlayerDefeatAndReviveTest::RunTest(const FString& Parameters)
{
	return PlayerDefeatAndRevive(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefTeamRuleTargetSelectionTest, "RobotRoguelite.UAFProef.Hit.TeamRuleTargetSelection", RRUAFProefTestFlags)
bool FRRUAFProefTeamRuleTargetSelectionTest::RunTest(const FString& Parameters)
{
	return TeamRuleTargetSelection(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefTeamRuleSweepTest, "RobotRoguelite.UAFProef.Hit.TeamRuleSweep", RRUAFProefTestFlags)
bool FRRUAFProefTeamRuleSweepTest::RunTest(const FString& Parameters)
{
	return TeamRuleSweep(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefStaggerBufferedAttackReadsStickTest, "RobotRoguelite.UAFProef.Hit.StaggerBufferedAttackReadsStick", RRUAFProefTestFlags)
bool FRRUAFProefStaggerBufferedAttackReadsStickTest::RunTest(const FString& Parameters)
{
	return StaggerBufferedAttackReadsStick(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefHitSameMontageBackToBackTest, "RobotRoguelite.UAFProef.Attack.HitSameMontageBackToBack", RRUAFProefTestFlags)
bool FRRUAFProefHitSameMontageBackToBackTest::RunTest(const FString& Parameters)
{
	return HitSameMontageBackToBack(*this, UAFCharacterClassPath, ERepeatedNotify::MergesInstances);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemyEngagesAndHoldsRingTest, "RobotRoguelite.UAFProef.Enemy.EngagesAndHoldsRing", RRUAFProefTestFlags)
bool FRRUAFProefEnemyEngagesAndHoldsRingTest::RunTest(const FString& Parameters)
{
	return EnemyEngagesAndHoldsRing(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemyKeepsWaitingWhileChasingTest, "RobotRoguelite.UAFProef.Enemy.KeepsWaitingWhileChasing", RRUAFProefTestFlags)
bool FRRUAFProefEnemyKeepsWaitingWhileChasingTest::RunTest(const FString& Parameters)
{
	return EnemyKeepsWaitingWhileChasing(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemiesTakeTurnsTest, "RobotRoguelite.UAFProef.Enemy.TakeTurns", RRUAFProefTestFlags)
bool FRRUAFProefEnemiesTakeTurnsTest::RunTest(const FString& Parameters)
{
	return EnemiesTakeTurns(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemyWarningFollowsCounterWindowTest, "RobotRoguelite.UAFProef.Enemy.WarningFollowsCounterWindow", RRUAFProefTestFlags)
bool FRRUAFProefEnemyWarningFollowsCounterWindowTest::RunTest(const FString& Parameters)
{
	return EnemyWarningFollowsCounterWindow(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemyAttackHitsPlayerTest, "RobotRoguelite.UAFProef.Enemy.AttackHitsPlayer", RRUAFProefTestFlags)
bool FRRUAFProefEnemyAttackHitsPlayerTest::RunTest(const FString& Parameters)
{
	return EnemyAttackHitsPlayer(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemyHitGivesUpTurnTest, "RobotRoguelite.UAFProef.Enemy.HitGivesUpTurn", RRUAFProefTestFlags)
bool FRRUAFProefEnemyHitGivesUpTurnTest::RunTest(const FString& Parameters)
{
	return EnemyHitGivesUpTurn(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemyDefeatFreesTokenTest, "RobotRoguelite.UAFProef.Enemy.DefeatFreesToken", RRUAFProefTestFlags)
bool FRRUAFProefEnemyDefeatFreesTokenTest::RunTest(const FString& Parameters)
{
	return EnemyDefeatFreesToken(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemyStandsStillWhenAttackedTest, "RobotRoguelite.UAFProef.Enemy.StandsStillWhenAttacked", RRUAFProefTestFlags)
bool FRRUAFProefEnemyStandsStillWhenAttackedTest::RunTest(const FString& Parameters)
{
	return EnemyStandsStillWhenAttacked(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemyTeamRuleTest, "RobotRoguelite.UAFProef.Enemy.TeamRule", RRUAFProefTestFlags)
bool FRRUAFProefEnemyTeamRuleTest::RunTest(const FString& Parameters)
{
	return EnemyTeamRule(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemyRetriesRefusedTokenTest, "RobotRoguelite.UAFProef.Enemy.RetriesRefusedToken", RRUAFProefTestFlags)
bool FRRUAFProefEnemyRetriesRefusedTokenTest::RunTest(const FString& Parameters)
{
	return EnemyRetriesRefusedToken(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemyWithoutTargetIdlesTest, "RobotRoguelite.UAFProef.Enemy.WithoutTargetIdles", RRUAFProefTestFlags)
bool FRRUAFProefEnemyWithoutTargetIdlesTest::RunTest(const FString& Parameters)
{
	return EnemyWithoutTargetIdles(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemyTargetsFirstPlayerTest, "RobotRoguelite.UAFProef.Enemy.TargetsFirstPlayer", RRUAFProefTestFlags)
bool FRRUAFProefEnemyTargetsFirstPlayerTest::RunTest(const FString& Parameters)
{
	return EnemyTargetsFirstPlayer(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemyNeedsRangeAndSightTest, "RobotRoguelite.UAFProef.Enemy.NeedsRangeAndSight", RRUAFProefTestFlags)
bool FRRUAFProefEnemyNeedsRangeAndSightTest::RunTest(const FString& Parameters)
{
	return EnemyNeedsRangeAndSight(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemiesKeepApartTest, "RobotRoguelite.UAFProef.Enemy.KeepApart", RRUAFProefTestFlags)
bool FRRUAFProefEnemiesKeepApartTest::RunTest(const FString& Parameters)
{
	return EnemiesKeepApart(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemiesTurnAroundWhenTheyMeetTest, "RobotRoguelite.UAFProef.Enemy.TurnAroundWhenTheyMeet", RRUAFProefTestFlags)
bool FRRUAFProefEnemiesTurnAroundWhenTheyMeetTest::RunTest(const FString& Parameters)
{
	return EnemiesTurnAroundWhenTheyMeet(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemyWaitComesFromSeedTest, "RobotRoguelite.UAFProef.Enemy.WaitComesFromSeed", RRUAFProefTestFlags)
bool FRRUAFProefEnemyWaitComesFromSeedTest::RunTest(const FString& Parameters)
{
	return EnemyWaitComesFromSeed(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemyIgnoresTargetOnOtherLevelTest, "RobotRoguelite.UAFProef.Enemy.IgnoresTargetOnOtherLevel", RRUAFProefTestFlags)
bool FRRUAFProefEnemyIgnoresTargetOnOtherLevelTest::RunTest(const FString& Parameters)
{
	return EnemyIgnoresTargetOnOtherLevel(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemyAttackThatStopsGivesUpTurnTest, "RobotRoguelite.UAFProef.Enemy.AttackThatStopsGivesUpTurn", RRUAFProefTestFlags)
bool FRRUAFProefEnemyAttackThatStopsGivesUpTurnTest::RunTest(const FString& Parameters)
{
	return EnemyAttackThatStopsGivesUpTurn(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefCounterWindowRulesTest, "RobotRoguelite.UAFProef.Hit.CounterWindow", RRUAFProefTestFlags)
bool FRRUAFProefCounterWindowRulesTest::RunTest(const FString& Parameters)
{
	return CounterWindowRules(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefCounterBreaksTelegraphTest, "RobotRoguelite.UAFProef.Counter.BreaksTelegraph", RRUAFProefTestFlags)
bool FRRUAFProefCounterBreaksTelegraphTest::RunTest(const FString& Parameters)
{
	return CounterBreaksTelegraph(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefCounterBreaksRunningAttackTest, "RobotRoguelite.UAFProef.Counter.BreaksRunningAttack", RRUAFProefTestFlags)
bool FRRUAFProefCounterBreaksRunningAttackTest::RunTest(const FString& Parameters)
{
	return CounterBreaksRunningAttack(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefCounterNothingToCounterTest, "RobotRoguelite.UAFProef.Counter.NothingToCounter", RRUAFProefTestFlags)
bool FRRUAFProefCounterNothingToCounterTest::RunTest(const FString& Parameters)
{
	return CounterNothingToCounter(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefCounterBlocksIncomingHitTest, "RobotRoguelite.UAFProef.Counter.BlocksIncomingHit", RRUAFProefTestFlags)
bool FRRUAFProefCounterBlocksIncomingHitTest::RunTest(const FString& Parameters)
{
	return CounterBlocksIncomingHit(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefCounterBufferedAttackReadsStickTest, "RobotRoguelite.UAFProef.Counter.BufferedAttackReadsStick", RRUAFProefTestFlags)
bool FRRUAFProefCounterBufferedAttackReadsStickTest::RunTest(const FString& Parameters)
{
	return CounterBufferedAttackReadsStick(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefCounterTwoAttackersTest, "RobotRoguelite.UAFProef.Counter.TwoAttackers", RRUAFProefTestFlags)
bool FRRUAFProefCounterTwoAttackersTest::RunTest(const FString& Parameters)
{
	return CounterTwoAttackers(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefCounterStalePressExpiresTest, "RobotRoguelite.UAFProef.Counter.StalePressExpires", RRUAFProefTestFlags)
bool FRRUAFProefCounterStalePressExpiresTest::RunTest(const FString& Parameters)
{
	return CounterStalePressExpires(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefCounterHitsBystanderTest, "RobotRoguelite.UAFProef.Counter.HitsBystander", RRUAFProefTestFlags)
bool FRRUAFProefCounterHitsBystanderTest::RunTest(const FString& Parameters)
{
	return CounterHitsBystander(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefCounterWithoutMontageTest, "RobotRoguelite.UAFProef.Counter.WithoutMontage", RRUAFProefTestFlags)
bool FRRUAFProefCounterWithoutMontageTest::RunTest(const FString& Parameters)
{
	return CounterWithoutMontage(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefCounterSurvivesLostMontageTest, "RobotRoguelite.UAFProef.Counter.SurvivesLostMontage", RRUAFProefTestFlags)
bool FRRUAFProefCounterSurvivesLostMontageTest::RunTest(const FString& Parameters)
{
	return CounterSurvivesLostMontage(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefCounterPlayerButtonTest, "RobotRoguelite.UAFProef.Counter.PlayerButton", RRUAFProefTestFlags)
bool FRRUAFProefCounterPlayerButtonTest::RunTest(const FString& Parameters)
{
	return CounterPlayerButton(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefCounterInterruptsOwnAttackTest, "RobotRoguelite.UAFProef.Counter.InterruptsOwnAttack", RRUAFProefTestFlags)
bool FRRUAFProefCounterInterruptsOwnAttackTest::RunTest(const FString& Parameters)
{
	return CounterInterruptsOwnAttack(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefCounterBlockedStatesTest, "RobotRoguelite.UAFProef.Counter.BlockedStates", RRUAFProefTestFlags)
bool FRRUAFProefCounterBlockedStatesTest::RunTest(const FString& Parameters)
{
	return CounterBlockedStates(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefCounterReactionOfEnemyTest, "RobotRoguelite.UAFProef.Counter.ReactionOfEnemy", RRUAFProefTestFlags)
bool FRRUAFProefCounterReactionOfEnemyTest::RunTest(const FString& Parameters)
{
	return CounterReactionOfEnemy(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealEnemyBlueprintIsCompleteTest, "RobotRoguelite.UAFProef.Enemy.RealEnemyBlueprintIsComplete", RRUAFProefTestFlags)
bool FRRUAFProefRealEnemyBlueprintIsCompleteTest::RunTest(const FString& Parameters)
{
	return RealEnemyBlueprintIsComplete(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealPlayerCounterSetupIsCompleteTest, "RobotRoguelite.UAFProef.Counter.RealPlayerCounterSetupIsComplete", RRUAFProefTestFlags)
bool FRRUAFProefRealPlayerCounterSetupIsCompleteTest::RunTest(const FString& Parameters)
{
	return RealPlayerCounterSetupIsComplete(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealEnemyAttackHitsPlayerTest, "RobotRoguelite.UAFProef.Enemy.RealEnemyAttackHitsPlayer", RRUAFProefTestFlags)
bool FRRUAFProefRealEnemyAttackHitsPlayerTest::RunTest(const FString& Parameters)
{
	return RealEnemyAttackHitsPlayer(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealCounterConnectsTest, "RobotRoguelite.UAFProef.Counter.RealCounterConnects", RRUAFProefTestFlags)
bool FRRUAFProefRealCounterConnectsTest::RunTest(const FString& Parameters)
{
	return RealCounterConnects(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealPlayerHitsCirclingEnemyTest, "RobotRoguelite.UAFProef.Enemy.RealPlayerHitsCirclingEnemy", RRUAFProefTestFlags)
bool FRRUAFProefRealPlayerHitsCirclingEnemyTest::RunTest(const FString& Parameters)
{
	return RealPlayerHitsCirclingEnemy(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealDefeatMovesAndRecoversTest, "RobotRoguelite.UAFProef.Hit.RealDefeatMovesAndRecovers", RRUAFProefTestFlags)
bool FRRUAFProefRealDefeatMovesAndRecoversTest::RunTest(const FString& Parameters)
{
	return RealDefeatMovesAndRecovers(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealEarlyTurnOnTargetSwitchTest, "RobotRoguelite.UAFProef.Attack.RealEarlyTurnOnTargetSwitch", RRUAFProefTestFlags)
bool FRRUAFProefRealEarlyTurnOnTargetSwitchTest::RunTest(const FString& Parameters)
{
	return RealEarlyTurnOnTargetSwitch(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefEnemyMissEndsWarningTest, "RobotRoguelite.UAFProef.Enemy.MissEndsWarning", RRUAFProefTestFlags)
bool FRRUAFProefEnemyMissEndsWarningTest::RunTest(const FString& Parameters)
{
	return EnemyMissEndsWarning(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefRealCounterDuringLungeTest, "RobotRoguelite.UAFProef.Counter.RealCounterDuringLunge", RRUAFProefTestFlags)
bool FRRUAFProefRealCounterDuringLungeTest::RunTest(const FString& Parameters)
{
	return RealCounterDuringLunge(*this, UAFCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRUAFProefPoseMatchesTest, "RobotRoguelite.UAFProef.Attack.PoseMatchesAnimBlueprint", RRUAFProefTestFlags)
bool FRRUAFProefPoseMatchesTest::RunTest(const FString& Parameters)
{
	// Drie keer dezelfde aanval: op UAF, op een Animation Blueprint die hetzelfde doet als de anim tree (blend space en
	// montageslot), en op het personage van de game, dat Motion Matching speelt met voet-IK (Foot Placement en Leg IK)
	// erachter. Die voet-IK staat tijdens een aanval uit via de curve DisableFootIK in de montage, dus op vol gewicht moet
	// ook dat personage gelijk zijn.
	TArray<FAttackFrame> UAFFrames;
	TArray<FAttackFrame> ComparisonFrames;
	TArray<FAttackFrame> GameFrames;
	FFullWeightRange FullWeight;
	if (!RecordWarpedAttack(*this, UAFCharacterClassPath, UAFFrames, &FullWeight)
		|| !RecordWarpedAttack(*this, UAFComparisonCharacterClassPath, ComparisonFrames)
		|| !RecordWarpedAttack(*this, PlayerCharacterClassPath, GameFrames))
	{
		return false;
	}

	TestEqual(TEXT("De aanval duurt op UAF even lang als met de vergelijkbare Animation Blueprint"), UAFFrames.Num(), ComparisonFrames.Num());
	TestEqual(TEXT("De aanval duurt op UAF even lang als op het personage van de game"), UAFFrames.Num(), GameFrames.Num());

	const FPoseDifference Comparison = ComparePoses(ComparisonFrames, UAFFrames, FullWeight);
	const FPoseDifference Game = ComparePoses(GameFrames, UAFFrames, FullWeight);

	double MaxRootOffset = 0.0;
	double MaxHandTravel = 0.0;
	for (const FAttackFrame& Frame : UAFFrames)
	{
		MaxRootOffset = FMath::Max(MaxRootOffset, Frame.Root.Size());
		MaxHandTravel = FMath::Max(MaxHandTravel, FVector::Dist(Frame.Hand, UAFFrames[0].Hand));
	}

	AddInfo(FString::Printf(TEXT("Houdingen vergeleken van %.3f tot %.3f s in de montage."), FullWeight.Start, FullWeight.End));
	AddInfo(FString::Printf(TEXT("UAF tegenover de vergelijkbare Animation Blueprint: plaats %.2f cm, draaiing %.2f graden, montage %.3f s. Houding over %d frames: hand %.2f, hoofd %.2f, bekken %.2f, voet %.2f cm."),
		Comparison.Location, Comparison.Yaw, Comparison.MontagePosition, Comparison.ComparedPoses, Comparison.Hand, Comparison.Head, Comparison.Pelvis, Comparison.Foot));
	AddInfo(FString::Printf(TEXT("UAF tegenover het personage van de game (voet-IK uit tijdens de aanval): plaats %.2f cm, draaiing %.2f graden. Houding over %d frames: hand %.2f en hoofd %.2f cm ten opzichte van het bekken, bekken %.2f, voet %.2f cm."),
		Game.Location, Game.Yaw, Game.ComparedPoses, Game.HandFromPelvis, Game.HeadFromPelvis, Game.Pelvis, Game.Foot));

	// De root motion verplaatst de capsule. Zou UAF ze ook in de pose laten zitten, dan liep de mesh voor de capsule uit.
	TestTrue(TEXT("Het root-bot van het UAF-personage blijft onder de capsule"), MaxRootOffset < 1.0);
	TestTrue(TEXT("De arm van het UAF-personage slaat echt"), MaxHandTravel > 30.0);

	// Tegenover een Animation Blueprint die hetzelfde doet, moet alles gelijk zijn: het pad, de montage en het hele lichaam.
	TestTrue(TEXT("Er zijn houdingen op vol gewicht vergeleken"), Comparison.ComparedPoses > 10);
	TestTrue(TEXT("Het UAF-personage volgt hetzelfde pad naar de pop"), Comparison.Location < 1.0);
	TestTrue(TEXT("Het UAF-personage draait even ver"), Comparison.Yaw < 1.0);
	TestTrue(TEXT("De montage staat elke frame op dezelfde plek"), Comparison.MontagePosition < 0.001);
	TestTrue(TEXT("De hand staat op dezelfde plek"), Comparison.Hand < 1.0);
	TestTrue(TEXT("Het hoofd staat op dezelfde plek"), Comparison.Head < 1.0);
	TestTrue(TEXT("Het bekken staat op dezelfde plek"), Comparison.Pelvis < 1.0);
	TestTrue(TEXT("De voet staat op dezelfde plek"), Comparison.Foot < 1.0);

	// Tijdens de aanval zet de curve DisableFootIK de voet-IK van het personage van de game uit. Op vol gewicht staat het
	// dan net zo als het UAF-personage, ook bekken en voeten.
	TestTrue(TEXT("Er zijn houdingen op vol gewicht vergeleken met het personage van de game"), Game.ComparedPoses > 10);
	TestTrue(TEXT("Het UAF-personage volgt hetzelfde pad als het personage van de game"), Game.Location < 1.0 && Game.Yaw < 1.0);
	TestTrue(TEXT("Hand en hoofd staan ten opzichte van het bekken waar ze bij het personage van de game staan"), Game.HandFromPelvis < 1.0 && Game.HeadFromPelvis < 1.0);
	TestTrue(TEXT("Tijdens de aanval staat het bekken waar het bij het personage van de game staat"), Game.Pelvis < 1.0);
	TestTrue(TEXT("Tijdens de aanval staat de voet waar hij bij het personage van de game staat"), Game.Foot < 1.0);

	// Buiten een aanval werkt de voet-IK wel. Tot de speler Motion Matching kreeg, liet de Control Rig van ABP_Unarmed het
	// bekken in rust 3 cm zakken; nu zetten Foot Placement en Leg IK de voeten neer, op een andere stilstaande animatie
	// (die van GASP). Het verschil met het vergelijkingspersonage (zonder voet-IK) wordt gemeld; het personage van de game
	// moet rechtop blijven staan, want Foot Placement mag het bekken ver verplaatsen (MaxOffset 250 cm, zoals in GASP).
	FVector GamePelvisAtRest;
	FVector ComparisonPelvisAtRest;
	if (!MeasurePelvisAtRest(*this, PlayerCharacterClassPath, GamePelvisAtRest) || !MeasurePelvisAtRest(*this, UAFComparisonCharacterClassPath, ComparisonPelvisAtRest))
	{
		return false;
	}
	const double PelvisDropAtRest = ComparisonPelvisAtRest.Z - GamePelvisAtRest.Z;
	AddInfo(FString::Printf(TEXT("In rust staat het bekken van het personage van de game %.2f cm lager dan bij het vergelijkingspersonage (%.2f tegenover %.2f cm)."),
		PelvisDropAtRest, GamePelvisAtRest.Z, ComparisonPelvisAtRest.Z));
	TestTrue(TEXT("In rust staat het personage van de game rechtop (bekken minder dan 5 cm van het vergelijkingspersonage)"), FMath::Abs(PelvisDropAtRest) < 5.0);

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
