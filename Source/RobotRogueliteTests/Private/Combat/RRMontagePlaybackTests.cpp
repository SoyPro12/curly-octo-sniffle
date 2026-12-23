#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Combat/RRMontagePlayback.h"
#include "Combat/RRTrainingDummy.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Misc/AutomationTest.h"
#include "RRTestWorld.h"
#include "UObject/Package.h"
#include "UObject/StrongObjectPtr.h"

#if WITH_DEV_AUTOMATION_TESTS

// RRMontagePlayback is de naad tussen de gamemodule en de animatie-instantie. Deze tests leggen vast wat het
// combat-component en de trainingspop ervan verwachten. Dat de combat zelf door de naad blijft werken, bewaken de
// scenario's in RRCombatTestScene.cpp, op de Animation Blueprint en op UAF.

namespace
{
	constexpr EAutomationTestFlags RRMontagePlaybackTestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	constexpr float PlaybackTestFrameTime = 1.f / 60.f;

	/** Een pop met de mesh van de mannequin en een kale AnimInstance: geen anim graph, wel montages (zoals op UAF). */
	struct FPlaybackScene
	{
		FRRTestWorld TestWorld;
		USkeletalMeshComponent* Mesh = nullptr;
		const UAnimMontage* Source = nullptr;
		TArray<TStrongObjectPtr<UAnimMontage>> Keep;

		bool Setup(FAutomationTestBase& Test)
		{
			ARRTrainingDummy* Dummy = TestWorld.SpawnActor<ARRTrainingDummy>(ARRTrainingDummy::StaticClass(), FVector(0.0, 0.0, 100.0));
			USkeletalMesh* Manny = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
			Source = LoadObject<UAnimMontage>(nullptr, TEXT("/Game/Combat/Animations/AM_Attack_01.AM_Attack_01"));
			if (!Test.TestNotNull(TEXT("De pop spawnt"), Dummy) || !Test.TestNotNull(TEXT("De mannequin-mesh laadt"), Manny) || !Test.TestNotNull(TEXT("De aanvalsmontage laadt"), Source))
			{
				return false;
			}

			Mesh = Dummy->GetMesh();
			Mesh->SetSkeletalMeshAsset(Manny);
			Mesh->SetAnimInstanceClass(UAnimInstance::StaticClass());
			return Test.TestNotNull(TEXT("De mesh heeft een animatie-instantie"), Mesh->GetAnimInstance());
		}

		/** Een eigen kopie van de aanvalsmontage, zodat een test haar snelheid kan wijzigen zonder het asset te raken. */
		UAnimMontage* CopyMontage(const TCHAR* Name)
		{
			UAnimMontage* Montage = DuplicateObject<UAnimMontage>(Source, GetTransientPackage(), MakeUniqueObjectName(GetTransientPackage(), UAnimMontage::StaticClass(), Name));
			Keep.Emplace(Montage);
			return Montage;
		}

