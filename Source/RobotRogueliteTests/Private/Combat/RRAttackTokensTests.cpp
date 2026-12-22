#include "Combat/RRAttackTokens.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	constexpr EAutomationTestFlags RRAttackTokensTestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	constexpr uint32 TokenEnemyA = 11;
	constexpr uint32 TokenEnemyB = 22;
	constexpr uint32 TokenEnemyC = 33;

	/** Een pot met eigen instellingen. De tests kiezen tijden die exact voor te stellen zijn, zodat ze de grens zelf kunnen testen. */
	FRRAttackTokenPool MakeTokenPool(int32 MaxTokens, float MinTimeBetweenGrants, float HolderCooldown)
	{
		FRRAttackTokenSettings Settings;
		Settings.MaxTokens = MaxTokens;
		Settings.MinTimeBetweenGrants = MinTimeBetweenGrants;
		Settings.HolderCooldown = HolderCooldown;

		FRRAttackTokenPool Pool;
		Pool.SetSettings(Settings);
		return Pool;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackTokensGrantsFreeTokenTest, "RobotRoguelite.Combat.AttackTokens.GrantsFreeToken", RRAttackTokensTestFlags)
bool FRRAttackTokensGrantsFreeTokenTest::RunTest(const FString& Parameters)
{
	FRRAttackTokenPool Pool = MakeTokenPool(1, 1.f, 2.f);
	TestEqual(TEXT("Een nieuwe pot heeft geen tokens uit"), Pool.NumHeld(), 0);
	TestFalse(TEXT("Wie niets vroeg, heeft geen token"), Pool.Holds(TokenEnemyA));

	// Op tijdstip 0: de eerste toekenning wacht niet op een vorige.
	TestTrue(TEXT("De eerste vrager krijgt een token"), Pool.TryAcquire(TokenEnemyA, 0.0));
	TestTrue(TEXT("De vrager heeft het token"), Pool.Holds(TokenEnemyA));
	TestFalse(TEXT("Een ander heeft het niet"), Pool.Holds(TokenEnemyB));
	TestEqual(TEXT("Er is één token uit"), Pool.NumHeld(), 1);

	Pool.Release(TokenEnemyA, 1.5);
	TestFalse(TEXT("Na teruggave heeft hij het token niet meer"), Pool.Holds(TokenEnemyA));
	TestEqual(TEXT("Na teruggave is er geen token uit"), Pool.NumHeld(), 0);
	TestTrue(TEXT("Een teruggegeven token gaat meteen naar een ander"), Pool.TryAcquire(TokenEnemyB, 1.5));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackTokensRefusesWhenAllOutTest, "RobotRoguelite.Combat.AttackTokens.RefusesWhenAllOut", RRAttackTokensTestFlags)
bool FRRAttackTokensRefusesWhenAllOutTest::RunTest(const FString& Parameters)
{
	// Zonder wachttijden: alleen het aantal tokens telt.
	FRRAttackTokenPool Pool = MakeTokenPool(2, 0.f, 0.f);
	TestTrue(TEXT("Het eerste van twee tokens"), Pool.TryAcquire(TokenEnemyA, 1.0));
	TestTrue(TEXT("Het tweede van twee tokens"), Pool.TryAcquire(TokenEnemyB, 1.0));
	TestEqual(TEXT("Twee houders tegelijk"), Pool.NumHeld(), 2);

	TestFalse(TEXT("Alle tokens uit: geweigerd"), Pool.TryAcquire(TokenEnemyC, 100.0));
	TestFalse(TEXT("Wie geweigerd is, heeft geen token"), Pool.Holds(TokenEnemyC));
	TestEqual(TEXT("Een weigering verandert het aantal niet"), Pool.NumHeld(), 2);

	Pool.Release(TokenEnemyA, 100.0);
	TestTrue(TEXT("De andere houder blijft houder"), Pool.Holds(TokenEnemyB));
	TestTrue(TEXT("Zodra er een token vrij is, krijgt de volgende het"), Pool.TryAcquire(TokenEnemyC, 100.0));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackTokensMinTimeBetweenGrantsTest, "RobotRoguelite.Combat.AttackTokens.MinTimeBetweenGrants", RRAttackTokensTestFlags)
