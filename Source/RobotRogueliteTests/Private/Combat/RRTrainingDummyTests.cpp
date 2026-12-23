#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Combat/RRCombatTarget.h"
#include "Combat/RRHealthComponent.h"
#include "Combat/RRHealthTestListener.h"
#include "Combat/RRHitReaction.h"
#include "Combat/RRTestCombatTarget.h"
#include "Combat/RRTrainingDummy.h"
#include "Misc/AutomationTest.h"
#include "RRTestWorld.h"
#include "UObject/Package.h"
#include "UObject/StrongObjectPtr.h"
#include "UObject/UnrealType.h"

#if WITH_DEV_AUTOMATION_TESTS

// De pop van deze tests is de C++-klasse zonder mesh-asset en zonder Animation Blueprint: ze speelt dus geen montages.
// Welke montage ze zou spelen, is daarom los te testen van het afspelen. Dat de montages echt spelen op BP_TrainingDummy,
// testen de scenario's op de echte assets in RRCombatTestScene.cpp (RealComboHitsDummy, RealDummyDefeatedAndRecovers).

namespace
{
	constexpr EAutomationTestFlags RRDummyTestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	constexpr float DummyTestFrameTime = 1.f / 60.f;

	using FMontageMap = TMap<ERRHitDirection, TObjectPtr<UAnimMontage>>;

	/**
	 * De montagelijst PropertyName van de pop. De lijsten zijn EditDefaultsOnly en worden in de Blueprint gevuld; de test
	 * zet ze via reflectie. Zo bewaakt hij ook de namen waar BP_TrainingDummy naar verwijst.
	 */
	FMontageMap* FindMontageMap(FAutomationTestBase& Test, ARRTrainingDummy& Dummy, const TCHAR* PropertyName)
	{
		const FMapProperty* Property = FindFProperty<FMapProperty>(ARRTrainingDummy::StaticClass(), PropertyName);
		if (!Test.TestNotNull(*FString::Printf(TEXT("De pop heeft de montagelijst %s"), PropertyName), Property))
		{
			return nullptr;
		}
		return Property->ContainerPtrToValuePtr<FMontageMap>(&Dummy);
	}

	float* FindRecoverDelay(FAutomationTestBase& Test, ARRTrainingDummy& Dummy)
	{
		const FFloatProperty* Property = FindFProperty<FFloatProperty>(ARRTrainingDummy::StaticClass(), TEXT("RecoverDelay"));
		if (!Test.TestNotNull(TEXT("De pop heeft RecoverDelay"), Property))
		{
			return nullptr;
		}
		return Property->ContainerPtrToValuePtr<float>(&Dummy);
	}

	/** Een slag van een aanvaller op AttackerOffset van de pop: de slag beweegt van de aanvaller naar de pop. */
	FRRHitInfo MakeHitFrom(const ARRTrainingDummy& Dummy, AActor* Attacker, const FVector& AttackerOffset, float Damage)
	{
		FRRHitInfo Hit;
		Hit.Instigator = Attacker;
		Hit.Damage = Damage;
		Hit.StrikeDirection = (-AttackerOffset).GetSafeNormal2D();
		Hit.HitLocation = Dummy.GetActorLocation() + AttackerOffset.GetSafeNormal2D() * 40.0;
		return Hit;
	}

	/** Wereld met een pop op de oorsprong, kijkend langs +X, en een aanvaller ervoor. */
	struct FDummyScene
	{
		FRRTestWorld TestWorld;
		ARRTrainingDummy* Dummy = nullptr;
		AActor* Attacker = nullptr;
		TStrongObjectPtr<URRHealthTestListener> Events;

		bool Setup(FAutomationTestBase& Test)
		{
			Dummy = TestWorld.SpawnActor<ARRTrainingDummy>(ARRTrainingDummy::StaticClass(), FVector(0.0, 0.0, 100.0));
			Attacker = TestWorld.SpawnActor<AActor>(AActor::StaticClass(), FVector(150.0, 0.0, 100.0));
			if (!Test.TestNotNull(TEXT("De pop spawnt"), Dummy) || !Test.TestNotNull(TEXT("De aanvaller spawnt"), Attacker) || !Test.TestNotNull(TEXT("De pop heeft levenspunten"), Dummy->GetHealthComponent()))
			{
				return false;
			}
			Events.Reset(NewObject<URRHealthTestListener>(GetTransientPackage()));
			Events->Listen(*Dummy->GetHealthComponent());
			return true;
		}