		void TickSeconds(float Seconds) { TestWorld.Tick(FMath::CeilToInt(Seconds / PlaybackTestFrameTime), PlaybackTestFrameTime); }
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRMontagePlaybackMissingPartsTest, "RobotRoguelite.Combat.MontagePlayback.ToleratesMissingParts", RRMontagePlaybackTestFlags)
bool FRRMontagePlaybackMissingPartsTest::RunTest(const FString& Parameters)
{
	FRRTestWorld TestWorld;
	UAnimMontage* Montage = LoadObject<UAnimMontage>(nullptr, TEXT("/Game/Combat/Animations/AM_Attack_01.AM_Attack_01"));
	ARRTrainingDummy* Dummy = TestWorld.SpawnActor<ARRTrainingDummy>(ARRTrainingDummy::StaticClass(), FVector(0.0, 0.0, 100.0));
	if (!TestNotNull(TEXT("De aanvalsmontage laadt"), Montage) || !TestNotNull(TEXT("De pop spawnt"), Dummy))
	{
		return false;
	}

	int32 FinishedCount = 0;
	const FRRMontageFinished OnFinished = FRRMontageFinished::CreateLambda([&FinishedCount](UAnimMontage*, bool) { ++FinishedCount; });

	// Zonder mesh.
	TestFalse(TEXT("Zonder mesh kan er niets spelen"), RRMontagePlayback::CanPlay(nullptr));
	const FRRMontagePlayback WithoutMesh = RRMontagePlayback::Play(nullptr, Montage);
	TestFalse(TEXT("Zonder mesh start de montage niet"), WithoutMesh.bStarted);
	TestEqual(TEXT("Zonder mesh is de duur nul"), WithoutMesh.Duration, 0.f);
	TestEqual(TEXT("Zonder mesh is er geen afspeelbeurt"), WithoutMesh.PlaybackId, static_cast<int32>(INDEX_NONE));
	TestFalse(TEXT("Zonder mesh speelt er niets"), RRMontagePlayback::IsPlaying(nullptr, Montage, 0));
	RRMontagePlayback::Stop(nullptr, Montage);
	RRMontagePlayback::NotifyWhenFinished(nullptr, Montage, OnFinished);

	// Een mesh zonder animatie-instantie, zoals het UAF-personage in zijn eerste frames. De pop van de C++-klasse heeft
	// geen mesh-asset en geen Animation Blueprint.
	USkeletalMeshComponent* Mesh = Dummy->GetMesh();
	if (!TestNotNull(TEXT("De pop heeft een mesh-component"), Mesh) || !TestNull(TEXT("De kale pop heeft geen animatie-instantie"), Mesh->GetAnimInstance()))
	{
		return false;
	}
	TestFalse(TEXT("Zonder animatie-instantie kan er niets spelen"), RRMontagePlayback::CanPlay(Mesh));
	TestFalse(TEXT("Zonder animatie-instantie start de montage niet"), RRMontagePlayback::Play(Mesh, Montage).bStarted);
	TestFalse(TEXT("Zonder animatie-instantie speelt er niets"), RRMontagePlayback::IsPlaying(Mesh, Montage, 0));
	RRMontagePlayback::Stop(Mesh, Montage);
	RRMontagePlayback::NotifyWhenFinished(Mesh, Montage, OnFinished);

	// Met een animatie-instantie, zonder montage.
	USkeletalMesh* Manny = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	if (!TestNotNull(TEXT("De mannequin-mesh laadt"), Manny))
	{
		return false;
	}
	Mesh->SetSkeletalMeshAsset(Manny);
	Mesh->SetAnimInstanceClass(UAnimInstance::StaticClass());
	TestTrue(TEXT("Met een animatie-instantie kan er een montage spelen"), RRMontagePlayback::CanPlay(Mesh));
	const FRRMontagePlayback WithoutMontage = RRMontagePlayback::Play(Mesh, nullptr);
	TestFalse(TEXT("Zonder montage start er niets"), WithoutMontage.bStarted);
	TestEqual(TEXT("Zonder montage is er geen afspeelbeurt"), WithoutMontage.PlaybackId, static_cast<int32>(INDEX_NONE));
	TestFalse(TEXT("Zonder montage speelt er niets"), RRMontagePlayback::IsPlaying(Mesh, nullptr, 0));
	RRMontagePlayback::Stop(Mesh, nullptr);
	RRMontagePlayback::NotifyWhenFinished(Mesh, nullptr, OnFinished);

	// Een montage die nooit gestart is.
	TestFalse(TEXT("Een montage die niet gestart is, speelt niet"), RRMontagePlayback::IsPlaying(Mesh, Montage, 0));
	TestFalse(TEXT("Zonder afspeelbeurt speelt er niets"), RRMontagePlayback::IsPlaying(Mesh, Montage, INDEX_NONE));
	RRMontagePlayback::Stop(Mesh, Montage);

	TestWorld.Tick(5);
	TestEqual(TEXT("Wie niets startte, krijgt geen melding"), FinishedCount, 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRMontagePlaybackPlayAndStopTest, "RobotRoguelite.Combat.MontagePlayback.PlaysStopsAndReports", RRMontagePlaybackTestFlags)
bool FRRMontagePlaybackPlayAndStopTest::RunTest(const FString& Parameters)
{
	FPlaybackScene Scene;
	if (!Scene.Setup(*this))
	{
		return false;
	}
	USkeletalMeshComponent* Mesh = Scene.Mesh;
	const UAnimInstance* AnimInstance = Mesh->GetAnimInstance();
	UAnimMontage* Montage = Scene.CopyMontage(TEXT("PlaybackMontage"));

	// Een eigen, lange blend-out op de kopie: zo is te zien dat Stop de montage laat uitfaden en ze niet afkapt.
	constexpr float BlendOutTime = 0.3f;
	Montage->BlendOut.SetBlendTime(BlendOutTime);

	const FRRMontagePlayback Playback = RRMontagePlayback::Play(Mesh, Montage);
	if (!TestTrue(TEXT("De montage start"), Playback.bStarted))
	{
		return false;
	}
	TestEqual(TEXT("Op haar eigen snelheid duurt de montage haar lengte"), Playback.Duration, Montage->GetPlayLength() / Montage->RateScale, 0.001f);
	TestNotEqual(TEXT("De montage heeft een afspeelbeurt"), Playback.PlaybackId, static_cast<int32>(INDEX_NONE));
	TestTrue(TEXT("De afspeelbeurt speelt"), RRMontagePlayback::IsPlaying(Mesh, Montage, Playback.PlaybackId));
	TestFalse(TEXT("Een ander nummer is een andere afspeelbeurt"), RRMontagePlayback::IsPlaying(Mesh, Montage, Playback.PlaybackId + 1));
	TestTrue(TEXT("De animatie-instantie speelt de montage"), AnimInstance->Montage_IsActive(Montage));

	int32 FinishedCount = 0;
	int32 InterruptedCount = 0;
	RRMontagePlayback::NotifyWhenFinished(Mesh, Montage, FRRMontageFinished::CreateLambda([&FinishedCount, &InterruptedCount, Montage, this](UAnimMontage* Finished, bool bInterrupted) {
		++FinishedCount;
		InterruptedCount += bInterrupted ? 1 : 0;
		TestTrue(TEXT("De melding noemt de montage"), Finished == Montage);
	}));

	Scene.TickSeconds(0.2f);
	TestTrue(TEXT("De montage loopt"), AnimInstance->Montage_GetPosition(Montage) > 0.1f);
	TestEqual(TEXT("Een lopende montage meldt niets"), FinishedCount, 0);

	// Stoppen: de melding van het uitfaden komt meteen, die van het einde na de blend-out.
	RRMontagePlayback::Stop(Mesh, Montage);
	TestFalse(TEXT("Een montage die uitfaadt, speelt niet meer"), RRMontagePlayback::IsPlaying(Mesh, Montage, Playback.PlaybackId));
	TestEqual(TEXT("Het uitfaden is gemeld"), FinishedCount, 1);
	Scene.TickSeconds(BlendOutTime / 3.f);
	TestEqual(TEXT("Tijdens haar blend-out is de montage nog niet gedaan"), FinishedCount, 1);
	Scene.TickSeconds(BlendOutTime + 0.2f);
	TestEqual(TEXT("Het einde is gemeld"), FinishedCount, 2);
	TestEqual(TEXT("Beide meldingen zeggen dat de montage afgebroken is"), InterruptedCount, 2);

	// Nog eens stoppen doet niets.
	RRMontagePlayback::Stop(Mesh, Montage);
	Scene.TickSeconds(0.1f);
	TestEqual(TEXT("Een gestopte montage meldt niets meer"), FinishedCount, 2);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRMontagePlaybackSameMontageTwiceTest, "RobotRoguelite.Combat.MontagePlayback.SameMontageTwice", RRMontagePlaybackTestFlags)
bool FRRMontagePlaybackSameMontageTwiceTest::RunTest(const FString& Parameters)
{
	FPlaybackScene Scene;
	if (!Scene.Setup(*this))
	{
		return false;
	}
	USkeletalMeshComponent* Mesh = Scene.Mesh;
	UAnimMontage* Montage = Scene.CopyMontage(TEXT("PlaybackMontage"));

	const FRRMontagePlayback First = RRMontagePlayback::Play(Mesh, Montage);
	int32 FirstFinished = 0;
	RRMontagePlayback::NotifyWhenFinished(Mesh, Montage, FRRMontageFinished::CreateLambda([&FirstFinished](UAnimMontage*, bool) { ++FirstFinished; }));
	Scene.TickSeconds(0.2f);

	// Dezelfde montage opnieuw, terwijl de eerste beurt nog loopt: een nieuwe beurt met een eigen nummer en eigen meldingen.
	const FRRMontagePlayback Second = RRMontagePlayback::Play(Mesh, Montage);
	int32 SecondFinished = 0;
	RRMontagePlayback::NotifyWhenFinished(Mesh, Montage, FRRMontageFinished::CreateLambda([&SecondFinished](UAnimMontage*, bool) { ++SecondFinished; }));
	if (!TestTrue(TEXT("Beide beurten starten"), First.bStarted && Second.bStarted))
	{
		return false;
	}
	TestNotEqual(TEXT("De tweede beurt heeft een ander nummer"), Second.PlaybackId, First.PlaybackId);
	TestFalse(TEXT("De eerste beurt speelt niet meer"), RRMontagePlayback::IsPlaying(Mesh, Montage, First.PlaybackId));
	TestTrue(TEXT("De tweede beurt speelt"), RRMontagePlayback::IsPlaying(Mesh, Montage, Second.PlaybackId));
	TestEqual(TEXT("De eerste beurt meldde haar uitfaden toen de tweede startte"), FirstFinished, 1);
	TestEqual(TEXT("De tweede beurt meldt nog niets"), SecondFinished, 0);

	// Een montage die door een nieuwe in dezelfde groep gestopt wordt, faadt uit met de blend-in van die nieuwe en niet
	// met haar eigen blend-out (UAnimInstance::Montage_PlayInternal geeft de blend-in door aan StopAllMontagesByGroupName).
	Scene.TickSeconds(FMath::Max(Montage->GetDefaultBlendInTime(), Montage->GetDefaultBlendOutTime()) + 0.2f);
	TestEqual(TEXT("De eerste beurt meldde haar einde"), FirstFinished, 2);
	TestEqual(TEXT("De meldingen van de eerste beurt komen niet bij de tweede"), SecondFinished, 0);
	TestTrue(TEXT("De tweede beurt speelt door"), RRMontagePlayback::IsPlaying(Mesh, Montage, Second.PlaybackId));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRMontagePlaybackDurationTest, "RobotRoguelite.Combat.MontagePlayback.DurationAndFailedStart", RRMontagePlaybackTestFlags)
bool FRRMontagePlaybackDurationTest::RunTest(const FString& Parameters)
{
	FPlaybackScene Scene;
	if (!Scene.Setup(*this))
	{
		return false;
	}
	USkeletalMeshComponent* Mesh = Scene.Mesh;

	// Halve snelheid: de duur is de lengte gedeeld door de snelheid.
	UAnimMontage* Slow = Scene.CopyMontage(TEXT("PlaybackSlow"));
	Slow->RateScale = 0.5f;
	const FRRMontagePlayback SlowPlayback = RRMontagePlayback::Play(Mesh, Slow);
	TestTrue(TEXT("De trage montage start"), SlowPlayback.bStarted);
	TestEqual(TEXT("Op halve snelheid duurt ze twee keer zo lang"), SlowPlayback.Duration, Slow->GetPlayLength() * 2.f, 0.001f);

	// Een montage zonder lengte kan niet spelen, en laat de lopende montage met rust.
	TStrongObjectPtr<UAnimMontage> Empty(NewObject<UAnimMontage>(GetTransientPackage()));
	const FRRMontagePlayback EmptyPlayback = RRMontagePlayback::Play(Mesh, Empty.Get());
	TestFalse(TEXT("Een montage zonder lengte start niet"), EmptyPlayback.bStarted);
	TestEqual(TEXT("Wat niet start, heeft geen duur"), EmptyPlayback.Duration, 0.f);
	TestEqual(TEXT("Wat niet start, heeft geen afspeelbeurt"), EmptyPlayback.PlaybackId, static_cast<int32>(INDEX_NONE));
	TestTrue(TEXT("De lopende montage speelt door"), RRMontagePlayback::IsPlaying(Mesh, Slow, SlowPlayback.PlaybackId));

	// Een montage met twee sporen op hetzelfde slot heeft geen geldig slot: de engine waarschuwt en speelt ze niet.
	UAnimMontage* DoubleSlot = Scene.CopyMontage(TEXT("PlaybackDoubleSlot"));
	if (!TestTrue(TEXT("De aanvalsmontage heeft een slotspoor"), DoubleSlot->SlotAnimTracks.Num() > 0))
	{
		return false;
	}
	const FSlotAnimationTrack SecondTrack = DoubleSlot->SlotAnimTracks[0];
	DoubleSlot->SlotAnimTracks.Add(SecondTrack);
	AddExpectedMessage(TEXT("not properly setup"), ELogVerbosity::Warning, EAutomationExpectedMessageFlags::Contains, 1, false);
	const FRRMontagePlayback DoubleSlotPlayback = RRMontagePlayback::Play(Mesh, DoubleSlot);
	TestFalse(TEXT("Een montage zonder geldig slot start niet"), DoubleSlotPlayback.bStarted);
	TestEqual(TEXT("Zonder geldig slot is er geen afspeelbeurt"), DoubleSlotPlayback.PlaybackId, static_cast<int32>(INDEX_NONE));
	TestTrue(TEXT("De lopende montage speelt nog altijd door"), RRMontagePlayback::IsPlaying(Mesh, Slow, SlowPlayback.PlaybackId));

	// Snelheid nul: de montage speelt en duurt oneindig lang. Het combat-component zet zijn timers dan op een andere duur.
	UAnimMontage* Frozen = Scene.CopyMontage(TEXT("PlaybackFrozen"));
	Frozen->RateScale = 0.f;
	const FRRMontagePlayback FrozenPlayback = RRMontagePlayback::Play(Mesh, Frozen);
	TestTrue(TEXT("Een montage met snelheid nul start"), FrozenPlayback.bStarted);
	TestFalse(TEXT("Een montage met snelheid nul duurt oneindig lang"), FMath::IsFinite(FrozenPlayback.Duration));
	TestTrue(TEXT("Ze speelt"), RRMontagePlayback::IsPlaying(Mesh, Frozen, FrozenPlayback.PlaybackId));
	return true;
}

#endif
