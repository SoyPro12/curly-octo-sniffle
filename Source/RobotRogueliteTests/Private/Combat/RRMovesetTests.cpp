#include "Animation/AnimMontage.h"
#include "Combat/RRMoveset.h"
#include "Misc/AutomationTest.h"
#include "Misc/DataValidation.h"
#include "UObject/Package.h"
#include "UObject/StrongObjectPtr.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	constexpr EAutomationTestFlags RRMovesetTestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	FRRAttackContext NoTarget()
	{
		return FRRAttackContext();
	}

	FRRAttackContext TargetAt(float Distance)
	{
		FRRAttackContext Context;
		Context.bHasTarget = true;
		Context.TargetDistance = Distance;
		return Context;
	}

	FRRAttackContext TargetAt(float Distance, float Angle)
	{
		FRRAttackContext Context = TargetAt(Distance);
		Context.TargetAngle = Angle;
		return Context;
	}

	FRRAttackConditions Angle(float Min, float Max)
	{
		FRRAttackConditions Conditions;
		Conditions.MinTargetAngle = Min;
		Conditions.MaxTargetAngle = Max;
		return Conditions;
	}

	FRRAttackConditions Distance(float Min, float Max)
	{
		FRRAttackConditions Conditions;
		Conditions.MinTargetDistance = Min;
		Conditions.MaxTargetDistance = Max;
		return Conditions;
	}

	/** Een aanval met een herkenbare schade, zodat de test ziet welke gekozen is. */
	FRRAttackDefinition Attack(float Damage, const FRRAttackConditions& Conditions = FRRAttackConditions())
	{
		FRRAttackDefinition Definition;
		Definition.Damage = Damage;
		Definition.Conditions = Conditions;
		return Definition;
	}

	float DamageOf(const FRRAttackDefinition* Definition)
	{
		return Definition ? Definition->Damage : -1.f;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackConditionsMatchTest, "RobotRoguelite.Combat.Moveset.ConditionsMatch", RRMovesetTestFlags)
