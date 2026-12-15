// Meetcommando's van de UAF-proef: wat kost een groep personages per frame, met de Animation Blueprint en met UAF?
//
//   RR.UAFProef.Benchmark [aantal] [frames] [quit]
//       Zonder beeld (ook met -nullrhi). Maakt per variant een lege wereld, zet er personages in en meet de tijd per wereldtick.
//   RR.UAFProef.Arena <AnimBP|AnimBPKlein|UAF> [aantal] [frames] [achter] [quit]
//       In het lopende spel, met beeld. Zet personages voor (of achter) de camera en meet frame-, game-, render- en GPU-tijd.
//
// "quit" sluit het programma af na de meting. Tools/uaf-proef-benchmark.ps1 draait beide commando's.
// De commando's zitten niet in een Shipping-build.
// Geen eigen test: dit zijn meetinstrumenten zonder spelgedrag.

#if !UE_BUILD_SHIPPING

#include "Algo/Find.h"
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
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformTime.h"
#include "Misc/App.h"
#include "Misc/ScopeExit.h"
#include "RenderTimer.h"
#include "RobotRogueliteUAFProef.h"

namespace
{
	struct FVariant
	{
		const TCHAR* Name;
		const TCHAR* ClassPath;
	};

	const FVariant Variants[] = {
		// Het personage van de game: ABP_Unarmed met een state machine, de montageslot en voet-IK.
		{TEXT("AnimBP"), TEXT("/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter.BP_ThirdPersonCharacter_C")},
		// Een Animation Blueprint die precies doet wat de anim tree van de proef doet: blend space en montageslot.
		{TEXT("AnimBPKlein"), TEXT("/Game/UAFProef/BP_UAFProefVergelijk.BP_UAFProefVergelijk_C")},
		{TEXT("UAF"), TEXT("/Game/UAFProef/BP_UAFProefCharacter.BP_UAFProefCharacter_C")},
	};

	const TCHAR* const AttackMontagePath = TEXT("/Game/Combat/Animations/AM_Attack_01.AM_Attack_01");

	constexpr float FrameTime = 1.f / 60.f;
	constexpr int32 WarmUpFrames = 60;
	constexpr double GridSpacing = 150.0;
	constexpr double CapsuleHalfHeight = 96.0;

	bool HasWord(const TArray<FString>& Args, const TCHAR* Word)
	{
		return Args.ContainsByPredicate([Word](const FString& Arg) { return Arg.Equals(Word, ESearchCase::IgnoreCase); });
	}

	/** Het getal op plaats Index, of Default als daar geen getal staat. */
	int32 NumberAt(const TArray<FString>& Args, int32 Index, int32 Default)
	{
		return Args.IsValidIndex(Index) && Args[Index].IsNumeric() ? FMath::Max(FCString::Atoi(*Args[Index]), 1) : Default;
	}

	/** Zet Count personages in een vierkant rooster rond Center, kijkend langs Facing. */
	TArray<ACharacter*> SpawnGrid(UWorld& World, UClass& CharacterClass, int32 Count, const FVector& Center, const FRotator& Facing, EVisibilityBasedAnimTickOption AnimTickOption)
	{
		TArray<ACharacter*> Characters;
		const int32 Columns = FMath::CeilToInt32(FMath::Sqrt(static_cast<float>(Count)));
		const FQuat Rotation = Facing.Quaternion();

		FActorSpawnParameters SpawnParameters;
		SpawnParameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

		for (int32 Index = 0; Index < Count; ++Index)
		{
			const FVector Offset((Index / Columns - (Columns - 1) * 0.5) * GridSpacing, (Index % Columns - (Columns - 1) * 0.5) * GridSpacing, 0.0);
			if (ACharacter* Character = World.SpawnActor<ACharacter>(&CharacterClass, Center + Rotation.RotateVector(Offset), Facing, SpawnParameters))
			{
				Character->SpawnDefaultController();
				Character->GetMesh()->VisibilityBasedAnimTickOption = AnimTickOption;
				Characters.Add(Character);
			}
		}
		return Characters;
	}