bool FRRAttackTokensMinTimeBetweenGrantsTest::RunTest(const FString& Parameters)
{
	FRRAttackTokenPool Pool = MakeTokenPool(3, 1.f, 0.f);
	TestTrue(TEXT("De eerste toekenning"), Pool.TryAcquire(TokenEnemyA, 1.0));
	TestFalse(TEXT("Te kort na de vorige toekenning, ook met vrije tokens"), Pool.TryAcquire(TokenEnemyB, 1.9375));
	TestEqual(TEXT("Er blijft één token uit"), Pool.NumHeld(), 1);
	TestTrue(TEXT("Precies op MinTimeBetweenGrants mag het; de weigering telde niet als toekenning"), Pool.TryAcquire(TokenEnemyB, 2.0));

	// De klok loopt vanaf de toekenning, niet vanaf de teruggave.
	Pool.Release(TokenEnemyA, 2.5);
	Pool.Release(TokenEnemyB, 2.5);
	TestFalse(TEXT("Een teruggave verkort de wachttijd niet"), Pool.TryAcquire(TokenEnemyC, 2.9375));
	TestTrue(TEXT("Een teruggave verlengt de wachttijd niet"), Pool.TryAcquire(TokenEnemyC, 3.0));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackTokensHolderCooldownTest, "RobotRoguelite.Combat.AttackTokens.HolderCooldown", RRAttackTokensTestFlags)
bool FRRAttackTokensHolderCooldownTest::RunTest(const FString& Parameters)
{
	FRRAttackTokenPool Pool = MakeTokenPool(1, 0.f, 2.f);
	TestTrue(TEXT("A krijgt het token"), Pool.TryAcquire(TokenEnemyA, 1.0));
	Pool.Release(TokenEnemyA, 4.0);

	TestFalse(TEXT("A komt niet meteen weer aan de beurt"), Pool.TryAcquire(TokenEnemyA, 4.0));
	TestTrue(TEXT("B wel"), Pool.TryAcquire(TokenEnemyB, 4.0));
	Pool.Release(TokenEnemyB, 4.5);

	TestFalse(TEXT("Net voor het einde van de cooldown is A nog geweigerd"), Pool.TryAcquire(TokenEnemyA, 5.9375));
	TestTrue(TEXT("Precies op HolderCooldown mag A weer; de weigeringen verlengden niets"), Pool.TryAcquire(TokenEnemyA, 6.0));
	Pool.Release(TokenEnemyA, 7.0);
	TestFalse(TEXT("Elke teruggave start een nieuwe cooldown"), Pool.TryAcquire(TokenEnemyA, 8.0));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackTokensHolderAsksAgainTest, "RobotRoguelite.Combat.AttackTokens.HolderAsksAgain", RRAttackTokensTestFlags)
bool FRRAttackTokensHolderAsksAgainTest::RunTest(const FString& Parameters)
{
	FRRAttackTokenPool Pool = MakeTokenPool(2, 1.f, 2.f);
	TestTrue(TEXT("A krijgt een token"), Pool.TryAcquire(TokenEnemyA, 1.0));
	TestTrue(TEXT("A vraagt opnieuw binnen MinTimeBetweenGrants: toegekend"), Pool.TryAcquire(TokenEnemyA, 1.5));
	TestEqual(TEXT("Er gaat geen tweede token uit"), Pool.NumHeld(), 1);

	// Zou de tweede vraag van A als toekenning tellen, dan moest B wachten tot 2,5.
	TestTrue(TEXT("Opnieuw vragen laat MinTimeBetweenGrants niet opnieuw lopen"), Pool.TryAcquire(TokenEnemyB, 2.0));
	TestTrue(TEXT("Ook met alle tokens uit houdt A het zijne"), Pool.TryAcquire(TokenEnemyA, 2.0));
	TestEqual(TEXT("Nog altijd twee tokens uit"), Pool.NumHeld(), 2);

	Pool.Release(TokenEnemyA, 2.5);
	TestFalse(TEXT("Eén teruggave volstaat, hoe vaak A ook vroeg"), Pool.Holds(TokenEnemyA));
	TestEqual(TEXT("Alleen B heeft nog een token"), Pool.NumHeld(), 1);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackTokensReleaseWithoutTokenTest, "RobotRoguelite.Combat.AttackTokens.ReleaseWithoutToken", RRAttackTokensTestFlags)
bool FRRAttackTokensReleaseWithoutTokenTest::RunTest(const FString& Parameters)
{
	FRRAttackTokenPool Pool = MakeTokenPool(1, 0.f, 2.f);
	TestTrue(TEXT("A krijgt het token"), Pool.TryAcquire(TokenEnemyA, 1.0));

	Pool.Release(TokenEnemyB, 1.0);
	TestTrue(TEXT("Een teruggave door B neemt A niets af"), Pool.Holds(TokenEnemyA));
	TestEqual(TEXT("Er blijft één token uit"), Pool.NumHeld(), 1);

	Pool.Release(TokenEnemyA, 1.5);
	TestTrue(TEXT("Wie teruggaf zonder token, kreeg geen cooldown"), Pool.TryAcquire(TokenEnemyB, 1.5));

	// Een vijand die geraakt wordt na zijn aanval, geeft nog eens terug.
	Pool.Release(TokenEnemyA, 3.0);
	Pool.Release(TokenEnemyB, 3.0);
	TestTrue(TEXT("Een tweede teruggave verlengt de cooldown niet"), Pool.TryAcquire(TokenEnemyA, 3.5));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackTokensForgetTest, "RobotRoguelite.Combat.AttackTokens.Forget", RRAttackTokensTestFlags)
