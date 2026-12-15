// Meetcommando's van de UAF-proef: wat kost een groep personages per frame, met de Animation Blueprint en met UAF?
//
//   RR.UAFProef.Benchmark [aantal] [frames]
//       Zonder beeld (ook met -nullrhi). Maakt per variant een lege wereld, zet er personages in en meet de tijd per wereldtick.
//   RR.UAFProef.Arena <variant> [aantal] [frames] [achter] [quit]
//       In het lopende spel, met beeld. Zet personages voor (of achter) de camera en meet frame-, game-, render- en GPU-tijd.
//
// Geen eigen test: dit zijn meetinstrumenten zonder spelgedrag. Tools/uaf-proef-benchmark.ps1 draait ze.

#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Components/BoxComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Containers/Ticker.h"
#include "DynamicRHI.h"
#include "Engine/CollisionProfile.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/App.h"
#include "RenderTimer.h"
#include "RobotRogueliteUAFProef.h"

namespace
{
	struct FVariant
	{
		const TCHAR* Name;
		const TCHAR* ClassPath;
		/** Zet de animatie van de mesh uit: de ondergrens, een personage dat beweegt maar niet animeert. */
		bool bDisableAnimation;
	};

	const TCHAR* const AnimBlueprintCharacterPath = TEXT("/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter.BP_ThirdPersonCharacter_C");

	const FVariant Variants[] = {
		{TEXT("Geen"), AnimBlueprintCharacterPath, true},
		{TEXT("AnimBP"), AnimBlueprintCharacterPath, false},
		// Een Animation Blueprint die even weinig doet als de anim tree van de proef. Bestaat alleen als iemand hem gemaakt heeft.
		{TEXT("AnimBPKlein"), TEXT("/Game/UAFProef/BP_UAFProefVergelijk.BP_UAFProefVergelijk_C"), false},
		{TEXT("UAF"), TEXT("/Game/UAFProef/BP_UAFProefCharacter.BP_UAFProefCharacter_C"), false},
	};

	const TCHAR* const AttackMontagePath = TEXT("/Game/Combat/Animations/AM_Attack_01.AM_Attack_01");

	constexpr float FrameTime = 1.f / 60.f;
	constexpr int32 WarmUpFrames = 60;
	constexpr double GridSpacing = 150.0;
	constexpr double CapsuleHalfHeight = 96.0;

	const FVariant* FindVariant(const FString& Name)
	{
		for (const FVariant& Variant : Variants)
		{
			if (Name.Equals(Variant.Name, ESearchCase::IgnoreCase))
			{
				return &Variant;
			}
		}
		return nullptr;
	}

	/** Zet Count personages in een vierkant rooster rond Center, kijkend langs Facing. */
	TArray<ACharacter*> SpawnGrid(UWorld& World, const FVariant& Variant, UClass& CharacterClass, int32 Count, const FVector& Center, const FRotator& Facing)
	{
		TArray<ACharacter*> Characters;
		const int32 Columns = FMath::CeilToInt32(FMath::Sqrt(static_cast<float>(Count)));
		const FQuat Rotation = Facing.Quaternion();

		FActorSpawnParameters SpawnParameters;
		SpawnParameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

		for (int32 Index = 0; Index < Count; ++Index)
		{
			const FVector Offset((Index / Columns - (Columns - 1) * 0.5) * GridSpacing, (Index % Columns - (Columns - 1) * 0.5) * GridSpacing, 0.0);
			ACharacter* Character = World.SpawnActor<ACharacter>(&CharacterClass, Center + Rotation.RotateVector(Offset), Facing, SpawnParameters);
			if (!Character)
			{
				continue;
			}

			Character->SpawnDefaultController();

			USkeletalMeshComponent* Mesh = Character->GetMesh();
			if (Variant.bDisableAnimation)
			{
				Mesh->SetEnableAnimation(false);
			}
			// Zonder beeld is niets "recent getekend". Zo werkt de Animation Blueprint toch elke frame de botten bij, net als UAF.
			Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;

			Characters.Add(Character);
		}
		return Characters;
	}