	/** Start de aanvalsmontage op elk personage dat er geen speelt. @return het aantal personages waarop een montage speelt. */
	int32 PlayAttack(TConstArrayView<TWeakObjectPtr<ACharacter>> Characters, UAnimMontage* Montage)
	{
		int32 Playing = 0;
		for (const TWeakObjectPtr<ACharacter>& Character : Characters)
		{
			UAnimInstance* AnimInstance = Character.IsValid() ? Character->GetMesh()->GetAnimInstance() : nullptr;
			if (AnimInstance && (AnimInstance->Montage_IsPlaying(Montage) || AnimInstance->Montage_Play(Montage) > 0.f))
			{
				++Playing;
			}
		}
		return Playing;
	}

	void SetAnimTickOption(TConstArrayView<TWeakObjectPtr<ACharacter>> Characters, EVisibilityBasedAnimTickOption Option)
	{
		for (const TWeakObjectPtr<ACharacter>& Character : Characters)
		{
			if (Character.IsValid())
			{
				Character->GetMesh()->VisibilityBasedAnimTickOption = Option;
			}
		}
	}

	TArray<TWeakObjectPtr<ACharacter>> ToWeak(const TArray<ACharacter*>& Characters)
	{
		TArray<TWeakObjectPtr<ACharacter>> Weak;
		Weak.Append(Characters);
		return Weak;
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

		FBenchmarkWorld(const FBenchmarkWorld&) = delete;
		FBenchmarkWorld& operator=(const FBenchmarkWorld&) = delete;

		UWorld& Get() const { return *World; }

		/** Tikt de wereld. @return de totale tijd in seconden. */
		double Tick(int32 Frames)
		{
			const double Start = FPlatformTime::Seconds();
			for (int32 Frame = 0; Frame < Frames; ++Frame)
			{
				World->Tick(LEVELTICK_All, FrameTime);
				++GFrameCounter;
			}
			return FPlatformTime::Seconds() - Start;
		}

	private:
		UWorld* World = nullptr;
	};

	void RunBenchmark(const TArray<FString>& Args)
	{
		const int32 Count = NumberAt(Args, 0, 50);
		const int32 Frames = NumberAt(Args, 1, 300);

		// Ook na een fout afsluiten: een script dat op het einde wacht, mag niet blijven hangen.
		ON_SCOPE_EXIT
		{
			if (HasWord(Args, TEXT("quit")))
			{
				FPlatformMisc::RequestExit(false);
			}
		};

		UAnimMontage* Montage = LoadObject<UAnimMontage>(nullptr, AttackMontagePath);
		if (!Montage)
		{
			UE_LOG(LogRRUAFProef, Error, TEXT("Benchmark: de aanvalsmontage %s laadt niet."), AttackMontagePath);
			return;
		}

		UE_LOG(LogRRUAFProef, Display, TEXT("Benchmark: %d personages, %d frames per fase, vaste stap van %.1f ms."), Count, Frames, FrameTime * 1000.f);

		for (const FVariant& Variant : Variants)
		{
			UClass* CharacterClass = LoadClass<ACharacter>(nullptr, Variant.ClassPath);
			if (!CharacterClass)
			{
				UE_LOG(LogRRUAFProef, Error, TEXT("Benchmark: %s laadt niet."), Variant.ClassPath);
				continue;
			}

			FBenchmarkWorld BenchmarkWorld;
			// Zonder beeld is niets "recent getekend". Zo werkt de Animation Blueprint toch elke frame de botten bij, net als UAF.
			const TArray<TWeakObjectPtr<ACharacter>> Characters = ToWeak(SpawnGrid(BenchmarkWorld.Get(), *CharacterClass, Count,
				FVector(0.0, 0.0, CapsuleHalfHeight + 2.0), FRotator::ZeroRotator, EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones));
			BenchmarkWorld.Tick(WarmUpFrames);

			const double IdleMs = BenchmarkWorld.Tick(Frames) * 1000.0 / Frames;

			// Dezelfde personages zoals het spel ze behandelt als ze niet in beeld zijn: zonder beeld is niets getekend,
			// dus met de standaardinstelling slaat de engine het bijwerken van de botten over waar hij dat kan.
			SetAnimTickOption(Characters, EVisibilityBasedAnimTickOption::AlwaysTickPose);
			BenchmarkWorld.Tick(WarmUpFrames);
			const double OffScreenMs = BenchmarkWorld.Tick(Frames) * 1000.0 / Frames;
			SetAnimTickOption(Characters, EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones);
			BenchmarkWorld.Tick(WarmUpFrames);

			// De aanval duurt een seconde. Wie klaar is, begint opnieuw, zodat er de hele fase montages spelen.
			int32 Playing = 0;
			double AttackSeconds = 0.0;
			for (int32 Frame = 0; Frame < Frames; ++Frame)
			{
				Playing = FMath::Max(Playing, PlayAttack(Characters, Montage));
				AttackSeconds += BenchmarkWorld.Tick(1);
			}
			const double AttackMs = AttackSeconds * 1000.0 / Frames;

			const int32 Spawned = FMath::Max(Characters.Num(), 1);
			UE_LOG(LogRRUAFProef, Display, TEXT("BENCHMARK variant=%s personages=%d idle_ms=%.3f buiten_beeld_ms=%.3f aanval_ms=%.3f idle_us_per_personage=%.1f aanval_us_per_personage=%.1f montages=%d"),
				Variant.Name, Characters.Num(), IdleMs, OffScreenMs, AttackMs, IdleMs * 1000.0 / Spawned, AttackMs * 1000.0 / Spawned, Playing);
		}

		UE_LOG(LogRRUAFProef, Display, TEXT("Benchmark klaar."));
	}

