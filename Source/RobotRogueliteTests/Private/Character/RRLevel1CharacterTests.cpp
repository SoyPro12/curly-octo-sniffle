#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Character/RRPlayerCharacter.h"
#include "Combat/RRCombatTestScene.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// Het level 1-personage (Tools/EditorScripts/level1_personage.py): de mannequin van de template animeert onzichtbaar,
// en SK_LV01 neemt zijn pose over met een IK Retargeter. Deze tests bewaken die opbouw en spelen de echte combat
// op dit personage, zodat een ander uiterlijk nooit stilletjes de combat breekt.

namespace
{
	constexpr EAutomationTestFlags RRLevel1TestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	const TCHAR* const Level1CharacterClassPath = TEXT("/Game/Characters/Level1/BP_Level1Character.BP_Level1Character_C");
	const TCHAR* const Level1MeshPath = TEXT("/Game/Characters/Level1/SK_LV01.SK_LV01");

	/** Het zichtbare personage: de skeletal mesh die niet de mesh van het Character is. */
	USkeletalMeshComponent* FindFollower(const ARRPlayerCharacter& Player)
	{
		TInlineComponentArray<USkeletalMeshComponent*> Meshes(&Player);
		for (USkeletalMeshComponent* Mesh : Meshes)
		{
			if (Mesh != Player.GetMesh())
			{
				return Mesh;
			}
		}
		return nullptr;
	}

