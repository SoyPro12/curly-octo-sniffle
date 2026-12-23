#include "AI/RREnemyBrain.h"
#include "Math/RandomStream.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// Het rekenwerk van het brein, zonder wereld. De scenario's met een echte vijand staan in Combat/RRCombatTestScene.cpp.

namespace
{
	constexpr EAutomationTestFlags EnemyBrainTestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	/** Ronde waarden, los van de standaardwaarden van de game. */
	FRREnemyTuning MakeEnemyBrainTestTuning()
	{
		FRREnemyTuning Tuning;
		Tuning.EngageDistance = 1000.f;
		Tuning.CircleRadius = 300.f;
		Tuning.CircleTolerance = 50.f;
		Tuning.StrafeInputScale = 0.5f;
		Tuning.SeparationDistance = 200.f;
		Tuning.AttackRange = 400.f;
		Tuning.MinAttackInterval = 2.f;
		Tuning.MaxAttackInterval = 5.f;
		return Tuning;
	}

	/** Een vijand op Location met zijn doelwit in de oorsprong, op een andere hoogte: die telt nergens mee. */
	RREnemyBrain::FMoveContext MakeEnemyBrainTestContext(const FVector& Location, TConstArrayView<FVector> Neighbours = {}, double OrbitDirection = 1.0)
	{
		RREnemyBrain::FMoveContext Context;
		Context.Location = Location;
		Context.TargetLocation = FVector(0.0, 0.0, 80.0);
		Context.Neighbours = Neighbours;
		Context.OrbitDirection = OrbitDirection;
		return Context;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyBrainShouldEngageTest, "RobotRoguelite.AI.EnemyBrain.ShouldEngage", EnemyBrainTestFlags)
bool FRREnemyBrainShouldEngageTest::RunTest(const FString& Parameters)
{
	const FRREnemyTuning Tuning = MakeEnemyBrainTestTuning();
	TestTrue(TEXT("Dichtbij komt de vijand in actie"), RREnemyBrain::ShouldEngage(100.0, Tuning));
	TestTrue(TEXT("Op precies EngageDistance ook"), RREnemyBrain::ShouldEngage(1000.0, Tuning));
	TestFalse(TEXT("Verder weg blijft hij staan"), RREnemyBrain::ShouldEngage(1001.0, Tuning));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyBrainApproachOrCircleTest, "RobotRoguelite.AI.EnemyBrain.ApproachOrCircle", EnemyBrainTestFlags)
bool FRREnemyBrainApproachOrCircleTest::RunTest(const FString& Parameters)
{
	using RREnemyBrain::ChooseApproachOrCircle;
	const FRREnemyTuning Tuning = MakeEnemyBrainTestTuning();

	TestEqual(TEXT("Van ver loopt de vijand door"), ChooseApproachOrCircle(ERREnemyState::Approach, 351.0, Tuning), ERREnemyState::Approach);
	TestEqual(TEXT("Op straal plus speling begint hij te cirkelen"), ChooseApproachOrCircle(ERREnemyState::Approach, 350.0, Tuning), ERREnemyState::Circle);
	TestEqual(TEXT("Tussen de twee grenzen blijft hij cirkelen"), ChooseApproachOrCircle(ERREnemyState::Circle, 351.0, Tuning), ERREnemyState::Circle);
	TestEqual(TEXT("Op straal plus twee keer de speling cirkelt hij nog"), ChooseApproachOrCircle(ERREnemyState::Circle, 400.0, Tuning), ERREnemyState::Circle);
	TestEqual(TEXT("Verder weg gaat hij er weer op af"), ChooseApproachOrCircle(ERREnemyState::Circle, 401.0, Tuning), ERREnemyState::Approach);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyBrainApproachInputTest, "RobotRoguelite.AI.EnemyBrain.ApproachInput", EnemyBrainTestFlags)
bool FRREnemyBrainApproachInputTest::RunTest(const FString& Parameters)
{
	using RREnemyBrain::ComputeMoveInput;
	const FRREnemyTuning Tuning = MakeEnemyBrainTestTuning();

	// Een buur in de weg telt niet: naderen gaat recht naar het doelwit.
	const FVector Neighbour(-750.0, 10.0, 0.0);
	const RREnemyBrain::FMoveContext Context = MakeEnemyBrainTestContext(FVector(-800.0, 0.0, 0.0), MakeArrayView(&Neighbour, 1));
	TestEqual(TEXT("Naderen gaat op volle snelheid recht naar het doelwit, horizontaal"), ComputeMoveInput(ERREnemyState::Approach, Context, Tuning), FVector(1.0, 0.0, 0.0));

	for (const ERREnemyState State : {ERREnemyState::Idle, ERREnemyState::Telegraph, ERREnemyState::Attack, ERREnemyState::Staggered, ERREnemyState::Defeated})
	{
		TestEqual(*FString::Printf(TEXT("%s geeft geen bewegingsinvoer"), *UEnum::GetValueAsString(State)), ComputeMoveInput(State, Context, Tuning), FVector::ZeroVector);
	}
	TestEqual(TEXT("Op dezelfde plek als het doelwit is er geen richting"), ComputeMoveInput(ERREnemyState::Approach, MakeEnemyBrainTestContext(FVector::ZeroVector), Tuning), FVector::ZeroVector);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyBrainRingInputTest, "RobotRoguelite.AI.EnemyBrain.RingInput", EnemyBrainTestFlags)
bool FRREnemyBrainRingInputTest::RunTest(const FString& Parameters)
{
	using RREnemyBrain::ComputeMoveInput;

	// Zonder rondlopen blijft alleen het houden van de ring over. De vijand staat aan de kant van -X: naar het doelwit is +X.
	FRREnemyTuning Tuning = MakeEnemyBrainTestTuning();
	Tuning.StrafeInputScale = 0.f;
	const auto InputAt = [&Tuning](double Distance) {
		return ComputeMoveInput(ERREnemyState::Circle, MakeEnemyBrainTestContext(FVector(-Distance, 0.0, 0.0)), Tuning);
	};
	TestEqual(TEXT("Op de ring is er geen correctie"), InputAt(300.0), FVector::ZeroVector);
	TestEqual(TEXT("Een halve speling te ver: op halve snelheid ernaartoe"), InputAt(325.0), FVector(0.5, 0.0, 0.0));
	TestEqual(TEXT("Een halve speling te dicht: op halve snelheid achteruit"), InputAt(275.0), FVector(-0.5, 0.0, 0.0));
	TestEqual(TEXT("Ver buiten de ring: hoogstens volle snelheid"), InputAt(395.0), FVector(1.0, 0.0, 0.0));
	TestEqual(TEXT("Vlak bij het doelwit: hoogstens volle snelheid achteruit"), InputAt(90.0), FVector(-1.0, 0.0, 0.0));

	// Een speling van nul mag niet delen door nul.
	Tuning.CircleTolerance = 0.f;
	TestEqual(TEXT("Zonder speling is er op de ring geen correctie"), InputAt(300.0), FVector::ZeroVector);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyBrainOrbitInputTest, "RobotRoguelite.AI.EnemyBrain.OrbitInput", EnemyBrainTestFlags)
bool FRREnemyBrainOrbitInputTest::RunTest(const FString& Parameters)
{
	using RREnemyBrain::ComputeMoveInput;
	const FRREnemyTuning Tuning = MakeEnemyBrainTestTuning();
	const FVector OnRing(-300.0, 0.0, 0.0);

	const FVector Clockwise = ComputeMoveInput(ERREnemyState::Circle, MakeEnemyBrainTestContext(OnRing), Tuning);
	const FVector CounterClockwise = ComputeMoveInput(ERREnemyState::Circle, MakeEnemyBrainTestContext(OnRing, {}, -1.0), Tuning);
	TestEqual(TEXT("Op de ring loopt de vijand er dwars langs, op StrafeInputScale"), Clockwise, FVector(0.0, -0.5, 0.0));
	TestEqual(TEXT("De andere kant op is het omgekeerde"), CounterClockwise, FVector(0.0, 0.5, 0.0));
	TestEqual(TEXT("Recover beweegt zoals Circle"), ComputeMoveInput(ERREnemyState::Recover, MakeEnemyBrainTestContext(OnRing), Tuning), Clockwise);

	const FVector Outside = ComputeMoveInput(ERREnemyState::Circle, MakeEnemyBrainTestContext(FVector(-350.0, 0.0, 0.0)), Tuning);
	TestEqual(TEXT("Samen met de ring houden blijft de invoer hoogstens 1 lang"), Outside.Size(), 1.0, 1.e-4);
	TestTrue(TEXT("Buiten de ring loopt hij schuin naar binnen"), Outside.X > 0.0 && Outside.Y < 0.0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyBrainSeparationInputTest, "RobotRoguelite.AI.EnemyBrain.SeparationInput", EnemyBrainTestFlags)
bool FRREnemyBrainSeparationInputTest::RunTest(const FString& Parameters)
{
	using RREnemyBrain::ComputeMoveInput;
	FRREnemyTuning Tuning = MakeEnemyBrainTestTuning();
	Tuning.StrafeInputScale = 0.f;
	const FVector OnRing(-300.0, 0.0, 0.0);
	const auto InputWith = [&Tuning, &OnRing](const TArray<FVector>& Neighbours) {
		return ComputeMoveInput(ERREnemyState::Circle, MakeEnemyBrainTestContext(OnRing, Neighbours), Tuning);
	};

	TestEqual(TEXT("Een buur op een kwart van de afstand duwt op drie kwart van de snelheid weg, horizontaal"), InputWith({OnRing + FVector(0.0, 50.0, 0.0)}), FVector(0.0, -0.75, 0.0));
	TestEqual(TEXT("Een buur verder weg duwt minder"), InputWith({OnRing + FVector(0.0, 150.0, 0.0)}), FVector(0.0, -0.25, 0.0));
	TestEqual(TEXT("Een buur voorbij SeparationDistance telt niet"), InputWith({OnRing + FVector(0.0, 250.0, 0.0)}), FVector::ZeroVector);
	TestEqual(TEXT("Twee buren aan weerszijden heffen elkaar op"), InputWith({OnRing + FVector(0.0, 50.0, 0.0), OnRing - FVector(0.0, 50.0, 0.0)}), FVector::ZeroVector);
	TestEqual(TEXT("Twee buren aan dezelfde kant duwen samen hoogstens op volle snelheid"), InputWith({OnRing + FVector(0.0, 50.0, 0.0), OnRing + FVector(0.0, 60.0, 0.0)}), FVector(0.0, -1.0, 0.0));
	TestEqual(TEXT("Een buur op dezelfde plek geeft geen richting"), InputWith({OnRing}), FVector::ZeroVector);

	Tuning.SeparationDistance = 0.f;
	TestEqual(TEXT("Met SeparationDistance 0 wijkt hij niet uit"), InputWith({OnRing + FVector(0.0, 50.0, 0.0)}), FVector::ZeroVector);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyBrainCanStartAttackTest, "RobotRoguelite.AI.EnemyBrain.CanStartAttack", EnemyBrainTestFlags)
bool FRREnemyBrainCanStartAttackTest::RunTest(const FString& Parameters)
{
	using RREnemyBrain::CanStartAttack;
	const FRREnemyTuning Tuning = MakeEnemyBrainTestTuning();
	RREnemyBrain::FAttackContext Good;
	Good.Distance = 400.0;
	Good.HeightDifference = 150.0;
	Good.MaxHeightDifference = 150.0;
	Good.bInSight = true;
	Good.bTargetAttackable = true;
	TestTrue(TEXT("Op AttackRange, op de grens in hoogte, in zicht en aanvalbaar: de aanval mag"), CanStartAttack(Good, Tuning));

	RREnemyBrain::FAttackContext TooFar = Good;
	TooFar.Distance = 401.0;
	TestFalse(TEXT("Te ver: niet"), CanStartAttack(TooFar, Tuning));
	RREnemyBrain::FAttackContext Hidden = Good;
	Hidden.bInSight = false;
	TestFalse(TEXT("Uit het zicht: niet"), CanStartAttack(Hidden, Tuning));
	RREnemyBrain::FAttackContext Refused = Good;
	Refused.bTargetAttackable = false;
	TestFalse(TEXT("Een doelwit dat niet aanvalbaar is: niet"), CanStartAttack(Refused, Tuning));
	RREnemyBrain::FAttackContext TooHigh = Good;
	TooHigh.HeightDifference = 151.0;
	TestFalse(TEXT("Te hoog: niet"), CanStartAttack(TooHigh, Tuning));
	RREnemyBrain::FAttackContext TooLow = Good;
	TooLow.HeightDifference = -151.0;
	TestFalse(TEXT("Te laag: niet"), CanStartAttack(TooLow, Tuning));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyBrainReverseOrbitTest, "RobotRoguelite.AI.EnemyBrain.ReverseOrbit", EnemyBrainTestFlags)
bool FRREnemyBrainReverseOrbitTest::RunTest(const FString& Parameters)
{
	// De vijand staat aan de kant van -X; met richting 1 loopt hij naar -Y.
	const FRREnemyTuning Tuning = MakeEnemyBrainTestTuning();
	const FVector OnRing(-300.0, 0.0, 0.0);
	const FVector Ahead = OnRing + FVector(0.0, -150.0, 0.0);
	const FVector Behind = OnRing + FVector(0.0, 150.0, 0.0);
	const auto Reverses = [&Tuning, &OnRing](const TArray<FVector>& Neighbours, double OrbitDirection = 1.0) {
		return RREnemyBrain::ShouldReverseOrbit(MakeEnemyBrainTestContext(OnRing, Neighbours, OrbitDirection), Tuning);
	};

	TestFalse(TEXT("Zonder buren loopt de vijand door"), Reverses({}));
	TestTrue(TEXT("Voor een buur in zijn looprichting keert hij om"), Reverses({Ahead}));
	TestFalse(TEXT("Daarna staat die buur achter hem en keert hij niet opnieuw om"), Reverses({Ahead}, -1.0));
	TestFalse(TEXT("Voor een buur achter hem keert hij niet om"), Reverses({Behind}));
	TestTrue(TEXT("In de andere richting is dat net omgekeerd"), Reverses({Behind}, -1.0));
	TestFalse(TEXT("Een buur voorbij SeparationDistance telt niet"), Reverses({OnRing + FVector(0.0, -200.0, 0.0)}));
	TestFalse(TEXT("Tussen twee buren keert hij niet om"), Reverses({Ahead, Behind}));
	TestFalse(TEXT("Ook niet in de andere richting"), Reverses({Ahead, Behind}, -1.0));
	TestTrue(TEXT("Een buur achter hem voorbij SeparationDistance houdt hem niet tegen"), Reverses({Ahead, OnRing + FVector(0.0, 250.0, 0.0)}));
	TestFalse(TEXT("Een buur recht achter de ring staat niet in de weg"), Reverses({OnRing + FVector(-50.0, 0.0, 0.0)}));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRREnemyBrainAttackIntervalTest, "RobotRoguelite.AI.EnemyBrain.AttackInterval", EnemyBrainTestFlags)
bool FRREnemyBrainAttackIntervalTest::RunTest(const FString& Parameters)
{
	using RREnemyBrain::DrawAttackInterval;
	FRREnemyTuning Tuning = MakeEnemyBrainTestTuning();
	const FRandomStream First(7);
	const FRandomStream Same(7);

	float Shortest = UE_BIG_NUMBER;
	float Longest = 0.f;
	bool bSame = true;
	for (int32 Draw = 0; Draw < 200; ++Draw)
	{
		const float Interval = DrawAttackInterval(First, Tuning);
		bSame &= Interval == DrawAttackInterval(Same, Tuning);
		Shortest = FMath::Min(Shortest, Interval);
		Longest = FMath::Max(Longest, Interval);
	}
	TestTrue(TEXT("Nooit korter dan MinAttackInterval"), Shortest >= 2.f);
	TestTrue(TEXT("Nooit langer dan MaxAttackInterval"), Longest <= 5.f);
	TestTrue(TEXT("De waarden liggen over het hele bereik"), Shortest < 2.3f && Longest > 4.7f);
	TestTrue(TEXT("Hetzelfde zaadje geeft dezelfde wachttijden"), bSame);

	Tuning.MaxAttackInterval = 1.f;
	TestEqual(TEXT("Staat het maximum onder het minimum, dan telt het minimum"), DrawAttackInterval(First, Tuning), 2.f);
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
