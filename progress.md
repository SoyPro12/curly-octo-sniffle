# Voortgang

## 15 dec 2026 – roadmapfase 1 (Basis)

- Unreal Engine 5.9 stond op de laptop, een C++-compiler niet. Met Jonas' akkoord Visual Studio Build Tools 2022 geïnstalleerd (C++-toolset, Windows 11 SDK, .NET Framework 4.8 SDK).
- Project `RobotRoguelite` opgezet in de repo-root op basis van de Third Person-template (alleen de basis, zonder de drie varianten).
- C++ geschreven: `RRCombatTargeting`, `URRCombatComponent`, `IRRCombatTarget`, `ARRTrainingDummy`, `ARRPlayerCharacter`, `ARRGameMode`, `ARRPlayerController`, en de testmodule `RobotRogueliteTests`.
- Eerste build van `RobotRogueliteEditor` geslaagd. Eerste testrun: de rekentests groen, de aanvalstests rood omdat de montage nog niet bestond.
- Assets gemaakt met `Tools/EditorScripts/fase1_assets.py`: `IA_Attack` met mappings, `AM_Attack_01` met warp-venster, `BP_TrainingDummy`, defaults op `BP_ThirdPersonCharacter`, een pop in `Lvl_ThirdPerson`.
- Eerste speeltest: de aanval warpte, maar stopte zo'n 60 cm te vroeg. Oorzaak: de montage begon uit te faden voor het warp-venster voorbij was. Opgelost door de montage later en korter te laten uitfaden; de test bewaakt het.
- `Tools/build-and-test.ps1` toegevoegd. Build geslaagd, 4 van 4 Automation Tests groen.
- Speeltest in Play in Editor: het personage draait naar de pop en eindigt op 90,0 cm ervan. Video en schermafbeelding staan in `Saved/Fase1/` (niet in git).
- Twee reviews (`ue-cpp-reviewer` en een algemene code review): geen kritieke bevindingen. Verwerkt: de aanval is voorbij zodra de montage begint uit te faden en kan niet meer blijven hangen, oude meldingen van een vorige aanval tellen niet, `CanBeTargetedBy` op de interface, een grens op het hoogteverschil, geen aanval in de lucht en geen sprong tijdens een aanval, `EditDefaultsOnly` op de asset-referenties, drie extra tests, een veiliger asset-script en een robuuster testscript. De Android-plugin staat uit, zodat de editor geen token meer in `DefaultEngine.ini` schrijft.
- Eindstand: build geslaagd, 7 van 7 Automation Tests groen, speeltest opnieuw gedaan met de definitieve code.

### Bewust niet in fase 1

- Het warp-punt volgt een bewegend doelwit nog niet (fase 4).
- Geen zichtlijncheck bij de doelkeuze (fase 3).
- De belichting staat nog op Lumen; baked lighting volgt bij de eerste arena (fase 6).
- `claude-code-setup` (de automation-recommender) is nog niet opnieuw gedraaid nu er C++ in de repo staat.

## 15 dec 2026 – hulpmiddelenoverzicht (UE 5.9)

- Jonas' overzicht "Hulpmiddelen voor de robot-roguelite (UE 5.9)" nagekeken tegen Epic's aankondiging, de GitHub-pagina van Epic's plugin en de GASP-blog. Resultaat in `docs/hulpmiddelen.md`.
- Epic's plugin `unreal-engine-skills-for-claude-code@claude-plugins-official` in `enabledPlugins` gezet, zoals de README voor teams voorschrijft.
- Nieuwe hooks: `.claude/hooks/test-gate.mjs` (Stop) en `.claude/hooks/test-check.mjs` (PostToolUse), met negen gesimuleerde gevallen getest.
- Roadmap in `docs/projectomschrijving.md` uitgebreid met een tabel "Hulpmiddelen per fase"; CLAUDE.md bijgewerkt.
- Vault: nieuwe notitie `Techniek/Hulpmiddelen`, een regel per fase, hub, Unreal-tooling, Logboek en Beslissingen. Lint: 0 problemen.
- Niet gedaan: niets gekocht of gedownload, geen community-MCP of extra skills.

## 15 dec 2026 – patronen uit Tom Looman's Action Roguelike

- Repo gelezen (commit `42a9f05`). De README staat hergebruik van code en content toe voor een eigen Unreal-game; alleen de Paragon-assets zijn beperkt. Daarmee is de eerdere regel "lezen, niet kopiëren" in `docs/hulpmiddelen.md` rechtgezet.
- Eerst de tests, daarna de code: `URRHealthComponent` (levenspunten met meldingen), `RRHitReaction::ClassifyHitDirection` (kant van de slag) en levenspunten op `ARRTrainingDummy`, die als uitgeschakelde pop geen doelwit meer is.
- Twee reviews (`ue-cpp-reviewer` en een algemene code review), geen kritieke bevindingen. Verwerkt: meldingen als dynamic delegates (bindbaar vanuit Blueprint), `SetMaxHealth` bruikbaar vanuit Blueprint en met melding, de nederlaag precies één keer bij geneste aanpassingen, NaN-bescherming, de rechterkant afgeleid uit de kijkrichting, `GetHealthComponent` op de pop en extra randtests.
- Build geslaagd, 13 van 13 Automation Tests groen. Headless gecontroleerd dat `BP_TrainingDummy` en de pop in `Lvl_ThirdPerson` het component krijgen (100 levenspunten).
- Overzicht van wat over is en wat per fase volgt: `docs/referenties/action-roguelike.md`.

## 15 dec 2026 – UE 5.9-plugins aangezet

- Jonas: experimentele en AI-functies van 5.9 tellen mee, en hij wil UAF gebruiken. Pluginnamen opgezocht in `Engine\Plugins` van de UE 5.9-installatie.
- In `RobotRoguelite.uproject` aangezet: UAF, UAFAnimGraph, UAFAnimNode, UAFLayering, UAFWarping, UAFChooser, UAFPoseSearch, UAFStateTree en Mutable; DebugDraw en Doodle alleen voor de editor. PerfToolset en MutableAgentSkills stonden al aan via AllToolsets, FabToolset via de Fab-plugin.
- Build geslaagd, 13 van 13 Automation Tests groen; de testrun laadt alle nieuwe plugins. De twee meldingen "Condition failed" bij het opstarten stonden er ook al zonder deze plugins.
- Lijst en keuzes in `docs/referenties/ue-5-9-release-notes.md` ("Aangezet in het project"). Vault bijgewerkt (Logboek, Beslissingen, UE 5.9, Hulpmiddelen, hub), lint 0 problemen.
- Open: de editor herstarten zodat hij de plugins laadt; Insights MCP (`UnrealInsightsMCP.exe`) in `.mcp.json` bij fase 6; de UAF-proef met `AM_Attack_01`.
## 15 dec 2026 – UAF-proef met AM_Attack_01

