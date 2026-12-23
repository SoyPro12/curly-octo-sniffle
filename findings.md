# Bevindingen

Wat we onderweg geleerd hebben en bij een volgende fase opnieuw nodig hebben.

## Machine (Jonas' laptop, 15 dec 2026)

- Unreal Engine 5.9.0 staat in `C:\Program Files\Epic Games\UE_5.9` (launcher-build, met engine-broncode en templates).
- Visual Studio Build Tools 2022 (17.14.46) met MSVC 14.44 en de Windows 11 SDK 10.0.26100 staan in `C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools`. Geïnstalleerd op 15 dec 2026 met Jonas' akkoord. Er is geen Visual Studio-IDE.
- UE 5.9 vraagt VS 2022 17.14 of VS 2026 18.0. MSVC 14.51 (VS 2026 18.10) staat op de zwarte lijst van de engine (`Engine/Config/Windows/Windows_SDK.json`).
- `clang-format` staat niet op de machine: de formatteer-hook doet dus niets.

## Tweede machine (Jonas' desktop, 17 dec 2026)

- Windows-gebruiker `Gebruiker`. De repo staat in `C:\Users\Gebruiker\projects\Game`.
- Unreal Engine 5.9.0 staat in `D:\Programma's\Unreal Engine\UE_5.9`, niet in `C:\Program Files\Epic Games`. `Tools\Find-UnrealEngine.ps1` zoekt de engine op, dus `UE_ROOT` is niet nodig.
- Deze pc heeft de nieuwe launcher: de installaties staan in `%LOCALAPPDATA%\com.epicgames.eglv2\installations.jsonl` (een regel per wijziging, `artifactId` `UE_5.9`). `LauncherInstalled.dat` bestaat hier niet.
- Hardware: i7-12700KF (12 kernen), 16 GB werkgeheugen, RTX 3090 met 24 GB videogeheugen. Het videogeheugen is hier geen grens, het werkgeheugen is even krap als op de laptop.
- Visual Studio Build Tools 2022 17.14.47 in `C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools`, met de workload VCTools, `VC.Tools.x86.x64` (map `14.44.35207`), de Windows 11 SDK 26100, het .NET Framework 4.8 Targeting Pack en de **.NET Framework 4.8 SDK**. Zonder die laatste stopt UnrealBuildTool met "Could not find NetFxSDK install dir" (module SwarmInterface). Op de laptop zat hij er al bij.
- `uv` 0.13.16 via winget, `clang-format` 23.1.5 als uv-tool in `C:\Users\Gebruiker\.local\bin` (tools in `C:\Users\Gebruiker\.local\share\uv\tools`). `C:\Program Files\Git\bin` en `.local\bin` staan in het gebruikers-PATH.
- **De eerste start van de editor duurt lang.** De plugin Kimodo trekt `PythonMLPackages` mee, en die installeert met pip PyTorch en de rest in `Intermediate/PipInstall`; daarna compileert de editor shaders. De eerste testrun liep daardoor over de 15 minuten van `build-and-test.ps1` en werd gestopt. Geef de eerste run op een nieuwe machine `-TimeoutMinutes 60`. Daarna duurt een volledige run (build zonder wijzigingen, editorstart, tests) ongeveer 8 minuten.
- **Tests op de desktop**: 78 van 78 geslaagd in 20 s, twee runs na elkaar. Eén test (de eerste van de run, `Combat.Attack.AttackChoiceByTargetDistance`) krijgt telkens een waarschuwing die niet van ons is: `LogHttp: HTTP request timed out after 3.00 seconds URL=https://www.google.com/generate_204`, de verbindingstest van de engine. Op de laptop kwam die waarschuwing niet voor. De oorzaak is niet uitgezocht.
- Installeren vanuit de Claude-app: wat de app zelf in `AppData` schrijft, ziet alleen de app. `uv`, `clang-format` en claude-mem zijn daarom vanuit het Terminal-paneel geïnstalleerd (dat draait buiten de app). Een hulpprogramma dat op invoer wacht, geef je lege invoer mee (`"" | npx ...`), anders blijft het hangen op een vraag die niemand ziet.
- claude-mem 17.13.0: de worker draait op poort 37765 (op de laptop 37714). De installer zet de plugin aan in de gebruikersinstellingen van Claude, dus voor elk project op deze pc. `npx claude-mem doctor` meldt dat de Claude Code-CLI niet in het PATH staat: zolang die ontbreekt, legt claude-mem geen observaties vast. De CLI in de desktop-app staat op een pad dat bij elke update verandert.
- De Claude-plugins `obsidian`, `claude-obsidian` en `skill-creator` zijn met `--scope project` geïnstalleerd, met de CLI uit de desktop-app (`%LOCALAPPDATA%\Claude-Data\...\claude-code\<versie>\<hash>\claude.exe`). De marketplaces `obsidian-skills` en `agricidaniel-claude-obsidian` moesten eerst toegevoegd worden met `claude plugin marketplace add <eigenaar>/<repo>`.
- Obsidian en de vault staan niet op deze pc. Vault-updates gaan naar `vault-updates/` in de repo.

## Third Person-template in UE 5.9

