#include "Animation/AnimMontage.h"
#include "Combat/RRHitReaction.h"
#include "Misc/AutomationTest.h"
#include "UObject/Package.h"
#include "UObject/StrongObjectPtr.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRClassifyHitDirectionTest, "RobotRoguelite.Combat.HitReaction.ClassifyHitDirection", EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)
bool FRRClassifyHitDirectionTest::RunTest(const FString& Parameters)
{
	using RRHitReaction::ClassifyHitDirection;

	// Het slachtoffer kijkt langs +X; zijn rechterkant is dan +Y.
	const FVector Forward(1.0, 0.0, 0.0);

	// De slagrichting is de richting waarin de slag beweegt: van de aanvaller naar het slachtoffer.
	TestEqual(TEXT("Een slag tegen de kijkrichting in raakt de voorkant"), ClassifyHitDirection(Forward, FVector(-1.0, 0.0, 0.0)), ERRHitDirection::Front);
	TestEqual(TEXT("Een slag met de kijkrichting mee raakt de achterkant"), ClassifyHitDirection(Forward, FVector(1.0, 0.0, 0.0)), ERRHitDirection::Back);
	TestEqual(TEXT("Een slag die naar rechts beweegt, raakt de linkerkant"), ClassifyHitDirection(Forward, FVector(0.0, 1.0, 0.0)), ERRHitDirection::Left);
	TestEqual(TEXT("Een slag die naar links beweegt, raakt de rechterkant"), ClassifyHitDirection(Forward, FVector(0.0, -1.0, 0.0)), ERRHitDirection::Right);

	TestEqual(TEXT("De lengte van de slagrichting telt niet"), ClassifyHitDirection(Forward, FVector(-250.0, 40.0, 0.0)), ERRHitDirection::Front);
	TestEqual(TEXT("Een schuine slag telt bij de as waar hij het meest langs gaat"), ClassifyHitDirection(Forward, FVector(-0.4, -0.9, 0.0)), ERRHitDirection::Right);
	TestEqual(TEXT("Op precies 45 graden wint voor of achter"), ClassifyHitDirection(Forward, FVector(-1.0, 1.0, 0.0)), ERRHitDirection::Front);
	TestEqual(TEXT("Hoogte telt niet mee"), ClassifyHitDirection(Forward, FVector(0.3, 0.0, -5.0)), ERRHitDirection::Back);
	TestEqual(TEXT("Een gekantelde kijkrichting telt alleen horizontaal"), ClassifyHitDirection(FVector(1.0, 0.0, 0.8), FVector(0.0, 1.0, 0.0)), ERRHitDirection::Left);
	TestEqual(TEXT("Zonder horizontale richting valt het terug op de voorkant"), ClassifyHitDirection(Forward, FVector(0.0, 0.0, -1.0)), ERRHitDirection::Front);
	TestEqual(TEXT("Een nulvector valt terug op de voorkant"), ClassifyHitDirection(Forward, FVector::ZeroVector), ERRHitDirection::Front);

	// Een gedraaid slachtoffer: kijkt langs +Y, dus zijn rechterkant is -X.
	const FVector TurnedForward(0.0, 1.0, 0.0);
	TestEqual(TEXT("Werkt ook voor een gedraaid slachtoffer"), ClassifyHitDirection(TurnedForward, FVector(0.0, -1.0, 0.0)), ERRHitDirection::Front);
	TestEqual(TEXT("Linkerkant van een gedraaid slachtoffer"), ClassifyHitDirection(TurnedForward, FVector(-1.0, 0.0, 0.0)), ERRHitDirection::Left);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRChooseMontageTest, "RobotRoguelite.Combat.HitReaction.ChooseMontage", EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)
bool FRRChooseMontageTest::RunTest(const FString& Parameters)
{
	using RRHitReaction::ChooseMontage;

	const TStrongObjectPtr<UAnimMontage> Front(NewObject<UAnimMontage>(GetTransientPackage()));
	const TStrongObjectPtr<UAnimMontage> Back(NewObject<UAnimMontage>(GetTransientPackage()));

	// Het slachtoffer kijkt langs +X. De slag beweegt van de aanvaller naar het slachtoffer.
	const FVector Forward(1.0, 0.0, 0.0);
	const FVector FromFront(-1.0, 0.0, 0.0);
	const FVector FromBehind(1.0, 0.0, 0.0);
	const FVector FromLeft(0.0, 1.0, 0.0);

	TMap<ERRHitDirection, TObjectPtr<UAnimMontage>> Montages;
	TestNull(TEXT("Zonder montages is er geen keuze"), ChooseMontage(Montages, Forward, FromFront));

	Montages.Add(ERRHitDirection::Back, Back.Get());
	TestTrue(TEXT("Een slag van achter kiest de montage van achter"), ChooseMontage(Montages, Forward, FromBehind) == Back.Get());
	TestNull(TEXT("Zonder montage van voor is er voor een andere kant geen keuze"), ChooseMontage(Montages, Forward, FromLeft));

	Montages.Add(ERRHitDirection::Front, Front.Get());
	TestTrue(TEXT("Een slag van voor kiest de montage van voor"), ChooseMontage(Montages, Forward, FromFront) == Front.Get());
	TestTrue(TEXT("Een kant zonder montage kiest die van voor"), ChooseMontage(Montages, Forward, FromLeft) == Front.Get());
	TestTrue(TEXT("De kant hangt af van de kijkrichting"), ChooseMontage(Montages, -Forward, FromFront) == Back.Get());

	Montages.Add(ERRHitDirection::Left, nullptr);
	TestTrue(TEXT("Een lege ingang telt als geen montage"), ChooseMontage(Montages, Forward, FromLeft) == Front.Get());

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