- UAF-bron in de engine gelezen (montages, warping, component, Python-API). Bevinding: montages lopen op een UAF-personage nog over een kale `UAnimInstance`, dus `URRCombatComponent` hoeft niet te veranderen.
- Assets in `/Game/UAFProef` gemaakt met `Tools/EditorScripts/uaf_proef_assets.py`: Shared Variables, anim tree (blend space en montageslot), UAF-systeem en `BP_UAFProefCharacter`.
- Nieuwe module `RobotRogueliteUAFProef`: component dat de loopsnelheid aan UAF doorgeeft, en de meetcommando's `RR.UAFProef.Benchmark` en `RR.UAFProef.Arena`. De gamemodule is niet gewijzigd.
- De zes combat-tests zijn functies geworden die de klasse van het personage meekrijgen en draaien op beide personages. Vier nieuwe tests voor de proef. Build geslaagd, 23 van 23 groen.
- In Play in Editor nagekeken: het UAF-personage valt de pop in het level aan en warpt ernaartoe.
- Gemeten met `Tools/uaf-proef-benchmark.ps1` (50 personages, drie varianten): UAF is ongeveer even duur als een Animation Blueprint die hetzelfde doet (`ABP_UAFProefVergelijk`), en ruim twee keer zo duur voor personages buiten beeld. Met beeld geen verschil in framerate (GPU-grens). De eerste meting vergeleek alleen met `ABP_Unarmed` en toonde daardoor een winst die van de weggelaten voet-IK kwam.
- Twee reviews (`ue-cpp-reviewer` en een algemene code review), geen kritieke bevindingen. Verwerkt: de variabele wordt één keer opgezocht en het component tikt na de beweging en voor het UAF-systeem, de meetcommando's zitten niet in Shipping en sluiten ook na een fout af, het meetscript controleert zijn resultaten, de proefpersonages zijn kind-Blueprints, de houding wordt ook met een even kleine Animation Blueprint vergeleken (0,00 cm verschil), en het assetscript slikt geen fouten meer in.
- Advies in `docs/specs/uaf-proef.md`: niet overstappen in fase 2 of 3, proefpersonage en tests laten meelopen, tweede proef bij fase 7.
- Opgeleverd als PR 10 (`claude/project-thread-2rlpd0`). Vault bijgewerkt: nieuwe notities `Techniek/UAF-proef` en `Open vragen/UAF of Animation Blueprint`, plus Logboek, hub, UE 5.9, Hulpmiddelen, Animatie en fase 7. Lint: 0 problemen.
- Jonas heeft beslist (15 dec 2026): nu nog niet overstappen op UAF, later wel. Het moment ligt nog niet vast. Vastgelegd in de spec, de projectomschrijving, de UE 5.9-notes, de hulpmiddelen, `CLAUDE.md` en de vault.

## 15 dec 2026 – fase 2, Combo

- Gelezen: projectomschrijving, werkwijze, Fab-catalogus, UE 5.9-notes, de combat-code, de tests en de vault. In het geheugen stond nog geen werk aan fase 2.
- In de engine-bron nagekeken voor de spec: `ACharacter::Landed` komt voor de bewegingsmodus op lopen staat, een `ACharacter`-mesh staat op `AlwaysTickPose`, een notify kent zijn montage-instantie (`FAnimNotifyMontageInstanceContext`), en `UE_VLOG_WORLDTEXT` bestaat.
- Spec geschreven: `docs/specs/fase-2-combo.md`, vier taken (twee keer C++, de assets, en tests op de echte assets met het opruimen van `AttackMontage`).
- Fab: geen pack toegevoegd. De drie slagen en de reacties komen uit de template; Flexible Combat System staat als open vraag voor Jonas in de spec.
- Taak 1 (moveset, combo, input buffer) is gebouwd door `ue-cpp-builder`: build geslaagd, 44 van 44 tests groen volgens zijn rapport (24 bestaande, 20 nieuwe). De C++ staat ongecommit in de werkmap, in afwachting van de review.
- Review van taak 1 door `ue-qa-reviewer` gestart. De hoofdsessie las de diff: geen bezwaren. Punt voor later: een onderbroken aanval laat de combo nu nog 0,4 s doorlopen; fase 4 beslist of een treffer de combo breekt.
- Jonas over animaties (15 dec 2026): packs en template-animaties mogen, en daarnaast maken we zelf animaties met Guided Animation (Kimodo), Markerless Motion Capture, later QuickMagic, en Cascadeur. Hij gaf zijn ja voor een proef met Kimodo na fase 2 (plugins aanzetten, ruim 16 GB downloaden); het Hugging Face-token zet hij zelf. Vastgelegd in de docs, de vault en het geheugen.
- **Hervatten na een onderbreking:** kijk of het rapport van de reviewer er is. Zo niet: draai `Tools/build-and-test.ps1` (verwacht 44 groen) en start `ue-qa-reviewer` opnieuw voor taak 1 (ongecommitte wijzigingen in `Source/` tegen HEAD). Na akkoord: commit taak 1, dan taak 2 uit de spec naar `ue-cpp-builder`.
- Review taak 1: "Akkoord na kleine punten" (eigen run van de reviewer: 44 van 44). De punten gingen met een vervolgbericht terug naar dezelfde builder: drie tests aangescherpt (hij toonde met tijdelijke mutaties dat ze nu falen zonder de logica), het combovenster werkt ook als Branching Point, en de tests lezen hun montage uit de moveset. Eigen run van de hoofdsessie daarna: 44 van 44 groen. Taak 1 gecommit.
- Rechtgezet in de spec na de review: een onderbroken montage vuurt in 5.9 geen notifies meer af (alleen nog het einde van een open venster), en de melding dat de vorige montage uitfaadt komt alleen binnen `Montage_Play` buiten de animatie-update.
- **Hervatten na een onderbreking:** taak 2 uit de spec (hitdetectie en de pop) loopt bij `ue-cpp-builder` of moet opnieuw gestart worden; kijk naar `git status --short Source`.
- Taak 2 (hitdetectie en de pop) gebouwd door `ue-cpp-builder`: 57 van 57 groen. Review: "Akkoord na kleine punten", geen fout in de code, wel vier stukken gedrag zonder test die bijt (de sweep tussen twee updates, het gewone sluiten van een raakvenster, montages op de pop, het afbreken van een sweep). Terug naar dezelfde builder; hij toonde met acht mutaties dat de nieuwe tests falen zonder de logica. Eigen run van de hoofdsessie: 64 van 64 groen. Taak 2 gecommit.
- Meting voor taak 3: in `AM_Attack_01` komt de vuist (`hand_r`) pas rond 0,8 s bij de pop; de standaardstraal van 20 cm is krap. In de spec gezet.
- **Hervatten na een onderbreking:** taak 3 (assets in de editor) vraagt een open editor met RobotRoguelite. Start hem zonder `-log`, wacht op poort 8000, en start dan één `ue-blueprint-builder`.