	/** Plaats van een bot tegenover de voeten van het personage (onderkant van de capsule), in cm. */
	FVector BoneFromFeet(const ARRPlayerCharacter& Player, const USkeletalMeshComponent& Mesh, FName Bone)
	{
		const FVector Feet = Player.GetActorLocation() - FVector(0.0, 0.0, Player.GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		return Mesh.GetBoneLocation(Bone) - Feet;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRLevel1FollowsDriverTest, "RobotRoguelite.Character.Level1.FollowsDriverPose", RRLevel1TestFlags)
bool FRRLevel1FollowsDriverTest::RunTest(const FString& Parameters)
{
	RRCombatTest::FCombatTestScene Scene;
	if (!Scene.Setup(*this, Level1CharacterClassPath))
	{
		return false;
	}
	ARRPlayerCharacter& Player = *Scene.Player;
	USkeletalMeshComponent* Driver = Player.GetMesh();
	USkeletalMeshComponent* Follower = FindFollower(Player);
	if (!TestNotNull(TEXT("Het personage heeft een zichtbare tweede mesh"), Follower))
	{
		return false;
	}

	// Opbouw: de mannequin animeert maar is niet te zien, het nieuwe personage wel.
	TestTrue(TEXT("De mannequin is verborgen in het spel"), Driver->bHiddenInGame);
	// Manny, niet Quinn uit de template: op Manny zijn de GASP-animaties geretarget (keuze Jonas, 18 dec 2026).
	TestEqual(TEXT("De onzichtbare mannequin is Manny"), GetPathNameSafe(Driver->GetSkeletalMeshAsset()), FString(TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple")));
	TestEqual(TEXT("De mannequin animeert ook onzichtbaar"), Driver->VisibilityBasedAnimTickOption, EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones);
	TestFalse(TEXT("Het nieuwe personage is zichtbaar"), Follower->bHiddenInGame);
	TestEqual(TEXT("Het nieuwe personage is SK_LV01"), GetPathNameSafe(Follower->GetSkeletalMeshAsset()), FString(Level1MeshPath));
	TestTrue(TEXT("Het nieuwe personage hangt aan de mannequin"), Follower->GetAttachParent() == Driver);
	TestEqual(TEXT("Het nieuwe personage botst nergens mee"), Follower->GetCollisionEnabled(), ECollisionEnabled::NoCollision);
	AddInfo(FString::Printf(TEXT("Materiaal: %s, op de mesh: %s, overrides: %d"), *GetPathNameSafe(Follower->GetMaterial(0)), Follower->GetSkeletalMeshAsset() && Follower->GetSkeletalMeshAsset()->GetMaterials().Num() > 0 ? *GetPathNameSafe(Follower->GetSkeletalMeshAsset()->GetMaterials()[0].MaterialInterface) : TEXT("-"), Follower->OverrideMaterials.Num()));
	// Een materiaal dat niet compileert, wordt in het spel stil vervangen door het grijze rastermateriaal.
	TestTrue(TEXT("Het nieuwe personage draagt zijn eigen materiaal"), GetPathNameSafe(Follower->GetMaterial(0)).StartsWith(TEXT("/Game/Characters/Level1/")));

	// Zonder venster wordt niets gerenderd, en een mesh die niet gerenderd wordt, animeert standaard niet.
	Follower->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Scene.TestWorld.Tick(5, RRCombatTest::FrameTime);
	if (!TestNotNull(TEXT("Het nieuwe personage heeft een Animation Blueprint"), Follower->GetAnimInstance()))
	{
		return false;
	}

	// In rust: het hoofd staat op mensenhoogte, en de handen staan waar die van de mannequin staan.
	const FVector RestHead = BoneFromFeet(Player, *Follower, TEXT("head"));
	AddInfo(FString::Printf(TEXT("Hoofd in rust: %.1f cm boven de voeten (mannequin %.1f)"), RestHead.Z, BoneFromFeet(Player, *Driver, TEXT("head")).Z));
	TestTrue(TEXT("Het hoofd staat tussen 150 en 185 cm boven de voeten"), RestHead.Z > 150.0 && RestHead.Z < 185.0);

	// Beide kijken dezelfde kant op: van de enkel naar de bal van de voet, plat op de vloer. Kijkt het model opzij, dan
	// draait de retarget elke beweging van de mannequin rond de verkeerde as.
	const auto Facing = [&Player](const USkeletalMeshComponent& Mesh) {
		const FVector Step = BoneFromFeet(Player, Mesh, TEXT("ball_r")) - BoneFromFeet(Player, Mesh, TEXT("foot_r")) + BoneFromFeet(Player, Mesh, TEXT("ball_l")) - BoneFromFeet(Player, Mesh, TEXT("foot_l"));
		return FVector(Step.X, Step.Y, 0.0).GetSafeNormal();
	};
	const double FacingCosine = FVector::DotProduct(Facing(*Follower), Facing(*Driver));
	AddInfo(FString::Printf(TEXT("Kijkrichting: cos %.2f tussen het nieuwe personage en de mannequin"), FacingCosine));
	TestTrue(TEXT("Het nieuwe personage kijkt dezelfde kant op als de mannequin (cos >= 0.95)"), FacingCosine >= 0.95);

	const FName Hands[] = {TEXT("hand_r"), TEXT("hand_l")};
	FVector FollowerRest[2];
	FVector DriverRest[2];
	for (int32 Index = 0; Index < 2; ++Index)
	{
		FollowerRest[Index] = BoneFromFeet(Player, *Follower, Hands[Index]);
		DriverRest[Index] = BoneFromFeet(Player, *Driver, Hands[Index]);
	}

	// Tijdens de eerste slag beweegt de hand van het nieuwe personage dezelfde kant op als die van de mannequin. De armen
	// zijn anders van lengte, dus de handen vallen niet op dezelfde plek. Daarom vergelijkt de test de beweging vanaf de
	// rusthouding, op het moment dat de hand van de mannequin het verst uitslaat.
	UAnimMontage* Montage = Scene.GetFirstAttackMontage(*this);
	if (!Montage)
	{
		return false;
	}
	Scene.GetAnimInstance()->Montage_Play(Montage);
	FVector DriverMove = FVector::ZeroVector;
	FVector FollowerMove = FVector::ZeroVector;
	const int32 Frames = FMath::CeilToInt(Montage->GetPlayLength() * 0.6f / RRCombatTest::FrameTime);
	for (int32 Frame = 0; Frame < Frames; ++Frame)
	{
		Scene.TestWorld.Tick(1, RRCombatTest::FrameTime);
		for (int32 Index = 0; Index < 2; ++Index)
		{
			const FVector Move = BoneFromFeet(Player, *Driver, Hands[Index]) - DriverRest[Index];
			if (Move.SizeSquared() > DriverMove.SizeSquared())
			{
				DriverMove = Move;
				FollowerMove = BoneFromFeet(Player, *Follower, Hands[Index]) - FollowerRest[Index];
			}
		}
	}
	const double Cosine = FVector::DotProduct(DriverMove.GetSafeNormal(), FollowerMove.GetSafeNormal());
	const double Ratio = DriverMove.Size() > UE_KINDA_SMALL_NUMBER ? FollowerMove.Size() / DriverMove.Size() : 0.0;
	AddInfo(FString::Printf(TEXT("Grootste uitslag van een hand: mannequin %.1f cm, nieuw personage %.1f cm, richting cos %.2f"), DriverMove.Size(), FollowerMove.Size(), Cosine));
	TestTrue(TEXT("De hand van de mannequin beweegt minstens 20 cm tijdens de slag"), DriverMove.Size() >= 20.0);
	TestTrue(TEXT("De hand van het nieuwe personage beweegt dezelfde kant op (cos >= 0.8)"), Cosine >= 0.8);
	TestTrue(TEXT("De hand van het nieuwe personage beweegt ongeveer even ver (0.6 tot 1.6 keer)"), Ratio >= 0.6 && Ratio <= 1.6);
	return true;
}

// De echte combat op het level 1-personage: dezelfde scenario's als voor BP_ThirdPersonCharacter.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRLevel1RealComboHitsDummyTest, "RobotRoguelite.Character.Level1.RealComboHitsDummy", RRLevel1TestFlags)
bool FRRLevel1RealComboHitsDummyTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealComboHitsDummy(*this, Level1CharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRLevel1RealOpenerConnectsTest, "RobotRoguelite.Character.Level1.RealOpenerConnects", RRLevel1TestFlags)
bool FRRLevel1RealOpenerConnectsTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealOpenerConnects(*this, Level1CharacterClassPath);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRLevel1RealStickPicksDummyTest, "RobotRoguelite.Character.Level1.RealStickPicksDummy", RRLevel1TestFlags)
bool FRRLevel1RealStickPicksDummyTest::RunTest(const FString& Parameters)
{
	return RRCombatTest::RealStickPicksDummy(*this, Level1CharacterClassPath);
}

#endif
