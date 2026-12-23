#include "Combat/RRCombatTeams.h"
#include "Combat/RRTestCombatTarget.h"
#include "Misc/AutomationTest.h"
#include "RRTestWorld.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRCanTargetTest, "RobotRoguelite.Combat.Teams.CanTarget", EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)
bool FRRCanTargetTest::RunTest(const FString& Parameters)
{
	using RRCombatTeams::CanTarget;

	// Elke cel van de tabel "Teams" in docs/specs/fase-4-vijanden.md.
	TestTrue(TEXT("Zonder team op zonder team"), CanTarget(ERRCombatTeam::None, ERRCombatTeam::None));
	TestTrue(TEXT("Zonder team op de speler"), CanTarget(ERRCombatTeam::None, ERRCombatTeam::Player));
	TestTrue(TEXT("Zonder team op een vijand"), CanTarget(ERRCombatTeam::None, ERRCombatTeam::Enemy));

	TestTrue(TEXT("De speler op zonder team"), CanTarget(ERRCombatTeam::Player, ERRCombatTeam::None));
	TestFalse(TEXT("De speler op zijn eigen team"), CanTarget(ERRCombatTeam::Player, ERRCombatTeam::Player));
	TestTrue(TEXT("De speler op een vijand"), CanTarget(ERRCombatTeam::Player, ERRCombatTeam::Enemy));

	TestFalse(TEXT("Een vijand op zonder team"), CanTarget(ERRCombatTeam::Enemy, ERRCombatTeam::None));
	TestTrue(TEXT("Een vijand op de speler"), CanTarget(ERRCombatTeam::Enemy, ERRCombatTeam::Player));
	TestFalse(TEXT("Een vijand op een andere vijand"), CanTarget(ERRCombatTeam::Enemy, ERRCombatTeam::Enemy));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRGetTeamOfTest, "RobotRoguelite.Combat.Teams.GetTeamOf", EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)
bool FRRGetTeamOfTest::RunTest(const FString& Parameters)
{
	FRRTestWorld TestWorld;
	const AActor* Bystander = TestWorld.SpawnActor<AActor>(AActor::StaticClass(), FVector::ZeroVector);
	ARRTestCombatTarget* Target = TestWorld.SpawnActor<ARRTestCombatTarget>(ARRTestCombatTarget::StaticClass(), FVector(300.0, 0.0, 100.0));
	if (!TestNotNull(TEXT("De omstaander spawnt"), Bystander) || !TestNotNull(TEXT("Het testdoelwit spawnt"), Target))
	{
		return false;
	}

	TestEqual(TEXT("Een actor die geen doelwit is, heeft geen team"), RRCombatTeams::GetTeamOf(*Bystander), ERRCombatTeam::None);
	TestEqual(TEXT("Een doelwit heeft standaard geen team"), RRCombatTeams::GetTeamOf(*Target), ERRCombatTeam::None);
	Target->Team = ERRCombatTeam::Enemy;
	TestEqual(TEXT("Een doelwit geeft zijn eigen team"), RRCombatTeams::GetTeamOf(*Target), ERRCombatTeam::Enemy);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
