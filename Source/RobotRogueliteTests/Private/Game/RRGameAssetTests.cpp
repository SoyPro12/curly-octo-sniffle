#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Engine/Level.h"
#include "Game/RRGameMode.h"
#include "GameFramework/GameModeBase.h"
#include "GameMapsSettings.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// Tests op de echte instellingen en het echte level, zonder personage: ze hangen niet van de animatieruntime af.

namespace
{
	constexpr EAutomationTestFlags RRGameAssetTestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	/** True als ClassPath een klasse is die laadt en van ARRGameMode erft. */
	bool IsGameAssetOurGameMode(const FString& ClassPath)
	{
		const UClass* GameModeClass = LoadClass<AGameModeBase>(nullptr, *ClassPath);
		return GameModeClass && GameModeClass->IsChildOf<ARRGameMode>();
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealGameModeIsOursTest, "RobotRoguelite.Game.RealGameModeIsOurs", RRGameAssetTestFlags)
bool FRRRealGameModeIsOursTest::RunTest(const FString& Parameters)
{
	const FString ClassPath = UGameMapsSettings::GetGlobalDefaultGameMode();
	AddInfo(FString::Printf(TEXT("GlobalDefaultGameMode is %s."), *ClassPath));
	TestTrue(*FString::Printf(TEXT("De GameMode uit de projectinstellingen (%s) laadt en is een kind van ARRGameMode"), *ClassPath), IsGameAssetOurGameMode(ClassPath));

	// De controle bijt: een GameMode van de engine is niet de onze.
	TestFalse(TEXT("AGameModeBase telt niet als onze GameMode"), IsGameAssetOurGameMode(AGameModeBase::StaticClass()->GetPathName()));
	return true;
}

#if WITH_EDITOR

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRRealLevelHasEnemiesTest, "RobotRoguelite.Game.RealLevelHasEnemies", RRGameAssetTestFlags)
bool FRRRealLevelHasEnemiesTest::RunTest(const FString& Parameters)
{
	// Het level bewaart elke actor in een eigen bestand: het register kent ze zonder het level te laden.
	const FString ActorsPath = ULevel::GetExternalActorsPath(TEXT("/Game/ThirdPerson/Lvl_ThirdPerson"));
	IAssetRegistry& AssetRegistry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
	AssetRegistry.ScanPathsSynchronous({ActorsPath});

	const auto CountActors = [&](const FTopLevelAssetPath& ClassPath) {
		FARFilter Filter;
		Filter.PackagePaths.Add(FName(*ActorsPath));
		Filter.bRecursivePaths = true;
		Filter.ClassPaths.Add(ClassPath);
		Filter.bIncludeOnlyOnDiskAssets = true;
		TArray<FAssetData> Actors;
		AssetRegistry.GetAssets(Filter, Actors);
		return Actors.Num();
	};
	TestEqual(TEXT("Lvl_ThirdPerson heeft drie BP_Enemy_Basic"), CountActors(FTopLevelAssetPath(TEXT("/Game/Combat/Blueprints/BP_Enemy_Basic"), TEXT("BP_Enemy_Basic_C"))), 3);
	return true;
}

#endif // WITH_EDITOR

#endif // WITH_DEV_AUTOMATION_TESTS
