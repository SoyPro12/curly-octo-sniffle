#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "AssetCompilingManager.h"
#include "Character/RRPlayerCharacter.h"
#include "Combat/RRCombatComponent.h"
#include "Combat/RRCombatTestScene.h"
#include "Combat/RRMoveset.h"
#include "Components/CapsuleComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "ContentStreaming.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SceneCapture2D.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Texture.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureCube.h"
#include "Engine/TextureRenderTarget2D.h"
#include "ImageCore.h"
#include "ImageUtils.h"
#include "Materials/Material.h"
#include "Materials/MaterialInterface.h"
#include "MaterialShared.h"
#include "Misc/App.h"
#include "Misc/AutomationTest.h"
#include "Misc/Paths.h"
#include "RenderingThread.h"
#include "ShaderCompiler.h"
#include "TextureResource.h"

#if WITH_DEV_AUTOMATION_TESTS

// Screenshots van het level 1-personage naast de mannequin, in dezelfde testwereld als de combat-tests: daar lopen de
// Animation Blueprint en de retarget zoals in het spel. Zonder renderer (de gewone testrun met -nullrhi) slaat de test
// zich over. Draaien met een renderer, zonder venster:
//
//     UnrealEditor.exe <project> -RenderOffscreen -unattended -nosplash -nosound
//         -ExecCmds="Automation RunTests RobotRoguelite.Character.Level1.Screenshots; Quit"
//
// De beelden komen in Saved/Screenshots/Level1: links het nieuwe personage, rechts de mannequin in dezelfde houding.

namespace
{
	constexpr EAutomationTestFlags RRLevel1ScreenshotFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	const TCHAR* const Level1ClassPath = TEXT("/Game/Characters/Level1/BP_Level1Character.BP_Level1Character_C");
	constexpr int32 ShotWidth = 960;
	constexpr int32 ShotHeight = 1080;

	struct FShot
	{
		const TCHAR* Name;
		/** Stap uit de moveset, of INDEX_NONE voor rust. */
		int32 Step;
		/** Plaats in de montage, als deel van haar lengte. */
		float Fraction;
		/** Richting waarin de camera kijkt (yaw, graden). Het personage kijkt langs +X, dus 180 is recht van voren. */
		double CameraYaw;
	};

	const FShot Shots[] = {
		{TEXT("01_rust_voor"), INDEX_NONE, 0.f, 180.0},
		{TEXT("02_rust_zij"), INDEX_NONE, 0.f, -90.0},
		{TEXT("03_rust_achter"), INDEX_NONE, 0.f, 0.0},
		{TEXT("04_slag1_aanzet"), 0, 0.30f, 225.0},
		{TEXT("05_slag1_raak"), 0, 0.50f, 225.0},
		{TEXT("06_slag2_aanzet"), 1, 0.30f, 225.0},
		{TEXT("07_slag2_raak"), 1, 0.50f, 225.0},
		{TEXT("08_slag3_aanzet"), 2, 0.30f, 135.0},
		{TEXT("09_slag3_raak"), 2, 0.50f, 135.0},
	};

	USkeletalMeshComponent* FindFollowerMesh(const ARRPlayerCharacter& Player)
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