		URRHealthComponent& Health() const { return *Dummy->GetHealthComponent(); }

		void TickSeconds(float Seconds) { TestWorld.Tick(FMath::CeilToInt(Seconds / DummyTestFrameTime), DummyTestFrameTime); }
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRDummyReceiveHitTest, "RobotRoguelite.Combat.Dummy.ReceiveHitAppliesDamage", RRDummyTestFlags)
bool FRRDummyReceiveHitTest::RunTest(const FString& Parameters)
{
	FDummyScene Scene;
	if (!Scene.Setup(*this))
	{
		return false;
	}
	ARRTrainingDummy* Dummy = Scene.Dummy;
	URRHealthComponent& Health = Scene.Health();
	const float MaxHealth = Health.GetMaxHealth();
	const FVector Front(150.0, 0.0, 0.0);

	TestTrue(TEXT("Een slag op een pop met levenspunten komt aan"), Dummy->ReceiveHit(MakeHitFrom(*Dummy, Scene.Attacker, Front, 30.f)));
	TestEqual(TEXT("De pop verliest de schade van de slag"), Health.GetHealth(), MaxHealth - 30.f);
	TestEqual(TEXT("Eén melding van schade"), Scene.Events->ChangedCount, 1);
	TestEqual(TEXT("De melding draagt de schade"), Scene.Events->LastDelta, -30.f);
	TestTrue(TEXT("De aanvaller is de instigator"), Scene.Events->LastInstigator == Scene.Attacker);

	// Zonder montages en zonder Animation Blueprint speelt er niets, maar de schade telt wel.
	TestTrue(TEXT("Een slag zonder schade komt ook aan"), Dummy->ReceiveHit(MakeHitFrom(*Dummy, Scene.Attacker, Front, 0.f)));
	TestEqual(TEXT("Een slag zonder schade kost niets"), Health.GetHealth(), MaxHealth - 30.f);

	TestTrue(TEXT("De laatste slag komt aan"), Dummy->ReceiveHit(MakeHitFrom(*Dummy, Scene.Attacker, Front, MaxHealth)));
	TestTrue(TEXT("De pop is verslagen"), Health.IsDefeated());
	TestTrue(TEXT("De aanvaller heeft haar verslagen"), Scene.Events->DefeatedBy == Scene.Attacker);
	TestFalse(TEXT("Een verslagen pop is geen doelwit"), Dummy->CanBeTargetedBy(*Scene.Attacker));

	const int32 ChangedBefore = Scene.Events->ChangedCount;
	TestFalse(TEXT("Een slag op een verslagen pop komt niet aan"), Dummy->ReceiveHit(MakeHitFrom(*Dummy, Scene.Attacker, Front, 10.f)));
	TestEqual(TEXT("Een verslagen pop meldt niets meer"), Scene.Events->ChangedCount, ChangedBefore);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRDummyMontagePerSideTest, "RobotRoguelite.Combat.Dummy.MontagePerSide", RRDummyTestFlags)
bool FRRDummyMontagePerSideTest::RunTest(const FString& Parameters)
{
	FDummyScene Scene;
	if (!Scene.Setup(*this))
	{
		return false;
	}
	ARRTrainingDummy* Dummy = Scene.Dummy;
	FMontageMap* Reactions = FindMontageMap(*this, *Dummy, TEXT("HitReactionMontages"));
	FMontageMap* Defeats = FindMontageMap(*this, *Dummy, TEXT("DefeatMontages"));
	if (!Reactions || !Defeats)
	{
		return false;
	}

	TArray<TStrongObjectPtr<UAnimMontage>> Keep;
	const auto MakeMontage = [&Keep](const TCHAR* Name) {
		UAnimMontage* Montage = NewObject<UAnimMontage>(GetTransientPackage(), MakeUniqueObjectName(GetTransientPackage(), UAnimMontage::StaticClass(), Name));
		Keep.Emplace(Montage);
		return Montage;
	};

	// De pop kijkt langs +X. Een aanvaller voor haar staat op +X, haar rechterkant is +Y.
	AActor* Attacker = Scene.Attacker;
	const FRRHitInfo FromFront = MakeHitFrom(*Dummy, Attacker, FVector(150.0, 0.0, 0.0), 10.f);
	const FRRHitInfo FromBehind = MakeHitFrom(*Dummy, Attacker, FVector(-150.0, 0.0, 0.0), 10.f);
	const FRRHitInfo FromLeft = MakeHitFrom(*Dummy, Attacker, FVector(0.0, -150.0, 0.0), 10.f);
	const FRRHitInfo FromRight = MakeHitFrom(*Dummy, Attacker, FVector(0.0, 150.0, 0.0), 10.f);

	TestNull(TEXT("Zonder montages kiest de pop geen reactie"), Dummy->ChooseReactionMontage(FromFront, false));
	TestNull(TEXT("Zonder montages kiest de pop geen nederlaag"), Dummy->ChooseReactionMontage(FromFront, true));

	UAnimMontage* ReactFront = MakeMontage(TEXT("ReactFront"));
	UAnimMontage* ReactBack = MakeMontage(TEXT("ReactBack"));
	Reactions->Add(ERRHitDirection::Front, ReactFront);
	Reactions->Add(ERRHitDirection::Back, ReactBack);

	TestTrue(TEXT("Een slag van voor speelt de reactie van voor"), Dummy->ChooseReactionMontage(FromFront, false) == ReactFront);
	TestTrue(TEXT("Een slag van achter speelt de reactie van achter"), Dummy->ChooseReactionMontage(FromBehind, false) == ReactBack);
	TestTrue(TEXT("Een slag van links zonder eigen reactie speelt die van voor"), Dummy->ChooseReactionMontage(FromLeft, false) == ReactFront);
	TestTrue(TEXT("Een slag van rechts zonder eigen reactie speelt die van voor"), Dummy->ChooseReactionMontage(FromRight, false) == ReactFront);
	TestNull(TEXT("De reacties tellen niet als nederlaag"), Dummy->ChooseReactionMontage(FromBehind, true));

	UAnimMontage* DefeatFront = MakeMontage(TEXT("DefeatFront"));
	UAnimMontage* DefeatBack = MakeMontage(TEXT("DefeatBack"));
	UAnimMontage* DefeatLeft = MakeMontage(TEXT("DefeatLeft"));
	UAnimMontage* DefeatRight = MakeMontage(TEXT("DefeatRight"));
	Defeats->Add(ERRHitDirection::Back, DefeatBack);

	TestNull(TEXT("Zonder nederlaag van voor valt een slag van voor op niets terug"), Dummy->ChooseReactionMontage(FromFront, true));
	TestNull(TEXT("Zonder nederlaag van links of van voor speelt er niets"), Dummy->ChooseReactionMontage(FromLeft, true));
	TestTrue(TEXT("Een nederlaag van achter speelt die van achter"), Dummy->ChooseReactionMontage(FromBehind, true) == DefeatBack);

	Defeats->Add(ERRHitDirection::Front, DefeatFront);
	Defeats->Add(ERRHitDirection::Left, DefeatLeft);
	Defeats->Add(ERRHitDirection::Right, DefeatRight);
	TestTrue(TEXT("Een nederlaag van voor speelt die van voor"), Dummy->ChooseReactionMontage(FromFront, true) == DefeatFront);
	TestTrue(TEXT("Een nederlaag van links speelt die van links"), Dummy->ChooseReactionMontage(FromLeft, true) == DefeatLeft);
	TestTrue(TEXT("Een nederlaag van rechts speelt die van rechts"), Dummy->ChooseReactionMontage(FromRight, true) == DefeatRight);
	TestTrue(TEXT("De nederlagen tellen niet als reactie"), Dummy->ChooseReactionMontage(FromRight, false) == ReactFront);

	// De kant hangt af van waar de pop naar kijkt: omgedraaid is dezelfde slag een slag in de rug.
	Dummy->SetActorRotation(FRotator(0.0, 180.0, 0.0));
	TestTrue(TEXT("Een omgedraaide pop krijgt dezelfde slag in de rug"), Dummy->ChooseReactionMontage(FromFront, false) == ReactBack);
	TestTrue(TEXT("Een omgedraaide pop krijgt een slag van rechts op haar linkerkant"), Dummy->ChooseReactionMontage(FromRight, true) == DefeatLeft);

	// Met montages maar zonder Animation Blueprint telt de schade, ook al speelt er niets.
	const float HealthBefore = Scene.Health().GetHealth();
	TestTrue(TEXT("Een slag komt aan, ook als de montage niet kan spelen"), Dummy->ReceiveHit(FromFront));
	TestEqual(TEXT("De schade telt"), Scene.Health().GetHealth(), HealthBefore - FromFront.Damage);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRDummyPlaysMontagesTest, "RobotRoguelite.Combat.Dummy.PlaysMontages", RRDummyTestFlags)
bool FRRDummyPlaysMontagesTest::RunTest(const FString& Parameters)
{
	FDummyScene Scene;
	if (!Scene.Setup(*this))
	{
		return false;
	}
	ARRTrainingDummy* Dummy = Scene.Dummy;
	FMontageMap* Reactions = FindMontageMap(*this, *Dummy, TEXT("HitReactionMontages"));
	FMontageMap* Defeats = FindMontageMap(*this, *Dummy, TEXT("DefeatMontages"));
	const float* RecoverDelay = FindRecoverDelay(*this, *Dummy);
	USkeletalMesh* Manny = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	const UAnimMontage* Source = LoadObject<UAnimMontage>(nullptr, TEXT("/Game/Combat/Animations/AM_Attack_01.AM_Attack_01"));
	if (!Reactions || !Defeats || !RecoverDelay || !TestNotNull(TEXT("De mannequin-mesh laadt"), Manny) || !TestNotNull(TEXT("De aanvalsmontage laadt"), Source))
	{
		return false;
	}

	// Een pop zonder Animation Blueprint: de mesh van de mannequin met een kale AnimInstance. Die heeft geen anim graph,
	// maar speelt montages wel af (zoals op het UAF-personage). De echte pop krijgt in taak 3 een ABP_TrainingDummy.
	USkeletalMeshComponent* Mesh = Dummy->GetMesh();
	Mesh->SetSkeletalMeshAsset(Manny);
	Mesh->SetAnimInstanceClass(UAnimInstance::StaticClass());
	const UAnimInstance* AnimInstance = Mesh->GetAnimInstance();
	if (!TestNotNull(TEXT("De pop kan montages spelen"), AnimInstance))
	{
		return false;
	}

	// Kopieën van de aanvalsmontage, met root motion: de pop mag er niet door verschuiven.
	TArray<TStrongObjectPtr<UAnimMontage>> Keep;
	const auto CopyMontage = [&Keep, Source](const TCHAR* Name) {
		UAnimMontage* Montage = DuplicateObject<UAnimMontage>(Source, GetTransientPackage(), MakeUniqueObjectName(GetTransientPackage(), UAnimMontage::StaticClass(), Name));
		Keep.Emplace(Montage);
		return Montage;
	};
	UAnimMontage* ReactFront = CopyMontage(TEXT("ReactFront"));
	UAnimMontage* ReactBack = CopyMontage(TEXT("ReactBack"));
	UAnimMontage* DefeatFront = CopyMontage(TEXT("DefeatFront"));
	// Een nederlaagmontage blijft in haar laatste houding staan tot de pop rechtstaat.
	DefeatFront->bEnableAutoBlendOut = false;
	Reactions->Add(ERRHitDirection::Front, ReactFront);
	Reactions->Add(ERRHitDirection::Back, ReactBack);
	Defeats->Add(ERRHitDirection::Front, DefeatFront);

	const FVector StartLocation = Dummy->GetActorLocation();
	const FRotator StartRotation = Dummy->GetActorRotation();

	// Een slag in de rug speelt de reactie van achter.
	TestTrue(TEXT("De slag komt aan"), Dummy->ReceiveHit(MakeHitFrom(*Dummy, Scene.Attacker, FVector(-150.0, 0.0, 0.0), 10.f)));
	TestTrue(TEXT("Na een slag in de rug speelt de reactie van achter"), AnimInstance->Montage_IsActive(ReactBack));
	TestFalse(TEXT("De reactie van voor speelt niet"), AnimInstance->Montage_IsActive(ReactFront));
	Scene.TickSeconds(0.3f);
	TestTrue(TEXT("De reactie speelt echt af"), AnimInstance->Montage_GetPosition(ReactBack) > 0.2f);
	TestEqual(TEXT("Een reactie verplaatst de pop niet"), Dummy->GetActorLocation(), StartLocation);

	// De laatste slag, van voor: de nederlaag van voor speelt en blijft staan.
	TestTrue(TEXT("De laatste slag komt aan"), Dummy->ReceiveHit(MakeHitFrom(*Dummy, Scene.Attacker, FVector(150.0, 0.0, 0.0), Scene.Health().GetMaxHealth())));
	TestTrue(TEXT("De pop is verslagen"), Scene.Health().IsDefeated());
	TestTrue(TEXT("Na de nederlaag speelt de nederlaagmontage"), AnimInstance->Montage_IsActive(DefeatFront));

	const float HoldTime = DefeatFront->GetPlayLength() + 0.5f;
	if (!TestTrue(TEXT("De test wacht langer dan de nederlaagmontage duurt, maar korter dan RecoverDelay"), HoldTime + 0.3f < *RecoverDelay))
	{
		return false;
	}
	Scene.TickSeconds(HoldTime);
	TestTrue(TEXT("De nederlaagmontage blijft staan na haar einde"), AnimInstance->Montage_IsActive(DefeatFront));
	TestTrue(TEXT("De nederlaagmontage is tot haar einde gespeeld"), AnimInstance->Montage_GetPosition(DefeatFront) >= DefeatFront->GetPlayLength() - 0.05f);
	TestTrue(TEXT("De pop ligt nog"), Scene.Health().IsDefeated());
	TestEqual(TEXT("Een nederlaag verplaatst de pop niet"), Dummy->GetActorLocation(), StartLocation);

	// Na RecoverDelay stopt de nederlaagmontage en is de pop weer een doelwit.
	Scene.TickSeconds(*RecoverDelay - HoldTime + 0.2f);
	TestFalse(TEXT("Na RecoverDelay staat de pop weer recht"), Scene.Health().IsDefeated());
	TestFalse(TEXT("Na RecoverDelay stopt de nederlaagmontage"), AnimInstance->Montage_IsActive(DefeatFront));
	TestTrue(TEXT("Na RecoverDelay is de pop weer een doelwit"), Dummy->CanBeTargetedBy(*Scene.Attacker));
	TestEqual(TEXT("De pop staat op dezelfde plek"), Dummy->GetActorLocation(), StartLocation);
	TestEqual(TEXT("De pop kijkt dezelfde kant op"), Dummy->GetActorRotation(), StartRotation);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRDummyDefeatAndRecoverTest, "RobotRoguelite.Combat.Dummy.DefeatAndRecover", RRDummyTestFlags)
bool FRRDummyDefeatAndRecoverTest::RunTest(const FString& Parameters)
{
	{
		FDummyScene Scene;
		if (!Scene.Setup(*this))
		{
			return false;
		}
		ARRTrainingDummy* Dummy = Scene.Dummy;
		const float* RecoverDelay = FindRecoverDelay(*this, *Dummy);
		if (!RecoverDelay)
		{
			return false;
		}
		TestEqual(TEXT("De pop staat standaard na 3 s weer recht"), *RecoverDelay, 3.f);

		const FVector StartLocation = Dummy->GetActorLocation();
		const FRotator StartRotation = Dummy->GetActorRotation();
		const float MaxHealth = Scene.Health().GetMaxHealth();

		Dummy->ReceiveHit(MakeHitFrom(*Dummy, Scene.Attacker, FVector(150.0, 0.0, 0.0), 30.f));
		TestEqual(TEXT("Een reactie verplaatst de pop niet"), Dummy->GetActorLocation(), StartLocation);

		Dummy->ReceiveHit(MakeHitFrom(*Dummy, Scene.Attacker, FVector(150.0, 0.0, 0.0), MaxHealth));
		TestTrue(TEXT("De pop is verslagen"), Scene.Health().IsDefeated());
		TestFalse(TEXT("Een verslagen pop is geen doelwit"), Dummy->CanBeTargetedBy(*Scene.Attacker));

		Scene.TickSeconds(*RecoverDelay - 0.2f);
		TestTrue(TEXT("Voor RecoverDelay blijft de pop liggen"), Scene.Health().IsDefeated());
		TestEqual(TEXT("Een liggende pop verplaatst niet"), Dummy->GetActorLocation(), StartLocation);

		Scene.TickSeconds(0.4f);
		TestFalse(TEXT("Na RecoverDelay staat de pop weer recht"), Scene.Health().IsDefeated());
		TestEqual(TEXT("Na RecoverDelay zijn de levenspunten vol"), Scene.Health().GetHealth(), MaxHealth);
		TestTrue(TEXT("Na RecoverDelay is de pop weer een doelwit"), Dummy->CanBeTargetedBy(*Scene.Attacker));
		TestEqual(TEXT("De pop staat op dezelfde plek"), Dummy->GetActorLocation(), StartLocation);
		TestEqual(TEXT("De pop kijkt dezelfde kant op"), Dummy->GetActorRotation(), StartRotation);

		// Ook een nederlaag zonder slag, bijvoorbeeld door een effect, eindigt met rechtstaan.
		Scene.Health().ApplyHealthChange(Scene.Attacker, -MaxHealth);
		TestTrue(TEXT("De pop is opnieuw verslagen"), Scene.Health().IsDefeated());
		Scene.TickSeconds(*RecoverDelay + 0.2f);
		TestFalse(TEXT("Ook na een nederlaag zonder slag staat de pop weer recht"), Scene.Health().IsDefeated());
	}

	{
		// RecoverDelay 0: de pop blijft liggen.
		FDummyScene Scene;
		if (!Scene.Setup(*this))
		{
			return false;
		}
		float* RecoverDelay = FindRecoverDelay(*this, *Scene.Dummy);
		if (!RecoverDelay)
		{
			return false;
		}
		*RecoverDelay = 0.f;
		Scene.Dummy->ReceiveHit(MakeHitFrom(*Scene.Dummy, Scene.Attacker, FVector(150.0, 0.0, 0.0), Scene.Health().GetMaxHealth()));
		Scene.TickSeconds(5.f);
		TestTrue(TEXT("Met RecoverDelay 0 blijft de pop liggen"), Scene.Health().IsDefeated());
	}

	{
		// Na EndPlay loopt de timer voor het rechtstaan niet door.
		FDummyScene Scene;
		if (!Scene.Setup(*this))
		{
			return false;
		}
		const float* RecoverDelay = FindRecoverDelay(*this, *Scene.Dummy);
		if (!RecoverDelay)
		{
			return false;
		}
		Scene.Dummy->ReceiveHit(MakeHitFrom(*Scene.Dummy, Scene.Attacker, FVector(150.0, 0.0, 0.0), Scene.Health().GetMaxHealth()));
		Scene.Dummy->RouteEndPlay(EEndPlayReason::RemovedFromWorld);
		Scene.TickSeconds(*RecoverDelay + 0.5f);
		TestTrue(TEXT("Na EndPlay staat de pop niet meer recht"), Scene.Health().IsDefeated());
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRDummyTeamRuleTest, "RobotRoguelite.Combat.Dummy.TeamRule", RRDummyTestFlags)
bool FRRDummyTeamRuleTest::RunTest(const FString& Parameters)
{
	FDummyScene Scene;
	if (!Scene.Setup(*this))
	{
		return false;
	}
	ARRTestCombatTarget* Attacker = Scene.TestWorld.SpawnActor<ARRTestCombatTarget>(ARRTestCombatTarget::StaticClass(), FVector(300.0, 0.0, 100.0));
	if (!TestNotNull(TEXT("De aanvaller met een team spawnt"), Attacker))
	{
		return false;
	}

	TestEqual(TEXT("De pop heeft geen team"), RRCombatTeams::GetTeamOf(*Scene.Dummy), ERRCombatTeam::None);
	TestTrue(TEXT("Een aanvaller zonder team mag de pop kiezen"), Scene.Dummy->CanBeTargetedBy(*Attacker));
	Attacker->Team = ERRCombatTeam::Player;
	TestTrue(TEXT("De speler mag de pop kiezen"), Scene.Dummy->CanBeTargetedBy(*Attacker));
	Attacker->Team = ERRCombatTeam::Enemy;
	TestFalse(TEXT("Een vijand mag de pop niet kiezen"), Scene.Dummy->CanBeTargetedBy(*Attacker));

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