## 16 dec 2026 – fase 2, taak 3 (assets)

- `ue-blueprint-builder` maakte zijn eerste echte assets: `AM_Attack_02` en `_03`, raak- en combovensters in de drie aanvalsmontages, `DA_Moveset_Unarmed`, `ABP_TrainingDummy`, twee reactie- en vier nederlaagmontages, en `BP_TrainingDummy` en `BP_ThirdPersonCharacter` bijgewerkt. Script: `Tools/EditorScripts/fase2_assets.py`.
- De editor liep drie keer vast bij het bewaren van `AM_HitReact_Back`. De hoofdsessie stopte en herstartte hem telkens (ze had hem zelf gestart). Omweg: het script vergelijkt eerst en bewaart alleen wat verschilt. Oorzaak onbekend, zie `findings.md`.
- In Play in Editor gezien door de builder en nog eens door de reviewer: drie tikken geven drie slagen die elk raken (100, 90, 80, 60), een te vroege druk geeft toch de volgende slag, de pop reageert, zakt in en staat na 3 s weer recht op haar plek.
- De voet-IK van `ABP_Unarmed` hield de trap van slag 3 tegen. Opgelost met data: een curve `DisableFootIK` in de aanvalsmontages en de alpha van de Control Rig-node uit die curve. Voor en na naast elkaar gelegd met de DSL: alleen die node verschilt. Lopen, rennen, springen, vallen en landen nagekeken in Play in Editor.
- Review: "Akkoord na kleine punten", alle cijfers van de builder kloppen met de assets. Punten verwerkt: `ABP_Unarmed` bewezen ongewijzigd buiten de voet-IK, raakvenster van slag 1 naar straal 30 met een marge in de meting, het script robuuster, `fase1_assets.py` herhaalbaar.
- Eigen headless run van de hoofdsessie op de definitieve assets: 64 van 64 groen. Taak 3 gecommit.
- Bekende grenzen, in de spec: de pop zakt in maar ligt niet, de reacties hebben een geweerhouding, slag 1 raakt van ver pas laat.
- **Hervatten na een onderbreking:** taak 4 (tests op de echte assets, `AttackMontage` weg) bij `ue-cpp-builder`; de editor moet dicht zijn.

## 16 dec 2026 – fase 2, taak 4 en afronding

- Taak 4 door `ue-cpp-builder`: `AttackMontage` en de terugval uit de C++, vijf scenario's op de echte assets op beide personages, en `PoseMatchesAnimBlueprint` uitgebreid (tijdens een aanval 0,00 cm verschil in bekken en voet, in rust staat het bekken met `ABP_Unarmed` 3 cm lager).
- De hoofdsessie las de 18,0 en 23,7 cm uit de tests van slag 3 als krappe marges. Dat was fout: het is de afstand in de frame van de eerste treffer, en die ligt altijd net onder de straal. De Blueprint-builder mat na (de voet komt 22 cm binnen de capsule) en veranderde geen straal. Het assetscript eist nu wel 8 cm marge.
- Review van taak 4 en van de fase als geheel: "Akkoord na kleine punten", niets kritieks. Zeven kleine punten verwerkt door dezelfde builder: tests voor een ontbrekende moveset en voor de aanvalskeuze met twee opties in één stap, een juistere logmelding, en scherpere controles.
- Eindrun van de hoofdsessie, headless: 78 van 78 groen.
- Open na fase 2: de proef met Guided Animation (Kimodo). Jonas zet het Hugging Face-token.
- Opgeleverd als PR 12 (`claude/project-thread-5ttu7x`). Vault bijgewerkt: Logboek, hub, fase 2 (status klaar), Combatlogica, Subagents, Architectuur en Animatie. Lint: 0 problemen op 56 pagina's.

## 16 dec 2026 – na fase 2: het project openen en Kimodo aanzetten

- PR 12 gemerged in `main` (`cbcece3`) op vraag van Jonas; op `main` 78 van 78 tests groen.
- De projectkiezer van de launcher meldde "gemaakt met een andere versie": UE 5.9 stond niet in `LauncherInstalled.dat`. De editor had `EngineAssociation` door een GUID vervangen; teruggezet. Met Jonas' ja UE 5.9 aan dat bestand toegevoegd, en een snelkoppeling op zijn bureaublad gemaakt. Zie `findings.md`.
- Jonas vond de Kimodo-instellingen niet: de plugin stond nog uit. `Kimodo` en `AnimGenOffline` aangezet in het `.uproject` (alleen editor). De eerste headless start installeerde de Python-pakketten (PyTorch en de rest, ongeveer 9 minuten), Kimodo laadt zonder fouten, en de tests blijven groen: 78 van 78.
- Open: Jonas herstart zijn editor, aanvaardt de licentie van Llama 3 en plakt zijn leestoken in Edit, Editor Preferences, Plugins, Kimodo. Daarna de proef: één eigen aanval genereren en in de combo zetten.

## 16 dec 2026 – proef met Guided Animation (Kimodo): start

- Nieuwe branch `claude/project-thread-e1hmwv`, vertrokken van de branch van PR 13 (nog niet gemerged).
- Jonas' editor stond open met het project. `kimodo.get_settings()`: `hugging_face_token_set` is waar, de instellingen staan op de standaard (model op de GPU, tekstencoder in 4 bit op de CPU).
- `kimodo.load_model()` faalt op de toegangscontrole: het token heeft geen toegang tot `meta-llama/Meta-Llama-3-8B-Instruct`. De Hugging Face-koppeling van de sessie (account SoyPro) zegt hetzelfde. Er is niets gedownload. Het werkproces dat daarbij startte, is weer gestopt met `kimodo.unload_model()`.
- Geheugen gemeten: 32,5 van 33,2 GB toegewezen, 1 GB werkgeheugen vrij, de editor 6,7 GB, Chrome 4,8 GB. De eerste keer laden vraagt volgens de plugin rond 14 GB.
- Zonder model nagekeken: een Kimodo-personage op `SKM_Quinn_Simple` (de mesh van `BP_ThirdPersonCharacter`) krijgt vanzelf retargeters en kan genereren. Level sequence onder `/Temp`, personage weer verwijderd, geen enkel pakket vuil.
- Spec geschreven: `docs/specs/kimodo-proef.md`. De tweede slag wordt vervangen; de animatie komt in git, de generator niet.
- Aan Jonas gemeld wat hij moet doen: toegang aanvragen op de pagina van het model, en voor de eerste keer laden Chrome, de launcher en Steam sluiten.
- Jonas gaf zijn ja om de editor te sluiten voor de build (12:39). Netjes gesloten; er stond niets onbewaard.