	void SetUpLights(FRRTestWorld& TestWorld)
	{
		ADirectionalLight* Key = TestWorld.SpawnActor<ADirectionalLight>(ADirectionalLight::StaticClass(), FVector(0.0, 0.0, 1000.0), FRotator(-35.0, 200.0, 0.0));
		Key->GetComponent()->SetMobility(EComponentMobility::Movable);
		Key->GetComponent()->SetIntensity(7.f);

		ADirectionalLight* Fill = TestWorld.SpawnActor<ADirectionalLight>(ADirectionalLight::StaticClass(), FVector(0.0, 0.0, 1000.0), FRotator(-15.0, 150.0, 0.0));
		Fill->GetComponent()->SetMobility(EComponentMobility::Movable);
		Fill->GetComponent()->SetIntensity(2.5f);
		Fill->GetComponent()->SetCastShadows(false);

		ASkyLight* Sky = TestWorld.SpawnActor<ASkyLight>(ASkyLight::StaticClass(), FVector(0.0, 0.0, 500.0));
		USkyLightComponent* SkyComponent = Sky->GetLightComponent();
		SkyComponent->SetMobility(EComponentMobility::Movable);
		SkyComponent->SourceType = SLS_SpecifiedCubemap;
		SkyComponent->SetCubemap(LoadObject<UTextureCube>(nullptr, TEXT("/Engine/MapTemplates/Sky/SunsetAmbientCubemap.SunsetAmbientCubemap")));
		SkyComponent->SetIntensity(2.f);
		SkyComponent->RecaptureSky();

		AStaticMeshActor* Floor = TestWorld.SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FVector::ZeroVector);
		Floor->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
		Floor->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane")));
		Floor->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Floor->SetActorScale3D(FVector(60.0, 60.0, 1.0));
	}

	USceneCaptureComponent2D* MakeCamera(FRRTestWorld& TestWorld)
	{
		ASceneCapture2D* Camera = TestWorld.SpawnActor<ASceneCapture2D>(ASceneCapture2D::StaticClass(), FVector::ZeroVector);
		USceneCaptureComponent2D* Capture = Camera->GetCaptureComponent2D();
		UTextureRenderTarget2D* Target = NewObject<UTextureRenderTarget2D>(Camera);
		Target->RenderTargetFormat = RTF_RGBA8_SRGB;
		Target->ClearColor = FLinearColor::Black;
		Target->InitAutoFormat(ShotWidth, ShotHeight);
		Target->UpdateResourceImmediate(true);
		Capture->TextureTarget = Target;
		Capture->CaptureSource = SCS_FinalColorLDR;
		Capture->bCaptureEveryFrame = false;
		Capture->bCaptureOnMovement = false;
		Capture->FOVAngle = 35.f;
		// Vaste belichting: één opname heeft geen tijd om aan het licht te wennen.
		Capture->PostProcessSettings.bOverride_AutoExposureMethod = true;
		Capture->PostProcessSettings.AutoExposureMethod = AEM_Manual;
		Capture->PostProcessSettings.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
		Capture->PostProcessSettings.AutoExposureApplyPhysicalCameraExposure = false;
		Capture->PostProcessSettings.bOverride_AutoExposureBias = true;
		Capture->PostProcessSettings.AutoExposureBias = 0.f;
		Capture->PostProcessBlendWeight = 1.f;
		return Capture;
	}

	/** Rendert de opname en geeft de pixels terug (ShotWidth x ShotHeight). */
	TArray<FColor> Capture(USceneCaptureComponent2D& Camera)
	{
		// De editor compileert shaders pas wanneer iets ze voor het eerst tekent, en tekent tot dan het grijze
		// rastermateriaal. Een eerste opname vraagt ze aan; daarna wachten tot ze klaar zijn en opnieuw opnemen.
		for (int32 Pass = 0; Pass < 3; ++Pass)
		{
			Camera.CaptureScene();
			FlushRenderingCommands();
			if (GShaderCompilingManager)
			{
				GShaderCompilingManager->FinishAllCompilation();
			}
		}
		Camera.CaptureScene();
		FlushRenderingCommands();
		TArray<FColor> Pixels;
		Camera.TextureTarget->GameThread_GetRenderTargetResource()->ReadPixels(Pixels);
		return Pixels;
	}

	/** Wacht tot shaders en textures geladen zijn, zodat de opname geen vervangmateriaal toont. */
	void WaitForAssets(FRRTestWorld& TestWorld)
	{
		// Textures en meshes worden in de editor op de achtergrond gebouwd; tot dan tonen ze een grijze vervanger.
		FAssetCompilingManager::Get().FinishAllCompilation();
		if (GShaderCompilingManager)
		{
			GShaderCompilingManager->FinishAllCompilation();
		}
		IStreamingManager::Get().StreamAllResources(10.f);
		TestWorld.Tick(2);
		FlushRenderingCommands();
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRRLevel1ScreenshotTest, "RobotRoguelite.Character.Level1.Screenshots", RRLevel1ScreenshotFlags)
bool FRRLevel1ScreenshotTest::RunTest(const FString& Parameters)
{
	if (!FApp::CanEverRender())
	{
		AddInfo(TEXT("Geen renderer (-nullrhi): geen screenshots."));
		return true;
	}

	RRCombatTest::FCombatTestScene Scene;
	if (!Scene.Setup(*this, Level1ClassPath))
	{
		return false;
	}
	ARRPlayerCharacter& Player = *Scene.Player;
	USkeletalMeshComponent* Driver = Player.GetMesh();
	USkeletalMeshComponent* Follower = FindFollowerMesh(Player);
	const URRMoveset* Moveset = Scene.Combat->GetMoveset();
	if (!TestNotNull(TEXT("Het personage heeft een tweede mesh"), Follower) || !TestNotNull(TEXT("Het personage heeft een moveset"), Moveset))
	{
		return false;
	}
	Follower->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Follower->SetForcedLOD(1);
	Driver->SetForcedLOD(1);

	if (UMaterialInterface* Material = Follower->GetMaterial(0))
	{
		UTexture* BaseColor = nullptr;
		Material->GetTextureParameterValue(FHashedMaterialParameterInfo(TEXT("BaseColor")), BaseColor);
		AddInfo(FString::Printf(TEXT("Materiaal %s, BaseColor %s"), *Material->GetPathName(), *GetPathNameSafe(BaseColor)));
	}

	SetUpLights(Scene.TestWorld);
	USceneCaptureComponent2D* Camera = MakeCamera(Scene.TestWorld);
	Scene.TestWorld.Tick(10, RRCombatTest::FrameTime);
	WaitForAssets(Scene.TestWorld);

	if (UMaterialInterface* Material = Follower->GetMaterial(0))
	{
		UTexture* BaseColor = nullptr;
		Material->GetTextureParameterValue(FHashedMaterialParameterInfo(TEXT("BaseColor")), BaseColor);
		if (UTexture2D* Texture = Cast<UTexture2D>(BaseColor))
		{
			AddInfo(FString::Printf(TEXT("BaseColor %s, compressie %d"), GetPixelFormatString(Texture->GetPixelFormat()), int32(Texture->CompressionSettings)));
			AddInfo(FString::Printf(TEXT("BaseColor: %dx%d, %d mips geladen van %d, bezig %d, VT %d, materiaal relevant %d"), Texture->GetSizeX(), Texture->GetSizeY(), Texture->GetNumResidentMips(), Texture->GetNumMips(), Texture->IsCompiling() ? 1 : 0, Texture->IsCurrentlyVirtualTextured() ? 1 : 0, Material->GetMaterialResource(GMaxRHIShaderPlatform) ? 1 : 0));
		}
	}

	if (UMaterial* Master = Follower->GetMaterial(0) ? Follower->GetMaterial(0)->GetMaterial() : nullptr)
	{
		const FMaterialResource* Resource = Master->GetMaterialResource(GMaxRHIShaderPlatform);
		AddInfo(FString::Printf(TEXT("Master %s: resource %d, fout of bezig %d"), *Master->GetPathName(), Resource ? 1 : 0, Master->IsCompilingOrHadCompileError(GMaxRHIShaderPlatform) ? 1 : 0));
		if (Resource)
		{
			for (const FString& CompileError : Resource->GetCompileErrors())
			{
				AddWarning(FString::Printf(TEXT("Compileerfout: %s"), *CompileError));
			}
		}
	}

	const FString Folder = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Screenshots") / TEXT("Level1"));
	UAnimInstance* Anim = Scene.GetAnimInstance();
	for (const FShot& Shot : Shots)
	{
		Anim->Montage_Stop(0.f);
		Scene.TestWorld.Tick(2, RRCombatTest::FrameTime);
		if (Shot.Step != INDEX_NONE)
		{
			if (!Moveset->ComboSteps.IsValidIndex(Shot.Step) || Moveset->ComboSteps[Shot.Step].Attacks.IsEmpty())
			{
				AddWarning(FString::Printf(TEXT("%s: de moveset heeft geen stap %d"), Shot.Name, Shot.Step + 1));
				continue;
			}
			UAnimMontage* Montage = Moveset->ComboSteps[Shot.Step].Attacks[0].Montage;
			// Bijna stil in plaats van gepauzeerd: een gepauzeerde montage blendt niet in.
			Anim->Montage_Play(Montage, 0.0001f);
			Anim->Montage_SetPosition(Montage, Montage->GetPlayLength() * Shot.Fraction);
			AddInfo(FString::Printf(TEXT("%s: %s op %.2f s"), Shot.Name, *GetNameSafe(Montage), Montage->GetPlayLength() * Shot.Fraction));
		}
		Scene.TestWorld.Tick(30, RRCombatTest::FrameTime);

		// Camera op borsthoogte, zo ver dat het hele personage in beeld staat.
		const FVector Feet = Player.GetActorLocation() - FVector(0.0, 0.0, Player.GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		const FVector Target = Feet + FVector(0.0, 0.0, 95.0);
		const FRotator Look(-4.0, Shot.CameraYaw, 0.0);
		Camera->SetWorldLocationAndRotation(Target - Look.Vector() * 420.0, Look);

		Driver->SetHiddenInGame(true);
		Follower->SetHiddenInGame(false);
		Scene.TestWorld.Tick(1, 0.f);
		const TArray<FColor> Level1Pixels = Capture(*Camera);
		if (Shot.Step == INDEX_NONE && Shot.CameraYaw == 180.0)
		{
			// Alleen de basiskleur, zonder licht: toont of de textures van het materiaal aankomen.
			Camera->CaptureSource = SCS_BaseColor;
			const TArray<FColor> BasePixels = Capture(*Camera);
			Camera->CaptureSource = SCS_FinalColorLDR;
			if (BasePixels.Num() == ShotWidth * ShotHeight)
			{
				FImage BaseImage(ShotWidth, ShotHeight, ERawImageFormat::BGRA8, EGammaSpace::sRGB);
				TArrayView64<FColor> BaseOut = BaseImage.AsBGRA8();
				for (int32 Index = 0; Index < BasePixels.Num(); ++Index)
				{
					BaseOut[Index] = BasePixels[Index].WithAlpha(255);
				}
				FImageUtils::SaveImageByExtension(*(Folder / TEXT("00_basiskleur.png")), BaseImage);
			}
		}

		Driver->SetHiddenInGame(false);
		Follower->SetHiddenInGame(true);
		Scene.TestWorld.Tick(1, 0.f);
		const TArray<FColor> MannequinPixels = Capture(*Camera);
		Driver->SetHiddenInGame(true);
		Follower->SetHiddenInGame(false);

		if (Level1Pixels.Num() != ShotWidth * ShotHeight || MannequinPixels.Num() != ShotWidth * ShotHeight)
		{
			AddError(FString::Printf(TEXT("%s: de opname gaf geen beeld"), Shot.Name));
			continue;
		}
		FImage Image(ShotWidth * 2, ShotHeight, ERawImageFormat::BGRA8, EGammaSpace::sRGB);
		TArrayView64<FColor> Out = Image.AsBGRA8();
		for (int32 Y = 0; Y < ShotHeight; ++Y)
		{
			for (int32 X = 0; X < ShotWidth; ++X)
			{
				Out[int64(Y) * ShotWidth * 2 + X] = Level1Pixels[Y * ShotWidth + X].WithAlpha(255);
				Out[int64(Y) * ShotWidth * 2 + ShotWidth + X] = MannequinPixels[Y * ShotWidth + X].WithAlpha(255);
			}
		}
		const FString File = Folder / FString(Shot.Name) + TEXT(".png");
		TestTrue(FString::Printf(TEXT("%s is bewaard"), Shot.Name), FImageUtils::SaveImageByExtension(*File, Image));
		AddInfo(FString::Printf(TEXT("Bewaard: %s"), *File));
	}
	return true;
}

#endif