	/** Start de aanvalsmontage op elk personage dat er geen speelt. @return het aantal personages waarop een montage speelt. */
	int32 PlayAttack(const TArray<ACharacter*>& Characters, UAnimMontage* Montage)
	{
		int32 Playing = 0;
		for (const ACharacter* Character : Characters)
		{
			UAnimInstance* AnimInstance = IsValid(Character) ? Character->GetMesh()->GetAnimInstance() : nullptr;
			if (AnimInstance && (AnimInstance->Montage_IsPlaying(Montage) || AnimInstance->Montage_Play(Montage) > 0.f))
			{
				++Playing;
			}
		}
		return Playing;
	}

	/** Lege spelwereld met een vloer, die de meting zelf tikt. Ruimt zichzelf op. */
	class FBenchmarkWorld
	{
	public:
		FBenchmarkWorld()
		{
			const FName WorldName = MakeUniqueObjectName(GetTransientPackage(), UWorld::StaticClass(), TEXT("RRUAFProefBenchmark"));
			World = UWorld::CreateWorld(EWorldType::Game, false, WorldName, GetTransientPackage());
			check(World);
			World->AddToRoot();

			GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->GetWorldSettings()->NotifyBeginPlay();

			const FVector HalfExtent(20000.0, 20000.0, 50.0);
			AActor* Floor = World->SpawnActor<AActor>(AActor::StaticClass(), FVector(0.0, 0.0, -HalfExtent.Z), FRotator::ZeroRotator);
			UBoxComponent* Box = NewObject<UBoxComponent>(Floor, TEXT("FloorBox"));
			Box->SetBoxExtent(HalfExtent);
			Box->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
			Floor->SetRootComponent(Box);
			Box->RegisterComponent();
			Box->SetWorldLocation(FVector(0.0, 0.0, -HalfExtent.Z));
		}

		~FBenchmarkWorld()
		{
			World->EndPlay(EEndPlayReason::LevelTransition);
			GEngine->ShutdownWorldNetDriver(World);
			World->DestroyWorld(true);
			World->SetPhysicsScene(nullptr);
			GEngine->DestroyWorldContext(World);
			World->RemoveFromRoot();
		}

		UWorld& Get() const { return *World; }

		/** Tikt de wereld. @return de gemiddelde tijd per tick in milliseconden. */
		double Tick(int32 Frames)
		{
			const double Start = FPlatformTime::Seconds();
			for (int32 Frame = 0; Frame < Frames; ++Frame)
			{
				World->Tick(LEVELTICK_All, FrameTime);
				++GFrameCounter;
			}
			return (FPlatformTime::Seconds() - Start) * 1000.0 / FMath::Max(Frames, 1);
		}

	private:
		UWorld* World = nullptr;
	};