bool FRRAttackTokensForgetTest::RunTest(const FString& Parameters)
{
	FRRAttackTokenPool Pool = MakeTokenPool(1, 1.f, 8.f);
	TestTrue(TEXT("A krijgt het token"), Pool.TryAcquire(TokenEnemyA, 1.0));

	Pool.Forget(TokenEnemyA);
	TestFalse(TEXT("Een vergeten houder heeft geen token"), Pool.Holds(TokenEnemyA));
	TestEqual(TEXT("Zijn token is vrij"), Pool.NumHeld(), 0);
	TestFalse(TEXT("Vergeten zet MinTimeBetweenGrants niet terug"), Pool.TryAcquire(TokenEnemyB, 1.5));
	TestTrue(TEXT("Hetzelfde nummer begint zonder cooldown"), Pool.TryAcquire(TokenEnemyA, 2.0));

	// Ook een cooldown die al liep, vervalt.
	Pool.Release(TokenEnemyA, 3.0);
	TestFalse(TEXT("Na een teruggave loopt de cooldown"), Pool.TryAcquire(TokenEnemyA, 4.0));
	Pool.Forget(TokenEnemyA);
	TestTrue(TEXT("Na vergeten blokkeert de oude cooldown het nummer niet"), Pool.TryAcquire(TokenEnemyA, 4.0));

	Pool.Forget(TokenEnemyC);
	TestEqual(TEXT("Een onbekend nummer vergeten doet niets"), Pool.NumHeld(), 1);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackTokensLowerMaxTokensTest, "RobotRoguelite.Combat.AttackTokens.LowerMaxTokens", RRAttackTokensTestFlags)
bool FRRAttackTokensLowerMaxTokensTest::RunTest(const FString& Parameters)
{
	FRRAttackTokenPool Pool = MakeTokenPool(2, 0.f, 0.f);
	TestTrue(TEXT("A krijgt een token"), Pool.TryAcquire(TokenEnemyA, 1.0));
	TestTrue(TEXT("B krijgt een token"), Pool.TryAcquire(TokenEnemyB, 1.0));

	FRRAttackTokenSettings Lower;
	Lower.MaxTokens = 1;
	Lower.MinTimeBetweenGrants = 0.f;
	Lower.HolderCooldown = 0.f;
	Pool.SetSettings(Lower);
	TestTrue(TEXT("A houdt zijn token"), Pool.Holds(TokenEnemyA));
	TestTrue(TEXT("B houdt zijn token"), Pool.Holds(TokenEnemyB));
	TestTrue(TEXT("Een houder die opnieuw vraagt, houdt het ook"), Pool.TryAcquire(TokenEnemyB, 2.0));

	Pool.Release(TokenEnemyA, 2.0);
	TestFalse(TEXT("Met één token uit is de kleinere pot vol"), Pool.TryAcquire(TokenEnemyC, 2.0));
	Pool.Release(TokenEnemyB, 3.0);
	TestTrue(TEXT("Er is weer plaats"), Pool.TryAcquire(TokenEnemyC, 3.0));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackTokensNoTokensTest, "RobotRoguelite.Combat.AttackTokens.NoTokens", RRAttackTokensTestFlags)
bool FRRAttackTokensNoTokensTest::RunTest(const FString& Parameters)
{
	for (const int32 MaxTokens : {0, -1})
	{
		FRRAttackTokenPool Pool = MakeTokenPool(MaxTokens, 0.f, 0.f);
		TestFalse(FString::Printf(TEXT("Met MaxTokens %d krijgt niemand een token"), MaxTokens), Pool.TryAcquire(TokenEnemyA, 1.0));
		TestEqual(FString::Printf(TEXT("Met MaxTokens %d is er geen token uit"), MaxTokens), Pool.NumHeld(), 0);

		// De pot herstelt zodra er weer tokens zijn.
		FRRAttackTokenSettings Restored;
		Restored.MaxTokens = 1;
		Pool.SetSettings(Restored);
		TestTrue(FString::Printf(TEXT("Na MaxTokens %d werkt de pot weer"), MaxTokens), Pool.TryAcquire(TokenEnemyA, 1.0));
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