- De C++-template brengt drie varianten mee (Combat, Platforming, SideScrolling). Wij nemen alleen de basis over; de variantcode blijft als voorbeeld in de engine-map staan (`Templates/TP_ThirdPerson/Source`).
- De gedeelde contentpakketten komen uit `Templates/TemplateResources/High`: `Characters`, `Input` en `LevelPrototyping`. Ze landen onder `/Game/Characters`, `/Game/Input` en `/Game/LevelPrototyping`.
- De Blueprints van de template hebben `/Script/TP_ThirdPerson.*` als ouder. `[CoreRedirects]` in `Config/DefaultEngine.ini` wijst die naar onze klassen.
- `MM_Attack_01`, `_02`, `_03` en `MM_ChargedAttack` (in `Characters/Mannequins/Anims/Unarmed/Attack`) hebben root motion. `ABP_Unarmed` heeft een `DefaultSlot`, dus montages spelen zonder eigen Animation Blueprint.

## Motion Warping (UE 5.9)

- Plugin `MotionWarping` (bèta) in `Engine/Plugins/Animation/MotionWarping`.
- `UAnimNotifyState_MotionWarping` maakt standaard een `URootMotionModifier_SkewWarp` aan; alleen `WarpTargetName` moet gezet worden.
- Skew Warp werkt ook als de animatie in het venster geen root motion heeft: dan beweegt het personage lineair naar het doel.
- `UMotionWarpingComponent` maakt voor een `ACharacter` zelf de juiste adapter aan.

## Unreal MCP (UE 5.9)

- Plugins `ModelContextProtocol` en `AllToolsets` staan aan in het `.uproject`, alleen voor de editor.

## Motion Warping in de praktijk (fase 1)

- `MM_Attack_01` duurt 1,0 s en verplaatst het personage 150 cm vooruit, tussen 0,25 s en 0,80 s. Het warp-venster loopt daarom van 0 tot 0,80 s.
- Een montage faadt standaard uit over 0,25 s, hier dus vanaf 0,75 s. Tijdens het uitfaden telt haar root motion maar deels mee. Liep het warp-venster daarin door, dan stopte het personage zo'n 60 cm te vroeg en draaide het niet helemaal. Oplossing: de montage faadt nu uit over 0,15 s, na het venster. De test `Attack.WarpsToDummy` bewaakt dit.
- Tijdens het uitfaden geeft `Montage_GetPosition` 0 terug en `Montage_IsPlaying` false, terwijl de eind-delegate pas na het uitfaden komt.

## Werken met de editor vanuit Claude

- De MCP-server van de editor start in UE 5.9 vanzelf en neemt poort 8000. Staat er al een editor open (ook de Project Browser), dan is die poort bezet. Start een tweede editor dan met `-ModelContextProtocolPort=8001`.
- Start de editor niet met `-log`: wie in dat consolevenster klikt, zet de hele editor stil.
- De toolset `editor_toolset.toolsets.python_scripting.PythonScriptingTools` voert Python uit in de editor. `unreal.EditorAssetLibrary` laadt niets terwijl Play in Editor loopt; gebruik dan `unreal.load_asset`.
- `InputToolset.ApplyInput` drukt toetsen in tijdens Play in Editor, `SceneCaptureToolset` maakt schermafbeeldingen en video, `AutomationTestToolset` draait tests in de open editor en `LiveCodingToolset.CompileLiveCoding` compileert zonder de editor te sluiten.
- Staat de editor op de achtergrond, dan tikt hij maar een paar keer per seconde. Metingen in Play in Editor zijn dan niet betrouwbaar; de headless tests wel.
- De editor is tijdens deze fase één keer vastgelopen na een Live Coding-compile. Een gewone build met de editor dicht is betrouwbaarder.

## Hardware

- Laptop: Ryzen 9 6900HX, 16 GB RAM, RTX 3050 Laptop met 4 GB videogeheugen, scherm van 2880 x 1620. De editor meldt dat het videogeheugen vol zit met de standaardinstellingen van de template (Lumen, Virtual Shadow Maps). Play in Editor haalt wel 60 fps in het lege testlevel.

## Nog te beslissen in een latere fase

- De template staat op Lumen en dynamische belichting. De projectomschrijving wil baked lighting voor de arena's. Dat schakelen we om wanneer de eerste echte arena komt (fase 6).

## Epic's Claude Code-plugin (15 dec 2026)

- `unreal-engine-skills-for-claude-code` staat in de marketplace `claude-plugins-official`. Voor een team zet je hem in `enabledPlugins` van `.claude/settings.json`.
- De plugin levert geen `.mcp.json`. `ModelContextProtocol.GenerateClientConfig ClaudeCode` in de editorconsole maakt er een; de onze wijst al naar poort 8000.
- Zijn SessionStart-hook is een bash-script; op Windows werkt het via Git Bash.
- De editor die Jonas via de launcher opent (zonder project of met een ander project), houdt poort 8000 bezet. De MCP-toolset ziet dan de tests van dat project, niet die van RobotRoguelite. Headless testen met `Tools/build-and-test.ps1` werkt wel zolang RobotRoguelite zelf niet open is.
- Toolnamen via MCP: `call_tool` met `toolset_name` `AutomationTestToolset.AutomationTestToolset` en een korte `tool_name` (`DiscoverTests`, `RunTestsByFilter`).

## Tom Looman's Action Roguelike (15 dec 2026)

