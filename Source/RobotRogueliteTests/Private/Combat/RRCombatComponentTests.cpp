#include "Misc/AutomationTest.h"
#include "RRCombatTestScene.h"

#if WITH_DEV_AUTOMATION_TESTS

// De tests draaien tegen het echte spelerspersonage, met de mesh, animaties en montage die de game gebruikt.
// De controles zelf staan in RRCombatTestScene.cpp, zodat de UAF-proef precies dezelfde kan draaien.

namespace
{
	constexpr EAutomationTestFlags RRCombatTestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackWarpsToDummyTest, "RobotRoguelite.Combat.Attack.WarpsToDummy", RRCombatTestFlags)
bool FRRAttackWarpsToDummyTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::AttackWarpsToDummy(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackWithoutTargetTest, "RobotRoguelite.Combat.Attack.WithoutTargetPlaysUnwarped", RRCombatTestFlags)
bool FRRAttackWithoutTargetTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::AttackWithoutTargetPlaysUnwarped(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackPicksNearestTargetTest, "RobotRoguelite.Combat.Attack.PicksNearestTarget", RRCombatTestFlags)
bool FRRAttackPicksNearestTargetTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::AttackPicksNearestTarget(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackInterruptedTest, "RobotRoguelite.Combat.Attack.InterruptionFreesCharacter", RRCombatTestFlags)
bool FRRAttackInterruptedTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::AttackInterruptionFreesCharacter(*this, RRCombatTest::PlayerCharacterClassPath, RRCombatTest::EAnimationRestart::StopsMontage);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackGroundOnlyTest, "RobotRoguelite.Combat.Attack.GroundOnly", RRCombatTestFlags)
bool FRRAttackGroundOnlyTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::AttackGroundOnly(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackSkipsDefeatedTargetTest, "RobotRoguelite.Combat.Attack.SkipsDefeatedTarget", RRCombatTestFlags)
bool FRRAttackSkipsDefeatedTargetTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::AttackSkipsDefeatedTarget(*this, RRCombatTest::PlayerCharacterClassPath);
}

#endif // WITH_DEV_AUTOMATION_TESTS
