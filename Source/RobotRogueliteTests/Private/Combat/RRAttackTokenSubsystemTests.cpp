#include "Combat/RRAttackTokenSubsystem.h"
#include "Engine/World.h"
#include "Game/RRTestGameMode.h"
#include "GameFramework/Actor.h"
#include "Misc/AutomationTest.h"
#include "RRTestWorld.h"
#include "UObject/UObjectArray.h"
#include "UObject/UObjectGlobals.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	constexpr EAutomationTestFlags RRAttackTokenSubsystemTestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	/** Een kwart seconde per frame: exact voor te stellen, zodat de wereldtijd geen afronding opbouwt. */
	constexpr float TokenQuarterSecond = 0.25f;

	AActor* SpawnTokenHolder(FRRTestWorld& TestWorld)
	{
		return TestWorld.SpawnActor<AActor>(AActor::StaticClass(), FVector::ZeroVector);
	}

	FRRAttackTokenSettings MakeTokenSettings(int32 MaxTokens, float MinTimeBetweenGrants, float HolderCooldown)
	{
		FRRAttackTokenSettings Settings;
		Settings.MaxTokens = MaxTokens;
		Settings.MinTimeBetweenGrants = MinTimeBetweenGrants;
		Settings.HolderCooldown = HolderCooldown;
		return Settings;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackTokenSubsystemWorldTypesTest, "RobotRoguelite.Combat.AttackTokenSubsystem.WorldTypes", RRAttackTokenSubsystemTestFlags)
bool FRRAttackTokenSubsystemWorldTypesTest::RunTest(const FString& Parameters)
{
	const auto ExistsIn = [](EWorldType::Type WorldType) {
		UWorld* World = UWorld::CreateWorld(WorldType, false);
		const bool bExists = World->GetSubsystem<URRAttackTokenSubsystem>() != nullptr;
		World->DestroyWorld(false);
		return bExists;
	};

	TestTrue(TEXT("Er is een aanvalsmanager in een spelwereld"), ExistsIn(EWorldType::Game));
	TestTrue(TEXT("Er is een aanvalsmanager in een PIE-wereld"), ExistsIn(EWorldType::PIE));
	TestFalse(TEXT("Er is geen aanvalsmanager in de editorwereld"), ExistsIn(EWorldType::Editor));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackTokenSubsystemDefaultSettingsTest, "RobotRoguelite.Combat.AttackTokenSubsystem.DefaultSettings", RRAttackTokenSubsystemTestFlags)
bool FRRAttackTokenSubsystemDefaultSettingsTest::RunTest(const FString& Parameters)
{
	// Zonder ARRGameMode: MaxTokens 1, MinTimeBetweenGrants 1,0 s en HolderCooldown 2,0 s, gemeten in wereldtijd.
	FRRTestWorld TestWorld;
	URRAttackTokenSubsystem* Tokens = TestWorld.GetWorld().GetSubsystem<URRAttackTokenSubsystem>();
	if (!TestNotNull(TEXT("De testwereld heeft een aanvalsmanager"), Tokens))
	{
		return false;
	}
	AActor* A = SpawnTokenHolder(TestWorld);
	AActor* B = SpawnTokenHolder(TestWorld);

	TestFalse(TEXT("Niemand is geen houder"), Tokens->RequestToken(nullptr));
	Tokens->ReleaseToken(nullptr);
	TestFalse(TEXT("Niemand heeft geen token"), Tokens->HasToken(nullptr));

	TestTrue(TEXT("A krijgt het token"), Tokens->RequestToken(A));
	TestTrue(TEXT("A heeft het token"), Tokens->HasToken(A));
	TestTrue(TEXT("A vraagt opnieuw en houdt het"), Tokens->RequestToken(A));
	TestFalse(TEXT("B heeft het niet"), Tokens->HasToken(B));
	TestEqual(TEXT("Er is Ã©Ã©n token uit"), Tokens->GetNumTokensHeld(), 1);

	TestWorld.Tick(8, TokenQuarterSecond);
	TestFalse(TEXT("Er is maar Ã©Ã©n token"), Tokens->RequestToken(B));

	Tokens->ReleaseToken(A);
	TestFalse(TEXT("A gaf zijn token terug"), Tokens->HasToken(A));
	TestEqual(TEXT("Er is geen token uit"), Tokens->GetNumTokensHeld(), 0);
	TestTrue(TEXT("B is aan de beurt"), Tokens->RequestToken(B));
	Tokens->ReleaseToken(B);

	AActor* C = SpawnTokenHolder(TestWorld);
	TestWorld.Tick(3, TokenQuarterSecond);
	TestFalse(TEXT("Na 0,75 s komt er nog geen nieuwe toekenning"), Tokens->RequestToken(C));
	TestWorld.Tick(1, TokenQuarterSecond);
	TestTrue(TEXT("Na 1,0 s wel"), Tokens->RequestToken(C));
	Tokens->ReleaseToken(C);

	// De laatste toekenning is dan ook 1,75 s geleden: alleen de HolderCooldown houdt C nog tegen.
	TestWorld.Tick(7, TokenQuarterSecond);
	TestFalse(TEXT("1,75 s na zijn teruggave wacht C nog"), Tokens->RequestToken(C));
	TestWorld.Tick(1, TokenQuarterSecond);
	TestTrue(TEXT("Na 2,0 s mag C weer"), Tokens->RequestToken(C));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackTokenSubsystemDestroyedHolderTest, "RobotRoguelite.Combat.AttackTokenSubsystem.DestroyedHolder", RRAttackTokenSubsystemTestFlags)