bool FRRAttackConditionsMatchTest::RunTest(const FString& Parameters)
{
	{
		const FRRAttackConditions Unbounded = Distance(0.f, 0.f);
		TestTrue(TEXT("Zonder grenzen past een aanval met doelwit"), Unbounded.Matches(TargetAt(250.f)));
		TestTrue(TEXT("Zonder grenzen past een aanval ook zonder doelwit"), Unbounded.Matches(NoTarget()));
	}

	{
		// Alleen een ondergrens: MaxTargetDistance 0 betekent geen bovengrens.
		const FRRAttackConditions Far = Distance(200.f, 0.f);
		TestFalse(TEXT("Een ondergrens vraagt een doelwit"), Far.Matches(NoTarget()));
		TestFalse(TEXT("Onder de ondergrens past de aanval niet"), Far.Matches(TargetAt(150.f)));
		TestTrue(TEXT("Op de ondergrens past de aanval"), Far.Matches(TargetAt(200.f)));
		TestTrue(TEXT("Max 0 is geen bovengrens"), Far.Matches(TargetAt(5000.f)));
	}

	{
		const FRRAttackConditions Close = Distance(0.f, 300.f);
		TestFalse(TEXT("Een bovengrens vraagt een doelwit"), Close.Matches(NoTarget()));
		TestTrue(TEXT("Vlakbij past de aanval"), Close.Matches(TargetAt(0.f)));
		TestTrue(TEXT("Op de bovengrens past de aanval"), Close.Matches(TargetAt(300.f)));
		TestFalse(TEXT("Boven de bovengrens past de aanval niet"), Close.Matches(TargetAt(301.f)));
	}

	{
		const FRRAttackConditions Band = Distance(100.f, 300.f);
		TestFalse(TEXT("Voor de band past de aanval niet"), Band.Matches(TargetAt(50.f)));
		TestTrue(TEXT("In de band past de aanval"), Band.Matches(TargetAt(200.f)));
		TestFalse(TEXT("Achter de band past de aanval niet"), Band.Matches(TargetAt(350.f)));
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackConditionsMatchAngleTest, "RobotRoguelite.Combat.Moveset.ConditionsMatchAngle", RRMovesetTestFlags)
bool FRRAttackConditionsMatchAngleTest::RunTest(const FString& Parameters)
{
	{
		// Zonder hoekgrens telt de hoek niet, ook niet met een afstandsgrens.
		TestTrue(TEXT("Zonder grenzen past elke hoek"), Angle(0.f, 0.f).Matches(TargetAt(200.f, 170.f)));
		TestTrue(TEXT("Met alleen een afstandsgrens telt de hoek niet"), Distance(100.f, 300.f).Matches(TargetAt(200.f, 170.f)));
	}

	{
		// Alleen een ondergrens: MaxTargetAngle 0 betekent geen bovengrens.
		const FRRAttackConditions Behind = Angle(120.f, 0.f);
		TestFalse(TEXT("Een hoekgrens vraagt een doelwit"), Behind.Matches(NoTarget()));
		TestFalse(TEXT("Onder de kleinste hoek past de aanval niet"), Behind.Matches(TargetAt(200.f, 90.f)));
		TestTrue(TEXT("Op de kleinste hoek past de aanval"), Behind.Matches(TargetAt(200.f, 120.f)));
		TestTrue(TEXT("Max 0 is geen bovengrens"), Behind.Matches(TargetAt(200.f, 180.f)));
	}

	{
		const FRRAttackConditions Ahead = Angle(0.f, 45.f);
		TestFalse(TEXT("Een bovengrens op de hoek vraagt een doelwit"), Ahead.Matches(NoTarget()));
		TestTrue(TEXT("Recht vooruit past de aanval"), Ahead.Matches(TargetAt(200.f, 0.f)));
		TestTrue(TEXT("Op de grootste hoek past de aanval"), Ahead.Matches(TargetAt(200.f, 45.f)));
		TestFalse(TEXT("Boven de grootste hoek past de aanval niet"), Ahead.Matches(TargetAt(200.f, 46.f)));
	}

	{
		const FRRAttackConditions Side = Angle(60.f, 120.f);
		TestFalse(TEXT("Voor de hoekband past de aanval niet"), Side.Matches(TargetAt(200.f, 30.f)));
		TestTrue(TEXT("In de hoekband past de aanval"), Side.Matches(TargetAt(200.f, 90.f)));
		TestFalse(TEXT("Achter de hoekband past de aanval niet"), Side.Matches(TargetAt(200.f, 150.f)));
	}

	{
		// Afstand en hoek samen: allebei moeten kloppen.
		FRRAttackConditions Both = Distance(300.f, 0.f);
		Both.MaxTargetAngle = 45.f;
		TestTrue(TEXT("Ver en recht vooruit: past"), Both.Matches(TargetAt(400.f, 10.f)));
		TestFalse(TEXT("Ver maar schuin: past niet"), Both.Matches(TargetAt(400.f, 60.f)));
		TestFalse(TEXT("Recht vooruit maar dichtbij: past niet"), Both.Matches(TargetAt(200.f, 10.f)));
		TestFalse(TEXT("Zonder doelwit: past niet"), Both.Matches(NoTarget()));
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRAttackConditionsMatchSideTest, "RobotRoguelite.Combat.Moveset.ConditionsMatchSide", RRMovesetTestFlags)
bool FRRAttackConditionsMatchSideTest::RunTest(const FString& Parameters)
{
	FRRAttackContext Left = TargetAt(200.f, 90.f);
	Left.bTargetOnLeft = true;
	const FRRAttackContext Right = TargetAt(200.f, 90.f);

	FRRAttackConditions TurnLeft = Angle(60.f, 135.f);
	TurnLeft.TargetSide = ERRTargetSide::Left;
	FRRAttackConditions TurnRight = Angle(60.f, 135.f);
	TurnRight.TargetSide = ERRTargetSide::Right;

	TestTrue(TEXT("Links past bij een doelwit links"), TurnLeft.Matches(Left));
	TestFalse(TEXT("Links past niet bij een doelwit rechts"), TurnLeft.Matches(Right));
	TestTrue(TEXT("Rechts past bij een doelwit rechts"), TurnRight.Matches(Right));
	TestFalse(TEXT("Rechts past niet bij een doelwit links"), TurnRight.Matches(Left));
	TestFalse(TEXT("Kant en hoek moeten allebei kloppen"), TurnLeft.Matches([&] { FRRAttackContext Ahead = Left; Ahead.TargetAngle = 10.f; return Ahead; }()));

	FRRAttackConditions OnlySide;
	OnlySide.TargetSide = ERRTargetSide::Left;
	TestFalse(TEXT("Een kantgrens vraagt een doelwit"), OnlySide.Matches(NoTarget()));
	TestTrue(TEXT("Any is geen grens"), Angle(60.f, 135.f).Matches(Left) && Angle(60.f, 135.f).Matches(Right));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRMovesetSelectAttackTest, "RobotRoguelite.Combat.Moveset.SelectAttack", RRMovesetTestFlags)
bool FRRMovesetSelectAttackTest::RunTest(const FString& Parameters)
{
	const TStrongObjectPtr<URRMoveset> Moveset(NewObject<URRMoveset>(GetTransientPackage()));

	// Stap 0: één aanval zonder voorwaarden.
	Moveset->ComboSteps.AddDefaulted_GetRef().Attacks = {Attack(10.f)};
	// Stap 1: van specifiek naar algemeen.
	Moveset->ComboSteps.AddDefaulted_GetRef().Attacks = {Attack(11.f, Distance(400.f, 0.f)), Attack(12.f, Distance(0.f, 200.f)), Attack(13.f)};
	// Stap 2: alleen aanvallen met voorwaarden.
	Moveset->ComboSteps.AddDefaulted_GetRef().Attacks = {Attack(21.f, Distance(0.f, 100.f)), Attack(22.f, Distance(500.f, 0.f))};
	// Stap 3: leeg.
	Moveset->ComboSteps.AddDefaulted();

	TestEqual(TEXT("Een stap met één aanval speelt die aanval"), DamageOf(Moveset->SelectAttack(0, TargetAt(300.f))), 10.f);
	TestEqual(TEXT("Ook zonder doelwit"), DamageOf(Moveset->SelectAttack(0, NoTarget())), 10.f);

	TestEqual(TEXT("De eerste aanval die past, speelt (ver)"), DamageOf(Moveset->SelectAttack(1, TargetAt(500.f))), 11.f);
	TestEqual(TEXT("De eerste aanval die past, speelt (dichtbij)"), DamageOf(Moveset->SelectAttack(1, TargetAt(100.f))), 12.f);
	TestEqual(TEXT("Een aanval zonder voorwaarden vangt de rest op"), DamageOf(Moveset->SelectAttack(1, TargetAt(300.f))), 13.f);
	TestEqual(TEXT("Zonder doelwit passen alleen aanvallen zonder afstandsgrens"), DamageOf(Moveset->SelectAttack(1, NoTarget())), 13.f);

	TestEqual(TEXT("Een aanval met voorwaarden speelt als ze passen"), DamageOf(Moveset->SelectAttack(2, TargetAt(50.f))), 21.f);
	TestEqual(TEXT("Past geen enkele aanval, dan speelt de laatste"), DamageOf(Moveset->SelectAttack(2, TargetAt(300.f))), 22.f);
	TestEqual(TEXT("Ook zonder doelwit speelt dan de laatste"), DamageOf(Moveset->SelectAttack(2, NoTarget())), 22.f);

	TestNull(TEXT("Een stap zonder aanvallen geeft niets"), Moveset->SelectAttack(3, NoTarget()));
	TestNull(TEXT("Een stap die niet bestaat, geeft niets"), Moveset->SelectAttack(4, NoTarget()));
	TestNull(TEXT("Stap INDEX_NONE geeft niets"), Moveset->SelectAttack(INDEX_NONE, NoTarget()));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRComboResolveStepTest, "RobotRoguelite.Combat.Moveset.ResolveComboStep", RRMovesetTestFlags)
bool FRRComboResolveStepTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("De eerste aanval is stap 0"), RRCombo::ResolveComboStep(INDEX_NONE, 3, false), 0);
	TestEqual(TEXT("Zonder vorige aanval is er niets om verder te zetten"), RRCombo::ResolveComboStep(INDEX_NONE, 3, true), 0);
	TestEqual(TEXT("Na stap 0 komt stap 1"), RRCombo::ResolveComboStep(0, 3, true), 1);
	TestEqual(TEXT("Na stap 1 komt stap 2"), RRCombo::ResolveComboStep(1, 3, true), 2);
	TestEqual(TEXT("Na de laatste stap komt stap 0"), RRCombo::ResolveComboStep(2, 3, true), 0);
	TestEqual(TEXT("Een combo die niet verdergaat, begint bij stap 0"), RRCombo::ResolveComboStep(1, 3, false), 0);
	TestEqual(TEXT("Met één stap blijft het stap 0"), RRCombo::ResolveComboStep(0, 1, true), 0);
	TestEqual(TEXT("Een vorige stap buiten de moveset (andere moveset gezet) begint bij stap 0"), RRCombo::ResolveComboStep(5, 3, true), 0);
	TestEqual(TEXT("Zonder stappen is er geen stap"), RRCombo::ResolveComboStep(0, 0, true), static_cast<int32>(INDEX_NONE));
	TestEqual(TEXT("Zonder stappen ook niet bij een nieuwe combo"), RRCombo::ResolveComboStep(INDEX_NONE, 0, false), static_cast<int32>(INDEX_NONE));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRMovesetDataValidationTest, "RobotRoguelite.Combat.Moveset.DataValidation", RRMovesetTestFlags)