- Geen licentiebestand, maar de README zegt dat de code en content bruikbaar zijn voor je eigen Unreal-game. Alleen de Paragon-assets vallen onder Epic's voorwaarden.
- Zijn hit-reactie (`FHitReactConfig::GetAnimFromAngle`) werkt met dot products tegen forward en right en een drempel van 0,5. Wij laten de grootste as winnen, zodat er geen dode zone is.
- Zijn melee-notify doet een sphere overlap per tick; de minion-aanval doet één schadebeurt per slag en heeft "één keer per actor" als todo.

## Unreal Animation Framework in UE 5.9 (UAF-proef, 15 dec 2026)

Verslag en advies: [`docs/specs/uaf-proef.md`](docs/specs/uaf-proef.md). Wat bij een volgende keer tijd spaart:

- De plugins staan in `Engine/Plugins/Experimental/UAF`. Voorbeelden van de Python-API staan in `UAFTestSuites/Content/Python` (onder meer `test_anim_tree_controller.py` en `test_create_run_anim_node_boiler_plate_v2.py`).
- Opbouw van een UAF-personage: een `UAFSystem` (PrePhysics-event, daarna `RigUnit_RunAnimNode_v2`, daarna `RigUnit_UAFWriteSystemOutput`), een `UAFAnimTree` met anim nodes, en op de actor een `UUAFComponent` met het systeem. Op de mesh moet `bEnableAnimation` uit staan, anders schrijft UAF niet.
- Montages lopen op een kale `UAnimInstance` die UAF zelf op de mesh zet (`FUAFMontageComponent`, "Legacy Montage AnimInstance"). De Character Movement Component tikt hem met `TickMontagesOnly`. `Mesh->GetAnimInstance()` is de eerste frames nog leeg.
- Een anim tree maak je in Python met `unreal.UAFAnimTreeLibrary.create_anim_tree_asset` en zijn controller (`add_node`, `add_link`, `set_output_pose`, `compile`). `generate_python_commands()` geeft de boom terug als script.
- De pin `AnimNode` van `RunAnimNode_v2` zet je met `set_pin_default_value` en de tekst van een `UAFAnimNodeDescEx` (`export_text()`).
- Het systeem van een `UUAFComponent` is een instanced struct die Python niet kan maken. `InstancedStruct.import_text('/Script/UAF.UAFSystemFactoryAsset_System(System="...")')` werkt wel.
- Invoervariabelen (scope Input) kunnen alleen in een systeem of een Shared Variables-asset staan. Het Shared Variables-asset moet met `add_shared_variables` ook aan het systeem gekoppeld zijn, anders leest de boom altijd de standaardwaarde terwijl `SetVariable` succes meldt.
- `USkeletalMeshComponent::InitAnim` doet niets op een mesh met `bEnableAnimation` uit.
- Zonder beeld (`-nullrhi`) werkt een Animation Blueprint zijn botten alleen bij met `VisibilityBasedAnimTickOption = AlwaysTickPoseAndRefreshBones`. UAF schrijft altijd.
- `ABP_Unarmed` bevat een state machine (idle en lopen, springen, vallen, landen), de `DefaultSlot` en een Control Rig voor voet-IK (`CR_Mannequin_FootIK`). Die IK laat het bekken 3 cm zakken.
- Een Python-script draait zonder editorvenster met `UnrealEditor-Cmd.exe <project> -run=pythonscript -script=<pad>`. `unreal.log` komt dan niet in de uitvoer: schrijf naar een bestand.
- `-ExecCmds` splitst commando's op komma's. `Quit` sluit `UnrealEditor-Cmd` zonder venster niet af; `FPlatformMisc::RequestExit(false)` wel.
- Een editor zonder venster start ook de MCP-server op poort 8000.
- `.uasset` is `lockable` in `.gitattributes`: na een commit zet Git LFS de bestanden op alleen-lezen. Een script dat ze wil bewaren, faalt dan. Maak ze schrijfbaar (`chmod u+w`) of neem een LFS-lock.
- Een Animation Blueprint is niet vanuit Python op te bouwen, wel met de toolset `AnimBlueprintToolset.AnimBlueprintDslToolset` van Unreal MCP (`Read`, `Schema`, `Write`). Het AnimGraph van `ABP_Unarmed` is: state machine, `Slot`, `ControlRig` (voet-IK), `Root`.
- De ouderklasse van een Blueprint lees je in Python uit de asset registry: `find_asset_data(path).get_tag_value("ParentClass")`.

## Guided Animation (GaiA) en Kimodo in UE 5.9 (15 dec 2026, gelezen in de engine, niet gedraaid)

