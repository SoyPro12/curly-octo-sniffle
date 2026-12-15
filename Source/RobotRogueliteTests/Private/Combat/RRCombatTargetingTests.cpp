#include "Combat/RRCombatTargeting.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	constexpr EAutomationTestFlags RRTargetingTestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRSelectNearestTargetTest, "RobotRoguelite.Combat.Targeting.SelectNearestTarget", RRTargetingTestFlags)
bool FRRSelectNearestTargetTest::RunTest(const FString& Parameters)
{
	const FVector Attacker(100.0, 100.0, 90.0);
	const float MaxHeightDifference = 150.f;
	const int32 NoTarget = INDEX_NONE;

	{
		const TArray<FVector> Candidates = {FVector(600.0, 100.0, 90.0), FVector(100.0, 300.0, 90.0), FVector(-300.0, 100.0, 90.0)};
		TestEqual(TEXT("Kiest de dichtste kandidaat binnen bereik"), RRCombatTargeting::SelectNearestTarget(Attacker, Candidates, 1000.f, MaxHeightDifference), 1);
	}

	{
		const TArray<FVector> Candidates = {FVector(900.0, 100.0, 90.0), FVector(100.0, 800.0, 90.0)};
		TestEqual(TEXT("Geen doelwit als alles buiten bereik staat"), RRCombatTargeting::SelectNearestTarget(Attacker, Candidates, 600.f, MaxHeightDifference), NoTarget);
	}

	{
		const TArray<FVector> Candidates = {FVector(700.0, 100.0, 90.0)};
		TestEqual(TEXT("Een doelwit precies op de grens telt mee"), RRCombatTargeting::SelectNearestTarget(Attacker, Candidates, 600.f, MaxHeightDifference), 0);
	}

	{
		// Een klein hoogteverschil verandert de afstand niet: die wordt in het horizontale vlak gemeten.
		const TArray<FVector> Candidates = {FVector(400.0, 100.0, 90.0), FVector(390.0, 100.0, 200.0)};
		TestEqual(TEXT("Meet de afstand horizontaal"), RRCombatTargeting::SelectNearestTarget(Attacker, Candidates, 600.f, MaxHeightDifference), 1);
	}

	{
		// Een doelwit op een platform recht boven de aanvaller staat horizontaal het dichtst, maar is niet te raken.
		const TArray<FVector> Candidates = {FVector(300.0, 100.0, 90.0), FVector(100.0, 100.0, 400.0), FVector(120.0, 100.0, -200.0)};
		TestEqual(TEXT("Slaat doelwitten op een ander niveau over"), RRCombatTargeting::SelectNearestTarget(Attacker, Candidates, 600.f, MaxHeightDifference), 0);
	}

	{
		const TArray<FVector> Candidates = {FVector(100.0, 100.0, 400.0)};
		TestEqual(TEXT("Geen doelwit als het enige doelwit op een ander niveau staat"), RRCombatTargeting::SelectNearestTarget(Attacker, Candidates, 600.f, MaxHeightDifference), NoTarget);
	}

	{
		TestEqual(TEXT("Lege lijst geeft geen doelwit"), RRCombatTargeting::SelectNearestTarget(Attacker, TConstArrayView<FVector>(), 600.f, MaxHeightDifference), NoTarget);
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRComputeWarpPointTest, "RobotRoguelite.Combat.Targeting.ComputeWarpPoint", RRTargetingTestFlags)
bool FRRComputeWarpPointTest::RunTest(const FString& Parameters)
{
	const FRotator AttackerRotation(0.0, 45.0, 0.0);

	{
		// Doelwit 500 cm verder langs +X, afstand houden op 90 cm: de aanvaller eindigt 410 cm verder en kijkt langs +X.
		const FRRWarpPoint Point = RRCombatTargeting::ComputeWarpPoint(FVector(0.0, 0.0, 90.0), AttackerRotation, FVector(500.0, 0.0, 90.0), 90.f);
		TestEqual(TEXT("Stopt op de aanvalsafstand voor het doelwit"), Point.Location, FVector(410.0, 0.0, 90.0), 0.01f);
		TestEqual(TEXT("Kijkt naar het doelwit"), Point.Rotation, FRotator(0.0, 0.0, 0.0), 0.01f);
	}

	{
		// Schuin doelwit: 300 cm langs -Y.
		const FRRWarpPoint Point = RRCombatTargeting::ComputeWarpPoint(FVector(100.0, 100.0, 90.0), AttackerRotation, FVector(100.0, -200.0, 90.0), 100.f);
		TestEqual(TEXT("Blijft op de lijn tussen aanvaller en doelwit"), Point.Location, FVector(100.0, -100.0, 90.0), 0.01f);
		TestEqual(TEXT("Draait naar -Y"), Point.Rotation, FRotator(0.0, -90.0, 0.0), 0.01f);
	}

	{
		// Het doelwit staat hoger: de aanvaller houdt zijn eigen hoogte en kantelt niet.
		const FRRWarpPoint Point = RRCombatTargeting::ComputeWarpPoint(FVector(0.0, 0.0, 90.0), AttackerRotation, FVector(0.0, 400.0, 250.0), 90.f);
		TestEqual(TEXT("Houdt de hoogte van de aanvaller"), Point.Location, FVector(0.0, 310.0, 90.0), 0.01f);
		TestEqual(TEXT("Draait alleen om de verticale as"), Point.Rotation, FRotator(0.0, 90.0, 0.0), 0.01f);
	}

	{
		// Al dichter dan de aanvalsafstand: niet achteruit stappen, wel naar het doelwit draaien.
		const FVector Attacker(0.0, 0.0, 90.0);
		const FRRWarpPoint Point = RRCombatTargeting::ComputeWarpPoint(Attacker, AttackerRotation, FVector(-50.0, 0.0, 90.0), 90.f);
		TestEqual(TEXT("Blijft staan als het doelwit al dichtbij is"), Point.Location, Attacker, 0.01f);
		TestEqual(TEXT("Draait wel naar het doelwit"), FMath::Abs(Point.Rotation.Yaw), 180.0, 0.01);
	}

	{
		// Aanvaller en doelwit op dezelfde plek: geen richting te bepalen, dus plek en kijkrichting blijven.
		const FVector Attacker(20.0, 30.0, 90.0);
		const FRRWarpPoint Point = RRCombatTargeting::ComputeWarpPoint(Attacker, AttackerRotation, FVector(20.0, 30.0, 150.0), 90.f);
		TestEqual(TEXT("Blijft staan zonder richting"), Point.Location, Attacker, 0.01f);
		TestEqual(TEXT("Houdt de kijkrichting zonder richting"), Point.Rotation, AttackerRotation, 0.01f);
		TestFalse(TEXT("Geen NaN in het resultaat"), Point.Location.ContainsNaN() || Point.Rotation.ContainsNaN());
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