	/** Meting in het lopende spel. Wacht op het spelerspersonage, zet de personages neer, meet en ruimt zichzelf op. */
	class FArenaMeasurement
	{
	public:
		FArenaMeasurement(UWorld& InWorld, const FVariant& InVariant, int32 InCount, int32 InFrames, bool bInBehind, bool bInQuit)
			: World(&InWorld), Variant(InVariant), Count(InCount), Frames(InFrames), bBehind(bInBehind), bQuit(bInQuit)
		{
			TickerHandle = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateRaw(this, &FArenaMeasurement::Tick));
		}

		~FArenaMeasurement()
		{
			FTSTicker::GetCoreTicker().RemoveTicker(TickerHandle);
		}

	private:
		bool Tick(float DeltaTime)
		{
			if (!World.IsValid() || (!bSpawned && !Spawn()))
			{
				UE_LOG(LogRRUAFProef, Error, TEXT("Arena: de meting is afgebroken. Er kwam geen spelerspersonage, de personages konden niet spawnen, of de wereld is weg."));
				return Finish();
			}
			if (Characters.IsEmpty())
			{
				// Het spelerspersonage is er nog niet, bijvoorbeeld in de eerste frames na het laden van de map.
				return true;
			}

			if (++FramesSinceSpawn <= WarmUpFrames * 2)
			{
				return true;
			}

			// Elke drie seconden een aanval, zodat de meting ook montages en root motion bevat.
			if (Montage.IsValid() && World->GetTimeSeconds() >= NextAttackTime)
			{
				NextAttackTime = World->GetTimeSeconds() + 3.0;
				MaxMontagesPlaying = FMath::Max(MaxMontagesPlaying, PlayAttack(Characters, Montage.Get()));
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
			UE_LOG(LogRRUAFProef, Display, TEXT("ARENA variant=%s personages=%d plaats=%s frames=%d frame_ms=%.2f fps=%.1f game_ms=%.2f render_ms=%.2f gpu_ms=%.2f montages=%d"),
				Variant.Name, Characters.Num(), bBehind ? TEXT("achter") : TEXT("voor"), Measured, FrameMs, 1000.0 / FMath::Max(FrameMs, 0.001),
				GameThreadMs / Measured, RenderThreadMs / Measured, GpuMs / Measured, MaxMontagesPlaying);
			return Finish();
		}

		/** @return false als de meting niet kan doorgaan. Zolang het spelerspersonage ontbreekt, blijft Characters leeg en is het antwoord true. */
		bool Spawn()
		{
			const APlayerController* PlayerController = World->GetFirstPlayerController();
			const APawn* PlayerPawn = PlayerController ? PlayerController->GetPawn() : nullptr;
			if (!PlayerPawn)
			{
				return ++FramesWaitedForPlayer < 600;
			}
			bSpawned = true;

			UClass* CharacterClass = LoadClass<ACharacter>(nullptr, Variant.ClassPath);
			if (!CharacterClass)
			{
				UE_LOG(LogRRUAFProef, Error, TEXT("Arena: %s laadt niet."), Variant.ClassPath);
				return false;
			}

			// Voor de camera worden de personages getekend. Achter de camera niet: dan blijkt wat een runtime doet voor wie niet in beeld is.
			const FRotator ViewYaw(0.0, PlayerController->GetControlRotation().Yaw, 0.0);
			const int32 Columns = FMath::CeilToInt32(FMath::Sqrt(static_cast<float>(Count)));
			const double Distance = 500.0 + Columns * GridSpacing * 0.5;
			const FVector Center = PlayerPawn->GetActorLocation() + ViewYaw.Vector() * (bBehind ? -Distance : Distance);

			// AlwaysTickPose is de standaard van een personage: de engine werkt alleen de botten bij van wie in beeld is.
			Characters = ToWeak(SpawnGrid(*World, *CharacterClass, Count, Center, ViewYaw, EVisibilityBasedAnimTickOption::AlwaysTickPose));
			Montage = LoadObject<UAnimMontage>(nullptr, AttackMontagePath);

			// Geen limiet op de framerate: anders meet je de limiet.
			GEngine->Exec(World.Get(), TEXT("t.MaxFPS 0"));
			GEngine->Exec(World.Get(), TEXT("r.VSync 0"));

			UE_LOG(LogRRUAFProef, Display, TEXT("Arena: %d personages (%s), %s de camera, %d frames."), Characters.Num(), Variant.Name, bBehind ? TEXT("achter") : TEXT("voor"), Frames);
			return !Characters.IsEmpty();
		}

		bool Finish()
		{
			const bool bRequestQuit = bQuit;
			delete this;
			if (bRequestQuit)
			{
				FPlatformMisc::RequestExit(false);
			}
			return false;
		}

		TWeakObjectPtr<UWorld> World;
		const FVariant& Variant;
		TArray<TWeakObjectPtr<ACharacter>> Characters;
		TWeakObjectPtr<UAnimMontage> Montage;
		FTSTicker::FDelegateHandle TickerHandle;
		const int32 Count;
		const int32 Frames;
		const bool bBehind;
		const bool bQuit;
		bool bSpawned = false;
		int32 FramesWaitedForPlayer = 0;
		int32 FramesSinceSpawn = 0;
		int32 Measured = 0;
		int32 MaxMontagesPlaying = 0;
		double NextAttackTime = 0.0;
		double FrameSeconds = 0.0;
		double GameThreadMs = 0.0;
		double RenderThreadMs = 0.0;
		double GpuMs = 0.0;
	};

