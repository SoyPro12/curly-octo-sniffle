#include "Combat/RRHealthComponent.h"
#include "Combat/RRHealthTestListener.h"
#include "GameFramework/Actor.h"
#include "Misc/AutomationTest.h"
#include "UObject/Package.h"

#include <limits>

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	constexpr EAutomationTestFlags RRHealthTestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	/** Een levenscomponent met een luisteraar. Het component heeft geen wereld nodig; de aanvaller is alleen een naam in de meldingen. */
	struct FHealthFixture
	{
		URRHealthComponent* Health = nullptr;
		URRHealthTestListener* Listener = nullptr;
		AActor* Attacker = nullptr;

		explicit FHealthFixture(float MaxHealth)
		{
			Health = NewObject<URRHealthComponent>(GetTransientPackage());
			Health->SetMaxHealth(MaxHealth);
			Listener = NewObject<URRHealthTestListener>(GetTransientPackage());
			Listener->Listen(*Health);
			Attacker = NewObject<AActor>(GetTransientPackage());
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRHealthDamageAndHealTest, "RobotRoguelite.Combat.Health.DamageAndHeal", RRHealthTestFlags)
bool FRRHealthDamageAndHealTest::RunTest(const FString& Parameters)
{
	FHealthFixture Fixture(100.f);
	URRHealthComponent* Health = Fixture.Health;
	URRHealthTestListener* Events = Fixture.Listener;

	TestEqual(TEXT("Start met volle levenspunten"), Health->GetHealth(), 100.f);
	TestFalse(TEXT("Start niet verslagen"), Health->IsDefeated());

	TestEqual(TEXT("Schade geeft de werkelijk toegepaste verandering terug"), Health->ApplyHealthChange(Fixture.Attacker, -30.f), -30.f);
	TestEqual(TEXT("Levenspunten dalen met de schade"), Health->GetHealth(), 70.f);
	TestEqual(TEXT("Eén melding per verandering"), Events->ChangedCount, 1);
	TestEqual(TEXT("De melding draagt de nieuwe waarde"), Events->LastNewHealth, 70.f);
	TestEqual(TEXT("De melding draagt de verandering"), Events->LastDelta, -30.f);
	TestTrue(TEXT("De melding noemt de aanvaller"), Events->LastInstigator == Fixture.Attacker);

	TestEqual(TEXT("Een verandering van nul doet niets"), Health->ApplyHealthChange(Fixture.Attacker, 0.f), 0.f);
	TestEqual(TEXT("NaN doet niets"), Health->ApplyHealthChange(Fixture.Attacker, std::numeric_limits<float>::quiet_NaN()), 0.f);
	TestEqual(TEXT("Oneindig doet niets"), Health->ApplyHealthChange(Fixture.Attacker, -std::numeric_limits<float>::infinity()), 0.f);
	TestEqual(TEXT("Levenspunten blijven gelijk na ongeldige waarden"), Health->GetHealth(), 70.f);
	TestEqual(TEXT("Niets daarvan wordt gemeld"), Events->ChangedCount, 1);

	TestEqual(TEXT("Genezen boven het maximum telt alleen tot het maximum"), Health->ApplyHealthChange(nullptr, 50.f), 30.f);
	TestEqual(TEXT("Levenspunten stoppen op het maximum"), Health->GetHealth(), 100.f);
	TestEqual(TEXT("Genezen op vol leven doet niets"), Health->ApplyHealthChange(nullptr, 10.f), 0.f);
	Health->ResetHealth();
	TestEqual(TEXT("Genezen of resetten op vol leven wordt niet gemeld"), Events->ChangedCount, 2);
	TestEqual(TEXT("Nog niemand verslagen"), Events->DefeatedCount, 0);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRHealthDefeatTest, "RobotRoguelite.Combat.Health.Defeat", RRHealthTestFlags)
bool FRRHealthDefeatTest::RunTest(const FString& Parameters)
{
	FHealthFixture Fixture(50.f);
	URRHealthComponent* Health = Fixture.Health;
	URRHealthTestListener* Events = Fixture.Listener;

	TestEqual(TEXT("Overkill telt maar tot nul"), Health->ApplyHealthChange(Fixture.Attacker, -80.f), -50.f);
	TestEqual(TEXT("Levenspunten stoppen op nul"), Health->GetHealth(), 0.f);
	TestTrue(TEXT("Op nul is het doelwit verslagen"), Health->IsDefeated());
	TestEqual(TEXT("Verslagen wordt één keer gemeld"), Events->DefeatedCount, 1);
	TestTrue(TEXT("De melding noemt wie de laatste slag gaf"), Events->DefeatedBy == Fixture.Attacker);

	TestEqual(TEXT("Schade aan een verslagen doelwit doet niets"), Health->ApplyHealthChange(Fixture.Attacker, -10.f), 0.f);
	TestEqual(TEXT("Genezen wekt een verslagen doelwit niet op"), Health->ApplyHealthChange(nullptr, 20.f), 0.f);
	Health->SetMaxHealth(80.f);
	TestTrue(TEXT("Een nieuw maximum wekt een verslagen doelwit niet op"), Health->IsDefeated());
	TestEqual(TEXT("Verslagen wordt niet opnieuw gemeld"), Events->DefeatedCount, 1);
	TestEqual(TEXT("Na het verslaan komen geen levensmeldingen meer"), Events->ChangedCount, 1);

	Health->ResetHealth();
	TestEqual(TEXT("Na een reset zijn de levenspunten weer vol"), Health->GetHealth(), 80.f);
	TestFalse(TEXT("Na een reset is het doelwit niet meer verslagen"), Health->IsDefeated());
	TestEqual(TEXT("Een reset wordt gemeld"), Events->ChangedCount, 2);
	TestEqual(TEXT("De reset meldt de herstelde levenspunten"), Events->LastDelta, 80.f);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRHealthMaxHealthTest, "RobotRoguelite.Combat.Health.MaxHealth", RRHealthTestFlags)
bool FRRHealthMaxHealthTest::RunTest(const FString& Parameters)
{
	FHealthFixture Fixture(100.f);
	URRHealthComponent* Health = Fixture.Health;
	URRHealthTestListener* Events = Fixture.Listener;
	Health->ApplyHealthChange(Fixture.Attacker, -50.f);
	const int32 ChangedBefore = Events->ChangedCount;
	const int32 MaxChangedBefore = Events->MaxChangedCount;

	Health->SetMaxHealth(150.f);
	TestEqual(TEXT("Een hoger maximum vult niet vanzelf bij"), Health->GetHealth(), 50.f);
	TestEqual(TEXT("Het nieuwe maximum wordt gemeld"), Events->MaxChangedCount, MaxChangedBefore + 1);
	TestEqual(TEXT("De melding draagt het nieuwe maximum"), Events->LastMaxHealth, 150.f);
	TestEqual(TEXT("Gelijke levenspunten geven geen levensmelding"), Events->ChangedCount, ChangedBefore);

	Health->SetMaxHealth(30.f);
	TestEqual(TEXT("Een lager maximum kapt de levenspunten af"), Health->GetHealth(), 30.f);
	TestEqual(TEXT("Het afkappen wordt gemeld"), Events->ChangedCount, ChangedBefore + 1);
	TestEqual(TEXT("De melding draagt de afgekapte verandering"), Events->LastDelta, -20.f);

	Health->SetMaxHealth(0.f);
	TestEqual(TEXT("Het maximum is minstens 1"), Health->GetMaxHealth(), 1.f);
	TestFalse(TEXT("Afkappen op het minimum verslaat het doelwit niet"), Health->IsDefeated());

	const int32 MaxChangedAtOne = Events->MaxChangedCount;
	Health->SetMaxHealth(std::numeric_limits<float>::quiet_NaN());
	Health->SetMaxHealth(std::numeric_limits<float>::infinity());
	TestEqual(TEXT("Een ongeldig maximum wordt genegeerd"), Health->GetMaxHealth(), 1.f);
	Health->SetMaxHealth(1.f);
	TestEqual(TEXT("Hetzelfde of een ongeldig maximum wordt niet gemeld"), Events->MaxChangedCount, MaxChangedAtOne);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRHealthFractionTest, "RobotRoguelite.Combat.Health.Fraction", RRHealthTestFlags)
bool FRRHealthFractionTest::RunTest(const FString& Parameters)
{
	// Volle levenspunten, daarna 25 schade op een maximum van 100.
	{
		FHealthFixture Fixture(100.f);
		URRHealthComponent* Health = Fixture.Health;
		TestEqual(TEXT("Volle levenspunten geven 1"), Health->GetHealthFraction(), 1.f);

		Health->ApplyHealthChange(Fixture.Attacker, -25.f);
		TestEqual(TEXT("25 schade op 100 geeft 0,75"), Health->GetHealthFraction(), 0.75f);
	}

	// Verslagen, ook na overkill.
	{
		FHealthFixture Fixture(100.f);
		URRHealthComponent* Health = Fixture.Health;
		Health->ApplyHealthChange(Fixture.Attacker, -250.f);
		TestTrue(TEXT("Het doelwit is verslagen"), Health->IsDefeated());
		TestEqual(TEXT("Verslagen geeft 0"), Health->GetHealthFraction(), 0.f);
	}

	// Het maximum verandert: de verhouding volgt GetHealth() en GetMaxHealth().
	{
		FHealthFixture Fixture(100.f);
		URRHealthComponent* Health = Fixture.Health;
		Health->ApplyHealthChange(Fixture.Attacker, -50.f);

		Health->SetMaxHealth(200.f);
		TestEqual(TEXT("Een hoger maximum verlaagt de verhouding"), Health->GetHealthFraction(), 0.25f);
		TestEqual(TEXT("De verhouding is GetHealth() gedeeld door GetMaxHealth()"), Health->GetHealthFraction(), Health->GetHealth() / Health->GetMaxHealth());

		Health->SetMaxHealth(40.f);
		TestEqual(TEXT("Afgekapt op een lager maximum geeft 1"), Health->GetHealthFraction(), 1.f);

		Health->SetMaxHealth(0.f);
		TestEqual(TEXT("Op het minimummaximum blijft de verhouding 1"), Health->GetHealthFraction(), 1.f);
		Health->ApplyHealthChange(Fixture.Attacker, -0.5f);
		TestEqual(TEXT("Op het minimummaximum volgt de verhouding de levenspunten"), Health->GetHealthFraction(), 0.5f);
	}

	// Een fout ingestelde default (nul of negatief, buiten SetMaxHealth om gezet) geeft 0: geen NaN en geen volle balk
	// bij een doelwit dat IsDefeated() al verslagen noemt.
	{
		URRHealthComponent* Health = NewObject<URRHealthComponent>(GetTransientPackage());
		const FFloatProperty* MaxHealthProperty = FindFProperty<FFloatProperty>(URRHealthComponent::StaticClass(), TEXT("MaxHealth"));
		if (TestNotNull(TEXT("MaxHealth is een float-property"), MaxHealthProperty))
		{
			MaxHealthProperty->SetPropertyValue_InContainer(Health, 0.f);
			TestEqual(TEXT("Een maximum van nul geeft 0"), Health->GetHealthFraction(), 0.f);
			MaxHealthProperty->SetPropertyValue_InContainer(Health, -10.f);
			TestEqual(TEXT("Een negatief maximum geeft 0"), Health->GetHealthFraction(), 0.f);
		}
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRHealthNestedChangeTest, "RobotRoguelite.Combat.Health.NestedChange", RRHealthTestFlags)
bool FRRHealthNestedChangeTest::RunTest(const FString& Parameters)
{
	// Een luisteraar die bij de eerste melding zelf de rest van de levenspunten afneemt.
	{
		FHealthFixture Fixture(100.f);
		Fixture.Listener->FollowUpDamage = 100.f;
		Fixture.Health->ApplyHealthChange(Fixture.Attacker, -70.f);
		TestEqual(TEXT("De geneste schade brengt het doelwit op nul"), Fixture.Health->GetHealth(), 0.f);
		TestEqual(TEXT("Een geneste nederlaag wordt maar één keer gemeld"), Fixture.Listener->DefeatedCount, 1);
	}

	// Een luisteraar die het doelwit meteen terugzet zodra het op nul komt.
	{
		FHealthFixture Fixture(100.f);
		Fixture.Listener->bResetWhenEmptied = true;
		Fixture.Health->ApplyHealthChange(Fixture.Attacker, -100.f);
		TestEqual(TEXT("Een tweede leven zet de levenspunten terug"), Fixture.Health->GetHealth(), 100.f);
		TestEqual(TEXT("Wie meteen terugkomt, is niet verslagen"), Fixture.Listener->DefeatedCount, 0);
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