bool FRRMovesetDataValidationTest::RunTest(const FString& Parameters)
{
	const TStrongObjectPtr<UAnimMontage> Montage(NewObject<UAnimMontage>(GetTransientPackage()));

	{
		const TStrongObjectPtr<URRMoveset> Moveset(NewObject<URRMoveset>(GetTransientPackage()));
		FRRAttackDefinition& Definition = Moveset->ComboSteps.AddDefaulted_GetRef().Attacks.AddDefaulted_GetRef();
		Definition.Montage = Montage.Get();
		TestEqual(TEXT("Een moveset met een montage per aanval heeft geen problemen"), Moveset->FindProblems().Num(), 0);
#if WITH_EDITOR
		FDataValidationContext Context;
		TestEqual(TEXT("Een moveset met een montage per aanval is geldig"), Moveset->IsDataValid(Context), EDataValidationResult::Valid);
		TestEqual(TEXT("Een geldige moveset geeft geen fouten"), Context.GetNumErrors(), 0u);
#endif
	}

	{
		const TStrongObjectPtr<URRMoveset> Moveset(NewObject<URRMoveset>(GetTransientPackage()));
		TestEqual(TEXT("Een lege moveset heeft een probleem"), Moveset->FindProblems().Num(), 1);
	}

	{
		// Stap 0 klopt, stap 1 heeft geen aanvallen, stap 2 heeft een aanval zonder montage: twee problemen.
		const TStrongObjectPtr<URRMoveset> Moveset(NewObject<URRMoveset>(GetTransientPackage()));
		Moveset->ComboSteps.AddDefaulted_GetRef().Attacks.AddDefaulted_GetRef().Montage = Montage.Get();
		Moveset->ComboSteps.AddDefaulted();
		Moveset->ComboSteps.AddDefaulted_GetRef().Attacks.AddDefaulted();
		TestEqual(TEXT("Een stap zonder aanvallen en een aanval zonder montage zijn twee problemen"), Moveset->FindProblems().Num(), 2);
#if WITH_EDITOR
		FDataValidationContext Context;
		TestEqual(TEXT("Zo'n moveset is ongeldig"), Moveset->IsDataValid(Context), EDataValidationResult::Invalid);
		TestEqual(TEXT("Elk probleem is een fout"), Context.GetNumErrors(), 2u);
#endif
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