## 16 dec 2026 – Kimodo-proef, taak 1 en de toegang

- Taak 1 door `ue-cpp-builder`: `RealEveryStrikeReachesFarTarget` speelt de echte moveset als één combo op poppen vlak binnen `MaxWarpDistance`. `RealFirstStrikeHitsNearMaxWarpDistance` ging erin op. Review: "Akkoord", 78 van 78 groen bij builder en reviewer. Gecommit als `d933804`.
- De reviewer vond in de engine-bron dat Skew Warp het personage zelf naar het doelwit schuift als de root-translatie in het venster bijna nul is. Een animatie die ter plaatse blijft met root motion aan, slaagt dus in de nieuwe test. Vervolgronde bij dezelfde builder: `RealMovesetIsComplete` eist nu root motion aan, minstens één capsulestraal eigen afstand in het warp-venster, en een combovenster dat niet voor het warp-einde opent. Eigen run van de hoofdsessie: 78 van 78 groen.
- Toegang: om 12:47 stond de aanvraag op "awaiting review", om 12:52 kon het account SoyPro het model lezen.
- Jonas sloot Chrome, de launcher en Steam. Na het sluiten van de editor: 16,2 van 27,3 GB toegewezen, 6,6 GB vrij.

## 16 dec 2026 – Kimodo-proef, taak 2: de eerste generatie

- Editor zelf gestart (13:14). `LoadModel` slaagde op de toegangscontrole; download 13:15 tot 13:38.
- Eerste keer laden 13:38 tot 13:50: piek van 24,7 GB in het werkproces, het wisselbestand groeide naar ruim 32 GB. Cache van 4,99 GB bewaard.
- Werkproces gestopt en opnieuw geladen uit de cache: 27 s, 9,9 GB, model op de GPU, `settings_match` waar.
- Eerste generatie: "A person walks forward." op `SKM_Quinn_Simple`, 3 s, lage kwaliteit, 38 s. 311 cm vooruit. Export naar `/Temp`: de root beweegt mee, root motion aan.
- Antwoord op vraag 1 en 2 van de proef: het draait op de laptop, en de export houdt root motion. Metingen in de spec en in `findings.md`.

## 16 dec 2026 – Kimodo-proef, taak 3 tot 5: de stoot in de combo