bool FRRAttackTokenSubsystemDestroyedHolderTest::RunTest(const FString& Parameters)
{
	FRRTestWorld TestWorld;
	URRAttackTokenSubsystem* Tokens = TestWorld.GetWorld().GetSubsystem<URRAttackTokenSubsystem>();
	if (!TestNotNull(TEXT("De testwereld heeft een aanvalsmanager"), Tokens))
	{
		return false;
	}
	Tokens->SetSettings(MakeTokenSettings(1, 0.f, 0.f));

	AActor* A = SpawnTokenHolder(TestWorld);
	AActor* B = SpawnTokenHolder(TestWorld);
	TestTrue(TEXT("A krijgt het token"), Tokens->RequestToken(A));
	TestFalse(TEXT("B moet wachten"), Tokens->RequestToken(B));

	// Geen ReleaseToken: de houder verdwijnt zonder iets te melden.
	A->Destroy();
	TestFalse(TEXT("Een vernietigde houder heeft meteen geen token meer"), Tokens->HasToken(A));
	TestEqual(TEXT("Een vernietigde houder telt meteen niet meer mee"), Tokens->GetNumTokensHeld(), 0);
	TestTrue(TEXT("Zijn token is vrij voor B"), Tokens->RequestToken(B));
	TestEqual(TEXT("Alleen B heeft een token"), Tokens->GetNumTokensHeld(), 1);

	// Ook niet als er een token vrij is.
	Tokens->ReleaseToken(B);
	TestFalse(TEXT("Een vernietigde actor krijgt geen token"), Tokens->RequestToken(A));
	TestTrue(TEXT("Zijn vraag houdt niemand tegen"), Tokens->RequestToken(B));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackTokenSubsystemReusedObjectIdTest, "RobotRoguelite.Combat.AttackTokenSubsystem.ReusedObjectId", RRAttackTokenSubsystemTestFlags)
bool FRRAttackTokenSubsystemReusedObjectIdTest::RunTest(const FString& Parameters)
{
	FRRTestWorld TestWorld;
	URRAttackTokenSubsystem* Tokens = TestWorld.GetWorld().GetSubsystem<URRAttackTokenSubsystem>();
	if (!TestNotNull(TEXT("De testwereld heeft een aanvalsmanager"), Tokens))
	{
		return false;
	}
	Tokens->SetSettings(MakeTokenSettings(1, 0.f, 100.f));

	// Vernietigt Previous en geeft een nieuwe actor met hetzelfde objectnummer. Een nieuw object krijgt eerst een vrijgekomen
	// nummer voor de lijst groeit. Hoeveel er vrij zijn, hangt af van wat er eerder in de testrun opgeruimd werd (in een
	// volledige run tienduizenden): daarom spawnt de test tot elk vrij nummer een keer uitgedeeld is.
	const auto ReplaceWithSameObjectId = [this, &TestWorld](AActor* Previous) -> AActor* {
		const uint32 ObjectId = Previous->GetUniqueID();
		const TWeakObjectPtr<AActor> Gone(Previous);
		Previous->Destroy();
		// Volledig opruimen, anders kan de engine het object incrementeel afbreken en is zijn nummer nog niet vrij.
		CollectGarbage(GARBAGE_COLLECTION_KEEPFLAGS, /*bPerformFullPurge=*/true);
		if (Gone.IsValid(/*bEvenIfGarbage=*/true))
		{
			AddInfo(TEXT("De vernietigde actor is na het opruimen nog niet weg"));
			return nullptr;
		}

		const int32 FreeSlots = GUObjectArray.GetObjectArrayNum() - GUObjectArray.GetObjectArrayNumMinusAvailable();
		for (int32 Attempt = 0; Attempt <= FreeSlots + 16; ++Attempt)
		{
			AActor* Candidate = SpawnTokenHolder(TestWorld);
			if (Candidate->GetUniqueID() == ObjectId)
			{
				return Candidate;
			}
		}
		AddInfo(FString::Printf(TEXT("Nummer %u niet opnieuw uitgedeeld na %d nieuwe actors"), ObjectId, FreeSlots + 17));
		return nullptr;
	};

	// Ronde 1: de houder verdwijnt met zijn token.
	AActor* First = SpawnTokenHolder(TestWorld);
	TestTrue(TEXT("De eerste houder krijgt het token"), Tokens->RequestToken(First));
	AActor* Second = ReplaceWithSameObjectId(First);
	if (!TestNotNull(TEXT("Een nieuwe actor kreeg het nummer van de eerste"), Second))
	{
		return false;
	}
	TestFalse(TEXT("De nieuwe actor erft het token niet"), Tokens->HasToken(Second));
	TestEqual(TEXT("Er is geen token uit"), Tokens->GetNumTokensHeld(), 0);
	TestTrue(TEXT("De nieuwe actor kan een token vragen"), Tokens->RequestToken(Second));

	// Ronde 2: de houder gaf zijn token terug en verdwijnt tijdens zijn cooldown.
	Tokens->ReleaseToken(Second);
	TestFalse(TEXT("De cooldown van de tweede houder loopt"), Tokens->RequestToken(Second));
	AActor* Third = ReplaceWithSameObjectId(Second);
	if (!TestNotNull(TEXT("Een nieuwe actor kreeg het nummer van de tweede"), Third))
	{
		return false;
	}
	TestTrue(TEXT("De nieuwe actor erft de cooldown niet"), Tokens->RequestToken(Third));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackTokenSubsystemLowerMaxTokensTest, "RobotRoguelite.Combat.AttackTokenSubsystem.LowerMaxTokens", RRAttackTokenSubsystemTestFlags)