	void RunArena(const TArray<FString>& Args, UWorld* World)
	{
		const FVariant* Variant = Args.IsValidIndex(0) ? Algo::FindByPredicate(Variants, [&Args](const FVariant& Candidate) { return Args[0].Equals(Candidate.Name, ESearchCase::IgnoreCase); }) : nullptr;
		if (!Variant || !World || !World->IsGameWorld())
		{
			UE_LOG(LogRRUAFProef, Error, TEXT("Gebruik in een lopend spel: RR.UAFProef.Arena <variant> [aantal] [frames] [achter] [quit]"));
			if (HasWord(Args, TEXT("quit")))
			{
				FPlatformMisc::RequestExit(false);
			}
			return;
		}

		// Ruimt zichzelf op zodra de meting klaar is of de wereld verdwijnt.
		new FArenaMeasurement(*World, *Variant, NumberAt(Args, 1, 50), NumberAt(Args, 2, 600), HasWord(Args, TEXT("achter")), HasWord(Args, TEXT("quit")));
	}

	FAutoConsoleCommand BenchmarkCommand(
		TEXT("RR.UAFProef.Benchmark"),
		TEXT("UAF-proef: meet de tijd per wereldtick voor [aantal] personages over [frames] frames, per animatieruntime. Werkt zonder beeld."),
		FConsoleCommandWithArgsDelegate::CreateStatic(&RunBenchmark));

	FAutoConsoleCommandWithWorldAndArgs ArenaCommand(
		TEXT("RR.UAFProef.Arena"),
		TEXT("UAF-proef: zet <AnimBP|AnimBPKlein|UAF> [aantal] personages in het lopende spel en meet [frames] frames. Extra woorden: achter, quit."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&RunArena));
}

#endif // !UE_BUILD_SHIPPING