- De plugins staan in `Engine/Plugins/Experimental/Animation`: `AnimGenOffline` (Sequencer-kant, 407 MB) en `Kimodo` (de generator, 10 MB zonder gewichten). `AnimGen` is iets anders (een getraind model voor runtime).
- Kimodo haalt bij de eerste generatie zijn gewichten van Hugging Face: het bewegingsmodel (`nvidia/Kimodo-SOMA-RP-v1.1`, 283 miljoen parameters) en de tekstencoder LLM2Vec op `meta-llama/Meta-Llama-3-8B-Instruct`. Dat laatste model is afgeschermd: het vraagt een account dat de licentie aanvaard heeft en een leestoken (Editor Preferences > Plugins > Kimodo, of `HF_TOKEN`).
- Instellingen (`KimodoSettings.h`): het model op GPU of CPU; de tekstencoder in VRAM, in het werkgeheugen met encoderen op de GPU, of helemaal op de CPU (standaard); precisie 4 bit NF4 (standaard, ongeveer 6 GB) of vol (ongeveer 16 GB). De eerste keer laadt hij de volle gewichten in het werkgeheugen om ze om te zetten (piek rond 14 GB) en bewaart daarna een cache van 4,35 GB onder `Intermediate/`.
- De laptop heeft 16 GB werkgeheugen en 4 GB VRAM, en 131 GB vrije schijf. Op papier past het dus, met de eerste keer laden als krapste moment.
- `AnimGenOffline/Content/Python` bevat `animgenoffline_agent.py` en een toolset `animgenoffline_toolset.workflows.AnimGenOfflineWorkflowToolset` voor agents, plus een gids `AnimGenOfflinePythonGuide.md`.
- Forum, preview van 5.9: een geëxporteerde animatie liep ter plaatse in plaats van vooruit. Nakijken in de proef, want de aanvallen hebben root motion nodig.

## Fase 2: de editor, montages en de Animation Blueprint (16 dec 2026)

- **De editor liep drie keer vast bij het bewaren** van `AM_HitReact_Back` vanuit `fase2_assets.py`, in drie editorsessies. Het log stopt telkens op `InternalPromptForCheckoutAndSave started...`, voor "Saving Package", zonder fout en zonder CPU-gebruik. Play in Editor speelde geen rol. `AM_HitReact_Front` werd in dezelfde runs wel opnieuw bewaard terwijl het even ongewijzigd was. Een nieuw pakket bewaren lukte altijd. De oorzaak is onbekend; een onzichtbaar modaal venster is een vermoeden. Omweg: het script vergelijkt eerst en bewaart alleen wat verschilt. Bij een volgende vastloper eerst naar het scherm kijken.
- **Een vastgelopen editor houdt geen werk in het geheugen dat nog te redden is**: wat niet bewaard was, is weg. Laat een script daarom bewaren per stap, met het riskante pakket achteraan.
- **Alpha van een Control Rig-node uit een curve**: `AlphaInputType` Curve gebruikt alleen `AlphaScaleBiasClamp` (`AnimNode_ControlRig.cpp`), niet `AlphaScaleBias`. `AlphaCurveName` is een pin: de waarde moet in de pin staan (`SetPinValue` of een stringwaarde in de DSL), anders is ze na een herstart weg. Een montagecurve wordt gewogen met het blend-gewicht van de montage, dus de IK gaat geleidelijk uit en aan.
- **De AnimBlueprint-DSL** (`AnimBlueprintToolset.AnimBlueprintDslToolset`) herschrijft bij een edit soms het hele AnimGraph ("full-rebuild path"). Lees voor en na en vergelijk de tekst.
- **De voet-IK van `ABP_Unarmed`** houdt een voet bij de grond: een trap kwam niet hoger dan 39 cm. Elke aanvalsmontage heeft daarom de curve `DisableFootIK`.
- **De `MM_Death_*`-animaties van de template** zijn aanzetten tot een val die op een ragdoll rekenen. De `MM_HitReact_*` staan in de map Rifle en hebben een geweerhouding.
- **Play in Editor op de laptop** haalt met de standaardkwaliteit ongeveer 8 tot 10 fps (GPU-gebonden). Voor metingen: `sg.*` tijdelijk op 0 en "Use Less CPU when in Background" uit, en beide daarna terugzetten.
- **Een pop zonder Animation Blueprint** speelt montages met `SetAnimInstanceClass(UAnimInstance::StaticClass())`, maar toont ze niet: daarvoor is een AnimGraph met een slot nodig (`ABP_TrainingDummy`).
- **Meting van `AM_Attack_01`**: de vuist (`hand_r`) raakt van dichtbij op 0,38 s en van ver pas op 0,77 tot 0,80 s, aan het einde van de uitval.

## Het project openen en de engine-associatie (16 dec 2026)

- `RobotRoguelite.uproject` zegt `"EngineAssociation": "5.9"`. De engine zoekt dat nummer op in `C:\ProgramData\Epic\UnrealEngineLauncher\LauncherInstalled.dat` (`FDesktopPlatformBase::ReadLauncherInstallationList`; een ingang met `AppName` `UE_5.9`). Op Jonas' laptop stond UE 5.9 daar niet in, al kende de launcher de installatie wel (manifest in `C:\ProgramData\Epic\EpicGamesLauncher\Data\Manifests`). De projectkiezer meldde daardoor "gemaakt met een andere versie" en bood aan te converteren.
- Converteren (ook "in place") vervangt de associatie door een GUID uit `HKCU\Software\Epic Games\Unreal Engine\Builds`. Die GUID bestaat alleen op die machine, en `Tools/build-and-test.ps1` leidt het enginepad af uit de associatie. Terugzetten: `git checkout -- RobotRoguelite.uproject`. Er worden geen assets geconverteerd.
- Opgelost met Jonas' ja: `UE_5.9` met de hand toegevoegd aan `LauncherInstalled.dat` (de oude versie staat ernaast als `.backup-2026-12-16`). De launcher kan dat bestand later opnieuw schrijven.
- `UnrealEditor.exe "<pad>\RobotRoguelite.uproject"` opent het project altijd, zonder de associatie na te kijken. Zo start Claude de editor, en zo werkt de snelkoppeling op Jonas' bureaublad.
- UE 5.9 kent ook een installatielogboek van een nieuwere launcher (`%LOCALAPPDATA%\com.epicgames.eglv2\installations.jsonl`). Dat bestaat op de laptop niet: de launcher is versie 20.3.12.
- De koppeling van `.uproject` in Verkenner is niet geregistreerd, dus "Switch Unreal Engine version" ontbreekt. `UnrealVersionSelector.exe /fileassociations` (in `Launcher\Engine\Binaries\Win64`) registreert ze; niet gedaan.
- De editor maakt bij zo'n conversie `.vsconfig` en `*.slnx` aan. Die staan nu in `.gitignore`.

