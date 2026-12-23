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

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRComboChainsStepsTest, "RobotRoguelite.Combat.Attack.ComboChainsSteps", RRCombatTestFlags)
bool FRRComboChainsStepsTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::ComboChainsSteps(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRComboBufferedPressWaitsForWindowTest, "RobotRoguelite.Combat.Attack.ComboBufferedPressWaitsForWindow", RRCombatTestFlags)
bool FRRComboBufferedPressWaitsForWindowTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::ComboBufferedPressWaitsForWindow(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRComboStalePressExpiresTest, "RobotRoguelite.Combat.Attack.ComboStalePressExpires", RRCombatTestFlags)
bool FRRComboStalePressExpiresTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::ComboStalePressExpires(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRComboContinuesAfterAttackEndsTest, "RobotRoguelite.Combat.Attack.ComboContinuesAfterAttackEnds", RRCombatTestFlags)
bool FRRComboContinuesAfterAttackEndsTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::ComboContinuesAfterAttackEnds(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRComboBufferedInAirTest, "RobotRoguelite.Combat.Attack.ComboBufferedInAir", RRCombatTestFlags)
bool FRRComboBufferedInAirTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::ComboBufferedInAir(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRComboSameMontageTwiceTest, "RobotRoguelite.Combat.Attack.ComboSameMontageTwice", RRCombatTestFlags)
bool FRRComboSameMontageTwiceTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::ComboSameMontageTwice(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRComboInterruptionTest, "RobotRoguelite.Combat.Attack.ComboInterruptionClosesWindowAndBuffer", RRCombatTestFlags)
bool FRRComboInterruptionTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::ComboInterruptionClosesWindowAndBuffer(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRMovesetMissingTest, "RobotRoguelite.Combat.Attack.MovesetMissingStartsNothing", RRCombatTestFlags)
bool FRRMovesetMissingTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::MovesetMissingStartsNothing(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackChoiceByTargetDistanceTest, "RobotRoguelite.Combat.Attack.AttackChoiceByTargetDistance", RRCombatTestFlags)
bool FRRAttackChoiceByTargetDistanceTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::AttackChoiceByTargetDistance(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRStickPicksTargetTest, "RobotRoguelite.Combat.Attack.StickPicksTarget", RRCombatTestFlags)
bool FRRStickPicksTargetTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::AttackStickPicksTarget(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRStickWithoutTargetTurnsTest, "RobotRoguelite.Combat.Attack.StickWithoutTargetTurns", RRCombatTestFlags)
bool FRRStickWithoutTargetTurnsTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::AttackStickWithoutTargetTurns(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRLineOfSightExcludesTargetTest, "RobotRoguelite.Combat.Attack.LineOfSightExcludesTarget", RRCombatTestFlags)
bool FRRLineOfSightExcludesTargetTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::AttackLineOfSight(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRStickSwitchesTargetMidComboTest, "RobotRoguelite.Combat.Attack.StickSwitchesTargetMidCombo", RRCombatTestFlags)
bool FRRStickSwitchesTargetMidComboTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::AttackStickSwitchesTargetMidCombo(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRBufferedPressReadsStickAtStartTest, "RobotRoguelite.Combat.Attack.BufferedPressReadsStickAtStart", RRCombatTestFlags)
bool FRRBufferedPressReadsStickAtStartTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::AttackBufferedPressReadsStickAtStart(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRStandOffPerAttackTest, "RobotRoguelite.Combat.Attack.StandOffPerAttack", RRCombatTestFlags)
bool FRRStandOffPerAttackTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::AttackStandOffPerAttack(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackChoiceByTargetAngleTest, "RobotRoguelite.Combat.Attack.AttackChoiceByTargetAngle", RRCombatTestFlags)
bool FRRAttackChoiceByTargetAngleTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::AttackChoiceByTargetAngle(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRHitDamagesTargetOnceTest, "RobotRoguelite.Combat.Attack.HitDamagesTargetOnce", RRCombatTestFlags)
bool FRRHitDamagesTargetOnceTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::HitDamagesTargetOnce(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRHitTwoTargetsInPathTest, "RobotRoguelite.Combat.Attack.HitTwoTargetsInPath", RRCombatTestFlags)
bool FRRHitTwoTargetsInPathTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::HitTwoTargetsInPath(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRHitNextSwingHitsAgainTest, "RobotRoguelite.Combat.Attack.HitNextSwingHitsAgain", RRCombatTestFlags)
bool FRRHitNextSwingHitsAgainTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::HitNextSwingHitsAgain(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRHitStopsAfterInterruptionTest, "RobotRoguelite.Combat.Attack.HitStopsAfterInterruption", RRCombatTestFlags)
bool FRRHitStopsAfterInterruptionTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::HitStopsAfterInterruption(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRHitMeshRefreshesBonesTest, "RobotRoguelite.Combat.Attack.HitMeshRefreshesBonesDuringAttack", RRCombatTestFlags)
bool FRRHitMeshRefreshesBonesTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::HitMeshRefreshesBonesDuringAttack(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRHitSweepBridgesLargeStepTest, "RobotRoguelite.Combat.Attack.HitSweepBridgesLargeStep", RRCombatTestFlags)
bool FRRHitSweepBridgesLargeStepTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::HitSweepBridgesLargeStep(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRHitWindowClosesAtItsEndTest, "RobotRoguelite.Combat.Attack.HitWindowClosesAtItsEnd", RRCombatTestFlags)
bool FRRHitWindowClosesAtItsEndTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::HitWindowClosesAtItsEnd(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRHitSweepStopsWhenAttackEndsTest, "RobotRoguelite.Combat.Attack.HitSweepStopsWhenAttackEnds", RRCombatTestFlags)
bool FRRHitSweepStopsWhenAttackEndsTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::HitSweepStopsWhenAttackEnds(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealMovesetIsCompleteTest, "RobotRoguelite.Combat.Attack.RealMovesetIsComplete", RRCombatTestFlags)
bool FRRRealMovesetIsCompleteTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealMovesetIsComplete(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealComboHitsDummyTest, "RobotRoguelite.Combat.Attack.RealComboHitsDummy", RRCombatTestFlags)
bool FRRRealComboHitsDummyTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealComboHitsDummy(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealDummyDefeatedAndRecoversTest, "RobotRoguelite.Combat.Attack.RealDummyDefeatedAndRecovers", RRCombatTestFlags)
bool FRRRealDummyDefeatedAndRecoversTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealDummyDefeatedAndRecovers(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealThirdStrikeBoneByDistanceTest, "RobotRoguelite.Combat.Attack.RealThirdStrikeBoneByDistance", RRCombatTestFlags)
bool FRRRealThirdStrikeBoneByDistanceTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealThirdStrikeBoneByDistance(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealEveryStrikeReachesFarTargetTest, "RobotRoguelite.Combat.Attack.RealEveryStrikeReachesFarTarget", RRCombatTestFlags)
bool FRRRealEveryStrikeReachesFarTargetTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealEveryStrikeReachesFarTarget(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealOpenerConnectsTest, "RobotRoguelite.Combat.Attack.RealOpenerConnects", RRCombatTestFlags)
bool FRRRealOpenerConnectsTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealOpenerConnects(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealOpenerNotFromCloseTest, "RobotRoguelite.Combat.Attack.RealOpenerNotFromClose", RRCombatTestFlags)
bool FRRRealOpenerNotFromCloseTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealOpenerNotFromClose(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealTurnAttackPerSectorTest, "RobotRoguelite.Combat.Attack.RealTurnAttackPerSector", RRCombatTestFlags)
bool FRRRealTurnAttackPerSectorTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealTurnAttackPerSector(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealStickPicksDummyTest, "RobotRoguelite.Combat.Attack.RealStickPicksDummy", RRCombatTestFlags)
bool FRRRealStickPicksDummyTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealStickPicksDummy(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRPlayerHitStaggersTest, "RobotRoguelite.Combat.Hit.PlayerHitStaggers", RRCombatTestFlags)
bool FRRPlayerHitStaggersTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::PlayerHitStaggers(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRPlayerHitInterruptsAttackTest, "RobotRoguelite.Combat.Hit.PlayerHitInterruptsAttack", RRCombatTestFlags)
bool FRRPlayerHitInterruptsAttackTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::PlayerHitInterruptsAttack(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRStaggerWithoutMontageEndsTest, "RobotRoguelite.Combat.Hit.StaggerWithoutMontageEnds", RRCombatTestFlags)
bool FRRStaggerWithoutMontageEndsTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::StaggerWithoutMontageEnds(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRStaggerSurvivesLostMontageTest, "RobotRoguelite.Combat.Hit.StaggerSurvivesLostMontage", RRCombatTestFlags)
bool FRRStaggerSurvivesLostMontageTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::StaggerSurvivesLostMontage(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRStaggerBlocksActionsTest, "RobotRoguelite.Combat.Hit.StaggerBlocksActions", RRCombatTestFlags)
bool FRRStaggerBlocksActionsTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::StaggerBlocksActions(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRPlayerDefeatAndReviveTest, "RobotRoguelite.Combat.Hit.PlayerDefeatAndRevive", RRCombatTestFlags)
bool FRRPlayerDefeatAndReviveTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::PlayerDefeatAndRevive(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRTeamRuleTargetSelectionTest, "RobotRoguelite.Combat.Hit.TeamRuleTargetSelection", RRCombatTestFlags)
bool FRRTeamRuleTargetSelectionTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::TeamRuleTargetSelection(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRTeamRuleSweepTest, "RobotRoguelite.Combat.Hit.TeamRuleSweep", RRCombatTestFlags)
bool FRRTeamRuleSweepTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::TeamRuleSweep(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRStaggerBufferedAttackReadsStickTest, "RobotRoguelite.Combat.Hit.StaggerBufferedAttackReadsStick", RRCombatTestFlags)
bool FRRStaggerBufferedAttackReadsStickTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::StaggerBufferedAttackReadsStick(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRHitSameMontageBackToBackTest, "RobotRoguelite.Combat.Attack.HitSameMontageBackToBack", RRCombatTestFlags)
bool FRRHitSameMontageBackToBackTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::HitSameMontageBackToBack(*this, RRCombatTest::PlayerCharacterClassPath, RRCombatTest::ERepeatedNotify::BeginsPerInstance);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyEngagesAndHoldsRingTest, "RobotRoguelite.Combat.Enemy.EngagesAndHoldsRing", RRCombatTestFlags)
bool FRREnemyEngagesAndHoldsRingTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemyEngagesAndHoldsRing(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyKeepsWaitingWhileChasingTest, "RobotRoguelite.Combat.Enemy.KeepsWaitingWhileChasing", RRCombatTestFlags)
bool FRREnemyKeepsWaitingWhileChasingTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemyKeepsWaitingWhileChasing(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemiesTakeTurnsTest, "RobotRoguelite.Combat.Enemy.TakeTurns", RRCombatTestFlags)
bool FRREnemiesTakeTurnsTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemiesTakeTurns(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyWarningFollowsCounterWindowTest, "RobotRoguelite.Combat.Enemy.WarningFollowsCounterWindow", RRCombatTestFlags)
bool FRREnemyWarningFollowsCounterWindowTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemyWarningFollowsCounterWindow(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyAttackHitsPlayerTest, "RobotRoguelite.Combat.Enemy.AttackHitsPlayer", RRCombatTestFlags)
bool FRREnemyAttackHitsPlayerTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemyAttackHitsPlayer(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyHitGivesUpTurnTest, "RobotRoguelite.Combat.Enemy.HitGivesUpTurn", RRCombatTestFlags)
bool FRREnemyHitGivesUpTurnTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemyHitGivesUpTurn(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyDefeatFreesTokenTest, "RobotRoguelite.Combat.Enemy.DefeatFreesToken", RRCombatTestFlags)
bool FRREnemyDefeatFreesTokenTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemyDefeatFreesToken(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyStandsStillWhenAttackedTest, "RobotRoguelite.Combat.Enemy.StandsStillWhenAttacked", RRCombatTestFlags)
bool FRREnemyStandsStillWhenAttackedTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemyStandsStillWhenAttacked(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyTeamRuleTest, "RobotRoguelite.Combat.Enemy.TeamRule", RRCombatTestFlags)
bool FRREnemyTeamRuleTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemyTeamRule(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyRetriesRefusedTokenTest, "RobotRoguelite.Combat.Enemy.RetriesRefusedToken", RRCombatTestFlags)
bool FRREnemyRetriesRefusedTokenTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemyRetriesRefusedToken(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyWithoutTargetIdlesTest, "RobotRoguelite.Combat.Enemy.WithoutTargetIdles", RRCombatTestFlags)
bool FRREnemyWithoutTargetIdlesTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemyWithoutTargetIdles(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyTargetsFirstPlayerTest, "RobotRoguelite.Combat.Enemy.TargetsFirstPlayer", RRCombatTestFlags)
bool FRREnemyTargetsFirstPlayerTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemyTargetsFirstPlayer(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyNeedsRangeAndSightTest, "RobotRoguelite.Combat.Enemy.NeedsRangeAndSight", RRCombatTestFlags)
bool FRREnemyNeedsRangeAndSightTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemyNeedsRangeAndSight(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemiesKeepApartTest, "RobotRoguelite.Combat.Enemy.KeepApart", RRCombatTestFlags)
bool FRREnemiesKeepApartTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemiesKeepApart(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemiesTurnAroundWhenTheyMeetTest, "RobotRoguelite.Combat.Enemy.TurnAroundWhenTheyMeet", RRCombatTestFlags)
bool FRREnemiesTurnAroundWhenTheyMeetTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemiesTurnAroundWhenTheyMeet(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyWaitComesFromSeedTest, "RobotRoguelite.Combat.Enemy.WaitComesFromSeed", RRCombatTestFlags)
bool FRREnemyWaitComesFromSeedTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemyWaitComesFromSeed(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyIgnoresTargetOnOtherLevelTest, "RobotRoguelite.Combat.Enemy.IgnoresTargetOnOtherLevel", RRCombatTestFlags)
bool FRREnemyIgnoresTargetOnOtherLevelTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemyIgnoresTargetOnOtherLevel(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyAttackThatStopsGivesUpTurnTest, "RobotRoguelite.Combat.Enemy.AttackThatStopsGivesUpTurn", RRCombatTestFlags)
bool FRREnemyAttackThatStopsGivesUpTurnTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemyAttackThatStopsGivesUpTurn(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRCounterWindowRulesTest, "RobotRoguelite.Combat.Hit.CounterWindow", RRCombatTestFlags)
bool FRRCounterWindowRulesTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::CounterWindowRules(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRCounterBreaksTelegraphTest, "RobotRoguelite.Combat.Counter.BreaksTelegraph", RRCombatTestFlags)
bool FRRCounterBreaksTelegraphTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::CounterBreaksTelegraph(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRCounterBreaksRunningAttackTest, "RobotRoguelite.Combat.Counter.BreaksRunningAttack", RRCombatTestFlags)
bool FRRCounterBreaksRunningAttackTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::CounterBreaksRunningAttack(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRCounterNothingToCounterTest, "RobotRoguelite.Combat.Counter.NothingToCounter", RRCombatTestFlags)
bool FRRCounterNothingToCounterTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::CounterNothingToCounter(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRCounterBlocksIncomingHitTest, "RobotRoguelite.Combat.Counter.BlocksIncomingHit", RRCombatTestFlags)
bool FRRCounterBlocksIncomingHitTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::CounterBlocksIncomingHit(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRCounterBufferedAttackReadsStickTest, "RobotRoguelite.Combat.Counter.BufferedAttackReadsStick", RRCombatTestFlags)
bool FRRCounterBufferedAttackReadsStickTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::CounterBufferedAttackReadsStick(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRCounterTwoAttackersTest, "RobotRoguelite.Combat.Counter.TwoAttackers", RRCombatTestFlags)
bool FRRCounterTwoAttackersTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::CounterTwoAttackers(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRCounterStalePressExpiresTest, "RobotRoguelite.Combat.Counter.StalePressExpires", RRCombatTestFlags)
bool FRRCounterStalePressExpiresTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::CounterStalePressExpires(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRCounterHitsBystanderTest, "RobotRoguelite.Combat.Counter.HitsBystander", RRCombatTestFlags)
bool FRRCounterHitsBystanderTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::CounterHitsBystander(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRCounterWithoutMontageTest, "RobotRoguelite.Combat.Counter.WithoutMontage", RRCombatTestFlags)
bool FRRCounterWithoutMontageTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::CounterWithoutMontage(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRCounterSurvivesLostMontageTest, "RobotRoguelite.Combat.Counter.SurvivesLostMontage", RRCombatTestFlags)
bool FRRCounterSurvivesLostMontageTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::CounterSurvivesLostMontage(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRCounterPlayerButtonTest, "RobotRoguelite.Combat.Counter.PlayerButton", RRCombatTestFlags)
bool FRRCounterPlayerButtonTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::CounterPlayerButton(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRCounterInterruptsOwnAttackTest, "RobotRoguelite.Combat.Counter.InterruptsOwnAttack", RRCombatTestFlags)
bool FRRCounterInterruptsOwnAttackTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::CounterInterruptsOwnAttack(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRCounterBlockedStatesTest, "RobotRoguelite.Combat.Counter.BlockedStates", RRCombatTestFlags)
bool FRRCounterBlockedStatesTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::CounterBlockedStates(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRCounterReactionOfEnemyTest, "RobotRoguelite.Combat.Counter.ReactionOfEnemy", RRCombatTestFlags)
bool FRRCounterReactionOfEnemyTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::CounterReactionOfEnemy(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealEnemyBlueprintIsCompleteTest, "RobotRoguelite.Combat.Enemy.RealEnemyBlueprintIsComplete", RRCombatTestFlags)
bool FRRRealEnemyBlueprintIsCompleteTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealEnemyBlueprintIsComplete(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealPlayerCounterSetupIsCompleteTest, "RobotRoguelite.Combat.Counter.RealPlayerCounterSetupIsComplete", RRCombatTestFlags)
bool FRRRealPlayerCounterSetupIsCompleteTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealPlayerCounterSetupIsComplete(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealEnemyAttackHitsPlayerTest, "RobotRoguelite.Combat.Enemy.RealEnemyAttackHitsPlayer", RRCombatTestFlags)
bool FRRRealEnemyAttackHitsPlayerTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealEnemyAttackHitsPlayer(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealCounterConnectsTest, "RobotRoguelite.Combat.Counter.RealCounterConnects", RRCombatTestFlags)
bool FRRRealCounterConnectsTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealCounterConnects(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealPlayerHitsCirclingEnemyTest, "RobotRoguelite.Combat.Enemy.RealPlayerHitsCirclingEnemy", RRCombatTestFlags)
bool FRRRealPlayerHitsCirclingEnemyTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealPlayerHitsCirclingEnemy(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealDefeatMovesAndRecoversTest, "RobotRoguelite.Combat.Hit.RealDefeatMovesAndRecovers", RRCombatTestFlags)
bool FRRRealDefeatMovesAndRecoversTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealDefeatMovesAndRecovers(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealEarlyTurnOnTargetSwitchTest, "RobotRoguelite.Combat.Attack.RealEarlyTurnOnTargetSwitch", RRCombatTestFlags)
bool FRRRealEarlyTurnOnTargetSwitchTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealEarlyTurnOnTargetSwitch(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyMissEndsWarningTest, "RobotRoguelite.Combat.Enemy.MissEndsWarning", RRCombatTestFlags)
bool FRREnemyMissEndsWarningTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::EnemyMissEndsWarning(*this, RRCombatTest::PlayerCharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealCounterDuringLungeTest, "RobotRoguelite.Combat.Counter.RealCounterDuringLunge", RRCombatTestFlags)
bool FRRRealCounterDuringLungeTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealCounterDuringLunge(*this, RRCombatTest::PlayerCharacterClassPath);
}

#endif // WITH_DEV_AUTOMATION_TESTS