- Taak 3 door `ue-blueprint-builder`, twee rondes en achttien generaties. Route A (sleutels op root en hand) haalde de cijfers maar oogde als reiken. Route B (de stoot ter plaatse genereren, de root-track in de export vervangen door een curve van 90 cm) gaf een echte stoot: hand 440 cm/s, reik 83 cm. `AS_Attack_Kimodo_01` bewaard, gecommit als `4a32ce8`.
- Taak 4 door dezelfde builder: `AM_Attack_Kimodo_01` als stap 1 van `DA_Moveset_Unarmed`, `SECOND_STRIKE` in `fase2_assets.py`, drie nieuwe stopregels in het script. In Play in Editor raakt de slag; van ver glijdt het personage. Opname in `docs/specs/kimodo-proef-combo.mp4`.
- Review van taak 3 en 4: "Akkoord na kleine punten", 78 van 78 groen, ook met de plugins uit. Belangrijkste punt: de spec zei meer dan de tests tonen over "ter plaatse blijven"; herschreven. Kleine punten verwerkt door de hoofdsessie (commentaren, een docstring, één testregel). Niet gedaan en in de spec genoteerd: het raakvenster laten sluiten op 0,55 s, en de capsulestraal in `kimodo_aanval.py` uit de Blueprint lezen.
- Eindrun van de hoofdsessie, headless: 78 van 78 groen.
- Editor gesloten (de hoofdsessie had hem zelf gestart). De modellen staan in `%USERPROFILE%\.cache\huggingface` (16 GB), de cache van de tekstencoder in `Intermediate/` (5 GB).
- Jonas bekeek de opname (15:32): de stoot blijft voorlopig in de combo. Zijn bevinding: de eerste slag van ver raakt de vijand niet zichtbaar; hij stelt een openingsaanval voor lange afstand voor (superman punch, springende trap) of eerst een beweging naar de vijand toe. Genoteerd in de spec, de projectomschrijving en de vault; er wordt nu niet aan gewerkt.
- [PR 14](https://github.com/SoyPro12/curly-octo-sniffle/pull/14) geopend voor `claude/project-thread-e1hmwv`, op vraag van de coördinator na Jonas' beslissing. Vault bijgewerkt: Beslissingen, Logboek, hub, de notitie Kimodo-proef, en de open vraag Openingsaanval van ver. PR 13 staat nog open; deze branch bevat zijn commit.

## 16 dec 2026 – Audit van plugins, tooling en werkwijze

- Op vraag van Jonas, nadat eerder was aangenomen dat de Kimodo-plugin aanstond. Alles op de laptop zelf nagekeken; verslag in [`docs/audit-2026-12-16.md`](docs/audit-2026-12-16.md). Branch `claude/project-thread-9ugedb`, vertrokken van `claude/project-thread-e1hmwv`.
- Unreal: alle zeventien genoemde plugins laden (uproject, engine, log, en live `ListEnabledPlugins`). De FabToolset is geladen maar werkt niet: de editor is niet aangemeld bij Fab. `main` heeft Kimodo en AnimGenOffline pas na PR 13 of PR 14.
- Claude: `obsidian`, `claude-obsidian` en `skill-creator` staan in `.claude/settings.json` maar zijn voor dit project niet geïnstalleerd. De andere plugins laden, vijf ervan via Jonas' account. Hooks, subagents, unreal-mcp, Playwright, claude-mem en Git LFS werken; clang-format ontbreekt en claude-mem zoekt zonder vectoren.
- Werkwijze: sinds de afspraak draait de hoofdsessie op Fable met effort high, de builders op Opus en de reviewer op Fable. Humanizer en mem-search worden zelden aangeroepen, en het architectuurdiagram is niet bijgewerkt na fase 2.
- Hersteld: het vaultpad in CLAUDE.md, de plugintabel in `docs/hulpmiddelen.md`, de noot over Fab in de 5.9-notes, en een zin in `docs/werkwijze-agents.md`.
- Editor zelf gestart (15:42) en gesloten zonder te bewaren. Daarna build geslaagd en 78 van 78 groen.

## 16 dec 2026 – Na de audit: Jonas' antwoorden uitgevoerd

- [PR 14](https://github.com/SoyPro12/curly-octo-sniffle/pull/14) gemerged als `08997b7`; PR 13 is daarmee ook gemerged. `main` heeft nu Kimodo en AnimGenOffline.
- `obsidian`, `claude-obsidian` en `skill-creator` geïnstalleerd voor dit project.
- `uv` stond er al; de audit zat daar fout. Het vectorzoeken van claude-mem faalt op de Python van uv in de afgeschermde `AppData` van de app. Niet hersteld.
- clang-format 23.1.5 geïnstalleerd als uv-tool in `~/.local/bin`; de hook werkt. 15 van de 49 C++-bestanden zouden wijzigen; een formatteercommit is nog niet gedaan.
- Beslist door Jonas: de oude branches blijven tot alles in orde is, en threads die niet op Fable draaien hoeven niet op effort high.

## 16 dec 2026 – Fab aangemeld en de C++ geformatteerd

- Jonas meldde zich aan bij Fab; `SearchFabMyLibrary` leest zijn bibliotheek. De bibliotheek telt 205 packs; de drie die in de catalogus ontbraken, zijn toegevoegd.
- `.clang-format` afgesteld op de bestaande code (zeven varianten op een kopie). Alle C++ in `Source/` één keer geformatteerd: 3 bestanden, alleen witruimte, idempotent.
- Build geslaagd, 78 van 78 groen. Review door `ue-qa-reviewer`: `ue-qa-reviewer` gaf akkoord. Hij vergeleek alle 49 bestanden token per token met de vorige versie (0 verschillen), bevestigde dat de wijziging idempotent is, haalde Unreal-macro's door de nieuwe stijl zonder dat er iets brak, en draaide de tests zelf: 78 van 78 groen. Zijn ene punt buiten de commit is verwerkt: de hook formatteerde ook C++ buiten de repo, en dan in LLVM-stijl; met `--fallback-style=none` blijft zo'n bestand nu ongemoeid.
- Architectuurdiagram bijgewerkt naar de stand na fase 2 en opnieuw gebouwd met archify (alle controles geslaagd, bekeken in een browser).

## 17 dec 2026 – roadmapfase 3 (Doelselectie), op de desktop

- PR 15 en PR 16 stonden al gemerged. `main` binnengehaald, alle 49 C++-bestanden in stijl volgens clang-format. Branch `claude/fase-3-doelselectie`.
- Gemeten waarom de eerste slag van ver niet raakt: in `MM_Attack_01` reikt de vuist het verst op 0,40 s, als de root nog maar 32 van zijn 150 cm heeft afgelegd.
- Spec geschreven: [`docs/specs/fase-3-doelselectie.md`](docs/specs/fase-3-doelselectie.md). Fab-catalogus geraadpleegd: geen passende superman punch of springende trap; Hyper Outliner genoteerd voor een doelmarkering (vraagt Jonas' ja).
- Taak 1 door een Opus-builder: doelkeuze met de stick, zichtlijn, hoek en eindafstand per aanval. 92 tests groen. Review door Fable: goedgekeurd met opmerkingen (geen fouten, vier gaten in de tests).
- Taak 2 door de hoofdsessie, zonder editorvenster: `opener_aanval.py` bakt `AS_Attack_Opener_01` uit `MM_Dash` en `MM_Attack_01`; `fase2_assets.py` maakt `AM_Attack_Opener_01` en zet ze in stap 0 en 1 van de moveset; `fase3_assets.py` zet vier poppen in `Lvl_ThirdPerson`.
- Taak 3 door dezelfde builder: tests op de echte assets en de acht reviewpunten. De openingsaanval raakt van 300, 450 en 600 cm op 0,717 s.
- Eindrun van de hoofdsessie: build geslaagd, 100 van 100 groen, geen waarschuwingen.
- Tegengekomen: de builder haalde clang-format over twee Python-scripts (hersteld, regel in CLAUDE.md); een line trace in de editorwereld raakt niets zonder venster; het level heeft een trede van 10 cm bij de start. De sessie startte buiten de repo en had daardoor de subagents, hooks en unreal-mcp van de repo niet.
- Jonas' combat-principes (17 dec 2026) in de spec verwerkt: geen idle tussen aanvallen geldt voor de openingsaanval; het hoofd dat vooraf draait is genoteerd voor fase 4.
- Vault: niet op de desktop. Update staat in `vault-updates/2026-12-17-fase-3-doelselectie.md`.

## 22 dec 2026 – roadmapfase 4 (Vijanden), start

- PR 30 (onderzoek doelwissel) en PR 31 (ontwerp gunslinger) staan in `main` (`8f3673b`). Branch `claude/project-thread-syb6p4` vertrekt daar.
- Spec geschreven in een cloudsessie: [`docs/specs/fase-4-vijanden.md`](docs/specs/fase-4-vijanden.md). Fab-catalogus en UE 5.9-notes nagekeken: er komt geen pack bij, alle animaties staan al in het project.
- Keuzes in de spec: het brein van de vijand is C++ en geen StateTree; de counter speelt aan elke kant een losse montage tot de gepaarde counter via Motion Matched Interactions kan (na de merge van `claude/lv01-tripo-speler`); van het doelwisselonderzoek zit alleen stap 1 (vroeg draaien) in deze fase.
- Volgende stap: taak 1 op de laptop (`ue-cpp-builder`), dan review.

## 22 dec 2026 – fase 4 op de laptop: nulmeting

- Werkmap schoon, geen editor open. Branch `claude/project-thread-xk9rhf` aangemaakt vanaf `origin/claude/project-thread-syb6p4` (`cdcac16`): de sessie op de laptop mag alleen naar die branch pushen. De cloudthread is verwittigd.
- Nulmeting met `Tools\build-and-test.ps1 -TimeoutMinutes 30`: build geslaagd, `Geslaagd: 103, met waarschuwingen: 0, mislukt: 0, niet gedraaid: 0, duur: 21,62 s`.
- **Hervatten na een onderbreking:** kijk naar `git status --short Source`. Staat er ongecommitte C++, dan liep een builder of wacht een review; draai `Tools\build-and-test.ps1` en start `ue-qa-reviewer` voor de taak die in `task_plan.md` als eerste open staat.

## 22 dec 2026 – fase 4, taak 1: teams, treffers en de speler als doelwit

- Gebouwd door `ue-cpp-builder`: `RRCombatTeams` (de teamregel, in het component bij doelkeuze en sweep), `RRHitReaction::ChooseMontage`, de toestanden `Countering`, `Staggered` en `Defeated` met `HandleIncomingHit`, `Revive`, `OnCombatStateChanged` en `OnHitReceived`, en `ARRPlayerCharacter` als doelwit met levenspunten en `RecoverDelay`. 123 tests groen.
- Review door `ue-qa-reviewer`: akkoord na kleine punten, eigen run 123 groen, geen achtergebleven mutaties. Belangrijkste punt: een aanval uit de buffer na `Staggered` negeerde de stick, omdat `DoMove` dan niets doorgaf.
- Terug naar dezelfde builder: `DoMove` geeft de stickrichting altijd door (`SetStickDirection`), de `StaggerTimer` wordt overal gewist, en `Revive` is gedocumenteerd als enige weg uit `Defeated`. 127 tests groen.
- Gemeten op vraag van de reviewer: op UAF opent een notify-venster niet opnieuw als dezelfde montage meteen herstart (0 van 66 frames). Oorzaak in de engine (`FindSpan` in `UAFNotifyDispatcherComponent.cpp`). In `docs/specs/uaf-proef.md` gezet; de test `HitSameMontageBackToBack` bewaakt de Animation Blueprint en meet op UAF.
- Spec bijgewerkt: springen alleen in `Free` (de zin in taak 1 was fout), vier rijen erbij in "De speler wordt geraakt", en extra tests voor taak 3 en 4.

## 22 dec 2026 – fase 4, taak 2: de aanvalsmanager

- Gebouwd door `ue-cpp-builder`: `FRRAttackTokenPool` (rekenwerk zonder wereld), `URRAttackTokenSubsystem` (één pot per spelwereld, houders als `TObjectKey<AActor>` met een eigen nummer) en `AttackTokens` op `ARRGameMode`. 15 nieuwe tests, 26 mutaties.
- Review: akkoord na kleine punten, eigen run 142 groen. Vijf kleine punten verwerkt door dezelfde builder (`ROBOTROGUELITE_API` op de struct, voorvoegsels voor namen in de testbestanden, `HasToken` van een vernietigde houder, de cooldown in `ReusedObjectId`, de null-veilige `GetSubsystem`).
- Uit de review: de modules blijven onder de 32 bestanden en bouwen dus niet als unity; namen in anonieme namespaces krijgen een voorvoegsel per bestand. Het brein moet zijn token in `EndPlay` teruggeven.

## 22 en 23 dec 2026 – fase 4, taak 3: de vijand, zijn brein, het countervenster en de waarschuwing

- Gebouwd door `ue-cpp-builder`: `RREnemyBrain` (rekenwerk zonder wereld), `URREnemyBrainComponent` (de toestandsmachine, tikt), `ARREnemyCharacter` (team `Enemy`, AI-controller, widgetcomponent) en het countervenster op `URRCombatComponent`. 40 nieuwe tests, 64 mutaties. 182 groen.
- **De laptop viel in slaap** van ongeveer 20:15 tot 23:39, midden in deze taak. Er ging niets verloren; de builder werkte daarna verder. Sindsdien houdt de sessie de laptop wakker (`request_keep_awake`).
- Review: akkoord na kleine punten, eigen run 182 groen, de bron stond samenhangend na de slaap. Acht punten verwerkt door dezelfde builder: de vijand negeert het camerakanaal, vijanden die elkaar op de ring tegemoet lopen keren om (`ShouldReverseOrbit`), het zaadje is vastgepind met een scenario, een te groot hoogteverschil houdt de aankondiging tegen, het brein tikt niet meer in `Defeated`, twee commentaren en een naam in een testbestand. 189 groen.
- Verkenning voor taak 5, zonder editorvenster: het testlevel is niet vlak (de startplek ligt op een verhoog van 2 m), de mannequin heeft de vectorparameter `Paint Tint`, en UE 5.9 heeft een widget-API voor scripts (`WidgetBlueprintEditorSubsystem`). `fase4_assets.py` staat klaar, nog niet gedraaid.
- **Hervatten na een onderbreking:** taak 4 (de counter) bij `ue-cpp-builder`; daarna `fase4_assets.py` draaien (taak 5).

## 23 dec 2026 – fase 4, taak 4 en 5: de counter en de assets

- Taak 4 door `ue-cpp-builder`: `TryCounter`, `HandleCountered`, vijf instellingen en `DoCounter` op de speler. Een counter is een slag zoals een aanval (`BeginStrike`, `AbortStrike`). 24 nieuwe tests, 39 mutanten. 213 groen.
- Taak 5 door de hoofdsessie: `Tools/EditorScripts/fase4_assets.py` draaide zonder editorvenster, in één keer. Nieuw: `IA_Counter`, `AM_Counter_01`, `DA_Moveset_Enemy_Basic`, twee rode materiaalinstanties, `WBP_AttackWarning` (met de widget-API voor scripts van UE 5.9, dus zonder `ue-blueprint-builder`), `BP_Enemy_Basic` en drie vijanden in het level. Een tweede en een derde run wijzigden niets.
- Review van beide samen: taak 4 akkoord na kleine punten, taak 5 niet akkoord. Met de nieuwe nederlaagmontages op de speler waren twee scenario's rood (`Enemy.WithoutTargetIdles`): de testscène maakte alleen de reactiemontages leeg. De builder herstelde de scène en voegde twee scenario's toe (een te oude druk tijdens de counter vervalt; een omstaander in de baan van de counterslag wordt geraakt). 217 groen met de assets erbij.
- Kleine punten in het script verwerkt: de materiaalinstantie wordt in dezelfde run teruggelezen, het levelpakket staat alleen bij "bewaard" als het vuil was, en de counter wordt gemeten tegen de capsule van de vijand.
- Niet gedaan: de widget, de rode tint en de vijanden bekijken in de editor. Dat vraagt een open editor met beeld.
- **Hervatten na een onderbreking:** taak 6 (tests op de echte assets) bij `ue-cpp-builder`.

## 23 dec 2026 – fase 4, taak 6 en 7: tests op de echte assets en vroeg draaien

- Taak 7, script en montages, door de hoofdsessie: `warp_rotation` in `fase2_assets.py` geeft elke rechte slag en de counter een `WarpRotationTimeMultiplier` en een `WarpMaxRotationRate`, zodat de draai naar het doelwit klaar is als het eerste raakvenster opent. De eerste versie (`53fde4c`) rekende zonder de wisselwerking tussen de twee.
- Taak 6 en de test van taak 7 door `ue-cpp-builder`, in één beurt: 16 nieuwe tests op de echte assets. De test van taak 7 was rood (slag 3 op 180 graden: 12,6 graden naast het doelwit, grens 7,0). De constanten zijn bijgesteld (1 procent rest, 75 procent van de aanloop), de montages opnieuw gemaakt: 233 groen, slag 3 op 5,0 graden.
- Review: beide akkoord na kleine punten, eigen run 233 groen. Verwerkt: een derde countergeval met de vijand achter de rug (raakt na 0,450 s, 3,1 graden naast de vijand als het raakvenster opent), het commentaar bij de grenzen, en de eis dat elke vervolgstap een rechte slag meet. In het script: de narekening van de draai (`predicted_remaining`), een bovengrens van 1000 graden per seconde, en `AddRotationEasingFunc` op `Linear` gezet en gecontroleerd.
- `fase2_assets.py` en `fase4_assets.py` opnieuw gedraaid na die wijzigingen: niets gewijzigd, niets bewaard. Eigen run daarna: 233 groen.
- Uit de review, voor na de commit: het countervenster sluit als het raakvenster opent, bijna een halve seconde voor de vuist aankomt. Dat wordt een eigen ronde (venster open tot de treffer).

## 23 dec 2026 – fase 4, na de review: het countervenster tot de treffer

- Door `ue-cpp-builder`: het countervenster sluit niet meer als het raakvenster opent, maar bij de eerste treffer of als het raakvenster sluit zonder treffer. De waarschuwing staat van op de ring nu 1,350 s (was 0,883 s) en verdwijnt in het frame van de treffer.
- De nieuwe test `RealCounterDuringLunge` was eerst rood: een vijand die midden in zijn uitval gecounterd werd, schoof nog 15,7 cm door en de speler bleef op 93,4 cm steken. `HandleCountered` zet zijn snelheid nu op nul. 237 groen.
- Review: akkoord na kleine punten, eigen run 237 groen. Verwerkt: twee commentaren over de capsule (de speler heeft in de Blueprint een straal van 35 cm, de vijand 42) en een waarschuwing bij de grens van de test.

## 23 dec 2026 – fase 4 afgerond

- `Tools/EditorScripts/fase4_kijken.py`: start de editor, speelt het level in Play in Editor, laat een aanval landen, countert de volgende en bewaart schermafdrukken. Twee runs van 55 s. Te zien: de waarschuwing boven het juiste hoofd, rode vijanden op de vloer, een treffer (100 naar 90) en een counter (vijand van 100 naar 70). Opgevallen: een vijand die voor de camera loopt, vult het beeld, en de editor zit op de laptop boven zijn videogeheugen. Vier schermafdrukken staan in `docs/specs/`.
- Eindrun zonder filter: build geslaagd, `Geslaagd: 237, met waarschuwingen: 0, mislukt: 0, niet gedraaid: 0, duur: 29,30 s`.
- Architectuurdiagram opnieuw gebouwd met archify (`docs/diagrammen/architectuur.json` en `.html`): alle controles geslaagd, acht kruisende lijnen.
- Vault bijgewerkt: logboek, vijf beslissingen, `Fase 04 - Vijanden` (status klaar, met drie schermafdrukken), vijf nieuwe open vragen, Combatlogica, Architectuur, het canvas, Unreal-tooling, Subagents, UAF-proef en de hub. De tien bestanden in `vault-updates/` waren al verwerkt en zijn uit de repo gehaald. Een kopie van de vaultmap van voor 22 dec staat in `C:\Users\jonas\Obsidian Vault\Game-backup-2026-12-22`.
- Niet gedaan: een PR openen en mergen (dat doet de cloudthread), en spelen. Hoe het beweegt, heeft niemand gezien.
- **Hierna:** Jonas speelt het in de editor. Open: de vijf vragen in de spec, en de branch `claude/lv01-tripo-speler`.

## 23 dec 2026 – antwoorden van Jonas op de open vragen van fase 4

- Jonas beantwoordde de vijf open vragen van fase 4 in de thread. Het brein van de vijand blijft C++ tot fase 8. Er valt één vijand tegelijk aan tot de multi-counter er is. Blind counteren blijft straffeloos tot fase 5, en een van de straffen wordt dan dat de speler gegarandeerd geraakt wordt. De basisvijand blijft voorlopig de rode mannequin. Een levensbalk komt er waarschijnlijk niet: de HUD blijft minimaal en dynamisch, en de speler kiest in de instellingen welke informatie hij ziet.
- Verwerkt in `docs/projectomschrijving.md` (open vragen, een nieuw stuk HUD na Besturing, de regels over tokens en counters, de roadmaprij van fase 5 en de rij van fase 4 bij de hulpmiddelen), in `docs/specs/fase-4-vijanden.md` (open vragen en vier ontwerpkeuzes) en in één regel van `docs/hulpmiddelen.md`. Geen code gewijzigd, dus geen build en geen testrun.
- Nieuwe open vraag: hoe leest de speler zonder levensbalk af hoe hij ervoor staat, en in welke fase komen de HUD en zijn instellingen?
- Vault bijgewerkt: beslissingen, logboek, de vijf vraagnotities (nu beslist), de nieuwe vraagnotitie `Levenspunten aflezen zonder levensbalk`, Besturing (een stuk over de HUD), Freeflow combat, Vijanden en moeilijkheid, Basisvijand, Hulpmiddelen, de fasenotities 4, 5 en 8 en de hub. De gewijzigde notities van voor deze ronde staan in `C:\Users\jonas\Obsidian Vault\Game-backup-2026-12-23`.

## 23 dec 2026 – alles op GitHub voor de overstap naar de desktop

- Jonas vroeg om alles van de laptop te pushen, omdat hij op de desktop verder werkt. Er lag niets: de werkmap was schoon, geen enkele lokale commit of branch ontbrak op GitHub, en `git lfs push --all origin` meldde alle 537 LFS-objecten op de server. Twee losse commits van 15 dec (een stash en een tussenstap) bevatten alleen wat later gewoon gecommit is.
- De laptop staat nu op `main` van na PR 33 en PR 34 (`83619ec`), op de branch `claude/project-thread-7atigo`.
- In `vault-updates/` op `main` stonden nog drie updates van de desktop (level 1-model, GASP met Motion Matching, Tripo-basismodel). Ze kwamen mee met PR 34 en waren niet bij de tien die op 23 dec verwerkt zijn. Nu verwerkt in de vault: logboek (vier ingangen), beslissingen (Motion Matched Interactions), Animatie (twee nieuwe stukken), Robotmens, Hulpmiddelen, de fasenotities 4, 5 en 7, de hub en de nieuwe vraagnotitie `Pivot glijdt bij Motion Matching`. 846 wikilinks nagekeken, geen dode. De notities van voor deze ronde staan in `C:\Users\jonas\Obsidian Vault\Game-backup-2026-12-23c`.
- De drie bestanden zijn uit de repo gehaald. Geen code gewijzigd, dus geen build en geen testrun.
- **Hierna:** op de desktop `git pull` op `main`. De vault staat alleen op de laptop; wat de desktop voor de vault schrijft, komt opnieuw in `vault-updates/`.

## 23 dec 2026 – open PR's opgeruimd (cloudthread)

- Jonas vroeg om PR 35 en PR 27 te mergen en de twee andere bij te werken. PR 35 (drie verwerkte vault-updates uit de repo) en PR 27 (de metingen van de Kimodo-promptstudie) staan in `main` (`4bba3a1`).
- PR 32 (effectreferentie stof en puin) heeft `main` binnengekregen. Twee conflicten opgelost: in `CLAUDE.md` blijven de regels van fase 4 staan en krijgt de Kimodo-regel de verwijzing naar de effectreferentie; in de projectomschrijving staan de alinea over de promptstudie en die over de effecten na elkaar.
- PR 25 (proef met MotionBricks) heeft `main` binnengekregen. In `docs/hulpmiddelen.md` komt de rij van Cascadeur uit `main` en houdt de rij van MotionBricks de uitkomst van de proef. De vault-update van 17 dec was op `main` al verwerkt en verwijderd; de aanvulling over de proef staat nu in `vault-updates/2026-12-17-motionbricks-proef.md`.
- Nagekeken: GitHub meldde PR 32 en PR 25 als zonder conflicten, en een proefmerge van beide samen op `main` was schoon. Alleen documentatie, dus geen build en geen testrun.
- Jonas gaf daarna zijn ja voor de rest: PR 32 en PR 25 staan ook in `main` (`0489867`), en deze ingang komt erbij met PR 37. Er staan geen PR's met alleen documentatie meer open.
- **Hierna:** in `vault-updates/` wachten vijf bestanden op de laptop: de Kimodo-promptstudie, de proef met MotionBricks, de effectreferentie, de animatieplugins en deze opruimronde.

## 23 dec 2026 – de combatcode naast de zes UAF-regels

- Jonas deelde een rapport dat de combatcode op `83619ec` toetst aan zes regels voor freeflow combat op UAF. Vastgelegd in het Nederlands in `docs/referenties/uaf-regels-combatcode.md`.
- Nagekeken tegen `main` (dezelfde commit). De cijfers kloppen: 12 montage-aanroepen in het combat-component en 2 in de trainingspop, 91 scenario's voor het gewone personage en 90 voor UAF, 11 montages in de combo. Vijf punten vragen een correctie of nuance; ze staan in het document onder "Nagekeken tegen main". De belangrijkste: de vijand wacht geen 0,6 s tussen aanvallen (dat is de aankondiging; de wachttijd is 1,5 tot 4 s), en bij twee openers na elkaar is de marge voor het warp-venster 0,12 s en geen 0,6 s.
- Jonas koos op de kaart in de projectchat: de montagehelper en de ontbrekende test nu, de invoer van de beweging in fase 7. Roadmap, CLAUDE.md en het verslag van de proef zijn bijgewerkt.
- Spec `docs/specs/montage-naad.md`. C++ in de cloud geschreven: `RRMontagePlayback` (namespace met vrije functies), vier tests ervoor, het combat-component, de trainingspop en de notifyklassen erop overgezet, en `RealTurnAttackPerSector` geregistreerd voor het UAF-personage. Niet gecompileerd: de cloud heeft geen engine.
- **Hierna:** volledige build en testrun op de desktop (de laptop is offline), review, resultaat in de spec, PR.

## 23 dec 2026 – de montagenaad gebouwd en getest op de desktop

- Branch `claude/montage-naad-desktop`, vertrokken van `claude/project-thread-hhnqx8` (`6fea922`). De volledige build slaagde bij de eerste poging: de C++ uit de cloud had geen compileerfout, en clang-format wijzigde niets.
- Vooraf nagekeken in `AnimInstance.cpp` van UE 5.9: `Montage_Play` met `Duration` geeft precies nul als de montage niet start, en anders de lengte gedeeld door de afspeelsnelheid maal `RateScale`. De helper is niet aangepast.
- `RobotRoguelite.Combat.MontagePlayback`: 4 van 4 groen. `RobotRoguelite.UAFProef.Attack.RealTurnAttackPerSector`: groen, met dezelfde cijfers als op de Animation Blueprint (21 slagen, elk één treffer, warp hoogstens 20,5 graden, snelste frame 497 graden per seconde). Hele suite: 251 groen, tegen 246 voor de wijziging.
- Review door `ue-qa-reviewer`: akkoord na kleine punten, geen bevinding in de code, eigen run 251 groen. Verwerkt in de tests: `SameMontageTwice` wacht nu op de blend-in van de nieuwe beurt (daarmee laat de engine de oude uitfaden), `PlaysStopsAndReports` bewijst dat `Stop` laat uitfaden, en `DurationAndFailedStart` test ook een montage zonder geldig slot. Het commentaar bij `Duration` noemt nu `Duration > 0` naast `FMath::IsFinite`.
- Eindrun na de reviewpunten, volledige build en de hele suite: `Geslaagd: 251, met waarschuwingen: 0, mislukt: 0, niet gedraaid: 0, duur: 21.20 s`.
- Niet gedaan: een PR openen en mergen (dat doet de cloudthread), en de vault (geen vault op de desktop; `vault-updates/2026-12-23-uaf-regels-en-montagenaad.md` is aangevuld). De wijziging van Jonas in `RobotRoguelite.uproject` staat nog in de werkmap en is niet gecommit.
- **Hierna:** de cloudthread opent de PR vanaf `claude/montage-naad-desktop`.

## 23 dec 2026 – de montagenaad naar een PR (cloudthread)

- De branch van de desktop (`claude/montage-naad-desktop`, `e316776`) is overgenomen in `claude/project-thread-hhnqx8`, en `main` (`262ac94`) is erin gemerged. Twee conflicten, allebei in documentatie: in de projectomschrijving houdt de UAF-regel de verwijzing naar de referentie en komt de regel over eigen animaties uit `main`; in dit bestand staan de ingangen van beide kanten onder elkaar.
- `main` kreeg sinds `83619ec` alleen documentatie en een skill: geen bestand in `Source/`, `Content/` of `Config/`. De testrun van de desktop (251 groen) geldt dus ook voor de gemergde branch; er is niet opnieuw gebouwd.
- De PR vertrekt van `claude/project-thread-hhnqx8`.
- **Hierna:** Jonas kijkt de PR na en merget. `vault-updates/2026-12-23-uaf-regels-en-montagenaad.md` wacht op de laptop.