## Kimodo aanzetten (16 dec 2026)

- De instellingen van Kimodo (Edit, Editor Preferences, Plugins, Kimodo) bestaan pas als de plugin `Kimodo` in het `.uproject` aan staat en de editor herstart is. `AnimGenOffline` staat er uitdrukkelijk bij; de andere afhankelijkheden zet de engine zelf aan.
- `Kimodo` trekt `PythonMLPackages` mee: bij de eerste start installeert de editor PyTorch 2.7.1 (CUDA 12.8) en de pakketten uit `Kimodo.uplugin` met pip.

## Proef met Guided Animation: wat de editor en de laptop lieten zien (16 dec 2026)

- **De toegang nakijken zonder iets te downloaden**: `kimodo.load_model()` (of de tool `Kimodo.KimodoScriptingSubsystem.LoadModel`) controleert eerst de toegang tot `meta-llama/Meta-Llama-3-8B-Instruct` met `auth_check` en downloadt pas daarna. Zonder toegang faalt de aanroep na ongeveer een minuut met een duidelijke melding, en er is niets gedownload. Het werkproces blijft daarna draaien zonder model (ongeveer 0,6 GB); `kimodo.unload_model()` stopt het.
- `kimodo.get_settings()` zegt alleen of er een token staat (`hugging_face_token_set`), niet of het toegang heeft. Scripts zien het token nooit en kunnen het niet zetten; dat is zo bedoeld.
- De Hugging Face-koppeling van Claude (account SoyPro) kan dezelfde vraag beantwoorden: een bestand van het model lezen geeft "not in the authorized list" zolang Meta de aanvraag niet aanvaard heeft. Het model `nvidia/Kimodo-SOMA-RP-v1.1` zelf is niet afgeschermd.
- **Er is geen favoriet voor de mannequin**: de enige favoriet is SOMA, het eigen personage van Kimodo. Voor ons personage geef je de mesh mee aan `add_character`. `BP_ThirdPersonCharacter` gebruikt `SKM_Quinn_Simple` op het skelet `SK_Mannequin`; daarop bouwt de plugin vanzelf retargeters (`needs_retargeting` waar, geen fout). Eindeffectoren: `hand_l`, `hand_r`, `foot_l`, `foot_r`, `pelvis`; root: `root`.
- **Een nieuw personage staat op de bewegingsbron Sequencer** en blijft dan zonder pad ter plaatse (waarschuwing `AnimGenOffline.NoPathInSequencerMode`). Voor een aanval: `set_movement_source(section, GENERATED_ANIMATION)`. `create_animation` uit `animgenoffline_agent` doet dat zelf.
- Een level sequence onder `/Temp` mag en wordt nooit bewaard. Na `add_character`, `describe_section` en `remove_character` was geen enkel pakket vuil.
- **De eerste keer laden piekt rond 14 GB werkgeheugen** (commentaar in `kimodo_generate.py`: de volle gewichten in bf16 plus het samenvoegen van de adapters), daarna ongeveer 6 GB. Het bewegingsmodel vraagt 1,2 GB videogeheugen. De gids van de plugin mat alleen op een NVIDIA L4 met 23 GB; op 4 GB is het nog niet gedraaid.
- **De laptop met alles open**: 15,3 GB werkgeheugen waarvan 1 GB vrij, 32,5 van 33,2 GB toegewezen (wisselbestand 18,4 GB, door Windows beheerd). De editor houdt 6,7 GB toegewezen en 1,7 GB videogeheugen; `nvidia-smi` telde 2,9 van 4 GB in gebruik. `Get-Counter` werkt niet op deze Windows (Nederlandse tellernamen); gebruik `Get-CimInstance Win32_PerfRawData_PerfOS_Memory`.
- **Bouwen kan niet terwijl de editor van Jonas open staat** met het project: de modules zijn geladen. Een editor die hij zelf opende, sluit Claude niet.
- Aanroepen van unreal-mcp komen in deze sessie terug als achtergrondtaak met een melding. Wacht op de melding voor de volgende aanroep (één schrijver in de editor).

## Kimodo op de laptop: de eerste generatie (16 dec 2026)

