#include "Combat/CombatTargeting.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCombatSelectNearestWithoutDirection, "RobotRoguelite.Combat.Targeting.NearestWithoutDirection", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FCombatSelectNearestWithoutDirection::RunTest(const FString& Parameters)
{
	const TArray<FVector> Candidates = {FVector(500, 0, 0), FVector(-200, 0, 0), FVector(0, 300, 0)};
	const int32 Index = FCombatTargeting::SelectBestTarget(FVector::ZeroVector, FVector::ZeroVector, Candidates, FCombatTargetingParams());
	TestEqual(TEXT("Zonder richting wint het dichtstbijzijnde doelwit, ook achter de speler"), Index, 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCombatSelectIgnoresOutOfRange, "RobotRoguelite.Combat.Targeting.IgnoresOutOfRange", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FCombatSelectIgnoresOutOfRange::RunTest(const FString& Parameters)
{
	FCombatTargetingParams Params;
	Params.MaxDistance = 400.f;
	const TArray<FVector> Candidates = {FVector(401, 0, 0), FVector(0, -1000, 0)};
	TestEqual(TEXT("Alles buiten bereik: geen doelwit"), FCombatTargeting::SelectBestTarget(FVector::ZeroVector, FVector::ZeroVector, Candidates, Params), (int32)INDEX_NONE);
	TestEqual(TEXT("Lege lijst: geen doelwit"), FCombatTargeting::SelectBestTarget(FVector::ZeroVector, FVector::ForwardVector, TArray<FVector>(), Params), (int32)INDEX_NONE);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCombatSelectIgnoresHeight, "RobotRoguelite.Combat.Targeting.IgnoresHeight", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FCombatSelectIgnoresHeight::RunTest(const FString& Parameters)
{
	FCombatTargetingParams Params;
	Params.MaxDistance = 400.f;
	const TArray<FVector> Candidates = {FVector(300, 0, 5000)};
	TestEqual(TEXT("Hoogteverschil telt niet mee in de afstand"), FCombatTargeting::SelectBestTarget(FVector::ZeroVector, FVector::ZeroVector, Candidates, Params), 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCombatSelectPrefersDirection, "RobotRoguelite.Combat.Targeting.PrefersStickDirection", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FCombatSelectPrefersDirection::RunTest(const FString& Parameters)
{
	// Dichtbij schuin links, verder weg recht vooruit. Stick vooruit moet het doelwit vooruit kiezen.
	const TArray<FVector> Candidates = {FVector(150, -120, 0), FVector(600, 0, 0)};
	const int32 Index = FCombatTargeting::SelectBestTarget(FVector::ZeroVector, FVector(1, 0, 0), Candidates, FCombatTargetingParams());
	TestEqual(TEXT("Doelwit in de stickrichting wint van een dichter doelwit schuin opzij"), Index, 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCombatSelectRespectsCone, "RobotRoguelite.Combat.Targeting.RespectsCone", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FCombatSelectRespectsCone::RunTest(const FString& Parameters)
{
	FCombatTargetingParams Params;
	Params.MaxAngleDegrees = 45.f;
	const TArray<FVector> Candidates = {FVector(-100, 0, 0), FVector(100, 150, 0)};
	TestEqual(TEXT("Doelwitten buiten de kegel tellen niet"), FCombatTargeting::SelectBestTarget(FVector::ZeroVector, FVector(1, 0, 0), Candidates, Params), (int32)INDEX_NONE);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCombatWarpStopsInFrontOfTarget, "RobotRoguelite.Combat.Warp.StopsInFrontOfTarget", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FCombatWarpStopsInFrontOfTarget::RunTest(const FString& Parameters)
{
	const FTransform Warp = FCombatTargeting::ComputeWarpTransform(FVector(0, 0, 90), FVector(500, 0, 120), 100.f, FVector::ForwardVector);
	TestTrue(TEXT("Warp-punt ligt StopDistance voor het doelwit, op de hoogte van de aanvaller"), Warp.GetLocation().Equals(FVector(400, 0, 90), 0.01f));
	TestTrue(TEXT("Aanvaller kijkt naar het doelwit"), FMath::IsNearlyEqual(Warp.Rotator().Yaw, 0.f, 0.01f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCombatWarpFacesDiagonalTarget, "RobotRoguelite.Combat.Warp.FacesDiagonalTarget", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FCombatWarpFacesDiagonalTarget::RunTest(const FString& Parameters)
{
	const FTransform Warp = FCombatTargeting::ComputeWarpTransform(FVector::ZeroVector, FVector(0, 300, 0), 100.f, FVector::ForwardVector);
	TestTrue(TEXT("Warp-punt op de lijn naar het doelwit"), Warp.GetLocation().Equals(FVector(0, 200, 0), 0.01f));
	TestTrue(TEXT("Yaw 90 graden naar een doelwit rechts"), FMath::IsNearlyEqual(Warp.Rotator().Yaw, 90.f, 0.01f));
	TestTrue(TEXT("Geen pitch"), FMath::IsNearlyZero(Warp.Rotator().Pitch, 0.01f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCombatWarpNoBackwardWarp, "RobotRoguelite.Combat.Warp.NoBackwardWarp", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FCombatWarpNoBackwardWarp::RunTest(const FString& Parameters)
{
	const FVector Attacker(10, 0, 0);
	const FTransform Warp = FCombatTargeting::ComputeWarpTransform(Attacker, FVector(60, 0, 0), 100.f, FVector::ForwardVector);
	TestTrue(TEXT("Al dichter dan StopDistance: blijft staan"), Warp.GetLocation().Equals(Attacker, 0.01f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCombatWarpSameLocationUsesFallback, "RobotRoguelite.Combat.Warp.SameLocationUsesFallback", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FCombatWarpSameLocationUsesFallback::RunTest(const FString& Parameters)
{
	const FTransform Warp = FCombatTargeting::ComputeWarpTransform(FVector::ZeroVector, FVector::ZeroVector, 100.f, FVector(-1, 0, 0));
	TestTrue(TEXT("Zelfde plek: geen NaN en blijft staan"), Warp.GetLocation().Equals(FVector::ZeroVector, 0.01f) && !Warp.ContainsNaN());
	TestTrue(TEXT("Kijkt in de fallback-richting"), FMath::IsNearlyEqual(FMath::Abs(Warp.Rotator().Yaw), 180.f, 0.01f));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