	void RunBenchmark(const TArray<FString>& Args)
	{
		const int32 Count = Args.IsValidIndex(0) ? FMath::Max(FCString::Atoi(*Args[0]), 1) : 50;
		const int32 Frames = Args.IsValidIndex(1) ? FMath::Max(FCString::Atoi(*Args[1]), 1) : 300;

		UAnimMontage* Montage = LoadObject<UAnimMontage>(nullptr, AttackMontagePath);
		if (!Montage)
		{
			UE_LOG(LogRRUAFProef, Error, TEXT("Benchmark: de aanvalsmontage %s laadt niet."), AttackMontagePath);
			return;
		}

		UE_LOG(LogRRUAFProef, Display, TEXT("Benchmark: %d personages, %d frames per fase, vaste stap van %.1f ms."), Count, Frames, FrameTime * 1000.f);

		for (const FVariant& Variant : Variants)
		{
			UClass* CharacterClass = LoadClass<ACharacter>(nullptr, Variant.ClassPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
			if (!CharacterClass)
			{
				UE_LOG(LogRRUAFProef, Display, TEXT("Benchmark: variant %s overgeslagen, %s bestaat niet."), Variant.Name, Variant.ClassPath);
				continue;
			}

			FBenchmarkWorld BenchmarkWorld;
			const TArray<ACharacter*> Characters = SpawnGrid(BenchmarkWorld.Get(), Variant, *CharacterClass, Count, FVector(0.0, 0.0, CapsuleHalfHeight + 2.0), FRotator::ZeroRotator);
			BenchmarkWorld.Tick(WarmUpFrames);

			const double IdleMs = BenchmarkWorld.Tick(Frames);

			// De aanval duurt een seconde. Wie klaar is, begint opnieuw, zodat er de hele fase montages spelen.
			int32 Playing = 0;
			double AttackSeconds = 0.0;
			for (int32 Frame = 0; Frame < Frames; ++Frame)
			{
				Playing = FMath::Max(Playing, PlayAttack(Characters, Montage));
				AttackSeconds += BenchmarkWorld.Tick(1) / 1000.0;
			}
			const double AttackMs = AttackSeconds * 1000.0 / Frames;

			UE_LOG(LogRRUAFProef, Display, TEXT("BENCHMARK variant=%s personages=%d idle_ms=%.3f aanval_ms=%.3f idle_us_per_personage=%.1f aanval_us_per_personage=%.1f montages=%d"),
				Variant.Name, Characters.Num(), IdleMs, AttackMs, IdleMs * 1000.0 / FMath::Max(Characters.Num(), 1), AttackMs * 1000.0 / FMath::Max(Characters.Num(), 1), Playing);
		}

		UE_LOG(LogRRUAFProef, Display, TEXT("Benchmark klaar."));
	}

	/** Meting in het lopende spel. Leeft tot de meting klaar is. */
	class FArenaMeasurement
	{
	public:
		FArenaMeasurement(UWorld& InWorld, const FVariant& InVariant, TArray<ACharacter*>&& InCharacters, UAnimMontage* InMontage, int32 InFrames, bool bInQuit)
			: World(&InWorld), Variant(&InVariant), Montage(InMontage), Frames(InFrames), bQuit(bInQuit)
		{
			for (ACharacter* Character : InCharacters)
			{
				Characters.Add(Character);
			}
			TickerHandle = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateRaw(this, &FArenaMeasurement::Tick));
		}

		~FArenaMeasurement()
		{
			FTSTicker::GetCoreTicker().RemoveTicker(TickerHandle);
		}

	private:
		bool Tick(float DeltaTime)
		{
			if (!World.IsValid())
			{
				delete this;
				return false;
			}

			++FrameIndex;
			if (FrameIndex <= WarmUpFrames * 2)
			{
				return true;
			}

			// Elke drie seconden een aanval, zodat de meting ook montages en root motion bevat.
			if (Montage.IsValid() && World->GetTimeSeconds() >= NextAttackTime)
			{
				NextAttackTime = World->GetTimeSeconds() + 3.0;
				TArray<ACharacter*> Alive;
				for (const TWeakObjectPtr<ACharacter>& Character : Characters)
				{
					if (Character.IsValid())
					{
						Alive.Add(Character.Get());
					}
				}
				PlayAttack(Alive, Montage.Get());
			}

			FrameSeconds += FApp::GetDeltaTime();
			GameThreadMs += FPlatformTime::ToMilliseconds(GGameThreadTime);
			RenderThreadMs += FPlatformTime::ToMilliseconds(GRenderThreadTime);
			GpuMs += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());

			if (++Measured < Frames)
			{
				return true;
			}

			const double FrameMs = FrameSeconds * 1000.0 / Measured;
			UE_LOG(LogRRUAFProef, Display, TEXT("ARENA variant=%s personages=%d frames=%d frame_ms=%.2f fps=%.1f game_ms=%.2f render_ms=%.2f gpu_ms=%.2f"),
				Variant->Name, Characters.Num(), Measured, FrameMs, 1000.0 / FMath::Max(FrameMs, 0.001), GameThreadMs / Measured, RenderThreadMs / Measured, GpuMs / Measured);

			const bool bRequestQuit = bQuit;
			delete this;
			if (bRequestQuit)
			{
				FPlatformMisc::RequestExit(false);
			}
			return false;
		}

