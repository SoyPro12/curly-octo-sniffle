#include "Combat/RRInputBuffer.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	constexpr EAutomationTestFlags RRInputBufferTestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRInputBufferKeepsFreshInputTest, "RobotRoguelite.Combat.InputBuffer.KeepsFreshInput", RRInputBufferTestFlags)
bool FRRInputBufferKeepsFreshInputTest::RunTest(const FString& Parameters)
{
	// De tijden zijn exact voor te stellen als double, zodat de grens zelf getest kan worden.
	constexpr double MaxAge = 0.5;

	FRRInputBuffer Buffer;
	TestTrue(TEXT("Een nieuwe buffer is leeg"), Buffer.IsEmpty());
	TestEqual(TEXT("Een lege buffer geeft niets"), Buffer.Peek(1.0, MaxAge), ERRCombatInput::None);

	Buffer.Record(ERRCombatInput::Attack, 1.0);
	TestFalse(TEXT("Na een druk is de buffer niet leeg"), Buffer.IsEmpty());
	TestEqual(TEXT("De druk is meteen te gebruiken"), Buffer.Peek(1.0, MaxAge), ERRCombatInput::Attack);
	TestEqual(TEXT("Een verse druk is te gebruiken"), Buffer.Peek(1.25, MaxAge), ERRCombatInput::Attack);
	TestEqual(TEXT("Een druk van precies de maximale leeftijd telt nog"), Buffer.Peek(1.5, MaxAge), ERRCombatInput::Attack);
	TestFalse(TEXT("Kijken laat de druk staan"), Buffer.IsEmpty());

	// De laatste druk wint: zijn tijdstip telt.
	Buffer.Record(ERRCombatInput::Attack, 1.25);
	TestEqual(TEXT("De laatste druk vervangt de vorige"), Buffer.GetTime(), 1.25);
	TestEqual(TEXT("Een tweede druk maakt de buffer weer vers"), Buffer.Peek(1.75, MaxAge), ERRCombatInput::Attack);

	TestEqual(TEXT("Gebruiken geeft de druk"), Buffer.Consume(1.75, MaxAge), ERRCombatInput::Attack);
	TestTrue(TEXT("Na gebruik is de buffer leeg"), Buffer.IsEmpty());
	TestEqual(TEXT("Een druk wordt maar één keer gebruikt"), Buffer.Consume(1.75, MaxAge), ERRCombatInput::None);

	Buffer.Record(ERRCombatInput::Attack, 2.0);
	Buffer.Clear();
	TestTrue(TEXT("Leegmaken vergeet de druk"), Buffer.IsEmpty());
	TestEqual(TEXT("Na leegmaken geeft de buffer niets"), Buffer.Peek(2.0, MaxAge), ERRCombatInput::None);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRInputBufferExpiresOldInputTest, "RobotRoguelite.Combat.InputBuffer.ExpiresOldInput", RRInputBufferTestFlags)
bool FRRInputBufferExpiresOldInputTest::RunTest(const FString& Parameters)
{
	constexpr double MaxAge = 0.5;

	FRRInputBuffer Buffer;
	Buffer.Record(ERRCombatInput::Attack, 1.0);
	TestEqual(TEXT("Een te oude druk telt niet"), Buffer.Peek(1.625, MaxAge), ERRCombatInput::None);
	TestEqual(TEXT("De te oude druk blijft bewaard, met zijn tijdstip"), Buffer.GetInput(), ERRCombatInput::Attack);
	TestEqual(TEXT("De buffer kijkt naar de meegegeven duur"), Buffer.Peek(1.625, 1.0), ERRCombatInput::Attack);

	TestEqual(TEXT("Een te oude druk gebruiken geeft niets"), Buffer.Consume(1.625, MaxAge), ERRCombatInput::None);
	TestTrue(TEXT("Een te oude druk gebruiken maakt de buffer leeg"), Buffer.IsEmpty());

	// Met duur 0 telt een druk alleen op het moment zelf.
	Buffer.Record(ERRCombatInput::Attack, 3.0);
	TestEqual(TEXT("Met duur 0 telt de druk op het moment zelf"), Buffer.Peek(3.0, 0.0), ERRCombatInput::Attack);
	TestEqual(TEXT("Met duur 0 telt de druk daarna niet meer"), Buffer.Peek(3.125, 0.0), ERRCombatInput::None);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