bool FRRAttackTokenSubsystemLowerMaxTokensTest::RunTest(const FString& Parameters)
{
	FRRTestWorld TestWorld;
	URRAttackTokenSubsystem* Tokens = TestWorld.GetWorld().GetSubsystem<URRAttackTokenSubsystem>();
	if (!TestNotNull(TEXT("De testwereld heeft een aanvalsmanager"), Tokens))
	{
		return false;
	}
	Tokens->SetSettings(MakeTokenSettings(2, 0.f, 0.f));

	AActor* A = SpawnTokenHolder(TestWorld);
	AActor* B = SpawnTokenHolder(TestWorld);
	AActor* C = SpawnTokenHolder(TestWorld);
	TestTrue(TEXT("A krijgt een token"), Tokens->RequestToken(A));
	TestTrue(TEXT("B krijgt een token"), Tokens->RequestToken(B));
	TestEqual(TEXT("Er zijn twee tokens uit"), Tokens->GetNumTokensHeld(), 2);

	Tokens->SetSettings(MakeTokenSettings(1, 0.f, 0.f));
	TestTrue(TEXT("A houdt zijn token"), Tokens->HasToken(A));
	TestTrue(TEXT("B houdt zijn token"), Tokens->HasToken(B));
	TestEqual(TEXT("Er zijn nog altijd twee tokens uit"), Tokens->GetNumTokensHeld(), 2);

	Tokens->ReleaseToken(A);
	TestFalse(TEXT("Met Ã©Ã©n token uit is de kleinere pot vol"), Tokens->RequestToken(C));
	Tokens->ReleaseToken(B);
	TestTrue(TEXT("Er is weer plaats"), Tokens->RequestToken(C));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackTokenSubsystemGameModeSettingsTest, "RobotRoguelite.Combat.AttackTokenSubsystem.GameModeSettings", RRAttackTokenSubsystemTestFlags)
bool FRRAttackTokenSubsystemGameModeSettingsTest::RunTest(const FString& Parameters)
{
	FRRTestWorld TestWorld;
	URRAttackTokenSubsystem* Tokens = TestWorld.GetWorld().GetSubsystem<URRAttackTokenSubsystem>();
	ARRTestGameMode* GameMode = TestWorld.SpawnActor<ARRTestGameMode>(ARRTestGameMode::StaticClass(), FVector::ZeroVector);
	if (!TestNotNull(TEXT("De testwereld heeft een aanvalsmanager"), Tokens) || !TestNotNull(TEXT("De GameMode staat in de testwereld"), GameMode))
	{
		return false;
	}

	GameMode->SetAttackTokens(MakeTokenSettings(2, 0.f, 0.f));
	GameMode->StartPlay();

	// Met de standaardwaarden zou B geweigerd worden, en A na zijn teruggave ook.
	AActor* A = SpawnTokenHolder(TestWorld);
	AActor* B = SpawnTokenHolder(TestWorld);
	TestTrue(TEXT("A krijgt een token"), Tokens->RequestToken(A));
	TestTrue(TEXT("B krijgt meteen het tweede token uit de GameMode"), Tokens->RequestToken(B));
	Tokens->ReleaseToken(A);
	TestTrue(TEXT("Zonder HolderCooldown mag A meteen weer"), Tokens->RequestToken(A));

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