		TWeakObjectPtr<UWorld> World;
		const FVariant* Variant;
		TArray<TWeakObjectPtr<ACharacter>> Characters;
		TWeakObjectPtr<UAnimMontage> Montage;
		FTSTicker::FDelegateHandle TickerHandle;
		int32 Frames;
		bool bQuit;
		int32 FrameIndex = 0;
		int32 Measured = 0;
		double NextAttackTime = 0.0;
		double FrameSeconds = 0.0;
		double GameThreadMs = 0.0;
		double RenderThreadMs = 0.0;
		double GpuMs = 0.0;
	};

	void RunArena(const TArray<FString>& Args, UWorld* World)
	{
		const FVariant* Variant = Args.IsValidIndex(0) ? FindVariant(Args[0]) : nullptr;
		if (!Variant || !World || !World->IsGameWorld())
		{
			UE_LOG(LogRRUAFProef, Error, TEXT("Gebruik in een lopend spel: RR.UAFProef.Arena <Geen|AnimBP|AnimBPKlein|UAF> [aantal] [frames] [achter] [quit]"));
			return;
		}

		const int32 Count = Args.IsValidIndex(1) ? FMath::Max(FCString::Atoi(*Args[1]), 1) : 50;
		const int32 Frames = Args.IsValidIndex(2) ? FMath::Max(FCString::Atoi(*Args[2]), 1) : 600;
		const bool bBehind = Args.ContainsByPredicate([](const FString& Arg) { return Arg.Equals(TEXT("achter"), ESearchCase::IgnoreCase); });
		const bool bQuit = Args.ContainsByPredicate([](const FString& Arg) { return Arg.Equals(TEXT("quit"), ESearchCase::IgnoreCase); });

		UClass* CharacterClass = LoadClass<ACharacter>(nullptr, Variant->ClassPath);
		const APlayerController* PlayerController = World->GetFirstPlayerController();
		const APawn* PlayerPawn = PlayerController ? PlayerController->GetPawn() : nullptr;
		if (!CharacterClass || !PlayerPawn)
		{
			UE_LOG(LogRRUAFProef, Error, TEXT("Arena: %s laadt niet, of er is geen spelerspersonage."), Variant->ClassPath);
			return;
		}

		// Voor de camera worden de personages getekend. Achter de camera niet: dan blijkt wat een runtime doet voor wie niet in beeld is.
		const FRotator ViewYaw(0.0, PlayerController->GetControlRotation().Yaw, 0.0);
		const int32 Columns = FMath::CeilToInt32(FMath::Sqrt(static_cast<float>(Count)));
		const double Distance = 500.0 + Columns * GridSpacing * 0.5;
		const FVector Center = PlayerPawn->GetActorLocation() + ViewYaw.Vector() * (bBehind ? -Distance : Distance);

		TArray<ACharacter*> Characters = SpawnGrid(*World, *Variant, *CharacterClass, Count, Center, ViewYaw);
		// In het spel beslist de engine zelf wie zijn botten bijwerkt, op basis van wat in beeld is. Dat is de standaard van een personage.
		for (const ACharacter* Character : Characters)
		{
			Character->GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPose;
		}

		// Geen limiet op de framerate: anders meet je de limiet.
		GEngine->Exec(World, TEXT("t.MaxFPS 0"));
		GEngine->Exec(World, TEXT("r.VSync 0"));

		UE_LOG(LogRRUAFProef, Display, TEXT("Arena: %d personages (%s), %s de camera, %d frames."), Characters.Num(), Variant->Name, bBehind ? TEXT("achter") : TEXT("voor"), Frames);
		new FArenaMeasurement(*World, *Variant, MoveTemp(Characters), LoadObject<UAnimMontage>(nullptr, AttackMontagePath), Frames, bQuit);
	}

	FAutoConsoleCommand BenchmarkCommand(
		TEXT("RR.UAFProef.Benchmark"),
		TEXT("UAF-proef: meet de tijd per wereldtick voor [aantal] personages over [frames] frames, per animatieruntime. Werkt zonder beeld."),
		FConsoleCommandWithArgsDelegate::CreateStatic(&RunBenchmark));

	FAutoConsoleCommandWithWorldAndArgs ArenaCommand(
		TEXT("RR.UAFProef.Arena"),
		TEXT("UAF-proef: zet <variant> [aantal] personages in het lopende spel en meet [frames] frames. Extra woorden: achter, quit."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&RunArena));
}