- **Het draait.** Model op de GPU (1,18 GB videogeheugen, samen met de editor 3,7 van 4 GB), tekstencoder in 4 bit op de CPU. Een wandeling van 3 s op lage kwaliteit kostte 38 s, met een nieuwe zin.
- **De eerste keer laden is veel zwaarder dan de plugin zegt**: het werkproces piekte op 24,7 GB toegewezen geheugen (de plugin noemt 14). Windows vergrootte het wisselbestand zelf van 15,6 naar ruim 32 GB. Zonder een wisselbestand dat mag groeien was dit mislukt. Het duurde twaalf minuten en de laptop was al die tijd traag.
- **Daarna is het licht**: laden uit de cache (4,99 GB onder `Intermediate/AnimGenOffline/KimodoTextEncoderCache`) kost 27 s en het werkproces houdt 9,9 GB toegewezen. Het werkproces van de eerste keer laden houdt zijn 23 GB vast: stop het met `UnloadModel` en laad opnieuw.
- **De download** (16,3 GB op schijf) ging aan 11 MB/s in 23 minuten. `hf-xet` houdt een bestand in het geheugen tot het af is: het werkproces hield tot 7 GB toegewezen en de cache op schijf groeide met sprongen.
- **Root motion blijft behouden in de export**: de root van de Anim Sequence beweegt langs +Y, zoals de template, en `enable_root_motion` staat aan. Het personage stond op de bewegingsbron `GeneratedAnimation`.
- `export_animation` naar een pad onder `/Temp` werkt; het asset blijft onbewaard in het geheugen.
- **De editor weegt zwaarder dan Windows toont**: na het sluiten zakte het toegewezen geheugen met 16 GB, terwijl het proces 6 tot 7 GB aangaf.
- Achtergrondmeting: `Get-CimInstance Win32_PerfRawData_PerfOS_Memory` voor het toegewezen geheugen, `nvidia-smi` voor het videogeheugen, elke 20 s naar een csv. Het script stond in de scratchmap van de sessie en is niet bewaard.

## Kimodo op de desktop: de promptstudie (17 dec 2026)

- **De desktop**: RTX 3090 (24 GB), 16 GB werkgeheugen. Het model staat er sinds 17 dec 2026 in de Hugging Face-cache (17 GB). De download (1,1 GB model, 17,5 GB tekstencoder) duurde ongeveer 40 minuten; de waarschuwing dat de cache geen symlinks kan maken is onschuldig.
- **Met de tekstencoder op de CPU (de standaard) crashte het eerste laden**: "Worker process exited unexpectedly", met 1 tot 3 GB werkgeheugen vrij. De editor stond daarna ook niet meer open.
- **Met `TextEncoderPlacement` op `Gpu` werkt het**: het eerste laden (inclusief het verkleinen naar NF4) duurde 3,6 minuten en er bleef ongeveer 7 GB werkgeheugen vrij. Een generatie op `LowCfg` duurde 0,8 tot 3 seconden, ook met een nieuwe zin: 63 generaties in ongeveer twee minuten.
- **De instelling is van Jonas**: een sessie die ze omzet, wordt op de desktop tegengehouden tot Jonas het daar toestaat. Na de proef terugzetten op `Cpu`.
- **Unreal MCP zonder de tools van de repo**: `execute_python` in de toolset `editor_toolset.toolsets.python_scripting.PythonScriptingTools` wil `{"script": {"content": "<code>"}}`. Een gewone string geeft "Unable to import JSON string into CodeBlock property script". Het resultaat komt terug als `{"returnValue": "<waarde van de laatste uitdrukking>"}`.
- Vlak na de start van de editor antwoordt elke aanroep een paar minuten met "the Unreal Editor is running a slow task". Wachten en opnieuw proberen.
- `unreal.SystemLibrary.quit_editor()` via MCP geeft "Canceled" terug, omdat de editor sluit voor het antwoord er is. De editor was na 45 seconden dicht, zonder vraag om te bewaren (alles stond onder `/Temp`).

## Kimodo: een aanval genereren (16 dec 2026)

- **Een zin geeft een stoot ter plaatse.** "Steps forward", "lunges forward" en "walks forward" brachten het personage niet of slap vooruit. Een beschrijving kent geen afstanden.
- **Sleutels kosten beweging.** Target transforms op de root plus een eindeffector op de hand haalden alle cijfers, maar de hand ging nog 178 cm/s (zonder sleutels 300 tot 450 cm/s). De root van Kimodo is de grondprojectie van het bekken en wiebelt een paar tiende millimeter per frame: zonder houdsleutels en `RootMargin` 0 valt hij nooit stil binnen de 0,1 cm van `find_root_motion_end`, en dan loopt het warp-venster tot het einde van de clip.
- **Wat werkte**: de stoot zonder sleutels genereren en de root-track in de export vervangen door een eigen curve (`animation.controller.set_bone_track_keys("root", ...)` van `AnimSequencerController`). Alleen de root verandert; de andere botten staan relatief tot hun ouder.
- **Zoekkwaliteit**: de preset Low heeft geen guidance en negeert sleutels grotendeels (16 cm ernaast). Twintig stappen met guidance en nabewerking (`QualityMode` Override) is een betere zoekstand: 3 tot 5 s per generatie met een zin uit de cache.
- `get_anim_description` geeft JSON terug, geen tekst.
- De asset registry kent de afhankelijkheden van een pas bewaard pakket pas na `scan_files_synchronous`.
- Een nieuwe effectorsleutel bewaart de A-pose van de mesh in de oorsprong; `aim_target_pose_bones` plus een verschuiving buiten armlengte wordt geweigerd.
- **Videogeheugen**: met het model geladen en een viewport open meldde de editor "Video memory has been exhausted". Eén generatie liep vijf minuten met 1,2 GB werkgeheugen vrij. Laad het model uit voor Play in Editor.

