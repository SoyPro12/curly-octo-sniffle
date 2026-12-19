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

namespace
{
	/** De standaardwaarden van het combat-component: bereik 600 cm, kegel 60 graden, hoek 1, afstand 0,5. */
	RRCombatTargeting::FTargetSelectionSettings DefaultSelectionSettings()
	{
		RRCombatTargeting::FTargetSelectionSettings Settings;
		Settings.MaxDistance = 600.f;
		Settings.MaxHeightDifference = 150.f;
		Settings.ConeHalfAngle = 60.f;
		Settings.AngleWeight = 1.f;
		Settings.DistanceWeight = 0.5f;
		return Settings;
	}

	/** Plek op Distance cm van Origin, onder een hoek van Yaw graden (0 is +X, 90 is +Y), op dezelfde hoogte. */
	FVector AtAngle(const FVector& Origin, double Yaw, double Distance)
	{
		return Origin + FRotator(0.0, Yaw, 0.0).Vector() * Distance;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRSelectTargetInDirectionTest, "RobotRoguelite.Combat.Targeting.SelectTargetInDirection", RRTargetingTestFlags)
bool FRRSelectTargetInDirectionTest::RunTest(const FString& Parameters)
{
	using namespace RRCombatTargeting;

	const FVector Attacker(100.0, 100.0, 90.0);
	const FTargetSelectionSettings Settings = DefaultSelectionSettings();
	const FVector Right(0.0, 1.0, 0.0);
	const int32 NoTarget = INDEX_NONE;

	{
		// Neutraal: precies SelectNearestTarget, ook met doelwitten achter de aanvaller.
		const TArray<FVector> Candidates = {AtAngle(Attacker, 0.0, 400.0), AtAngle(Attacker, 180.0, 150.0), AtAngle(Attacker, 90.0, 300.0)};
		TestEqual(TEXT("Neutraal kiest het dichtste"), SelectTargetInDirection(Attacker, FVector::ZeroVector, Candidates, Settings), 1);
		TestEqual(TEXT("Neutraal is hetzelfde als SelectNearestTarget"), SelectTargetInDirection(Attacker, FVector::ZeroVector, Candidates, Settings), SelectNearestTarget(Attacker, Candidates, Settings.MaxDistance, Settings.MaxHeightDifference));
		TestEqual(TEXT("Een bijna nulle stick is neutraal"), SelectTargetInDirection(Attacker, FVector(1.e-6, -1.e-6, 0.0), Candidates, Settings), 1);
		TestEqual(TEXT("Een stick recht omhoog is horizontaal neutraal"), SelectTargetInDirection(Attacker, FVector(0.0, 0.0, 1.0), Candidates, Settings), 1);
		TestTrue(TEXT("IsNeutralDirection: nul is neutraal"), IsNeutralDirection(FVector::ZeroVector));
		TestFalse(TEXT("IsNeutralDirection: een halve stick is niet neutraal"), IsNeutralDirection(FVector(0.5, 0.0, 0.0)));
	}

	{
		// Links en rechts een doelwit; het linkse staat dichter. De stick kiest.
		const TArray<FVector> Candidates = {AtAngle(Attacker, -90.0, 200.0), AtAngle(Attacker, 90.0, 400.0)};
		TestEqual(TEXT("Stick naar rechts kiest het rechtse, ook als het verder staat"), SelectTargetInDirection(Attacker, Right, Candidates, Settings), 1);
		TestEqual(TEXT("Stick naar links kiest het linkse"), SelectTargetInDirection(Attacker, -Right, Candidates, Settings), 0);
		TestEqual(TEXT("De lengte van de stick telt niet"), SelectTargetInDirection(Attacker, Right * 0.3, Candidates, Settings), 1);
	}

	{
		// Kegel: 60 graden naar elke kant, de grens telt mee, met een marge van ConeEdgeTolerance voor de afronding.
		const TArray<FVector> Inside = {AtAngle(Attacker, 59.0, 300.0)};
		const TArray<FVector> OnEdge = {AtAngle(Attacker, 60.0, 300.0)};
		const TArray<FVector> WithinEdgeTolerance = {AtAngle(Attacker, 60.0 + 0.5 * ConeEdgeTolerance, 300.0)};
		const TArray<FVector> PastEdgeTolerance = {AtAngle(Attacker, 60.0 + 2.0 * ConeEdgeTolerance, 300.0)};
		const TArray<FVector> Outside = {AtAngle(Attacker, 61.0, 300.0), AtAngle(Attacker, -75.0, 100.0), AtAngle(Attacker, 180.0, 100.0)};
		TestEqual(TEXT("Binnen de kegel is een kandidaat"), SelectTargetInDirection(Attacker, FVector::ForwardVector, Inside, Settings), 0);
		TestEqual(TEXT("Op de rand van de kegel is een kandidaat"), SelectTargetInDirection(Attacker, FVector::ForwardVector, OnEdge, Settings), 0);
		TestEqual(TEXT("Binnen de marge op de rand is een kandidaat"), SelectTargetInDirection(Attacker, FVector::ForwardVector, WithinEdgeTolerance, Settings), 0);
		TestEqual(TEXT("Voorbij de marge op de rand is geen kandidaat"), SelectTargetInDirection(Attacker, FVector::ForwardVector, PastEdgeTolerance, Settings), NoTarget);
		const TOptional<double> EdgeScore = ScoreTargetInDirection(Attacker, FVector::ForwardVector, WithinEdgeTolerance[0], Settings);
		TestTrue(TEXT("Op de rand is de hoekscore 0, niet negatief"), EdgeScore.IsSet() && EdgeScore.GetValue() >= 0.5 * (1.0 - 300.0 / 600.0) - 1.e-9);
		TestEqual(TEXT("Niets in de kegel geeft geen doelwit, ook als er doelwitten dichtbij staan"), SelectTargetInDirection(Attacker, FVector::ForwardVector, Outside, Settings), NoTarget);
	}

	{
		// Score: een ver doelwit recht vooruit tegen een dicht doelwit schuin. Met de standaardgewichten wint het verre
		// van een dicht doelwit op meer dan ongeveer 30 graden.
		const FVector Far = AtAngle(Attacker, 0.0, 550.0);
		TestEqual(TEXT("Recht vooruit en ver wint van dichtbij op 35 graden"), SelectTargetInDirection(Attacker, FVector::ForwardVector, TArray<FVector>{AtAngle(Attacker, 35.0, 50.0), Far}, Settings), 1);
		TestEqual(TEXT("Dichtbij op 10 graden wint van recht vooruit en ver"), SelectTargetInDirection(Attacker, FVector::ForwardVector, TArray<FVector>{AtAngle(Attacker, 10.0, 50.0), Far}, Settings), 0);

		const TOptional<double> Score = ScoreTargetInDirection(Attacker, FVector::ForwardVector, AtAngle(Attacker, 30.0, 300.0), Settings);
		if (TestTrue(TEXT("Een doelwit in de kegel heeft een score"), Score.IsSet()))
		{
			TestEqual(TEXT("Score = hoekgewicht x (1 - hoek / kegel) + afstandsgewicht x (1 - afstand / bereik)"), Score.GetValue(), 1.0 * 0.5 + 0.5 * 0.5, 1.e-6);
		}
		TestFalse(TEXT("Een doelwit buiten de kegel heeft geen score"), ScoreTargetInDirection(Attacker, FVector::ForwardVector, AtAngle(Attacker, 90.0, 300.0), Settings).IsSet());

		// Met andere gewichten beslist de afstand.
		FTargetSelectionSettings DistanceOnly = Settings;
		DistanceOnly.AngleWeight = 0.f;
		DistanceOnly.DistanceWeight = 1.f;
		TestEqual(TEXT("Zonder hoekgewicht wint het dichtste in de kegel"), SelectTargetInDirection(Attacker, FVector::ForwardVector, TArray<FVector>{Far, AtAngle(Attacker, 50.0, 100.0)}, DistanceOnly), 1);
	}

	{
		// Gelijke score: het dichtste; is ook dat gelijk, het eerste in de lijst.
		FTargetSelectionSettings AngleOnly = Settings;
		AngleOnly.DistanceWeight = 0.f;
		const TArray<FVector> SameAngle = {AtAngle(Attacker, 0.0, 400.0), AtAngle(Attacker, 0.0, 200.0), AtAngle(Attacker, 0.0, 300.0)};
		TestEqual(TEXT("Gelijke score: het dichtste wint"), SelectTargetInDirection(Attacker, FVector::ForwardVector, SameAngle, AngleOnly), 1);

		const TArray<FVector> Mirror = {AtAngle(Attacker, 20.0, 250.0), AtAngle(Attacker, -20.0, 250.0)};
		TestEqual(TEXT("Gelijke score en afstand: het eerste in de lijst"), SelectTargetInDirection(Attacker, FVector::ForwardVector, Mirror, Settings), 0);
		const TArray<FVector> MirrorSwapped = {Mirror[1], Mirror[0]};
		TestEqual(TEXT("Gelijke score en afstand, omgekeerde lijst: weer het eerste"), SelectTargetInDirection(Attacker, FVector::ForwardVector, MirrorSwapped, Settings), 0);

		// Met de standaardgewichten: recht vooruit op 500 cm en op 20 graden op 100 cm geven dezelfde score.
		const TArray<FVector> EqualMixed = {AtAngle(Attacker, 0.0, 500.0), AtAngle(Attacker, 20.0, 100.0)};
		TestEqual(TEXT("Gelijke score uit hoek en afstand: het dichtste wint"), SelectTargetInDirection(Attacker, FVector::ForwardVector, EqualMixed, Settings), 1);
	}

	{
		// Een doelwit op de plek van de aanvaller ligt in elke kegel.
		const TArray<FVector> OnTop = {Attacker + FVector(0.0, 0.0, 50.0)};
		TestEqual(TEXT("Afstand nul: in de kegel, ook met de stick naar achter"), SelectTargetInDirection(Attacker, -FVector::ForwardVector, OnTop, Settings), 0);
		TestEqual(TEXT("Afstand nul: de hoek is 0"), ComputeHorizontalAngle(Attacker, -FVector::ForwardVector, OnTop[0]), 0.0, 1.e-9);

		// Bijna op dezelfde plek (onder SameSpotDistance): een halve cm achter de aanvaller met de stick vooruit ligt in de kegel.
		const TArray<FVector> JustBehind = {Attacker - FVector(0.5 * SameSpotDistance, 0.0, 0.0)};
		TestEqual(TEXT("Een halve cm achter de aanvaller: hoek 0"), ComputeHorizontalAngle(Attacker, FVector::ForwardVector, JustBehind[0]), 0.0, 1.e-9);
		TestEqual(TEXT("Een halve cm achter de aanvaller: in de kegel van de stick vooruit"), SelectTargetInDirection(Attacker, FVector::ForwardVector, JustBehind, Settings), 0);
		const TArray<FVector> FurtherBehind = {Attacker - FVector(2.0 * SameSpotDistance, 0.0, 0.0)};
		TestEqual(TEXT("Verder dan SameSpotDistance achter de aanvaller: hoek 180"), ComputeHorizontalAngle(Attacker, FVector::ForwardVector, FurtherBehind[0]), 180.0, 1.e-6);
		TestEqual(TEXT("Verder dan SameSpotDistance achter de aanvaller: buiten de kegel"), SelectTargetInDirection(Attacker, FVector::ForwardVector, FurtherBehind, Settings), NoTarget);
	}

	{
		// Hoogteverschil en bereik gelden zoals bij SelectNearestTarget.
		const TArray<FVector> OtherLevel = {AtAngle(Attacker, 0.0, 200.0) + FVector(0.0, 0.0, 300.0), AtAngle(Attacker, 0.0, 400.0)};
		TestEqual(TEXT("Een doelwit op een ander niveau is geen kandidaat"), SelectTargetInDirection(Attacker, FVector::ForwardVector, OtherLevel, Settings), 1);
		const TArray<FVector> OnlyOtherLevel = {OtherLevel[0]};
		TestEqual(TEXT("Alleen een doelwit op een ander niveau: geen doelwit"), SelectTargetInDirection(Attacker, FVector::ForwardVector, OnlyOtherLevel, Settings), NoTarget);

		const TArray<FVector> OutOfRange = {AtAngle(Attacker, 0.0, 601.0), AtAngle(Attacker, 0.0, 900.0)};
		TestEqual(TEXT("Buiten bereik is geen kandidaat"), SelectTargetInDirection(Attacker, FVector::ForwardVector, OutOfRange, Settings), NoTarget);
		const TArray<FVector> OnRange = {AtAngle(Attacker, 0.0, 600.0)};
		TestEqual(TEXT("Precies op het bereik telt mee"), SelectTargetInDirection(Attacker, FVector::ForwardVector, OnRange, Settings), 0);
		TestEqual(TEXT("Lege lijst geeft geen doelwit"), SelectTargetInDirection(Attacker, FVector::ForwardVector, TConstArrayView<FVector>(), Settings), NoTarget);
	}

	{
		// De hoek wordt horizontaal gemeten: een hoger doelwit recht vooruit heeft hoek 0.
		TestEqual(TEXT("Hoek horizontaal"), ComputeHorizontalAngle(Attacker, FVector(1.0, 0.0, 0.5), Attacker + FVector(200.0, 0.0, 100.0)), 0.0, 1.e-6);
		TestEqual(TEXT("Hoek recht achter is 180"), ComputeHorizontalAngle(Attacker, FVector::ForwardVector, Attacker - FVector(200.0, 0.0, 0.0)), 180.0, 1.e-6);
		TestEqual(TEXT("Hoek opzij is 90, aan beide kanten"), ComputeHorizontalAngle(Attacker, FVector::ForwardVector, Attacker - FVector(0.0, 200.0, 0.0)), 90.0, 1.e-6);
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

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRIsOnLeftTest, "RobotRoguelite.Combat.Targeting.IsOnLeft", RRTargetingTestFlags)
bool FRRIsOnLeftTest::RunTest(const FString& Parameters)
{
	using RRCombatTargeting::IsOnLeft;
	const FVector Attacker(100.0, 100.0, 90.0);
	// Unreal: X vooruit, Y rechts.
	TestTrue(TEXT("Negatieve Y is links"), IsOnLeft(Attacker, FVector::ForwardVector, Attacker + FVector(0.0, -200.0, 0.0)));
	TestFalse(TEXT("Positieve Y is rechts"), IsOnLeft(Attacker, FVector::ForwardVector, Attacker + FVector(0.0, 200.0, 0.0)));
	TestTrue(TEXT("Schuin links achter is links"), IsOnLeft(Attacker, FVector::ForwardVector, Attacker + FVector(-200.0, -10.0, 0.0)));
	TestFalse(TEXT("Recht ervoor is niet links"), IsOnLeft(Attacker, FVector::ForwardVector, Attacker + FVector(200.0, 0.0, 0.0)));
	TestTrue(TEXT("Hangt af van de kijkrichting"), IsOnLeft(Attacker, FVector::RightVector, Attacker + FVector(200.0, 0.0, 0.0)));
	TestFalse(TEXT("Hoogte telt niet"), IsOnLeft(Attacker, FVector::ForwardVector, Attacker + FVector(0.0, 200.0, -500.0)));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