## Audit van 16 dec 2026: wat de docs niet zeiden

- **Een plugin in `enabledPlugins` is nog niet geïnstalleerd.** `claude plugin list --json` in de projectmap toont per plugin de scope en het project. Voor deze map stond alleen claude-mem geïnstalleerd; de rest kwam van Jonas' account (scope `synced`) of ontbrak.
- **De FabToolset vraagt een aanmelding.** De editor start buiten de launcher (snelkoppeling of `UnrealEditor.exe`) en krijgt geen Epic-aanmelding mee: `LogFab: Error: Login failed - error code: EOS_InvalidAuth`. `fab_sign_in` opent de browser; de aanmelding blijft daarna bewaard.
- **Geladen in de editor is niet hetzelfde als aan in het spel.** `AllToolsets` (alleen editor) trekt GameplayAbilities en CommonUI mee. `ListEnabledPlugins` toont ze, een gebouwd spel heeft ze niet.
- **Een docs-wijziging op een branch beschrijft `main` niet.** De 5.9-notes en de hulpmiddelen zeggen dat Kimodo aan staat; op `main` klopt dat pas na het mergen van PR 13 of PR 14. Kijk met `git show origin/main:RobotRoguelite.uproject`.
- **Het vaultpad** is `C:\Users\jonas\Obsidian Vault\Obsidian Vault\Game\`.
- Playwright MCP weigert `file:`-adressen en laat een map `.playwright-mcp` achter in de projectmap; ruim die op.
- `npx claude-mem status` toont de worker, zijn poort (37714, niet 37777) en of de afhankelijkheden compleet zijn.
- **Neem een melding van een tool niet over als oorzaak.** claude-mem zei "uvx unavailable"; `uvx` stond gewoon in `~/.local/bin`. De echte fout stond in `npx claude-mem doctor` en in `~/.claude-mem/logs`: de Python 3.13 van uv staat in `%APPDATA%\uv\python`, en die map bestaat alleen in de afgeschermde weergave van de Claude-app.
- **`AppData` ziet er voor de app anders uit dan voor een gewone terminal.** Wat de app in `%APPDATA%` of `%LOCALAPPDATA%` aanmaakt, ziet alleen de app. Installeer hulpprogramma's vanuit een gewone terminal en zet hun mappen buiten `AppData` (bijvoorbeeld `UV_TOOL_DIR` in `~/.local/share`).
- `claude plugin install <plugin>@<marketplace> --scope project` installeert een plugin uit `enabledPlugins` voor deze map; hij laadt vanaf de volgende sessie.
- **clang-format met `ColumnLimit: 0` en Allman breekt korte lambda's.** `[Combat] { return ...; }` wordt `[Combat]` en op de volgende regel `{ return ...; }`. Er is geen instelling die korte lambda's op één regel houdt en lange in Allman zet. Gekozen: `BeforeLambdaBody: false`. Probeer een wijziging aan `.clang-format` eerst op een kopie van `Source/` en tel de gewijzigde regels; een formatteerder die de code slechter maakt, is erger dan geen.
- Een formatteercommit bewijs je met de inhoud zonder witruimte: `git show HEAD:<bestand> | tr -d ' \t\r\n' | sha256sum` tegen hetzelfde op het nieuwe bestand.

## Fase 3: assets bakken zonder editorvenster (desktop, 17 dec 2026)

- **Python zonder venster werkt**: `UnrealEditor-Cmd.exe <project> -run=pythonscript -script=<pad> -unattended -nullrhi -nosplash -nosound`. Assets laden, een Anim Sequence schrijven, montages en de moveset bewaren, het level openen (`LevelEditorSubsystem.load_level`) en actors plaatsen en bewaren lukken allemaal. `unreal.log` komt alleen in `Saved/Logs/RobotRoguelite.log`; laat een script zijn resultaat naar een bestand schrijven. De editor start zo in 1 tot 8 minuten.
- **Wat niet werkt zonder venster**: een line trace in de editorwereld raakt niets (geen botsingen geladen). `fase3_assets.py` kijkt daarom naar de omhullende dozen van de static meshes. AnimGraphs aanpassen vraagt nog altijd Unreal MCP.
- **Bone tracks schrijven uit Python**: `animation.get_editor_property("controller")` met `open_bracket`, `set_frame_rate`, `set_number_of_frames`, `set_bone_track_keys` per bot en `close_bracket`. `notify_populated` bestaat niet in Python en is niet nodig. Het aantal frames moet een geheel aantal frames op 30 fps geven; 81 frames op 60 fps gaf een ensure (`Incompatible resampling frame rate`).
- **IK-botten in de template**: `MM_Dash` laat `ik_foot_*` en `ik_hand_*` de voeten en handen volgen; in `MM_Attack_01` staan ze stil in de referentiehouding. Een menging van die twee klopt met geen van beide: `opener_aanval.py` rekent ze opnieuw uit.
- **Waarom de eerste slag van ver niet "connect"**: in `MM_Attack_01` reikt de vuist het verst op 0,40 s, als de root nog maar 32 van zijn 150 cm heeft afgelegd; daarna stapt het personage nog 118 cm door. Van ver is het lichaam op 0,40 s dus nog onderweg. De openingsaanval legt alle afstand af voor de hoek.
- **`Lvl_ThirdPerson` is niet vlak bij de start**: de PlayerStart staat op een vloer van 210, een deel van de vloer ervoor ligt op 200. `fase3_assets.py` zet elke pop op haar eigen vloer.
- **Een sessie die niet in de repo start** (werkmap elders) laadt de subagents, de hooks en unreal-mcp van de repo niet. De builder en de reviewer draaiden als gewone agents die `.claude/agents/*.md` zelf lazen, en clang-format met de hand.
- **Les: formatteer nooit "alles uit `git diff`"**. De builder haalde clang-format over elk gewijzigd bestand en verminkte zo twee Python-scripts van de hoofdsessie die nog niet gecommit waren. Beperk het tot `Source/**/*.h` en `*.cpp`, en commit eigen werk voor een builder in dezelfde werkboom start.

## Fase 4: wat de laptop en de editor lieten zien (22 en 23 dec 2026)

- **De laptop valt in slaap tijdens een lange bouwronde.** Een builder die een uur werkt terwijl niemand de laptop aanraakt, valt stil met de laptop (22 dec, ruim drie uur). Roep bij de start van een lange taak `mcp__ccd_host__request_keep_awake` aan met `until: session_idle`. Een dichte klep legt hem wel nog te slapen.
- **Een sessie op de laptop kreeg haar eigen pushbranch.** De cloudthread schreef de spec op `claude/project-thread-syb6p4`; de sessie op de laptop mocht alleen naar `claude/project-thread-xk9rhf` pushen. Ze maakte die aan vanaf de specbranch en verwittigde de cloudthread.
- **`git commit` op de laptop heeft geen identiteit.** `user.name` en `user.email` staan niet in de git-config. De commits van Claude gaan met `git -c user.name="Claude" -c user.email="noreply@anthropic.com" commit`, zoals de eerdere.
- **`Lvl_ThirdPerson` is niet vlak.** De vloer is 4000 x 4000 cm met muren op 1800 cm van het midden. De PlayerStart staat op een verhoog van 2 m in het midden (cilinder met bovenkant op 210), met een helling aan elke kant (rond 700 cm van het midden). Wie zonder navmesh in rechte lijn loopt, komt alleen via de lijn van een helling boven.
- **UE 5.9 heeft een widget-API voor scripts**: `unreal.get_editor_subsystem(unreal.WidgetBlueprintEditorSubsystem)` met `create_widget_blueprint(map, naam, ouderklasse)`, `create_and_add_widget(blueprint, klasse, naam, ouder, index)` en `get_widgets(blueprint)` (`Engine/Source/Editor/UMGEditor/Public/WidgetBlueprintEditorSubsystem.h`, functies met `PythonCallable`). `WidgetBlueprintFactory` zelf heeft in Python geen `root_widget_class`.
- **De mannequin kleurt met `Paint Tint`**: een vectorparameter van `M_Mannequin`. `MI_Manny_02_New` is een kind van `MI_Manny_01_New`.
- **`AM_HitReact_Back` wordt vuil bij het laden**, zonder dat iets het wijzigt. Dat is het pakket waarop de editor in fase 2 drie keer vastliep bij het bewaren. Een script dat het laadt en niet bewaart, meldt het als "nog vuil na de run".
- **Unity-builds**: Unreal Build Tool voegt de bestanden van een module samen vanaf 32, de `.gen.cpp` meegerekend. Nog niet gecommitte bestanden vallen erbuiten tot na de commit. Controleren kan met `Build.bat ... -DisableAdaptiveUnity`.
- **Een verkenningsscript spaart editorrondes.** Eén run zonder venster die alles leest wat een assetscript moet weten (toetsen, materialen, het level, wat Python van een nieuwe klasse ziet) en naar een JSON-bestand schrijft, kost drie minuten en voorkomt een mislukte run van het echte script.
- **Play in Editor vanuit een script, met schermafdrukken.** `UnrealEditor.exe <project> -ExecutePythonScript=<script> -unattended -nosplash -nosound` start de volledige editor en draait het script als hij klaar is. De editor sluit zodra het script terugkeert, tenzij het `unreal.EditorPythonScripting.set_keep_python_script_alive(True)` zet; met `False` sluit hij daarna zelf. Verder werken gaat met `unreal.register_slate_post_tick_callback`. PIE starten: `LevelEditorSubsystem.editor_request_begin_play()` (altijd in de viewport van de editor); de spelwereld: `UnrealEditorSubsystem.get_game_world()`. Een schermafdruk met UMG erop: het consolecommando `Shot showui`, dat het hele editorvenster vastlegt in `Saved/Screenshots/WindowsEditor`. Met `-unattended` houdt de editor zich niet in als zijn venster niet vooraan staat. Voorbeeld: `Tools/EditorScripts/fase4_kijken.py` (55 s per run op de laptop).
- **De editor zit op de laptop boven zijn videogeheugen** tijdens Play in Editor: 3,5 tot 4,3 GB in gebruik tegen een budget van 3,3 GB, met de melding "Video memory has been exhausted" in de viewport (23 dec 2026). Het spelen liep wel op 47 tot 54 beelden per seconde.
